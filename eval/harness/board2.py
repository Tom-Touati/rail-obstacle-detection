"""BOARD2.md of the night: one line per version from the eval30.json files.   python board2.py RUNS_DIR [ORDER...]   (RUNS_DIR/<version>/eval30.json)
Verdicts are kept in RUNS_DIR/verdicts.json ({version: text}) and merged in. Never reads evaluate.py."""
import glob, json, os, sys

if __name__ == '__main__':
    d = sys.argv[1]; order = sys.argv[2:]; J = {}
    for p in glob.glob(os.path.join(d, '*', 'eval30.json')):
        j = json.load(open(p, encoding='utf-8')); J[os.path.basename(os.path.dirname(p))] = j
    vp = os.path.join(d, 'verdicts.json'); V = json.load(open(vp, encoding='utf-8')) if os.path.exists(vp) else {}
    names = [n for n in order if n in J] + sorted(n for n in J if n not in order)
    L = ['# Board of night 2: one line per version (eval30.py)', '',
         'Headline = range (m) from which each ride worker is lastingly classified \'person\' (90 % of all later pictures, no miss run over 1 s), near / far, read at the',
         'threshold matched to the fixed false-alarm seconds (1x = 0.30 s per minute in the ride\'s scored segments). The ride is DEVELOPMENT data. External = the fixed DEV',
         'subset of the far packages (25 packages; SIMULATED radar; pictures beyond about 510 m downscaled), read at the same threshold: lasting detection, n of N and median m,',
         'per radar condition (radar / competing echo 50 m in front / no radar). False alarms: ride over ALL 778 pictures, every row on a switch echo / infrastructure / nothing counted, at 0.30 and at the',
         'version\'s own 1x threshold (the earlier board counted the scored segments only and no row within 10 % of a worker: see each ERRORS.md, section A); external: seconds per minute on nothing at the 1x threshold.',
         'Defects = findings of ERRORS.md (B blocker, M major, m minor). Latency = live on the T4 (summed median, critical path as wired). Details: <version>/ERRORS.md, errors.jpg.', '',
         '| version | near / far classified at 1x | other objects on the ride | external objects found | external persons | false alarms | defects | latency | verdict |', '|---|---|---|---|---|---|---|---|---|']
    for n in names:
        line = J[n]['board_line'].rstrip().rstrip('|').rstrip(); line = f'| {n} |' + line.split('|', 2)[2]                       # the folder's name: one version can have several runs (live run, other store rule, stress copy)
        L.append(f"{line} {V.get(n, V.get(J[n]['version'], '') if n.startswith(('live_', 'stress_')) else '')} |")
    open(os.path.join(d, 'BOARD2.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n'); print('\n'.join(L))
