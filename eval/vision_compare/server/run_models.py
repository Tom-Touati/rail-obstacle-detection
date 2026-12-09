"""Server side of the vision comparison (eval/out/vision_compare_prereg.md). One stage = one model; called by run_all.sh.

    python run_models.py --stage rtdetr --pkg ~/vision_compare/pkg --out ~/vision_compare/out --deadline <epoch s> --cap-s 600

Writes <out>/<stage>.jsonl (one JSON per image or probe, appended and flushed, so a killed stage keeps what it did;
a restarted stage skips ids already written), <out>/<stage>.meta.json and, for frame models, <out>/<stage>_lat.jsonl
(per-frame latency alone and back-to-back with Mask2Former on the corridor crop).
No thresholds are applied here beyond a low raw floor; every pre-registered threshold is applied in score.py.
Models load with trust_remote_code=False at pinned revisions (MODELS below).
"""
import argparse, json, os, sys, time, traceback

import numpy as np
import torch
from PIL import Image, ImageDraw

MODELS = {   # id, revision (commit sha checked 2026-12-09 on the HF API), licence
    'rtdetr': ('PekingU/rtdetr_r50vd_coco_o365', '457857cec8ac28ddede40ecee9eed2beca321af8'),
    'rtdetr18': ('PekingU/rtdetr_r18vd', 'ac77a11ff0170a41b771c03264987f8ce2b0d753'),
    'depth': ('depth-anything/Depth-Anything-V2-Small-hf', '5426e4f0f36572d16453bbda7a8389317b1bef99'),
    'owlv2': ('google/owlv2-base-patch16-ensemble', 'cfd3195ba4ea9592eec887ded089f4c08eff231d'),
    'gdino': ('IDEA-Research/grounding-dino-tiny', 'a2bb814dd30d776dcf7e30523b00659f4f141c71'),
    'oneformer': ('shi-labs/oneformer_coco_swin_large', '3a263017ca5c75adbea145f25f81b118243d4394'),
    'vlm_smol': ('HuggingFaceTB/SmolVLM-500M-Instruct', '753c1752602b5e739af7a7fa6947a635051897a3'),
    'vlm_qwen25': ('Qwen/Qwen2.5-VL-3B-Instruct', '66285546d2b821cf421d4f5eb2576359d3770cd3'),
    'vlm_qwen2': ('Qwen/Qwen2-VL-2B-Instruct', '1860c46f12b7449d0f5b426a7474ab715342bc65'),
    'm2f': ('facebook/mask2former-swin-large-mapillary-vistas-semantic', '4772b6bf101d91f2534c106dc524d906aeb3c68a'),
}
OPEN_VOCAB = ['person', 'child', 'car', 'truck', 'bus', 'bicycle', 'animal', 'dog', 'box', 'suitcase', 'tripod',
              'rock', 'tree trunk', 'debris']
OWL_QUERIES = ['a photo of a ' + q for q in OPEN_VOCAB]
GDINO_TEXT = '. '.join(OPEN_VOCAB) + '.'
Q1 = 'Is there an object standing on or across the railway track inside the red box? Answer yes or no.'
Q2 = 'Is there a person inside the red box? Answer yes or no.'
RAW_THR = 0.05
MAX_DETS = 300
N_LAT = int(os.environ.get('VC_NLAT', 40))   # ride frames used for the latency block of each frame model
M2F_CROP = (315, 731, 192, 1088)   # rows v_h-40 .. 720 (padded to 416), columns 896 wide around the image centre
DEV = os.environ.get('VC_DEVICE', 'cuda')    # 'cpu' only for a local smoke test (then fp32)
DT_M2F = torch.float16 if DEV == 'cuda' else torch.float32


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def sync():
    if DEV == 'cuda':
        torch.cuda.synchronize()


def max_mem():
    return torch.cuda.max_memory_allocated() / 1e9 if DEV == 'cuda' else 0.0


def f32(out):
    for k in list(out.keys()):
        v = out[k]
        if torch.is_tensor(v) and v.is_floating_point():
            out[k] = v.float()
    return out


def load_img(pkg, rel):
    im = Image.open(os.path.join(pkg, rel)).convert('RGB')
    return im


