"""Turns a raw logo file (PNG / JPG / WebP / SVG) into the clean, transparent brand logo the app shows.

Used by tools/make_logos.py (run by hand when a logo is added or replaced, NOT by the hourly refresh):

  * a logo that already has a transparent background keeps it;
  * a logo on a plain WHITE (or very light) background gets the background removed;
  * a light logo on a plain BLACK (or very dark) background (white lion on black) gets the background
    removed and keeps its light colour (it is then shown on a dark card);
  * anything else (a photo, a gradient, a coloured tile) is refused: such a file needs a clean logo.

The result is cut to the logo's own edges and centred on a fixed transparent canvas, so every brand has the
same shape and the app can lay them out evenly.
"""
from __future__ import annotations

import io
import os
from typing import Optional, Tuple

from PIL import Image, ImageChops

CANVAS = (480, 240)        # pixels of the published file (shown at 160 x 80 dp, i.e. 3x sharp)
CONTENT_MAX = (400, 150)   # the logo is fitted inside this box
CARBON = (13, 13, 13)      # the app's black
LIGHT_BG_MIN = 225         # border pixels at least this bright (every channel) = a white background
DARK_BG_MAX = 45           # border pixels at most this bright = a black background
DARK_CARD_CONTRAST = 2.0   # contrast against white below which the logo is shown on a dark card


class LogoError(ValueError):
    pass


def load_raw(data: bytes, name: str = "") -> Image.Image:
    """Opens PNG/JPG/WebP bytes, or SVG (needs cairosvg), as RGBA."""
    head = data[:512].lstrip().lower()
    if name.lower().endswith(".svg") or head.startswith(b"<svg") or b"<svg" in head:
        try:
            import cairosvg  # type: ignore
        except ImportError as e:  # pragma: no cover - only without the optional package
            raise LogoError("SVG needs the cairosvg package (pip install cairosvg)") from e
        png = cairosvg.svg2png(bytestring=data, output_width=1600)
        return Image.open(io.BytesIO(png)).convert("RGBA")
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception as e:
        raise LogoError(f"the file cannot be read as a picture: {e}") from e
    return im.convert("RGBA")


