"""Shared harness for the CPU ride tests (B3, B4, B8, B9, C29, C30, C31).

Replays a package (frames.csv, ins.csv, radar.json) through a solution's Perception in inject.py's event order
(inject.load_events), with the cached segmentation (PERCEPTION_DEV=1, PERCEPTION_SEG=cache:<seg>), image=None, and
cleans/writes the rows exactly as inject.py does (inject.check_row, inject.FIELDS). Writes <out>.csv and, with
--debug, <out>.debug.json (the solution's per-frame diagnostics). One subprocess per case, so module state and
PERCEPTION_OVERRIDE never leak between cases.

    python eval/tests/ride_harness.py --package <pk> --seg <seg dir> --solution-dir <sol> --out <path stem> [--debug]
"""
import argparse, copy, csv, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MAIN = os.environ.get('TESTS_MAIN', ROOT)       # folder with the git-ignored ride data (default: this checkout)
RIDE_SEG = os.path.join(MAIN, 'tools', 'rails', 'seg_m2f')
TESTS_RUNS = os.path.join(MAIN, 'runs', 'tests')
SOL = {'v16': os.path.join(ROOT, 'solution'),
       'v18': os.path.join(TESTS_RUNS, '_solutions', 'solution_v18'),
       'v19': os.path.join(TESTS_RUNS, '_solutions', 'solution_v19')}


def make_package(dst, src=MAIN, radar=None, ins_rows=None):
    """Package folder with frames.csv copied, ins.csv (rows list of dicts, or copied) and radar.json (list, or copied).
    No images: the replay passes image=None and reads the cached segmentation."""
    os.makedirs(dst, exist_ok=True)
    shutil.copy(os.path.join(src, 'frames.csv'), dst)
    if ins_rows is None:
        shutil.copy(os.path.join(src, 'ins.csv'), dst)
    else:
        with open(os.path.join(dst, 'ins.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(ins_rows[0].keys()))
            w.writeheader(); w.writerows(ins_rows)
    if radar is None:
        shutil.copy(os.path.join(src, 'radar.json'), dst)
    else:
        json.dump(radar, open(os.path.join(dst, 'radar.json'), 'w'))
    return dst


def load_radar(src=MAIN):
    return json.load(open(os.path.join(src, 'radar.json')))


def load_ins_rows(src=MAIN):
    return list(csv.DictReader(open(os.path.join(src, 'ins.csv'), newline='')))


def run(pk, out, seg=RIDE_SEG, sol='v16', override=None, debug=False):
    """Run one case in a subprocess; returns the path of the results csv."""
    env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + seg)
    env.pop('PERCEPTION_OVERRIDE', None)
    if override:
        env['PERCEPTION_OVERRIDE'] = json.dumps(override)
    cmd = [sys.executable, os.path.abspath(__file__), '--package', pk, '--seg', seg, '--solution-dir', SOL.get(sol, sol),
           '--out', out] + (['--debug'] if debug else [])
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f'run failed {pk}\n{r.stderr[-3000:]}')
    return out + '.csv'


def read_rows(path):
    by_t = {}
    for r in csv.DictReader(open(path, newline='', encoding='utf-8')):
        r['range_m'] = float(r['range_m']); r['confidence'] = float(r['confidence'])
        by_t.setdefault(int(r['time_ms']), []).append(r)
    return by_t


_TRUTH = None


def odo_true(t_ms):
    """Odometer (m) from the TRUE ride INS at time t_ms: the definition own_eval.py and the labels use."""
    global _TRUTH
    if _TRUTH is None:
        import numpy as np
        sys.path.insert(0, os.path.join(ROOT, 'tools', 'dashboard'))
        from build_data import load_ins
        ins = load_ins()[0]
        _TRUTH = (np.array(ins['t'], float), np.array(ins['odo'], float))
    import numpy as np
    return float(np.interp(t_ms, _TRUTH[0], _TRUTH[1]))


def frame_times(src=MAIN):
    return [int(r['time_ms']) for r in csv.DictReader(open(os.path.join(src, 'frames.csv'), newline=''))]


