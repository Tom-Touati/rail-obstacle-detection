"""Segmentation cache of solution_v27's own (cropped, fp16) segmenter: the same class the live run uses, on frames decoded as inject.py does.
    python eval/v27_seg_cache.py <package> ... --root <dir>      -> <dir>/<package name>/{labels,rail}/<frame>.png, then .done
Development only. Sets no solution state: one frame in, one mask out."""
import argparse, glob, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import cv2
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(PKG, 'solution_v27'))
os.environ.setdefault('V27_PARTS', 'v19,v20')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('pkgs', nargs='+'); ap.add_argument('--root', required=True); ap.add_argument('--stop-after-s', type=float, default=1e9, help='start no new package after this many seconds'); ap.add_argument('--frames', default='frames')
    a = ap.parse_args()
    import params as P
    from camera import M2FSegmenter
    assert P.REALTIME_SEG
    seg = M2FSegmenter()
    t_all = time.time()
    with ThreadPoolExecutor(3) as ex:
        for p in a.pkgs:
            out = os.path.join(a.root, os.path.basename(os.path.normpath(p)))
            if os.path.exists(os.path.join(out, '.done')):
                continue
            if time.time() - t_all > a.stop_after_s:
                print('time limit, not started:', p, flush=True); continue
            for d in ('labels', 'rail'):
                os.makedirs(os.path.join(out, d), exist_ok=True)
            t = time.time(); files = sorted(glob.glob(os.path.join(p, a.frames, '*.jpg'))); jobs = []; nxt = ex.submit(cv2.imread, files[0])
            for i, f in enumerate(files):
                img = nxt.result()
                if i + 1 < len(files):
                    nxt = ex.submit(cv2.imread, files[i + 1])
                lab, rail = seg({'image': img}); stem = os.path.splitext(os.path.basename(f))[0]
                jobs += [ex.submit(cv2.imwrite, os.path.join(out, d, stem + '.png'), m) for d, m in (('labels', lab), ('rail', rail))]
                if len(jobs) > 40:
                    assert all(j.result() for j in jobs[:20]); jobs = jobs[20:]
            assert all(j.result() for j in jobs)
            open(os.path.join(out, '.done'), 'w').write('ok')
            print(f'seg27 {os.path.basename(os.path.normpath(p))} {len(files)} frames {time.time() - t:.0f} s', flush=True)


if __name__ == '__main__':
    main()
