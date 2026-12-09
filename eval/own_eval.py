"""Our own evaluation of a results CSV against the hindsight labels in eval/labels/objects.json.
Never reads evaluate.py. Matching rule from ASSIGNMENT.md: a row matches an object if |range - truth| <= max(5 m, 3 % of truth).

    python eval/own_eval.py runs/dev_cache.csv --tag dev [--debug runs/dev_cache.debug.json]

Truth range of an object at a frame = s_label - odometer(frame time_ms) (antenna at frame time; odometer =
INS speed integrated, the same definition as the labels). Reports per object (never pooled; audit M4):
first detection range (any class / as person, any confidence and confidence >= 0.5, and first sustained = 4 of 5
frames), continuity (gaps > 1 s), coverage per band with n, range error per band with n, ID switches, duplicates,
and false alarms (rows on non-hazards or on nothing) with exposure and Poisson 95 % intervals.
"""
import argparse
import csv
import json
import math
import os
import sys

import numpy as np

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'tools', 'dashboard'))
from build_data import load_ins  # noqa: E402

BANDS = [(0, 100), (100, 200), (200, 400), (400, 700), (700, 1e9)]
BAND_NAMES = ['0-100', '100-200', '200-400', '400-700', '700+']


def gate(r):
    return max(5.0, 0.03 * r)


def poisson_ci(k, alpha=0.05):
    """Exact (Garwood) 95 % interval for a Poisson count, via the chi-square/gamma relation (scipy if present)."""
    try:
        from scipy.stats import chi2
        lo = 0.0 if k == 0 else chi2.ppf(alpha / 2, 2 * k) / 2
        hi = chi2.ppf(1 - alpha / 2, 2 * k + 2) / 2
        return lo, hi
    except ImportError:
        return (0.0, 3.69) if k == 0 else (max(0, k - 1.96 * math.sqrt(k)), k + 1.96 * math.sqrt(k))


