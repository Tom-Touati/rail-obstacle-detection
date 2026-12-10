"""N1: where the pasted and the ride's own objects stand in each image of scenes A-J (foot column, foot row, height in px), from the same
hindsight projection the pasting used (eval/inject_synth.py place). Evaluation only.
    python eval/n1/truth_boxes.py <project folder with the ride> <folder with A.json..J.json (truth)> <out.json>"""
import json, os, sys
sys.dont_write_bytecode = True
main, tr, out = sys.argv[1:4]; sys.path.insert(0, os.path.join(main, 'eval'))
import numpy as np
import inject_synth as IS, label_crops as LC
H = dict(person_a=1.75, person_b=1.75, barrier=1.0, tripod=1.6, block=.6, drum=.9, pole=2.0, beam=.15, branch=.6, box=.2); W = dict(person_a=.4, person_b=.4, barrier=1.3, tripod=.6, block=2, drum=.7, pole=.2, beam=10, branch=3, box=2)
REAL = [('person_near', 1142.3, 1.75, .4), ('person_far', 1167.2, 1.75, .4), ('tripod', 1221.9, 1.6, .6)]
# sideways place of the ride's persons: from the columns in frames 710 and 720 (eval/inject_synth.py)
def lat(i, u, s):
    p = IS.place(i, s); return (u - p['u']) * p['Z'] / IS.F
LAT = dict(person_near=lat(710, 718, 1142.3), person_far=lat(720, 638, 1167.2), tripod=0.0); print(LAT)
res = {}
for name in list('ABCDEFGHIJ') + ['ride']:
    obs = [(o['name'], o['s'], o['lat'], H[o.get('kind', 'person_a')] * o.get('scale', 1), W[o.get('kind', 'person_a')], o.get('keep_top', 1)) for o in json.load(open(os.path.join(tr, name + '.json')))['objects']] if name != 'ride' else []
    obs += [(n, s, LAT[n], h, w, 1) for n, s, h, w in REAL]; F = []
    for i in range(len(LC.frames) if name == 'ride' else 450):
        b = []
        for n, s, la, h, w, keep in obs:
            p = IS.place(i, s, la)
            if p:
                hp = IS.F * h / p['Z']; b.append(dict(name=n, s=s, Z=round(p['Z'], 1), u=round(p['u'], 1), v=round(p['v'] - hp * (1 - keep), 1), h=round(hp * keep, 1), w=round(hp * keep * w if n not in ('P2',) else hp * .35, 1)))
        F.append(b)
    res[name] = F
json.dump(res, open(out, 'w'))
