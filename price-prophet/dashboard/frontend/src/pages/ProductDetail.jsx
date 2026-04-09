import { useParams, Link } from 'react-router-dom'
import { useApi } from '../hooks/useApi'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend, ReferenceLine, CartesianGrid } from 'recharts'
import { PageLoading, ErrorState } from '../components/states'
import { money, shortTime } from '../lib/format'

const STORE_COLORS = ['#10b981', '#3b82f6', '#f59e0b', '#8b5cf6', '#ef4444', '#ec4899']

export default function ProductDetail() {
  const { name } = useParams()
  const { data: product, loading, error, refetch } = useApi(`/products/${encodeURIComponent(name)}`)

  if (loading && !product) return <PageLoading rows={2} />
  if (error) return <ErrorState error={error} onRetry={refetch} />
  if (!product || product.error) {
    return (
      <div className="py-20 text-center">
        <p className="text-muted">Product not found.</p>
        <Link to="/products" className="text-emerald-500 text-sm hover:underline mt-2 inline-block focus-ring">← Back</Link>
      </div>
    )
  }

  const stores = [...new Set((product.price_history || []).map(p => p.store))]
  const storeColorMap = Object.fromEntries(stores.map((s, i) => [s, STORE_COLORS[i % STORE_COLORS.length]]))

  const byTime = {}
  for (const pt of (product.price_history || [])) {
    const key = pt.timestamp?.slice(0, 16) || ''
    if (!byTime[key]) byTime[key] = { time: shortTime(pt.timestamp) }
    byTime[key][pt.store] = pt.price
  }
  const chartData = Object.values(byTime)

  const targetMet = product.best_price != null && product.target_price != null && product.best_price <= product.target_price

  return (
    <div className="space-y-6">
      <Link to="/products" className="text-sm text-subtle hover:text-fg focus-ring">← Back to products</Link>

      <header className="flex items-start justify-between gap-4 flex-wrap">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold tracking-tight text-fg">{product.name}</h1>
          <div className="flex flex-wrap gap-3 mt-1 text-sm text-subtle">
            <span>{product.check_count} price checks</span>
            <span>Trend: {product.trend}</span>
            {product.tags?.map((t, i) => <span key={i} className="chip">{t}</span>)}
          </div>
        </div>
        {product.best_price != null && (
          <div className="text-right tabular-nums">
            <p className="text-3xl font-bold text-emerald-500">{money(product.best_price)}</p>
            <p className="text-sm text-subtle">Best price on {product.best_store}</p>
          </div>
        )}
      </header>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {product.target_price != null && (
          <div className="card">
            <p className="text-xs text-muted uppercase tracking-wider">Target Price</p>
            <p className="text-xl font-bold mt-1 text-fg tabular-nums">{money(product.target_price)}</p>
            {product.best_price != null && (
              <p className={`text-xs mt-1 ${targetMet ? 'text-emerald-500' : 'text-subtle'}`}>
                {targetMet
                  ? 'Target hit!'
                  : `${money(product.best_price - product.target_price)} above target`}
              </p>
            )}
          </div>
        )}
        {product.all_time_low != null && (
          <div className="card">
            <p className="text-xs text-muted uppercase tracking-wider">All-Time Low</p>
            <p className="text-xl font-bold text-amber-500 mt-1 tabular-nums">{money(product.all_time_low)}</p>
            <p className="text-xs text-subtle mt-1">
              {product.all_time_low_store} — {product.all_time_low_date?.slice(0, 10)}
            </p>
          </div>
        )}
        {Object.keys(product.current_prices || {}).map(store => {
          const cp = product.current_prices[store]
          return (
            <div key={store} className="card">
              <p className="text-xs text-muted uppercase tracking-wider">{store}</p>
              <p className="text-xl font-bold mt-1 tabular-nums" style={{ color: storeColorMap[store] }}>
                {money(cp.price)}
              </p>
              <p className={`text-xs mt-1 ${cp.in_stock ? 'text-emerald-500' : 'text-red-500'}`}>
                {cp.in_stock ? 'In Stock' : 'Out of Stock'}
              </p>
            </div>
          )
        })}
      </div>

      <div className="card">
        <h3 className="text-sm font-semibold text-muted mb-4">Price History</h3>
        <div className="h-72">
          {chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData} margin={{ top: 5, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="time" tick={{ fontSize: 11, fill: 'var(--text-subtle)' }} stroke="var(--border)" />
                <YAxis
                  tick={{ fontSize: 11, fill: 'var(--text-subtle)' }}
                  stroke="var(--border)"
                  domain={['auto', 'auto']}
                  tickFormatter={v => `$${v}`}
                />
                <Tooltip
                  contentStyle={{
                    background: 'var(--tooltip-bg)',
                    border: '1px solid var(--tooltip-bd)',
                    borderRadius: '8px',
                    fontSize: 12,
                  }}
                  labelStyle={{ color: 'var(--text-muted)' }}
                  formatter={(val) => [val != null ? `$${val.toFixed(2)}` : '—', '']}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                {product.target_price != null && (
                  <ReferenceLine
                    y={product.target_price}
                    stroke="var(--text-subtle)"
                    strokeDasharray="5 5"
                    label={{ value: 'Target', fill: 'var(--text-subtle)', fontSize: 11 }}
                  />
                )}
                {stores.map(store => (
                  <Line
                    key={store}
                    type="monotone"
                    dataKey={store}
                    stroke={storeColorMap[store]}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                    activeDot={{ r: 5 }}
                    connectNulls
                    isAnimationActive={false}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-full text-faint">
              Not enough data for chart. Run more price checks.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
