"""Draws the artwork of the home-screen slides (banners/<id>.webp) from banners/banners.json.

Run by hand when a slide's picture is added or changed (NOT by the hourly refresh):

    pip install pillow numpy opencv-python-headless
    python tools/make_slides.py            # every slide
    python tools/make_slides.py phones pc  # only these ones

Each slide is a section of the shop (phones, accessories, gaming...). Its artwork is a dark carbon panel with
the brand's neon glow, three cut-out products from DIFFERENT brands and the logos of the brands of that section.
The artwork has NO text on purpose: the title, the short promotional line and the button are written by the app,
so the words can be changed in banners/banners.json without redrawing anything.

Product pictures are the catalogue's own square pictures, copied to banners/source/<product id>.webp.
Logos come from brand-logos/<name>.png.
"""
from __future__ import annotations

import io
import json
import math
import os
import sys
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANNER_DIR = os.path.join(ROOT, "banners")
SOURCE_DIR = os.path.join(BANNER_DIR, "source")
LOGO_DIR = os.path.join(ROOT, "brand-logos")

W, H = 1520, 800          # 1.9 : 1, the shape of the card in the app
CARBON = (13, 13, 13)
NEON = (189, 227, 97)     # the app's neon green #BDE361
WHITE_CHIP = (244, 244, 246)
FLOOR_Y = 712             # the line the products stand on

# Where each role stands: the text of the slide is written by the app on the right-hand side (the app is right-to-left),
# so every product and the brand chips stay in the left 56% of the picture.
ROLES = {
    "hero": {"cx": 430, "base": FLOOR_Y, "max_w": 400, "max_h": 520, "angle": 0, "z": 2},
    "left": {"cx": 135, "base": FLOOR_Y - 14, "max_w": 250, "max_h": 340, "angle": -6, "z": 1},
    "right": {"cx": 715, "base": FLOOR_Y - 14, "max_w": 240, "max_h": 350, "angle": 6, "z": 1},
}


# --------------------------------------------------------------------------------------------- product pictures
def cutout(path: str, threshold: int = 246, holes: bool = False) -> Image.Image:
    """The catalogue picture is a product on a plain white square. Everything white that touches the border is
    background; white parts INSIDE the product stay (they do not touch the border).
    holes=True also removes big areas of PURE white that are closed in by the product itself (the space inside the
    band of a headset): use it only for products that are not white themselves."""
    img = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"cannot read {path}")
    near = (img.min(axis=2) >= threshold).astype(np.uint8)
    _, labels = cv2.connectedComponents(near, connectivity=4)
    edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    background = np.isin(labels, edge[edge != 0]) & (near == 1)
    if holes:
        pure = (img.min(axis=2) >= 252).astype(np.uint8)
        count, plabels, stats, _ = cv2.connectedComponentsWithStats(pure, connectivity=4)
        for k in range(1, count):
            if stats[k, cv2.CC_STAT_AREA] >= 300:
                background |= plabels == k
    alpha = (~background).astype(np.float32)
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    alpha = cv2.erode(alpha, np.ones((3, 3), np.uint8))   # drops the half-white pixels on the outline
    alpha = cv2.GaussianBlur(alpha, (0, 0), 0.8)
    a = alpha[..., None]
    colour = np.clip((img.astype(np.float32) - (1 - a) * 255) / np.maximum(a, 0.25), 0, 255)  # no white fringe
    rgba = np.dstack([colour[..., ::-1], alpha * 255]).astype(np.uint8)
    ys, xs = np.where(rgba[..., 3] > 12)
    if len(ys) == 0:
        raise ValueError(f"{path}: nothing is left after removing the background")
    return Image.fromarray(rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1], "RGBA")


def fit(im: Image.Image, max_w: int, max_h: int) -> Image.Image:
    s = min(max_w / im.width, max_h / im.height)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


