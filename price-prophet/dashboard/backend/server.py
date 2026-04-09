"""Price Prophet Dashboard — FastAPI backend."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from lib.tracker import PriceTracker

DATA_DIR = PROJECT_ROOT / "data"

app = FastAPI(title="Price Prophet Dashboard API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def get_tracker() -> PriceTracker:
    return PriceTracker(DATA_DIR)


@app.get("/api/stats")
def get_stats():
    return get_tracker().get_stats()


@app.get("/api/products")
def list_products():
    tracker = get_tracker()
    products = tracker.list_tracked_products()
    result = []
    for p in products:
        best = p.best_current_price
        result.append({
            "name": p.product_name,
            "target_price": p.target_price,
            "tags": p.tags,
            "best_price": best.price if best else None,
            "best_store": best.store if best else None,
            "best_url": best.url if best else None,
            "all_time_low": p.all_time_low,
            "all_time_low_store": p.all_time_low_store,
            "trend": p.trend,
            "check_count": len(p.points),
            "store_count": len(p.latest_prices),
            "stores": {
                store: {"price": pt.price, "in_stock": pt.in_stock, "url": pt.url}
                for store, pt in p.latest_prices.items()
            },
            "created_at": p.created_at,
        })
    result.sort(key=lambda x: x["name"])
    return result


@app.get("/api/products/{name}")
def get_product(name: str):
    tracker = get_tracker()
    history = tracker.load_history(name)
    if not history.points:
        return {"error": "Product not found"}

    # Price history for chart
    chart_data = []
    for pt in history.points:
        chart_data.append({
            "timestamp": pt.timestamp,
            "price": pt.price,
            "store": pt.store,
            "in_stock": pt.in_stock,
        })

    best = history.best_current_price
    return {
        "name": history.product_name,
        "target_price": history.target_price,
        "tags": history.tags,
        "trend": history.trend,
        "all_time_low": history.all_time_low,
        "all_time_low_store": history.all_time_low_store,
        "all_time_low_date": history.all_time_low_date,
        "best_price": best.price if best else None,
        "best_store": best.store if best else None,
        "current_prices": {
            store: {"price": pt.price, "in_stock": pt.in_stock, "url": pt.url, "timestamp": pt.timestamp}
            for store, pt in history.latest_prices.items()
        },
        "price_history": chart_data,
        "check_count": len(history.points),
        "created_at": history.created_at,
    }


@app.get("/api/deals")
def get_deals(limit: int = Query(50, ge=1, le=500)):
    tracker = get_tracker()
    return {
        "deals": tracker.get_recent_deals(limit),
        "total_savings": tracker.get_total_savings(),
    }


@app.get("/api/comparison/{name}")
def get_price_comparison(name: str):
    """Cross-store price comparison for a product."""
    tracker = get_tracker()
    history = tracker.load_history(name)
    stores = {}
    for pt in history.points:
        if pt.store not in stores:
            stores[pt.store] = []
        stores[pt.store].append({"price": pt.price, "timestamp": pt.timestamp, "in_stock": pt.in_stock})
    return {"product": name, "stores": stores}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("DASHBOARD_PORT", "8585"))
    uvicorn.run(app, host="0.0.0.0", port=port)
