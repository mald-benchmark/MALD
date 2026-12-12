"""Rebuild appendix tables from public annotations and image assignments."""
from pathlib import Path
from collections import Counter
import json,csv,math
root=Path(__file__).resolve().parent
def rows(name):return list(csv.DictReader((root/name).open(encoding='utf-8-sig')))
def save(name,header,data):
 with (root/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(data)
images=rows('image_splits.csv');annotations=json.loads((root/'annotations.json').read_text())
roster={(r['image_id'],int(r['object_id'])):r for r in rows('objects.csv')}
splits=sorted({r[k] for r in images for k in ['ss','ch']},reverse=False)
a1=[];a2=[];a3=[]
for split in sorted(splits,key=lambda s:(s.startswith('CH'),s)):
 batch=[r for r in images if split in (r['ss'],r['ch'])]
 counts=Counter();sizes=Counter();heights=Counter()
 for im in batch:
  key=im['image_id'];height=int(im['height_m']);heights[height,'images']+=1
  for o in annotations[key]:
   counts[o['class_id']]+=1;heights[height,'instances']+=1
   q=o['obb'];a=abs(sum(x*Y-X*y for (x,y),(X,Y) in zip(q,q[1:]+q[:1])))/2
   (x,y),(X,Y)=o['hbb']
   for typ,area,lo,hi in [('obb',a,24,40),('hbb',abs((X-x)*(Y-y)),32,56)]:
    size='small' if area<lo**2 else 'large' if area>hi**2 else 'medium'
    assert roster[key,o['object_id']][typ+'_size']==size
    sizes[typ,size]+=1
 a1.append([split,len(batch),*[counts[i] for i in range(5)],sum(counts.values())])
 a3.append([split,*[sizes[t,s] for t in ('hbb','obb') for s in ('small','medium','large')]])
 for h in (5,10,15,20,30):a2.append([split,h,heights[h,'images'],heights[h,'instances']])
assert len(roster)==6114 and [r[1] for r in a1]==[450,56,56,323,51,188]
save('A1.csv',['split','images','bottle','cup','paper','other_waste','bag','instances'],a1)
save('A2.csv',['split','height_m','images','instances'],a2)
save('A3.csv',['split','HBB_S','HBB_M','HBB_L','OBB_S','OBB_M','OBB_L'],a3)


folds=rows('cs5_splits.csv')
assert len(folds)==562 and {r['image_id'] for r in folds}==set(annotations)
a4=[]
for i in range(1,6):
 field='CS5_fold'+str(i)
 for site in set(r['site'] for r in folds):
  assert len(set(r[field] for r in folds if r['site']==site))==1
 for part,n in zip(['train','val','test'],[9,3,3]):
  group=[r for r in folds if r[field]==part]
  assert len(set(r['site'] for r in group))==n
  counts=Counter(roster[r['image_id'],obj['object_id']]['hbb_size'] for r in group for obj in annotations[r['image_id']])
  a4.append([i,part,n,len(group),sum(counts.values()),counts['small'],counts['medium'],counts['large']])
assert all(sum(r['CS5_fold'+str(i)]=='test' for i in range(1,6))==1 for r in folds)
save('A4.csv',['fold','split','sites','images','objects','HBB_S','HBB_M','HBB_L'],a4)
