#!/usr/bin/env python3
"""Read-only catalogue reader for the Al-Nukhba store.

It opens the PUBLIC pages of the store website (the same pages every visitor sees) with plain GET
requests, one page at a time, slowly, and writes the result as static JSON files that the phone app
reads. It never logs in, never submits a form and never writes anything to the website or to the ERP.

Output (folder given by --out):
    v1/catalog.json       compact list of products + categories   (what the app downloads first)
    v1/products/<id>.json full details of one product              (description, gallery, status)
    v1/state.json         what this run remembers for the next run (statuses, mapping)
    index.html, .nojekyll

Availability follows exactly what the website shows: the page of a product that is sold out says
"OutOfStock", otherwise "InStock".
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

from bs4 import BeautifulSoup

try:  # run as a script (python crawler/crawl.py) or imported by the tests
    from brands import brand_aliases, canonical_brand, detect_brand
    from brand_logos import publish_logos
    from banners import publish_banners
    from sanity import load_rules, split_publishable
except ImportError:  # pragma: no cover
    from crawler.brands import brand_aliases, canonical_brand, detect_brand
    from crawler.brand_logos import publish_logos
    from crawler.banners import publish_banners
    from crawler.sanity import load_rules, split_publishable

USER_AGENT = "AlNukhbaCatalogBot/1.0 (read-only catalogue sync for the store's own mobile app)"

# ---------------------------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------------------------
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def parse_number(text: str) -> Optional[float]:
    """'1,590.000 ل.د' -> 1590.0 ; Arabic digits and separators are understood."""
    if text is None:
        return None
    s = str(text).translate(_ARABIC_DIGITS)
    s = s.replace("٬", ",").replace("٫", ".").replace(" ", " ")
    m = re.search(r"\d[\d,\s]*(?:\.\d+)?", s)
    if not m:
        return None
    raw = m.group(0).replace(",", "").replace(" ", "")
    try:
        return float(raw)
    except ValueError:
        return None


def trailing_id(path: str) -> Optional[int]:
    """'/ar/shop/some-name-75?x=1' -> 75 ; '/shop/75' -> 75"""
    p = urllib.parse.unquote(urllib.parse.urlparse(path).path).rstrip("/")
    m = re.search(r"-(\d+)$", p) or re.search(r"/(\d+)$", p)
    return int(m.group(1)) if m else None


def clean_text(s: str) -> str:
    s = (s or "").replace("\r", "")
    lines = [re.sub(r"[ \t ]+", " ", ln).strip() for ln in s.split("\n")]
    out: List[str] = []
    for ln in lines:
        if ln or (out and out[-1]):
            out.append(ln)
    return "\n".join(out).strip()


def absolute(site: str, path: str) -> str:
    return urllib.parse.urljoin(site.rstrip("/") + "/", path)


# ---------------------------------------------------------------------------------------------
# Parsers (pure functions: HTML in, data out). Covered by tests/test_parsers.py.
# ---------------------------------------------------------------------------------------------
@dataclass
class Card:
    id: int
    name: str
    price: float
    old_price: Optional[float]
    href: str


def parse_listing(html: str) -> List[Card]:
    soup = BeautifulSoup(html, "lxml")
    cards: List[Card] = []
    for el in soup.select(".oe_product"):
        link = el.select_one("a.oe_product_image_link") or el.select_one("a[href*='/shop/']")
        if not link or not link.get("href"):
            continue
        href = link["href"].split("?")[0]
        pid = trailing_id(href)
        if pid is None:
            continue
        # NOTE: the "data-name" attribute of a card is only the label of the page-builder block
        # ("المنتج" = "Product") and is identical for every card, so it is never used as a name.
        title = el.select_one(".o_wsale_products_item_title") or el.select_one("h2, h3, h6")
        name = clean_text(title.get_text(" ", strip=True)) if title else ""
        if not name:
            form = el.select_one("form[aria-label]")
            name = clean_text(form.get("aria-label", "")) if form else ""
        if not name:
            name = clean_text(link.get("title", "") or link.get_text(" ", strip=True))
        price_box = el.select_one(".product_price") or el
        old_price: Optional[float] = None
        price: Optional[float] = None
        for val in price_box.select(".oe_currency_value"):
            number = parse_number(val.get_text())
            if number is None:
                continue
            if val.find_parent("del") is not None:
                old_price = number
            else:
                price = number
        cards.append(Card(pid, name, price if price is not None else 0.0, old_price, href))
    return cards


def parse_last_page(html: str) -> int:
    """Highest page number mentioned by the pager (1 when there is no pager)."""
    soup = BeautifulSoup(html, "lxml")
    best = 1
    for a in soup.select(".pagination a"):
        href = a.get("href") or ""
        m = re.search(r"/page/(\d+)", href) or re.search(r"[?&]page=(\d+)", href)
        if m:
            best = max(best, int(m.group(1)))
        text = (a.get_text(" ", strip=True) or "").translate(_ARABIC_DIGITS)
        if re.fullmatch(r"\d+", text):
            best = max(best, int(text))
    return best


@dataclass
class Category:
    id: int
    name: str
    href: str
    depth: int


def visible_label(a: Any) -> str:
    """The Arabic text of a menu link. The shop's menus hold the English and the Arabic wording side by
    side (classes anx-lang-en / anx-lang-ar) and show one of them, so only the Arabic one is taken."""
    ar = a.select_one(".anx-lang-ar")
    if ar is not None and ar.get_text(strip=True):
        return " ".join(ar.get_text(" ", strip=True).split())
    copy = BeautifulSoup(str(a), "lxml")
    for junk in copy.select(".anx-lang-en, svg, script, style"):
        junk.decompose()
    return " ".join(copy.get_text(" ", strip=True).split())


def parse_categories(html: str) -> List[Category]:
    """Top-level categories of the shop sidebar (children are folded into their parent by the shop)."""
    soup = BeautifulSoup(html, "lxml")
    found: Dict[int, Category] = {}
    for a in soup.select("a[href*='/shop/category/']"):
        href = a["href"].split("?")[0]
        cid = trailing_id(href)
        name = visible_label(a)
        if cid is None or not name:
            continue
        depth = len(a.find_parents(["ul", "ol"]))
        if cid not in found or depth < found[cid].depth:
            found[cid] = Category(cid, name, href, depth)
    if not found:
        return []
    top = min(c.depth for c in found.values())
    return [c for c in found.values() if c.depth == top]


@dataclass
class BrandFilter:
    value: str
    name: str


BRAND_TITLES = ("العلامة التجارية", "العلامه التجاريه", "الماركة", "brand")
# The checkboxes of the sidebar are named "attribute_value", but the shop's own script turns a ticked
# box into the address parameter "attribute_values" (e.g. /ar/shop?attribute_values=9-3). Only that
# spelling really filters the list, so it is the one used here.
BRAND_QUERY = "attribute_values"

# Version of the layout of state.json (2 = names from the visible titles, brands from the real filter
# spelling and from the product names).
STATE_SCHEMA = 2


def parse_brand_filters(html: str) -> List[BrandFilter]:
    soup = BeautifulSoup(html, "lxml")
    out: List[BrandFilter] = []
    seen = set()
    for item in soup.select(".accordion-item"):
        title = item.select_one(".accordion-header")
        if not title:
            continue
        t = title.get_text(" ", strip=True).lower()
        if not any(k in t for k in BRAND_TITLES):
            continue
        for inp in item.select("input[name='attribute_value']"):
            value = inp.get("value", "")
            label = item.select_one(f"label[for='{inp.get('id', '')}']") if inp.get("id") else None
            if label is None:
                label = inp.find_next("label")
            name = label.get_text(" ", strip=True) if label else ""
            if value and name and value not in seen:
                seen.add(value)
                out.append(BrandFilter(value, name))
    return out


LOW_STOCK_NOTE = re.compile(
    r"only\s+\d+|\d+\s+(units?\s+)?left|متبق|فقط\s*[\d٠-٩]|آخر\s+(ال)?(كميات|قطع)|كمية\s+محدودة|الكمية\s+محدودة",
    re.IGNORECASE,
)

_WORD_CHARS = re.compile(r"[^0-9a-z؀-ۿ]+")


def _words(text: str) -> str:
    return " " + _WORD_CHARS.sub(" ", (text or "").lower()).strip() + " "


def infer_brand(name: str, labels: List[str]) -> str:
    """The longest brand of the shop's brand list that appears as whole words in the product name."""
    haystack = _words(name)
    best_label, best_len = "", 0
    for label in labels:
        needle = _words(label)
        if len(needle.strip()) < 2:
            continue
        if needle in haystack and len(needle) > best_len:
            best_label, best_len = label, len(needle)
    return best_label


