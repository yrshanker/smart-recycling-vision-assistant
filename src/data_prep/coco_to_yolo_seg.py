#!/usr/bin/env python
"""
Convert COCO instance annotations (with polygon segmentations) into YOLOv8-seg label files.

Label format (one line per object):
  <class_id> <x1> <y1> <x2> <y2> ...  (x,y normalized to [0,1])

Notes:
- We use the FIRST polygon in `segmentation` if multiple exist.
- We skip crowd annotations or annotations without polygons.
- We mirror the image subfolder structure (e.g., batch_*/...) under labels/<split>/.
"""
import argparse, json, os
from collections import defaultdict

def _norm_points(seg, w, h):
    """Normalize flat [x1,y1,x2,y2,...] list to [x1n,y1n,...]."""
    out=[]
    for i in range(0, len(seg), 2):
        x = seg[i]   / w
        y = seg[i+1] / h
        out += [x, y]
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split-json", required=True, help="Path to split COCO JSON (train.json/val.json/test.json)")
    ap.add_argument("--images-root", required=True, help="Root of images (e.g., data/merged_coco/images)")
    ap.add_argument("--labels-root", required=True, help="Root to write labels (e.g., data/merged_coco/labels)")
    args = ap.parse_args()

    coco = json.load(open(args.split_json))
    id2img = {im["id"]: im for im in coco["images"]}
    # categories are already 0..N-1 in our merged file, so we can use as-is
    anns_by_img = defaultdict(list)
    for a in coco["annotations"]:
        anns_by_img[a["image_id"]].append(a)

    # figure split name from file path (train.json -> train)
    split = os.path.splitext(os.path.basename(args.split_json))[0]
    out_root = os.path.join(args.labels_root, split)

    written = 0
    empty = 0
    total = 0

    for img_id, im in id2img.items():
        total += 1
        file_name = im["file_name"]  # e.g., batch_7/abc.jpg
        width, height = im["width"], im["height"]
        rel_no_ext = os.path.splitext(file_name)[0]  # batch_7/abc
        out_path = os.path.join(out_root, rel_no_ext + ".txt")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)

        lines = []
        for ann in anns_by_img.get(img_id, []):
            if ann.get("iscrowd", 0):  # skip crowd
                continue
            seg = ann.get("segmentation")
            if not seg or not isinstance(seg, list) or len(seg) == 0:
                continue
            poly = seg[0]  # use first polygon
            if len(poly) < 6:  # need at least 3 points
                continue
            cls = ann["category_id"]
            pts = _norm_points(poly, width, height)
            # Optional: cap max points (e.g., 1000) if polygons are huge
            line = str(cls) + " " + " ".join(f"{v:.6f}" for v in pts)
            lines.append(line)

        if lines:
            with open(out_path, "w") as f:
                f.write("\n".join(lines))
            written += 1
        else:
            # It's OK for an image to have no labels; YOLO will treat it as background.
            # We can either write an empty file or skip creating it. Both are fine.
            # Here we'll create an empty file to be explicit.
            open(out_path, "w").close()
            empty += 1

    print(f"✅ Done. labels in: {out_root}")
    print(f"Images total: {total}, with labels: {written}, empty: {empty}")

if __name__ == "__main__":
    main()
