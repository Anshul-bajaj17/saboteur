#!/usr/bin/env python3
"""Run a subject's host tests against defects, each in a scratch copy of the subject (never the original).

usage: run_host.py <subject> [--full] [--workers N] [--keep] <defect-dir> ...
       run_host.py <subject> --original [--repeat K]      (the unchanged copy: every test must pass, K times)

For each defect: copy build/base/<subject> (the subject at its recorded commit, already built) to
scratch/<subject>/<id>, apply defect.patch, ask make whether any host target depends on the changed files
(if none: "host: not exercised"), build the host targets (build-host.log; a failure is "build failure"), run
the tests in order under timeout and a CPU set of its own, and stop at the first test that fails; a failing
test is run a second time, and only a test that fails both times kills the defect (one pass of the two:
"unresolved: flaky"). Writes host-tests.txt (transcript) and host-result.json in the defect folder.
With --full a defect that passed the first pass is run against the full list as well.
Every process runs under nice -n 19. At most 8 workers. No defect starts while the main Trimaran VM (~/qnx-vm) runs
(decision 6): the runner pauses between defects until it has stopped.
"""
import pathlib
import json, os, shutil, subprocess, sys, time, threading, queue
sys.path.insert(0, os.path.dirname(__file__))
from subjects import SUBJECTS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
NCPU = os.cpu_count() or 4

MAIN_VM = os.path.expanduser('~/qnx-vm')

def main_vm_running():
    """True while a QEMU process runs for the main Trimaran VM (~/qnx-vm): the owner's records and recordings
    (decision 6). Found by each qemu-system process's working directory, as the VM scripts start it there."""
    for pid in os.listdir('/proc'):
        if not pid.isdigit(): continue
        try:
            if not pathlib.Path(f'/proc/{pid}/comm').read_text().startswith('qemu-system'): continue
            if os.path.realpath(f'/proc/{pid}/cwd') == os.path.realpath(MAIN_VM): return True
        except OSError:
            pass
    return False

NIGHT_VMS = [os.path.expanduser('~/qnx-vm-fresh'), os.path.expanduser('~/qnx-vm-foresight')]

def qemu_cwds():
    out = []
    for pid in os.listdir('/proc'):
        if not pid.isdigit(): continue
        try:
            if pathlib.Path(f'/proc/{pid}/comm').read_text().startswith('qemu-system'):
                out.append(os.path.realpath(f'/proc/{pid}/cwd'))
        except OSError:
            pass
    return out

def night_vms_running():
    return any(c in [os.path.realpath(v) for v in NIGHT_VMS] for c in qemu_cwds())

def nights_load():
    """Workers declared by running tools/night.sh instances (build/night-active-<subject>: '<n> <pid>')."""
    import glob
    n = 0
    for f in glob.glob(os.path.join(ROOT, 'build', 'night-active-*')):
        try:
            w, pid = pathlib.Path(f).read_text().split()[:2]; os.kill(int(pid), 0); n += int(w)
        except (OSError, ValueError):
            pass
    return n

def night_hours():
    h = time.gmtime(time.time() + 5.5 * 3600).tm_hour
    return h >= 23 or h < 8

def wait_for_main_vm(what=''):
    """Pauses (between defects, never inside one) while the main VM runs."""
    said = False
    while main_vm_running():
        if not said:
            print(f'paused{" before " + what if what else ""}: the main VM (~/qnx-vm) is running ({time.strftime("%H:%M:%SZ", time.gmtime())})', flush=True)
            said = True
        time.sleep(60)
    if said: print(f'resumed ({time.strftime("%H:%M:%SZ", time.gmtime())})', flush=True)

def sh(cmd, cwd, log, limit, env=None, cpus=None):
    """Runs argv in cwd, appends output to log, returns (status, seconds). 124 = did not finish in time."""
    pre = ['nice', '-n', '19']
    if cpus: pre = ['taskset', '-c', cpus] + pre
    t0 = time.time()
    with open(log, 'a') as f:
        f.write(f'$ {" ".join(cmd)}\n'); f.flush()
        try:
            p = subprocess.run(pre + ['timeout', '-k', '30', str(limit)] + cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, env=env)
            rc = p.returncode
        except Exception as e:
            f.write(f'harness: {e}\n'); rc = 125
    rc = 124 if rc in (124, 137) else rc
    dt = time.time() - t0
    with open(log, 'a') as f:
        f.write(f'== status {rc} after {dt:.1f} s\n')
    return rc, dt

