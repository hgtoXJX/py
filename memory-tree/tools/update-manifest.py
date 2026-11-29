#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 images/manifest.json —— 纯静态部署（GitHub Pages / Netlify 等）时，
页面没有 /api/photos，会改读这个清单来加载照片。

用法:  python tools/update-manifest.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, "images")
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".avif"}


def natural_key(name):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def main():
    names = []
    if os.path.isdir(IMG_DIR):
        names = [n for n in os.listdir(IMG_DIR) if os.path.splitext(n)[1].lower() in EXTS]
    names.sort(key=natural_key)
    data = ["./images/" + n for n in names]
    out = os.path.join(IMG_DIR, "manifest.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("写入 %s（%d 张）" % (out, len(data)))


if __name__ == "__main__":
    main()