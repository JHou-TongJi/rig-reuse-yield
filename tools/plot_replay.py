"""Regenerate manuscript Figures 9, 13, 19 and 20 from the replay records."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parents[1]
data=json.loads((root/"results/replay_geometry.json").read_text())
reference=json.loads((root/"results/results.json").read_text())
out=root/"results/manuscript/figures"
out.mkdir(exist_ok=True,parents=True)
plt.rcParams.update({"font.size":8,"axes.spines.top":False,"axes.spines.right":False,"font.family":"DejaVu Sans"})
names=["Back left","Front left","Front right","Back right","Back","Front wide","Front narrow"]
short=["BL","FL","FR","BR","Back","FW","FN"]
blue,orange,grey="#087db5","#e99a13","#82909a"
def save(fig,no):
    fig.tight_layout(pad=.8)
    fig.savefig(out/f"figure_{no:02}.png",dpi=350)
    plt.close(fig)
fig,ax=plt.subplots(figsize=(6.6,3.35))
x=np.arange(7)
both=data["V"][5]
for offset,values,label,color in [(-.26,both["full"],"All sources, V",blue),(0,both["excluded"],"Corresponding source excluded, V",orange),(.26,[reference["measured"]["R1"][n] for n in data["names"]],"Measured coverage, R1",grey)]:
    bars=ax.bar(x+offset,np.array(values)*100,.25,label=label,color=color)
    ax.bar_label(bars,fmt="%.0f",fontsize=6,padding=1)
ax.set_xticks(x,names,rotation=18,ha="right");ax.set_ylabel("Return yield or pixel coverage (%)")
ax.set_ylim(0,114);ax.legend(loc="lower center",bbox_to_anchor=(.5,1.0),ncol=3,fontsize=6,frameon=False)
save(fig,9)
fig,axes=plt.subplots(1,2,figsize=(6.75,3.0))
for ax,xx,yy,label,xlabel,ylabel,stat in [
    (axes[0],[r["share"] for r in reference["lacing"]],data["guard_rate"],"(a)","Shared directional coverage (%)","Accepted components (%)",data["share_vs_guard"]),
    (axes[1],data["R2"][0]["excluded"],data["candidate_rate"],"(b)","Six-source R2 return yield (%)","Rigid multiview candidate pixels (%)",data["excluded_vs_candidates"])]:
    xx=np.array(xx)*100; yy=np.array(yy)*100
    ax.scatter(xx,yy,s=20,c=blue)
    for n,a,b in zip(short,xx,yy):ax.annotate(n,(a,b),xytext=(-2,5),textcoords="offset points",fontsize=6)
    ax.margins(x=.13,y=.2);ax.set(xlabel=xlabel,ylabel=ylabel);ax.set_title(f"{label}   r = {stat['pearson']:.2f},  ρ = {stat['rho']:.2f}",loc="left",fontsize=8)
save(fig,13)
fig,ax=plt.subplots(figsize=(5,3.4));xx=np.array(data["measured"])*100;yy=np.array(data["R2"][0]["full"])*100
ax.plot([88,100],[88,100],ls="--",lw=.8,c=grey,label="Equal percentages")
ax.scatter(xx,yy,c=blue)
offsets=[(-14,5),(-4,7),(-12,-9),(-13,6),(-13,-10),(5,-8),(-5,8)]
for n,a,b,off in zip(names,xx,yy,offsets):ax.annotate(n,(a,b),xytext=off,textcoords="offset points",fontsize=6)
ax.set(xlim=(88,102),ylim=(88,101),xlabel="Measured R2 pixel coverage (%)",ylabel="R2 full-corpus return yield (%)");ax.legend(loc="lower right",frameon=False)
save(fig,19)
fig,axes=plt.subplots(1,2,figsize=(7.0,3.45),sharey=True)
labels=[]
for k,row in enumerate(data["R2"]):
    q=row["settings"];labels.append(f"{q['nx']}×{q['ny']}, {q['dil']}, {q['tol']:.2f}, {q['floor']:.2f}")
    for ax,value,color in [(axes[0],100*row["mae"],blue),(axes[1],row["rho"],orange)]:
        ax.barh(k,value,color=color,height=.56);ax.annotate(f"{value:.2f}",(value,k),xytext=(3 if value>=0 else -3,0),textcoords="offset points",va="center",ha="left" if value>=0 else "right",fontsize=7)
axes[0].set_yticks(range(7),labels,fontsize=7);axes[0].invert_yaxis()
axes[0].set(xlim=(0,3.85),xlabel="Mean absolute error (points)",title="(a) R2 agreement")
axes[1].set(xlim=(-.6,1),xlabel="Spearman correlation",title="(b) Camera ranking");axes[1].axvline(0,lw=.6,c=grey)
save(fig,20)
