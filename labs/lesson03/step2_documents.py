"""Step 2 · Store documents in MongoDB (about 5 minutes)
RivalMart's API gives us one JSON object per product. A document database
stores each one as it is: no table design first. We drop empty fields and
add a "promo" sub-document when RivalMart undercuts us, so documents end up
with different shapes. Then we query them.

Start MongoDB first (once):   docker compose --profile week03 up -d
Run:  python labs/lesson03/step2_documents.py
      python labs/lesson03/step2_documents.py --mock   (no MongoDB? uses an in-memory stand-in)
"""
import argparse
import os
import time
import warnings
from collections import Counter

import requests

from sim.catalogue import products

SIM = os.environ.get("SIM_URL", "http://localhost:8000")
MONGO = os.environ.get("MONGO_URL", "mongodb://mongo:27017")
KEY = "is459-student"


def connect(mock):
    if not mock:
        warnings.filterwarnings("ignore", message="DSA is deprecated")   # noise from a library inside pymongo
        from pymongo import MongoClient
        try:
            client = MongoClient(MONGO, serverSelectionTimeoutMS=2000)
            client.admin.command("ping")
            print(f"Connected to MongoDB at {MONGO}\n")
            return client
        except Exception as e:
            print(f"Could not reach MongoDB ({e.__class__.__name__}). Using the in-memory stand-in.\n"
                  "To use the real one: docker compose --profile week03 up -d\n")
    import mongomock
    return mongomock.MongoClient()


def fetch_rivalmart():
    items, cursor = [], 0
    while cursor is not None:
        r = requests.get(f"{SIM}/rival/api/products", params={"cursor": cursor, "limit": 50},
                         headers={"X-Api-Key": KEY}, timeout=10)
        if r.status_code == 429:
            time.sleep(float(r.headers.get("Retry-After", 1)))
            continue
        r.raise_for_status()
        page = r.json()
        items += page["items"]
        cursor = page["next_cursor"]
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()
    db = connect(args.mock)["rivalmart"]
    db.products.drop()

    ours = {p["name"]: p["price"] for p in products()}
    docs = []
    for item in fetch_rivalmart():
        doc = {k: v for k, v in item.items() if v is not None}       # documents need no empty fields
        if item["price"] < ours.get(item["name"], 0):
            doc["promo"] = {"vs_shoplah": round(item["price"] - ours[item["name"]], 2), "flag": "undercut"}
        docs.append(doc)
    db.products.insert_many(docs)

    shapes = Counter(tuple(sorted(k for k in d if k != "_id")) for d in db.products.find())
    print(f"1. Documents stored:          {db.products.count_documents({}):>4}")
    print(f"2. Different document shapes: {len(shapes):>4}")
    for fields, n in shapes.most_common():
        extra = [f for f in fields if f in ("rating", "promo")]
        print(f"      {n:>3} documents with {len(fields)} fields  (has: {', '.join(extra) or 'neither rating nor promo'})")

    no_rating = db.products.count_documents({"rating": {"$exists": False}})
    undercut = db.products.count_documents({"promo.flag": "undercut"})
    print(f"3. Products with no rating:   {no_rating:>4}   query: {{'rating': {{'$exists': False}}}}")
    print(f"4. Undercutting ShopLah:      {undercut:>4}   query: {{'promo.flag': 'undercut'}}")

    pipeline = [{"$group": {"_id": "$category", "products": {"$sum": 1}, "avg_price": {"$avg": "$price"}}},
                {"$sort": {"avg_price": -1}}]
    print("5. Average RivalMart price by category (aggregation pipeline):")
    for row in db.products.aggregate(pipeline):
        print(f"      {row['_id']:<8} {row['products']:>3} products   S${row['avg_price']:,.2f}")


if __name__ == "__main__":
    main()
