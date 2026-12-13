import json, sys, ev, span38
def run(pkn, T=0.10, zmax=400):
    M = span38.SpanMap(T=T, SHAPE=True); H = []
    for l in open('span_d0_%s.jsonl' % pkn, encoding='utf-8'):
        e = json.loads(l); M.update([r for r in e['prof'] if r[0] <= zmax], e['odo']); H.append((e['k'], e['odo'], M.spans()))
    return M, H
ev.run = run
if __name__ == '__main__':
    out = {}
    for pkn in (sys.argv[1:] or [k for k in ev.LAB if not k.startswith('_')]):
        o, f, km, M = ev.score(pkn, 0.10); out[pkn] = dict(role=ev.LAB[pkn]['role'], line_m=round(km), switches=[dict(name=r[0], detected=r[1], start_err=r[2], end_err=r[3], start10=r[4], start20=r[5], end10=r[6], end20=r[7]) for r in o], other_spans=[[x['s0'], x['s1'], x['peak'], x['shape']] for x in f], final=M.spans())
        print(pkn, ev.LAB[pkn]['role'], round(km))
        for r in o: print('   ', r[0][:30], '|', r[1], '| err', r[2], r[3], '| start10/20', r[4] and round(r[4]), r[5] and round(r[5]), '| end10/20', r[6] and round(r[6]), r[7] and round(r[7]))
        print('    all spans', [(round(x['s0']), round(x['s1']), x['peak'], x['shape'], x['points']) for x in M.spans()])
    json.dump(out, open('span_table2.json', 'w', encoding='utf-8'), indent=1)
