#!/usr/bin/env python3
"""Makes the pictures Google Play asks for: the feature graphic (1024x500) and the store icon (512x512).

    pip install pillow numpy opencv-python-headless
    python tools/make_play_graphics.py --app ../alnukhba-app --out ../alnukhba-app/store/graphics

--app is the checkout of the app (its official logo and launcher icon are used). The products come from
banners/source/ of this repository, cut out the same way as the home-screen slides. Nothing here is drawn by
hand: change the products below and run it again.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_slides as ms  # noqa: E402

W, H, FLOOR = 1024, 500, 438
# The words stand on the right (the app is right-to-left), so the products keep to the left half.
PRODUCTS = [
    # picture id, holes, role (centre x, base, max width, max height, tilt, z)
    (2650, False, {"cx": 104, "base": FLOOR - 8, "max_w": 172, "max_h": 290, "angle": -6, "z": 1}),     # phone
    (554, True, {"cx": 468, "base": FLOOR - 8, "max_w": 200, "max_h": 270, "angle": 6, "z": 1}),       # headphones
    (2566, False, {"cx": 282, "base": FLOOR, "max_w": 330, "max_h": 250, "angle": 0, "z": 2}),         # laptop
]
NEON, CARBON = ms.NEON, ms.CARBON


def font(app: str, weight: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(app, "assets", "fonts", f"IBMPlexSansArabic-{weight}.ttf"), size,
                              layout_engine=ImageFont.Layout.RAQM)


def feature_graphic(app: str) -> Image.Image:
    ms.W, ms.H, ms.FLOOR_Y = W, H, FLOOR
    im = ms.background(0.2)
    ms.floor_light(im, 285)
    for pid, holes, role in sorted(PRODUCTS, key=lambda t: t[2]["z"]):
        ms.place(im, ms.cutout(os.path.join(ms.SOURCE_DIR, f"{pid}.webp"), holes=holes), role)
    d = ImageDraw.Draw(im)

    # the official logo (the version for dark backgrounds), top right
    lock = Image.open(os.path.join(app, "assets", "brand", "logo_lockup_dark.png")).convert("RGBA")
    lw = 330
    lock = lock.resize((lw, round(lock.height * lw / lock.width)), Image.LANCZOS)
    im.alpha_composite(lock, (W - 48 - lw, 78))

    # one calm line under it
    f1 = font(app, "Bold", 34)
    f2 = font(app, "Medium", 23)
    right = W - 48
    for text, fnt, colour, y in (
        ("تسوّق إلكترونياتك", f1, (255, 255, 255), 230),
        ("واطلب عبر واتساب", f1, NEON, 278),
        ("هواتف · كمبيوتر · جيمنج · صوت · إكسسوارات", f2, (190, 190, 196), 342),
    ):
        w = d.textlength(text, font=fnt, direction="rtl")
        d.text((right - w, y), text, font=fnt, fill=colour, direction="rtl")
    # the neon underline the app uses under titles
    d.rounded_rectangle([right - 56, 402, right, 405], radius=2, fill=NEON)
    return im.convert("RGB")


def store_icon(app: str) -> Image.Image:
    res = os.path.join(app, "android", "app", "src", "main", "res")
    colour = re.search(r"#([0-9A-Fa-f]{6,8})", open(os.path.join(res, "values", "ic_launcher_background.xml")).read()).group(1)[-6:]
    rgb = tuple(int(colour[i:i + 2], 16) for i in (0, 2, 4))
    fg = Image.open(os.path.join(res, "drawable-xxxhdpi", "ic_launcher_foreground.png")).convert("RGBA")
    box = fg.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    mark = fg.crop(box)
    target = 330  # the mark fills about two thirds of the square, centred
    mark = mark.resize((target, round(mark.height * target / mark.width)), Image.LANCZOS)
    icon = Image.new("RGBA", (512, 512), rgb + (255,))
    icon.alpha_composite(mark, ((512 - mark.width) // 2, (512 - mark.height) // 2))
    return icon.convert("RGB")


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True, help="checkout of the app")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    feature_graphic(args.app).save(os.path.join(args.out, "feature_graphic_1024x500.png"))
    store_icon(args.app).save(os.path.join(args.out, "store_icon_512.png"))
    print("done:", os.listdir(args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
