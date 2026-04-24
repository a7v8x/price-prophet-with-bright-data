#!/usr/bin/env python3
"""Price Prophet Agent — tracks prices across stores via Bright Data MCP.

Reads watchlist.yaml, checks prices on schedule, detects deals,
and sends macOS desktop notifications.

Usage:
  python3 agent.py                     # Run continuous monitoring
  python3 agent.py --once              # Check all prices once and exit
  python3 agent.py --search "laptop"   # Search for deals on a product
  python3 agent.py --stats             # Show tracking stats
  python3 agent.py --deals             # Show recent deals
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from lib.scraper import PriceScraper
from lib.tracker import PriceTracker
from lib.notifications import NotificationManager

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

load_dotenv()

PROJECT_DIR = Path(__file__).parent
DATA_DIR = PROJECT_DIR / "data"
WATCHLIST_PATH = PROJECT_DIR / "watchlist.yaml"

CHECK_INTERVAL = int(os.environ.get("CHECK_INTERVAL_MINUTES", "60")) * 60
DROP_THRESHOLD = float(os.environ.get("DROP_THRESHOLD_PCT", "5"))

console = Console()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("dealhunter")


# ---------------------------------------------------------------------------
# Watchlist parser
# ---------------------------------------------------------------------------

def load_watchlist(path: Path) -> dict:
    """Load watchlist.yaml."""
    if not path.exists():
        console.print(f"[red]Watchlist not found: {path}[/red]")
        return {"products": [], "searches": []}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {"products": [], "searches": []}


# ---------------------------------------------------------------------------
# Main check cycle
# ---------------------------------------------------------------------------

def run_check_cycle(
    scraper: PriceScraper,
    tracker: PriceTracker,
    notifier: NotificationManager,
    watchlist: dict,
    cycle_num: int,
) -> dict:
    """Run one complete price check cycle.

    Returns a summary dict.
    """
    summary = {
        "cycle": cycle_num,
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
        "products_checked": 0,
        "prices_fetched": 0,
        "deals_found": 0,
        "notifications_sent": 0,
        "errors": 0,
    }

    products = watchlist.get("products", [])
    searches = watchlist.get("searches", [])

    # Check tracked products
    for product in products:
        name = product["name"]
        urls = product.get("urls", [])
        target = product.get("target")
        tags = product.get("tags", [])

        console.print(f"\n[cyan]Checking:[/cyan] {name}")

        results = scraper.check_prices_batch(urls, name)
        summary["products_checked"] += 1

        # Show prices
        for r in results:
            if r.price is not None:
                summary["prices_fetched"] += 1
                price_str = f"${r.price:.2f}"
                stock_str = "[green]In Stock[/green]" if r.in_stock else "[red]Out of Stock[/red]"
                console.print(f"  {r.store}: {price_str} {stock_str}")
            elif r.error:
                summary["errors"] += 1
                console.print(f"  [red]{r.store}: Error — {r.error[:60]}[/red]")

        # Record and detect deals
        deals = tracker.record_prices(name, results, target, tags)

        if deals:
            summary["deals_found"] += len(deals)
            for deal in deals:
                console.print(f"  [bold green]{deal.message}[/bold green]")

            # Send notifications
            sent = notifier.notify_batch(deals)
            summary["notifications_sent"] += sent

    # Run keyword searches
    for search in searches:
        query = search["query"]
        stores = search.get("stores", ["amazon"])
        target = search.get("target")
        tags = search.get("tags", [])

        console.print(f"\n[cyan]Searching:[/cyan] {query}")

        results = scraper.search_deals(query, stores)
        summary["products_checked"] += 1

        if results:
            # Show top results
            for r in results[:5]:
                if r.price is not None:
                    summary["prices_fetched"] += 1
                    hit = " [bold green]<< TARGET HIT[/bold green]" if target and r.price <= target else ""
                    console.print(f"  {r.store}: ${r.price:.2f} — {r.product_name[:50]}{hit}")

            # Record best result
            deals = tracker.record_prices(query, results[:5], target, tags)
            if deals:
                summary["deals_found"] += len(deals)
                sent = notifier.notify_batch(deals)
                summary["notifications_sent"] += sent

    return summary


# ---------------------------------------------------------------------------
# Ingest mode (Claude Code Bright Data plugin)
# ---------------------------------------------------------------------------

def run_ingest(
    source: str,
    scraper: PriceScraper,
    tracker: PriceTracker,
    notifier: NotificationManager,
) -> dict:
    """Ingest pre-fetched Bright Data MCP responses.

    Expected JSON shape (any product without `results` is skipped):
        {
          "products": [
            {
              "name": "Sony WH-1000XM5",
              "target": 280.0,
              "tags": ["headphones"],
              "results": [
                {"url": "https://...", "tool": "web_data_amazon_product",
                 "store": "Amazon", "raw": { ...MCP payload... }}
              ]
            }
          ]
        }

    The Claude Code Bright Data plugin (or any other caller) is responsible
    for invoking the actual `mcp__brightdata__*` tools and dropping the raw
    payloads into this structure. Price Prophet handles parsing, history,
    deal detection, and notifications.
    """
    if source == "-":
        payload = json.load(sys.stdin)
    else:
        payload = json.loads(Path(source).read_text(encoding="utf-8"))

    summary = {
        "cycle": 0,
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
        "products_checked": 0,
        "prices_fetched": 0,
        "deals_found": 0,
        "notifications_sent": 0,
        "errors": 0,
    }

    for product in payload.get("products", []):
        name = product["name"]
        target = product.get("target")
        tags = product.get("tags", [])
        raw_results = product.get("results", [])
        if not raw_results:
            continue

        console.print(f"\n[cyan]Ingesting:[/cyan] {name}")
        results = []
        for entry in raw_results:
            r = scraper.parse_raw(
                url=entry.get("url", ""),
                raw=entry.get("raw"),
                tool=entry.get("tool"),
                product_name=name,
            )
            if entry.get("store"):
                r.store = entry["store"]
            results.append(r)
            if r.price is not None:
                summary["prices_fetched"] += 1
                console.print(f"  {r.store}: ${r.price:.2f}")
            elif r.error:
                summary["errors"] += 1
                console.print(f"  [red]{r.store}: {r.error[:60]}[/red]")
            else:
                console.print(f"  [yellow]{r.store}: no price extracted[/yellow]")

        summary["products_checked"] += 1
        deals = tracker.record_prices(name, results, target, tags)
        if deals:
            summary["deals_found"] += len(deals)
            for deal in deals:
                console.print(f"  [bold green]{deal.message}[/bold green]")
            summary["notifications_sent"] += notifier.notify_batch(deals)

    print_cycle_summary(summary)
    return summary


# ---------------------------------------------------------------------------
# Display
# ---------------------------------------------------------------------------

def print_cycle_summary(summary: dict) -> None:
    table = Table(title=f"Check Cycle {summary['cycle']}", show_header=False)
    table.add_column("Metric", style="bold")
    table.add_column("Value")

    table.add_row("Products checked", str(summary["products_checked"]))
    table.add_row("Prices fetched", str(summary["prices_fetched"]))
    table.add_row("Deals found", f"[green]{summary['deals_found']}[/green]" if summary["deals_found"] > 0 else "0")
    table.add_row("Notifications sent", str(summary["notifications_sent"]))
    table.add_row("Errors", f"[red]{summary['errors']}[/red]" if summary["errors"] > 0 else "0")
    console.print(table)


def print_deals_table(tracker: PriceTracker) -> None:
    deals = tracker.get_recent_deals(limit=20)
    if not deals:
        console.print("[yellow]No deals found yet.[/yellow]")
        return

    table = Table(title="Recent Deals")
    table.add_column("Time", style="dim", width=16)
    table.add_column("Type", width=14)
    table.add_column("Product", max_width=30)
    table.add_column("Store", width=10)
    table.add_column("Price", justify="right")
    table.add_column("Savings", justify="right")

    for d in deals[:20]:
        type_style = {
            "price_drop": "green",
            "target_hit": "blue",
            "all_time_low": "yellow",
            "back_in_stock": "magenta",
        }.get(d["deal_type"], "white")

        savings = f"${d['savings']:.2f}" if d.get("savings", 0) > 0 else ""
        table.add_row(
            d.get("timestamp", "")[:16],
            f"[{type_style}]{d['deal_type']}[/{type_style}]",
            d.get("product_name", "")[:30],
            d.get("store", ""),
            f"${d['current_price']:.2f}",
            f"[green]{savings}[/green]" if savings else "",
        )

    console.print(table)
    console.print(f"\n[bold]Total savings: ${tracker.get_total_savings():.2f}[/bold]")


def print_banner():
    banner = """
