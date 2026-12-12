"""Evaluate stitched, deduplicated original-image predictions."""
import argparse,json,csv,collections
import numpy as np
from pathlib import Path
from shapely.geometry import box,Polygon
CLASSES=['bottle','cup','paper','other_waste','bag']
def overlap(a,b):
 if not a.intersects(b):return 0.
 n=a.intersection(b).area;return n/max(1e-12,a.area+b.area-n)
def poly(p,task):
 q=Polygon(p).convex_hull
 return box(*q.bounds) if task=='hbb' else q
def stats(records,ids):
 th=np.arange(10)*.05+.5;rows=[];matrix=np.zeros((6,6),int)
 for c,name in enumerate(CLASSES):
  total=sum(sum(k==c for k,_ in records[i][0]) for i in ids)
  preds=sorted([(s,i,p) for i in ids for k,s,p in records[i][1] if k==c],key=lambda a:-a[0])
  used=collections.defaultdict(set);tp=np.zeros((len(preds),10));scores=np.array([s for s,_,_ in preds]);ap=[]
  for j,(s,i,p) in enumerate(preds):
   matches=sorted([(overlap(p,q),k) for k,(a,q) in enumerate(records[i][0]) if a==c],reverse=True)
   for a,t in enumerate(th):
    match=next((k for ov,k in matches if ov+1e-12>=t and k not in used[i,a]),None)
    if match is not None:tp[j,a]=1;used[i,a].add(match)
  for a in range(10):
   cum=tp[:,a].cumsum();rec=cum/max(total,1);prec=cum/np.arange(1,len(preds)+1);env=np.maximum.accumulate(prec[::-1])[::-1]
   ap.append(np.mean(np.r_[env,0][np.searchsorted(rec,np.linspace(0,1,101))]) if total else None)
  cut=scores>=.25;n=int(tp[cut,0].sum());rows.append(dict(label=name,objects=total,TP=n,FP=int(cut.sum())-n,FN=total-n,precision=n/max(1,int(cut.sum())),recall=n/total if total else None,ap50=ap[0],ap75=ap[5],ap50_95=float(np.mean(ap)) if total else None))
 for i in ids:
  truth,pred=records[i];used=set()
  for pc,s,p in pred:
   if s<.25:continue
   mx,j=max(((overlap(p,g),j) for j,(_,g) in enumerate(truth) if j not in used),default=(0,None))
   if mx>=.5:used.add(j);matrix[pc,truth[j][0]]+=1
   else:matrix[pc,5]+=1
  for j,(tc,_) in enumerate(truth):
   if j not in used:matrix[5,tc]+=1
 valid=[r for r in rows if r['objects']]
 return dict(images=len(ids),per_class=rows,macro={k:float(np.mean([r[k] for r in valid])) if valid else None for k in ['precision','recall','ap50','ap75','ap50_95']},confusion_pred_by_true=matrix.tolist())


if __name__=="__main__":
 p=argparse.ArgumentParser(description="Score a JSON dictionary keyed by image ID. Supply each split image including empty lists. Entries: class_id, score, points (polygon corners in original pixels). Supply stitched, class-wise NMS-filtered boxes at candidate confidence >=0.001.")
 p.add_argument("predictions",type=Path);p.add_argument("--split",required=True,choices=["SS-02","SS-03","CH-02","CH-03"]+[f"CS5-F{i}-{k}" for i in range(1,6) for k in ("val","test")]);p.add_argument("--task",required=True,choices=["hbb","obb"])
 args=p.parse_args();root=Path(__file__).resolve().parent
 images=list(csv.DictReader((root/"image_splits.csv").open(encoding="utf-8-sig")))
 truth=json.loads((root/"annotations.json").read_text());pred=json.loads(args.predictions.read_text())
 if args.split.startswith("CS5-"):
  _,f,phase=args.split.split("-")
  fold_rows=list(csv.DictReader((root/"cs5_splits.csv").open(encoding="utf-8-sig")))
  ids=[r["image_id"] for r in fold_rows if r["CS5_fold"+f[1:]]==phase]
 else:
  ids=[r["image_id"] for r in images if args.split in (r["ss"],r["ch"])]
 if set(ids)!=set(pred):p.error("Prediction image roster must equal split")
 # Preserve input image order for equal scores; use stable confidence sorting.
 ids=list(pred)
 for entries in pred.values():
  for row in entries:
   if row["class_id"] not in range(5) or not 0<=row["score"]<=1: p.error("Invalid class or confidence")
   coords=np.asarray(row["points"],dtype=float)
   if not (coords.shape==(4,2) or (coords.shape==(5,2) and np.array_equal(coords[0],coords[-1]))) or not np.isfinite(coords).all():p.error("Expected four finite vertices")
 records={}
 for key in ids:
  gt=[(o["class_id"],box(*o["hbb"][0],*o["hbb"][1]) if args.task=="hbb" else poly(o["obb"],"obb")) for o in truth[key]]
  boxes=sorted([(o["class_id"],o["score"],poly(o["points"],args.task)) for o in pred[key] if o["score"]>=.001],key=lambda q:-q[1])
  records[key]=(gt,boxes)
 result=stats(records,ids)
 totals={k:sum(row[k] for row in result["per_class"]) for k in ("objects","TP","FP","FN")}
 totals["precision"]=totals["TP"]/max(1,totals["TP"]+totals["FP"])
 totals["recall"]=totals["TP"]/totals["objects"] if totals["objects"] else None
 totals["fp_per_image"]=totals["FP"]/len(ids)
 result.update(micro=totals,split=args.split,task=args.task)
 print(json.dumps(result,indent=2))
