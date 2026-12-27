"""Publishes the slides of the app's home screen (banners/banners.json + banners/<id>.webp) next to the catalogue.

The slides are made by hand (tools/make_slides.py draws the pictures) and edited in banners/banners.json: title,
short promotional line, where the slide leads and whether it is shown. Here the list is CHECKED and copied to
v1/banners.json / v1/banners/<id>.webp with full addresses, which is the file the app reads. A slide with a
problem is left out (and reported) instead of stopping the hourly refresh, and when no slide is good the app keeps
showing the six slides that ship with it.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

DEFAULT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banners")

MAX_SLIDES = 6            # the app shows at most six
MAX_TITLE = 32            # characters; the title is written in large letters on a small card
MAX_SUBTITLE = 60
MIN_WIDTH = 1000          # pixels; the card is shown about 3x sharp on a phone
ASPECT = 1.9              # width / height of the card in the app
ASPECT_TOLERANCE = 0.06
MAX_BYTES = 400 * 1024    # a slide is loaded over mobile data
MAX_BRANDS = 12
ACTIONS = ("category", "filter", "brand", "search", "product", "url")


def _as_int(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def check_action(action: Any) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """The cleaned action, or (None, reason). A slide may have no action at all (it is then only a picture)."""
    if action is None or action == {}:
        return None, None
    if not isinstance(action, dict):
        return None, "the action must be an object"
    kind = action.get("type")
    if kind not in ACTIONS:
        return None, f"unknown action type {kind!r} (use one of {', '.join(ACTIONS)})"
    if kind == "category":
        cid = _as_int(action.get("category"))
        return ({"type": kind, "category": cid}, None) if cid else (None, "category needs the category number")
    if kind == "filter":
        cid = _as_int(action.get("category"))
        brands = action.get("brands") or []
        if not isinstance(brands, list) or not all(isinstance(b, str) and b.strip() for b in brands):
            return None, "brands must be a list of brand names"
        brands = [b.strip() for b in brands][:MAX_BRANDS]
        if not cid and not brands:
            return None, "filter needs a category and/or brands"
        out: Dict[str, Any] = {"type": kind}
        if cid:
            out["category"] = cid
        if brands:
            out["brands"] = brands
        return out, None
    if kind == "brand":
        name = str(action.get("brand") or "").strip()
        return ({"type": kind, "brand": name}, None) if name else (None, "brand needs the brand name")
    if kind == "search":
        query = str(action.get("query") or "").strip()
        return ({"type": kind, "query": query}, None) if query else (None, "search needs the words to search for")
    if kind == "product":
        pid = _as_int(action.get("product"))
        return ({"type": kind, "product": pid}, None) if pid else (None, "product needs the product number")
    url = str(action.get("url") or "").strip()
    return ({"type": kind, "url": url}, None) if url.startswith("https://") else (None, "url must start with https://")


def check_picture(data: bytes) -> Optional[str]:
    """None when the file is a usable slide picture, else a short reason."""
    if len(data) > MAX_BYTES:
        return f"the picture is {len(data) // 1024} KB, more than {MAX_BYTES // 1024} KB"
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception as e:
        return f"the file cannot be read as a picture: {e}"
    w, h = im.size
    if w < MIN_WIDTH:
        return f"the picture is {w} px wide, at least {MIN_WIDTH} are needed"
    if abs(w / h - ASPECT) > ASPECT_TOLERANCE:
        return f"the picture is {w}x{h}; the slide shape is {ASPECT}:1 (for example 1520x800)"
    return None


def load_slides(banner_dir: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    """The slides of banners.json that are switched on and fine, and the list of problems found."""
    problems: List[str] = []
    path = os.path.join(banner_dir, "banners.json")
    try:
        with open(path, encoding="utf-8") as fh:
            spec = json.load(fh)
    except FileNotFoundError:
        return [], []
    except Exception as e:
        return [], [f"banners.json cannot be read: {e}"]
    raw = spec.get("slides") if isinstance(spec, dict) else None
    if not isinstance(raw, list):
        return [], ["banners.json needs a list called \"slides\""]

    slides: List[Dict[str, Any]] = []
    seen = set()
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict) or item.get("active") is False:
            continue
        sid = str(item.get("id") or "").strip()
        label = f"slide {index} ({sid or 'no id'})"
        if not sid or not all(c.isalnum() or c in "-_" for c in sid) or sid in seen:
            problems.append(f"{label}: the id must be unique and use only letters, digits, - and _")
            continue
        title = str(item.get("title") or "").strip()
        subtitle = str(item.get("subtitle") or "").strip()
        if not title:
            problems.append(f"{label}: the title is empty")
            continue
        if len(title) > MAX_TITLE or len(subtitle) > MAX_SUBTITLE:
            problems.append(f"{label}: the words are too long (title up to {MAX_TITLE}, line up to {MAX_SUBTITLE} characters)")
            continue
        action, why = check_action(item.get("action"))
        if why:
            problems.append(f"{label}: {why}")
            continue
        picture = os.path.join(banner_dir, f"{sid}.webp")
        if not os.path.isfile(picture):
            problems.append(f"{label}: the picture banners/{sid}.webp is missing")
            continue
        with open(picture, "rb") as fh:
            data = fh.read()
        why = check_picture(data)
        if why:
            problems.append(f"{label}: {why}")
            continue
        seen.add(sid)
        slide: Dict[str, Any] = {"id": sid, "title": title, "subtitle": subtitle, "_file": picture, "_data": data}
        if action:
            slide["action"] = action
        slides.append(slide)
        if len(slides) == MAX_SLIDES:
            break
    return slides, problems


def publish_banners(out_dir: str, public_base: str, banner_dir: Optional[str] = None) -> Tuple[int, List[str]]:
    """Writes <out_dir>/v1/banners.json and copies the pictures to <out_dir>/v1/banners/.
    Returns (how many slides were published, the problems found). Without a public address nothing is written."""
    banner_dir = banner_dir or DEFAULT_DIR
    public_base = (public_base or "").rstrip("/")
    slides, problems = load_slides(banner_dir)
    if not public_base or not slides:
        return 0, problems

    target = os.path.join(out_dir, "v1", "banners")
    os.makedirs(target, exist_ok=True)
    published = []
    for s in slides:
        shutil.copyfile(s["_file"], os.path.join(target, f"{s['id']}.webp"))
        # the short hash makes the app fetch a picture again when it is replaced (same file name)
        version = hashlib.md5(s["_data"]).hexdigest()[:8]
        item: Dict[str, Any] = {
            "id": s["id"],
            "title": s["title"],
            "subtitle": s["subtitle"],
            "image": f"{public_base}/v1/banners/{s['id']}.webp?v={version}",
        }
        if "action" in s:
            item["action"] = s["action"]
        published.append(item)
    with open(os.path.join(out_dir, "v1", "banners.json"), "w", encoding="utf-8") as fh:
        json.dump({"slides": published}, fh, ensure_ascii=False, indent=1)
    return len(published), problems
