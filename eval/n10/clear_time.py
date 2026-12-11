"""N10 rule 5: seconds until an alarm held up by the crop evidence alone is off, once the crop shows nobody (score 0), from the highest possible evidence;
whole-frame sum 0 or at its blind floor, radar evidence full. Also: seconds until it goes on.   python eval/n10/clear_time.py '<json cfg>'"""
import json, os, sys
os.environ['N10_OVERRIDE'] = json.dumps({k: v for k, v in json.loads(sys.argv[1]).items() if k != 'switches'}); os.environ.update({'N10_' + s: '1' for s in json.loads(sys.argv[1])['switches'].split(',')})
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'solution_n10'))
import carry10 as C, params as P  # noqa: E402
from confidence import ObjectBelief  # noqa: E402


def run(hp, score0, score1, gone=None):
    b = ObjectBelief('x'); b.radar_lo = 1.0; z = P.F_PX * P.PERSON_H_M / hp; mk = lambda s: dict(one=s, score=s, hp=hp, denied=False, term=0.0)
    f = (lambda p: C.alarm(b, max(p, P.RADAR_FLOOR_P))) if C.ALARM else (lambda p: p); lim = 0.5 if C.ALARM else 0.3
    for _ in range(400): p = f(C.update(b, mk(score0), None, z))
    for n in range(400):
        p = f(C.update(b, None if gone == 'not looked at' else dict(mk(score1), denied=gone == 'credit lost'), None, z))
        if (p >= lim) == (score1 > score0): return f'{(n + 1) * .2:.1f} s'
    return 'never'


print('| person px | alarm off, crop shows nobody | off, credit goes to another echo | off, no crop any more | alarm on after an empty view |\n|---|---|---|---|---|')
for hp in (12, 15, 20, 30): print(f"| {hp} | {run(hp, 1., 0.)} | {run(hp, 1., 0., 'credit lost')} | {run(hp, 1., 0., 'not looked at')} | {run(hp, 0., 1.)} |")
