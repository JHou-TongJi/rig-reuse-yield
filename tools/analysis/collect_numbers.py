"""Collect every number the expanded manuscript cites -> numbers.json"""
import os
import json, csv, os, numpy as np
BASE=os.environ.get("RIGREUSE_WORK", ".")
PAPER=os.environ.get("RIGREUSE_PAPER", "private")
R=json.load(open(f"{BASE}/results.json")); E=json.load(open(f"{BASE}/ext_results.json"))
S=json.load(open(f"{BASE}/respec_results.json")); B=json.load(open(f"{BASE}/robust_results.json"))
ORDER=[r["name"] for r in R["rig"]]
N={}
def rd(p,frame="40"):
    out={}
    for r in csv.DictReader(open(p,encoding="utf-8-sig")):
        if r.get("frame",frame)!=frame: continue
        out.setdefault(r["camera"],r)   # first row = the seven-camera rig audit
    return out
q1=rd(f"{PAPER}/05_评价结果/quality_metrics.csv"); q2=rd(f"{PAPER}/05_评价结果/current_rig_quality_metrics.csv")
N["rigtab"]=[dict(name=n,c1=float(q1[n]["geometry_coverage"]),u1=float(q1[n]["unknown_coverage"]),t1=float(q1[n]["camera_elapsed_s"]),
  c2=float(q2[n]["geometry_coverage"]),u2=float(q2[n]["unknown_coverage"]),t2=float(q2[n]["elapsed_s"])) for n in ORDER]
for k in ("c1","u1","t1","c2","u2","t2"): N[k+"_mean"]=float(np.mean([r[k] for r in N["rigtab"]]))
# 21 cases by band
cs=E["cases21"]; bands=["mixed_5_10cm","mixed_10_20cm","mixed_20_50cm"]
bt=[]
for b in bands:
    x=[c for c in cs if c["band"]==b]
    obs=np.mean([c["obs"] for c in x]); gen=np.mean([c["gen"] for c in x])
    bt.append(dict(band=b,obs=obs,gate=np.mean([c["gate"] for c in x]),gen=gen,risk=np.mean([c["risk"] for c in x]),
       gate_img=1-obs-gen,locked=int(sum(c["locked"] for c in x)),
       obs_min=min(c["obs"] for c in x),obs_max=max(c["obs"] for c in x),
       par_min=min(c["parallax_px"] for c in x),par_max=max(c["parallax_px"] for c in x)))
N["bands"]=bt
N["cases_all"]=dict(obs=np.mean([c["obs"] for c in cs]),gate=np.mean([c["gate"] for c in cs]),gen=np.mean([c["gen"] for c in cs]),
   risk=np.mean([c["risk"] for c in cs]),obs_worst=min(c["obs"] for c in cs),gate_worst=min(c["gate"] for c in cs),
   gen_worst=max(c["gen"] for c in cs),risk_worst=max(c["risk"] for c in cs))
N["percam21"]=[]
for n in ORDER:
    x=[c for c in cs if c["name"]==n]
    N["percam21"].append(dict(name=n,obs=np.mean([c["obs"] for c in x]),gate=np.mean([c["gate"] for c in x]),gen=np.mean([c["gen"] for c in x]),
      risk=np.mean([c["risk"] for c in x]),worst=min(c["obs"] for c in x),drop=x[0]["obs"]-x[2]["obs"],slope=E["disocclusion_slopes"][n]))
sl=list(E["disocclusion_slopes"].values()); N["slope_mean"]=float(np.mean(sl)); N["slope_min"]=float(min(sl)); N["slope_max"]=float(max(sl))
# temporal20
t=E["temporal20"]; v=np.array([x["recon"] for x in t]); tt=np.array([x["elapsed"] for x in t])
N["t20"]=dict(mean=v.mean(),sd=v.std(ddof=0),min=v.min(),max=v.max(),fmin=int(t[int(v.argmin())]["frame"]),fmax=int(t[int(v.argmax())]["frame"]),
   tmean=tt.mean(),tsd=tt.std(ddof=0),tmin=tt.min(),tmax=tt.max(),**E["temporal20_summary"])
# 80 frames
N["s80"]=E["series80_stats"]; N["s80_offdiag"]=E["series80_corr"]["mean_offdiag"]; N["s80_narrow_worst"]=E["series80_rank_narrow_worst_frac"]
# respec summaries
def Y(sec,key,n,val):
    arr=S[sec][key]; return S[sec]["cams"][n][arr.index(val)]["Y"]
