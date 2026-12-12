"""Step 9: what the second look (v25's far crop: the same Mask2Former on x4 enlarged 384 x 384 crops of the far corridor) costs on one T4, and
what one GPU can overlap.   python bench9.py [N]     (quiet GPU; N timed rounds, default 40; forward passes only, fp16, random input: the
time of this network does not depend on the picture)
  frame        the whole-frame pass as the solution runs it (704 x 1280)
  crops n      the far-crop pass for n radar tracks in one batch (n x 384 x 384)
  one after the other, two threads at once (both passes started together on the one GPU), and ONE batched call (the crops pasted into a
  704 x 1280 canvas beside the frame: batch of 2 at the frame's size)"""
import sys, threading, time

import numpy as np
import torch
from transformers import Mask2FormerForUniversalSegmentation

MODEL = 'facebook/mask2former-swin-large-mapillary-vistas-semantic'

if __name__ == '__main__':
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 40; m = Mask2FormerForUniversalSegmentation.from_pretrained(MODEL).cuda().half().eval()
    fr = torch.randn(1, 3, 704, 1280, device='cuda').half(); cr = {n: torch.randn(n, 3, 384, 384, device='cuda').half() for n in (1, 2, 4)}; two = torch.randn(2, 3, 704, 1280, device='cuda').half()

    def run(x):
        with torch.no_grad(): m(pixel_values=x)
        torch.cuda.synchronize()

    def both(a, b):
        t = [threading.Thread(target=run, args=(x,)) for x in (a, b)]; [x.start() for x in t]; [x.join() for x in t]

    def timed(f, *a):
        for _ in range(5): f(*a)
        out = []
        for _ in range(N): t = time.perf_counter(); f(*a); out.append(1e3 * (time.perf_counter() - t))
        return f'{np.median(out):.0f} ms median, {np.percentile(out, 95):.0f} p95'
    print('frame 704 x 1280:', timed(run, fr))
    for n in (1, 2, 4): print(f'crops {n} x 384 x 384:', timed(run, cr[n]))
    for n in (1, 2): print(f'frame, then {n} crop(s):', timed(lambda: (run(fr), run(cr[n])))); print(f'frame and {n} crop(s) in two threads at once:', timed(both, fr, cr[n]))
    print('one batched call (2 x 704 x 1280, the crops pasted into the second canvas):', timed(run, two))
