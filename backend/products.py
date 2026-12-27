"""Demo product catalogue loader and search helper for ShopSmart."""

from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from dictionary import DictionaryEntry, normalize_text

DEFAULT_PRODUCTS_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "products" / "products.csv"
)


@dataclass(frozen=True)
class Product:
    id: str
    name: str
    category: str
    price: int
    description: str
    keywords: tuple[str, ...]
    image_url: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "price": self.price,
            "currency": "INR",
            "description": self.description,
            "keywords": list(self.keywords),
            "image_url": self.image_url,
        }

    @property
    def searchable_text(self) -> str:
        return normalize_text(
            f"{self.name} {self.category} {self.description} {' '.join(self.keywords)}"
        )


def load_products(csv_path: str | Path = DEFAULT_PRODUCTS_PATH) -> list[Product]:
    """Load demo products from CSV."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Product catalogue file not found: {path}")

    products: list[Product] = []
    with path.open("r", encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        required = {"id", "name", "category", "price", "description", "keywords", "image_url"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError(
                f"Product CSV must contain columns: {', '.join(sorted(required))}"
            )

        for row in reader:
            product_id = (row.get("id") or "").strip()
            name = (row.get("name") or "").strip()
            category = (row.get("category") or "").strip()
            if not product_id or not name or not category:
                continue

            try:
                price = int(float((row.get("price") or "0").strip()))
            except ValueError:
                continue

            keywords = tuple(
                token
                for token in normalize_text(row.get("keywords") or "").split()
                if token
            )
            products.append(
                Product(
                    id=product_id,
                    name=name,
                    category=category,
                    price=price,
                    description=(row.get("description") or "").strip(),
                    keywords=keywords,
                    image_url=(row.get("image_url") or "").strip(),
                )
            )

    return products


def extract_extra_product_terms(
    products: list[Product], existing_words: set[str]
) -> list[DictionaryEntry]:
    """Return single-word product keywords missing from the 5,000-word dictionary.

    Uses actual occurrence counts inside the product catalogue as frequency so
    no fake corpus counts are invented.
    """
    counts: Counter[str] = Counter()
    for product in products:
        seen_in_product: set[str] = set()
        for token in product.keywords:
            if token.isascii() and token.isalpha() and len(token) >= 2:
                if token not in existing_words and token not in seen_in_product:
                    counts[token] += 1
                    seen_in_product.add(token)

    return [
        DictionaryEntry(word=word, frequency=freq)
        for word, freq in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]


class ProductCatalog:
    """In-memory demo catalogue supporting search, category filtering, and price sorting."""

    def __init__(self, products: list[Product]) -> None:
        self.products = list(products)

    @property
    def size(self) -> int:
        return len(self.products)

    @property
    def categories(self) -> list[str]:
        seen: list[str] = []
        for product in self.products:
            if product.category not in seen:
                seen.append(product.category)
        return seen

    def search(
        self,
        query: str = "",
        category: str = "",
        sort: str = "featured",
    ) -> list[Product]:
        normalized_query = normalize_text(query)
        tokens = normalized_query.split() if normalized_query else []
        normalized_category = normalize_text(category)

        results = []
        for product in self.products:
            if normalized_category and normalized_category != "all":
                if normalize_text(product.category) != normalized_category:
                    continue

            if tokens:
                haystack = product.searchable_text
                if not all(token in haystack for token in tokens):
                    continue

            results.append(product)

        if sort == "price_asc":
            results.sort(key=lambda p: (p.price, p.name))
        elif sort == "price_desc":
            results.sort(key=lambda p: (-p.price, p.name))

        return results
