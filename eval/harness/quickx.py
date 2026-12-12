"""Step 11: the transfer check. Does a gain measured on the ride also show on other recordings, with things at the same size in the picture?
    HARNESS_SET=real HARNESS_DATA=dir SW_CACHE=dir X11_OUT=dir python quickx.py VARIANT... [split=DEV|HELD] [conds=,~g,~n] [jobs=4] [thr=0.30] [pk=package,package]
    from quickx import table, summary;  rows = table('v29_s10bh', split='DEV');  print(summary(rows))
Plays the packages of simx.py (RailGoerl24 as our lens would see it from far; SIMULATED radar; see simx.py) with a variant of variants/ and scores every
picture. Quick because the whole-frame masks are stored and the far crop's maps and CLIP embeddings are kept per crop (variants/cache10.py); rows are
kept per variant version, overrides and package (X11_OUT/x/), so a second call only scores.
table(variant, ov=(), split='DEV', conds=('', '~g', '~n'), thr=None, jobs=4, packages=None) -> one dict per thing and radar condition:
    package, split, cond ('' radar echo on every thing and labelled switch | '~g' + a lasting echo 50 m in front of the person | '~n' no radar)
    cls, kind (person | object), pixels ('real' = the source's own pixels, 'simulated' = downscaled, 'mixed'), first_m / last_m (our-lens metres)
    classified_m   lasting rule of the ride's headline (ride_person_metric.lasting: 90 % of all later pictures and no miss run over 1 s): the range from
                   which the most confident row on the thing (within max(5 m, 3 %)) is at or above the threshold and carries the thing's class; None = never
    share          share of the pictures of each range band (BANDS) in which the thing carries its class at the threshold; first_named_m = the first such picture
    detected_m     the same without the class;   lost200 = after its first lasting detection, a miss run over 1 s while the thing is 40-200 m away
    wrong_person / wrong_switch  events (a row id again after more than 1 s is a new event) of rows named 'person' with no person within max(15 m, 10 %) /
                   named 'switch' with no labelled switch echo within that; fa_s = seconds with an alarm row on nothing (no thing, person or labelled echo there)
    switch_on_real rows named 'switch' on a person or thing (must be 0);   minutes, zone minutes (plain / switch / parallel / unlabelled, from switch_labels.json)
thr: the alarm threshold; default = the variant's threshold at the fixed false-alarm rate of the RIDE (THR below, from explain11.py), so the external
figures are read at the matched rate. The radar is simulated; the far pictures are simulated where marked. Never reads evaluate.py."""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import *
import explain11 as X

THR = {'v16': 0.24, 'v29_s9og': 0.44}                      # the ride's 1 x thresholds (explain11 ladder); every other rung: 0.30
XO = os.path.join(X.OUT, 'x')
BANDS = [(550, 700), (450, 550), (300, 450), (200, 300), (100, 200)]


def packages(split, conds=('', '~g', '~n')):
    import simx
    out = []
    for n, c in simx.SIMS.items():
        for g in conds:
            if c['split'] == split and os.path.exists(os.path.join(DATA, 'packages', n + g + '.json')): out.append(n + g)
    return out


def key(variant, ov):
    import hashlib
    return variant + ('-' + hashlib.md5(json.dumps(sorted(ov)).encode()).hexdigest()[:6] if ov else '')


def play(variant, ov, names):
    """(in a process of its own) plays the packages and stores the rows of each"""
    X.apply_env(ov); R, V = X.build(variant, list(ov)); k = key(variant, ov)
    for pn in names:
        n = len(R.pkg(pn)['frames']); save(os.path.join(XO, k, pn + '.json'), [x[0] for x in R.play(pn, 0, n, 0)]); print(pn, 'done', flush=True)


