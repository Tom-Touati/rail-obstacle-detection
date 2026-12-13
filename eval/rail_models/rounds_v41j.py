"""One table column per v41j round from its live run: python rounds_v41j.py NAME RUN_DIR E30_JSON CMP_JSON [BASE_CSV OUT_JPG]
RUN_DIR holds results.csv, results.csv.run.json, side.jsonl. Prints a JSON summary; with BASE_CSV / OUT_JPG also draws confidence over range for the
near worker r3, far worker r1, tripod r0 and the switch-2 echo r2 (base vs this round). Ride ids as in runs/night2/k_v41i.md. Never reads evaluate.py."""
import csv, json, os, sys, collections
name, run, e30, cmpj = sys.argv[1:5]
J = json.load(open(e30, encoding='utf-8'))['ride']; C = json.load(open(cmpj, encoding='utf-8'))['new']
R = list(csv.DictReader(open(os.path.join(run, 'results.csv'), encoding='utf-8')))
rj = json.load(open(os.path.join(run, 'results.csv.run.json'), encoding='utf-8'))
h1 = next(h for h in J['headline'] if h['x'] == 1.0); T = J['things']; fa = J['false_alarms']['0.3']
words = lambda i: dict(collections.Counter(r['class'] for r in R if r['object_id'] == i).most_common(4))
cam = C['cam']; mid = {i: c for i, c in cam.items() if c['mid']}
tim = rj.get('on_frame_ms') or rj.get('timing') or {k: v for k, v in rj.items() if 'ms' in k}
S = dict(name=name, near_1x=round(h1['near_classified']), far_1x=round(h1['far_classified']), thr=J['thr_1x'],
         first_person_near=round(T['person_near']['detection']['any row'].get('classified_m') or 0), first_person_far=round(T['person_far']['detection']['any row'].get('classified_m') or 0),
         tripod_1x=round(T['tripod']['detection']['1x']['detected_m'] or 0), tripod_words=words('r0'), near_words=words('r3'), far_words=words('r1'),
         fa_events=[fa['switches']['events'], fa['nothing']['events'], fa['all']['events']], fa_spm=[fa['switches']['s_per_min'], fa['nothing']['s_per_min'], fa['all']['s_per_min']],
         cam_tracks=len(cam), cam_mid_tracks=len(mid), cam_mid_rows=sum(c['mid'] for c in mid.values()), cam_mid_rows30=sum(c['mid30'] for c in mid.values()), cam_near_rows=sum(c['near'] for c in cam.values()),
         dup_near=T['person_near']['clean']['duplicate_pictures'], dup_far=T['person_far']['clean']['duplicate_pictures'],
         r2_peak=J['places']['switch-2 echo']['peak'], r2_words=J['places']['switch-2 echo'].get('alarm_classes'), timing=tim)
print(json.dumps(S, indent=1))
if len(sys.argv) > 6:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    B = list(csv.DictReader(open(sys.argv[5], encoding='utf-8')))
    fig, axs = plt.subplots(1, 4, figsize=(20, 4.2))
    for ax, (i, lab) in zip(axs, [('r3', 'near worker r3'), ('r1', 'far worker r1'), ('r0', 'tripod r0'), ('r2', 'switch-2 echo r2 (false)')]):
        for D, n, col in ((B, 'v38i', '#1f77b4'), (R, name, '#d62728')):
            x = [(float(r['range_m']), float(r['confidence'])) for r in D if r['object_id'] == i]
            if x: ax.plot([a for a, b in x], [b for a, b in x], '.', ms=2.5, color=col, label=n)
        if i != 'r2': ax.axhline(S['thr'], color='k', lw=0.8, ls='--', label='1x thr %s' % S['thr'])
        ax.set_xlim(1000, 0); ax.set_ylim(0, 1); ax.set_title(lab); ax.set_xlabel('range m'); ax.grid(alpha=0.3)
    axs[0].set_ylabel('confidence'); axs[0].legend(fontsize=8, markerscale=4)
    fig.suptitle('%s vs v38i (ride, live): near/far 1x %s/%s m; tripod %s m; FA events %s; camera-only 45-125 m rows %s; <28 m rows %s' % (name, S['near_1x'], S['far_1x'], S['tripod_1x'], S['fa_events'][2], S['cam_mid_rows'], S['cam_near_rows']))
    fig.tight_layout(); fig.savefig(sys.argv[6], dpi=80)
