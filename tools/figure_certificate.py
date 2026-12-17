"""Draw Figure 29 from signed single-lever intervals in virtual control V."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
COLORS = {"SERVABLE": "#00886c", "MARGINAL": "#d38a00", "ORPHANED": "#c55519"}


def plot(rows):
    fig, axes = plt.subplots(1, 3, figsize=(9.5, 5.02), sharey=True)
    fig.subplots_adjust(left=.16, right=.985, bottom=.245, top=.88, wspace=.17)
    panels = [
        ("yaw", 0, "(a) Yaw", "Yaw change (°)", [-60, -30, 0, 30, 60]),
        ("strict_focal", 1, "(b) Lens", "Focal change, k − 1", [-.20, -.10, 0]),
        ("height", 0, "(c) Height", "Height change (m)", [-.4, 0, .5, 1, 1.5]),
    ]
    for ax, (key, origin, title, label, ticks) in zip(axes, panels, strict=True):
        for i, row in enumerate(rows):
            lo, hi = row[key]["interval"]
            if not lo <= origin <= hi:
                raise ValueError(f"{key} must contain the as-built setting for {row['camera']}")
            color = COLORS[row["verdict"]]
            left, right = lo - origin, hi - origin
            ax.barh(i, right-left, left=left, height=.50, color=color, alpha=.26)
            ax.hlines(i, left, right, color=color, lw=2.1)
            ax.vlines([left, right], i-.19, i+.19, color=color, lw=1.4)
        ax.axvline(0, color="#20252b", ls="--", lw=1.1)
        ax.set(xticks=ticks, xlabel=label)
        ax.set_title(title, loc="left", fontsize=13, pad=11)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="y", length=0, pad=6)
        ax.margins(x=.075, y=.06)
    names = [row["camera"].removeprefix("CAM_").replace("_", " ").capitalize() for row in rows]
    axes[0].set_yticks(range(len(names)), names)
    axes[0].invert_yaxis()
    fig.legend(handles=[Patch(facecolor=color, label=name.title()) for name, color in COLORS.items()],
               loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(.55, .01))
    return fig


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("figure_29.png"))
    args = parser.parse_args()
    plt.rcParams.update({"font.size": 11, "font.family": "DejaVu Sans"})
    data = json.loads((ROOT / "results/replay_screen.json").read_text(encoding="utf-8"))
    plot(data["V"]).savefig(args.output, dpi=320)
