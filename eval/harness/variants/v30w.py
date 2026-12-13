"""Night 2, v30w = v30t (the MIDDLE form, see variants/v30t.py) with the far crop's person level from agent D's external study: FAR_T = 0.025 = the level
that 5 % of external person-free 4x crops exceed (plain, switch and crossing places of the RailGoerl24 DEV recordings). v30t's 0.0024 was the 99th percentile of
ONE clear external recording (218 crops) and, like the solution's 0.0029, lets through 16 % of external person-free crops beyond 400 m. The level is used where D measured it, for echoes beyond 400 m
(FAR_Z); nearer, the solution's 0.0029 stays: on the clear external recording it is exceeded in 0-2 % of the crops at 200-400 m. See variants/all30.py."""
import hashlib, json, os

from variants.compose import Composite

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(Composite):
    name = 'v30w'
    masks, track = 'own', True
    env = {**Composite.env, 'V25_CROP': '1', 'D16_MODEL': 'v3'}
    stages = {**Composite.stages, 'farcrop': ['crop25.FarCrop.__call__']}
    all30 = dict(DOWN=0.12, name=True, txt=True, NAVG=5, dino_store='out/step18/store18_v3.npz', dino_table='out/step18/llr18_v3.json', dino_spec='any:c2-8+b2-8@5', hold=True, merge=True, decide=True, FAR_T=0.025, FAR_Z=400.0, moving=True, OWN_KEEP=0.2, K_HOLD=2.0, dbody=True, wide=True, did_fix=True, echo_cap=True, echo_first=True, R_AT=-1.4, R_STEP=0.25, R_CAP=-0.4)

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
