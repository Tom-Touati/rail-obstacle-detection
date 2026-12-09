"""Run every known-answer test (#170): python tests/run_all.py   -> exit 0 if all pass. Plain Python, no framework."""
import glob, importlib, os, sys, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main():
    t0 = time.time(); fails = 0; n = 0
    for f in sorted(glob.glob(os.path.join(HERE, 'test_*.py'))):
        m = importlib.import_module(os.path.basename(f)[:-3])
        for name in sorted(k for k in dir(m) if k.startswith('test_')):
            n += 1; t = time.time()
            try:
                getattr(m, name)(); status = 'PASS'
            except Exception as e:
                fails += 1; status = 'FAIL  ' + (str(e) if isinstance(e, AssertionError) else traceback.format_exc(limit=2).strip().splitlines()[-1])
            print(f'{os.path.basename(f)}::{name}  {time.time() - t:5.1f} s  {status}', flush=True)
    print(f'{n - fails} of {n} passed, {time.time() - t0:.1f} s wall clock')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