class Writer:
    def __init__(self, path):
        self.path = path
        self.done = set()
        if os.path.exists(path):
            for line in open(path, encoding='utf-8'):
                try:
                    self.done.add(json.loads(line)['id'])
                except Exception:
                    pass
        self.fh = open(path, 'a', encoding='utf-8')

    def put(self, rec):
        self.fh.write(json.dumps(rec) + '\n')
        self.fh.flush()


def half_inputs(inp, dtype):
    return {k: (v.to(DEV, dtype) if torch.is_tensor(v) and v.is_floating_point() else (v.to(DEV) if torch.is_tensor(v) else v))
            for k, v in inp.items()}


# ---------------------------------------------------------------- Mask2Former (latency reference only)
class M2F:
    def __init__(self):
        from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
        mid, rev = MODELS['m2f']
        kw = dict(revision=rev, trust_remote_code=False)
        try:                                   # reuse the copy already in the default cache when it is that revision
            dflt = os.path.expanduser('~/.cache/huggingface/hub')
            self.proc = AutoImageProcessor.from_pretrained(mid, cache_dir=dflt, local_files_only=True, **kw)
            m = Mask2FormerForUniversalSegmentation.from_pretrained(mid, cache_dir=dflt, local_files_only=True, **kw)
            log('m2f from default cache')
        except Exception:
            self.proc = AutoImageProcessor.from_pretrained(mid, **kw)
            m = Mask2FormerForUniversalSegmentation.from_pretrained(mid, **kw)
        self.model = m.to(DEV, DT_M2F).eval()

    def run(self, im, crop):
        a = np.asarray(im)
        if crop:
            r0, r1, c0, c1 = M2F_CROP
            a = a[r0:min(r1, a.shape[0]), c0:c1]
            size = {'height': 416, 'width': c1 - c0}
        else:
            size = {'height': 704, 'width': 1280}
        sync(); t0 = time.perf_counter()
        with torch.inference_mode():
            inp = self.proc(images=np.ascontiguousarray(a), size=size, return_tensors='pt')
            out = self.model(pixel_values=inp['pixel_values'].to(DEV, DT_M2F))
            cls = out.class_queries_logits.float().softmax(-1)[..., :-1]
            masks = torch.nn.functional.interpolate(out.masks_queries_logits.float(), size=a.shape[:2], mode='bilinear',
                                                    align_corners=False).sigmoid()
            lab = torch.einsum('bqc,bqhw->bchw', cls, masks)[0].argmax(0).to(torch.uint8).cpu().numpy()
        sync()
        return time.perf_counter() - t0, lab


# ---------------------------------------------------------------- frame models: each returns (fn(im) -> record, dtype)
def build_rtdetr(dtype, key='rtdetr'):
    from transformers import RTDetrForObjectDetection, RTDetrImageProcessor
    mid, rev = MODELS[key]
    proc = RTDetrImageProcessor.from_pretrained(mid, revision=rev)
    model = RTDetrForObjectDetection.from_pretrained(mid, revision=rev, use_safetensors=True, trust_remote_code=False)
    model = model.to(DEV, dtype).eval()
    names = model.config.id2label

    def one(im, size):
        inp = proc(images=im, size=size, return_tensors='pt') if size else proc(images=im, return_tensors='pt')
        o = f32(model(**half_inputs(inp, dtype)))
        r = proc.post_process_object_detection(o, threshold=RAW_THR, target_sizes=[(im.height, im.width)])[0]
        return [[names[int(l)], round(float(s), 4), [round(float(x), 1) for x in b]]
                for s, l, b in zip(r['scores'].tolist(), r['labels'].tolist(), r['boxes'].tolist())][:MAX_DETS]

    def fn(im):
        with torch.inference_mode():
            return {'dets': one(im, None), 'dets_hi': one(im, {'height': 736, 'width': 1280})}
    return fn


