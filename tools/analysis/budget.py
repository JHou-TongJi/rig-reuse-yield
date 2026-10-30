"""
budget.py -- the reuse budget of a rig.

The corpus holds, per surface point p, the set of cameras that observed it and
how sharply each did.  A target platform that re-specifies the rig needs, for
each target camera j, an answer to one question:

    of the surface j can see, how much is already in the corpus at a sampling
    at least as fine as j's own?

Write mu(p) for the number of corpus cameras observing p, and a(p) for the
finest of their angular resolutions.  Then

    Y(j) = E_p[ 1{ mu(p) >= 1 } * 1{ a(p) <= alpha / f_j } ]

and its two failure components are separable:

    frame-loss(j)  = P( mu(p) = 0 )                       placement
    sample-loss(j) = P( mu(p) >= 1, a(p) > alpha / f_j )   optics

A design rule that follows from the second term alone:
if the corpus's sharpest camera has focal length f_max, then no target camera
with f_j > f_max / alpha can be fully served by it.  A narrow target lens is
structurally orphaned by a corpus of wide ones, no matter where it is mounted.
"""
import os
import numpy as np
from geom import project


def corpus_map(P, cams, poses, nx=480, ny=270, dil=2, tol=0.05, floor=0.40):
    """For every return: how many cameras see it, and the sharpest of them."""
    mu = np.zeros(len(P), int)
    finest = np.full(len(P), np.inf)
    for c, T in zip(cams, poses):
        u, v, z, inbox, g = _bins(P, c, T, nx, ny, dil)
        bu = np.clip(np.nan_to_num(u / c["W"] * nx), 0, nx - 1).astype(int)
        bv = np.clip(np.nan_to_num(v / c["H"] * ny), 0, ny - 1).astype(int)
        ref = g[bv * nx + bu]
        vis = inbox & np.isfinite(ref) & (z <= ref * (1 + tol) + floor)
        mu += vis.astype(int)
        finest = np.where(vis, np.minimum(finest, 1.0 / c["fx"]), finest)
    return mu, finest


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


def _bins(P, c, T, nx, ny, dil):
    u, v, z, inbox = project(P, c["fx"], c["fy"], c["cx"], c["cy"],
                             c["W"], c["H"], T_Ci_R=T)
    i = np.where(inbox)[0]
    g = np.full(nx * ny, np.inf)
    if i.size:
        bu = np.minimum((u[i] / c["W"] * nx).astype(int), nx - 1)
        bv = np.minimum((v[i] / c["H"] * ny).astype(int), ny - 1)
        np.minimum.at(g, bv * nx + bu, z[i])
    return u, v, z, inbox, _dilate(g, nx, ny, dil)


def serve(P, cams, poses, ct, Tt, mu, finest, alpha=1.0, nx=480, ny=270,
          dil=2, tol=0.05, floor=0.40, exclude=-1):
    """Score one target camera against a precomputed corpus map."""
    u, v, z, inbox, g = _bins(P, ct, Tt, nx, ny, dil)
    V = inbox & np.isfinite(g[np.clip(np.nan_to_num(v / ct["H"] * ny), 0, ny - 1).astype(int) * nx +
                               np.clip(np.nan_to_num(u / ct["W"] * nx), 0, nx - 1).astype(int)])
    V = inbox & (z <= g[np.clip(np.nan_to_num(v / ct["H"] * ny), 0, ny - 1).astype(int) * nx +
                        np.clip(np.nan_to_num(u / ct["W"] * nx), 0, nx - 1).astype(int)] * 1.05 + 0.4)
    sel = V
    n = max(int(sel.sum()), 1)
    m = mu[sel].copy()
    f = finest[sel].copy()
    thr = alpha / ct["fx"]
    served = (m >= 1) & (f <= thr)
    return dict(
        n=n,
        Y=float(served.mean()),
        frame_loss=float((m < 1).mean()),
        sample_loss=float(((m >= 1) & (f > thr)).mean()),
        mean_mu=float(m.mean()),
    )
