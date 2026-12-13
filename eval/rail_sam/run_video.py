"""python run_video.py OUT_DIR SIZE STEP PACKAGE... : SAM 2.1 (SIZE = tiny/small/base-plus/large) in streaming VIDEO mode, causal.
Our two rails are prompted once (mask prompt = the rail traced by the image-mode chain, chain.py, on that picture) and propagated with SAM 2's memory.
Each picture: the propagated mask of each rail is traced from the bottom with the gap rule (chain.trace: rows must lie on the curve fitted before,
gaps up to 8 m filled along it) and the thinness check; a rail is LOST (and re-prompted from the image-mode chain on this picture) when its mask has
no run at the bottom near the last position, is not thin, or reaches under max(40 m, 0.6 x its median reach over the last 5 pictures).
The session is restarted every SESSION pictures (bounded memory), seeded from the current rails. Branch lines: our rails' masks (a branching rail
merged with ours) and, with SEEDS=1, SAM image mode on ridge seeds beside our rails (run_sam.branches). Output f_<package>.jsonl as run_sam.py.
Env: SEEDS (1), SESSION (100). Never reads evaluate.py."""
import json, os, sys, time
import cv2, numpy as np, torch
import common as C, chain as CH, run_sam as RS
from transformers import Sam2VideoModel, Sam2VideoProcessor

SEEDS = int(os.environ.get('SEEDS', '1')); SESSION = int(os.environ.get('SESSION', '100')); sync = torch.cuda.synchronize
DT = getattr(torch, os.environ.get('DT', 'float16'))


def line_mask(r, geo):
    """thin mask along a traced rail (width = rail head at each row, at least 2 px)"""
    m = np.zeros((geo.H, geo.W), np.uint8)
    for y, x in zip(r['ys'], r['xs']):
        w = max(1, int(round(0.5 * geo.px(CH.RAIL_W, y) + 0.5))); m[int(y), max(0, int(x) - w):int(x) + w + 1] = 1
    return m.astype(bool)


