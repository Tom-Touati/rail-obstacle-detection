"""Compare the solution's rail-band centre with the rail-head prototype against the annotated OSDaR23 ego track.

    python eval/external/track_follow_eval.py eval/external/osdar23/<seq> [...]
"""
import json, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osdar_eval as E
import track_follow_proto as TF

ZS = (30, 50, 75, 100, 150, 200)


def run(d):
    truth = json.load(open(os.path.join(d, 'truth.json'), encoding='utf-8'))
    camera = E.setup(truth)
    P = camera.P
    res = {Z: dict(old=[], new=[]) for Z in ZS}
    for fr in truth['frames']:
        if not fr.get('ego_centre'):
            continue
        stem = fr['frame'][:-4]
        lab = cv2.imread(os.path.join(d, 'seg', 'labels', stem + '.png'), cv2.IMREAD_UNCHANGED)
        rail = cv2.imread(os.path.join(d, 'seg', 'rail', stem + '.png'), cv2.IMREAD_UNCHANGED)
        gray = cv2.imread(os.path.join(d, 'frames', fr['frame']), cv2.IMREAD_GRAYSCALE)
        view = camera.FrameView(lab, rail)
        new = TF.follow(gray, rail >= 128, P.V_H, P.U_VP, P.CAM_H,
                        k=fr.get('ins_curv') if os.environ.get('TF_NO_INS') is None else None, f_px=P.F_PX, F=P.F_TIMES_H)
        ec = np.array(fr['ego_centre'])
        for Z in ZS:
            if Z > fr['ego_reach_m']:
                continue
            u_true, _ = E.project_ref(truth, Z, float(np.interp(Z, ec[:, 0], ec[:, 1])))
            v = int(round(P.V_H + P.F_TIMES_H / Z))
            if not 0 <= v < 720:
                continue
            for key, cen in (('old', view.centre), ('new', new)):
                e = (cen[v] - u_true) * Z / truth['f_px'] if np.isfinite(cen[v]) else None
                res[Z][key].append(e)
    return truth['sequence'], res


def fmt(es):
    if not es:
        return '      -       '
    ok = [abs(e) for e in es if e is not None]
    good = sum(e is not None and abs(e) <= 0.75 for e in es)
    return f"{good:2d}/{len(es):2d} ok" + (f" med {np.median(ok):4.2f}" if ok else '         ')


if __name__ == '__main__':
    print(f"{'sequence':36s} {'Z':>4s}  {'solution band (|err|<=0.75 m)':28s} {'rail-head prototype':28s}")
    for d in sys.argv[1:]:
        name, res = run(d)
        for Z in ZS:
            if res[Z]['old']:
                print(f"{name[:36]:36s} {Z:4d}  {fmt(res[Z]['old']):28s} {fmt(res[Z]['new']):28s}")
