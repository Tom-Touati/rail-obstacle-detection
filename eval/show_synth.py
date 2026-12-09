"""Visual sheet of the synthetic scenarios: for each pasted object (and the scenA radar phantom), zoomed crops of the
composite frames at several ranges, with the true foot point (cyan box) and what a results file reported there.
    python eval/show_synth.py runs/synth_v13_scenA.csv runs/synth_v13_scenB.csv eval/out/synth_sheet_v13.png
    python eval/show_synth.py --scene scenG runs/suite/v15__scenG.csv eval/out/synth_sheet_scenG.png"""
import csv, json, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import inject_synth as IS

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
TARGETS = [780, 650, 500, 350, 200, 100, 50]
TILE = 200


def rows_by_time(path):
    out = {}
    for r in csv.DictReader(open(path, encoding='utf-8')):
        out.setdefault(int(r['time_ms']), []).append(r)
    return out


def sheet(scen, results, objs):
    rows = rows_by_time(results)
    fr = list(csv.DictReader(open(os.path.join(PKG, 'eval', 'synth', scen, 'frames.csv'), encoding='utf-8')))
    lines = []
    for ob in objs:
        name, s, lat, note = ob[:4]; hm = ob[4] if len(ob) > 4 else 1.75
        geo = {i: IS.place(i, s, lat) for i in range(len(fr))}
        for g in geo.values():
            if g:
                g['hp'] = g['hp'] * hm / 1.75
        tiles = []
        for zt in TARGETS:
            cand = [(abs(g['Z'] - zt), i) for i, g in geo.items() if g and abs(g['Z'] - zt) < 25]
            tile = np.full((TILE + 44, TILE, 3), 40, np.uint8)
            if cand:
                i = min(cand)[1]; g = geo[i]
                img = cv2.imread(os.path.join(PKG, 'eval', 'synth', scen, fr[i]['file']))
                half = int(max(40, 2.2 * g['hp']))
                cx, cy = int(g['u']), int(g['v'] - g['hp'] / 2)
                pad = cv2.copyMakeBorder(img, half, half, half, half, cv2.BORDER_CONSTANT, value=(0, 0, 0))
                crop = pad[cy:cy + 2 * half, cx:cx + 2 * half].copy()
                k = TILE / (2 * half)
                crop = cv2.resize(crop, (TILE, TILE), interpolation=cv2.INTER_NEAREST if k > 2 else cv2.INTER_LINEAR)
                bw = max(3, g['hp'] * 0.45 * k)
                fx, fy = (g['u'] - cx + half) * k, (g['v'] - cy + half) * k
                cv2.rectangle(crop, (int(fx - bw), int(fy - g['hp'] * k)), (int(fx + bw), int(fy)), (255, 255, 0), 1)
                tile[:TILE] = crop
                t = int(fr[i]['time_ms'])
                gate = max(5.0, 0.03 * g['Z'])
                hit = sorted((abs(float(r['range_m']) - g['Z']), r) for r in rows.get(t, [])
                             if abs(float(r['range_m']) - g['Z']) <= gate)
                cv2.putText(tile, f"f{i}  true {g['Z']:.0f} m  {g['hp']:.0f}px", (4, TILE + 16),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (230, 230, 230), 1)
                if hit:
                    r = hit[0][1]; c = float(r['confidence'])
                    col = (0, 220, 0) if r['class'] == 'person' else ((0, 200, 255) if c >= 0.3 else (150, 150, 150))
                    txt = f"{r['object_id']} {r['class']} {c:.2f}"
                else:
                    col, txt = (80, 80, 255), 'not reported'
                cv2.putText(tile, txt, (4, TILE + 36), cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, 1)
            else:
                cv2.putText(tile, f'{zt} m: n/a', (4, TILE // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (150, 150, 150), 1)
            tiles.append(tile)
        head = np.full((26, TILE * len(TARGETS), 3), 20, np.uint8)
        cv2.putText(head, f'{scen} {name}: {note}', (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        lines += [head, np.hstack(tiles)]
    return lines


HEIGHTS = {'person_a': 1.75, 'person_b': 1.75, 'barrier': 1.0, 'tripod': 1.6, 'block': 0.6, 'drum': 0.9}


def main_scene(scen, res, out):
    T = json.load(open(os.path.join(PKG, 'eval', 'synth', scen, 'truth.json'), encoding='utf-8'))
    objs = [(o['name'], o['s'], o['lat'], f"{o['kind']} x{o['scale']} lat {o['lat']:+.1f} m", HEIGHTS[o['kind']] * o['scale'])
            for o in T['objects']]
    for t in T['tracks']:
        if t.get('label'):
            objs.append((t['label']['name'], t['s'], 0.0, 'radar track only, nothing visible', 1.0))
    parts = sheet(scen, res, objs)
    leg = np.full((26, TILE * len(TARGETS), 3), 20, np.uint8)
    cv2.putText(leg, f'{scen}: cyan box = true position and size | text: green person, orange obstacle >=0.3, grey <0.3, '
                'red not reported', (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (220, 220, 220), 1)
    cv2.imwrite(out, np.vstack([leg] + parts)); print('wrote', out)


def main():
    if sys.argv[1] == '--scene':
        return main_scene(*sys.argv[2:5])
    a_res, b_res, out = sys.argv[1:4]
    A = json.load(open(os.path.join(PKG, 'eval', 'synth', 'scenA', 'truth.json')))
    B = json.load(open(os.path.join(PKG, 'eval', 'synth', 'scenB', 'truth.json')))
    oa = {o['name']: o for o in A['objects']}; ob = {o['name']: o for o in B['objects']}
    parts = sheet('scenA', a_res, [
        ('P1', oa['P1']['s'], oa['P1']['lat'], 'visible, normal radar track'),
        ('P2', oa['P2']['s'], oa['P2']['lat'], 'lower 60% hidden, radar stale below 350 m'),
        ('phantom', 700.0, 0.0, 'radar track, nothing in the image')])
    parts += sheet('scenB', b_res, [
        ('P3', ob['P3']['s'], ob['P3']['lat'], 'visible, NO radar (camera-only), colour-shifted'),
        ('P4', ob['P4']['s'], ob['P4']['lat'], 'visible, radar starts only at 250 m')])
    leg = np.full((26, TILE * len(TARGETS), 3), 20, np.uint8)
    cv2.putText(leg, 'cyan box = true position (1.75 m tall) | text: green person, orange obstacle >=0.3, grey <0.3, '
                'red not reported', (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (220, 220, 220), 1)
    cv2.imwrite(out, np.vstack([leg] + parts)); print('wrote', out)


if __name__ == '__main__':
    main()
