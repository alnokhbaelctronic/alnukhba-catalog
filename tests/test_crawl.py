import json
import os
import sys
import time
import types
import urllib.error

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "crawler"))
import crawl  # noqa: E402


# --------------------------------------------------------------------------------------------
# Sample pages shaped like the Odoo 19 shop of the store (structure observed on the live site)
# --------------------------------------------------------------------------------------------
def card(pid, name, price, old=None, slug="item"):
    old_html = f'<del class="text-muted me-1"><span class="oe_currency_value">{old}</span></del>' if old else ""
    return f"""
    <div class="oe_product g-col-6" data-name="&#1575;&#1604;&#1605;&#1606;&#1578;&#1580;">
      <form role="article" aria-label="{name}"><div class="oe_product_cart">
        <a class="oe_product_image_link" title="{name}" href="/ar/shop/{slug}-{pid}?category=1"><img class="oe_product_image_img" src="/web/image/product.template/{pid}/image_512"/></a>
        <div class="o_wsale_product_information">
          <h2 class="o_wsale_products_item_title text-break"><a href="/ar/shop/{slug}-{pid}"><span>{name}</span></a></h2>
          <div class="product_price">{old_html}<span class="oe_currency_value">{price}</span> ل.د</div>
        </div>
      </div></form>
    </div>"""


def listing(cards, last_page=1, extra=""):
    pager = "".join(f'<li class="page-item"><a class="page-link" href="/ar/shop/page/{n}">{n}</a></li>' for n in range(1, last_page + 1))
    return f"<html><body>{extra}<div class='grid'>{''.join(cards)}</div><ul class='pagination'>{pager}</ul></body></html>"


SIDEBAR = """
<nav><ul class="nav">
  <li><a href="/ar/shop">كافة المنتجات</a></li>
  <li><a href="/ar/shop/category/gaming-2">الكمبيوتر والجيمينج</a>
      <ul><li><a href="/ar/shop/category/cases-5">كيسات</a></li></ul></li>
  <li><a href="/ar/shop/category/audio-3">اجهزة الصوت</a></li>
</ul></nav>
<div class="accordion">
  <div class="accordion-item">
    <h2 class="accordion-header"><button><b>العلامة التجارية</b></button></h2>
    <div class="accordion-body">
      <input type="checkbox" name="attribute_value" value="9-1" id="9-1"/><label for="9-1">Apple</label>
      <input type="checkbox" name="attribute_value" value="9-3" id="9-3"/><label for="9-3">Jbl</label>
    </div>
  </div>
  <div class="accordion-item">
    <h2 class="accordion-header"><button><b>اللون</b></button></h2>
    <div class="accordion-body"><input type="checkbox" name="attribute_value" value="4-7" id="4-7"/><label for="4-7">أسود</label></div>
  </div>
</div>"""


def product_page(availability="InStock", name="هيكل XPG", desc="وصف<br>طويل", extra_imgs=True):
    ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": name,
        "description": desc,
        "offers": {"@type": "Offer", "price": 595.0, "priceCurrency": "LYD", "availability": f"https://schema.org/{availability}"},
    }
    org = {"@context": "http://schema.org", "@type": "Organization", "name": "Al-Nukhba"}
    imgs = """
      <img src="/web/image/product.product/75/image_1920/main-name?unique=ab"/>
      <img src="/web/image/product.image/9/image_1920/front?unique=cd"/>
      <div class="indicators"><img src="/web/image/product.product/75/image_128/main-name"/>
      <img src="/web/image/product.image/9/image_128/front"/></div>""" if extra_imgs else ""
    return f"""<html><head>
      <script type="application/ld+json">{json.dumps(org)}</script>
      <script type="application/ld+json">{json.dumps([ld])}</script></head>
      <body><nav><ol class="breadcrumb"><li>كل المنتجات</li><li>كيسات</li></ol></nav>
      <div id="o-carousel-product">{imgs}</div></body></html>"""


# --------------------------------------------------------------------------------------------
# Parsers
# --------------------------------------------------------------------------------------------
def test_parse_number_understands_store_prices_and_arabic_digits():
    assert crawl.parse_number("1,590.000 ل.د") == 1590.0
    assert crawl.parse_number("45.000") == 45.0
    assert crawl.parse_number("١٬٥٩٠٫٥") == 1590.5
    assert crawl.parse_number("اتصل بنا") is None


def test_parse_listing_reads_id_name_price_and_discount():
    cards = crawl.parse_listing(listing([card(75, "هيكل كمبيوتر", "495.000", old="595.000"), card(76, "كيس", "45.000")]))
    assert [c.id for c in cards] == [75, 76]
    assert cards[0].name == "هيكل كمبيوتر"
    assert cards[0].price == 495.0 and cards[0].old_price == 595.0
    assert cards[1].price == 45.0 and cards[1].old_price is None
    assert cards[0].href == "/ar/shop/item-75"


def test_parse_listing_never_uses_the_page_builder_label_as_the_name():
    # the live shop puts data-name="المنتج" ("Product") on every card; the real name is elsewhere
    cards = crawl.parse_listing(listing([card(7, "أريكة ألعاب Cougar", "1,590.000")]))
    assert cards[0].name == "أريكة ألعاب Cougar" and cards[0].name != "المنتج"
    # when the visible title is missing the accessible label / link title are used
    html = listing([card(8, "كيس XPG", "10.000")]).replace('class="o_wsale_products_item_title text-break"', 'class="x"')
    html = html.replace("<h2 class=\"x\"><a href=\"/ar/shop/item-8\"><span>كيس XPG</span></a></h2>", "")
    assert crawl.parse_listing(html)[0].name == "كيس XPG"


