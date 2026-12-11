"""v26d test scenes: six short scenes, one object each that the radar does NOT see (no echo is added), objects on the ballast plane (beam on the rails). python eval/v26d_scenes.py OUTDIR
Windows 275-449 have the ride's real far radar objects 200-700 m ahead, so v25's far crop and image alignment run live there."""
import csv, json, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inject_synth as IS
import label_crops as LC
import synth_objects as SO
FOOT = LC.cal['f_times_h_four_foot_ballast']['value'] - LC.cal['f_times_h']['value']
V = [('T1', 'beam', 275, 0.0, .15), ('T2', 'box', 320, -.1, None), ('T3', 'pole', 70, .15, 2.0), ('T4', 'gate', 300, 0.0, 1.3), ('T5', 'drum', 160, .2, .9), ('T6', 'barrier', 322, -.2, 1.0)]
N, Z0 = 112, 175.0


def gate(h=260):
    """closed field gate across the track: 4.2 m wide, 1.3 m high, two posts, five rails, thin uprights, grey-green steel"""
    w = int(h * 4.2 / 1.3); a = np.zeros((h, w), np.uint8); t = max(4, h // 26)
    for y in np.linspace(t, h - int(h * .12), 5).astype(int): cv2.line(a, (0, y), (w - 1, y), 255, t)
    for x in np.linspace(t, w - t, 22).astype(int): cv2.line(a, (x, t), (x, h - int(h * .12)), 255, max(2, t // 2))
    for x in (t, w // 2, w - t): cv2.line(a, (x, 0), (x, h - 1), 255, 2 * t)
    im = np.zeros((h, w, 3), np.float32); im[:] = (88, 104, 84); im += np.random.default_rng(4).normal(0, 6, (h, w, 1)); im[:, :, :] *= np.linspace(1.15, .85, h)[:, None, None]
    return np.dstack([np.clip(im, 0, 255).astype(np.uint8), a])


def main(out):
    lib = SO.library(); get = dict(beam=SO.beam, pole=SO.pole, gate=gate); get.update({k: (lambda k=k: lib[k]['img']) for k in ('drum', 'barrier')})
    if hasattr(SO, 'box'): get['box'] = SO.box
    for name, kind, i0, lat, hm in V:
        im = get[kind](); hm = hm or .4; odo = LC.ride.at(LC.frames[i0][1] - LC.LAT_MS)['odo']; s = round(odo + Z0, 1); d = f'{out}/{name}'; os.makedirs(d + '/frames', exist_ok=True); t0, t1 = LC.frames[i0][1], LC.frames[i0 + N - 1][1]
        with open(d + '/frames.csv', 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['index', 'time_ms', 'file'])
            for i in range(i0, i0 + N):
                fr = cv2.imread(os.path.join(IS.PKG, LC.frames[i][2])); p = IS.place(i, s, lat)
                if p: IS.paste(fr, im, p['u'], p['v'] + (0.0 if kind == 'beam' else FOOT / p['Z']), IS.F * hm / p['Z'])
                IS.write_jpg(f'{d}/frames/{IS.stem(i)}.jpg', fr); w.writerow([i, LC.frames[i][1], f'frames/{IS.stem(i)}.jpg'])
        with open(os.path.join(IS.PKG, 'ins.csv'), newline='') as fi, open(d + '/ins.csv', 'w', newline='') as fo:
            r = csv.reader(fi); w = csv.writer(fo); w.writerow(next(r)); [w.writerow(x) for x in r if int(x[0]) <= t1 + 1]                     # the whole ride so far: same odometer as the ride
        json.dump([x for x in json.load(open(os.path.join(IS.PKG, 'radar.json'))) if x['time_ms'] <= t1 + 1], open(d + '/radar.json', 'w'))
        json.dump(dict(objects=[dict(name=f'{name}_{kind}', kind=kind, lat=lat, s=float(s), height_m=hm, rail_plane=kind == 'beam')]), open(d + '/truth.json', 'w'), indent=1); print(name, kind, i0, s, im.shape)


if __name__ == '__main__':
    main(sys.argv[1])