AVAILABILITY_MAP = {
    "instock": "available",
    "onlineonly": "available",
    "outofstock": "out",
    "soldout": "out",
    "discontinued": "out",
    "limitedavailability": "low",
    "preorder": "on_request",
    "backorder": "on_request",
    "presale": "on_request",
}


def map_availability(value: str) -> Optional[str]:
    tail = (value or "").rsplit("/", 1)[-1].strip().lower()
    return AVAILABILITY_MAP.get(tail)


def _iter_ld_objects(soup: BeautifulSoup) -> Iterable[Dict[str, Any]]:
    for s in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(s.string or s.get_text() or "")
        except (ValueError, TypeError):
            continue
        stack = data if isinstance(data, list) else [data]
        for obj in stack:
            if isinstance(obj, dict):
                yield obj


# Version of what is read from a product page. Raised when the reader learns to read more, so every
# product page is read again once (older saved details carry a lower number).
PARSE_VERSION = 2

# Texts of the shop's own interface that sit in the same blocks as the description.
_UI_TEXTS = {"تواصل معنا", "contact us", "(مراجعة 0)", "إضافة إلى عربة التسوق", "اشترِ الآن"}


def html_to_text(node: Any) -> str:
    """Text of a description block: paragraphs and <br> become line breaks, list items get a bullet."""
    copy = BeautifulSoup(str(node), "lxml")
    for junk in copy.select("script, style, svg, button, form, .o_product_page_reviews"):
        junk.decompose()
    for br in copy.select("br"):
        br.replace_with("\n")
    for li in copy.select("li"):
        li.insert_before("• ")
    for block in copy.select("p, h1, h2, h3, h4, h5, h6"):
        block.append("\n\n")  # a blank line between paragraphs
    for block in copy.select("div, li, tr"):
        block.append("\n")
    return clean_text(copy.get_text(""))


def parse_description(soup: BeautifulSoup) -> str:
    """The description the shop shows on the product page (the editable block under the title).

    The shop keeps a hidden "contact us" block (class d-none) in every product page; it is not a
    description and is skipped."""
    root = soup.select_one("#product_details") or soup
    parts: List[str] = []
    for block in root.select(".oe_structure"):
        classes = block.get("class") or []
        if "d-none" in classes or any("d-none" in (p.get("class") or []) for p in block.find_parents(class_="d-none")):
            continue
        text = html_to_text(block)
        if not text or text.strip().lower() in _UI_TEXTS:
            continue
        parts.append(text)
    return "\n\n".join(parts).strip()


def _image_key(path: str) -> str:
    base = urllib.parse.urlparse(path).path
    m = re.match(r"(/web/image/[^/]+/\d+)", base)
    return m.group(1) if m else base


def _is_main_picture(path: str) -> bool:
    """The product's own main picture (not one of the extra pictures the shop attaches to it)."""
    return _image_key(path).startswith(("/web/image/product.template/", "/web/image/product.product/"))


