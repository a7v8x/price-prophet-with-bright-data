# Scraper Spec

`lib/scraper.py` fetches current price + stock for a given product URL via Bright Data MCP.

## Tool routing

| URL pattern              | MCP tool                       |
|--------------------------|--------------------------------|
| `amazon.com/dp/*`        | `web_data_amazon_product`      |
| `walmart.com/ip/*`       | `web_data_walmart_product`     |
| `ebay.com/*`             | `web_data_ebay_product`        |
| `bestbuy.com/*`          | `web_data_bestbuy_products`    |
| `etsy.com/*`             | `web_data_etsy_products`       |
| any other                | `scrape_as_markdown` + LLM extract |

Keyword searches use `web_data_amazon_product_search` or `web_data_google_shopping`.

## Output

```python
PriceSnapshot(
    url: str,
    store: str,
    price: float | None,    # None if out of stock / parse failed
    currency: str,          # default "USD"
    in_stock: bool,
    title: str,
    fetched_at: datetime,
)
```

## Errors

- Network/MCP failures: log + return `None`, do not crash the loop.
- Parse failures on `scrape_as_markdown`: retry once, then skip.
- Rate limit hit: exponential backoff, max 3 retries.
