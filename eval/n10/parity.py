"""N10: switches off = v25 byte for byte; switches on = the replay gives the same confidence as the real solution.  python eval/n10/parity.py <base dir> <package names> """
import csv, json, os, pickle, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); H = os.path.expanduser('~'); ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); base = sys.argv[1]
import replay as Q  # noqa: E402
SW = json.loads(os.environ.get('CFG', '{"switches": "CARRY,EYE,OWNER"}'))
for n in sys.argv[2:]:
    pk = f'{H}/v23/pk/' + ('ride' if n == 'ride' else f'stress/{n}' if '__' in n else f'synth/{n}'); os.makedirs(H + '/n10/parity', exist_ok=True)
    for mode in ('off', 'on'):
        on = {'N10_' + s: '1' for s in SW['switches'].split(',')} if mode == 'on' else {}; env = dict({k: v for k, v in os.environ.items() if not k.startswith('N10_')}, OMP_NUM_THREADS='1', **on)
        if 'WIDTH' in SW['switches'] and on: env['N10_WIDTH_OFF_PX'] = '20'
        if on: env['N10_OVERRIDE'] = json.dumps({k: v for k, v in SW.items() if k != 'switches'})
        out = f'{H}/n10/parity/{n}_{mode}'; subprocess.run([sys.executable, ROOT + '/eval/n10/run_pkg.py', ROOT + '/solution_n10', pk, f'{H}/n10/cache/{n}.npz', out], env=env, check=True, capture_output=True)
        if mode == 'off': print(n, 'switches off, rows byte-identical to v25:', open(out + '.csv', 'rb').read() == open(f'{base}/{n}.csv', 'rb').read(), flush=True)
        else:
            R = pickle.load(open(f'{base}/{n}.pkl', 'rb')); X = Q.replay(R, SW); S = pickle.load(open(out + '.pkl', 'rb')); d = m = c = 0
            for x, s in zip(X, S):
                for o in s['objects']:
                    if o['confirmed']: p, k = x[int(o['id'][1:])]; m += 1; d = max(d, abs(p - o['p'])); c += k != o['cls']
            print(n, f'switches on, replay against solution: {m} object frames, largest confidence difference {d:.2e}, class differs {c}', flush=True)
