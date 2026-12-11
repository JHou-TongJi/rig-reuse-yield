"""The lacing kernel: exact cross-camera redundancy from calibration geometry.

For camera i with azimuth a_i and horizontal field of view w_i, its azimuthal
footprint is the arc F_i = [a_i - w_i/2, a_i + w_i/2] on the circle Z_360.  The
fraction of that arc which at least one other camera also covers is

    sigma_i = |F_i  intersect  union_{j != i} F_j| / |F_i|

This is set algebra on 1D arcs.  It needs no scene, no point cloud, no depth,
no rendering and no learned model, and it is exact to machine precision.

For a uniform ring (a_i = 360 i / n, w_i = w) it reduces to sigma = rho/(1+rho)
with rho = n w / 360 - 1, and the union over both neighbours gives at most
2 rho / (1 + rho) of cross-camera support.
"""
from __future__ import annotations

import numpy as np

EIGHTY = 360.0


def arc_union_length(intervals) -> float:
    """Total length of a union of 1D intervals."""
    ivs = sorted([list(map(float, i)) for i in intervals])
    if not ivs:
        return 0.0
    merged = [ivs[0][:]]
    for lo, hi in ivs[1:]:
        if lo <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    return float(sum(h - l for l, h in merged))


def share(az, fov, i, exclude=()) -> float:
    """Cross-camera azimuthal share of camera i, in [0, 1].

    az, fov : sequences of azimuths and horizontal fields of view, in degrees.
    i       : index of the camera being served.
    exclude : indices to leave out of the serving set (e.g. the same-name
              camera, to compute the same-name premium of the rig geometry).
    """
    lo, hi = az[i] - fov[i] / 2.0, az[i] + fov[i] / 2.0
    parts = []
    for j in range(len(az)):
        if j == i or j in exclude:
            continue
        a0, a1 = az[j] - fov[j] / 2.0, az[j] + fov[j] / 2.0
        for k in (-1, 0, 1):
            l, h = max(lo, a0 + EIGHTY * k), min(hi, a1 + EIGHTY * k)
            if h > l:
                parts.append((l, h))
    return arc_union_length(parts) / fov[i]


def all_shares(az, fov, exclude_map=None) -> np.ndarray:
    """Cross-camera share for every camera."""
    out = np.empty(len(az))
    for i in range(len(az)):
        ex = () if exclude_map is None else exclude_map.get(i, ())
        out[i] = share(az, fov, i, ex)
    return out


def gaps(az) -> list[dict]:
    """Azimuthal gap between each pair of consecutive cameras around the ring."""
    order = np.argsort(np.asarray(az) % EIGHTY)
    az = np.asarray(az)
    out = []
    for k in range(len(order)):
        i, j = order[k], order[(k + 1) % len(order)]
        out.append(dict(i=int(i), j=int(j), gap=float((az[j] - az[i]) % EIGHTY)))
    return out


def uniform_share(n: int, rho: float) -> float:
    """Cross-camera share of a uniform ring with lacing factor rho."""
    return rho / (1.0 + rho)


def fov_for_union(union_share: float, n: int) -> float:
    """Field of view a uniform n-ring needs for a given union-of-neighbours share."""
    rho = union_share / (2.0 - union_share)
    return EIGHTY * (1.0 + rho) / n


def theta(fov_deg: float, width_px: int) -> float:
    """Field-average spacing in degrees per pixel for the uniform-ring design map."""
    return fov_deg / width_px


def serves(theta_src: float, theta_tgt: float) -> bool:
    """The adequacy test: a source camera may seed a target pixel only if it is
    at least as fine."""
    return theta_src <= theta_tgt + 1e-12


def served_by(theta_all, j) -> int:
    """How many cameras can serve camera j at its own angular resolution."""
    t = np.asarray(theta_all)
    return int((t <= t[j] + 1e-12).sum())
