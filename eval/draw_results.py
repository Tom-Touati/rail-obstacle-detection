"""Visual check: draw a results CSV's rows on frames at their reported range (foot row from the solution's camera
model incl. the INS-pitch horizon; column = followed track centre), with object id, class and confidence.
    python eval/draw_results.py runs/dev.csv out.png 450,520,600,660,700,740 [--seg tools/rails/seg_m2f]"""
import argparse, csv, json, os, sys
import cv2, numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution')); sys.path.insert(0, os.path.dirname(__file__))
import params as P
from tracking import Ego
import fit_cue_llr as FC, label_crops as LC
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('results'); ap.add_argument('out'); ap.add_argument('frames')
    ap.add_argument('--seg', default=os.path.join(PKG, 'tools', 'rails', 'seg_m2f')); ap.add_argument('--crop', default='250,600,300,1000')
    a = ap.parse_args()
    rows = {}
    for r in csv.DictReader(open(a.results)):
        rows.setdefault(int(r['time_ms']), []).append(r)
    ego = Ego()
    for r in csv.DictReader(open(os.path.join(PKG, 'ins.csv'))):
        ego.add({k: (v if k == 'fix_quality' else float(v)) for k, v in r.items()} | {'time_ms': int(r['time_ms'])}) if sys.version_info >= (3, 9) else ego.add(dict({k: (v if k == 'fix_quality' else float(v)) for k, v in r.items()}, time_ms=int(r['time_ms'])))
    y0, y1, x0, x1 = map(int, a.crop.split(','))
    tiles = []
    for i in map(int, a.frames.split(',')):
        _, t, f = LC.frames[i]; stem = os.path.splitext(os.path.basename(f))[0]
        img = cv2.imread(os.path.join(PKG, f))
        v = FC.view_from(a.seg, stem)
        pitch = ego.pitch_at(t - P.FRAME_LATENCY_MS)
        v.v_h = P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pitch
        odo_now, odo_exp = ego.odo_at(t), ego.odo_at(t - P.FRAME_LATENCY_MS)
        for r in rows.get(t, []):
            Z = float(r['range_m']) + (odo_now - odo_exp)
            vv = v.row_of(Z); uu, _ = v.centre_at(vv)
            hp = P.F_PX * 1.7 / Z
            col = (0, 220, 0) if r['class'] == 'person' else ((0, 200, 255) if float(r['confidence']) >= 0.3 else (160, 160, 160))
            if vv < img.shape[0]:
                cv2.rectangle(img, (int(uu - max(4, hp / 3)), int(vv - hp)), (int(uu + max(4, hp / 3)), int(vv)), col, 1)
            txt = f"{r['object_id']} {r['class'][:3]} {float(r['confidence']):.2f} {float(r['range_m']):.0f}m"
            yy = int(min(vv, y1 - 8))
            cv2.putText(img, txt, (int(uu + max(6, hp / 3) + 4), yy), cv2.FONT_HERSHEY_SIMPLEX, 0.42, col, 1)
        cv2.putText(img, f'frame {i}', (x0 + 6, y0 + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        tiles.append(img[y0:y1, x0:x1])
    cv2.imwrite(a.out, np.vstack([np.hstack(tiles[k:k + 2]) for k in range(0, len(tiles), 2)])); print('wrote', a.out)
if __name__ == '__main__':
    main()
