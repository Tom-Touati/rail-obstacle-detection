"""Step 16: the core that transfers (v29_s9og = v16's radar and camera on the solution's own masks + holes + CLIP names + the far crop; no order
rule, no hold, no switch class) + a class-agnostic DINO strip detector as a parallel branch (variants/dino16.py): a confirmed region with no core
row at its place is a new row 'unknown obstacle'; its confidence comes from the track's own evidence (mean Z, pictures seen, k-NN 'a thing' share of
the region's embedding against a store of external DEV regions); a core row of a thing at the same place gets that evidence added (never
lowered) and keeps its own name unless it had none; CLIP's plain-crop term is not added to the new rows (on these regions its object score does not
separate non-person things from clear track: AUC 0.53 on DEV); CLIP names a new row from the crop with the ring fitted to the region.
Detector model: DINOv3 ViT-S/16 (facebook/dinov3-vits16-pretrain-lvd1689m, Meta's DINOv3 licence, loaded from a local folder D16_V3). v29_s16v2 = the same with DINOv2 ViT-S/14."""
import hashlib, os

from variants.v29_s9og import Variant as CORE

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(CORE):
    name = 'v29_s16'
    env = {**CORE.env, 'D16_MODEL': 'v3'}
    dino16 = dict(table='out/step16/llr_dino16_v3.json', store='out/step16/store_v3.npz', fuse=True, clip_conf=False)

    def extra_files(self):
        r = os.path.dirname(HERE); return super().extra_files() + [os.path.join(HERE, 'dino16.py'), os.path.join(r, self.dino16['table'])] + ([os.path.join(r, self.dino16['store'])] if self.dino16.get('store') else [])

    def version(self):
        k = str(sorted(self.dino16.items())) + str(sorted((a, b) for a, b in os.environ.items() if a.startswith('D16_') and a != 'D16_CACHE'))
        return super().version() + '-' + hashlib.md5(k.encode()).hexdigest()[:6]

    def load(self, seg='none'):
        super().load(seg)
        from variants import dino16
        dino16.install(self, **self.dino16); return self

    def start(self, pk):
        self._pkname = pk.get('name'); self._pksrc = (pk.get('sim') or {}).get('src'); super().start(pk)      # the store leaves the played recording's own examples out
