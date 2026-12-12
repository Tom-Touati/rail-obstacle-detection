"""Night 2, v30a: the skeleton of the all-objects pipeline (variants/all30.py). Front end = the solution's radar bookkeeping, whole-frame segmenter view
(own masks), far crop and Kalman-tracked rail holes; no CLIP, no veto, no map. Every row comes from the track layer: one track per thing, class 'object'
until evidence refines it ('person' from the segmenter's person pieces / far-crop person peaks; 'infrastructure' only with strong infrastructure evidence and
negative object evidence), confidence = smoothed log-odds sum, honest sources. Camera candidates: segmenter pieces, far-crop peaks, rail holes, DINOv3 strip
regions (k-NN 'a thing' share, store of external DEV regions only). Not in v30a: zoom-tile pieces, dino.txt names, ownership smoothing (own=False).
Every number and what it was set on: the head of variants/all30.py."""
import hashlib, json, os

from variants.compose import Composite

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(Composite):
    name = 'v30a'
    masks, track = 'own', True
    env = {**Composite.env, 'V25_CROP': '1', 'D16_MODEL': 'v3'}
    stages = {**Composite.stages, 'farcrop': ['crop25.FarCrop.__call__']}
    all30 = dict(own=False, still=False, prob=False, imap=False, R_AT=-0.6, R_STEP=0.2, R_CAP=0.0, REPORT_MIN=0.10, INFRA_PEN=1.5)

    def extra_files(self):
        r = os.path.dirname(HERE); return super().extra_files() + [os.path.join(HERE, 'all30.py'), os.path.join(HERE, 'dino16.py'), os.path.join(r, 'out/step16/llr_dino16_v3.json'), os.path.join(r, 'out/step16/store_v3.npz')]

    def version(self):
        k = json.dumps(self.all30, sort_keys=True) + str(sorted((a, b) for a, b in os.environ.items() if a.startswith(('A30_', 'D16_')) and a not in ('D16_CACHE', 'D16_V3', 'A30_STORE')))
        return super().version() + '-' + hashlib.md5(k.encode()).hexdigest()[:6]

    def load(self, seg='none'):
        super().load(seg)
        from variants import all30
        all30.install(self, **self.all30); return self

    def start(self, pk):
        self._pkname = pk.get('name'); self._pksrc = (pk.get('sim') or {}).get('src'); super().start(pk)      # the k-NN store leaves the played recording's own entries out
