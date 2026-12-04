"""Recompute the measured R2 comparison and the virtual design control from operator inputs."""
import argparse
import itertools
import json
import os
from pathlib import Path
import sys

import numpy as np
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = ROOT / "tools/analysis"
sys.path.insert(0, str(ANALYSIS))
import reuse


def normalized_ranks(values):
    ranks = rankdata(np.round(values, 12), axis=-1)
    ranks -= ranks.mean(axis=-1, keepdims=True)
    return ranks / np.linalg.norm(ranks, axis=-1, keepdims=True)


def association(x, y):
    x, y = np.asarray(x), np.asarray(y)
    ranks = normalized_ranks(x)
    rho = float(ranks @ normalized_ranks(y))
    null = normalized_ranks(list(itertools.permutations(y))) @ ranks
    return dict(pearson=float(np.corrcoef(x,y)[0,1]), rho=rho,
                p=float(np.mean(np.abs(null) >= abs(rho)-1e-12)))


def comparison(points, cameras, source, target, measured, settings):
    fx = np.array([c["fx"] for c in cameras])
    visible = np.array([reuse.surface_mask(points,c,T,**settings) for c,T in zip(cameras,source)])
    full, excluded = [], []
    for j,(c,T) in enumerate(zip(cameras,target)):
        mask = reuse.surface_mask(points,c,T,**settings)
        allowed = fx >= fx[j]
        full.append(float(visible[allowed][:,mask].any(axis=0).mean()))
        allowed[j] = False
        excluded.append(float(visible[allowed][:,mask].any(axis=0).mean()))
    error = np.array(full)-measured
    return dict(settings=settings,full=full,excluded=excluded,mean=float(np.mean(full)),
                mae=float(np.abs(error).mean()),bias=float(error.mean()),**association(full,measured))


def compute(path):
    import geom
    geom.PAPER = str(path)
    cameras = geom.load_source_rig()
    points = geom.load_cloud()
    poses = geom.load_rig_transforms()
    names = geom.CAM_ORDER
    historical, targets = zip(*(poses[n] for n in names))
    report_path = path / "04_生成结果/generated_images/L4-SE/current_rig/current_rig_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8-sig"))["report"]
    H = np.asarray(report["T_L_R_view"])
    aligned = geom.aligned_source_poses(cameras, H)
    rows = {r["camera"]:r for r in report["rows"]}
    measured = np.array([rows[n]["coverage"] for n in names])
    settings = [(480,270,2,.05,.40),(480,270,2,.03,.25),(480,270,2,.08,.60),
                (480,270,1,.05,.40),(480,270,3,.05,.40),(320,180,2,.05,.40),(640,360,2,.05,.40)]
    result = dict(names=names, measured=measured.tolist(),constant_mae=float(abs(measured-measured.mean()).mean()))
    for key,src in (("R2",aligned),("V",historical)):
        result[key] = []
        for nx,ny,dil,tol,floor in settings:
            v = comparison(points,cameras,src,targets,measured,dict(nx=nx,ny=ny,dil=dil,tol=tol,floor=floor))
            result[key].append(v)
    primary=np.array(result["R2"][0]["full"])
    idx=np.random.default_rng(7).integers(0,7,(20000,7))
    idx=idx[(np.diff(np.sort(idx,axis=1),axis=1)!=0).sum(axis=1)>=2]
    boot=np.sum(normalized_ranks(primary[idx])*normalized_ranks(measured[idx]),axis=1)
    result["rank_ci"]=np.percentile(boot,[2.5,97.5]).tolist()
    result["bootstrap_kept"]=len(idx)
    from sys import path as search_path
    search_path.insert(0,str(ROOT))
    from rigreuse.rig import load
    from rigreuse.lacing import all_shares
    rig=load()
    shares=all_shares(rig.yaw,rig.hfov)
    guard=[rows[n]["rig_multiview_guard"]["accepted_components"]/rows[n]["rig_multiview_guard"]["candidate_components"] for n in names]
    cand=[rows[n]["candidate_coverage"]["rig_multiview_raw"] for n in names]
    result["guard_rate"]=guard
    result["candidate_rate"]=cand
    result["share_vs_guard"]=association(shares,guard)
    result["excluded_vs_candidates"]=association(result["R2"][0]["excluded"],cand)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    a.output.write_text(json.dumps(compute(a.private_root),indent=2)+"\n",encoding="utf-8")