def test_parse_last_page():
    assert crawl.parse_last_page(listing([], last_page=61)) == 61
    assert crawl.parse_last_page(listing([], last_page=1)) == 1
    assert crawl.parse_last_page("<html></html>") == 1


def test_categories_keep_only_the_top_level():
    cats = crawl.parse_categories(SIDEBAR.replace('<li><a href="/ar/shop">كافة المنتجات</a></li>', ""))
    assert {c.id for c in cats} == {2, 3}
    assert {c.name for c in cats} == {"الكمبيوتر والجيمينج", "اجهزة الصوت"}


def test_category_names_take_only_the_arabic_wording_of_the_bilingual_menu():
    html = """<ul>
      <li><a href="/ar/shop/category/electronics-267"><span class="anx-mm-icon"><svg><path d="M1"/></svg></span>
        <span class="anx-mm-label anx-lang-en">Electronics</span><span class="anx-mm-label anx-lang-ar">الإلكترونيات</span></a></li>
      <li><a href="/ar/shop/category/bags-179"><span class="anx-lang-en">Bags</span> حقائب</a></li>
    </ul>"""
    cats = {c.id: c.name for c in crawl.parse_categories(html)}
    assert cats == {267: "الإلكترونيات", 179: "حقائب"}


def test_brand_filters_only_from_the_brand_group():
    brands = crawl.parse_brand_filters(SIDEBAR)
    assert [(b.value, b.name) for b in brands] == [("9-1", "Apple"), ("9-3", "Jbl")]


@pytest.mark.parametrize("raw,expected", [
    ("https://schema.org/InStock", "available"),
    ("https://schema.org/OutOfStock", "out"),
    ("http://schema.org/LimitedAvailability", "low"),
    ("https://schema.org/PreOrder", "on_request"),
    ("", None),
    ("https://schema.org/Strange", None),
])
def test_map_availability(raw, expected):
    assert crawl.map_availability(raw) == expected


def test_parse_product_status_description_and_gallery():
    d = crawl.parse_product(product_page("OutOfStock"), "https://www.alnukhbastore.com")
    assert d["stock"] == "out"
    assert d["name"] == "هيكل XPG"
    assert d["description"] == "وصف\nطويل"
    # one entry per picture (the small thumbnails are the same pictures), large size 1024
    assert d["images"] == [
        "https://www.alnukhbastore.com/web/image/product.product/75/image_1024/main-name",
        "https://www.alnukhbastore.com/web/image/product.image/9/image_1024/front",
    ]
    assert crawl.parse_product(product_page("InStock"), "https://x.test")["stock"] == "available"


def test_parse_product_without_structured_data_has_no_status():
    d = crawl.parse_product("<html><body>nothing</body></html>", "https://x.test")
    assert d["stock"] is None and d["images"] == []


# --------------------------------------------------------------------------------------------
# Whole run against a fake website (no network)
# --------------------------------------------------------------------------------------------
class FakeSite:
    """Serves the pages of a tiny shop: 3 products over two pages, 2 categories, 2 brands."""

    def __init__(self):
        self.hits = []
        self.block = False
        self.sold_out = {2}
        self.products = {
            1: ("هاتف", "1,850.000", "9-1", 2),
            2: ("سماعة", "99.000", "9-3", 3),
            3: ("كيس", "495.000", "9-1", 2),
        }

    def page_for(self, ids, last, page):
        return listing([card(i, self.products[i][0], self.products[i][1]) for i in ids], last_page=last)

    def get(self, path):
        self.hits.append(path)
        if self.block:
            raise crawl.Blocked("429")
        p = path.split("?")[0]
        q = path.split("?")[1] if "?" in path else ""
        if p == "/robots.txt":
            return "User-agent: *\nAllow: /\n"
        if "category/gaming-2" in p:
            return self.page_for([1, 3], 1, 1)
        if "category/audio-3" in p:
            return self.page_for([2], 1, 1)
        # Only the address parameter the real shop understands ("attribute_values") filters; the
        # misspelt one is ignored by the shop and returns the full list, as the live site does.
        if "attribute_values=9-1" in q:
            return self.page_for([1, 3], 1, 1)
        if "attribute_values=9-3" in q:
            return self.page_for([2], 1, 1)
        if p.endswith("/shop"):
            return listing([card(i, self.products[i][0], self.products[i][1]) for i in (1, 2)], last_page=2, extra=SIDEBAR)
        if p.endswith("/shop/page/2"):
            return self.page_for([3], 2, 2)
        pid = crawl.trailing_id(p)
        if pid in self.products:
            return product_page("OutOfStock" if pid in self.sold_out else "InStock", name=self.products[pid][0])
        raise urllib.error.HTTPError(path, 404, "nf", {}, None)


