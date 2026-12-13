"""python score39.py OUT_DIR LABELS PACKAGE... : tips / clear-end error of the final spans, the range ahead from which each stays within 10 m, spans on no labelled switch"""
import json, os, sys
od, labp = sys.argv[1:3]; LAB = json.load(open(labp, encoding='utf-8')); TOL = 10.0; res = {}
def match(sp, sw):
    pa = sw['points_at']; c = [q for q in sp if q['points'] == pa and abs(q[pa] - sw[pa]) <= 40]
    return min(c, key=lambda q: abs(q[pa] - sw[pa])) if c else None
for pkn in sys.argv[3:]:
    d = json.load(open(os.path.join(od, 'h_%s.json' % pkn))); H = d['H']; fin = H[-1]['spans']; used = []; rows = []
    for sw in LAB[pkn]['switches']:
        pa = sw['points_at']; ce = 's1' if pa == 's0' else 's0'; q = match(fin, sw); r = dict(name=sw['name'], label_tips=sw[pa], label_end=sw[ce] if sw.get('score_end', True) else None)
        if q:
            used.append(id(q)); r.update(tips_err=round(q[pa] - sw[pa], 1), end_err=round(q[ce] - sw[ce], 1) if sw.get('score_end', True) else None, looks=q['looks'])
            for key, lab, name in ((pa, sw[pa], 'tips_from'), (ce, sw[ce], 'end_from')):
                if name == 'end_from' and not sw.get('score_end', True): continue
                frm = None
                for h in H:                                                                  # the range ahead of this end from which it stays within TOL
                    if h['odo'] > lab - 30: break                                            # until this end leaves the picture's strip (its near edge is 20-30 m ahead)
                    m = match(h['spans'], sw); ok = m is not None and abs(m[key] - lab) <= TOL
                    if ok and frm is None: frm = lab - h['odo']
                    if not ok: frm = None
                r[name] = None if frm is None else round(frm)
        rows.append(r)
    zones = [(sw['s0'] - 20, sw['s1'] + 20) for sw in LAB[pkn]['switches']]; other = [q for q in fin if id(q) not in used]
    false = [q for q in other if not any(a <= q[q['points']] <= b for a, b in zones)]
    res[pkn] = dict(role=LAB[pkn]['role'], line_km=round(d['line_m'] / 1000, 2), switches=rows, other_in_switch_zone=len(other) - len(false), false_spans=[[q['s0'], q['s1'], q['points'], q['looks']] for q in false], ms=round(d['ms']), ms_p95=round(d['ms_p95']))
    print(pkn, LAB[pkn]['role'][:22], '| %.2f km | %d ms (p95 %d)' % (res[pkn]['line_km'], res[pkn]['ms'], res[pkn]['ms_p95']))
    for r in rows: print('   ', r)
    print('    other spans in a switch zone', len(other) - len(false), '| on no labelled switch', res[pkn]['false_spans'])
json.dump(res, open(os.path.join(od, 'score_%s.json' % ('_'.join(p.replace('x_rg', '').replace('_A', '') for p in sys.argv[3:]))), 'w', encoding='utf-8'), indent=1)