def own_eval(results_csv, key, case, labels=None):
    """eval/own_eval.py on a results file; output under <main>/runs/tests/<key>/own_<case>/ (via the runs junction)."""
    tag = os.path.relpath(os.path.join(TESTS_RUNS, key, 'own_' + case), os.path.join(ROOT, 'eval', 'out'))
    cmd = [sys.executable, os.path.join(ROOT, 'eval', 'own_eval.py'), results_csv, '--tag', tag]
    if labels:
        cmd += ['--labels', labels]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-3000:])
    return json.load(open(os.path.join(TESTS_RUNS, key, 'own_' + case, 'summary.json'), encoding='utf-8'))


def first_alarm(S, name, conf='conf>=0.3', mode='any_class'):
    return ((S['objects'].get(name, {}).get(conf, {}) or {}).get(mode, {}) or {}).get('first_detection_range_m')


def rows_by_id(path):
    """{time_ms: {object_id: row}} of a results csv."""
    out = {}
    for t, rs in read_rows(path).items():
        out[t] = {r['object_id']: r for r in rs}
    return out


def last_meas_ms(R, tid):
    """Time of the last MEASURED report (last_update_time_ms == report time) of track tid in a radar list."""
    ts = [rep['time_ms'] for rep in R for d in rep['detections'] if d['track_id'] == tid and d['last_update_time_ms'] == rep['time_ms']]
    return max(ts) if ts else None


def stale_metric(results_csv, oid, s_label, t_from_ms):
    """Frames at or after t_from_ms with true range >= 2 m: share with a row of object oid ('kept'), and the
    |range error| of those rows (row range - (s_label - true odometer at the frame time), own_eval's truth)."""
    import numpy as np
    rows = rows_by_id(results_csv)
    n = kept = 0; err = []
    for t in frame_times():
        if t < t_from_ms:
            continue
        z = s_label - odo_true(t)
        if z < 2.0:
            continue
        n += 1
        r = rows.get(t, {}).get(oid)
        if r is not None:
            kept += 1; err.append(r['range_m'] - z)
    a = np.abs(err) if err else np.array([np.nan])
    return dict(frames=n, kept=kept, kept_share=kept / n if n else None, median_err=float(np.median(err)) if err else None,
                p90_abs=float(np.percentile(a, 90)) if err else None, max_abs=float(np.max(a)) if err else None,
                passed=bool(n and kept / n >= 0.95 and err and np.percentile(a, 90) < 3.0))


def _main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--package', required=True); ap.add_argument('--seg', required=True)
    ap.add_argument('--solution-dir', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--debug', action='store_true')
    a = ap.parse_args()
    os.environ['PERCEPTION_DEV'] = '1'; os.environ['PERCEPTION_SEG'] = 'cache:' + a.seg
    sys.path.insert(0, MAIN)                       # inject.py (git-ignored, main folder)
    sys.path.insert(0, a.solution_dir)
    import inject
    from perception import Perception
    p = Perception()
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out + '.csv', 'w', newline='', encoding='utf-8') as fo:
        w = csv.DictWriter(fo, fieldnames=inject.FIELDS); w.writeheader()
        for t, _, _, kind, msg in inject.load_events(a.package):
            if kind == 'ins':
                p.on_ins(msg)
            elif kind == 'radar':
                p.on_radar(msg)
            else:
                rows = p.on_frame(dict(index=msg['index'], time_ms=msg['time_ms'], image=None)) or []
                seen = set()
                for row in rows[:10]:
                    clean, why = inject.check_row(row, seen)
                    if clean is None:
                        raise SystemExit(f'malformed row at {msg["time_ms"]}: {why}')
                    seen.add(clean['object_id'])
                    clean['time_ms'] = msg['time_ms']
                    w.writerow(clean)
    if a.debug:
        def clean(o):
            if isinstance(o, dict): return {k: clean(v) for k, v in o.items() if k != 'track'}
            if isinstance(o, list): return [clean(v) for v in o]
            if isinstance(o, float): return round(o, 3)
            return o
        json.dump(clean(p.debug), open(a.out + '.debug.json', 'w'))


if __name__ == '__main__':
    _main()
