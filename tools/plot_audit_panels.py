"""Rebuild manuscript Figures 4, 15, 17 and 18 from distributable inputs."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
BANDS=["mixed_5_10cm","mixed_10_20cm","mixed_20_50cm"]
SHORT=["Back left","Front left","Front right","Back right","Back","Front wide","Front narrow"]


def build(out):
    out.mkdir(parents=True,exist_ok=True)
    audit=json.loads((ROOT/"results/ext_results.json").read_text())
    sources=audit["sources_R2"]
    cases=audit["cases21"]
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.spines.top":False,"axes.spines.right":False})
    def save(fig,n):
        fig.tight_layout()
        fig.savefig(out/f"figure_{n:02d}.png",dpi=240)
        plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(8,3.2))
    for ax,title,vector in zip(axes,["R1   pitch +2°","R2   no rotation"],[[.10,0,.35],audit["rigR2_translation"]]):
        ax.barh(["Forward","Left","Up"],np.array(vector)*100,color=["#23748a","#c68043","#557a55"])
        ax.axvline(0,color="#333",lw=.7)
        ax.set(xlim=(-10,40),xlabel="Target module translation (cm)",title=title)
        ax.invert_yaxis()
    save(fig,4)

    fig,axes=plt.subplots(1,2,figsize=(8,3.7),sharey=True)
    for ax,field,label in zip(axes,["unk_total","dom_ROTATION_DOMINANT_FINITE"],["Unknown pixels","Rotation-dominant finite pixels"]):
        values=[100*r[field] for r in sources]
        ax.barh(SHORT,values,color="#23748a")
        ax.set_xlabel("Share of frame (%)")
        ax.set_title(label)
    axes[0].invert_yaxis()
    save(fig,15)

    fig,axes=plt.subplots(1,2,figsize=(8.6,3.7),sharey=True)
    for ax,k,title in zip(axes,["obs","gen"],["Observed after two-pixel repair","Filled by generation"]):
        m=np.array([[100*next(row[k] for row in cases if row["name"]==s["name"] and row["band"]==b) for b in BANDS] for s in sources])
        im=ax.imshow(m,aspect="auto",cmap="Blues",vmin=m.min(),vmax=m.max())
        for y,x in np.ndindex(m.shape):
            ax.text(x,y,f"{m[y,x]:.1f}",ha="center",va="center",fontsize=8,
                    color="white" if im.norm(m[y,x])>.62 else "black")
        ax.set(xticks=range(3),xticklabels=["5–10","10–20","20–50"],yticks=range(7),yticklabels=SHORT,
               xlabel="Displacement band (cm)",title=title)
    save(fig,17)

    tele=[next(r for r in cases if r["name"]=="CAM_FRONT_NARROW" and r["band"]==b) for b in BANDS]
    fig,axes=plt.subplots(1,2,figsize=(7.7,3.2))
    for ax,k,f,label in zip(axes,["obs","risk"],[lambda x:100*(1-x),lambda x:100*x],["Holes (% of frame)","Vehicle-risk pixels (% of holes)"]):
        ax.bar(["5–10","10–20","20–50"],[f(x[k]) for x in tele],color="#23748a")
        ax.set(ylabel=label,xlabel="Displacement band (cm)")
    save(fig,18)


if __name__=="__main__":
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument("--output",type=Path,default=ROOT/"results/manuscript/figures")
    build(c.parse_args().output)
