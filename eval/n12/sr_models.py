"""Public super-resolution networks for N12, loaded from the authors' files without their training packages.
BasicVSR++ (Chan et al., CVPR 2022): code BasicSR, weights MMEditing release c64n7 REDS4 (Apache-2.0, trained with a pixel loss only). Real-ESRGAN x4plus (Wang et al., 2021, BSD-3, GAN).
arch_dir holds basicvsrpp_arch.py, spynet_arch.py, rrdbnet_arch.py, arch_util.py of github.com/XPixelGroup/BasicSR (master, Apache-2.0); none of them is copied into this repository."""
import importlib.util, os, sys, types
import torch
from torch import nn


def _arch(arch_dir):
    if 'basicsr' in sys.modules:
        return sys.modules
    mk = lambda n: sys.modules.setdefault(n, types.ModuleType(n))
    for n in ('basicsr', 'basicsr.archs', 'basicsr.ops', 'basicsr.ops.dcn', 'basicsr.utils', 'basicsr.utils.registry', 'basicsr.archs.basicvsr_arch'):
        mk(n)
    sys.modules['basicsr.archs'].__path__ = [arch_dir]

    class Reg:
        def register(self):
            return lambda c: c
    sys.modules['basicsr.utils.registry'].ARCH_REGISTRY = Reg(); sys.modules['basicsr.utils'].get_root_logger = lambda *a: None

    class ModulatedDeformConvPack(nn.Module):                                  # only the members that SecondOrderDeformableAlignment uses
        def __init__(self, in_channels, out_channels, kernel_size, stride=1, padding=0, dilation=1, groups=1, deformable_groups=1, bias=True):
            super().__init__(); self.out_channels, self.stride, self.padding, self.dilation, self.deformable_groups = out_channels, stride, padding, dilation, deformable_groups
            self.weight = nn.Parameter(torch.zeros(out_channels, in_channels // groups, kernel_size, kernel_size)); self.bias = nn.Parameter(torch.zeros(out_channels))
    d = sys.modules['basicsr.ops.dcn']; d.ModulatedDeformConvPack = ModulatedDeformConvPack; d.modulated_deform_conv = None
    if 'distutils' not in sys.modules:                                         # removed in Python 3.12
        v = types.ModuleType('distutils.version'); v.LooseVersion = lambda s: tuple(int(x) for x in s.split('+')[0].split('.')); sys.modules['distutils'] = types.ModuleType('distutils'); sys.modules['distutils.version'] = v

    def load(name):
        s = importlib.util.spec_from_file_location('basicsr.archs.' + name, os.path.join(arch_dir, name + '.py')); m = importlib.util.module_from_spec(s); sys.modules['basicsr.archs.' + name] = m; s.loader.exec_module(m); return m
    u = load('arch_util')

    class ConvResidualBlocks(nn.Module):
        def __init__(self, i, o=64, n=15):
            super().__init__(); self.main = nn.Sequential(nn.Conv2d(i, o, 3, 1, 1, bias=True), nn.LeakyReLU(0.1, inplace=True), u.make_layer(u.ResidualBlockNoBN, n, num_feat=o))

        def forward(self, x):
            return self.main(x)
    sys.modules['basicsr.archs.basicvsr_arch'].ConvResidualBlocks = ConvResidualBlocks
    for n in ('spynet_arch', 'rrdbnet_arch', 'basicvsrpp_arch'):
        load(n)
    return sys.modules


def basicvsrpp(arch_dir, weights):
    M = _arch(arch_dir)['basicsr.archs.basicvsrpp_arch']; net = M.BasicVSRPlusPlus(64, 7); sd = torch.load(weights, map_location='cpu', weights_only=True); sd = sd.get('state_dict', sd); out = {}
    for k, v in sd.items():
        if k == 'step_counter':
            continue
        k = k.replace('generator.', '').replace('upsample1.upsample_conv', 'upconv1').replace('upsample2.upsample_conv', 'upconv2')
        if k.startswith('spynet.basic_module'):
            p = k.split('.'); k = '.'.join(p[:4] + [str(2 * int(p[4])), p[6]])    # ...basic_module.<layer>.conv.<weight> -> <2 * layer>.<weight>
        out[k] = v
    net.load_state_dict(out, strict=True); return net.cuda().eval()


def realesrgan(arch_dir, weights):
    M = _arch(arch_dir)['basicsr.archs.rrdbnet_arch']; net = M.RRDBNet(3, 3, scale=4, num_feat=64, num_block=23, num_grow_ch=32); net.load_state_dict(torch.load(weights, map_location='cpu', weights_only=True)['params_ema'], strict=True); return net.cuda().eval()
