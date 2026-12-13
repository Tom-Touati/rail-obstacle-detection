"""Night 2, v37p (see the last lines; the text below is v36a's): the LOW-PRIOR form of the all-objects pipeline (variants/all30.py), one of three for the user's choice (v36a low prior, v36b echo-first,
v36c middle): a radar-only echo is 'object' at p 0.14 -> 0.23, under the alarm line; alarms need camera evidence.
Everything else is the same in the three: one track per thing in track coordinates; bodies of a picture assigned together with one common row offset, evidence as
running means weighted by ownership, ownership kept once decided; names from the segmenter's person label and dino.txt (agent D's either rule, D's store of external
DEV regions); D's one-sided strip term and band-wide flag; far-crop person level from external data beyond 400 m (0.025); kept evidence forgotten in proportion to
how long it was gathered, and only against a detector that is still looking (look=True, new in v31). Every number: the head of variants/all30.py.
v32a = v31a + LOOK_SHARE 0.3 and GC_VOTES 6 (two findings of eval30 on v31a: the lying person's kept evidence, one 'infrastructure' row on a gate).
v36a = v32a + dfoot='person' (agent D): a camera-only person track takes its place from the strip region's foot range; SIG_CAM 0.07 (the stated
range sigma of camera-only rows in the side data). Developed AFTER agent E's one HELD read of v32a-c; evaluated on the ride and external DEV only.
v37a = v36a + name_keep (an earned thing name is replaced only by one that leads the whole track's votes) and the person-height rule (P_HLO 1.0 m,
P_HHI 2.5 m: a segmenter person piece outside a standing person's height at the track's range gives object evidence but not 'person'). Post-freeze, ride + DEV only.
v37p = v37a + p_res: the person class is not held through pictures without a body where the camera resolves a thing (S_NEG). Post-freeze, ride + DEV only."""
import hashlib, json, os

from variants.compose import Composite

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(Composite):
    name = 'v37p'
    masks, track = 'own', True
    env = {**Composite.env, 'V25_CROP': '1', 'D16_MODEL': 'v3'}
    stages = {**Composite.stages, 'farcrop': ['crop25.FarCrop.__call__']}
    all30 = dict(DOWN=0.12, name=True, txt=True, NAVG=5, dino_store='out/step18/store18_v3.npz', dino_table='out/step18/llr18_v3.json', dino_spec='any:c2-8+b2-8@5', hold=True, merge=True, decide=True, FAR_T=0.025, FAR_Z=400.0, moving=True, OWN_KEEP=0.2, K_HOLD=2.0, dbody=True, wide=True, did_fix=True, look=True, LOOK_SHARE=0.3, GC_VOTES=6, dfoot='person', SIG_CAM=0.07, name_keep=True, P_HHI=2.5, p_res=True)

    def extra_files(self):
        r = os.path.dirname(HERE); return super().extra_files() + [os.path.join(HERE, 'all30.py'), os.path.join(HERE, 'dino16.py'), os.path.join(HERE, 'dtxt30.py'), os.path.join(r, 'out/step18/store18_v3.npz'), os.path.join(HERE, 'dino18.py'), os.path.join(r, 'out/step18/llr18_v3.json'), os.path.join(r, 'out/step16/store_v3.npz')]

    def version(self):
        k = json.dumps(self.all30, sort_keys=True) + str(sorted((a, b) for a, b in os.environ.items() if a.startswith(('A30_', 'D16_')) and a not in ('D16_CACHE', 'D16_V3', 'A30_STORE')))
        return super().version() + '-' + hashlib.md5(k.encode()).hexdigest()[:6]

    def load(self, seg='none'):
        super().load(seg)
        from variants import all30
        all30.install(self, **self.all30); return self

    def start(self, pk):
        self._pkname = pk.get('name'); self._pksrc = (pk.get('sim') or {}).get('src'); super().start(pk)      # the k-NN store leaves the played recording's own entries out
