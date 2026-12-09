"""Build tools/atlas/index.html: the project atlas (architecture, decisions, evaluation, error analysis).
Reads DECISIONS.md and reviews/eval_audit.md so the decision text is the real text; numbers below are copied from the
cited eval/out files (REPORT.md section 3, eval/out/prod_table.md, PRODUCTION_CONDITIONS.md section 5).
    python tools/atlas/build_atlas.py
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def decisions():
    out = []
    for line in open(os.path.join(ROOT, 'DECISIONS.md'), encoding='utf-8'):
        m = re.match(r'^\| (\d+) \| (.*) \|\s*$', line.rstrip('\n'))
        if not m:
            continue
        parts = m.group(2).split(' | ')
        out.append({'n': int(m.group(1)), 'd': parts[0].strip(), 'r': ' | '.join(parts[1:]).strip()})
    return sorted(out, key=lambda x: x['n'])


CATS = {
    'Radar & tracking': [1, 2, 3, 5, 6, 8],
    'Camera & geometry': [9, 11, 12, 13, 16, 19, 20, 21, 23, 25, 26],
    'Confidence': [14, 15, 18, 22, 24, 30],
    'Camera-only': [17, 31],
    'Labels & evaluation': [4, 7, 10, 27, 29],
    'Versions & submission': [28, 32, 33, 34, 36, 37, 40, 41, 42],
    'External data & maps': [35, 43, 44, 45],
    'Robustness & production': [38, 39, 47, 49, 50, 53],
    'Documentation & audit': [46, 48, 51, 52],
}


def audit_stats():
    t = open(os.path.join(ROOT, 'reviews', 'eval_audit.md'), encoding='utf-8').read()
    return {'passes': len(re.findall(r'^#+ .*Audit tick', t, re.M)) + len(re.findall(r'^## 2026-12-0', t, re.M)),
            'responses': t.count("Builder's response")}


def main():
    ds = decisions()
    cat_of = {n: c for c, ns in CATS.items() for n in ns}
    for d in ds:
        d['c'] = cat_of.get(d['n'], 'Other')
    data = {'decisions': ds, 'cats': list(CATS), 'audit': audit_stats()}
    blob = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    html = open(os.path.join(os.path.dirname(__file__), 'template.html'), encoding='utf-8').read()
    html = html.replace('/*DATA*/', blob)
    open(os.path.join(os.path.dirname(__file__), 'index.html'), 'w', encoding='utf-8').write(html)
    print('decisions', len(ds), 'audit', data['audit'])


if __name__ == '__main__':
    main()
