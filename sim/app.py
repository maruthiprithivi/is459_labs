"""IS459 simulators, served at http://localhost:8000

- ShopLah live event stream (Lesson 1): a flash sale's clickstream as
  Server-Sent Events, plus the catalogue as JSON.
- Coinbase replay (Lesson 2, sim/coinbase.py): a recorded copy of the Coinbase
  public market-data API, used when the live API is out of reach.
- RivalMart (Lessons 2 and 3): a small competitor shop with HTML pages,
  robots.txt, and a JSON API with a key, cursor pagination and a rate limit.
- ShopLah orders queue (Lesson 3) and a mini Kafka cluster (Lesson 7, sim/kafka.py).

Everything here runs offline inside the lab container. The only real service the labs call is the Coinbase public API in Lesson 2.
"""
import asyncio
import html
import json
import random
import time
from collections import defaultdict, deque
from datetime import datetime, timezone

from fastapi import FastAPI, Header, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, StreamingResponse

from sim.catalogue import products, rival_listings
from sim.orders import order_log
from sim.kafka import router as kafka_router
from sim.coinbase import router as coinbase_router

app = FastAPI(title="IS459 simulators")
app.include_router(kafka_router)
app.include_router(coinbase_router)
SHOP = products()
RIVAL = rival_listings()
RIVAL_BY_SLUG = {r["slug"]: r for r in RIVAL}
PAGE_SIZE = 12
API_KEY = "is459-student"


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/", response_class=HTMLResponse)
def index():
    return _page("IS459 simulators", """
<h1>IS459 simulators</h1>
<ul>
<li><a href="/shoplah/products.json">ShopLah catalogue (JSON)</a></li>
<li><a href="/shoplah/stream">ShopLah live event stream (Server-Sent Events)</a></li>
<li><a href="/shoplah/orders">ShopLah order queue (Lesson 3)</a></li>
<li><a href="/cb/products">Coinbase API replay (Lesson 2)</a></li>
<li><a href="/kafka/topics">Mini Kafka cluster (Lesson 7)</a></li>
<li><a href="/rival/">RivalMart shop (to scrape)</a></li>
<li><a href="/robots.txt">robots.txt</a></li>
<li><a href="/docs">API documentation</a></li>
</ul>""")


# ---------------------------------------------------------------- ShopLah

@app.get("/shoplah/products.json")
def shop_products():
    return SHOP


def _event(rng, seq):
    weights = [1 / (i + 1) ** 0.9 for i in range(len(SHOP))]
    p = rng.choices(SHOP, weights=weights)[0]
    kind = rng.choices(["view", "add_to_cart", "purchase"], [80, 15, 5])[0]
    return {
        "event_id": f"live-{seq}",
        "event_time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "user_id": f"U{rng.randint(1, 60000):05d}",
        "event_type": kind,
        "product_id": p["product_id"],
        "price": p["price"],
        "quantity": 1 if kind != "purchase" else rng.choice([1, 1, 1, 2]),
        "device": rng.choice(["ios", "android", "web"]),
    }


@app.get("/shoplah/stream")
async def shop_stream(rate: int = 40):
    """Events arrive in bursts, like a real sale. `rate` is the average events per second."""
    rate = max(1, min(rate, 500))

    async def gen():
        rng = random.Random()
        seq = 0
        while True:
            burst = max(1, int(rng.gauss(rate / 5, rate / 15)))
            for _ in range(burst):
                seq += 1
                yield f"data: {json.dumps(_event(rng, seq))}\n\n"
            await asyncio.sleep(0.2)

    return StreamingResponse(gen(), media_type="text/event-stream")


ORDERS = order_log()


@app.get("/shoplah/orders")
def shop_orders(offset: int = 0, limit: int = 500):
    """Poll the `orders` topic: read up to `limit` messages starting at `offset` (Lesson 3)."""
    offset, limit = max(0, offset), max(1, min(limit, 1000))
    chunk = ORDERS[offset: offset + limit]
    nxt = offset + len(chunk)
    return {"topic": "orders", "messages": chunk, "next_offset": nxt, "end": nxt >= len(ORDERS)}


# ---------------------------------------------------------------- RivalMart

ROBOTS = """# RivalMart robots.txt
User-agent: *
Disallow: /rival/admin/
Disallow: /rival/cart
Crawl-delay: 1
"""


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    return ROBOTS