def run_with(fake, tmp_path, prev=None, **overrides):
    out = tmp_path / "site"
    args = types.SimpleNamespace(
        site="https://www.alnukhbastore.com", lang_prefix="/ar", out=str(out),
        prev_state=str(prev) if prev else "", budget=1, interval=0.0, max_pages=10,
        min_products=1, remap_hours=6.0, max_minutes=5.0,
    )
    for k, v in overrides.items():
        setattr(args, k, v)
    original = crawl.Http.get
    crawl.Http.get = lambda self, path: fake.get(path)
    try:
        code = crawl.run(args, log=lambda *_: None)
    finally:
        crawl.Http.get = original
    return code, out


def test_first_run_builds_catalogue_details_categories_brands_and_status(tmp_path):
    fake = FakeSite()
    code, out = run_with(fake, tmp_path)
    assert code == 0
    cat = json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in cat["products"]}
    assert set(by_id) == {1, 2, 3}
    assert by_id[2]["stock"] == "out" and by_id[1]["stock"] == "available"
    assert by_id[1]["price"] == 1850.0
    assert by_id[1]["brand"] == "Apple" and by_id[2]["brand"] == "JBL"
    assert by_id[1]["category_name"] == "الكمبيوتر والجيمينج" and by_id[2]["category_id"] == 3
    assert by_id[1]["image_url"] == "https://www.alnukhbastore.com/web/image/product.template/1/image_512"
    assert by_id[1]["is_new"] is False and by_id[1]["added_at"] is None  # present before we started watching
    cats = {c["id"]: c for c in cat["categories"]}
    assert cats[2]["count"] == 2 and cats[3]["count"] == 1
    assert cats[3]["image_url"] is None  # its only product is sold out
    detail = json.loads((out / "v1" / "products" / "1.json").read_text(encoding="utf-8"))
    assert detail["description"] == "وصف\nطويل" and len(detail["images"]) == 2
    # nothing but plain GETs of public pages
    assert all(h.startswith("/") for h in fake.hits)


def test_second_run_rechecks_only_the_budget_and_flags_new_products(tmp_path):
    fake = FakeSite()
    code, out = run_with(fake, tmp_path)
    assert code == 0
    state = out / "v1" / "state.json"
    # a new product appears and product 2 comes back in stock
    fake.products[4] = ("شاحن", "60.000", "9-1", 2)
    fake.sold_out = set()
    orig_get = fake.get

    def get(path):
        p = path.split("?")[0]
        if p.endswith("/shop/page/2"):
            return listing([card(3, "كيس", "495.000"), card(4, "شاحن", "60.000")], last_page=2)
        return orig_get(path)

    fake.get = get
    fake.hits.clear()
    code, out2 = run_with(fake, tmp_path / "second", prev=state, budget=2)
    assert code == 0
    page_hits = [h for h in fake.hits if h.startswith("/ar/shop/item-")]
    assert len(page_hits) == 2  # only the budget of product pages was opened
    cat = json.loads((out2 / "v1" / "catalog.json").read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in cat["products"]}
    assert by_id[4]["is_new"] is True and by_id[4]["added_at"]
    assert by_id[1]["is_new"] is False
    assert by_id[4]["stock"] == "available"  # new products are always checked first


def test_website_asking_to_stop_keeps_everything_and_writes_nothing(tmp_path):
    fake = FakeSite()
    fake.block = True
    code, out = run_with(fake, tmp_path)
    assert code == 4
    assert not (out / "v1" / "catalog.json").exists()


def test_too_few_products_never_replaces_good_data(tmp_path):
    fake = FakeSite()
    code, out = run_with(fake, tmp_path, min_products=50)
    assert code == 2
    assert not (out / "v1" / "catalog.json").exists()


def test_brand_filter_that_returns_everything_is_not_trusted(tmp_path):
    # the shop ignores an unknown filter spelling and lists every product: no brand may be assigned from it
    fake = FakeSite()
    orig_get = fake.get

    def get(path):
        if "attribute_values=" in path:
            return fake.page_for([1, 2, 3], 1, 1)
        return orig_get(path)

    fake.get = get
    code, out = run_with(fake, tmp_path)
    assert code == 0
    cat = json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))
    assert all(p["brand"] == "" for p in cat["products"])


def test_infer_brand_uses_whole_words_and_the_longest_brand():
    labels = ["Apple", "Jbl", "Hp", "Samsung", "Samsung a06", "Cougar"]
    assert crawl.infer_brand("أريكة ألعاب Cougar Ranger S - رويال", labels) == "Cougar"
    assert crawl.infer_brand("هاتف Samsung A06 - 64GB", labels) == "Samsung a06"
    assert crawl.infer_brand("سماعة JBL Tune 520BT", labels) == "Jbl"
    assert crawl.infer_brand("شاحن hpa-200 سريع", labels) == ""  # "hp" inside another word is not a match
    assert crawl.infer_brand("تلفزيون تي سي إل 55 بوصة", labels) == ""


def test_brand_is_taken_from_the_name_when_the_shop_filter_finds_nothing(tmp_path):
    fake = FakeSite()
    fake.products[1] = ("هاتف Apple iPhone 15", "1,850.000", "9-1", 2)
    orig_get = fake.get

    def get(path):
        if "attribute_values=" in path:
            return listing([], 1)  # the filter finds nothing, as on the live shop
        return orig_get(path)

    fake.get = get
    code, out = run_with(fake, tmp_path)
    assert code == 0
    by_id = {p["id"]: p for p in json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))["products"]}
    assert by_id[1]["brand"] == "Apple" and by_id[2]["brand"] == ""


