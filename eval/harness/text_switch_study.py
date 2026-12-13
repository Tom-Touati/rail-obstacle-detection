"""Study exp/accum-text, part B (measurement only, not wired into any decision): dino.txt (the model v38e already loads) on the namer's crop of every
echo that v38e calls 'object at switch', scored against text prompts that were written down BEFORE any score was looked at:
    margin = logsumexp(scale * object prompts) - logsumexp(scale * empty prompts)    (the namer's own whole-crop embedding: class token + patch mean)
Groups: ride echoes with the word that later became 'person' (the workers) / that never did (the empty switch echoes); external echoes with the word, labelled by
the package's own objects (a real thing within max(5 m, 3 %)) or else empty. Nothing is fitted. Never reads evaluate.py.
    . env.sh; $PY text_switch_study.py CROPDIR ROWSDIR OUT.json"""
import glob, io, json, os, sys
import cv2
import numpy as np

OBJ = ['an object lying on a railway switch', 'a person standing on railway tracks', 'an obstacle on the rails at a railway turnout', 'a box lying on railway tracks']
EMPTY = ['an empty railway switch', 'empty railway tracks with a turnout', 'railway tracks with nothing on them', 'railway points and rails with no objects']
BANDS = [(0, 150), (150, 300), (300, 700)]


def model():
    import torch
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    m = torch.hub.load('facebookresearch/dinov2', 'dinov2_vitl14_reg4_dinotxt_tet1280d20h24l').to(dev).eval()
    sys.path.insert(0, os.path.join(torch.hub.get_dir(), 'facebookresearch_dinov2_main'))
    from dinov2.hub.text.tokenizer import Tokenizer
    vp = os.path.expanduser(os.environ['DTXT_VOCAB']); tok = Tokenizer(vocab_path=io.BytesIO(open(vp, 'rb').read())).tokenize(OBJ + EMPTY).to(dev)
    with torch.no_grad(): T = torch.nn.functional.normalize(m.encode_text(tok).float(), dim=-1)
    mean = torch.tensor([0.485, 0.456, 0.406], device=dev).view(1, 3, 1, 1); std = torch.tensor([0.229, 0.224, 0.225], device=dev).view(1, 3, 1, 1); sc = float(m.logit_scale.exp())

    def score(crops):
        x = torch.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).to(dev).permute(0, 3, 1, 2).float() / 255.0; x = (x - mean) / std
        with torch.no_grad():
            c, p = m.get_visual_class_and_patch_tokens(x); e = torch.nn.functional.normalize(torch.cat([c.float(), p.float().mean(1)], -1), dim=-1)
        S = (e @ T.T).cpu().numpy() * sc; n = len(OBJ)
        return np.logaddexp.reduce(S[:, :n], 1) - np.logaddexp.reduce(S[:, n:], 1)
    return score


def auc(pos, neg):
    if not pos or not neg: return None
    p = np.array(pos)[:, None]; q = np.array(neg)[None, :]; return float(np.mean((p > q) + 0.5 * (p == q)))


def main(cropdir, rowsdir, outp):
    import eval30 as E
    score = model(); recs = []
    for d in sorted(glob.glob(os.path.join(cropdir, '*'))):
        pn = os.path.basename(d); meta = [json.loads(l) for l in open(os.path.join(d, 'meta.jsonl'), encoding='utf-8') if l.strip()]
        # the word 'object at switch' from the track's own state (at a switch, class object / infrastructure), so that a package still playing can be read
        became = {m['id'] for m in meta if m['cls'] == 'person'}
        meta = [m for m in meta if m['atsw'] and m['cls'] in ('object', 'infrastructure')]
        if not meta: continue
        pk = None if pn == 'ride' else E.package(pn)
        for j in range(0, len(meta), 32):
            b = meta[j:j + 32]; mg = score([cv2.imread(os.path.join(d, m['fn'])) for m in b])
            for m, g in zip(b, mg):
                if pk is None: grp = 'ride worker' if m['id'] in became else 'ride empty switch'
                else:
                    oz = [(o['cls'], o['z'].get(str(m['k']))) for o in pk['objects']]; hit = [c for c, z in oz if z is not None and abs(m['z'] - z) <= max(5.0, 0.03 * z)]
                    grp = f'ext thing ({hit[0]})' if hit else 'ext empty switch'
                recs.append(dict(pk=pn, k=m['k'], id=m['id'], z=m['z'], margin=round(float(g), 3), grp=grp, fn=m['fn']))
    res = dict(prompts=dict(object=OBJ, empty=EMPTY), records=recs, auc={})
    is_obj = lambda g: g == 'ride worker' or g.startswith('ext thing')
    for a, b in BANDS:
        for name, sel in [('all', lambda r: True), ('ride', lambda r: r['pk'] == 'ride'), ('external', lambda r: r['pk'] != 'ride')]:
            R = [r for r in recs if a <= r['z'] < b and sel(r)]; pos = [r['margin'] for r in R if is_obj(r['grp'])]; neg = [r['margin'] for r in R if not is_obj(r['grp'])]
            res['auc'][f'{a}-{b} {name}'] = dict(auc=auc(pos, neg), n_obj=len(pos), n_empty=len(neg))
    json.dump(res, open(outp, 'w', encoding='utf-8'), indent=1)
    for k, v in res['auc'].items(): print(k, v)
    import collections
    for g, n in collections.Counter((r['pk'], r['grp']) for r in recs).items(): print(g, n)


if __name__ == '__main__':
    main(*sys.argv[1:4])
