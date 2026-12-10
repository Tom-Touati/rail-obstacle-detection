"""Extra check (report only): v25's far windows (third set, ~/v25/far_set2.pkl) in the N2 format. python ride_set.py far_set2.pkl ride_set.pkl"""
import pickle, sys
import cv2, numpy as np
cv2.setNumThreads(1); W = pickle.load(open(sys.argv[1], 'rb')); S = []
NM = dict(pole='pole', drum='low', tripod_drawn='pole', block='low', person_near='person', person_far='person', tripod='pole', turnout_2='nothing')
for w in W:
    nm = w['name'].split('@')[0]; c = {'person': 'person', 'clear': 'nothing', 'object': NM.get(nm), }.get(w['kind'], NM.get(w['kind'])); P = []
    for k in range(5):
        M = np.array([[1, 0, 32], [0, 1, 40], [0, 0, 1.]]) @ w['M']['klt'][k]; P.append(cv2.warpAffine(w['frames'][k], M[:2], (160, 160), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101))
    S.append(dict(cls=c, obj=w['name'], split=w['split'] + '25', place=w['src'], src=w['src'], size=4655 * 1.7 / w['Z'], tag=w['kind'] if w['split'] == 'report' else nm, patches=np.stack(P), bin=w['bin'], hp=0, shrink=w.get('shrink', 1), box=None, frame=w['name']))
pickle.dump(S, open(sys.argv[2], 'wb')); import collections; print(len(S), collections.Counter((s['split'], s['cls'], s['src']) for s in S))
