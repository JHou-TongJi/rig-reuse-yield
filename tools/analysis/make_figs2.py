"""make_figs2.py -- the extended figure set (figs/ext_*.png)."""
import os
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge
from PIL import Image

BASE = os.environ.get("RIGREUSE_WORK", ".")
SMP = os.environ.get("RIGREUSE_SAMPLES", "samples")
OUT = f"{BASE}/figs"
os.makedirs(OUT, exist_ok=True)
R = json.load(open(f"{BASE}/results.json"))
E = json.load(open(f"{BASE}/ext_results.json"))
S = json.load(open(f"{BASE}/respec_results.json"))
B = json.load(open(f"{BASE}/robust_results.json"))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5,
                     "axes.linewidth": 0.7, "savefig.dpi": 350,
                     "axes.spines.top": False, "axes.spines.right": False})
C1, C2, C3, C4 = "#1f4e79", "#c0504d", "#7f7f7f", "#4f9a5b"
ORDER = [r["name"] for r in R["rig"]]
SH = lambda n: n.replace("CAM_", "").replace("_", " ").title()
CMAP = {n: c for n, c in zip(ORDER, plt.cm.tab10(np.arange(7)))}


def save(fig, name):
    fig.savefig(f"{OUT}/{name}.png", bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------ pipeline/scheme
fig, ax = plt.subplots(figsize=(6.9, 2.5))
ax.axis("off")
boxes = [
    (0.02, "Calibration file\n(azimuth, FoV, f, raster)", C1),
    (0.22, "Lacing kernel\nEq. (2)  — exact", C1),
    (0.42, "Focal-length rule\nEq. (5) — exact", C1),
    (0.62, "Reuse yield Y\nEq. (3) — sweep", C3),
    (0.82, "Pipeline audit\nartefacts [6]", C2),
]
for x, t, c in boxes:
    ax.add_patch(plt.Rectangle((x, 0.45), 0.16, 0.38, fc=c, alpha=0.16, ec=c, lw=1.0))
    ax.text(x + 0.08, 0.64, t, ha="center", va="center", fontsize=7)
for x in (0.18, 0.38, 0.58, 0.78):
    ax.annotate("", xy=(x + 0.04, 0.64), xytext=(x, 0.64),
                arrowprops=dict(arrowstyle="->", lw=0.9))
outs = [(0.10, "seams, duplicates,\neffective views"), (0.30, "share per camera,\nre-lacing optimum"),
        (0.50, "served-by count,\nfocal cliff"), (0.70, "same-name premium,\nlosses by lever"),
        (0.90, "validation:\n21 cases, 80 frames")]
for x, t in outs:
    ax.text(x, 0.22, t, ha="center", va="center", fontsize=6.3, color="#333")
    ax.annotate("", xy=(x, 0.33), xytext=(x, 0.45), arrowprops=dict(arrowstyle="->", lw=0.6, color=C3))
ax.text(0.42, 0.95, "calibration only — no scene, no rendering", ha="center", fontsize=6.8, color=C1)
ax.text(0.80, 0.95, "needs the sweep and pipeline outputs", ha="center", fontsize=6.8, color=C2)
ax.set_xlim(0, 1); ax.set_ylim(0.05, 1.02)
save(fig, "ext_scheme")

# ------------------------------------------------------- real-data montage
cams_m = ["CAM_FRONT_WIDE", "CAM_FRONT_NARROW", "CAM_BACK_LEFT", "CAM_BACK"]
kinds = [("final_distorted_polished.jpg", "delivered"), ("hybrid_source_map.jpg", "source map"),
         ("unknown_reason_map.jpg", "unknown reason"), ("se3_domain_map.jpg", "SE(3) domain")]
fig, axes = plt.subplots(len(cams_m), len(kinds), figsize=(6.9, 4.4))
for i, c in enumerate(cams_m):
    for j, (k, lab) in enumerate(kinds):
        ax = axes[i, j]
        ax.imshow(Image.open(f"{SMP}/l4-se_rig_frame40/{c}/{k}"))
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        if i == 0:
            ax.set_title(lab, fontsize=7)
        if j == 0:
            ax.set_ylabel(SH(c), fontsize=7)
fig.tight_layout(pad=0.2)
save(fig, "ext_montage")

# ------------------------------------------- 21-case delivered seven-view
fig, axes = plt.subplots(3, 1, figsize=(6.9, 4.3))
for ax, b, lab in zip(axes, ["mixed_5_10cm", "mixed_10_20cm", "mixed_20_50cm"],
                      ["5–10 cm", "10–20 cm", "20–50 cm"]):
    ax.imshow(Image.open(f"{SMP}/gcr-nvs_a_only/{b}_seven_view.jpg"))
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_ylabel(lab, fontsize=7)
fig.tight_layout(pad=0.2)
save(fig, "ext_sevenview")

# ------------------------------------------------- telephoto risk masks
fig, axes = plt.subplots(2, 3, figsize=(6.9, 2.6))
for j, (b, lab) in enumerate(zip(["mixed_5_10cm", "mixed_10_20cm", "mixed_20_50cm"],
                                 ["5–10 cm", "10–20 cm", "20–50 cm"])):
    for i, (k, t) in enumerate([("rgbds_a_low", "delivered"), ("vehicle_extension_risk", "vehicle risk")]):
        ax = axes[i, j]
        ax.imshow(Image.open(f"{SMP}/gcr-nvs_a_only/{b}/CAM_FRONT_NARROW_{k}.jpg"))
        ax.set_xticks([]); ax.set_yticks([])
        if i == 0:
            ax.set_title(lab, fontsize=7)
        if j == 0:
            ax.set_ylabel(t, fontsize=7)
fig.tight_layout(pad=0.2)
save(fig, "ext_narrow_risk")

# ------------------------------------------------- LiDAR range and azimuth
L = E["lidar"]; cdf = E["lidar_range_cdf"]
fig, axes = plt.subplots(1, 3, figsize=(6.9, 2.2))
ax = axes[0]
ax.plot(cdf["r"], np.array(cdf["cdf"]) * 100, color=C1)
for x in (11.45, 30, 54.6):
    ax.axvline(x, ls=":", lw=0.7, color=C3)
ax.set_xlabel("planar range (m)"); ax.set_ylabel("returns within (%)")
ax.set_title("(a) range CDF", fontsize=7.5)
ax = axes[1]
h = np.array(L["az_hist_lt20"])
ax.bar(np.arange(360), h, width=1.0, color=C1, lw=0)
ax.set_xlabel("azimuth (°)"); ax.set_ylabel("returns < 20 m per °")
ax.set_title(f"(b) {L['empty_deg_lt20']}° of azimuth empty < 20 m", fontsize=7.5)
ax = axes[2]
sup = E["lidar_support"]
x = np.arange(7)
ax.bar(x - 0.2, [s["per_mpx_native"] / 1000 for s in sup], 0.4, color=C1, label="per Mpx (native)")
ax2 = ax.twinx()
ax2.bar(x + 0.2, [s["per_sr"] / 1000 for s in sup], 0.4, color=C2, label="per sr")
ax.set_xticks(x); ax.set_xticklabels([SH(s["name"]).replace(" ", "\n") for s in sup], fontsize=5.3)
ax.set_ylabel("k returns / Mpx", color=C1); ax2.set_ylabel("k returns / sr", color=C2)
ax2.spines["right"].set_visible(True)
ax.set_title("(c) per pixel vs per steradian", fontsize=7.5)
fig.tight_layout(pad=0.4)
save(fig, "ext_lidar")

# --------------------------------------------------- source budget (R2)
sb = E["sources_R2"]
fig, ax = plt.subplots(figsize=(6.9, 2.6))
x = np.arange(7)
cur = np.array([s["current_acc"] for s in sb]) * 100
add = np.array([max(0, s["coverage"] - s["current_acc"]) for s in sb]) * 100
mvo = np.array([s["mv_only"] for s in sb]) * 100
ax.bar(x, cur, color=C1, label="same camera, current frame")
ax.bar(x, add, bottom=cur, color=C4, label="added by temporal / other cameras")
ax.set_ylim(80, 100.5)
for i in range(7):
    ax.text(i, cur[i] + add[i] + 0.15, f"mv-only {mvo[i]:.2f}%", ha="center", fontsize=5.6)
ax.set_xticks(x); ax.set_xticklabels([SH(s["name"]) for s in sb], fontsize=6.3)
ax.set_ylabel("geometry coverage, rig R2 (%)")
ax.legend(frameon=False, fontsize=6.5, loc="lower left")
fig.tight_layout(pad=0.4)
save(fig, "ext_source_budget")

# ------------------------------------------- kernel vs pipeline guard
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.6))
share = {l["name"]: l["share"] for l in R["lacing"]}
yown = {s["name"]: s["Y1"] for s in R["solo"]}
ax = axes[0]
for s in sb:
    ax.scatter(share[s["name"]] * 100, s["guard_acc_rate"] * 100, s=26, color=CMAP[s["name"]], zorder=3)
    ax.annotate(SH(s["name"]), (share[s["name"]] * 100, s["guard_acc_rate"] * 100),
                fontsize=5.5, xytext=(3, 2), textcoords="offset points")
