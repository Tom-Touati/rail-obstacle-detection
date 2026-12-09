"""Object library for the varied synthetic scenarios (eval/inject_synth2.py).

Each object = a BGRA image (any resolution; pasted with its bottom centre on the ground point and scaled so its height
is F * height_m / Z), its metric height, and the real radar track whose readings it borrows (eval/inject_synth2.py
transplants that track's range-dependent detection pattern, RCS and range noise to the new position).

Appearance sources:
  person_*  real cut-outs of the FAR person (frames 720/750, M2F person mask; as eval/inject_synth.py)   radar T1/T3
  barrier   real cut-out of the orange construction mesh beside the track in frame 740 (orange-hue mask)  radar T4
  tripod    drawn: mast + three legs, dark grey as the real surveying tripod in frames 720-776           radar T0
  block     drawn: concrete block, texture from a real ballast/sand patch of frame 740, shaded faces    radar T2
  drum      drawn: dark-blue plastic/metal drum, cylinder shading                                      radar T0
Radar sources (eval/radar_explore.py): T0 tripod rcs 21.6 dBsm, measured from 1176 m; T1 far person 2.9 dBsm,
stale below 361 m (shadowed); T2 turnout 2.9 dBsm from 806 m; T3 near person 3.9 dBsm from 816 m; T4 turnout -4.8 dBsm,
only below 109 m. Borrowing for drawn objects is an estimate (similar material / size), stated in DECISIONS #37.
"""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import inject_synth as IS
import label_crops as LC

PKG = IS.PKG


def barrier():
    img = cv2.imread(os.path.join(PKG, LC.frames[740][2]))
    x0, y0, x1, y1 = 815, 445, 900, 512
    sub = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(sub, cv2.COLOR_BGR2HSV)
    m = (((hsv[:, :, 0] <= 14) | (hsv[:, :, 0] >= 170)) & (hsv[:, :, 1] >= 120)).astype(np.uint8)   # orange frame
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    a = np.zeros(m.shape, np.uint8); cv2.drawContours(a, [max(cs, key=cv2.contourArea)], -1, 255, -1)
    ys, xs = np.nonzero(a)
    return np.dstack([sub, a])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def tripod(h=400):
    w = int(h * 0.62); im = np.zeros((h, w, 4), np.uint8)
    col = (48, 50, 52, 255); cx = w // 2; th = max(2, h // 90)
    head = int(h * 0.05); knee = int(h * 0.55)
    cv2.line(im, (cx, head), (cx, h - 1), col, th, cv2.LINE_AA)                        # mast
    cv2.rectangle(im, (cx - 3 * th, 0), (cx + 3 * th, head), col, -1)                   # instrument head
    for fx in (0.02, 0.98, 0.62):                                                        # three legs from the knee
        cv2.line(im, (cx, knee), (int(w * fx), h - 1), col, th, cv2.LINE_AA)
    return im


