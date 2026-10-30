"""
robust.py -- robustness and design studies.  Writes robust_results.json.

  1 focal cliff vs adequacy tolerance alpha     (where the cliff sits)
  2 visibility-tolerance sensitivity of Y       (does the agreement survive?)
  3 bootstrap / permutation for agreement stats (how uncertain are 7 points?)
  4 re-lacing optimiser                         (best azimuths, same lenses)
  5 random-rig Monte Carlo                      (kernel spread vs irregularity)
"""
import os
import json
import sys
import itertools

import numpy as np

sys.path.insert(0, os.environ.get("RIGREUSE_WORK", "."))
import budget
from geom import CAM_ORDER, load_cloud, load_rig_transforms, load_source_rig

sys.path.insert(0, os.environ.get("RIGREUSE_REPO", ".."))
from rigreuse import lacing as L

BASE = os.environ.get("RIGREUSE_WORK", ".")
R = json.load(open(f"{BASE}/results.json"))
P = load_cloud()
cams = load_source_rig()
rigs = load_rig_transforms()
TL = [rigs[n][0] for n in CAM_ORDER]
TR = [rigs[n][1] for n in CAM_ORDER]
rng = np.random.default_rng(7)
OUT = {}
m1 = np.array([R["measured"]["R1"][n] for n in CAM_ORDER])
m2 = np.array([R["measured"]["R2"][n] for n in CAM_ORDER])


def sp(a, b):
    return float(np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1])


# ------------------------------------------------------------ 1 focal cliff
mu, finest = budget.corpus_map(P, cams, TL)
ks = [0.8, 0.9, 1.0, 1.05, 1.1, 1.2, 1.3, 1.5, 1.75, 2.0, 2.5]
OUT["cliff"] = {"k": ks, "alpha": {}}
for a in (1.0, 1.25, 1.5, 2.0):
    row = {}
    for j, n in enumerate(CAM_ORDER):
        ys = []
        for k in ks:
            c = dict(cams[j]); c["fx"] *= k; c["fy"] *= k
            ys.append(budget.serve(P, cams, TL, c, TR[j], mu, finest, alpha=a)["Y"])
        row[n] = ys
    OUT["cliff"]["alpha"][str(a)] = row
    print("alpha", a, {n[4:]: [round(y * 100) for y in v] for n, v in row.items()})

# ------------------------------------------- 2 visibility-tolerance sensitivity
variants = [
    dict(nx=480, ny=270, dil=2, tol=0.05, floor=0.40),   # reference
    dict(nx=480, ny=270, dil=2, tol=0.03, floor=0.25),
    dict(nx=480, ny=270, dil=2, tol=0.08, floor=0.60),
    dict(nx=480, ny=270, dil=1, tol=0.05, floor=0.40),
    dict(nx=480, ny=270, dil=3, tol=0.05, floor=0.40),
    dict(nx=320, ny=180, dil=2, tol=0.05, floor=0.40),
    dict(nx=640, ny=360, dil=2, tol=0.05, floor=0.40),
]
OUT["sensitivity"] = []
for v in variants:
    mu_v, fi_v = budget.corpus_map(P, cams, TL, nx=v["nx"], ny=v["ny"], dil=v["dil"],
                                   tol=v["tol"], floor=v["floor"])
    Y = np.array([budget.serve(P, cams, TL, cams[j], TR[j], mu_v, fi_v,
                               nx=v["nx"], ny=v["ny"], dil=v["dil"],
                               tol=v["tol"], floor=v["floor"])["Y"] for j in range(7)])
    rec = dict(v, Y=Y.tolist(), mae_R2=float(np.abs(Y - m2).mean()),
               bias_R2=float((Y - m2).mean()), r_R2=float(np.corrcoef(Y, m2)[0, 1]),
               spearman_R2=sp(Y, m2), mae_R1=float(np.abs(Y - m1).mean()),
               spearman_R1=sp(Y, m1), mean_Y=float(Y.mean()))
    OUT["sensitivity"].append(rec)
    print("sens", v, "MAE %.2f rho %.2f meanY %.2f" % (rec["mae_R2"] * 100, rec["spearman_R2"], rec["mean_Y"] * 100))

# ----------------------------------------- 3 bootstrap of agreement statistics
Y0 = np.array([s["Y"] for s in R["serve"]])
B = 20000
mae, rho, r = [], [], []
for _ in range(B):
    idx = rng.integers(0, 7, 7)
    if len(set(idx)) < 3:
        continue
    mae.append(np.abs(Y0[idx] - m2[idx]).mean())
    rho.append(sp(Y0[idx], m2[idx]))
    r.append(np.corrcoef(Y0[idx], m2[idx])[0, 1])
perm = [sp(Y0, rng.permutation(m2)) for _ in range(B)]
const = np.full(7, Y0.mean())
OUT["bootstrap"] = dict(
    mae_ci=[float(np.percentile(mae, 2.5)), float(np.percentile(mae, 97.5))],
    spearman_ci=[float(np.nanpercentile(rho, 2.5)), float(np.nanpercentile(rho, 97.5))],
    pearson_ci=[float(np.nanpercentile(r, 2.5)), float(np.nanpercentile(r, 97.5))],
    spearman_perm_p=float((np.sum(np.abs(perm) >= abs(sp(Y0, m2))) + 1) / (B + 1)),
    constant_predictor_mae=float(np.abs(const - m2).mean()),
    constant_at_measured_mean_mae=float(np.abs(m2.mean() - m2).mean()),
)
print("bootstrap", OUT["bootstrap"])

