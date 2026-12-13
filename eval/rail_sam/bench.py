"""python bench.py OUT_DIR : SAM 2.1 latency on this GPU (tiny / small / base-plus / large, input 1024x1024 as SAM 2 always resizes):
image encoder alone, mask decoder per call (1, 2, 24 objects, upsampled to full size on the GPU), the full chained pipeline per picture
(sequential per rail and both rails batched), the encoder on the strip around our track (same 1024 input: no saving, more pixels per rail),
and video-propagation mode per frame after the first. Also writes per model the chained rails + branch lines on the 6 switch pictures."""
import os, sys, time, json
import cv2, numpy as np, torch
import common as C, chain as CH, run_sam as RS

FR = [('ride', 975, 60), ('ride', 1010, 45), ('ride', 1091, 60), ('x_rg13_A', 150, 45), ('x_rg13_A', 200, 50), ('x_rg13_A', 245, 60)]
MODELS = ['tiny', 'small', 'base-plus', 'large']
sync = torch.cuda.synchronize


def tm(f, n=5):
    f(); sync(); t = time.perf_counter()
    for _ in range(n): f()
    sync(); return 1e3 * (time.perf_counter() - t) / n


def draw(bgr, R, info, lines_n):
    o = bgr.copy()
    for r, col in zip(R, ((0, 0, 255), (0, 255, 0))):
        if r['mask'] is not None: o[r['mask']] = (0.45 * np.array(col) + 0.55 * o[r['mask']]).astype(np.uint8)
        for y, x, f in zip(r['ys'], r['xs'], r['fill']): cv2.circle(o, (int(x), int(y)), 0 if f else 1, (255, 255, 255) if f else col, -1)
    cv2.putText(o, info, (10, 24), 0, 0.6, (255, 255, 255), 2); return o