def test_page_that_says_few_pieces_are_left_is_shown_as_last_pieces():
    page = product_page("InStock").replace(
        "</body>", '<div class="availability_messages"><span>Only 2 left in stock</span></div></body>'
    )
    assert crawl.parse_product(page, "https://x.test")["stock"] == "low"
    sold_out = product_page("OutOfStock").replace("</body>", '<div class="availability_messages">Only 2 left</div></body>')
    assert crawl.parse_product(sold_out, "https://x.test")["stock"] == "out"
    empty = product_page("InStock").replace("</body>", '<div class="availability_messages"></div></body>')
    assert crawl.parse_product(empty, "https://x.test")["stock"] == "available"


def test_product_without_a_category_does_not_force_a_reread_of_categories_every_run(tmp_path):
    fake = FakeSite()
    fake.products[4] = ("شاحن", "60.000", "", 0)  # listed in the shop but in no category
    orig_get = fake.get

    def get(path):
        if path.split("?")[0].endswith("/shop/page/2"):
            return listing([card(3, "كيس", "495.000"), card(4, "شاحن", "60.000")], last_page=2)
        return orig_get(path)

    fake.get = get
    code, out = run_with(fake, tmp_path)
    assert code == 0
    by_id = {p["id"]: p for p in json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))["products"]}
    assert by_id[4]["category_id"] == 0
    fake.hits.clear()
    code, out2 = run_with(fake, tmp_path / "next", prev=out / "v1" / "state.json", budget=0)
    assert code == 0
    assert not [h for h in fake.hits if "/category/" in h]  # nothing new: categories are not read again


def test_state_of_an_older_reader_keeps_availability_but_rereads_brands_and_categories(tmp_path):
    fake = FakeSite()
    code, out = run_with(fake, tmp_path)
    assert code == 0
    state_path = out / "v1" / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["schema"] == crawl.STATE_SCHEMA
    # make it look like what the first (faulty) version wrote: no schema, "Apple" on everything
    state.pop("schema")
    state["brand_of"] = {k: "Apple" for k in state["brand_of"]}
    state["category_of"] = {}
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    fake.hits.clear()
    code, out2 = run_with(fake, tmp_path / "again", prev=state_path, budget=0)
    assert code == 0
    by_id = {p["id"]: p for p in json.loads((out2 / "v1" / "catalog.json").read_text(encoding="utf-8"))["products"]}
    assert by_id[2]["brand"] == "JBL" and by_id[1]["brand"] == "Apple" and by_id[3]["brand"] == "Apple"
    assert by_id[2]["stock"] == "out"  # availability learnt earlier is kept without opening product pages
    assert by_id[2]["category_id"] == 3
    assert not [h for h in fake.hits if h.startswith("/ar/shop/item-")]


def test_the_crawler_only_ever_reads(tmp_path):
    src = open(os.path.join(os.path.dirname(__file__), "..", "crawler", "crawl.py"), encoding="utf-8").read()
    assert 'method="GET"' in src
    for verb in ("POST", "PUT", "PATCH", "DELETE"):
        assert f'method="{verb}"' not in src
    assert "urlencode" in src and "data=" not in src.replace("data = ", "")


# ---------------------------------------------------------------------------------------------
# Arabic words in addresses (found on the first real run)
# ---------------------------------------------------------------------------------------------
def test_encode_url_percent_encodes_arabic_and_keeps_encoded_parts():
    raw = "https://www.alnukhbastore.com/ar/shop/category/\u0647\u0648\u0627\u062a\u0641-5/page/2?attribute_value=9-1"
    out = crawl.encode_url(raw)
    assert out.isascii()
    assert out.startswith("https://www.alnukhbastore.com/ar/shop/category/%D9%87")
    assert out.endswith("/page/2?attribute_value=9-1")
    assert crawl.encode_url(out) == out  # already encoded: unchanged


def test_http_get_sends_only_ascii_addresses(monkeypatch):
    seen = []

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b"ok"

    def fake_urlopen(req, timeout=0):
        seen.append(req.full_url)
        assert req.get_method() == "GET"
        return Resp()

    monkeypatch.setattr(crawl.urllib.request, "urlopen", fake_urlopen)
    http = crawl.Http("https://www.alnukhbastore.com", min_interval=0)
    assert http.get("/ar/shop/\u0643\u064a\u0633-76") == "ok"
    assert seen and seen[0].isascii()


# --------------------------------------------------------------------------------------------
# Descriptions shown on the product page, brands in product names, the work list
# --------------------------------------------------------------------------------------------
def page_with_description(block_html, ld_description=None, hidden_contact=True):
    ld = {"@context": "https://schema.org", "@type": "Product", "name": "منتج", "sku": "SM-X230",
          "offers": {"@type": "Offer", "price": 100, "availability": "https://schema.org/InStock"}}
    if ld_description is not None:
        ld["description"] = ld_description
    contact = ('<div class="oe_structure oe_structure_solo d-none"><section><div>تواصل معنا</div></section></div>'
               if hidden_contact else "")
    return f"""<html><head><script type="application/ld+json">{json.dumps([ld])}</script></head><body>
      <div id="product_details"><h1>منتج</h1>
        <div class="oe_structure mb-3 text-muted">{block_html}</div>{contact}
        <div class="o_product_page_reviews"><div class="oe_structure">(مراجعة 0)</div></div>
      </div></body></html>"""


