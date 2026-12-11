"""N20 training. All patches live on the GPU as bytes, so the loader needs no CPU worker.
    python train.py --data coco.npz rail1.npz ... --net r18 --out run1 --minutes 10 [--teacher run3] [--init run2]"""
import argparse, json, math, os, pickle, time
import numpy as np
import torch
import torch.nn.functional as F
import net as NN
from net import N, PX, FX, FY, ST


def load(ps):
    x, hp, rows, meta = [], [], [], []
    for p in ps:
        z = np.load(p); x.append(z['x']); hp.append(z['hp']); rows.append(z['rows']); meta += pickle.load(open(p[:-4] + '_meta.pkl', 'rb'))
    return np.concatenate(x), np.concatenate(hp), np.concatenate(rows), meta


def batch(X, HP, R, ix, aug, g):
    """-> network pictures, targets (B, 2, n, n), weights of the person map"""
    B = len(ix); dev = X.device; r = lambda lo, hi, *s: torch.rand(B, *s, device=dev, generator=g) * (hi - lo) + lo; hp = HP[ix]; k = hp / PX * (r(.88, 1.14) if aug else 1); fl = torch.where(r(0, 1) < .5, -1.0, 1.0) if aug else torch.ones(B, device=dev); th = r(-.07, .07) if aug else torch.zeros(B, device=dev); du, dv = (r(-5, 5), r(-5, 5)) if aug else (torch.zeros(B, device=dev),) * 2
    c, s = torch.cos(th), torch.sin(th); L = torch.stack([torch.stack([k * c * fl, -k * s], -1), torch.stack([k * s * fl, k * c], -1)], 1); o = torch.tensor([FX, FY], device=dev) + torch.stack([du, dv], -1); t = torch.tensor([48., 70.], device=dev) - (L @ o[..., None])[..., 0]; A = torch.cat([L, t[..., None]], -1)
    x = NN.sample(X[ix].permute(0, 3, 1, 2).flip(1).float(), A)
    if aug:
        m = x.mean((2, 3), keepdim=True); x = m + (x - m) * r(.6, 1.3, 1, 1, 1) + r(-25, 25, 1, 1, 1); x = x * (1 + r(-.08, .08, 3, 1, 1)); gr = x.mean(1, keepdim=True); x = torch.where(r(0, 1, 1, 1, 1) < .12, gr.expand_as(x), gr + (x - gr) * r(.5, 1.3, 1, 1, 1)); x = x + torch.randn(x.shape, device=dev, generator=g) * r(0, 4, 1, 1, 1); x = x.clamp(0, 255)
    n = N // ST; cc = torch.arange(n, device=dev) * ST + (ST - 1) / 2; q = R[ix]; Li = torch.linalg.inv(L); f = torch.einsum('bij,bkj->bki', Li, q[..., :2] - t[:, None]); h = q[..., 2] / k[:, None]; w = q[..., 3] / k[:, None]; fg = q[..., 4]; U = cc.view(1, 1, 1, n); V = cc.view(1, 1, n, 1); fx, fy = f[..., 0, None, None], f[..., 1, None, None]
    sg = .11 * h.clamp(16, 48)[..., None, None]; G = torch.exp(-.5 * (((U - fx) / sg) ** 2 + ((V - fy) / sg) ** 2)); size = (h > .6 * PX) & (h < 1.5 * PX); pos = (fg == 1) & size; T = torch.stack([(G * pos[..., None, None]).amax(1), (G * (fg == 3)[..., None, None]).amax(1)], 1)
    ig = ((fg == 2) | ((fg == 1) & ~size)); box = ((U - fx).abs() < .5 * w[..., None, None] + 4) & (V < fy + .35 * h[..., None, None]) & (V > fy - 1.1 * h[..., None, None]) & ig[..., None, None]; W = 1 - box.any(1).float(); W = torch.where(T[:, 0] > .3, torch.ones_like(W), W)
    return NN.norm(x), T, W


