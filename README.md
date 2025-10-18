# Smart Recycling Vision Assistant (TACO edition)

A waste/litter **instance detection/segmentation** assistant built on the **TACO** dataset.  
Trains a YOLO-Seg baseline, evaluates with COCO metrics, and serves a Streamlit demo with disposal guidance.

## Quickstart
```bash
# (install deps in your existing/active environment)
pip install -r requirements.txt

# (1) download/prepare data
python src/data_prep/download_taco.py --official --out data/taco_official
python src/data_prep/merge_taxonomy.py \
  --input-json data/taco_official/annotations.json \
  --images-root data/taco_official/images \
  --classes configs/classes.yaml \
  --out data/merged_coco/merged.json
python src/data_prep/coco_splits.py \
  --coco-json data/merged_coco/merged.json \
  --images-root data/taco_official/images \
  --out-root data/merged_coco --val 0.15 --test 0.15 --seed 42

# (2) train YOLO-Seg
python src/train/yolo_train.py --data configs/yolo.yaml --epochs 100

# (3) evaluate & visualize
python src/eval/coco_eval.py --data configs/yolo.yaml --weights models/best.pt

# (4) run app
streamlit run src/app/streamlit_app.py
