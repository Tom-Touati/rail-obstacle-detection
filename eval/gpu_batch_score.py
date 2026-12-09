"""Local scoring of the GPU test batch (pass marks pre-registered in eval/out/tests/<key>_prereg.md). Never reads evaluate.py.

    python eval/gpu_batch_score.py <key> <root>

<root> (small copies from the server, outside git): pkgs/<pkg>/{frames.csv,labels.json,truth.json,radar.json[,pixels.json,
hidden.json]}, csv/<sol>__<pkg>.csv, cands/<sol>__<pkg>.json, server/*.json. Runs eval/own_eval.py on every CSV
(conf 0 / 0.16 / 0.3 / 0.5, outputs to <root>/own/<sol>__<pkg>/) and evaluates the marks of <key> -> <root>/score.json.
Row matching = own_eval.py (nearest labelled object within max(5 m, 3 % of the truth range); truth range = s_label -
odometer at the frame time). Alarm = confidence >= 0.3.
"""
import csv, glob, hashlib, json, os, subprocess, sys
import numpy as np
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'tools', 'dashboard'))
from build_data import load_ins  # noqa: E402

INS, *_ = load_ins()
TI, ODO = np.array(INS['t'], float), np.array(INS['odo'], float)
ALARM = 0.3


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def soldir(root, sol):
    """Local copy of the solution folder a run used (audit MA5): <root>/../_sols/<v>[_nomap|_fakemap], made from the pinned
    commits and checked against eval/out/tests/solution_manifests.sha256; the B12 name 'v16_map' = the shipped map = 'v16'."""
    d = os.path.join(root, '..', '_sols', sol[:-4] if sol.endswith('_map') else sol)
    if not os.path.isdir(d):
        raise SystemExit(f'missing solution copy {d}')
    return os.path.abspath(d)


def gate(r):
    return max(5.0, 0.03 * r)


def own(root, csvp, pkg):
    """own_eval.py on one CSV. An earlier output is reused only if the hashes of its inputs (CSV, labels, frames.csv,
    own_eval.py, every file of the solution folder) are identical; every decision is logged (audit MA5)."""
    name = os.path.splitext(os.path.basename(csvp))[0]
    out = os.path.join(root, 'own', name)
    sd = soldir(root, name.split('__')[0])
    inputs = {'csv': sha(csvp), 'labels': sha(os.path.join(pkg, 'labels.json')), 'frames_csv': sha(os.path.join(pkg, 'frames.csv')),
              'own_eval': sha(os.path.join(PKG, 'eval', 'own_eval.py')), 'solution_dir': os.path.basename(sd),
              'solution': {f: sha(os.path.join(sd, f)) for f in sorted(os.listdir(sd)) if os.path.isfile(os.path.join(sd, f))}}
    ip = os.path.join(out, 'inputs.json')
    old = json.load(open(ip, encoding='utf-8')) if os.path.exists(ip) else None
    reuse = old == inputs and os.path.exists(os.path.join(out, 'summary.json'))
    with open(os.path.join(root, 'reuse_log.txt'), 'a', encoding='utf-8') as f:
        f.write(f"{name}: {'reused (inputs identical)' if reuse else ('recomputed (inputs changed)' if old else 'computed')}" + '\n')
    if not reuse:
        r = subprocess.run([sys.executable, os.path.join(PKG, 'eval', 'own_eval.py'), csvp, '--tag', out,
                            '--labels', os.path.join(pkg, 'labels.json'), '--frames-csv', os.path.join(pkg, 'frames.csv'),
                            '--solution-dir', sd, '--conf', '0', '0.16', '0.3', '0.5'], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-1500:])
        json.dump(inputs, open(ip, 'w', encoding='utf-8'), indent=1)
    return json.load(open(os.path.join(out, 'summary.json'), encoding='utf-8'))


