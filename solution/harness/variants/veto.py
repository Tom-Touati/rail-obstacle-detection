"""Step 5 switch attempts on v29_s5f. A hole row (b...) that is LOW is held below the alarm (class 'infrastructure', at most 29 %) when:
  mode 'clip'    CLIP's best prompt for it is one of the switch-furniture prompts (a railway switch motor, point machine, rail switch points,
                 a metal box beside railway tracks)                                             (idea c)
  mode 'clipn'   the same with its own crop only 1.3 track widths wide, veto when the best prompt is any background prompt
  mode 'clipm'   clipn with memory: once called background in 2 of its last 5 pictures, it stays held
  mode 'clipmf'  step 8.8: clipm, and a low hole with no radar echo of its own that CLIP still names as a thing is held too when it lies inside
                 a fork zone of the skeleton detector (needs forks=True)
  mode 'height'  it lies inside a fork zone of the skeleton detector                             (idea a, height only; N24 not ported)
Low = the hole's height in metres (railblob h_m: rows it covers above its foot, as if it stood upright) below LOW_M. A standing thing (person,
pole, drum, barrier) covers far more rows; a plate, a cover or a level crossing almost none. Persons are never touched."""
import numpy as np

LOW_M = 0.5
SWITCH = ('a railway switch motor', 'a point machine', 'rail switch points', 'a metal box beside railway tracks')
CROSS = ('a paved level crossing', 'a road crossing railway tracks')
WIDE, LONG_M = 0.8, 1.5                                   # crossing rule: the hole covers most of the band, is long along the line, and is low


def install(V, mode='clip', crossing=False):
    f0 = V.frame; H = V._veto_h = {}; M = V._veto_m = {}; G = V._veto_g = {}

    def frame(f):
        rows, ms = f0(f); p = V.p
        for b in getattr(p.blob, 'blobs', []):
            if 'tid' in b: H[f"b{b['tid']}"] = b['h_m']; G[f"b{b['tid']}"] = (b.get('full', 0.0), b['z_end'] - b['z_foot'])
        N = getattr(V, 'namer', None); k0 = len(N.names) - len(SWITCH) if N else None
        for r in rows:
            if r['id'][0] != 'b' or H.get(r['id'], 9) >= LOW_M: continue
            flat_wide = crossing and G.get(r['id'], (0, 0))[0] >= WIDE and G.get(r['id'], (0, 0))[1] >= LONG_M      # idea 2: paving or a level crossing
            if r['class'] == 'person' and not flat_wide: continue
            if mode == 'clip':
                st = N.mem.get(r['id']); q = st and st.get('p')
                if q is None or int(np.argmax(q)) < k0: continue
            elif mode in ('clipn', 'clipm', 'clipmf'):                          # its own crop, only as wide as our track (no fence or pile beside it), switch prompts included
                P = V.P; ax = p.blob.ax; z = r['range_m'] + p.ego.speed() * P.FRAME_LATENCY_MS / 1000.0; v = ax.v_h + P.F_FOOT / max(z, 1.0)
                u = float(np.interp(v, np.arange(ax.H), ax.u)) + P.F_PX * float(r.get('lateral_m') or 0.0) / max(z, 1.0); side = max(24.0, 1.3 * P.RAIL_BAND_W * P.F_PX / max(z, 1.0))
                e = N.encode([N.cut(f['image'], (u - side / 2, v - 0.8 * side, side))])[0]; q = np.exp(100 * N.T @ e)
                bg = N.names[int(np.argmax(q))].startswith('_'); M[r['id']] = (M.get(r['id'], []) + [bg])[-5:]
                if not (bg or (mode in ('clipm', 'clipmf') and sum(M[r['id']]) >= 2)):  # still named as a thing: keep the alarm (clipm: unless called background in 2 of its last 5 pictures)
                    if mode != 'clipmf' or 'radar' in r['sources'] or r['class'] == 'person': continue
                    from variants import forks                    # step 8.8 (clipmf): a low camera-only hole inside a fork zone of the skeleton detector is track furniture, whatever CLIP calls it
                    now = p.ego.odo_at(f['time_ms']); cells = [c * forks.CELL for c, n in getattr(V, 'fork_cells', {}).items() if n >= forks.NEED]
                    if not any(c - forks.NEAR <= now + r['range_m'] <= c + forks.CELL + forks.NEAR for c in cells): continue
                if flat_wide: r['class'] = 'infrastructure'; r['confidence'] = min(r['confidence'], 0.29); continue
            else:
                from variants import forks
                now = p.ego.odo_at(f['time_ms']); cells = [c * forks.CELL for c, n in V.fork_cells.items() if n >= forks.NEED]
                if not any(c - forks.NEAR <= now + r['range_m'] <= c + forks.CELL + forks.NEAR for c in cells): continue
            r['class'] = 'infrastructure'; r['confidence'] = min(r['confidence'], 0.29)
        return rows, ms
    V.frame = frame
