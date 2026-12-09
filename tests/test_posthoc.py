"""Known answer for the post hoc verdict of the vision comparison: every failed check is listed."""
from _util import load, check


def test_posthoc_lists_every_failed_check():
    PH = load('posthoc')
    v = PH.verdict({'P1': {'ok': True}, 'P2': {'ok': False}, 'P3': {'ok': False}})
    check(v.startswith('FAIL') and 'P2' in v and 'P3' in v, f'P1 ok, P2/P3 failed -> {v!r} must list P2 and P3')
    check(PH.verdict({'P1': {'ok': True}, 'P2': {'ok': False}, 'P3': {'ok': True}}) == 'PASS', 'P1 and P3 ok must PASS')
    check(PH.verdict({'P1': {'ok': False}, 'P2': {'ok': True}, 'P3': {'ok': True}}) == 'PROVISIONAL (P2 only)', 'P2 only')
    check(PH.verdict({'V1': True, 'V2': False, 'V3': True}) == 'FAIL (V2)', 'VLM verdict lists V2')
