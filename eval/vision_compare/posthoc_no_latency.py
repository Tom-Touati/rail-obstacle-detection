"""Post hoc re-reading of the frozen vision-comparison scores with the latency checks (P4, V4) set aside.

Owner request on issue #90 (2026-12-09): latency is secondary, do not drop a model for latency alone.
This script does NOT change score.py or its verdicts. It reads the three score.json files written by the
frozen score.py and applies the same verdict rule without P4 (frame models) or V4 (VLMs):
  frame model: (P1 or P2) and P3   -> PASS if P1 else PROVISIONAL (P2 only), else FAIL
  VLM:         V1 and V2 and V3    -> PASS, else FAIL
Post hoc, not a verdict of the frozen protocol.
Usage: python eval/vision_compare/posthoc_no_latency.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPORTS = [('main', 'results/score.json'),
           ('exclude_pilot_scenes', 'results/exclude_pilot_scenes/score.json'),
           ('include_pilot', 'results/include_pilot/score.json')]


def verdict(r):
    if 'P1' in r:
        if not ((r['P1']['ok'] or r['P2']['ok']) and r['P3']['ok']):
            # list every check not met; when P1 or P2 holds, P3 is the binding one (audit GA2)
            fails = [k for k in ('P1', 'P2', 'P3') if not r[k]['ok']]
            note = '; P3 binding' if (r['P1']['ok'] or r['P2']['ok']) else ''
            return 'FAIL (' + ', '.join(fails) + ' not met' + note + ')'
        return 'PASS' if r['P1']['ok'] else 'PROVISIONAL (P2 only)'
    if 'V1' not in r:
        return 'FAIL (no threshold)'
    fails = [k for k in ('V1', 'V2', 'V3') if not r[k]]
    return 'FAIL (' + ', '.join(fails) + ')' if fails else 'PASS'


def main():
    data = {name: json.load(open(os.path.join(HERE, p), encoding='utf-8'))['pass_marks'] for name, p in REPORTS}
    cands = list(data['main'])
    print('| candidate | ' + ' | '.join(n for n, _ in REPORTS) + ' |')
    print('|---|' + '---|' * len(REPORTS))
    for c in cands:
        print(f'| {c} | ' + ' | '.join(verdict(data[n][c]) for n, _ in REPORTS) + ' |')


if __name__ == '__main__':
    main()
