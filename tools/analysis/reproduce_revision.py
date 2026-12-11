"""Report the revised manuscript figures and tables from de-identified intermediates."""
from pathlib import Path
import json
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT/"results"


def load(name):
    return json.loads((RESULTS/name).read_text(encoding="utf-8"))


def table_loco(loco):
    """Table 10b: yield with the same-name source removed (Section 5.11)."""
    print("Table 10b. Leave-one-camera-out yield, Section 5.11")
    print(f"{'camera':<18}{'Y(1.0)':>9}{'Y(1.25)':>9}{'frame':>8}{'sample':>8}")
    for c in loco:
        print(f"{c['name']:<18}{c['Y1']:>8.1%}{c['Y125']:>9.1%}"
              f"{c['frame']:>8.1%}{c['sample']:>8.1%}")
    print(f"rig mean: Y(1.0) {mean(c['Y1'] for c in loco):.1%}, "
          f"Y(1.25) {mean(c['Y125'] for c in loco):.1%}\n")


def table_alpha(rev):
    """Table 8b: served-by count against the adequacy tolerance (Section 5.6b)."""
    print("Table 8b. N(j) against the adequacy tolerance alpha, Section 5.6b")
    for alpha, counts in rev["served_by_alpha"].items():
        print(f"  alpha = {alpha:>5}  N = {counts}")
    print()


def main():
    table_loco(load("loco.json"))
    table_alpha(load("rev14.json"))
    print("Section 5.11. Frame-40 source-withheld RGB transfer")
    rows = load("heldout_rgb.json")
    for alpha in (1.0, 1.25, None):
        selected = [r for r in rows if r["alpha"]==alpha]
        print("\nNative sampling limit",alpha)
        for r in selected:
            mae = f"{r['abs_error_sum']/r['channels']:.2f}" if r["channels"] else "n/a"
            print(f"{r['camera']:18} {r['supported']:6}/{r['anchors']:6} anchored pixels, "
                  f"{r['supported']/r['pixels']:6.2%} of image, RGB MAE {mae}")
        print(f"Macro average: {mean(r['supported']/r['anchors'] for r in selected):.2%} "
              f"of anchors, {mean(r['supported']/r['pixels'] for r in selected):.2%} of image")
    geometry = load("replay_geometry.json")
    aligned = geometry["R2"][0]
    print(f"Matched R2: MAE {aligned['mae']*100:.2f} points; rho {aligned['rho']:.2f}; exact p {aligned['p']:.4f}")
    print("Paired-bootstrap interval:", geometry["rank_ci"])
    print("Matched-screen labels:", [r["verdict"] for r in load("replay_screen.json")["R2"]])
    rev = load("rev14.json")
    print("\nEligible sources, in Table 1 order:",rev["served_by_alpha"])
    print("\nSection 4.6. Local horizontal-axis pitch, mean per-target yield")
    for deg,values in load("pitch_local_x.json").items():
        print(f"{deg:3} deg  {mean(values['1.0']):.2%}  {mean(values['1.25']):.2%}")
    print("\nSection 4.7. Full-ring simulation and two-seam approximation")
    print(json.dumps(load("angular_check.json")["mounting"],indent=2))
    print("\nSection 6.4. Virtual control V, fixed-target full-corpus yield after re-lacing")
    for bound,d in rev["relace_yield"].items():
        print(bound, f"{d['mean']:.2%}")
    print("\nTable 14. Source eligibility and upward lens margin at alpha = 1.25.")
    cameras = load("certificate.json")["cameras"]
    for r, count in zip(cameras, rev["served_by_alpha"]["1.25"], strict=True):
        assert count == r["served_by_alpha_eval"]
        margins = (r["yaw_margin"] >= 10, r["height_margin"] >= 0.20,
                   r["kmax_alpha"]["1.25"] >= 1.05)
        if count < 2:
            verdict = "ORPHANED"
        elif all(margins):
            verdict = "SERVABLE"
        else:
            verdict = "MARGINAL"
        assert verdict == r["verdict"]
        print(f"{r['name']:18} N = {count}  {verdict}")
    print("\nSee README_S1.md for the current manuscript's result and figure mappings.")


if __name__ == "__main__":
    main()
