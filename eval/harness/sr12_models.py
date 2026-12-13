"""Step 12: pretrained super-resolution networks for the far crop, in plain torch (no mmcv / basicsr install). Nothing is trained here.
Weights (official releases, loaded with weights_only=True; folder SR_WEIGHTS):
  RealESRGAN_x4plus.pth                                  github.com/xinntao/Real-ESRGAN release v0.1.0          BSD-3-Clause
  003_realSR_BSRGAN_DFO_s64w8_SwinIR-M_x4_GAN.pth        github.com/JingyunLiang/SwinIR release v0.0            Apache-2.0
  realbasicvsr_c64b20_1x30x8_lr5e-5_150k_reds_...pth     download.openmmlab.com/mmediting/restorers/real_basicvsr     Apache-2.0 (MMagic)
  basicvsr_plusplus_c64n7_8x1_600k_reds4_...pth          download.openmmlab.com/mmediting/restorers/basicvsr_plusplus Apache-2.0 (MMagic)
RRDBNet follows BasicSR's rrdbnet_arch.py; BasicVSR, RealBasicVSR, BasicVSR++ and SPyNet follow MMagic's basicvsr_net.py, real_basicvsr_net.py and
basicvsr_plusplusnet.py (Apache-2.0) with mmcv's ConvModule / ModulatedDeformConv2d replaced by torch / torchvision.ops.deform_conv2d; the
parameter names are kept, so the official checkpoints load with strict=True. SwinIR's own network file (network_swinir.py of the official
repository, Apache-2.0) is imported from SR_SRC; its three timm helpers are supplied here."""
import os, sys, types

import torch
import torch.nn as nn
import torch.nn.functional as F

W = os.environ.get('SR_WEIGHTS', os.path.expanduser('~/harness_sr/weights'))
SRC = os.environ.get('SR_SRC', os.path.expanduser('~/harness_sr/src'))
FILES = dict(resrgan='RealESRGAN_x4plus.pth', swinir='003_realSR_BSRGAN_DFO_s64w8_SwinIR-M_x4_GAN.pth',
             rbvsr='realbasicvsr_c64b20_1x30x8_lr5e-5_150k_reds_20211104-52f77c2c.pth', bvsrpp='basicvsr_plusplus_c64n7_8x1_600k_reds4_20210217-db622b2f.pth')


# ---------------------------------------------------------------- Real-ESRGAN (RRDBNet x4)
class RDB(nn.Module):
    def __init__(s, nf=64, gc=32):
        super().__init__()
        for i in range(5): setattr(s, f'conv{i + 1}', nn.Conv2d(nf + i * gc, gc if i < 4 else nf, 3, 1, 1))
        s.l = nn.LeakyReLU(0.2, True)

    def forward(s, x):
        x1 = s.l(s.conv1(x)); x2 = s.l(s.conv2(torch.cat((x, x1), 1))); x3 = s.l(s.conv3(torch.cat((x, x1, x2), 1))); x4 = s.l(s.conv4(torch.cat((x, x1, x2, x3), 1)))
        return s.conv5(torch.cat((x, x1, x2, x3, x4), 1)) * 0.2 + x


class RRDB(nn.Module):
    def __init__(s, nf=64, gc=32):
        super().__init__(); s.rdb1, s.rdb2, s.rdb3 = RDB(nf, gc), RDB(nf, gc), RDB(nf, gc)

    def forward(s, x): return s.rdb3(s.rdb2(s.rdb1(x))) * 0.2 + x


class RRDBNet(nn.Module):
    def __init__(s, nf=64, nb=23, gc=32):
        super().__init__()
        s.conv_first = nn.Conv2d(3, nf, 3, 1, 1); s.body = nn.Sequential(*[RRDB(nf, gc) for _ in range(nb)]); s.conv_body = nn.Conv2d(nf, nf, 3, 1, 1)
        s.conv_up1, s.conv_up2, s.conv_hr, s.conv_last = nn.Conv2d(nf, nf, 3, 1, 1), nn.Conv2d(nf, nf, 3, 1, 1), nn.Conv2d(nf, nf, 3, 1, 1), nn.Conv2d(nf, 3, 3, 1, 1); s.l = nn.LeakyReLU(0.2, True)

    def forward(s, x):
        f = s.conv_first(x); f = f + s.conv_body(s.body(f))
        f = s.l(s.conv_up1(F.interpolate(f, scale_factor=2, mode='nearest'))); f = s.l(s.conv_up2(F.interpolate(f, scale_factor=2, mode='nearest')))
        return s.conv_last(s.l(s.conv_hr(f)))


