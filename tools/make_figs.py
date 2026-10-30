#!/usr/bin/env python3
"""Regenerate every manuscript figure from results/results.json."""
import json, os, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge

ROOT = Path(__file__).resolve().parent.parent
if not (ROOT / "results" / "results.json").exists():
    raise SystemExit("run tools/paper_results.py first")
OUT = ROOT / "figs"
OUT.mkdir(exist_ok=True)
R = json.load(open(ROOT / "results" / "results.json"))

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8,
                     "axes.linewidth": 0.7, "savefig.dpi": 400,
                     "axes.spines.top": False, "axes.spines.right": False})
C1, C2, C3 = "#1f4e79", "#c0504d", "#7f7f7f"

# ------------------------------------------------------------------ Fig. rig
fig, ax = plt.subplots(figsize=(3.5, 3.3))
# bearing measured from +x (forward) toward +y (left), drawn CCW in the plot
for r in R["rig"]:
    f = r["hfov"]
    narrow = r["name"] == "CAM_FRONT_NARROW"
    col = C2 if narrow else C1
    ax.add_patch(Wedge((0, 0), 1.0, r["yaw"] - f / 2, r["yaw"] + f / 2,
                       width=0.34, alpha=0.32, color=col, lw=0))
OFF = {"CAM_FRONT_WIDE": (1.14, 0.34), "CAM_FRONT_NARROW": (1.16, -0.30)}
for r in R["rig"]:
    aa = np.radians(r["yaw"])
    lab = r["name"].replace("CAM_", "").replace("_", " ")
    col = C2 if r["name"] == "CAM_FRONT_NARROW" else C1
    if r["name"] in OFF:
        px, py = OFF[r["name"]]
        ax.annotate(lab, (px, py), fontsize=5.4, ha="left", va="center", color=col)
        ax.annotate("", xy=(0.99 * np.cos(aa), 0.99 * np.sin(aa)),
                    xytext=(px - 0.02, py), arrowprops=dict(arrowstyle="-", lw=0.4,
                                                            color=col, alpha=0.6))
        continue
    ax.annotate(lab, (1.20 * np.cos(aa), 1.20 * np.sin(aa)), fontsize=5.4,
                ha="center", va="center", color=col)
ax.annotate("", xy=(1.34, 0), xytext=(0, 0),
            arrowprops=dict(arrowstyle="->", lw=0.8, color="k"))
ax.annotate("x fwd", (1.40, 0.10), fontsize=6)
ax.annotate("", xy=(0, 1.34), xytext=(0, 0),
            arrowprops=dict(arrowstyle="->", lw=0.8, color="k"))
ax.annotate("y left", (0.16, 1.34), fontsize=6)
ax.plot(0, 0, "s", ms=4, color="k")
ax.set_xlim(-1.45, 1.95); ax.set_ylim(-1.45, 1.48)
ax.set_aspect("equal"); ax.axis("off")
fig.tight_layout(pad=0.1)
fig.savefig(OUT / "fig1_rig.png", bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------- Fig. lacing / redundancy
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.9),
                         gridspec_kw={"width_ratios": [1.0, 1.15]})
ax = axes[0]
for r in R["rig"]:
    f = r["hfov"]
    narrow = r["name"] == "CAM_FRONT_NARROW"
    col = C2 if narrow else C1
    ax.add_patch(Wedge((0, 0), 1.0, r["yaw"] - f / 2, r["yaw"] + f / 2,
                       width=0.62, alpha=0.45, color=col, lw=0))
for g in R["gaps"]:
    if g["overlap"] < 2.5:
        a = [r["yaw"] for r in R["rig"] if r["name"] == g["a"]][0]
        b = [r["yaw"] for r in R["rig"] if r["name"] == g["b"]][0]
        mid = np.radians((a + ((b - a) % 360) / 2) % 360)
        ax.annotate("", xy=(1.10 * np.cos(mid), 1.10 * np.sin(mid)),
                    xytext=(0.86 * np.cos(mid), 0.86 * np.sin(mid)),
                    arrowprops=dict(arrowstyle="<->", lw=0.9, color=C2))
        ax.annotate(f"{g['gap']:.0f}$^\\circ$ gap",
                    (1.26 * np.cos(mid), 1.26 * np.sin(mid)),
                    fontsize=6.2, color=C2, ha="center", va="center")
ax.annotate("", xy=(1.22, 0), xytext=(0, 0),
            arrowprops=dict(arrowstyle="->", lw=0.7, color="k"))
ax.annotate("fwd", (1.30, 0.06), fontsize=6)
ax.set_xlim(-1.42, 1.48); ax.set_ylim(-1.35, 1.35)
ax.set_aspect("equal"); ax.axis("off")
ax.set_title("(a) azimuthal footprints", fontsize=8)

