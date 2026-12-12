"""Step 13: v29_s10bh with the echo list dumped for contrast13.py (rows unchanged)."""
import os

from variants.v29_s10bh import Variant as B

HERE = os.path.dirname(os.path.abspath(__file__))


class Variant(B):
    name = 'v29_s13d'
    bg13 = dict(mode='dump')

    def extra_files(self):
        return super().extra_files() + [os.path.join(HERE, 'bg13.py')]

    def version(self):
        return super().version() + '-' + '_'.join(f'{k}{v}' for k, v in sorted(self.bg13.items())) + ('-' + os.path.basename(os.environ.get('BG_CUE', '')) if self.bg13['mode'] == 'cue' else '')

    def load(self, seg='none'):
        super().load(seg)
        from variants import bg13
        bg13.install(self, **self.bg13); return self