def per_frame(csvp, pkg):
    """[(index, t, truth{name: Z}, {name: max conf of rows matched to it})]"""
    rows = {}
    for r in csv.DictReader(open(csvp, newline='', encoding='utf-8')):
        rows.setdefault(int(r['time_ms']), []).append((float(r['range_m']), float(r['confidence']), r['class']))
    objs = json.load(open(os.path.join(pkg, 'labels.json'), encoding='utf-8'))['objects']
    out = []
    for fr in csv.DictReader(open(os.path.join(pkg, 'frames.csv'), encoding='utf-8')):
        t = int(fr['time_ms']); o_now = np.interp(t, TI, ODO)
        truth = {o['name']: o['s_label_m'] - o_now for o in objs}
        best = {}
        for rng, conf, cls in rows.get(t, []):
            b = None
            for nm, tr in truth.items():
                if tr <= 0:
                    continue
                d = abs(rng - tr)
                if d <= gate(tr) and (b is None or d < b[1]):
                    b = (nm, d)
            if b:
                best[b[0]] = max(best.get(b[0], 0.0), conf)
        out.append((int(fr['index']), t, truth, best))
    return out


def first(s, name, thr, person=False):
    e = s['objects'][name][f'conf>={thr:g}']['as_person' if person else 'any_class']
    return e.get('first_detection_range_m')


def cov(pf, name, thr, zlo, zhi):
    fr = [b.get(name, 0.0) >= thr for _, _, tr, b in pf if zlo <= tr[name] < zhi]
    return (round(sum(fr) / len(fr), 3) if fr else None), len(fr)


def fa(s, thr):
    e = s['false_alarms'][f'conf>={thr:g}']
    return e['seconds_under_false_alarm'], e['person_rows_not_on_person']


def ge(a, b):
    return a is not None and b is not None and a >= b


def runs(root, pkg_glob='*'):
    out = []
    for c in sorted(glob.glob(os.path.join(root, 'csv', '*.csv'))):
        sol, pkg = os.path.splitext(os.path.basename(c))[0].split('__', 1)
        out.append((sol, pkg, c, os.path.join(root, 'pkgs', pkg)))
    return out


def first_report(pkg, tid):
    for rep in json.load(open(os.path.join(pkg, 'radar.json'))):
        if any(d['track_id'] == tid for d in rep['detections']):
            return rep['time_ms']


# ------------------------------------------------------------------ per test
def b5(root):
    res = []
    for sol, pkg, c, pd in runs(root):
        s = own(root, c, pd); pf = per_frame(c, pd)
        truth = json.load(open(os.path.join(pd, 'truth.json'), encoding='utf-8'))
        hp = os.path.join(pd, 'hidden.json')     # radar variants share the frames: hidden.json of the main package
        hid = json.load(open(hp if os.path.exists(hp) else os.path.join(pd.split('__')[0], 'hidden.json'), encoding='utf-8'))
        for ob in truth['objects']:
            if not ob['name'].startswith('B5_person_'):
                continue
            nm, occ = ob['name'], 'B5_occ_' + ob['name'][10:]
            tid = next(tr['tid'] for tr in truth['tracks'] if tr['s'] == ob['s'])
            t0 = first_report(pd, tid)
            win = [(i, t, tr, b) for i, t, tr, b in pf if t >= t0 and tr[nm] >= 5.0]
            m1 = sum(b.get(nm, 0) >= 0.16 for *_, b in win) / max(1, len(win))
            gaps = [round(tr[nm], 1) for i, t, tr, b in win if b.get(nm, 0) < 0.16]
            hidden_fr = [(i, b.get(nm, 0.0), b.get(occ, 0.0)) for i, t, tr, b in win if hid[nm].get(str(i), 1.0) <= 0.02]
            m2_bad = [x for x in hidden_fr if x[1] - x[2] > 0.1]
            res.append(dict(sol=sol, pkg=pkg, person=nm, window_frames=len(win), M1_share=round(m1, 3), M1=m1 == 1.0,
                            M1_missing_ranges=[gaps[0], gaps[-1]] if gaps else None, n_missing=len(gaps),
                            fully_hidden_frames=len(hidden_fr), M2_violations=len(m2_bad),
                            M2=None if not hidden_fr else not m2_bad,
                            M2_max_excess=round(max([x[1] - x[2] for x in hidden_fr], default=0), 3),
                            first_alarm_m=first(s, nm, ALARM), first_row_m=first(s, nm, 0), first_alarm_occ_m=first(s, occ, ALARM),
                            first_as_person_m=first(s, nm, 0, True)))
    return res


