"""Run Perception over the ride outside inject.py (same event order: inject.load_events) and save its per-frame
diagnostics (radar state, cues, evidence parts) to runs/<tag>.debug.json. Dev cache segmentation.
    python eval/run_debug.py --tag dev [--package .]"""
import argparse, importlib.util, json, os, sys
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--tag', default='dev'); ap.add_argument('--package', default=PKG)
    ap.add_argument('--seg', default=os.path.join(PKG, 'tools', 'rails', 'seg_m2f'))
    ap.add_argument('--solution-dir', default=os.path.join(PKG, 'solution')); a = ap.parse_args()
    os.environ.setdefault('PERCEPTION_DEV', '1'); os.environ.setdefault('PERCEPTION_SEG', 'cache:' + a.seg)
    sys.path.insert(0, PKG); sys.path.insert(0, a.solution_dir)
    import inject
    from perception import Perception
    p = Perception()
    for t, _, _, kind, msg in inject.load_events(a.package):
        if kind == 'ins': p.on_ins(msg)
        elif kind == 'radar': p.on_radar(msg)
        else: p.on_frame(dict(index=msg['index'], time_ms=msg['time_ms'], image=None))
    out = os.path.join(PKG, 'runs', f'{a.tag}.debug.json')
    def clean(o):
        if isinstance(o, dict): return {k: clean(v) for k, v in o.items() if k != 'track'}
        if isinstance(o, list): return [clean(v) for v in o]
        if isinstance(o, float): return round(o, 3)
        return o
    json.dump(clean(p.debug), open(out, 'w')); print('wrote', out)
if __name__ == '__main__':
    main()