# ------------------------------------------------------------------------------------------------- the panel
def radial(size: Tuple[int, int], centre: Tuple[float, float], radius: float, colour: Tuple[int, int, int], strength: float) -> Image.Image:
    """A soft round glow as an RGBA layer."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - centre[0]) ** 2 + (yy - centre[1]) ** 2) / radius
    a = np.clip(1 - d, 0, 1) ** 2 * strength
    layer = np.zeros((h, w, 4), np.uint8)
    layer[..., 0], layer[..., 1], layer[..., 2] = colour
    layer[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(layer, "RGBA")


def background(glow: float) -> Image.Image:
    base = np.zeros((H, W, 3), np.float32)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    base[...] = np.array(CARBON, np.float32)
    base += (np.array([24, 26, 22], np.float32) * (1 - y)[..., None]) * (1 - 0.6 * x)[..., None]  # lighter at the top-left
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    # two neon slanted stripes, like the website's banners
    stripes = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(stripes)
    for x0, width, alpha in ((-40, 74, 235), (96, 34, 90), (176, 14, 70)):
        d.polygon([(x0 + 330, 0), (x0 + 330 + width, 0), (x0 + width, H), (x0, H)], fill=NEON + (alpha,))
    stripes = stripes.filter(ImageFilter.GaussianBlur(0.8))
    im.alpha_composite(stripes)

    im.alpha_composite(radial((W, H), (480, 420), 640, NEON, glow))
    im.alpha_composite(radial((W, H), (470, FLOOR_Y + 6), 330, NEON, glow * 1.5))
    # the right-hand side (where the app writes the words) is kept calm and dark
    veil = np.zeros((H, W, 4), np.uint8)
    veil[..., :3] = CARBON
    veil[..., 3] = (np.clip((np.linspace(0, 1, W) - 0.52) / 0.38, 0, 1) ** 1.3 * 215).astype(np.uint8)[None, :]
    im.alpha_composite(Image.fromarray(veil, "RGBA"))
    return im


def floor_light(im: Image.Image, cx: float) -> None:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - 430, FLOOR_Y - 20, cx + 430, FLOOR_Y + 58], fill=NEON + (70,))
    layer = layer.filter(ImageFilter.GaussianBlur(26))
    im.alpha_composite(layer)
    line = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(line).ellipse([cx - 330, FLOOR_Y + 2, cx + 330, FLOOR_Y + 14], fill=NEON + (120,))
    im.alpha_composite(line.filter(ImageFilter.GaussianBlur(5)))


def place(im: Image.Image, product: Image.Image, role: Dict[str, Any]) -> None:
    p = fit(product, role["max_w"], role["max_h"])
    if role["angle"]:
        p = p.rotate(role["angle"], resample=Image.BICUBIC, expand=True)
    x = round(role["cx"] - p.width / 2)
    y = round(role["base"] - p.height)
    # a soft shadow on the floor and a darker halo under the product
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    alpha = p.getchannel("A").point(lambda v: int(v * 0.6))
    shadow.paste(Image.new("RGBA", p.size, (0, 0, 0, 255)), (x, y + 22), alpha)
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(20)))
    # alpha_composite refuses a layer that sticks out of the picture, so cut off whatever is outside first
    left, top = max(0, -x), max(0, -y)
    right, bottom = min(p.width, W - x), min(p.height, H - y)
    im.alpha_composite(p.crop((left, top, right, bottom)), (x + left, y + top))


# --------------------------------------------------------------------------------------------------- logos
def logo_is_light(png: bytes) -> bool:
    """A pale logo (white, cyan, neon) is shown on a dark chip, any other on a white chip."""
    sys.path.insert(0, os.path.join(ROOT, "crawler"))
    import logo_tool  # type: ignore
    return bool(logo_tool.needs_dark_card(png))


def chips(im: Image.Image, names: List[str]) -> None:
    ch, cw, gap, right, top = 70, 150, 12, 860, 50
    scale = 3
    layer = Image.new("RGBA", (W * scale, (ch + 20) * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x = right
    for name in names:
        path = os.path.join(LOGO_DIR, f"{name}.png")
        if not os.path.isfile(path):
            raise FileNotFoundError(f"brand logo missing: {path}")
        data = open(path, "rb").read()
        dark = logo_is_light(data)
        x0 = x - cw
        fill = (24, 25, 24, 255) if dark else WHITE_CHIP + (255,)
        outline = NEON + (255,) if dark else (255, 255, 255, 255)
        d.rounded_rectangle([x0 * scale, 6 * scale, x * scale, (6 + ch) * scale], radius=ch * scale // 2, fill=fill,
                            outline=outline, width=2 * scale)
        logo = Image.open(io.BytesIO(data)).convert("RGBA")
        box = logo.getbbox()
        if box:
            logo = logo.crop(box)
        logo = fit(logo, (cw - 44) * scale, (ch - 26) * scale)
        layer.alpha_composite(logo, (x0 * scale + (cw * scale - logo.width) // 2, 6 * scale + (ch * scale - logo.height) // 2))
        x = x0 - gap
    layer = layer.resize((W, ch + 20), Image.LANCZOS)
    im.alpha_composite(layer, (0, top - 6))


# --------------------------------------------------------------------------------------------------- slides
def draw_slide(slide: Dict[str, Any]) -> Image.Image:
    art = slide["art"]
    im = background(float(art.get("glow", 0.22)))
    floor_light(im, 470)
    items = []
    holes = {spec["id"]: bool(spec.get("holes")) for spec in art["products"]}
    for spec in art["products"]:
        role = dict(ROLES[spec.get("role", "hero")])
        for key in ("max_w", "max_h", "cx", "base", "angle"):
            if key in spec:
                role[key] = spec[key]
        items.append((role["z"], spec["id"], role))
    for _, pid, role in sorted(items, key=lambda t: t[0]):
        place(im, cutout(os.path.join(SOURCE_DIR, f"{pid}.webp"), holes=holes.get(pid, False)), role)
    chips(im, art.get("logos", []))
    return im.convert("RGB")


def load_spec() -> Dict[str, Any]:
    with open(os.path.join(BANNER_DIR, "banners.json"), encoding="utf-8") as fh:
        return json.load(fh)


def main(argv: List[str]) -> int:
    only = set(argv)
    spec = load_spec()
    done = 0
    for slide in spec["slides"]:
        if only and slide["id"] not in only:
            continue
        im = draw_slide(slide)
        out = os.path.join(BANNER_DIR, f"{slide['id']}.webp")
        im.save(out, "WEBP", quality=86, method=6)
        print(f"{slide['id']}: {out} ({os.path.getsize(out) // 1024} KB)")
        done += 1
    return 0 if done else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
