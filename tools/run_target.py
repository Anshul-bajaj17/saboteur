#!/usr/bin/env python3
"""Run a subject's QNX target tests against defects, one at a time, on that subject's VM (decision 3: Trimaran on
~/qnx-vm-fresh, foresight on ~/qnx-vm-foresight). Only inside the window: 23:00 to 07:40 IST, by day 07:45 to
22:30 (decision 9, SABOTEUR_WINDOW), until 5 December 07:40, and never while the main VM
~/qnx-vm runs (decision 6: it waits before each defect). Started by tools/night.sh, which boots the VM.

usage: run_target.py <subject> --original
       run_target.py <subject> [--deadline <epoch>] <defect-dir> ...      (the deadline is never past the window's work end)
       run_target.py <subject> --test [--deadline <epoch>] <defect-dir> ...   (regression tests of test.json)
       run_target.py <subject> --repeat [--deadline <epoch>] <test>@<original|defect id>*<n> ...   (decision 10)
       run_target.py <subject> --rerun --out <dir> [--deadline <epoch>] <defect id>@<test> ...   (decision 11)

A defect: copy build/base/<subject>, apply defect.patch, ask make whether a target program depends on the change
("not-exercised" if not), build with qcc (a failure is "build-failure"), then run the subject's target tests in
the order of tools/test_order.py (the tests that exercise the changed files first; the unchanged copy: run_all.sh's
order), each through the copy's own scripts/run_target_tests.sh (which deploys). A test that fails
twice kills the defect; one that fails once and then passes is flaky (the run goes on; with no kill the defect is
"unresolved"). A run that failed because of the VM or the harness (the VM not reachable, its lock held, a failed
deploy, scp or ssh, exit status 255 on the target) is never a kill: the defect gets no result, the VM is checked,
and run_target.py exits with status 3 so that night.sh reboots the VM and goes on (a defect that meets the
environment twice is "unresolved"). A defect in the image (the security policy, scripts/image.sh, or foresight's
FS_PRIO_UNPRIV_MAX, which sets procnto -P) cannot be tested by deploying programs: it gets "image-defect-pending"
until night.sh's image phase builds that defect's own image, boots it and runs the tests (--image-booted).
--test: for a defect with a host-less test.json, the test's edits in two copies (original, original + defect);
the test must pass twice on the original and fail twice on the defect (test-check.json, as tools/check_test.py).
--repeat (decision 10, the owner, 3 Dec): one target test run n times on the unchanged copy or on a defect (one
build each), to tell a flaky test from a flaky defect; each spec's runs in runs/<subject>/repeat/<stamp>/. A
defect's own target-result.json is never changed. Exit status 4 at once when the unchanged copy fails a run.
--rerun (decision 11, the owner, 3 Dec): a kill run again on a quiet VM (night.sh has stopped the other VM), with
the unchanged copy beside it: the test runs control, defect, control, defect; records in <dir>/<id>-<test>.json.
The pause switch (decision 11): while build/pause-<subject> exists, nothing new starts (before each defect, spec
or rerun): exit status 5. A file reading "rerun:<pid>" (a night's quiet reruns) counts only while that pid lives.
"""
import glob, json, os, pathlib, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from run_host import sh, copy_base, ROOT, wait_for_main_vm, counts

VM = {'foresight': ('FS_VM_DIR', os.path.expanduser('~/qnx-vm-foresight'), 'FS_REPORT_TAG', 'FS_TEST_ENV', 'S8_NEED_POLICY=1'),
      'qnx-tmr-proxy': ('TMR_VM_DIR', os.path.expanduser('~/qnx-vm-fresh'), 'TMR_REPORT_TAG', 'TMR_TEST_ENV',
                        'S28_NEED_POLICY=1 S30_NEED_POLICY=1 S31_NEED_POLICY=1 S32_NEED_POLICY=1 S33_NEED_POLICY=1 S35_NEED_POLICY=1'),
      # codelab 3's example (PLAN.md 7): on Trimaran's VM folder (one VM at a time, D18)
      'catalog': ('CAT_VM_DIR', os.path.expanduser('~/qnx-vm-fresh'), 'CAT_REPORT_TAG', 'CAT_TEST_ENV', ''),
      # D36: mavlink-router, on the same VM folder and lock (one VM at a time)
      'mavlink-router': ('MAV_VM_DIR', os.path.expanduser('~/qnx-vm-fresh'), 'MAV_REPORT_TAG', 'MAV_TEST_ENV', '')}
