"""Iteration 2: python run_iter2.py all_meta.pkl feats_all out.json out.md   (a) features of the place only, without the whole-crop vector; (b) the image features plus six numbers of the segmenter"""
import sys
import numpy as np
import run_table2 as R
import score as S
D = R.D; M = R.near65; A = S.PERSONS + [0, 1, 52, 57]; T = [i for i in S.THING if i not in A]; lg = lambda x: np.log(x + 1e-3); ring = D.load('m2f')[:, 1 + 65 * 3:1 + 65 * 4]
seg6 = np.c_[lg(R.v25[0]), lg(R.v25[1]), lg(M[:, S.PERSONS].sum(1)), lg(M[:, A].sum(1)), lg(M[:, T].sum(1)), lg(M[:, 12] + M[:, 29] + M[:, 30] + M[:, 13] + M[:, 15])] * 1.0
box = lambda c: np.concatenate([D.load(f'dino_{k}')[:, 384:] for k in c], 1); rep = lambda X, n: np.concatenate([X] * n, 1)            # repeating a column n times weakens its regularisation n-fold
R.lr(R.feat('dino', '3.0'), '3 dino 3.0'); R.lr(R.feat('dino', 'both'), '3 dino both'); R.lr(box(['3.0']), '5 dino 3.0, place only'); R.lr(box(['3.0', '1.8']), '5 dino both, place only')
R.lr(rep(seg6, 10), '5 six segmenter numbers'); R.lr(np.c_[R.feat('dino', '3.0'), rep(seg6, 10)], '5 dino 3.0 + six segmenter numbers'); R.lr(np.c_[R.feat('dino', 'both'), rep(seg6, 10)], '5 dino both + six segmenter numbers'); R.lr(np.c_[box(['3.0', '1.8']), rep(seg6, 10)], '5 dino both, place only + six segmenter numbers')
R.report(sys.argv[3], sys.argv[4])
