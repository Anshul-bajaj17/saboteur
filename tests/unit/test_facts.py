"""U5: the test writer's build-and-run facts come from the subject's own Makefile and test tree (PLAN.md 2), read
when the facts are made (`python -m saboteur facts <subject>`), not from hand-written prose: in the feasibility study
the prose named a client at the wrong path (demo/counter/counter_client.c, D13 notes). A tree without a facts file
(the feasibility study's) keeps the prose it was run with, so its saved requests still replay."""
import pathlib
import json, os, shutil, sys, tempfile, unittest
from unittest import mock
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
from saboteur import facts as F
from saboteur import cli

MAKEFILE = r'''QCC := /nonexistent/qcc
QCFLAGS := -std=c11 -Werror
HOSTCC ?= gcc
T := build/x86_64
H := build/host
LIB := $(T)/libsvc.a
BINS := $(T)/proxy $(T)/svc $(T)/counter_client $(T)/edge_client $(T)/new_probe
.PHONY: all host-test
all: $(BINS) $(LIB)
$(T) $(T)/obj $(H):
	mkdir -p $@
$(T)/obj/lib.o: src/lib/lib.c | $(T)/obj
	$(QCC) $(QCFLAGS) -c -o $@ $<
$(LIB): $(T)/obj/lib.o
	ar rcs $@ $^
$(T)/proxy: src/proxy/main.c src/proxy/voter.c | $(T)
	$(QCC) $(QCFLAGS) -o $@ src/proxy/main.c src/proxy/voter.c
$(T)/svc: demo/svc.c $(LIB) | $(T)
	$(QCC) $(QCFLAGS) -o $@ demo/svc.c $(LIB)
$(T)/counter_client: demo/counter/counter_client.c | $(T)
	$(QCC) $(QCFLAGS) -o $@ $<
$(T)/%: tests/clients/%.c | $(T)
	$(QCC) $(QCFLAGS) -o $@ $<
$(H)/test_vote: tests/host/test_vote.c src/core/vote.c | $(H)
	$(HOSTCC) -o $@ tests/host/test_vote.c src/core/vote.c
$(H)/test_fsm: tests/host/test_fsm.c src/core/fsm.c | $(H)
	$(HOSTCC) -o $@ tests/host/test_fsm.c src/core/fsm.c
host-test: $(H)/test_vote $(H)/test_fsm
	$(H)/test_vote
	$(H)/test_fsm
	python3 tests/host/test_newest.py
'''
RUN_ALL = '#!/bin/sh\nTESTS=${*:-"s01_no_faults s02_kill_one s36_ping_magic"}\n'

class Tree(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        for p in ('src/proxy/main.c', 'src/proxy/voter.c', 'src/lib/lib.c', 'demo/svc.c', 'demo/counter/counter_client.c',
                  'tests/clients/edge_client.c', 'tests/clients/new_probe.c', 'tests/host/test_vote.c',
                  'tests/host/test_fsm.c', 'src/core/vote.c', 'src/core/fsm.c', 'tests/host/test_newest.py',
                  'tests/target/lib.sh', 'tests/target/s01_no_faults.sh', 'tests/target/s02_kill_one.sh',
                  'tests/target/s36_ping_magic.sh', 'tests/target/soak.sh'):
            os.makedirs(os.path.join(self.t, os.path.dirname(p)), exist_ok=True); pathlib.Path(os.path.join(self.t, p)).write_text('x\n')
        pathlib.Path(os.path.join(self.t, 'Makefile')).write_text(MAKEFILE)
        pathlib.Path(os.path.join(self.t, 'tests/target/run_all.sh')).write_text(RUN_ALL)

    def tearDown(self):
        shutil.rmtree(self.t)

class FromTheMakefile(Tree):
    def test_every_program_all_builds_with_its_sources(self):
        f = F.facts_of(self.t)
        tp = f['target_programs']
        self.assertEqual(set(tp), {'build/x86_64/proxy', 'build/x86_64/svc', 'build/x86_64/counter_client',
                                   'build/x86_64/edge_client', 'build/x86_64/new_probe'})
        self.assertEqual(tp['build/x86_64/proxy'], ['src/proxy/main.c', 'src/proxy/voter.c'])
        self.assertEqual(tp['build/x86_64/counter_client'], ['demo/counter/counter_client.c'])   # where it really is
        self.assertEqual(tp['build/x86_64/new_probe'], ['tests/clients/new_probe.c'])            # a client the prose never knew
        self.assertIn('src/lib/lib.c', tp['build/x86_64/svc'])                                   # through the library

    def test_host_programs_and_the_host_test_commands(self):
        f = F.facts_of(self.t)
        self.assertEqual(f['host_programs'], {'build/host/test_vote': ['tests/host/test_vote.c', 'src/core/vote.c'],
                                              'build/host/test_fsm': ['tests/host/test_fsm.c', 'src/core/fsm.c']})
        self.assertEqual(f['host_test_commands'], [['build/host/test_vote'], ['build/host/test_fsm'],
                                                   ['python3', 'tests/host/test_newest.py']])

    def test_target_tests_from_run_all_and_the_tree(self):
        f = F.facts_of(self.t)
        self.assertEqual(f['target_tests'], ['s01_no_faults', 's02_kill_one', 's36_ping_magic'])
        self.assertEqual(f['used_numbers'], ['01', '02', '36'])

    def test_the_text_names_what_the_makefile_builds_and_nothing_else(self):
        txt = F.how_to_run('qnx-tmr-proxy', F.facts_of(self.t))
        for s in ('demo/counter/counter_client.c', 'tests/clients/edge_client.c', 'tests/clients/new_probe.c',
                  'build/host/test_vote', 'build/host/test_fsm', 's36'):
            self.assertIn(s, txt)
        self.assertNotIn('ctl_client', txt)            # not in this Makefile
        self.assertNotIn('policy_probe', txt)
        self.assertIn('["scripts/run_target_tests.sh", "sNN_name"]', txt)
        self.assertIn('no new C file under tests/ is built', txt)

class Choice(Tree):
    def test_a_tree_with_facts_uses_them_and_one_without_keeps_its_prose(self):
        root = tempfile.mkdtemp()
        try:
            with mock.patch.object(cli, 'ROOT', root), mock.patch.object(F, 'ROOT', root):
                self.assertEqual(cli.how_to_run_for('qnx-tmr-proxy'), cli.HOW_TO_RUN['qnx-tmr-proxy'])
                F.write_facts('qnx-tmr-proxy', self.t, check_harness=False)
                got = cli.how_to_run_for('qnx-tmr-proxy')
                self.assertNotEqual(got, cli.HOW_TO_RUN['qnx-tmr-proxy'])
                self.assertIn('tests/clients/new_probe.c', got)
                self.assertTrue(os.path.exists(os.path.join(root, 'subjects', 'facts', 'qnx-tmr-proxy.json')))
        finally:
            shutil.rmtree(root)

    def test_the_harness_lists_must_match_the_makefile(self):
        # tools/subjects.py's host targets are what the host stage builds: a Makefile that builds others is refused
        root = tempfile.mkdtemp()
        try:
            with mock.patch.object(F, 'ROOT', root):
                with self.assertRaises(F.FactsMismatch) as e:
                    F.write_facts('qnx-tmr-proxy', self.t)
                self.assertIn('test_digest', str(e.exception))     # in tools/subjects.py, not in this Makefile
                self.assertFalse(os.path.exists(os.path.join(root, 'subjects', 'facts', 'qnx-tmr-proxy.json')))
        finally:
            shutil.rmtree(root)

if __name__ == '__main__':
    unittest.main()