def test_description_is_read_from_the_block_the_page_shows():
    html = page_with_description("<p>The Anker Nano Power Bank packs 10,000mAh.</p><p>Compact and light.</p>")
    d = crawl.parse_product(html, "https://x.test")
    assert d["description"] == "The Anker Nano Power Bank packs 10,000mAh.\n\nCompact and light."
    assert d["sku"] == "SM-X230"
    assert d["v"] == crawl.PARSE_VERSION


def test_list_items_and_line_breaks_in_a_description_are_kept():
    html = page_with_description("<p>المزايا:</p><ul><li>شحن سريع</li><li>كابل مدمج</li></ul><p>سطر<br>جديد</p>")
    text = crawl.parse_product(html, "https://x.test")["description"]
    assert "• شحن سريع" in text and "• كابل مدمج" in text and "سطر\nجديد" in text


def test_the_hidden_contact_block_and_the_reviews_widget_are_not_a_description():
    html = page_with_description("")  # nothing written by the store
    assert crawl.parse_product(html, "https://x.test")["description"] == ""


def test_the_longer_of_page_text_and_structured_text_is_kept():
    short_ld = page_with_description("<p>نص كامل أطول من الوصف المختصر في البيانات المنظمة.</p>", ld_description="مختصر")
    assert crawl.parse_product(short_ld, "https://x.test")["description"].startswith("نص كامل")
    only_ld = page_with_description("", ld_description="وصف من البيانات المنظمة")
    assert crawl.parse_product(only_ld, "https://x.test")["description"] == "وصف من البيانات المنظمة"


def test_every_product_gets_a_description_and_the_work_list_names_the_ones_the_site_lacks(tmp_path):
    fake = FakeSite()
    code, out = run_with(fake, tmp_path)  # FakeSite pages carry only structured data, for 1 and 2 and 3
    assert code == 0
    for pid in (1, 2, 3):
        detail = json.loads((out / "v1" / "products" / f"{pid}.json").read_text(encoding="utf-8"))
        assert detail["description"].strip()
        assert detail["description_source"] in ("site", "generated")
    quality = json.loads((out / "v1" / "quality.json").read_text(encoding="utf-8"))
    assert quality["products"] == 3
    assert (out / "quality.html").exists()


def test_product_without_any_description_gets_a_truthful_generated_one(tmp_path):
    fake = FakeSite()
    original = fake.get

    def get(path):
        p = path.split("?")[0]
        pid = crawl.trailing_id(p)
        if pid == 3 and "/shop/" in p and "category" not in p and "page" not in p:
            return page_with_description("")
        return original(path)

    fake.get = get
    code, out = run_with(fake, tmp_path, budget=10)
    assert code == 0
    detail = json.loads((out / "v1" / "products" / "3.json").read_text(encoding="utf-8"))
    assert detail["description_source"] == "generated"
    assert "كيس" in detail["description"] and "النخبة للإلكترونات" in detail["description"]
    quality = json.loads((out / "v1" / "quality.json").read_text(encoding="utf-8"))
    assert [row["id"] for row in quality["descriptions"]["missing_on_website"]] == [3]


def test_pages_read_by_an_older_reader_are_read_again_even_without_budget(tmp_path):
    fake = FakeSite()
    code, out = run_with(fake, tmp_path)
    state_path = out / "v1" / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    for item in state["products"].values():
        item["detail"].pop("v", None)  # as written by the previous reader
    state_path.write_text(json.dumps(state), encoding="utf-8")
    fake.hits.clear()
    code, _ = run_with(fake, tmp_path / "again", prev=state_path, budget=0)
    assert code == 0
    product_hits = [h for h in fake.hits if "category" not in h and "page" not in h and "attribute" not in h
                    and h.rstrip("/").split("-")[-1].isdigit()]
    assert len(product_hits) == 3


@pytest.mark.parametrize("name,expected", [
    ("كابل Porodo Blue USB-C إلى USB-C بقدرة 60W - أسود", "Porodo"),
    ("شاحن باورولوجي 20 واط - أسود", "Powerology"),
    ("عربة تسوق Green Lion قابلة للطي", "Green Lion"),
    ("لابتوب أيسر Nitro V15 RTX 4060", "Acer"),
    ("Lenovo LOQ 15IRX9 Intel Core i7 NVIDIA GeForce RTX 3050", "Lenovo"),
    ("كفر Levelo Spira Grip لآيفون 17 برو ماكس", "Levelo"),
    ("حامل سيارة لسامسونج جالاكسي", "Samsung"),
    ("IPHONE 18 PRO MAX 512GB", "Apple"),
    ("يد تحكم PS5 DualSense لاسلكية", "PlayStation"),
])
def test_brand_is_read_from_latin_or_arabic_names(name, expected):
    from brands import detect_brand
    assert detect_brand(name) == expected


@pytest.mark.parametrize("name", [
    "كابل USB-C مضفر",                      # no maker named
    "شاحن سريع لآيفون",                      # "for iPhone" does not make Apple the maker
    "كفر آيفون 17 شفاف",                    # an accessory is not an iPhone
    "لعبة Black Myth: Wukong لجهاز PS5",    # a game is not made by the console maker
    "كابل HPA-200",                          # "hp" inside another word
    "جراب كابل مضفر",                        # "كابل" must never become Apple ("آبل")
])
def test_no_brand_is_guessed_when_the_name_does_not_say(name):
    from brands import detect_brand
    assert detect_brand(name) == ""