def loss(z, T, W):
    """penalty-reduced focal loss (as in CenterNet) on both maps; the object map counts a third"""
    z = z.float(); p = z.sigmoid().clamp(1e-5, 1 - 1e-5); out = []
    for c in (0, 1):
        t = T[:, c]; pos = (t > .8).float(); w = W if c == 0 else torch.ones_like(W); a = -(pos * (1 - p[:, c]) ** 2 * torch.log(p[:, c])); b = -((1 - pos) * (1 - t) ** 4 * p[:, c] ** 2 * torch.log(1 - p[:, c])); out.append(((a + b) * w).sum() / len(z))
    return out[0] + .33 * out[1]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--data', nargs='+'); ap.add_argument('--net', default='r18'); ap.add_argument('--out'); ap.add_argument('--minutes', type=float, default=10); ap.add_argument('--epochs', type=float, default=12); ap.add_argument('--bs', type=int, default=192); ap.add_argument('--lr', type=float, default=1e-3); ap.add_argument('--bb', type=float, default=1.0, help='learning rate factor of pretrained layers'); ap.add_argument('--init'); ap.add_argument('--teacher'); ap.add_argument('--weights', default='{}', help='json: sampling weight per "src/kind/paste"'); a = ap.parse_args()
    torch.manual_seed(20); dev = 'cuda'; torch.cuda.set_per_process_memory_fraction(5 / 15.0); x, hp, rows, meta = load(a.data); dv = np.array([m['src'] == 'coco' and int(m['place'][4:]) % 10 == 0 for m in meta]); W = json.loads(a.weights); sw = np.array([W.get(f"{m['src']}/{m['kind']}/{int(m['paste'])}", W.get(m['src'], 1.0)) for m in meta], float); sw[dv] = 0
    os.makedirs(a.out, exist_ok=True); X, HP, R, SW = torch.from_numpy(x).to(dev), torch.from_numpy(hp).to(dev), torch.from_numpy(rows).to(dev), torch.from_numpy(sw).to(dev); del x; g = torch.Generator(dev); g.manual_seed(20); net = NN.make(a.net).to(dev).to(memory_format=torch.channels_last)
    if a.init:
        net.load_state_dict(torch.load(f'{a.init}/net.pt', weights_only=True))
    teach = None
    if a.teacher:
        J = json.load(open(f'{a.teacher}/log.json')); teach = NN.make(J['net'], False).to(dev).eval(); teach.load_state_dict(torch.load(f'{a.teacher}/net.pt', weights_only=True))
    hd = [p for n, p in net.named_parameters() if n.startswith('h.') and p.requires_grad]; bb = [p for n, p in net.named_parameters() if not n.startswith('h.') and p.requires_grad]; opt = torch.optim.AdamW([dict(params=hd, lr=a.lr), dict(params=bb, lr=a.lr * a.bb)], weight_decay=.02); scaler = torch.amp.GradScaler(); n = int((sw > 0).sum()); total = int(a.epochs * n / a.bs); base = [q['lr'] for q in opt.param_groups]; t0 = time.time(); step = 0; run = []; D = torch.from_numpy(np.where(dv)[0]).to(dev)
    print('parameters', sum(p.numel() for p in net.parameters()) / 1e6, 'M, trained', sum(p.numel() for p in hd + bb) / 1e6, 'M; patches', n, 'steps', total, flush=True); ema = {k: v.detach().clone() for k, v in net.state_dict().items()}
    while True:
        fr = max(step / total, (time.time() - t0) / 60 / a.minutes)
        if fr >= 1:
            break
        for q, b in zip(opt.param_groups, base):
            q['lr'] = b * min(1, (step + 1) / 200) * (.5 + .5 * math.cos(math.pi * fr))
        net.train(); ix = torch.multinomial(SW, a.bs, replacement=False, generator=g); im, T, w = batch(X, HP, R, ix, True, g)
        with torch.autocast('cuda', dtype=torch.float16):
            z = net(im.to(memory_format=torch.channels_last))
        l = loss(z, T, w)
        if teach is not None:
            with torch.no_grad(), torch.autocast('cuda', dtype=torch.float16):
                q = teach(im)
            l = .5 * l + 1.5 * ((z.float().sigmoid() - q.float().sigmoid()) ** 2).sum((1, 2, 3)).mean()
        opt.zero_grad(set_to_none=True); scaler.scale(l).backward(); scaler.unscale_(opt); torch.nn.utils.clip_grad_norm_(hd + bb, 5); scaler.step(opt); scaler.update(); step += 1; run.append(float(l)) if step % 10 == 0 else None
        with torch.no_grad():
            d = min(.998, step / (step + 20))
            for k, v in net.state_dict().items():
                ema[k].mul_(d).add_(v, alpha=1 - d) if v.dtype.is_floating_point else ema[k].copy_(v)
        if step % 300 == 0 or step == 20:
            net.eval()
            with torch.no_grad(), torch.autocast('cuda', dtype=torch.float16):
                dl = np.mean([float(loss(net(i_), t_, w_)) for i_, t_, w_ in (batch(X, HP, R, D[j:j + a.bs], False, g) for j in range(0, len(D), a.bs))])
            print(f'step {step}/{total} {100 * fr:.0f} % {time.time() - t0:.0f} s train {np.mean(run[-30:]):.3f} held-out COCO {dl:.3f} peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB', flush=True)
    torch.save({k: v.half() if v.dtype == torch.float32 else v for k, v in ema.items()}, f'{a.out}/net.pt'); json.dump(dict(net=a.net, steps=step, minutes=round((time.time() - t0) / 60, 1), args=vars(a), patches=n, parameters=sum(p.numel() for p in net.parameters())), open(f'{a.out}/log.json', 'w'), indent=1); print('done', step, round(time.time() - t0), 's', flush=True)


if __name__ == '__main__':
    main()