def _border_pixels(rgb: Image.Image):
    w, h = rgb.size
    px = rgb.load()
    step_x, step_y = max(1, w // 60), max(1, h // 60)
    out = []
    for x in range(0, w, step_x):
        out.append(px[x, 0]); out.append(px[x, h - 1])
    for y in range(0, h, step_y):
        out.append(px[0, y]); out.append(px[w - 1, y])
    return out


def has_real_transparency(im: Image.Image) -> bool:
    alpha = im.getchannel("A")
    lo, _ = alpha.getextrema()
    if lo >= 250:
        return False
    hist = alpha.histogram()
    transparent = sum(hist[:200])
    return transparent >= 0.02 * im.width * im.height


def remove_background(im: Image.Image) -> Tuple[Image.Image, str]:
    """Returns (RGBA logo with transparent background, kind) where kind is 'native', 'light-bg' or 'dark-bg'."""
    if has_real_transparency(im):
        return im, "native"
    flat = Image.new("RGB", im.size, (255, 255, 255))
    flat.paste(im, mask=im.getchannel("A"))
    border = _border_pixels(flat)
    n = len(border)
    mins = sorted(min(p) for p in border)
    maxs = sorted(max(p) for p in border)
    # Judge by the typical border pixel (a logo touching one edge must not fool us).
    if mins[n // 4] >= LIGHT_BG_MIN:
        return _key_light(flat), "light-bg"
    if maxs[(3 * n) // 4] <= DARK_BG_MAX:
        return _key_dark(flat), "dark-bg"
    raise LogoError("the background is not plain white or black: a logo with a transparent background is needed")


def _key_light(rgb: Image.Image) -> Image.Image:
    """White background -> transparent. Darkness (distance from white) becomes opacity."""
    r, g, b = rgb.split()
    darkest = ImageChops.darker(ImageChops.darker(r, g), b)
    # 246 and brighter = background, 190 and darker = fully opaque logo, a soft ramp in between
    alpha = darkest.point(lambda v: 0 if v >= 246 else (255 if v <= 190 else int((246 - v) * 255 / (246 - 190))))
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


def _key_dark(rgb: Image.Image) -> Image.Image:
    """Black background -> transparent. Brightness becomes opacity; the logo becomes pure white."""
    luma = rgb.convert("L")
    alpha = luma.point(lambda v: 0 if v <= 70 else (255 if v >= 170 else int((v - 70) * 255 / 100)))
    white = Image.new("RGB", rgb.size, (255, 255, 255))
    return Image.merge("RGBA", (*white.split(), alpha))


def recolor(im: Image.Image, rgb: Tuple[int, int, int]) -> Image.Image:
    solid = Image.new("RGB", im.size, rgb)
    return Image.merge("RGBA", (*solid.split(), im.getchannel("A")))


def trim(im: Image.Image, crop_fraction: Optional[Tuple[float, float, float, float]] = None) -> Image.Image:
    """Optionally keep only part of the picture (x0, y0, x1, y1 as fractions: drops a tag line), then cut
    to the logo's own edges."""
    if crop_fraction:
        x0, y0, x1, y1 = crop_fraction
        w, h = im.size
        im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    alpha = im.getchannel("A").point(lambda v: 255 if v > 12 else 0)
    box = alpha.getbbox()
    if not box:
        raise LogoError("the logo is empty after removing the background")
    return im.crop(box)


def fit_on_canvas(im: Image.Image) -> Image.Image:
    w, h = im.size
    scale = min(CONTENT_MAX[0] / w, CONTENT_MAX[1] / h)
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    small = im.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    canvas.paste(small, ((CANVAS[0] - nw) // 2, (CANVAS[1] - nh) // 2), small)
    return canvas


def make_logo(
    data: bytes,
    name: str = "",
    crop_fraction: Optional[Tuple[float, float, float, float]] = None,
    recolor_to: Optional[Tuple[int, int, int]] = None,
) -> Tuple[bytes, str]:
    """raw file bytes -> (PNG bytes, kind). `recolor_to` paints the whole logo one colour (for logos that
    come in white or in a colour too pale to read)."""
    im = load_raw(data, name)
    im, kind = remove_background(im)
    im = trim(im, crop_fraction)
    if recolor_to is not None:
        im = recolor(im, recolor_to)
    out = fit_on_canvas(im)
    buf = io.BytesIO()
    out.save(buf, "PNG")
    return buf.getvalue(), kind


def _linear(c: int) -> float:
    v = c / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def average_luminance(png: bytes) -> float:
    """0..1, the opacity-weighted relative luminance (WCAG) of the logo's own pixels."""
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    im.thumbnail((96, 48))
    total = weight = 0.0
    raw = im.tobytes()
    for i in range(0, len(raw), 4):
        r, g, b, a = raw[i], raw[i + 1], raw[i + 2], raw[i + 3]
        if a < 16:
            continue
        total += a * (0.2126 * _linear(r) + 0.7152 * _linear(g) + 0.0722 * _linear(b))
        weight += a
    return total / weight if weight else 0.0


def needs_dark_card(png: bytes) -> bool:
    """A pale logo (white, cyan, neon green) is unreadable on a white card: show it on a dark one.
    True when its contrast against white is below 2:1."""
    return 1.05 / (average_luminance(png) + 0.05) < DARK_CARD_CONTRAST


def check_logo_file(path: str) -> Optional[str]:
    """None when the file is a usable published logo, else a short reason (used by verify.py)."""
    try:
        with open(path, "rb") as fh:
            data = fh.read()
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception as e:
        return f"cannot be read as a picture ({e})"
    if im.format != "PNG":
        return "is not a PNG"
    if im.mode != "RGBA":
        return "has no transparency"
    if im.size != CANVAS:
        return f"has size {im.size[0]}x{im.size[1]}, expected {CANVAS[0]}x{CANVAS[1]}"
    lo, _ = im.getchannel("A").getextrema()
    if lo != 0:
        return "has no transparent area"
    if len(data) > 80_000:
        return "is larger than 80 KB"
    return None


def logo_file_name(slug: str) -> str:
    return os.path.join("v1", "brands", f"{slug}.png")
