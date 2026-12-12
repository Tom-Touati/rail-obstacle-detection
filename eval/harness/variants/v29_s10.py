"""Step 10: v29_s9og + the switch class (variants/switch10.py): the far crop's person term only for the echo whose foot is in line with the person piece,
and a radar echo at a switch seen in the rail mask, with no in-line object, is called 'switch' and held below the alarm."""
import os

from variants.v29_s9og import Variant as S9OG

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(S9OG):
    name = 'v29_s10'
    sw10 = dict(foot=True, switch=True)

    def extra_files(self):
        return super().extra_files() + [os.path.join(HERE, 'switch10.py')]

    def version(self):
        from variants import switch10 as S
        return super().version() + '-' + '_'.join(str(x) for x in (int(self.sw10['foot']), int(self.sw10['switch']), S.NEAR, S.BEYOND, S.WIDE, S.GROW, S.KV, S.FRAC, S.OFF, S.ROW_TOL, S.MIN_BAND_PX, S.ROW_M, int(S.USE_ZOOM), S.PIECE_P))

    def load(self, seg='none'):
        super().load(seg)
        from variants import switch10
        switch10.install(self, **self.sw10); return self
