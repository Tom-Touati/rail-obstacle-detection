"""Causal ego-motion (odometer from INS speed) and radar track bookkeeping.

Every radar track is treated as a still object on the line ahead. Its earth-fixed along-track position
s_obj = range + odometer(time of measurement) is constant for a still object, so the range at any later time
is s_obj - odometer(now). Only data received so far is used.
"""
import math
import sys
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
        # v19 odometer drift check (#92 item 4): GNSS path length vs odometer, sampled every ODO_CHECK_STEP_M
        self.chk = None                      # (odo, x, y) at the last check point; local metres from the first fix
        self.gnss_path = 0.0
        self.odo_gap_m = 0.0                 # odometer - GNSS path length (m), latest check point
        self._warned = False
        self._ll0 = None
        self.last_moving_ms = None           # v19 3a bound: last INS time with speed >= STOP_SPEED_MPS

    def add(self, s):
        t, v, a, pt = int(s['time_ms']), float(s['speed_mps']), float(s['alt_m']), float(s['pitch_deg'])
        if v >= P.STOP_SPEED_MPS or self.last_moving_ms is None:
            self.last_moving_ms = t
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
            self._odo_check()
            return
        dt = (t - self.t[-1]) / 1000.0
        self.odo.append(self.odo[-1] + 0.5 * (v + self.spd[-1]) * dt)
        self.t.append(t); self.spd.append(v); self.alt.append(a); self.pitch.append(pt)
        self._odo_check()

    def _odo_check(self):
        """v19 (#92 item 4): log-only check of odometer drift against the GNSS path (WGS84 local frame)."""
        if not P.ODO_GNSS_CHECK:
            return
        if self._ll0 is None:
            self._ll0 = (self.lat, self.lon)
        lat0 = math.radians(self._ll0[0])
        a, e2 = 6378137.0, 6.69437999014e-3
        w = math.sqrt(1 - e2 * math.sin(lat0) ** 2)
        x = math.radians(self.lon - self._ll0[1]) * a / w * math.cos(lat0)
        y = math.radians(self.lat - self._ll0[0]) * a * (1 - e2) / w ** 3
        if self.chk is None:
            self.chk = (self.odo[-1], x, y); return
        if self.odo[-1] - self.chk[0] < P.ODO_CHECK_STEP_M:
            return
        self.gnss_path += math.hypot(x - self.chk[1], y - self.chk[2])
        self.chk = (self.odo[-1], x, y)
        self.odo_gap_m = self.odo[-1] - self.odo[0] - self.gnss_path
        dist = self.odo[-1] - self.odo[0]
        if not self._warned and abs(self.odo_gap_m) > max(P.ODO_WARN_MIN_M, P.ODO_WARN_FRAC * dist):
            self._warned = True
            print(f'perception: odometer - GNSS path = {self.odo_gap_m:+.2f} m over {dist:.0f} m (drift or wheel slip)',
                  file=sys.stderr)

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

    def speed_at(self, tms):
        """INS speed at time tms (last speed beyond the newest sample; causal)."""
        if not self.t:
            return 0.0
        if tms >= self.t[-1]:
            return self.spd[-1]
        return float(np.interp(tms, self.t, self.spd))

    def speed(self):
        return self.spd[-1] if self.spd else 0.0


class Track:
    def __init__(self, tid):
        self.tid = tid
        self.meas = []                       # (t_meas_ms, range, rcs, s_obj at offset 0, speed at t_meas)
        self.released_at = None              # v19 C2 (#125): last measurement time when the camera released it
        self.stop_dropped_at = None          # v19 3a bound: last measurement time when dropped after a long stop
        self.last_report_ms = None
        self.last_tu = None
        self.reports = 0

    @property
    def n(self):
        return len(self.meas)

    def s_list(self, d_ms=0.0):
        """Positions s = range + odo(t + d); linearised in d: s0 + v d (v19 online radar offset, A13 / #92)."""
        return [m[3] + m[4] * d_ms / 1000.0 for m in self.meas[-15:]] if d_ms else [m[3] for m in self.meas[-15:]]

    def s_obj(self, d_ms=0.0):
        return float(np.median(self.s_list(d_ms)))

    def still_sd(self, d_ms=0.0):
        if self.n < 2:
            return 0.0
        return float(np.std(self.s_list(d_ms)))

    def rcs_stats(self):
        r = np.array([m[2] for m in self.meas])
        return float(np.median(r)), float(np.std(r)) if len(r) > 1 else 0.0

    def last_meas_ms(self):
        return self.meas[-1][0] if self.meas else None


