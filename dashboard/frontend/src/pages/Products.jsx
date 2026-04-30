import { Link } from 'react-router-dom'
import { useApi } from '../hooks/useApi'
import { PageLoading, ErrorState, EmptyState } from '../components/states'
import { money } from '../lib/format'

const TREND_ICON = { falling: '📉', rising: '📈', stable: '➡️', unknown: '❓' }

export default function Products() {
  const { data: products, loading, error, refetch } = useApi('/products')

  if (loading && !products) return <PageLoading rows={4} />
  if (error) return <ErrorState error={error} onRetry={refetch} />
  if (!products?.length) {
    return (
      <EmptyState
        icon="🛒"
        title="No products tracked yet."
        hint="Edit watchlist.yaml and run the agent."
      />
    )
  }

  return (
    <div className="space-y-5">
      <h2 className="text-2xl font-bold tracking-tight">Tracked Products</h2>
      <ul className="space-y-3">
        {products.map((p, i) => {
          const targetMet = p.best_price != null && p.target_price != null && p.best_price <= p.target_price
          return (
            <li key={i}>
              <Link
                to={`/products/${encodeURIComponent(p.name)}`}
                className="card card-hover block group focus-ring"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <h3 className="font-medium truncate text-fg" title={p.name}>{p.name}</h3>
                      <span aria-hidden className="text-sm">{TREND_ICON[p.trend] || ''}</span>
                    </div>
                    <div className="flex flex-wrap gap-3 text-xs text-subtle">
                      <span>{p.store_count} stores</span>
                      <span>{p.check_count} checks</span>
                      {p.tags?.map((t, j) => <span key={j} className="chip">{t}</span>)}
                    </div>
                  </div>

                  <div className="text-right flex-shrink-0 tabular-nums">
                    {p.best_price != null ? (
                      <>
                        <p className="text-lg font-bold text-emerald-500">{money(p.best_price)}</p>
                        <p className="text-xs text-subtle">{p.best_store}</p>
                      </>
                    ) : (
                      <p className="text-sm text-faint">No price data</p>
                    )}
                    {p.target_price != null && (
                      <p className={`text-xs mt-0.5 ${targetMet ? 'text-emerald-500' : 'text-subtle'}`}>
                        Target: {money(p.target_price)}{targetMet && ' ✓'}
                      </p>
                    )}
                    {p.all_time_low != null && (
                      <p className="text-xs text-amber-500 mt-0.5">ATL: {money(p.all_time_low)}</p>
                    )}
                  </div>
                </div>

                {p.stores && Object.keys(p.stores).length > 1 && (
                  <div className="mt-3 flex gap-2 flex-wrap">
                    {Object.entries(p.stores).map(([store, info]) => {
                      const isBest = info.price === p.best_price
                      return (
                        <div
                          key={store}
                          className="px-2 py-1 rounded text-xs border tabular-nums"
                          style={{
                            borderColor: !info.in_stock
                              ? 'rgba(220,38,38,0.45)'
                              : isBest ? 'rgba(16,185,129,0.55)' : 'var(--border)',
                            background: isBest ? 'var(--accent-soft)' : 'transparent',
                            color: !info.in_stock
                              ? '#ef4444'
                              : isBest ? 'var(--accent)' : 'var(--text-muted)',
                          }}
                        >
                          {store}: {money(info.price, 'N/A')}
                          {!info.in_stock && ' (OOS)'}
                        </div>
                      )
                    })}
                  </div>
                )}
              </Link>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