t = E["kernel_vs_pipeline"]["share~guard_acc"]
ax.set_xlabel("kernel cross-camera share σ (%)"); ax.set_ylabel("rig-multiview guard acceptance (%)")
ax.set_title(f"(a) r = {t['pearson']:+.2f}, ρs = {t['spearman']:+.2f}", fontsize=7.5)
ax = axes[1]
for s in sb:
    ax.scatter(yown[s["name"]] * 100, s["rigmv_raw"] * 100, s=26, color=CMAP[s["name"]], zorder=3)
    ax.annotate(SH(s["name"]), (yown[s["name"]] * 100, s["rigmv_raw"] * 100),
                fontsize=5.5, xytext=(3, 2), textcoords="offset points")
t = E["kernel_vs_pipeline"]["Yown~rigmv_raw"]
ax.set_xlabel("predicted cross-camera yield Y_own (%)"); ax.set_ylabel("rig-multiview raw candidates (%)")
ax.set_title(f"(b) r = {t['pearson']:+.2f}, ρs = {t['spearman']:+.2f}", fontsize=7.5)
fig.tight_layout(pad=0.4)
save(fig, "ext_kernel_pipeline")

# --------------------------------------- unknown decomposition vs theta
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.6))
ax = axes[0]
keys = [("unk_NO_OBSERVATION", "no observation", C1), ("unk_RASTER_SUPPORT_REJECTED", "raster support", C4),
        ("unk_MULTIVIEW_REJECTED", "multiview rejected", C2), ("unk_TEMPORAL_REJECTED", "temporal rejected", C3)]
