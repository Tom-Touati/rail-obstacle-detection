"""Make the git-ignored ride data visible in this checkout, so that tests/ and eval/tests/ run from any checkout or
worktree (audit passes 107 SA2, 108 TA2, 110 VA1/VA2). The code under test (eval/own_eval.py, eval/radar_faults.py,
eval/moving_radar_check.py, tools/dashboard/build_data.py, inject.py runs) finds its data next to itself.

    TESTS_MAIN=<folder with the ride data> python tests/link_data.py     (or: python tests/link_data.py <folder>)
    ... run the tests ...
    TESTS_MAIN=<same folder> python tests/unlink_data.py     BEFORE removing the worktree (see README)

- Small files (frames.csv, ins.csv, radar.json, inject.py; < 0.5 MB together) are COPIED, never hard-linked, so an
  edit in this checkout cannot change the data folder's originals.
- Large read-only folders (frames/, tools/rails/seg_m2f/, eval/synth/, eval/external/osdar23/,
  eval/external/railgoerl24/, runs/pk/) become DIRECTORY LINKS (Windows junctions, else symlinks). Deleting a link
  recursively can delete the real data behind it: remove them only with tests/unlink_data.py.
- Exactly the links and copies made here are recorded, with their targets, in tests/.data_links.json (git-ignored);
  unlink_data.py removes nothing else.
- runs/tests/ (where test outputs go when TESTS_MAIN is unset) is created inside this checkout, and only when runs/
  is a real folder here; if runs/ is itself a link, nothing is created through it.
Nothing in the data folder is changed or created.
"""
import hashlib, json, os, shutil, stat, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_REL = os.path.join('tests', '.data_links.json')
DIRS = ['frames', os.path.join('tools', 'rails', 'seg_m2f'), os.path.join('eval', 'synth'),
        os.path.join('eval', 'external', 'osdar23'), os.path.join('eval', 'external', 'railgoerl24'), os.path.join('runs', 'pk')]
FILES = ['frames.csv', 'ins.csv', 'radar.json', 'inject.py']


def is_link(p):
    """True for a symlink or a Windows junction/reparse point; None if the path does not exist."""
    try:
        st = os.lstat(p)
    except FileNotFoundError:
        return None
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)


def _under_link(root, path):
    """True if `path` or any folder between it and `root` is a link (so writing there would land elsewhere)."""
    while os.path.normcase(path) != os.path.normcase(root) and len(path) > len(root):
        if is_link(path):
            return True
        path = os.path.dirname(path)
    return False


def link_dir(src, dst):
    if os.name == 'nt':
        subprocess.run(['cmd', '/c', 'mklink', '/J', dst, src], check=True, capture_output=True)
    else:
        os.symlink(src, dst, target_is_directory=True)


def link_all(root, data):
    """Link/copy the data of folder `data` into checkout `root`; returns the manifest written."""
    data, root = os.path.abspath(data), os.path.abspath(root)
    if not os.path.isfile(os.path.join(data, 'ins.csv')):
        raise SystemExit('give the data folder (with ins.csv, frames/, ...) as argument or in env TESTS_MAIN')
    if os.path.samefile(data, root):
        raise SystemExit('the data folder is this checkout: nothing to link')
    man_p = os.path.join(root, MANIFEST_REL)
    man = json.load(open(man_p)) if os.path.exists(man_p) else {'root': root, 'data': data, 'links': [], 'copies': {}}
    for d in DIRS:
        src, dst = os.path.join(data, d), os.path.join(root, d)
        if os.path.lexists(dst) or not os.path.isdir(src):
            print(f'skip {d}' + ('' if os.path.isdir(src) else ' (not in the data folder)')); continue
        parent = os.path.dirname(dst)
        if _under_link(root, parent):
            print(f'skip {d} (a parent folder here is a link)'); continue
        os.makedirs(parent, exist_ok=True)
        link_dir(src, dst)
        man['links'].append({'path': d, 'target': os.path.realpath(src)}); print(f'linked {d}/ -> {src}')
    for f in FILES:
        src, dst = os.path.join(data, f), os.path.join(root, f)
        if os.path.exists(dst) or not os.path.isfile(src):
            print(f'skip {f}'); continue
        shutil.copy2(src, dst)
        man['copies'][f] = hashlib.sha256(open(dst, 'rb').read()).hexdigest(); print(f'copied {f}')
    runs = os.path.join(root, 'runs')
    if not is_link(runs):
        os.makedirs(os.path.join(runs, 'tests'), exist_ok=True)
    else:
        print('runs/ is a link here: runs/tests not created (it would land in the link target)')
    os.makedirs(os.path.dirname(man_p), exist_ok=True)
    json.dump(man, open(man_p, 'w'), indent=1)
    return man


def main():
    link_all(ROOT, sys.argv[1] if len(sys.argv) > 1 else os.environ.get('TESTS_MAIN', ''))


if __name__ == '__main__':
    main()
