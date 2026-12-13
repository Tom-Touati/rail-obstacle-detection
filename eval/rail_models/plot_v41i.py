"""k_v41i picture: confidence over range (workers r3/r1, tripod r0, switch echo r2), v38i vs v41i; frames with v41i camera-only rows marked
at their ground row v = v_h + F / Z (calibration F = 10572 px m, v_h = 355.3); timing bar. python plot_v41i.py K_DATA FRAMES OUT.jpg"""
import csv, sys, os, collections, json
import numpy as np, cv2, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
K, FR, OUT = sys.argv[1:4]
def load(n): return [dict(r, range_m=float(r['range_m']), confidence=float(r['confidence']), time_ms=int(r['time_ms'])) for r in csv.DictReader(open(os.path.join(K, n), encoding='utf-8'))]
D = {'v38i': load('v38i.csv'), 'v41i': load('v41i.csv'), 'v41i+fix': load('v41i_fix.csv')}
fig = plt.figure(figsize=(20, 13)); things = [('r3', 'near worker'), ('r1', 'far worker'), ('r0', 'tripod'), ('r2', 'switch-2 echo (false)')]
summ = {}
for k, (i, lab) in enumerate(things):
    ax = fig.add_subplot(3, 4, k + 1)
    for n, c in (('v38i', '#1f77b4'), ('v41i', '#d62728')):
        rr = [r for r in D[n] if r['object_id'] == i]; ax.plot([r['range_m'] for r in rr], [r['confidence'] for r in rr], '.', ms=3, color=c, label=n)
        pr = [r['range_m'] for r in rr if r['class'] == 'person']
        summ[(n, i)] = dict(first_person=round(max(pr)) if pr else None, peak=round(max(r['confidence'] for r in rr), 2), s30=round(0.2 * sum(r['confidence'] >= .3 for r in rr), 1),
                            classes=dict(collections.Counter(r['class'] for r in rr)))
    ax.axhline(0.3, ls=':', c='k'); ax.set_xlim(1050, 0); ax.set_title(lab + ' (' + i + ')'); ax.set_xlabel('range m'); ax.set_ylabel('confidence'); ax.legend(fontsize=8)
ax = fig.add_subplot(3, 4, 5)
for n, c in (('v41i', '#d62728'), ('v41i+fix', '#2ca02c')):
    co = [r for r in D[n] if 'radar' not in r['sources']]; ax.scatter([(r['time_ms'] - 1791375164981) / 1000 for r in co], [r['range_m'] for r in co], s=[4 + 20 * r['confidence'] for r in co], c=c, label=n + ' camera-only rows', alpha=.6)
ax.axhspan(45, 125, color='orange', alpha=.15); ax.axhline(28, ls=':', c='k'); ax.set_xlabel('ride s'); ax.set_ylabel('range m'); ax.set_ylim(0, 140); ax.legend(fontsize=8); ax.set_title('camera-only rows (v38i: none); band 45-125 m')
co = collections.defaultdict(list); [co[r['time_ms']].append(r) for r in D['v41i'] if 'radar' not in r['sources'] and r['confidence'] >= .3]
ts = sorted(co); pick = [ts[int(len(ts) * f)] for f in (.1, .35, .6, .85)] if ts else []
files = sorted(os.listdir(FR)); ft = {int(f.split('_')[1].split('.')[0]): f for f in files}
for k, t in enumerate(pick[:6]):
    ax = fig.add_subplot(3, 4, 6 + k); f = ft[min(ft, key=lambda x: abs(x - t))]; im = cv2.imread(os.path.join(FR, f))[:, :, ::-1].copy()
    for r in co[t]:
        if r['range_m'] < 28: cv2.putText(im, '%s %.0f m (below image)' % (r['object_id'], r['range_m']), (20, 700), 0, 1.2, (255, 255, 0), 3); continue
        v = int(355.3 + 10572 / r['range_m']); cv2.line(im, (420, v), (920, v), (255, 0, 0), 3); cv2.putText(im, '%s %.0f m %.2f' % (r['object_id'], r['range_m'], r['confidence']), (930, v + 10), 0, 1.1, (255, 0, 0), 3)
    ax.imshow(im); ax.set_title('v41i camera-only rows, %s' % f, fontsize=9); ax.axis('off')
ax = fig.add_subplot(3, 1, 3)
segs = [('v38i live (Mapillary)', 289.1, 466.6), ('v41i live (RailSem19 + Mapillary far crop)', 163.5, 360.7)]
for k, (n, s, t) in enumerate(segs):
    ax.barh(k, s, color='#9467bd'); ax.barh(k, t - s, left=s, color='#bbbbbb'); ax.text(t + 5, k, '%s: segmenter %.0f ms, on_frame median %.0f ms' % (n, s, t), va='center')
ax.barh(2, 157.6, color='#9467bd'); ax.text(165, 2, 'RailSem19 segmenter alone, quiet T4: 158 ms (Mapillary alone, earlier quiet run: 263 ms)', va='center')
ax.set_yticks([]); ax.set_xlim(0, 900); ax.set_xlabel('ms per frame (purple = whole-frame segmenter; grey = rest incl. far crop). Live medians from side logs; v41i run with CPU load ~3/4 cores from another job, GPU otherwise free')
plt.tight_layout(); plt.savefig(OUT, dpi=70); json.dump({'%s|%s' % k: v for k, v in summ.items()}, open(os.path.join(K, 'summary.json'), 'w', encoding='utf-8'), indent=1); print(json.dumps({'%s|%s' % k: {a: b for a, b in v.items() if a != 'classes'} for k, v in summ.items()}))