def build_owlv2(dtype):
    from transformers import Owlv2ForObjectDetection, Owlv2Processor
    mid, rev = MODELS['owlv2']
    proc = Owlv2Processor.from_pretrained(mid, revision=rev)
    model = Owlv2ForObjectDetection.from_pretrained(mid, revision=rev, use_safetensors=True, trust_remote_code=False)
    model = model.to(DEV, dtype).eval()

    def fn(im):
        with torch.inference_mode():
            inp = proc(text=[OWL_QUERIES], images=im, return_tensors='pt')
            o = f32(model(**half_inputs(inp, dtype)))
            side = max(im.height, im.width)                 # OWLv2 pads to a square at the bottom/right
            ts = torch.tensor([[side, side]])
            pp = getattr(proc, 'post_process_grounded_object_detection', None) or proc.post_process_object_detection
            r = pp(o, threshold=RAW_THR, target_sizes=ts)[0]
        return {'dets': [[OPEN_VOCAB[int(l)], round(float(s), 4), [round(float(x), 1) for x in b]]
                         for s, l, b in zip(r['scores'].tolist(), r['labels'].tolist(), r['boxes'].tolist())][:MAX_DETS]}
    return fn


def build_gdino(dtype):
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor
    mid, rev = MODELS['gdino']
    proc = AutoProcessor.from_pretrained(mid, revision=rev)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(mid, revision=rev, use_safetensors=True, trust_remote_code=False)
    model = model.to(DEV, dtype).eval()

    def fn(im):
        with torch.inference_mode():
            inp = proc(images=im, text=GDINO_TEXT, return_tensors='pt')
            o = f32(model(**half_inputs(inp, dtype)))
            try:
                r = proc.post_process_grounded_object_detection(o, inp['input_ids'].to(DEV), threshold=0.1, text_threshold=0.1,
                                                                target_sizes=[(im.height, im.width)])[0]
            except TypeError:
                r = proc.post_process_grounded_object_detection(o, inp['input_ids'].to(DEV), box_threshold=0.1,
                                                                text_threshold=0.1, target_sizes=[(im.height, im.width)])[0]
            labs = r.get('text_labels', r.get('labels'))
        return {'dets': [[str(l), round(float(s), 4), [round(float(x), 1) for x in b]]
                         for s, l, b in zip(r['scores'].tolist(), labs, r['boxes'].tolist())][:MAX_DETS]}
    return fn


def build_oneformer(dtype, out_dir):
    from transformers import OneFormerForUniversalSegmentation, OneFormerProcessor
    mid, rev = MODELS['oneformer']
    proc = OneFormerProcessor.from_pretrained(mid, revision=rev)
    model = OneFormerForUniversalSegmentation.from_pretrained(mid, revision=rev, trust_remote_code=False)  # .bin only
    model = model.to(DEV, dtype).eval()
    os.makedirs(os.path.join(out_dir, 'oneformer'), exist_ok=True)
    json.dump(model.config.id2label, open(os.path.join(out_dir, 'oneformer_id2label.json'), 'w', encoding='utf-8'))

    def fn(im, iid):
        with torch.inference_mode():
            inp = proc(images=im, task_inputs=['semantic'], return_tensors='pt')
            o = f32(model(**half_inputs(inp, dtype)))
            lab = proc.post_process_semantic_segmentation(o, target_sizes=[(im.height, im.width)])[0]
            lab = lab.to(torch.uint8).cpu().numpy()
        Image.fromarray(lab).save(os.path.join(out_dir, 'oneformer', iid + '.png'))
        return {'png': 'oneformer/' + iid + '.png'}
    return fn


def build_depth(dtype, out_dir):
    from transformers import AutoImageProcessor, AutoModelForDepthEstimation
    mid, rev = MODELS['depth']
    proc = AutoImageProcessor.from_pretrained(mid, revision=rev)
    model = AutoModelForDepthEstimation.from_pretrained(mid, revision=rev, use_safetensors=True, trust_remote_code=False)
    model = model.to(DEV, dtype).eval()
    os.makedirs(os.path.join(out_dir, 'depth'), exist_ok=True)

    def fn(im, iid):
        with torch.inference_mode():
            inp = proc(images=im, return_tensors='pt')
            d = model(**half_inputs(inp, dtype)).predicted_depth.float()           # relative inverse depth (disparity)
            d = torch.nn.functional.interpolate(d[:, None], size=(540, 960), mode='bilinear', align_corners=False)[0, 0]
            d = d.cpu().numpy()
        mn, mx = float(d.min()), float(d.max())
        q = np.round((d - mn) / max(mx - mn, 1e-9) * 65535).astype(np.uint16)
        Image.fromarray(q).save(os.path.join(out_dir, 'depth', iid + '.png'))
        return {'png': 'depth/' + iid + '.png', 'min': mn, 'max': mx, 'shape': [540, 960]}
    return fn


