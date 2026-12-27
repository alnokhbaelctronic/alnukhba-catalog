"""Publishes the brand logos (brand-logos/<slug>.png in the repository) next to the catalogue.

The logos are made by hand-checked files, not read from the shop (the shop has none): see
tools/make_logos.py. Here we only copy the ones that match a brand of the catalogue to v1/brands/ and tell the
app where each is, so a brand without a file simply has no "logo" and the app shows its initial letter.
"""
from __future__ import annotations

import hashlib
import os
import shutil
from typing import Any, Dict, List, Optional

try:
    from brands import brand_slug
    import logo_tool
except ImportError:  # imported as a package (crawler.brand_logos)
    from crawler.brands import brand_slug
    from crawler import logo_tool

DEFAULT_LOGO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "brand-logos")


def publish_logos(
    out_dir: str, brand_list: List[Dict[str, Any]], public_base: str, logo_dir: Optional[str] = None,
) -> int:
    """Adds "logo" (absolute URL or None) and "logo_dark" (True when the logo must sit on a dark card) to every
    brand of `brand_list`, and copies the PNG files to <out_dir>/v1/brands/. Returns how many brands have a logo.
    A damaged file is skipped (the brand then has no logo) rather than stopping the whole refresh."""
    logo_dir = logo_dir or DEFAULT_LOGO_DIR
    public_base = (public_base or "").rstrip("/")
    target = os.path.join(out_dir, "v1", "brands")
    found = 0
    for b in brand_list:
        b["logo"] = None
        b["logo_dark"] = False
        if not public_base:
            continue
        slug = brand_slug(b["name"])
        src = os.path.join(logo_dir, f"{slug}.png")
        if not slug or not os.path.isfile(src):
            continue
        if logo_tool.check_logo_file(src):
            continue
        with open(src, "rb") as fh:
            data = fh.read()
        os.makedirs(target, exist_ok=True)
        shutil.copyfile(src, os.path.join(target, f"{slug}.png"))
        # the short hash makes the app fetch a logo again when it is replaced (same file name)
        b["logo"] = f"{public_base}/v1/brands/{slug}.png?v={hashlib.md5(data).hexdigest()[:8]}"
        b["logo_dark"] = logo_tool.needs_dark_card(data)
        found += 1
    return found
