"""Study exp/blur-mark (measurement only, nothing wired into a decision): can the camera's dino.txt evidence for an echo be made specific to THAT echo?
Input: the namer's crops dumped by exp/accum-text's A30_CROPDIR hook (224 px, 2.8 m wide, centre 1 m above the foot point, foot point = the body owned by
the echo if any, else the echo's own row), or by exp/blur-mark's B30_CROPDIR hook (always at the echo's own row, view.row_of(range); meta also has the
owned body's foot row v_b). Either way the crop's foot row is row 192. Rules and prompts below were written before any score was looked at.
  raw     the crop as the namer sees it
  edge    (1a) Gaussian blur outside rows [foot - H_OBJ - W, foot + W]   W = 2 px at full resolution, H_OBJ = 2.0 m (both in crop pixels)
  others  (1b) blur the body box [r_o - H_OBJ - W, r_o + W] of every OTHER echo of the same picture whose foot row r_o (from its range, F_FOOT) lies in the crop
          and is more than W from this echo's foot row; this echo's own foot band [foot - W, foot + W] is never blurred
  marked  (2) a red horizontal bar across the rails (1.5 m wide, 0.15 m thick) at the foot row, scored with the 'at the red mark' prompts
margin = logsumexp(scale * object prompts) - logsumexp(scale * empty prompts), on the namer's embedding (class token + patch mean). Never reads evaluate.py.
    . env.sh; $PY blur_mark_study.py CROPDIR OUT.json"""
import collections, glob, io, json, os, sys, time
import cv2
import numpy as np

OBJ = ['an object lying on a railway switch', 'a person standing on railway tracks', 'an obstacle on the rails at a railway turnout', 'a box lying on railway tracks']
EMPTY = ['an empty railway switch', 'empty railway tracks with a turnout', 'railway tracks with nothing on them', 'railway points and rails with no objects']
OBJ_M = ['an object standing on the rails at the red mark', 'a person at the red mark']
EMPTY_M = ['empty rails at the red mark', 'an empty railway switch at the red mark']
BANDS = [(0, 150), (150, 300), (300, 700)]
F_PX, F_FOOT, FOOT, W_PX, H_OBJ, SIG = 4655.0, 10994.0, 192.0, 2.0, 2.0, 6.0      # fixed before any score


def geom(z):
    s = F_PX / max(z, 1.0); side = max(24.0, 2.8 * s); k = 224.0 / side
    return s, k, W_PX * k, H_OBJ * s * k                     # px/m, crop px per full px, W and H_OBJ in crop px


def blur_outside(im, keep):
    bl = cv2.GaussianBlur(im, (0, 0), SIG); out = bl.copy()
    for a, b in keep:
        a, b = int(max(0, np.floor(a))), int(min(224, np.ceil(b)))
        if b > a: out[a:b] = im[a:b]
    return out


def edge(im, z):
    _, _, w, h = geom(z); return blur_outside(im, [(FOOT - h - w, FOOT + w)])


def others(im, z, zs):
    _, k, w, h = geom(z); bl = cv2.GaussianBlur(im, (0, 0), SIG); out = im.copy(); n = 0
    for zo in zs:
        r = FOOT + (F_FOOT / zo - F_FOOT / z) * k
        if abs(r - FOOT) <= w or r < 0 or r - h > 224: continue
        a, b = int(max(0, r - h - w)), int(min(224, r + w)); out[a:b] = bl[a:b]; n += 1
    a, b = int(FOOT - w), int(np.ceil(FOOT + w)); out[a:b] = im[a:b]
    return out, n


def marked(im, z):
    s, k, _, _ = geom(z); out = im.copy(); hw = 0.75 * s * k; t = max(2, int(round(0.15 * s * k)))
    cv2.rectangle(out, (int(112 - hw), int(FOOT - t / 2)), (int(112 + hw), int(FOOT + t / 2)), (0, 0, 255), -1)
    return out


def model():
    import torch
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    m = torch.hub.load('facebookresearch/dinov2', 'dinov2_vitl14_reg4_dinotxt_tet1280d20h24l').to(dev).eval()
    sys.path.insert(0, os.path.join(torch.hub.get_dir(), 'facebookresearch_dinov2_main'))
    from dinov2.hub.text.tokenizer import Tokenizer
    vp = os.path.expanduser(os.environ['DTXT_VOCAB']); tok = Tokenizer(vocab_path=io.BytesIO(open(vp, 'rb').read())).tokenize(OBJ + EMPTY + OBJ_M + EMPTY_M).to(dev)
    with torch.no_grad(): T = torch.nn.functional.normalize(m.encode_text(tok).float(), dim=-1)
    mean = torch.tensor([0.485, 0.456, 0.406], device=dev).view(1, 3, 1, 1); std = torch.tensor([0.229, 0.224, 0.225], device=dev).view(1, 3, 1, 1); sc = float(m.logit_scale.exp())
    n1, n2, n3 = len(OBJ), len(OBJ) + len(EMPTY), len(OBJ) + len(EMPTY) + len(OBJ_M)

    def score(crops):
        x = torch.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).to(dev).permute(0, 3, 1, 2).float() / 255.0; x = (x - mean) / std
        with torch.no_grad():
            c, p = m.get_visual_class_and_patch_tokens(x); e = torch.nn.functional.normalize(torch.cat([c.float(), p.float().mean(1)], -1), dim=-1)
        if dev == 'cuda': torch.cuda.synchronize()
        S = (e @ T.T).cpu().numpy() * sc; L = np.logaddexp.reduce
        return L(S[:, :n1], 1) - L(S[:, n1:n2], 1), L(S[:, n2:n3], 1) - L(S[:, n3:], 1)
    return score


