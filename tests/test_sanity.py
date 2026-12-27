import json
import os
import sys
from dataclasses import dataclass

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "crawler"))
import sanity  # noqa: E402


@dataclass
class Card:
    id: int
    name: str
    price: float


def rules(**kw):
    base = {"hide_price_at_or_below": 1.0, "hide_price_above": 60000.0, "hide_ids": []}
    base.update(kw)
    return base


def test_a_placeholder_price_is_hidden():
    assert sanity.reason_to_hide(1, 1.0, rules()) == "placeholder price (1)"
    assert sanity.reason_to_hide(1, 0.0, rules()) is not None
    assert sanity.reason_to_hide(1, 1.01, rules()) is None
    assert sanity.reason_to_hide(1, 95.0, rules()) is None


def test_a_price_with_a_typing_mistake_is_hidden():
    assert "too high" in sanity.reason_to_hide(2, 139950.0, rules())
    assert sanity.reason_to_hide(2, 60000.0, rules()) is None
    assert sanity.reason_to_hide(2, 27950.0, rules()) is None


def test_hidden_by_hand_wins():
    assert sanity.reason_to_hide(7, 500.0, rules(hide_ids=[7])) == "hidden by hand"
    assert sanity.reason_to_hide(8, 500.0, rules(hide_ids=[7])) is None


def test_no_limit_when_the_rule_is_null():
    assert sanity.reason_to_hide(1, 10_000_000.0, rules(hide_price_above=None)) is None


def test_split_keeps_the_order_and_names_the_reason():
    cards = [Card(1, "a", 100), Card(2, "b", 1), Card(3, "c", 200), Card(4, "d", 999999)]
    shown, hidden = sanity.split_publishable(cards, rules())
    assert [c.id for c in shown] == [1, 3]
    assert [(c.id, why.split(" (")[0]) for c, why in hidden] == [(2, "placeholder price"), (4, "price too high to be real")]


def test_a_missing_file_gives_the_default_rule(tmp_path):
    r = sanity.load_rules(str(tmp_path / "none.json"))
    assert r["hide_price_at_or_below"] == 1.0 and r["hide_price_above"] is None and r["hide_ids"] == []


@pytest.mark.parametrize("body", [
    "not json",
    "[]",
    '{"hide_price_at_or_below": "1"}',
    '{"hide_price_at_or_below": -1}',
    '{"hide_ids": [1, "2"]}',
    '{"hide_ids": 5}',
    '{"hide_price_at_or_below": 10, "hide_price_above": 5}',
])
def test_a_damaged_rules_file_stops_the_refresh(tmp_path, body):
    f = tmp_path / "rules.json"
    f.write_text(body, encoding="utf-8")
    with pytest.raises(sanity.RulesError):
        sanity.load_rules(str(f))


def test_the_real_rules_file_is_valid_and_does_what_the_store_asked():
    r = sanity.load_rules(os.path.join(ROOT, "catalog_rules.json"))
    assert sanity.reason_to_hide(1147, 1.0, r)         # a case listed at the placeholder price
    assert sanity.reason_to_hide(2570, 139950.0, r)    # the laptop with an extra zero
    assert sanity.reason_to_hide(2901, 27950.0, r) is None  # the dearest real product stays
    assert sanity.reason_to_hide(5, 1850.0, r) is None


def test_the_slides_never_use_a_hidden_product():
    """A slide picture is made of catalogue products: none of them may be a product the app hides."""
    r = sanity.load_rules(os.path.join(ROOT, "catalog_rules.json"))
    spec = json.load(open(os.path.join(ROOT, "banners", "banners.json"), encoding="utf-8"))
    ids = {p["id"] for s in spec["slides"] for p in s.get("art", {}).get("products", [])}
    assert ids and not (ids & set(r["hide_ids"]))
