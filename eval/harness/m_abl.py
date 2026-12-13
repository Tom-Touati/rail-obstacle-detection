"""v41j metrics (14 Dec): one line per ablation from its ride eval30.json (+ its rows for camera-only rows and wrong 'person').
    python m_abl.py OUT.json NAME=eval30.json[@rows_dir] ...
Columns: near / far worker first alarm at 0.30 and lasting 'person' at the version's own fixed-false-alarm threshold (eval30 headline 1x), that threshold,
lasting detection at 1x; false-alarm events at 0.30 (switches / nothing / all); tripod lasting at 1x; camera-only rows (sources without radar) and those
at >= 0.30; rows named 'person' on no worker (wrong 'person'); harness on_frame median (ms, stored whole-frame masks: the segmenter is NOT included)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import load, save, package
import eval30 as E

if __name__ == '__main__':
    out = {}; pk = package('ride'); F = pk['frames']
    for a in sys.argv[2:]:
        k, v = a.split('='); jp, rd = (v.split('@') + [None])[:2]; J = load(jp); rd = rd or os.path.join(E.STORE, 'rows', J['key']); R = J['ride']; h = R['headline'][1]; t = R['things']; fa = R['false_alarms']['0.3']
        o = dict(near_alarm=t['person_near']['detection']['0.30']['first_m'], far_alarm=t['person_far']['detection']['0.30']['first_m'], near_person=h['near_classified'], far_person=h['far_classified'], thr=h['thr'],
                 near_det_1x=h['near_detected'], far_det_1x=h['far_detected'], fa_events=[fa['switches']['events'], fa['nothing']['events'], fa['all']['events']], fa_s_per_min=fa['all']['s_per_min'],
                 tripod_1x=t['tripod']['detection']['1x']['detected_m'], tripod_030=t['tripod']['detection']['0.30']['detected_m'], ms=(J.get('play_ms') or {}).get('total'))
        if rd:
            rows = load(os.path.join(rd, 'ride.json'))['rows']; co = [r for rr in rows for r in rr if 'radar' not in r['sources']]; o['cam_only_rows'] = len(co); o['cam_only_030'] = sum(r['confidence'] >= 0.3 for r in co)
            wp = 0; import collections; W = collections.defaultdict(collections.Counter)
            for f, rr in zip(F, rows):
                for r in rr:
                    kk = E.kind_of(pk, f, r); W[kk][r['class']] += 1
                    if r['class'] == 'person' and kk not in ('person_near', 'person_far'): wp += 1
            o['words'] = {kk: dict(W[kk]) for kk in ('person_near', 'person_far', 'tripod', 'switch-2 echo', 'switch-1 echo')}
            o['wrong_person_rows'] = wp; o['ms'] = round(sorted(m['total'] for m in load(os.path.join(rd, 'ride.json'))['ms'])[len(rows) // 2], 1)
        out[k] = o; print(k, o)
    save(sys.argv[1], out, indent=1)
