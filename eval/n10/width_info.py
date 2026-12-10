"""N10: does the rail-width cue say anything about an object? Same frame, same place, with and without the pasted object (DEV scenes A, F, C, H against the
unchanged frame of the recording they were made from; only places at s < 1000 m, so none of the ride's own objects).   python eval/n10/width_info.py <package root>"""
import csv, json, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); sys.path.insert(0, ROOT + '/solution_n10'); os.environ['PERCEPTION_DEV'] = '1'
import params as P  # noqa: E402
from camera import FrameView, CachedSegmenter  # noqa: E402
from confidence import TABLE, tier_of, cue_cells  # noqa: E402
from tracking import Ego  # noqa: E402
B = sys.argv[1]; S = dict(A=(600, 820), F=(766.9, 593.5, 479., 677.9), C=(560, 760), H=(560, 680, 800)); ride = CachedSegmenter(B + '/ride/seg'); ALL = {}
S2 = dict(A=(500, 910), F=(400, 900), C=(460, 660, 860), H=(460, 620, 740, 900))      # control: places without an object in the same scenes
for name, sc, places in [('object', k, v) for k, v in S.items()] + [('control', k, v) for k, v in S2.items()]:
    H = ALL.setdefault(name, {})
    pk = f'{B}/synth/scen{sc}'; ego = Ego(); [ego.add(r) for r in csv.DictReader(open(pk + '/ins.csv'))]; seg = CachedSegmenter(pk + '/seg')
    for r in list(csv.DictReader(open(pk + '/frames.csv')))[::3]:
        t = int(r['time_ms']) - P.FRAME_LATENCY_MS; fr = dict(index=int(r['index']), time_ms=int(r['time_ms'])); vh = P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * ego.pitch_at(t); V = [FrameView(*s(fr), vh) for s in (seg, ride)]
        for s in places:
            Z = s - ego.odo_at(t)
            if not 60 < Z < 800: continue
            c = [v.cues(Z) for v in V]
            if None in c: continue
            w = [cue_cells(x)[2] for x in c]; k = tier_of(c[0]['hp']); H.setdefault(k, []).append((w[0], w[1], TABLE['width'][k][w[0]], TABLE['width'][k][w[1]]))
for name, H in ALL.items():
    print('\n' + {'object': 'Place of a pasted object:', 'control': 'Control, no object at the place (the scene was only saved and segmented again):'}[name] + '\n')
    print('| person px | range m | pairs | cell changes with the object % | cells with object (na / normal / wide / very wide) % | without | table points per frame with | without |\n|---|---|---|---|---|---|---|---|')
    for k, q in sorted(H.items()):
        e = TABLE['tiers'] + [99]; i = int(k); n = len(q); f = lambda j: ' / '.join(f"{100 * sum(x[j] == c for x in q) / n:.0f}" for c in ('na', 'normal', 'wide', 'very_wide'))
        print(f"| {e[i]:.0f}-{e[i + 1]:.0f} | {7913 / e[i + 1]:.0f}-{7913 / max(e[i], 1):.0f} | {n} | {100 * np.mean([x[0] != x[1] for x in q]):.0f} | {f(0)} | {f(1)} | {np.mean([x[2] for x in q]):+.3f} | {np.mean([x[3] for x in q]):+.3f} |")
