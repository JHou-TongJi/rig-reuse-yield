"""Geometry core: camera models, LiDAR support kernel, visibility."""
import os
import json
import numpy as np

PAPER = os.environ.get("RIGREUSE_PAPER", "private")

CAM_ORDER = ["CAM_BACK_LEFT", "CAM_FRONT_LEFT", "CAM_FRONT_RIGHT", "CAM_BACK_RIGHT",
             "CAM_BACK", "CAM_FRONT_WIDE", "CAM_FRONT_NARROW"]

# Measured coverage of the delivered target frame (frame 40), seven cameras.
# R1 = target_l4_rig_reference_v1 (05_评价结果/quality_metrics.csv)
# R2 = current rig (05_评价结果/current_rig_quality_metrics.csv + fov_metrics.csv)
COV_R1 = dict(zip(CAM_ORDER, [0.9507, 0.9767, 0.9727, 0.8949, 0.9143, 0.9883, 0.8876]))
COV_R2 = dict(zip(CAM_ORDER, [0.9837596, 0.9895679, 0.9863464, 0.9555015,
                              0.9589043, 0.9939468, 0.8983642]))


def load_source_rig():
    """Seven cameras with native intrinsics and original LiDAR-to-camera extrinsics.

    T_Ci_R is the historical dictionary key for the original calibration E_i."""
    cfg = json.load(open(os.path.join(PAPER, "02_数据说明/camera_config.json")))
    cams = []
    for c in cfg:
        E = np.array(c["camera_external"], float).reshape(4, 4)
        fx, fy = c["camera_internal"]["fx"], c["camera_internal"]["fy"]
        cx, cy = c["camera_internal"]["cx"], c["camera_internal"]["cy"]
        cams.append(dict(T_Ci_R=E, fx=fx, fy=fy, cx=cx, cy=cy,
                         W=c["width"], H=c["height"]))
    return cams


def aligned_source_poses(cameras, lidar_from_target):
    """Map exported R-frame points through R-to-L and then the native camera extrinsic."""
    return [camera["T_Ci_R"] @ lidar_from_target for camera in cameras]


def load_rig_transforms():
    """Per-camera source(L)->target(R) extrinsics from the audit artefacts."""
    p = os.path.join(PAPER, "04_生成结果/optional_bev_or_projection/"
                     "calibration_visualization/camera_pose_matrices.json")
    d = json.load(open(p))
    return {k: (np.array(v["T_Ci_L_view"], float), np.array(v["T_Ci_R_view"], float))
            for k, v in d.items()}


def load_cloud():
    p = os.path.join(PAPER, "04_生成结果/optional_bev_or_projection/"
                     "optional_bev_or_projection/target_pointcloud_R_xyz.npy")
    return np.load(p)


def project(P_w, fx, fy, cx, cy, W, H, T_Ci_R=None, **_):
    """World(R) -> camera-frame depth and pixel coordinates."""
    E = T_Ci_R
    Xc = P_w @ E[:3, :3].T + E[:3, 3]
    z = Xc[:, 2]
    ok = z > 0.3
    u = np.full(len(P_w), np.nan)
    v = np.full(len(P_w), np.nan)
    u[ok] = fx * Xc[ok, 0] / z[ok] + cx
    v[ok] = fy * Xc[ok, 1] / z[ok] + cy
    inbox = ok & (u >= 0) & (u < W) & (v >= 0) & (v < H)
    return u, v, z, inbox


def z_buffer(u, v, z, inbox, W, H, cell=4, tol=0.5):
    """Sparse-cloud occlusion test: a point is visible if no nearer point
    falls in the same (cell x cell) image bin. Points at similar depth in the
    same bin are treated as co-visible (the cloud is far sparser than a pixel)."""
    idx = np.where(inbox)[0]
    if idx.size == 0:
        return np.zeros(len(inbox), bool)
    bu = np.minimum((u[idx] / cell).astype(int), W // cell)
    bv = np.minimum((v[idx] / cell).astype(int), H // cell)
    nb = (W // cell + 1) * (H // cell + 1)
    b = bv * (W // cell + 1) + bu
    zbuf = np.full(nb, np.inf)
    np.minimum.at(zbuf, b, z[idx])
    vis = np.zeros(len(inbox), bool)
    vis[idx] = z[idx] <= zbuf[b] * (1.0 + tol) + 0.1
    return vis