def auc(pos, neg):
    if not pos or not neg: return None
    p = np.array(pos)[:, None]; q = np.array(neg)[None, :]; return round(float(np.mean((p > q) + 0.5 * (p == q))), 3)


def main(cropdir, outp):
    import eval30 as E
    score = model(); recs = []; tm = collections.defaultdict(float); nimg = 0
    for d in sorted(glob.glob(os.path.join(cropdir, '*'))):
        pn = os.path.basename(d); allm = [json.loads(l) for l in open(os.path.join(d, 'meta.jsonl'), encoding='utf-8') if l.strip()]
        became = {m['id'] for m in allm if m['cls'] == 'person'}; byk = collections.defaultdict(list)
        for m in allm: byk[m['k']].append(m)
        meta = [m for m in allm if m['atsw'] and m['cls'] in ('object', 'infrastructure')]
        if not meta: continue
        pk = None if pn == 'ride' else E.package(pn)
        for j in range(0, len(meta), 32):
            b = meta[j:j + 32]; ims = [cv2.imread(os.path.join(d, m['fn'])) for m in b]
            t0 = time.perf_counter(); V = dict(raw=ims, edge=[edge(im, m['z']) for im, m in zip(ims, b)]); tm['edge_cpu'] += time.perf_counter() - t0
            t0 = time.perf_counter(); oo = [others(im, m['z'], [o['z'] for o in byk[m['k']] if o['id'] != m['id']]) for im, m in zip(ims, b)]; V['others'] = [o[0] for o in oo]; tm['others_cpu'] += time.perf_counter() - t0
            t0 = time.perf_counter(); V['marked'] = [marked(im, m['z']) for im, m in zip(ims, b)]; tm['marked_cpu'] += time.perf_counter() - t0
            out = {}
            for v, xs in V.items():
                t0 = time.perf_counter(); out[v] = score(xs); tm['gpu_' + v] += time.perf_counter() - t0
            nimg += len(b)
            for i, m in enumerate(b):
                if pk is None: grp = 'ride worker' if m['id'] in became else 'ride empty switch'
                else:
                    oz = [(o['cls'], o['z'].get(str(m['k']))) for o in pk['objects']]; hit = [c for c, z in oz if z is not None and abs(m['z'] - z) <= max(5.0, 0.03 * z)]
                    grp = f'ext thing ({hit[0]})' if hit else 'ext empty switch'
                recs.append(dict(pk=pn, k=m['k'], id=m['id'], z=m['z'], grp=grp, fn=m['fn'], n_others=oo[i][1], dv_body=None if m.get('v_b') is None else round(m['v_b'] - m['v_e'], 2),
                                 raw=round(float(out['raw'][0][i]), 3), edge=round(float(out['edge'][0][i]), 3), others=round(float(out['others'][0][i]), 3),
                                 marked=round(float(out['marked'][1][i]), 3), raw_mprompt=round(float(out['raw'][1][i]), 3)))
    is_obj = lambda g: g == 'ride worker' or g.startswith('ext thing')
    res = dict(prompts=dict(object=OBJ, empty=EMPTY, object_marked=OBJ_M, empty_marked=EMPTY_M), numbers=dict(W_PX=W_PX, H_OBJ=H_OBJ, SIG=SIG, FOOT=FOOT),
               ms_per_crop={k: round(1000 * v / max(nimg, 1), 3) for k, v in tm.items()}, n=nimg, auc={}, ride_median={}, records=recs)
    for a, b in BANDS:
        for name, sel in [('ride', lambda r: r['pk'] == 'ride'), ('external', lambda r: r['pk'] != 'ride')]:
            R = [r for r in recs if a <= r['z'] < b and sel(r)]
            for meth in ['raw', 'edge', 'others', 'marked', 'raw_mprompt']:
                pos = [r[meth] for r in R if is_obj(r['grp'])]; neg = [r[meth] for r in R if not is_obj(r['grp'])]
                res['auc'][f'{a}-{b} {name} {meth}'] = dict(auc=auc(pos, neg), n_obj=len(pos), n_empty=len(neg))
        R = [r for r in recs if a <= r['z'] < b and r['pk'] == 'ride']
        for g in ['ride worker', 'ride empty switch']:
            for meth in ['raw', 'edge', 'others', 'marked']:
                x = [r[meth] for r in R if r['grp'] == g]
                res['ride_median'][f'{a}-{b} {g} {meth}'] = None if not x else round(float(np.median(x)), 3)
    json.dump(res, open(outp, 'w', encoding='utf-8'), indent=1)
    for k, v in res['auc'].items(): print(k, v)
    for k, v in res['ride_median'].items(): print(k, v)
    print(res['ms_per_crop'], nimg, 'others blurred in', sum(r['n_others'] > 0 for r in recs))


if __name__ == '__main__':
    main(*sys.argv[1:3])
