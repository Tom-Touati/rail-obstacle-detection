"""Draw radar-track ground points (hindsight still-object positions) on full frames for visual checks.
python eval/mark_frames.py out.png 600,700,777   (positions in eval/labels/track_positions.json or built-in)"""
import sys, os, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import label_crops as LC
POS = {"T0": 1220.67, "T1": 1165.06, "T2": 1090.20, "T3": 1140.68, "T4": 931.56}
COL = {"T0": (255, 80, 0), "T1": (0, 0, 255), "T2": (0, 255, 0), "T3": (0, 255, 255), "T4": (255, 0, 255)}
def draw(i, scale=1.0):
    _, t, f = LC.frames[i]
    img = cv2.imread(os.path.join(LC.PKG, f))
    odo = LC.ride.at(t - LC.LAT_MS)['odo']
    for k, s in POS.items():
        R = s - odo
        if R < 5: continue
        uv = LC.project_s(t, R)
        if not uv: continue
        u, v = int(uv[0]), int(uv[1])
        hp = int(LC.cal['f_px']['value'] * 1.7 / R)
        cv2.rectangle(img, (u - max(4, hp // 3), v - hp), (u + max(4, hp // 3), v), COL[k], 2)
        cv2.line(img, (u - 40, v), (u + 40, v), COL[k], 2)
        cv2.putText(img, f'{k} {R:.0f}m', (u + 44, v + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.8, COL[k], 2)
    cv2.putText(img, f'frame {i} odo {odo:.1f}', (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    return img
if __name__ == '__main__':
    idx = [int(x) for x in sys.argv[2].split(',')]
    crop = sys.argv[3] if len(sys.argv) > 3 else None   # y0,y1,x0,x1
    ims = []
    for i in idx:
        im = draw(i)
        if crop:
            y0, y1, x0, x1 = map(int, crop.split(',')); im = im[y0:y1, x0:x1]
        ims.append(im)
    cv2.imwrite(sys.argv[1], np.vstack(ims)); print('wrote', sys.argv[1])
