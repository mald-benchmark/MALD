"""Run with Python 3.10+ in the extracted MALD v1.0 folder. No dependencies."""
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

base = Path(__file__).resolve().parent

def require(ok, message):
    if not ok:
        raise ValueError(message)

def read(name):
    with (base / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))

def main():
    hashes = {}
    for row in (base / "SHA256SUMS.txt").read_text("utf-8").splitlines():
        val, name = row.split("  ", 1)
        require(name not in hashes and (base / name).resolve().is_relative_to(base), name)
        hashes[name] = val
        digest = hashlib.sha256((base / name).read_bytes()).hexdigest()
        require(val == digest, "SHA-256 mismatch " + name)
    ims = read("image_splits.csv")
    gt = json.loads((base / "annotations.json").read_text("utf-8"))
    roster = {r["image_id"]:r for r in ims}
    require(len(ims) == len(gt) == 562 and set(gt) == set(roster), "Image IDs")
    paths = {"images/" + k + ".jpg" for k in gt}
    require(paths == {k for k in hashes if k.startswith("images/")}, "Image list")
    require(paths == {p.relative_to(base).as_posix() for p in (base / "images").glob("*.jpg")}, "Image folder")
    for key, expected in [("ss", (450,56,56)), ("ch", (323,51,188))]:
        counts = Counter(r[key] for r in ims)
        require(counts == {key.upper()+"-0"+str(i):v for i,v in enumerate(expected,1)}, key)
    sets = read("cs5_splits.csv")
    require(len(sets) == len(gt) and {r["image_id"] for r in sets} == set(gt), "CS-5 IDs")
    for r in sets:
        require(r["site"] == roster[r["image_id"]]["site"], "CS-5 site mismatch")
        require(sum(r[f"CS5_fold{i}"]=="test" for i in range(1,6))==1, "CS-5 coverage")
    for i in range(1,6):
        sites = defaultdict(set)
        for r in sets:
            sites[r[f"CS5_fold{i}"]].add(r["site"])
        require([len(sites[k]) for k in ("train","val","test")]==[9,3,3] and
                len(set.union(*sites.values())) == 15, "CS-5 site assignment")
    masks = defaultdict(list)
    for rec in read("privacy_masks.csv"):
        k = rec["image_id"]
        x,y,r,b = (int(rec[c]) for c in ("x1","y1","x2","y2"))
        require(0 <= x < r <= int(roster[k]["width"]) and 0 <= y < b <= int(roster[k]["height"]), k)
        masks[k].append((x,y,r,b))
    objs = read("objects.csv")
    cls = {(r["image_id"],int(r["object_id"])):int(r["class_id"]) for r in objs}
    require(len(objs) == len(cls) == 6114, "Object list")
    instances = 0
    for k, entries in gt.items():
        require(hashes["images/"+k+".jpg"] == roster[k]["sha256"], k)
        for obj in entries:
            require(cls.pop((k,obj["object_id"]))==obj["class_id"] in range(5), "Object ID "+k)
            require(len(obj["hbb"])==2 and len(obj["obb"])==4, "Box shape "+k)
            xs,ys = zip(*(obj["hbb"]+obj["obb"]))
            require(all(map(math.isfinite, xs+ys)), "Coordinates "+k)
            for x,y,r,b in masks.get(k, []):
                require(max(xs)<=x or min(xs)>=r or max(ys)<=y or min(ys)>=b, "Mask overlaps target "+k)
            instances += 1
    require(not cls and instances==6114, "Annotation totals")
    print(f"Verified {len(hashes)} checksums, {len(ims)} images, {instances} objects and all splits.")
    print(f"Privacy masks on {len(masks)} images. No overlap with annotated targets.")

if __name__=="__main__":
    main()
