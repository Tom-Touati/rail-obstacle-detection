"""Night 2: dino.txt (DINOv2 ViT-L/14 with registers + text tower, official torch.hub entry of facebookresearch/dinov2, Apache-2.0; dinotxt16.py's prompts)
as the NAMER of a track that the camera already calls a thing. It is not evidence (RESULTS.md 16.8: AUC 0.74 against 0.92-0.94 for the k-NN share).
One 224 px crop per track (the box of naming.Namer.box: 2.8 m wide, its centre 1 m above the foot), plain; the whole-crop score (class token + patch mean)
against the class prompts and the background prompts. Runs on the GPU if there is one, else on the CPU; scores are kept per crop (SW_CACHE/dtxt, SHA-1 of the
crop: pure memo). TORCH_HOME must hold the hub folder; its tokenizer needs ftfy."""
import hashlib, os, sys

import cv2
import numpy as np


class Txt:
    def __init__(self):
        import dinotxt16 as DT
        self.NAMES = DT.NAMES; self.TEXT = DT.TEXT; self.nc = len(DT.NAMES); self.m = None; self._scale = None
        self.dir = os.environ.get('SW_CACHE'); self.ro = [os.path.expanduser(p) for p in os.environ.get('SW_CACHE_RO', '').split(':') if p]; self.stat = dict(hit=0, miss=0)
        if os.environ.get('DTXT_EAGER') == '1': self.load()                                   # a live run loads the model in the constructor, not in a picture

    def load(self):
        """the model, on the first crop that is not in the store (a replay from the store never loads it); the text tower is dropped after the prompts are encoded"""
        if self.m is not None: return
        import torch
        self.t = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.m = torch.hub.load('facebookresearch/dinov2', 'dinov2_vitl14_reg4_dinotxt_tet1280d20h24l').to(self.dev).eval()
        sys.path.insert(0, os.path.join(torch.hub.get_dir(), 'facebookresearch_dinov2_main'))
        from dinov2.hub.text.tokenizer import Tokenizer
        vp = os.path.expanduser(os.environ.get('DTXT_VOCAB') or os.path.join(torch.hub.get_dir(), 'bpe_simple_vocab_16e6.txt.gz'))      # the tokenizer's vocabulary: fetched once from the model's own address, then read from disk
        if not os.path.exists(vp):
            import requests
            r = requests.get('https://dl.fbaipublicfiles.com/dinov2/thirdparty/bpe_simple_vocab_16e6.txt.gz'); r.raise_for_status(); open(vp, 'wb').write(r.content)
        import io
        tok = Tokenizer(vocab_path=io.BytesIO(open(vp, 'rb').read())).tokenize(self.TEXT).to(self.dev)
        with torch.no_grad(): T = self.m.encode_text(tok).float()
        self.Tc = torch.nn.functional.normalize(T, dim=-1); self._scale = float(self.m.logit_scale.exp())
        try: self.m.text_model = None; import gc; gc.collect()
        except Exception: pass
        if self.dev == 'cuda': self.m = self.m.half()
        self.mean = torch.tensor([0.485, 0.456, 0.406], device=self.dev).view(1, 3, 1, 1); self.std = torch.tensor([0.229, 0.224, 0.225], device=self.dev).view(1, 3, 1, 1)
        if self.dir: os.makedirs(os.path.join(self.dir, 'dtxt'), exist_ok=True); open(os.path.join(self.dir, 'dtxt', 'scale.txt'), 'w', encoding='utf-8').write(repr(self._scale))

    @property
    def scale(self):
        """the model's own temperature (kept beside the stored scores, so that a replay from the store does not load the model for it)"""
        if self._scale is None:
            for d in ([self.dir] if self.dir else []) + self.ro:
                q = os.path.join(d, 'dtxt', 'scale.txt')
                if os.path.exists(q): self._scale = float(open(q, encoding='utf-8').read()); break
            else: self.load()
        return self._scale

    def _net(self, crops):
        t = self.t; x = t.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).to(self.dev).permute(0, 3, 1, 2).float() / 255.0; x = (x - self.mean) / self.std
        with t.no_grad():
            c, p = self.m.get_visual_class_and_patch_tokens(x.half() if self.dev == 'cuda' else x); c = c.float(); p = p.float()
        e = t.nn.functional.normalize(t.cat([c, p.mean(1)], -1), dim=-1); return (e @ self.Tc.T).cpu().numpy()

    def __call__(self, crops):
        """224 px BGR crops -> score vectors (len(TEXT)) of the whole crop"""
        out = [None] * len(crops); P = []
        for i, c in enumerate(crops):
            h = hashlib.sha1(np.ascontiguousarray(c).tobytes()).hexdigest(); rel = os.path.join('dtxt', h[:2], h + '.npy'); P.append(rel)
            for d in ([self.dir] if self.dir else []) + self.ro:
                q = os.path.join(d, rel)
                if os.path.exists(q): out[i] = np.load(q).astype(np.float32); break
        todo = [i for i, o in enumerate(out) if o is None]; self.stat['hit'] += len(crops) - len(todo); self.stat['miss'] += len(todo)
        if todo:
            self.load()
            for i, s in zip(todo, self._net([crops[i] for i in todo])):
                out[i] = s.astype(np.float32)
                if self.dir: q = os.path.join(self.dir, P[i]); os.makedirs(os.path.dirname(q), exist_ok=True); tmp = f'{q}.{os.getpid()}.tmp.npy'; np.save(tmp, s.astype(np.float16)); os.replace(tmp, q)
        return out

    def read(self, m):
        """mean score vector -> (log-odds 'a class prompt against a background prompt' at the model's temperature, index of the best prompt)"""
        return float(np.logaddexp.reduce(self.scale * m[:self.nc]) - np.logaddexp.reduce(self.scale * m[self.nc:])), int(np.argmax(m))


def cut(img, u, v, s):
    """the namer's crop: a square 2.8 m wide (at least 24 px) whose centre lies 1 m above the foot point (u, v); s = pixels per metre there; 224 px"""
    side = max(24.0, 2.8 * s); x0, y0 = u - side / 2, v - s - side / 2; M = np.array([[224.0 / side, 0, -x0 * 224.0 / side], [0, 224.0 / side, -y0 * 224.0 / side]])
    return cv2.warpAffine(img, M, (224, 224), flags=cv2.INTER_CUBIC if side < 224 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
