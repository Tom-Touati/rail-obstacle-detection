"""v24 amendment A1.2: far-range denoising study on the GPU. Motion-compensated stacking of IMAGE crops (mean of N frames, past
only), x SCALE bilinear upsampling, Mask2Former on the crop (same model as the solution); person / thing label share in the
expected person box. Positives: the ride's persons (HELD OUT, truth range from eval/labels, used only to place the crop, as a
radar track would; no constant is set on them). Negatives: random clear-track ranges (label-free; +-30 m of every hazard skipped).
    python eval/far_stack_gpu.py --ride ~/suite --out far_stack.json [--n 1 3 5 9] [--scale 4]
Variant 'native' (N=1, scale 1) is the control: crop segmentation without upsampling.
"""
import argparse, csv, json, math, os, sys, time
import numpy as np
import cv2
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v24'))
import params as P  # noqa: E402
from camera import FrameView, _bg_lut, _person_lut, MODEL  # noqa: E402
from tracking import Ego  # noqa: E402
from PIL import Image  # noqa: E402

CROP_W, CROP_H, FOOT_X, FOOT_Y = 96, 96, 48, 70       # source px; foot point placed at (48, 70)
BANDS = [(0, 100), (100, 200), (200, 400), (400, 700), (700, 1e9)]


class CropSeg:
    def __init__(self):
        import torch
        from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
        self.torch = torch
        self.proc = AutoImageProcessor.from_pretrained(MODEL)
        self.model = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).cuda().half().eval()

    def __call__(self, rgb):
        torch = self.torch
        H, W = rgb.shape[:2]
        inp = self.proc(images=np.ascontiguousarray(rgb), size={'height': H, 'width': W}, return_tensors='pt')
        with torch.no_grad():
            out = self.model(pixel_values=inp['pixel_values'].cuda().half())
            cls = out.class_queries_logits.float().softmax(-1)[..., :-1]
            m = torch.nn.functional.interpolate(out.masks_queries_logits.float(), size=(H, W), mode='bilinear', align_corners=False).sigmoid()
            return torch.einsum('bqc,bqhw->bchw', cls, m)[0].argmax(0).to(torch.uint8).cpu().numpy()


