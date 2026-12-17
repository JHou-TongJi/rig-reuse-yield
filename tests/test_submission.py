"""Cross-check published tables against model inputs and per-camera replay records."""
import csv
import json
from pathlib import Path
from statistics import mean

import numpy as np
import pytest

from rigreuse.rig import load

ROOT = Path(__file__).resolve().parents[1]


def table(number):
    with (ROOT / "results/round2/tables" / f"table_{number}.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def test_calibration_and_eligibility_tables():
    rig = load()
    angles = 1 / rig.fx
    np.testing.assert_allclose(rig.theta, np.degrees(angles))
    for i, row in enumerate(table(1)[1:]):
        assert row[5] == f"{np.degrees(angles[i]):.5f}"
        assert row[-1] == f"{np.count_nonzero(angles <= angles[i])}/7"
    header, *targets = table("9")
    for i, target in enumerate(targets):
        for alpha, count in zip(header[1:], target[1:], strict=True):
            assert int(count) == np.count_nonzero(angles <= float(alpha) * angles[i])


def test_signed_pitch_table():
    result = json.loads((ROOT / "results/pitch_local_x.json").read_text(encoding="utf-8"))
    rows = table("15")
    assert len(rows) == 16 and rows[8][0] == "α = 1.25"
    for start, alpha in [(1, "1.0"), (9, "1.25")]:
        for row, angle in zip(rows[start:start + 7], (-10, -5, -2, 0, 2, 5, 10), strict=True):
            assert int(row[0].replace("−", "-")) == angle
            values = result[str(angle)][alpha]
            assert row[1:] == [f"{100 * v:.1f}" for v in (mean(values), *values)]


def test_leave_one_out_and_matched_example():
    records = json.loads((ROOT / "results/loco.json").read_text(encoding="utf-8"))
    assert sum(row["Y1"] > 0 for row in records) == 5
    front = next(row for row in records if row["name"] == "CAM_FRONT_WIDE")
    assert 100 * front["Y1"] == pytest.approx(12.0, abs=.05)
    replay = json.loads((ROOT / "results/replay_geometry.json").read_text(encoding="utf-8"))
    i = replay["names"].index("CAM_FRONT_WIDE")
    assert [round(100 * v, 2) for v in (replay["V"][0]["full"][i],
            replay["R2"][0]["full"][i], replay["measured"][i])] == [94.28, 97.45, 99.39]