def _texture(h, w, seed):
    img = cv2.imread(os.path.join(PKG, LC.frames[740][2]))
    patch = img[560:600, 520:570]                # clean ballast left of the track, frame 740
    r = np.random.default_rng(seed)
    t = cv2.resize(patch, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    grey = t.mean(axis=2, keepdims=True)
    t = 0.75 * grey + 0.25 * t + r.normal(0, 4, (h, w, 1))
    return t


def block(h=200, seed=1):
    w = int(h * 1.6); top = int(h * 0.18); side = int(w * 0.22)
    t = _texture(h, w, seed)
    shade = np.ones((h, w, 1), np.float32)
    shade[:top] = 1.18; shade[:, w - side:] *= 0.72                                    # lit top, shaded side
    im = np.clip(t * shade * 0.9, 0, 255).astype(np.uint8)
    a = np.full((h, w), 255, np.uint8)
    pts = np.array([[0, 0], [w - side, 0], [w - 1, top], [w - 1, h - 1], [0, h - 1]], np.int32)
    a[:] = 0; cv2.fillPoly(a, [pts], 255)
    return np.dstack([im, a])


def drum(h=300):
    w = int(h * 0.66); im = np.zeros((h, w, 3), np.float32)
    x = np.linspace(-1, 1, w)
    shade = 0.45 + 0.55 * np.sqrt(np.clip(1 - x ** 2, 0, 1))
    base = np.array([120, 62, 28], np.float32)                                          # dark blue (BGR)
    im[:] = base * shade[None, :, None]
    for yy in (int(h * 0.33), int(h * 0.66)):                                           # rolling hoops
        im[yy - 2:yy + 2] *= 0.7
    im[:int(h * 0.04)] *= 1.3
    a = np.full((h, w), 255, np.uint8)
    return np.dstack([np.clip(im, 0, 255).astype(np.uint8), a])


def library():
    far = [IS.cutout(*c) for c in IS.FAR_CUTS]
    return {
        'person_a': dict(img=far[0], height_m=1.75, radar='T3', cls='person'),
        'person_b': dict(img=far[1], height_m=1.75, radar='T3', cls='person'),
        'barrier': dict(img=barrier(), height_m=1.0, radar='T4', cls='obstacle'),
        'tripod': dict(img=tripod(), height_m=1.6, radar='T0', cls='obstacle'),
        'block': dict(img=block(), height_m=0.6, radar='T2', cls='obstacle'),
        'drum': dict(img=drum(), height_m=0.9, radar='T0', cls='obstacle'),
    }


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PKG, 'eval', 'out', 'synth2_library.png')
    lib = library(); tiles = []
    for k, o in lib.items():
        im = o['img']; s = min(160 / im.shape[0], 210 / im.shape[1])
        im = cv2.resize(im, (max(1, int(im.shape[1] * s)), max(1, int(im.shape[0] * s))), interpolation=cv2.INTER_NEAREST)
        bg = np.full((200, 220, 3), 90, np.uint8)
        a = im[:, :, 3:4] / 255.0; x = (220 - im.shape[1]) // 2
        y = 170 - im.shape[0]
        bg[y:170, x:x + im.shape[1]] = (a * im[:, :, :3] + (1 - a) * bg[y:170, x:x + im.shape[1]]).astype(np.uint8)
        cv2.putText(bg, f"{k} {o['height_m']}m {o['radar']}", (6, 192), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        tiles.append(bg)
    cv2.imwrite(out, np.hstack(tiles)); print('wrote', out)


# ---- production-condition extension (DECISIONS #47), kept apart so library() and the scenes built on it are unchanged ----
def pole(h=500):
    """Thin upright post (signal post / stake): 2.0 m tall, 0.08 m wide, grey with a light and a shaded side."""
    w = max(3, int(h * 0.04)); im = np.zeros((h, w, 3), np.float32)
    x = np.linspace(-1, 1, w)
    im[:] = (np.array([150, 150, 148], np.float32)[None, :] * (0.6 + 0.4 * np.sqrt(np.clip(1 - x ** 2, 0, 1)))[:, None])[None, :, :]
    im[:int(h * 0.1)] *= np.array([0.4, 0.4, 1.4], np.float32)                         # red-white top band
    return np.dstack([np.clip(im, 0, 255).astype(np.uint8), np.full((h, w), 255, np.uint8)])


def beam(h=40):
    """Wooden beam (sleeper / plank) lying ACROSS the track: 3.0 m long, 0.15 m high (aspect 20:1), weathered brown."""
    w = h * 20; r = np.random.default_rng(5)
    base = np.array([60, 85, 110], np.float32)                                          # brown (BGR)
    grain = (r.normal(0, 1, (1, w)) * 0.6).cumsum(axis=1) * 0.02
    im = base[None, None, :] * (0.85 + 0.15 * np.sin(grain + np.linspace(0, 40, w)[None, :]))[:, :, None]
    im = np.repeat(im, h, axis=0); im[:int(h * 0.3)] *= 1.15; im[-int(h * 0.25):] *= 0.7
    im += r.normal(0, 5, im.shape)
    return np.dstack([np.clip(im, 0, 255).astype(np.uint8), np.full((h, w), 255, np.uint8)])


def branch(h=240):
    """Fallen branch lying on the track: 2.5 m wide, 0.6 m high, sparse dark-brown limbs with some leaves."""
    w = int(h * 2.5 / 0.6); im = np.zeros((h, w, 3), np.uint8); a = np.zeros((h, w), np.uint8)
    r = np.random.default_rng(11)
    y0 = int(h * 0.8)
    cv2.line(im, (0, y0), (w - 1, int(h * 0.7)), (35, 50, 70), max(3, h // 20), cv2.LINE_AA)
    cv2.line(a, (0, y0), (w - 1, int(h * 0.7)), 255, max(3, h // 20), cv2.LINE_AA)
    for _ in range(14):
        x = int(r.uniform(0.05, 0.95) * w); yb = int(y0 - (y0 - h * 0.7) * x / w)
        xe = int(np.clip(x + r.uniform(-0.2, 0.2) * w, 0, w - 1)); ye = int(r.uniform(0.02, 0.5) * h)
        th = max(2, h // 45)
        cv2.line(im, (x, yb), (xe, ye), (40, 58, 78), th, cv2.LINE_AA); cv2.line(a, (x, yb), (xe, ye), 255, th, cv2.LINE_AA)
        for _ in range(6):
            cx, cy = int(r.uniform(min(x, xe), max(x, xe) + 1)), int(r.uniform(min(yb, ye), max(yb, ye) + 1))
            cv2.circle(im, (cx, cy), max(2, h // 30), (40, 95, 70), -1); cv2.circle(a, (cx, cy), max(2, h // 30), 255, -1)
    return np.dstack([im, a])


def box(h=120):
    """Small cardboard box: 0.2 m high, 0.4 m wide, tan with a lit top."""
    w = h * 2; im = np.zeros((h, w, 3), np.float32); im[:] = (95, 140, 175)
    im[:int(h * 0.25)] *= 1.2; im[:, int(w * 0.8):] *= 0.75
    im += np.random.default_rng(3).normal(0, 4, im.shape)
    return np.dstack([np.clip(im, 0, 255).astype(np.uint8), np.full((h, w), 255, np.uint8)])


def library_ext():
    """library() plus the production-condition objects. Radar source per kind = the real track of the most comparable
    object: metal pole -> T0 (tripod: thin metal, strong), wood / branch / cardboard -> T4 (weak, radar only < 109 m),
    0.3 m rock -> T2 (ground-level return), child -> T3 (person)."""
    lib = library()
    lib.update({
        'pole': dict(img=pole(), height_m=2.0, radar='T0', cls='obstacle'),
        'beam': dict(img=beam(), height_m=0.15, radar='T4', cls='obstacle'),
        'branch': dict(img=branch(), height_m=0.6, radar='T4', cls='obstacle'),
        'box': dict(img=box(), height_m=0.2, radar='T4', cls='obstacle'),
    })
    return lib
