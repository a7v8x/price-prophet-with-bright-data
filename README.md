# Price Prophet

**AI price tracking agent that monitors deals across Amazon, Walmart, eBay, Best Buy via [Bright Data MCP](https://github.com/brightdata/brightdata-mcp) and alerts you when prices drop.**

Add products to `watchlist.yaml`. The agent checks prices on schedule using Bright Data's ecommerce MCP tools, detects drops, tracks history, identifies all-time lows, and sends notifications to Slack, Discord, email, or your desktop.

## Quick Start

```bash
# Setup
./scripts/setup.sh

# Add your Bright Data API token (free tier: 5K req/month)
echo "BRIGHTDATA_API_TOKEN=your_token" >> .env

# Add a Slack webhook for notifications
echo "SLACK_WEBHOOK_URL=https://hooks.slack.com/..." >> .env

# Edit your watchlist
vim watchlist.yaml

# Run!
python3 agent.py
```

### One-liner: search for deals

```bash
python3 agent.py --search "noise cancelling headphones under 200"
```

### Check once and exit

```bash
python3 agent.py --once
```

### View recent deals and savings

```bash
python3 agent.py --deals
```

## Use via the Claude Code Bright Data plugin

Price Prophet has two ways to talk to Bright Data MCP:

1. **Direct mode (default).** Set `BRIGHTDATA_API_TOKEN` in `.env`; the agent
   hits `mcp.brightdata.com` itself.
2. **Plugin mode.** No token required — the [Bright Data Claude Code plugin](https://github.com/brightdata/brightdata-mcp)
   makes the MCP calls and Price Prophet just parses + tracks.

In plugin mode the flow is:

```bash
# 1. Ask Price Prophet what needs fetching (URLs + suggested MCP tool per URL)
uv run agent.py --export-watchlist > /tmp/pp-watchlist.json

# 2. Inside Claude Code (with the Bright Data plugin installed),
#    call mcp__brightdata__<tool> for each URL and assemble:
#    {"products":[{"name":"...","target":...,"tags":[...],
#                  "results":[{"url":"...","store":"Amazon",
#                              "tool":"web_data_amazon_product",
#                              "raw": <full MCP response>}]}]}

# 3. Pipe the assembled payload back into Price Prophet
uv run agent.py --ingest /tmp/pp-ingest.json   # or '-' for stdin
```

`--ingest` runs the same parser, history writer, deal detector and
notification stack as a normal cycle — only the network step is delegated
to the plugin. The dashboard reads the same `data/` files, so nothing else
changes.

The `/price-prophet` slash command auto-detects which mode to use: if
`BRIGHTDATA_API_TOKEN` is missing but `mcp__brightdata__*` tools are
available in the session, it switches to plugin mode automatically.

## Watchlist

Edit `watchlist.yaml` to track products:

```yaml
products:
  - name: "Sony WH-1000XM5"
    urls:
      - https://www.amazon.com/dp/B0BX2L8PBT
      - https://www.walmart.com/ip/1234567890
      - https://www.bestbuy.com/site/6505727.p
    target: 280.00
    tags: [electronics, headphones]

searches:
  - query: "mechanical keyboard under 100"
    stores: [amazon, walmart]
    target: 80.00
```

The agent auto-detects which Bright Data MCP tool to use per URL.

## Notifications

Configure in `.env`:

| Channel | Config | Example |
|---------|--------|---------|
| **Slack** | `SLACK_WEBHOOK_URL` | Rich blocks with buy button |
| **Discord** | `DISCORD_WEBHOOK_URL` | Color-coded embeds |
| **Email** | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_TO` | Full deal details |
| **Desktop** | `DESKTOP_NOTIFICATIONS=true` | macOS native notifications |
| **Console** | Always on | Rich table output |

## Dashboard

```bash
./scripts/dashboard.sh
# Dashboard: http://localhost:3001
```

**Pages:**
- **Overview** — Stats, savings tracker, deal type breakdown, recent deals
- **Products** — All tracked products with current prices, trends, store comparison
- **Product Detail** — Price history chart (multi-store line chart with target line), all-time low, store-by-store breakdown
- **Deals** — Full deal history with type, savings, buy links

## Bright Data MCP Tools Used

| URL Pattern | MCP Tool | Data Returned |
|-------------|----------|---------------|
| amazon.com/dp/* | `web_data_amazon_product` | Price, rating, reviews, stock, seller |
| walmart.com/ip/* | `web_data_walmart_product` | Price, stock, seller |
| ebay.com | `web_data_ebay_product` | Price, bids, condition |
| bestbuy.com | `web_data_bestbuy_products` | Price, stock, ratings |
| etsy.com | `web_data_etsy_products` | Price, seller, reviews |
| Any other URL | `scrape_as_markdown` | AI-extracted price |
| Keyword search | `web_data_amazon_product_search` | Product listings + prices |
| Price comparison | `web_data_google_shopping` | Cross-store prices |

## Architecture

```
agent.py               # Main monitoring loop
watchlist.yaml         # Products to track (human-editable)
lib/
├── scraper.py         # Bright Data MCP price fetcher (auto-detects store tools)
├── tracker.py         # Price history, trend detection, deal identification
└── notifications.py   # Slack, Discord, email, desktop alerts
dashboard/
├── backend/server.py  # FastAPI REST API
└── frontend/          # React dashboard with price charts
data/
├── history/           # JSON price history per product
└── deals/             # Deal log
```

## Deal Detection

The agent detects:
- **Price drops** — Price fell by configured threshold (default 5%)
- **Target hits** — Price dropped below your target price
- **All-time lows** — Lowest price ever recorded for this product
- **Back in stock** — Product was out of stock, now available

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `BRIGHTDATA_API_TOKEN` | required | Bright Data API token |
| `CHECK_INTERVAL_MINUTES` | `60` | Minutes between price checks |
| `DROP_THRESHOLD_PCT` | `5` | Min % drop to trigger notification |
| `SLACK_WEBHOOK_URL` | - | Slack notifications |
| `DISCORD_WEBHOOK_URL` | - | Discord notifications |
| `DESKTOP_NOTIFICATIONS` | `true` | macOS desktop alerts |

## License

MIT
