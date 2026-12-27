"""Keeps products that make no sense out of the app (catalog_rules.json in the repository).

The website sometimes lists a product with a placeholder price (1) or with a typing mistake in the price
(an extra zero). The app must not show them. A hidden product is only left out of what is published: nothing is
changed on the website or in the store system, and the product comes back by itself in the first refresh after the
website shows a sensible price for it.

Rules (all optional):
    hide_price_at_or_below  a price this low is a placeholder (default 1)
    hide_price_above        a price above this is a typing mistake (default: no limit)
    hide_ids                product numbers to hide by hand
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, Iterable, List, Optional, Tuple

DEFAULT_RULES_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "catalog_rules.json")


class RulesError(ValueError):
    pass


def load_rules(path: Optional[str] = None) -> Dict[str, Any]:
    """The rules, or the built-in default (hide a price of 1 or less) when there is no file. A damaged file is an error
    (it is better to stop than to publish products the store wanted hidden)."""
    path = path or DEFAULT_RULES_FILE
    rules: Dict[str, Any] = {"hide_price_at_or_below": 1.0, "hide_price_above": None, "hide_ids": []}
    if not os.path.isfile(path):
        return rules
    try:
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError) as exc:
        raise RulesError(f"{path}: cannot be read ({exc})")
    if not isinstance(raw, dict):
        raise RulesError(f"{path}: must be a JSON object")
    for key in ("hide_price_at_or_below", "hide_price_above"):
        if key in raw:
            value = raw[key]
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0):
                raise RulesError(f"{path}: {key} must be a number (or null)")
            rules[key] = float(value) if value is not None else None
    if "hide_ids" in raw:
        ids = raw["hide_ids"]
        if not isinstance(ids, list) or any(isinstance(i, bool) or not isinstance(i, int) for i in ids):
            raise RulesError(f"{path}: hide_ids must be a list of product numbers")
        rules["hide_ids"] = list(ids)
    low, high = rules["hide_price_at_or_below"], rules["hide_price_above"]
    if low is not None and high is not None and high <= low:
        raise RulesError(f"{path}: hide_price_above must be higher than hide_price_at_or_below")
    return rules


def reason_to_hide(product_id: int, price: float, rules: Dict[str, Any]) -> Optional[str]:
    """Why the product must not be shown, or None when it is fine."""
    if product_id in set(rules.get("hide_ids") or []):
        return "hidden by hand"
    low = rules.get("hide_price_at_or_below")
    if low is not None and price <= low:
        return f"placeholder price ({price:g})"
    high = rules.get("hide_price_above")
    if high is not None and price > high:
        return f"price too high to be real ({price:g})"
    return None


def split_publishable(cards: Iterable[Any], rules: Dict[str, Any]) -> Tuple[List[Any], List[Tuple[Any, str]]]:
    """(cards to publish, [(card, reason)] to hide). Cards keep their order."""
    shown: List[Any] = []
    hidden: List[Tuple[Any, str]] = []
    for card in cards:
        why = reason_to_hide(card.id, card.price, rules)
        if why:
            hidden.append((card, why))
        else:
            shown.append(card)
    return shown, hidden
