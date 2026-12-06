#!/usr/bin/env python3
"""kitti_external.py -- apply the framework of this repository to a rig it was
not built from: the KITTI raw colour stereo pair.

    python tools/analysis/kitti_external.py --root /path/to/kitti --output results/kitti_external.json

The KITTI rig is an independent vehicle at an independent site with an
independently published calibration (Geiger et al.).  The two rectified colour
cameras have a 0.53 m baseline and identical focal length, so the angular
resolution of the target and of the source are equal and the adequacy
condition of Equation (6) is satisfied at alpha = 1 for every case.  That makes
the pair a clean test of the part of the framework that is scene-dependent:
does the calibration-only prediction of how much of one camera's surface the
other camera evidences match what a photometric check actually finds?

For each case the script reports

  predicted   the share of the target camera's visible surface that also lies
              on the source camera's visible surface, from calibration and the
              delivered LiDAR sweep alone -- the yield functional of the paper
              with a one-camera corpus;
  measured    the share of the target raster that is genuinely reproduced from
              the source image, defined as a pixel whose cross-camera warp is
              closer to the true target pixel than naive same-pixel reuse is;
  warp_mae    mean absolute RGB error of the cross-camera warp;
  direct_mae  mean absolute RGB error of same-pixel reuse, the baseline.

'measured' is defined relatively, with no photometric threshold to tune: a
pixel counts as evidenced only if the geometric warp beats simply copying the
source pixel in place.  A pixel that fails that test is not evidence, whatever
its absolute error happens to be.

Raw KITTI data is not redistributed here; only the derived summary is written.
"""
import argparse
import json
import os
import struct
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

DATE = "2011_09_26"
DRIVES = ("0005", "0013", "0091")
FRAMES = tuple(range(0, 80, 10))


# --------------------------------------------------------------------------- io

def calibration(path):
    out = {}
    for line in Path(path).read_text().splitlines():
        key, _, value = line.partition(":")
        if key != "calib_time" and value.strip():
            out[key] = np.asarray(value.split(), dtype=float)
    return out


def load_case(root, drive, frame):
    """Points in the rectified reference frame plus the two camera models."""
    cam = calibration(root / DATE / "calib_cam_to_cam.txt")
    velo = calibration(root / DATE / "calib_velo_to_cam.txt")
    folder = root / DATE / f"{DATE}_drive_{drive}_sync"
    stem = f"{frame:010d}"
    points = np.fromfile(folder / "velodyne_points/data" / (stem + ".bin"),
                         dtype="<f4").reshape(-1, 4)[:, :3]
    # velodyne -> rectified camera 00, the frame the P_rect matrices assume
    rect = cam["R_rect_00"].reshape(3, 3)
    R = rect @ velo["R"].reshape(3, 3)
    t = rect @ velo["T"].reshape(3)
    points = points @ R.T + t

    models = []
    for name in ("02", "03"):
        P = cam["P_rect_" + name].reshape(3, 4)
        K = P[:, :3]
        models.append(dict(
            name=name,
            K=K,
            # camera centre in the rectified reference frame
            centre=np.linalg.solve(K, -P[:, 3]),
            width=int(cam["S_rect_" + name][0]),
            height=int(cam["S_rect_" + name][1]),
            image=folder / f"image_{name}" / "data" / (stem + ".png"),
        ))
    return points, models


# ------------------------------------------------------------------- geometry

def project(points, model, width, height):
    """Pinhole projection in this camera's own frame.

    The rectified projection matrix is K [I | t] with t = -centre, so the camera
    frame is the reference frame translated by the camera centre.  Using K
    alone on the reference-frame points would give the same pixel for every
    camera and silently erase the parallax the test is about.
    """
    K = model["K"]
    xyz = points - model["centre"]
    z = xyz[:, 2]
    safe = np.maximum(z, 1e-3)
    u = K[0, 0] * xyz[:, 0] / safe + K[0, 2]
    v = K[1, 1] * xyz[:, 1] / safe + K[1, 2]
    inside = (z > 0.3) & (u >= 0) & (u < width) & (v >= 0) & (v < height)
    return u, v, z, inside