if __name__ == '__main__':
    od = sys.argv[1]; os.makedirs(od, exist_ok=True); res = {}; imgs = []
    for p, s, a in FR:
        pk, g, L = C.load(p); e = min(L, key=lambda e: abs(e['odo'] + a - s)); imgs.append((p, s, a, cv2.imread(C.img_path(pk, e['k'])), e, g))
    for mn in MODELS:
        sam = CH.Sam('facebook/sam2.1-hiera-' + mn); r = {}; bgr = imgs[0][3]; rgb = bgr[:, :, ::-1].copy()
        r['encoder_ms'] = tm(lambda: sam.set_image(rgb))
        H, W = bgr.shape[:2]; pt = lambda n: [([(600.0 + 10 * i, 650.0), (700.0, 650.0)], [1, 0]) for i in range(n)]
        for n in (1, 2, 24): r['decoder_%d_ms' % n] = tm(lambda: sam.masks(pt(n)), 10)
        crop = rgb[300:520].copy(); r['encoder_strip_ms'] = tm(lambda: sam.set_image(crop)); sam.set_image(rgb)
        seq = []; bat = []; out = []
        for p, s, a, bgr, e, g in imgs:
            geo = CH.Geo(g, e['vh'], H, W); T = CH.tophat(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)); xl, xr, _, _ = C.rails_at(e, g, [geo.z(H - 12)])
            def f_seq():
                sam.set_image(bgr[:, :, ::-1].copy()); pair, _ = CH.seed_pair(T, geo, 0.5 * (xl[0] + xr[0]), g['U_VP'])
                return [CH.chain_rail(sam, T, geo, pair[q], pair[1 - q], g['U_VP'], q) for q in (0, 1)]
            sync(); t = time.perf_counter(); f_seq(); sync(); seq.append(1e3 * (time.perf_counter() - t))
            sync(); t = time.perf_counter(); fr = RS.frame(sam, bgr, e, g); sync(); bat.append(1e3 * (time.perf_counter() - t))
            R, seeds = RS.frame.last[:2]; info = '%s %s s=%d | L %.0f m R %.0f m | lines %d | %.0f ms' % (mn, p, s, fr['zL'], fr['zR'], len(fr['lines']), bat[-1])
            out.append(cv2.resize(draw(bgr, R, info, len(fr['lines'])), (640, 360))); r.setdefault('reach', []).append((p, s, fr['zL'], fr['zR']))
        r['pipeline_seq_ms'] = float(np.median(seq)); r['pipeline_batched_with_branches_ms'] = float(np.median(bat))
        cv2.imwrite(os.path.join(od, 'thin_%s.jpg' % mn), np.vstack([np.hstack(out[i:i + 3]) for i in (0, 3)]), [cv2.IMWRITE_JPEG_QUALITY, 85])
        # video propagation
        try:
            from transformers import Sam2VideoModel, Sam2VideoProcessor
            vp = Sam2VideoProcessor.from_pretrained('facebook/sam2.1-hiera-' + mn); vm = Sam2VideoModel.from_pretrained('facebook/sam2.1-hiera-' + mn).to('cuda').eval()
            pk, g, L = C.load('ride'); e0 = min(L, key=lambda e: abs(e['odo'] + 60 - 975)); ks = [x['k'] for x in L if x['k'] >= e0['k']][:20]
            frames = [cv2.imread(C.img_path(pk, k))[:, :, ::-1].copy() for k in ks]
            sess = vp.init_video_session(video=frames, inference_device='cuda', dtype=torch.float32)
            geo = CH.Geo(g, e0['vh'], H, W); T = CH.tophat(cv2.cvtColor(frames[0][:, :, ::-1].copy(), cv2.COLOR_RGB2GRAY)); xl, xr, _, _ = C.rails_at(e0, g, [geo.z(H - 12)])
            pair, _ = CH.seed_pair(T, geo, 0.5 * (xl[0] + xr[0]), g['U_VP'])
            vp.add_inputs_to_inference_session(inference_session=sess, frame_idx=0, obj_ids=[1, 2], input_points=[[[[pair[0], H - 12.0], [pair[0] + 0.1 * (g['U_VP'] - pair[0]), H - 12 - 0.1 * (H - 12 - e0['vh'])]], [[pair[1], H - 12.0], [pair[1] + 0.1 * (g['U_VP'] - pair[1]), H - 12 - 0.1 * (H - 12 - e0['vh'])]]]], input_labels=[[[1, 1], [1, 1]]])
            with torch.no_grad():
                vm(inference_session=sess, frame_idx=0); sync(); t = time.perf_counter(); n = 0; vis = []
                for o in vm.propagate_in_video_iterator(sess):
                    n += 1
                    if n in (1, 10, 19):
                        mk = (torch.nn.functional.interpolate(o.pred_masks.float(), size=(H, W), mode='bilinear') > 0).cpu().numpy()
                        v = frames[o.frame_idx][:, :, ::-1].copy()
                        for q, col in zip(range(mk.shape[0]), ((0, 0, 255), (0, 255, 0))): v[mk[q, 0]] = (0.5 * np.array(col) + 0.5 * v[mk[q, 0]]).astype(np.uint8)
                        rows = [np.nonzero(mk[q, 0].any(1))[0] for q in range(mk.shape[0])]; zr = [float(geo.z(rr.min())) if len(rr) else 0 for rr in rows]
                        cv2.putText(v, '%s video frame +%d top of masks %.0f / %.0f m' % (mn, o.frame_idx, *zr), (10, 24), 0, 0.6, (255, 255, 255), 2); vis.append(cv2.resize(v, (640, 360)))
                sync(); r['video_per_frame_ms'] = 1e3 * (time.perf_counter() - t) / max(n, 1)
            cv2.imwrite(os.path.join(od, 'video_%s.jpg' % mn), np.hstack(vis), [cv2.IMWRITE_JPEG_QUALITY, 85]); del vm, sess
        except Exception as ex:
            r['video_error'] = '%s: %s' % (type(ex).__name__, str(ex)[:300])
        res[mn] = r; print(mn, json.dumps({k: (round(v) if isinstance(v, float) else v) for k, v in r.items()}), flush=True)
        del sam; torch.cuda.empty_cache()
    json.dump(res, open(os.path.join(od, 'bench.json'), 'w', encoding='utf-8'), indent=1)
