"""Make the git-ignored ride data visible in this checkout, so that tests/ and eval/tests/ run from any checkout or
worktree (audit passes 107 SA2, 108 TA2). The code under test (eval/own_eval.py, eval/radar_faults.py,
eval/moving_radar_check.py, tools/dashboard/build_data.py, inject.py runs) finds its data next to itself.

    TESTS_MAIN=<folder with the ride data> python tests/link_data.py     (or: python tests/link_data.py <folder>)
    ... run the tests ...
    python tests/unlink_data.py          BEFORE removing the worktree (see README)

- Small files (frames.csv, ins.csv, radar.json, inject.py; < 0.5 MB together) are COPIED, never hard-linked, so an
  edit in this checkout cannot change the data folder's originals.
- Large read-only folders (frames/, tools/rails/seg_m2f/, eval/synth/, eval/external/osdar23/,
  eval/external/railgoerl24/, runs/pk/) are DIRECTORY LINKS (Windows junctions, else symlinks). Deleting a link
  recursively can delete the real data behind it: remove them only with tests/unlink_data.py.
- Everything created is recorded in tests/.data_links.json (git-ignored), which unlink_data.py reads.
Nothing in the data folder is changed.
"""
import hashlib, json, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, 'tests', '.data_links.json')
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
    man = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {'links': [], 'copies': {}}
    for d in DIRS:
        src, dst = os.path.join(main_dir, d), os.path.join(ROOT, d)
        if os.path.lexists(dst) or not os.path.isdir(src):
            print(f'skip {d}' + ('' if os.path.isdir(src) else ' (not in the data folder)')); continue
        link_dir(src, dst); man['links'].append(d); print(f'linked {d}/ -> {src}')
    for f in FILES:
        src, dst = os.path.join(main_dir, f), os.path.join(ROOT, f)
        if os.path.exists(dst):
            print(f'skip {f}'); continue
        shutil.copy2(src, dst)
        man['copies'][f] = hashlib.sha256(open(dst, 'rb').read()).hexdigest(); print(f'copied {f}')
    os.makedirs(os.path.join(ROOT, 'runs', 'tests'), exist_ok=True)
    json.dump(man, open(MANIFEST, 'w'), indent=1)


if __name__ == '__main__':
    main()
