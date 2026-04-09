# Watchlist Spec

`watchlist.yaml` is the user-editable source of truth for what to track.

## Schema

```yaml
products:
  - name: string         # required, display name
    urls: [string]       # required, 1+ product URLs
    target: float        # optional, target price (USD)
    tags: [string]       # optional, freeform labels

searches:
  - query: string        # required, natural-language search
    stores: [string]     # optional, restrict to stores
    target: float        # optional
```

## Rules

- `name` must be unique across `products`.
- `urls` must be HTTP(S). Store is auto-detected from hostname.
- `target` is optional; without it only price-drop and ATL deals trigger.
- Unknown keys are ignored (forward-compatible).
- File reloads on every check cycle — no restart needed.