def copy_base(subject, dest):
    base = os.path.join(ROOT, 'build', 'base', subject)
    if os.path.exists(dest): shutil.rmtree(dest)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    subprocess.run(['cp', '-a', '--reflink=auto', base, dest], check=True)

HARNESS_RC = (2, 125, 126, 127)   # a usage or file error (the tests exit 2), or a command that could not run: never a kill

def counts(d):
    """A defect folder that counts: it has a patch, is not a copy of an earlier one, and (for an AI defect) its
    citation passed the mechanical check (addendum, point 2: no citation, no defect)."""
    if not os.path.exists(os.path.join(d, 'defect.patch')): return False
    j = json.loads(pathlib.Path(os.path.join(d, 'defect.json')).read_text())
    if j.get('duplicate_of'): return False
    if j.get('kind') == 'ai':
        c = os.path.join(d, 'citation.json')
        return os.path.exists(c) and json.loads(pathlib.Path(c).read_text()).get('ok') is True
    # a baseline mutant counts only while the AI defect it is matched to counts (the two groups stay matched)
    return counts(os.path.join(os.path.dirname(os.path.dirname(os.path.normpath(d))), 'ai', j['matched_to']))

def run_list(lists, scratch, tlog, env, cpus, res):
    """Runs every test of the lists. A test that fails twice kills the defect (at once). A test that fails once
    and then passes is noted as flaky and the run goes on; with no kill, any flaky test leaves the defect
    unresolved. A command that could not be run (126, 127) stops the run as a harness fault."""
    flaky = []
    for lst in lists:
        for name, argv, limit in lst:
            rc, dt = sh(argv, scratch, tlog, limit, env, cpus)
            t = {'name': name, 'status': rc, 'seconds': round(dt, 1)}
            res['tests'].append(t)
            if rc in HARNESS_RC:
                res.update(status='unresolved', detail=f'harness: {name} could not be run (status {rc})'); return
            if rc != 0:
                rc2, _ = sh(argv, scratch, tlog, limit, env, cpus)
                t['rerun_status'] = rc2
                if rc2 in HARNESS_RC:
                    res.update(status='unresolved', detail=f'harness: the rerun of {name} could not be run (status {rc2})'); return
                if rc2 != 0:
                    res.update(status='killed', killed_by=name, kind='timeout' if rc == 124 else 'failed'); return
                t['flaky'] = True; flaky.append(name)
    if flaky:
        res.update(status='unresolved', detail='failed once and passed once: ' + ', '.join(flaky))
    else:
        res.update(status='survived')

