"""Production-condition results table (DECISIONS #47): per package (scene or stressed package) and solution, for each hazard
label (synthetic objects of scenes H/I/J, or the real people and tripod on ride packages):
  row m      first range with a matched row at any confidence (the object is reported at all)
  alarm m    first range with a matched row at confidence >= 0.3
  person m   first range matched as class person at >= 0.3 (person labels only)
  cov0 / cov3  share of the frames 0-400 m with a matched row at any confidence / at >= 0.3
and per package the seconds under false alarm at >= 0.3 and over all rows.
    python eval/prod_table.py [eval/out/suite] [package-prefix ...] > eval/out/prod_table.md
"""
import glob, json, os, sys

root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), 'out', 'suite')
prefixes = tuple(sys.argv[2:]) or ('scenH', 'scenI', 'scenJ', 'ride__lowres', 'ride__noise', 'ride__jpeg20', 'ride__overexp',
                                    'ride__underexp', 'ride__motion', 'ride__dirty', 'ride__shake', 'ride')
BANDS = ('0-100', '100-200', '200-400')
RIDE = ('person_near', 'person_far', 'tripod')


def cov(o, conf):
    c = o.get(conf, {}).get('any_class', {}).get('coverage_by_band', {})
    n = sum(c.get(b, {}).get('n_frames', 0) for b in BANDS); m = sum(c.get(b, {}).get('matched', 0) for b in BANDS)
    return f'{m / n:.2f}' if n else '-'


def first(o, conf, mode):
    v = (o.get(conf, {}).get(mode) or {}).get('first_detection_range_m')
    return '-' if v is None else f'{v:.0f}'


rows = []
for f in sorted(glob.glob(os.path.join(root, '*__*', 'summary.json'))):
    sol, pkg = os.path.basename(os.path.dirname(f)).split('__', 1)
    if not pkg.startswith(prefixes) or (pkg.startswith('ride') and pkg != 'ride' and not pkg.startswith(prefixes)):
        continue
    d = json.load(open(f, encoding='utf-8'))
    for k, o in d['objects'].items():
        synth = k[:2] in ('H_', 'I_', 'J_')
        if not o.get('hazard') or (pkg.startswith('ride') and k not in RIDE) or (not pkg.startswith('ride') and not synth):
            continue
        rows.append((pkg, sol, k, first(o, 'conf>=0', 'any_class'), first(o, 'conf>=0.3', 'any_class'),
                     first(o, 'conf>=0.3', 'as_person') if o['class'] == 'person' else '', cov(o, 'conf>=0'), cov(o, 'conf>=0.3'),
                     d['false_alarms'].get('conf>=0.3', {}).get('seconds_under_false_alarm'),
                     d['false_alarms'].get('conf>=0', {}).get('seconds_under_false_alarm')))
print('| package | sol | object | row m | alarm m | person m | cov0 0-400 | cov3 0-400 | FA s >=0.3 | FA s all |')
print('|---|---|---|---|---|---|---|---|---|---|')
for r in sorted(rows, key=lambda r: (r[0].split('__')[0], r[0], r[2], r[1])):
    print('| ' + ' | '.join(str(x) for x in r) + ' |')
