"""Shared helpers for the known-answer tests (#170). Plain Python + numpy, no test framework.

A module under test is loaded from its normal path, or from the path in env TESTS_MUT_<KEY> when tests/mutations.py
puts a historical bug back (the patched copy sits next to the original, so its relative imports and paths still work).
"""
import importlib.util, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = {'radar_faults': 'eval/radar_faults.py', 'moving_radar_check': 'eval/moving_radar_check.py',
           'own_eval': 'eval/own_eval.py', 'posthoc': 'eval/vision_compare/posthoc_no_latency.py'}
SCRATCH = os.path.join(ROOT, 'runs', 'tests', 'I170', 'scratch')   # runs/ is git-ignored (a junction in the worktree)


def path_of(key):
    return os.environ.get('TESTS_MUT_' + key.upper()) or os.path.join(ROOT, TARGETS[key])


def load(key):
    p = path_of(key)
    sys.path.insert(0, os.path.dirname(p))
    spec = importlib.util.spec_from_file_location('t_' + key, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)
