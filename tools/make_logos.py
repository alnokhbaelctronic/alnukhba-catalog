#!/usr/bin/env python3
"""Builds the brand logos the app shows (brand-logos/<slug>.png) from the original files in brand-logos/source/.

    pip install pillow cairosvg
    python tools/make_logos.py                      # rebuild every logo
    python tools/make_logos.py ugreen anker         # rebuild only these
    python tools/make_logos.py --import-simple-icons node_modules/simple-icons   # one-off: copy the
                                                    # open-licence (CC0) icons of well-known brands into source/

To ADD or REPLACE a logo: put the original (PNG, JPG, WebP or SVG) in brand-logos/source/ named after the
brand in lower case with dashes (green-lion.png, tp-link.svg), then run this script and commit both folders.
The hourly refresh publishes every brand-logos/<slug>.png that matches a brand of the catalogue; brands
without a file are shown with their initial letter.

A logo must have a transparent background, or a plain white or plain black one (it is removed).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "crawler"))
import logo_tool  # noqa: E402
from brands import brand_slug  # noqa: E402

SOURCE_DIR = os.path.join(ROOT, "brand-logos", "source")
OUT_DIR = os.path.join(ROOT, "brand-logos")

# Brand (as the catalogue spells it) -> icon name in the simple-icons package (CC0 licence).
SIMPLE_ICONS = {
    "Apple": "apple", "Samsung": "samsung", "HP": "hp", "PlayStation": "playstation", "JBL": "jbl",
    "Lenovo": "lenovo", "ASUS": "asus", "Honor": "honor", "TP-Link": "tplink", "Intel": "intel",
    "MSI": "msi", "Huawei": "huawei", "Epson": "epson", "Xiaomi": "xiaomi", "DJI": "dji", "Acer": "acer",
    "LG": "lg", "Beats": "beats", "Fujifilm": "fujifilm", "Sony": "sony", "AMD": "amd",
    "Cooler Master": "coolermaster", "DeepCool": "deepcool", "Dell": "dell", "Kaspersky": "kaspersky",
    "Meta": "meta", "Motorola": "motorola", "NVIDIA": "nvidia", "NZXT": "nzxt", "Razer": "razer",
    "Seagate": "seagate",
}
# A logo that comes in white, or in a colour too pale to read on white, is painted in the app's black.
PAINT_CARBON = {"sony", "apple", "honor", "asus", "dji", "nzxt"}
# Per logo: keep only part of the original (x0, y0, x1, y1 as fractions of the picture): drops a tag line.
OPTIONS = {
    "anker": {"crop": (0.0, 0.0, 1.0, 0.575)},
    "lenyes": {"crop": (0.0, 0.0, 1.0, 0.70)},
}


def import_simple_icons(package_dir: str) -> int:
    meta = json.load(open(os.path.join(package_dir, "data", "simple-icons.json"), encoding="utf-8"))
    by_slug = {}
    for e in meta:
        slug = e.get("slug") or "".join(c for c in e["title"].lower() if c.isalnum())
        by_slug[slug] = e
    os.makedirs(SOURCE_DIR, exist_ok=True)
    n = 0
    for brand, icon in SIMPLE_ICONS.items():
        svg_path = os.path.join(package_dir, "icons", f"{icon}.svg")
        if not os.path.exists(svg_path) or icon not in by_slug:
            print(f"  {brand}: icon {icon} not found")
            continue
        colour = "#" + by_slug[icon]["hex"]
        svg = open(svg_path, encoding="utf-8").read().replace("<svg ", f'<svg fill="{colour}" ', 1)
        target = os.path.join(SOURCE_DIR, brand_slug(brand) + ".svg")
        if any(os.path.exists(os.path.join(SOURCE_DIR, brand_slug(brand) + e)) for e in (".png", ".jpg", ".webp")):
            continue  # a hand-made file of the owner wins over the generic icon
        open(target, "w", encoding="utf-8").write(svg)
        n += 1
    print(f"{n} icons copied to {SOURCE_DIR}")
    return 0


def build(only: list) -> int:
    done = failed = 0
    for fname in sorted(os.listdir(SOURCE_DIR)):
        stem, ext = os.path.splitext(fname)
        if ext.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
            continue
        slug = brand_slug(stem)
        if only and slug not in only:
            continue
        opts = OPTIONS.get(slug, {})
        try:
            with open(os.path.join(SOURCE_DIR, fname), "rb") as fh:
                data = fh.read()
            png, kind = logo_tool.make_logo(
                data, fname, crop_fraction=opts.get("crop"),
                recolor_to=logo_tool.CARBON if slug in PAINT_CARBON else None,
            )
        except logo_tool.LogoError as e:
            print(f"  FAILED {fname}: {e}")
            failed += 1
            continue
        with open(os.path.join(OUT_DIR, slug + ".png"), "wb") as fh:
            fh.write(png)
        dark = "dark card" if logo_tool.needs_dark_card(png) else "white card"
        print(f"  {slug:16s} {kind:9s} {len(png) // 1024:3d} KB  {dark}")
        done += 1
    print(f"{done} logos built, {failed} failed")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slugs", nargs="*", help="only these logos (default: all)")
    ap.add_argument("--import-simple-icons", metavar="DIR", help="copy the icons of known brands from the simple-icons package")
    args = ap.parse_args()
    if args.import_simple_icons:
        return import_simple_icons(args.import_simple_icons)
    return build(args.slugs)


if __name__ == "__main__":
    sys.exit(main())