def b6(root):
    res = []
    for sol, pkg, c, pd in runs(root):
        s = own(root, c, pd)
        truth = json.load(open(os.path.join(pd, 'truth.json'), encoding='utf-8'))
        for ob in truth['objects']:
            if not ob.get('emerge'):
                continue
            nm = ob['name']; fa_ = first(s, nm, ALARM)
            res.append(dict(sol=sol, pkg=pkg, person=nm, emerge_Z0=ob['emerge']['Z0'], first_alarm_m=fa_, M1=ge(fa_, 100.0),
                            first_row_m=first(s, nm, 0), first_016_m=first(s, nm, 0.16), first_as_person_m=first(s, nm, 0, True),
                            radar_first_ms=first_report(pd, next(tr['tid'] for tr in truth['tracks'] if tr['s'] == ob['s'])),
                            emerge_t0_ms=truth['emerge_times_ms'][nm][0]))
    return res


def b7(root):
    S = {(sol, pkg): own(root, c, pd) for sol, pkg, c, pd in runs(root)}
    res = []
    for (sol, pkg), s in S.items():
        if pkg == 'b7_ctrl':
            continue
        ctrl = S.get((sol, 'b7_ctrl'))
        for nm in ('B7_person_600', 'B7_person_800'):
            fp, fp0 = first(s, nm, 0, True), first(ctrl, nm, 0, True)
            fa_, fa0 = first(s, nm, ALARM), first(ctrl, nm, ALARM)
            res.append(dict(sol=sol, pkg=pkg, person=nm, first_as_person_m=fp, ctrl_first_as_person_m=fp0,
                            M1=None if fp0 is None else ge(fp, 0.7 * fp0), first_alarm_m=fa_, ctrl_first_alarm_m=fa0,
                            M2=None if fa0 is None else ge(fa_, 0.7 * fa0),
                            first_row_m=first(s, nm, 0), ctrl_first_row_m=first(ctrl, nm, 0)))
    return res


