"""the set without pixels: python meta.py set.pkl out_meta.pkl"""
import pickle, sys
import common  # noqa: F401
pickle.dump([{k: v for k, v in s.items() if k not in ('frames',)} for s in pickle.load(open(sys.argv[1], 'rb'))], open(sys.argv[2], 'wb'))
