"""Independent angular checks and, optionally, the camera-local pitch sweep."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def ring_audit(az, fov):
    # Split at every endpoint and classify arc midpoints. This avoids grid resolution error.
    edges = np.unique(np.r_[0., 360., (az-fov/2)%360, (az+fov/2)%360])
    mid = (edges[1:]+edges[:-1])/2
    width = np.diff(edges)
    inside = abs((mid[:, None]-az+180)%360-180) <= fov/2
    count = inside.sum(axis=1)
    shares = ((width*(count > 1)) @ inside)/fov
    return float(width[count==0].sum()), float(shares.min())


def wilson(k, n):
    p = k/n
    z = 1.959964
    a = p + z*z/(2*n)
    b = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [(a-b)/(1+z*z/n), (a+b)/(1+z*z/n)]


def angular():
    with (ROOT/"data/rig_source.csv").open() as f:
        rows = list(csv.DictReader(f))
    az = np.array([float(r["yaw_deg"]) for r in rows])
    fov = np.array([float(r["hfov_deg"]) for r in rows])
    candidates = json.loads((ROOT/"results/numbers.json").read_text())["relace_b"]
    relace = {k:ring_audit(np.array(r["az"]), fov) for k,r in candidates.items()}
    rng = np.random.default_rng(2041)
    mc = {}
    # Sample seven absolute mounting errors. Test the full circle for uncovered arcs.
    for s in (0.5, 1.0, 2.0):
        centers = az + rng.normal(0, s, (20000, len(az)))
        gaps = sum(ring_audit(a,fov)[0]>1.e-9 for a in centers)
        phi = lambda x: (1+math.erf(x/math.sqrt(2)))/2
        approx = 1-phi(1.29/(math.sqrt(2)*s))*phi(1.66/(math.sqrt(2)*s))
        mc[str(s)] = dict(draws=len(centers), holes=int(gaps), estimate=gaps/len(centers),
                          ci95=wilson(gaps,len(centers)), two_seam=approx)
    return dict(relace_gap_degrees_and_worst_share=relace, mounting=mc)


def pitch(path):
    import os
    os.environ["RIGREUSE_PAPER"] = str(path)
    sys.path.insert(0,str(ROOT/"tools/analysis"))
    import geom
    import budget
    points, cameras, poses = geom.load_cloud(), geom.load_source_rig(), geom.load_rig_transforms()
    source, targets = zip(*(poses[name] for name in geom.CAM_ORDER))
    mu, finest = budget.corpus_map(points, cameras, source)
    out = {}
    # In camera coordinates +x is image-right and +y down. Positive pitch raises the optical axis.
    for deg in (-10,-5,-2,0,2,5,10):
        a = math.radians(deg)
        rot = np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])
        result = {}
        for alpha in (1.0,1.25):
            row = []
            for camera, original in zip(cameras, targets):
                T = original.copy()
                T[:3,:] = rot.T @ original[:3,:]
                row.append(budget.serve(points,cameras,source,camera,T,mu,finest,alpha=alpha)["Y"])
            result[str(alpha)] = row
        out[str(deg)] = result
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pitch-private-root",type=Path)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    values = pitch(args.pitch_private_root) if args.pitch_private_root else angular()
    data = json.dumps(values,indent=2)
    if args.output:
        args.output.write_text(data+"\n",encoding="utf-8")
    else:
        print(data)
