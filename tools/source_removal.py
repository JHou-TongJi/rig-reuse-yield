"""Reproduce the two virtual-control source-removal tables from integer counts."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "results/source_removal_counts.json"
GRIDS = {"320x180": 4, "480x270": 12}


def compute(private_root):
    """Count disjoint outcomes with the same geometry and depth rule on each grid."""
    sys.path.insert(0, str(ROOT / "tools/analysis"))
    import geom
    import reuse

    geom.PAPER = str(private_root)
    points = geom.load_cloud()
    cameras = geom.load_source_rig()
    transforms = geom.load_rig_transforms()
    sources, targets = zip(*(transforms[name] for name in geom.CAM_ORDER))
    corpus = list(zip(cameras, sources, strict=True))
    results = {}
    for grid in GRIDS:
        nx, ny = map(int, grid.split("x"))
        rows = []
        for j, (camera, pose) in enumerate(zip(cameras, targets, strict=True)):
            reduced = corpus[:j] + corpus[j + 1:]
            settings = dict(nx=nx, ny=ny, dil=2, tol=0.05, floor=0.40)
            strict = reuse.yield_of(points, camera, pose, reduced, **settings)
            relaxed = reuse.yield_of(points, camera, pose, reduced, adequacy=1.25, **settings)
            full = reuse.yield_of(points, camera, pose, corpus, **settings)
            n = strict["n"]
            if not n or n != relaxed["n"] or n != full["n"]:
                raise ValueError("The visible target sample must be nonempty and fixed.")
            rows.append(dict(name=geom.CAM_ORDER[j], n=n, full=round(n * full["Y1"]),
                             strict=round(n * strict["Y1"]), relaxed=round(n * relaxed["Y1"]),
                             frame=round(n * strict["frame_loss"]), depth=round(n * strict["depth_loss"])))
        results[grid] = rows
    return results


def fractions(row):
    n = row["n"]
    sample = n - row["strict"] - row["frame"] - row["depth"]
    if n <= 0 or min(row["frame"], row["depth"], sample) < 0:
        raise ValueError("Invalid loss counts")
    if not 0 <= row["strict"] <= row["relaxed"] <= row["strict"] + sample:
        raise ValueError("Changing the optical threshold can recover only sampling losses")
    return dict(name=row["name"], n=n, Y1=row["strict"] / n, Y125=row["relaxed"] / n,
                frame=row["frame"] / n, depth=row["depth"] / n, sample=sample / n)


def export_tables(records, directory):
    """Write the two article tables and both sets of per-camera fractions."""
    directory.mkdir(parents=True, exist_ok=True)
    for grid, number in GRIDS.items():
        rows = [fractions(row) for row in records[grid]]
        filename = "loco_320.json" if number == 4 else "loco.json"
        (directory / filename).write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
        names = [r["name"].removeprefix("CAM_").replace("_", " ").title() for r in rows]
        if number == 4:
            header = ["Camera", "Frame loss (%)", "Depth loss (%)", "Sample loss (%)", "Sum (%)", "Yown (%)"]
            values = [[r["frame"], r["depth"], r["sample"], 1 - r["Y1"], r["Y1"]] for r in rows]
        else:
            header = ["Camera", "Y at α = 1.0 (%)", "Y at α = 1.25 (%)",
                      "Frame loss (%)", "Depth loss (%)", "Sample loss (%)"]
            keys = ["Y1", "Y125", "frame", "depth", "sample"]
            values = [[r[k] for k in keys] for r in rows]
            values.append([mean(column) for column in zip(*values)])
            names.append("Rig mean")
        with (directory / f"table_{number}.csv").open("w", newline="", encoding="utf-8-sig") as output:
            writer = csv.writer(output)
            writer.writerow(header)
            for name, fields in zip(names, values, strict=True):
                writer.writerow([name, *(f"{100 * value:.1f}" for value in fields)])


def report(records):
    for grid, table in GRIDS.items():
        rows = [fractions(row) for row in records[grid]]
        print(f"Table {table}, V, {grid}, percentages of target-visible returns")
        keys = ["Y1", "Y125", "frame", "depth", "sample"]
        print(f"{'Camera':<18}", *(f"{k:>8}" for k in keys))
        for row in rows:
            print(f"{row['name']:<18}", *(f"{100 * row[k]:8.2f}" for k in keys))
        print(f"{'Equal-camera mean':<18}", *(f"{100 * mean(r[k] for r in rows):8.2f}" for k in keys))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", type=Path, help="Operator inputs for a fresh geometric replay")
    parser.add_argument("--output", type=Path, help="Optional JSON export of the integer counts")
    parser.add_argument("--export-dir", type=Path, help="Write Tables 4 and 12 and the two fraction files")
    args = parser.parse_args()
    if args.private_root:
        records = compute(args.private_root)
    else:
        records = json.loads(RECORDS.read_text(encoding="utf-8"))
    if args.output:
        args.output.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    if args.export_dir:
        export_tables(records, args.export_dir)
    report(records)