# ---------------------------------------------------------------- BasicVSR family (MMagic names)
def flow_warp(x, flow, padding_mode='zeros'):
    """x (n, c, h, w), flow (n, h, w, 2) in pixels"""
    _, _, h, w = x.shape; gy, gx = torch.meshgrid(torch.arange(h, device=x.device, dtype=x.dtype), torch.arange(w, device=x.device, dtype=x.dtype), indexing='ij')
    g = torch.stack((gx, gy), 2) + flow; g = torch.stack((2 * g[..., 0] / max(w - 1, 1) - 1, 2 * g[..., 1] / max(h - 1, 1) - 1), 3)
    return F.grid_sample(x, g.type(x.type()), mode='bilinear', padding_mode=padding_mode, align_corners=True)


class ResBlock(nn.Module):
    def __init__(s, c=64):
        super().__init__(); s.conv1, s.conv2 = nn.Conv2d(c, c, 3, 1, 1), nn.Conv2d(c, c, 3, 1, 1)

    def forward(s, x): return x + s.conv2(F.relu(s.conv1(x)))


class ResIn(nn.Module):                                   # ResidualBlocksWithInputConv
    def __init__(s, cin, c=64, n=30):
        super().__init__(); s.main = nn.Sequential(nn.Conv2d(cin, c, 3, 1, 1), nn.LeakyReLU(0.1, True), nn.Sequential(*[ResBlock(c) for _ in range(n)]))

    def forward(s, x): return s.main(x)