def one(subject, d, full, cpus, keep):
    cfg = SUBJECTS[subject]
    did = os.path.basename(os.path.normpath(d))
    tag = did if did != '_original' else os.path.basename(os.path.dirname(os.path.normpath(d))) + '-original'
    scratch = os.path.join(ROOT, 'scratch', subject, tag)
    tlog = os.path.join(d, 'host-tests.txt'); blog = os.path.join(d, 'build-host.log')
    for f in (tlog, blog):
        if os.path.exists(f): os.remove(f)
    res = {'stage': 'host', 'defect': did, 'started': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'tests': []}
    env = dict(os.environ, **cfg['env'])
    if not cfg['host_targets']:          # a subject with no host tests (codelab 3's example): nothing is built or run
        res.update(status='not-exercised', detail='the subject has no host tests',
                   ended=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
        pathlib.Path(os.path.join(d, 'host-result.json')).write_text(json.dumps(res, indent=1))
        return res
    try:
        copy_base(subject, scratch)
        if did != '_original':
            p = subprocess.run(['git', 'apply', '--whitespace=nowarn', os.path.abspath(os.path.join(d, 'defect.patch'))],
                               cwd=scratch, capture_output=True, text=True)
            if p.returncode != 0:
                res.update(status='does-not-apply', detail=p.stderr.strip()); return res
        q = subprocess.run(['make', '-q'] + cfg['host_targets'], cwd=scratch, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if q.returncode == 0 and did != '_original':
            res.update(status='not-exercised', detail='no host target depends on the changed files'); return res
        rc, dt = sh(['make', '-j1'] + cfg['host_targets'], scratch, blog, 3600, env, cpus)
        res['build_seconds'] = round(dt, 1)
        if rc != 0:
            res.update(status='build-failure'); return res
        lists = [cfg['host_fast']] + ([cfg['host_full']] if full and cfg['host_full'] else [])
        run_list(lists, scratch, tlog, env, cpus, res)
        res['lists'] = 'fast+full' if len(lists) > 1 else 'fast'
        # foresight: the digests of the full E2 on this tree are what the target's S6 compares with (as the
        # project's own flow, make equiv-host then the target tests, would have them): kept for run_target.py
        e2 = os.path.join(scratch, 'build', 'equiv-host-mutation.txt')
        if res.get('status') == 'survived' and len(lists) > 1 and os.path.exists(e2):
            shutil.copy(e2, os.path.join(d, 'equiv-host.txt'))
        return res
    finally:
        res['ended'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        pathlib.Path(os.path.join(d, 'host-result.json')).write_text(json.dumps(res, indent=1))
        if not keep and os.path.exists(scratch): shutil.rmtree(scratch, ignore_errors=True)

def main():
    a = sys.argv[1:]; subject = a.pop(0)
    full = '--full' in a; keep = '--keep' in a; orig = '--original' in a
    workers = 8; repeat = 1
    if '--workers' in a: i = a.index('--workers'); workers = min(8, int(a[i + 1])); del a[i:i + 2]
    if '--repeat' in a: i = a.index('--repeat'); repeat = int(a[i + 1]); del a[i:i + 2]
    dirs = [x for x in a if not x.startswith('--')]
    skipped = [d for d in dirs if not counts(d)]
    if skipped:
        print(f'not run (no patch, a failed citation, or a duplicate): {" ".join(os.path.basename(x) for x in skipped)}')
    dirs = [d for d in dirs if counts(d)]
    # every command of the lists must exist in the base copy (or be on PATH) before anything runs
    base = os.path.join(ROOT, 'build', 'base', subject)
    for name, argv, _ in SUBJECTS[subject]['host_fast'] + SUBJECTS[subject]['host_full']:
        c = argv[0]
        if c in SUBJECTS[subject]['host_targets'] or shutil.which(c) or os.path.exists(os.path.join(base, c)): continue
        raise SystemExit(f'{name}: {c} is neither a host target nor a file of the base copy nor on PATH')
    if orig:
        dirs = []
        for k in range(repeat):
            d = os.path.join(ROOT, 'runs', subject, 'original', f'host-{k + 1}', '_original')
            os.makedirs(d, exist_ok=True); dirs.append(d)
    # CPU sets: two CPUs per worker from the top of the machine down
    slots = queue.Queue()
    for w in range(workers):
        hi = NCPU - 1 - 2 * w
        slots.put(f'{hi - 1},{hi}' if hi >= 1 else None)
    lock = threading.Lock(); out = []
    def work(d):
        wait_for_main_vm(os.path.basename(os.path.normpath(d)))
        c = slots.get()
        try:
            r = one(subject, d, full or orig, c, keep)
        finally:
            slots.put(c)
        with lock:
            out.append(r); print(f'{r["defect"]}: {r["status"]} {r.get("killed_by", "")} {r.get("detail", "")}', flush=True)
    ths = []
    pending = list(dirs)
    active = [0]
    def cap():
        # 8 workers in total (decision 3): during the night (23:00 to 08:00 IST) or while a night VM runs, two
        # of them are the VMs. build/max-host-workers can lower the number further while a run goes on.
        c = workers
        if night_vms_running() or night_hours(): c = min(c, 6)
        c = min(c, 8 - nights_load())
        try: c = min(c, int(pathlib.Path(os.path.join(ROOT, 'build', 'max-host-workers')).read_text()))
        except (OSError, ValueError): pass
        return max(1, c)
    def runner():
        while True:
            with lock:
                if not pending: return
                if active[0] >= cap():
                    d = None
                else:
                    d = pending.pop(0); active[0] += 1
            if d is None:
                time.sleep(30); continue
            try:
                write_active()
                work(d)
            finally:
                with lock: active[0] -= 1
                write_active()
    actf = os.path.join(ROOT, 'build', f'host-active-{subject}-{os.getpid()}')
    def write_active():
        # read by tools/night.sh, which waits until host workers plus its VMs are at most 8 (decision 3)
        with lock: n = active[0]
        pathlib.Path(actf).write_text(str(n))
    try:
        for _ in range(min(workers, len(dirs))):
            t = threading.Thread(target=runner); t.start(); ths.append(t)
        for t in ths: t.join()
    finally:
        if os.path.exists(actf): os.remove(actf)

if __name__ == '__main__':
    main()
