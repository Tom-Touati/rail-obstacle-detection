"""Link the git-ignored ride data from a data folder into this checkout, so that tests/ and eval/tests/ run from any
checkout or worktree (audit pass 107 SA2). The code under test (eval/own_eval.py, eval/radar_faults.py,
eval/moving_radar_check.py, tools/dashboard/build_data.py, inject.py runs) finds its data next to itself, so the
data must sit in the checkout; this script puts links there instead of copies.

    TESTS_MAIN=<folder with the ride data> python tests/link_data.py     (or: python tests/link_data.py <folder>)

Linked (only if missing here): frames/, tools/rails/seg_m2f/, eval/synth/, eval/external/osdar23/,
eval/external/railgoerl24/, runs/pk/ (night package) as directory links (Windows junctions, else symlinks), and
frames.csv, ins.csv, radar.json, inject.py as hard links (copies if the folders are on different drives).
Nothing in the data folder is changed. Remove the links with `rmdir` (Windows) / `rm` on the link, never recursively.
"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = ['frames', os.path.join('tools', 'rails', 'seg_m2f'), os.path.join('eval', 'synth'),
        os.path.join('eval', 'external', 'osdar23'), os.path.join('eval', 'external', 'railgoerl24'), os.path.join('runs', 'pk')]
FILES = ['frames.csv', 'ins.csv', 'radar.json', 'inject.py']


def link_dir(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.name == 'nt':
        subprocess.run(['cmd', '/c', 'mklink', '/J', dst, src], check=True, capture_output=True)
    else:
        os.symlink(src, dst, target_is_directory=True)


def main():
    main_dir = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('TESTS_MAIN', ''))
    if not main_dir or not os.path.isfile(os.path.join(main_dir, 'ins.csv')):
        raise SystemExit('give the data folder (with ins.csv, frames/, ...) as argument or in env TESTS_MAIN')
    if os.path.samefile(main_dir, ROOT):
        print('data folder is this checkout: nothing to link'); return
    for d in DIRS:
        src, dst = os.path.join(main_dir, d), os.path.join(ROOT, d)
        if os.path.exists(dst) or not os.path.isdir(src):
            print(f'skip {d}' + ('' if os.path.isdir(src) else ' (not in the data folder)')); continue
        link_dir(src, dst); print(f'linked {d}/')
    for f in FILES:
        src, dst = os.path.join(main_dir, f), os.path.join(ROOT, f)
        if os.path.exists(dst):
            print(f'skip {f}'); continue
        try:
            os.link(src, dst); print(f'hard-linked {f}')
        except OSError:
            shutil.copy2(src, dst); print(f'copied {f}')
    os.makedirs(os.path.join(ROOT, 'runs', 'tests'), exist_ok=True)


if __name__ == '__main__':
    main()
