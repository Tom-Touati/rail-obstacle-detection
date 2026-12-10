"""Issue #142: pack the server inputs (code, small data, OSDaR23 and ride frames) into one tar. Local, Python 3.8+.

    python eval/vision_compare/seq142/package142.py <main checkout with the git-ignored data> <out tar>
RailGoerl24 frames are not packed: build_seq.py prep cuts them on the server from ~/ext/railgoerl24_raw.
"""
import hashlib, io, json, os, sys, tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CODE = ['eval/vision_compare/build_manifest.py', 'eval/vision_compare/score.py', 'eval/vision_compare/server/run_models.py',
        'eval/vision_compare/server/requirements.txt', 'eval/vision_compare/seq142/build_seq.py',
        'eval/vision_compare/seq142/score_seq.py', 'eval/vision_compare/seq142/run_142.sh', 'eval/external/osdar_geom.py',
        'tools/rails/segment_rails.py']
N_LAT_RIDE = 40


def add_bytes(tf, data, arc, mode=0o644):
    ti = tarfile.TarInfo(arc)
    ti.size, ti.mtime, ti.mode = len(data), 0, mode
    tf.addfile(ti, io.BytesIO(data))


def main():
    main_root, tar = sys.argv[1], sys.argv[2]
    frozen = json.load(open(os.path.join(REPO, 'eval/vision_compare/manifest/images.json'), encoding='utf-8'))
    gt = json.load(open(os.path.join(main_root, 'eval/vision_compare/manifest/gt.json'), encoding='utf-8'))
    truth = json.load(open(os.path.join(main_root, 'eval/external/railgoerl24/truth.json'), encoding='utf-8'))
    scen_index = {}
    for t in truth:
        p = t['stem'].split('_')[0]
        assert scen_index.setdefault(t['scenario'], p) == p
    data = {
        'data/frozen_images.json': json.dumps(frozen).encode('utf-8'),
        'data/pilot_probes.json': open(os.path.join(main_root, 'runs/q_vision_pilot/probes.json'), 'rb').read(),
        'data/osdar_gt.json': json.dumps({k: dict(v, scenario=next(r['scenario'] for r in frozen if r['id'] == k))
                                          for k, v in gt.items() if k.startswith('os_')}, sort_keys=True).encode('utf-8'),
        'data/e2e.json': open(os.path.join(main_root, 'eval/external/railgoerl24/e2e.json'), 'rb').read(),
        'data/scen_index.json': json.dumps(scen_index, sort_keys=True).encode('utf-8'),
    }
    imgs = [r for r in frozen if r['dataset'] == 'osdar23'] + [r for r in frozen if r['dataset'] == 'ride'][:N_LAT_RIDE]
    with tarfile.open(tar, 'w', format=tarfile.PAX_FORMAT) as tf:
        for c in CODE:
            b = open(os.path.join(REPO, c), 'rb').read().replace(b'\r\n', b'\n')
            add_bytes(tf, b, 'code/' + c, 0o755 if c.endswith('.sh') else 0o644)
        for k, v in data.items():
            add_bytes(tf, v, k)
        for r in imgs:
            add_bytes(tf, open(os.path.join(main_root, r['src']), 'rb').read(), r['file'])
    h = hashlib.sha256(open(tar, 'rb').read()).hexdigest()
    print(f'{len(imgs)} frames, {len(scen_index)} scenarios -> {tar} ({os.path.getsize(tar) / 1e6:.0f} MB) sha256 {h}')


if __name__ == '__main__':
    main()
