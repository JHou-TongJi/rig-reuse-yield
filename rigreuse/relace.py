"""Bounded re-lacing (manuscript Section 6.4): re-place cameras within +/-bound
degrees of their mount to maximise the minimum cross-camera share, keeping the
ring hole-free.  Calibration-only; runs on data/rig_source.csv."""
from __future__ import annotations

import numpy as np

from . import lacing as L
from .rig import load


def ring_closed(az, fov, step=0.25):
    sub = np.arange(0, 360, step)
    c = np.zeros_like(sub, bool)
    for a, f in zip(az, fov):
        c |= np.abs((sub - a + 180) % 360 - 180) <= f / 2
    return bool(c.mean() > 0.9999)


def relace(bound=20.0, fixed=("CAM_FRONT_WIDE", "CAM_FRONT_NARROW"), starts=400, seed=11):
    rig = load()
    az0, fov = rig.yaw.copy(), rig.hfov
    fix = [rig.index(n) for n in fixed]
    free = [i for i in range(len(rig)) if i not in fix]
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(starts):
        az = az0.copy()
        az[free] = az0[free] + rng.uniform(-bound, bound, len(free))
        cur, step = L.all_shares(az, fov).min(), 4.0
        while step >= 0.25:
            imp = False
            for i in free:
                for d in (-step, step):
                    a2 = az.copy()
                    a2[i] += d
                    if abs(((a2[i] - az0[i] + 180) % 360) - 180) > bound:
                        continue
                    v = L.all_shares(a2, fov).min()
                    if v > cur + 1e-12:
                        az, cur, imp = a2, v, True
            if not imp:
                step /= 2
        if not ring_closed(az, fov):
            continue
        s = L.all_shares(az, fov)
        if best is None or (s.min(), s.mean()) > (best["min"], best["mean"]):
            best = dict(az=az % 360, share=s, min=float(s.min()), mean=float(s.mean()),
                        move=((az - az0 + 180) % 360) - 180)
    best["names"] = rig.names
    best["min_as_built"] = float(L.all_shares(az0, fov).min())
    return best


if __name__ == "__main__":
    for b in (10, 20, 30):
        r = relace(b)
        print(f"+/-{b:2d} deg: worst share {r['min_as_built']*100:.1f}% -> {r['min']*100:.1f}%  "
              f"moves {np.round(r['move'], 1).tolist()}")