[bold green] ██████╗ ██████╗ ██╗ ██████╗███████╗[/]
[bold green] ██╔══██╗██╔══██╗██║██╔════╝██╔════╝[/]
[bold green] ██████╔╝██████╔╝██║██║     █████╗  [/]
[bold green] ██╔═══╝ ██╔══██╗██║██║     ██╔══╝  [/]
[bold green] ██║     ██║  ██║██║╚██████╗███████╗[/]
[bold green] ╚═╝     ╚═╝  ╚═╝╚═╝ ╚═════╝╚══════╝[/]

[bold bright_white] ██████╗ ██████╗  ██████╗ ██████╗ ██╗  ██╗███████╗████████╗[/]
[bold bright_white] ██╔══██╗██╔══██╗██╔═══██╗██╔══██╗██║  ██║██╔════╝╚══██╔══╝[/]
[bold bright_white] ██████╔╝██████╔╝██║   ██║██████╔╝███████║█████╗     ██║   [/]
[bold bright_white] ██╔═══╝ ██╔══██╗██║   ██║██╔═══╝ ██╔══██║██╔══╝     ██║   [/]
[bold bright_white] ██║     ██║  ██║╚██████╔╝██║     ██║  ██║███████╗   ██║   [/]
[bold bright_white] ╚═╝     ╚═╝  ╚═╝ ╚═════╝ ╚═╝     ╚═╝  ╚═╝╚══════╝   ╚═╝   [/]

  [dim]AI Price Tracker × Bright Data MCP[/]
  [dim italic]Never miss a deal again.[/]
