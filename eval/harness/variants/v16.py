"""Reference: the submitted system (radar finds, camera confirms)."""
from variants.base import SolutionVariant


class Variant(SolutionVariant):
    name, folder = 'v16', 'solution_v16'
    stages = {'evidence': ['camera.FrameView.__init__', 'camera.FrameView.cues', 'camera.FrameView.candidates', 'camera.FrameView._components', 'camera.FrameView.horizon_from_width']}
