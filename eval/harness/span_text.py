"""dino.txt check of the switch spans (crops from span_crops.py): whole-crop score (class token + patch mean, as variants/dtxt30.py) against
three switch prompts and four other prompts; a span is KEPT when a switch prompt has the highest score. The prompts' text embeddings are computed
once with the full hub model's text tower (fixed prompts, nothing tuned). TORCH_HOME must hold the hub folder.
python span_text.py <crop dir> <out json>"""
import json, sys, os, io, numpy as np, cv2, torch
SW = ['a railway switch', 'railroad switch points on the track', 'a turnout where two tracks join']
OTH = ['a plain railway track', 'two parallel railway tracks', 'a paved level crossing', 'gravel']
D, OUTP = sys.argv[1:3]; meta = json.load(open(os.path.join(D, 'meta.json'), encoding='utf-8')); dev = 'cuda' if torch.cuda.is_available() else 'cpu'
m = torch.hub.load('facebookresearch/dinov2', 'dinov2_vitl14_reg4_dinotxt_tet1280d20h24l').to(dev).eval()
sys.path.insert(0, os.path.join(torch.hub.get_dir(), 'facebookresearch_dinov2_main')); from dinov2.hub.text.tokenizer import Tokenizer
vp = os.path.expanduser(os.environ.get('DTXT_VOCAB') or os.path.join(torch.hub.get_dir(), 'bpe_simple_vocab_16e6.txt.gz'))
tok = Tokenizer(vocab_path=io.BytesIO(open(vp, 'rb').read())).tokenize(SW + OTH).to(dev)
with torch.no_grad(): T = torch.nn.functional.normalize(m.encode_text(tok).float(), dim=-1)
np.savez(os.path.join(D, 'text_emb.npz'), T=T.cpu().numpy(), text=np.array(SW + OTH, dtype=object))
mean = torch.tensor([0.485, 0.456, 0.406], device=dev).view(1, 3, 1, 1); std = torch.tensor([0.229, 0.224, 0.225], device=dev).view(1, 3, 1, 1)
for e in meta:
    if not e.get('file'): e['verdict'] = None; continue
    img = cv2.imread(os.path.join(D, e['file'])); x = torch.from_numpy(np.ascontiguousarray(img[None, ..., ::-1])).to(dev).permute(0, 3, 1, 2).float() / 255.0
    with torch.no_grad():
        c, p = m.get_visual_class_and_patch_tokens((x - mean) / std)
        s = (torch.nn.functional.normalize(torch.cat([c.float(), p.float().mean(1)], -1), dim=-1) @ T.T)[0].cpu().numpy()
    b = int(np.argmax(s)); e['scores'] = [round(float(v), 4) for v in s]; e['best'] = (SW + OTH)[b]; e['verdict'] = 'keep' if b < len(SW) else 'drop'
json.dump(meta, open(OUTP, 'w', encoding='utf-8'), indent=1)
for e in meta: print(e['pk'], e['rule'], int(e['start']), int(e['end']), 'TRUE' if e['true'] else 'false', e.get('verdict'), e.get('best'))