def score(pn, R, thr):
    import ride_person_metric as M
    pk = package(pn); F = pk['frames']; N = len(F); out = []; cond = '~' + pn.split('~')[1] if '~' in pn else ''
    zt = lambda o, i: o['z'].get(str(i)); things = pk['objects']; ech = pk.get('echoes', [])
    near = lambda r, zs, tol: any(z is not None and abs(r['range_m'] - z) <= tol(z) for z in zs)
    wp = ws = 0; fa = set(); last = {}; sor = 0; zones = {}
    for i, rows in enumerate(R):
        f = F[i]; zones[f['zone']] = zones.get(f['zone'], 0) + 0.2 / 60; pz = [zt(o, i) for o in things if o['kind'] == 'person'] + list(f.get('people', [])); oz = [zt(o, i) for o in things]; sz = [zt(e, i) for e in ech if e['kind'] == 'switch']; gz = [zt(e, i) for e in ech]
        for r in rows:
            if r['class'] == 'switch' and near(r, oz, TOL): sor += 1
            if r['confidence'] < thr: continue
            for kind, bad in (('p', r['class'] == 'person' and not near(r, pz, WIDE)), ('s', r['class'] == 'switch' and not near(r, sz, WIDE))):
                if bad:
                    if i - last.get((kind, r['id']), -99) > 5: wp, ws = wp + (kind == 'p'), ws + (kind == 's')
                    last[(kind, r['id'])] = i
            if not near(r, oz + list(f.get('people', [])) + gz, WIDE): fa.add(i)
    for o in things:
        idx = [i for i in range(N) if zt(o, i) is not None and zt(o, i) >= 40.0]
        if not idx: continue
        z = [zt(o, i) for i in idx]; best = []
        for i, zz in zip(idx, z):
            rr = [r for r in R[i] if abs(r['range_m'] - zz) <= TOL(zz)]; m = max(rr, key=lambda r: r['confidence']) if rr else None
            best.append((m['confidence'], m['class']) if m else (0.0, ''))
        det = [c >= thr for c, _ in best]; cl = [c >= thr and k == o['cls'] for c, k in best]; d = M.lasting(det, z)[0]; lost = False
        if d is not None:
            run = 0
            for zz, h in zip(z, det):
                if zz > d: continue
                run = 0 if h else run + 1
                if run > 5 and zz <= 200.0: lost = True
        px = {F[i]['kind'] for i in idx}
        sh = {}
        for lo, hi in BANDS:                               # share of the pictures of a range band in which the thing carries its class at the threshold (the lasting rule is one number and breaks on one gap)
            b = [c for c, zz in zip(cl, z) if lo <= zz < hi]
            if len(b) >= 10: sh[f'{lo}-{hi}'] = round(sum(b) / len(b), 2)
        first = next((round(zz) for c, zz in zip(cl, z) if c), None)
        out.append(dict(package=pn, split=pk['sim']['split'], cond=cond, cls=o['cls'], kind=o['kind'], pixels=px.pop() if len(px) == 1 else 'mixed', first_m=round(z[0]), last_m=round(z[-1]), classified_m=M.lasting(cl, z)[0], detected_m=d, lost200=lost, first_named_m=first, share=sh,
                        wrong_person=wp, wrong_switch=ws, fa_s=round(0.2 * len(fa), 1), switch_on_real=sor, minutes=round(N * 0.2 / 60, 2), zones={k: round(v, 2) for k, v in zones.items()}))
    if not out: out.append(dict(package=pn, split=pk['sim']['split'], cond=cond, cls=None, kind='none', pixels='', first_m=None, last_m=None, classified_m=None, detected_m=None, lost200=False, first_named_m=None, share={}, wrong_person=wp, wrong_switch=ws, fa_s=round(0.2 * len(fa), 1), switch_on_real=sor,
                             minutes=round(N * 0.2 / 60, 2), zones={k: round(v, 2) for k, v in zones.items()}))
    return out


def table(variant, ov=(), split='DEV', conds=('', '~g', '~n'), thr=None, jobs=4, packages_=None):
    names = packages_ or packages(split, conds); k = key(variant, ov); todo = [n for n in names if not os.path.exists(os.path.join(XO, k, n + '.json'))]; os.makedirs(os.path.join(XO, k), exist_ok=True)
    if todo:
        todo.sort(key=lambda n: -len(package(n)['frames'])); P = [subprocess.Popen([sys.executable, os.path.abspath(__file__), '--play', variant, json.dumps(list(ov))] + todo[j::jobs], stdout=open(os.path.join(XO, k, f'log{j}.txt'), 'a'), stderr=subprocess.STDOUT) for j in range(min(jobs, len(todo)))]
        [p.wait() for p in P]
    thr = THR.get(variant, 0.30) if thr is None else thr; out = []
    for n in names:
        p = os.path.join(XO, k, n + '.json')
        if os.path.exists(p): out += [dict(r, variant=k, thr=thr) for r in score(n, load(p), thr)]
        else: out.append(dict(package=n, variant=k, error='not run (see the log in ' + os.path.join(XO, k) + ')'))
    return out


