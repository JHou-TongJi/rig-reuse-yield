"""Calculate all one-lever travel margins for the matched R2 mount and the virtual control."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools/analysis"))
import budget
import geom


def interval(axis,scores,origin,floor):
    idx=axis.index(origin)
    left=right=idx
    while left>0 and scores[left-1]>=floor:
        left-=1
    while right+1<len(axis) and scores[right+1]>=floor:
        right+=1
    def cross(i,j):
        return axis[i]+(axis[j]-axis[i])*(floor-scores[i])/(scores[j]-scores[i])
    return [cross(left,left-1) if left else axis[left],
            cross(right,right+1) if right+1<len(axis) else axis[right]]


def score_design(path):
    geom.PAPER=str(path)
    P=geom.load_cloud()
    cams=geom.load_source_rig()
    names=geom.CAM_ORDER
    extrinsic=geom.load_rig_transforms()
    virtual,target=zip(*(extrinsic[n] for n in names))
    report=path/"04_生成结果/generated_images/L4-SE/current_rig/current_rig_report.json"
    H=np.asarray(json.loads(report.read_text(encoding="utf-8-sig"))["report"]["T_L_R_view"])
    measures=[("yaw",[-60,-45,-30,-20,-10,-5,0,5,10,20,30,45,60],0),
              ("height",[-.4,-.2,0,.2,.4,.6,.8,1,1.5],0),
              ("strict_focal",[.5,.67,.8,.9,1,1.1,1.25,1.5,2,3],1),
              ("relaxed_focal",[.8,.9,1,1.05,1.1,1.2,1.3,1.5,1.75,2,2.5],1)]
    out={}
    for label,source in (("V",virtual),("R2",geom.aligned_source_poses(cams, H))):
        mu,finest=budget.corpus_map(P,cams,source)
        rows=[]
        for j,(c,T) in enumerate(zip(cams,target)):
            row={"camera":names[j]}
            for lever,axis,origin in measures:
                values=[]
                for value in axis:
                    cam=c.copy()
                    pose=T.copy()
                    centre=-T[:3,:3].T@T[:3,3]
                    if lever=="yaw":
                        a=np.deg2rad(value)
                        rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
                        pose[:3,:3]=T[:3,:3]@rot.T
                        pose[:3,3]=-pose[:3,:3]@centre
                    elif lever=="height":
                        centre[2]+=value
                        pose[:3,3]=-pose[:3,:3]@centre
                    else:
                        cam["fx"]*=value
                        cam["fy"]*=value
                    alpha=1.25 if lever=="relaxed_focal" else 1.0
                    values.append(budget.serve(P,cams,source,cam,pose,mu,finest,alpha=alpha)["Y"])
                # The published certificate uses the strict as-built floor for every endpoint.
                # Use that reference for the relaxed focal sweep as well.
                if lever=="relaxed_focal":
                    reference=row["strict_focal"]["scores"][measures[2][1].index(1)]
                else:
                    reference=values[axis.index(origin)]
                bounds=interval(axis,values,origin,.95*reference)
                row[lever]=dict(axis=axis,scores=values,interval=bounds)
            other=sum(x["fx"]>=c["fx"] for x in cams)>1
            passed=(min(map(abs,row["yaw"]["interval"]))>=10 and min(map(abs,row["height"]["interval"]))>=.20 and row["relaxed_focal"]["interval"][1]>=1.05)
            row["verdict"]="ORPHANED" if not other else ("SERVABLE" if passed else "MARGINAL")
            rows.append(row)
        out[label]=rows
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    args.output.write_text(json.dumps(score_design(args.private_root),indent=2)+"\n",encoding="utf-8")
