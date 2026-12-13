"""Latency test (branch exp/switch-span-lat): the whole-frame segmenter run in a FOVEATED form instead of one 704 x 1280 pass.
    HARNESS_DATA=dir python live/fovea30.py OUT_DIR [step=8] [save=formA,formB]      (GPU; the ride package of HARNESS_DATA)
Forms (every one gives a 720 x 1280 label map and rail map, merged from the class score maps of its passes):
  full    one pass at 704 x 1280, the solution's own call (camera.M2FSegmenter): the reference
  full_t  the same pass with this script's own preprocessing on the GPU (to separate the preprocessing from the network)
  half    one pass of the whole frame at half resolution (352 x 640)
  fovA    whole frame at half resolution + a NATIVE window of 352 x 640 around the vanishing point (rows 224-576, columns 350-990), one batch of 2
  fovB    whole frame at half resolution + a 2x window (176 x 320 source pixels around the vanishing point, enlarged to 352 x 640), one batch of 2
  fovC    half + native window + 2x window, one batch of 3
  fovD    upper band (rows 256-480) native at full width + the lower part (rows 448-720) at half resolution: two passes of different shape
  fovE    whole frame at two thirds (480 x 864) + the native window of fovA: two passes of different shape
  two     the literal idea: two full-resolution crops, rows 0-400 and 320-720, one batch of 2
A window is pasted over the coarser map except for a margin of M px at its inner borders (the network's border context).
Measured per form: milliseconds per picture (median, p95; preprocessing + network + merge, GPU synchronised), and against the full pass on the sampled
pictures: IoU of the rail mask per range band (rows from the calibration's horizon), the followed rail band (camera.FrameView: farthest followed
row as metres; share of rows with a band; width difference), and whether each worker carries person-labelled pixels, per range band.
only=formA,formB: time these forms only (beside the reference).  save=...: writes the masks of those forms for EVERY picture of the packages pk=ride,x_... to OUT_DIR/masks/<form>/{labels,rail}/<stem>.png (for a harness run)."""
import json, os, sys, time
import numpy as np, cv2, torch

HERE = os.path.dirname(os.path.abspath(__file__)); H = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(H))
sys.path.insert(0, os.path.join(REPO, 'solution_v26')); sys.path.insert(0, H)
import camera, params as P

OUT = sys.argv[1]; kw = dict(a.split('=', 1) for a in sys.argv[2:]); STEP = int(kw.get('step', 8)); SAVE = [x for x in kw.get('save', '').split(',') if x]
os.makedirs(OUT, exist_ok=True)
pk = json.load(open(os.path.join(os.environ['HARNESS_DATA'], 'packages', 'ride.json'), encoding='utf-8')); F = pk['frames']
S = camera.M2FSegmenter(); m = S.model; dev = S.dev
MEAN = torch.tensor(S.proc.image_mean, device=dev).view(1, 3, 1, 1); STD = torch.tensor(S.proc.image_std, device=dev).view(1, 3, 1, 1)
VH, UV = int(round(P.V_H)), int(round(P.U_VP)); M = 16; SKY = 27
WA = (224, 576, 350, 990)                         # native window: rows, columns
WB = (VH - 66, VH + 110, UV - 160, UV + 160)      # 2x window (176 x 320 source pixels)
BANDS = [(30, 60), (60, 100), (100, 200), (200, 400), (400, 700)]
row = lambda z: P.V_H + P.F_TIMES_H / z


def prep(img):
    return torch.from_numpy(np.ascontiguousarray(img[:, :, ::-1])).to(dev).permute(2, 0, 1)[None].float() / 255


def net(x):
    """x (b, 3, h, w) in 0-1 -> class score maps (b, C, h/4, w/4)"""
    o = m(pixel_values=((x - MEAN) / STD).half()); c = o.class_queries_logits.float().softmax(-1)[..., :-1]
    return torch.einsum('bqc,bqhw->bchw', c, o.masks_queries_logits.float().sigmoid())


rs = lambda x, h, w: torch.nn.functional.interpolate(x, size=(h, w), mode='bilinear', align_corners=False)


