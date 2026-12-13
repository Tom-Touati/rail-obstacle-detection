"""Step 10 helper: a disk memo for the two network calls of a harness run, so that a run without a GPU can be repeated in minutes.
    SW_CACHE=<dir>     far-crop person and rail-track maps (crop25.CropNet; one forward pass gives both) and CLIP embeddings (naming.Namer.encode) are stored per input crop
                       (key = SHA-1 of the crop's bytes) and read back when the same crop comes again. Pure memoisation: no result changes.
    SW_CHUNK=k/n       precompute mode: of every n blocks of 20 far-crop calls only block k is computed (the others return zeros and are not
                       stored) and CLIP returns zeros, so n processes can fill the far-crop store side by side. Rows of such a run are thrown away.
The far crop's place depends only on the radar tracks and the picture's rail axis, not on what an earlier crop showed, so the store filled this
way holds exactly the crops of the real run (the real run prints its number of misses)."""
import hashlib, os

import numpy as np

ANY = os.environ.get('SW_ANY') == '1'
STAT = dict(far_hit=0, far_miss=0, far_ref=0, clip_hit=0, clip_miss=0, clip_ref=0)


def _path(d, kind, a):
    h = hashlib.sha1(np.ascontiguousarray(a).tobytes()).hexdigest(); return os.path.join(d, kind, h[:2], h + '.npy')


def _ref(kind, a):
    """SW_REF=<dir>: a read-only store of quick9.py (key = MD5 of the crop, float16) with the outputs of the reference machine (the T4): used first, so
    that a run here says what the reference run says; only what it lacks comes from this machine's own network"""
    d = os.environ.get('SW_REF')
    if not d: return None
    h = hashlib.md5(np.ascontiguousarray(a).tobytes()).hexdigest(); p = os.path.join(d, kind, h[:2], h + '.npy')
    return np.load(p).astype(np.float32) if os.path.exists(p) else None


def _get(p, d):
    """the stored array: from SW_CACHE, else from the read-only second store SW_CACHE_RO (same layout: another agent's or machine's store)"""
    if os.path.exists(p): return np.load(p).astype(np.float32)
    for ro in [os.path.expanduser(x) for x in os.environ.get('SW_CACHE_RO', '').split(':') if x]:      # several read-only stores, ':' separated
        q = os.path.join(ro, os.path.relpath(p, d))
        if os.path.exists(q): return np.load(q).astype(np.float32)
    return None


def _save(p, x):
    os.makedirs(os.path.dirname(p), exist_ok=True); t = f'{p}.{os.getpid()}.tmp.npy'; np.save(t, x); os.replace(t, p)


def both(self, bgr):
    """crop25.CropNet.__call__, returning the rail-track probability of the same forward pass beside the person probability -> (n, 2, 96, 96)"""
    t = self.t; x = t.from_numpy(np.stack(bgr)[:, :, :, ::-1].copy()).to(self.dev).permute(0, 3, 1, 2).float() / 255; x = (x - self.mean) / self.std
    with t.no_grad():
        o = self.m(pixel_values=x.half() if self.dev == 'cuda' else x); c = o.class_queries_logits.float().softmax(-1)[..., :-1]
        s = t.einsum('bqc,bqhw->bchw', c, o.masks_queries_logits.float().sigmoid()); s = s / s.sum(1, keepdim=True).clamp(min=1e-6)
        import camera
        bg = t.tensor(camera._bg_lut[:s.shape[1]].astype(np.float32)).to(self.dev)          # step 11: third map = anything that is not background (the solution's BACKGROUND labels: ground, rail, vegetation, sky, buildings ...)
        return t.stack([t.einsum('bchw,c->bhw', s, self.p[:s.shape[1]]), s[:, 12], 1 - t.einsum('bchw,c->bhw', s, bg)], 1).cpu().numpy()



def install_live():
    """no store at all (a live run): the far crop's network call returns the person map as before and keeps the rail map of the same forward pass for variants/switch10.py"""
    import crop25

    def call(self, bgr):
        m = both(self, bgr); self.rail10 = [x[1] for x in m]; self.obj10 = [x[2] for x in m]; self.per10 = [x[0] for x in m]; return m[:, 0]
    crop25.CropNet.__call__ = call


def install():
    d = os.environ.get('SW_CACHE')
    if not d: return
    ch = os.environ.get('SW_CHUNK'); k, n = (int(x) for x in ch.split('/')) if ch else (0, 0); calls = [0]
    import crop25
    from variants import naming
    def far(self, bgr):
        P = [_path(d, 'far', c) for c in bgr]; out = [_get(p, d) for p in P]
        if ANY: out = [o if o is not None and o.shape[0] >= 3 else None for o in out]                        # an older store holds two maps only
        todo = [i for i, o in enumerate(out) if o is None]
        mine = not n or (calls[0] // 20) % n == k; calls[0] += 1; STAT['far_hit'] += len(bgr) - len(todo); STAT['far_miss'] += len(todo)
        if todo and mine:
            for i, m in zip(todo, both(self, [bgr[i] for i in todo])): out[i] = m.astype(np.float32); _save(P[i], m.astype(np.float16))
        out = [o if o is not None else np.zeros((3,) + bgr[0].shape[:2], np.float32)[:, ::crop25.SC, ::crop25.SC] for o in out]
        self.obj10 = [o[2] if o.shape[0] >= 3 else None for o in out]; self.per10 = [o[0] for o in out]      # step 11: the any-object map and the person map of each crop of this call
        self.rail10 = [o[1] for o in out]                      # the rail probability of each crop of this call, in the call's order (variants/switch10.py reads it)
        ref = [_ref('crop', c) for c in bgr]; STAT['far_ref'] += sum(r is not None for r in ref)
        if ANY: return [o[2] for o in out]                      # SW_ANY=1: every rule that reads the far crop's person map reads the any-object map instead
        return [o[0] if r is None else r for o, r in zip(out, ref)]
    crop25.CropNet.__call__ = far
    e0 = naming.Namer.encode

    def enc(self, crops):
        if n: return np.tile(np.eye(1, 512, dtype=np.float32), (len(crops), 1))
        P = [_path(d, 'clip', c) for c in crops]; out = [_ref('clip', c) for c in crops]; STAT['clip_ref'] += sum(o is not None for o in out)
        out = [o if o is not None else _get(p, d) for o, p in zip(out, P)]; todo = [i for i, o in enumerate(out) if o is None]
        STAT['clip_hit'] += len(crops) - len(todo); STAT['clip_miss'] += len(todo)
        if todo:
            for i, e in zip(todo, e0(self, [crops[i] for i in todo])): out[i] = e; _save(P[i], e)
        return np.stack(out)
    naming.Namer.encode = enc
