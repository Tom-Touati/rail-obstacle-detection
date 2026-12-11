"""Segment the frames of the variants with the same model and settings as tools/rails/segment_rails.py, on the CPU.  python eval/v26c_segment.py MODELDIR PKG [PKG ...]   (resumable)"""
import glob, os, sys, time
import numpy as np, torch
from PIL import Image
from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
torch.set_num_threads(int(os.environ.get('THREADS', 4))); proc = AutoImageProcessor.from_pretrained(sys.argv[1]); m = Mask2FormerForUniversalSegmentation.from_pretrained(sys.argv[1]).eval()
for pk in sys.argv[2:]:
    for k in ('labels', 'rail'): os.makedirs(f'{pk}/seg/{k}', exist_ok=True)
    for f in sorted(glob.glob(pk + '/frames/*.jpg')):
        st = os.path.basename(f)[:-4]
        if os.path.exists(f'{pk}/seg/rail/{st}.png'): continue
        t = time.time(); x = proc(images=Image.open(f).convert('RGB'), size={'height': 704, 'width': 1280}, return_tensors='pt')['pixel_values']
        with torch.inference_mode():
            o = m(pixel_values=x); c = o.class_queries_logits.softmax(-1)[..., :-1]; a = torch.nn.functional.interpolate(o.masks_queries_logits, size=(720, 1280), mode='bilinear', align_corners=False).sigmoid(); s = torch.einsum('bqc,bqhw->bchw', c, a)[0]
        Image.fromarray(s.argmax(0).to(torch.uint8).numpy()).save(f'{pk}/seg/labels/{st}.png'); Image.fromarray((s[12].clamp(0, 1) * 255).round().to(torch.uint8).numpy()).save(f'{pk}/seg/rail/{st}.png'); print(pk[-3:], st, f'{time.time() - t:.1f} s', flush=True)
print('done', flush=True)
