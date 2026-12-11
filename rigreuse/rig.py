"""Rig I/O.

The raw per-frame calibration files are not redistributed under the data-use
agreement.  `data/rig_source.csv` ships the derived quantities the analysis
needs -- per-camera focal length, raster, horizontal field of view, azimuth and
elevation -- for the calibration-only calculations. Scene-dependent results use the replay records.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .config import CAM_ORDER, DATA


@dataclass
class Rig:
    names: list
    fx: np.ndarray
    fy: np.ndarray
    W: np.ndarray
    H: np.ndarray
    hfov: np.ndarray
    vfov: np.ndarray
    yaw: np.ndarray
    elev: np.ndarray
    cx: np.ndarray
    cy: np.ndarray

    def __len__(self):
        return len(self.names)

    @property
    def theta(self):
        """Optical-axis pinhole sampling in degrees per pixel, for source eligibility."""
        return np.degrees(1.0 / self.fx)

    def index(self, name):
        return self.names.index(name)


def load(path=None) -> Rig:
    p = Path(path) if path else DATA / "rig_source.csv"
    rows = list(csv.DictReader(open(p, encoding="utf-8-sig")))
    by = {r["camera"]: r for r in rows}
    names = [n for n in CAM_ORDER if n in by] + [n for n in by if n not in CAM_ORDER]
    f = lambda k: np.array([float(by[n][k]) for n in names])
    return Rig(
        names=names,
        fx=f("fx"), fy=f("fy"),
        W=f("width").astype(int), H=f("height").astype(int),
        hfov=f("hfov_deg"), vfov=f("vfov_deg"),
        yaw=f("yaw_deg"), elev=f("elev_deg"),
        cx=f("cx"), cy=f("cy"),
    )


def load_coverage(path=None):
    """Measured geometry coverage under the two target rigs."""
    p = Path(path) if path else DATA / "coverage.csv"
    rows = list(csv.DictReader(open(p, encoding="utf-8-sig")))
    out = {"R1": {}, "R2": {}}
    for r in rows:
        out[r["rig"]][r["camera"]] = float(r["geometry_coverage"])
    return out
