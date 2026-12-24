"""Product pictures in the way the big marketplaces show them: every picture a square on pure white,
the product centred with the same margin all round, whatever the shape of the original.

What it does to a picture that has a PLAIN LIGHT background (white or light grey, the usual studio shot):
  1. the background becomes pure white (a straight brightness scaling, no cut-outs, so the product
     itself is never eaten);
  2. the empty margin around the product is trimmed;
  3. the product is placed in the middle of a square with an even margin.

A picture whose background is not plain (a lifestyle photo, an advertising banner, a dark backdrop) is
never "cleaned": it is only fitted inside a white square without cutting anything off, and it is listed
for the store team so a proper photo can be uploaded to the website.

Pure Pillow, no network.
"""
from __future__ import annotations

import io
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageChops, ImageOps

IMAGE_VERSION = 2          # raise it when the way pictures are made changes: every picture is then made again
OUTPUT_SIZE = 640          # pixels (square)
MARGIN = 0.07              # of the square, on every side
PLAIN_BORDER_SHARE = 0.70  # share of the border that must be one colour for the background to count as plain
                           # (a cable or a box may touch the edge, so it is not 100%)
PLAIN_TOLERANCE = 16       # how far a border pixel may differ from the background colour
LIGHT_BACKGROUND = 185     # every colour channel of the background must be at least this bright
CONTENT_THRESHOLD = 22     # how different from white a pixel must be to count as "the product"
MIN_SOURCE_SIDE = 400      # below this the picture is called low resolution
MAX_UPSCALE = 2.5          # a small product is enlarged at most this much


def _flatten(img: Image.Image) -> Image.Image:
    """Opens transparency over white, applies the camera rotation, returns RGB."""
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        base = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        base.alpha_composite(rgba)
        return base.convert("RGB")
    return img.convert("RGB")


def _border_colour(img: Image.Image) -> Tuple[Tuple[int, int, int], float]:
    """Median colour of the picture's edge and the share of edge pixels close to it."""
    small = img.copy()
    small.thumbnail((160, 160))
    w, h = small.size
    px = small.load()
    ring: List[Tuple[int, int, int]] = []
    for x in range(w):
        ring.append(px[x, 0])
        ring.append(px[x, h - 1])
    for y in range(1, h - 1):
        ring.append(px[0, y])
        ring.append(px[w - 1, y])
    med = tuple(sorted(c[i] for c in ring)[len(ring) // 2] for i in range(3))
    close = sum(1 for c in ring if max(abs(c[i] - med[i]) for i in range(3)) <= PLAIN_TOLERANCE)
    return med, close / len(ring)  # type: ignore[return-value]


def _whiten(img: Image.Image, bg: Tuple[int, int, int]) -> Image.Image:
    """Scales every channel so the background colour becomes exactly white."""
    luts: List[int] = []
    for channel in range(3):
        factor = 255.0 / max(bg[channel], 1)
        luts.extend(min(255, int(round(v * factor))) for v in range(256))
    out = img.point(luts)
    # whatever is left within a hair of white (soft shadows, compression noise) becomes white
    return out.point(lambda v: 255 if v >= 249 else v)


def _content_box(img: Image.Image) -> Tuple[int, int, int, int] | None:
    diff = ImageChops.difference(img, Image.new("RGB", img.size, (255, 255, 255))).convert("L")
    return diff.point(lambda v: 255 if v > CONTENT_THRESHOLD else 0).getbbox()


def normalize_image(data: bytes) -> Tuple[bytes, Dict[str, Any]]:
    """(webp bytes of the square picture, what was found). Raises ValueError when [data] is no picture."""
    try:
        img = _flatten(Image.open(io.BytesIO(data)))
    except Exception as e:  # damaged or not a picture
        raise ValueError(f"not a picture: {e}") from e

    src_w, src_h = img.size
    info: Dict[str, Any] = {"source": [src_w, src_h], "issues": []}
    if max(src_w, src_h) < MIN_SOURCE_SIDE:
        info["issues"].append("low_resolution")

    ratio = src_w / max(src_h, 1)
    if ratio > 2.0 or ratio < 0.5:
        info["issues"].append("odd_shape")

    bg, share = _border_colour(img)
    plain = share >= PLAIN_BORDER_SHARE and min(bg) >= LIGHT_BACKGROUND
    inner = OUTPUT_SIZE * (1 - 2 * MARGIN)

    if plain:
        img = _whiten(img, bg)
        box = _content_box(img)
        if box is None or (box[2] - box[0]) < src_w * 0.05 or (box[3] - box[1]) < src_h * 0.05:
            info["issues"].append("blank")
            box = (0, 0, src_w, src_h)
        img = img.crop(box)
        info["action"] = "cleaned"
    else:
        info["issues"].append("background_not_plain")
        inner = OUTPUT_SIZE  # nothing is trimmed, so nothing is cropped: it fills the square edge to edge
        info["action"] = "fitted"

    w, h = img.size
    scale = min(inner / w, inner / h)
    scale = min(scale, MAX_UPSCALE)  # a small picture is never blown up beyond this
    new = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
    resized = img.resize(new, Image.LANCZOS)
    canvas = Image.new("RGB", (OUTPUT_SIZE, OUTPUT_SIZE), (255, 255, 255))
    canvas.paste(resized, ((OUTPUT_SIZE - new[0]) // 2, (OUTPUT_SIZE - new[1]) // 2))

    buf = io.BytesIO()
    canvas.save(buf, "WEBP", quality=86, method=4)
    return buf.getvalue(), info
