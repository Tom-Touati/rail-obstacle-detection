"""The set without pixels, for the scoring scripts: python meta.py n2_set.pkl n2_meta.pkl"""
import pickle, sys
import score  # noqa: F401 (numpy 2 pickles)
pickle.dump([{k: v for k, v in s.items() if k != 'patches'} for s in pickle.load(open(sys.argv[1], 'rb'))], open(sys.argv[2], 'wb'))
