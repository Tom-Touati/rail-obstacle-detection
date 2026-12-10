"""Summarise eval/far_stack_gpu.py output: per configuration (N frames, upsampling scale) and range band: share of ride-person
queries whose expected box is person-labelled (person share >= 0.2, the S2 person threshold) / blob (thing share >= 0.4), the same on
clear-track queries (false rate), and the first range at which the person is seen in 3 of 4 consecutive frames.
    python eval/far_stack_table.py runs/far_stack.json [--out eval/out/v24_far_stack.md]"""
import argparse, json, collections, os
BANDS = [(0, 100), (100, 200), (200, 400), (400, 700), (700, 1e9)]
TP, TT = 0.2, 0.4


def wil(k, n):
    import math
    if n == 0: return '-'
    p = k / n; z = 1.96; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f'{100 * p:.0f} % [{100 * max(0, c - h):.0f}-{100 * min(1, c + h):.0f}] n={n}'


def first_sustained(rs, key):
    rs = sorted(rs, key=lambda r: r['frame'])
    seen = [key(r) for r in rs]
    for i in range(len(rs)):
        w = seen[i:i + 4]
        if len(w) >= 4 and sum(w) >= 3 and seen[i]:
            return rs[i]['Z']
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('json'); ap.add_argument('--out', default='eval/out/v24_far_stack.md'); a = ap.parse_args()
    R = json.load(open(a.json))
    cfgs = sorted({(r['N'], r['scale'], r.get('ref', 0)) for r in R})
    name = lambda c: 'cached whole frame (reference)' if c[0] == 0 else f'crop N={c[0]} x{c[1]}' + (' (control, native)' if c[:2] == (1, 1) else '') + (' + image-registration refinement (post-hoc A2)' if c[2] else '')
    L = ['# v24 far-range denoising study (GPU): stacked image crops, Mask2Former on the crop', '',
         'Person-labelled = person label share of the expected 0.8 hp x 1.1 hp box >= 0.2; blob = non-background share >= 0.4. Positives = the ride persons and tripod (held out, truth range only places the box); negatives = random clear-track ranges (60-950 m), label-free.', '']
    for key, title, th in (('person', 'person-labelled', TP), ('thing', 'blob (any object)', TT)):
        L += [f'## Seen as {title}: ride hazards (positives) by range band', '', '| config | ' + ' | '.join(f'{b[0]}-{int(b[1]) if b[1] < 1e8 else "+"} m' for b in BANDS) + ' |', '|---|' + '---|' * len(BANDS)]
        for c in cfgs:
            row = []
            for lo, hi in BANDS:
                s = [r for r in R if (r['N'], r['scale'], r.get('ref', 0)) == c and r['kind'] == 'pos' and r['name'] in ('person_near', 'person_far') and lo <= r['Z'] < hi]
                row.append(wil(sum(r[key] >= th for r in s), len(s)))
            L.append(f'| {name(c)} | ' + ' | '.join(row) + ' |')
        L += ['', f'## Seen as {title}: clear track (false rate) by range band', '', '| config | ' + ' | '.join(f'{b[0]}-{int(b[1]) if b[1] < 1e8 else "+"} m' for b in BANDS) + ' |', '|---|' + '---|' * len(BANDS)]
        for c in cfgs:
            row = []
            for lo, hi in BANDS:
                s = [r for r in R if (r['N'], r['scale'], r.get('ref', 0)) == c and r['kind'] == 'neg' and lo <= r['Z'] < hi]
                row.append(wil(sum(r[key] >= th for r in s), len(s)))
            L.append(f'| {name(c)} | ' + ' | '.join(row) + ' |')
        L.append('')
    L += ['## First range seen (3 of 4 consecutive frames), person-labelled', '', '| config | person_near | person_far |', '|---|---|---|']
    for c in cfgs:
        v = []
        for p in ('person_near', 'person_far'):
            s = [r for r in R if (r['N'], r['scale'], r.get('ref', 0)) == c and r['kind'] == 'pos' and r['name'] == p]
            f = first_sustained(s, lambda r: r['person'] >= TP)
            v.append('never' if f is None else f'{f:.0f} m')
        L.append(f'| {name(c)} | ' + ' | '.join(v) + ' |')
    open(a.out, 'w', encoding='utf-8').write('\n'.join(L) + '\n'); print('\n'.join(L))


if __name__ == '__main__':
    main()
