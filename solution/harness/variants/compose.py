"""One class for the step-2 chain: which image model, and which steps are on. Each step file only sets its switches."""
import os

from variants.v29 import Variant as V29

HERE = os.path.dirname(os.path.abspath(__file__))


class Composite(V29):
    masks, track, forks, n9, naming = None, False, False, False, None      # naming = dict for variants/naming.Namer
    conf7 = None                                                                                          # step 7.5: dict(table=..., clear=, kappa=) for variants/conf7.py
    branch, option_a, veto, crossing = False, None, None, False                                          # option B (branch.py) / option A (option_a.py: its threshold)
    far_hold, vest9 = 0.0, None                                                                           # step 9: idea C (order9 hold) and idea A (variants/vest9.py: dict(level=))
    far_excl = False                                                                                      # step 9: one crop person counts for one radar track, by a wider 'same person' test than v25's
    mask_lag, far_prev = 0, False                                                                         # step 9 (latency graph): everything that reads the mask gets the PREVIOUS picture's mask; the far crop is placed with the previous picture's view
    person9 = None                                                                                        # step 9: dict(level=, seg=, clip=) for variants/person9.py (fused person evidence)

    def extra_files(self):
        f = [os.path.join(HERE, n + '.py') for n, on in (('track', self.track), ('forks', self.forks), ('n9', self.n9), ('naming', self.naming), ('branch', self.branch), ('option_a', self.option_a), ('veto', self.veto), ('conf7', self.conf7), ('person9', self.person9), ('vest9', self.vest9)) if on]
        n8 = self.naming and (self.naming.get('hl') or self.naming.get('base'))                               # step 8 modules and tables are part of the cache key only when used
        f += [os.path.join(HERE, n + '.py') for n in ('highlight', 'region')] if n8 else []
        f += [os.path.join(HERE, 'order9.py')] if self.far_excl in ('median', 'oracle') else []
        f += [os.path.join(HERE, 'order11.py')] if self.far_excl == 'metres' else []
        f += [os.path.join(os.path.dirname(HERE), self.naming['hl']['norm'])] if n8 and (self.naming.get('hl') or {}).get('norm') else []
        f += [os.path.join(os.path.dirname(HERE), self.naming['head'])] if self.naming and self.naming.get('head') else []
        return f + ([os.path.join(os.path.dirname(HERE), 'segmenters.py')] if self.masks else [])

    def version(self):
        import hashlib
        k = str([sorted((self.naming or {}).items()), self.option_a, self.branch, self.forks, self.veto, self.crossing] + ([sorted(self.conf7.items()), open(os.path.join(os.path.dirname(HERE), self.conf7['table']), encoding='utf-8').read()] if self.conf7 else []) + [os.environ.get('FORK_MODE', 'pieces') if self.forks else ''] + ([sorted(self.person9.items())] if self.person9 else []) + ([self.mask_lag, self.far_prev] if self.mask_lag or self.far_prev else []) + (['far_excl' if self.far_excl is True else f'far_excl {self.far_excl}'] if self.far_excl else []) + ([self.far_hold] if self.far_hold else []) + ([sorted(self.vest9.items())] if self.vest9 else []))
        return super().version() + '-' + hashlib.md5(k.encode()).hexdigest()[:8]          # every switch of the step is in the cache key

    def load(self, seg='none'):
        super().load(seg)
        if self.forks:
            from variants import forks
            forks.attach(self, defer=self.naming is not None)
        if self.naming is not None:
            from variants import naming
            naming.attach(self, **self.naming)
        if self.option_a is not None:
            from variants import option_a
            option_a.install(self, tau=self.option_a)
        if self.veto is not None:
            from variants import veto
            veto.install(self, mode=self.veto, crossing=self.crossing)
        if self.conf7 is not None:
            from variants import conf7
            kw = dict(self.conf7); conf7.install(self, os.path.join(os.path.dirname(HERE), kw.pop('table')), **kw)
        if self.person9 is not None:
            from variants import person9
            person9.install(self, **self.person9)
        if self.vest9 is not None:
            from variants import vest9
            vest9.install(self, **self.vest9)
        if self.mask_lag:                                                                  # outermost: every step below sees the older mask with the new picture
            f0 = self.frame

            def frame(f):
                prev = getattr(self, '_lag', None); self._lag = (f.get('labels'), f.get('rail'))
                return f0(dict(f, labels=prev[0], rail=prev[1]) if prev is not None and prev[0] is not None else f)
            self.frame = frame
        return self

    def start(self, pk):
        super().start(pk)
        if self.env.get('V25_CROP') == '1' and getattr(self.p, 'far', None) is None:      # step 9: v25's far crop with stored whole-frame masks (the crops are segmented live; one network per process)
            import crop25
            if not hasattr(crop25, '_net9'):
                C = crop25.CropNet; crop25._net9 = []; crop25.CropNet = lambda seg: (crop25._net9 or crop25._net9.append(C(seg)) or crop25._net9)[0]
            self.p.far = crop25.FarCrop(self.p.seg)
        if self.far_prev and getattr(self.p, 'far', None) is not None:
            far = self.p.far

            class PrevView:                                                                # the crop is cut where the PREVIOUS picture's rail axis and horizon put the track: it needs no mask of this picture
                last = None
                def __getattr__(s_, k): return getattr(far, k)
                def __call__(s_, image, view, *a):
                    v = s_.last if s_.last is not None else view; s_.last = view; return far(image, v, *a)
            self.p.far = PrevView()
        if self.far_excl in ('median', 'oracle') and getattr(self.p, 'far', None) is not None:      # idea B: bodies handed to echoes by order (variants/order9.py)
            from variants import order9
            order9.install(self, pk, self.far_excl, self.far_hold)
        elif self.far_excl == 'metres' and getattr(self.p, 'far', None) is not None:      # step 11: ownership in metres through the recording's own camera (variants/order11.py)
            from variants import order11
            order11.install(self, pk, self.far_hold)
        elif self.far_excl and getattr(self.p, 'far', None) is not None:
            far2 = self.p.far

            class OneTrack:                                                                # v25's A6 asks for half a body of vertical overlap; a switch echo 50 m in front of a person finds the same person lower in its
                def __getattr__(s_, k): return getattr(far2, k)                            # own gate and keeps it. Here: same column (within half a body) and any vertical overlap = the same person; the better foot fit keeps it
                def __call__(s_, *a):
                    out = far2(*a); kept = []
                    for tid, e in sorted(out.items(), key=lambda kv: kv[1]['misfit']):
                        if e['term'] <= 0: continue
                        if any(abs(e['u'] - k['u']) < 0.5 * max(e['hp'], k['hp']) and min(e['v'], k['v']) - max(e['v'] - e['hp'], k['v'] - k['hp']) > 0 for k in kept): e['term'] = 0.0
                        else: kept.append(e)
                    return out
            self.p.far = OneTrack()
        if os.environ.get('S9_FARLOG') and getattr(self.p, 'far', None) is not None:      # debugging: what the far crop said per radar track and picture
            far3 = self.p.far; import json as _j

            class Log:
                def __getattr__(s_, k): return getattr(far3, k)
                def __call__(s_, image, view, objs, odo, *a):
                    out = far3(image, view, objs, odo, *a)
                    with open(os.environ['S9_FARLOG'], 'a', encoding='utf-8') as fh: fh.write(_j.dumps(dict(odo=round(odo, 1), tr={o['tid']: [round(o['z_cam'], 1), round(view.row_of(o['z_cam']), 1)] + ([round(float(out[o['tid']][k]), 4) for k in ('score', 'term', 'u', 'v', 'hp', 'misfit')] if o['tid'] in out else []) for o in objs if o['confirmed']})) + '\n')
                    return out
            self.p.far = Log()
        self._lag = None
        if self.track:
            from variants import track
            track.install(self.p)
        if self.n9:
            from variants import n9
            n9.install(self)
        if self.branch:
            from variants import branch
            branch.install(self)
        if getattr(self, 'fork_cells', None) is not None: self.fork_cells.clear()
        if getattr(self, '_veto_h', None) is not None: self._veto_h.clear(); self._veto_m.clear(); self._veto_g.clear()
        if getattr(self, '_oa_st', None) is not None: self._oa_st.update(c={}, nid=0)      # every recording starts empty
        if self.naming is not None:
            self.namer.mem.clear(); self._mi = -1
            for d in (getattr(self.namer, 'cm', {}), getattr(self.namer, 'sm', {})): [q.clear() for q in d.values()]
