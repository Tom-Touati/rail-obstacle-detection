"""python text_check.py OUT_DIR : text-prompted variants on the 6 switch pictures (by eye): GroundingDINO-base boxes for 'rail.' / 'railway switch.'
-> SAM 2.1 small masks per box; CLIPSeg heat map for 'a railway rail'. Writes OUT_DIR/text_<pk>_<s>.jpg. Never reads evaluate.py."""
import os, sys
import cv2, numpy as np, torch
from PIL import Image
import common as C, chain as CH
from bench import FR

if __name__ == '__main__':
    od = sys.argv[1]; os.makedirs(od, exist_ok=True); dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection, CLIPSegProcessor, CLIPSegForImageSegmentation
    gp = AutoProcessor.from_pretrained('IDEA-Research/grounding-dino-base'); gm = AutoModelForZeroShotObjectDetection.from_pretrained('IDEA-Research/grounding-dino-base').to(dev).eval()
    cp = CLIPSegProcessor.from_pretrained('CIDAS/clipseg-rd64-refined'); cm = CLIPSegForImageSegmentation.from_pretrained('CIDAS/clipseg-rd64-refined').to(dev).eval()
    sam = CH.Sam('facebook/sam2.1-hiera-small', dev=dev)
    for p, s, a in FR:
        pk, g, L = C.load(p); e = min(L, key=lambda e: abs(e['odo'] + a - s)); bgr = cv2.imread(C.img_path(pk, e['k'])); H, W = bgr.shape[:2]; pil = Image.fromarray(bgr[:, :, ::-1])
        o1 = bgr.copy(); boxes = []
        for text, col in (('rail.', (0, 255, 255)), ('railway switch.', (255, 0, 255))):
            inp = gp(images=pil, text=text, return_tensors='pt').to(dev)
            with torch.no_grad(): out = gm(**inp)
            r = gp.post_process_grounded_object_detection(out, inp.input_ids, threshold=0.25, text_threshold=0.2, target_sizes=[(H, W)])[0]
            for b, sc in zip(r['boxes'].cpu().numpy(), r['scores'].cpu().numpy()):
                cv2.rectangle(o1, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), col, 2); cv2.putText(o1, '%s %.2f' % (text[:6], sc), (int(b[0]), int(b[1]) + 14), 0, 0.45, col, 1)
                if text == 'rail.': boxes.append(b)
        sam.set_image(bgr[:, :, ::-1].copy())
        for b in boxes[:8]:                                       # SAM on each 'rail' box (box prompt through the processor)
            inp = sam.proc(images=bgr[:, :, ::-1].copy(), input_boxes=[[list(map(float, b))]], return_tensors='pt').to(dev)
            with torch.no_grad(): out = sam.model(image_embeddings=sam.emb, input_boxes=inp['input_boxes'], multimask_output=False)
            m = (torch.nn.functional.interpolate(out.pred_masks[0].float(), size=(H, W), mode='bilinear') > 0)[0, 0].cpu().numpy()
            o1[m] = (0.5 * np.array((0, 128, 255)) + 0.5 * o1[m]).astype(np.uint8)
        inp = cp(text=['a railway rail', 'railway track'], images=[pil] * 2, return_tensors='pt', padding=True).to(dev)
        with torch.no_grad(): lg = cm(**inp).logits
        hm = torch.sigmoid(lg[0]).cpu().numpy(); hm = cv2.resize(hm, (W, H)); o2 = cv2.addWeighted(bgr, 0.5, cv2.applyColorMap((hm * 255).astype(np.uint8), cv2.COLORMAP_JET), 0.5, 0)
        cv2.putText(o2, 'CLIPSeg a railway rail', (10, 24), 0, 0.7, (255, 255, 255), 2); cv2.putText(o1, 'GroundingDINO rail (yellow) / railway switch (magenta) -> SAM small (orange)', (10, 24), 0, 0.6, (255, 255, 255), 2)
        cv2.imwrite(os.path.join(od, 'text_%s_%d.jpg' % (p, s)), np.hstack([cv2.resize(o1, (960, 540)), cv2.resize(o2, (960, 540))]), [cv2.IMWRITE_JPEG_QUALITY, 85]); print(p, s, len(boxes), flush=True)
