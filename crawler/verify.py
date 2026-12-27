#!/usr/bin/env python3
"""Checks the folder the reader produced BEFORE it is published. If anything is wrong the run fails and
the previous (good) data stays online.

    python crawler/verify.py site

Rules: every product has a description (the shop's own or the generated one), every product has its
detail file, the brand list matches the products, and brands were found for most products.
"""
from __future__ import annotations

import json
import os
import sys
from typing import List

try:
    import logo_tool
except ImportError:  # imported as a package
    from crawler import logo_tool

MIN_BRAND_SHARE = 0.80


def verify(site_dir: str) -> List[str]:
    problems: List[str] = []
    try:
        with open(os.path.join(site_dir, "v1", "catalog.json"), encoding="utf-8") as fh:
            catalog = json.load(fh)
    except Exception as e:  # missing or damaged
        return [f"catalog.json cannot be read: {e}"]

    products = catalog.get("products") or []
    if not products:
        return ["the catalogue has no products"]

    for p in products:
        pid = p.get("id")
        path = os.path.join(site_dir, "v1", "products", f"{pid}.json")
        try:
            with open(path, encoding="utf-8") as fh:
                detail = json.load(fh)
        except Exception:
            problems.append(f"product {pid}: detail file missing or damaged")
            continue
        if not str(detail.get("description") or "").strip():
            problems.append(f"product {pid}: no description")
        if not str(p.get("name") or "").strip():
            problems.append(f"product {pid}: no name")
        if detail.get("description_source") not in ("site", "generated"):
            problems.append(f"product {pid}: description_source missing")

    with_brand = sum(1 for p in products if p.get("brand"))
    if with_brand < MIN_BRAND_SHARE * len(products):
        problems.append(f"only {with_brand} of {len(products)} products have a brand")
    listed = {b.get("name"): b.get("count") for b in catalog.get("brands", [])}
    counted: dict = {}
    for p in products:
        if p.get("brand"):
            counted[p["brand"]] = counted.get(p["brand"], 0) + 1
    if listed != counted:
        problems.append("the brand list does not match the products")
    for b in catalog.get("brands", []):
        url = b.get("logo")
        if not url:
            continue
        # .../v1/brands/<slug>.png?v=<hash>  ->  <site>/v1/brands/<slug>.png
        name = url.split("/v1/brands/", 1)[-1].split("?", 1)[0]
        reason = logo_tool.check_logo_file(os.path.join(site_dir, "v1", "brands", name))
        if reason:
            problems.append(f"logo of {b.get('name')}: {reason}")
    return problems


def main(argv: List[str]) -> int:
    site_dir = argv[1] if len(argv) > 1 else "site"
    problems = verify(site_dir)
    if problems:
        print(f"{len(problems)} problem(s) found, nothing will be published:")
        for line in problems[:40]:
            print("  -", line)
        return 1
    print("The result is complete: every product has a description, brands and details are consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
