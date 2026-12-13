"""Latency of a live run from its side file (live/perception_v30.py writes the milliseconds per stage of every picture):
    python live/latency30.py SIDE.jsonl [OUT.jpg]
Prints the median / p95 / max of every stage and of on_frame, and the LONGEST CHAIN of the dependency graph: what one picture would take if every stage started as
soon as its inputs were there (stages that do not need each other on separate workers). Computed per picture, then the median. Two wirings are given:
  strict   as the code reads its inputs: segmenter -> rail band and cues ('evidence') -> far crop and rail holes (both read the rail band) -> track layer -> names -> rest;
           the strip detector's network reads the picture and the PREVIOUS picture's rail axis, so it runs beside the segmenter
  as E     agent E's wiring in eval30.py (far crop, holes and evidence all directly after the segmenter), for comparison with its board
The run itself is one thread: its on_frame time is the SUM. Nothing here was measured in parallel."""
import collections, json, sys
import numpy as np

NAME = dict(segmenter='segmenter (whole frame, GPU)', evidence='rail band + cues (CPU)', farcrop='far crop (GPU)', blobs='rail holes (CPU)', a30_dino='strip detector DINOv3 (GPU)',
            track='track layer (CPU)', a30_txt='dino.txt names (GPU, some pictures)', rest='radar / INS / rows')


def stages(e):
    m = e['ms']; g = lambda k: float(m.get(k, 0.0)); s = {k: g(k) for k in ('segmenter', 'evidence', 'farcrop', 'blobs', 'a30_dino', 'a30_txt', 'rest')}
    s['track'] = max(g('all30') - g('a30_dino') - g('a30_txt'), 0.0); s['total'] = g('total'); return s


def chains(s):
    tail = s['track'] + s['a30_txt'] + s['rest']
    strict = max(s['segmenter'] + s['evidence'] + max(s['farcrop'], s['blobs']), s['a30_dino']) + tail
    as_e = max(s['segmenter'] + max(s['evidence'], s['farcrop'], s['blobs']), s['a30_dino']) + tail
    return strict, as_e


