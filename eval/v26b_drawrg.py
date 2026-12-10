"""Look at RailGoerl24 frames: python eval/v26b_drawrg.py OUT.png IMGDIR stem[:family] ..."""
import sys
from v26b_draw import *
from v26b_run import single
sets = json.load(open(PKG + '/eval/labels/v26_partB_sets.json')); ob = json.load(open(PKG + '/eval/labels/v26_rg_objects.json'))
truth = {e['stem']: e for e in json.load(open(MAIN + '/eval/external/railgoerl24/truth.json'))}; f = json.load(open(PKG + '/eval/out/cue_refit_geometry.json'))['f_px']


def geom(st):
    if st[:2] in ob['family']:
        g = ob['geometry'][ob['family'][st[:2]]]
        set_geom(F_PX=f, F_TIMES_H=f * g['h'], F_FOOT=f * (g['h'] + .09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp'], BW_SLOPE=P.RAIL_BAND_W / g['h']); return (g['x0'], g['th']), g['k']
    s = truth[st]['scenario']; rg_geom(s); a = sets['anchor'][s]; return (a['x0'], a['th']), 0.0


if __name__ == '__main__':
    T = []
    for st in sys.argv[3:]:
        an, k = geom(st); rail, lab = gray(f'{RGS}/rail/{st}.png'), gray(f'{RGS}/labels/{st}.png'); ax, bl, info = single(rail, lab, an, k)
        p = f'{sys.argv[2]}/{st}.jpg'; img = cv2.resize(cv2.imread(p), (1280, 720)) if os.path.exists(p) else cv2.cvtColor(rail // 2, cv2.COLOR_GRAY2BGR)
        t = overlay(img, ax, bl, rail); e = cv2.morphologyEx((rail >= 128).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3))); t[e > 0] = (0, 0, 255)
        t = t[100:720, 300:980]; cv2.putText(t, st, (5, 20), 0, .6, (0, 255, 255), 2)
        for n, b in enumerate(b for b in bl): cv2.putText(t, f"{b['kind']} {b['z_foot']:.0f}-{b['z_end']:.0f}m w{b['w_m']:.1f} h{b['h_m']:.1f} s{b['score']:.2f}", (5, 40 + 18 * n), 0, .45, (200, 255, 200), 1)
        T.append(t)
    while len(T) % 4: T.append(np.zeros_like(T[0]))
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(T[i:i + 4]) for i in range(0, len(T), 4)]), [cv2.IMWRITE_JPEG_QUALITY, 80])
