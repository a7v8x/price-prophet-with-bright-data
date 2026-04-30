import { useApi } from '../hooks/useApi'
import { PageLoading, ErrorState, EmptyState } from '../components/states'
import { money, pct, shortTime } from '../lib/format'

const TYPE_EMOJI = { price_drop: '📉', target_hit: '🎯', all_time_low: '🏆', back_in_stock: '📦' }
const TYPE_TINT = {
  price_drop:    'rgba(16,185,129,0.45)',
  target_hit:    'rgba(59,130,246,0.45)',
  all_time_low:  'rgba(245,158,11,0.45)',
  back_in_stock: 'rgba(139,92,246,0.45)',
}

export default function Deals() {
  const { data, loading, error, refetch } = useApi('/deals?limit=100', { pollMs: 60000 })

  if (loading && !data) return <PageLoading rows={5} />
  if (error) return <ErrorState error={error} onRetry={refetch} />

  const deals = data?.deals || []
  const totalSavings = data?.total_savings || 0

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Deal History</h2>
          <p className="text-sm text-subtle mt-0.5">{deals.length} deal{deals.length === 1 ? '' : 's'} recorded.</p>
        </div>
        {totalSavings > 0 && (
          <div className="card py-2 px-4">
            <span className="text-sm text-muted">Total savings: </span>
            <span className="text-lg font-bold text-emerald-500 tabular-nums">{money(totalSavings)}</span>
          </div>
        )}
      </div>

      {deals.length === 0 ? (
        <EmptyState
          icon="🔍"
          title="No deals found yet."
          hint="The agent will notify you when prices drop!"
        />
      ) : (
        <ul className="space-y-2">
          {deals.map((d, i) => (
            <li
              key={i}
              className="card"
              style={{ borderColor: TYPE_TINT[d.deal_type] || 'var(--border)' }}
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1 flex-wrap">
                    <span aria-hidden className="text-lg">{TYPE_EMOJI[d.deal_type] || '💰'}</span>
                    <span className="font-medium text-sm capitalize text-fg">
                      {d.deal_type?.replace(/_/g, ' ')}
                    </span>
                    <span className="text-xs text-subtle">{shortTime(d.timestamp)}</span>
                  </div>
                  <p className="text-sm text-muted">{d.message}</p>
                  <div className="flex flex-wrap gap-3 mt-2 text-xs text-subtle tabular-nums">
                    <span>Store: {d.store}</span>
                    {d.previous_price != null && <span>Was: {money(d.previous_price)}</span>}
                    {d.drop_pct > 0 && <span className="text-emerald-500">−{pct(d.drop_pct)}</span>}
                  </div>
                </div>
                <div className="text-right flex-shrink-0 tabular-nums">
                  <p className="text-xl font-bold text-fg">{money(d.current_price)}</p>
                  {d.savings > 0 && (
                    <p className="text-sm text-emerald-500">Save {money(d.savings)}</p>
                  )}
                  {d.url && (
                    <a
                      href={d.url} target="_blank" rel="noopener noreferrer"
                      className="text-xs text-blue-500 hover:underline mt-1 inline-block focus-ring"
                    >
                      Buy now →
                    </a>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