N["yaw"]={n:{str(d):Y("yaw","deg",n,d) for d in S["yaw"]["deg"]} for n in ORDER}
N["focal"]={n:{str(k):S["focal"]["cams"][n][i]["Y"] for i,k in enumerate(S["focal"]["k"])} for n in ORDER}
N["focal_sample"]={n:{str(k):S["focal"]["cams"][n][i]["sample"] for i,k in enumerate(S["focal"]["k"])} for n in ORDER}
N["height"]={n:{str(h):Y("height","dh",n,h) for h in S["height"]["dh"]} for n in ORDER}
rigmean=lambda sec,key,val: float(np.mean([Y(sec,key,n,val) for n in ORDER]))
N["yaw_mean"]={str(d):rigmean("yaw","deg",d) for d in S["yaw"]["deg"]}
N["focal_mean"]={str(k):float(np.mean([N["focal"][n][str(k)] for n in ORDER])) for k in S["focal"]["k"]}
N["height_mean"]={str(h):rigmean("height","dh",h) for h in S["height"]["dh"]}
# half-yield yaw per camera: smallest |dpsi| at which Y < 50% of its own Y(0)
hy={}
for n in ORDER:
    y0=N["yaw"][n]["0"]; best=None
    for d in sorted(S["yaw"]["deg"],key=abs):
        if N["yaw"][n][str(d)]<0.5*y0: best=abs(d); break
    hy[n]=best
N["yaw_half"]=hy
cl=B["cliff"]; N["cliff"]={a:{str(k):float(np.mean([cl["alpha"][a][n][i] for n in ORDER])) for i,k in enumerate(cl["k"])} for a in cl["alpha"]}
N["sens"]=B["sensitivity"]; N["boot"]=B["bootstrap"]; N["relace"]=B["relace"]; N["relace_b"]=B["relace_bounded"]
N["mc"]=B["mc_summary"]; N["irr"]=B["measured_irregularity"]; N["uniform_same"]=B["uniform_same_field"]
N["kvp"]=E["kernel_vs_pipeline"]; N["ovp"]=E["orphan_vs_pipeline"]; N["gvk"]=E["gate_vs_kernel"]
N["disocc"]=E["disocclusion_fit"]; N["sources"]=E["sources_R2"]; N["lidar"]={k:v for k,v in E["lidar"].items() if k!="az_hist_lt20"}
N["lsup"]=E["lidar_support"]; N["holefree"]=E["holefree"]; N["noobs_share"]=E["no_obs_share_of_unknown"]
N["R2_T"]=E["rigR2_translation"]
N["anyres"]=json.load(open(f"{BASE}/anyres.json"))
import csv as _c
N["lineage"]=[dict(cls=r["source_class"],inp=r["input"],exp=r["exports_depth"],se3=r["se3_eligible"],pri=r["priority"],note=r["trust_note"]) for r in _c.DictReader(open(f"{PAPER}/05_评价结果/data_lineage.csv",encoding="utf-8-sig"))]
_vm=list(_c.DictReader(open(f"{PAPER}/04_生成结果/gcr-nvs索引/video_manifest.csv",encoding="utf-8-sig")))
N["video"]=dict(fps=int(_vm[0]["fps"]),frames=int(_vm[0]["frame_count"]),dur=float(_vm[0]["duration_s"]),n=len(_vm))
json.dump(N,open(f"{BASE}/numbers.json","w"),indent=1,default=float)
print("bands",[(b["band"],round(b["obs"]*100,2),round(b["gate"]*100,2),round(b["gen"]*100,2),round(b["risk"]*100,2),round(b["gate_img"]*100,3)) for b in bt])
print("all",{k:round(v*100,2) for k,v in N["cases_all"].items()})
print("rig means c1 %.2f c2 %.2f t1 %.2f t2 %.2f"%(N["c1_mean"]*100,N["c2_mean"]*100,N["t1_mean"],N["t2_mean"]))
print("t20",{k:(round(v,4) if isinstance(v,float) else v) for k,v in N["t20"].items()})
print("yaw_half",hy)
print("yaw_mean",{k:round(v*100,1) for k,v in N["yaw_mean"].items()})
print("focal_mean",{k:round(v*100,1) for k,v in N["focal_mean"].items()})
print("height_mean",{k:round(v*100,1) for k,v in N["height_mean"].items()})
print("cliff",{a:{k:round(v*100,1) for k,v in d.items()} for a,d in N["cliff"].items()})
print("slope mean %.2f [%.2f,%.2f]"%(N["slope_mean"],N["slope_min"],N["slope_max"]))
