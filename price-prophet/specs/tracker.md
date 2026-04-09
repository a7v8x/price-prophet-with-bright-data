# Tracker Spec

`lib/tracker.py` persists price history and classifies deals.

## Storage

- `data/history/<product-slug>.json` — append-only list of `PriceSnapshot` records.
- `data/deals/deals.json` — append-only deal log.

History records are never mutated. Slug is derived from `product.name`.

## Deal types

A snapshot triggers a deal if any of:

| Type           | Condition                                              |
|----------------|--------------------------------------------------------|
| `price_drop`   | `(prev - curr) / prev * 100 >= DROP_THRESHOLD_PCT`     |
| `target_hit`   | `curr <= product.target`                               |
| `all_time_low` | `curr < min(history)` (excluding current snapshot)     |
| `back_in_stock`| previous snapshot `in_stock=False`, current `True`     |

A single snapshot can produce multiple deal records (e.g. ATL + target_hit).

## Dashboard queries

The tracker exposes read helpers used by `dashboard/backend/server.py`:

- `list_products()` — current price per product across stores
- `history(product, store=None)` — time series for charts
- `recent_deals(limit=50)`
- `stats()` — totals: products tracked, checks run, total savings vs first-seen price