def parse_product(html: str, site: str) -> Dict[str, Any]:
    soup = BeautifulSoup(html, "lxml")
    detail: Dict[str, Any] = {"stock": None, "description": "", "images": [], "name": "", "sku": "", "v": PARSE_VERSION}

    for obj in _iter_ld_objects(soup):
        if obj.get("@type") != "Product":
            continue
        detail["name"] = str(obj.get("name") or "").strip()
        desc = obj.get("description") or ""
        detail["description"] = clean_text(BeautifulSoup(str(desc), "lxml").get_text("\n"))
        detail["sku"] = str(obj.get("sku") or "").strip()
        offers = obj.get("offers")
        if isinstance(offers, list):
            offers = offers[0] if offers else {}
        if isinstance(offers, dict):
            detail["stock"] = map_availability(str(offers.get("availability") or ""))
            detail["ld_price"] = parse_number(str(offers.get("price") or ""))
        break

    # What the page really shows as the description wins over the short structured-data text.
    shown = parse_description(soup)
    if len(shown) >= len(detail["description"]):
        detail["description"] = shown

    # If the page itself says that only a few pieces are left, the product is shown as "last pieces".
    # (The shop does not print this in the page today, so normally nothing is found here.)
    note = " ".join(e.get_text(" ", strip=True) for e in soup.select(".availability_messages, .availability_message"))
    if note and detail["stock"] != "out" and LOW_STOCK_NOTE.search(note):
        detail["stock"] = "low"

    seen = set()
    images: List[str] = []
    for img in soup.select("#o-carousel-product img, .o_wsale_product_images img, #product_detail_main img"):
        src = img.get("src") or img.get("data-src") or ""
        if "/web/image/product." not in src:
            continue
        key = _image_key(src)
        if key in seen:
            continue
        seen.add(key)
        path = urllib.parse.urlparse(src).path
        path = re.sub(r"/image_\d+(?=/|$)", "/image_1024", path)
        images.append(absolute(site, path))
    detail["images"] = images

    return detail


# ---------------------------------------------------------------------------------------------
# Network
# ---------------------------------------------------------------------------------------------
def encode_url(url: str) -> str:
    """Percent-encodes non-ASCII characters (the shop uses Arabic words in its addresses) and leaves
    everything that is already encoded alone. urllib refuses addresses that contain raw Arabic."""
    parts = urllib.parse.urlsplit(url)
    safe = "/%:@!$&'()*+,;=-._~"
    netloc = parts.netloc
    if not netloc.isascii():
        netloc = netloc.encode("idna").decode("ascii")
    return urllib.parse.urlunsplit((
        parts.scheme,
        netloc,
        urllib.parse.quote(parts.path, safe=safe),
        urllib.parse.quote(parts.query, safe=safe + "?"),
        "",
    ))


class Blocked(Exception):
    """The website asked us to stop (403 / 429). We stop too and keep the previous data."""


