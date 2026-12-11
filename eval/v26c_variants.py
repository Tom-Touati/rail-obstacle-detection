"""v26c test material: 12 short packages (34 frames), one or two objects pasted into ride frames, the second 2-15 m behind the first, feet visible or hidden.
Persons, drum and barrier stand on the BALLAST plane here (the scenes' tool puts everything on the rail-top plane, 4 % too far for the solution); the beam lies on the rails.
    python eval/v26c_variants.py OUTDIR      then segment: eval/v26c_segment.py"""
import csv, json, os, shutil, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inject_synth as IS
import inject_synth2 as I2
import label_crops as LC
import synth_objects as SO

FOOT = LC.cal['f_times_h_four_foot_ballast']['value'] - LC.cal['f_times_h']['value']
Z0, N = 140.0, 34
# name, half, first frame, front (kind, lat), rear (kind, lat, metres behind, feet visible), radar on
V = [('D1', 'DEV', 268, ('barrier', 0.0), ('person_a', 0.0, 5, False), 'FR'), ('D2', 'DEV', 150, ('drum', -.5), ('person_b', .5, 8, True), 'F'), ('D3', 'DEV', 270, ('person_a', .1), None, 'F'),
     ('D4', 'DEV', 200, ('drum', 0.0), ('person_a', .1, 2, False), 'FR'), ('D5', 'DEV', 265, ('person_a', -.5), ('person_b', .5, 12, True), 'F'), ('D6', 'DEV', 120, ('beam', 0.0), ('person_a', 0.0, 6, True), 'R'),
     ('C1', 'CHECK', 262, ('barrier', .1), ('person_b', -.1, 12, False), 'FR'), ('C2', 'CHECK', 180, ('drum', .5), ('person_a', -.5, 4, True), 'F'), ('C3', 'CHECK', 266, ('person_b', 0.0), None, 'F'),
     ('C4', 'CHECK', 230, ('person_a', .55), ('drum', -.5, 10, True), 'F'), ('C5', 'CHECK', 100, ('drum', .1), ('person_b', .1, 15, False), 'FR'), ('C6', 'CHECK', 272, ('person_b', -.5), ('person_a', .5, 3, True), 'F')]


def main(out):
    lib = SO.library(); lib['beam'] = dict(img=SO.beam(), height_m=.15, radar='T4', cls='obstacle'); src = I2.source_tracks()
    for name, half, i0, fr, re, rad in V:
        odo = LC.ride.at(LC.frames[i0][1] - LC.LAT_MS)['odo']; s = round(odo + Z0, 1)
        ob = [dict(name='front', kind=fr[0], lat=fr[1], s=s, feet=True)] + ([dict(name='rear', kind=re[0], lat=re[1], s=s + re[2], feet=re[3])] if re else [])
        d = os.path.join(out, name); os.makedirs(d + '/frames', exist_ok=True); t0, t1 = LC.frames[i0][1], LC.frames[i0 + N - 1][1]
        with open(d + '/frames.csv', 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['index', 'time_ms', 'file'])
            for i in range(i0, i0 + N):
                img = cv2.imread(os.path.join(IS.PKG, LC.frames[i][2]))
                for o in sorted(ob, key=lambda o: -o['s']):
                    p = IS.place(i, o['s'], o['lat'])
                    if p:
                        dv = 0.0 if o['kind'] == 'beam' else FOOT / p['Z']; IS.paste(img, lib[o['kind']]['img'], p['u'], p['v'] + dv, IS.F * lib[o['kind']]['height_m'] / p['Z'])
                IS.write_jpg(f'{d}/frames/{IS.stem(i)}.jpg', img); w.writerow([i, LC.frames[i][1], f'frames/{IS.stem(i)}.jpg'])
        with open(os.path.join(IS.PKG, 'ins.csv'), newline='') as fi, open(d + '/ins.csv', 'w', newline='') as fo:
            r = csv.reader(fi); w = csv.writer(fo); w.writerow(next(r)); [w.writerow(x) for x in r if t0 - 6000 <= int(x[0]) <= t1 + 1]
        reps = [x for x in json.load(open(os.path.join(IS.PKG, 'radar.json'))) if t0 - 6000 <= x['time_ms'] <= t1 + 1]
        for k, o in enumerate(ob):
            if 'FR'[k] in rad: I2.transplant(reps, src[I2.TID['T3']], 80 + k, o['s'])
        json.dump(reps, open(d + '/radar.json', 'w')); json.dump(dict(objects=ob, half=half, radar=rad, first=i0), open(d + '/truth.json', 'w'), indent=1); print(name, half, i0, [(o['name'], o['kind'], o['s'], o['feet']) for o in ob])


if __name__ == '__main__':
    main(sys.argv[1])