def b10(root):
    S = {}
    for sol, pkg, c, pd in runs(root):
        sc, op = pkg.split('_')[1], float(pkg.split('_o')[-1])
        S[(sc, op)] = (own(root, c, pd), per_frame(c, pd), json.load(open(os.path.join(pd, 'labels.json'), encoding='utf-8')))
    res = dict(per_person=[], per_scene=[])
    for (sc, op), (s, pf, lab) in sorted(S.items()):
        fsec, prow = fa(s, ALARM)[0], fa(s, 0)[1]
        base = S.get((sc, 1.0))
        bsec, brow = (fa(base[0], ALARM)[0], fa(base[0], 0)[1]) if base else (None, None)
        res['per_scene'].append(dict(scene=sc, opacity=op, fa_alarm_s=fsec, person_rows_not_on_person=prow,
                                     G5=None if op == 1.0 else (fsec <= bsec + 2.0 and prow <= 2 * brow)))
        for o in lab['objects']:
            if o['class'] != 'person' or not o['hazard'] or o['name'].startswith('person_'):
                continue
            nm = o['name']
            res['per_person'].append(dict(scene=sc, opacity=op, person=nm, first_alarm_m=first(s, nm, ALARM),
                                          cov0_400_alarm=cov(pf, nm, ALARM, 0.0, 400.0)[0], first_as_person_m=first(s, nm, 0, True)))
    pp = {(r['scene'], r['person'], r['opacity']): r for r in res['per_person']}
    marks = []
    for (sc, nm, op), r in pp.items():
        if op == 1.0:
            continue
        b, prev = pp.get((sc, nm, 1.0)), pp.get((sc, nm, 0.8 if op == 0.6 else 1.0))
        z = lambda v: v or 0.0
        g2 = all(z(r[k]) <= 1.05 * z(prev[k]) for k in ('first_alarm_m', 'cov0_400_alarm'))
        m = dict(scene=sc, person=nm, opacity=op, G2=g2)
        if op == 0.8 and b['first_alarm_m'] is not None:
            m['G3'] = (r['first_alarm_m'] is not None and r['first_alarm_m'] >= 0.85 * b['first_alarm_m']
                       and z(r['cov0_400_alarm']) >= 0.85 * z(b['cov0_400_alarm']))
        if op == 0.6:
            m['G4'] = ge(r['first_alarm_m'], 150.0)
        marks.append(m)
    res['marks'] = marks
    g6 = {}
    for op in sorted({k[2] for k in pp}):
        v = [pp[k]['first_as_person_m'] or 0.0 for k in pp if k[2] == op and k[0] in ('scenA', 'scenF', 'scenG')]
        g6[op] = round(float(np.mean(v)), 1) if v else None
    res['G6_mean_first_person_AFG'] = g6
    res['G6_restatement_triggered'] = any(g6[op] < 0.75 * g6[1.0] for op in g6 if op != 1.0) if g6.get(1.0) else None
    return res


def b11(root):
    res = []
    for sol, pkg, c, pd in runs(root):
        s = own(root, c, pd); pf = per_frame(c, pd)
        truth = json.load(open(os.path.join(pd, 'truth.json'), encoding='utf-8'))
        pix = json.load(open(os.path.join(pd, 'pixels.json'), encoding='utf-8')) if os.path.exists(os.path.join(pd, 'pixels.json')) else {}
        cf = os.path.join(root, 'cands', f'{sol}__{pkg}.json')
        cand = json.load(open(cf, encoding='utf-8')) if os.path.exists(cf) else None
        for ob in truth['objects']:
            nm = ob['name']; tid = next(tr['tid'] for tr in truth['tracks'] if tr['s'] == ob['s'])
            fa_ = first(s, nm, ALARM); c30, n30 = cov(pf, nm, ALARM, 30.0, 400.0)
            r = dict(sol=sol, pkg=pkg, obj=nm, kind=ob['kind'], first_alarm_m=fa_, first_row_m=first(s, nm, 0),
                     cov30_400_alarm=c30, n30_400=n30, rail_share=(pix.get(nm) or {}).get('rail_share'))
            if pkg.startswith('b11_t5'):
                r.update(T5_rail=None if r['rail_share'] is None else r['rail_share'] < 0.5, T5_alarm=ge(fa_, 200.0))
            else:
                r.update(T4_first=ge(fa_, 300.0), T4_cov=ge(c30, 0.9))
                r['T4'] = r['T4_first'] and r['T4_cov']
            if cand is not None:
                odo = lambda t: float(np.interp(t, TI, ODO))
                fr = [o for f in cand for o in f['obj'] if o['id'] == f'r{tid}' and o['confirmed'] and ob['s'] - odo(f['t']) <= 700]
                r['frames_confirmed_le700'] = len(fr)
                r['share_with_candidate_blob'] = round(sum((o['n_blobs'] or 0) > 0 for o in fr) / len(fr), 3) if fr else None
            res.append(r)
    return res


