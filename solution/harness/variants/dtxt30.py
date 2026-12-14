"""dino.txt (DINOv2 ViT-L/14 with registers + text tower, official torch.hub entry of facebookresearch/dinov2, Apache-2.0) as the NAMER of a track
that the camera already calls a thing. It is not evidence (RESULTS.md 16.8: AUC 0.74 against 0.92-0.94 for the k-NN share).
One 224 px crop per track (2.8 m wide, its centre 1 m above the foot), plain; the whole-crop score (class token + patch mean) against the class
prompts and the background prompts. Runs on the GPU if there is one, else on the CPU. TORCH_HOME must hold the hub folder (model code and weights).

out/step30/dtxt_text.npz holds the prompts' text embeddings and the model temperature, so a run needs only the vision half (1.3 GB, not the
2 GB text tower). It was made once with the whole hub model (encode_text of TEXT, normalised; logit_scale.exp()) by the DTXT_FULL=1 branch of
this file in the development code (commit 3262eaf); scores are identical to the full model."""
import math, os, sys

import cv2
import numpy as np

CLASSES = {'person': 'person', 'pole': 'metal pole', 'tripod': 'surveying tripod', 'drum': 'barrel', 'barrier': 'construction barrier', 'block': 'concrete block',
           'beam': 'wooden beam', 'box': 'cardboard box', 'rock': 'rock', 'branch': 'tree branch', 'bicycle': 'bicycle', 'wheelchair': 'wheelchair',
           'ladder': 'ladder', 'gate': 'gate'}
BACK = ['an empty railway track', 'a shadow on railway tracks', 'a railway switch', 'gravel between rails',
        'a railway switch motor', 'a point machine', 'rail switch points', 'a metal box beside railway tracks',
        'a paved level crossing', 'a road crossing railway tracks', 'clear railway track', 'track furniture', 'a railway switch part']
NAMES = list(CLASSES)
TEXT = [f'a photo of a {w} on a railway track' for w in CLASSES.values()] + [f'a photo of {b}' for b in BACK]


class Txt:
    def __init__(self):
        """loads the vision half of the model and the stored text embeddings (in the constructor, not in a picture)"""
        import torch
        self.NAMES = NAMES; self.nc = len(NAMES); self.t = torch; self.dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        z = np.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out', 'step30', 'dtxt_text.npz'), allow_pickle=True)
        assert [str(x) for x in z['text']] == TEXT, 'dtxt_text.npz was made for other prompts'
        sys.path.insert(0, os.path.join(torch.hub.get_dir(), 'facebookresearch_dinov2_main'))
        from dinov2.hub.backbones import dinov2_vitl14_reg
        from dinov2.hub.utils import _DINOV2_BASE_URL, _safe_load_state_dict_from_url
        from dinov2.hub.text.dinotxt_model import DinoTxtConfig, DinoTxt
        from dinov2.hub.text.dinov2_wrapper import DINOv2Wrapper
        from dinov2.hub.text.text_transformer import TextTransformer
        # the model as the hub entry builds it, with a one-layer stand-in for the text tower (dropped after the build)
        cfg = DinoTxtConfig(embed_dim=2048, vision_model_freeze_backbone=True, vision_model_train_img_size=224, vision_model_use_class_token=True, vision_model_use_patch_tokens=True, vision_model_num_head_blocks=2,
                            vision_model_head_blocks_drop_path=0.3, vision_model_use_linear_projection=False, vision_model_patch_tokens_pooler_type='mean', vision_model_patch_token_layer=1, text_model_freeze_backbone=False,
                            text_model_num_head_blocks=0, text_model_head_blocks_is_causal=False, text_model_head_blocks_drop_prob=0.0, text_model_tokens_pooler_type='argmax', text_model_use_linear_projection=True,
                            init_logit_scale=math.log(1 / 0.07), init_logit_bias=None, freeze_logit_scale=False)
        vb = DINOv2Wrapper(dinov2_vitl14_reg()); tb = TextTransformer(context_length=77, vocab_size=49408, dim=1280, num_heads=20, num_layers=1, ffn_ratio=4, is_causal=True, ls_init_value=None, dropout_prob=0.0)
        m = DinoTxt(cfg, vb, tb); m.init_weights(); m.visual_model.backbone = vb; m.eval()
        m.visual_model.head.load_state_dict(_safe_load_state_dict_from_url(_DINOV2_BASE_URL + '/dinov2_vitl14/dinov2_vitl14_reg4_dinotxt_tet1280d20h24l_vision_head.pth', map_location='cpu'), strict=True)
        m.text_model = None; self.m = m.to(self.dev); self.Tc = torch.tensor(z['T'].astype(np.float32), device=self.dev); self.scale = float(z['scale'])
        if self.dev == 'cuda': self.m = self.m.half()
        self.Tp = torch.nn.functional.normalize(self.Tc[:, self.Tc.shape[1] // 2:], dim=-1)          # the patch-aligned half of every prompt
        self.mean = torch.tensor([0.485, 0.456, 0.406], device=self.dev).view(1, 3, 1, 1); self.std = torch.tensor([0.229, 0.224, 0.225], device=self.dev).view(1, 3, 1, 1)

    def _tokens(self, crops):
        t = self.t; x = t.from_numpy(np.ascontiguousarray(np.stack(crops)[..., ::-1])).to(self.dev).permute(0, 3, 1, 2).float() / 255.0; x = (x - self.mean) / self.std
        with t.no_grad(): return self.m.get_visual_class_and_patch_tokens(x.half() if self.dev == 'cuda' else x)

    def __call__(self, crops):
        """224 px BGR crops -> score vectors (len(TEXT)) of the whole crop"""
        c, p = self._tokens(crops); c = c.float(); p = p.float()
        e = self.t.nn.functional.normalize(self.t.cat([c, p.mean(1)], -1), dim=-1); return list((e @ self.Tc.T).cpu().numpy().astype(np.float32))

    def patches(self, crops):
        """224 px BGR crops -> per crop the (16, 16, len(TEXT)) scores of its PATCHES against the patch-aligned half of every prompt (nmap39's name map)"""
        _, p = self._tokens(crops); n = int(round(p.shape[1] ** 0.5))
        S = (self.t.nn.functional.normalize(p.float(), dim=-1) @ self.Tp.T).reshape(len(crops), n, n, -1).cpu().numpy(); return list(S.astype(np.float32))

    def read(self, m):
        """mean score vector -> (log-odds 'a class prompt against a background prompt' at the model's temperature, index of the best prompt)"""
        return float(np.logaddexp.reduce(self.scale * m[:self.nc]) - np.logaddexp.reduce(self.scale * m[self.nc:])), int(np.argmax(m))


def cut(img, u, v, s):
    """the namer's crop: a square 2.8 m wide (at least 24 px) whose centre lies 1 m above the foot point (u, v); s = pixels per metre there; 224 px"""
    side = max(24.0, 2.8 * s); x0, y0 = u - side / 2, v - s - side / 2; M = np.array([[224.0 / side, 0, -x0 * 224.0 / side], [0, 224.0 / side, -y0 * 224.0 / side]])
    return cv2.warpAffine(img, M, (224, 224), flags=cv2.INTER_CUBIC if side < 224 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
