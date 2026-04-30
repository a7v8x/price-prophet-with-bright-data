"""Price scraper — fetches real-time prices using Bright Data MCP.

Auto-detects the correct MCP tool based on URL:
  amazon.com  → web_data_amazon_product
  walmart.com → web_data_walmart_product
  ebay.com    → web_data_ebay_product
  bestbuy.com → web_data_bestbuy_products
  etsy.com    → web_data_etsy_products
  other       → scrape_as_markdown + AI extraction

Also supports keyword searches via:
  search_engine → find products → scrape prices
  web_data_google_shopping → comparison prices
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import urlparse

import httpx

logger = logging.getLogger("priceprophet.scraper")


@dataclass
class PriceResult:
    """Result of a single price check."""
    product_name: str
    store: str
    url: str
    price: Optional[float]
    currency: str = "USD"
    in_stock: bool = True
    original_price: Optional[float] = None  # before discount
    rating: Optional[float] = None
    review_count: Optional[int] = None
    seller: str = ""
    scraped_at: str = ""
    tool_used: str = ""
    raw_data: dict = field(default_factory=dict)
    error: Optional[str] = None


# URL → MCP tool mapping
STORE_TOOLS = {
    "amazon.com": "web_data_amazon_product",
    "amazon.co.uk": "web_data_amazon_product",
    "amazon.de": "web_data_amazon_product",
    "amazon.ca": "web_data_amazon_product",
    "walmart.com": "web_data_walmart_product",
    "ebay.com": "web_data_ebay_product",
    "bestbuy.com": "web_data_bestbuy_products",
    "etsy.com": "web_data_etsy_products",
}

STORE_SEARCH_TOOLS = {
    "amazon": "web_data_amazon_product_search",
    "google": "web_data_google_shopping",
}


class PriceScraper:
    """Fetches prices from multiple stores via Bright Data MCP."""

    def __init__(
        self,
        api_token: Optional[str] = None,
        mode: str = "pro",
        groups: Optional[list[str]] = None,
    ) -> None:
        self.api_token = api_token or os.environ.get("BRIGHTDATA_API_TOKEN", "")
        self.mode = mode
        self.groups = groups or ["ecommerce"]
        self._http = httpx.Client(timeout=180.0)
        self.call_count = 0
        self.errors = 0
        self._session_id: Optional[str] = None
        self._mcp_url: Optional[str] = None

    def close(self) -> None:
        self._http.close()

    # -- main API -----------------------------------------------------------

    def check_price(self, url: str, product_name: str = "") -> PriceResult:
        """Check the price of a product at a specific URL."""
        now = datetime.now(timezone.utc).isoformat() + "Z"
        store = self._detect_store(url)
        tool = self._pick_tool(url)

        result = PriceResult(
            product_name=product_name,
            store=store,
            url=url,
            price=None,
            scraped_at=now,
            tool_used=tool,
        )

        try:
            raw = self._call_mcp(tool, {"url": url})

            if isinstance(raw, dict) and "error" in raw:
                result.error = raw["error"]
                self.errors += 1
                return result

            result.raw_data = raw if isinstance(raw, dict) else {"data": raw}
            self._extract_price(result, raw, tool)

        except Exception as e:
            result.error = str(e)
            self.errors += 1
            logger.error("Price check failed for %s: %s", url, e)

        return result

    def check_prices_batch(self, urls: list[str], product_name: str = "") -> list[PriceResult]:
        """Check prices across multiple URLs for the same product."""
        results = []
        for url in urls:
            r = self.check_price(url, product_name)
            results.append(r)
        return results

    def parse_raw(
        self,
        url: str,
        raw: Any,
        tool: Optional[str] = None,
        product_name: str = "",
    ) -> PriceResult:
        """Build a PriceResult from a pre-fetched MCP payload (no network call).

        Used when the Bright Data MCP tools are invoked outside this process —
        e.g. by the Claude Code Bright Data plugin — and the raw response is
        handed to Price Prophet for parsing, history, and notifications.
        """
        now = datetime.now(timezone.utc).isoformat() + "Z"
        result = PriceResult(
            product_name=product_name,
            store=self._detect_store(url),
            url=url,
            price=None,
            scraped_at=now,
            tool_used=tool or self._pick_tool(url),
        )
        if isinstance(raw, str):
            try:
                parsed = json.loads(raw)
                raw = parsed
            except (json.JSONDecodeError, TypeError):
                pass
        if isinstance(raw, dict):
            result.raw_data = raw
        elif raw is not None:
            result.raw_data = {"data": raw}
        try:
            self._extract_price(result, raw, result.tool_used)
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
        return result

    def search_deals(
        self,
        query: str,
        stores: list[str] | None = None,
        max_results: int = 10,
    ) -> list[PriceResult]:
        """Search for products across stores and return prices."""
        stores = stores or ["amazon", "google"]
        results = []

        for store in stores:
            if store in STORE_SEARCH_TOOLS:
                tool = STORE_SEARCH_TOOLS[store]
                try:
                    raw = self._call_mcp(tool, {"query": query, "num_results": max_results})
                    if isinstance(raw, list):
                        for item in raw[:max_results]:
                            r = self._parse_search_result(item, store, tool, query)
                            if r:
                                results.append(r)
                    elif isinstance(raw, dict) and not raw.get("error"):
                        items = raw.get("results", raw.get("products", raw.get("organic", [])))
                        if isinstance(items, list):
                            for item in items[:max_results]:
                                r = self._parse_search_result(item, store, tool, query)
                                if r:
                                    results.append(r)
                except Exception as e:
                    logger.error("Search failed on %s: %s", store, e)
            else:
                # Fall back to general search
                try:
                    raw = self._call_mcp("search_engine", {
                        "query": f"{query} price site:{store}.com",
                        "engine": "google",
                        "num_results": max_results,
                    })
                    if isinstance(raw, dict) and "organic" in raw:
                        for item in raw["organic"][:5]:
                            url = item.get("url", item.get("link", ""))
                            if url:
                                r = self.check_price(url, query)
                                if r.price is not None:
                                    results.append(r)
                except Exception as e:
                    logger.error("Fallback search failed: %s", e)

        # Sort by price
        results.sort(key=lambda r: r.price if r.price is not None else float("inf"))
        return results

    # -- MCP communication --------------------------------------------------

    def _build_mcp_url(self) -> str:
        if self._mcp_url:
            return self._mcp_url
        base_url = os.environ.get("BRIGHTDATA_MCP_URL", "https://mcp.brightdata.com/mcp")
        url_params = [f"token={self.api_token}"]
        if self.mode == "pro":
            url_params.append("pro=1")
        if self.groups:
            url_params.append(f"groups={','.join(self.groups)}")
        sep = "&" if "?" in base_url else "?"
        self._mcp_url = f"{base_url}{sep}{'&'.join(url_params)}"
        return self._mcp_url

    def _mcp_headers(self) -> dict:
        h = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.api_token}",
        }
        if self._session_id:
            h["Mcp-Session-Id"] = self._session_id
        return h

    @staticmethod
    def _parse_mcp_response(response: httpx.Response) -> dict:
        """Parse a Bright Data MCP response (JSON or SSE-framed)."""
        ctype = response.headers.get("content-type", "")
        if "text/event-stream" in ctype:
            for line in response.text.splitlines():
                if line.startswith("data:"):
                    payload = line[5:].strip()
                    if payload:
                        try:
                            return json.loads(payload)
                        except json.JSONDecodeError:
                            continue
            return {}
        try:
            return response.json()
        except Exception:  # noqa: BLE001
            return {}

    def _ensure_session(self) -> None:
        if self._session_id:
            return
        mcp_url = self._build_mcp_url()
        init_rpc = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "price-prophet", "version": "0.1"},
            },
        }
        resp = self._http.post(mcp_url, json=init_rpc, headers=self._mcp_headers())
        resp.raise_for_status()
        sid = resp.headers.get("mcp-session-id") or resp.headers.get("Mcp-Session-Id")
        if not sid:
            raise RuntimeError("Bright Data MCP did not return a session id on initialize")
        self._session_id = sid
        # Required follow-up notification per MCP spec.
        notif = {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}
        try:
            self._http.post(mcp_url, json=notif, headers=self._mcp_headers())
        except Exception as e:  # noqa: BLE001
            logger.debug("notifications/initialized failed (non-fatal): %s", e)

    def _call_mcp(self, tool: str, params: dict, *, _retries: int = 2) -> Any:
        """Call a Bright Data MCP tool."""
        self.call_count += 1
        self._ensure_session()
        mcp_url = self._build_mcp_url()

        rpc = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "tools/call",
            "params": {"name": tool, "arguments": params},
        }

        last_exc: Optional[Exception] = None
        for attempt in range(_retries):
            try:
                response = self._http.post(mcp_url, json=rpc, headers=self._mcp_headers())
                # If session expired, reset and retry once.
                if response.status_code in (400, 404) and self._session_id:
                    self._session_id = None
                    self._ensure_session()
                    response = self._http.post(mcp_url, json=rpc, headers=self._mcp_headers())
                response.raise_for_status()
                break
            except httpx.TimeoutException as e:
                last_exc = e
                logger.warning("MCP call %s timed out (attempt %d/%d)", tool, attempt + 1, _retries)
                if attempt + 1 < _retries:
                    time.sleep(2)
                    continue
                raise last_exc
        data = self._parse_mcp_response(response)

        if "error" in data:
            return {"error": str(data["error"])}

        result = data.get("result", data)
        if isinstance(result, dict) and "content" in result:
            contents = result["content"]
            if isinstance(contents, list) and contents:
                first = contents[0]
                if isinstance(first, dict) and "text" in first:
                    try:
                        return json.loads(first["text"])
                    except (json.JSONDecodeError, TypeError):
                        return first["text"]
                return first
            return contents
        return result

    # -- price extraction ---------------------------------------------------

    def _extract_price(self, result: PriceResult, raw: Any, tool: str) -> None:
        """Extract price from raw MCP response based on tool type."""
        if isinstance(raw, str):
            # Markdown content — try to find price patterns
            price = self._find_price_in_text(raw)
            if price is not None:
                result.price = price
            return

        if isinstance(raw, list) and raw:
            raw = raw[0]
        if not isinstance(raw, dict):
            return

        # Try common field names
        for key in ["price", "final_price", "current_price", "sale_price", "offer_price"]:
            val = raw.get(key)
            if val is not None:
                result.price = self._parse_price(val)
                if result.price is not None:
                    break

        # Fallback: buybox_prices → inactive_buy_box → cheapest other_sellers_prices
        if result.price is None:
            bb = raw.get("buybox_prices")
            if isinstance(bb, dict):
                result.price = self._parse_price(bb.get("final_price"))
            if result.price is None:
                ibb = raw.get("inactive_buy_box")
                if isinstance(ibb, dict):
                    result.price = self._parse_price(ibb.get("price"))
            if result.price is None:
                sellers = raw.get("other_sellers_prices")
                if isinstance(sellers, list) and sellers:
                    prices = [self._parse_price(s.get("price")) for s in sellers if isinstance(s, dict)]
                    prices = [p for p in prices if p is not None]
                    if prices:
                        result.price = min(prices)

        # Original/list price
        for key in ["original_price", "list_price", "initial_price", "regular_price", "was_price"]:
            val = raw.get(key)
            if val is not None:
                result.original_price = self._parse_price(val)
                break
        if result.original_price is None:
            pb = raw.get("prices_breakdown")
            if isinstance(pb, dict):
                result.original_price = self._parse_price(pb.get("list_price"))

        # Availability
        avail = raw.get("availability", raw.get("in_stock", raw.get("is_available", raw.get("stock_status", ""))))
        if isinstance(avail, bool):
            result.in_stock = avail
        elif isinstance(avail, str):
            result.in_stock = "in stock" in avail.lower() or "available" in avail.lower()

        # Name (if not set)
        if not result.product_name:
            result.product_name = raw.get("title", raw.get("name", raw.get("product_name", "")))

        # Rating
        result.rating = self._parse_float(raw.get("rating", raw.get("stars")))
        result.review_count = self._parse_int(raw.get("reviews_count", raw.get("num_reviews", raw.get("rating_count"))))

        # Seller
        result.seller = raw.get("seller", raw.get("buybox_seller", raw.get("sold_by", raw.get("merchant", ""))))

        # Currency
        result.currency = raw.get("currency", "USD")

    def _parse_search_result(self, item: Any, store: str, tool: str, query: str) -> Optional[PriceResult]:
        """Parse a search result item into a PriceResult."""
        if not isinstance(item, dict):
            return None

        now = datetime.now(timezone.utc).isoformat() + "Z"
        name = item.get("title", item.get("name", query))
        url = item.get("url", item.get("link", ""))
        price = None

        for key in ["price", "final_price", "current_price", "extracted_price"]:
            val = item.get(key)
            if val is not None:
                price = self._parse_price(val)
                if price is not None:
                    break

        if price is None and not url:
            return None

        return PriceResult(
            product_name=name,
            store=store,
            url=url,
            price=price,
            scraped_at=now,
            tool_used=tool,
            in_stock=True,
            rating=self._parse_float(item.get("rating")),
            review_count=self._parse_int(item.get("reviews_count")),
            raw_data=item,
        )

    # -- helpers ------------------------------------------------------------

    @staticmethod
    def _detect_store(url: str) -> str:
        host = urlparse(url).hostname or ""
        host = host.replace("www.", "")
        for domain in STORE_TOOLS:
            if domain in host:
                return domain.split(".")[0].title()
        return host.split(".")[0].title() if host else "Unknown"

    @staticmethod
    def _pick_tool(url: str) -> str:
        host = urlparse(url).hostname or ""
        host = host.replace("www.", "")
        for domain, tool in STORE_TOOLS.items():
            if domain in host:
                return tool
        return "scrape_as_markdown"

    @staticmethod
    def _parse_price(val: Any) -> Optional[float]:
        if isinstance(val, (int, float)):
            return round(float(val), 2)
        if isinstance(val, str):
            cleaned = re.sub(r"[^\d.]", "", val.replace(",", ""))
            try:
                return round(float(cleaned), 2)
            except ValueError:
                return None
        return None

    @staticmethod
    def _parse_float(val: Any) -> Optional[float]:
        if val is None:
            return None
        try:
            return round(float(val), 1)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _parse_int(val: Any) -> Optional[int]:
        if val is None:
            return None
        try:
            return int(val)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _find_price_in_text(text: str) -> Optional[float]:
        patterns = [
            r"\$(\d{1,5}(?:\.\d{2})?)",
            r"(\d{1,5}(?:\.\d{2})?)\s*(?:USD|usd)",
            r"Price:\s*\$?(\d{1,5}(?:\.\d{2})?)",
        ]
        for pat in patterns:
            m = re.search(pat, text)
            if m:
                try:
                    return round(float(m.group(1)), 2)
                except ValueError:
                    continue
        return None

    def get_stats(self) -> dict:
        return {
            "total_calls": self.call_count,
            "errors": self.errors,
            "success_rate": round((self.call_count - self.errors) / max(self.call_count, 1) * 100, 1),
        }