def b12(root):
    S = {(sol, pkg): (own(root, c, pd), per_frame(c, pd), pd) for sol, pkg, c, pd in runs(root)}
    res = []
    for (sol, pkg), (s, pf, pd) in S.items():
        v, mp = sol.split('_')
        cond = 'fakemap' if pkg.startswith('b12_f') else 'map'
        if mp != cond or (f'{v}_nomap', pkg) not in S:
            continue
        s0, pf0, _ = S[(f'{v}_nomap', pkg)]
        truth = json.load(open(os.path.join(pd, 'truth.json'), encoding='utf-8'))
        for ob in truth['objects']:
            nm = ob['name']
            fa_, fa0 = first(s, nm, ALARM), first(s0, nm, ALARM)
            n, n0 = sum(b.get(nm, 0) > 0 for *_, b in pf), sum(b.get(nm, 0) > 0 for *_, b in pf0)
            src = next(tr['source'] for tr in truth['tracks'] if tr['s'] == ob['s'])
            res.append(dict(version=v, pkg=pkg, obj=nm, radar=src, condition=cond, first_alarm_m=fa_, control_first_alarm_m=fa0,
                            M1=None if fa0 is None else ge(fa_, fa0), rows=n, control_rows=n0,
                            M2=None if n0 == 0 else n >= 0.9 * n0, M3=ge(fa_, 100.0),
                            realmap_first_alarm_m=first(S[(f'{v}_map', pkg)][0], nm, ALARM) if (f'{v}_map', pkg) in S and cond != 'map' else None))
    return res


if __name__ == '__main__':
    key, root = sys.argv[1], os.path.abspath(sys.argv[2])
    NL = '\n'
    # audit NA4: refuse to score (and report the gap) when a run failed, a CSV is missing, or a CSV does not match the
    # server's outputs.sha256; never skip silently
    log = os.path.join(root, 'server', f'{key}.run.log')
    lines = open(log, encoding='utf-8').read().splitlines() if os.path.exists(log) else []
    ok = {tuple(l.split()[1:3]) for l in lines if l.startswith('run ') and l.endswith(' ok')}
    bad = [l for l in lines if not (l.startswith('run ') or l.startswith('done '))]
    hs = {}
    if os.path.exists(os.path.join(root, 'server', 'outputs.sha256')):
        for l in open(os.path.join(root, 'server', 'outputs.sha256'), encoding='utf-8'):
            h, p = l.split(maxsplit=1); hs[p.strip().lstrip('*')] = h
    have = {os.path.basename(p) for p in glob.glob(os.path.join(root, 'csv', '*.csv'))}
    want = {f'{s}__{p}.csv' for s, p in ok}
    gaps = (['no run log'] if not lines else []) + (['run log has no done line'] if not any(l.startswith('done ') for l in lines) else []) \
        + [f'run log: {l}' for l in bad] + [f'missing CSV {c}' for c in sorted(want - have)] \
        + [f'CSV not in the run log {c}' for c in sorted(have - want)] \
        + [f'hash mismatch {c}' for c in sorted(have & want) if hs.get(c) != sha(os.path.join(root, 'csv', c))]
    if gaps:
        raise SystemExit('REFUSED to score ' + key + ':' + NL + NL.join(gaps))
    open(os.path.join(root, 'reuse_log.txt'), 'a', encoding='utf-8').write(f'--- scoring {key}' + NL)
    with open(os.path.join(root, 'scored_inputs.sha256'), 'w', encoding='utf-8', newline=NL) as f:   # audit MA3
        for p in sorted(glob.glob(os.path.join(root, 'csv', '*.csv')) + glob.glob(os.path.join(root, 'pkgs', '*', '*'))
                        + glob.glob(os.path.join(root, 'cands', '*.json')) + glob.glob(os.path.join(root, 'server', '*'))):
            if os.path.isfile(p):
                f.write(f'{sha(p)} *{os.path.relpath(p, root).replace(os.sep, "/")}' + NL)
    out = {'b5': b5, 'b6': b6, 'b7': b7, 'b10': b10, 'b11': b11, 'b12': b12}[key](root)
    json.dump(out, open(os.path.join(root, 'score.json'), 'w', encoding='utf-8'), indent=1)
    print(json.dumps(out, indent=1)[:6000])
