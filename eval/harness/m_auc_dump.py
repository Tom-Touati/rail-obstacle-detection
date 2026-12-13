"""v41j metrics (14 Dec): every output row of one version, labelled by what it is on, for the AUC-ROC of the row confidence (m_auc.py reads the dump).
    python m_auc_dump.py OUT.json --ride-csv results.csv --rows-dir <eval30 rows folder> [--ext all|a,b,...]
Ride rows: eval30.kind_of (eval/labels/objects.json via the ride package): a worker -> 'person', the tripod -> 'obstacle'; switch-2 / switch-1 echo,
switch region -> 'empty switch'; motor cover / road bridge -> 'infrastructure'; nothing -> 'nothing'; bystander / misplaced -> left out.
External rows (the eval30 packages' own labels, as eval30.xscore reads them): a row within TOL = max(5 m, 3 %) of a labelled thing is that thing
(upright person -> 'person'; lying person -> 'lying person'; gate -> 'obstacle'; box / bicycle / ladder / branch / wheelchair -> 'small object');
within WIDE of a thing or of a bystander (frame 'people') but not TOL -> left out; else within TOL of a switch echo -> 'empty switch', of a ghost
echo -> 'ghost echo'; else (not within WIDE of anything) -> 'nothing'. Rows nearer than the package's visible track (eval30 zmin) are left out.
Each row: [set, package, frame, id, type, range_m, confidence, class, sources]. Never reads evaluate.py."""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eval30 as E
from common import TOL, WIDE, package, dist, load, save

SMALL = {'box', 'bicycle', 'ladder', 'branch', 'wheelchair'}


def ride_rows(R):
    pk = package('ride'); F = pk['frames']; cls = {o['name']: o['cls'] for o in pk['objects']}; out = []
    for i, (f, rows) in enumerate(zip(F, R)):
        for r in rows:
            k = E.kind_of(pk, f, r)
            if k in cls: t = 'person' if cls[k] == 'person' else 'obstacle'
            elif k in ('switch-2 echo', 'switch-1 echo', 'switch region'): t = 'empty switch'
            elif k in ('motor cover', 'road bridge'): t = 'infrastructure'
            elif k == 'nothing': t = 'nothing'
            else: continue
            out.append(['ride', 'ride', i, r['id'], t, round(r['range_m'], 1), round(r['confidence'], 4), r['class'], r['sources']])
    return out


def ext_rows(pn, R):
    pk = package(pn); F = pk['frames']; g = pk['geometry']; z0 = g['F_FOOT'] / (717.0 - g['V_H']); out = []
    for i in range(min(len(F), len(R))):
        f = F[i]; zmin = z0 if f.get('scale', 1.0) >= 0.9 else 1.15 * z0 / f['scale']; zt = lambda o: o['z'].get(str(i))
        objs = [(o, zt(o)) for o in pk['objects'] if zt(o) is not None]; ech = [(e, zt(e)) for e in pk.get('echoes', []) if zt(e) is not None]; ppl = list(f.get('people', []))
        for r in R[i]:
            z = r['range_m']
            if z < zmin: continue
            on = [(abs(z - oz), o) for o, oz in objs if abs(z - oz) <= TOL(oz)]
            if on:
                o = min(on, key=lambda x: x[0])[1]; c = o['cls']
                t = ('lying person' if o['kind'] == 'object' else 'person') if c == 'person' else 'small object' if c in SMALL else 'obstacle'
            elif any(abs(z - oz) <= WIDE(oz) for _, oz in objs) or any(abs(z - pz) <= WIDE(pz) for pz in ppl): continue
            else:
                e = [(abs(z - ez), x) for x, ez in ech if abs(z - ez) <= TOL(ez)]
                if e: t = 'empty switch' if min(e, key=lambda x: x[0])[1]['kind'] == 'switch' else 'ghost echo'
                elif any(abs(z - ez) <= WIDE(ez) for _, ez in ech): continue
                else: t = 'nothing'
            out.append(['ext', pn, i, r['id'], t, round(z, 1), round(r['confidence'], 4), r['class'], r['sources']])
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--ride-csv'); ap.add_argument('--ride-json'); ap.add_argument('--rows-dir'); ap.add_argument('--ext', default='all'); a = ap.parse_args(); X = []
    if a.ride_csv:
        import ride_person_metric as M
        X += ride_rows(M.from_csv(a.ride_csv, package('ride')))
    elif a.ride_json: X += ride_rows(load(a.ride_json)['rows'])
    if a.rows_dir:
        names = E.EXT if a.ext == 'all' else a.ext.split(',')
        for pn in names:
            p = os.path.join(a.rows_dir, pn + '.json')
            if os.path.exists(p): X += ext_rows(pn, load(p)['rows'])
            else: print('missing', pn)
    save(a.out, X); print(len(X), 'rows ->', a.out)
