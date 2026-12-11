"""N20 networks and the one geometry they all use. Network picture 112 x 112 at 32 px per 1.7 m, the pointed-at place at (56, 78); output: log-odds maps (person, other object), one cell per 4 px."""
import math
import torch
import torch.nn as nn
import torch.nn.functional as F
N, PX, FX, FY, ST = 112, 32.0, 56.0, 78.0, 4
MEAN, STD = (.485, .456, .406), (.229, .224, .225)


def sample(p, A):
    """p: (B, 3, H, W) float, A: (B, 2, 3) network px -> patch px. Bicubic, border replicated."""
    B, _, H, W = p.shape; v, u = torch.meshgrid(torch.arange(N, device=p.device, dtype=torch.float32), torch.arange(N, device=p.device, dtype=torch.float32), indexing='ij'); q = torch.stack([u, v, torch.ones_like(u)], -1).view(1, -1, 3) @ A.transpose(1, 2)
    g = torch.stack([(q[..., 0] + .5) * 2 / W - 1, (q[..., 1] + .5) * 2 / H - 1], -1).view(B, N, N, 2); return F.grid_sample(p, g, mode='bicubic', padding_mode='border', align_corners=False)


def block(i, o, s=1):
    class Res(nn.Module):
        def __init__(self):
            super().__init__(); self.f = nn.Sequential(nn.Conv2d(i, o, 3, s, 1, bias=False), nn.BatchNorm2d(o), nn.ReLU(True), nn.Conv2d(o, o, 3, 1, 1, bias=False), nn.BatchNorm2d(o)); self.s = nn.Identity() if i == o and s == 1 else nn.Sequential(nn.Conv2d(i, o, 1, s, bias=False), nn.BatchNorm2d(o))

        def forward(self, x):
            return F.relu(self.f(x) + self.s(x), True)
    return Res()


class Head(nn.Module):
    def __init__(self, ch, w=64):
        super().__init__(); self.l = nn.ModuleList([nn.Conv2d(c, w, 1) for c in ch]); self.m = nn.Sequential(nn.Conv2d(w, w, 3, 1, 1), nn.BatchNorm2d(w), nn.ReLU(True), nn.Dropout2d(.1), nn.Conv2d(w, 2, 1)); nn.init.constant_(self.m[-1].bias, -4.0)

    def forward(self, fs):
        n = N // ST; return self.m(sum(F.interpolate(l(f), size=(n, n), mode='bilinear', align_corners=False) for l, f in zip(self.l, fs)))


class Small(nn.Module):
    """from scratch, 0.9 M parameters"""
    def __init__(self):
        super().__init__(); self.a = nn.Sequential(nn.Conv2d(3, 32, 3, 2, 1, bias=False), nn.BatchNorm2d(32), nn.ReLU(True), block(32, 48, 2)); self.b = nn.Sequential(block(48, 96, 2), block(96, 96)); self.c = nn.Sequential(block(96, 128, 2), block(128, 128)); self.h = Head((48, 96, 128))

    def forward(self, x):
        a = self.a(x); b = self.b(a); return self.h([a, b, self.c(b)])


class R18(nn.Module):
    """ImageNet ResNet-18 without its last stage, 2.8 M parameters"""
    def __init__(self, pretrained=True):
        super().__init__(); import torchvision as tv; r = tv.models.resnet18(weights=tv.models.ResNet18_Weights.IMAGENET1K_V1 if pretrained else None); self.s = nn.Sequential(r.conv1, r.bn1, r.relu); self.l1, self.l2, self.l3 = r.layer1, r.layer2, r.layer3; self.h = Head((64, 64, 128, 256))

    def forward(self, x):
        x = self.s(x); a = self.l1(x); b = self.l2(a); c = self.l3(b); return self.h([F.avg_pool2d(x, 2), F.avg_pool2d(a, 2), b, c])


class Dino(nn.Module):
    """DINOv2-small on the picture enlarged to 224 px (16 x 16 tokens), the last `free` blocks trained"""
    def __init__(self, free=0, pretrained=True):
        super().__init__(); from transformers import AutoModel, AutoConfig; m = 'facebook/dinov2-small'; self.m = AutoModel.from_pretrained(m) if pretrained else AutoModel.from_config(AutoConfig.from_pretrained(m)); self.h = Head((384, 384), 96); self.free = free
        for p in self.m.parameters():
            p.requires_grad = False
        for b in self.m.encoder.layer[12 - free:] if free else []:
            for p in b.parameters():
                p.requires_grad = True
        if free:
            for p in self.m.layernorm.parameters():
                p.requires_grad = True

    def train(self, mode=True):                                           # the body has no dropout; transformers asks the model hub on every change of mode
        self.training = mode; self.h.train(mode); return self

    def forward(self, x):
        x = F.interpolate(x, size=(224, 224), mode='bicubic', align_corners=False); o = self.m(pixel_values=x, output_hidden_states=True); g = lambda t: t[:, 1:].transpose(1, 2).reshape(len(x), -1, 16, 16); return self.h([g(o.last_hidden_state), g(o.hidden_states[8])])


def make(name, pretrained=True):
    return {'small': Small, 'r18': lambda: R18(pretrained), 'dino0': lambda: Dino(0, pretrained), 'dino4': lambda: Dino(4, pretrained), 'dino6': lambda: Dino(6, pretrained)}[name]()


def norm(x):
    return (x / 255 - torch.tensor(MEAN, device=x.device).view(1, 3, 1, 1)) / torch.tensor(STD, device=x.device).view(1, 3, 1, 1)


def gate_max(m, hp, tv, tu):
    """highest log-odds inside v25's gate. m: (B, n, n) map of cells, hp / tv / tu: person height, row and column tolerance in source px. -> (B,), read on the map enlarged to 1 px"""
    z = F.interpolate(m[:, None].float(), size=(N, N), mode='bilinear', align_corners=False)[:, 0]; k = PX / hp; v = torch.arange(N, device=m.device).view(1, -1, 1); u = torch.arange(N, device=m.device).view(1, 1, -1)
    ok = ((v - FY).abs() <= (tv * k).view(-1, 1, 1)) & (v - FY <= (25 * k).view(-1, 1, 1)) & ((u - FX).abs() <= (tu * k).view(-1, 1, 1)); return z.masked_fill(~ok, -1e9).flatten(1).max(1).values
