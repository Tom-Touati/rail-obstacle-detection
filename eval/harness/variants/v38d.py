"""Night 2, v38d = v38e + p_res=True (test form).
Night 2, v38e = v38c + span_shape=True (span ends from the shape of the width profile).
Night 2, v38c = v38b + sw_safe=True, p_res=True, span_shape=True, BACK_N=25, (all30 head: sw_safe, BACK_N).
Night 2, v38b = v36b + swname=True (the class word of an echo at a switch: 'object at switch' -> 'switch' / 'person' / a thing name; switch spans from
variants/span38.py; no change of any confidence) + nmap='swap' (branch exp/name-verify, v39c: a dino.txt thing name must agree with its own patch map, else it is
replaced by a name whose map agrees; ride rows identical to v36b's in that branch's check). Below: v36b's own head.
Night 2, v36b: the ECHO-FIRST form of the all-objects pipeline (variants/all30.py), one of three for the user's choice (v36a low prior, v36b echo-first,
v36c middle): a confirmed echo rises above the alarm line by itself (p 0.20 at confirmation, 0.40 after 4 more reports); it is lowered only by a switch seen on the
line at its place together with clear looks at a size at which the camera resolves flat things (about 50 m). Cost: an empty switch's echo is at alarm level until then.
Everything else is the same in the three: one track per thing in track coordinates; bodies of a picture assigned together with one common row offset, evidence as
running means weighted by ownership, ownership kept once decided; names from the segmenter's person label and dino.txt (agent D's either rule, D's store of external
DEV regions); D's one-sided strip term and band-wide flag; far-crop person level from external data beyond 400 m (0.025); kept evidence forgotten in proportion to
how long it was gathered, and only against a detector that is still looking (look=True, new in v31). Every number: the head of variants/all30.py.
v36b = v32b + LOOK_SHARE 0.3 and GC_VOTES 6 (two findings of eval30 on v32a: the lying person's kept evidence, one 'infrastructure' row on a gate).
v36b = v32b + dfoot='person' (agent D): a camera-only person track takes its place from the strip region's foot range; SIG_CAM 0.07 (the stated
range sigma of camera-only rows in the side data). Developed AFTER agent E's one HELD read of v32a-c; evaluated on the ride and external DEV only."""
import hashlib, json, os

from variants.compose import Composite

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(Composite):
    name = 'v38d'
    masks, track = 'own', True
    env = {**Composite.env, 'V25_CROP': '1', 'D16_MODEL': 'v3'}
    stages = {**Composite.stages, 'farcrop': ['crop25.FarCrop.__call__']}
    all30 = dict(DOWN=0.12, name=True, txt=True, NAVG=5, dino_store='out/step18/store18_v3.npz', dino_table='out/step18/llr18_v3.json', dino_spec='any:c2-8+b2-8@5', hold=True, merge=True, decide=True, FAR_T=0.025, FAR_Z=400.0, moving=True, OWN_KEEP=0.2, K_HOLD=2.0, dbody=True, wide=True, did_fix=True, look=True, LOOK_SHARE=0.3, GC_VOTES=6, dfoot='person', swname=True, sw_safe=True, p_res=True, span_shape=True, BACK_N=25,  nmap='swap', echo_first=True, R_AT=-1.4, R_STEP=0.25, R_CAP=-0.4)

    def extra_files(self):
        r = os.path.dirname(HERE); return super().extra_files() + [os.path.join(HERE, 'all30.py'), os.path.join(HERE, 'span38.py'), os.path.join(HERE, 'nmap39.py'), os.path.join(r, 'out/step39/namemap_levels.json'), os.path.join(HERE, 'dino16.py'), os.path.join(HERE, 'dtxt30.py'), os.path.join(r, 'out/step18/store18_v3.npz'), os.path.join(HERE, 'dino18.py'), os.path.join(r, 'out/step18/llr18_v3.json'), os.path.join(r, 'out/step16/store_v3.npz')]

    def version(self):
        k = json.dumps(self.all30, sort_keys=True) + str(sorted((a, b) for a, b in os.environ.items() if a.startswith(('A30_', 'D16_')) and a not in ('D16_CACHE', 'D16_V3', 'A30_STORE')))
        return super().version() + '-' + hashlib.md5(k.encode()).hexdigest()[:6]

    def load(self, seg='none'):
        super().load(seg)
        from variants import all30
        all30.install(self, **self.all30); return self

    def start(self, pk):
        self._pkname = pk.get('name'); self._pksrc = (pk.get('sim') or {}).get('src'); super().start(pk)      # the k-NN store leaves the played recording's own entries out
