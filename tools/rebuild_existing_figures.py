"""Redraw 21 manuscript figures from public geometry and aggregate records.

Run: python tools/rebuild_existing_figures.py --output-dir rebuilt
The output is a new rendering of the plotted quantities, not a copy of the
manuscript PNGs. Use tools/plot_replay.py for Figures 9, 13, 19 and 20.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle, Wedge
import numpy as np
from scipy.special import ndtr

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def load(file):
    return json.loads((RESULTS / file).read_text(encoding="utf-8"))


R = load("results.json")
E = load("ext_results.json")
B = load("robust_results.json")
D = load("figure_inputs/virtual_plot_totals.json")
NAMES = [r["name"] for r in R["rig"]]
LABELS = [name.replace("CAM_", "").replace("_", " ").title() for name in NAMES]
SHORT = ["BL", "FL", "FR", "BR", "B", "FW", "FN"]
AZ = np.array([r["yaw"] for r in R["rig"]])
FOV = np.array([r["hfov"] for r in R["rig"]])
CAM = np.arange(len(NAMES))
BLUE, ORANGE = "#0073a8", "#c85f08"
COLORS = ["#0073a8","#e6a800","#00866a","#c2600a","#b45d9a","#60acd6","#323232"]


def panels(n=1, size=(8.0,3.3)):
    return plt.subplots(1,n,figsize=size,layout="constrained")


def sector_counts(bearings, az=AZ, fov=FOV):
    return np.sum(np.abs((bearings[:,None]-az+180)%360-180) <= fov/2,axis=1)


def figure_1():
    fig,ax=panels(size=(7,4.4))
    xy=np.array(D["plan_relative_xy_m"])
    for i,((x,y),az,width) in enumerate(zip(xy,AZ,FOV)):
        col=plt.cm.tab10(i)
        ax.add_patch(Wedge((x,y),9.5,az-width/2,az+width/2,facecolor=col,alpha=.12))
        ray=np.array([np.cos(np.deg2rad(az)),np.sin(np.deg2rad(az))])
        dx,dy=9.5*ray
        ax.plot([x,x+dx],[y,y+dy],lw=.8,color=col)
        ax.scatter(x,y,color=col,s=13)
        ax.annotate(LABELS[i],(x+dx,y+dy),xytext=(0,10 if i==5 else -8 if i==6 else 2),
                    textcoords="offset points",ha="center",fontsize=7)
    # Body footprint is illustrative. It is not a measured vehicle dimension.
    ax.add_patch(Rectangle((-2,-1),4,2,fill=False,color=".35",linestyle="--"))
    ax.set(xlabel="Relative vehicle x (m, forward)",ylabel="Relative y (m, left)",
           aspect="equal",xlim=(-13,14),ylim=(-11,11))
    return fig


def figure_2():
    fig,ax=panels()
    b=np.arange(0,360,.05)
    counts=sector_counts(b)
    ax.fill_between(b,-.6,6.6,where=counts==1,color=".9",label="One camera only")
    for j in CAM:
        ax.fill_between(b,j-.24,j+.24,where=(np.abs((b-AZ[j]+180)%360-180)<=FOV[j]/2),
                        color=plt.cm.tab10(j))
        ax.scatter(AZ[j],j,color="k",marker="|",s=80)
    ax.set(xlim=(0,360),xlabel="Azimuth (°)",yticks=CAM,yticklabels=LABELS)
    ax.legend(loc="upper left",bbox_to_anchor=(1.01,1))
    return fig


def figure_3():
    fig,aa=plt.subplots(2,2,figsize=(8,5.5),layout="constrained")
    a,b,c,d=aa.flat
    cdf=E["lidar_range_cdf"]
    a.plot(cdf["r"],100*np.array(cdf["cdf"]))
    a.set(xlim=(0,80),xlabel="Planar range (m)",ylabel="Cumulative returns (%)")
    h=np.array(E["lidar"]["az_hist_lt20"])
    upper=1.1*np.partition(h,-3)[-3]
    b.bar(np.arange(len(h)),np.minimum(h,upper),width=1)
    for x in np.where(h>upper)[0]:
        b.annotate(f"{h[x]:,}",(x,upper),xytext=(3,2),textcoords="offset points",fontsize=7)
    for x in np.flatnonzero(h==0):
        b.axvspan(x-.5,x+.5,color="#f4c5a1",lw=0)
    b.set(xlim=(0,360),xlabel="Azimuth (°)",ylabel="Returns below 20 m per degree")
    for ax,field,unit in ((c,"per_mpx_native","Mpx"),(d,"per_sr","sr")):
        ax.barh(CAM,[s[field]/1000 for s in E["lidar_support"]])
        ax.set(yticks=CAM,yticklabels=LABELS,xlabel=f"Thousands of returns per {unit}")
        ax.invert_yaxis()
    return fig


def figure_5():
    fig,ax=panels(size=(9,2.5))
    ax.axis("off")
    stages=[("Calibration","Focal length, field of view,\nmounting direction"),
            ("Directional overlap","Eq. (2)\nShared azimuth"),
            ("Optical eligibility","Eq. (6)\nEligible sources"),
            ("Return yield","Eq. (4)\nVisible LiDAR returns"),
            ("Design screening","Yaw, height and\nfocal-length intervals")]
    for i,(title,body) in enumerate(stages):
        x=.10+i*.20
        ax.text(x,.53,title+"\n\n"+body,ha="center",va="center",fontsize=8,
                bbox=dict(boxstyle="round,pad=.6",fc="#ecf4f8" if i<3 else "#fcf1df",ec=".45"))
        if i<4:
            ax.annotate("",xy=(x+.122,.53),xytext=(x+.080,.53),arrowprops=dict(arrowstyle="->"))
    ax.text(.70,.12,"Reprojection audit and held-out images provide checks on the sampled result.",
            ha="center",fontsize=8)
    return fig


def figure_6():
    fig,(a,b)=panels(2)
    for label,az,fov in (("Studied rig",AZ,FOV),("Uniform ring",CAM*(360/7),np.full(7,FOV.mean()))):
        edges=np.unique(np.r_[0,360,(az-fov/2)%360,(az+fov/2)%360])
        widths=np.diff(edges)
        c=sector_counts(edges[:-1]+widths/2,az,fov)
        a.plot(CAM+1,[widths[c>=k].sum() for k in CAM+1],"-o",label=label)
    a.set(xlabel="Minimum number of cameras",ylabel="Azimuth covered (°)",xticks=CAM+1)
    a.legend()
    vals=[100*l["share"] for l in R["lacing"]]
    b.barh(CAM,vals,color=[BLUE]*6+[ORANGE]); b.axvline(np.mean(vals),ls="--",color=".4")
    b.set(yticks=CAM,yticklabels=LABELS,xlabel="Shared azimuth (%)"); b.invert_yaxis()
    return fig


def figure_7():
    fig,axes=panels(2)
    mc=B["mc"]
    for ax,x,y,xtext,ytext,sx,sy in (
        (axes[0],"pred_uniform","mean","Uniform-ring prediction","Exact mean share",
         2*(R["redundancy_factor"]-1)/R["redundancy_factor"],R["lacing_mean"]),
        (axes[1],"irr","spread","Relative gap irregularity","Max–min share",
         B["measured_irregularity"],R["lacing_spread"])):
        ax.scatter([r[x] for r in mc],[r[y] for r in mc],s=4,alpha=.22)
        ax.scatter(sx,sy,color=ORANGE,marker="*",s=100,label="Studied rig")
        ax.set(xlabel=xtext,ylabel=ytext); ax.legend()
    axes[0].plot([0,1],[0,1],"k--",lw=.7)
    return fig


def figure_8():
    fig,(a,b)=panels(2)
    shares=np.linspace(0,1,101)
    rho=shares/(2-shares)
    for n in range(4,13):
        w=360*(1+rho)/n
        a.plot(shares,w/1920,label=f"{n}")
        b.plot(rho,w)
    b.scatter(R["mean_fov"]*7/360-1,R["mean_fov"],color=ORANGE,marker="*",s=90)
    a.set(xlabel="Union share of neighbours",ylabel="Angular interval (°/pixel)")
    b.set(xlabel="Lacing factor",ylabel="Horizontal field of view (°)")
    a.legend(title="Cameras",ncol=3,fontsize=7)
    return fig


def figure_10():
    fig,(a,b)=panels(2)
    field=np.zeros((181,720),int)
    for j,runs in enumerate(D["directional_runs"]):
        for (lo,val),(hi,_) in zip(runs,runs[1:]+[[720,0]]):
            field[j,lo:hi]=val
    im=a.imshow(field,origin="lower",extent=(-180,180,-45.25,45.25),aspect="auto",
                cmap=ListedColormap(["#f5f5f5","#a6cfe3","#488cbb","#003d70"]),vmin=-.5,vmax=3.5)
    fig.colorbar(im,ax=a,ticks=[0,1,2,3],label="Number of cameras")
    elev=np.arange(-45,45.01,.5)
    for k in (1,2):
        b.plot(100*np.mean(field>=k,axis=1),elev,label=f"≥ {k}")
    a.set(xlabel="Azimuth (°)",ylabel="Elevation (°)")
    b.set(xlabel="Azimuth covered (%)",ylabel="Elevation (°)"); b.legend()
    for ax in (a,b):
        for v in (-15,15): ax.axhline(v,color=".5",ls="--",lw=.8)
    return fig


def mounting_draws(errors):
    """Return the uncovered-arc flag, worst and mean shares for every yaw draw."""
    az=AZ+errors
    edges=np.sort(np.column_stack(((az-FOV/2)%360,(az+FOV/2)%360)),axis=1)
    length=np.diff(np.column_stack((edges,edges[:,0]+360)),axis=1)
    mid=(edges+length/2)%360
    inside=np.abs((mid[:,:,None]-az[:,None,:]+180)%360-180)<=FOV/2
    count=inside.sum(axis=2)
    sole=inside & (count[:,:,None]==1)
    share=1-(sole*length[:,:,None]).sum(axis=1)/FOV
    return (count==0).any(axis=1),share.min(axis=1),share.mean(axis=1)


def figure_11():
    fig,(a,b)=panels(2)
    # Simulate the three replay levels before the other levels, using the exact archived seed/order.
    levels=[.25,.5,1,1.5,2,3,5]
    rng=np.random.default_rng(2041)
    hole,worst,mean,low,high=[],[],[],[],[]
    archived=load("angular_check.json")["mounting"]
    by_level={}
    for level in (.5,1.,2.,.25,1.5,3.,5.):
        h,w,m=mounting_draws(rng.normal(0,level,(20000,7)))
        record=archived.get(str(level))
        if record and np.count_nonzero(h) != record["holes"]:
            raise ValueError(f"Simulated hole count differs from archive at {level} degrees")
        by_level[level]=(h,w,m)
    for level in levels:
        h,w,m=by_level[level]
        hole.append(100*h.mean())
        worst.append(100*w.mean()); mean.append(100*m.mean())
        lo,hi=np.percentile(w,[5,95]); low.append(lo); high.append(hi)
    s=np.linspace(.01,3.2,250)
    a.plot(s,100*(1-ndtr(1.29/(np.sqrt(2)*s))*ndtr(1.66/(np.sqrt(2)*s))),label="Two-seam formula")
    a.scatter(levels[:-1],hole[:-1],s=18,color=ORANGE,label="20,000 draws")
    a.set(xlabel="Mount yaw error, SD (°)",ylabel="Probability of uncovered arc (%)"); a.legend()
    b.fill_between(levels,100*np.array(low),100*np.array(high),alpha=.2,label="Worst share, 5–95%")
    b.plot(levels,worst,"-o",label="Worst share, mean"); b.plot(levels,mean,"-s",label="Ring mean")
    b.set(xlabel="Mount yaw error, SD (°)",ylabel="Shared azimuth (%)"); b.legend(fontsize=7)
    return fig


def figure_12():
    fig,a=panels()
    rows=E["sources_R2"]
    current=100*np.array([r["current_acc"] for r in rows])
    total=100*np.array([r["coverage"] for r in rows])
    a.barh(CAM,current,color=BLUE,label="Current")
    a.barh(CAM,total-current,left=current,color="#319c76",label="Added geometry")
    a.barh(CAM,100-total,left=total,color=".8",label="Unknown")
    for i in CAM:
        a.text(104,i,f"{total[i]-current[i]:.1f}",ha="center",va="center",fontsize=7)
        a.text(114,i,f"{100-total[i]:.1f}",ha="center",va="center",fontsize=7)
    a.text(104,-.8,"Added",ha="center",fontsize=7)
    a.text(114,-.8,"Unknown",ha="center",fontsize=7)
    a.set(yticks=CAM,yticklabels=LABELS,xlim=(0,120),xticks=np.arange(0,101,20),
          xlabel="Share of target image (%)",ylim=(6.55,-1.1))
    a.legend(ncol=3,fontsize=7,loc="upper center",bbox_to_anchor=(.44,1.15))
    return fig


def figure_14():
    fig,(a,b)=panels(2)
    rows=E["sources_R2"]
    bottom=np.zeros(7)
    for key in ["NO_OBSERVATION","RASTER_SUPPORT_REJECTED","MULTIVIEW_REJECTED",
                "TEMPORAL_REJECTED","MANIFOLD_REJECTED","CURRENT_REJECTED","OTHER_UNKNOWN"]:
        v=np.array([r["unk_"+key] for r in rows])*100
        if np.any(v):
            a.bar(CAM,v,bottom=bottom,label=key.lower().replace("_"," ")); bottom+=v
    a.set(xticks=CAM,xticklabels=SHORT,ylabel="Unknown pixels (% of image)"); a.legend(fontsize=6)
    theta=[r["theta"] for r in R["rig"]]
    for k,marker,label in [("ROTATION_DOMINANT_FINITE","o","Rotation-dominant"),("VISUAL_ONLY_UNKNOWN","s","Visual only")]:
        b.scatter(theta,[100*r["dom_"+k] for r in rows],marker=marker,label=label)
    b.set(xscale="log",xlabel="Field-averaged angular interval (°/pixel)",ylabel="Target image (%)"); b.legend()
    return fig


def figure_16():
    fig,(a,b)=panels(2)
    for j,name in enumerate(NAMES):
        p=[r for r in E["cases21"] if r["name"]==name]
        a.plot([r["parallax_px"] for r in p],[100*(1-r["obs"]) for r in p],"-o",color=COLORS[j],label=SHORT[j])
    f=E["disocclusion_fit"]
    x=np.array([r["parallax_px"] for r in E["cases21"]])
    xx=np.geomspace(x.min(),x.max(),100)
    a.plot(xx,100*np.exp(f["log_k"])*xx**f["exponent"],"k--",label="Pooled fit")
    a.set(xscale="log",yscale="log",xlabel="Parallax at median depth (pixels)",ylabel="Hole fraction (%)"); a.legend(fontsize=6,ncol=2)
    b.bar(CAM,[E["disocclusion_slopes"][n] for n in NAMES],color=COLORS); b.axhline(1,ls="--",color=".4")
    b.set(xticks=CAM,xticklabels=SHORT,ylabel="Log–log slope")
    return fig


def figure_21():
    fig,(a,b)=panels(2)
    for j,n in enumerate(NAMES):
        if n in E["series80"]:
            a.plot(np.arange(1,81),100*np.array(E["series80"][n]["v"]),color=COLORS[j],label=SHORT[j])
    t=E["temporal20"]
    a.plot([r["frame"] for r in t],[100*r["recon"] for r in t],ls="--",color=COLORS[0],label="BL (R1, 24–43)")
    a.set(xlabel="Key frame",ylabel="Geometry coverage (%)"); a.legend(ncol=2,fontsize=6)
    for i,r in enumerate(E["series80_stats"]):
        b.plot(100*np.array([r["ci_lo"],r["ci_hi"]]),[i,i],color=BLUE,lw=2)
        b.scatter(100*r["mean"],i,color=BLUE)
        b.scatter(100*r["min"],i,marker="|",color=ORANGE)
    b.set(yticks=range(len(E["series80_stats"])),yticklabels=[r["name"].replace("CAM_","") for r in E["series80_stats"]],
          xlabel="Mean and 95% interval; orange tick = minimum (%)")
    return fig


def figure_22():
    fig,axes=panels(2,size=(8.5,4))
    for ax,key,title in zip(axes,["any","strict"],["Any resolution","Strict optical gate"]):
        vals=100*np.array(D["pairwise_"+key+"_target_by_source"]).T
        # The broad diagonal describes same-name support; plot it separately from the cross-camera scale.
        off=np.ma.masked_array(vals,mask=np.eye(7,dtype=bool)); ax.set_facecolor("#e3e3e3")
        im=ax.imshow(off,cmap="Blues",vmin=0,vmax=60)
        for i,j in np.ndindex(vals.shape):
            if vals[i,j]>.049:
                ax.text(j,i,f"{vals[i,j]:.0f}" if vals[i,j]>=10 else f"{vals[i,j]:.1f}",
                        ha="center",va="center",fontsize=7,color="white" if i!=j and vals[i,j]>38 else "black")
        ax.set(xticks=CAM,xticklabels=SHORT,yticks=CAM,yticklabels=SHORT,xlabel="Target",ylabel="Source",title=title)
    fig.colorbar(im,ax=axes,label="Target-visible returns (%)")
    return fig


def figure_23():
    fig,(a,b)=panels(2)
    a.barh(CAM,100*np.array(D["drop_one_source_loss"]),color=COLORS)
    a.set(yticks=CAM,yticklabels=LABELS,xlabel="Mean yield lost (percentage points)"); a.invert_yaxis()
    g=D["greedy_source_order_and_yield"]
    ys=np.array([r[1] for r in g])*100
    b.plot(CAM+1,ys,"-o")
    for j,(name,value) in enumerate(g):
        b.annotate(SHORT[NAMES.index(name)],(j+1,100*value),xytext=(-2,7),textcoords="offset points",fontsize=7)
    b.set(xticks=CAM+1,xlabel="Number of source cameras",ylabel="Greedy-pool mean yield (%)",ylim=(0,109))
    return fig


def figure_24():
    fig,axes=panels(2)
    data=np.asarray(D["range_counts_target_by_band"])
    for ax,col,title in zip(axes,(1,2),("Full corpus","Same-name source excluded")):
        for j in CAM:
            n=data[j,:,0]
            y=np.divide(100*data[j,:,col],n,out=np.full(len(n),np.nan),where=n>=50)
            ax.plot(range(5),y,"-o",color=COLORS[j],label=SHORT[j])
        ax.set(xticks=range(5),xticklabels=["0–5","5–10","10–20","20–40",">40"],
               xlabel="Planar range (m)",ylabel="Return yield (%)",title=title)
    axes[0].legend(fontsize=6,ncol=2)
    return fig


def figure_25():
    fig,axes=panels(3,size=(9,3.2))
    sweeps=load("respec_results.json")
    for ax,key,abscissa,label in zip(axes,["yaw","focal","height"],["deg","k","dh"],
                                     ["Yaw change (°)","Focal multiplier","Height change (m)"]):
        block=sweeps[key]
        for j,n in enumerate(NAMES):
            ax.plot(block[abscissa],[100*r["Y"] for r in block["cams"][n]],"-o",ms=2,color=COLORS[j],label=SHORT[j])
        ax.set(xlabel=label,ylim=(0,103))
    axes[0].set_ylabel("Return yield (%)");axes[0].legend(fontsize=6,ncol=2)
    return fig


def figure_26():
    fig,a=panels(size=(6,3.4))
    cliff=B["cliff"]
    for (key,curves),linestyle in zip(cliff["alpha"].items(),["-","--","-.",":"]):
        a.plot(cliff["k"],100*np.mean([curves[n] for n in NAMES],axis=0),linestyle=linestyle,marker="o",ms=3,label=f"α = {key}")
    a.set(xlabel="Target focal multiplier",ylabel="Mean return yield (%)");a.legend()
    return fig


def figure_27():
    fig,(a,b)=panels(2)
    layouts=load("relace_bounded.json")
    for radius,az,color in [(1,AZ,".5"),(.67,layouts["20"]["az"],BLUE)]:
        for centre,width in zip(az,FOV):
            a.add_patch(Wedge((0,0),radius,centre-width/2,centre+width/2,width=.26,alpha=.38,color=color))
    a.set(aspect="equal",xlim=(-1.1,1.1),ylim=(-1.1,1.1),title="Original (outer) and ±20° layout");a.axis("off")
    for j,(label,values) in enumerate([("Original",B["relace"]["share_orig"])]+[(f"±{k}°",v["share"]) for k,v in layouts.items()]):
        b.bar(CAM+(j-1.5)*.2,100*np.array(values),width=.19,label=label)
    b.set(xticks=CAM,xticklabels=SHORT,ylabel="Shared azimuth (%)"); b.legend(ncol=2,fontsize=6)
    return fig


def figure_28():
    fig,axes=panels(3,size=(9,3.7))
    rows=load("replay_screen.json")["V"]
    colors={"SERVABLE":"#40a98b","MARGINAL":"#ecb448","ORPHANED":"#d57752"}
    for ax,key,origin,label in zip(axes,["yaw","strict_focal","height"],[0,1,0],
                                   ["Yaw change (°)","Focal multiplier − 1","Height change (m)"]):
        for j,r in enumerate(rows):
            lo,hi=r[key]["interval"]
            ax.barh(j,hi-lo,left=lo-origin,color=colors[r["verdict"]],height=.5)
        ax.axvline(0,color=".35",ls="--");ax.set(yticks=CAM,yticklabels=LABELS if ax is axes[0] else [],xlabel=label)
        ax.invert_yaxis()
    axes[-1].legend([Rectangle((0,0),1,1,color=c) for c in colors.values()],list(colors),
                    loc="upper right",bbox_to_anchor=(1,1.18),ncol=3,fontsize=6)
    return fig


def figure_29():
    fig,axes=panels(2,size=(8,4))
    q=D["joint_yaw_focal_V"]
    for ax,(key,arr) in zip(axes,q["mean_yield"].items()):
        v=100*np.array(arr); im=ax.imshow(v,cmap="viridis",vmin=15,vmax=100,aspect="auto")
        for (i,j),n in np.ndenumerate(v):
            ax.text(j,i,f"{n:.0f}",ha="center",va="center",fontsize=7,color="white" if n<50 else "black")
        ax.set(xticks=np.arange(len(q["focal_scale"])),xticklabels=q["focal_scale"],yticks=np.arange(len(q["yaw_deg"])),
               yticklabels=q["yaw_deg"],xlabel="Focal multiplier",ylabel="Target yaw change (°)",title="α = "+key)
    fig.colorbar(im,ax=axes,label="Mean return yield (%)")
    return fig


FIGURES={i:globals()[f"figure_{i}"] for i in (1,2,3,5,6,7,8,10,11,12,14,16,21,22,23,24,25,26,27,28,29)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=Path("rebuilt_figures"))
    parser.add_argument("--figures",type=int,nargs="+",choices=FIGURES,default=list(FIGURES))
    args=parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"axes.spines.top":False,"axes.spines.right":False})
    for number in args.figures:
        fig=FIGURES[number]()
        if number in (3,6,7,8,10,11,14,16,21,22,23,24,25,27,28,29):
            n=4 if number==3 else 3 if number in (25,28) else 2
            for label,ax in zip("abcd",fig.axes[:n]):
                ax.set_title(f"({label})",loc="left",fontsize=9,pad=5)
        fig.savefig(args.output_dir/f"figure_{number:02d}.png",dpi=275,bbox_inches="tight")
        plt.close(fig)
    print("Rebuilt figures:",", ".join(map(str,args.figures)))
