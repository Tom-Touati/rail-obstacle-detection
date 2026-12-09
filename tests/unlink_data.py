"""Remove the data links in this checkout, safely (audit passes 108 TA2, 109 UA3). Run it BEFORE removing a worktree
or deleting the checkout.

    python tests/unlink_data.py            (add --copies to also delete the copied small files, if unchanged)

It scans the whole checkout (except .git) WITHOUT following links and finds every directory link: Windows junctions
(reparse points) and symlinks, wherever they are, e.g. a junction for the whole runs/ folder, for frames/, or for
tools/rails/seg_m2f/ (made by tests/link_data.py or by hand). Each link itself is removed (os.rmdir on a junction,
os.unlink on a symlink), never with a recursive delete, so the data behind it is untouched. Real folders are never
touched; a path recorded by link_data.py as a link that is now a real folder is refused and reported.
Copied files are deleted only with --copies and only if their hash equals the one recorded at copy time.
Afterwards the checkout is scanned again: exit code 1 if any link remains or anything was refused, else 0.
"""
import hashlib, json, os, stat, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPARSE = 0x400                                   # FILE_ATTRIBUTE_REPARSE_POINT (junctions, symlinks on Windows)


def is_link(p):
    """True for a symlink or a Windows junction/reparse point; None if the path does not exist."""
    try:
        st = os.lstat(p)
    except FileNotFoundError:
        return None
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & REPARSE)


def find_links(root):
    """Every link under root (relative paths), found without following any link; .git is skipped."""
    out, stack = [], [root]
    while stack:
        d = stack.pop()
        try:
            names = os.listdir(d)
        except OSError:
            continue
        for n in names:
            p = os.path.join(d, n)
            if d == root and n == '.git':
                continue
            if is_link(p):
                out.append(os.path.relpath(p, root))
            elif os.path.isdir(p):
                stack.append(p)
    return sorted(out)


def remove_link(p):
    st = os.lstat(p)
    if stat.S_ISLNK(st.st_mode) and (os.name != 'nt' or not os.path.isdir(p)):
        os.unlink(p)                              # POSIX symlink, or a file symlink on Windows
    else:
        os.rmdir(p)                               # junction / Windows directory symlink: removes the link only


def unlink_all(root, copies=False):
    """Returns (removed, refused, remaining)."""
    man_p = os.path.join(root, 'tests', '.data_links.json')
    man = json.load(open(man_p)) if os.path.exists(man_p) else {'links': [], 'copies': {}}
    removed, refused = [], []
    for rel in find_links(root):
        remove_link(os.path.join(root, rel)); removed.append(rel)
    for rel in man['links']:
        p = os.path.join(root, rel)
        if is_link(p) is False and os.path.isdir(p):
            refused.append(f'{rel}: recorded as a link but is a real folder; not touched')
    if copies:
        for f, h in man['copies'].items():
            p = os.path.join(root, f)
            if not os.path.exists(p):
                continue
            if is_link(p) or hashlib.sha256(open(p, 'rb').read()).hexdigest() != h:
                refused.append(f'{f}: not the unchanged copy made by link_data.py'); continue
            os.remove(p)
    remaining = find_links(root)
    if not refused and not remaining and os.path.exists(man_p):
        os.remove(man_p)
    return removed, refused, remaining


def main():
    removed, refused, remaining = unlink_all(ROOT, '--copies' in sys.argv)
    for r in removed:
        print('removed link', r)
    for r in refused:
        print('REFUSED', r)
    for r in remaining:
        print('LINK STILL PRESENT', r)
    sys.exit(1 if refused or remaining else 0)


if __name__ == '__main__':
    main()
