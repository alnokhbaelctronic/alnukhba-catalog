import io
import json
import os
import sys

import pytest
from PIL import Image

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "crawler"))
import banners  # noqa: E402

REPO_BANNERS = os.path.join(HERE, "..", "banners")
BASE = "https://example.github.io/alnukhba-catalog"


def webp(size=(1520, 800), colour=(20, 20, 20)):
    buf = io.BytesIO()
    Image.new("RGB", size, colour).save(buf, "WEBP", quality=80)
    return buf.getvalue()


def make_dir(tmp_path, slides, pictures=None):
    d = tmp_path / "banners"
    d.mkdir()
    (d / "banners.json").write_text(json.dumps({"slides": slides}, ensure_ascii=False), encoding="utf-8")
    for sid, data in (pictures if pictures is not None else {s["id"]: webp() for s in slides if "id" in s}).items():
        (d / f"{sid}.webp").write_bytes(data)
    return str(d)


def good(sid="phones", **over):
    slide = {"id": sid, "title": "الهواتف", "subtitle": "أحدث الهواتف", "action": {"type": "category", "category": 267}}
    slide.update(over)
    return slide


def published(tmp_path, d):
    out = tmp_path / "site"
    count, problems = banners.publish_banners(str(out), BASE, d)
    data = None
    if (out / "v1" / "banners.json").exists():
        data = json.loads((out / "v1" / "banners.json").read_text(encoding="utf-8"))
    return count, problems, data, out


def test_a_good_slide_is_published_with_full_addresses(tmp_path):
    d = make_dir(tmp_path, [good()])
    count, problems, data, out = published(tmp_path, d)

    assert (count, problems) == (1, [])
    slide = data["slides"][0]
    assert slide["title"] == "الهواتف" and slide["subtitle"] == "أحدث الهواتف"
    assert slide["image"].startswith(f"{BASE}/v1/banners/phones.webp?v=")
    assert slide["action"] == {"type": "category", "category": 267}
    assert (out / "v1" / "banners" / "phones.webp").exists()


def test_a_replaced_picture_gets_a_new_address(tmp_path):
    d = make_dir(tmp_path, [good()])
    first = published(tmp_path, d)[2]["slides"][0]["image"]
    with open(os.path.join(d, "phones.webp"), "wb") as fh:
        fh.write(webp(colour=(200, 30, 30)))
    second = published(tmp_path, d)[2]["slides"][0]["image"]
    assert first != second


def test_a_filter_slide_keeps_its_brands(tmp_path):
    action = {"type": "filter", "category": 267, "brands": ["Apple", " Samsung "]}
    d = make_dir(tmp_path, [good(action=action)])
    slide = published(tmp_path, d)[2]["slides"][0]
    assert slide["action"] == {"type": "filter", "category": 267, "brands": ["Apple", "Samsung"]}


def test_switched_off_slides_are_not_published_and_the_order_is_kept(tmp_path):
    d = make_dir(tmp_path, [good("a"), good("b", active=False), good("c")])
    count, problems, data, _ = published(tmp_path, d)
    assert [s["id"] for s in data["slides"]] == ["a", "c"]
    assert problems == []


def test_at_most_six_slides(tmp_path):
    d = make_dir(tmp_path, [good(f"s{i}") for i in range(9)])
    assert published(tmp_path, d)[0] == 6


@pytest.mark.parametrize(
    "change, fragment",
    [
        ({"title": ""}, "title is empty"),
        ({"title": "ا" * 40}, "too long"),
        ({"subtitle": "ب" * 90}, "too long"),
        ({"id": "bad id!"}, "id must be unique"),
        ({"action": {"type": "teleport"}}, "unknown action type"),
        ({"action": {"type": "category"}}, "category number"),
        ({"action": {"type": "filter"}}, "category and/or brands"),
        ({"action": {"type": "filter", "brands": "Apple"}}, "list of brand names"),
        ({"action": {"type": "url", "url": "http://insecure.example"}}, "https://"),
        ({"action": {"type": "product", "product": "x"}}, "product number"),
        ({"action": "category"}, "must be an object"),
    ],
)
def test_a_slide_with_a_problem_is_left_out_and_reported(tmp_path, change, fragment):
    d = make_dir(tmp_path, [good("ok", id="ok"), good("x", **change)] if "id" not in change else [good("ok"), dict(good(), **change)])
    count, problems, data, _ = published(tmp_path, d)

    assert count == 1 and [s["id"] for s in data["slides"]] == ["ok"], "the good slide is still published"
    assert len(problems) == 1 and fragment in problems[0]


def test_duplicate_ids_are_refused(tmp_path):
    d = make_dir(tmp_path, [good("same"), good("same")], pictures={"same": webp()})
    count, problems, _, _ = published(tmp_path, d)
    assert count == 1 and "unique" in problems[0]


@pytest.mark.parametrize(
    "pictures, fragment",
    [
        ({}, "is missing"),
        ({"a": b"not a picture"}, "cannot be read"),
        ({"a": webp((800, 421))}, "at least"),
        ({"a": webp((1520, 1520))}, "slide shape"),
    ],
)
def test_a_bad_or_missing_picture_leaves_the_slide_out(tmp_path, pictures, fragment):
    d = make_dir(tmp_path, [good("a")], pictures=pictures)
    count, problems, data, _ = published(tmp_path, d)
    assert count == 0 and data is None
    assert fragment in problems[0]


def test_a_heavy_picture_is_refused(tmp_path):
    noisy = Image.frombytes("RGB", (1520, 800), os.urandom(1520 * 800 * 3))
    buf = io.BytesIO()
    noisy.save(buf, "WEBP", quality=95)
    d = make_dir(tmp_path, [good("a")], pictures={"a": buf.getvalue()})
    count, problems, _, _ = published(tmp_path, d)
    assert count == 0 and "KB" in problems[0]


def test_nothing_is_written_without_a_public_address_or_without_slides(tmp_path):
    d = make_dir(tmp_path, [good()])
    assert banners.publish_banners(str(tmp_path / "a"), "", d)[0] == 0
    assert not (tmp_path / "a").exists()
    empty = tmp_path / "empty"
    empty.mkdir()
    assert banners.publish_banners(str(tmp_path / "b"), BASE, str(empty)) == (0, [])


def test_a_damaged_file_is_reported_not_fatal(tmp_path):
    d = tmp_path / "banners"
    d.mkdir()
    (d / "banners.json").write_text("{ nope", encoding="utf-8")
    count, problems = banners.publish_banners(str(tmp_path / "site"), BASE, str(d))
    assert count == 0 and "cannot be read" in problems[0]


def test_the_real_slides_of_the_shop_are_all_valid():
    """The file that will be published: every slide in banners/banners.json must pass the checks."""
    spec = json.load(open(os.path.join(REPO_BANNERS, "banners.json"), encoding="utf-8"))
    switched_on = [s for s in spec["slides"] if s.get("active") is not False]
    slides, problems = banners.load_slides(REPO_BANNERS)
    assert problems == []
    assert len(slides) == len(switched_on) and 1 <= len(slides) <= banners.MAX_SLIDES
    # the sections the shop promotes are phones, accessories, gaming, PC, audio and smart devices
    assert {"phones", "accessories", "gaming", "pc", "audio", "smart"} <= {s["id"] for s in slides}