# ---------------------------------------------------------------- VLMs (probes)
def build_vlm(stage, dtype):
    from transformers import AutoProcessor
    try:
        from transformers import AutoModelForImageTextToText as AM
    except ImportError:
        from transformers import AutoModelForVision2Seq as AM
    mid, rev = MODELS[stage]
    pk = {}
    if stage.startswith('vlm_qwen'):
        pk = dict(min_pixels=448 * 448, max_pixels=448 * 448)     # 16x16 patches of 28 px -> 256 visual tokens
    proc = AutoProcessor.from_pretrained(mid, revision=rev, **pk)
    model = AM.from_pretrained(mid, revision=rev, dtype=dtype, use_safetensors=True, trust_remote_code=False).to(DEV).eval()
    tok = proc.tokenizer
    yes, no = set(), set()
    for w, s in [(x, yes) for x in ('Yes', 'yes', ' Yes', ' yes')] + [(x, no) for x in ('No', 'no', ' No', ' no')]:
        ids = tok.encode(w, add_special_tokens=False)
        if len(ids) == 1:
            s.add(ids[0])
    yes, no = sorted(yes), sorted(no)
    log('yes ids', yes, 'no ids', no)

    def ask(im, q):
        msgs = [{'role': 'user', 'content': [{'type': 'image'}, {'type': 'text', 'text': q}]}]
        prompt = proc.apply_chat_template(msgs, add_generation_prompt=True)
        kw = dict(do_image_splitting=False) if stage == 'vlm_smol' else {}
        sync(); t0 = time.perf_counter()
        with torch.inference_mode():
            inp = proc(text=[prompt], images=[im], return_tensors='pt', **kw)
            logits = model(**half_inputs(inp, dtype)).logits[0, -1].float()
        sync()
        dt = time.perf_counter() - t0
        if not torch.isfinite(logits).all():
            raise FloatingPointError('non-finite logits')
        pr = torch.softmax(logits, -1)
        py, pn = float(pr[yes].sum()), float(pr[no].sum())
        return dict(p_yes=round(py / max(py + pn, 1e-12), 4), mass=round(py + pn, 4),
                    top=tok.decode([int(logits.argmax())]), sec=round(dt, 4), n_tok=int(inp['input_ids'].shape[1]))
    return ask


def draw_probe(im, p):
    x0, y0, x1, y1 = p['crop']
    c = im.crop((x0, y0, x1, y1))
    d = ImageDraw.Draw(c)
    bx = p['box']
    lw = max(2, round(c.width / 160))
    d.rectangle([bx[0] - x0 - lw, bx[1] - y0 - lw, bx[2] - x0 + lw, bx[3] - y0 + lw], outline=(255, 0, 0), width=lw)
    return c