class RadarTracks:
    def __init__(self, ego):
        self.ego = ego
        self.tracks = {}
        self.offset_ms = 0.0                 # v19: online radar clock offset on top of RADAR_CLOCK_OFFSET_MS
        self.offset_sxx = 0.0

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
            tr.meas.append((tm, float(d['range_m']), float(d['rcs_dbsm']), s, self.ego.speed_at(tm)))
        if P.RADAR_OFFSET_ONLINE:
            self._fit_offset()

    def _fit_offset(self):
        """v19 (A13, #92): least-squares radar clock offset from the still tracks received so far (causal).
        Within each track s0 - mean = -(v - v_mean) d; pooled over tracks. Used only once sum (v - v_mean)^2 is large
        enough (the offset is invisible at constant speed), clamped to +-RADAR_OFFSET_MAX_MS."""
        sxy = sxx = 0.0
        for tr in self.tracks.values():
            if tr.n < P.CONFIRM_N:
                continue
            s0 = np.array([m[3] for m in tr.meas if m[1] > 3.0])
            v = np.array([m[4] for m in tr.meas if m[1] > 3.0])
            if len(s0) < P.CONFIRM_N:
                continue
            keep = np.abs(s0 - np.median(s0)) <= P.RADAR_OFFSET_GATE_M
            if keep.sum() < P.CONFIRM_N or np.std(s0[keep]) > P.STILL_SD_MAX_M:
                continue
            s0, v = s0[keep], v[keep]
            dv = v - v.mean()
            sxy += float(np.sum((s0 - s0.mean()) * dv)); sxx += float(np.sum(dv * dv))
        self.offset_sxx = sxx
        if sxx >= P.RADAR_OFFSET_MIN_SXX:
            d = -sxy / sxx * 1000.0
            self.offset_ms = max(-P.RADAR_OFFSET_MAX_MS, min(P.RADAR_OFFSET_MAX_MS, d))

    def objects(self, now_ms):
        """Tracks that qualify as still objects ahead, with their state at now_ms."""
        out = []
        odo_now = self.ego.odo_at(now_ms)
        for tid, tr in list(self.tracks.items()):
            if tr.n == 0:
                continue
            since = (now_ms - tr.last_meas_ms()) / 1000.0
            d = self.offset_ms
            s_obj, sd = tr.s_obj(d), tr.still_sd(d)
            rng = s_obj - odo_now
            confirmed = tr.n >= P.CONFIRM_N and sd <= P.STILL_SD_MAX_M
            if rng < -P.DROP_BEHIND_M:
                continue
            # v19 C2 (#125): a confirmed still object is kept until passed, not forgotten after STALE_DROP_S
            if since > P.STALE_DROP_S and not (P.STALE_KEEP_UNTIL_PASSED and confirmed):
                continue
            # bound: a stopped train never passes the object; held only by 3a, it goes after STALE_STOP_DROP_S stopped
            if since > P.STALE_DROP_S and (now_ms - self.ego.last_moving_ms) / 1000.0 > P.STALE_STOP_DROP_S:
                tr.stop_dropped_at = tr.last_meas_ms()   # a real drop: it stays gone when the train moves again
            if tr.stop_dropped_at is not None and tr.stop_dropped_at == tr.last_meas_ms():
                continue                         # only a new radar measurement of the track brings it back
            if tr.released_at is not None and tr.released_at == tr.last_meas_ms():
                continue                         # v19 C2: the camera saw clear track there; a new measurement revives it
            out.append(dict(tid=tid, track=tr, s_obj=s_obj, range=rng, n=tr.n,
                            still_sd=sd, stale_s=max(0.0, since - P.STALE_AFTER_S), confirmed=confirmed))
        return out
