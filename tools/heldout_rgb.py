"""One-frame six-source RGB reprojection. Run the synthetic example or a private export."""
from pathlib import Path
import argparse
import json

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
NAMES = ["CAM_BACK_LEFT", "CAM_FRONT_LEFT", "CAM_FRONT_RIGHT", "CAM_BACK_RIGHT",
         "CAM_BACK", "CAM_FRONT_WIDE", "CAM_FRONT_NARROW"]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_private(path):
    import yaml
    folder = path / "04_生成结果"
    base = folder / "optional_bev_or_projection"
    points = np.load(base / "optional_bev_or_projection/target_pointcloud_R_xyz.npy")
    transform = np.array(read_json(ROOT / "data/audit/rig_frame40/current_rig_report.json")["report"]["T_L_R_view"])
    points = points @ transform[:3, :3].T + transform[:3, 3]
    configs = read_json(path / "02_数据说明/camera_config.json")
    lenses = yaml.safe_load((path / "02_数据说明/camera_intric.yaml").read_text(encoding="utf-8"))
    cameras = []
    for i, (name, item) in enumerate(zip(NAMES, configs)):
        lens = lenses[f"camera_image_{i}"]
        cameras.append(dict(name=name, pose=item["camera_external"], K=lens["K_manual"],
                            distortion=lens["D_manual"], width=item["width"], height=item["height"],
                            image=folder / "generated_images/L4-SE/current_rig" / name / "source_distorted.jpg"))
    return points, cameras


def project(points, cam, size):
    # Rectified pinhole coordinates define both visibility and the evaluation raster.
    # Colours are read at their Brown-Conrady projections in the delivered distorted JPEGs.
    width, height = size
    K = np.array(cam["K"]).reshape(3, 3)
    E = np.array(cam["pose"]).reshape(4, 4)
    xyz = points @ E[:3, :3].T + E[:3, 3]
    z = xyz[:, 2]
    x, y = (xyz[:, :2] / np.maximum(z[:, None], 0.3)).T
    scale_x, scale_y = width / cam["width"], height / cam["height"]

    def pixels(a, b):
        u = np.floor((K[0, 0] * a + K[0, 2] + 0.5) * scale_x).astype(np.int64)
        v = np.floor((K[1, 1] * b + K[1, 2] + 0.5) * scale_y).astype(np.int64)
        ok = (z > 0.3) & (u >= 0) & (u < width) & (v >= 0) & (v < height)
        return np.clip(v, 0, height-1) * width + np.clip(u, 0, width-1), ok

    pix, inside = pixels(x, y)
    # Evaluate distortion only over in-frame rays to avoid extrapolating the lens model.
    x, y = np.where(inside, x, 0.0), np.where(inside, y, 0.0)
    r2 = x*x + y*y
    k1, k2, p1, p2, k3 = cam["distortion"]
    gain = 1 + r2 * (k1 + r2 * (k2 + r2*k3))
    rgbpix, valid = pixels(x*gain + 2*p1*x*y + p2*(r2 + 2*x*x),
                           y*gain + p1*(r2 + 2*y*y) + 2*p2*x*y)
    indices = np.flatnonzero(inside & valid)
    # One closest return per rectified pixel. Ties use the input point order.
    order = indices[np.argsort(z[indices], kind="stable")]
    _, first = np.unique(pix[order], return_index=True)
    visible = np.zeros(len(points), dtype=bool)
    visible[order[first]] = True
    return visible, rgbpix, x*x + y*y


def evaluate(points, cameras, modes=(None, 1.0, 1.25)):
    with Image.open(cameras[0]["image"]) as image:
        size = image.size
    projections = [project(points, c, size) for c in cameras]
    pixels = []
    for camera in cameras:
        with Image.open(camera["image"]) as image:
            if image.size != size:
                raise ValueError("The audit requires a common exported image size.")
            pixels.append(np.asarray(image.convert("RGB")).reshape(-1, 3))
    rows = []
    for j, target in enumerate(cameras):
        target_visible, target_pixels, _ = projections[j]
        for alpha in modes:
            source_id = np.full(len(points), -1)
            distance = np.full(len(points), np.inf)
            for i, (visible, _, radius) in enumerate(projections):
                if i == j or (alpha is not None and target["K"][0] > alpha*cameras[i]["K"][0]):
                    continue
                take = target_visible & visible & (radius < distance)
                distance[take], source_id[take] = radius[take], i
            ids = np.flatnonzero(source_id >= 0)
            predicted = np.empty((len(ids), 3), dtype=np.int16)
            for i in range(len(cameras)):
                sel = source_id[ids] == i
                if sel.any():
                    predicted[sel] = pixels[i][projections[i][1][ids[sel]]]
            # The target image is consulted only after source selection and colour transfer.
            observed = pixels[j][target_pixels[ids]].astype(np.int16)
            errors = np.abs(predicted - observed)
            rows.append(dict(camera=target["name"], alpha=alpha, pixels=int(size[0]*size[1]),
                             anchors=int(target_visible.sum()), supported=len(ids),
                             abs_error_sum=int(errors.sum()), channels=3*len(ids),
                             rgb_mae=float(errors.mean()) if len(ids) else None))
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--private-root", type=Path)
    cli.add_argument("--example", type=Path, default=ROOT/"data/synthetic")
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    if args.private_root:
        points, cameras = load_private(args.private_root)
    else:
        cameras = read_json(args.example/"cameras.json")
        points = np.load(args.example/"points.npy", allow_pickle=False)
        for c in cameras:
            c["image"] = args.example/c["image"]
    rows = evaluate(points, cameras)
    data = json.dumps(rows, indent=2, allow_nan=False)
    if args.output:
        args.output.write_text(data+"\n", encoding="utf-8")
    else:
        print(data)


if __name__ == "__main__":
    main()