def load_rows(path):
    by_t = {}
    for r in csv.DictReader(open(path, newline='', encoding='utf-8')):
        r['range_m'] = float(r['range_m']); r['confidence'] = float(r['confidence'])
        by_t.setdefault(int(r['time_ms']), []).append(r)
    return by_t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('results')
    ap.add_argument('--tag', default=None)
    ap.add_argument('--labels', default=os.path.join(PKG, 'eval', 'labels', 'objects.json'))
    ap.add_argument('--label-key', default='s_label_m', help='s_label_m (camera for persons) or s_radar_m')
    ap.add_argument('--conf', type=float, nargs='*', default=[0.0, 0.3, 0.5])
    ap.add_argument('--solution-dir', default=os.path.join(PKG, 'solution'), help='code whose hashes are recorded (audit AJ3)')
    ap.add_argument('--fixed-sustained', action='store_true', help='first-sustained range at the first matched frame of the window (DECISIONS #51). Default: legacy rule (window start), which reproduces every cited output')
    ap.add_argument('--frames-csv', default=os.path.join(PKG, 'frames.csv'), help='frames to score (a synthetic package)')
    a = ap.parse_args()
    tag = a.tag or os.path.splitext(os.path.basename(a.results))[0]
    out_dir = os.path.join(PKG, 'eval', 'out', tag)
    os.makedirs(out_dir, exist_ok=True)

    ins, *_ = load_ins()
    ti, odo = np.array(ins['t'], float), np.array(ins['odo'])
    frames = [int(r['time_ms']) for r in csv.DictReader(open(a.frames_csv, encoding='utf-8'))]
    rows = load_rows(a.results)
    labels = json.load(open(a.labels, encoding='utf-8'))['objects']
    objs = [dict(name=o['name'], s=o[a.label_key], cls=o['class'], hazard=o['hazard']) for o in labels]
    minutes = (frames[-1] - frames[0]) / 60000.0
    km = (np.interp(frames[-1], ti, odo) - np.interp(frames[0], ti, odo)) / 1000.0

    # match every row to the nearest labelled object within the gate
    per_frame = []
    for t in frames:
        o_now = np.interp(t, ti, odo)
        truth = {o['name']: o['s'] - o_now for o in objs}
        m = []
        for r in rows.get(t, []):
            best = None
            for o in objs:
                tr = truth[o['name']]
                if tr <= 0:
                    continue
                d = abs(r['range_m'] - tr)
                if d <= gate(tr) and (best is None or d < best[1]):
                    best = (o['name'], d)
            m.append((r, best[0] if best else None))
        per_frame.append((t, truth, m))

    import hashlib, glob
    manifest = {os.path.relpath(f, PKG).replace(os.sep, '/'): hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16]
                for f in sorted(glob.glob(os.path.join(a.solution_dir, '*.py')) + glob.glob(os.path.join(a.solution_dir, '*.json')))}
    manifest['eval/own_eval.py'] = hashlib.sha256(open(os.path.abspath(__file__), 'rb').read()).hexdigest()[:16]
    manifest['sustained_rule'] = 'first matched frame (#51)' if a.fixed_sustained else 'legacy (window start)'
    manifest['results'] = hashlib.sha256(open(a.results, 'rb').read()).hexdigest()[:16]
    frame_dt = (frames[-1] - frames[0]) / 1000.0 / max(1, len(frames) - 1)
    res = {'results': os.path.relpath(a.results, PKG), 'manifest_sha256_16': manifest, 'labels': a.label_key, 'frames': len(frames),
           'minutes': round(minutes, 3), 'km': round(km, 3), 'objects': {}, 'false_alarms': {}}
    for thr in a.conf:
        key = f'conf>={thr:g}'
        for o in objs:
            name = o['name']
            ent = res['objects'].setdefault(name, {'class': o['cls'], 'hazard': o['hazard'], 's_label_m': o['s']})
            e = {}
            for as_person in ((False, True) if o['cls'] == 'person' else (False,)):
                hits = []   # (t, truth, row)
                n_band = [0] * 5; hit_band = [0] * 5; err_band = [[] for _ in range(5)]
                ids, dups = [], 0
                for t, truth, m in per_frame:
                    tr = truth[name]
                    if tr <= 0:
                        continue
                    b = next(i for i, (lo, hi) in enumerate(BANDS) if lo <= tr < hi)
                    n_band[b] += 1
                    mine = [r for r, nm in m if nm == name and r['confidence'] >= thr and
                            (not as_person or r['class'] == 'person')]
                    if mine:
                        hit_band[b] += 1
                        dups += len(mine) > 1
                        r = max(mine, key=lambda r: r['confidence'])
                        hits.append((t, tr, r))
                        err_band[b].append(r['range_m'] - tr)
                        ids.append(r['object_id'])
                sub = {}
                if hits:
                    sub['first_detection_range_m'] = round(hits[0][1], 1)
                    # first sustained: 4 of 5 consecutive frames matched
                    hit_t = set(h[0] for h in hits)
                    vis = [(t, truth[name]) for t, truth, _ in per_frame if truth[name] > 0]
                    sus = None
                    for k in range(len(vis) - 4):
                        if sum(vis[k + j][0] in hit_t for j in range(5)) >= 4:
                            # range at the first matched frame of the window (audit AI1: was vis[k], possibly a
                            # missed frame, which made sustained up to one frame step, ~1.7 m, optimistic)
                            sus = vis[k][1] if not a.fixed_sustained else next(vis[k + j][1] for j in range(5) if vis[k + j][0] in hit_t); break
                    sub['first_sustained_range_m'] = round(sus, 1) if sus is not None else None
                    gaps = [(hits[k + 1][0] - hits[k][0]) / 1000.0 for k in range(len(hits) - 1)]
                    big = [g for g in gaps if g > 1.0]
                    after = [t for t, truth, _ in per_frame if truth[name] > 0 and t >= hits[0][0]]
                    sub['continuity'] = {'frames_after_first': len(after), 'matched': len(hits),
                                         'share': round(len(hits) / max(1, len(after)), 3),
                                         'gaps_over_1s': len(big), 'longest_gap_s': round(max(gaps), 1) if gaps else 0.0}
                    sub['id_switches'] = sum(ids[k] != ids[k + 1] for k in range(len(ids) - 1))
                    sub['ids'] = sorted(set(ids))
                    sub['duplicate_frames'] = dups
                else:
                    sub['first_detection_range_m'] = None
                sub['coverage_by_band'] = {BAND_NAMES[i]: {'n_frames': n_band[i], 'matched': hit_band[i],
                                                           'share': round(hit_band[i] / n_band[i], 3) if n_band[i] else None}
                                           for i in range(5)}
                sub['range_error_by_band'] = {BAND_NAMES[i]: ({'n': len(err_band[i]),
                                                               'median_m': round(float(np.median(err_band[i])), 2),
                                                               'p90_abs_m': round(float(np.percentile(np.abs(err_band[i]), 90)), 2)}
                                                              if err_band[i] else {'n': 0}) for i in range(5)}
                e['as_person' if as_person else 'any_class'] = sub
            ent[key] = e
        # false alarms: rows on non-hazard labelled objects, or on nothing
        fa_rows = [(t, r, nm) for t, _, m in per_frame for r, nm in m
                   if r['confidence'] >= thr and (nm is None or not next(o for o in objs if o['name'] == nm)['hazard'])]
        episodes = {}
        for t, r, nm in fa_rows:
            episodes.setdefault((r['object_id'], nm), []).append(t)
        n_ep = len(episodes)
        lo, hi = poisson_ci(n_ep)
        fa_frames = len(set(t for t, _, _ in fa_rows))
        res['false_alarms'][key] = {
            'seconds_under_false_alarm': round(fa_frames * frame_dt, 1),
            'share_of_ride': round(fa_frames / len(frames), 3),
            'rows': len(fa_rows), 'frames_with_false_alarm': fa_frames, 'frame_share': round(fa_frames / len(frames), 3),
            'episodes': n_ep, 'episodes_per_min': round(n_ep / minutes, 2),
            'episodes_per_min_95ci': [round(lo / minutes, 2), round(hi / minutes, 2)],
            'episodes_per_km_95ci': [round(lo / km, 2), round(hi / km, 2)],
            'by_target': {f'{oid}@{nm or "nothing"}': {'frames': len(ts), 'first_s': round((ts[0] - frames[0]) / 1000, 1),
                                                         'last_s': round((ts[-1] - frames[0]) / 1000, 1)}
                          for (oid, nm), ts in episodes.items()},
            'exposure': {'minutes': round(minutes, 2), 'km': round(km, 3), 'frames': len(frames)}}
        # person-class rows that are not on a person
        res['false_alarms'][key]['person_rows_not_on_person'] = sum(
            1 for t, _, m in per_frame for r, nm in m if r['confidence'] >= thr and r['class'] == 'person'
            and (nm is None or next(o for o in objs if o['name'] == nm)['cls'] != 'person'))

    # confidence separation: hazard-matched rows vs others (ranking quality of the confidence)
    pos = [r['confidence'] for _, _, m in per_frame for r, nm in m if nm and next(o for o in objs if o['name'] == nm)['hazard']]
    neg = [r['confidence'] for _, _, m in per_frame for r, nm in m if not nm or not next(o for o in objs if o['name'] == nm)['hazard']]
    if pos and neg:
        P_, N_ = np.array(pos), np.array(neg)
        auc = float(((P_[:, None] > N_[None, :]).sum() + 0.5 * (P_[:, None] == N_[None, :]).sum()) / (len(P_) * len(N_)))
        res['confidence_auc_hazard_vs_other'] = {'auc': round(auc, 3), 'n_hazard_rows': len(pos), 'n_other_rows': len(neg)}

    json.dump(res, open(os.path.join(out_dir, 'summary.json'), 'w', encoding='utf-8'), indent=1)
    write_md(res, os.path.join(out_dir, 'summary.md'))
    plot(per_frame, objs, frames, os.path.join(out_dir, 'timeline.png'))
    print(open(os.path.join(out_dir, 'summary.md'), encoding='utf-8').read())


