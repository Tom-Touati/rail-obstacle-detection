"""v41j metrics (14 Dec): external things, v41j vs v38i, from two eval30.json files and the two rows folders.
    python m_ext.py NEW_eval30.json OLD_eval30.json NEW_rows_dir OLD_rows_dir OUT.json
Per labelled thing: first alarm / lasting detection / lasting 'person' (eval30.xscore at each version's own 1x threshold), names at alarm level, and the
range span of rows with the words 'empty switch' / 'object on switch' on it (within TOL); per package: false-alarm events / seconds, wrong 'person'.
Flags a thing that loses its alarm or gets its name later than in v38i."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import TOL, package, load, save


def words(pn, R, o):
    out = {}
    for i, rows in enumerate(R):
        z = o['z'].get(str(i))
        if z is None: continue
        for r in rows:
            if abs(r['range_m'] - z) <= TOL(z) and r['class'] in ('empty switch', 'object on switch', 'object at switch', 'switch (nothing seen)'):
                a = out.setdefault(r['class'], [z, z, 0]); a[0] = max(a[0], z); a[1] = min(a[1], z); a[2] += 1
    return {k: [round(v[0]), round(v[1]), v[2]] for k, v in out.items()}


if __name__ == '__main__':
    JN, JO = load(sys.argv[1]), load(sys.argv[2]); dn, do = sys.argv[3], sys.argv[4]; out = dict(things=[], packages=[])
    TO = {(t['package'], t['name']): t for t in JO['external']['things']}
    for t in JN['external']['things']:
        o0 = TO.get((t['package'], t['name']), {}); pk = package(t['package']); ob = next(o for o in pk['objects'] if o['name'] == t['name'])
        wn = words(t['package'], load(os.path.join(dn, t['package'] + '.json'))['rows'], ob); wo = words(t['package'], load(os.path.join(do, t['package'] + '.json'))['rows'], ob) if os.path.exists(os.path.join(do, t['package'] + '.json')) else {}
        later = lambda k: (o0.get(k) or 0) > (t.get(k) or 0) + 1e-6
        out['things'].append(dict(package=t['package'], thing=t['name'], cls=t['cls'], lying=t['lying'], new=dict((k, t[k]) for k in ('first_alarm_m', 'detected_m', 'classified_m', 'first_named_m', 'names_at_alarm', 'wrong_names', 'lost200_frame')),
                                  old=dict((k, o0.get(k)) for k in ('first_alarm_m', 'detected_m', 'classified_m', 'first_named_m', 'names_at_alarm', 'wrong_names', 'lost200_frame')), words_new=wn, words_old=wo,
                                  worse=[k for k in ('detected_m', 'classified_m', 'first_alarm_m') if later(k)] + (['lost'] if t['lost200_frame'] and not o0.get('lost200_frame') else [])))
    PO = {p['package']: p for p in JO['external']['packages']}
    for p in JN['external']['packages']:
        q = PO.get(p['package'], {}); out['packages'].append(dict(package=p['package'], new=dict(fa_events=sum(p['fa_events'].values()), fa_s=round(sum(p['fa_s'].values()), 1), wrong_person=sum(p['wrong_person_events'].values()), infra_on_real=p['infra_on_real']),
                                                                  old=dict(fa_events=sum(q.get('fa_events', {}).values()), fa_s=round(sum(q.get('fa_s', {}).values()), 1), wrong_person=sum(q.get('wrong_person_events', {}).values()), infra_on_real=q.get('infra_on_real'))))
    out['summary_new'] = JN['external']['summary']; out['summary_old'] = JO['external']['summary']; out['thr'] = [JN['external']['thr'], JO['external']['thr']]
    save(sys.argv[5], out, indent=1)
    for t in out['things']: print(t['package'], t['cls'], 'new', t['new']['first_alarm_m'], t['new']['detected_m'], t['new']['classified_m'], 'old', t['old']['first_alarm_m'], t['old']['detected_m'], t['old']['classified_m'], t['words_new'], 'WORSE' if t['worse'] else '', t['worse'])
    for p in out['packages']: print(p['package'], p['new'], p['old'])
