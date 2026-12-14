"""mdino_cc timing (T4): per picture, strip + DINOv3 features, then ONE block size (2x3) slid over every ROI placement, for the ROI tile only
(columns 5-9) and for tiles 0 / 5 / 10 (needed for the outer columns 4 and 10).   python mdino_cc_time.py OUT      Never reads evaluate.py."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import torch, mdino as M0, mdino2 as M2, mdino_cc as C

out = sys.argv[1]; dev = 'cuda'
ck = torch.load(os.path.join(out, 'm2_model0.pt'), map_location=dev, weights_only=False); n = M2.build().to(dev); n.load_state_dict(ck['sd']); n.eval()
feats = M0.load_dino(dev); pn = 'x_rg11_A'; p = json.load(open(os.path.join(M0.DATA, 'packages', pn + '.json'), encoding='utf-8')); gg = M0.geometry(p['geometry']); zr = M0.row_z(p['geometry'], gg)
C.TEST = [(2, 3)]; res = {}
for name, tiles in (('strip+features only', None), ('2x3, ROI tile (cols 5-9)', [5]), ('2x3, tiles 0/5/10 (cols 4 and 10 too)', [0, 5, 10])):
    def one(f):
        st = M0.frame_strip(p, f, gg); Fq = feats([st]).cpu().numpy().reshape(gg[2], M0.NC, -1)
        if tiles is not None: C.TILES = tiles; C.full_errors(n, Fq, zr, torch, dev)
    for f in p['frames'][:3]: one(f)
    torch.cuda.synchronize(); t0 = time.perf_counter()
    for f in p['frames'][10:40]: one(f)
    torch.cuda.synchronize(); res[name] = round(1e3 * (time.perf_counter() - t0) / 30, 1)
res['gpu'] = torch.cuda.get_device_name(0); print(json.dumps(res)); json.dump(res, open(os.path.join(out, 'cc_timing.json'), 'w', encoding='utf-8'))
