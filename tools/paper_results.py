#!/usr/bin/env python3
"""Collate every number the manuscript cites into results/results.json.

Two layers, matching the package:

  lacing      exact, from data/rig_source.csv + data/coverage.csv  (always runs)
  yield       approximate, from the delivered sweep                (if data present)

The manuscript's tables read from the output of this script; no number is
typed into the text by hand.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rigreuse import lacing as L                       # noqa: E402
from rigreuse.config import CAM_ORDER, DATA, OUT        # noqa: E402
from rigreuse.design_map import ring, theta as th_ring  # noqa: E402
from rigreuse.rig import load, load_coverage            # noqa: E402

OUT.mkdir(parents=True, exist_ok=True)
rig = load()
cov = load_coverage()
res = {}

# ---------------------------------------------------------------- measured
res["measured"] = dict(
    R1=cov["R1"], R2=cov["R2"],
    R1_mean=float(np.mean([cov["R1"][n] for n in rig.names])),
    R2_mean=float(np.mean([cov["R2"][n] for n in rig.names])),
)

# ------------------------------------------------------------------- rig
rows = []
for i, n in enumerate(rig.names):
    rows.append(dict(name=n, fx=float(rig.fx[i]), fy=float(rig.fy[i]),
                     W=int(rig.W[i]), H=int(rig.H[i]),
                     hfov=float(rig.hfov[i]), vfov=float(rig.vfov[i]),
                     theta=float(rig.theta[i]), yaw=float(rig.yaw[i]),
                     elev=float(rig.elev[i]),
                     cov_R1=cov["R1"][n], cov_R2=cov["R2"][n]))
res["rig"] = rows

# ---------------------------------------------------------------- lacing
shares = L.all_shares(rig.yaw, rig.hfov)
res["lacing"] = [dict(name=rig.names[i], share=float(shares[i]),
                      unshared=float(rig.hfov[i] * (1 - shares[i])))
                 for i in range(len(rig))]
res["lacing_mean"] = float(shares.mean())
res["lacing_spread"] = float(shares.max() - shares.min())
res["sum_fov"] = float(rig.hfov.sum())
res["mean_fov"] = float(rig.hfov.mean())
res["uniform_gap"] = float(360.0 / len(rig))
res["redundancy_factor"] = float(rig.hfov.sum() / 360.0)
res["single_covered_deg"] = float(sum(rig.hfov[i] * (1 - shares[i])
                                     for i in range(len(rig))))

gaps = L.gaps(rig.yaw)
res["gaps"] = [dict(a=rig.names[g["i"]], b=rig.names[g["j"]], gap=g["gap"],
                    overlap=max(0.0,
                                (rig.hfov[g["i"]] + rig.hfov[g["j"]]) / 2 - g["gap"]))
               for g in gaps]

# --------------------------------------------------------- focal-length rule
th = rig.theta
res["orphan"] = [dict(name=n, theta=float(th[i]),
                      served_by=L.served_by(th, i))
                 for i, n in enumerate(rig.names)]
res["theta_min"] = float(th.min())
res["theta_max"] = float(th.max())

# ------------------------------------------------------------- design map
dm = []
for n in (4, 5, 6, 7, 8, 9, 10, 12):
    for rho in (0.0, 0.10, 0.20, 0.30, 0.40, 0.60, 1.00):
        q = ring(n, rho)
        dm.append(dict(n=n, rho=rho, w=float(q["w"]), share=float(q["share"]),
                       neigh=float(q["neigh"]), reach=float(q["reach"]),
                       t1920=float(th_ring(n, rho, 1920)),
                       t3840=float(th_ring(n, rho, 3840))))
res["design_map"] = dm
res["fov_for"] = {f"{s:.2f}": float(L.fov_for_union(s, len(rig)))
                  for s in (0.25, 0.50, 0.75, 0.90)}

# ------------------------------------------------- sweep-dependent, optional
sweep = DATA / "target_pointcloud_R.npy"
if sweep.exists():
    try:
        from rigreuse.yield_ import yield_table
        y = yield_table()
        res["serve"] = y["cameras"]
        res["premium_mean"] = y["premium_mean"]
        res["premium_min"] = float(min(r["sigma"] for r in y["cameras"]))
        res["premium_max"] = float(max(r["sigma"] for r in y["cameras"]))
        Ya = np.array([r["Y"] for r in y["cameras"]])
        m1 = np.array([cov["R1"][r["camera"]] for r in y["cameras"]])
        m2 = np.array([cov["R2"][r["camera"]] for r in y["cameras"]])
        sp = lambda a, b: float(np.corrcoef(np.argsort(np.argsort(a)),
                                            np.argsort(np.argsort(b)))[0, 1])
        res["agree"] = dict(
            mae_R1=float(np.abs(Ya - m1).mean()), mae_R2=float(np.abs(Ya - m2).mean()),
            bias_R1=float((Ya - m1).mean()), bias_R2=float((Ya - m2).mean()),
            r_R1=float(np.corrcoef(Ya, m1)[0, 1]),
            r_R2=float(np.corrcoef(Ya, m2)[0, 1]),
            spearman_R1=sp(Ya, m1), spearman_R2=sp(Ya, m2),
        )
        res["yield_available"] = True
    except SystemExit as e:
        print(f"[yield skipped] {e}")
        res["yield_available"] = False
else:
    print("[yield skipped] no target_pointcloud_R.npy in data/")
    res["yield_available"] = False

# Without the sweep, carry the published reference values forward so that the
# figure and table generators keep working on a fresh clone.
if not res.get("yield_available"):
    ref = OUT / "yield_reference.json"
    if ref.exists():
        refd = json.loads(ref.read_text())
        for k in ("serve", "solo", "premium", "premium_mean", "premium_min",
                  "premium_max", "agree", "corpus"):
            if k in refd:
                res[k] = refd[k]
        res["yield_from_reference"] = True
        print("[yield] using results/yield_reference.json")
    else:
        res["yield_from_reference"] = False

(OUT / "results.json").write_text(json.dumps(res, indent=1))

print(f"cameras           {len(rig)}")
print(f"mean share        {res['lacing_mean']:.4f}  (spread {res['lacing_spread']:.3f})")
print(f"single-covered    {res['single_covered_deg']:.1f} deg of 360")
print(f"field held        {res['sum_fov']:.1f} deg (factor {res['redundancy_factor']:.2f})")
if res.get("yield_available"):
    a = res["agree"]
    print(f"premium (mean)    {res['premium_mean']*100:.1f} pts")
    print(f"yield vs measured MAE {a['mae_R2']*100:.2f}  bias {a['bias_R2']*100:+.2f}  "
          f"Spearman {a['spearman_R2']:+.3f}")
