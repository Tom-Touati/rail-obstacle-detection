"""Compare eval30.json files (ride part and, where present, external part) of v38e and the conf-dips variants.
    python eval/dips/e30_cmp.py name=path/eval30.json ..."""
import json, sys
for a in sys.argv[1:]:
    n, p = a.split('=', 1); d = json.load(open(p, encoding='utf-8')); r = d['ride']; h = [x for x in r['headline'] if x['x'] == 1.0][0]
    fa = r['false_alarms']; sw2 = r['places'].get('switch-2 echo', {}); f = d.get('findings', [])
    sev = {s: sum(1 for x in f if x[0] == s) for s in ('blocker', 'major', 'minor')}
    print(n, f"thr1x {r['thr_1x']} near/far classified {h['near_classified']:.0f}/{h['far_classified']:.0f} detected@1x {h['near_detected']:.0f}/{h['far_detected']:.0f}",
          f"@0.30 detected {r['at_0.30']['near_detected']:.0f}/{r['at_0.30']['far_detected']:.0f}", 'switches s@0.3', fa['0.3']['switches']['seconds'], 's@0.5', fa.get('0.5', {}).get('switches', {}).get('seconds'),
          'sw2 peak', sw2.get('peak'), 'findings', sev, 'board:', d.get('board_line', '')[:400])
