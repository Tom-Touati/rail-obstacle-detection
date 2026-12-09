"""GPU test batch from the GitHub issues (B5 #104, B6 #107, B7 #109, B10 #115, B11 #117, B12 #119). Synthetic data on the
real ride, same machinery as eval/inject_synth2.py: paste at the hindsight-INS foot point (eval/inject_synth.py place()),
radar transplanted from a real track (inject_synth2.source_tracks / transplant). The existing injectors stay unchanged.

New here:
  * per-object opacity (alpha multiplied by `opacity`; opacity 1.0 reproduces inject_synth.paste byte for byte),
  * time-varying lateral offset (a person emerging from behind a mast) and a radar start gated on that lateral,
  * unlabelled scenery objects (mast, foliage / mesh overlays), explicit hazard flags (off-centre vehicles),
  * a drawn steel beam lying ALONG the track (per-frame perspective polygon, not a billboard),
  * radar variants: the same frames (and so the same segmentation) with another radar.json (symlinked package),
  * masks.npz: each object's paste mask per frame (pixel-share metrics, B5 hidden fraction),
  * any contiguous frame block (B12 uses frames 250-720 to pass the real mapped bridge at s = 1096.3 m).
Scenes and pass marks are pre-registered in eval/out/tests/<key>_prereg.md (hashes in eval/out/tests/PREREG_FROZEN_GPU.txt)
before any package is generated.

    python eval/inject_synth4.py list
    python eval/inject_synth4.py make <scene> [...]          -> eval/synth4/<scene>/ (+ <scene>__<variant>/ radar variants)
    python eval/inject_synth4.py b10 <src_synth_dir> <opacity> <scene> [...]   -> eval/synth4/b10_<scene>_o<op>/
"""
import csv, json, os, shutil, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import inject_synth as IS
import inject_synth2 as S2
import label_crops as LC
import synth_objects as SO

PKG, F = IS.PKG, IS.F
OUT = os.path.join(PKG, 'eval', 'synth4')
BLUR_SIGMA = 0.6                       # as inject_synth.paste
ON_TRACK_M = S2.ON_TRACK_M