ID_RE = r'[AB][CFMT]\d{3}'         # a defect id: AI or baseline, of catalog, foresight, mavlink-router or Trimaran

def other_vm_dir(subject):
    """The VM folder of the other night (decision 3): foresight's for Trimaran and for catalog, the fresh VM's for foresight."""
    return VM['qnx-tmr-proxy'][1] if subject == 'foresight' else VM['foresight'][1]
LIMIT = 1800
LAST = 1796436600          # 5 December 2026, 07:40 IST: no VM run after it (decision 9)

def last():
    """No VM run after this moment: D9's 5 December 07:40 IST, unless SABOTEUR_LAST (seconds since 1970, as
    tools/windows.sh) moves it (D18: the fresh VM is Saboteur's from 4 December, at any hour)."""
    v = os.environ.get('SABOTEUR_LAST')
    if v is None: return LAST
    if not v.isdigit(): raise SystemExit(f'bad SABOTEUR_LAST: {v}')
    return int(v)
ENV_LINES = re.compile(r'VM not reachable|the VM is in use by|TARGET TESTS FAIL: (deploy|scp|ssh)|exit status on target: 255')

def window():
    """The VM window (decision 9): SABOTEUR_WINDOW=<start>-<work end>-<hard end> (HHMM IST), as tools/night.sh;
    by night 2300-0725-0740 (the default, decision 7), by day 0745-2215-2230. Minutes from midnight."""
    w = os.environ.get('SABOTEUR_WINDOW', '2300-0725-0740')
    if not re.fullmatch(r'([01]\d|2[0-3])[0-5]\d-([01]\d|2[0-3])[0-5]\d-([01]\d|2[0-3])[0-5]\d', w):
        raise SystemExit(f'bad SABOTEUR_WINDOW: {w}')
    return [int(x[:2]) * 60 + int(x[2:]) for x in w.split('-')]

def since_start():
    """(minutes since the window's start, now) on the IST clock."""
    t = time.time(); g = time.gmtime(t + 5.5 * 3600)
    return (g.tm_hour * 60 + g.tm_min - window()[0]) % 1440, t, g

def night():
    """The owner's timetable: nothing touches a VM outside the window (23:00 to 07:40 IST by night; night.sh's
    work stops at 07:25), or after 5 December 07:40 IST (decision 9; SABOTEUR_LAST moves it, D18)."""
    s, e, h = window(); m, t, _ = since_start()
    return m < (h - s) % 1440 and t < last()

def night_end():
    """The window's coming work end (07:25 IST by night), in seconds since 1970."""
    s, e, h = window(); m, t, g = since_start()
    return t + ((e - s) % 1440 - m) * 60 - g.tm_sec

def target_tests(tree):
    txt = pathlib.Path(os.path.join(tree, 'tests', 'target', 'run_all.sh')).read_text()
    m = re.search(r'TESTS=\$\{\*:-"([^"]+)"\}', txt)
    return m.group(1).split()

def env_for(subject, tag):
    var, vmdir, rtag, tenv, opts = VM[subject]
    env = dict(os.environ); env[var] = vmdir; env[rtag] = f'sab-{tag}-wip'; env[tenv] = opts
    return env

def is_image_defect(subject, patch):
    touched = [l[6:] for l in patch.split('\n') if l.startswith('+++ b/')]
    if any(t.startswith(('image/', 'scripts/image.sh')) for t in touched): return True
    return subject == 'foresight' and 'FS_PRIO_UNPRIV_MAX' in ''.join(l for l in patch.split('\n') if l and l[0] in '+-')