# --------------------------------------------------- 4 re-lacing optimiser
fov = np.array([x["hfov"] for x in R["rig"]])
az0 = np.array([x["yaw"] for x in R["rig"]])
# keep the two co-axial front cameras where they are (forward-looking role);
# re-place the five others on a 1-degree grid to maximise the MINIMUM share
fixed = [CAM_ORDER.index("CAM_FRONT_WIDE"), CAM_ORDER.index("CAM_FRONT_NARROW")]
free = [i for i in range(7) if i not in fixed]


def objective(az):
    s = L.all_shares(az, fov)
    return s.min(), s.mean(), s


best = None
# coordinate ascent from many random starts
for start in range(300):
    az = az0.copy()
    az[free] = rng.uniform(0, 360, len(free))
    cur = objective(az)[0]
    improved = True
    step = 8.0
    while step >= 0.5:
        improved = False
        for i in free:
            for d in (-step, step):
                a2 = az.copy(); a2[i] = (a2[i] + d) % 360
                v = objective(a2)[0]
                if v > cur + 1e-12:
                    az, cur, improved = a2, v, True
        if not improved:
            step /= 2
    mn, me, s = objective(az)
    # require full ring coverage
    sub = np.arange(0, 360, 0.25)
    cov = np.zeros_like(sub, bool)
    for a, f in zip(az, fov):
        cov |= np.abs((sub - a + 180) % 360 - 180) <= f / 2
    if cov.mean() < 0.9999:
        continue
    if best is None or (mn, me) > (best[0], best[1]):
        best = (mn, me, az.copy(), s.copy())
mn, me, az_b, s_b = best
o = np.argsort(az_b % 360)
gaps_b = [float((az_b[o[(k + 1) % 7]] - az_b[o[k]]) % 360) for k in range(7)]
s0 = L.all_shares(az0, fov)
OUT["relace"] = dict(
    fixed=[CAM_ORDER[i] for i in fixed],
    az_orig=az0.tolist(), az_best=[float(a % 360) for a in az_b],
    share_orig=s0.tolist(), share_best=s_b.tolist(),
    min_orig=float(s0.min()), min_best=float(mn),
    mean_orig=float(s0.mean()), mean_best=float(me),
    gaps_best=gaps_b,
    single_orig=float(sum(fov[i] * (1 - s0[i]) for i in range(7))),
    single_best=float(sum(fov[i] * (1 - s_b[i]) for i in range(7))),
)
print("relace", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in OUT["relace"].items() if "az" not in k and "share" not in k})

# uniform 7-ring with the same total field, for reference
w = fov.sum() / 7
azu = np.arange(7) * 360 / 7
su = L.all_shares(azu, np.full(7, w))
OUT["uniform_same_field"] = dict(w=float(w), share=float(su.mean()))

# ---------------------------------------------- 5 random-rig Monte Carlo
mc = []
for _ in range(4000):
    n = int(rng.integers(5, 10))
    w = rng.uniform(40, 110)
    if n * w < 360:
        continue
    jit = rng.uniform(0, 1)
    base = np.arange(n) * 360 / n
    az = (base + rng.normal(0, jit * 360 / n / 2, n)) % 360
    fv = np.full(n, w) * rng.uniform(0.85, 1.15, n)
    s = L.all_shares(az, fv)
    o = np.argsort(az)
    g = np.array([(az[o[(k + 1) % n]] - az[o[k]]) % 360 for k in range(n)])
    irr = float(g.std() / (360 / n))
    rho = n * fv.mean() / 360 - 1
    mc.append(dict(n=n, w=float(fv.mean()), irr=irr, rho=float(rho),
                   mean=float(s.mean()), min=float(s.min()), spread=float(s.max() - s.min()),
                   pred_uniform=float(min(1, 2 * rho / (1 + rho)))))
OUT["mc"] = mc
irr = np.array([m["irr"] for m in mc]); spr = np.array([m["spread"] for m in mc])
mn_ = np.array([m["min"] for m in mc]); me_ = np.array([m["mean"] for m in mc])
pu = np.array([m["pred_uniform"] for m in mc])
OUT["mc_summary"] = dict(
    n=len(mc),
    r_irr_spread=float(np.corrcoef(irr, spr)[0, 1]),
    r_irr_min=float(np.corrcoef(irr, mn_)[0, 1]),
    mean_vs_uniform_mae=float(np.abs(me_ - pu).mean()),
    mean_vs_uniform_r=float(np.corrcoef(me_, pu)[0, 1]),
)
o = np.argsort(az0)
g0 = np.array([(az0[o[(k + 1) % 7]] - az0[o[k]]) % 360 for k in range(7)])
OUT["measured_irregularity"] = float(g0.std() / (360 / 7))
print("mc", OUT["mc_summary"], "measured irr", OUT["measured_irregularity"])

json.dump(OUT, open(f"{BASE}/robust_results.json", "w"), indent=1)
print("written")
