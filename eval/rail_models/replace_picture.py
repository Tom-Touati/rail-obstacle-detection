"""p2_replace.jpg: ride pictures through the RailSem19 Mask2Former as v41e uses it: whole frame (rail red, rail-track band yellow, human magenta,
on-rails cyan) and a 4x far crop around the vanishing point (human magenta; the far crop is where the workers get their 'person' name at range).
python replace_picture.py FRAMES_DIR out.jpg IDX..."""
import os, sys
import cv2
import numpy as np
import torch
import torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rs19_seg

S = rs19_seg.RS19Segmenter(); fd, outp = sys.argv[1:3]; idx = [int(a) for a in sys.argv[3:]]
names = sorted(os.listdir(fd)); rows = []; U, V = 670, 355


def probs(img):
    with torch.no_grad():
        H, W = img.shape[:2]; x = torch.from_numpy(np.ascontiguousarray(img[:, :, ::-1])).to(S.dev).permute(2, 0, 1)[None].float() / 255.
        x = (x - S.mean) / S.std; ph = (32 - H % 32) % 32; pw = (32 - W % 32) % 32; x = F.pad(x, (0, pw, 0, ph)); o = S.net(pixel_values=x.half())
        c = o.class_queries_logits.float().softmax(-1)[..., :-1]; m = F.interpolate(o.masks_queries_logits.float(), size=x.shape[-2:], mode='bilinear')[..., :H, :W].sigmoid()
        s = torch.einsum('bqc,bqhw->bchw', c, m)[0]; s = s / s.sum(0, keepdim=True).clamp_min(1e-6); return s.cpu().numpy()


for i in idx:
    im = cv2.imread(os.path.join(fd, names[i])); p = probs(im); A = im.copy()
    for c, col in ((7, (0, 220, 255)), (3, (0, 0, 255)), (9, (255, 255, 0)), (6, (255, 0, 255))):
        A[p[c] > 0.5] = (0.4 * A[p[c] > 0.5] + 0.6 * np.array(col)).astype(np.uint8)
    cv2.putText(A, '%s  RailSem19 M2F: rail red, track yellow, human magenta, on-rails cyan; max P(human) %.2f' % (names[i][:4], p[6].max()), (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    x0, y0 = U - 160, V - 110; cr = cv2.resize(im[y0:y0 + 180, x0:x0 + 320], (1280, 720), interpolation=cv2.INTER_CUBIC); q = probs(cr); B = cr.copy()
    B[q[6] > 0.5] = (0.4 * B[q[6] > 0.5] + 0.6 * np.array((255, 0, 255))).astype(np.uint8); B[q[3] > 0.5] = (0.5 * B[q[3] > 0.5] + 0.5 * np.array((0, 0, 255))).astype(np.uint8)
    cv2.putText(B, '4x far crop: human magenta (max P %.2f, pixels > 0.5: %d), rail red' % (q[6].max(), int((q[6] > 0.5).sum())), (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    rows.append(np.hstack([cv2.resize(A, (960, 540)), cv2.resize(B, (960, 540))]))
cv2.imwrite(outp, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85]); print(outp)
