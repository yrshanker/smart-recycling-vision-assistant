#!/usr/bin/env python
"""
Creates train/val/test COCO JSONs and copies images into split folders.
"""
import argparse, json, os, random, shutil

def split(imgs, val, test, seed):
    r = random.Random(seed); L = imgs[:]; r.shuffle(L)
    n = len(L); nv = int(n*val); nt = int(n*test)
    train = set(i["id"] for i in L[nv+nt:])
    val   = set(i["id"] for i in L[:nv])
    test  = set(i["id"] for i in L[nv:nv+nt])
    return train, val, test

def subset(coco, idset):
    return {
        "images": [i for i in coco["images"] if i["id"] in idset],
        "annotations": [a for a in coco["annotations"] if a["image_id"] in idset],
        "categories": coco["categories"],
    }

def copy_imgs(imgs, src_root, dst_root):
    os.makedirs(dst_root, exist_ok=True)
    for im in imgs:
        src = os.path.join(src_root, im["file_name"])
        dst = os.path.join(dst_root, im["file_name"])
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(src):
            shutil.copy2(src, dst)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coco-json", required=True)
    ap.add_argument("--images-root", required=True)
    ap.add_argument("--out-root", required=True)
    ap.add_argument("--val", type=float, default=0.15)
    ap.add_argument("--test", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()

    coco = json.load(open(a.coco_json))
    tr, va, te = split(coco["images"], a.val, a.test, a.seed)

    os.makedirs(a.out_root, exist_ok=True)
    for name, ids in [("train", tr), ("val", va), ("test", te)]:
        js = subset(coco, ids)
        json.dump(js, open(os.path.join(a.out_root, f"{name}.json"), "w"))
        copy_imgs(js["images"], a.images_root, os.path.join(a.out_root, "images", name))
        print(f">> wrote {name}.json and copied {len(js['images'])} images")

if __name__ == "__main__":
    main()
