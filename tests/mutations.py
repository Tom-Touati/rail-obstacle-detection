"""Mutation check (#170 mark b): put each historical bug back, one at a time, and confirm that at least one test
fails. The patched copy is written next to the original as _mut_<name>.py (same folder, so its imports and ROOT
still work), selected through env TESTS_MUT_<KEY>, and deleted afterwards. Originals are never touched.
    python tests/mutations.py        -> exit 0 if every mutation is caught
"""
import os, subprocess, sys
from _util import ROOT, TARGETS

MUTATIONS = {
    'M1': ('moving_radar_check', 'moving-object copy only while the real track T3 exists (#56, D49 audit V1)',
           "        t_o, d = pattern[(k + PHASE) % len(pattern)]\n",
           "        if t not in T3:\n            continue\n        t_o, d = t, T3[t]\n"),
    'M2': ('radar_faults', 'clutter tracks close at a fixed 6.7 m/s (#57, D49 audit V2)',
           "dz = odo(rep['time_ms']) - odo(R[i0]['time_ms'])",
           "dz = 6.7 * (rep['time_ms'] - R[i0]['time_ms']) / 1000.0"),
    'M3': ('own_eval', 'first sustained range at the window start, also under --fixed-sustained (#64, D51 audit AI1)',
           "sus = vis[k][1] if not a.fixed_sustained else next(vis[k + j][1] for j in range(5) if vis[k + j][0] in hit_t); break",
           "sus = vis[k][1]; break"),
    'M4': ('posthoc', 'posthoc verdict shows only P3 when P1 or P2 holds (audit pass 95 GA2; code before b58abb3)',
           "            # list every check not met; when P1 or P2 holds, P3 is the binding one (audit GA2)\n"
           "            fails = [k for k in ('P1', 'P2', 'P3') if not r[k]['ok']]\n"
           "            note = '; P3 binding' if (r['P1']['ok'] or r['P2']['ok']) else ''\n"
           "            return 'FAIL (' + ', '.join(fails) + ' not met' + note + ')'\n",
           "            fails = [k for k in ('P1', 'P2', 'P3') if not r[k]['ok']]\n"
           "            if r['P1']['ok'] or r['P2']['ok']:\n"
           "                fails = ['P3']\n"
           "            return 'FAIL (' + ', '.join(fails) + ')'\n"),
}


def main():
    caught = 0
    for mid, (key, what, old, new) in MUTATIONS.items():
        src = os.path.join(ROOT, TARGETS[key])
        txt = open(src, encoding='utf-8', newline='').read().replace('\r\n', '\n')
        if txt.count(old) != 1:
            print(f'{mid}: patch does not apply ({txt.count(old)} matches) -> NOT CAUGHT'); continue
        dst = os.path.join(os.path.dirname(src), '_mut_' + os.path.basename(src))
        open(dst, 'w', encoding='utf-8', newline='\n').write(txt.replace(old, new))
        try:
            env = dict(os.environ, **{'TESTS_MUT_' + key.upper(): dst})
            r = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'run_all.py')], env=env, capture_output=True, text=True)
        finally:
            os.remove(dst)
        failed = [l for l in r.stdout.splitlines() if '  FAIL' in l]
        ok = r.returncode != 0 and failed
        caught += bool(ok)
        print(f'{mid} ({what}): {"CAUGHT" if ok else "NOT CAUGHT"}')
        for l in failed:
            print('    ' + l)
    print(f'{caught} of {len(MUTATIONS)} mutations caught')
    sys.exit(0 if caught == len(MUTATIONS) else 1)


if __name__ == '__main__':
    main()
