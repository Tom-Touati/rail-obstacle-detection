"""Frozen baseline: v16 + objects seen only as a hole in the rail. Far crop off, as in its published results."""
from variants.base import SolutionVariant


class Variant(SolutionVariant):
    name, folder = 'v29', 'solution_v26'
    env = {'V26_BLOB': '1', 'V26_ALONE': '1', 'V26_RADAR': '0', 'V25_CROP': '0'}
    stages = {'evidence': ['camera.FrameView.__init__', 'camera.FrameView.cues', 'camera.FrameView.candidates', 'camera.FrameView._components', 'camera.FrameView.horizon_from_width'],
              'blobs': ['railblob.BlobLayer.frame', 'railblob.BlobLayer.match', 'railblob.BlobLayer.alone']}