def test_the_shops_brand_labels_are_written_the_usual_way():
    from brands import canonical_brand
    assert [canonical_brand(x) for x in ("Hp", "Jbl", "Msi", "Team group")] == ["HP", "JBL", "MSI", "Team Group"]
    assert canonical_brand("Something Else") == "Something Else"
    assert canonical_brand("") == ""


@pytest.mark.parametrize("text,expected", [
    ("سماعة لاسلكية بجودة صوت عالية وبطارية تدوم طويلاً", "ar"),
    ("The speaker is built for your home, with a clear sound and a long battery life.", "en"),
    ("Ugreen Cat6 UTP LAN mreni kabel. Za priklop sta na voljo 2 RJ45 moška konektorja.", "other"),
    ("La custodia di ricarica per iPhone con protezione completa e supporto per ricarica.", "other"),
])
def test_language_guess_for_the_work_list(text, expected):
    assert crawl.guess_language(text) == expected


# --------------------------------------------------------------------------------------------
# Square pictures on white (like the big marketplaces)
# --------------------------------------------------------------------------------------------
import io  # noqa: E402

from PIL import Image, ImageDraw  # noqa: E402

import images as imgmod  # noqa: E402


def jpeg(size, bg, box, colour=(30, 60, 160)):
    im = Image.new("RGB", size, bg)
    ImageDraw.Draw(im).rectangle(box, fill=colour)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=92)
    return buf.getvalue()


def content_bbox(webp):
    im = Image.open(io.BytesIO(webp)).convert("RGB")
    diff = Image.eval(Image.new("L", im.size, 0), lambda v: v)
    px = im.load()
    xs, ys = [], []
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            if min(px[x, y]) < 200:
                xs.append(x)
                ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def test_a_product_on_white_comes_out_centred_with_an_even_margin():
    data = jpeg((512, 512), (255, 255, 255), (30, 200, 440, 330))  # a wide product, off centre
    webp, info = imgmod.normalize_image(data)
    im = Image.open(io.BytesIO(webp))
    assert im.size == (imgmod.OUTPUT_SIZE, imgmod.OUTPUT_SIZE) and im.format == "WEBP"
    left, top, right, bottom = content_bbox(webp)
    n = imgmod.OUTPUT_SIZE
    margin = n * imgmod.MARGIN
    assert abs(left - (n - 1 - right)) <= 4 and abs(top - (n - 1 - bottom)) <= 4  # centred
    assert min(left, top, n - 1 - right, n - 1 - bottom) >= margin - 4              # never touches the edge
    assert max(right - left, bottom - top) >= n - 2 * margin - 6                    # and fills the frame
    assert info["action"] == "cleaned" and info["issues"] == []


def test_a_light_grey_background_becomes_white():
    webp, info = imgmod.normalize_image(jpeg((512, 512), (232, 232, 232), (120, 120, 380, 380)))
    px = Image.open(io.BytesIO(webp)).convert("RGB").load()
    assert px[3, 3] == (255, 255, 255) and px[imgmod.OUTPUT_SIZE - 4, imgmod.OUTPUT_SIZE - 4] == (255, 255, 255)
    assert info["action"] == "cleaned"


def test_a_wide_picture_is_not_cropped():
    webp, info = imgmod.normalize_image(jpeg((1200, 500), (255, 255, 255), (20, 150, 1180, 350)))
    left, top, right, bottom = content_bbox(webp)
    assert left >= 0 and right <= imgmod.OUTPUT_SIZE - 1 and (right - left) > (bottom - top) * 2
    assert "odd_shape" in info["issues"]


