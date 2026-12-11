"""Step 2: where our rail splits, it is a switch or crossover: label what stands there 'infrastructure', below the alarm line.
Skeleton of the rail mask, row by row: the middle of every piece of rail mask that is at least a third of a track wide, within 3 track widths of
our expected rail (v29's line). A row with two or more such pieces beside our own is a fork. Its place on the line (odometer + distance) is
counted in 5 m cells; a cell seen as fork in 3 pictures is a switch. A row (not a person) whose place is within 10 m of such a cell keeps its row,
but gets class 'infrastructure' and at most 29 % (no alarm). Numbers set by reasoning, none fitted."""
import os

import numpy as np

CELL, NEED, NEAR, CAP = 5.0, 3, 10.0, 0.29


def forks(rail, ax, odo, P):
    m = rail >= 128; out = []
    for v in np.nonzero(ax.judged)[0][::2]:
        k = P.F_PX / ax.Z[v]; wb = P.RAIL_BAND_W * k; a, b = int(max(0, ax.u[v] - 3 * wb)), int(min(m.shape[1], ax.u[v] + 3 * wb))
        d = np.diff(np.concatenate(([0], m[v, a:b].astype(np.int8), [0]))); s, e = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        if (e - s >= wb / 3).sum() >= 2: out.append(odo + float(ax.Z[v]))
    return out


def widened(rail, ax, odo, P, ratio=1.5, need=4):
    """second recogniser: the piece of rail mask under OUR expected line is at least 1.5 times as wide as one track over 4 sampled rows in a row
    (a branch joins it). A parallel track stays a separate piece and does not count."""
    m = rail >= 128; out = []; run_ = []
    for v in np.nonzero(ax.judged)[0][::2]:
        k = P.F_PX / ax.Z[v]; wb = P.RAIL_BAND_W * k; u = int(np.clip(ax.u[v], 0, m.shape[1] - 1)); row = m[v]
        if not row[u]: run_ = []; continue
        a = u - np.argmin(row[u::-1]) if not row[:u + 1].all() else 0; b = u + np.argmin(row[u:]) if not row[u:].all() else m.shape[1]
        run_ = run_ + [v] if (b - a) >= ratio * wb else []
        if len(run_) >= need: out.append(odo + float(ax.Z[run_[-1]]))
    return out


MODE = os.environ.get('FORK_MODE', 'pieces')


def attach(V, defer=False):
    """defer: only mark rows in a fork zone (r['_fork']); naming.py decides (variant 2+3)"""
    frame0 = V.frame; V.fork_cells = {}

    def frame(f):
        rows, ms = frame0(f); p, P = V.p, V.P; ax = getattr(p.blob, 'ax', None)
        if ax is None or f['rail'] is None: return rows, ms
        odo = p.ego.odo_at(f['time_ms'] - P.FRAME_LATENCY_MS); now = p.ego.odo_at(f['time_ms'])
        seen = set(int(x // CELL) for x in (widened if MODE == 'width' else forks)(f['rail'], ax, odo, P))
        for s in seen: V.fork_cells[s] = V.fork_cells.get(s, 0) + 1
        sw = [c * CELL for c, n in V.fork_cells.items() if n >= NEED]
        V.fork_log = getattr(V, 'fork_log', []) + [(f['index'], odo, sorted(c * CELL for c in seen if V.fork_cells[c] >= NEED))]       # switch_eval.py reads this
        for r in rows:
            if r['class'] != 'person' and any(c - NEAR <= now + r['range_m'] <= c + CELL + NEAR for c in sw):
                if defer: r['_fork'] = True
                else: r['class'] = 'infrastructure'; r['confidence'] = min(r['confidence'], CAP)
        return rows, ms
    V.frame = frame
