#!/usr/bin/env python
"""
Maps original TACO categories to our 10-class taxonomy and writes a new COCO JSON.
Uses both exact-name mapping (lowercased) and keyword rules as fallback.
"""
import argparse, json, os, re
from collections import defaultdict
import yaml

TARGET_CLASSES = [
    "bottle","can","cup","plastic_bag","wrapper",
    "paper","cardboard","metal","glass","other_litter"
]

# ---- Exact map (all keys are lowercase!) ----
EXACT_MAP = {
    # from your frequency list (lowercased)
    "cigarette": "other_litter",
    "unlabeled litter": "other_litter",
    "plastic film": "plastic_bag",
    "clear plastic bottle": "bottle",
    "other plastic": "other_litter",
    "other plastic wrapper": "wrapper",
    "drink can": "can",
    "plastic bottle cap": "wrapper",
    "plastic straw": "wrapper",
    "broken glass": "glass",
    "styrofoam piece": "wrapper",
    "glass bottle": "glass",
    "disposable plastic cup": "cup",
    "pop tab": "metal",
    "other carton": "cardboard",
    "normal paper": "paper",
    "metal bottle cap": "metal",
    "plastic lid": "wrapper",
    "paper cup": "cup",
    "corrugated carton": "cardboard",
    "aluminium foil": "metal",
    "aluminum foil": "metal",
    "single-use carrier bag": "plastic_bag",
    "other plastic bottle": "bottle",
    "drink carton": "cardboard",
    "tissues": "paper",
    "crisp packet": "wrapper",
    "disposable food container": "cup",
    "plastic utensils": "wrapper",
    "food can": "can",
    "garbage bag": "plastic_bag",
    "meal carton": "cardboard",
    "rope & strings": "other_litter",
    "paper bag": "paper",
    "scrap metal": "metal",
    "foam food container": "cup",
    "foam cup": "cup",
    "magazine paper": "paper",
    "wrapping paper": "paper",
    "egg carton": "cardboard",
    "aerosol": "metal",
    "metal lid": "metal",
    "spread tub": "wrapper",
    "food waste": "other_litter",
    "squeezable tube": "wrapper",
    "shoe": "other_litter",
    "glass cup": "glass",
    "glass jar": "glass",
    "aluminium blister pack": "metal",
    "other plastic container": "wrapper",
    "toilet tube": "cardboard",
    "six pack rings": "wrapper",
    "paper straw": "paper",
    "plastic glooves": "wrapper",
    "tupperware": "wrapper",
    "polypropylene bag": "plastic_bag",
    "pizza box": "cardboard",
    "battery": "other_litter",
    "other plastic cup": "cup",

    # basics (also lowercased)
    "plastic bottle": "bottle",
    "jar": "glass",
    "can": "can",
    "cup": "cup",
    "disposable cup": "cup",
    "coffee cup": "cup",
    "paper": "paper",
    "napkin": "paper",
    "cardboard": "cardboard",
}

# ---- Keyword fallback (first match wins) ----
KEYWORD_RULES = [
    (re.compile(r"\b(glass|jar|bottle)\b"),           "glass"),     # specific glass first
    (re.compile(r"\bbottle\b"),                       "bottle"),
    (re.compile(r"\b(can|tin)\b"),                    "can"),
    (re.compile(r"\b(cup|container)\b"),              "cup"),       # food container -> cup bucket
    (re.compile(r"\b(bag|film|sachet|packet|polypropylene)\b"), "plastic_bag"),
    (re.compile(r"\b(wrapper|straw|utensil|lid|cap|ring|tub)\b"), "wrapper"),
    (re.compile(r"\b(carton|corrugated|tetra|pizza box|toilet tube)\b"), "cardboard"),
    (re.compile(r"\b(paper|napkin|tissue|magazine|wrapping)\b"),  "paper"),
    (re.compile(r"\b(aluminium|aluminum|foil|metal|aerosol|tab)\b"), "metal"),
    (re.compile(r"\b(styrofoam|foam)\b"),             "wrapper"),
]

def map_name(orig_name: str) -> str:
    n = orig_name.strip().lower()
    if n in EXACT_MAP:
        return EXACT_MAP[n]
    for pat, target in KEYWORD_RULES:
        if pat.search(n):
            return target
    return "other_litter"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-json", required=True, help="TACO annotations.json path")
    ap.add_argument("--images-root", required=True, help="Folder with images/")
    ap.add_argument("--classes", required=True, help="configs/classes.yaml (must include TARGET_CLASSES)")
    ap.add_argument("--out", required=True, help="Output merged COCO JSON")
    args = ap.parse_args()

    target_names = yaml.safe_load(open(args.classes))["names"]
    # sanity check
    missing = [c for c in TARGET_CLASSES if c not in target_names]
    if missing:
        raise SystemExit(f"Your classes.yaml is missing: {missing}")

    name2id = {n: i for i, n in enumerate(target_names)}
    coco = json.load(open(args.input_json))
    id2name = {c["id"]: c["name"] for c in coco["categories"]}

    new_anns, keep_img_ids, counts = [], set(), defaultdict(int)
    for ann in coco["annotations"]:
        orig = id2name.get(ann["category_id"], "other_litter")
        merged = map_name(orig)
        a = dict(ann)
        a["category_id"] = name2id[merged]
        new_anns.append(a)
        keep_img_ids.add(ann["image_id"])
        counts[merged] += 1

    new_imgs = [im for im in coco["images"] if im["id"] in keep_img_ids]
    new_cats = [{"id": i, "name": n} for i, n in enumerate(target_names)]
    out = {"images": new_imgs, "annotations": new_anns, "categories": new_cats}

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    json.dump(out, open(args.out, "w"))
    print(">> Wrote", args.out)
    print(">> Category counts:", dict(counts))

if __name__ == "__main__":
    main()
