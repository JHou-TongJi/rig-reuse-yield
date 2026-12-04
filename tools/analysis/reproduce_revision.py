"""Report the revised manuscript figures and tables from de-identified intermediates."""
from pathlib import Path
import json
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT/"results"


def load(name):
    return json.loads((RESULTS/name).read_text(encoding="utf-8"))


def main():
    print("Table C1. Frame-40 source-withheld RGB transfer")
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
    print("\nTable 14. Mixed policy. Strict optical eligibility, relaxed upward lens margin.")
    for r in load("certificate.json")["cameras"]:
        print(r["name"],r["verdict"],r["flag"])
    print("\nTables 1-14, C1 and D1 are available in results/manuscript/tables/.")


if __name__ == "__main__":
    main()