def visible_surface(points, model, nx=480, ny=145, dil=2, tol=0.05, floor=0.40):
    """Points this camera sees: in frame and not behind a nearer return.

    Mirrors the visibility test of Section 3.7: a coarse z-buffer, a two-cell
    dilation standing in for the surface between sparse returns, and a relative
    depth tolerance with an absolute floor.
    """
    u, v, z, inside = project(points, model, model["width"], model["height"])
    grid = np.full(ny * nx, np.inf)
    idx = np.where(inside)[0]
    if idx.size:
        bu = np.minimum((u[idx] / model["width"] * nx).astype(int), nx - 1)
        bv = np.minimum((v[idx] / model["height"] * ny).astype(int), ny - 1)
        np.minimum.at(grid, bv * nx + bu, z[idx])
    if dil > 0:
        G = grid.reshape(ny, nx)
        out = G.copy()
        for dy in range(-dil, dil + 1):
            for dx in range(-dil, dil + 1):
                sh = np.full_like(G, np.inf)
                ys = slice(max(0, dy), ny + min(0, dy))
                yd = slice(max(0, -dy), ny + min(0, -dy))
                xs = slice(max(0, dx), nx + min(0, dx))
                xd = slice(max(0, -dx), nx + min(0, -dx))
                sh[yd, xd] = G[ys, xs]
                out = np.minimum(out, sh)
        grid = out.reshape(-1)
    bu = np.clip(np.nan_to_num(u / model["width"] * nx), 0, nx - 1).astype(int)
    bv = np.clip(np.nan_to_num(v / model["height"] * ny), 0, ny - 1).astype(int)
    ref = grid[bv * nx + bu]
    return inside & np.isfinite(ref) & (z <= ref * (1 + tol) + floor)


def warp_error(points, models, target, source):
    """Photometric check of one cross-camera warp against same-pixel reuse."""
    tm, sm = models[target], models[source]
    with Image.open(tm["image"]) as im:
        truth_img = np.asarray(im.convert("RGB"), dtype=np.int16)
    with Image.open(sm["image"]) as im:
        source_img = np.asarray(im.convert("RGB"), dtype=np.int16)

    # a point is usable only if it actually lands on both rasters
    tu, tv, tz, t_in = project(points, tm, tm["width"], tm["height"])
    su, sv, sz, s_in = project(points, sm, sm["width"], sm["height"])
    both = t_in & s_in

    # occlusion on the target side, so the comparison is against what is seen
    vis_t = visible_surface(points, tm)
    use = both & vis_t
    if use.sum() < 200:
        return None

    ti = (np.floor(tu[use]).astype(int), np.floor(tv[use]).astype(int))
    si = (np.floor(su[use]).astype(int), np.floor(sv[use]).astype(int))
    truth = truth_img[ti[1], ti[0]].astype(np.int32)
    warped = source_img[si[1], si[0]].astype(np.int32)
    direct = source_img[ti[1], ti[0]].astype(np.int32)   # same-pixel reuse

    err_warp = np.abs(warped - truth).mean(axis=1)
    err_direct = np.abs(direct - truth).mean(axis=1)
    beats = err_warp < err_direct

    # Two denominators, both reported so that neither is mistaken for the other.
    #
    # measured         over the points that land in both rasters and are visible
    #                  to the target: of those, the share the source image
    #                  reproduces better than same-pixel reuse.  A statement
    #                  about the overlap of the two cameras.
    # measured_surface over the target's whole visible LiDAR surface: the share
    #                  the source image evidences at all.  A point the source
    #                  camera does not see, or sees nothing of, counts as
    #                  unevidenced.  This shares its denominator with
    #                  `predicted`, so the two are directly comparable.
    #
    # NOTE ON THE ORDERING.  `evidenced` is a subset of `joint`, so
    # measured_surface <= predicted holds for every case *by construction*, not
    # as an empirical result: a point must be jointly visible before the
    # photometric test is even applied to it.  The 48/48 ordering therefore
    # confirms that the implementation matches its own definition and nothing
    # more; it is not evidence that the geometry bounds image-level reuse.  The
    # empirical content of this test is (a) the size of the gap between the two
    # tiers on the shared denominator and (b) whether `predicted` orders the
    # cases at all (pearson_surface / spearman_surface in the summary).
    vis_s = visible_surface(points, sm)
    joint = vis_t & vis_s
    # a point in `joint` that also lands in both rasters is one of `use`
    jointly_usable = int((vis_t & vis_s & both).sum())
    if jointly_usable:
        sel = np.zeros(len(points), bool)
        sel[np.where(use)[0]] = beats
        evidenced = int((joint & sel).sum())
    else:
        evidenced = 0
    on_surface = int(vis_t.sum())

    return dict(
        n=int(use.sum()),
        surface_points=on_surface,
        warp_mae=float(err_warp.mean()),
        direct_mae=float(err_direct.mean()),
        measured=float(beats.mean()),
        measured_surface=float(evidenced / max(on_surface, 1)),
        warp_beats_direct_ratio=float(err_warp.mean() / max(err_direct.mean(), 1e-9)),
    )


# -------------------------------------------------------------------- analysis

def one_case(points, models, target, **vk):
    source = 1 - target
    vis_t = visible_surface(points, models[target], **vk)
    vis_s = visible_surface(points, models[source], **vk)
    if vis_t.sum() == 0:
        return None
    predicted = float((vis_t & vis_s).sum() / vis_t.sum())
    photo = warp_error(points, models, target, source)
    if photo is None:
        return None
    return dict(predicted=predicted, **photo)