def paste(seg, win, box, m_=M):
    r0, r1, c0, c1 = box; w = rs(win[None], r1 - r0, c1 - c0)[0]; a = m_ if r0 > 0 else 0; b = m_ if r1 < 720 else 0; c = m_ if c0 > 0 else 0; d = m_ if c1 < 1280 else 0
    seg[:, r0 + a:r1 - b, c0 + c:c1 - d] = w[:, a:w.shape[1] - b, c:w.shape[2] - d]


def out(seg):
    return seg.argmax(0).to(torch.uint8).cpu().numpy(), (seg[camera.RAIL].clamp(0, 1) * 255).round().to(torch.uint8).cpu().numpy()


def full_t(img):
    x = prep(img); return out(rs(net(rs(x, 704, 1280)), 720, 1280)[0])


def half(img):
    x = prep(img); return out(rs(net(rs(x, 352, 640)), 720, 1280)[0])


def fov(img, wins):
    x = prep(img); b = [rs(x, 352, 640)] + [rs(x[:, :, r0:r1, c0:c1], 352, 640) for r0, r1, c0, c1 in wins]; s = net(torch.cat(b)); seg = rs(s[:1], 720, 1280)[0]
    for k, box in enumerate(wins): paste(seg, s[k + 1], box)
    return out(seg)


def fovD(img):
    x = prep(img); up = net(x[:, :, 256:480]); lo = net(rs(x[:, :, 448:720], 136, 640))
    seg = torch.zeros((up.shape[1], 720, 1280), device=dev); seg[SKY, :256] = 1.0; paste(seg, lo[0], (448, 720, 0, 1280), 0); seg[:, 256:480 - M] = rs(up, 224, 1280)[0][:, :224 - M]
    return out(seg)


def fovE(img):
    x = prep(img); lo = net(rs(x, 480, 864)); hi = net(x[:, :, WA[0]:WA[1], WA[2]:WA[3]]); seg = rs(lo, 720, 1280)[0]; paste(seg, hi[0], WA); return out(seg)


def two(img):
    x = prep(img); s = net(torch.cat([x[:, :, 0:400], x[:, :, 320:720]])); seg = torch.zeros((s.shape[1], 720, 1280), device=dev)
    seg[:, 320:] = rs(s[1:2], 400, 1280)[0]; seg[:, :400 - M] = rs(s[0:1], 400, 1280)[0][:, :400 - M]
    return out(seg)


FORMS = dict(full=lambda im: S(dict(image=im)), full_t=full_t, half=half, fovA=lambda im: fov(im, [WA]), fovB=lambda im: fov(im, [WB]), fovC=lambda im: fov(im, [WA, WB]), fovD=fovD, fovE=fovE, two=two)
if kw.get('only'): FORMS = {k: v for k, v in FORMS.items() if k in ('full',) + tuple(kw['only'].split(','))}
PIX = dict(full=704 * 1280, full_t=704 * 1280, half=352 * 640, fovA=2 * 352 * 640, fovB=2 * 352 * 640, fovC=3 * 352 * 640, fovD=224 * 1280 + 136 * 640, fovE=480 * 864 + 352 * 640, two=2 * 400 * 1280)


def view_stats(lab, rail):
    try:
        v = camera.FrameView(lab, rail); w = np.asarray(v.width, float); ok = np.isfinite(w) & (w > 0); rows = np.nonzero(ok)[0]; rows = rows[rows > P.V_H + 2]
        return ok, w, (float(P.F_TIMES_H / (rows.min() - P.V_H)) if len(rows) else 0.0)
    except Exception as e:
        return None, None, None


def person_on(lab, z, lat):
    v = row(z); h = 1.75 * P.F_PX / z; u = P.U_VP + lat * P.F_PX / z; r0, r1 = int(max(0, v - h - 4)), int(min(720, v + 5)); c0, c1 = int(max(0, u - 0.5 * h - 6)), int(min(1280, u + 0.5 * h + 6))
    return int(camera._person_lut[lab[r0:r1, c0:c1]].sum())


