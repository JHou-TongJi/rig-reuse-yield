"""Render paired synthetic mounts and test a sparse visibility proxy against ray-traced truth.

Coordinate axes are camera right, down and forward. All lengths are metres.
No road images or measured target-vehicle poses enter this experiment.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from heldout_rgb import project

W, H = 320, 180
FOCAL = 235.
SOURCE = {"centre":[0.,0.,0.], "yaw_deg":0., "focal_px":FOCAL}
TARGETS = {
    "identity":SOURCE,
    "translation":{"centre":[0.45,-0.30,0.10],"yaw_deg":0.,"focal_px":FOCAL},
    "translation_yaw":{"centre":[0.45,-0.30,0.10],"yaw_deg":8.,"focal_px":FOCAL},
    "translation_yaw_lens":{"centre":[0.45,-0.30,0.10],"yaw_deg":8.,"focal_px":1.05*FOCAL},
}
# Parallel textured planes (depth, horizontal bounds, vertical bounds), nearest first.
PLANES = [(3.6,-1.25,-0.35,-1.15,1.5),(5.4,0.5,1.6,-1.4,1.1),
          (8.5,-4.1,-1.8,-2.3,1.8),(15.,-100.,100.,-100.,100.)]


def camera(spec):
    a=np.deg2rad(spec["yaw_deg"])
    world_from_camera=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
    centre=np.asarray(spec["centre"])
    pose=np.eye(4)
    pose[:3,:3]=world_from_camera.T
    pose[:3,3]=-world_from_camera.T @ centre
    f=spec["focal_px"]
    return dict(pose=pose,K=[f,0,(W-1)/2,0,f,(H-1)/2,0,0,1],distortion=[0]*5,width=W,height=H)


def intersect(origin,directions):
    distance=np.full(len(directions),np.inf)
    for z,x0,x1,y0,y1 in PLANES:
        t=(z-origin[2])/directions[:,2]
        x=origin[0]+t*directions[:,0]
        y=origin[1]+t*directions[:,1]
        hit=(t>0)&(x>=x0)&(x<=x1)&(y>=y0)&(y<=y1)
        distance=np.where(hit,np.minimum(distance,t),distance)
    return distance


def render(spec):
    v,u=np.indices((H,W))
    rays=np.stack([(u.ravel()-(W-1)/2)/spec["focal_px"],(v.ravel()-(H-1)/2)/spec["focal_px"],np.ones(W*H)],axis=1)
    rays=rays @ camera(spec)["pose"][:3,:3]
    centre=np.array(spec["centre"])
    points=centre+intersect(centre,rays)[:,None]*rays
    x,y,z=points.T
    colour=np.stack([115+70*np.sin(2.5*x+.6*z),100+65*np.cos(2*y+.2*z),
                     100+55*np.cos(1.5*(x+y))],axis=-1).astype(np.uint8)
    return points,colour.reshape(H,W,3)


def source_oracle(points):
    # Test the continuous source ray to each target surface point using analytic intersections.
    x,y,z=points.T
    u=FOCAL*x/z+(W-1)/2
    v=FOCAL*y/z+(H-1)/2
    in_frame=(u>=-.5)&(u<W-.5)&(v>=-.5)&(v<H-.5)
    first=intersect(np.zeros(3),points)
    return in_frame & (np.abs(first-1.)<1.e-8)


def generate(output):
    output.mkdir(parents=True,exist_ok=True)
    _,source_rgb=render(SOURCE)
    Image.fromarray(source_rgb).save(output/"source.png")
    config=dict(scene="analytic synthetic fronto-parallel planes",width=W,height=H,
                axes="right, down, forward",units="metres",planes=PLANES,source=SOURCE,targets=TARGETS,
                seed=20261204,anchor_fraction=0.12)
    (output/"calibration_scene.json").write_text(json.dumps(config,indent=2)+"\n")
    rng=np.random.default_rng(config["seed"])
    anchors=np.sort(rng.choice(W*H,size=round(W*H*config["anchor_fraction"]),replace=False))
    np.save(output/"target_pixel_indices.npy",anchors)
    rows=[]
    for label,spec in TARGETS.items():
        points,rgb=render(spec)
        Image.fromarray(rgb).save(output/(label+".png"))
        exact=source_oracle(points)
        Image.fromarray(exact.reshape(H,W).astype(np.uint8)*255).save(output/(label+"_visible.png"))
        # The target-side range samples include only target-visible returns. An occluder
        # outside the target frustum can therefore be missing from the sparse proxy.
        sampled=points[anchors]
        np.save(output/(label+"_returns.npy"),sampled.astype(np.float32))
        pred,pixels,_=project(sampled,camera(SOURCE),(W,H))
        for alpha in (1.,1.25):
            allowed=spec["focal_px"]<=alpha*FOCAL
            truth=exact[anchors] & allowed
            accepted=pred & allowed
            warped=source_rgb.reshape(-1,3)[pixels[accepted]].astype(np.int16)
            observed=rgb.reshape(-1,3)[anchors[accepted]].astype(np.int16)
            rows.append(dict(target=label,alpha=alpha,anchors=len(anchors),
                             dense_direct_fraction=float(exact.mean()) if allowed else 0.,
                             oracle_count=int(truth.sum()),estimated_count=int(accepted.sum()),
                             false_positive=int((accepted & ~truth).sum()),
                             false_negative=int((~accepted & truth).sum()),
                             rgb_mae=float(np.abs(warped-observed).mean()) if accepted.any() else None))
    (output/"summary.json").write_text(json.dumps(rows,indent=2)+"\n")
    return rows


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    generate(p.parse_args().output)