def _page(title, body):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:960px;margin:24px auto;padding:0 16px;color:#14171f}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}}.product{{border:1px solid #d9dde3;border-radius:12px;padding:16px}}
.price{{font-weight:700}}.sold-out{{color:#8a2d08}}nav a{{margin-right:12px}}</style></head><body>{body}</body></html>"""


def _price_text(r):
    # RivalMart's site is inconsistent on purpose: three price formats.
    n = int(r["sku"][3:])
    if n % 7 == 0:
        return f"SGD {r['price']:.2f}"
    if n % 5 == 0:
        return f"${r['price']:,.2f}"
    return f"S${r['price']:,.2f}"


@app.get("/rival/", response_class=HTMLResponse)
def rival_home():
    cats = sorted({r["category"] for r in RIVAL})
    links = "".join(f'<li><a href="/rival/catalogue?category={c}">{c}</a></li>' for c in cats)
    return _page("RivalMart", f"""<header><h1>RivalMart</h1><p>Prices you'll love. Fictional shop for IS459 labs.</p></header>
<nav><a href="/rival/catalogue">All products</a><a href="/rival/cart">Cart</a></nav>
<h2>Categories</h2><ul class="categories">{links}</ul>""")


@app.get("/rival/catalogue", response_class=HTMLResponse)
def rival_catalogue(page: int = 1, category: str | None = None):
    items = [r for r in RIVAL if category is None or r["category"] == category]
    pages = max(1, -(-len(items) // PAGE_SIZE))
    page = max(1, min(page, pages))
    chunk = items[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
    cards = []
    for r in chunk:
        stock = '<span class="stock">In stock</span>' if r["in_stock"] else '<span class="stock sold-out">Sold out</span>'
        cards.append(f"""<article class="product" data-sku="{r['sku']}">
<h3><a href="/rival/product/{r['slug']}">{html.escape(r['name'])}</a></h3>
<p class="category">{r['category']}</p><p><span class="price">{_price_text(r)}</span> {stock}</p></article>""")
    q = f"&category={category}" if category else ""
    nav = []
    if page > 1:
        nav.append(f'<li class="previous"><a href="/rival/catalogue?page={page - 1}{q}">Previous</a></li>')
    if page < pages:
        nav.append(f'<li class="next"><a href="/rival/catalogue?page={page + 1}{q}">Next</a></li>')
    return _page(f"RivalMart catalogue page {page}", f"""<h1>All products</h1><p class="pager-info">Page {page} of {pages}</p>
<section class="grid">{''.join(cards)}</section><ul class="pager">{''.join(nav)}</ul>""")


@app.get("/rival/product/{slug}", response_class=HTMLResponse)
def rival_product(slug: str):
    r = RIVAL_BY_SLUG.get(slug)
    if not r:
        return HTMLResponse(_page("Not found", "<h1>Product not found</h1>"), status_code=404)
    rating = f'<span class="rating">{r["rating"]}</span> / 5' if r["rating"] is not None else '<span class="rating">No rating yet</span>'
    return _page(r["name"], f"""<article class="product-detail" data-sku="{r['sku']}">
<h1>{html.escape(r['name'])}</h1>
<table class="specs"><tr><th>SKU</th><td class="sku">{r['sku']}</td></tr>
<tr><th>Category</th><td class="category">{r['category']}</td></tr>
<tr><th>Price</th><td class="price">{_price_text(r)}</td></tr>
<tr><th>Availability</th><td class="availability">{"In stock" if r["in_stock"] else "Sold out"}</td></tr>
<tr><th>Rating</th><td>{rating} ({r['reviews']} reviews)</td></tr></table></article>""")


@app.get("/rival/admin/", response_class=HTMLResponse)
def rival_admin():
    return _page("Admin", "<h1>Staff only</h1><p>robots.txt asks crawlers not to come here.</p>")


@app.get("/rival/cart", response_class=HTMLResponse)
def rival_cart():
    return _page("Cart", "<h1>Your cart is empty</h1>")


# RivalMart API: key, cursor pagination, 5 requests per second per client.
_hits: dict[str, deque] = defaultdict(deque)


@app.get("/rival/api/products")
def rival_api(request: Request, cursor: int = 0, limit: int = 20, x_api_key: str | None = Header(default=None)):
    if x_api_key != API_KEY:
        return JSONResponse({"error": "missing or wrong X-Api-Key header"}, status_code=401)
    now = time.monotonic()
    q = _hits[request.client.host if request.client else "?"]
    while q and now - q[0] > 1:
        q.popleft()
    if len(q) >= 5:
        return JSONResponse({"error": "rate limit: 5 requests per second"}, status_code=429, headers={"Retry-After": "1"})
    q.append(now)
    cursor, limit = max(0, cursor), max(1, min(limit, 50))
    chunk = RIVAL[cursor: cursor + limit]
    nxt = cursor + limit if cursor + limit < len(RIVAL) else None
    return {"items": chunk, "next_cursor": nxt, "count": len(chunk)}
