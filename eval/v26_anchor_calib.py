import sys, os, csv, json, numpy as np, cv2
sys.path.insert(0, os.path.expanduser('~/v23/repo/solution_v26'))
import params as P, railaxis as R
V = os.path.expanduser('~/v23/pk/ride'); fr = list(csv.DictReader(open(V + '/frames.csv')))
rails = []
for i in range(0, 450, 10):
    stem = f"{int(fr[i]['index']):04d}_{fr[i]['time_ms']}"
    rails.append(cv2.imread(f'{V}/seg/rail/{stem}.png', cv2.IMREAD_GRAYSCALE) >= 128)
x0, th, mad, n = R.calibrate_anchor(rails)
print('x0 %.3f m theta %.5f rad mad %.3f m rows %d' % (x0, th, mad, n))
json.dump(dict(x0_m=x0, theta_rad=th, resid_mad_m=mad, rows=n, source='ride frames 0-449 every 10th, label-free, railaxis.calibrate_anchor'), open(os.path.expanduser('~/v23/repo/solution_v26/anchor.json'), 'w'), indent=1)
