#!/usr/bin/env python3
"""Lint products and reviews of the same drink (docs/products.md, phase 0).

Reports:
  * errors   — a review's `product` that matches no file in content/products,
               duplicate product file names, a product with sugars > carbs or
               with a key the site's strict products schema rejects;
  * groups   — reviews of one drink (same file name, alias, listex link or
               product) whose label facts differ, after filling empty fields
               from the product, the same way the site does. A difference
               that only comes from a linked review overriding its product
               is not listed here but under overrides;
  * overrides — reviews linked to a product that set their own value for a
               product field (e.g. a US can of a UA product), with a warning
               when a review overriding `volume` or several label fields (i.e.
               another version of the drink) still inherits other label fields
               from the product. A single overridden label field (caffeine 30
               vs 32) is treated as a batch difference and not warned about;
  * redundant — fields a review repeats although its product has the same
               value; `--strip` removes them from the review's frontmatter.

Usage:
  python -I .github/scripts/products_lint.py [ROOT] [--all] [--strip]

  ROOT     vault root (default: current directory)
  --all    list every group, not only those with differences
  --strip  delete redundant fields from reviews (rewrites the files)

Exit code 1 when there are errors. Requires PyYAML.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

# Must match PRODUCT_FIELDS in the site's src/utils/products.ts
PRODUCT_FIELDS = [
    "brand", "types", "manufacturer", "container", "volume", "caffeine",
    "kcal", "carbs", "sugars", "sweeteners", "gas", "canManufacturer", "alco",
    "listexUrls", "primaryColors", "availability", "taste",
]
# Keys a product may have; the site's products schema is strict and fails the
# build on anything else (typically a typo such as `caffein`)
PRODUCT_KEYS = set(PRODUCT_FIELDS) | {"aliases", "externalUrl"}
# Label fields: a review that overrides one of them is about another version
# of the drink and should state all of them (empty ones come from the product)
LABEL_FIELDS = [
    "manufacturer", "volume", "caffeine", "kcal", "carbs", "sugars", "alco",
    "sweeteners", "gas", "canManufacturer",
]
# Fields compared between reviews of one group
COMPARED = [
    "brand", "volume", "caffeine", "kcal", "carbs", "sugars", "sweeteners",
    "gas", "canManufacturer", "alco", "listexUrls", "taste",
]

FRONTMATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.S)


def read_frontmatter(path: Path) -> dict:
    match = FRONTMATTER.match(path.read_text(encoding="utf-8"))
    if not match:
        return {}
    data = yaml.safe_load(match.group(1)) or {}
    return data if isinstance(data, dict) else {}


def is_empty(value) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def norm_value(value):
    """Comparable form: numbers and strings alike, lists as sorted tuples."""
    if is_empty(value):
        return None
    if isinstance(value, list):
        return tuple(sorted(str(norm_value(v)) for v in value))
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    try:
        return float(text)
    except ValueError:
        return text.lower()


def show(value) -> str:
    if isinstance(value, tuple):
        return "[" + ", ".join(value) + "]"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return "—" if value is None else str(value)


def product_id(name: str) -> str:
    return Path(name).name.removesuffix(".md").strip().lower()


def normalize_ref(ref) -> str | None:
    if not isinstance(ref, str):
        return None
    value = ref.strip()
    wiki = re.fullmatch(r"\[\[([^\]]*)\]\]", value)
    if wiki:
        value = wiki.group(1)
    value = value.split("|")[0].split("#")[0].strip()
    return product_id(value) if value else None


def norm_key(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).strip().lower())


def listex_key(url: str) -> str:
    # The same product is linked with and without the /uk/ locale prefix
    return re.sub(r"https?://listex\.info/(uk/)?", "", url.strip().rstrip("/"))


class UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a: int, b: int):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def strip_fields(path: Path, fields: list[str]):
    """Remove top-level keys (with their indented list items) from frontmatter."""
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER.match(text)
    if not match:
        return
    lines = match.group(1).split("\n")
    out, skipping = [], False
    for line in lines:
        key = re.match(r"^([A-Za-z_][\w-]*):", line)
        if key:
            skipping = key.group(1) in fields
        elif not (line.startswith((" ", "\t", "-"))):
            skipping = False
        if not skipping:
            out.append(line)
    new_fm = "\n".join(out)
    start, end = match.span(1)
    path.write_text(text[:start] + new_fm + text[end:], encoding="utf-8")


def author_of(path: Path, reviews_root: Path) -> str:
    parts = path.relative_to(reviews_root).parts
    return "own" if parts[0] == "own" or len(parts) < 3 else parts[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--strip", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252

    root = Path(args.root).resolve()
    reviews_root = root / "content" / "reviews"
    products_root = root / "content" / "products"
    errors: list[str] = []

    products: dict[str, dict] = {}
    product_files: dict[str, Path] = {}
    for path in sorted(products_root.rglob("*.md")) if products_root.exists() else []:
        if path.name.startswith("_"):
            continue
        pid = product_id(path.name)
        if pid in product_files:
            errors.append(f"duplicate product id {pid!r}: {product_files[pid]} and {path}")
            continue
        data = read_frontmatter(path)
        product_files[pid] = path
        products[pid] = data
        unknown = sorted(set(data) - PRODUCT_KEYS)
        if unknown:
            errors.append(f"{path.relative_to(root)}: unknown key(s) {', '.join(unknown)}")
        sugars, carbs = data.get("sugars"), data.get("carbs")
        if isinstance(sugars, (int, float)) and isinstance(carbs, (int, float)) and sugars > carbs:
            errors.append(f"{path.relative_to(root)}: sugars ({sugars}) > carbs ({carbs})")

    reviews = []
    for path in sorted(reviews_root.rglob("*.md")):
        if path.name.startswith("_"):
            continue
        data = read_frontmatter(path)
        pid = normalize_ref(data.get("product"))
        if not is_empty(data.get("product")) and pid not in products:
            errors.append(f"{path.relative_to(root)}: product {data.get('product')!r} not found")
            pid = None
        merged = dict(data)
        if pid:
            for field in PRODUCT_FIELDS:
                if is_empty(merged.get(field)) and not is_empty(products[pid].get(field)):
                    merged[field] = products[pid][field]
        reviews.append({"path": path, "data": data, "merged": merged, "product": pid})

    used = {r["product"] for r in reviews if r["product"]}
    unused = sorted(set(products) - used)

    # Group: file name stem, aliases, listex links, product
    uf = UnionFind(len(reviews))
    first: dict[str, int] = {}
    for i, review in enumerate(reviews):
        data = review["merged"]
        keys = [f"name:{norm_key(review['path'].stem)}"]
        keys += [f"name:{norm_key(a)}" for a in data.get("aliases") or [] if a]
        keys += [f"listex:{listex_key(u)}" for u in data.get("listexUrls") or [] if u]
        if review["product"]:
            keys.append(f"product:{review['product']}")
        for key in keys:
            if key in first:
                uf.union(first[key], i)
            else:
                first[key] = i
    groups = defaultdict(list)
    for i, review in enumerate(reviews):
        groups[uf.find(i)].append(review)
    multi = sorted((g for g in groups.values() if len(g) > 1), key=lambda g: g[0]["path"].stem.lower())

    print(f"Reviews: {len(reviews)}, products: {len(products)}, "
          f"groups with ≥2 reviews: {len(multi)}")
    with_product = sum(1 for g in multi if all(r["product"] for r in g))
    print(f"Groups fully linked to products: {with_product}/{len(multi)}")

    print("\n## Groups")
    diverging = 0
    for group in multi:
        diffs = []
        linked = all(r["product"] for r in group)
        for field in COMPARED:
            values = {norm_value(r["merged"].get(field)) for r in group}
            values.discard(None)
            if len(values) <= 1:
                continue
            if linked:
                # Every review is linked: if the products agree on the field,
                # the difference is an explicit override (see below)
                product_values = {norm_value(products[r["product"]].get(field)) for r in group}
                product_values.discard(None)
                if len(product_values) <= 1:
                    continue
            diffs.append(field)
        products_in = sorted({r["product"] or "—" for r in group})
        if diffs:
            diverging += 1
        if not diffs and not args.all:
            continue
        names = sorted({r["path"].stem for r in group})
        print(f"\n### {' / '.join(names)}  (products: {', '.join(products_in)})")
        for review in group:
            who = author_of(review["path"], reviews_root)
            facts = ", ".join(
                f"{f}={show(norm_value(review['merged'].get(f)))}" for f in diffs
            )
            print(f"  - {who:<16} {review['path'].relative_to(root)}" + (f"\n      {facts}" if facts else ""))
    print(f"\nGroups with differences: {diverging}")

    print("\n## Overrides (review sets its own value instead of the product's)")
    overriding = 0
    for review in reviews:
        pid = review["product"]
        if not pid:
            continue
        product = products[pid]
        own = [
            f for f in PRODUCT_FIELDS
            if not is_empty(review["data"].get(f))
            and not is_empty(product.get(f))
            and norm_value(review["data"].get(f)) != norm_value(product.get(f))
        ]
        if not own:
            continue
        overriding += 1
        print(f"  - {review['path'].relative_to(root)} → {pid}")
        for f in own:
            print(f"      {f}: {show(norm_value(review['data'].get(f)))}"
                  f" (product: {show(norm_value(product.get(f)))})")
        # One label field alone (e.g. caffeine 30 vs 32) is a batch difference
        # of the same can; a different volume or several fields mean another
        # version of the drink, which must not borrow the rest of its label.
        label_own = [f for f in own if f in LABEL_FIELDS]
        if "volume" in label_own or len(label_own) >= 2:
            inherited = [
                f for f in LABEL_FIELDS
                if is_empty(review["data"].get(f)) and not is_empty(product.get(f))
            ]
            if inherited:
                print(f"      ⚠ overrides label data but inherits from the product: "
                      f"{', '.join(inherited)}")
    if not overriding:
        print("  none")

    print("\n## Redundant overrides (review repeats its product)")
    redundant_total = 0
    for review in reviews:
        pid = review["product"]
        if not pid:
            continue
        same = [
            f for f in PRODUCT_FIELDS
            if not is_empty(review["data"].get(f))
            and norm_value(review["data"].get(f)) == norm_value(products[pid].get(f))
        ]
        if not same:
            continue
        redundant_total += len(same)
        print(f"  - {review['path'].relative_to(root)}: {', '.join(same)}")
        if args.strip:
            strip_fields(review["path"], same)
    if not redundant_total:
        print("  none")
    elif args.strip:
        print(f"  stripped {redundant_total} field(s)")

    if unused:
        print("\n## Products no review links to")
        for pid in unused:
            print(f"  - {product_files[pid].relative_to(root)}")

    if errors:
        print("\n## Errors")
        for error in errors:
            print(f"  - {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
