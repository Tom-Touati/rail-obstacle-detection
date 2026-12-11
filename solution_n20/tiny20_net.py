"""The network of N20 (copied from eval/n20/net.py). Network picture 112 x 112 at 32 px per 1.7 m, the pointed-at place at (56, 78); output: log-odds maps (person, other object), one cell per 4 px."""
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


class Head(nn.Module):
    def __init__(self, ch, w=64):
        super().__init__(); self.l = nn.ModuleList([nn.Conv2d(c, w, 1) for c in ch]); self.m = nn.Sequential(nn.Conv2d(w, w, 3, 1, 1), nn.BatchNorm2d(w), nn.ReLU(True), nn.Dropout2d(.1), nn.Conv2d(w, 2, 1)); nn.init.constant_(self.m[-1].bias, -4.0)

    def forward(self, fs):
        n = N // ST; return self.m(sum(F.interpolate(l(f), size=(n, n), mode='bilinear', align_corners=False) for l, f in zip(self.l, fs)))


class R18(nn.Module):
    """ImageNet ResNet-18 without its last stage, 2.8 M parameters"""
    def __init__(self, pretrained=True):
        super().__init__(); import torchvision as tv; r = tv.models.resnet18(weights=tv.models.ResNet18_Weights.IMAGENET1K_V1 if pretrained else None); self.s = nn.Sequential(r.conv1, r.bn1, r.relu); self.l1, self.l2, self.l3 = r.layer1, r.layer2, r.layer3; self.h = Head((64, 64, 128, 256))

    def forward(self, x):
        x = self.s(x); a = self.l1(x); b = self.l2(a); c = self.l3(b); return self.h([F.avg_pool2d(x, 2), F.avg_pool2d(a, 2), b, c])


def norm(x):
    return (x / 255 - torch.tensor(MEAN, device=x.device).view(1, 3, 1, 1)) / torch.tensor(STD, device=x.device).view(1, 3, 1, 1)
