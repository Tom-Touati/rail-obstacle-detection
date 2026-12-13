"""Shared helpers for the promptable-segmenter rail study (exp/rail-sam): packages, span logs, our rails' pixel positions per row.
Data layout under $S2_DATA: packages/<pk>.json (frame list with img paths rewritten to img/), log/span_d0_<pk>.jsonl (the span log: per picture
the horizon row vh, the odometer, and the profile rows [z, w, gl, wl, gr, wr, c] of our track band, c = band centre column). Never reads evaluate.py."""
import json, os
import numpy as np

GAUGE = 1.435
RIDE_G = dict(V_H=355.3, U_VP=670.3, F_PX=4655.0, F_TIMES_H=10572.0)
DATA = os.environ.get('S2_DATA', os.path.expanduser('~/night_s2/data'))


def load(pkn):
    pk = json.load(open(os.path.join(DATA, 'packages', pkn + '.json'), encoding='utf-8')); g = dict(RIDE_G, **(pk.get('geometry') or {}))
    L = [json.loads(l) for l in open(os.path.join(DATA, 'log', 'span_d0_%s.jsonl' % pkn), encoding='utf-8')]
    return pk, g, L


def img_path(pk, k):
    return pk['frames'][k]['img']


def rails_at(e, g, zs):
    """columns of our left / right rail and the image row at ranges zs (m), from the band centre of the span log's profile (far to near rows)"""
    p = [(r[0], r[-1]) for r in e['prof'] if len(r) >= 7]
    z = np.array([a for a, _ in p]); c = np.array([b for _, b in p]); o = np.argsort(z); z, c = z[o], c[o]
    zs = np.asarray(zs, float); cc = np.interp(zs, z, c); half = 0.5 * GAUGE * g['F_PX'] / zs; v = e['vh'] + g['F_TIMES_H'] / zs
    return cc - half, cc + half, v, (z.min(), z.max())
