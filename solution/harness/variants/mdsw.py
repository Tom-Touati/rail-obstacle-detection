"""mdsw (v42): the switch word from a learned masked-DINOv3 reconstruction between the rails (night_b exp/mdino: mdino2.py / mdino_final.py).
Artefact rail_models/mdino_switch.npz (fp16 weights + tables + constants): one masked-ROI model trained on the clear track of all external DEV
recordings (never HELD, never the ride); clear-track normalisation (mean / spread per range bin and ROI column) and its q99 level; threshold =
equal-error point of objects-at-switch vs empty-switch samples of all LORO recordings, scored out-of-sample by fold models (o_mdino_cc.md).
Per picture and echo at a switch (called only for those): the strip's DINOv3 features (the strip detector's own, variants/dino16.py, else computed
here from the same strip), ROI = the 5 middle columns x 4 rows, ring of 2 patches, ONE hidden block 2x3 slid over every ROI placement that
touches the rows around the echo's foot (foot rows +-3 rows), all windows in one fp16 batch; per-patch error normalised, level q99, the
8-connected component of hot ROI patches that touches the foot rows (0.33 m below .. 1.33 m above the foot) with the largest summed excess;
score = log1p(summed excess x ground area of each patch, m^2). The caller averages the scores of pictures k, k-2, k-4 and compares with the
threshold. Nothing here knows a class, a colour or the ride."""
import json, math, os

import numpy as np

P_, RES, NC, RR, RC, MG = 16, 48.0, 15, 4, 5, 2; WR, WC = RR + 2 * MG, RC + 2 * MG; C0 = (NC - WC) // 2; BH, BW = 2, 3
PATH = os.environ.get('MDSW_MODEL', os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'rail_models', 'mdino_switch.npz'))


def _build(torch, D=384, d=192):
    nn = torch.nn

    def pe(z, x, dim=16):
        fr = torch.exp(torch.linspace(0, math.log(64), dim // 2, device=z.device)); a = torch.log(z.clamp(min=1.0))[..., None] * fr * 0.5; b = x[..., None] * fr * 0.6
        return torch.cat([a.sin(), a.cos(), b.sin(), b.cos()], -1)

    class Net(nn.Module):
        def __init__(s):
            super().__init__()
            s.inp = nn.Sequential(nn.LayerNorm(D), nn.Linear(D, d)); s.pos = nn.Linear(32, d); s.mtok = nn.Parameter(torch.zeros(d)); s.roi = nn.Parameter(torch.zeros(2, d))
            s.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, 4, 2 * d, 0.0, batch_first=True, norm_first=True, activation='gelu'), 4, enable_nested_tensor=False)
            s.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, D))

        def forward(s, X, Z, pad, hid, xc):
            B = X.shape[0]; dev = X.device; xl = ((xc.float() - (NC - 1) / 2) / 3.0)[:, None, :].expand(B, WR, WC)
            pos = s.pos(pe(Z[:, :, None].expand(B, WR, WC), xl))
            T = torch.where(hid[..., None], s.mtok.expand(B, WR, WC, -1), s.inp(X.float())) + pos
            inroi = torch.zeros(WR, WC, dtype=torch.long, device=dev); inroi[MG:MG + RR, MG:MG + RC] = 1; T = T + s.roi[inroi]
            return s.out(s.enc(T.reshape(B, WR * WC, -1), src_key_padding_mask=pad.reshape(B, -1))).reshape(B, WR, WC, -1)
    return Net()


def _comps(hot):
    H, W = hot.shape; lab = np.zeros(hot.shape, int); out = []
    for r in range(H):
        for c in range(W):
            if hot[r, c] and not lab[r, c]:
                k = len(out) + 1; st = [(r, c)]; lab[r, c] = k; cells = []
                while st:
                    y, x = st.pop(); cells.append((y, x))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            yy, xx = y + dy, x + dx
                            if 0 <= yy < H and 0 <= xx < W and hot[yy, xx] and not lab[yy, xx]: lab[yy, xx] = k; st.append((yy, xx))
                out.append(np.array(cells))
    return out


