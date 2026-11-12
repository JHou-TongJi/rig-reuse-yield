"""
ext_analyses.py -- analyses that tie the reference evaluation's own artefacts to
the reuse framework.  Writes ext_results.json.

Sources (all produced by the reprojection pipeline, none re-rendered here):
  A  current_rig_report.json   frame 40, rig R2, per-camera candidate coverage
                                by source class, unknown-reason counts, SE(3)
                                information-domain fractions, rig-multiview guard
  B  report_21_cases.json      21 shifted-pose cases, 3 bands x 7 cameras
  C  l4-se_temporal_24_43/*    20 per-frame full reports, CAM_BACK_LEFT, rig R1
  D  l4-se_80frame_coverage/*  80 frames x 6 cameras geometry coverage
  E  e21_hole_free_eval_final  hole-free visual audit, frame 40, rig R1
"""
import csv
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.environ.get("RIGREUSE_WORK", "."))
from geom import (CAM_ORDER, PAPER, load_cloud, load_rig_transforms,
                  load_source_rig, project)

EN = os.path.join(PAPER, "cross-rig-provenance-nvs_en/data/metrics")
BASE = os.environ.get("RIGREUSE_WORK", ".")
R = json.load(open(f"{BASE}/results.json"))
OUT = {}
rng = np.random.default_rng(20261030)


def spearman(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1])


def pearson(a, b):
    return float(np.corrcoef(np.asarray(a, float), np.asarray(b, float))[0, 1])


def perm_p(a, b, n=20000, stat=spearman):
    """Two-sided exact-ish permutation p for a rank correlation on 7 points."""
    obs = abs(stat(a, b))
    b = np.asarray(b, float)
    cnt = 0
    for _ in range(n):
        if abs(stat(a, rng.permutation(b))) >= obs - 1e-12:
            cnt += 1
    return (cnt + 1) / (n + 1)


share = {l["name"]: l["share"] for l in R["lacing"]}
yown = {s["name"]: s["Y1"] for s in R["solo"]}
yall = {s["name"]: s["Y"] for s in R["serve"]}
theta = {r["name"]: r["theta"] for r in R["rig"]}
fx = {r["name"]: r["fx"] for r in R["rig"]}

# ====================================================== A. frame-40 report
A = json.load(open(os.path.join(PAPER, "04_生成结果/generated_images/L4-SE/current_rig/"
                                "current_rig_report.json"), encoding="utf-8-sig"))["report"]
rowsA = {r["camera"]: r for r in A["rows"]}
OUT["rigR2_translation"] = [float(A["T_L_R_view"][i][3]) for i in range(3)]

src_rows = []
for n in CAM_ORDER:
    r = rowsA[n]
    c = r["candidate_coverage"]
    g = r["rig_multiview_guard"]
    tot = r["unknown_reason_regions"]["full"]["pixels"]
    u = r["unknown_reason_counts"]
    f = r["se3_information_domain"]["fractions"]
    src_rows.append(dict(
        name=n,
        coverage=r["coverage"],
        current_raw=c["current_raw"], current_acc=c["current_accepted"],
        temporal_raw=c["temporal_raw"], temporal_acc=c["temporal_accepted"],
        multiview_raw=c["multiview_raw"], multiview_acc=c["multiview_accepted"],
        rigmv_raw=c["rig_multiview_raw"], rigmv_acc=c["rig_multiview_accepted"],
        manifold_raw=c["manifold_raw"], any_raw=c["any_raw"], any_acc=c["any_accepted"],
        mv_only=r["multiview_only_coverage"], rigmv_only=r["rig_multiview_only_coverage"],
        guard_cand_px=g["candidate_pixels"], guard_acc_px=g["accepted_pixels"],
        guard_cand_comp=g["candidate_components"], guard_acc_comp=g["accepted_components"],
        guard_rej_depth=g["rejected_depth_agreement_components"],
        guard_rej_noboundary=g["rejected_no_boundary_components"],
        guard_rej_boundary=g["rejected_boundary_support_components"],
        guard_acc_rate=g["accepted_components"] / g["candidate_components"],
        unk_total=r["unknown_coverage"],
        **{f"unk_{k}": u[k] / tot for k in u},
        **{f"dom_{k}": f[k] for k in f},
        far_unknown=r["unknown_reason_regions"]["far_neighborhood_gt_40m"]["unknown_ratio"],
        border_unknown=r["unknown_reason_regions"]["border_10pct"]["unknown_ratio"],
        elapsed=r["elapsed_s"],
    ))
