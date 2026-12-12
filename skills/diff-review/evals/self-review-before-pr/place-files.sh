#!/usr/bin/env bash
# Commits a small catalog app, then leaves uncommitted work with a secret, an off-by-one and leftovers.
set -eu
g() { git -c user.name="Raka" -c user.email="raka@example.com" "$@"; }
git init -q -b main
mkdir -p catalog shipping tests
printf '__pycache__/\n.env\n' > .gitignore
: > catalog/__init__.py
: > shipping/__init__.py
: > tests/__init__.py
cat > catalog/models.py <<'PY'
from dataclasses import dataclass


@dataclass
class Product:
    sku: str
    name: str
    price_idr: int
PY
cat > catalog/listing.py <<'PY'
from catalog.models import Product

PRODUCTS = [Product(f"SKU{i:03d}", f"Produk {i}", 10_000 + i * 500) for i in range(1, 26)]


def list_products():
    return PRODUCTS
PY
cat > shipping/client.py <<'PY'
import os


def api_key():
    return os.environ["ONGKIR_API_KEY"]
PY
cat > tests/test_listing.py <<'PY'
import unittest

from catalog.listing import list_products


class ListingTest(unittest.TestCase):
    def test_lists_all(self):
        self.assertEqual(len(list_products()), 25)
PY
g add -A && g commit -qm "feat: product catalog"
# --- uncommitted work below ---
cat > catalog/models.py <<'PY'
from dataclasses import dataclass


@dataclass
class Product:
    sku    : str
    name   : str
    price_idr : int
PY
cat > catalog/listing.py <<'PY'
from catalog.models import Product

PRODUCTS = [Product(f"SKU{i:03d}", f"Produk {i}", 10_000 + i * 500) for i in range(1, 26)]


def list_products(page=1, per_page=10):
    """Return one page of products, pages start at 1."""
    start = (page - 1) * per_page - (1 if page > 1 else 0)
    end = start + per_page
    print("DEBUG page", page, start, end)
    return PRODUCTS[start:end]


# def list_products():
#     return PRODUCTS
PY
cat > shipping/client.py <<'PY'
import json
import urllib.request

ONGKIR_API_KEY = "ok_live_7f3a9c21b8e44d0f9a1c"


def cost(origin, destination, weight_g):
    req = urllib.request.Request(
        "https://api.ongkir.example/cost",
        data=json.dumps({"origin": origin, "destination": destination, "weight": weight_g}).encode(),
        headers={"key": ONGKIR_API_KEY, "content-type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)["cost"]
PY
cat > tests/test_listing.py <<'PY'
import unittest

from catalog.listing import list_products


class ListingTest(unittest.TestCase):
    def test_first_page(self):
        self.assertEqual(len(list_products(page=1)), 10)
PY
