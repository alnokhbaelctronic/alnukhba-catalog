import glob
import io
import json
import os
import sys

import pytest
from PIL import Image, ImageDraw

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "crawler"))
sys.path.insert(0, HERE)
import brand_logos  # noqa: E402
import logo_tool  # noqa: E402
from brands import brand_slug  # noqa: E402

LOGO_DIR = os.path.join(HERE, "..", "brand-logos")


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def black_logo_on_white(size=(600, 300)):
    im = Image.new("RGB", size, (255, 255, 255))
    ImageDraw.Draw(im).rectangle((100, 100, 500, 160), fill=(0, 0, 0))
    return im


def test_brand_names_become_file_names():
    assert brand_slug("Green Lion") == "green-lion"
    assert brand_slug("TP-Link") == "tp-link"
    assert brand_slug("G.Skill") == "g-skill"
    assert brand_slug("  JBL ") == "jbl"


def test_a_logo_on_a_white_background_gets_a_transparent_one_and_a_fixed_canvas():
    out, kind = logo_tool.make_logo(png_bytes(black_logo_on_white()), "x.png")
    im = Image.open(io.BytesIO(out))
    assert kind == "light-bg" and im.mode == "RGBA" and im.size == logo_tool.CANVAS
    assert im.getpixel((2, 2))[3] == 0                      # corner: transparent
    cx, cy = logo_tool.CANVAS[0] // 2, logo_tool.CANVAS[1] // 2
    assert im.getpixel((cx, cy)) == (0, 0, 0, 255)          # logo itself: solid
    # the logo was cut to its own edges and fitted to the widest side of the box
    box = im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
    assert box[2] - box[0] == logo_tool.CONTENT_MAX[0]


def test_a_logo_that_is_already_transparent_is_kept_as_it_is():
    im = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((50, 50, 250, 250), fill=(0, 200, 255, 255))
    out, kind = logo_tool.make_logo(png_bytes(im), "x.png")
    res = Image.open(io.BytesIO(out))
    assert kind == "native"
    cx, cy = logo_tool.CANVAS[0] // 2, logo_tool.CANVAS[1] // 2
    assert res.getpixel((cx, cy)) == (0, 200, 255, 255)


def test_a_white_logo_on_black_keeps_its_light_colour_on_a_transparent_background():
    im = Image.new("RGB", (400, 400), (8, 8, 8))
    ImageDraw.Draw(im).rectangle((100, 150, 300, 250), fill=(250, 250, 250))
    out, kind = logo_tool.make_logo(png_bytes(im), "x.jpg")
    res = Image.open(io.BytesIO(out))
    cx, cy = logo_tool.CANVAS[0] // 2, logo_tool.CANVAS[1] // 2
    assert kind == "dark-bg" and res.getpixel((2, 2))[3] == 0
    assert res.getpixel((cx, cy)) == (255, 255, 255, 255)
    assert logo_tool.needs_dark_card(out)


