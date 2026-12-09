"""B1 (#96): OSDaR23 segmenter person recall by occlusion level x box height. Pre-registered in
eval/out/tests/B1_prereg.md. Report only, no pass/fail.

Each sequence is evaluated in its own Python process (osdar_eval.setup imports solution/camera.py once per process),
with eval/external/osdar_eval.eval_seq unchanged. Per-sequence output goes to <out>/<seq>.camera_eval.json (the
sequence folders and their cited camera_eval.json files are not touched). The merged unclipped person list is written
to <out>/persons2d_all.json and to eval/external/osdar23/persons2d_all.json (the fix asked for in #96).

    python eval/tests/b1_osdar_occlusion.py <out dir>            -> table on stdout + <out>/b1_table.md
    python eval/tests/b1_osdar_occlusion.py --one <seq dir> <out>  (internal)
"""
import glob, json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
EXT = os.path.join(ROOT, 'eval', 'external')
OCC = ['0-25 %', '25-50 %', '50-75 %', '75-99 %', '100 %']
BINS = [(0, 14), (14, 30), (30, 60), (60, 120), (120, 1000)]


def one(d, out):
    sys.path.insert(0, EXT)
    import osdar_eval as OE
    truth = json.load(open(os.path.join(d, 'truth.json'), encoding='utf-8'))
    res = OE.eval_seq(d, OE.setup(truth), truth)
    json.dump(res, open(os.path.join(out, truth['sequence'] + '.camera_eval.json'), 'w', encoding='utf-8'), indent=0)


def main(out):
    os.makedirs(out, exist_ok=True)
    allp = []
    for d in sorted(glob.glob(os.path.join(EXT, 'osdar23', '*', 'truth.json'))):
        d = os.path.dirname(d)
        r = subprocess.run([sys.executable, os.path.abspath(__file__), '--one', d, out], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'FAIL {d}\n{r.stderr[-2000:]}')
        seq = json.load(open(os.path.join(d, 'truth.json'), encoding='utf-8'))['sequence']
        res = json.load(open(os.path.join(out, seq + '.camera_eval.json'), encoding='utf-8'))
        allp += [dict(x, seq=seq) for x in res['persons2d'] if not x['clipped']]
    for p in (os.path.join(out, 'persons2d_all.json'), os.path.join(EXT, 'osdar23', 'persons2d_all.json')):
        json.dump(allp, open(p, 'w', encoding='utf-8'), indent=0)
    det = lambda x: x['cover'] >= 0.5
    L = [f'OSDaR23 unclipped person boxes: n = {len(allp)} (sequences: '
         + ', '.join(f"{s.split('_')[0]}:{sum(x['seq'] == s for x in allp)}" for s in sorted({x['seq'] for x in allp})) + ')', '',
         '| occlusion | ' + ' | '.join(f'{lo}-{hi} px' for lo, hi in BINS) + ' | all >= 14 px | all |',
         '|---|' + '---|' * (len(BINS) + 2)]
    cell = lambda s: '-' if not s else f'{np.mean([det(x) for x in s]):.2f} ({sum(det(x) for x in s)}/{len(s)})'
    for occ in OCC:
        s = [x for x in allp if x['occlusion'] == occ]
        L.append(f'| {occ} | ' + ' | '.join(cell([x for x in s if lo <= x['h_px'] < hi]) for lo, hi in BINS)
                 + f' | {cell([x for x in s if x["h_px"] >= 14])} | {cell(s)} |')
    s = allp
    L.append('| all | ' + ' | '.join(cell([x for x in s if lo <= x['h_px'] < hi]) for lo, hi in BINS)
             + f' | {cell([x for x in s if x["h_px"] >= 14])} | {cell(s)} |')
    L += ['', 'Recall = person pixels (Mapillary person classes, solution/camera.py) on >= 50 % of the box rows '
              '(the osdar_eval.py definition). Cells: recall (hits/n).', '',
          '| occlusion | sequence | n | recall | median box height px |', '|---|---|---|---|---|']
    for occ in OCC:
        for seq in sorted({x['seq'] for x in allp}):
            s = [x for x in allp if x['occlusion'] == occ and x['seq'] == seq]
            if s:
                L.append(f"| {occ} | {seq} | {len(s)} | {np.mean([det(x) for x in s]):.2f} | {np.median([x['h_px'] for x in s]):.0f} |")
    txt = '\n'.join(L) + '\n'
    open(os.path.join(out, 'b1_table.md'), 'w', encoding='utf-8').write(txt)
    print(txt)


if __name__ == '__main__':
    if sys.argv[1] == '--one':
        one(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1])