def summary(rows):
    """per radar condition: persons and things apart -> medians, shares, false names per minute"""
    import statistics
    out = {}
    for cond in sorted({r.get('cond', '') for r in rows if 'error' not in r}):
        R = [r for r in rows if 'error' not in r and r['cond'] == cond]; seen = {}
        for r in R: seen.setdefault(r['package'], r)                                # false names are per package, not per thing
        mn = sum(r['minutes'] for r in seen.values()); d = dict(packages=len(seen), minutes=round(mn, 1), wrong_person_per_min=round(sum(r['wrong_person'] for r in seen.values()) / mn, 2), wrong_switch_per_min=round(sum(r['wrong_switch'] for r in seen.values()) / mn, 2),
                                                               fa_s_per_min=round(sum(r['fa_s'] for r in seen.values()) / mn, 2), switch_on_real=sum(r['switch_on_real'] for r in seen.values()))
        for z in ('plain', 'switch', 'parallel', 'unlabelled'):
            zm = sum(r['zones'].get(z, 0) for r in seen.values()); d['min_' + z] = round(zm, 1)
        for kind in ('person', 'object'):
            K = [r for r in R if r['kind'] == kind]
            if not K: continue
            for f in ('classified_m', 'detected_m'): d[f'{kind}_{f}_median'] = round(statistics.median(r[f] or 0 for r in K)); d[f'{kind}_{f}_n'] = f"{sum(r[f] is not None for r in K)}/{len(K)}"
            for lim in (450, 550):
                S = [r for r in K if r['first_m'] >= lim + 20]; d[f'{kind}_classified_beyond_{lim}'] = f"{sum((r['classified_m'] or 0) >= lim for r in S)}/{len(S)}"
            d[f'{kind}_lost200'] = sum(r['lost200'] for r in K)
            for lo, hi in BANDS:
                v = [r['share'][f'{lo}-{hi}'] for r in K if f'{lo}-{hi}' in r['share']]
                if v: d[f'{kind}_named_share_{lo}_{hi}'] = f'{statistics.mean(v):.2f} (n {len(v)})'
        out[cond or 'radar'] = d
    return out


