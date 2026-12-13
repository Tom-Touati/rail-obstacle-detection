"""python vtime.py SIZE DTYPE : streaming video-mode time per frame (first frame and steady state) on 30 ride pictures, 2 rails prompted with 2 points each"""
import sys, time, cv2, numpy as np, torch
import common as C
from transformers import Sam2VideoModel, Sam2VideoProcessor
size, dt = sys.argv[1], getattr(torch, sys.argv[2]); mid = 'facebook/sam2.1-hiera-' + size
vp = Sam2VideoProcessor.from_pretrained(mid); vm = Sam2VideoModel.from_pretrained(mid).to('cuda', dt).eval()
pk, g, L = C.load('ride'); e0 = min(L, key=lambda e: abs(e['odo'] + 60 - 975)); ks = [x['k'] for x in L if x['k'] >= e0['k']][:30]
sess = vp.init_video_session(inference_device='cuda', video_storage_device='cuda', dtype=dt); T = []
for i, k in enumerate(ks):
    rgb = cv2.imread(C.img_path(pk, k))[:, :, ::-1].copy(); torch.cuda.synchronize(); t = time.perf_counter()
    inp = vp(images=rgb, device='cuda', return_tensors='pt')
    if i == 0: vp.add_inputs_to_inference_session(inference_session=sess, frame_idx=0, obj_ids=[1, 2], input_points=[[[[576., 708.], [585., 660.]], [[809., 708.], [795., 660.]]]], input_labels=[[[1, 1], [1, 1]]], original_size=rgb.shape[:2])
    with torch.no_grad(): out = vm(inference_session=sess, frame=inp['pixel_values'][0].to(dt))
    m = (torch.nn.functional.interpolate(out.pred_masks.float(), size=rgb.shape[:2], mode='bilinear') > 0).cpu().numpy(); torch.cuda.synchronize(); T.append(1e3 * (time.perf_counter() - t))
print(size, sys.argv[2], 'first %.0f ms, steady median %.0f ms (frames 10-29), mask rows %s' % (T[0], np.median(T[10:]), [int(m[q, 0].any(1).sum()) for q in range(m.shape[0])]), flush=True)