class Scorer:
    def __init__(self):
        import torch
        self.t = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'; z = np.load(PATH)
        self.net = _build(torch); self.net.load_state_dict({k[3:]: torch.from_numpy(z[k].astype(np.float32)) for k in z.files if k.startswith('w__')}); self.net.to(self.dev).eval()
        self.bins, self.mu, self.sd, self.q = z['bins'], z['mu'], z['sd'], z['q99']; self.thr = float(z['threshold']); self.consts = json.loads(str(z['consts'])); self.dino = None
        hm = []
        for y in range(RR - BH + 1):
            for x in range(RC - BW + 1):
                m = np.zeros((WR, WC), bool); m[MG + y:MG + y + BH, MG + x:MG + x + BW] = True; hm.append(m)
        self.hm = np.stack(hm)

    def warm(self, zr, cam):
        """first-call warm-up at construction (CUDA kernels, allocator): one score on random unit features"""
        t = self.t; F = t.nn.functional.normalize(t.randn(len(zr), NC, 384, device=self.dev), dim=-1); self.score(F, np.asarray(zr), float(np.median(zr)), cam)
        if self.dev == 'cuda': t.cuda.synchronize()

    def submit(self, F, zr, z, cam):
        """mdsw_lag: the score in a worker thread and its own CUDA stream (it waits for the work already queued on the caller's stream)"""
        t = self.t
        if getattr(self, 'pool', None) is None:
            import concurrent.futures as cf
            self.pool = cf.ThreadPoolExecutor(1); self.stream = t.cuda.Stream() if self.dev == 'cuda' else None
        if self.stream is not None: self.stream.wait_stream(t.cuda.current_stream())
        zr = np.array(zr)

        def run():
            if self.stream is None: return self.score(F, zr, z, cam)
            with t.cuda.stream(self.stream): r = self.score(F, zr, z, cam)
            return r
        return self.pool.submit(run)

    def feats(self, st):
        """DINOv3 ViT-S/16 unit patch features of a strip (only when the strip detector's own are not at hand)"""
        t = self.t
        if self.dino is None:
            from transformers import AutoModel
            self.dino = AutoModel.from_pretrained(os.path.expanduser(os.environ.get('D16_V3', 'facebook/dinov3-vits16-pretrain-lvd1689m'))).to(self.dev).eval()
            if self.dev == 'cuda': self.dino = self.dino.half()
            self.mean = t.tensor([0.485, 0.456, 0.406], device=self.dev).view(1, 3, 1, 1); self.std = t.tensor([0.229, 0.224, 0.225], device=self.dev).view(1, 3, 1, 1)
        x = t.from_numpy(np.ascontiguousarray(st[:, :, ::-1])).to(self.dev).permute(2, 0, 1)[None].float() / 255.0; x = (x - self.mean) / self.std
        with t.no_grad(): h = self.dino(pixel_values=x.half() if self.dev == 'cuda' else x).last_hidden_state[0, 5:].float()
        return t.nn.functional.normalize(h, dim=-1).view(st.shape[0] // P_, st.shape[1] // P_, -1)

    def score(self, F, zr, z, cam):
        """F: (nr, 15, 384) unit features (torch, on the device) of this picture's strip; zr: range of every strip row's centre; z: echo range -> score or None"""
        t = self.t; nr = len(zr)
        if F is None or F.shape[0] != nr or not (zr[-1] * 0.9 <= z <= zr[0] * 1.1): return None
        rows = np.nonzero((zr >= z / (1 + 0.33 / cam)) & (zr <= z / max(1 - 1.33 / cam, 0.05)))[0]
        if len(rows) == 0: rows = np.array([int(np.argmin(np.abs(zr - z)))])
        lo, hi = max(int(rows.min()) - 3, 0), min(int(rows.max()) + 3, nr - 1); r0s = np.arange(max(lo - RR + 1, 0), min(hi, nr - RR) + 1)
        R = np.repeat(r0s, len(self.hm)); Hm = np.tile(self.hm, (len(r0s), 1, 1)); rr = R[:, None] + np.arange(-MG, RR + MG)[None]; pad = (rr < 0) | (rr >= nr)
        T = lambda a: t.from_numpy(a).to(self.dev); ri = T(np.clip(rr, 0, nr - 1))
        X = F[ri][:, :, C0:C0 + WC]; Zw = T(zr.astype(np.float32))[ri]; padw = T(pad)[:, :, None].expand(len(R), WR, WC); xc = t.arange(C0, C0 + WC, device=self.dev)[None].expand(len(R), WC)
        with t.no_grad():
            with t.autocast(self.dev, dtype=t.float16, enabled=self.dev == 'cuda'): Pd = self.net(X, Zw, padw, T(Hm), xc)
            e = (1 - t.nn.functional.cosine_similarity(Pd.float(), X.float(), dim=-1)).cpu().numpy()
        S = np.zeros((nr, RC)); N = np.zeros((nr, RC)); m = Hm[:, MG:MG + RR, MG:MG + RC]
        for j in range(len(R)): S[R[j]:R[j] + RR] += m[j] * e[j, MG:MG + RR, MG:MG + RC]; N[R[j]:R[j] + RR] += m[j]
        bi = np.digitize(np.log(zr), self.bins); Zn = (S / np.maximum(N, 1) - self.mu[bi]) / self.sd[bi]
        hot = np.zeros((nr, RC), bool); hot[lo:hi + 1] = (Zn > self.q[bi])[lo:hi + 1]
        best, bex = 0.0, -1.0                                                              # the component with the largest summed excess; its excess x ground area
        for cc in _comps(hot):
            if not np.isin(cc[:, 0], rows).any(): continue
            ex = Zn[cc[:, 0], cc[:, 1]] - self.q[bi][cc[:, 0], cc[:, 1]]; sc = (1 / 3.0) * z / zr[cc[:, 0]]
            if float(ex.sum()) > bex: bex, best = float(ex.sum()), float(np.sum(ex * sc ** 2))
        return float(np.log1p(max(best, 0.0)))