OUT["sources_R2"] = src_rows

# --- test 1: does the pipeline's measured cross-camera support track the kernel?
S = [share[n] for n in CAM_ORDER]
YO = [yown[n] for n in CAM_ORDER]
MV = [r["multiview_raw"] for r in src_rows]
RMV = [r["rigmv_raw"] for r in src_rows]
ACC = [r["guard_acc_rate"] for r in src_rows]
# the kernel predicts support only for cameras whose own azimuth is shared; the
# surround cameras are the clean test (no co-axial duplicate)
surr = [CAM_ORDER.index(n) for n in ("CAM_BACK_LEFT", "CAM_FRONT_LEFT",
                                     "CAM_FRONT_RIGHT", "CAM_BACK_RIGHT")]
tests = {}
for lab, a, b in [("share~guard_acc", S, ACC), ("Yown~rigmv_raw", YO, RMV),
                  ("share~multiview_raw", S, MV), ("Yown~multiview_raw", YO, MV),
                  ("share~rigmv_raw", S, RMV)]:
    tests[lab] = dict(pearson=pearson(a, b), spearman=spearman(a, b),
                      p_perm=perm_p(a, b))
tests["surround_share~rigmv_raw"] = dict(
    pearson=pearson([S[i] for i in surr], [RMV[i] for i in surr]),
    spearman=spearman([S[i] for i in surr], [RMV[i] for i in surr]))
OUT["kernel_vs_pipeline"] = tests

# --- test 2: orphan-lens rule vs. the pipeline's own unknown decomposition
NO = [r["unk_NO_OBSERVATION"] for r in src_rows]
VIS = [r["dom_VISUAL_ONLY_UNKNOWN"] for r in src_rows]
ROT = [r["dom_ROTATION_DOMINANT_FINITE"] for r in src_rows]
TH = [theta[n] for n in CAM_ORDER]
SB = [o["served_by"] for o in R["orphan"]]
OUT["orphan_vs_pipeline"] = {
    "logtheta~no_observation": dict(pearson=pearson(np.log(TH), NO), spearman=spearman(TH, NO)),
    "logtheta~visual_only": dict(pearson=pearson(np.log(TH), VIS), spearman=spearman(TH, VIS)),
    "logtheta~rotation_dominant": dict(pearson=pearson(np.log(TH), ROT), spearman=spearman(TH, ROT)),
    "served_by~no_observation": dict(pearson=pearson(SB, NO), spearman=spearman(SB, NO)),
    "narrow_no_obs_over_rest_mean": float(NO[6] / np.mean(NO[:6])),
    "narrow_visual_over_rest_mean": float(VIS[6] / np.mean(VIS[:6])),
    "narrow_rotation_over_rest_mean": float(ROT[6] / np.mean(ROT[:6])),
}
# share of the unknown budget that is "no observation at all"
OUT["no_obs_share_of_unknown"] = [dict(name=r["name"],
    share=float(r["unk_NO_OBSERVATION"] / max(r["unk_total"], 1e-9))) for r in src_rows]

# --- composition of coverage by source class (frame 40, R2)
OUT["source_budget_R2"] = [dict(
    name=r["name"], current=r["current_acc"],
    added_by_others=max(0.0, r["coverage"] - r["current_acc"]),
    mv_only=r["mv_only"], rigmv_only=r["rigmv_only"],
    temporal_acc=r["temporal_acc"]) for r in src_rows]

# ====================================================== B. 21 shifted-pose cases
B = json.load(open(os.path.join(EN, "gcr-nvs_a_only/report_21_cases.json"), encoding="utf-8-sig"))
bands = ["mixed_5_10cm", "mixed_10_20cm", "mixed_20_50cm"]
band_mid = {"mixed_5_10cm": 0.075, "mixed_10_20cm": 0.15, "mixed_20_50cm": 0.35}
cases = []
for b in bands:
    for n in CAM_ORDER:
        c = B[b][n]
        cases.append(dict(band=b, d=band_mid[b], name=n,
                          obs=c["original_2px_coverage"],
                          gate=c["gate_filled_fraction_of_hole"],
                          gen=c["generated_fraction"],
                          risk=c["vehicle_risk_fraction_of_hole_low"],
                          locked=c["locked_pixels_modified"]))
