# Dashboard Spec

The dashboard is the **only** user-facing surface for viewing data. No notifications, no email — just the dashboard.

## Backend

`dashboard/backend/server.py` — FastAPI on port `3001`.

### Endpoints

| Method | Path                          | Returns                              |
|--------|-------------------------------|--------------------------------------|
| GET    | `/api/stats`                  | totals, savings, deal-type counts    |
| GET    | `/api/products`               | list of products + latest price      |
| GET    | `/api/products/{slug}`        | product detail + per-store latest    |
| GET    | `/api/products/{slug}/history`| time series across stores            |
| GET    | `/api/deals?limit=50`         | recent deals                         |

All reads go through `lib/tracker.py`. The backend never scrapes.

## Frontend

React SPA served by the backend.

### Pages

1. **Overview** — stat cards (products tracked, total savings, deals this week), deal-type pie, recent deals table.
2. **Products** — table of all tracked products with current min price, store with best price, trend arrow.
3. **Product Detail** — multi-line chart (one line per store) with horizontal target line, all-time-low marker, store-by-store table with buy links.
4. **Deals** — full deal history, filterable by type, with savings column and buy links.

### Non-goals

- No notification settings UI.
- No login / multi-user.
- No write endpoints — `watchlist.yaml` is edited by hand.
