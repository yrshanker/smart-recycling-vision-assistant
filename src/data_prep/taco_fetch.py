#!/usr/bin/env python
"""
Robust TACO image fetcher:
- Reads COCO annotations.json
- Downloads from flickr_url / flickr_640_url
- Verifies bytes open as an image; skips bad links
- Resumes if the file already exists
"""
import argparse, json, os, time
from urllib.parse import urlparse
import requests
from PIL import Image
from io import BytesIO

def is_image_response(resp):
    ct = resp.headers.get("Content-Type","").lower()
    return ("image" in ct) and resp.status_code == 200

def fetch(url, timeout=20, max_retries=3, sleep=1.0):
    last_exc = None
    for _ in range(max_retries):
        try:
            r = requests.get(url, timeout=timeout, stream=True)
            if is_image_response(r):
                data = r.content
                # Verify it is an actual image
                try:
                    Image.open(BytesIO(data)).verify()
                    return data
                except Exception:
                    pass
            time.sleep(sleep)
        except Exception as e:
            last_exc = e
            time.sleep(sleep)
    raise last_exc or RuntimeError(f"Failed to fetch {url}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--annotations", required=True, help="Path to TACO annotations.json")
    ap.add_argument("--out", required=True, help="Output folder for images/")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)

    with open(args.annotations, "r") as f:
        coco = json.load(f)

    images = coco.get("images", [])
    ok, bad = 0, 0
    for i, im in enumerate(images, 1):
        fn = im.get("file_name")
        url = im.get("flickr_url") or im.get("flickr_640_url") or im.get("url")
        if not url or not fn:
            bad += 1
            continue

        out_path = os.path.join(args.out, fn)
        if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
            ok += 1
            if i % 100 == 0:
                print(f"[resume] {i}/{len(images)}: {ok} ok, {bad} bad")
            continue

        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        try:
            data = fetch(url)
            with open(out_path, "wb") as w:
                w.write(data)
            ok += 1
        except Exception:
            bad += 1

        if i % 100 == 0:
            print(f"{i}/{len(images)} downloaded — {ok} ok, {bad} bad")

    print(f"✅ Done. OK: {ok}, Skipped/Bad: {bad}. Saved to {args.out}")

if __name__ == "__main__":
    main()