def markdown(rows):
    L = ['| package | thing | pixels | from-to m | classified from (lasting) | detected from | share of pictures named at 550-700 / 450-550 / 300-450 / 200-300 / 100-200 m | lost <200 m | wrong person ev | wrong switch ev | FA s | switch on real |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
    f = lambda x: 'never' if x is None else f'{x:.0f}'
    for r in rows:
        if 'error' in r: L.append(f"| {r['package']} | {r['error']} |"); continue
        L.append(f"| {r['package']} | {r['cls']} | {r['pixels']} | {r['first_m']}-{r['last_m']} | {f(r['classified_m'])} | {f(r['detected_m'])} | {' / '.join(str(r['share'].get(f'{lo}-{hi}', '-')) for lo, hi in BANDS)} | {'yes' if r['lost200'] else ''} | {r['wrong_person']} | {r['wrong_switch']} | {r['fa_s']} | {r['switch_on_real']} |")
    return '\n'.join(L)


LADDER = ['v16', 'v29_s9o', 'v29_s9og', 'v29_s9ogb', 'v29_s9ogbh', 'v29_s10bh', 'v29_s11p']


def ladder(names, rungs=LADDER, jobs=7):
    """markdown: one line per thing and radar condition, one column per rung: lasting classification distance (share of pictures named at 450-700 m, 300-450 m);
    then the totals per rung and condition"""
    import statistics
    T = {v: table(v, packages_=names, jobs=jobs) for v in rungs}; f = lambda x: 'never' if x is None else f'{x:.0f}'; out = []
    def far(r):
        a = [r['share'].get(k) for k in ('550-700', '450-550')]; a = [x for x in a if x is not None]; b = r['share'].get('300-450')
        return f"{f(r['classified_m'])} ({'-' if not a else f'{statistics.mean(a):.2f}'}, {'-' if b is None else f'{b:.2f}'})"
    out.append('| package | thing | pixels | from-to m | ' + ' | '.join(rungs) + ' |'); out.append('|---' * (4 + len(rungs)) + '|')
    for i, r0 in enumerate(T[rungs[0]]):
        if 'error' in r0 or r0['kind'] == 'none': continue
        out.append(f"| {r0['package']} | {r0['cls']} | {r0['pixels']} | {r0['first_m']}-{r0['last_m']} | " + ' | '.join(far(T[v][i]) if 'error' not in T[v][i] else 'not run' for v in rungs) + ' |')
    out.append(''); out.append('| condition, figure | ' + ' | '.join(rungs) + ' |'); out.append('|---' * (1 + len(rungs)) + '|'); S = {v: summary([r for r in T[v] if 'error' not in r]) for v in rungs}
    for cond in sorted({c for v in rungs for c in S[v]}):
        for k, label in (('person_classified_m_median', 'persons: median lasting classification distance, m'), ('person_classified_m_n', 'persons classified at all'), ('person_classified_beyond_450', 'persons classified beyond 450 m (of those that start beyond)'), ('person_classified_beyond_550', 'beyond 550 m'),
                         ('person_named_share_550_700', "persons: mean share of pictures named at 550-700 m"), ('person_named_share_450_550', '450-550 m'), ('person_named_share_300_450', '300-450 m'), ('person_named_share_200_300', '200-300 m'), ('person_detected_m_median', 'persons: median lasting detection distance, m'), ('person_lost200', 'persons lost within 200 m'),
                         ('object_detected_m_median', 'things: median lasting detection distance, m'), ('object_detected_m_n', 'things detected at all'), ('object_classified_m_n', 'things named with their class'), ('object_lost200', 'things lost within 200 m'),
                         ('wrong_person_per_min', "wrong 'person' events per min"), ('wrong_switch_per_min', "wrong 'switch' events per min"), ('fa_s_per_min', 'false-alarm s per min'), ('switch_on_real', "'switch' rows on a person or thing"), ('minutes', 'minutes')):
            if any(k in S[v].get(cond, {}) for v in rungs): out.append(f'| {cond}: {label} | ' + ' | '.join(str(S[v].get(cond, {}).get(k, '-')) for v in rungs) + ' |')
    return '\n'.join(out)



if __name__ == '__main__':
    if sys.argv[1] == '--play': play(sys.argv[2], json.loads(sys.argv[3]), sys.argv[4:]); sys.exit()
    if sys.argv[1] == 'ladder':
        a = dict(x.split('=', 1) for x in sys.argv[2:]); print(ladder(a['pk'].split(','), a['rungs'].split(',') if 'rungs' in a else LADDER)); sys.exit()
    kw = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a and not a.startswith(('E.', 'V.', 'M.', 'S.', 'T.'))); ov = [a for a in sys.argv[1:] if a.startswith(('E.', 'V.', 'M.', 'S.', 'T.'))]
    for v in [a for a in sys.argv[1:] if '=' not in a]:
        t = time.time(); rows = table(v, ov, kw.get('split', 'DEV'), tuple(kw.get('conds', ',~g,~n').split(',')), float(kw['thr']) if 'thr' in kw else None, int(kw.get('jobs', 4)), kw['pk'].split(',') if 'pk' in kw else None)
        print(f"\n## {key(v, ov)}, {kw.get('split', 'DEV')} (threshold {rows[0].get('thr')}; {time.time() - t:.0f} s)\n"); print(markdown(rows)); print(); print(json.dumps(summary(rows), indent=1))
        save(os.path.join(XO, f"{key(v, ov)}_{kw.get('split', 'DEV')}.json"), dict(rows=rows, summary=summary(rows)))
