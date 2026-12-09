"""Remove the data links that tests/link_data.py made in this checkout, and nothing else (audit passes 108 TA2,
109 UA3, 110 VA1). Run it BEFORE removing a worktree or deleting the checkout.

    TESTS_MAIN=<data folder> python tests/unlink_data.py     (add --copies to also delete the unchanged copies)

Refuses to run (exit 2, nothing removed):
- when there is no manifest tests/.data_links.json (so it never acts in a folder link_data.py did not set up);
- when this checkout is the data folder (TESTS_MAIN, or the manifest's own 'data' entry), e.g. the main folder,
  whose own deliberate links (package frames junctions, model caches, ...) must never be touched.
Then, for each link recorded in the manifest only: removed if it is still a link to the recorded target (os.rmdir on
a junction, os.unlink on a symlink; never a recursive delete, so the data behind it is untouched); refused if it is
now a real folder or points elsewhere. Copies are deleted only with --copies and only if unchanged.
Afterwards the checkout is scanned (without following links) for any remaining link: they are reported, never
removed. Exit code 1 if anything was refused or any link remains, else 0.
"""
import hashlib, json, os, stat, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_data import MANIFEST_REL, is_link  # noqa: E402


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


def _same(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def unlink_all(root, main=None, copies=False):
    """Returns (status, removed, refused, remaining). status 2 = refused to run, 1 = refusals or links left, 0 = ok."""
    root = os.path.abspath(root)
    man_p = os.path.join(root, MANIFEST_REL)
    if not os.path.exists(man_p):
        return 2, [], [f'no manifest {MANIFEST_REL}: not set up by link_data.py, nothing removed'], []
    man = json.load(open(man_p))
    for m in (main, man.get('data')):
        if m and _same(m, root):
            return 2, [], [f'this checkout is the data folder ({m}): nothing removed'], []
    removed, refused = [], []
    for e in man['links']:
        rel, target = (e['path'], e['target']) if isinstance(e, dict) else (e, None)
        p = os.path.join(root, rel)
        k = is_link(p)
        if k is None:
            continue
        if not k:
            refused.append(f'{rel}: recorded as a link but is a real folder; not touched'); continue
        if target is None or not _same(p, target):
            refused.append(f'{rel}: link no longer points to the recorded target {target}; not touched'); continue
        remove_link(p); removed.append(rel)
    if copies:
        for f, h in man['copies'].items():
            p = os.path.join(root, f)
            if not os.path.exists(p):
                continue
            if is_link(p) or hashlib.sha256(open(p, 'rb').read()).hexdigest() != h:
                refused.append(f'{f}: not the unchanged copy made by link_data.py'); continue
            os.remove(p)
    remaining = find_links(root)
    if not refused and not remaining:
        os.remove(man_p)
    return (1 if refused or remaining else 0), removed, refused, remaining


def main():
    status, removed, refused, remaining = unlink_all(ROOT, os.environ.get('TESTS_MAIN'), '--copies' in sys.argv)
    for r in removed:
        print('removed link', r)
    for r in refused:
        print('REFUSED', r)
    for r in remaining:
        print('LINK STILL PRESENT (not made by link_data.py or not removable; remove by hand with rmdir, never recursively):', r)
    sys.exit(status)


if __name__ == '__main__':
    main()