class Http:
    def __init__(self, site: str, min_interval: float = 1.1, timeout: float = 30.0, retries: int = 3):
        self.site = site.rstrip("/")
        self.min_interval = min_interval
        self.timeout = timeout
        self.retries = retries
        self._last = 0.0
        self.requests = 0

    def get(self, path_or_url: str) -> str:
        url = encode_url(absolute(self.site, path_or_url))
        for attempt in range(1, self.retries + 1):
            wait = self.min_interval - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            self.requests += 1
            req = urllib.request.Request(
                url,
                headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/json", "Accept-Language": "ar"},
                method="GET",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return resp.read().decode("utf-8", "replace")
            except urllib.error.HTTPError as e:
                if e.code in (403, 429):
                    raise Blocked(f"{e.code} from {url}") from e
                if e.code == 404:
                    raise
                if attempt == self.retries:
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if attempt == self.retries:
                    raise
            time.sleep(3 * attempt)
        raise RuntimeError("unreachable")

    def get_image(self, path_or_url: str, etag: str = "", last_modified: str = "") -> Tuple[int, bytes, Dict[str, str]]:
        """Plain GET of one picture. Sends If-None-Match / If-Modified-Since when the picture was read before,
        so an unchanged picture costs one tiny answer (304) and no download.
        Returns (status, bytes, {"etag", "last_modified"}); status is 200 or 304."""
        url = encode_url(absolute(self.site, path_or_url))
        for attempt in range(1, self.retries + 1):
            wait = self.min_interval - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            self.requests += 1
            headers = {"User-Agent": USER_AGENT, "Accept": "image/*"}
            if etag:
                headers["If-None-Match"] = etag
            if last_modified:
                headers["If-Modified-Since"] = last_modified
            req = urllib.request.Request(url, headers=headers, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    meta = {"etag": resp.headers.get("ETag", "") or "", "last_modified": resp.headers.get("Last-Modified", "") or ""}
                    return 200, resp.read(), meta
            except urllib.error.HTTPError as e:
                if e.code == 304:
                    return 304, b"", {"etag": etag, "last_modified": last_modified}
                if e.code in (403, 429):
                    raise Blocked(f"{e.code} from {url}") from e
                if e.code == 404 or attempt == self.retries:
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if attempt == self.retries:
                    raise
            time.sleep(3 * attempt)
        raise RuntimeError("unreachable")

    def robots_allow(self, path: str) -> bool:
        if not hasattr(self, "_robots"):
            self._robots = None
            try:
                rp = urllib.robotparser.RobotFileParser()
                rp.parse(self.get("/robots.txt").splitlines())
                self._robots = rp
            except Exception:
                self._robots = None
        if self._robots is None:
            return True
        return self._robots.can_fetch(USER_AGENT, absolute(self.site, path))


# ---------------------------------------------------------------------------------------------
# Crawl steps
# ---------------------------------------------------------------------------------------------
def shop_page_url(prefix: str, page: int, category_href: Optional[str] = None, query: str = "") -> str:
    if category_href:
        base = category_href.rstrip("/")
    else:
        base = f"{prefix}/shop"
    path = base if page <= 1 else f"{base}/page/{page}"
    return path + (f"?{query}" if query else "")


def crawl_listing(http: Http, prefix: str, category_href: Optional[str] = None, query: str = "",
                  max_pages: int = 200) -> List[Card]:
    cards: List[Card] = []
    seen = set()
    last = 1
    per_page = 0
    for page in range(1, max_pages + 1):
        html = http.get(shop_page_url(prefix, page, category_href, query))
        batch = parse_listing(html)
        if page == 1:
            last = parse_last_page(html)
            per_page = len(batch)
        fresh = [c for c in batch if c.id not in seen]
        for c in fresh:
            seen.add(c.id)
        cards.extend(fresh)
        if not fresh:
            break
        if last > 1:
            if page >= last:
                break
        elif len(batch) < max(per_page, 12):
            break  # no pager and a short page: this was the only page
    return cards


def now_iso(ts: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts))


def fallback_description(name: str, brand: str, category: str) -> str:
    """A truthful description for a product whose page has none: only what is known (name, brand,
    section). No invented specifications."""
    name = (name or "").strip()
    bits = []
    if brand:
        bits.append(f"من {brand}")
    if category:
        bits.append(f"ضمن قسم {category}")
    first = name + (" — " + "، ".join(bits) if bits else "") + "."
    return f"{first}\nمتوفر لدى النخبة للإلكترونات. للاستفسار عن المواصفات والتوفر تواصل معنا."


_EN_WORDS = {"the", "and", "with", "for", "is", "of", "to", "in", "your", "a", "an", "this", "that", "from", "up", "it", "on", "are", "you", "features"}


def guess_language(text: str) -> str:
    """'ar', 'en' or 'other' (Spanish, Italian, Slovenian ...). A rough guess, used only for the report."""
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return "other"
    arabic = sum(1 for ch in letters if "\u0600" <= ch <= "\u06FF")
    if arabic / len(letters) >= 0.3:
        return "ar"
    words = re.findall(r"[a-zA-Z']+", text.lower())
    if not words:
        return "other"
    if len(words) < 12 and all(ord(ch) < 128 or ch in "–—’‘“”•⭐✅" for ch in text):
        return "en"  # a short plain-ASCII text (a model name, a one-line spec): too short to tell, not flagged
    hits = sum(1 for w in words if w in _EN_WORDS)
    return "en" if hits / len(words) >= 0.08 else "other"


def build_quality(
    catalog: Dict[str, Any],
    full: Dict[int, Dict[str, Any]],
    details: Dict[int, Dict[str, Any]],
    images_state: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """A work list for the store team: what the website itself is still missing."""
    prods = catalog["products"]
    no_brand = [{"id": p["id"], "name": p["name"]} for p in prods if not p["brand"]]
    pending, missing, other_lang, short = [], [], [], []
    from_site = 0
    for p in prods:
        f = full[p["id"]]
        row = {"id": p["id"], "name": p["name"], "url": p["url"]}
        if f.get("description_source") == "site":
            from_site += 1
            lang = guess_language(f["description"])
            if lang == "other":
                other_lang.append(dict(row, language=lang))
            if len(f["description"]) < 40:
                short.append(row)
        elif (details.get(p["id"]) or {}).get("v") == PARSE_VERSION:
            missing.append(row)
        else:
            pending.append(row)
    by_issue: Dict[str, List[Dict[str, Any]]] = {}
    cleaned = 0
    for p in prods:
        st = (images_state or {}).get(str(p["id"])) or {}
        if st.get("ok") and st.get("action") == "cleaned" and not st.get("issues"):
            cleaned += 1
        for issue in st.get("issues", []):
            by_issue.setdefault(issue, []).append({"id": p["id"], "name": p["name"], "url": p["url"]})
    return {
        "built_at": catalog["built_at"],
        "products": len(prods),
        "images": {"cleaned_ok": cleaned, "problems": by_issue},
        "brands": {"with_brand": len(prods) - len(no_brand), "without_brand": no_brand},
        "descriptions": {
            "from_website": from_site,
            "missing_on_website": missing,
            "not_read_yet": len(pending),
            "not_arabic_or_english": other_lang,
            "very_short": short,
        },
    }


IMAGE_ISSUE_TITLES = {
    "no_photo": "منتجات بلا صورة في الموقع (يظهر مكانها شعار المتجر؛ ارفع صورة المنتج في أودو)",
    "background_not_plain": "صور خلفيتها ليست بيضاء ولا سادة (يُفضَّل رفع صورة منتج على خلفية بيضاء)",
    "low_resolution": "صور منخفضة الدقة (أقل من 400 بكسل)",
    "odd_shape": "صور عريضة أو طويلة جداً (بنر أو صورة إعلانية)",
    "blank": "صور شبه فارغة",
    "unreadable": "صور تعذّرت قراءتها",
    "unreachable": "صور لم يردّ الموقع بها",
}


def quality_html(q: Dict[str, Any], site: str) -> str:
    def rows(items: List[Dict[str, Any]], link: bool = True) -> str:
        out = []
        for it in items:
            name = (it.get("name") or "").replace("<", "&lt;")
            if link and it.get("url"):
                href = absolute(site, it["url"])
                out.append(f'<tr><td>{it["id"]}</td><td><a href="{href}">{name}</a></td></tr>')
            else:
                out.append(f'<tr><td>{it["id"]}</td><td>{name}</td></tr>')
        return "".join(out)

    d = q["descriptions"]
    return (
        "<!doctype html><html lang=ar dir=rtl><meta charset=utf-8><title>قائمة عمل الكتالوج</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:900px;margin:24px auto;padding:0 16px}"
        "table{border-collapse:collapse;width:100%;margin-bottom:28px}td,th{border:1px solid #ddd;padding:6px 8px;text-align:right}"
        "h2{margin-top:32px}</style>"
        f"<h1>قائمة عمل الكتالوج</h1><p>آخر تحديث: {q['built_at']} · عدد المنتجات: {q['products']}</p>"
        f"<h2>منتجات بلا وصف في الموقع ({len(d['missing_on_website'])})</h2>"
        "<p>يعرض التطبيق لها وصفاً مبسّطاً مؤقتاً. أضف الوصف في أودو (حقل الوصف التفصيلي لصفحة المنتج) فيظهر في التطبيق تلقائياً.</p>"
        f"<table><tr><th>الرقم</th><th>المنتج</th></tr>{rows(d['missing_on_website'])}</table>"
        f"<h2>أوصاف بلغة غير العربية والإنجليزية ({len(d['not_arabic_or_english'])})</h2>"
        "<p>تقدير تقريبي بالآلة، يُراجع يدوياً.</p>"
        f"<table><tr><th>الرقم</th><th>المنتج</th></tr>{rows(d['not_arabic_or_english'])}</table>"
        + "".join(
            f"<h2>{IMAGE_ISSUE_TITLES.get(k, k)} ({len(v)})</h2>"
            f"<table><tr><th>الرقم</th><th>المنتج</th></tr>{rows(v)}</table>"
            for k, v in sorted(q.get("images", {}).get("problems", {}).items())
        )
        + f"<h2>أوصاف قصيرة جداً ({len(d['very_short'])})</h2>"
        f"<table><tr><th>الرقم</th><th>المنتج</th></tr>{rows(d['very_short'])}</table>"
        f"<h2>منتجات بلا ماركة معروفة ({len(q['brands']['without_brand'])})</h2>"
        f"<table><tr><th>الرقم</th><th>المنتج</th></tr>{rows(q['brands']['without_brand'], link=False)}</table>"
        "</html>"
    )


def build_outputs(
    site: str,
    cards: List[Card],
    cat_of: Dict[int, Tuple[int, str]],
    brand_of: Dict[int, str],
    details: Dict[int, Dict[str, Any]],
    first_seen: Dict[int, float],
    bootstrap: bool,
    now: float,
    new_days: int = 14,
    clean_images: Optional[Dict[int, str]] = None,
    no_photo: Optional[set] = None,
) -> Tuple[Dict[str, Any], Dict[int, Dict[str, Any]]]:
    products: List[Dict[str, Any]] = []
    full: Dict[int, Dict[str, Any]] = {}
    cat_counts: Dict[int, int] = {}
    cat_names: Dict[int, str] = {}
    cat_image: Dict[int, str] = {}

    for c in cards:
        d = details.get(c.id, {})
        stock = d.get("stock") or "available"
        cid, cname = cat_of.get(c.id, (0, ""))
        seen_at = first_seen.get(c.id)
        title = c.name or d.get("name") or ""
        # The maker named in the product name is the most reliable source; the shop's own filter
        # label (written the usual way) is the fallback.
        brand = detect_brand(title) or canonical_brand(brand_of.get(c.id, ""))
        watched = bool(seen_at) and seen_at > 0  # 0 means "already there when we started watching"
        is_new = watched and (now - seen_at) < new_days * 86400
        original = absolute(site, f"/web/image/product.template/{c.id}/image_512")
        has_photo = c.id not in (no_photo or set())
        image = ((clean_images or {}).get(c.id) or original) if has_photo else ""
        item = {
            "id": c.id,
            "name": c.name or d.get("name") or "",
            "price": c.price,
            "old_price": c.old_price if (c.old_price and c.old_price > c.price) else None,
            "image_url": image,
            "category_id": cid,
            "category_name": cname,
            "brand": brand,
            "sku": d.get("sku", "") or "",
            "stock": stock,
            "url": c.href,
            "is_new": bool(is_new),
            "added_at": now_iso(seen_at) if watched else None,
        }
        products.append(item)
        if cid:
            cat_counts[cid] = cat_counts.get(cid, 0) + 1
            cat_names[cid] = cname
            if stock != "out" and cid not in cat_image and image:
                cat_image[cid] = image
        gallery = list(d.get("images") or [original])
        if not has_photo:
            gallery = []
        elif image != original:
            # the main picture is the square one; the product's other pictures stay as they are
            gallery = [image] + [g for g in gallery if not _is_main_picture(g)]
        site_desc = (d.get("description") or "").strip()
        if site_desc:
            description, source = site_desc, "site"
        else:
            description, source = fallback_description(item["name"], brand, cname), "generated"
        full[c.id] = dict(item, description=description, description_source=source, images=gallery, specifications={})

    categories = [
        {"id": cid, "name": cat_names[cid], "image_url": cat_image.get(cid), "count": n}
        for cid, n in sorted(cat_counts.items(), key=lambda kv: -kv[1])
    ]
    brand_counts: Dict[str, int] = {}
    for p in products:
        if p["brand"]:
            brand_counts[p["brand"]] = brand_counts.get(p["brand"], 0) + 1
    # Brands with the other spellings a shopper types (Arabic <-> Latin), most products first.
    brand_list = [
        {"name": n, "count": c, "aliases": brand_aliases(n)}
        for n, c in sorted(brand_counts.items(), key=lambda kv: (-kv[1], kv[0].lower()))
    ]
    catalog = {
        "built_at": now_iso(now), "source": "public-website", "products": products,
        "categories": categories, "brands": brand_list,
    }
    return catalog, full


IMAGE_RETRY_SECONDS = 6 * 3600
PLACEHOLDER_MIN_COPIES = 10  # identical pictures on this many products = the website's placeholder


def image_source_path(pid: int) -> str:
    return f"/web/image/product.template/{pid}/image_1024"


def sync_images(
    http: Http,
    ids: List[int],
    images_state: Dict[str, Dict[str, Any]],
    prev_dir: str,
    out_dir: str,
    revalidate: int,
    deadline: float,
    log=print,
) -> Dict[str, Dict[str, Any]]:
    """Square, white-background versions of the product pictures, written to <out_dir>/<id>.webp.

    * a picture that was never made (or whose file is gone) is made first;
    * the others are copied from the previous publication, and the `revalidate` ones checked longest
      ago are asked "has it changed?" (If-None-Match, a tiny answer when it has not);
    * a picture that cannot be read keeps its original address (nothing is written for it).
    Only GET requests, one at a time, at the same slow pace as the pages."""
    try:
        from images import IMAGE_VERSION, normalize_image
    except ImportError:  # pragma: no cover
        from crawler.images import IMAGE_VERSION, normalize_image

    os.makedirs(out_dir, exist_ok=True)
    now = time.time()

    def prev_file(pid: int) -> str:
        return os.path.join(prev_dir, f"{pid}.webp") if prev_dir else ""

    def have_prev(pid: int) -> bool:
        f = prev_file(pid)
        st = images_state.get(str(pid)) or {}
        return (bool(f) and os.path.exists(f) and bool(st.get("ok")) and not st.get("no_photo")
                and st.get("iv") == IMAGE_VERSION)

    def carry(pid: int) -> None:
        shutil.copyfile(prev_file(pid), os.path.join(out_dir, f"{pid}.webp"))

    missing, known = [], []
    for pid in ids:
        st = images_state.get(str(pid)) or {}
        if have_prev(pid):
            known.append(pid)
        elif not st or st.get("iv") != IMAGE_VERSION or now - float(st.get("checked_at", 0)) > IMAGE_RETRY_SECONDS:
            missing.append(pid)
    known.sort(key=lambda i: float((images_state.get(str(i)) or {}).get("checked_at", 0)))
    check_now = set(known[: max(0, revalidate)])
    for pid in known:
        if pid not in check_now:
            carry(pid)

    made = unchanged = failed = 0
    out_of_time = False
    for pid in missing + [i for i in known if i in check_now]:
        if out_of_time or time.time() > deadline:
            if not out_of_time:
                log("Time limit reached: the rest of the pictures are done in the next run.")
            out_of_time = True
            if have_prev(pid):
                carry(pid)
            continue
        st = images_state.get(str(pid)) or {}
        prev_ok = have_prev(pid)
        try:
            status, data, meta = http.get_image(
                image_source_path(pid),
                etag=st.get("etag", "") if prev_ok else "",
                last_modified=st.get("last_modified", "") if prev_ok else "",
            )
        except urllib.error.HTTPError as e:
            failed += 1
            log(f"  picture {pid} skipped ({e.code}).")
            if prev_ok:
                carry(pid)
            else:
                images_state[str(pid)] = {"ok": False, "checked_at": time.time(), "issues": ["unreachable"]}
            continue
        except urllib.error.URLError as e:
            failed += 1
            log(f"  picture {pid} skipped ({e}).")
            if prev_ok:
                carry(pid)
            continue
        if status == 304 and prev_ok:
            carry(pid)
            st["checked_at"] = time.time()
            images_state[str(pid)] = st
            unchanged += 1
            continue
        try:
            webp, info = normalize_image(data)
        except ValueError:
            failed += 1
            if prev_ok:
                carry(pid)
            else:
                images_state[str(pid)] = {"ok": False, "checked_at": time.time(), "issues": ["unreadable"]}
            continue
        with open(os.path.join(out_dir, f"{pid}.webp"), "wb") as fh:
            fh.write(webp)
        images_state[str(pid)] = {
            "ok": True, "iv": IMAGE_VERSION, "checked_at": time.time(), "hash": hashlib.md5(data).hexdigest()[:16],
            "etag": meta.get("etag", ""),
            "last_modified": meta.get("last_modified", ""), "source": info["source"],
            "action": info["action"], "issues": info["issues"],
        }
        made += 1
    # The website serves ONE "no picture" placeholder for every product that has none. The same
    # picture found on many products is that placeholder: such a product is shown with the app's own
    # logo placeholder instead, and listed so the team can upload a photo.
    copies: Dict[str, int] = {}
    for pid in ids:
        st = images_state.get(str(pid)) or {}
        if st.get("ok") and st.get("hash"):
            copies[st["hash"]] = copies.get(st["hash"], 0) + 1
    shared = {h for h, n in copies.items() if n >= PLACEHOLDER_MIN_COPIES}
    for pid in ids:
        st = images_state.get(str(pid)) or {}
        if st.get("ok") and st.get("hash") in shared:
            st["no_photo"] = True
            st["issues"] = ["no_photo"]
            try:
                os.remove(os.path.join(out_dir, f"{pid}.webp"))
            except FileNotFoundError:
                pass
            images_state[str(pid)] = st
    log(f"Pictures: {made} made, {unchanged} unchanged, {failed} unreadable, "
        f"{sum(1 for p in ids if (images_state.get(str(p)) or {}).get('no_photo'))} products without a photo.")
    return images_state


def pick_refresh(ids: List[int], checked_at: Dict[int, float], budget: int) -> List[int]:
    """Products never checked first, then the ones checked longest ago."""
    ordered = sorted(ids, key=lambda i: (checked_at.get(i, 0.0), i))
    return ordered[:budget]


def load_json(path_or_url: str, http: Optional[Http] = None) -> Optional[Dict[str, Any]]:
    try:
        if path_or_url.startswith("http"):
            req = urllib.request.Request(path_or_url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        with open(path_or_url, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def write_json(path: str, data: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))


def run(args: argparse.Namespace, log=print) -> int:
    site = args.site.rstrip("/")
    prefix = args.lang_prefix.rstrip("/")
    http = Http(site, min_interval=args.interval)
    started = time.time()

    if not http.robots_allow(f"{prefix}/shop"):
        log("robots.txt of the website does not allow reading /shop: nothing was read.")
        return 3

    prev_state = load_json(args.prev_state) if args.prev_state else None
    prev_state = prev_state if isinstance(prev_state, dict) else {}
    if prev_state.get("products") and prev_state.get("schema") != STATE_SCHEMA:
        # Written by an older version of the reader: what it learnt about availability is kept,
        # but categories and brands are read again (the old brand list was wrong).
        prev_state = dict(prev_state, category_of={}, brand_of={}, mapped_at=0)
    bootstrap = not prev_state.get("products")
    pstate: Dict[str, Dict[str, Any]] = prev_state.get("products", {}) if not bootstrap else {}
    details: Dict[int, Dict[str, Any]] = {int(k): v.get("detail", {}) for k, v in pstate.items()}
    checked_at: Dict[int, float] = {int(k): float(v.get("checked_at", 0)) for k, v in pstate.items()}
    first_seen: Dict[int, float] = {int(k): float(v.get("first_seen", 0)) for k, v in pstate.items()}
    cat_of: Dict[int, Tuple[int, str]] = {int(k): (int(v[0]), v[1]) for k, v in prev_state.get("category_of", {}).items()}
    brand_of: Dict[int, str] = {int(k): v for k, v in prev_state.get("brand_of", {}).items()}
    mapped_at = float(prev_state.get("mapped_at", 0))

    try:
        log("Reading the shop list ...")
        cards = crawl_listing(http, prefix, max_pages=args.max_pages)
        if len(cards) < args.min_products:
            log(f"Only {len(cards)} products found (expected at least {args.min_products}): keeping the previous data.")
            return 2
        ids = [c.id for c in cards]
        log(f"{len(cards)} products on the shop list.")

        for pid in ids:
            first_seen.setdefault(pid, 0.0 if bootstrap else started)

        new_ids = [i for i in ids if i not in cat_of]
        remap = bootstrap or bool(new_ids) or (started - mapped_at) > args.remap_hours * 3600
        if remap:
            log("Reading categories and brands ...")
            shop_html = http.get(f"{prefix}/shop")
            cats = parse_categories(shop_html)
            new_cat_of: Dict[int, Tuple[int, str]] = {}
            for cat in cats:
                try:
                    cat_cards = crawl_listing(http, prefix, category_href=cat.href, max_pages=args.max_pages)
                except (urllib.error.HTTPError, urllib.error.URLError) as e:
                    log(f"  category {cat.id} skipped ({e}).")
                    continue
                for card in cat_cards:
                    new_cat_of.setdefault(card.id, (cat.id, cat.name))
            brands = parse_brand_filters(shop_html)
            if brands and not http.robots_allow(f"{prefix}/shop?{BRAND_QUERY}={brands[0].value}"):
                log("robots.txt does not allow the brand filter pages: brands are skipped.")
                brands = []
            new_brand_of: Dict[int, str] = {}
            for b in brands:
                q = urllib.parse.urlencode({BRAND_QUERY: b.value})
                try:
                    brand_cards = crawl_listing(http, prefix, query=q, max_pages=args.max_pages)
                except (urllib.error.HTTPError, urllib.error.URLError) as e:
                    log(f"  brand {b.name} skipped ({e}).")
                    continue
                if len(brands) > 1 and len(brand_cards) >= 0.9 * len(ids):
                    # The shop ignored the filter and returned (almost) everything: a wrong brand on
                    # every product is worse than no brand, so this brand is not used.
                    log(f"  brand {b.name} skipped (the filter returned {len(brand_cards)} of {len(ids)} products).")
                    continue
                for card in brand_cards:
                    new_brand_of.setdefault(card.id, b.name)
            if brands:
                # The shop's own brand filter lists brands but (today) finds no products for them, so
                # a brand is also taken from the product name when a listed brand is written in it.
                labels = [b.name for b in brands]
                for card in cards:
                    if card.id not in new_brand_of:
                        guessed = infer_brand(card.name, labels)
                        if guessed:
                            new_brand_of[card.id] = guessed
            if new_cat_of:
                for pid in ids:
                    # products that belong to no public category are remembered too (category 0),
                    # otherwise they would look "new" on every run and force a re-read each hour
                    new_cat_of.setdefault(pid, (0, ""))
                cat_of = new_cat_of
            brand_of = new_brand_of or brand_of
            mapped_at = started
            log(f"{len(cats)} categories, {len(brands)} brands read.")

        # Pages read by an older version of the reader are read again (it now knows more), first.
        stale = [i for i in ids if details.get(i, {}).get("v") != PARSE_VERSION]
        budget = len(ids) if bootstrap else max(args.budget, min(len(stale), 1500))
        by_id = {c.id: c for c in cards}
        todo = pick_refresh(
            ids, {i: (0.0 if i in set(stale) else checked_at.get(i, 0.0)) for i in ids}, budget
        )
        log(f"Checking the availability of {len(todo)} product pages ...")
        done = 0
        for pid in todo:
            card = by_id[pid]
            try:
                html = http.get(card.href)
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    continue
                log(f"  product {pid} skipped ({e.code}).")
                continue
            except urllib.error.URLError as e:
                log(f"  product {pid} skipped ({e}).")
                continue
            parsed = parse_product(html, site)
            if parsed.get("stock") is None and details.get(pid, {}).get("stock"):
                parsed["stock"] = details[pid]["stock"]
            details[pid] = parsed
            checked_at[pid] = time.time()
            done += 1
            if done % 100 == 0:
                log(f"  {done}/{len(todo)}")
            if time.time() - started > args.max_minutes * 60:
                log("Time limit reached: the rest is checked in the next run.")
                break

        images_state: Dict[str, Dict[str, Any]] = dict(prev_state.get("images", {}))
        clean_images: Dict[int, str] = {}
        no_photo: set = set()
        public_base = (getattr(args, "public_base", "") or "").rstrip("/")
        if public_base:
            if http.robots_allow(image_source_path(ids[0])):
                log("Making the square product pictures ...")
                img_dir = os.path.join(args.out, "v1", "img")
                images_state = sync_images(
                    http, ids, images_state, getattr(args, "prev_images", "") or "", img_dir,
                    revalidate=getattr(args, "image_budget", 150), deadline=started + args.max_minutes * 60, log=log,
                )
                clean_images = {
                    pid: f"{public_base}/v1/img/{pid}.webp"
                    for pid in ids if os.path.exists(os.path.join(img_dir, f"{pid}.webp"))
                }
                no_photo = {int(k) for k, v in images_state.items() if k.isdigit() and v.get("no_photo")}
            else:
                log("robots.txt does not allow the product pictures: the original pictures are used.")
    except Blocked as e:
        log(f"The website asked us to slow down ({e}). Stopping; the previous data stays online.")
        return 4

    # Products that make no sense (a placeholder price, a price with a typing mistake) stay out of the app.
    shown, hidden = split_publishable(cards, load_rules(getattr(args, "rules_file", "") or None))
    for card, why in hidden:
        log(f"  hidden from the app: {card.id} {card.name[:50]} - {why}")
    log(f"{len(hidden)} products hidden from the app.")
    catalog, full = build_outputs(
        site, shown, cat_of, brand_of, details, first_seen, bootstrap, time.time(),
        clean_images=clean_images, no_photo=no_photo,
    )
    out = args.out
    with_logo = publish_logos(out, catalog["brands"], public_base, getattr(args, "logo_dir", "") or None)
    log(f"{with_logo} of {len(catalog['brands'])} brands have a logo.")
    # The home-screen slides: a slide with a problem is left out and reported, it never stops the refresh.
    slide_count, slide_problems = publish_banners(out, public_base, getattr(args, "banner_dir", "") or None)
    for problem in slide_problems:
        log(f"  slide skipped: {problem}")
    log(f"{slide_count} home-screen slides published.")
    write_json(os.path.join(out, "v1", "catalog.json"), catalog)
    for pid, item in full.items():
        write_json(os.path.join(out, "v1", "products", f"{pid}.json"), item)
    state = {
        "schema": STATE_SCHEMA,
        "built_at": catalog["built_at"],
        "mapped_at": mapped_at,
        "category_of": {str(k): [v[0], v[1]] for k, v in cat_of.items() if k in set(ids)},
        "brand_of": {str(k): v for k, v in brand_of.items() if k in set(ids)},
        "images": {k: v for k, v in images_state.items() if k.isdigit() and int(k) in set(ids)},
        "products": {
            str(i): {"detail": details.get(i, {}), "checked_at": checked_at.get(i, 0), "first_seen": first_seen.get(i, 0.0)}
            for i in ids
        },
    }
    write_json(os.path.join(out, "v1", "state.json"), state)
    quality = build_quality(catalog, full, details, images_state)
    write_json(os.path.join(out, "v1", "quality.json"), quality)
    with open(os.path.join(out, "quality.html"), "w", encoding="utf-8") as fh:
        fh.write(quality_html(quality, site))
    with open(os.path.join(out, ".nojekyll"), "w") as fh:
        fh.write("")
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(
            "<!doctype html><meta charset=utf-8><title>Al-Nukhba catalogue</title>"
            f"<p>Catalogue data for the Al-Nukhba Electronics app. Built {catalog['built_at']}. "
            f"{len(ids)} products. <a href='v1/catalog.json'>v1/catalog.json</a></p>"
        )
    out_count = sum(1 for p in catalog["products"] if p["stock"] == "out")
    log(f"Done: {len(ids)} products ({out_count} sold out), {http.requests} page requests, "
        f"{int(time.time() - started)} seconds.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--site", default=os.environ.get("SITE", "https://www.alnukhbastore.com"))
    ap.add_argument("--lang-prefix", default=os.environ.get("LANG_PREFIX", "/ar"))
    ap.add_argument("--out", default="site")
    ap.add_argument("--prev-state", default=os.environ.get("PREV_STATE", ""),
                    help="URL or file of the state.json written by the previous run")
    ap.add_argument("--budget", type=int, default=int(os.environ.get("BUDGET", "300")),
                    help="product pages to re-check per run after the first full run")
    ap.add_argument("--interval", type=float, default=float(os.environ.get("INTERVAL", "1.1")),
                    help="minimum seconds between two requests")
    ap.add_argument("--max-pages", type=int, default=200)
    ap.add_argument("--min-products", type=int, default=int(os.environ.get("MIN_PRODUCTS", "50")))
    ap.add_argument("--remap-hours", type=float, default=6.0)
    ap.add_argument("--max-minutes", type=float, default=float(os.environ.get("MAX_MINUTES", "150")))
    ap.add_argument("--public-base", default=os.environ.get("PUBLIC_BASE", ""),
                    help="public address of the published folder; when given, square product pictures are made and used")
    ap.add_argument("--prev-images", default=os.environ.get("PREV_IMAGES", ""),
                    help="folder with the pictures of the previous publication (v1/img)")
    ap.add_argument("--image-budget", type=int, default=int(os.environ.get("IMAGE_BUDGET", "150")),
                    help="already-made pictures to ask the website about again per run")
    ap.add_argument("--banner-dir", default=os.environ.get("BANNER_DIR", ""),
                    help="folder with banners.json and the slide pictures (default: banners/ of the repository)")
    ap.add_argument("--rules-file", default=os.environ.get("RULES_FILE", ""),
                    help="products to keep out of the app (default: catalog_rules.json of the repository)")
    ap.add_argument("--logo-dir", default=os.environ.get("LOGO_DIR", ""),
                    help="folder with the brand logos (default: brand-logos/ of the repository)")
    args = ap.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