"""
    console.print(Panel(banner, border_style="green"))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Price Prophet — AI price tracker with Bright Data MCP")
    parser.add_argument("--once", action="store_true", help="Check prices once and exit")
    parser.add_argument("--search", type=str, help="Search for a product across stores")
    parser.add_argument("--stats", action="store_true", help="Show tracking statistics")
    parser.add_argument("--deals", action="store_true", help="Show recent deals")
    parser.add_argument("--interval", type=int, help="Check interval in minutes (overrides env)")
    parser.add_argument("--watchlist", type=str, help="Path to watchlist.yaml")
    parser.add_argument(
        "--ingest",
        type=str,
        help="Ingest pre-fetched Bright Data MCP results from a JSON file (use '-' for stdin). "
             "Lets the Claude Code Bright Data plugin drive Price Prophet without a token.",
    )
    parser.add_argument(
        "--export-watchlist",
        action="store_true",
        help="Print watchlist as JSON (URLs + suggested MCP tool per URL) and exit. "
             "Useful for the Claude Code Bright Data plugin to know what to fetch.",
    )
    args = parser.parse_args()

    print_banner()

    # Init components
    mode = os.environ.get("BRIGHTDATA_MCP_MODE", "pro")
    groups = os.environ.get("BRIGHTDATA_MCP_GROUPS", "ecommerce").split(",")
    groups = [g.strip() for g in groups if g.strip()]

    scraper = PriceScraper(mode=mode, groups=groups)
    tracker = PriceTracker(DATA_DIR)
    notifier = NotificationManager()

    # Export watchlist (for the Claude Code Bright Data plugin to consume)
    if args.export_watchlist:
        watchlist_path = Path(args.watchlist) if args.watchlist else WATCHLIST_PATH
        wl = load_watchlist(watchlist_path)
        out = {"products": [], "searches": wl.get("searches", [])}
        for p in wl.get("products", []):
            out["products"].append({
                "name": p["name"],
                "target": p.get("target"),
                "tags": p.get("tags", []),
                "urls": [
                    {"url": u, "tool": PriceScraper._pick_tool(u), "store": PriceScraper._detect_store(u)}
                    for u in p.get("urls", [])
                ],
            })
        print(json.dumps(out, indent=2))
        scraper.close()
        notifier.close()
        return

    # Ingest mode: take pre-fetched MCP payloads, parse, record, notify.
    if args.ingest:
        run_ingest(args.ingest, scraper, tracker, notifier)
        scraper.close()
        notifier.close()
        return

    # Stats mode
    if args.stats:
        stats = tracker.get_stats()
        console.print(json.dumps(stats, indent=2))
        scraper.close()
        notifier.close()
        return

    # Deals mode
    if args.deals:
        print_deals_table(tracker)
        scraper.close()
        notifier.close()
        return

    # Search mode
    if args.search:
        console.print(f"[bold]Searching:[/bold] {args.search}\n")
        results = scraper.search_deals(args.search, ["amazon", "google"])
        if results:
            table = Table(title=f"Results for '{args.search}'")
            table.add_column("Store")
            table.add_column("Product", max_width=40)
            table.add_column("Price", justify="right")
            table.add_column("Rating")
            for r in results[:10]:
                price_str = f"${r.price:.2f}" if r.price else "N/A"
                rating_str = f"{r.rating}/5" if r.rating else ""
                table.add_row(r.store, r.product_name[:40], price_str, rating_str)
            console.print(table)
        else:
            console.print("[yellow]No results found.[/yellow]")
        scraper.close()
        notifier.close()
        return

    # Load watchlist
    watchlist_path = Path(args.watchlist) if args.watchlist else WATCHLIST_PATH
    watchlist = load_watchlist(watchlist_path)

    product_count = len(watchlist.get("products", []))
    search_count = len(watchlist.get("searches", []))
    console.print(f"[bold]Watchlist:[/bold] {product_count} products, {search_count} searches")
    console.print(f"[bold]Notifications:[/bold] {', '.join(notifier.get_stats()['channels']) or 'console only'}")
    console.print(f"[bold]Check interval:[/bold] {CHECK_INTERVAL // 60} minutes")
    console.print(f"[bold]Drop threshold:[/bold] {DROP_THRESHOLD}%")
    console.print()

    # Main loop
    interval = (args.interval * 60) if args.interval else CHECK_INTERVAL
    cycle = 0

    try:
        while True:
            cycle += 1
            console.print(Panel(
                f"[bold]Cycle {cycle}[/bold] — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
                style="green",
            ))

            summary = run_check_cycle(scraper, tracker, notifier, watchlist, cycle)
            print_cycle_summary(summary)

            if args.once:
                break

            console.print(f"\n[dim]Next check in {interval // 60} minutes... (Ctrl+C to stop)[/dim]")
            time.sleep(interval)

    except KeyboardInterrupt:
        console.print("\n[yellow]Stopped by user.[/yellow]")
    finally:
        scraper.close()
        notifier.close()

        # Final stats
        stats = tracker.get_stats()
        console.print(Panel(
            f"[bold]Session Summary[/bold]\n\n"
            f"Products tracked: {stats['tracked_products']}\n"
            f"Total price checks: {stats['total_price_checks']}\n"
            f"Deals found: {stats['total_deals_found']}\n"
            f"Total savings: ${stats['total_savings']:.2f}\n"
            f"Stores: {', '.join(stats['store_names'])}",
            title="Price Prophet",
            style="green",
        ))


if __name__ == "__main__":
    main()
