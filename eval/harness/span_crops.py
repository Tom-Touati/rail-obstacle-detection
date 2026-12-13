"""Crops of OUR track at each detected switch span's location, for the dino.txt check (filled_text.py).
Location = the peak rule's location, or the jump rule's start + 5 m. Picture = the one that sees the location at a range in 30-120 m closest to
50 m; axis column from that picture's span_d0 log (followed band centre, same fit as area40.py). Crop = a square 8 m wide (+-4 m around our axis)
whose lower third holds the location; 224 px.
python span_crops.py <spans json (list of {pk, start, end, loc, key})> <span_d0 dir> <package dir> <out dir>"""
import json, sys, os, numpy as np, cv2
SP, LD, PD, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); spans = json.load(open(SP, encoding='utf-8')); meta = []
for pkn in sorted(set(s['pk'] for s in spans)):
    pk = json.load(open(os.path.join(PD, pkn + '.json'), encoding='utf-8')); g = pk.get('geometry') or {}
    FH = g.get('F_TIMES_H', 10572.0); FP = g.get('F_PX', 4655.0); fr = {f['i']: f for f in pk['frames']}
    L = [json.loads(l) for l in open(os.path.join(LD, 'span_d0_%s.jsonl' % pkn), encoding='utf-8')]
    for s in [s for s in spans if s['pk'] == pkn]:
        x = s['loc'] if s.get('loc') is not None else s['start'] + 5.0
        c = [(abs((x - e['odo']) - 50.0), e) for e in L if 30.0 <= x - e['odo'] <= 120.0]
        c = [(d, e) for d, e in c if len([r for r in e['prof'] if len(r) >= 7 and r[0] <= 120]) >= 5]
        if not c: meta.append(dict(s, file=None)); continue
        _, e = min(c, key=lambda t: t[0]); z = x - e['odo']; vh = e['vh']
        rows = [r for r in e['prof'] if len(r) >= 7 and r[0] <= 120]
        v = np.array([vh + FH / r[0] for r in rows]); cc = np.array([r[6] for r in rows]); p = np.polyfit(v, cc, 2 if len(rows) >= 10 else 1)
        vz = vh + FH / z; uz = float(np.polyval(p, vz)); ppm = FP / z; side = max(48.0, 8.0 * ppm)
        img = cv2.imread(fr[e['i']]['img']); x0, y0 = uz - side / 2, vz - side * 2 / 3
        M = np.array([[224.0 / side, 0, -x0 * 224.0 / side], [0, 224.0 / side, -y0 * 224.0 / side]])
        crop = cv2.warpAffine(img, M, (224, 224), flags=cv2.INTER_CUBIC if side < 224 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
        fn = '%s_%04d.png' % (pkn, int(x)); cv2.imwrite(os.path.join(OUT, fn), crop)
        meta.append(dict(s, file=fn, frame=e['i'], range=round(z, 1), side=round(side)))
json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8'), indent=1)
print(len(meta), 'spans,', sum(m['file'] is not None for m in meta), 'crops')