def test_a_picture_without_a_plain_background_is_fitted_not_cleaned_and_reported():
    webp, info = imgmod.normalize_image(jpeg((512, 512), (20, 20, 20), (100, 100, 400, 400)))
    px = Image.open(io.BytesIO(webp)).convert("RGB").load()
    assert px[imgmod.OUTPUT_SIZE // 2, 5][0] < 60  # the dark backdrop is kept, nothing was invented
    assert info["action"] == "fitted" and "background_not_plain" in info["issues"]


def test_small_pictures_are_reported_and_not_blown_up_more_than_twice():
    webp, info = imgmod.normalize_image(jpeg((200, 200), (255, 255, 255), (60, 60, 140, 140)))
    assert "low_resolution" in info["issues"]
    left, top, right, bottom = content_bbox(webp)
    assert (right - left) <= 80 * imgmod.MAX_UPSCALE + 6  # 80 px of product, enlarged only a little


def test_something_that_is_not_a_picture_is_refused():
    with pytest.raises(ValueError):
        imgmod.normalize_image(b"<svg>no</svg>")


class PictureServer:
    def __init__(self):
        self.calls = []
        self.etag = "v1"
        self.broken = set()

    def get_image(self, http, path, etag="", last_modified=""):
        self.calls.append((path, etag))
        pid = crawl.trailing_id(path.split("/image_")[0])
        if pid in self.broken:
            raise urllib.error.HTTPError(path, 404, "nf", {}, None)
        if etag and etag == self.etag:
            return 304, b"", {"etag": etag, "last_modified": ""}
        return 200, jpeg((512, 512), (255, 255, 255), (100, 100, 400, 300)), {"etag": self.etag, "last_modified": ""}


def run_with_pictures(fake, pictures, tmp_path, prev=None, prev_images="", **overrides):
    original = crawl.Http.get_image
    crawl.Http.get_image = lambda self, path, etag="", last_modified="": pictures.get_image(self, path, etag, last_modified)
    try:
        return run_with(
            fake, tmp_path, prev=prev, public_base="https://pages.test/app", prev_images=prev_images,
            image_budget=overrides.pop("image_budget", 150), **overrides,
        )
    finally:
        crawl.Http.get_image = original


def test_square_pictures_are_made_published_and_used_by_the_catalogue(tmp_path):
    fake, pics = FakeSite(), PictureServer()
    code, out = run_with_pictures(fake, pics, tmp_path)
    assert code == 0
    for pid in (1, 2, 3):
        assert Image.open(out / "v1" / "img" / f"{pid}.webp").size == (imgmod.OUTPUT_SIZE,) * 2
    cat = json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))
    assert {p["image_url"] for p in cat["products"]} == {f"https://pages.test/app/v1/img/{i}.webp" for i in (1, 2, 3)}
    detail = json.loads((out / "v1" / "products" / "1.json").read_text(encoding="utf-8"))
    assert detail["images"][0] == "https://pages.test/app/v1/img/1.webp"
    assert not any("/image_1024" in g and "/product.template/1/" in g for g in detail["images"])
    state = json.loads((out / "v1" / "state.json").read_text(encoding="utf-8"))
    assert state["images"]["1"]["ok"] and state["images"]["1"]["etag"] == "v1"
    # only plain GETs of the product pictures
    assert all(path.startswith("/web/image/product.template/") for path, _ in pics.calls)


def test_a_second_run_asks_only_whether_pictures_changed_and_reuses_the_files(tmp_path):
    fake, pics = FakeSite(), PictureServer()
    code, out = run_with_pictures(fake, pics, tmp_path / "one")
    state_path = out / "v1" / "state.json"
    pics.calls.clear()
    code, out2 = run_with_pictures(
        fake, pics, tmp_path / "two", prev=state_path, prev_images=str(out / "v1" / "img"), image_budget=0
    )
    assert code == 0 and pics.calls == []  # nothing asked, nothing downloaded
    assert (out2 / "v1" / "img" / "2.webp").read_bytes() == (out / "v1" / "img" / "2.webp").read_bytes()
    code, out3 = run_with_pictures(
        fake, pics, tmp_path / "three", prev=state_path, prev_images=str(out / "v1" / "img"), image_budget=2
    )
    assert len(pics.calls) == 2 and all(etag == "v1" for _, etag in pics.calls)  # asked "changed?", answered 304
    assert len(list((out3 / "v1" / "img").glob("*.webp"))) == 3


def test_a_changed_picture_is_made_again(tmp_path):
    fake, pics = FakeSite(), PictureServer()
    code, out = run_with_pictures(fake, pics, tmp_path / "one")
    pics.etag = "v2"
    code, out2 = run_with_pictures(
        fake, pics, tmp_path / "two", prev=out / "v1" / "state.json", prev_images=str(out / "v1" / "img"), image_budget=10
    )
    state = json.loads((out2 / "v1" / "state.json").read_text(encoding="utf-8"))
    assert {state["images"][str(i)]["etag"] for i in (1, 2, 3)} == {"v2"}


def test_a_picture_that_cannot_be_read_keeps_the_original_address_and_is_retried_later(tmp_path):
    fake, pics = FakeSite(), PictureServer()
    pics.broken = {2}
    code, out = run_with_pictures(fake, pics, tmp_path)
    assert code == 0 and not (out / "v1" / "img" / "2.webp").exists()
    cat = json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in cat["products"]}
    assert by_id[2]["image_url"] == "https://www.alnukhbastore.com/web/image/product.template/2/image_512"
    assert by_id[1]["image_url"].startswith("https://pages.test/app/")
    quality = json.loads((out / "v1" / "quality.json").read_text(encoding="utf-8"))
    assert [r["id"] for r in quality["images"]["problems"]["unreachable"]] == [2]


def test_without_a_public_address_the_original_pictures_are_used_and_nothing_is_downloaded(tmp_path):
    fake, pics = FakeSite(), PictureServer()
    original = crawl.Http.get_image
    crawl.Http.get_image = lambda *a, **k: (_ for _ in ()).throw(AssertionError("no picture should be requested"))
    try:
        code, out = run_with(fake, tmp_path)
    finally:
        crawl.Http.get_image = original
    cat = json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))
    assert all("/web/image/product.template/" in p["image_url"] for p in cat["products"])


def test_the_catalogue_lists_brands_with_counts_and_the_other_spellings_shoppers_type(tmp_path):
    fake = FakeSite()
    code, out = run_with(fake, tmp_path)
    cat = json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))
    names = {b["name"]: b for b in cat["brands"]}
    assert names["Apple"]["count"] == 2 and names["JBL"]["count"] == 1
    from brands import brand_aliases
    assert "باورولوجي" in brand_aliases("Powerology") and "powerology" not in brand_aliases("Powerology")
    assert brand_aliases("Unknown Brand") == []
    counts = [b["count"] for b in cat["brands"]]
    assert counts == sorted(counts, reverse=True)


