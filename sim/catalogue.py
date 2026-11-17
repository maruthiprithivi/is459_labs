"""Shared, deterministic product catalogue for the IS459 simulators and labs.

ShopLah is our (fictional) Singapore online shop. RivalMart is a (fictional)
competitor. Both sell many of the same products. Everything here is generated
from a fixed seed, so every student sees the same data.
"""
import random

CATEGORIES = {
    "Phones": (["Nova", "Pixa", "Orbit", "Zen"], ["X12", "S9", "Lite 5", "Pro 14", "Mini 3"], (299, 1899)),
    "Laptops": (["Aero", "Forge", "Slate", "Vertex"], ["13", "14 Air", "15 Pro", "16 Max"], (699, 3299)),
    "Audio": (["Echo", "Pulse", "Tide"], ["Buds", "Buds Pro", "Over-Ear", "Speaker Go", "Soundbar"], (39, 599)),
    "Home": (["Kaya", "Breeze", "Lumo"], ["Air Fryer", "Fan Tower", "Rice Cooker", "Robot Vacuum", "Kettle"], (29, 899)),
    "Beauty": (["Glow", "Pure", "Velvet"], ["Serum", "Sunscreen", "Cleanser", "Hair Dryer"], (12, 349)),
    "Toys": (["Brick", "Zoom", "Pixel"], ["Racer", "Castle Set", "Drone", "Puzzle 1000"], (15, 299)),
}


def _slug(name: str) -> str:
    return name.lower().replace(" ", "-")


def products(seed: int = 459):
    """Return the ShopLah catalogue: a list of dicts, one per product."""
    rng = random.Random(seed)
    out = []
    n = 1
    for cat, (brands, models, (lo, hi)) in CATEGORIES.items():
        for brand in brands:
            for model in models:
                if rng.random() < 0.1:
                    continue
                price = round(rng.uniform(lo, hi) / 10) * 10 - 0.1
                out.append({
                    "product_id": f"P{n:03d}",
                    "name": f"{brand} {model}",
                    "slug": _slug(f"{brand} {model}"),
                    "category": cat,
                    "price": round(price, 2),
                    "stock": rng.choice([1000, 2000, 3000, 5000, 8000, 12000]),
                })
                n += 1
    return out


def rival_listings(seed: int = 7):
    """RivalMart's listings: most ShopLah products, at slightly different prices."""
    rng = random.Random(seed)
    out = []
    for p in products():
        if rng.random() < 0.15:
            continue  # RivalMart doesn't sell everything we sell
        change = rng.choice([-0.15, -0.1, -0.05, -0.05, 0, 0, 0.03, 0.05, 0.1])
        price = round(p["price"] * (1 + change), 1) - 0.1 if change else p["price"]
        out.append({
            "sku": "RM-" + p["product_id"][1:],
            "name": p["name"],
            "slug": p["slug"],
            "category": p["category"],
            "price": round(price, 2),
            "in_stock": rng.random() > 0.12,
            "rating": None if rng.random() < 0.1 else round(rng.uniform(3.2, 4.9), 1),
            "reviews": rng.randint(0, 2400),
        })
    return out
