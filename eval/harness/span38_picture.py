import json, os, sys, cv2, numpy as np
T = json.load(open(sys.argv[1])); LAB = json.load(open(sys.argv[2])); panels = []
JOBS = [('ride', 0, 730), ('ride', 1, 915), ('ride', 2, 995), ('ride', 3, 1045), ('x_rg13_A', 1, 235), ('x_rg54_A', 0, 440)]
for pkn, i, o in JOBS:
    pk = json.load(open(os.path.join(os.environ['HARNESS_DATA'], 'packages', pkn + '.json'))); FTH = pk.get('geometry', {}).get('F_TIMES_H', 10572.0); UVP = pk.get('geometry', {}).get('U_VP', 670.0)
    L = [json.loads(l) for l in open(os.path.join(os.environ.get('SPAN_LOGS', '.'), 'span_d0_%s.jsonl' % pkn))]; e = min(L, key=lambda e: abs(e['odo'] - o)); f = pk['frames'][e['k']]; im = cv2.imread(f['img']); vh = e['vh']; odo = e['odo']
    y0 = int(vh - 8); x0 = int(UVP - 330); S = 1.5; crop = cv2.resize(im[y0:y0 + 335, max(0, x0):x0 + 660], None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC); W = crop.shape[1]
    row = lambda s: int((vh + FTH / max(s - odo, 1.0) - y0) * S)
    sw = LAB[pkn]['switches'][i]; r = T[pkn]['switches'][i]
    for s, t in ((sw['s0'], 'label start %d' % sw['s0']), (sw['s1'], 'label end %d' % sw['s1'])):
        if s - odo > 25: y = row(s); cv2.line(crop, (0, y), (W // 2 - 120, y), (255, 255, 255), 2); cv2.putText(crop, t, (6, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
    for sp in T[pkn]['final']:
        for s, t in ((sp['s0'], 'span start %d' % sp['s0']), (sp['s1'], 'span end %d' % sp['s1'])):
            if 25 < s - odo < 450: y = row(s); cv2.line(crop, (W // 2 + 120, y), (W, y), (0, 255, 0), 2); cv2.putText(crop, t, (W - 190, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2, cv2.LINE_AA)
    cv2.rectangle(crop, (0, 0), (W, 24), (0, 0, 0), -1)
    cv2.putText(crop, '%s (%s) from odo %.0f m: detected %s' % (sw['name'][:44], LAB[pkn]['role'], odo, r['detected']), (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA); panels.append(crop)
cv2.imwrite(sys.argv[3], np.vstack([np.hstack(panels[i:i + 2]) for i in range(0, len(panels), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 85])
