"""Known answers for tests/unlink_data.py (audit pass 109 UA3): it finds and removes every directory link, including a
link for the whole runs/ folder and a nested one, leaves the data behind them intact, refuses real folders, and
reports a link it could not remove."""
import json, os, shutil, subprocess, tempfile
import unlink_data as U
from _util import check


def _link(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.name == 'nt':
        subprocess.run(['cmd', '/c', 'mklink', '/J', dst, src], check=True, capture_output=True)
    else:
        os.symlink(src, dst, target_is_directory=True)


def test_unlink_removes_every_link_and_refuses_real_folders():
    base = tempfile.mkdtemp(prefix='unlink_test_')
    try:
        data, root = os.path.join(base, 'data'), os.path.join(base, 'checkout')
        for sub in ('runs', 'synth'):
            os.makedirs(os.path.join(data, sub)); open(os.path.join(data, sub, 'keep.txt'), 'w').write(sub)
        os.makedirs(os.path.join(root, 'frames')); open(os.path.join(root, 'frames', 'real.txt'), 'w').write('real')
        os.makedirs(os.path.join(root, 'tests'))
        _link(os.path.join(data, 'runs'), os.path.join(root, 'runs'))                   # whole runs/ (as B3 used)
        _link(os.path.join(data, 'synth'), os.path.join(root, 'eval', 'synth'))         # nested
        json.dump({'links': ['frames'], 'copies': {}}, open(os.path.join(root, 'tests', '.data_links.json'), 'w'))
        check(U.find_links(root) == sorted([os.path.join('eval', 'synth'), 'runs']), f'found {U.find_links(root)}')
        # a link that cannot be removed must be reported as remaining
        keep = U.remove_link
        U.remove_link = lambda p: None
        try:
            _, _, remaining = U.unlink_all(root)
        finally:
            U.remove_link = keep
        check(len(remaining) == 2, f'unremoved links must be reported, got {remaining}')
        removed, refused, remaining = U.unlink_all(root)
        check(sorted(removed) == sorted([os.path.join('eval', 'synth'), 'runs']), f'removed {removed}')
        check(remaining == [], f'links left: {remaining}')
        check(len(refused) == 1 and refused[0].startswith('frames'), f'refused {refused}')
        check(open(os.path.join(root, 'frames', 'real.txt')).read() == 'real', 'real folder touched')
        for sub in ('runs', 'synth'):
            check(open(os.path.join(data, sub, 'keep.txt')).read() == sub, f'data behind the {sub} link was touched')
        check(not os.path.exists(os.path.join(root, 'runs')), 'runs link still there')
    finally:
        for rel in U.find_links(base):                  # never rmtree through a link
            U.remove_link(os.path.join(base, rel))
        shutil.rmtree(base)