def test_the_websites_no_photo_placeholder_is_recognised_and_not_published_as_a_product_picture(tmp_path, monkeypatch):
    monkeypatch.setattr(crawl, "PLACEHOLDER_MIN_COPIES", 2)
    fake = FakeSite()
    placeholder = jpeg((512, 512), (255, 255, 255), (150, 150, 360, 360), colour=(180, 180, 180))

    class Pics(PictureServer):
        def get_image(self, http, path, etag="", last_modified=""):
            pid = crawl.trailing_id(path.split("/image_")[0])
            if pid in (1, 2):  # no photo: the website sends the same file for both
                self.calls.append((path, etag))
                return 200, placeholder, {"etag": "p", "last_modified": ""}
            return super().get_image(http, path, etag, last_modified)

    code, out = run_with_pictures(fake, Pics(), tmp_path)
    assert code == 0
    cat = json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in cat["products"]}
    assert by_id[1]["image_url"] == "" and by_id[2]["image_url"] == ""
    assert by_id[3]["image_url"].endswith("/v1/img/3.webp")
    assert not (out / "v1" / "img" / "1.webp").exists() and (out / "v1" / "img" / "3.webp").exists()
    detail = json.loads((out / "v1" / "products" / "1.json").read_text(encoding="utf-8"))
    assert detail["images"] == []
    quality = json.loads((out / "v1" / "quality.json").read_text(encoding="utf-8"))
    assert sorted(r["id"] for r in quality["images"]["problems"]["no_photo"]) == [1, 2]


def test_pictures_that_merely_look_alike_on_a_few_products_are_not_taken_for_the_placeholder(tmp_path):
    fake, pics = FakeSite(), PictureServer()  # all three products get the same file, as with colour variants
    code, out = run_with_pictures(fake, pics, tmp_path)
    cat = json.loads((out / "v1" / "catalog.json").read_text(encoding="utf-8"))
    assert all(p["image_url"].endswith(".webp") for p in cat["products"])


def test_the_square_picture_replaces_the_main_picture_of_the_gallery_but_not_the_extra_ones():
    card = crawl.Card(id=7, name="منتج", href="/shop/x-7", price=10.0, old_price=None)
    details = {7: {"stock": "available", "images": [
        "https://s.test/web/image/product.product/7/image_1024/x",
        "https://s.test/web/image/product.image/55/image_1024",
    ], "description": "وصف", "v": crawl.PARSE_VERSION}}
    catalog, full = crawl.build_outputs(
        "https://s.test", [card], {7: (1, "قسم")}, {}, details, {7: 0.0}, False, 1.0e9,
        clean_images={7: "https://p.test/v1/img/7.webp"},
    )
    assert full[7]["images"] == ["https://p.test/v1/img/7.webp", "https://s.test/web/image/product.image/55/image_1024"]


def test_a_short_plain_text_is_not_reported_as_a_foreign_language():
    assert crawl.guess_language("Ruijie Reyee Wi-Fi 6 AX3000 ceiling access point, RG-RAP2260.") == "en"
    assert crawl.guess_language("Sada příslušenství Dobe trigger kit: představuje praktické příslušenství pro ovladač Sony PS5. Sada obsahuje 4 krytky palce") == "other"


def test_pictures_made_by_an_older_version_of_the_picture_step_are_made_again(tmp_path):
    fake, pics = FakeSite(), PictureServer()
    code, out = run_with_pictures(fake, pics, tmp_path / "one")
    state_path = out / "v1" / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    for item in state["images"].values():
        item["iv"] = imgmod.IMAGE_VERSION - 1
    state_path.write_text(json.dumps(state), encoding="utf-8")
    pics.calls.clear()
    code, out2 = run_with_pictures(
        fake, pics, tmp_path / "two", prev=state_path, prev_images=str(out / "v1" / "img"), image_budget=0
    )
    assert code == 0 and len(pics.calls) == 3 and all(etag == "" for _, etag in pics.calls)
    new_state = json.loads((out2 / "v1" / "state.json").read_text(encoding="utf-8"))
    assert {v["iv"] for v in new_state["images"].values()} == {imgmod.IMAGE_VERSION}


# --------------------------------------------------------------------------------------------
# The check that runs before publishing
# --------------------------------------------------------------------------------------------
def test_verify_accepts_a_complete_result_and_rejects_a_product_without_description(tmp_path, monkeypatch):
    import verify
    fake = FakeSite()
    code, out = run_with(fake, tmp_path)
    # the fake shop's three products have brands for two of them only: allow it for this tiny catalogue
    monkeypatch.setattr(verify, "MIN_BRAND_SHARE", 0.5)
    assert verify.verify(str(out)) == []
    path = out / "v1" / "products" / "2.json"
    detail = json.loads(path.read_text(encoding="utf-8"))
    detail["description"] = "  "
    path.write_text(json.dumps(detail, ensure_ascii=False), encoding="utf-8")
    assert verify.verify(str(out)) == ["product 2: no description"]
    path.unlink()
    assert "detail file missing" in verify.verify(str(out))[0]


def test_verify_rejects_a_missing_catalogue(tmp_path):
    import verify
    assert "cannot be read" in verify.verify(str(tmp_path))[0]
