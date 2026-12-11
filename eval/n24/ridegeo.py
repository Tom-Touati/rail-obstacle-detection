"""stand-in for data.Ride on a machine without the repo: geometry from ridegeo.npz (travel, horizon, calibration), frames from a folder. Timing only."""
import numpy as np, cv2, core as C
class Ride:
    def __init__(s, npz, frames):
        q = np.load(npz); s.odo, s.vh, s.stems, s.dir = q['odo'], q['vh'], [str(x) for x in q['stems']], frames + '/'; s.f, s.F, s.U, s.x0, s.th = (float(q[k]) for k in ('f', 'F', 'U', 'x0', 'th')); s.n = len(s.odo)
        s.bands = ((32, 60), (60, 105), (105, 170)); s.search = (12, 6)
    def path(s, k): return s.dir + s.stems[k] + '.jpg'
    def get(s, k): return cv2.imread(s.path(k))
    def view(s, k): f = s.f; return dict(f=f, F=s.F, vh=s.vh[k], U=s.U, line=lambda z: s.U + (s.x0 + s.th * z) * f / z)
    def init(s, k, j): return C.plane_H(s.view(k), s.view(j), s.odo[k] - s.odo[j])
