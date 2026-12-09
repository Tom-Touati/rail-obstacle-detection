"""Production-condition scenes (held-out; DECISIONS #47). Same machinery as eval/inject_synth2.py (paste at the
hindsight-INS foot point, radar transplanted from the real track of the most comparable object), new object kinds from
eval/synth_objects.py library_ext(). Pre-registered here (8 Dec 2026, before any run of the solution on them):

  scenH  thin / long:  H_pole   2.0 m x 0.08 m upright metal post on the track (T0 radar)            s 560, lat +0.2
                       H_beam   3.0 m wooden beam lying ACROSS the track, 0.15 m high (T4)          s 680, lat 0
                       H_branch fallen branch 2.5 m x 0.6 m on the track (T4)                       s 800, lat 0
  scenI  short / low:  I_box    0.2 m cardboard box (T4)                                            s 560, lat 0
                       I_rock   0.3 m block (block x0.5, T2)                                        s 680, lat +0.1
                       I_child  child, person cut-out x0.65 = 1.14 m (T3)                           s 800, lat -0.3
  scenJ  camera only (NO radar track for anything):
                       J_pole   upright post on the track                                           s 560, lat 0
                       J_mast   the same post 3.0 m BESIDE the track (non-hazard)                   s 620, lat +3.0
                       J_beam   beam across the track                                               s 700, lat 0
                       J_child  child 1.14 m on the track                                           s 820, lat +0.2

    python eval/inject_synth3.py [scenH scenI scenJ]   -> eval/synth/scenH.. (then segment + score as the suite does)
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import inject_synth2 as S2
import synth_objects as SO

SCENES = {
    'scenH': ([dict(name='H_pole', kind='pole', s=560.0, lat=0.2, scale=1.0),
               dict(name='H_beam', kind='beam', s=680.0, lat=0.0, scale=1.0),
               dict(name='H_branch', kind='branch', s=800.0, lat=0.0, scale=1.0)],
              [dict(tid=51, s=560.0, source='T0'), dict(tid=52, s=680.0, source='T4'), dict(tid=53, s=800.0, source='T4')]),
    'scenI': ([dict(name='I_box', kind='box', s=560.0, lat=0.0, scale=1.0),
               dict(name='I_rock', kind='block', s=680.0, lat=0.1, scale=0.5),
               dict(name='I_child', kind='person_a', s=800.0, lat=-0.3, scale=0.65)],
              [dict(tid=54, s=560.0, source='T4'), dict(tid=55, s=680.0, source='T2'), dict(tid=56, s=800.0, source='T3')]),
    'scenJ': ([dict(name='J_pole', kind='pole', s=560.0, lat=0.0, scale=1.0),
               dict(name='J_mast', kind='pole', s=620.0, lat=3.0, scale=1.0),
               dict(name='J_beam', kind='beam', s=700.0, lat=0.0, scale=1.0),
               dict(name='J_child', kind='person_b', s=820.0, lat=0.2, scale=0.65)],
              []),
}

if __name__ == '__main__':
    lib = SO.library_ext(); src = S2.source_tracks()
    only = sys.argv[1:]
    for name, (objs, trs) in SCENES.items():
        if only and name not in only:
            continue
        S2.make(name, objs, trs, lib, src)
