"""Step 8.11: more prompts for CLIP's NAME, on the cached crops of calib8_set.py (text encoder only; views plain1 and ell1o = ring on the region).
  person          the old prompt + variants, probabilities summed into 'person'
  infrastructure  expected railway furniture as its own answer (summed); a crop whose top answer is infrastructure with p >= 0.5 is named
                  'infrastructure' (not an object, held below the alarm)
  wordings        A = 'a photo of <x>'   B = '<x> on a railway track, seen from a train'   AB = both (ensemble: all prompts in one softmax)
Printed per wording, view and size bin (DEV): persons right / non-person objects right / positives called infrastructure;
clear and switch + branch crops: named 'person' / named any object / called infrastructure.
    python prompts8.py DIR   -> DIR/prompts8.json"""
import json, os, sys

import numpy as np

import calib8_eval as C
from variants import naming as N
from variants.veto import SWITCH, CROSS

from variants.words8 import PERSON, INFRA, WORD  # noqa: E402


def fold(P, n_old, ncls, n_person, n_infra, reps):
    """probabilities over [old prompts, (person variants, infra) x reps] -> [classes..., old background..., infrastructure]"""
    out = np.zeros((len(P), n_old + 1), np.float32); out[:, :n_old] = P[:, :n_old]; k = n_old
    for _ in range(reps): out[:, 0] += P[:, k:k + n_person].sum(1); out[:, n_old] += P[:, k + n_person:k + n_person + n_infra].sum(1); k += n_person + n_infra
    return out


if __name__ == '__main__':
    D = sys.argv[1]; M = json.load(open(os.path.join(D, 'calib8_meta.json'), encoding='utf-8')); Z = np.load(os.path.join(D, 'calib8_emb.npz')); nm = N.Namer(res=1.0, fast=True, extra_bg=SWITCH + CROSS); names = nm.names; n_old = len(names); ncls = nm.ncls; t = nm.t; out = {}
    assert names[0] == 'person'
    def text(L):
        with t.no_grad(): e = nm.m.get_text_features(**nm.proc(text=L, return_tensors='pt', padding=True).to(nm.dev)); return t.nn.functional.normalize(N.vec(e).float(), dim=-1).cpu().numpy()
    TX = {w: text([f(x) for x in PERSON + INFRA]) for w, f in WORD.items()}
    for w in ('old', 'A', 'B', 'AB'):
        Tn = np.concatenate([nm.T] + ([] if w == 'old' else [TX[k] for k in w])); reps = 0 if w == 'old' else len(w)
        for view in ('plain1', 'ell1o'):
            P = fold(C.probs(100 * Z[view].astype(np.float32) @ Tn.T), n_old, ncls, len(PERSON), len(INFRA), reps); k = P.argmax(1); top = P.max(1); obj = (k < ncls) & (top >= 0.5); inf = (k == n_old) & (top >= 0.5); line = []
            for b in range(1, 6):
                I = [i for i, x in enumerate(M) if x['split'] == 'DEV' and x['bin'] == b]; d = {}
                for g in ('person', 'object'):
                    J = [i for i in I if C.GROUPS[g](M[i])]
                    if J: d[g] = (len(J), round(float(np.mean([obj[i] and names[k[i]] == M[i]['cls'] for i in J])), 2), round(float(inf[J].mean()), 2))
                for c, cats in (('clear', ('clear',)), ('switch', ('switch', 'branch'))):
                    J = [i for i in I if M[i]['cat'] in cats]
                    if J: d[c] = (len(J), round(float(np.mean(obj[J] & (k[J] == 0))), 3), round(float(obj[J].mean()), 3), round(float(inf[J].mean()), 3))
                out[f'{w} {view} {b}'] = d; line.append(f"b{b} P {d.get('person', '-')} O {d.get('object', '-')} c {d.get('clear', '-')} s {d.get('switch', '-')}")
            print(f'{w:3s} {view:6s}', ' | '.join(line))
    json.dump(out, open(os.path.join(D, 'prompts8.json'), 'w', encoding='utf-8'), indent=1)
    np.savez(os.path.join(D, 'prompts8_text.npz'), **TX)
