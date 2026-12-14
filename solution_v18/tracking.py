"""Causal ego-motion (odometer from INS speed) and radar track bookkeeping.

Every radar track is treated as a still object on the line ahead. Its earth-fixed along-track position
s_obj = range + odometer(time of measurement) is constant for a still object, so the range at any later time
is s_obj - odometer(now). Only data received so far is used.
"""
import math
from collections import deque

import numpy as np

import params as P


class Ego:
    """Odometer (m) integrated from INS speed, plus the INS altitude, keyed by time (ms)."""

    def __init__(self):
        self.t = []        # unique INS times
        self.odo = []
        self.spd = []
        self.alt = []
        self.pitch = []
        self.lat = self.lon = None
        self._dup = 0

    def add(self, s):
        t, v, a, pt = int(s['time_ms']), float(s['speed_mps']), float(s['alt_m']), float(s['pitch_deg'])
        self.lat, self.lon = float(s['lat_deg']), float(s['lon_deg'])
        if self.t and t == self.t[-1]:           # duplicate time stamp: average with the previous sample
            self._dup += 1
            n = self._dup + 1
            self.spd[-1] += (v - self.spd[-1]) / n
            self.alt[-1] += (a - self.alt[-1]) / n
            self.pitch[-1] += (pt - self.pitch[-1]) / n
            if len(self.t) > 1:
                dt = (self.t[-1] - self.t[-2]) / 1000.0
                self.odo[-1] = self.odo[-2] + 0.5 * (self.spd[-1] + self.spd[-2]) * dt
            return
        self._dup = 0
        if not self.t:
            self.t.append(t); self.odo.append(0.0); self.spd.append(v); self.alt.append(a); self.pitch.append(pt)
            return
        dt = (t - self.t[-1]) / 1000.0
        self.odo.append(self.odo[-1] + 0.5 * (v + self.spd[-1]) * dt)
        self.t.append(t); self.spd.append(v); self.alt.append(a); self.pitch.append(pt)

    def ready(self):
        return len(self.t) > 0

    def odo_at(self, tms):
        """Odometer at time tms; extrapolated with the last speed beyond the newest sample (causal)."""
        if not self.t:
            return 0.0
        if tms >= self.t[-1]:
            return self.odo[-1] + self.spd[-1] * (tms - self.t[-1]) / 1000.0
        if tms <= self.t[0]:
            return self.odo[0]
        return float(np.interp(tms, self.t, self.odo))

    def pitch_at(self, tms, window_ms=1000):
        """Mean INS pitch over the window ending at tms (causal; samples up to tms only)."""
        if not self.t:
            return None
        i1 = int(np.searchsorted(self.t, tms, side='right'))
        i0 = int(np.searchsorted(self.t, tms - window_ms, side='left'))
        if i1 <= i0:
            return self.pitch[max(0, i1 - 1)]
        return float(np.mean(self.pitch[i0:i1]))

    def speed(self):
        return self.spd[-1] if self.spd else 0.0


class Track:
    def __init__(self, tid):
        self.tid = tid
        self.meas = []                       # (t_meas_ms, range, rcs, s_obj)
        self.last_report_ms = None
        self.last_tu = None
        self.reports = 0

    @property
    def n(self):
        return len(self.meas)

    def s_obj(self):
        return float(np.median([m[3] for m in self.meas[-15:]]))

    def still_sd(self):
        if self.n < 2:
            return 0.0
        s = np.array([m[3] for m in self.meas[-15:]])
        return float(np.std(s))

    def rcs_stats(self):
        r = np.array([m[2] for m in self.meas])
        return float(np.median(r)), float(np.std(r)) if len(r) > 1 else 0.0

    def last_meas_ms(self):
        return self.meas[-1][0] if self.meas else None


class RadarTracks:
    def __init__(self, ego):
        self.ego = ego
        self.tracks = {}

    def update(self, report):
        t_rep = int(report['time_ms'])
        for d in report['detections']:
            tid = int(d['track_id'])
            tr = self.tracks.get(tid)
            if tr is None:
                tr = self.tracks[tid] = Track(tid)
            tr.reports += 1
            tr.last_report_ms = t_rep
            tu = int(d['last_update_time_ms'])
            if tu == tr.last_tu:                 # stale report: the radar repeats an old measurement
                continue
            tr.last_tu = tu
            tm = tu + P.RADAR_CLOCK_OFFSET_MS
            s = float(d['range_m']) + self.ego.odo_at(tm)
            tr.meas.append((tm, float(d['range_m']), float(d['rcs_dbsm']), s))

    def objects(self, now_ms):
        """Tracks that qualify as still objects ahead, with their state at now_ms."""
        out = []
        odo_now = self.ego.odo_at(now_ms)
        for tid, tr in list(self.tracks.items()):
            if tr.n == 0:
                continue
            since = (now_ms - tr.last_meas_ms()) / 1000.0
            rng = tr.s_obj() - odo_now
            if since > P.STALE_DROP_S or rng < -P.DROP_BEHIND_M:
                continue
            out.append(dict(tid=tid, track=tr, s_obj=tr.s_obj(), range=rng, n=tr.n,
                            still_sd=tr.still_sd(), stale_s=max(0.0, since - P.STALE_AFTER_S),
                            confirmed=tr.n >= P.CONFIRM_N and tr.still_sd() <= P.STILL_SD_MAX_M))
        return out