class PSP(nn.Module):                                     # PixelShufflePack
    def __init__(s, cin, cout, k=3):
        super().__init__(); s.upsample_conv = nn.Conv2d(cin, cout * 4, k, padding=(k - 1) // 2)

    def forward(s, x): return F.pixel_shuffle(s.upsample_conv(x), 2)


class _Conv(nn.Module):                                   # mmcv ConvModule: parameter name 'conv'
    def __init__(s, a, b, act):
        super().__init__(); s.conv = nn.Conv2d(a, b, 7, 1, 3); s.act = act

    def forward(s, x): return F.relu(s.conv(x)) if s.act else s.conv(x)


class SPyBasic(nn.Module):
    def __init__(s):
        super().__init__(); s.basic_module = nn.Sequential(_Conv(8, 32, 1), _Conv(32, 64, 1), _Conv(64, 32, 1), _Conv(32, 16, 1), _Conv(16, 2, 0))

    def forward(s, x): return s.basic_module(x)


class SPyNet(nn.Module):
    def __init__(s):
        super().__init__(); s.basic_module = nn.ModuleList([SPyBasic() for _ in range(6)])
        s.register_buffer('mean', torch.Tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)); s.register_buffer('std', torch.Tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1))

    def compute_flow(s, ref, supp):
        n, _, h, w = ref.shape; ref = [(ref - s.mean) / s.std]; supp = [(supp - s.mean) / s.std]
        for _ in range(5):
            ref.append(F.avg_pool2d(ref[-1], 2, 2, count_include_pad=False)); supp.append(F.avg_pool2d(supp[-1], 2, 2, count_include_pad=False))
        ref, supp = ref[::-1], supp[::-1]; flow = ref[0].new_zeros(n, 2, h // 32, w // 32)
        for k in range(6):
            up = flow if k == 0 else F.interpolate(flow, scale_factor=2, mode='bilinear', align_corners=True) * 2.0
            flow = up + s.basic_module[k](torch.cat([ref[k], flow_warp(supp[k], up.permute(0, 2, 3, 1), 'border'), up], 1))
        return flow

    def forward(s, ref, supp):
        h, w = ref.shape[2:]; wu, hu = -(-w // 32) * 32, -(-h // 32) * 32
        r = F.interpolate(ref, size=(hu, wu), mode='bilinear', align_corners=False); q = F.interpolate(supp, size=(hu, wu), mode='bilinear', align_corners=False)
        flow = F.interpolate(s.compute_flow(r, q), size=(h, w), mode='bilinear', align_corners=False).clone(); flow[:, 0] *= w / wu; flow[:, 1] *= h / hu
        return flow


class BasicVSRNet(nn.Module):
    def __init__(s, c=64, nb=30):
        super().__init__(); s.c = c; s.spynet = SPyNet(); s.backward_resblocks, s.forward_resblocks = ResIn(c + 3, c, nb), ResIn(c + 3, c, nb)
        s.fusion = nn.Conv2d(2 * c, c, 1); s.upsample1, s.upsample2 = PSP(c, c), PSP(c, 64); s.conv_hr, s.conv_last = nn.Conv2d(64, 64, 3, 1, 1), nn.Conv2d(64, 3, 3, 1, 1); s.l = nn.LeakyReLU(0.1, True)

    def forward(s, x):                                    # (n, t, 3, h, w) in 0..1 -> (n, t, 3, 4h, 4w)
        n, t, c, h, w = x.shape; a, b = x[:, :-1].reshape(-1, c, h, w), x[:, 1:].reshape(-1, c, h, w)
        fb, ff = s.spynet(a, b).view(n, t - 1, 2, h, w), s.spynet(b, a).view(n, t - 1, 2, h, w); outs = []; p = x.new_zeros(n, s.c, h, w)
        for i in range(t - 1, -1, -1):
            if i < t - 1: p = flow_warp(p, fb[:, i].permute(0, 2, 3, 1))
            p = s.backward_resblocks(torch.cat([x[:, i], p], 1)); outs.append(p)
        outs = outs[::-1]; p = torch.zeros_like(p)
        for i in range(t):
            if i > 0: p = flow_warp(p, ff[:, i - 1].permute(0, 2, 3, 1))
            p = s.forward_resblocks(torch.cat([x[:, i], p], 1)); o = s.l(s.fusion(torch.cat([outs[i], p], 1)))
            o = s.conv_last(s.l(s.conv_hr(s.l(s.upsample2(s.l(s.upsample1(o))))))); outs[i] = o + F.interpolate(x[:, i], scale_factor=4, mode='bilinear', align_corners=False)
        return torch.stack(outs, 1)


class RealBasicVSRNet(nn.Module):
    def __init__(s, c=64, nprop=20, nclean=20):
        super().__init__(); s.image_cleaning = nn.Sequential(ResIn(3, c, nclean), nn.Conv2d(c, 3, 3, 1, 1)); s.basicvsr = BasicVSRNet(c, nprop)

    def forward(s, x):
        n, t, c, h, w = x.shape
        x = x.view(-1, c, h, w); x = (x + s.image_cleaning(x)).view(n, t, c, h, w)      # one cleaning pass (the class default dynamic_refine_thres = 255: the loop stops after the first pass)
        return s.basicvsr(x)


class Align2(nn.Module):                                  # SecondOrderDeformableAlignment
    def __init__(s, cin, cout, groups=16, mag=10):
        super().__init__(); s.mag, s.g = mag, groups; s.weight = nn.Parameter(torch.zeros(cout, cin, 3, 3)); s.bias = nn.Parameter(torch.zeros(cout))
        s.conv_offset = nn.Sequential(nn.Conv2d(3 * cout + 4, cout, 3, 1, 1), nn.LeakyReLU(0.1, True), nn.Conv2d(cout, cout, 3, 1, 1), nn.LeakyReLU(0.1, True), nn.Conv2d(cout, cout, 3, 1, 1), nn.LeakyReLU(0.1, True), nn.Conv2d(cout, 27 * groups, 3, 1, 1))

    def forward(s, x, extra, f1, f2):
        from torchvision.ops import deform_conv2d
        o1, o2, m = torch.chunk(s.conv_offset(torch.cat([extra, f1, f2], 1)), 3, 1); off = s.mag * torch.tanh(torch.cat((o1, o2), 1)); a, b = torch.chunk(off, 2, 1)
        a = a + f1.flip(1).repeat(1, a.size(1) // 2, 1, 1); b = b + f2.flip(1).repeat(1, b.size(1) // 2, 1, 1)
        return deform_conv2d(x, torch.cat([a, b], 1), s.weight, s.bias, padding=1, mask=torch.sigmoid(m))


class BasicVSRPP(nn.Module):
    def __init__(s, c=64, nb=7):
        super().__init__(); s.c = c; s.spynet = SPyNet(); s.feat_extract = ResIn(3, c, 5); s.deform_align, s.backbone = nn.ModuleDict(), nn.ModuleDict()
        for i, m in enumerate(['backward_1', 'forward_1', 'backward_2', 'forward_2']):
            s.deform_align[m] = Align2(2 * c, c); s.backbone[m] = ResIn((2 + i) * c, c, nb)
        s.reconstruction = ResIn(5 * c, c, 5); s.upsample1, s.upsample2 = PSP(c, c), PSP(c, 64); s.conv_hr, s.conv_last = nn.Conv2d(64, 64, 3, 1, 1), nn.Conv2d(64, 3, 3, 1, 1); s.l = nn.LeakyReLU(0.1, True)

    def propagate(s, feats, flows, name):
        n, t, _, h, w = flows.shape; fi = list(range(t + 1)); fl = list(range(-1, t))
        if 'backward' in name: fi = fi[::-1]; fl = fi
        p = flows.new_zeros(n, s.c, h, w)
        for i, idx in enumerate(fi):
            cur = feats['spatial'][idx]
            if i > 0:
                f1 = flows[:, fl[i]]; c1 = flow_warp(p, f1.permute(0, 2, 3, 1)); p2 = torch.zeros_like(p); f2 = torch.zeros_like(f1); c2 = torch.zeros_like(c1)
                if i > 1:
                    p2 = feats[name][-2]; f2 = flows[:, fl[i - 1]]; f2 = f1 + flow_warp(f2, f1.permute(0, 2, 3, 1)); c2 = flow_warp(p2, f2.permute(0, 2, 3, 1))
                p = s.deform_align[name](torch.cat([p, p2], 1), torch.cat([c1, cur, c2], 1), f1, f2)
            p = p + s.backbone[name](torch.cat([cur] + [feats[k][idx] for k in feats if k not in ('spatial', name)] + [p], 1)); feats[name].append(p)
        if 'backward' in name: feats[name] = feats[name][::-1]
        return feats

    def forward(s, x):
        n, t, c, h, w = x.shape; f = s.feat_extract(x.view(-1, c, h, w)).view(n, t, -1, h, w); feats = {'spatial': [f[:, i] for i in range(t)]}
        a, b = x[:, :-1].reshape(-1, c, h, w), x[:, 1:].reshape(-1, c, h, w); fb, ff = s.spynet(a, b).view(n, t - 1, 2, h, w), s.spynet(b, a).view(n, t - 1, 2, h, w)
        for it in (1, 2):
            for d in ('backward', 'forward'):
                m = f'{d}_{it}'; feats[m] = []; feats = s.propagate(feats, fb if d == 'backward' else ff, m)
        out = []
        for i in range(t):
            hr = s.reconstruction(torch.cat([feats['spatial'][i]] + [feats[k][i] for k in feats if k != 'spatial'], 1))
            hr = s.conv_last(s.l(s.conv_hr(s.l(s.upsample2(s.l(s.upsample1(hr))))))); out.append(hr + F.interpolate(x[:, i], scale_factor=4, mode='bilinear', align_corners=False))
        return torch.stack(out, 1)


# ---------------------------------------------------------------- SwinIR (official network file, timm helpers supplied)
def swinir():
    if 'timm' not in sys.modules:
        try: import timm  # noqa
        except ImportError:
            class DropPath(nn.Module):
                def __init__(s, p=0.): super().__init__()
                def forward(s, x): return x                              # evaluation only
            L = types.ModuleType('timm.models.layers'); L.DropPath = DropPath; L.to_2tuple = lambda x: x if isinstance(x, (tuple, list)) else (x, x); L.trunc_normal_ = lambda t, std=.02: nn.init.trunc_normal_(t, std=std)
            for k, m in (('timm', types.ModuleType('timm')), ('timm.models', types.ModuleType('timm.models')), ('timm.models.layers', L)): sys.modules[k] = m
    sys.path.insert(0, SRC)
    from network_swinir import SwinIR
    return SwinIR(upscale=4, in_chans=3, img_size=64, window_size=8, img_range=1., depths=[6] * 6, embed_dim=180, num_heads=[6] * 6, mlp_ratio=2, upsampler='nearest+conv', resi_connection='1conv')


def load(name, dev):
    d = torch.load(os.path.join(W, FILES[name]), map_location='cpu', weights_only=True)
    if name == 'resrgan': m = RRDBNet(); sd = d['params_ema']
    elif name == 'swinir': m = swinir(); sd = d['params_ema']
    elif name == 'rbvsr': m = RealBasicVSRNet(); sd = {k[len('generator.'):]: v for k, v in d['state_dict'].items() if k.startswith('generator.')}      # the checkpoint also holds generator_ema and the discriminator
    else: m = BasicVSRPP(); sd = {k[len('generator.'):]: v for k, v in d['state_dict'].items() if k.startswith('generator.')}
    if name == 'rbvsr' and any(k.startswith('generator_ema.') for k in d['state_dict']): sd = {k[len('generator_ema.'):]: v for k, v in d['state_dict'].items() if k.startswith('generator_ema.')}      # the averaged weights, as the official test uses
    sd = {k: v for k, v in sd.items() if not k.startswith('step_counter')}
    print(name, m.load_state_dict(sd, strict=True), file=sys.stderr)
    return m.to(dev).eval()
