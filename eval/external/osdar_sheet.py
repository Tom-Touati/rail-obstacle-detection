"""Overlay sheet for an OSDaR23 test sequence: the solution's followed rail band (cyan), the annotated ego-track centre
(green), segmenter person pixels (magenta tint), and truth cuboids (yellow = corridor, orange = near, grey = beside /
unknown lateral) with range and the solution's thing/person cue at that range.

    python eval/external/osdar_sheet.py eval/external/osdar23/<seq> [frame index ...]  -> <seq>/sheet.jpg
"""
import json, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osdar_eval as E
import osdar_geom as G


def main(d, idx=None):
    truth = json.load(open(os.path.join(d, 'truth.json'), encoding='utf-8'))
    camera = E.setup(truth)
    frames = truth['frames']
    idx = [int(i) for i in idx] if idx else [0, len(frames) // 2, len(frames) - 1]
    tiles = []
    for i in idx:
        fr = frames[i]; stem = fr['frame'][:-4]
        img = cv2.imread(os.path.join(d, 'frames', fr['frame']))
        lab = cv2.imread(os.path.join(d, 'seg', 'labels', stem + '.png'), cv2.IMREAD_UNCHANGED)
        rail = cv2.imread(os.path.join(d, 'seg', 'rail', stem + '.png'), cv2.IMREAD_UNCHANGED)
        view = camera.FrameView(lab, rail)
        pm = camera._person_lut[lab]
        img[pm] = (0.5 * img[pm] + 0.5 * np.array([255, 0, 255])).astype(np.uint8)
        for v in range(720):
            if np.isfinite(view.centre[v]):
                img[v, int(view.centre[v]) - 1:int(view.centre[v]) + 2] = (255, 255, 0)
        if fr.get('ego_centre'):
            ec = np.array(fr['ego_centre'])
            P3 = np.c_[ec, np.zeros(len(ec))]
            uv, z = G.project(np.array(truth['T_cam']), np.array(truth['K_out']), P3[ec[:, 0] > 5])
            cv2.polylines(img, [uv.astype(np.int32).reshape(-1, 1, 2)], False, (0, 255, 0), 2)
        for o in fr['objects']:
            if not o['in_crop'] or o['type'] in ('track', 'transition', 'switch', 'signal', 'flame', 'smoke', 'catenary_pole'):
                continue
            lat = o['lat_track']
            col = (128, 128, 128) if lat is None or abs(lat) > 2.5 else (0, 255, 255) if abs(lat) <= 1.6 else (0, 140, 255)
            x0, y0, x1, y1 = [int(v) for v in o['bbox']]
            cv2.rectangle(img, (x0, y0), (x1, y1), col, 2)
            c = view.cues(o['X'] - 0.07) if o['X'] > 26 else None
            txt = f"{o['type'][:6]} {o['X']:.0f}m" + ('' if lat is None else f" {lat:+.1f}") + \
                  ('' if c is None else f" t{c['thing']:.1f} p{c['person']:.1f}")
            cv2.putText(img, txt, (max(0, x0), max(12, y0 - 4)), 0, 0.45, col, 1, cv2.LINE_AA)
        cv2.putText(img, f"{truth['sequence']} {stem}", (8, 22), 0, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(cv2.resize(img, (960, 540), interpolation=cv2.INTER_AREA))
    sheet = np.vstack(tiles)
    cv2.imwrite(os.path.join(d, 'sheet.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(os.path.join(d, 'sheet.jpg'))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:] or None)
