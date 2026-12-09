"""Remove the directory links made by tests/link_data.py, safely (audit pass 108 TA2). Run it BEFORE removing a
worktree or deleting the checkout.

    python tests/unlink_data.py            (add --copies to also delete the copied small files, if unchanged)

For every path recorded in tests/.data_links.json (and, as a safety net, every known data path): if it is a
directory link (Windows junction or symlink) the LINK ONLY is removed (os.rmdir on a junction / os.unlink on a
symlink; never a recursive delete, so the data behind it is untouched). Anything that is not a link is refused and
reported. Copied files are deleted only with --copies and only if their hash still equals the one recorded at copy
time. Exit code 1 if anything was refused.
"""
import hashlib, json, os, stat, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, 'tests', '.data_links.json')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_data import DIRS  # noqa: E402


def is_dir_link(p):
    try:
        st = os.lstat(p)
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(st.st_mode):
        return True
    return bool(getattr(st, 'st_file_attributes', 0) & 0x400)   # FILE_ATTRIBUTE_REPARSE_POINT (junction)


def main():
    man = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {'links': [], 'copies': {}}
    refused = 0
    for d in sorted(set(man['links']) | set(DIRS)):
        p = os.path.join(ROOT, d)
        k = is_dir_link(p)
        if k is None:
            continue
        if not k:
            if d in man['links']:
                print(f'REFUSED {d}: recorded as a link but is a real folder; not touched'); refused += 1
            continue                     # a real folder in a checkout that holds its own data: leave it
        if os.name == 'nt' and not stat.S_ISLNK(os.lstat(p).st_mode):
            os.rmdir(p)                  # removes the junction itself, never its target's contents
        else:
            os.unlink(p)
        print(f'removed link {d}')
    if '--copies' in sys.argv:
        for f, h in man['copies'].items():
            p = os.path.join(ROOT, f)
            if not os.path.exists(p):
                continue
            if os.path.islink(p) or hashlib.sha256(open(p, 'rb').read()).hexdigest() != h:
                print(f'REFUSED {f}: not the unchanged copy made by link_data.py'); refused += 1; continue
            os.remove(p); print(f'deleted copy {f}')
    if not refused and os.path.exists(MANIFEST):
        os.remove(MANIFEST)
    sys.exit(1 if refused else 0)


if __name__ == '__main__':
    main()
