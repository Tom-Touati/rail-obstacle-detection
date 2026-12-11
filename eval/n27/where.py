"""N27: whose body does each false echo get, and when.   python eval/n27/where.py <run dir> <truth_boxes.json> <names...>"""
import collections, json, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'n1')); from credits import owner, SC
run, tr = sys.argv[1:3]; T = json.load(open(tr)); FALSE = dict(turnout_2=1091.49, turnout_1=932.86); H = os.path.expanduser('~')
for n in sys.argv[3:]:
    R = pickle.load(open(f'{run}/{n}.pkl', 'rb')); k = n.split('+')[0]; tb = T[SC.get(k, k)]; pk = f'{H}/suite/pk/ride' if k == 'ride' else f'{H}/n27/pk/{k}' if k[0] == 'S' else f'{H}/suite/eval/synth/scen{k}'
    L = json.load(open(pk + '/labels.json', encoding='utf-8'))['objects']; per = {}
    for f in R:
        for o in f['objects']:
            if not o['confirmed']: continue
            l = min(L, key=lambda l: abs(l['s_label_m'] - o['s_obj'])); g = min(f['given'], key=lambda g: abs(g[0] - (o['s_obj'] - f['odo_exp'])), default=None); e = per.setdefault(o['id'] + ' ' + l['name'][:14], dict(alarm=0, n=0, wf=collections.Counter(), cr=collections.Counter(), z=[])); e['n'] += 1; al = o['p'] >= .3 and o['range'] > 0; e['alarm'] += al; e['z'] += [round(o['range'])] * al
            nm = lambda w: 'backgr' if w is None else ('OWN ' if abs(w['s'] - o['s_obj']) <= max(5, .03 * o['range']) else '') + w['name'][:13]
            if g and g[2] and abs(g[0] - (o['s_obj'] - f['odo_exp'])) < 3:
                b = max(g[2], key=lambda b: (b[3] >= .5, b[2])); w = next((c['w'] for c in f['comps'] if abs(c['u'] - b[0]) < .01 and c['h'] == b[2]), b[2] * .4); e['wf'][nm(owner(dict(u=b[0], w=w, top=b[1] - b[2], v=b[1]), tb[f['index']]))] += 1
            c = o.get('far')
            if c and c['term'] > 0: e['cr'][nm(owner(dict(u=c['u'], w=.35 * c['hp'], top=c['v'] - c['hp'], v=c['v']), tb[f['index']]))] += 1
    print('==', n)
    for i, e in sorted(per.items()): print(f"  {i:20} alarm {e['alarm'] / 5:5.1f} s of {e['n'] / 5:5.1f}, {str(max(e['z'])) + '-' + str(min(e['z'])) if e['z'] else '':9} whole {dict(e['wf'].most_common(5))} | crop {dict(e['cr'].most_common(5))}")