def warp(img, s, foot_src, scale):
    """Past frame -> current-frame geometry (object scale s = Z_j / Z about the foot), crop CROP_W x CROP_H, x scale."""
    M = np.array([[s * scale, 0, scale * (FOOT_X - s * foot_src[0])], [0, s * scale, scale * (FOOT_Y - s * foot_src[1])]], np.float32)
    # output pixel = scale * (FOOT + s * (p - foot_src)) in crop coordinates; p is a source pixel of the past frame
    return cv2.warpAffine(img, M, (CROP_W * scale, CROP_H * scale), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ride', default=os.path.expanduser('~/suite')); ap.add_argument('--out', default='far_stack.json')
    ap.add_argument('--seg', default=None); ap.add_argument('--refine-only', action='store_true'); ap.add_argument('--n', type=int, nargs='*', default=[1, 3, 5, 9]); ap.add_argument('--scale', type=int, default=4)
    ap.add_argument('--neg', type=int, default=3); ap.add_argument('--zmax', type=float, default=950.0); ap.add_argument('--seed', type=int, default=24)
    a = ap.parse_args()
    rng = np.random.RandomState(a.seed)
    segdir = a.seg or os.path.join(a.ride, 'tools', 'rails', 'seg_m2f')
    labels = json.load(open(os.path.join(a.ride, 'eval', 'labels', 'objects.json'), encoding='utf-8'))['objects']
    haz = [(o['name'], o['s_label_m']) for o in labels if o.get('hazard')]
    ins = list(csv.DictReader(open(os.path.join(a.ride, 'ins.csv'))))
    frames = list(csv.DictReader(open(os.path.join(a.ride, 'frames.csv'))))
    ego = Ego(); ii = 0
    seg = CropSeg()
    prm = P._PRM
    imgs, views, odos, ts = [], [], [], []
    rows = []
    t0 = time.time()
    maxN = max(a.n)
    for fi, fr in enumerate(frames):
        t = int(fr['time_ms'])
        while ii < len(ins) and int(ins[ii]['time_ms']) <= t:
            ego.add({k: (v if k == 'fix_quality' else float(v)) for k, v in ins[ii].items()}); ii += 1
        stem = f"{int(fr.get('index', fi)):04d}_{t}"
        img = cv2.imread(os.path.join(a.ride, 'frames', stem + '.jpg'))
        if img is None:
            continue
        lab = np.array(Image.open(os.path.join(segdir, 'labels', stem + '.png')))
        rail = np.array(Image.open(os.path.join(segdir, 'rail', stem + '.png')))
        te = t - P.FRAME_LATENCY_MS
        pitch = ego.pitch_at(te)
        v_h = P.V_H + P.PITCH_ROW_A + P.PITCH_ROW_B * pitch if pitch is not None else P.V_H
        view = FrameView(lab, rail, v_h)
        imgs.append(img); views.append(view); odos.append(ego.odo_at(te)); ts.append(t)
        imgs, views, odos, ts = imgs[-maxN:], views[-maxN:], odos[-maxN:], ts[-maxN:]
        odo = odos[-1]
        qs = []
        for name, s in haz:
            Z = s - odo
            if 30 < Z < a.zmax:
                qs.append(('pos', name, Z))
        for _ in range(a.neg):
            Z = math.exp(rng.uniform(math.log(60), math.log(a.zmax)))
            if all(abs(Z - (s - odo)) > 30 for _, s in haz):
                qs.append(('neg', '', Z))
        for kind, name, Z in qs:
            v0 = view.row_of(Z)
            if v0 >= view.H - 2 or v0 <= view.v_h + 1:
                continue
            u0 = view.centre_at(v0)[0]
            hp = P.F_PX * P.PERSON_H_M / Z
            for N in a.n:
                for scale, refine in ([(1, 0), (a.scale, 0)] if N == 1 else [(a.scale, 1)]) if a.refine_only else ([(1, 0), (a.scale, 0)] if N == 1 else [(a.scale, 0)]):
                    if len(imgs) < N or (a.refine_only and N == 1):
                        continue
                    acc, n_ok = None, 0
                    ref_gray = None
                    if refine:
                        ref_gray = cv2.cvtColor(warp(imgs[-1], 1.0, (u0, v0), scale), cv2.COLOR_BGR2GRAY).astype(np.float32)
                    for j in range(len(imgs) - N, len(imgs)):
                        Zj = Z + (odo - odos[j])
                        if Zj < 8:
                            continue
                        vj = views[j].v_h + P.F_FOOT / Zj
                        uj = views[j].centre_at(vj)[0] if j != len(imgs) - 1 else u0
                        w = warp(imgs[j], Zj / Z, (uj, vj), scale).astype(np.float32)
                        if refine:
                            # post-hoc extension (amendment A2): image-based translation refinement against the current frame's crop
                            g = cv2.cvtColor(w.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
                            if j != len(imgs) - 1:
                                (dx, dy), resp = cv2.phaseCorrelate(ref_gray, g, cv2.createHanningWindow(g.shape[::-1], cv2.CV_32F))
                                if abs(dx) <= 2 * scale and abs(dy) <= 2 * scale and resp > 0.05:
                                    w = cv2.warpAffine(w, np.float32([[1, 0, -dx], [0, 1, -dy]]), (w.shape[1], w.shape[0]), borderMode=cv2.BORDER_REPLICATE)
                        acc = w if acc is None else acc + w; n_ok += 1
                    if acc is None:
                        continue
                    crop = np.clip(acc / n_ok + 0.5, 0, 255).astype(np.uint8)[:, :, ::-1]
                    lab_c = seg(crop)
                    fx, fy = FOOT_X * scale, FOOT_Y * scale
                    x0, x1 = int(round(fx - 0.4 * hp * scale)), int(round(fx + 0.4 * hp * scale))
                    y0, y1 = int(round(fy - 1.1 * hp * scale)), int(round(fy + 0.05 * hp * scale))
                    x1, y1 = max(x1, x0 + 2), max(y1, y0 + 2)
                    box = lab_c[max(0, y0):y1, max(0, x0):x1]
                    rows.append(dict(frame=fi, kind=kind, name=name, Z=round(Z, 1), hp=round(hp, 2), N=N, scale=scale, ref=refine, n_ok=n_ok,
                                     person=round(float(_person_lut[box].mean()), 3), thing=round(float((~_bg_lut[box]).mean()), 3)))
            if a.refine_only:
                continue
            # reference: the cached whole-frame segmentation (what the solution sees), same box
            x0, x1 = int(round(u0 - 0.4 * hp)), int(round(u0 + 0.4 * hp)); y0, y1 = int(round(v0 - 1.1 * hp)), int(round(v0 + 0.05 * hp))
            x1, y1 = max(x1, x0 + 2), max(y1, y0 + 2)
            box = view.labels[max(0, y0):y1, max(0, x0):x1]
            rows.append(dict(frame=fi, kind=kind, name=name, Z=round(Z, 1), hp=round(hp, 2), N=0, scale=0, n_ok=1,
                             person=round(float(_person_lut[box].mean()), 3), thing=round(float((~_bg_lut[box]).mean()), 3)))
        if fi % 50 == 0:
            print(fi, len(rows), f'{time.time() - t0:.0f}s', flush=True)
    json.dump(rows, open(a.out, 'w'))
    print('done', len(rows), f'{time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()