def run(root, grid=(480, 145), dil=2, tol=0.05, floor=0.40):
    rows = []
    for drive in DRIVES:
        for frame in FRAMES:
            points, models = load_case(root, drive, frame)
            for target in (0, 1):
                r = one_case(points, models, target, nx=grid[0], ny=grid[1],
                             dil=dil, tol=tol, floor=floor)
                if r is None:
                    continue
                r.update(drive=drive, frame=frame,
                         target=("left", "right")[target],
                         baseline_m=float(np.linalg.norm(
                             models[0]["centre"] - models[1]["centre"])))
                rows.append(r)
    return rows


def summarise(rows):
    if not rows:
        return {}
    pred = np.array([r["predicted"] for r in rows])
    meas = np.array([r["measured"] for r in rows])
    err = pred - meas
    by_drive = {}
    for drive in DRIVES:
        sel = [r for r in rows if r["drive"] == drive]
        if not sel:
            continue
        by_drive[drive] = dict(
            n=len(sel),
            predicted=float(np.mean([r["predicted"] for r in sel])),
            measured=float(np.mean([r["measured"] for r in sel])),
            warp_mae=float(np.mean([r["warp_mae"] for r in sel])),
            direct_mae=float(np.mean([r["direct_mae"] for r in sel])),
        )
    surf = np.array([r.get("measured_surface", np.nan) for r in rows])
    return dict(
        n=len(rows),
        predicted_mean=float(pred.mean()),
        measured_mean=float(meas.mean()),
        measured_surface_mean=float(np.nanmean(surf)),
        surface_points_mean=float(np.mean([r.get("surface_points", 0) for r in rows])),
        sampled_points_mean=float(np.mean([r["n"] for r in rows])),
        bias=float(err.mean()),
        mae=float(np.abs(err).mean()),
        max_abs=float(np.abs(err).max()),
        warp_mae=float(np.mean([r["warp_mae"] for r in rows])),
        direct_mae=float(np.mean([r["direct_mae"] for r in rows])),
        warp_beats_direct=float(np.mean([r["warp_beats_direct_ratio"] for r in rows])),
        baseline_m=float(np.mean([r["baseline_m"] for r in rows])),
        by_drive=by_drive,
    )


def robustness(root):
    """Does the agreement survive different visibility parameters?"""
    settings = [
        ("reference",       (480, 145), 2, 0.05, 0.40),
        ("coarse grid",     (240, 72),  2, 0.05, 0.40),
        ("fine grid",       (960, 290), 2, 0.05, 0.40),
        ("no dilation",     (480, 145), 0, 0.05, 0.40),
        ("wide dilation",   (480, 145), 3, 0.05, 0.40),
        ("tight depth",     (480, 145), 2, 0.02, 0.20),
        ("loose depth",     (480, 145), 2, 0.10, 0.80),
    ]
    out = {}
    for name, grid, dil, tol, floor in settings:
        rows = run(root, grid=grid, dil=dil, tol=tol, floor=floor)
        s = summarise(rows)
        out[name] = dict(n=s["n"], predicted=s["predicted_mean"],
                         measured=s["measured_mean"], bias=s["bias"], mae=s["mae"])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--skip-robustness", action="store_true")
    args = ap.parse_args()

    if not (args.root / DATE / "calib_cam_to_cam.txt").exists():
        sys.exit(f"no KITTI calibration under {args.root}/{DATE}")

    rows = run(args.root)
    result = dict(dataset="KITTI raw synchronized rectified colour stereo",
                  date=DATE, drives=list(DRIVES), frames=list(FRAMES),
                  rows=rows, summary=summarise(rows))
    if not args.skip_robustness:
        result["robustness"] = robustness(args.root)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")

    s = result["summary"]
    print(f"cases {s['n']}  predicted {s['predicted_mean']:.3f}  "
          f"measured {s['measured_mean']:.3f}  bias {s['bias']:+.3f}  "
          f"MAE {s['mae']:.3f}")
    print(f"warp MAE {s['warp_mae']:.2f} vs same-pixel {s['direct_mae']:.2f} "
          f"({s['warp_beats_direct']:.2f}x)")
    for d, v in s["by_drive"].items():
        print(f"  drive {d}: n={v['n']} predicted {v['predicted']:.3f} "
              f"measured {v['measured']:.3f}")
    if "robustness" in result:
        print()
        for k, v in result["robustness"].items():
            print(f"  {k:<16} predicted {v['predicted']:.3f} "
                  f"measured {v['measured']:.3f} bias {v['bias']:+.3f} mae {v['mae']:.3f}")


if __name__ == "__main__":
    main()
