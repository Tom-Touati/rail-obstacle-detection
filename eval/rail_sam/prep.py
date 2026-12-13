"""python prep.py : copy packages from $S2_DATA/raw to $S2_DATA/packages with img paths pointing at $S2_DATA/img/<folder>/<file>; span logs to log/"""
import glob, json, os, shutil
import common as C
for p in glob.glob(os.path.join(C.DATA, 'raw', '*.json')):
    pk = json.load(open(p, encoding='utf-8'))
    for f in pk['frames']:
        d = os.path.basename(os.path.dirname(f['img'])); f['img'] = os.path.join(C.DATA, 'img', d, os.path.basename(f['img']))
    json.dump(pk, open(os.path.join(C.DATA, 'packages', os.path.basename(p)), 'w', encoding='utf-8'))
for p in glob.glob(os.path.join(C.DATA, 'raw', 'span_d0_*.jsonl')): shutil.copy(p, os.path.join(C.DATA, 'log'))
print('ok')