OUT["cases21"] = cases

# --- disocclusion scaling: hole fraction vs baseline in target pixels
#     a translation d at depth z displaces a pixel by f*d/z; the exposed band
#     grows with that displacement.  Fit hole = k * (f d / z_med)^a per camera.
z_med = float(np.median(np.linalg.norm(load_cloud()[:, :2], axis=1)))
fit = []
X, Y, G = [], [], []
for cse in cases:
    par = fx[cse["name"]] / (4.0 if fx[cse["name"]] > 1800 and cse["name"] != "CAM_BACK" else 1.0)
    # the 21 cases are rasterised at 1920x1080 for every camera (manuscript 5.3);
    # the two 3840-wide cameras therefore have half their native focal length
    f_eval = fx[cse["name"]] * (1920.0 / (3840 if cse["name"] in ("CAM_FRONT_WIDE", "CAM_FRONT_NARROW") else 1920))
    px = f_eval * cse["d"] / z_med
    hole = 1 - cse["obs"]
    X.append(np.log(px)); Y.append(np.log(max(hole, 1e-5))); G.append(cse["name"])
    cse["parallax_px"] = float(px)
X, Y = np.array(X), np.array(Y)
A1 = np.column_stack([X, np.ones_like(X)])
coef, *_ = np.linalg.lstsq(A1, Y, rcond=None)
pred = A1 @ coef
OUT["disocclusion_fit"] = dict(
    exponent=float(coef[0]), log_k=float(coef[1]),
    r=pearson(pred, Y), r2=float(1 - ((Y - pred) ** 2).sum() / ((Y - Y.mean()) ** 2).sum()),
    z_med=z_med)
# leave-one-camera-out
err = []
for n in CAM_ORDER:
    m = np.array([g != n for g in G])
    ck, *_ = np.linalg.lstsq(A1[m], Y[m], rcond=None)
    pk = A1[~m] @ ck
    err += list(np.abs(np.exp(pk) - np.exp(Y[~m])) * 100)
OUT["disocclusion_fit"]["loco_mae_pts"] = float(np.mean(err))
OUT["disocclusion_fit"]["loco_max_pts"] = float(np.max(err))
# per-camera slope (band-to-band exponent)
slopes = {}
for n in CAM_ORDER:
    xs = [np.log(c["parallax_px"]) for c in cases if c["name"] == n]
    ys = [np.log(max(1 - c["obs"], 1e-5)) for c in cases if c["name"] == n]
    slopes[n] = float(np.polyfit(xs, ys, 1)[0])
OUT["disocclusion_slopes"] = slopes

# --- does the kernel predict which cameras the gate rescues?
gate_cam = {n: np.mean([c["gate"] for c in cases if c["name"] == n]) for n in CAM_ORDER}
gen_cam = {n: np.mean([c["gen"] for c in cases if c["name"] == n]) for n in CAM_ORDER}
risk_cam = {n: np.mean([c["risk"] for c in cases if c["name"] == n]) for n in CAM_ORDER}
OUT["gate_vs_kernel"] = dict(
    share=dict(pearson=pearson(S, [gate_cam[n] for n in CAM_ORDER]),
               spearman=spearman(S, [gate_cam[n] for n in CAM_ORDER])),
    yown=dict(pearson=pearson(YO, [gate_cam[n] for n in CAM_ORDER]),
              spearman=spearman(YO, [gate_cam[n] for n in CAM_ORDER])),
    gen_vs_share=dict(pearson=pearson(S, [gen_cam[n] for n in CAM_ORDER]),
                      spearman=spearman(S, [gen_cam[n] for n in CAM_ORDER])),
    risk_vs_theta=dict(pearson=pearson(np.log(TH), [risk_cam[n] for n in CAM_ORDER]),
                       spearman=spearman(TH, [risk_cam[n] for n in CAM_ORDER])),
)
OUT["per_camera_21"] = [dict(name=n, gate=float(gate_cam[n]), gen=float(gen_cam[n]),
                             risk=float(risk_cam[n])) for n in CAM_ORDER]

