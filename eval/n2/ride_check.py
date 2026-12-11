"""Report only: the chosen model on v25's far windows (decision frame) and on the ride's own objects. python ride_check.py ride_meta.pkl feats_ride ride_p.npz out.md"""
import sys
import numpy as np
import score as S
D = S.Data(sys.argv[1], sys.argv[2]); z = np.load(sys.argv[3]); p, v = z['p'], z['v']; two = p[:, 0] > p[:, 1:4].sum(1) / 3; h = S.three(p).argmax(1); TV = .002944884356111288; px = D.size
L = ['Report only: windows of v25 (one frame; heights 10-53 px), chosen identity model trained on outside data only. "Person" for v25 = its score above its own threshold.', '', '| crops | n | v25: person | identity: person likelier than object | likeliest of three: person / object / nothing |', '|---|---|---|---|---|']
def row(nm, m):
    if m.any():
        L.append(f'| {nm} | {int(m.sum())} | {S.pc((v[m] > TV).mean())} % | {S.pc(two[m].mean())} % | ' + ' / '.join(S.pc((h[m] == k).mean()) for k in range(3)) + ' |')
pa = D.place == 'paste'; rep = D.split == 'report25'
for a, b in ((20, 60), (10, 20)):
    q = (px >= a) & (px < b); row(f'pasted persons on the ride, {a}-{b} px', pa & (D.y == 0) & q); row(f'pasted drawn objects on the ride (pole, drum, tripod, block), {a}-{b} px', pa & np.isin(D.y, (1, 2)) & q); row(f'clear places of the ride, {a}-{b} px', (D.place == 'ride') & ~rep & (D.y == 4) & q)
    for nm in ('person_near', 'person_far', 'tripod', 'turnout_2'):
        row(f"the ride's {nm.replace('_', ' ')}, {a}-{b} px", rep & (D.tag == nm) & q) if (rep & (D.tag == nm)).any() else row(f"the ride's {nm.replace('_', ' ')}, {a}-{b} px", rep & q & np.array([nm in o for o in D.obj]))
for sp in ('dev25', 'check25'):
    m = pa & np.isin(D.y, (1, 2)) & (D.split == sp); L.append(f'\nDrawn objects called person, v25 half {sp[:-2]}: v25 {int((v[m] > TV).sum())} of {int(m.sum())}, identity {int(two[m].sum())} of {int(m.sum())}.')
open(sys.argv[4], 'w', encoding='utf-8').write('\n'.join(L) + '\n'); print('\n'.join(L))
