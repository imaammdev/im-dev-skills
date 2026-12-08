"""Writes catalog.json: 40,000 deterministic products."""
import json
import random

rng = random.Random(7)
kinds = ["Tas", "Sepatu", "Kaos", "Kemeja", "Celana", "Jaket", "Topi", "Dompet", "Sandal", "Hijab"]
words = ["Batik", "Kulit", "Café", "Rajut", "Denim", "Linen", "Señorita", "Anyaman", "Premium", "Kanvas",
         "Lokal", "Élégant", "Santai", "Sporty", "Klasik", "Motif Parang", "Tenun", "Ikat", "Polos", "Garis"]
items = []
for i in range(1, 40001):
    name = f"{rng.choice(kinds)} {rng.choice(words)} {rng.choice(words)} No.{rng.randint(1, 999)}"
    items.append({"id": i, "name": name, "sold": rng.randint(0, 5000), "price_idr": rng.randint(10, 900) * 1000})
with open("catalog.json", "w") as f:
    json.dump(items, f)