class Video:
    def __init__(self, size):
        mid = 'facebook/sam2.1-hiera-' + size
        self.vp = Sam2VideoProcessor.from_pretrained(mid); self.vm = Sam2VideoModel.from_pretrained(mid).to('cuda', DT).eval(); self.img = CH.Sam(mid, dtype=DT)
        self.sess = None; self.n = 0; self.prev_x = None; self.hist = [[], []]; self.prev_c = None; self.reprompts = 0

    def chain(self, bgr, geo, T, e, g, z_near):
        self.img.set_image(bgr[:, :, ::-1].copy()); self.img_fresh = True
        xl, xr, _, _ = C.rails_at(e, g, [z_near]); c = 0.5 * (xl[0] + xr[0]) if self.prev_c is None else self.prev_c
        pair, _ = CH.seed_pair(T, geo, c, g['U_VP'])
        return None if pair is None else CH.chain_both(self.img, T, geo, pair, g['U_VP'])

    def step(self, bgr, e, g):
        H, W = bgr.shape[:2]; geo = CH.Geo(g, e['vh'], H, W); T = CH.tophat(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)); z_near = float(geo.z(H - 12)); self.img_fresh = False
        rgb = bgr[:, :, ::-1].copy(); inp = self.vp(images=rgb, device='cuda', return_tensors='pt'); new = self.sess is None or self.n >= SESSION
        Rc = None
        if new:
            Rc = self.chain(bgr, geo, T, e, g, z_near)
            if Rc is None: self.sess = None; return None, geo, T, z_near
            self.sess = self.vp.init_video_session(inference_device='cuda', video_storage_device='cuda', dtype=DT); self.n = 0
            self.vp.add_inputs_to_inference_session(inference_session=self.sess, frame_idx=0, obj_ids=[1, 2], input_masks=[line_mask(r, geo) for r in Rc], original_size=(H, W))
            self.reprompts += 1
        with torch.no_grad():
            out = self.vm(inference_session=self.sess, frame=inp['pixel_values'][0].to(DT))
        idx = self.n; self.n += 1
        M = (torch.nn.functional.interpolate(out.pred_masks.float(), size=(H, W), mode='bilinear', align_corners=False) > 0)[:, 0].cpu().numpy()
        R = []; lost = []
        for s in (0, 1):
            m = M[s]; y0 = H - 12; runs = CH.runs(m[y0]); px = self.prev_x[s] if self.prev_x else (Rc[s]['xs'][0] if Rc else None)
            cand = [0.5 * (a + b - 1) for a, b in runs if (b - a) <= 3 * geo.px(CH.RAIL_W, y0) + 6]
            if not cand or px is None or not CH.thin(m, geo): lost.append(s); R.append(None); continue
            x0 = min(cand, key=lambda x: abs(x - px))
            if abs(x0 - px) > geo.px(0.3, y0): lost.append(s); R.append(None); continue
            ys, xs, fill, br = CH.trace(m, geo, [y0], [x0], y0 - 1); zf = float(geo.z(ys[-1]))
            h = self.hist[s][-5:]
            if zf < max(40.0, 0.6 * np.median(h)) if h else zf < 40.0: lost.append(s); R.append(None); continue
            R.append(dict(ys=np.array(ys), xs=np.array(xs), fill=np.array(fill), z_far=zf, mask=m, branches=br))
        if lost:
            if Rc is None: Rc = self.chain(bgr, geo, T, e, g, z_near)
            if Rc is None: self.sess = None; return None, geo, T, z_near
            for s in lost: R[s] = Rc[s]
            self.vp.add_inputs_to_inference_session(inference_session=self.sess, frame_idx=idx, obj_ids=[s + 1 for s in lost], input_masks=[line_mask(Rc[s], geo) for s in lost], original_size=(H, W), clear_old_inputs=True)
            with torch.no_grad():
                self.vm(inference_session=self.sess, frame_idx=idx)
            if not new: self.reprompts += 1
        self.prev_x = [R[s]['xs'][0] for s in (0, 1)]; self.prev_c = 0.5 * sum(self.prev_x)
        for s in (0, 1): self.hist[s].append(R[s]['z_far'])
        return dict(R=R, lost=lost, new=new), geo, T, z_near


if __name__ == '__main__':
    od, size, step = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(od, exist_ok=True); V = Video(size)
    for pkn in sys.argv[4:]:
        pk, g, L = C.load(pkn); fo = open(os.path.join(od, 'f_%s.jsonl' % pkn), 'w', encoding='utf-8'); V.sess = None; V.prev_x = None; V.prev_c = None; V.hist = [[], []]; V.reprompts = 0; T_ms = []
        for e in L[::step]:
            bgr = cv2.imread(C.img_path(pk, e['k']))
            if bgr is None: continue
            sync(); t0 = time.perf_counter(); st, geo, T, z_near = V.step(bgr, e, g)
            if st is None: fo.write(json.dumps(dict(k=e['k'], odo=e['odo'], ms=0)) + '\n'); continue
            R = st['R']
            if SEEDS and not V.img_fresh: V.img.set_image(bgr[:, :, ::-1].copy())
            try: fr = RS.branches(V.img, T, geo, R, z_near, (R[0]['xs'][0], R[1]['xs'][0]), do_seeds=bool(SEEDS))
            except Exception as ex: print('branches failed k', e['k'], type(ex).__name__, ex, flush=True); fr = dict(z_near=z_near, zL=R[0]['z_far'], zR=R[1]['z_far'], lines=[])
            sync(); ms = 1e3 * (time.perf_counter() - t0); T_ms.append(ms)
            fr.update(k=e['k'], odo=e['odo'], ms=round(ms), lost=st['lost'], new=st['new']); fo.write(json.dumps(fr) + '\n'); fo.flush()
        fo.close(); print(pkn, len(T_ms), 'ms median %.0f p95 %.0f' % (np.median(T_ms), np.percentile(T_ms, 95)), 'reprompts', V.reprompts, flush=True)
