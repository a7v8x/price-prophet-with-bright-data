// Synthetic dataset shaped exactly like the real /api responses.
// Used by the /mocked route so the dashboard can be demoed without a backend.

const STORES = ['DemoMart', 'SampleShop', 'FauxBuy', 'TestBazaar', 'MockKart']
const PRODUCT_NAMES = [
  'Acme Noise-Cancelling Headphones',
  'Globex 65" OLED Display',
  'Initech Wireless Earbuds',
  'Wayne Handheld Console',
  'Stark Cordless Vacuum',
  'Umbrella E-Reader Pro',
  'Wonka Smartwatch X',
  'Cyberdyne Tablet 11"',
]

// Deterministic pseudo-random so the demo is stable across reloads.
function rng(seed) {
  let s = seed
  return () => {
    s = (s * 9301 + 49297) % 233280
    return s / 233280
  }
}
const rand = rng(42)
const pick = (arr) => arr[Math.floor(rand() * arr.length)]
const round2 = (n) => Math.round(n * 100) / 100

// ----- deals -----
function buildDeals(count = 60) {
  const types = ['price_drop', 'target_hit', 'all_time_low', 'back_in_stock']
  const now = Date.now()
  const out = []
  for (let i = 0; i < count; i++) {
    const product = pick(PRODUCT_NAMES)
    const store = pick(STORES)
    const type = pick(types)
    const previous = round2(80 + rand() * 600)
    const drop = round2(previous * (0.05 + rand() * 0.30))
    const current = round2(previous - drop)
    const dropPct = round2((drop / previous) * 100)
    const tsMs = now - Math.floor(rand() * 30 * 24 * 3600 * 1000)
    out.push({
      product_name: product,
      store,
      deal_type: type,
      previous_price: previous,
      current_price: current,
      savings: drop,
      drop_pct: dropPct,
      timestamp: new Date(tsMs).toISOString(),
      message: `${product} dropped to $${current.toFixed(2)} on ${store}`,
      url: 'https://example.com/product',
    })
  }
  // newest first, like the real API
  return out.sort((a, b) => b.timestamp.localeCompare(a.timestamp))
}

const DEALS = buildDeals()
const TOTAL_SAVINGS = round2(DEALS.reduce((acc, d) => acc + d.savings, 0))

// ----- products -----
function buildProducts() {
  return PRODUCT_NAMES.map((name, idx) => {
    const stores = {}
    const storeCount = 2 + Math.floor(rand() * 3)
    let best = Infinity
    let bestStore = null
    for (let i = 0; i < storeCount; i++) {
      const store = STORES[(idx + i) % STORES.length]
      const price = round2(80 + rand() * 600)
      const inStock = rand() > 0.15
      stores[store] = { price, in_stock: inStock }
      if (inStock && price < best) { best = price; bestStore = store }
    }
    const target = round2(best * (0.85 + rand() * 0.2))
    const atl = round2(best * (0.8 + rand() * 0.1))
    return {
      name,
      store_count: storeCount,
      check_count: 20 + Math.floor(rand() * 180),
      stores,
      best_price: best === Infinity ? null : best,
      best_store: bestStore,
      target_price: target,
      all_time_low: atl,
      trend: pick(['falling', 'rising', 'stable', 'unknown']),
      tags: rand() > 0.5 ? ['electronics'] : [],
    }
  })
}

const PRODUCTS = buildProducts()

// ----- stats -----
const dealsByType = DEALS.reduce((acc, d) => {
  acc[d.deal_type] = (acc[d.deal_type] || 0) + 1
  return acc
}, {})

const STATS = {
  tracked_products: PRODUCTS.length,
  total_price_checks: PRODUCTS.reduce((acc, p) => acc + p.check_count, 0),
  total_deals_found: DEALS.length,
  total_savings: TOTAL_SAVINGS,
  stores_monitored: STORES.length,
  store_names: STORES,
  deals_by_type: dealsByType,
}

export const MOCK_STATS = STATS
export const MOCK_DEALS = { deals: DEALS, total_savings: TOTAL_SAVINGS }
export const MOCK_PRODUCTS = PRODUCTS
