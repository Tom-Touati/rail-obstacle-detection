"""Step 11: v29_s11m with bodies of ANY kind and a class-free name. The far crop's bodies are boxes of the any-object map (everything that is not a
background label: SW_ANY=1), handed to the echoes in metres as in v29_s11m; such a body raises the echo's confidence as a person body does. The name
stays 'unknown obstacle' unless the segmenter itself says person: the whole-frame person label on the echo in this picture, or the person map of
the same crop under the body (v25's threshold) in 40 % of the recent pictures (the hold's memory). Other names come from CLIP as before."""
import collections

from variants.v29_s11m import Variant as B


class Variant(B):
    name = 'v29_s11a'
    env = {**B.env, 'SW_ANY': '1'}

    def load(self, seg='none'):
        super().load(seg); f0 = self.frame; ema = collections.defaultdict(float); V = self

        def frame(f):
            rows, ms = f0(f); lab, pers = getattr(V, '_lab', {}), getattr(V, '_pers', {})
            for r in rows:
                if r['id'][0] != 'r': continue
                t = int(r['id'][1:]); p = bool(lab.get(t) or pers.get(t)); ema[t] = 0.8 * ema[t] + 0.2 * p
                if r['class'] == 'person' and not r.get('_cp') and not (lab.get(t) or ema[t] >= 0.4): r['class'] = 'unknown obstacle'
            return rows, ms
        self.frame = frame; return self
