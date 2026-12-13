"""Known infrastructure ahead from OpenStreetMap (artefact solution_v15/osm_infra.json; DECISIONS #35).
The current GNSS fix is projected onto the mapped track polyline; mapped structures crossing the track ahead are
returned as along-track positions in the odometer frame (s = odometer now + arc distance ahead). Causal: uses the
current fix and the direction of travel seen so far."""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


class InfraMap:
    def __init__(self, path=os.path.join(HERE, 'osm_infra.json')):
        d = json.load(open(path, encoding='utf-8'))
        self.lat0, self.lon0 = d['track'][0]
        self.k = 111320.0 * math.cos(math.radians(self.lat0))
        self.T = np.array([self._xy(a, b) for a, b in d['track']])
        seg = np.linalg.norm(np.diff(self.T, axis=0), axis=1)
        self.arc = np.concatenate([[0.0], np.cumsum(seg)])
        self.features = [dict(f, arc=self.project(f['lat'], f['lon'])[0]) for f in d['features']]
        self.prev_arc = None
        self.direction = 0

    def _xy(self, lat, lon):
        return np.array([(lon - self.lon0) * self.k, (lat - self.lat0) * 110574.0])

    def project(self, lat, lon):
        """(arc length along the mapped track, distance from it) of a point."""
        p = self._xy(lat, lon)
        a, b = self.T[:-1], self.T[1:]
        v = b - a
        t = np.clip(np.einsum('ij,ij->i', p - a, v) / np.maximum(np.einsum('ij,ij->i', v, v), 1e-9), 0, 1)
        q = a + t[:, None] * v
        dist = np.linalg.norm(p - q, axis=1)
        i = int(np.argmin(dist))
        return float(self.arc[i] + t[i] * np.linalg.norm(v[i])), float(dist[i])

    def ahead(self, lat, lon, odo_now, max_off_m=15.0):
        """Mapped structures ahead as odometer-frame positions; [] if the train is not on the mapped track."""
        a, off = self.project(lat, lon)
        if off > max_off_m:
            return []
        if self.prev_arc is not None and abs(a - self.prev_arc) > 5.0:
            self.direction = 1 if a > self.prev_arc else -1
            self.prev_arc = a
        elif self.prev_arc is None:
            self.prev_arc = a
        if self.direction == 0:
            return []
        out = []
        for f in self.features:
            dist = (f['arc'] - a) * self.direction
            if dist > -5.0:
                out.append(dict(kind=f['kind'], osm_id=f['osm_id'], s=odo_now + dist))
        return out
