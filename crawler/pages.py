"""Publishes the plain web pages of the store app (pages/ in the repository) next to the catalogue.

Google Play asks for a public address of the privacy policy and of the account-deletion page, so those two
live here and are copied to the root of the published folder (e.g. <public base>/privacy/). Only plain
static files are copied; anything else is ignored and the catalogue itself is never touched.
"""
from __future__ import annotations

import os
import shutil
from typing import List, Optional, Tuple

DEFAULT_PAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pages")
ALLOWED = {".html", ".css", ".png", ".jpg", ".webp", ".svg", ".txt"}
RESERVED = {"v1"}  # the catalogue's own folder: a page can never overwrite it


def publish_pages(out_dir: str, pages_dir: Optional[str] = None) -> Tuple[int, List[str]]:
    """Copies every allowed file of `pages_dir` into `out_dir`, keeping the folders. Returns (files copied,
    problems). A folder named like a reserved one is skipped and reported, never copied over the catalogue."""
    pages_dir = pages_dir or DEFAULT_PAGES_DIR
    problems: List[str] = []
    copied = 0
    if not os.path.isdir(pages_dir):
        return 0, problems
    for root, dirs, files in os.walk(pages_dir):
        dirs.sort()
        rel_root = os.path.relpath(root, pages_dir)
        top = "" if rel_root == "." else rel_root.split(os.sep)[0]
        if top in RESERVED:
            problems.append(f"{top}/: reserved name, skipped")
            dirs[:] = []
            continue
        for name in sorted(files):
            if os.path.splitext(name)[1].lower() not in ALLOWED:
                problems.append(f"{os.path.join(rel_root, name)}: file type not allowed, skipped")
                continue
            src = os.path.join(root, name)
            dst_dir = out_dir if rel_root == "." else os.path.join(out_dir, rel_root)
            os.makedirs(dst_dir, exist_ok=True)
            shutil.copyfile(src, os.path.join(dst_dir, name))
            copied += 1
    return copied, problems