ax = axes[1]
order = sorted(R["lacing"], key=lambda d: d["share"])
names = [d["name"].replace("CAM_", "").replace("_", " ") for d in order]
vals = [d["share"] * 100 for d in order]
ax.barh(range(len(vals)), vals, color=[C1] * len(vals), height=0.62)
for i, v in enumerate(vals):
    ax.annotate(f"{v:.0f}", (v + 2, i), va="center", fontsize=6)
ax.set_yticks(range(len(vals)))
ax.set_yticklabels(names, fontsize=6.5)
ax.axvline(np.mean(vals), ls="--", lw=0.9, color=C2)
ax.annotate(f"mean {np.mean(vals):.0f}%", (np.mean(vals) - 1, -0.85),
            fontsize=6, color=C2, ha="right")
ax.set_xlabel("frame shared with another camera (%)", fontsize=7)
ax.set_xlim(0, 112)
ax.set_title("(b) cross-camera redundancy", fontsize=8)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "fig2_lacing.png", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------- Fig. yield per camera
fig, ax = plt.subplots(figsize=(4.6, 2.9))
x = np.arange(7)
w = 0.26
lab = [r["name"].replace("CAM_", "").replace("_", "\n") for r in R["serve"]]
ax.bar(x - w, [r["Y"] * 100 for r in R["serve"]], w, color=C1, label="Served by the corpus")
ax.bar(x, [r["Y1"] * 100 for r in R["solo"]], w, color=C3, label="Served by other cameras only")
ax.bar(x + w, [r["cov_R1"] * 100 for r in R["serve"]], w, color=C2, alpha=0.85,
       label="Measured, rig R1")
ax.set_xticks(x); ax.set_xticklabels(lab, fontsize=6)
ax.set_ylabel("coverage / yield (%)", fontsize=7)
ax.set_ylim(0, 108)
ax.legend(fontsize=6, frameon=False, loc="lower left", ncol=1)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "fig3_yield.png", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------ Fig. premium
fig, ax = plt.subplots(figsize=(3.5, 2.6))
v = [p["sigma"] * 100 for p in R["premium"]]
ax.bar(range(7), v, color=[C2 if s > 85 else C1 for s in v], width=0.62)
ax.set_xticks(range(7))
ax.set_xticklabels([p["name"].replace("CAM_", "").replace("_", "\n")
                    for p in R["premium"]], fontsize=6)
ax.axhline(R["premium_mean"] * 100, ls="--", lw=0.8, color=C3)
ax.set_ylabel("same-name premium $\\sigma$ (points)", fontsize=7)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "fig4_premium.png", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------------- Fig. design map
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.7))
ax = axes[0]
ns = sorted({d["n"] for d in R["design_map"]})
for n in ns:
    sel = [d for d in R["design_map"] if d["n"] == n]
    ax.plot([d["share"] for d in sel], [d["t1920"] for d in sel], "-o", ms=2.5,
            lw=0.9, label=f"n={n}")
ax.set_xlabel("cross-camera union share $2\\rho/(1+\\rho)$", fontsize=7)
ax.set_ylabel("angular resolution $\\theta$ (deg/px, 1920 wide)", fontsize=7)
ax.legend(fontsize=5.5, frameon=False, ncol=2)
ax.set_title("(a) reach-redundancy-resolution map", fontsize=8)

ax = axes[1]
for n in ns:
    sel = sorted([d for d in R["design_map"] if d["n"] == n], key=lambda d: d["rho"])
    ax.plot([d["rho"] for d in sel], [d["w"] for d in sel], "-", lw=1.0, label=f"n={n}")
ax.scatter([R["mean_fov"] * 0 + (R["mean_fov"] * 7 / 360 - 1)],
           [R["mean_fov"]], marker="*", s=90, color=C2, zorder=5,
           label="measured rig")
ax.set_xlabel("neighbour overlap $\\rho$", fontsize=7)
ax.set_ylabel("field of view $w$ (deg)", fontsize=7)
ax.legend(fontsize=5.5, frameon=False, ncol=2)
ax.set_title("(b) the lacing constraint", fontsize=8)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "fig5_map.png", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------------ Fig. validation
fig, ax = plt.subplots(figsize=(3.3, 2.9))
for r in R["serve"]:
    ax.scatter(r["cov_R2"] * 100, r["Y"] * 100, s=26,
               color=C2 if r["name"] == "CAM_FRONT_NARROW" else C1, zorder=4)
lo, hi = 88, 101
ax.plot([lo, hi], [lo, hi], ls="--", lw=0.8, color=C3)
ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
ax.set_xlabel("measured coverage, rig R2 (%)", fontsize=7)
ax.set_ylabel("predicted yield $Y$ (%)", fontsize=7)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "fig6_validation.png", bbox_inches="tight")
plt.close(fig)

print(f"figures written to {OUT}")