bot = np.zeros(7)
for k, lab, c in keys:
    v = np.array([s[k] for s in sb]) * 100
    ax.bar(np.arange(7), v, bottom=bot, color=c, label=lab)
    bot += v
ax.set_xticks(np.arange(7)); ax.set_xticklabels([SH(s["name"]).replace(" ", "\n") for s in sb], fontsize=5.5)
ax.set_ylabel("share of frame (%)"); ax.legend(frameon=False, fontsize=6)
ax.set_title("(a) why pixels stay unknown (R2)", fontsize=7.5)
ax = axes[1]
th = {r["name"]: r["theta"] for r in R["rig"]}
for s in sb:
    ax.scatter(th[s["name"]], s["dom_ROTATION_DOMINANT_FINITE"] * 100, color=C1, s=22)
    ax.scatter(th[s["name"]], s["dom_VISUAL_ONLY_UNKNOWN"] * 100, color=C2, s=22, marker="s")
ax.set_xscale("log")
ax.set_xlabel("angular resolution θ (°/px, log)"); ax.set_ylabel("SE(3) domain share (%)")
ax.scatter([], [], color=C1, label="rotation-dominant"); ax.scatter([], [], color=C2, marker="s", label="visual-only")
ax.legend(frameon=False, fontsize=6)
ax.set_title("(b) the telephoto is the outlier on both", fontsize=7.5)
fig.tight_layout(pad=0.4)
save(fig, "ext_unknown_theta")

# ----------------------------------------------- disocclusion scaling (21)
cs = E["cases21"]
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.6))
ax = axes[0]
for n in ORDER:
    pts = [c for c in cs if c["name"] == n]
    ax.plot([c["parallax_px"] for c in pts], [(1 - c["obs"]) * 100 for c in pts], "-o", ms=3,
            lw=0.9, color=CMAP[n], label=SH(n))
fd = E["disocclusion_fit"]
xx = np.logspace(np.log10(min(c["parallax_px"] for c in cs)), np.log10(max(c["parallax_px"] for c in cs)), 50)
ax.plot(xx, np.exp(fd["log_k"]) * xx ** fd["exponent"] * 100, "k--", lw=0.8,
        label=f"pooled fit, exponent {fd['exponent']:.2f}")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("parallax at median depth (px)"); ax.set_ylabel("hole fraction 1 − observed (%)")
ax.legend(frameon=False, fontsize=5.3, ncol=2)
ax.set_title("(a) 21 shifted-pose cases", fontsize=7.5)
ax = axes[1]
sl = E["disocclusion_slopes"]
ax.bar(np.arange(7), [sl[n] for n in ORDER], color=[CMAP[n] for n in ORDER])
ax.axhline(1.0, ls=":", color=C3, lw=0.8)
ax.set_xticks(np.arange(7)); ax.set_xticklabels([SH(n).replace(" ", "\n") for n in ORDER], fontsize=5.5)
ax.set_ylabel("per-camera log-log slope")
ax.set_title("(b) holes grow ~linearly with parallax", fontsize=7.5)
fig.tight_layout(pad=0.4)
save(fig, "ext_disocclusion")

