"""Step 10: play whole packages with one variant, with the disk memo of variants/cache10.py (for a machine without a GPU).
    HARNESS_SET=real SW_CACHE=dir python step10_play.py VARIANT PACKAGE...        rows -> data/cache/rows/<version>/<package>/0_<n>_w0.json (as run.py --whole)
    SW_CHUNK=k/n ...                                                               precompute mode: only fills the far-crop store, rows are thrown away"""
import os, sys, time

import run as R
from common import *
from variants import cache10

if __name__ == '__main__':
    R.init(sys.argv[1]); cache10.install()
    for name in sys.argv[2:]:
        t = time.time(); n = len(R.pkg(name)['frames'])
        if os.environ.get('SW_CHUNK'): R.play(name, 0, n, 0)
        else: R.burst(name, 0, n, 0)
        if os.environ.get('SW_DBG') and getattr(R.VAR, 'sw10s', None): save(os.environ['SW_DBG'], dict(dbg=R.VAR.sw10s['dbg'], log=R.VAR.sw10s['log'], elog=R.VAR.sw10s['elog']))
        print(name, R.VAR.version(), n, 'pictures', round(time.time() - t), 's', cache10.STAT, flush=True)
