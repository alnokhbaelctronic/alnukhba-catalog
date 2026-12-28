"""JPG copies of the catalogue pictures: Messenger and Instagram cards do not show WebP.

python assistant/jpg.py site/v1   (reads img/*.webp, writes jpg/*.jpg)
"""
import sys
from pathlib import Path

from PIL import Image


def convert(src: Path, dst: Path) -> None:
    with Image.open(src) as im:
        im = im.convert("RGBA")
        im.thumbnail((500, 500))
        page = Image.new("RGB", im.size, "white")
        page.paste(im, mask=im.getchannel("A"))
        page.save(dst, "JPEG", quality=80)


def main(root: str) -> None:
    base = Path(root)
    out = base / "jpg"
    out.mkdir(parents=True, exist_ok=True)
    done = failed = 0
    for src in sorted((base / "img").glob("*.webp")):
        try:
            convert(src, out / (src.stem + ".jpg"))
            done += 1
        except Exception as e:  # one broken picture must not stop the rest
            failed += 1
            print("skipped", src.name, type(e).__name__)
    print("jpg", done, "skipped", failed)


if __name__ == "__main__":
    main(sys.argv[1])