# ====================================================== C. 20-frame series
T20 = []
for f in sorted(glob.glob(os.path.join(EN, "l4-se_temporal_24_43/*.json"))):
    r = json.load(open(f, encoding="utf-8-sig"))["report"]
    c = r["candidate_coverage"]
    T20.append(dict(frame=r["frame"], recon=r["reconstruction_coverage"],
                    current=c["current_accepted"], temporal=c["temporal_accepted"],
                    multiview=c["multiview_accepted"], rigmv=c["rig_multiview_accepted"],
                    mv_raw=c["multiview_raw"], rigmv_raw=c["rig_multiview_raw"],
                    temporal_raw=c["temporal_raw"],
                    mv_sources=r.get("multiview_source_cameras"),
                    elapsed=r["elapsed_s"],
                    motion_t=r["motion"]["translation_m"],
                    motion_rot=r["motion"]["rotation_deg"]))
OUT["temporal20"] = T20
a = np.array([[t["recon"], t["current"], t["temporal"], t["multiview"], t["rigmv"]] for t in T20])
OUT["temporal20_summary"] = dict(
    recon_mean=float(a[:, 0].mean()), recon_sd=float(a[:, 0].std(ddof=1)),
    current_mean=float(a[:, 1].mean()), current_sd=float(a[:, 1].std(ddof=1)),
    temporal_mean=float(a[:, 2].mean()), multiview_mean=float(a[:, 3].mean()),
    rigmv_mean=float(a[:, 4].mean()), rigmv_raw_mean=float(np.mean([t["rigmv_raw"] for t in T20])),
    mv_raw_mean=float(np.mean([t["mv_raw"] for t in T20])),
    r_recon_current=pearson(a[:, 0], a[:, 1]),
    var_share_current=float(np.var(a[:, 1]) / np.var(a[:, 0])),
    motion_t=float(T20[0]["motion_t"]), motion_rot=float(T20[0]["motion_rot"]),
    sources=T20[0]["mv_sources"])

# ====================================================== D. 80-frame series
T80 = {}
for f in sorted(glob.glob(os.path.join(EN, "l4-se_80frame_coverage/*.csv"))):
    n = os.path.basename(f)[:-4]
    v = np.array([float(r["geometry_coverage"]) for r in csv.DictReader(open(f))])
    t = np.array([float(r["elapsed_s"]) for r in csv.DictReader(open(f))])
    T80[n] = dict(v=v.tolist(), t=t.tolist())
stat80 = []
for n in CAM_ORDER:
    if n not in T80:
        continue
    v = np.array(T80[n]["v"])
    # block bootstrap of the mean, block length 8 frames (~4 s)
    B_ = 4000
    L = 8
    nb = int(np.ceil(len(v) / L))
    means = []
    for _ in range(B_):
        starts = rng.integers(0, len(v) - L + 1, nb)
        means.append(np.concatenate([v[s:s + L] for s in starts])[:len(v)].mean())
    lo, hi = np.percentile(means, [2.5, 97.5])
    ac = [float(np.corrcoef(v[:-k], v[k:])[0, 1]) for k in (1, 2, 4, 8)]
    stat80.append(dict(name=n, mean=float(v.mean()), sd=float(v.std(ddof=1)),
                       min=float(v.min()), max=float(v.max()),
                       argmin=int(np.argmin(v)) + 1, argmax=int(np.argmax(v)) + 1,
                       ci_lo=float(lo), ci_hi=float(hi), ac=ac,
                       unk_mean=float(1 - v.mean()),
                       elapsed_mean=float(np.mean(T80[n]["t"]))))
OUT["series80"] = T80
OUT["series80_stats"] = stat80
# cross-camera correlation of the 80-frame series: is per-frame variation scene-driven?
names80 = [s["name"] for s in stat80]
M = np.array([T80[n]["v"] for n in names80])
C = np.corrcoef(M)
OUT["series80_corr"] = dict(names=names80, C=C.tolist(),
                            mean_offdiag=float(C[~np.eye(len(names80), dtype=bool)].mean()))
# ranking stability: rank of narrow across frames
ranks = np.argsort(np.argsort(M, axis=0), axis=0)
OUT["series80_rank_narrow_worst_frac"] = float((ranks[names80.index("CAM_FRONT_NARROW")] == 0).mean())

# ====================================================== E. hole-free audit
E = json.load(open(os.path.join(PAPER, "05_评价结果/raw_reports/e21_hole_free_eval_final.json"),
                   encoding="utf-8-sig"))
