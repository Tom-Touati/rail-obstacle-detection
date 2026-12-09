"""Process OSDaR23 zips as they finish downloading: extract only rgb_center + labels, prep, segment (CPU), evaluate.

    python eval/external/osdar_batch.py <download dir> <extract root> <seq name> [...]
"""
import os, subprocess, sys, time, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
dl, ext, names = sys.argv[1], sys.argv[2], sys.argv[3:]
todo = list(names)
while todo:
    for n in list(todo):
        z = os.path.join(dl, n + '.zip')
        if not os.path.exists(z):
            continue
        try:
            zf = zipfile.ZipFile(z)
        except zipfile.BadZipFile:
            continue
        dst = os.path.join(ext, n)
        for m in zf.namelist():
            if m.startswith(('rgb_center/', 'novatel_oem7_inspva/')) or m.endswith('_labels.json') or m in ('readme.md', 'calibration.txt'):
                zf.extract(m, dst)
        out = os.path.join(ROOT, 'eval', 'external', 'osdar23', n)
        py = sys.executable
        subprocess.run([py, os.path.join(ROOT, 'eval', 'external', 'osdar_prep.py'), dst], check=True)
        subprocess.run([py, os.path.join(ROOT, 'tools', 'rails', 'segment_rails.py'), '--frames', os.path.join(out, 'frames'),
                        '--out', os.path.join(out, 'seg')], check=True, stderr=subprocess.DEVNULL)
        print('SEGMENTED', n, flush=True)
        todo.remove(n)
    time.sleep(20)
print('ALL DONE', flush=True)
