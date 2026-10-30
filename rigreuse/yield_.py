"""Reuse yield from the delivered target-frame sweep.

This module needs two inputs that are not redistributed: the point cloud
`target_pointcloud_R.npy` (N x 3, metres, target frame) and the per-frame
camera extrinsics.  Set RIGREUSE_DATA to a directory holding both.

Definitions (manuscript Section 3.3):

  V(i)      returns visible from camera i: inside its frustum, and not behind
            a nearer return in i's own 320 x 180 visibility grid
  Y(j)      |{p in V(j) : some i has p in V(i) and theta_i <= theta_j}| / |V(j)|
  Y_own(j)  the same with the camera's own mount removed from the serving set
  sigma     Y - Y_own
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .config import CAM_ORDER, DATA, require_sweep
from .rig import load

NX, NY = 320, 180
TOL, FLOOR = 0.05, 0.40
DILATE = 2


def _extrinsics():
    """Per-camera 4x4 T_Ci_R, loaded from a local calibration export."""
    p = DATA / "extrinsics.npz"
    if not p.exists():
        raise SystemExit(
            f"extrinsics not found at {p}\n"
            "The raw calibration is not redistributed. See docs/REPRODUCING.md."
        )
    d = np.load(p)
    return {k: d[k] for k in d.files}


def _project(P, c, T, fx, fy, cx, cy, W, H):
    Xc = P @ T[:3, :3].T + T[:3, 3]
    z = Xc[:, 2]
    ok = z > 0.3
    u = np.full(len(P), np.nan)
    v = np.full(len(P), np.nan)
    u[ok] = fx * Xc[ok, 0] / z[ok] + cx
    v[ok] = fy * Xc[ok, 1] / z[ok] + cy
    return u, v, z, ok & (u >= 0) & (u < W) & (v >= 0) & (v < H)


def _grid(u, v, z, inbox, W, H):
    nx, ny = NX, NY
    g = np.full(nx * ny, np.inf)
    i = np.where(inbox)[0]
    if i.size:
        bu = np.minimum((u[i] / W * nx).astype(int), nx - 1)
        bv = np.minimum((v[i] / H * ny).astype(int), ny - 1)
        np.minimum.at(g, bv * nx + bu, z[i])
    G = g.reshape(ny, nx)
    out = G.copy()
    for dy in range(-DILATE, DILATE + 1):
        for dx in range(-DILATE, DILATE + 1):
            sh = np.full_like(G, np.inf)
            ys = slice(max(0, dy), ny + min(0, dy))
            yd = slice(max(0, -dy), ny + min(0, -dy))
            xs = slice(max(0, dx), nx + min(0, dx))
            xd = slice(max(0, -dx), nx + min(0, -dx))
            sh[yd, xd] = G[ys, xs]
            out = np.minimum(out, sh)
    return out.reshape(-1)


def visible(P, cam, T):
    u, v, z, inbox = _project(P, cam, T, cam["fx"], cam["fy"],
                              cam["cx"], cam["cy"], cam["W"], cam["H"])
    g = _grid(u, v, z, inbox, cam["W"], cam["H"])
    bu = np.clip(np.nan_to_num(u / cam["W"] * NX), 0, NX - 1).astype(int)
    bv = np.clip(np.nan_to_num(v / cam["H"] * NY), 0, NY - 1).astype(int)
    ref = g[bv * NX + bu]
    return inbox & np.isfinite(ref) & (z <= ref * (1 + TOL) + FLOOR)


def yield_table():
    P = np.load(require_sweep())
    rig = load()
    ext = _extrinsics()
    cam = {n: dict(fx=rig.fx[i], fy=rig.fy[i], W=int(rig.W[i]), H=int(rig.H[i]),
                   cx=float(rig.cx[i]), cy=float(rig.cy[i]))
           for i, n in enumerate(rig.names)}
    rows = []
    for j, n in enumerate(CAM_ORDER):
        Tj = ext[n]
        Vj = visible(P, cam[n], Tj)
        Pt = P[Vj]
        theta_j = rig.theta[j]
        served_full = np.zeros(len(Pt), bool)
        served_own = np.zeros(len(Pt), bool)
        reach = np.zeros(len(Pt), bool)
        for k, m in enumerate(CAM_ORDER):
            Tm = ext[m]
            ok_all = visible(P, cam[m], Tm)
            u, v, z, inbox = _project(Pt, cam[m], Tm, cam[m]["fx"], cam[m]["fy"],
                                      cam[m]["cx"], cam[m]["cy"],
                                      cam[m]["W"], cam[m]["H"])
            g = _grid(u, v, z, inbox, cam[m]["W"], cam[m]["H"])
            bu = np.clip(np.nan_to_num(u / cam[m]["W"] * NX), 0, NX - 1).astype(int)
            bv = np.clip(np.nan_to_num(v / cam[m]["H"] * NY), 0, NY - 1).astype(int)
            ref = g[bv * NX + bu]
            seen = inbox & np.isfinite(ref) & (z <= ref * (1 + TOL) + FLOOR)
            reach |= inbox
            if rig.theta[k] <= theta_j + 1e-12:
                served_full |= seen
                if k != j:
                    served_own |= seen
        n_vis = max(int(Vj.sum()), 1)
        rows.append(dict(
            camera=n, n_visited=n_vis,
            Y=float(served_full.sum() / n_vis),
            Y_own=float(served_own.sum() / n_vis),
            sigma=float((served_full.sum() - served_own.sum()) / n_vis),
            frame_loss=float((~reach).sum() / n_vis),
        ))
    return dict(cameras=rows,
                premium_mean=float(np.mean([r["sigma"] for r in rows])))
