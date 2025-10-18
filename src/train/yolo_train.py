#!/usr/bin/env python
"""
YOLO-Seg training wrapper for the Smart Recycling Vision Assistant.

What it does
------------
- Calls the Ultralytics YOLO CLI (or falls back to `python -m ultralytics`)
- Trains a segmentation model on your COCO-style dataset
- Copies the best weights to models/best.pt for the app to load

Usage
-----
python src/train/yolo_train.py --data configs/yolo.yaml --epochs 100
# optional:
#   --model yolov8s-seg.pt  (larger model)
#   --batch 8               (use smaller batch if OOM)
#   --imgsz 640             (image size)
#   --name  taco_yolov8s_seg (run name)
#   --device cpu            (or 'mps' for Apple Silicon, '0' for GPU)
#   --seed  42              (reproducibility)
"""

import argparse
import os
import shutil
import subprocess
import sys

def _run(cmd_list):
    print(">>", " ".join(cmd_list))
    subprocess.check_call(cmd_list)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True, help="Path to YOLO data yaml (e.g., configs/yolo.yaml)")
    p.add_argument("--model", default="yolov8n-seg.pt", help="Pretrained YOLO-Seg checkpoint")
    p.add_argument("--imgsz", type=int, default=640, help="Train image size")
    p.add_argument("--epochs", type=int, default=100)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--name", default="taco_yolov8n_seg", help="Run name under runs/taco/")
    p.add_argument("--device", default="", help="'' (auto), 'cpu', 'mps', or cuda index like '0'")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--workers", type=int, default=2)
    args = p.parse_args()

    # Build the YOLO command (Ultralytics CLI)
    # Prefer the "yolo" CLI if available, else fall back to "python -m ultralytics"
    yolo_cmd = ["yolo"] if shutil.which("yolo") else [sys.executable, "-m", "ultralytics"]

    train_cmd = (
        yolo_cmd
        + [
            "task=segment",
            "mode=train",
            f"model={args.model}",
            f"data={args.data}",
            f"imgsz={args.imgsz}",
            f"epochs={args.epochs}",
            f"batch={args.batch}",
            f"project=runs/taco",
            f"name={args.name}",
            f"seed={args.seed}",
            f"workers={args.workers}",
        ]
        + ([f"device={args.device}"] if args.device else [])
    )

    # Kick off training
    _run(train_cmd)

    # After training, copy best weights to models/best.pt for the app to use
    best_src = os.path.join("runs", "taco", args.name, "weights", "best.pt")
    if not os.path.exists(best_src):
        # Some Ultralytics versions may put weights in a slightly different path;
        # try an alternate location before giving up.
        alt = os.path.join("runs", "segment", "train", "weights", "best.pt")
        best_src = alt if os.path.exists(alt) else best_src

    if os.path.exists(best_src):
        os.makedirs("models", exist_ok=True)
        shutil.copy2(best_src, "models/best.pt")
        print(">> Copied best weights to models/best.pt")
    else:
        print("!! Could not find best.pt after training. Check runs/ folders to locate it.")

if __name__ == "__main__":
    main()