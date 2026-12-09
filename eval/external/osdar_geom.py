"""OSDaR23 geometry helpers: read calibration.txt / OpenLABEL, project 3D cuboids into a camera."""
import json, os, re
import numpy as np


def quat_to_R(q):          # q = (x, y, z, w)
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def read_calib_txt(path, folder):
    txt = open(path, encoding='utf-8').read()
    blk = txt.split('data_folder: ' + folder + '\n')[1].split('#####')[0]
    def mat(name, n):
        s = blk.split(name)[1]
        nums = re.findall(r'-?\d+\.?\d*(?:e-?\d+)?', s)
        return np.array([float(v) for v in nums[:n]])
    T = mat('homogeneous transform:', 16).reshape(4, 4)
    K = mat('camera_matrix:', 9).reshape(3, 3)
    D = mat('dist_coeffs:', 5)
    return T, K, D


# reference frame: X forward, Y left, Z up (top of rails = 0). camera optical: x right, y down, z forward
OPT = np.array([[0, -1, 0], [0, 0, -1], [1, 0, 0]], float)


def project(T, K, P):
    """P: (n,3) points in the reference frame -> (n,2) pixels (no distortion), depth (n,)."""
    R, t = T[:3, :3], T[:3, 3]
    pc = (P - t) @ R                      # into the sensor frame (sensor axes like the reference)
    po = pc @ OPT.T
    uv = po[:, :2] / po[:, 2:3]
    uv = uv @ K[:2, :2].T + K[:2, 2]
    return uv, po[:, 2]


def cuboid_corners(val):
    c = np.array(val[:3]); R = quat_to_R(val[3:7]); s = np.array(val[7:10]) / 2
    off = np.array([[a, b, cc] for a in (-1, 1) for b in (-1, 1) for cc in (-1, 1)]) * s
    return c + off @ R.T


def read_json_calib(d, stream):
    """Intrinsics + pose from the OpenLABEL file (calibration.txt of v1.1.0 has a different cy and camera
    positions that do not reproduce the annotated boxes; the JSON ones do, checked in osdar_prep.py)."""
    sp = d['streams'][stream]['stream_properties']['intrinsics_pinhole']
    K = np.array(sp['camera_matrix']).reshape(3, 4)[:, :3]
    D = np.array(sp['distortion_coeffs'])
    cs = d['coordinate_systems'][stream]['pose_wrt_parent']
    T = np.eye(4); T[:3, :3] = quat_to_R(cs['quaternion']); T[:3, 3] = cs['translation']
    return T, K, D, (sp['width_px'], sp['height_px'])
