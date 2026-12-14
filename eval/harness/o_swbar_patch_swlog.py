"""adds A30_SWLOG logging (wording inputs of the sw2 rule) to an all30.py; logging only, no behaviour change"""
import sys
p = sys.argv[1]; s = open(p, encoding='utf-8').read()
a = "if c['sw2'] and T.tid is not None: d['fq'] = max("
i = s.index(a); ls = s.rfind('\n', 0, i) + 1; ind = s[ls:i]; le = s.index('\n', i)
s = s[:le + 1] + ind + "if os.environ.get('A30_SWLOG') and c['sw2'] and T.tid is not None: d['fql'] = [[round(float(FW[(i, j)][2]), 4), cand[i]['x']['src'], round(float(cand[i]['x'].get('score', 0.0)), 4)] for (i, jj), pp in PI.items() if jj == j and pp >= 0.05 and (i, j) in FW]\n" + s[le + 1:]
a = "T.fq.append(q_ >= c['FOOT_W'])"
i = s.index(a); ls = s.rfind('\n', 0, i) + 1; ind = s[ls:i]; le = s.index('\n', i)
s = s[:le + 1] + ind + "if os.environ.get('A30_SWLOG'):\n" + ind + "    with open(os.environ['A30_SWLOG'], 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(t='e', pk=self.pk.get('name'), k=k, id=T.id, z=round(float(z), 1), b=(d.get('fql', []) if b is not None else []), h=(round(float(self.foot_w(h.get('z_foot') or FF / max(h['_v'] - beta - view.v_h, 0.5), z)), 4) if (h is not None and h.get('steady')) else None), dn=(round(float(self.foot_w(dn['z'], z)), 4) if (dn is not None and dn['hit']) else None), q=round(float(q_), 4))) + '\\n')\n" + s[le + 1:]
a = "cls_ = 'object on switch' if T.onw else 'empty switch'"
i = s.index(a); ls = s.rfind('\n', 0, i) + 1; ind = s[ls:i]; le = s.index('\n', i)
s = s[:le + 1] + ind + "if os.environ.get('A30_SWLOG'):\n" + ind + "    with open(os.environ['A30_SWLOG'], 'a', encoding='utf-8') as fh: fh.write(json.dumps(dict(t='w', pk=self.pk.get('name'), k=k, id=T.id, w=cls_)) + '\\n')\n" + s[le + 1:]
open(p, 'w', encoding='utf-8').write(s); print('patched', p)
