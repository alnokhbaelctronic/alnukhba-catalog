"""Brand names of the products the store sells.

The shop's own brand filter lists only a few brands, so most products arrive without one. The brand is
therefore also read from the product name, which nearly always contains it, in Latin letters
("Porodo Blue USB-C Cable") or in Arabic ("شاحن باورولوجي 20 واط").

Each entry is (display name, aliases). Aliases are matched as whole words, ignoring case. A one-letter
Arabic prefix glued to a word ("لسامسونج" = "for Samsung", "بأنكر") is allowed.

Two tiers:
  * BRANDS      the maker of the product. The one named EARLIEST in the product name wins
                ("Lenovo LOQ ... Intel Core ... NVIDIA" is a Lenovo).
  * LINE_HINTS  a product line that implies the maker (iPhone -> Apple). Only used when no maker is named
                ("كفر Levelo لآيفون" is a Levelo, not an Apple).
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

BRANDS: List[Tuple[str, List[str]]] = [
    ("Green Lion", ["green lion", "greenlion", "جرين لايون", "جرين ليون"]),
    ("Porodo", ["porodo", "بورودو"]),
    ("Ugreen", ["ugreen", "يوجرين", "يوغرين"]),
    ("BWOO", ["bwoo", "وايوو"]),
    ("Powerology", ["powerology", "باورولوجي"]),
    ("Levelo", ["levelo"]),
    ("Lepresso", ["lepresso"]),
    ("Lito", ["lito"]),
    ("Lenyes", ["lenyes"]),
    ("Fantech", ["fantech", "فانتك", "فانتيك"]),
    ("Cougar", ["cougar"]),
    ("SAMA", ["sama"]),
    ("Darkflash", ["darkflash", "دارك فلاش", "داركفلاش"]),
    ("Attack Shark", ["attack shark", "attackshark"]),
    ("Black Shark", ["blackshark", "black shark"]),
    ("Aulumu", ["aulumu"]),
    ("Kingsons", ["kingsons"]),
    ("Araree", ["araree"]),
    ("Torras", ["torras"]),
    ("UNIQ", ["uniq"]),
    ("Puloka", ["puloka"]),
    ("Neqscoot", ["neqscoot", "neq"]),
    ("Kieslect", ["kieslect", "kieselect"]),
    ("Soundcore", ["soundcore"]),
    ("Anker", ["anker", "أنكر", "انكر"]),
    ("Nebula", ["nebula"]),
    ("Eufy", ["eufy"]),
    ("Samsung", ["samsung", "سامسونج", "سامسونغ"]),
    ("Apple", ["apple", "آبل", "ابل"]),
    ("Xiaomi", ["xiaomi", "شاومي", "شياومي"]),
    ("Redmi", ["redmi", "ريدمي"]),
    ("POCO", ["poco", "بوكو"]),
    ("Huawei", ["huawei", "هواوي"]),
    ("Honor", ["honor", "هونر"]),
    ("Motorola", ["motorola", "موتورولا"]),
    ("HP", ["hp", "اتش بي", "إتش بي"]),
    ("Lenovo", ["lenovo", "لينوفو"]),
    ("ASUS", ["asus", "أسوس", "ايسوس", "أيسوس"]),
    ("Acer", ["acer", "أيسر", "ايسر"]),
    ("Dell", ["dell", "ديل"]),
    ("MSI", ["msi", "إم إس آي", "ام اس اي"]),
    ("Gigabyte", ["gigabyte"]),
    ("ASRock", ["asrock"]),
    ("Logitech", ["logitech", "لوجيتك", "لوجيتيك"]),
    ("Razer", ["razer"]),
    ("HyperX", ["hyperx", "هايبر إكس", "هايبر اكس"]),
    ("Corsair", ["corsair"]),
    ("Thrustmaster", ["thrustmaster"]),
    ("Brateck", ["brateck"]),
    ("MelGeek", ["melgeek"]),
    ("GameSir", ["gamesir"]),
    ("iPega", ["ipega"]),
    ("PlayStation", ["sony playstation", "playstation", "بلايستيشن", "بلاي ستيشن"]),
    ("Xbox", ["xbox", "إكس بوكس", "اكس بوكس"]),
    ("Nintendo", ["nintendo"]),
    ("Sony", ["sony", "سوني"]),
    ("JBL", ["jbl", "جي بي إل", "جي بي ال"]),
    ("Beats", ["beats"]),
    ("Marshall", ["marshall"]),
    ("Bose", ["bose"]),
    ("Sennheiser", ["sennheiser"]),
    ("Hollyland", ["hollyland"]),
    ("Promate", ["promate", "بروميت"]),
    ("Heario", ["heario"]),
    ("TP-Link", ["tp-link", "tp link", "tplink", "تي بي لينك", "إل بي لينك"]),
    ("Cudy", ["cudy"]),
    ("Ruijie", ["ruijie"]),
    ("Tenda", ["tenda"]),
    ("D-Link", ["d-link", "dlink", "دي لينك"]),
    ("TCL", ["tcl", "تي سي إل", "تي سي ال"]),
    ("Hisense", ["hisense"]),
    ("LG", ["lg", "إل جي", "ال جي"]),
    ("AOC", ["aoc"]),
    ("Canon", ["canon", "كانون"]),
    ("Epson", ["epson", "إبسون", "ابسون"]),
    ("Brother", ["brother"]),
    ("Fujifilm", ["fujifilm", "فوجي فيلم"]),
    ("GoPro", ["gopro"]),
    ("DJI", ["dji"]),
    ("Seagate", ["seagate"]),
    ("SanDisk", ["sandisk", "سانديسك"]),
    ("Kingston", ["kingston", "كينغستون", "كينجستون"]),
    ("Lexar", ["lexar", "ليكسار"]),
    ("Crucial", ["crucial"]),
    ("PNY", ["pny"]),
    ("Team Group", ["team group", "teamgroup", "t-force", "تيم جروب"]),
    ("G.Skill", ["g.skill", "gskill"]),
    ("XPG", ["xpg"]),
    ("ADATA", ["adata"]),
    ("Western Digital", ["western digital", "wd"]),
    ("Aerocool", ["aerocool", "ايروكول", "إيروكول"]),
    ("Antec", ["antec"]),
    ("DeepCool", ["deepcool"]),
    ("Cooler Master", ["cooler master", "coolermaster"]),
    ("NZXT", ["nzxt"]),
    ("Zotac", ["zotac"]),
    ("Sapphire", ["sapphire"]),
    ("Manli", ["manli"]),
    ("Galax", ["galax"]),
    ("Asiahorse", ["asiahorse"]),
    ("Kaspersky", ["kaspersky"]),
    ("Satechi", ["satechi"]),
    ("Belkin", ["belkin"]),
    ("Spigen", ["spigen"]),
    ("Baseus", ["baseus"]),
    ("Joyroom", ["joyroom"]),
    ("Remax", ["remax"]),
    ("Intel", ["intel", "إنتل", "انتل"]),
    ("AMD", ["amd"]),
    ("NVIDIA", ["nvidia"]),
    ("ZTE", ["zte", "زد تي إي"]),
    ("Thermaltake", ["thermaltake", "ثيرمالتيك"]),
    ("Color Point", ["color point", "كولور بوينت"]),
    ("Xprinter", ["xprinter", "اكسبرنتر", "إكسبرنتر"]),
    ("Meta", ["meta quest", "ميتا"]),
    ("Nothing", ["nothing", "cmf", "نثينج"]),
    ("Oloy", ["oloy"]),
    ("Maggo", ["maggo"]),
    ("Hori", ["hori"]),
    ("Monster", ["monster"]),
    ("Lovingcool", ["lovingcool"]),
    ("Gsan", ["gsan"]),
    ("Xiaolong", ["xiaolong"]),
    ("ساوندتك", ["ساوندتك"]),
]

# A product line that tells who made it (used only when no maker is named in the name).
LINE_HINTS: List[Tuple[str, List[str]]] = [
    ("Apple", ["iphone", "ipad", "macbook", "airpods", "homepod", "earpods", "apple watch", "آيفون", "ايفون", "آيباد", "ايباد"]),
    ("Samsung", ["galaxy", "جالاكسي", "غالاكسي"]),
    ("PlayStation", ["ps5", "ps4", "dualsense", "dualshock"]),
    ("Epson", ["ecotank", "إيكوتانك"]),
]

# Names that look like a brand in the shop's filter but are written differently here.
_ARABIC_PREFIXES = "لبوفك"

_WORD_SPLIT = re.compile(r"[^0-9a-z\u0600-\u06FF.&'\-]+")


def _norm(text: str) -> str:
    t = (text or "").lower()
    # one spelling for the Arabic letters people write both ways
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    t = re.sub(r"[\u064B-\u0652\u0640]", "", t)  # diacritics and tatweel
    return t


def _tokens(text: str) -> List[str]:
    return [w.strip(".-'&") for w in _WORD_SPLIT.split(_norm(text)) if w.strip(".-'&")]


def _build_index(table: List[Tuple[str, List[str]]]) -> List[Tuple[Tuple[str, ...], str]]:
    entries: List[Tuple[Tuple[str, ...], str]] = []
    for display, aliases in table:
        for alias in aliases:
            toks = tuple(_tokens(alias))
            if toks:
                entries.append((toks, display))
    # longer aliases first, so "green lion" is tried before a shorter alias could cut into it
    entries.sort(key=lambda e: -len(e[0]))
    return entries


_BRAND_INDEX = _build_index(BRANDS)
_LINE_INDEX = _build_index(LINE_HINTS)
CANONICAL: Dict[str, str] = {}
for _display, _aliases in BRANDS:
    CANONICAL[_norm(_display)] = _display
    for _a in _aliases:
        CANONICAL.setdefault(_norm(_a), _display)


def _variants(token: str) -> List[str]:
    out = [token]
    if len(token) > 3 and token[0] in _ARABIC_PREFIXES and re.match(r"[\u0600-\u06FF]", token):
        out.append(token[1:])
    return out


# A first word that says the product is an ACCESSORY (so naming a phone after it does not make Apple or
# Samsung its maker: "كفر آيفون" is a case, not an iPhone).
_ACCESSORY_FIRST = {
    _norm(w) for w in (
        "كفر", "جراب", "غلاف", "غطاء", "حقيبة", "شنطة", "كابل", "كيبل", "شاحن", "واقي", "حامل", "محول",
        "زجاج", "فيلم", "case", "cover", "cable", "charger", "protector", "holder", "stand", "adapter",
    )
}


def _first_match(tokens: List[str], index: List[Tuple[Tuple[str, ...], str]],
                 exact_only: bool = False, max_pos: Optional[int] = None) -> Optional[Tuple[int, str]]:
    best: Optional[Tuple[int, str]] = None
    for pos in range(len(tokens) if max_pos is None else min(len(tokens), max_pos + 1)):
        for toks, display in index:
            n = len(toks)
            if pos + n > len(tokens):
                continue
            window = tokens[pos:pos + n]
            if all(w == t or (not exact_only and len(t) >= 4 and t in _variants(w)) for w, t in zip(window, toks)):
                if best is None or pos < best[0]:
                    best = (pos, display)
                break  # the longest alias at this position is enough
        if best is not None:
            return best  # the earliest position wins
    return best


def detect_brand(name: str) -> str:
    """The brand named in a product name, or "" when none is recognised."""
    tokens = _tokens(name)
    if "لعبه" in tokens:  # a game: its name is not a maker's name ("Black Myth", "Monster Hunter")
        return ""
    hit = _first_match(tokens, _BRAND_INDEX)
    if hit:
        return hit[1]
    if tokens and tokens[0] in _ACCESSORY_FIRST:
        return ""
    # a product line only counts when it is the thing being sold: near the start, never "for iPhone"
    hit = _first_match(tokens, _LINE_INDEX, exact_only=True, max_pos=2)
    return hit[1] if hit else ""


def canonical_brand(label: str) -> str:
    """The shop's brand label written the usual way ("Hp" -> "HP", "Jbl" -> "JBL")."""
    label = (label or "").strip()
    if not label:
        return ""
    return CANONICAL.get(_norm(label), label)


_ALIASES_OF: Dict[str, List[str]] = {}
for _display, _aliases in BRANDS:
    _ALIASES_OF[_display] = list(_aliases)


def brand_aliases(display: str) -> List[str]:
    """Other spellings of a brand (Latin and Arabic) that a shopper may type; [] when none are known.
    The display name itself is not repeated."""
    base = display.lower()
    return [a for a in _ALIASES_OF.get(display, []) if a.lower() != base]


def brand_slug(name: str) -> str:
    """The brand as a file name: lower case, letters and digits, any other run of characters becomes one
    dash ("Green Lion" -> "green-lion", "TP-Link" -> "tp-link", "G.Skill" -> "g-skill")."""
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