# ----------------------------------------------------- 80-frame series
s80 = E["series80"]
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.6), gridspec_kw={"width_ratios": [1.6, 1]})
ax = axes[0]
for n in ORDER:
    if n in s80:
        ax.plot(np.arange(1, 81), np.array(s80[n]["v"]) * 100, lw=0.8, color=CMAP[n], label=SH(n))
t20 = E["temporal20"]
ax.plot([t["frame"] for t in t20], [t["recon"] * 100 for t in t20], lw=1.2, color=CMAP["CAM_BACK_LEFT"],
        ls="--", label="Back Left (frames 24–43, R1)")
ax.set_xlabel("key frame"); ax.set_ylabel("geometry coverage (%)")
ax.legend(frameon=False, fontsize=5.3, ncol=2, loc="lower left")
ax.set_title("(a) 80 key frames, 39.5 s", fontsize=7.5)
ax = axes[1]
st = E["series80_stats"]
y = np.arange(len(st))
ax.errorbar([s["mean"] * 100 for s in st], y,
            xerr=[[ (s["mean"] - s["ci_lo"]) * 100 for s in st], [(s["ci_hi"] - s["mean"]) * 100 for s in st]],
            fmt="o", ms=3, color=C1, capsize=2, lw=0.8)
ax.scatter([s["min"] * 100 for s in st], y, marker="|", color=C2, s=40, label="minimum")
ax.set_yticks(y); ax.set_yticklabels([SH(s["name"]) for s in st], fontsize=6)
ax.set_xlabel("mean coverage, 95% block-bootstrap CI (%)")
ax.legend(frameon=False, fontsize=6)
ax.set_title("(b) per-camera stability", fontsize=7.5)
fig.tight_layout(pad=0.4)
save(fig, "ext_series80")

# ------------------------------------------------------- yaw sweep
fig, axes = plt.subplots(1, 3, figsize=(6.9, 2.4))
ax = axes[0]
for n in ORDER:
    ax.plot(S["yaw"]["deg"], [s["Y"] * 100 for s in S["yaw"]["cams"][n]], "-o", ms=2, lw=0.8,
            color=CMAP[n], label=SH(n))
ax.set_xlabel("re-mounting yaw Δψ (°)"); ax.set_ylabel("yield Y (%)")
ax.set_title("(a) mounting", fontsize=7.5)
ax.legend(frameon=False, fontsize=5, ncol=1)
ax = axes[1]
for n in ORDER:
    ax.plot(S["focal"]["k"], [s["Y"] * 100 for s in S["focal"]["cams"][n]], "-o", ms=2, lw=0.8, color=CMAP[n])
ax.axvline(1.0, ls=":", color=C3, lw=0.8)
ax.set_xscale("log"); ax.set_xlabel("focal scale k"); ax.set_title("(b) lens", fontsize=7.5)
from matplotlib.ticker import NullFormatter, FixedLocator, FixedFormatter
ax.xaxis.set_major_locator(FixedLocator([0.5, 1, 2, 3]))
ax.xaxis.set_major_formatter(FixedFormatter(["0.5", "1", "2", "3"]))
ax.xaxis.set_minor_formatter(NullFormatter())
ax = axes[2]
for n in ORDER:
    ax.plot(S["height"]["dh"], [s["Y"] * 100 for s in S["height"]["cams"][n]], "-o", ms=2, lw=0.8, color=CMAP[n])
ax.set_xlabel("height change Δh (m)"); ax.set_title("(c) mounting height", fontsize=7.5)
for a in axes:
    a.set_ylim(0, 102)
fig.tight_layout(pad=0.4)
save(fig, "ext_respec")

# ------------------------------------------------------ focal cliff vs alpha
fig, ax = plt.subplots(figsize=(4.6, 2.5))
ks = B["cliff"]["k"]
for a, ls in zip(["1.0", "1.25", "1.5", "2.0"], ["-", "--", "-.", ":"]):
    mean = np.mean([B["cliff"]["alpha"][a][n] for n in ORDER], axis=0) * 100
    ax.plot(ks, mean, ls, color=C1, lw=1.1, label=f"α = {a}")
ax.axvline(1.0, color=C3, lw=0.6)
ax.set_xlabel("focal scale k of the target lens"); ax.set_ylabel("rig-mean yield (%)")
ax.legend(frameon=False, fontsize=6.5)
fig.tight_layout(pad=0.4)
save(fig, "ext_cliff")

