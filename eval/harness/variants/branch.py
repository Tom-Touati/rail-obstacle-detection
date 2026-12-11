"""Option B: hide the rails of the branch we do not drive on before v29 looks for holes.
Our track = v26's anchored line (fixed offset and heading under the train, curvature carried along the line), as the blob layer had it in the
previous picture. In every judged row, a piece of rail mask is kept if it overlaps our expected band or its middle lies within 0.75 track widths of
our line; every other piece (a diverging branch, a parallel track) is removed from the mask the blob layer sees. Where the branch still touches our
band (near the points) both stay: that is 'keep both as candidates'. The rest of v29 (band cues, persons) sees the original mask."""
import numpy as np


def ours_only(rail, ax, P):
    m = rail.copy(); hit = 0
    for v in np.nonzero(ax.judged)[0]:
        k = P.F_PX / ax.Z[v]; wb = P.RAIL_BAND_W * k; u = ax.u[v]; row = rail[v] >= 128
        d = np.diff(np.concatenate(([0], row.astype(np.int8), [0]))); s, e = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        for a, b in zip(s, e):
            if b <= u - wb / 2 or a >= u + wb / 2:
                if abs((a + b) / 2 - u) > 0.75 * wb: m[v, a:b] = 0; hit += 1
    return m, hit


def install(V):
    bl = V.p.blob; f0 = bl.frame

    def frame(labels, rail, v_h, odo, t_exp, rot=None):
        ax = getattr(bl, 'ax', None)
        if ax is not None: rail, _ = ours_only(rail, ax, V.P)
        return f0(labels, rail, v_h, odo, t_exp, rot)
    bl.frame = frame
