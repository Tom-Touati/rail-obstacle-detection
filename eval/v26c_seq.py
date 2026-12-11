"""v26b on outside SEQUENCES (RailGoerl24 recordings with the travel measured by v26c_odo.py): the track line, the blobs and the blob objects are carried as in the real run.
A recording that runs backwards is played in reverse, so the train always drives forward.  python eval/v26c_seq.py OUT.json rec [rec ...] [--set NAME=VALUE]"""
import argparse
from multiprocessing import Pool
from v26b_common import *
from confidence import CameraOnly
GEOM = json.load(open(PKG + '/eval/labels/v26c_geometry.json')); FX = json.load(open(PKG + '/eval/out/cue_refit_geometry.json'))['f_px']
ODO = json.load(open(PKG + '/eval/labels/v26c_odometer.json'))
PARTS = {'57a': ('57', 0, 1, 1), '57b': ('57', 1, 2, -1)}                     # 57: forward to the gate, then back
DIR = {'11': 1, '13': 1, '54': 1, '55': 1, '12': -1, '14': -1, '43': -1, '46': -1, '47': -1, '48': -1}


def geom(rec):
    g = GEOM[rec]; set_geom(F_PX=FX, F_TIMES_H=FX * g['h'], F_FOOT=FX * (g['h'] + .09), CAM_H=g['h'], V_H=g['v_h'], U_VP=g['u_vp'], BW_SLOPE=P.RAIL_BAND_W / g['h']); return g['x0'], g['th']


def png(kind, st):
    a = f'{RGS}/{kind}/{st}.png'; return gray(a if os.path.exists(a) else os.path.expanduser(f'~/v26/rgodd/seg/{kind}/{st}.png'))


def frames(seq):
    """[(stem, odometer)] in driving order"""
    rec, p0, p1, d = PARTS.get(seq, (seq, 0, 0, DIR.get(seq)))
    st, od = ODO[rec]['stems'], ODO[rec]['odo']
    if seq in PARTS:
        k = int(np.argmax(od)); a, b = (0, k + 1) if p0 == 0 else (k, len(st)); st, od = st[a:b], od[a:b]
    if d < 0:
        st, od = st[::-1], od[::-1]
    o0 = od[0]; return [(s, round(o - o0, 2)) for s, o in zip(st, od)]


def run(a):
    seq, flags = a
    for kv in flags:
        k, v = kv.split('='); o = next((c for c in (B, B.BlobLayer, B.BlobTracks) if hasattr(c, k)), B); assert hasattr(o, k), k; setattr(o, k, type(getattr(o, k))(float(v)))
    an = geom(PARTS.get(seq, (seq,))[0]); L = B.BlobLayer(THING, C._person_lut); L.tm = B.TrackMap(an); co = CameraOnly(); out = []
    g = lambda z: max(10.0 * B.ZS(), 0.05 * z, 2 * P.HORIZON_SD_PX * z * z / P.F_TIMES_H)
    for n, (st, odo) in enumerate(frames(seq)):
        rail, lab = png('rail', st), png('labels', st); bl = L.frame(lab, rail, P.V_H, odo, 0)
        view = C.FrameView(lab, rail, P.V_H); comps = view._components()
        pr = co.update([c for c in comps if c['person_frac'] >= .5 and c['v'] < view.H - 2], odo, odo, [])
        al = L.alone(odo, odo, [r['range_m'] + odo for r in pr], [], P.PRIOR_LOGODDS, g)
        out.append(dict(seq=seq, n=n, stem=st, odo=odo, z_judge=L.ax.z_judge, reach=L.info['reach'], x=[round(B.lat_of(L.ax, z), 2) for z in (10, 20, 30, 40)],
                        blobs=[{k: (round(float(v), 3) if isinstance(v, (float, np.floating)) else v) for k, v in b.items() if k != 'reg'} for b in bl], person=pr, alone=al))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('seqs', nargs='+'); ap.add_argument('--set', nargs='*', default=[]); a = ap.parse_args()
    with Pool(4) as p:
        r = [x for s in p.imap(run, [(s, a.set) for s in a.seqs], chunksize=1) for x in s]
    json.dump(r, open(a.out, 'w')); print(len(r), 'frames')
