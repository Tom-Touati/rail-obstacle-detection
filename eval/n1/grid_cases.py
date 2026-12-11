"""N1 + N9: cases for eval/n1/grid.py, from cases_raw.json (the frame where v25 and the version with both switches differ most, per case).
    python eval/n1/grid_cases.py <cases_raw.json> <project folder> <out cases.json>"""
import json, os, sys
R = json.load(open(sys.argv[1])); M = sys.argv[2]
say = lambda p: ('%d %%: false alarm' if p >= .3 else '%d %%: no alarm') % round(100 * p)
real = lambda p: ('%d %%: alarm, correct' if p >= .3 else '%d %%: real object no longer alarmed') % round(100 * p)
T = [('1. Empty radar echo 100 m behind a person (scene A)', 'Fixed by N1: the person\'s body is no longer counted for the echo behind.', 'good', 'empty echo', say, ['P1']),
     ('2. Empty switch in front of two persons (the real ride)', 'Fixed by N9 (row and size). N1 alone makes it worse: 99 % false alarm here.', 'good', 'empty switch', say, ['person_near', 'person_far']),
     ('3. Empty switch, persons far behind it (scene J)', 'Fixed by N9: the body behind is too small for the switch distance.', 'good', 'empty switch', say, ['person_near', 'J_child']),
     ('4. NOT FIXED: switch far behind a half-hidden person (scene A)', 'Only the upper body shows. It looks like a whole person at the switch.', 'bad', 'empty switch', say, ['P2']),
     ('5. FAILURE: real person 25 m behind another one (the real ride)', 'N1 takes his alarm away. With N9 alone he keeps 98 %.', 'bad', 'second person', real, ['person_near', 'person_far']),
     ('6. FAILURE: real drum 120 m behind a barrier (scene D)', 'N1 takes its alarm away inside 200 m. With N9 alone it keeps 98 %.', 'bad', 'drum', real, ['D_barrier', 'D_drum'])]
N = dict(P1='person', P2='half-hidden person', person_near='person', person_far='second person', J_child='child', D_barrier='barrier', D_drum='drum'); out = []
for c, (title, verdict, kind, lab, f, who) in zip(R, T):
    d = 'frames' if c['scene'] == 'ride' else 'eval/synth/scen%s/frames' % c['scene']; img = os.path.join(M, d, '%04d_%d.jpg' % (c['frame'], c['time'])); B = [b for b in c['bodies'] if b['name'] in who]; foot = max([b['v'] for b in B] + [c['v0']]); top = min(b['v'] - b['h'] for b in B); h = max(62, 1.45 * (foot - top))
    for b in B: b['Z'] = round(b['Z'])
    out.append(dict(title=title, verdict=verdict, **{kind: True}, image=img, echo=['%s, %d m' % (lab, c['range']), c['v0'], c['u0'] or 670], top=(foot + top) / 2 - h / 2, view=h, bodies=[['%s, %d m' % (N[b['name']], b['Z']), b['u'], b['v'], b['h'], b['w']] for b in B], before=[f(c['p'][0]), (c['p'][0] >= .3) == (f is say)], after=[f(c['p'][3]), (c['p'][3] >= .3) == (f is say)]))
json.dump(out, open(sys.argv[3], 'w', encoding='utf-8')); json.dump(['One body, one owner: who does the person in the picture belong to?', 'Dashed line: picture row where the radar object should stand. Blue box: what really stands there (on the ride only roughly placed).', 'Each case shows the frame where the confidence changed most; case 4 the frame where it stayed highest.'], open(sys.argv[3].replace('.json', '_head.json'), 'w', encoding='utf-8'))
