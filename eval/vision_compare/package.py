"""Step (b): pack the server inputs into one tar (images as-is, manifests, server scripts). gt.json stays local.

    python eval/vision_compare/package.py      ->  eval/vision_compare/dist/vision_compare_pkg.tar (+ .sha256)
Layout inside the tar (extract into ~/vision_compare/pkg):
    manifest/images.json, manifest/probes.json, img/<image id>.jpg, server/run_all.sh, server/run_models.py,
    server/requirements.txt
"""
import hashlib, io, json, os, tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DIST = os.path.join(HERE, 'dist')
TAR = os.path.join(DIST, 'vision_compare_pkg.tar')


def add_file(tf, src, arc):
    ti = tf.gettarinfo(src, arcname=arc)
    ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = 0, 0, 0, '', ''     # reproducible bytes
    ti.mode = 0o755 if arc.endswith('.sh') else 0o644
    with open(src, 'rb') as fh:
        tf.addfile(ti, fh)


def main():
    os.makedirs(DIST, exist_ok=True)
    images = json.load(open(os.path.join(HERE, 'manifest', 'images.json'), encoding='utf-8'))
    probes = json.load(open(os.path.join(HERE, 'manifest', 'probes.json'), encoding='utf-8'))
    ids = {r['id'] for r in images}
    assert all(p['image'] in ids for p in probes), 'probe on an image that is not packed'
    total = 0
    with tarfile.open(TAR, 'w', format=tarfile.PAX_FORMAT) as tf:
        for n in ('images.json', 'probes.json'):
            add_file(tf, os.path.join(HERE, 'manifest', n), 'manifest/' + n)
        for n in ('run_all.sh', 'run_models.py', 'requirements.txt'):
            add_file(tf, os.path.join(HERE, 'server', n), 'server/' + n)
        for r in sorted(images, key=lambda r: r['id']):
            src = os.path.join(ROOT, r['src'])
            total += os.path.getsize(src)
            add_file(tf, src, r['file'])
    h = hashlib.sha256()
    with open(TAR, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    open(TAR + '.sha256', 'w', encoding='utf-8').write(f'{h.hexdigest()}  vision_compare_pkg.tar\n')
    print(f'{len(images)} images ({total / 1e6:.0f} MB), {len(probes)} probes -> {TAR} '
          f'({os.path.getsize(TAR) / 1e6:.0f} MB), sha256 {h.hexdigest()}')


if __name__ == '__main__':
    main()