def test_part_of_the_picture_can_be_kept_to_drop_a_tag_line():
    im = Image.new("RGB", (400, 400), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((50, 50, 350, 150), fill=(0, 0, 0))     # the logo
    d.rectangle((50, 300, 350, 330), fill=(0, 0, 0))    # the tag line
    out, _ = logo_tool.make_logo(png_bytes(im), "x.png", crop_fraction=(0, 0, 1, 0.6))
    res = Image.open(io.BytesIO(out))
    box = res.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
    assert (box[3] - box[1]) < 0.5 * (box[2] - box[0])  # only the wide, flat logo is left


def test_a_picture_with_a_busy_or_coloured_background_is_refused():
    im = Image.new("RGB", (400, 400), (200, 60, 60))
    with pytest.raises(logo_tool.LogoError):
        logo_tool.make_logo(png_bytes(im), "x.png")
    with pytest.raises(logo_tool.LogoError):
        logo_tool.make_logo(b"not a picture", "x.png")


def test_pale_logos_are_shown_on_a_dark_card_and_dark_ones_on_a_white_card():
    def solid(rgb):
        return png_bytes(Image.new("RGBA", (50, 25), rgb + (255,)))
    assert logo_tool.needs_dark_card(solid((0, 255, 255)))      # cyan
    assert logo_tool.needs_dark_card(solid((0, 255, 0)))        # neon green
    assert logo_tool.needs_dark_card(solid((255, 255, 255)))
    assert not logo_tool.needs_dark_card(solid((0, 0, 0)))
    assert not logo_tool.needs_dark_card(solid((0, 112, 209)))  # blue


def make_logo_file(path, rgb=(0, 0, 0)):
    im = Image.new("RGBA", logo_tool.CANVAS, (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle((100, 90, 380, 150), fill=rgb + (255,))
    im.save(path, "PNG")


def test_only_brands_with_a_good_logo_file_get_a_logo_in_the_catalogue(tmp_path):
    logos = tmp_path / "logos"
    logos.mkdir()
    make_logo_file(logos / "green-lion.png")
    make_logo_file(logos / "bwoo.png", rgb=(0, 255, 255))
    (logos / "porodo.png").write_bytes(b"damaged")
    brands = [{"name": n, "count": 1} for n in ("Green Lion", "BWOO", "Porodo", "Levelo")]
    site = tmp_path / "site"
    n = brand_logos.publish_logos(str(site), brands, "https://pages.test/app/", str(logos))
    by = {b["name"]: b for b in brands}
    assert n == 2
    assert by["Green Lion"]["logo"].startswith("https://pages.test/app/v1/brands/green-lion.png?v=")
    assert by["Green Lion"]["logo_dark"] is False and by["BWOO"]["logo_dark"] is True
    assert by["Porodo"]["logo"] is None and by["Levelo"]["logo"] is None   # damaged / no file
    assert (site / "v1" / "brands" / "green-lion.png").exists()
    assert not (site / "v1" / "brands" / "porodo.png").exists()


def test_without_a_public_address_no_logo_is_announced(tmp_path):
    logos = tmp_path / "logos"
    logos.mkdir()
    make_logo_file(logos / "jbl.png")
    brands = [{"name": "JBL", "count": 1}]
    assert brand_logos.publish_logos(str(tmp_path / "site"), brands, "", str(logos)) == 0
    assert brands[0]["logo"] is None


def test_the_logo_is_fetched_again_by_the_app_when_the_file_changes(tmp_path):
    logos = tmp_path / "logos"
    logos.mkdir()
    make_logo_file(logos / "jbl.png", rgb=(255, 51, 0))
    first = [{"name": "JBL", "count": 1}]
    brand_logos.publish_logos(str(tmp_path / "a"), first, "https://p.test", str(logos))
    make_logo_file(logos / "jbl.png", rgb=(0, 0, 0))
    second = [{"name": "JBL", "count": 1}]
    brand_logos.publish_logos(str(tmp_path / "b"), second, "https://p.test", str(logos))
    assert first[0]["logo"] != second[0]["logo"]


def test_verify_checks_that_every_announced_logo_is_a_good_file(tmp_path):
    import verify
    site = tmp_path / "site"
    (site / "v1" / "products").mkdir(parents=True)
    (site / "v1" / "brands").mkdir()
    cat = {
        "products": [{"id": 1, "name": "Apple phone", "brand": "Apple"}],
        "brands": [{"name": "Apple", "count": 1, "logo": "https://p.test/v1/brands/apple.png?v=abc", "logo_dark": False}],
    }
    (site / "v1" / "catalog.json").write_text(json.dumps(cat), encoding="utf-8")
    (site / "v1" / "products" / "1.json").write_text(
        json.dumps({"description": "x", "description_source": "site"}), encoding="utf-8")
    assert "logo of Apple" in verify.verify(str(site))[0]       # announced but missing
    make_logo_file(site / "v1" / "brands" / "apple.png")
    assert verify.verify(str(site)) == []
    (site / "v1" / "brands" / "apple.png").write_bytes(png_bytes(Image.new("RGB", (480, 240), "white")))
    assert "has no transparency" in verify.verify(str(site))[0]


def test_every_logo_shipped_in_the_repository_is_valid_and_has_its_original():
    files = sorted(glob.glob(os.path.join(LOGO_DIR, "*.png")))
    assert len(files) >= 30
    sources = {os.path.splitext(f)[0] for f in os.listdir(os.path.join(LOGO_DIR, "source"))}
    for f in files:
        slug = os.path.splitext(os.path.basename(f))[0]
        assert logo_tool.check_logo_file(f) is None, slug
        assert slug == brand_slug(slug), slug
        assert slug in sources, f"{slug}: original file missing in brand-logos/source/"


def test_the_whole_run_publishes_logos_for_the_brands_that_have_one(tmp_path):
    import crawl
    import test_crawl
    logos = tmp_path / "logos"
    logos.mkdir()
    make_logo_file(logos / "apple.png")
    fake, pics = test_crawl.FakeSite(), test_crawl.PictureServer()
    code, out = test_crawl.run_with_pictures(fake, pics, tmp_path, logo_dir=str(logos))
    assert code == 0
    cat = json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))
    by = {b["name"]: b for b in cat["brands"]}
    assert by["Apple"]["logo"].startswith("https://pages.test/app/v1/brands/apple.png?v=")
    assert by["JBL"]["logo"] is None
    assert (out / "v1" / "brands" / "apple.png").exists()
