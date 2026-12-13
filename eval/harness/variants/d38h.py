"""conf-dips study, d38h = v38e + miss_hold='all': a picture with no hit on a listed echo and no clear look holds the camera mean (missing, not negative)."""

import hashlib, json, os

from variants.compose import Composite

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(Composite):
    name = 'd38h'
    masks, track = 'own', True
    env = {**Composite.env, 'V25_CROP': '1', 'D16_MODEL': 'v3'}
    stages = {**Composite.stages, 'farcrop': ['crop25.FarCrop.__call__']}
    all30 = dict(DOWN=0.12, name=True, txt=True, NAVG=5, dino_store='out/step18/store18_v3.npz', dino_table='out/step18/llr18_v3.json', dino_spec='any:c2-8+b2-8@5', hold=True, merge=True, decide=True, FAR_T=0.025, FAR_Z=400.0, moving=True, OWN_KEEP=0.2, K_HOLD=2.0, dbody=True, wide=True, did_fix=True, look=True, LOOK_SHARE=0.3, GC_VOTES=6, dfoot='person', swname=True, sw_safe=True, span_shape=True, BACK_N=25, miss_hold='all', nmap='swap', echo_first=True, R_AT=-1.4, R_STEP=0.25, R_CAP=-0.4)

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
