#!/usr/bin/env python3
"""Seed data/history and data/deals with realistic fake data for dashboard demo."""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HISTORY_DIR = ROOT / "data" / "history"
DEALS_DIR = ROOT / "data" / "deals"
HISTORY_DIR.mkdir(parents=True, exist_ok=True)
DEALS_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)

PRODUCTS = [
    {
        "name": "Sony WH-1000XM5 Headphones",
        "target": 280.0,
        "tags": ["electronics", "audio"],
        "stores": {
            "amazon":  ("https://www.amazon.com/dp/B09XS7JWHH",  399.99),
            "walmart": ("https://www.walmart.com/ip/123",        389.00),
            "bestbuy": ("https://www.bestbuy.com/site/6505727",  379.99),
        },
    },
    {
        "name": "Apple AirPods Pro 2",
        "target": 200.0,
        "tags": ["electronics", "audio"],
        "stores": {
            "amazon":  ("https://www.amazon.com/dp/B0BDHWDR12",  249.00),
            "walmart": ("https://www.walmart.com/ip/456",        239.00),
            "bestbuy": ("https://www.bestbuy.com/site/6447382",  229.99),
        },
    },
    {
        "name": "LG C3 65 inch OLED TV",
        "target": 1500.0,
        "tags": ["electronics", "tv"],
        "stores": {
            "amazon":  ("https://www.amazon.com/dp/B0BVBQB5CN", 1799.00),
            "bestbuy": ("https://www.bestbuy.com/site/6535482", 1699.99),
        },
    },
    {
        "name": "Keychron K2 Mechanical Keyboard",
        "target": 80.0,
        "tags": ["electronics", "keyboard"],
        "stores": {
            "amazon": ("https://www.amazon.com/dp/B08B3MPYSZ",  99.99),
            "ebay":   ("https://www.ebay.com/itm/123",          89.99),
        },
    },
    {
        "name": "Dyson V15 Detect Vacuum",
        "target": 600.0,
        "tags": ["home"],
        "stores": {
            "amazon":  ("https://www.amazon.com/dp/B08VLJNY55", 749.99),
            "walmart": ("https://www.walmart.com/ip/789",       729.00),
            "bestbuy": ("https://www.bestbuy.com/site/6452212", 699.99),
        },
    },
    {
        "name": "Nintendo Switch OLED",
        "target": 300.0,
        "tags": ["gaming"],
        "stores": {
            "amazon":  ("https://www.amazon.com/dp/B098RKWHHZ", 349.99),
            "walmart": ("https://www.walmart.com/ip/321",       339.00),
            "bestbuy": ("https://www.bestbuy.com/site/6470923", 349.99),
        },
    },
]


def slugify(name: str) -> str:
    import re
    slug = name.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    return slug[:80]


def gen_history(product: dict, days: int = 30) -> dict:
    points = []
    now = datetime.now(timezone.utc)
    atl = None
    atl_store = ""
    atl_date = ""

    for store, (url, base) in product["stores"].items():
        price = base
        for d in range(days, 0, -1):
            ts = (now - timedelta(days=d)).isoformat() + "Z"
            # Random walk biased downward
            change = random.uniform(-0.04, 0.03)
            price = max(base * 0.55, price * (1 + change))
            # Occasional bigger drop
            if random.random() < 0.06:
                price *= random.uniform(0.85, 0.93)
            rounded = round(price, 2)
            points.append({
                "price": rounded,
                "store": store,
                "url": url,
                "timestamp": ts,
                "in_stock": random.random() > 0.03,
                "original_price": base,
            })
            if atl is None or rounded < atl:
                atl = rounded
                atl_store = store
                atl_date = ts

    points.sort(key=lambda p: p["timestamp"])

    return {
        "product_name": product["name"],
        "target_price": product["target"],
        "tags": product["tags"],
        "points": points,
        "all_time_low": atl,
        "all_time_low_store": atl_store,
        "all_time_low_date": atl_date,
        "created_at": (now - timedelta(days=days)).isoformat() + "Z",
    }


def gen_deals(histories: list[dict]) -> list[dict]:
    deals = []
    for h in histories:
        # Pick a few drop events from the history
        by_store: dict[str, list[dict]] = {}
        for p in h["points"]:
            by_store.setdefault(p["store"], []).append(p)

        for store, pts in by_store.items():
            for i in range(1, len(pts)):
                prev = pts[i - 1]["price"]
                curr = pts[i]["price"]
                if prev > 0 and curr < prev:
                    drop_pct = (prev - curr) / prev * 100
                    if drop_pct >= 6:
                        deals.append({
                            "product_name": h["product_name"],
                            "deal_type": "price_drop",
                            "store": store,
                            "url": pts[i]["url"],
                            "current_price": curr,
                            "previous_price": prev,
                            "target_price": h["target_price"],
                            "drop_amount": round(prev - curr, 2),
                            "drop_pct": round(drop_pct, 1),
                            "savings": round(prev - curr, 2),
                            "timestamp": pts[i]["timestamp"],
                            "message": f"Price drop! {h['product_name']} on {store}: ${prev:.2f} -> ${curr:.2f}",
                        })

        # Target hit
        if h["all_time_low"] and h["target_price"] and h["all_time_low"] <= h["target_price"]:
            deals.append({
                "product_name": h["product_name"],
                "deal_type": "target_hit",
                "store": h["all_time_low_store"],
                "url": next(iter(h["points"]))["url"],
                "current_price": h["all_time_low"],
                "previous_price": None,
                "target_price": h["target_price"],
                "drop_amount": 0.0,
                "drop_pct": 0.0,
                "savings": round(h["target_price"] - h["all_time_low"], 2),
                "timestamp": h["all_time_low_date"],
                "message": f"Target hit! {h['product_name']}: ${h['all_time_low']:.2f}",
            })

        # ATL deal
        deals.append({
            "product_name": h["product_name"],
            "deal_type": "all_time_low",
            "store": h["all_time_low_store"],
            "url": next(iter(h["points"]))["url"],
            "current_price": h["all_time_low"],
            "previous_price": None,
            "target_price": h["target_price"],
            "drop_amount": 0.0,
            "drop_pct": 0.0,
            "savings": 0.0,
            "timestamp": h["all_time_low_date"],
            "message": f"All-time low! {h['product_name']}: ${h['all_time_low']:.2f}",
        })

    deals.sort(key=lambda d: d["timestamp"])
    return deals


def main() -> None:
    histories = []
    for product in PRODUCTS:
        h = gen_history(product)
        histories.append(h)
        path = HISTORY_DIR / f"{slugify(product['name'])}.json"
        path.write_text(json.dumps(h, indent=2), encoding="utf-8")
        print(f"  wrote {path.relative_to(ROOT)}  ({len(h['points'])} points)")

    deals = gen_deals(histories)
    deal_log = DEALS_DIR / "deal-log.json"
    deal_log.write_text(json.dumps(deals, indent=2), encoding="utf-8")
    print(f"  wrote {deal_log.relative_to(ROOT)}  ({len(deals)} deals)")


if __name__ == "__main__":
    main()
