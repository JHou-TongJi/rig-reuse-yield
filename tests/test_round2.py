"""Check source-removal denominators and signed certificate intervals against the article."""
import csv
import json
from pathlib import Path
from statistics import mean

import pytest

from tools.source_removal import export_tables, fractions

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def table(number):
    file = RESULTS / "round2/tables" / f"table_{number}.csv"
    with file.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream))[1:]


@pytest.mark.parametrize("size,number", [(320, 4), (480, 12)])
def test_source_removal(size, number):
    counts = load("source_removal_counts.json")[f"{size}x{size * 9 // 16}"]
    replay = load("replay_geometry.json")
    reference, = [item for item in replay["V"] if item["settings"] ==
                  dict(nx=size, ny=size * 9 // 16, dil=2, tol=.05, floor=.40)]
    rows = [fractions(row) for row in counts]
    assert [r["name"] for r in rows] == replay["names"]
    assert [r["Y1"] for r in rows] == pytest.approx(reference["excluded"])
    assert [r["full"] / r["n"] for r in counts] == pytest.approx(reference["full"])
    printed = table(number)
    if number == 12:
        assert rows == load("loco.json")
        keys = ["Y1", "Y125", "frame", "depth", "sample"]
        values = [[r[k] for k in keys] for r in rows]
        values.append([mean(col) for col in zip(*values)])
    else:
        any_resolution = load("anyres.json")
        for row in rows:
            for loss in ("depth", "frame"):
                assert row[loss] == pytest.approx(any_resolution[row["name"]][loss + "_loss"])
        values = [[r["frame"], r["depth"], r["sample"], 1 - r["Y1"], r["Y1"]] for r in rows]
    for cells, numbers in zip(printed, values, strict=True):
        assert cells[1:] == [f"{100 * value:.1f}" for value in numbers]


def test_certificate_signed_intervals():
    rows = load("replay_screen.json")["V"]
    for row, cells in zip(rows, table(18), strict=True):
        yaw, height, focal, relaxed = (row[k] for k in ("yaw", "height", "strict_focal", "relaxed_focal"))
        base = focal["scores"][focal["axis"].index(1)]
        for sweep in (yaw, height):
            assert sweep["interval"][0] < 0 < sweep["interval"][1]
            assert sweep["scores"][sweep["axis"].index(0)] == pytest.approx(base)
        assert cells[1:3] == [f"{abs(limit):.1f}" for limit in yaw["interval"]]
        assert cells[3:5] == [f"{limit:.3f}" for limit in focal["interval"]]
        assert cells[5:7] == [f"{abs(limit):.2f}" for limit in height["interval"]]
        assert cells[7] == f"{relaxed['interval'][1]:.2f}"
        assert cells[8].upper() == row["verdict"]


@pytest.mark.parametrize("number,file", [(4, "loco_320.json"), (12, "loco.json")])
def test_display_exports(tmp_path, number, file):
    export_tables(load("source_removal_counts.json"), tmp_path)
    assert json.loads((tmp_path / file).read_text(encoding="utf-8")) == load(file)
    def cells(path):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.reader(stream))
    csv_name = f"table_{number}.csv"
    assert cells(tmp_path / csv_name) == cells(RESULTS / "round2/tables" / csv_name)
