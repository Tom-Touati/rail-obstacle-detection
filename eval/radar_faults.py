"""Radar-fault conditions on the real ride (DECISIONS #47; eval/PRODUCTION_CONDITIONS.md test 7). Frames and INS unchanged,
the radar file altered; the solution runs with the dev segmentation cache and is scored by eval/own_eval.py against the
ride labels. Pre-registered (8 Dec 2026):
  drop50     each measured detection becomes a stale repeat (the radar's own "no new measurement") with p = 0.5
  outage     the radar sends no detections for 8 s out of every 30 s
  clock+500  radar clock 500 ms late against the INS (all radar times shifted; the solution assumes 0)
  clock-500  500 ms early
  clutter    6 phantom still tracks (3-8 measured reports each, range 60-900 m, RCS -5..+5 dBsm, range noise sd 0.4 m)
  idswap     the near and far person tracks swap ids halfway through the ride
    python eval/radar_faults.py [cond ...]   -> eval/out/radar_faults.md
"""
import copy, csv, json, os, shutil, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import label_crops as LC


def odo(t):
    return float(np.interp(t, LC.ride.t, LC.ride.odo))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONDS = ['none', 'drop50', 'outage', 'clock+500', 'clock-500', 'clutter', 'idswap']


def alter(R, cond, rng):
    R = copy.deepcopy(R)
    t0, t1 = R[0]['time_ms'], R[-1]['time_ms']
    if cond == 'drop50':
        last = {}
        for rep in R:
            for d in rep['detections']:
                if d['last_update_time_ms'] == rep['time_ms'] and d['track_id'] in last and rng.random() < 0.5:
                    d.update(last[d['track_id']])
                else:
                    last[d['track_id']] = {k: d[k] for k in ('range_m', 'rcs_dbsm', 'last_update_time_ms')}
    elif cond == 'outage':
        for rep in R:
            if ((rep['time_ms'] - t0) / 1000.0) % 30.0 >= 22.0:
                rep['detections'] = []
    elif cond.startswith('clock'):
        dt = int(cond[5:])
        for rep in R:
            rep['time_ms'] += dt
            for d in rep['detections']:
                d['last_update_time_ms'] += dt
        R.sort(key=lambda r: r['time_ms'])
    elif cond == 'clutter':
        for k in range(6):
            i0 = int(rng.integers(0, len(R) - 10)); n = int(rng.integers(3, 9)); Z0 = float(rng.uniform(60, 900))
            # a still phantom: its range closes with the train at the INS odometer rate
            rcs = float(rng.uniform(-5, 5))
            for j in range(n):
                rep = R[i0 + j]
                dz = odo(rep['time_ms']) - odo(R[i0]['time_ms'])   # INS odometer (fix after audit V2; was 6.7 m/s fixed)
                rep['detections'].append(dict(track_id=200 + k, range_m=round(Z0 - dz + rng.normal(0, 0.4), 2),
                                              rcs_dbsm=round(rcs + rng.normal(0, 1), 1), detected_count=j + 1,
                                              track_age_s=round(0.8 * j, 1), last_update_time_ms=rep['time_ms']))
    elif cond == 'idswap':
        tm = (t0 + t1) // 2
        for rep in R:
            if rep['time_ms'] >= tm:
                for d in rep['detections']:
                    if d['track_id'] in (1, 3):
                        d['track_id'] = 4 - d['track_id']
    return R


def main():
    conds = sys.argv[1:] or CONDS
    R0 = json.load(open(os.path.join(ROOT, 'radar.json')))
    base = os.path.join(ROOT, 'runs', 'radar_faults'); os.makedirs(base, exist_ok=True)
    lines = ['Radar faults on the real ride (v15, dev segmentation cache; own_eval against eval/labels)', '',
             '| condition | near person: first row / first alarm / first person m | far person: same | tripod first alarm m | '
             'FA s >= 0.3 | FA s all rows |', '|---|---|---|---|---|---|']
    for c in conds:
        pk = os.path.join(base, 'pk_' + c); os.makedirs(pk, exist_ok=True)
        for f in ('frames.csv', 'ins.csv'):
            shutil.copy(os.path.join(ROOT, f), pk)
        if not os.path.exists(os.path.join(pk, 'frames')):
            subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(pk, 'frames'), os.path.join(ROOT, 'frames')], capture_output=True)
        json.dump(alter(R0, c, np.random.default_rng(47)) if c != 'none' else R0, open(os.path.join(pk, 'radar.json'), 'w'))
        res = os.path.join(base, f'results_{c}.csv')
        env = dict(os.environ, PERCEPTION_DEV='1', PERCEPTION_SEG='cache:' + os.path.join(ROOT, 'tools', 'rails', 'seg_m2f'))
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'inject.py'), '--solution', os.path.join(ROOT, 'solution', 'perception.py'),
                            '--package', pk, '--out', res], env=env, capture_output=True, text=True)
        if r.returncode:
            print('RUN FAIL', c, r.stderr[-1200:]); continue
        tag = f'radar_faults/{c}'
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'eval', 'own_eval.py'), res, '--tag', tag], capture_output=True, text=True)
        if r.returncode:
            print('EVAL FAIL', c, r.stderr[-1200:]); continue
        S = json.load(open(os.path.join(ROOT, 'eval', 'out', tag, 'summary.json'), encoding='utf-8'))
        o = S['objects']
        def g(name, conf, mode):
            return (o.get(name, {}).get(conf, {}).get(mode, {}) or {}).get('first_detection_range_m')
        f = lambda x: '-' if x is None else f'{x:.0f}'
        cell = lambda n: f"{f(g(n, 'conf>=0', 'any_class'))} / {f(g(n, 'conf>=0.3', 'any_class'))} / {f(g(n, 'conf>=0.3', 'as_person'))}"
        fa = S['false_alarms']
        lines.append(f"| {c} | {cell('person_near')} | {cell('person_far')} | {f(g('tripod', 'conf>=0.3', 'any_class'))} | "
                     f"{fa.get('conf>=0.3', {}).get('seconds_under_false_alarm')} | {fa.get('conf>=0', {}).get('seconds_under_false_alarm')} |")
        print(lines[-1], flush=True)
    open(os.path.join(ROOT, 'eval', 'out', 'radar_faults.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