OUT["holefree"] = dict(params=E["parameters"], passed=E["passed"],
                       rows=[dict(name=r["camera"], geom=r["geometry_coverage"],
                                  replaced=r["replaced_pixels"],
                                  suspect=r["suspect_near_black_replaced_pixels"],
                                  largest=r["largest_suspect_near_black_component"])
                             for r in E["rows"]])

# ====================================================== F. LiDAR support per camera
P = load_cloud()
cams = load_source_rig()
rigs = load_rig_transforms()
sup = []
for n, c in zip(CAM_ORDER, cams):
    u, v, z, inb = project(P, c["fx"], c["fy"], c["cx"], c["cy"], c["W"], c["H"],
                           T_Ci_R=rigs[n][1])
    sa = 4 * np.arctan(np.tan(np.radians(theta[n] * c["W"] / 2)) *
                       np.tan(np.arctan(c["H"] / 2 / c["fy"])) /
                       np.sqrt(1 + np.tan(np.radians(theta[n] * c["W"] / 2)) ** 2 +
                               np.tan(np.arctan(c["H"] / 2 / c["fy"])) ** 2))
    zz = z[inb]
    sup.append(dict(name=n, n=int(inb.sum()),
                    per_mpx_native=float(inb.sum() / (c["W"] * c["H"] / 1e6)),
                    per_mpx_1920=float(inb.sum() / (1920 * 1080 / 1e6)),
                    per_sr=float(inb.sum() / sa), solid_angle_sr=float(sa),
                    median_range=float(np.median(zz)) if zz.size else float("nan"),
                    frac_lt30=float((zz < 30).mean()) if zz.size else float("nan")))
OUT["lidar_support"] = sup
r = np.linalg.norm(P[:, :2], axis=1)
az = (np.degrees(np.arctan2(P[:, 1], P[:, 0])) + 360) % 360
hist, _ = np.histogram(az[r < 20], bins=360, range=(0, 360))
OUT["lidar"] = dict(n=int(len(P)), median=float(np.median(r)),
                    p50=float(np.percentile(r, 50)), p86_5=float(np.percentile(r, 86.5)),
                    p95=float(np.percentile(r, 95)), max=float(r.max()),
                    frac_lt30=float((r < 30).mean()), frac_lt50=float((r < 50).mean()),
                    empty_deg_lt20=int((hist == 0).sum()),
                    az_hist_lt20=hist.tolist())
rr = np.linspace(0, 80, 81)
OUT["lidar_range_cdf"] = dict(r=rr.tolist(), cdf=[float((r <= x).mean()) for x in rr])

json.dump(OUT, open(f"{BASE}/ext_results.json", "w"), indent=1)

# ---------------------------------------------------------------- summary
print("== kernel vs pipeline (frame 40, R2) ==")
for k, v in OUT["kernel_vs_pipeline"].items():
    print(f"  {k:28s} " + "  ".join(f"{a}={b:+.3f}" for a, b in v.items()))
print("== orphan vs pipeline ==")
for k, v in OUT["orphan_vs_pipeline"].items():
    print(f"  {k:32s} {v}")
print("== disocclusion fit ==", {k: round(v, 3) for k, v in OUT["disocclusion_fit"].items()})
print("   slopes", {k[4:]: round(v, 2) for k, v in slopes.items()})
print("== gate vs kernel ==", OUT["gate_vs_kernel"])
print("== temporal20 ==", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in OUT["temporal20_summary"].items()})
print("== 80 frames ==")
for s in stat80:
    print(f"  {s['name']:18s} mean {s['mean']*100:.2f} sd {s['sd']*100:.2f} CI [{s['ci_lo']*100:.2f},{s['ci_hi']*100:.2f}] "
          f"min {s['min']*100:.2f}@{s['argmin']} ac1 {s['ac'][0]:.2f}")
print("   mean off-diag corr", round(OUT["series80_corr"]["mean_offdiag"], 3),
      " narrow worst in", round(OUT["series80_rank_narrow_worst_frac"] * 100, 1), "% of frames")
print("== lidar support ==")
for s in sup:
    print(f"  {s['name']:18s} n {s['n']:6d} /Mpx {s['per_mpx_native']:8.0f} /Mpx@1920 {s['per_mpx_1920']:8.0f} /sr {s['per_sr']:9.0f}")
print("lidar", {k: v for k, v in OUT["lidar"].items() if k != "az_hist_lt20"})
