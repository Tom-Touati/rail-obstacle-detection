"""N23 report picture -> runs/night/n23_grid.png.   python eval/n23_grid.py <package> <out.png>"""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from n23_tiles import tile, hz, F
from n23_score import B, G, N, OUT, R, ROT, ZS, odo
z = np.load(os.path.join(OUT, 'run_Sfull.npz')); S = z['H'][:, list(z['Z']).index(170.)]; k = list(ZS).index(170.); p = np.load(os.path.join(OUT, 'people.npy'))
ok = (R[k, :, 2] > .4) & (R[k, :, 2] - R[k, :, 3] > .08) & (R[k, :, 4] == 0); g = np.where(ok, R[k, :, 0], np.nan)
g100 = np.where((R[3, :, 2] > .4) & (R[3, :, 2] - R[3, :, 3] > .08), R[3, :, 0], np.nan)
plt.rcParams.update({'font.size': 17, 'font.family': 'DejaVu Sans'}); t = np.arange(N) / 5.
fig, a = plt.subplots(2, 1, figsize=(16, 10.6), dpi=100, gridspec_kw=dict(height_ratios=[1, 1]))
for x, gg, d in ((a[0], g, 170), (a[1], g100, 100)):
    x.plot(t, gg, '.', color='#222', ms=5, label='measured on the track bed afterwards'); x.plot(t, B[:, 2], color='#e03c3c', lw=2.4, label='INS horizon (v25)')
    x.plot(t, S, color='#1e78dc', lw=2.0, label='new: images + slope'); x.grid(alpha=.3); x.set_ylabel('horizon row'); x.invert_yaxis()
    for s in ('top', 'right'): x.spines[s].set_visible(False)
a[0].set_xlim(0, 148); a[0].set_ylim(372, 326); a[0].set_title('Horizon over the ride, for track 170 m ahead (higher in the plot = higher in the picture)', loc='left', fontsize=18); a[0].axvline(90, color='#888', ls='--'); a[0].text(90.5, 371, 'check part', color='#555', va='bottom')
a[0].legend(loc='upper left', frameon=False, ncol=3, fontsize=16)
a[1].set_xlim(116, 134); a[1].set_ylim(366, 328); a[1].set_title('Worst moment, seconds 116-134, for track 100 m ahead: the jolt is real and the INS horizon smooths it away', loc='left', fontsize=18); a[1].set_xlabel('seconds')
plt.tight_layout(); fig.canvas.draw(); top = np.asarray(fig.canvas.buffer_rgba())[:, :, 2::-1].copy()
def cap(i, txt):
    im = tile(i, 796, 440); e = []
    v = p[(p[:, 0] == i) & (p[:, 1] == 0)]
    if len(v): Z = 1141.96 - odo[i]; e = [v[0, 2] - hz(i, Z, m) - F / Z for m in (0, 1)]
    b = np.full((74, 796, 3), 250, np.uint8); cv2.putText(b, txt, (10, 28), 0, .72, (30, 30, 30), 2, cv2.LINE_AA)
    if e:
        cv2.putText(b, f'INS {e[0]:+.0f} rows', (10, 60), 0, .75, (60, 60, 225), 2, cv2.LINE_AA); cv2.putText(b, f'new {e[1]:+.0f} rows', (230, 60), 0, .75, (210, 120, 20), 2, cv2.LINE_AA); cv2.putText(b, '(foot below expected line)', (450, 60), 0, .65, (90, 90, 90), 1, cv2.LINE_AA)
    return np.vstack([im, b])
M = [(int(x.split(':', 1)[0]), x.split(':', 1)[1]) for x in sys.argv[3].split('|')]; C = [cap(*m) for m in M]; gap = np.full((C[0].shape[0], 8, 3), 250, np.uint8)
key = np.full((44, 1600, 3), 250, np.uint8); cv2.putText(key, 'Dashed = horizon, solid = where the right person\'s feet should be at the radar distance. Red = INS, blue = new.', (10, 30), 0, .78, (30, 30, 30), 2, cv2.LINE_AA)
rows = [top[:, :1600], key] + [np.hstack([C[a], gap, C[a + 1]]) for a in range(0, len(C), 2)]
cv2.imwrite(sys.argv[2], np.vstack(rows), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(os.path.getsize(sys.argv[2]) / 1e6, 'MB')