# ---------------------------------------------------------------- driver
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', required=True)
    ap.add_argument('--pkg', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--deadline', type=float, required=True, help='global epoch seconds; stop before it')
    ap.add_argument('--cap-s', type=float, required=True, help='this stage may use at most this many seconds')
    ap.add_argument('--limit', type=int, default=0, help='smoke test: process only N items')
    a = ap.parse_args()
    stop_at = min(a.deadline, time.time() + a.cap_s)
    os.makedirs(a.out, exist_ok=True)
    images = json.load(open(os.path.join(a.pkg, 'manifest', 'images.json'), encoding='utf-8'))
    probes = json.load(open(os.path.join(a.pkg, 'manifest', 'probes.json'), encoding='utf-8'))
    import transformers
    meta = dict(stage=a.stage, model=MODELS[a.stage], torch=torch.__version__, transformers=transformers.__version__,
                gpu=torch.cuda.get_device_name(0) if DEV == 'cuda' else 'cpu', started=time.time(), truncated=False, errors=[])
    tried = [torch.float16, torch.bfloat16] if a.stage.startswith('vlm') else [torch.float16, torch.float32]
    if DEV == 'cpu':
        tried = [torch.float32]
    w = Writer(os.path.join(a.out, a.stage + '.jsonl'))
    lat_path = os.path.join(a.out, a.stage + '_lat.jsonl')
    n_done = 0
    for dtype in tried:
        try:
            meta['dtype'] = str(dtype)
            t_load = time.time()
            if a.stage.startswith('vlm'):
                ask = build_vlm(a.stage, dtype)
            else:
                b = dict(rtdetr=lambda: build_rtdetr(dtype), rtdetr18=lambda: build_rtdetr(dtype, 'rtdetr18'), owlv2=lambda: build_owlv2(dtype), gdino=lambda: build_gdino(dtype),
                         oneformer=lambda: build_oneformer(dtype, a.out), depth=lambda: build_depth(dtype, a.out))[a.stage]
                fn = b()
                needs_id = a.stage in ('oneformer', 'depth')
            meta['load_s'] = round(time.time() - t_load, 1)
            log(a.stage, 'loaded as', dtype, 'in', meta['load_s'], 's')
            if a.stage.startswith('vlm'):
                items = [p for p in probes if p['id'] not in w.done]
                if a.limit:
                    items = items[:a.limit]
                cache = {}
                for p in items:
                    if time.time() > stop_at:
                        meta['truncated'] = True
                        break
                    if p['image'] not in cache:
                        cache = {p['image']: load_img(a.pkg, p['file'])}
                    c = draw_probe(cache[p['image']], p)
                    w.put(dict(id=p['id'], q1=ask(c, Q1), q2=ask(c, Q2)))
                    n_done += 1
            else:
                # latency block first (ride frames, alone and back-to-back with Mask2Former on the corridor crop)
                if not os.path.exists(lat_path):
                    m2f = M2F()
                    ride = [r for r in images if r['dataset'] == 'ride'][:N_LAT]
                    with open(lat_path, 'w', encoding='utf-8') as lf:
                        for k, r in enumerate(ride):
                            im = load_img(a.pkg, r['file'])
                            t_full, _ = m2f.run(im, crop=False)
                            t_crop, _ = m2f.run(im, crop=True)
                            sync(); t0 = time.perf_counter()
                            fn(im, r['id'] + '__lat') if needs_id else fn(im)
                            sync(); t_model = time.perf_counter() - t0
                            sync(); t0 = time.perf_counter()
                            m2f.run(im, crop=True)
                            fn(im, r['id'] + '__lat') if needs_id else fn(im)
                            sync(); t_pair = time.perf_counter() - t0
                            lf.write(json.dumps(dict(id=r['id'], k=k, m2f_full=t_full, m2f_crop=t_crop, model=t_model,
                                                     pair=t_pair, max_mem_gb=max_mem())) + '\n')
                    del m2f
                    torch.cuda.empty_cache() if DEV == 'cuda' else None
                    for sub in ('oneformer', 'depth'):
                        dd = os.path.join(a.out, sub)
                        if os.path.isdir(dd):
                            for fn_ in os.listdir(dd):
                                if '__lat' in fn_:
                                    os.remove(os.path.join(dd, fn_))
                items = [r for r in images if r['id'] not in w.done]
                if a.limit:
                    items = items[:a.limit]
                for r in items:
                    if time.time() > stop_at:
                        meta['truncated'] = True
                        break
                    im = load_img(a.pkg, r['file'])
                    sync(); t0 = time.perf_counter()
                    rec = fn(im, r['id']) if needs_id else fn(im)
                    sync()
                    rec.update(id=r['id'], sec=round(time.perf_counter() - t0, 4), w=im.width, h=im.height)
                    w.put(rec)
                    n_done += 1
            break
        except (FloatingPointError, RuntimeError, ValueError, TypeError) as e:
            meta['errors'].append(f'{dtype}: {type(e).__name__}: {e}'[:2000])
            log('FAILED with', dtype, type(e).__name__, str(e)[:500])
            traceback.print_exc()
            torch.cuda.empty_cache() if DEV == 'cuda' else None
            if not n_done and os.path.exists(lat_path):
                os.remove(lat_path)           # incomplete latency block of the failed dtype
            if n_done:                     # do not mix dtypes inside one output file
                break
    meta.update(n_new=n_done, finished=time.time(), max_mem_gb=round(max_mem(), 2))
    json.dump(meta, open(os.path.join(a.out, a.stage + '.meta.json'), 'w', encoding='utf-8'), indent=1)
    log(a.stage, 'done', n_done, 'items; truncated' if meta['truncated'] else '')


if __name__ == '__main__':
    main()