def vm_ok(subject, tree, env):
    p = subprocess.run(['bash', '-c', '. scripts/env.sh >/dev/null 2>&1 && ip=$(cd "$' + VM[subject][0] + '" && mkqnximage --getip) && '
                        'ssh -i ~/.ssh/id_ed25519 -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=no '
                        '-o UserKnownHostsFile=/dev/null root@$ip true'], cwd=tree, env=env,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    return p.returncode == 0

class Environment(Exception):
    pass

class NightEnds(Exception):
    """The night's deadline, not the VM: never recorded, never a reason to reboot."""

LOCKS = {'FS_LOCK_TOKEN': ('FS_LOCK_IP', '/tmp/fs-lock'), 'TMR_LOCK_TOKEN': ('TMR_LOCK_IP', '/tmp/tmr-lock'),
         'CAT_LOCK_TOKEN': ('CAT_LOCK_IP', '/tmp/tmr-lock'), 'MAV_LOCK_TOKEN': ('MAV_LOCK_IP', '/tmp/tmr-lock')}

def lock_ours(env):
    """Under tools/night.sh (its token in the environment): the target's lock still carries that token. A guest
    reboot's boot check removes the lock, and another run may then take it: nothing runs until night.sh has it again.
    Without a token (a run by hand) the subject's scripts take the lock themselves."""
    for tv, (iv, d) in LOCKS.items():
        tok, ip = env.get(tv), env.get(iv)
        if not tok: continue
        if not ip: return False
        try:
            p = subprocess.run(['timeout', '-k', '5', '30', 'ssh', '-i', os.path.expanduser('~/.ssh/id_ed25519'),
                                '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', '-o', 'StrictHostKeyChecking=no',
                                '-o', 'UserKnownHostsFile=/dev/null', f'root@{ip}', f'read t rest <{d}/owner 2>/dev/null && echo $t'],
                               stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            return False
        return p.stdout.strip() == tok
    return True

def run_one_test(name, tree, log, env, deadline):
    if deadline and time.time() > deadline - 120: raise NightEnds()
    if not lock_ours(env): raise Environment("the VM's lock is no longer the night's")
    limit = LIMIT if not deadline else max(60, min(LIMIT, int(deadline - time.time())))
    start = os.path.getsize(log) if os.path.exists(log) else 0
    rc, dt = sh(['scripts/run_target_tests.sh', name], tree, log, limit, env)
    out = open(log, errors='replace').read()[start:]
    if rc == 124 and limit < LIMIT: raise NightEnds()        # cut short by the night's end: no evidence
    if rc != 0 and rc != 124 and ENV_LINES.search(out):
        raise Environment(ENV_LINES.search(out).group(0))
    if rc != 0 and rc != 124 and '== result: FAIL ==' not in out:
        raise Environment(f'status {rc} without a test verdict')
    return rc, dt

def build(subject, tree, log, env):
    return sh(['bash', '-c', '. scripts/env.sh >/dev/null && make -j2 all'], tree, log, 3600, env)[0]

def apply(tree, patch_file):
    return subprocess.run(['git', 'apply', '--whitespace=nowarn', os.path.abspath(patch_file)], cwd=tree,
                          capture_output=True, text=True)

def equiv_host(d):
    """foresight's S6 compares the target with the host build's E2 digests (build/equiv-host.txt; the project's own
    flow: make equiv-host, then the target tests). (path, which) or (None, why not):
    - a defect that survived the host stage: its own digests (run_host.py kept the full E2's in its folder);
    - the unchanged copy, and a defect the host stage found not exercised (make -q: no host target depends on the
      changed files, so its host build is the unchanged copy's): the unchanged copy's own host run's digests
      (runs/foresight/original/host-*/_original, a full run that survived)."""
    own = os.path.join(d, 'equiv-host.txt')
    if os.path.basename(os.path.normpath(d)) != '_original':
        if os.path.exists(own): return own, "the defect's own (host stage, full E2)"
        h = os.path.join(d, 'host-result.json')
        st = json.load(open(h))['status'] if os.path.exists(h) else None
        if st != 'not-exercised': return None, f'the host result is {st} and the defect has no digests of its own'
    for r in sorted(glob.glob(os.path.join(ROOT, 'runs', 'foresight', 'original', 'host-*', '_original', 'host-result.json')), reverse=True):
        j = json.load(open(r)); e = os.path.join(os.path.dirname(r), 'equiv-host.txt')
        if j.get('status') == 'survived' and j.get('lists') == 'fast+full' and os.path.exists(e):
            return e, "the unchanged copy's (" + os.path.relpath(e, ROOT) + ('; the host build is the same)' if os.path.basename(os.path.normpath(d)) != '_original' else ')')
    return None, "the unchanged copy has no full host run with digests"

def one(subject, d, deadline, image_booted=False):
    did = os.path.basename(os.path.normpath(d))
    tag = did if did != '_original' else 'original'
    scratch = os.path.join(ROOT, 'scratch', subject, 't-' + tag)
    tlog = os.path.join(d, 'target-tests.txt'); blog = os.path.join(d, 'build-target.log')
    for f in (tlog, blog):
        if os.path.exists(f): os.remove(f)
    res = {'stage': 'target', 'defect': did, 'started': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'tests': []}
    env = env_for(subject, tag); write = True
    try:
        copy_base(subject, scratch)
        if did != '_original':
            patch = open(os.path.join(d, 'defect.patch')).read()
            if is_image_defect(subject, patch) and not image_booted:
                res.update(status='image-defect-pending', detail='needs make image and a boot'); return res
            p = apply(scratch, os.path.join(d, 'defect.patch'))
            if p.returncode:
                res.update(status='does-not-apply', detail=p.stderr.strip()); return res
            if not image_booted:                       # with its own image booted, an image defect is always tested
                q = subprocess.run(['bash', '-c', '. scripts/env.sh >/dev/null 2>&1; make -q all'], cwd=scratch,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if q.returncode == 0:
                    res.update(status='not-exercised', detail='no target program depends on the changed files'); return res
        if subject == 'foresight':                     # S6 compares the target with the host build's digests
            e2, why = equiv_host(d)
            if not e2:
                res.update(status='unresolved', detail='no host digests for S6: ' + why); return res
            shutil.copy(e2, os.path.join(scratch, 'build', 'equiv-host.txt')); res['equiv_host'] = why
        if build(subject, scratch, blog, env):
            res.update(status='build-failure'); return res
        flaky = []
        tests = target_tests(scratch)
        if did != '_original':                         # the tests that exercise the changed files first (decision 9)
            from test_order import order
            tests, why = order(subject, scratch, d, tests)
            res['order'] = tests; res['order_why'] = why
        for name in tests:
            rc, dt = run_one_test(name, scratch, tlog, env, deadline)
            t = {'name': name, 'status': rc, 'seconds': round(dt, 1)}; res['tests'].append(t)
            if rc == 0: continue
            if did == '_original':
                res.update(status='original-fails', failed=name); return res
            try:
                rc2, _ = run_one_test(name, scratch, tlog, env, deadline)
            except Environment as e:
                if rc == 124: raise Environment(f'after a timeout of {name}: {e}')
                raise
            t['rerun_status'] = rc2
            if rc2 != 0:
                res.update(status='killed', killed_by=name, kind='timeout' if rc == 124 else 'failed'); return res
            t['flaky'] = True; flaky.append(name)
        if did == '_original': res.update(status='original-passes')
        elif flaky: res.update(status='unresolved', detail='failed once and passed once: ' + ', '.join(flaky))
        else: res.update(status='survived')
        return res
    except NightEnds:
        write = False
        raise
    except Environment as e:
        # never a verdict: note the meeting, and leave the defect for the next try (twice: unresolved)
        envf = os.path.join(d, 'target-environment.json')
        hist = json.load(open(envf)) if os.path.exists(envf) else []
        hist.append({'time': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'what': str(e)})
        json.dump(hist, open(envf, 'w'), indent=1)
        if len(hist) >= 2 and all(h['what'].startswith('after a timeout') for h in hist[-2:]):
            # twice, on a fresh boot each time, a test ran out of time and left the VM unreachable: the defect
            # stopped the system, which the test saw as a timeout
            res.update(status='killed', killed_by=hist[-1]['what'].split(' of ')[1].split(':')[0], kind='timeout; the VM unreachable after it, twice')
        elif len(hist) >= 2:
            res.update(status='unresolved', detail='the environment failed twice: ' + '; '.join(h['what'] for h in hist))
        else:
            write = False
        raise
    finally:
        res['ended'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        if write and 'status' in res:
            json.dump(res, open(os.path.join(d, 'target-result.json'), 'w'), indent=1)
        shutil.rmtree(scratch, ignore_errors=True)

def apply_test_edits(tree, edits, subject=None):
    from check_test import apply_edits
    return apply_edits(tree, edits, subject)

def one_test(subject, d, deadline):
    """The deciding evidence for a target regression test (addendum 3)."""
    did = os.path.basename(os.path.normpath(d))
    t = json.load(open(os.path.join(d, 'test.json')))
    log = os.path.join(d, 'test-check-target.txt')
    if os.path.exists(log): os.remove(log)
    res = {'defect': did, 'where': 'target'}; trees = {}
    if is_image_defect(subject, open(os.path.join(d, 'defect.patch')).read()):
        print(f'{did}: the test of a defect in the image needs that image booted: left for the image phase', flush=True)
        return {'defect': did, 'verdict': None}
    try:
        for kind in ('original', 'defect'):
            tree = os.path.join(ROOT, 'scratch', subject, f'tt-{did}-{kind}'); copy_base(subject, tree); trees[kind] = tree
            if kind == 'defect' and apply(tree, os.path.join(d, 'defect.patch')).returncode:
                res['verdict'] = 'bad-edits'; res['detail'] = 'defect does not apply'; return res
            patch, err = apply_test_edits(tree, t['edits'], subject)
            if err: res['verdict'] = 'bad-edits'; res['detail'] = err; return res
            if kind == 'original': open(os.path.join(d, 'test.patch'), 'w').write(patch)
            if build(subject, tree, log, env_for(subject, f'test-{did}-{kind}')):
                res['verdict'] = 'build-failure'; res['detail'] = kind; return res
        name = os.path.basename(t['command'][-1]).replace('.sh', '')
        runs = {}
        for kind in ('original', 'defect'):
            runs[kind] = [run_one_test(name, trees[kind], log, env_for(subject, f'test-{did}-{kind}'), deadline)[0] for _ in range(2)]
        res['runs'] = runs; o, f = runs['original'], runs['defect']
        if any(x == 124 for x in o + f): res['verdict'] = 'unresolved'; res['detail'] = 'a run ended without a test verdict (time limit)'
        elif all(x == 0 for x in o) and all(x != 0 for x in f): res['verdict'] = 'confirmed'
        elif all(x != 0 for x in o): res['verdict'] = 'fails-on-original'
        elif all(x == 0 for x in f): res['verdict'] = 'passes-on-defect'
        else: res['verdict'] = 'flaky'
        return res
    except NightEnds:
        res['verdict'] = None
        raise
    except Environment as e:
        envf = os.path.join(d, 'test-environment.json')
        hist = json.load(open(envf)) if os.path.exists(envf) else []
        hist.append({'time': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'what': str(e)})
        json.dump(hist, open(envf, 'w'), indent=1)
        if len(hist) >= 2:
            res['verdict'] = 'unresolved'; res['detail'] = 'the environment failed twice: ' + '; '.join(h['what'] for h in hist)
        else:
            res['verdict'] = None
        raise
    finally:
        if res.get('verdict'):
            json.dump(res, open(os.path.join(d, 'test-check.json'), 'w'), indent=1)
        for tree in trees.values(): shutil.rmtree(tree, ignore_errors=True)

def switch_on(subject):
    """Decision 11: the pause switch build/pause-<subject>."""
    f = os.path.join(ROOT, 'build', f'pause-{subject}')
    try: c = open(f).read().strip()
    except FileNotFoundError: return False
    if not c.startswith('rerun:'): return True
    try: os.kill(int(c[6:]), 0); return True
    except PermissionError: return True
    except (ValueError, ProcessLookupError): return False

def other_vm_running(subject):
    """A QEMU runs from the other subject's VM directory (whoever started it)."""
    other = os.path.realpath(other_vm_dir(subject))
    for p in os.listdir('/proc'):
        if not p.isdigit(): continue
        try:
            comm = open(f'/proc/{p}/comm').read().strip(); argv0 = open(f'/proc/{p}/cmdline', 'rb').read().split(b'\0')[0]
            if (comm.startswith('qemu-system') or b'qemu-system' in argv0) and os.path.realpath(f'/proc/{p}/cwd') == other: return True
        except OSError: pass
    return False

def stamp():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

def repeat(subject, specs, deadline):
    """Decision 10 (the owner, 3 Dec): each spec <test>@<original|defect id>*<n> builds that copy once and runs the
    one test n times (a failure is not run again: every run is one sample). 0 done; 4 the unchanged copy failed a
    run (stop at once: the owner is told); 1 a defect that does not apply or build. An environment failure raises
    Environment (no sample; night.sh reboots and runs the specs again)."""
    parsed = []
    for spec in specs:
        m = re.fullmatch(r'(s\w+)@(original|' + ID_RE + r')\*([1-9]\d?)', spec)
        if not m: raise SystemExit(f'bad repeat spec: {spec} (<test>@<original|defect id>*<n>)')
        parsed.append((m.group(1), m.group(2), int(m.group(3))))
    out = os.path.join(ROOT, 'runs', subject, 'repeat', time.strftime('%Y%m%dT%H%M%S', time.gmtime()))
    os.makedirs(out, exist_ok=True)
    for name, who, n in parsed:
        if switch_on(subject): print(f'paused: build/pause-{subject} exists: stopping before {who} {name}', flush=True); return 5
        wait_for_main_vm('repeat ' + who)                                    # decision 6
        d = (os.path.join(out, '_original') if who == 'original' else
             os.path.join(ROOT, 'defects', subject, 'ai' if who[0] == 'A' else 'base', who))
        scratch = os.path.join(ROOT, 'scratch', subject, 'r-' + who)
        tlog = os.path.join(out, f'{who}-{name}.txt'); blog = os.path.join(out, f'{who}-build.log')
        res = {'stage': 'target-repeat', 'subject': subject, 'target': who, 'test': name, 'n': n, 'started': stamp(), 'runs': []}
        env = env_for(subject, 'repeat-' + who)
        try:
            copy_base(subject, scratch)
            if who != 'original' and apply(scratch, os.path.join(d, 'defect.patch')).returncode:
                res['status'] = 'does-not-apply'; return 1
            if subject == 'foresight':
                e2, why = equiv_host(d)
                if not e2: res['status'] = 'no host digests for S6: ' + why; return 1
                shutil.copy(e2, os.path.join(scratch, 'build', 'equiv-host.txt')); res['equiv_host'] = why
            if build(subject, scratch, blog, env):
                res['status'] = 'build-failure'; return 1
            if name not in target_tests(scratch): raise SystemExit(f'{name}: not one of the target tests')
            for i in range(n):
                rc, dt = run_one_test(name, scratch, tlog, env, deadline)
                res['runs'].append({'status': rc, 'seconds': round(dt, 1), 'ended': stamp()})
                print(f'repeat: {who} {name} run {i + 1} of {n}: ' + ('pass' if rc == 0 else f'FAIL (status {rc})'), flush=True)
                if rc and who == 'original':
                    res['status'] = 'original-fails'; return 4
            res['status'] = f"{sum(1 for r in res['runs'] if r['status'])} of {n} failed"
        except Environment as e:
            res['status'] = f'environment: {e}'; raise
        except NightEnds:
            res['status'] = 'the window ended'; raise
        finally:
            res['ended'] = stamp()
            json.dump(res, open(os.path.join(out, f'{who}-{name}.json'), 'w'), indent=1)
            shutil.rmtree(scratch, ignore_errors=True)
    return 0

def rerun(subject, specs, deadline, out):
    """Decision 11 (the owner, 3 Dec): each <defect id>@<test> - a kill - again on a quiet VM, with the unchanged
    copy beside it: both built (the unchanged copy once for all), then the test runs control, defect, control,
    defect, each run one sample (a failure is not run again), noting whether the other VM ran. 0 done; 5 paused;
    1 a copy that does not apply or build. The defect's own results are never changed."""
    parsed = []
    for spec in specs:
        m = re.fullmatch('(' + ID_RE + r')@(s\w+)', spec)
        if not m: raise SystemExit(f'bad rerun spec: {spec} (<defect id>@<test>)')
        parsed.append((m.group(1), m.group(2)))
    os.makedirs(out, exist_ok=True)
    ctl = os.path.join(ROOT, 'scratch', subject, 'q-original'); built = False
    env_c = env_for(subject, 'rerun-original')
    try:
        for did, name in parsed:
            if switch_on(subject): print(f'paused: build/pause-{subject} exists: stopping before {did}', flush=True); return 5
            wait_for_main_vm('rerun ' + did)                                 # decision 6
            d = os.path.join(ROOT, 'defects', subject, 'ai' if did[0] == 'A' else 'base', did)
            tr = os.path.join(d, 'target-result.json')
            e = json.load(open(tr)) if os.path.exists(tr) else {}
            res = {'stage': 'target-rerun', 'subject': subject, 'defect': did, 'test': name, 'started': stamp(), 'runs': [],
                   'earlier': {k: e.get(k) for k in ('status', 'killed_by', 'kind', 'started', 'ended')}}
            tlog = os.path.join(out, f'{did}-{name}.txt'); env_d = env_for(subject, 'rerun-' + did)
            dsc = os.path.join(ROOT, 'scratch', subject, 'q-' + did)
            try:
                if not built:
                    copy_base(subject, ctl)
                    if subject == 'foresight':
                        e2, why = equiv_host(os.path.join(out, '_original'))
                        if not e2: res['status'] = 'no host digests for S6: ' + why; return 1
                        shutil.copy(e2, os.path.join(ctl, 'build', 'equiv-host.txt'))
                    if build(subject, ctl, os.path.join(out, 'original-build.log'), env_c):
                        res['status'] = 'the unchanged copy did not build'; return 1
                    built = True
                copy_base(subject, dsc)
                if apply(dsc, os.path.join(d, 'defect.patch')).returncode: res['status'] = 'does-not-apply'; return 1
                if subject == 'foresight':
                    e2, why = equiv_host(d)
                    if not e2: res['status'] = 'no host digests for S6: ' + why; return 1
                    shutil.copy(e2, os.path.join(dsc, 'build', 'equiv-host.txt')); res['equiv_host'] = why
                if build(subject, dsc, os.path.join(out, f'{did}-build.log'), env_d):
                    res['status'] = 'build-failure'; return 1
                if name not in target_tests(dsc): raise SystemExit(f'{name}: not one of the target tests')
                for i in range(2):
                    for kind, tree, env in (('control', ctl, env_c), ('defect', dsc, env_d)):
                        busy = other_vm_running(subject)
                        rc, dt = run_one_test(name, tree, tlog, env, deadline)
                        busy = busy or other_vm_running(subject)
                        res['runs'].append({'kind': kind, 'status': rc, 'seconds': round(dt, 1), 'ended': stamp(), 'other_vm_running': busy})
                        print(f'rerun: {did} {name} {kind} run {i + 1} of 2: ' + ('pass' if rc == 0 else f'FAIL (status {rc})')
                              + (' (the other VM was running)' if busy else ''), flush=True)
                c = [r['status'] for r in res['runs'] if r['kind'] == 'control']; f = [r['status'] for r in res['runs'] if r['kind'] == 'defect']
                res['status'] = ('control-fails' if any(c) else 'killed again' if all(f) else 'not killed again' if not any(f) else 'mixed')
                print(f'rerun: {did} {name}: {res["status"]}', flush=True)
            except Environment as x:
                res['status'] = f'environment: {x}'; raise
            except NightEnds:
                res['status'] = 'the window ended'; raise
            finally:
                res['ended'] = stamp()
                json.dump(res, open(os.path.join(out, f'{did}-{name}.json'), 'w'), indent=1)
                shutil.rmtree(dsc, ignore_errors=True)
    finally:
        shutil.rmtree(ctl, ignore_errors=True)
    return 0

def main():
    a = sys.argv[1:]; subject = a.pop(0)
    if not night():
        raise SystemExit('VM runs only inside the window (SABOTEUR_WINDOW; 23:00 to 07:40 IST by night), until 5 December 07:40 IST')
    deadline = night_end()                        # never past the window's work end (07:25 IST by night), with or without --deadline
    if '--deadline' in a: i = a.index('--deadline'); deadline = min(deadline, float(a[i + 1])); del a[i:i + 2]
    test_mode = '--test' in a
    if '--rerun' in a:
        if '--out' not in a: raise SystemExit('--rerun needs --out <dir>')
        out = a[a.index('--out') + 1]
        try:
            rc = rerun(subject, [x for x in a if '@' in x], deadline, out)
        except NightEnds:
            print('the night ends: stopping', flush=True); return
        except Environment as e:
            print(f'rerun: environment ({e}); the VM needs a reboot', flush=True); sys.exit(3)
        sys.exit(rc)
    if '--repeat' in a:
        try:
            rc = repeat(subject, [x for x in a if not x.startswith('--')], deadline)
        except NightEnds:
            print('the night ends: stopping', flush=True); return
        except Environment as e:
            print(f'repeat: environment ({e}); the VM needs a reboot', flush=True); sys.exit(3)
        sys.exit(rc)
    image_booted = '--image-booted' in a          # night.sh booted the VM from this defect's own image
    dirs = [x for x in a if not x.startswith('--')]
    if '--original' in a:
        d = os.path.join(ROOT, 'runs', subject, 'original', time.strftime('target-%Y%m%dT%H%M', time.gmtime()), '_original')
        os.makedirs(d, exist_ok=True); dirs = [d]
    else:
        dirs = [d for d in dirs if counts(d)]
    for d in dirs:
        if switch_on(subject):                                        # decision 11: after the current defect
            print(f'paused: build/pause-{subject} exists: stopping before {os.path.basename(os.path.normpath(d))}', flush=True); sys.exit(5)
        wait_for_main_vm(os.path.basename(os.path.normpath(d)))       # decision 6
        if not night() or (deadline and time.time() > deadline - 300):
            print('the night ends: stopping', flush=True); return
        if not test_mode and os.path.exists(os.path.join(d, 'target-result.json')):
            if not (image_booted and json.load(open(os.path.join(d, 'target-result.json')))['status'] == 'image-defect-pending'): continue
        try:
            if test_mode:
                r = one_test(subject, d, deadline)
                print(f'{r["defect"]}: test {r.get("verdict")} {r.get("detail", "")}', flush=True)
            else:
                r = one(subject, d, deadline, image_booted)
                print(f'{r["defect"]}: {r["status"]} {r.get("killed_by", "")} {r.get("detail", "")}', flush=True)
        except NightEnds:
            print('the night ends: stopping', flush=True); return
        except Environment as e:
            print(f'{os.path.basename(d)}: environment ({e}); the VM needs a reboot', flush=True)
            sys.exit(3)

if __name__ == '__main__':
    main()
