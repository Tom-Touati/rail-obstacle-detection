"""Freeze the baseline: commit, configuration, file hashes and all its rows -> baseline/.   python freeze.py v29 COMMIT   (after run.py --dense)"""
import gzip, sys

from common import *

if __name__ == '__main__':
    sys.path.insert(0, HERE); name, commit = sys.argv[1:3]; V = __import__(f'variants.{name}', fromlist=['Variant']).Variant(); v = load(f'{DATA}/results/{name}.json'); assert v['version'] == V.version()
    rows = {p: [[f['i'], f['t'], [[r['id'], r['class'], r['range_m'], r['confidence'], r['sources']] for r in x[0]]] for f, x in zip(package(p)['frames'], b)] for p, b in sorted(v['dense'].items())}
    data = json.dumps(rows, separators=(',', ':')).encode(); p = f'{HERE}/baseline/{name}_rows.json.gz'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(gzip.compress(data, 9, mtime=0))
    save(f'{HERE}/baseline/{name}.json', dict(variant=name, solution_commit=commit, folder=V.folder, switches=V.env, version=V.version(), harness_config=CFG, files={os.path.basename(f): sha([f]) for f in sorted(V.files())}, rows_file=os.path.basename(p), rows_sha256=hashlib.sha256(data).hexdigest(), packages={p: len(b) for p, b in rows.items()},
         search=[{k: s[k] for k in ('id', 'detect', 'identify')} for s in v['sequences']]), indent=1); print(name, len(rows), 'packages', sum(map(len, rows.values())), 'pictures')
