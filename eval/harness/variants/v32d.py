"""Night 2, v32d = v32a (the LOW-PRIOR form) with agent D's larger far crop: echoes beyond 400 m are looked at with a 6 x crop instead of 4 x and read at the
level that 5 % of external person-free 6 x crops exceed (far18.py, far18_x.json: 0.032; nothing of the ride). The 4 x crop is still made for its rail map, so the
crop pass costs about twice as much. See variants/v32a.py and variants/all30.py.
v32d = v31d + LOOK_SHARE 0.3 and GC_VOTES 6 (two findings of eval30 on v31a: the lying person's kept evidence, one 'infrastructure' row on a gate)."""
import hashlib, json, os

from variants.compose import Composite

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(Composite):
    name = 'v32d'
    masks, track = 'own', True
    env = {**Composite.env, 'V25_CROP': '1', 'D16_MODEL': 'v3'}
    stages = {**Composite.stages, 'farcrop': ['crop25.FarCrop.__call__']}
    all30 = dict(DOWN=0.12, name=True, txt=True, NAVG=5, dino_store='out/step18/store18_v3.npz', dino_table='out/step18/llr18_v3.json', dino_spec='any:c2-8+b2-8@5', hold=True, merge=True, decide=True, FAR_T=None, moving=True, OWN_KEEP=0.2, K_HOLD=2.0, dbody=True, wide=True, did_fix=True, look=True, LOOK_SHARE=0.3, GC_VOTES=6)

    def extra_files(self):
        r = os.path.dirname(HERE); return super().extra_files() + [os.path.join(HERE, 'all30.py'), os.path.join(HERE, 'dino16.py'), os.path.join(HERE, 'dtxt30.py'), os.path.join(r, 'far18.py'), os.path.join(r, 'far18_x.json'), os.path.join(r, 'sr12.py'), os.path.join(r, 'out/step18/store18_v3.npz'), os.path.join(HERE, 'dino18.py'), os.path.join(r, 'out/step18/llr18_v3.json'), os.path.join(r, 'out/step16/store_v3.npz')]

    def version(self):
        k = json.dumps(self.all30, sort_keys=True) + str(sorted((a, b) for a, b in os.environ.items() if a.startswith(('A30_', 'D16_')) and a not in ('D16_CACHE', 'D16_V3', 'A30_STORE')))
        return super().version() + '-' + hashlib.md5(k.encode()).hexdigest()[:6]

    def load(self, seg='none'):
        super().load(seg)
        import far18
        far18.install(self, zoom=6, false_rate='0.05')                                    # agent D: the far crop at 6 x for echoes beyond 400 m, read at the external 5 % level (far18_x.json); the map is scaled, so the track layer reads it unchanged
        from variants import all30
        all30.install(self, **self.all30); return self

    def start(self, pk):
        self._pkname = pk.get('name'); self._pksrc = (pk.get('sim') or {}).get('src'); super().start(pk)      # the k-NN store leaves the played recording's own entries out