# -------------------------------------------------------- re-lacing
rl = B["relace_bounded"]
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.6), gridspec_kw={"width_ratios": [1, 1.3]})
ax = axes[0]
az0 = np.array(B["relace"]["az_orig"]); fov = np.array([r["hfov"] for r in R["rig"]])
az1 = np.array(rl["20"]["az"])
for a, f, n in zip(az0, fov, ORDER):
    ax.add_patch(Wedge((0, 0), 1.0, a - f / 2, a + f / 2, width=0.28, alpha=0.30, color=C3, lw=0))
for a, f, n in zip(az1, fov, ORDER):
    ax.add_patch(Wedge((0, 0), 0.68, a - f / 2, a + f / 2, width=0.28, alpha=0.40, color=C1, lw=0))
ax.text(0, -1.18, "outer: as built   inner: ±20° re-laced", ha="center", fontsize=6)
ax.set_xlim(-1.2, 1.2); ax.set_ylim(-1.3, 1.15); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("(a) azimuths", fontsize=7.5)
ax = axes[1]
x = np.arange(7); w = 0.2
ax.bar(x - 1.5 * w, np.array(B["relace"]["share_orig"]) * 100, w, color=C3, label="as built")
for k, (b, c) in enumerate(zip(["10", "20", "30"], ["#9fb7d3", "#4f7fb0", C1])):
    ax.bar(x + (k - 0.5) * w, np.array(rl[b]["share"]) * 100, w, color=c, label=f"±{b}°")
ax.set_xticks(x); ax.set_xticklabels([SH(n).replace(" ", "\n") for n in ORDER], fontsize=5.5)
ax.set_ylabel("cross-camera share σ (%)")
ax.legend(frameon=False, fontsize=6, ncol=4, loc="upper left")
ax.set_ylim(0, 115)
ax.set_title(f"(b) worst camera {min(B['relace']['share_orig'])*100:.1f}% → " + " / ".join(f"{rl[b]['min']*100:.1f}" for b in ("10","20","30")) + "%", fontsize=7.5)
fig.tight_layout(pad=0.4)
save(fig, "ext_relace")

# -------------------------------------------------- Monte Carlo
mc = B["mc"]
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.5))
ax = axes[0]
ax.scatter([m["pred_uniform"] for m in mc], [m["mean"] for m in mc], s=2, alpha=0.25, color=C1)
ax.plot([0, 1], [0, 1], "k--", lw=0.7)
ax.scatter([2 * 0.398 / 1.398], [R["lacing_mean"]], marker="*", s=90, color=C2, zorder=5, label="this rig")
ax.set_xlabel("uniform-ring prediction 2ρ/(1+ρ)"); ax.set_ylabel("exact mean share")
ax.legend(frameon=False, fontsize=6)
ax.set_title(f"(a) mean is predictable (r = {B['mc_summary']['mean_vs_uniform_r']:.2f})", fontsize=7.5)
ax = axes[1]
ax.scatter([m["irr"] for m in mc], [m["spread"] for m in mc], s=2, alpha=0.25, color=C1)
ax.scatter([B["measured_irregularity"]], [R["lacing_spread"]], marker="*", s=90, color=C2, zorder=5)
ax.set_xlabel("gap irregularity sd(gap)/(360/n)"); ax.set_ylabel("share spread max − min")
ax.set_title(f"(b) spread is not (r = {B['mc_summary']['r_irr_spread']:.2f})", fontsize=7.5)
fig.tight_layout(pad=0.4)
save(fig, "ext_mc")

# ------------------------------------------------- sensitivity
sv = B["sensitivity"]
fig, ax = plt.subplots(figsize=(4.6, 2.4))
labs = [f"{s['nx']}×{s['ny']}\nd{s['dil']} τ{s['tol']}\nf{s['floor']}" for s in sv]
x = np.arange(len(sv))
ax.bar(x - 0.2, [s["mae_R2"] * 100 for s in sv], 0.4, color=C1, label="MAE vs R2 (pts)")
ax2 = ax.twinx()
ax2.bar(x + 0.2, [s["spearman_R2"] for s in sv], 0.4, color=C2, label="Spearman")
ax2.spines["right"].set_visible(True)
ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=5)
ax.set_ylabel("MAE (pts)", color=C1); ax2.set_ylabel("Spearman ρs", color=C2)
ax2.set_ylim(-0.3, 1.0)
fig.tight_layout(pad=0.4)
save(fig, "ext_sensitivity")
print("ext figures written")