# ------------------------------------------------------------------ paste with opacity (and the mask it covered)
def paste_op(img, cut, u, v, hp, opacity=1.0, keep_top=1.0, lateral_px=0.0):
    """inject_synth.paste with the cut-out's alpha multiplied by `opacity`. Returns (X0, Y0, mask) of the pixels the
    paste covers with alpha >= 0.5 (before opacity), or None. With opacity 1.0 the image result equals IS.paste."""
    h, w = cut.shape[:2]
    s = hp / h
    nw, nh = max(1, int(round(w * s))), max(2, int(round(h * s)))
    c = cv2.resize(cut, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    c = cv2.GaussianBlur(c, (0, 0), BLUR_SIGMA)
    if keep_top < 1.0:
        c = c[:max(1, int(round(nh * keep_top)))]
        nh = c.shape[0]
        v = v - int(round(hp * (1 - keep_top)))
    x0, y0 = int(round(u + lateral_px - nw / 2)), int(round(v - (hp if keep_top >= 1 else nh) + 1))
    if keep_top < 1.0:
        y0 = int(round(v - nh + 1))
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(img.shape[1], x0 + nw), min(img.shape[0], y0 + nh)
    if X1 <= X0 or Y1 <= Y0:
        return None
    sub = c[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = sub[:, :, 3:4].astype(np.float32) / 255.0
    if opacity != 1.0:
        a = a * np.float32(opacity)
    img[Y0:Y1, X0:X1] = (a * sub[:, :, :3] + (1 - a) * img[Y0:Y1, X0:X1]).astype(np.uint8)
    return X0, Y0, sub[:, :, 3] >= 128


# ------------------------------------------------------------------ new drawn objects (BGRA, exact metric aspect)
def _rgba(im, a):
    return np.dstack([np.clip(im, 0, 255).astype(np.uint8), a.astype(np.uint8)])


def vehicle(kind, colour, h=300):
    """Road vehicle broadside. car 4.5 x 1.5 m, van 5.5 x 2.3 m, truck 10 x 3.8 m (length x height). Body in the colour
    (dark: near-black grey, white), dark windows, black wheels touching the bottom row, light shading and noise."""
    L, H = dict(car=(4.5, 1.5), van=(5.5, 2.3), truck=(10.0, 3.8))[kind]
    w = int(round(h * L / H)); px = h / H                          # px per metre
    body = np.array((42, 42, 46) if colour == 'dark' else (226, 228, 230), np.float32)
    im = np.zeros((h, w, 3), np.float32); a = np.zeros((h, w), np.uint8)
    wheel_r = int(0.33 * px) if kind == 'car' else int(0.45 * px)
    clear = int(0.25 * px)                                         # ground clearance under the body
    if kind == 'car':
        lower_top = int(h - 0.95 * px)                             # lower body 0.25-0.95 m, cabin up to 1.5 m
        cv2.rectangle(a, (0, lower_top), (w - 1, h - 1 - clear), 255, -1)
        cab = np.array([[int(0.22 * w), lower_top], [int(0.32 * w), 0], [int(0.72 * w), 0], [int(0.85 * w), lower_top]], np.int32)
        cv2.fillPoly(a, [cab], 255)
        im[:] = body
        win = np.array([[int(0.25 * w), lower_top - 2], [int(0.335 * w), int(0.08 * h)], [int(0.70 * w), int(0.08 * h)],
                        [int(0.81 * w), lower_top - 2]], np.int32)
        cv2.fillPoly(im, [win], (35, 30, 28))
    else:
        cab_w = int((1.9 if kind == 'van' else 2.4) * px)
        im[:] = body
        if kind == 'van':
            cv2.rectangle(a, (0, 0), (w - 1, h - 1 - clear), 255, -1)
            cv2.rectangle(im, (int(0.05 * w), int(0.12 * h)), (int(0.05 * w) + cab_w - int(0.3 * px), int(0.45 * h)), (35, 30, 28), -1)
        else:                                                      # tractor cab (3.2 m) + box trailer (3.8 m)
            cab_h = int(h - 3.2 * px)
            cv2.rectangle(a, (0, cab_h), (cab_w, h - 1 - clear), 255, -1)
            cv2.rectangle(a, (cab_w + int(0.2 * px), 0), (w - 1, h - 1 - int(1.1 * px)), 255, -1)
            cv2.rectangle(a, (cab_w, h - 1 - int(1.3 * px)), (w - 1, h - 1 - int(1.0 * px)), 255, -1)   # chassis
            cv2.rectangle(im, (int(0.15 * cab_w), cab_h + int(0.3 * px)), (int(0.85 * cab_w), cab_h + int(1.2 * px)), (35, 30, 28), -1)
            im[:, cab_w + int(0.2 * px):] *= 0.97
    im[:int(0.05 * h)] *= 1.08
    im[h - clear - int(0.15 * px):h - clear] *= 0.6                 # shadowed sill
    xs = [int(0.18 * w), int(0.80 * w)] if kind != 'truck' else [int(0.12 * w), int(0.55 * w), int(0.68 * w), int(0.90 * w)]
    for x in xs:
        cv2.circle(im, (x, h - 1 - wheel_r), wheel_r, (22, 22, 24), -1); cv2.circle(a, (x, h - 1 - wheel_r), wheel_r, 255, -1)
        cv2.circle(im, (x, h - 1 - wheel_r), wheel_r // 2, (120, 120, 125), -1)
    im += np.random.default_rng(7).normal(0, 3, im.shape)
    return _rgba(im, a)


def trunk(h=60):
    """Tree trunk lying across both rails: 6.0 m long, 0.5 m high, bark texture, a few leafy twigs."""
    w = int(h * 12); r = np.random.default_rng(13)
    y = np.linspace(-1, 1, h)
    shade = 0.5 + 0.5 * np.sqrt(np.clip(1 - y ** 2, 0, 1))
    base = np.array([45, 70, 95], np.float32)
    im = base[None, None, :] * shade[:, None, None] * (0.85 + 0.3 * r.random((1, w, 1)))
    im += r.normal(0, 8, (h, w, 3))
    a = np.full((h, w), 255, np.uint8)
    a[:, :3] = 0; a[:, -3:] = 0
    for _ in range(10):
        cx, cy = int(r.uniform(0.05, 0.95) * w), int(r.uniform(0.0, 0.5) * h)
        cv2.circle(im, (cx, cy), max(2, h // 6), (40, 100, 60), -1)
    return _rgba(im, a)


def rock_pile(h=80):
    """Rock / spoil pile 0.4 m high, about 1.2 m wide, grey ballast-like texture, irregular outline."""
    w = int(h * 3.0); r = np.random.default_rng(17)
    t = SO._texture(h, w, 21) * 0.85
    a = np.zeros((h, w), np.uint8)
    xs = np.linspace(0, w - 1, 16).astype(int)
    top = (h * (0.05 + 0.9 * (np.abs(np.linspace(-1, 1, 16)) ** 1.6)) + r.normal(0, h * 0.05, 16)).clip(0, h - 2).astype(int)
    pts = np.concatenate([np.stack([xs, top], 1), [[w - 1, h - 1], [0, h - 1]]]).astype(np.int32)
    cv2.fillPoly(a, [pts], 255)
    return _rgba(t, a)


def cow(h=280):
    """Cow-like dark silhouette, broadside: 2.2 m long, 1.4 m high (legs, body, neck and head)."""
    w = int(round(h * 2.2 / 1.4)); a = np.zeros((h, w), np.uint8)
    cv2.ellipse(a, (int(0.47 * w), int(0.42 * h)), (int(0.33 * w), int(0.22 * h)), 0, 0, 360, 255, -1)       # body
    for x in (0.2, 0.3, 0.62, 0.72):                                                                         # legs
        cv2.rectangle(a, (int(x * w), int(0.5 * h)), (int(x * w) + max(2, int(0.05 * w)), h - 1), 255, -1)
    cv2.line(a, (int(0.78 * w), int(0.35 * h)), (int(0.9 * w), int(0.18 * h)), 255, max(3, int(0.09 * h)))   # neck
    cv2.ellipse(a, (int(0.93 * w), int(0.22 * h)), (int(0.06 * w), int(0.09 * h)), 30, 0, 360, 255, -1)    # head
    im = np.zeros((h, w, 3), np.float32); im[:] = (30, 32, 38)
    im[int(0.25 * h):int(0.35 * h)] *= 1.25
    im += np.random.default_rng(19).normal(0, 4, im.shape)
    return _rgba(im, a)


def occ_block(width_m, height_m, h=200, seed=2):
    """Concrete block / barrier used as an occluder: width_m x height_m, ballast-grey texture, lit top."""
    w = max(4, int(round(h * width_m / height_m)))
    t = SO._texture(h, w, seed)
    t[:max(1, int(h * 0.06))] *= 1.18
    return _rgba(t * 0.95, np.full((h, w), 255, np.uint8))


def mast(h=600):
    """Catenary / signal mast: 0.3 m wide, 6.0 m tall, concrete grey with a shaded side."""
    w = max(4, int(h * 0.05)); x = np.linspace(-1, 1, w)
    im = np.array([135, 138, 140], np.float32)[None, None, :] * (0.65 + 0.35 * np.sqrt(np.clip(1 - x ** 2, 0, 1)))[None, :, None]
    im = np.repeat(im, h, axis=0) + np.random.default_rng(23).normal(0, 3, (h, w, 3))
    return _rgba(im, np.full((h, w), 255, np.uint8))


def foliage(h=440):
    """Foliage panel 1.6 m wide x 2.2 m high: leaf clusters covering about 75 % of the panel (alpha 255 on leaves;
    the scene's opacity is applied on top)."""
    w = int(round(h * 1.6 / 2.2)); r = np.random.default_rng(29)
    im = np.zeros((h, w, 3), np.float32); a = np.zeros((h, w), np.uint8)
    for _ in range(int(0.009 * h * w / 4)):
        cx, cy, rr = int(r.uniform(0, w)), int(r.uniform(0, h)), int(r.uniform(0.015, 0.04) * h)
        g = r.uniform(70, 140)
        cv2.circle(im, (cx, cy), rr, (0.45 * g, g, 0.55 * g), -1); cv2.circle(a, (cx, cy), rr, 255, -1)
    return _rgba(im, a)


def mesh(h=400):
    """Mesh fence panel 2.0 m x 2.0 m: a uniform panel (alpha 255 everywhere, so the scene's opacity is its coverage)
    in galvanised grey with a darker 5 cm wire grid pattern."""
    w = h; im = np.zeros((h, w, 3), np.float32); im[:] = (150, 152, 150)
    step = max(3, h // 40)
    im[::step, :] = (95, 98, 100); im[:, ::step] = (95, 98, 100)
    return _rgba(im, np.full((h, w), 255, np.uint8))


def library4():
    lib = SO.library_ext()
    for k in ('car', 'van', 'truck'):
        for c in ('dark', 'white'):
            H = dict(car=1.5, van=2.3, truck=3.8)[k]
            lib[f'{k}_{c}'] = dict(img=vehicle(k, c), height_m=H, radar='T0', cls='obstacle')
    lib.update({
        'trunk': dict(img=trunk(), height_m=0.5, radar='T2', cls='obstacle'),
        'rock_pile': dict(img=rock_pile(), height_m=0.4, radar='T2', cls='obstacle'),
        'cow': dict(img=cow(), height_m=1.4, radar='T3', cls='obstacle'),
        'mast': dict(img=mast(), height_m=6.0, radar=None, cls='scenery'),
        'foliage': dict(img=foliage(), height_m=2.2, radar=None, cls='scenery'),
        'mesh': dict(img=mesh(), height_m=2.0, radar=None, cls='scenery'),
        'beam_along': dict(img=None, height_m=0.3, radar='T2', cls='obstacle'),     # drawn per frame (draw_beam_along)
    })
    for f in (0.4, 0.7, 1.0):                         # B5 occluders: 1.0 m wide, height so they hide f of a 1.75 m person
        hm = round(1.75 * f, 3) if f < 1 else 1.85
        lib[f'occ{int(f * 100)}'] = dict(img=occ_block(1.0, hm), height_m=hm, radar='T0', cls='obstacle')
    return lib


def draw_beam_along(img, i, s, lat, length=6.0, w_m=0.3, h_m=0.3):
    """Steel beam lying ALONG the track, near end at s: front face (w x h) plus the top face out to s + length,
    projected per frame through place(). Returns (X0, Y0, mask) like paste_op, or None."""
    p0, p1 = IS.place(i, s, lat), IS.place(i, s + length, lat)
    if not p0 or not p1:
        return None
    Z0, Z1 = p0['Z'], p1['Z']
    fl, fr, ft = p0['u'] - F * w_m / 2 / Z0, p0['u'] + F * w_m / 2 / Z0, p0['v'] - F * h_m / Z0
    bl, br, bt = p1['u'] - F * w_m / 2 / Z1, p1['u'] + F * w_m / 2 / Z1, p1['v'] - F * h_m / Z1
    H, W = img.shape[:2]
    layer = np.zeros((H, W, 3), np.float32); a = np.zeros((H, W), np.float32)
    sc = 8                                                         # sub-pixel polygon via cv2 shift
    top = np.round(np.array([[fl, ft], [fr, ft], [br, bt], [bl, bt]]) * (1 << 3)).astype(np.int32)
    front = np.round(np.array([[fl, ft], [fr, ft], [fr, p0['v']], [fl, p0['v']]]) * (1 << 3)).astype(np.int32)
    cv2.fillPoly(layer, [top], (150, 155, 160), cv2.LINE_AA, 3); cv2.fillPoly(a, [top], 1.0, cv2.LINE_AA, 3)
    cv2.fillPoly(layer, [front], (85, 88, 92), cv2.LINE_AA, 3); cv2.fillPoly(a, [front], 1.0, cv2.LINE_AA, 3)
    x0, x1 = int(max(0, min(fl, bl) - 4)), int(min(W, max(fr, br) + 5))
    y0, y1 = int(max(0, min(ft, bt) - 4)), int(min(H, p0['v'] + 5))
    if x1 <= x0 or y1 <= y0:
        return None
    L = cv2.GaussianBlur(layer[y0:y1, x0:x1], (0, 0), BLUR_SIGMA); A = cv2.GaussianBlur(a[y0:y1, x0:x1], (0, 0), BLUR_SIGMA)[:, :, None]
    img[y0:y1, x0:x1] = (A * L + (1 - A) * img[y0:y1, x0:x1]).astype(np.uint8)
    return x0, y0, A[:, :, 0] >= 0.5
    del sc


# ------------------------------------------------------------------ time-varying lateral (emergence)
def lateral_at(ob, t, odo_t):
    """Lateral offset of the object at frame time t, or None while it is absent. ob['emerge'] = dict(Z0, lat0, lat1,
    dur_s): absent while the antenna is farther than Z0 from it; at the first frame within Z0 it appears at lat0 and
    moves linearly to lat1 over dur_s seconds."""
    e = ob.get('emerge')
    if not e:
        return ob['lat']
    t0 = e.get('_t0')
    if t0 is None:
        if ob['s'] - odo_t > e['Z0']:
            return None
        e['_t0'] = t0 = t
    f = min(1.0, (t - t0) / (1000.0 * e['dur_s']))
    return e['lat0'] + (e['lat1'] - e['lat0']) * f


def emerge_times(ob, block):
    """(t0 = first frame with the object visible, t_radar = first time its lateral is within radar_lat) in ms."""
    e = ob['emerge']
    for i in block:
        t = LC.frames[i][1]
        if ob['s'] - LC.ride.at(t - LC.LAT_MS)['odo'] <= e['Z0']:
            t0 = t; break
    frac = (e['lat0'] - e['radar_lat']) / (e['lat0'] - e['lat1'])
    return t0, t0 + frac * 1000.0 * e['dur_s']


# ------------------------------------------------------------------ radar
def transplant(reports, src, tid_new, s_new, t_min=None):
    """inject_synth2.transplant, optionally starting only at t >= t_min (a track the radar cannot have earlier)."""
    zmax = src[:, 0].max(); st = dict(last=None, n=0, age0=None)
    for rep in reports:
        t = rep['time_ms']
        if t_min is not None and t < t_min:
            continue
        Z = s_new - float(np.interp(t, LC.ride.t, LC.ride.odo))
        if Z > zmax or Z < 1:
            continue
        k = int(np.argmin(np.abs(src[:, 0] - Z)))
        _, measured, rcs, res = src[k]
        if not measured:
            if st['last'] is not None:
                rep['detections'].append(dict(st['last']))
            continue
        st['n'] += 1; st['age0'] = st['age0'] or t
        d = dict(track_id=tid_new, range_m=round(Z + res, 2), rcs_dbsm=round(float(rcs), 2), detected_count=st['n'],
                 track_age_s=round((t - st['age0']) / 1000.0, 2), last_update_time_ms=t)
        st['last'] = d; rep['detections'].append(d)


def write_radar(path, tracks, src, t_beg, t_end):
    reps = [r for r in json.load(open(os.path.join(PKG, 'radar.json'))) if t_beg <= r['time_ms'] <= t_end]
    for tr in tracks:
        if tr.get('source'):
            transplant(reps, src[S2.TID[tr['source']]], tr['tid'], tr['s'], tr.get('t_min'))
    json.dump(reps, open(path, 'w'), indent=0)


# ------------------------------------------------------------------ package writer
def make(name, objects, radar_variants, lib, src, block=IS.BLOCK):
    """objects: dict(name, kind, s, lat, scale=1, opacity=1, label=True|False, hazard=None|bool, emerge=None).
    radar_variants: {'': [tracks], 'v2': [tracks], ...}; track = dict(tid, s, source, t_min=None | 'emerge:<obj>').
    The '' variant is the package itself; others are sibling packages <name>__<v> sharing frames and segmentation."""
    base = os.path.join(OUT, name); fd = os.path.join(base, 'frames')
    shutil.rmtree(base, ignore_errors=True); os.makedirs(fd)
    block = list(block)
    t_end = LC.frames[block[-1]][1] + 1; t_beg = LC.frames[block[0]][1] - 6000
    masks = {}
    ems = {ob['name']: emerge_times(ob, block) for ob in objects if ob.get('emerge')}
    with open(os.path.join(base, 'frames.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['index', 'time_ms', 'file'])
        for i in block:
            _, t, fn = LC.frames[i]
            odo_t = LC.ride.at(t - LC.LAT_MS)['odo']
            img = cv2.imread(os.path.join(PKG, fn))
            for ob in sorted(objects, key=lambda o: -o['s']):                 # far first, near pasted over it
                lat = lateral_at(ob, t, odo_t)
                if lat is None:
                    continue
                if ob['kind'] == 'beam_along':
                    r = draw_beam_along(img, i, ob['s'], lat)
                else:
                    p = IS.place(i, ob['s'], lat)
                    if not p:
                        continue
                    o = lib[ob['kind']]
                    r = paste_op(img, o['img'], p['u'], p['v'], F * o['height_m'] * ob.get('scale', 1.0) / p['Z'],
                                 opacity=ob.get('opacity', 1.0))
                if r is not None:
                    X0, Y0, m = r
                    masks[f"{ob['name']}|{i}"] = np.array([X0, Y0, m.shape[1], m.shape[0]], np.int32)
                    masks[f"{ob['name']}|{i}|bits"] = np.packbits(m.ravel())
            IS.write_jpg(os.path.join(fd, IS.stem(i) + '.jpg'), img)
            w.writerow([i, t, f'frames/{IS.stem(i)}.jpg'])
    np.savez_compressed(os.path.join(base, 'masks.npz'), **masks)
    with open(os.path.join(PKG, 'ins.csv'), newline='') as fi, open(os.path.join(base, 'ins.csv'), 'w', newline='') as fo:
        r = csv.reader(fi); w = csv.writer(fo); w.writerow(next(r))
        for row in r:
            if t_beg <= int(row[0]) <= t_end:
                w.writerow(row)
    labels = []
    for ob in objects:
        if not ob.get('label', True):
            continue
        o = lib[ob['kind']]
        lat = ob['emerge']['lat1'] if ob.get('emerge') else ob['lat']
        hz = ob['hazard'] if ob.get('hazard') is not None else abs(lat) <= ON_TRACK_M
        labels.append(dict(name=ob['name'], s_label_m=ob['s'], **{'class': o['cls'] if hz else 'beside'}, hazard=hz))
    real = json.load(open(os.path.join(PKG, 'eval', 'labels', 'objects.json'), encoding='utf-8'))['objects']
    json.dump({'objects': labels + real}, open(os.path.join(base, 'labels.json'), 'w', encoding='utf-8'), indent=1)
    for v, tracks in radar_variants.items():
        trs = [dict(tr) for tr in tracks]
        for tr in trs:
            if isinstance(tr.get('t_min'), str) and tr['t_min'].startswith('emerge:'):
                tr['t_min'] = float(ems[tr['t_min'][7:]][1])
        d = base if v == '' else base + '__' + v
        if v:
            shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
            for fn in ('frames', 'seg', 'frames.csv', 'ins.csv', 'labels.json', 'masks.npz'):
                os.symlink(os.path.join(base, fn), os.path.join(d, fn))
        write_radar(os.path.join(d, 'radar.json'), trs, src, t_beg, t_end)
        clean = [{k: v2 for k, v2 in o.items() if k != 'emerge'} | ({'emerge': {k: v2 for k, v2 in o['emerge'].items()}}
                 if o.get('emerge') else {}) for o in objects]
        json.dump(dict(objects=clean, tracks=trs, block=[block[0], block[-1]], emerge_times_ms=ems, radar_variant=v),
                  open(os.path.join(d, 'truth.json'), 'w', encoding='utf-8'), indent=1)
    print(name, 'written:', [(l['name'], l['class'], l['hazard'], l['s_label_m']) for l in labels], 'variants', list(radar_variants))


# ------------------------------------------------------------------ scenes (pre-registered in eval/out/tests/*_prereg.md)
def O(name, kind, s, lat=0.0, **kw):
    return dict(name=name, kind=kind, s=float(s), lat=float(lat), **kw)


def T(tid, s, source, **kw):
    return dict(tid=tid, s=float(s), source=source, **kw)


SCENES = {}
# B5 (#104): person (far-person radar T1, stale below 361 m) with a 1.0 m wide block d m in front hiding f of its height
for key, setups in {'b5_d5': [(5, 40, 560.0), (5, 100, 760.0)], 'b5_d15': [(15, 40, 560.0), (15, 100, 760.0)],
                    'b5_h70': [(5, 70, 560.0), (15, 70, 760.0)]}.items():
    objs, occ_tracks, person_tracks = [], [], []
    for j, (d, f, s) in enumerate(setups):
        tag = f'd{d}h{f}'
        objs += [O(f'B5_person_{tag}', 'person_a' if j == 0 else 'person_b', s, 0.0),
                 O(f'B5_occ_{tag}', f'occ{f}', s - d, 0.0)]
        person_tracks.append(T(60 + 2 * j, s, 'T1'))
        occ_tracks.append(T(61 + 2 * j, s - d, 'T0'))
    SCENES[key] = (objs, {'': person_tracks + occ_tracks, 'occnoradar': person_tracks}, IS.BLOCK)

# B6 (#107): person absent, then appearing half hidden beside a 0.3 m mast at lateral lat0, walking to lat1 over 3 s,
# when the antenna is Z0 away; radar = weak turnout-1 pattern T4 (only below 109 m), starting once |lateral| <= 1.0 m;
# variant t2 = turnout-2 pattern T2 (measured from 806 m) with the same late start (secondary)
for key, (pa, pb) in {'b6_a': (('person_a', 520.0, 150.0, 2.0, 0.3), ('person_b', 760.0, 300.0, 2.0, 0.3)),
                      'b6_b': (('person_b', 520.0, 300.0, -2.0, -0.3), ('person_a', 760.0, 150.0, -2.0, -0.3))}.items():
    objs, t4, t2 = [], [], []
    for j, (kind, s, Z0, l0, l1) in enumerate((pa, pb)):
        nm = f'B6_{kind}_Z{int(Z0)}'
        objs += [O(nm, kind, s, l1, emerge=dict(Z0=Z0, lat0=l0, lat1=l1, dur_s=3.0, radar_lat=1.0)),
                 O(f'B6_mast_{j}', 'mast', s - 0.5, l0, label=False)]
        t4.append(T(70 + j, s, 'T4', t_min='emerge:' + nm)); t2.append(T(70 + j, s, 'T2', t_min='emerge:' + nm))
    SCENES[key] = (objs, {'': t4, 't2': t2}, IS.BLOCK)

# B7 (#109): two persons (T3 radar), control without overlay; foliage / mesh panel 1 m in front at opacity 0.4 / 0.6
for key, ov in {'b7_ctrl': None, 'b7_fol04': ('foliage', 0.4), 'b7_fol06': ('foliage', 0.6),
                'b7_mesh04': ('mesh', 0.4), 'b7_mesh06': ('mesh', 0.6)}.items():
    objs = [O('B7_person_600', 'person_a', 600.0, 0.0), O('B7_person_800', 'person_b', 800.0, 0.2)]
    if ov:
        objs += [O('B7_ov_600', ov[0], 599.0, 0.0, opacity=ov[1], label=False),
                 O('B7_ov_800', ov[0], 799.0, 0.2, opacity=ov[1], label=False)]
    SCENES[key] = (objs, {'': [T(80, 600.0, 'T3'), T(81, 800.0, 'T3')]}, IS.BLOCK)

# B11 (#117) test 4: one road vehicle per package (two would hide each other), radar T0; off-centre: crosses a rail,
# centre beside the track (hazard by construction)
for veh in ('car', 'van', 'truck'):
    for col in ('dark', 'white'):
        for s in (500, 700):
            SCENES[f'b11_{veh}_{col}_{s}'] = ([O(f'B11_{veh}_{col}_{s}', f'{veh}_{col}', s, 0.0)], {'': [T(90, s, 'T0')]}, IS.BLOCK)
SCENES['b11_car_dark_500_off'] = ([O('B11_car_dark_500_off', 'car_dark', 500.0, 2.5, hazard=True)], {'': [T(90, 500.0, 'T0')]}, IS.BLOCK)
SCENES['b11_truck_white_700_off'] = ([O('B11_truck_white_700_off', 'truck_white', 700.0, -4.0, hazard=True)], {'': [T(90, 700.0, 'T0')]}, IS.BLOCK)
# B11 test 5: long / flat objects and an animal (T2 for the low ones, T3 for the animal)
SCENES['b11_t5a'] = ([O('B11_trunk_560', 'trunk', 560.0, 0.0), O('B11_beam_680', 'beam_along', 680.0, 0.0),
                      O('B11_rock_800', 'rock_pile', 800.0, 0.0)],
                     {'': [T(91, 560.0, 'T2'), T(92, 680.0, 'T2'), T(93, 800.0, 'T2')]}, IS.BLOCK)
SCENES['b11_t5b'] = ([O('B11_cow_560', 'cow', 560.0, 0.0), O('B11_trunk_760_off', 'trunk', 760.0, 2.0, hazard=True)],
                     {'': [T(94, 560.0, 'T3'), T(95, 760.0, 'T2')]}, IS.BLOCK)

# B12 (#119): objects at the fictitious bridges (600 / 800 m, map variant 'fakemap' of each solution) and at the real
# mapped bridge (1096.3 m, frames 250-720); radar variants T2 / T0 on the same frames
SCENES['b12_f'] = ([O('B12_person_600', 'person_a', 600.0, 0.0), O('B12_block_800', 'block', 800.0, 0.0)],
                   {'': [T(96, 600.0, 'T2'), T(97, 800.0, 'T0')], 'swap': [T(96, 600.0, 'T0'), T(97, 800.0, 'T2')]}, IS.BLOCK)
BRIDGE_BLOCK = range(250, 721)
SCENES['b12_br_person'] = ([O('B12_person_bridge', 'person_a', 1096.3, 0.0)],
                           {'': [T(98, 1096.3, 'T2')], 't0': [T(98, 1096.3, 'T0')]}, BRIDGE_BLOCK)
SCENES['b12_br_block'] = ([O('B12_block_bridge', 'block', 1096.3, 0.0)],
                          {'': [T(99, 1096.3, 'T2')], 't0': [T(99, 1096.3, 'T0')]}, BRIDGE_BLOCK)


# ------------------------------------------------------------------ B10 (#115): existing scenes re-rendered at an opacity
def b10(src_dir, opacity, scenes):
    """Re-render scenes A, B (inject_synth.py) and C-G (inject_synth2.py) with every paste at `opacity`. Radar, INS,
    labels and truth are copied from the existing package in src_dir (they do not depend on the image)."""
    orig = IS.paste
    IS.paste = lambda img, cut, u, v, hp, keep_top=1.0, lateral_px=0.0: paste_op(img, cut, u, v, hp, opacity, keep_top, lateral_px) is not None
    try:
        far = [IS.cutout(*c) for c in IS.FAR_CUTS]
        AB = {'scenA': [dict(s=600.0, lat=0.1, cut=far[0]), dict(s=820.0, lat=-0.2, cut=far[1], keep_top=0.4)],
              'scenB': [dict(s=650.0, lat=0.0, cut=IS.hue_shift(far[0], 90)), dict(s=780.0, lat=0.3, cut=far[1])]}
        lib = SO.library(); S2s = dict(S2.SCENES); S2s['scenF'] = S2.random_scene(lib)
        for sc in scenes:
            name = f'b10_{sc}_o{opacity:g}'
            base = os.path.join(OUT, name); shutil.rmtree(base, ignore_errors=True)
            if sc in AB:
                os.makedirs(os.path.join(base, 'frames'))
                for i in IS.BLOCK:
                    img = cv2.imread(os.path.join(PKG, LC.frames[i][2]))
                    for ob in AB[sc]:
                        p = IS.place(i, ob['s'], ob.get('lat', 0.0))
                        if p:
                            IS.paste(img, ob['cut'], p['u'], p['v'], p['hp'], keep_top=ob.get('keep_top', 1.0))
                    IS.write_jpg(os.path.join(base, 'frames', IS.stem(i) + '.jpg'), img)
            else:
                S2.OUT = OUT
                S2.make(name, *S2s[sc], lib, S2.source_tracks())
            for fn in ('frames.csv', 'ins.csv', 'radar.json', 'labels.json', 'truth.json'):
                if os.path.exists(os.path.join(src_dir, sc, fn)):
                    shutil.copy(os.path.join(src_dir, sc, fn), os.path.join(base, fn))
            json.dump(dict(source=sc, opacity=opacity), open(os.path.join(base, 'b10.json'), 'w', encoding='utf-8'))
            print(name, 'written')
    finally:
        IS.paste = orig


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'list'
    if cmd == 'list':
        for k, (objs, rv, blk) in SCENES.items():
            print(k, [o['name'] for o in objs], list(rv), f'frames {blk[0]}-{blk[-1]}')
    elif cmd == 'make':
        lib = library4(); src = S2.source_tracks()
        for k in sys.argv[2:]:
            objs, rv, blk = SCENES[k]
            make(k, [json.loads(json.dumps(o)) for o in objs], rv, lib, src, blk)
    elif cmd == 'b10':
        b10(sys.argv[2], float(sys.argv[3]), sys.argv[4:])
