import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "crawler"))
import pages  # noqa: E402

PAGES = os.path.join(ROOT, "pages")


def write(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def test_pages_are_copied_with_their_folders(tmp_path):
    src, out = tmp_path / "pages", tmp_path / "site"
    write(str(src / "privacy" / "index.html"), "<p>a</p>")
    write(str(src / "delete-account" / "index.html"), "<p>b</p>")
    count, problems = pages.publish_pages(str(out), str(src))
    assert (count, problems) == (2, [])
    assert (out / "privacy" / "index.html").read_text(encoding="utf-8") == "<p>a</p>"
    assert (out / "delete-account" / "index.html").exists()


def test_other_file_types_are_skipped_and_reported(tmp_path):
    src, out = tmp_path / "pages", tmp_path / "site"
    write(str(src / "privacy" / "index.html"))
    write(str(src / "privacy" / "run.sh"))
    write(str(src / "privacy" / "app.js"))
    count, problems = pages.publish_pages(str(out), str(src))
    assert count == 1
    assert len(problems) == 2 and all("not allowed" in p for p in problems)
    assert not (out / "privacy" / "run.sh").exists()


def test_a_page_can_never_overwrite_the_catalogue_folder(tmp_path):
    src, out = tmp_path / "pages", tmp_path / "site"
    write(str(src / "v1" / "catalog.json"), "{}")
    write(str(out / "v1" / "catalog.json"), '{"real": true}')
    count, problems = pages.publish_pages(str(out), str(src))
    assert count == 0 and problems and "reserved" in problems[0]
    assert (out / "v1" / "catalog.json").read_text(encoding="utf-8") == '{"real": true}'


def test_missing_folder_is_not_an_error(tmp_path):
    assert pages.publish_pages(str(tmp_path / "site"), str(tmp_path / "nope")) == (0, [])


def _read(*parts):
    with open(os.path.join(PAGES, *parts), encoding="utf-8") as fh:
        return fh.read()


def test_real_pages_exist_and_have_what_google_play_asks_for():
    privacy = _read("privacy", "index.html")
    delete = _read("delete-account", "index.html")
    for text in (privacy, delete):
        assert '<html lang="ar" dir="rtl">' in text
        assert 'lang="en"' in text, "an English summary for the reviewers"
        assert "+218 91 057 0666" in text and "+218 92 057 0666" in text
        assert "<script" not in text.lower(), "static text only"
    assert "../delete-account/" in privacy and "../privacy/" in delete
    for word in ("Firebase Analytics", "Firebase Cloud Messaging", "Crashlytics"):
        assert word in privacy
    assert "حسابي" in delete and "Delete account" in delete
    # every link on both pages is relative or https
    for href in re.findall(r'href="([^"]+)"', privacy + delete):
        assert href.startswith(("../", "https://")), href


def test_the_order_page_only_opens_the_app():
    page = _read("o", "index.html")
    assert '<html lang="ar" dir="rtl">' in page and 'content="noindex"' in page
    assert "package=com.alnukhba.alnukhba_electronics" in page
    for word in ("innerHTML", "document.write", "eval(", "localStorage", "cookie", "fetch(", "<script src"):
        assert word not in page, word