def write_md(res, path):
    L = [f"# Own evaluation: `{res['results']}`", '',
         'Solution files, scorer and rule (sha256, first 16 hex): ' + ', '.join(f'{k} {v}' for k, v in res['manifest_sha256_16'].items()), '',
         'Note: range errors of the tripod and turnouts are radar against radar-derived labels (not a range check); '
         'person labels come from camera foot rows (eval/labels/README.md, about +-1.5 m).', '',
         f"Labels `{res['labels']}`; {res['frames']} frames, {res['minutes']} min, {res['km']} km. Gate max(5 m, 3 %).", '']
    for key in [k for k in next(iter(res['objects'].values())) if k.startswith('conf')]:
        L += [f'## {key}', '', '| object | mode | first det. m | first sustained m | continuity | gaps>1s | ID sw. | dup | ' +
              ' | '.join(f'cov {b}' for b in BAND_NAMES) + ' |', '|' + '---|' * (8 + len(BAND_NAMES))]
        for name, ent in res['objects'].items():
            for mode, sub in ent[key].items():
                c = sub.get('continuity', {})
                cov = ' | '.join(f"{v['matched']}/{v['n_frames']}" if v['n_frames'] else '-' for v in sub['coverage_by_band'].values())
                L.append(f"| {name}{'' if ent['hazard'] else ' (non-hazard)'} | {mode} | {sub.get('first_detection_range_m')} | "
                         f"{sub.get('first_sustained_range_m')} | {c.get('share', '-')} | {c.get('gaps_over_1s', '-')} | "
                         f"{sub.get('id_switches', '-')} | {sub.get('duplicate_frames', '-')} | {cov} |")
        L.append('')
        L.append('Range error (reported - label), median / p90 |err| (n):')
        L.append('')
        for name, ent in res['objects'].items():
            if not ent['hazard']:
                continue
            sub = ent[key]['any_class']
            L.append(f"- {name}: " + '; '.join(f"{b}: {v['median_m']:+.2f} / {v['p90_abs_m']:.2f} ({v['n']})"
                                                for b, v in sub['range_error_by_band'].items() if v['n']))
        fa = res['false_alarms'][key]
        L += ['', f"**False alarms ({key}): {fa['seconds_under_false_alarm']} s under false alarm ({fa['share_of_ride'] * 100:.1f} % of the ride).** "
                  f"Secondary: {fa['episodes']} episodes, {fa['rows']} rows in {fa['frames_with_false_alarm']} frames "
                  f"({fa['frame_share'] * 100:.1f} % of frames); {fa['episodes_per_min']} / min, 95 % CI {fa['episodes_per_min_95ci']} / min, "
                  f"{fa['episodes_per_km_95ci']} / km. Person-class rows not on a person: {fa['person_rows_not_on_person']}.", '']
        for k, v in fa['by_target'].items():
            L.append(f"- {k}: {v['frames']} frames, {v['first_s']}-{v['last_s']} s")
        L.append('')
    if 'confidence_auc_hazard_vs_other' in res:
        c = res['confidence_auc_hazard_vs_other']
        L.append(f"Confidence AUC, hazard rows vs other rows: {c['auc']} (n = {c['n_hazard_rows']} / {c['n_other_rows']}).")
    open(path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


def plot(per_frame, objs, frames, path):
    try:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    except ImportError:
        return
    t0 = frames[0]
    fig, ax = plt.subplots(figsize=(12, 5.5))
    cols = {'person_near': '#257de0', 'person_far': '#f47230', 'tripod': '#00b894', 'turnout_2': '#6a4ce2', 'turnout_1': '#ee7fac',
            'P1': '#257de0', 'P2': '#f47230', 'P3': '#00b894', 'P4': '#f2a600', 'phantom': '#ec4647'}
    for o in objs:
        ts = [(t - t0) / 1000 for t, truth, _ in per_frame if truth[o['name']] > 0]
        rs = [truth[o['name']] for t, truth, _ in per_frame if truth[o['name']] > 0]
        ax.plot(ts, rs, '-', color=cols.get(o['name'], '#888'), lw=1, alpha=0.6)
        if ts:
            ax.text(ts[0], rs[0], ' ' + o['name'], color=cols.get(o['name'], '#888'), fontsize=8, va='bottom')
    for t, truth, m in per_frame:
        for r, nm in m:
            mk = 'o' if r['class'] == 'person' else ('s' if r['class'] == 'obstacle' else '^')
            ax.scatter((t - t0) / 1000, r['range_m'], s=6 + 14 * r['confidence'], marker=mk,
                       c=[[0.1, 0.1, 0.1, 0.15 + 0.85 * r['confidence']]] if nm else [[0.93, 0.27, 0.28, 0.2 + 0.8 * r['confidence']]],
                       linewidths=0)
    ax.set_yscale('log'); ax.set_ylim(5, 1500); ax.set_xlabel('time from first frame (s)'); ax.set_ylabel('range (m)')
    ax.set_title('Rows (dark = matched to a labelled object, red = unmatched; size/opacity = confidence; o person, s obstacle) and label ranges (lines)', fontsize=9)
    ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(path, dpi=110); plt.close(fig)


if __name__ == '__main__':
    main()
