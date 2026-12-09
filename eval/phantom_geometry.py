"""Row-band check for the still-phantom false alarm at 120 s (not diagnostic, audit KK1) (DECISIONS #50, PRODUCTION_CONDITIONS section 5, weakness 7b).

For each frame where the still synthetic track r90 of the 120 s moving-object run is under alarm (confidence >= 0.3),
project its ground row v = v_h + F / Z and test whether it lies between the head and feet rows of any person row in the
same frame (head height H = 1.7 m, the solution's PERSON_H_M; f = 4655 px). Uses the calibration's fixed horizon v_h = 355.3; a common horizon shift
cancels (phantom and person rows move alike), so the margins are to be compared with the grade difference between the
two ranges (about +-4 px, DECISIONS #13).

    python eval/phantom_geometry.py   -> eval/out/phantom_geometry.md
"""
import collections, csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'runs', 'moving', 'results_t120_v+0.0.csv')
vh = 355.3
FPX = 4655.0   # focal length in px (calibration / solution; audit II1: F 10994 is the same lens, foot 9 cm lower)
H = 1.7    # person height used by the solution (solution/params.py PERSON_H_M); head row consistent with F (audit HH1)


def main():
    D = collections.defaultdict(list)
    for r in csv.DictReader(open(RES)):
        D[int(r['time_ms'])].append(r)
    out = ['Row-band check for the still phantom r90 (120 s run); not diagnostic: any nearer upright object within a range ratio of about 4 passes', '',
           f'Source: {os.path.relpath(RES, ROOT)}; fixed horizon v_h = {vh}; person head height {H} m.', '',
           '| F (px m) | nearer object | alarm frames | phantom row inside its row band | of those within 4 px of an edge | smallest margin px | median margin px |',
           '|---|---|---|---|---|---|---|']
    for F in (10572.0, 10994.0):
        for label, sel, Hk in (('persons', lambda r: r['class'] == 'person', H),
                               ('tripod r0 (1.6 m)', lambda r: r['object_id'] == 'r0', 1.6)):
            m = []
            for t, rows in sorted(D.items()):
                ph = [r for r in rows if r['object_id'] == 'r90' and float(r['confidence']) >= 0.3]
                if not ph:
                    continue
                vp = vh + F / float(ph[0]['range_m'])
                best = -1e9
                for r in rows:
                    if r['object_id'] != 'r90' and sel(r):
                        Z = float(r['range_m'])
                        best = max(best, min(vp - (vh + (F - FPX * Hk) / Z), (vh + F / Z) - vp))
                m.append(best)
            m.sort()
            out.append(f'| {F:.0f} | {label} | {len(m)} | {sum(x >= 0 for x in m)} | {sum(0 <= x < 4 for x in m)} | {m[0]:.1f} | {m[len(m) // 2]:.1f} |')
    out += ['', 'Margin = distance in px from the phantom row to the nearer edge (top or foot row) of the best-covering object. Rows only: columns are not tested (audit JJ2: where lateral_m exists the phantom column is often off the person), so this shows the phantom row lies in the row band of a nearer object, not that the object covers it.',
            'A common horizon shift moves the phantom and person rows alike and cancels; what remains is the grade difference between the two ranges (about +-4 px, DECISIONS #13), comparable with the smallest margins.']
    open(os.path.join(ROOT, 'eval', 'out', 'phantom_geometry.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print('\n'.join(out))


if __name__ == '__main__':
    main()