def main(side, out=None, skip=10):
    S = [stages(json.loads(l)) for l in open(side, encoding='utf-8')][skip:]; q = lambda v: (float(np.median(v)), float(np.percentile(v, 95)), float(np.max(v)))
    T = {k: q([s[k] for s in S]) for k in S[0]}; C = np.array([chains(s) for s in S]); cs, ce = q(C[:, 0]), q(C[:, 1]); n_txt = sum(s['a30_txt'] > 0 for s in S)
    txt = q([s['a30_txt'] for s in S if s['a30_txt'] > 0]) if n_txt else (0.0, 0.0, 0.0)
    L = [f"{len(S)} pictures (the first {skip} left out)", "| stage | median ms | p95 ms | max ms |", "|---|---|---|---|"]
    for k in ('segmenter', 'evidence', 'farcrop', 'blobs', 'a30_dino', 'track', 'rest'): L.append(f"| {NAME[k]} | {T[k][0]:.1f} | {T[k][1]:.1f} | {T[k][2]:.1f} |")
    L.append(f"| {NAME['a30_txt']}: in {n_txt} pictures | {txt[0]:.1f} | {txt[1]:.1f} | {txt[2]:.1f} |")
    L.append(f"| on_frame as run (one thread, the sum) | {T['total'][0]:.1f} | {T['total'][1]:.1f} | {T['total'][2]:.1f} |")
    L.append(f"| longest chain, strict wiring | {cs[0]:.1f} | {cs[1]:.1f} | {cs[2]:.1f} |"); L.append(f"| longest chain, agent E's wiring | {ce[0]:.1f} | {ce[1]:.1f} | {ce[2]:.1f} |")
    L.append(f"over the 200 ms frame interval: on_frame in {100 * np.mean([s['total'] > 200 for s in S]):.0f} % of pictures, the strict chain in {100 * np.mean(C[:, 0] > 200):.0f} %")
    print('\n'.join(L))
    if out:
        import cv2
        W, H = 1500, 560; im = np.full((H, W, 3), 255, np.uint8); P = {}
        def box(k, x, y, label, ms, hot=False):
            P[k] = (x, y); cv2.rectangle(im, (x, y), (x + 250, y + 64), (0, 0, 200) if hot else (70, 70, 70), 3 if hot else 2)
            cv2.putText(im, label, (x + 8, y + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA); cv2.putText(im, ms, (x + 8, y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 200), 1, cv2.LINE_AA)
        def arrow(a, b, hot=False): cv2.arrowedLine(im, (P[a][0] + 250, P[a][1] + 32), (P[b][0], P[b][1] + 32), (0, 0, 200) if hot else (130, 130, 130), 2 if hot else 1, cv2.LINE_AA, tipLength=0.03)
        m = lambda k: f"{T[k][0]:.0f} ms (p95 {T[k][1]:.0f})"; far_hot = T['farcrop'][0] >= T['blobs'][0]
        box('pic', 20, 150, 'picture', 'every 200 ms'); box('segmenter', 310, 150, NAME['segmenter'], m('segmenter'), True); box('a30_dino', 310, 400, NAME['a30_dino'], m('a30_dino'))
        box('evidence', 600, 150, NAME['evidence'], m('evidence'), True); box('farcrop', 890, 90, NAME['farcrop'], m('farcrop'), far_hot); box('blobs', 890, 210, NAME['blobs'], m('blobs'), not far_hot)
        box('track', 1180, 150, NAME['track'], m('track'), True); box('a30_txt', 1180, 300, 'dino.txt names (GPU)', f"{txt[0]:.0f} ms in {n_txt} of {len(S)} pictures", True); box('rest', 1180, 430, NAME['rest'], m('rest'), True)
        arrow('pic', 'segmenter', True); arrow('pic', 'a30_dino'); arrow('segmenter', 'evidence', True); arrow('evidence', 'farcrop', far_hot); arrow('evidence', 'blobs', not far_hot); arrow('farcrop', 'track', far_hot); arrow('blobs', 'track', not far_hot)
        cv2.arrowedLine(im, (P['a30_dino'][0] + 250, P['a30_dino'][1] + 32), (P['track'][0], P['track'][1] + 60), (130, 130, 130), 1, cv2.LINE_AA, tipLength=0.02)
        for a, b in (('track', 'a30_txt'), ('a30_txt', 'rest')): cv2.arrowedLine(im, (P[a][0] + 125, P[a][1] + 64), (P[b][0] + 125, P[b][1]), (0, 0, 200), 2, cv2.LINE_AA, tipLength=0.08)
        cv2.putText(im, f"on_frame as run (one thread, the sum): median {T['total'][0]:.0f} ms, p95 {T['total'][1]:.0f}, max {T['total'][2]:.0f}   |   longest chain (red), per picture: median {cs[0]:.0f} ms, p95 {cs[1]:.0f}   |   budget 200 ms", (20, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (0, 0, 0), 1, cv2.LINE_AA)
        cv2.putText(im, "the strip detector reads the picture and the previous picture's rail axis, so it can run beside the segmenter; far crop and holes read this picture's rail band", (20, 64), cv2.FONT_HERSHEY_SIMPLEX, 0.47, (90, 90, 90), 1, cv2.LINE_AA)
        cv2.putText(im, f"with agent E's wiring (far crop, holes, evidence all directly after the segmenter): median {ce[0]:.0f} ms. Nothing was run in parallel: the chain is computed from the one-thread stage times.", (20, 540), cv2.FONT_HERSHEY_SIMPLEX, 0.47, (90, 90, 90), 1, cv2.LINE_AA)
        cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 92])


if __name__ == '__main__': main(*sys.argv[1:3])
