"""o_swbar (14 Dec): does a lower bar for 'object on switch' (vs 'empty switch') help? Wording only; the confidence is untouched.
One logging-only replay per held-out unit (A30_SWLOG: per picture and echo track the inputs of the v41j sw2 rule, and every picture in which the
rule decides the word) - LORO-rebuilt store/LLR for rg11-rg14 (o_multi folds), shipped artefacts for the HELD rg15 / rg43 and the ride.
The word under any setting is then recomputed exactly (S0 must reproduce the logged words). Grid fixed by reasoning BEFORE any result:
    S0 current  FAR 0.025, W 0.5, K 3 of N 5     S1 K 2 of 5     S2 W 0.3     S3 FAR 0.01     S4 K2/5 + W0.3     S5 K2/5 + W0.3 + FAR 0.01
FAR = far-crop detection peak level a body must reach, W = raw foot weight exp(-d^2/2 sigma^2) (0.5 = 1.18 sigma, 0.3 = 1.55 sigma), K of N pictures.
Nested LORO: per held unit, the setting is chosen on the OTHER units by balanced accuracy (mean of: object-at-switch rows with a switch word worded
'object on switch'; empty-switch rows with a switch word worded 'empty switch'), subject to the ride's switch 1 keeping its 'empty switch' row count
(when the ride is not the held unit); ties -> the setting nearest the current one (lower index). Never reads evaluate.py.
    python o_swbar.py OUT_PREFIX       (server, from a harness folder: needs common / m_auc_dump)"""
import collections, glob, json, os, sys
import numpy as np
sys.path.insert(0, os.getcwd())
H = os.path.expanduser('~'); B = f'{H}/night_swbar'
GRID = [('S0', 0.025, 0.5, 3, 5), ('S1', 0.025, 0.5, 2, 5), ('S2', 0.025, 0.3, 3, 5), ('S3', 0.01, 0.5, 3, 5), ('S4', 0.025, 0.3, 2, 5), ('S5', 0.01, 0.3, 2, 5)]
JOBS = {'rg11': ['x_rg11_A'], 'rg12': ['x_rg12_A'], 'rg13': ['x_rg13_A'], 'rg14': ['x_rg14_A'], 'H': ['x_rg15_B', 'x_rg43_A', 'ride']}
UNIT = {'x_rg11_A': 'rg11', 'x_rg12_A': 'rg12', 'x_rg13_A': 'rg13', 'x_rg14_A': 'rg14', 'x_rg15_B': 'rg15 (HELD)', 'x_rg43_A': 'rg43 (HELD)', 'ride': 'ride'}
WORDS = ('empty switch', 'object on switch'); GROUP_NH = {'small object', 'obstacle'}


def at_switch(pk, i, z):      # as o_multi.at_switch
    if 'switch' in str(pk['frames'][i].get('zone', '')): return True
    return any(e['kind'] == 'switch' and e['z'].get(str(i)) is not None and abs(e['z'][str(i)] - z) <= 30.0 for e in pk.get('echoes', []))


def words(log, s):
    """{(pk, k, id): word} under setting s from the logged inputs"""
    _, FAR, W, K, N = s; E = collections.defaultdict(dict); out = {}
    for r in log:
        if r['t'] == 'e':
            q = max([w for w, src, sc in r['b'] if src != 'far' or sc >= FAR] + [r['h'] or 0.0, r['dn'] or 0.0, 0.0]); E[(r['pk'], r['id'])][r['k']] = q >= W
    on = set()
    for r in sorted((r for r in log if r['t'] == 'w'), key=lambda r: r['k']):
        key = (r['pk'], r['id']); e = E[key]; ks = sorted(k for k in e if k <= r['k'])[-16:][-N:]
        if sum(e[k] for k in ks) >= K: on.add(key)
        out[(r['pk'], r['k'], r['id'])] = 'object on switch' if key in on else 'empty switch'
    return out


def main():
    from common import package, load
    from m_auc_dump import ext_rows
    pre = sys.argv[1]; rows = []; ride = {}; chk = collections.Counter()
    for job, pks in JOBS.items():
        log = [json.loads(l) for l in open(f'{B}/swlog_{job}.jsonl', encoding='utf-8')]
        d = [x for x in glob.glob(f'{B}/x11_{job}/e30/rows/v41jh-*') if os.path.exists(os.path.join(x, pks[0] + '.json'))][0]
        WS = {s[0]: words(log, s) for s in GRID}
        for pn in pks:
            R = load(os.path.join(d, pn + '.json'))['rows']; pkn = 'ride' if pn == 'ride' else pn
            lg = {(k, i): w for (p, k, i), w in WS['S0'].items() if p == pn or (pn == 'ride' and not str(p).startswith('x_'))}
            # check: S0 reproduces the logged words, and the rows show them (except where the never-step-back rule keeps a higher word)
            lw = {(r['k'], r['id']): r['w'] for r in log if r['t'] == 'w' and (r['pk'] == pn or (pn == 'ride' and not str(r['pk']).startswith('x_')))}
            chk['logged'] += len(lw); chk['S0==log'] += sum(lg.get(kk) == w for kk, w in lw.items())
            for kk, w in lw.items():
                cl = next((r['class'] for r in R[kk[0]] if r['id'] == kk[1]), None) if kk[0] < len(R) else None
                chk['row shown'] += cl is not None; chk['row==word'] += cl == w
            lw_pk = {(r['k'], r['id']): r['pk'] for r in log if r['t'] == 'w' and (r['pk'] == pn or (pn == 'ride' and not str(r['pk']).startswith('x_')))}
            def sw(k, i, cur):
                if cur not in WORDS or (k, i) not in lw: return {s[0]: cur for s in GRID}
                return {s: WS[s][(lw_pk[(k, i)], k, i)] for s in WS}
            if pn == 'ride':
                for k, rr in enumerate(R):
                    for r in rr:
                        if (k, r['id']) in lw: ride.setdefault(r['id'], []).append(dict(k=k, z=r['range_m'], c=r['confidence'], cur=r['class'], **{f'w_{s}': v for s, v in sw(k, r['id'], r['class']).items()}))
                continue
            pk = package(pn)
            for x in ext_rows(pn, R):
                kind = 'object at switch' if (x[4] in GROUP_NH and at_switch(pk, x[2], x[5])) else x[4]
                rows.append(dict(unit=UNIT[pn], pk=pn, k=x[2], id=x[3], kind=kind, z=x[5], c=x[6], cur=x[7], **{f'w_{s}': v for s, v in sw(x[2], x[3], x[7]).items()}))
    json.dump(dict(check=chk, rows=rows, ride=ride), open(pre + '.json', 'w', encoding='utf-8'))
    print(dict(chk)); print(len(rows), 'labelled rows;', {i: len(v) for i, v in ride.items()}, 'ride tracks with switch words')


if __name__ == '__main__':
    main()
