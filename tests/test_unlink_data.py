"""Known answers for tests/link_data.py and tests/unlink_data.py (audit passes 109 UA3, 110 VA1/VA2), on FAKE folders
in the system temp directory only (never the real data folder):
  manifest-only removal, refusal without a manifest, refusal in the data folder itself, refusal of a real folder and
  of a re-targeted link, non-zero exit while a link remains, and no writes through a runs/ link."""
import json, os, shutil, tempfile
import link_data as L
import unlink_data as U
from _util import check


def _fake(base):
    data, root = os.path.join(base, 'data'), os.path.join(base, 'checkout')
    for sub in ('frames', os.path.join('runs', 'pk'), os.path.join('eval', 'synth'), 'other', 'runs_whole'):
        os.makedirs(os.path.join(data, sub)); open(os.path.join(data, sub, 'keep.txt'), 'w').write(sub)
    open(os.path.join(data, 'ins.csv'), 'w').write('time_ms\n')
    os.makedirs(os.path.join(root, 'tests'))
    return data, root


def _intact(data):
    for sub in ('frames', os.path.join('runs', 'pk'), os.path.join('eval', 'synth'), 'other', 'runs_whole'):
        check(open(os.path.join(data, sub, 'keep.txt')).read() == sub, f'data {sub} was touched')


def _cleanup(base):
    for rel in U.find_links(base):                     # never rmtree through a link
        U.remove_link(os.path.join(base, rel))
    shutil.rmtree(base)


def test_unlink_removes_only_manifest_links():
    base = tempfile.mkdtemp(prefix='unlink_test_')
    try:
        data, root = _fake(base)
        man = L.link_all(root, data)
        made = sorted(e['path'] for e in man['links'])
        check(made == sorted(['frames', os.path.join('runs', 'pk'), os.path.join('eval', 'synth')]), f'linked {made}')
        check(all(os.path.samefile(e['target'], os.path.join(data, e['path'])) for e in man['links']), 'targets recorded')
        L.link_dir(os.path.join(data, 'other'), os.path.join(root, 'other'))          # a deliberate link, not ours
        status, removed, refused, remaining = U.unlink_all(root, main=data)
        check(sorted(removed) == made, f'removed {removed}')
        check(remaining == ['other'] and status == 1, f'foreign link must stay and give exit 1: {remaining}, {status}')
        check(U.is_link(os.path.join(root, 'other')), 'foreign link was removed')
        _intact(data)
    finally:
        _cleanup(base)


def test_unlink_refuses_without_manifest_and_in_the_data_folder():
    base = tempfile.mkdtemp(prefix='unlink_test_')
    try:
        data, root = _fake(base)
        L.link_dir(os.path.join(data, 'other'), os.path.join(root, 'other'))
        status, removed, _, _ = U.unlink_all(root, main=data)                            # no manifest
        check(status == 2 and not removed and U.is_link(os.path.join(root, 'other')), 'must refuse without a manifest')
        # the data folder itself, with its own deliberate link and even a manifest: must refuse
        L.link_dir(os.path.join(data, 'other'), os.path.join(data, 'own_link'))
        json.dump({'root': data, 'data': data, 'links': [{'path': 'own_link', 'target': os.path.join(data, 'other')}],
                   'copies': {}}, open(os.path.join(data, 'tests_manifest_dummy'), 'w'))
        os.makedirs(os.path.join(data, 'tests'))
        os.replace(os.path.join(data, 'tests_manifest_dummy'), os.path.join(data, L.MANIFEST_REL))
        for main in (data, None):                    # via TESTS_MAIN, and via the manifest's own 'data' entry
            status, removed, _, _ = U.unlink_all(data, main=main)
            check(status == 2 and not removed and U.is_link(os.path.join(data, 'own_link')), f'must refuse in the data folder (main={main})')
        _intact(data)
    finally:
        _cleanup(base)


def test_unlink_refuses_real_folder_and_retargeted_link():
    base = tempfile.mkdtemp(prefix='unlink_test_')
    try:
        data, root = _fake(base)
        L.link_all(root, data)
        U.remove_link(os.path.join(root, 'frames')); os.makedirs(os.path.join(root, 'frames'))   # now a real folder
        open(os.path.join(root, 'frames', 'real.txt'), 'w').write('real')
        U.remove_link(os.path.join(root, 'eval', 'synth'))
        L.link_dir(os.path.join(data, 'other'), os.path.join(root, 'eval', 'synth'))           # points elsewhere now
        status, removed, refused, remaining = U.unlink_all(root, main=data)
        check(status == 1, f'status {status}')
        check(removed == [os.path.join('runs', 'pk')], f'removed {removed}')
        check(len(refused) == 2 and any(r.startswith('frames') for r in refused), f'refused {refused}')
        check(open(os.path.join(root, 'frames', 'real.txt')).read() == 'real', 'real folder touched')
        check(remaining == [os.path.join('eval', 'synth')], f'remaining {remaining}')
        _intact(data)
    finally:
        _cleanup(base)


def test_link_data_never_writes_through_a_runs_link():
    base = tempfile.mkdtemp(prefix='unlink_test_')
    try:
        data, root = _fake(base)
        L.link_dir(os.path.join(data, 'runs_whole'), os.path.join(root, 'runs'))     # runs/ itself is a link
        man = L.link_all(root, data)
        check(not os.path.exists(os.path.join(data, 'runs_whole', 'tests')), 'runs/tests created inside the data folder')
        check(not os.path.exists(os.path.join(data, 'runs_whole', 'pk')), 'runs/pk link created inside the data folder')
        check(os.path.join('runs', 'pk') not in [e['path'] for e in man['links']], 'runs/pk must be skipped')
        _intact(data)
    finally:
        _cleanup(base)
