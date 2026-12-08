"""Product search used by the storefront API.

    python3 search.py tas batik
    python3 search.py          # no query: browse everything, best sellers first
"""
import functools
import json
import re
import sys
import unicodedata


def normalize(text):
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-z0-9 ]+", " ", text.lower())
    return " ".join(text.split())


def load(path="catalog.json"):
    with open(path) as f:
        return json.load(f)


def _compare(query):
    q = normalize(query)

    def cmp(a, b):
        a_name, b_name = normalize(a["name"]), normalize(b["name"])
        a_starts, b_starts = a_name.startswith(q), b_name.startswith(q)
        if a_starts != b_starts:
            return -1 if a_starts else 1
        if a["sold"] != b["sold"]:
            return -1 if a["sold"] > b["sold"] else 1
        return (a_name > b_name) - (a_name < b_name)

    return cmp


def search(products, query, limit=20):
    q = normalize(query)
    matches = [p for p in products if all(word in normalize(p["name"]) for word in q.split())]
    matches.sort(key=functools.cmp_to_key(_compare(query)))
    return matches[:limit]


def main():
    query = " ".join(sys.argv[1:])
    for p in search(load(), query):
        print(f"{p['id']:>6}  {p['name']:<45} terjual {p['sold']:>5}  Rp {p['price_idr']:,}".replace(",", "."))


if __name__ == "__main__":
    main()
