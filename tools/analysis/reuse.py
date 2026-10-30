"""
reuse.py -- the reuse-yield functional.

The corpus is a set of calibrated source cameras at one pose.  A candidate
target camera asks: if I stand here with this lens, what fraction of the
surface I can see is already evidenced by the corpus?

  Y_all   served by the whole corpus, including the camera that occupied the
          same mount -- the same-name case, which is what a re-posed rig
          actually has available.
  Y_other served only by the other mounts -- the cross-camera case, which is
          what survives when the platform change breaks same-name
          correspondence.

  sigma = Y_all - Y_other   the same-name premium: coverage that exists only
          because that mount was in the corpus at all.

Every quantity is computed from the delivered sweep and the calibration.  No
image is rendered and no learned model is involved.
"""
import os
import numpy as np
from geom import project


def _bins(P, c, T, nx, ny):
    u, v, z, inbox = project(P, c["fx"], c["fy"], c["cx"], c["cy"],
                             c["W"], c["H"], T_Ci_R=T)
    i = np.where(inbox)[0]
    g = np.full(nx * ny, np.inf)
    if i.size:
        bu = np.minimum((u[i] / c["W"] * nx).astype(int), nx - 1)
        bv = np.minimum((v[i] / c["H"] * ny).astype(int), ny - 1)
        np.minimum.at(g, bv * nx + bu, z[i])
    return u, v, z, inbox, g


def _dilate(g, nx, ny, r):
    if r <= 0:
        return g
    G = g.reshape(ny, nx)
    out = G.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            sh = np.full_like(G, np.inf)
            ys = slice(max(0, dy), ny + min(0, dy))
            yd = slice(max(0, -dy), ny + min(0, -dy))
            xs = slice(max(0, dx), nx + min(0, dx))
            xd = slice(max(0, -dx), nx + min(0, -dx))
            sh[yd, xd] = G[ys, xs]
            out = np.minimum(out, sh)
    return out.reshape(-1)


def surface_mask(P, c, T, nx=320, ny=180, tol=0.05, floor=0.40, dil=2):
    """Returns this camera sees: in frame and not behind a nearer one."""
    u, v, z, inbox, g = _bins(P, c, T, nx, ny)
    g = _dilate(g, nx, ny, dil)
    bu = np.clip(np.nan_to_num(u / c["W"] * nx), 0, nx - 1).astype(int)
    bv = np.clip(np.nan_to_num(v / c["H"] * ny), 0, ny - 1).astype(int)
    ref = g[bv * nx + bu]
    return inbox & np.isfinite(ref) & (z <= ref * (1 + tol) + floor)


def yield_of(P, ct, Tt, sources, adequacy=1.0, nx=320, ny=180,
             taus=(1, 2), tol=0.05, floor=0.40, dil=2):
    """Reuse yield of one target camera served by `sources`."""
    V = surface_mask(P, ct, Tt, nx, ny, tol, floor, dil)
    Pt = P[V]
    if len(Pt) == 0:
        return dict(n=0, **{f"Y{t}": 0.0 for t in taus},
                    frame_loss=0.0, depth_loss=0.0, n_sup=0.0)
    ang_t = 1.0 / ct["fx"]
    reach = np.zeros(len(Pt), bool)
    depth = np.zeros(len(Pt), bool)
    count = np.zeros(len(Pt), int)
    finest = np.full(len(Pt), np.inf)
    for cs, Ts in sources:
        _, v, z, inbox, g = _bins(P, cs, Ts, nx, ny)
        # the same dilution the target test uses, so the two are comparable
        g = _dilate(g, nx, ny, dil)
        u, v, z, inbox = project(Pt, cs["fx"], cs["fy"], cs["cx"], cs["cy"],
                                 cs["W"], cs["H"], T_Ci_R=Ts)
        reach |= inbox
        bu = np.clip(np.nan_to_num(u / cs["W"] * nx), 0, nx - 1).astype(int)
        bv = np.clip(np.nan_to_num(v / cs["H"] * ny), 0, ny - 1).astype(int)
        ref = g[bv * nx + bu]
        ok = inbox & np.isfinite(ref) & (z <= ref * (1 + tol) + floor)
        depth |= ok
        fine = ok & ((1.0 / cs["fx"]) <= adequacy * ang_t)
        count += fine.astype(int)
        a = np.where(ok, 1.0 / cs["fx"], np.inf)
        finest = np.minimum(finest, a)
    n = len(Pt)
    out = dict(n=n)
    for tau in taus:
        out[f"Y{tau}"] = float((count >= tau).mean())
    out["reach"] = float(reach.mean())
    out["frame_loss"] = float((~reach).mean())
    out["depth_loss"] = float((reach & ~depth).sum() / n)
    out["n_sup"] = float(count.mean())
    out["adequacy"] = float(np.median(finest[np.isfinite(finest)]) * ct["fx"]) \
        if np.isfinite(finest).any() else np.nan
    return out
