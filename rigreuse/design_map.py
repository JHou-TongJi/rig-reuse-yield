"""
design_map.py -- the exposure-redundancy trade-off, as a closed-form map.

Consider a ring of n cameras on a vehicle, all with the same horizontal field
of view w, covering 360 degrees.  Then

    w = 360 (1 + rho) / n            rho = fractional overlap with a neighbour

and with a fixed raster of W pixels across each frame, the angular resolution
of one camera is

    theta = w / W                    degrees per pixel.

Two quantities a corpus consumer cares about:

  REACH  = 1 - (one camera's blind azimuth) / 360  -- what one camera alone
           adds to the ring,  = min(1, n w / 360)

  NEIGH  = rho / (1 + rho)         -- the fraction of a camera's frame shared
           with ONE adjacent neighbour.
  SHARE  = min(1, 2 rho/(1+rho))   -- the union over both adjacent neighbours,
           which is what Equation (2) of the manuscript computes and what the
           cross-camera redundancy of a uniform ring actually is.

Both are pure functions of (n, rho).  Resolution theta falls as n rises, so a
ring that maximises reach at a given redundancy necessarily buys it with pixel
footprint per degree.  The map is the whole trade-off in two equations, and it
is what the measured rig's numbers are checked against.
"""
import numpy as np


def ring(n, rho):
    w = 360.0 * (1.0 + rho) / n
    return dict(w=w,
                neigh=rho / (1.0 + rho),
                share=min(1.0, 2.0 * rho / (1.0 + rho)),
                reach=min(1.0, n * w / 360.0))


def theta(n, rho, W=1920):
    return 360.0 * (1.0 + rho) / n / W


def table(W=1920):
    print(f"{'n':>3s} {'rho':>6s} {'fov':>7s} {'theta(deg/px)':>14s} "
          f"{'share':>7s} {'reach':>7s}")
    for n in (4, 5, 6, 7, 8, 9, 10):
        for rho in (0.0, 0.1, 0.25, 0.5, 1.0):
            d = ring(n, rho)
            print(f"{n:3d} {rho:6.2f} {d['w']:7.1f} {theta(n, rho, W):14.4f} "
                  f"{d['share']:7.3f} {d['reach']:7.3f}")
        print()


if __name__ == "__main__":
    table()
