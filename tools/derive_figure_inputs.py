"""Aggregate the operator export for Figures 1, 10, 22, 23, 24 and 29.

Run with --private-root PATH --output FILE. Only approximate plan offsets,
directional counts and group-level summaries are written to FILE.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/analysis"))
import geom
import reuse


def direction_counts(cameras, rotations):
    bearings = np.deg2rad(np.arange(-180, 180, 0.5))
    rows = []
    for elevation in np.deg2rad(np.arange(-45, 45.01, 0.5)):
        rays = np.column_stack((np.cos(elevation) * np.cos(bearings),
                                np.cos(elevation) * np.sin(bearings),
                                np.full(bearings.size, np.sin(elevation))))
        count = np.zeros(bearings.size, int)
        for c, rot in zip(cameras, rotations):
            x, y, z = (rays @ rot.T).T
            valid = z > 0
            valid &= (c["fx"]*x >= -c["cx"]*z) & (c["fx"]*x < (c["W"]-c["cx"])*z)
            valid &= (c["fy"]*y >= -c["cy"]*z) & (c["fy"]*y < (c["H"]-c["cy"])*z)
            count += valid
        # Run boundaries compress the integer overlap field without retaining camera IDs.
        starts = np.r_[0, np.flatnonzero(np.diff(count)) + 1]
        rows.append(np.column_stack((starts,count[starts])).tolist())
    return rows


def compute(path):
    geom.PAPER = str(path)
    cams = geom.load_source_rig()
    points = geom.load_cloud()
    names = geom.CAM_ORDER
    poses = geom.load_rig_transforms()
    src, targets = zip(*(poses[n] for n in names))
    settings = dict(nx=480, ny=270, dil=2, tol=0.05, floor=0.40)

    centres = np.array([-c["T_Ci_R"][:3,:3].T @ c["T_Ci_R"][:3,3] for c in cams])[:, :2]
    out = dict(camera_order=names, plan_relative_xy_m=np.round(centres-centres.mean(axis=0),1).tolist(),
               directional_runs=direction_counts(cams,[c["T_Ci_R"][:3,:3] for c in cams]))
    masks = np.array([reuse.surface_mask(points,c,T,**settings) for c,T in zip(cams,src)])
    num = len(cams)
    ids = np.arange(num)
    bits = 1 << ids
    mask_ids = bits @ masks.astype(np.int16)
    all_sources = (1 << num) - 1
    fx = np.array([c["fx"] for c in cams])
    band = np.digitize(np.linalg.norm(points[:, :2],axis=1), [5,10,20,40])
    any_pair, strict_pair, histograms, band_rows = [], [], [], []
    for j,(c,T) in enumerate(zip(cams,targets)):
        visible = reuse.surface_mask(points,c,T,**settings)
        hist = np.bincount(mask_ids[visible],minlength=1 << num)
        acceptable = int(np.sum(bits[fx >= fx[j]]))
        histograms.append((hist,acceptable))
        pair = masks[:,visible].mean(axis=1)
        any_pair.append(pair.tolist())
        strict_pair.append(np.where(fx>=fx[j],pair,0).tolist())
        rows=[]
        for b in range(5):
            v=visible & (band==b)
            rows.append([int(v.sum()), int(np.count_nonzero(mask_ids[v] & acceptable)),
                         int(np.count_nonzero(mask_ids[v] & acceptable & ~int(bits[j])))])
        band_rows.append(rows)
    out["pairwise_any_target_by_source"] = any_pair
    out["pairwise_strict_target_by_source"] = strict_pair
    out["range_counts_target_by_band"] = band_rows

    pools=np.arange(1<<num)
    def mean_yield(pool):
        return float(np.mean([hist[(pools & pool & valid)!=0].sum()/hist.sum()
                              for hist,valid in histograms]))
    base=mean_yield(all_sources)
    out["drop_one_source_loss"]=[base-mean_yield(all_sources ^ int(bit)) for bit in bits]
    selected=0
    greedy=[]
    for _ in cams:
        available=[j for j in ids if not selected & int(bits[j])]
        winner=max(available,key=lambda j:mean_yield(selected | int(bits[j])))
        selected |= int(bits[winner])
        greedy.append([names[winner],mean_yield(selected)])
    out["greedy_source_order_and_yield"] = greedy

    yaws=[-20,-10,-5,0,5,10,20]
    scales=[0.8,0.9,1.0,1.05,1.1,1.25]
    joint={str(alpha):[] for alpha in (1.0,1.25)}
    for yaw in yaws:
        angle=np.deg2rad(yaw)
        rot=np.array([[np.cos(angle),-np.sin(angle),0],[np.sin(angle),np.cos(angle),0],[0,0,1]])
        row={key:[] for key in joint}
        for scale in scales:
            scores={key:[] for key in joint}
            for j,(c,T) in enumerate(zip(cams,targets)):
                target=T.copy()
                centre=-T[:3,:3].T@T[:3,3]
                target[:3,:3]=T[:3,:3]@rot.T
                target[:3,3]=-target[:3,:3]@centre
                lens=dict(c,fx=c["fx"]*scale,fy=c["fy"]*scale)
                v=reuse.surface_mask(points,lens,target,**settings)
                counts=np.bincount(mask_ids[v],minlength=1<<num)
                for key in joint:
                    eligible=int(np.sum(bits[(1.0/fx) <= float(key)/lens["fx"]]))
                    scores[key].append(counts[(pools & eligible)!=0].sum()/counts.sum())
            for key in joint:
                row[key].append(float(np.mean(scores[key])))
        for key in joint:
            joint[key].append(row[key])
    out["joint_yaw_focal_V"]=dict(yaw_deg=yaws,focal_scale=scales,mean_yield=joint)
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(compute(args.private_root),separators=(",",":"),allow_nan=False)+"\n",encoding="utf-8")