@torch.no_grad()
def main():
    idx = list(range(0, len(F), STEP)); T = {k: [] for k in FORMS}; A = {k: [] for k in FORMS}
    im0 = cv2.imread(F[0]['img'])
    for k, fn in FORMS.items():                                                              # warm-up of every shape
        for _ in range(3): fn(im0)
    torch.cuda.synchronize()
    for i in idx:
        im = cv2.imread(F[i]['img']); ref = None
        for k, fn in FORMS.items():
            torch.cuda.synchronize(); t = time.perf_counter(); lab, rail = fn(im); torch.cuda.synchronize(); T[k].append(1e3 * (time.perf_counter() - t))
            if k == 'full': ref = (lab, rail, view_stats(lab, rail))
            rec = dict(i=i, odo=F[i]['odo'], iou={}, rows={}, wd={}, per={})
            okr, wr, reach_r = ref[2]; ok, w, reach = view_stats(lab, rail); rec['reach'] = reach; rec['reach_ref'] = reach_r
            for a, b in BANDS:
                r0, r1 = int(np.ceil(row(b))), int(min(719, np.floor(row(a)))); x, y = rail[r0:r1 + 1] >= 128, ref[1][r0:r1 + 1] >= 128; u_ = (x | y).sum()
                rec['iou'][f'{a}-{b}'] = float((x & y).sum() / u_) if u_ else None
                if ok is not None and okr is not None:
                    n = int(okr[r0:r1 + 1].sum()); both = ok[r0:r1 + 1] & okr[r0:r1 + 1]
                    rec['rows'][f'{a}-{b}'] = [int(ok[r0:r1 + 1].sum()), n]; rec['wd'][f'{a}-{b}'] = float(np.median(np.abs(w[r0:r1 + 1][both] - wr[r0:r1 + 1][both]) / wr[r0:r1 + 1][both])) if both.any() else None
            for o in pk['objects'][:2]:
                z = o['s'] - F[i]['odo']
                if z > 25: rec['per'][o['name']] = [round(z, 1), person_on(lab, z, o['lat']), person_on(ref[0], z, o['lat'])]
            A[k].append(rec)
    R = dict(n=len(idx), step=STEP, gpu=torch.cuda.get_device_name(0), pixels=PIX, ms={k: dict(median=float(np.median(v)), p95=float(np.percentile(v, 95)), mean=float(np.mean(v))) for k, v in T.items()}, agree=A)
    json.dump(R, open(os.path.join(OUT, 'fovea30.json'), 'w', encoding='utf-8'))
    for k in FORMS: print(k, 'pixels %.0f %%' % (100 * PIX[k] / PIX['full']), 'ms median %.1f p95 %.1f' % (R['ms'][k]['median'], R['ms'][k]['p95']), flush=True)
    global WA, WB
    for k in SAVE:
        for q in ('labels', 'rail'): os.makedirs(os.path.join(OUT, 'masks', k, q), exist_ok=True)
        for pn in kw.get('pk', 'ride').split(','):                                             # pk=ride,x_rg11_A: the windows sit around each package's own vanishing point
          q = json.load(open(os.path.join(os.environ['HARNESS_DATA'], 'packages', pn + '.json'), encoding='utf-8')); g = q.get('geometry', {}); vh, uv = int(round(g.get('V_H', P.V_H))), int(round(g.get('U_VP', P.U_VP)))
          r0 = min(max(vh - 131, 0), 720 - 352); c0 = min(max(uv - 320, 0), 1280 - 640); WA = (r0, r0 + 352, c0, c0 + 640); r0 = min(max(vh - 66, 0), 720 - 176); c0 = min(max(uv - 160, 0), 1280 - 320); WB = (r0, r0 + 176, c0, c0 + 320); print(pn, 'windows', WA, WB, flush=True)
          for f in q['frames']:
            lab, rail = FORMS[k](cv2.imread(f['img'])); st = os.path.splitext(os.path.basename(f['img']))[0]
            cv2.imwrite(os.path.join(OUT, 'masks', k, 'labels', st + '.png'), lab); cv2.imwrite(os.path.join(OUT, 'masks', k, 'rail', st + '.png'), rail)
        print('saved', k, flush=True)


main()
