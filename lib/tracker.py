"""Price tracker — stores history, detects drops, identifies deals.

Maintains a JSON-based price history per product. Detects:
- Price drops (absolute and percentage)
- All-time low prices
- Back-in-stock events
- Price trend direction (falling, rising, stable)
- Cross-store best price
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from .scraper import PriceResult

logger = logging.getLogger("priceprophet.tracker")


@dataclass
class PricePoint:
    """A single price observation."""
    price: float
    store: str
    url: str
    timestamp: str
    in_stock: bool = True
    original_price: Optional[float] = None


@dataclass
class PriceHistory:
    """Full price history for a product."""
    product_name: str
    target_price: Optional[float] = None
    tags: list[str] = field(default_factory=list)
    points: list[PricePoint] = field(default_factory=list)
    all_time_low: Optional[float] = None
    all_time_low_store: str = ""
    all_time_low_date: str = ""
    created_at: str = ""

    @property
    def latest_prices(self) -> dict[str, PricePoint]:
        """Get the most recent price per store."""
        latest: dict[str, PricePoint] = {}
        for p in reversed(self.points):
            if p.store not in latest:
                latest[p.store] = p
        return latest

    @property
    def best_current_price(self) -> Optional[PricePoint]:
        """Get the lowest current price across all stores."""
        latest = self.latest_prices
        if not latest:
            return None
        in_stock = [p for p in latest.values() if p.in_stock]
        if not in_stock:
            return None
        return min(in_stock, key=lambda p: p.price)

    @property
    def trend(self) -> str:
        """Determine price trend from last 5 observations."""
        recent = [p.price for p in self.points[-5:] if p.price > 0]
        if len(recent) < 2:
            return "unknown"
        avg_first = sum(recent[:len(recent)//2]) / max(len(recent)//2, 1)
        avg_second = sum(recent[len(recent)//2:]) / max(len(recent) - len(recent)//2, 1)
        diff_pct = (avg_second - avg_first) / max(avg_first, 0.01) * 100
        if diff_pct < -2:
            return "falling"
        if diff_pct > 2:
            return "rising"
        return "stable"


@dataclass
class Deal:
    """A detected deal / price alert."""
    product_name: str
    deal_type: str       # "price_drop", "target_hit", "all_time_low", "back_in_stock"
    store: str
    url: str
    current_price: float
    previous_price: Optional[float] = None
    target_price: Optional[float] = None
    drop_amount: float = 0.0
    drop_pct: float = 0.0
    savings: float = 0.0
    timestamp: str = ""
    message: str = ""


class PriceTracker:
    """Manages price histories, detects deals and price changes."""

    def __init__(self, data_dir: str | Path) -> None:
        self.data_dir = Path(data_dir)
        self.history_dir = self.data_dir / "history"
        self.deals_dir = self.data_dir / "deals"
        self.history_dir.mkdir(parents=True, exist_ok=True)
        self.deals_dir.mkdir(parents=True, exist_ok=True)

    # -- history management -------------------------------------------------

    def _history_path(self, product_name: str) -> Path:
        slug = self._slugify(product_name)
        return self.history_dir / f"{slug}.json"

    def load_history(self, product_name: str) -> PriceHistory:
        """Load or create price history for a product."""
        path = self._history_path(product_name)
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return self._dict_to_history(data)
        return PriceHistory(
            product_name=product_name,
            created_at=datetime.now(timezone.utc).isoformat() + "Z",
        )

    def save_history(self, history: PriceHistory) -> None:
        """Save price history to disk."""
        path = self._history_path(history.product_name)
        path.write_text(
            json.dumps(asdict(history), indent=2, default=str),
            encoding="utf-8",
        )

    def list_tracked_products(self) -> list[PriceHistory]:
        """List all tracked products."""
        products = []
        for f in self.history_dir.glob("*.json"):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                products.append(self._dict_to_history(data))
            except (json.JSONDecodeError, KeyError):
                continue
        return products

    # -- price recording + deal detection -----------------------------------

    def record_prices(
        self,
        product_name: str,
        results: list[PriceResult],
        target_price: Optional[float] = None,
        tags: Optional[list[str]] = None,
    ) -> list[Deal]:
        """Record new price observations and detect deals.

        Returns a list of detected deals / alerts.
        """
        history = self.load_history(product_name)
        if target_price is not None:
            history.target_price = target_price
        if tags:
            history.tags = tags

        deals = []
        now = datetime.now(timezone.utc).isoformat() + "Z"

        for result in results:
            if result.error or result.price is None:
                continue

            # Create price point
            point = PricePoint(
                price=result.price,
                store=result.store,
                url=result.url,
                timestamp=now,
                in_stock=result.in_stock,
                original_price=result.original_price,
            )

            # Get previous price for this store
            prev = self._get_previous_price(history, result.store)

            # Detect deals before adding the new point
            detected = self._detect_deals(history, point, prev, target_price)
            deals.extend(detected)

            # Add to history
            history.points.append(point)

            # Update all-time low
            if history.all_time_low is None or result.price < history.all_time_low:
                history.all_time_low = result.price
                history.all_time_low_store = result.store
                history.all_time_low_date = now

        self.save_history(history)

        # Save deals
        if deals:
            self._save_deals(deals)

        return deals

    def _detect_deals(
        self,
        history: PriceHistory,
        current: PricePoint,
        previous: Optional[PricePoint],
        target: Optional[float],
    ) -> list[Deal]:
        """Detect deal conditions from a new price point."""
        deals = []
        now = datetime.now(timezone.utc).isoformat() + "Z"

        # 1. Price drop from previous check
        if previous and previous.price > 0 and current.price < previous.price:
            drop = previous.price - current.price
            drop_pct = (drop / previous.price) * 100

            if drop_pct >= float(os.environ.get("DROP_THRESHOLD_PCT", "5")):
                deals.append(Deal(
                    product_name=history.product_name,
                    deal_type="price_drop",
                    store=current.store,
                    url=current.url,
                    current_price=current.price,
                    previous_price=previous.price,
                    target_price=target,
                    drop_amount=round(drop, 2),
                    drop_pct=round(drop_pct, 1),
                    savings=round(drop, 2),
                    timestamp=now,
                    message=(
                        f"Price drop! {history.product_name} on {current.store}: "
                        f"${previous.price:.2f} -> ${current.price:.2f} "
                        f"(-${drop:.2f}, -{drop_pct:.1f}%)"
                    ),
                ))

        # 2. Target price hit
        if target and current.price <= target:
            # Only alert if we haven't already alerted at this price level
            prev_target_hit = any(
                p.price <= target for p in history.points
                if p.store == current.store
            )
            if not prev_target_hit:
                deals.append(Deal(
                    product_name=history.product_name,
                    deal_type="target_hit",
                    store=current.store,
                    url=current.url,
                    current_price=current.price,
                    target_price=target,
                    savings=round(target - current.price, 2) if current.price < target else 0,
                    timestamp=now,
                    message=(
                        f"Target price hit! {history.product_name} on {current.store}: "
                        f"${current.price:.2f} (target: ${target:.2f})"
                    ),
                ))

        # 3. All-time low
        if history.all_time_low is not None and current.price < history.all_time_low:
            deals.append(Deal(
                product_name=history.product_name,
                deal_type="all_time_low",
                store=current.store,
                url=current.url,
                current_price=current.price,
                previous_price=history.all_time_low,
                drop_amount=round(history.all_time_low - current.price, 2),
                timestamp=now,
                message=(
                    f"ALL-TIME LOW! {history.product_name} on {current.store}: "
                    f"${current.price:.2f} (previous low: ${history.all_time_low:.2f})"
                ),
            ))

        # 4. Back in stock
        if previous and not previous.in_stock and current.in_stock:
            deals.append(Deal(
                product_name=history.product_name,
                deal_type="back_in_stock",
                store=current.store,
                url=current.url,
                current_price=current.price,
                timestamp=now,
                message=(
                    f"Back in stock! {history.product_name} on {current.store}: "
                    f"${current.price:.2f}"
                ),
            ))

        return deals

    def _get_previous_price(self, history: PriceHistory, store: str) -> Optional[PricePoint]:
        """Get the most recent price point for a store."""
        for p in reversed(history.points):
            if p.store == store:
                return p
        return None

    # -- deal log -----------------------------------------------------------

    def _save_deals(self, deals: list[Deal]) -> None:
        """Append deals to the deal log."""
        log_path = self.deals_dir / "deal-log.json"
        existing = []
        if log_path.exists():
            try:
                existing = json.loads(log_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                existing = []

        for d in deals:
            existing.append(asdict(d))

        log_path.write_text(json.dumps(existing, indent=2, default=str), encoding="utf-8")

    def get_recent_deals(self, limit: int = 50) -> list[dict]:
        """Get recent deals from the log."""
        log_path = self.deals_dir / "deal-log.json"
        if not log_path.exists():
            return []
        try:
            deals = json.loads(log_path.read_text(encoding="utf-8"))
            return deals[-limit:][::-1]  # newest first
        except json.JSONDecodeError:
            return []

    def get_total_savings(self) -> float:
        """Calculate total savings across all deals."""
        deals = self.get_recent_deals(limit=10000)
        return round(sum(d.get("savings", 0) for d in deals), 2)

    # -- analytics ----------------------------------------------------------

    def get_stats(self) -> dict:
        """Overall tracker statistics."""
        products = self.list_tracked_products()
        deals = self.get_recent_deals(limit=10000)

        total_checks = sum(len(p.points) for p in products)
        stores = set()
        for p in products:
            for pt in p.points:
                stores.add(pt.store)

        return {
            "tracked_products": len(products),
            "total_price_checks": total_checks,
            "total_deals_found": len(deals),
            "total_savings": self.get_total_savings(),
            "stores_monitored": len(stores),
            "store_names": sorted(stores),
            "deals_by_type": self._count_by_key(deals, "deal_type"),
        }

    @staticmethod
    def _count_by_key(items: list[dict], key: str) -> dict[str, int]:
        counts: dict[str, int] = {}
        for item in items:
            val = item.get(key, "unknown")
            counts[val] = counts.get(val, 0) + 1
        return counts

    @staticmethod
    def _slugify(name: str) -> str:
        import re
        slug = name.lower().strip()
        slug = re.sub(r"[^\w\s-]", "", slug)
        slug = re.sub(r"[\s_]+", "-", slug)
        return slug[:80]

    @staticmethod
    def _dict_to_history(data: dict) -> PriceHistory:
        points = [PricePoint(**p) for p in data.get("points", [])]
        return PriceHistory(
            product_name=data["product_name"],
            target_price=data.get("target_price"),
            tags=data.get("tags", []),
            points=points,
            all_time_low=data.get("all_time_low"),
            all_time_low_store=data.get("all_time_low_store", ""),
            all_time_low_date=data.get("all_time_low_date", ""),
            created_at=data.get("created_at", ""),
        )


# Need os for env var access in _detect_deals
import os
