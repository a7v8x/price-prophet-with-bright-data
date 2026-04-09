import { useDataSource } from '../hooks/useDataSource'
import { Link } from 'react-router-dom'
import {
  PieChart, Pie, Cell, ResponsiveContainer, Tooltip,
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  BarChart, Bar,
} from 'recharts'
import { PageLoading, ErrorState, EmptyState, StatCard } from '../components/states'
import { money, num, relativeTime, shortTime } from '../lib/format'
import { motion } from 'motion/react'

// Shared motion variants — only transform/opacity (compositor-only).
// Compositor-only, no positional shift: opacity + scale only.
const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.05, delayChildren: 0.02 },
  },
}
const item = {
  hidden: { opacity: 0, scale: 0.985 },
  show: { opacity: 1, scale: 1, transition: { duration: 0.35, ease: [0.16, 1, 0.3, 1] } },
}


const DEAL_EMOJI = { price_drop: '📉', target_hit: '🎯', all_time_low: '🏆', back_in_stock: '📦' }
// Fresh palette: teal, indigo, rose, lime, sky.
const PIE_COLORS = ['#14b8a6', '#6366f1', '#f43f5e', '#84cc16', '#0ea5e9']

const TOOLTIP_STYLE = {
  background: 'var(--tooltip-bg)',
  border: '1px solid var(--tooltip-bd)',
  borderRadius: '8px',
  fontSize: 12,
  color: 'var(--text)',
}

export default function Overview({ source = 'real' }) {
  const { stats, deals: dealsApi, products } = useDataSource(source)
  const isMock = source === 'mock'

  if (stats.loading && !stats.data) return <PageLoading rows={2} />
  if (stats.error) return <ErrorState error={stats.error} onRetry={stats.refetch} />
  if (!stats.data) {
    return (
      <EmptyState
        icon="🛒"
        title="No data yet."
        hint="Run the agent to start tracking prices."
      />
    )
  }

  const s = stats.data
  const allDeals = dealsApi.data?.deals || []
  const recentDeals = allDeals.slice(0, 5)

  const typeData = Object.entries(s.deals_by_type || {})
    .map(([name, value]) => ({ name: name.replace(/_/g, ' '), value }))
    .filter(d => d.value > 0)

  // Cumulative savings over time (sorted ascending by timestamp).
  const cumulativeSavings = (() => {
    const sorted = [...allDeals]
      .filter(d => d.timestamp)
      .sort((a, b) => a.timestamp.localeCompare(b.timestamp))
    let total = 0
    return sorted.map(d => {
      total += (d.savings || 0)
      return { time: shortTime(d.timestamp), total: +total.toFixed(2) }
    })
  })()

  // Deals grouped by store.
  const dealsByStore = Object.entries(
    allDeals.reduce((acc, d) => {
      if (!d.store) return acc
      acc[d.store] = (acc[d.store] || 0) + 1
      return acc
    }, {})
  )
    .map(([store, count]) => ({ store, count }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 8)

  // Top products by check count.
  const topProducts = (products.data || [])
    .filter(p => typeof p.check_count === 'number')
    .sort((a, b) => b.check_count - a.check_count)
    .slice(0, 6)
    .map(p => ({
      name: p.name.length > 22 ? p.name.slice(0, 21) + '…' : p.name,
      fullName: p.name,
      checks: p.check_count,
    }))

  return (
    <motion.div className="space-y-6" variants={container} initial="hidden" animate="show">
      {isMock && (
        <div
          role="status"
          className="card flex items-center gap-3"
          style={{ background: 'var(--accent-soft)', borderColor: 'var(--accent)' }}
        >
          <span aria-hidden className="text-xl">🧪</span>
          <div className="text-sm">
            <p className="font-medium text-fg">Demo data</p>
            <p className="text-subtle text-xs">
              You're viewing the mocked dashboard. <Link to="/" className="underline">Switch to live data →</Link>
            </p>
          </div>
        </div>
      )}
      <motion.header variants={item} className="flex items-end justify-between gap-4 flex-wrap">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-fg">
            {isMock ? 'Demo Dashboard' : 'Dashboard'}
          </h2>
          <p className="text-sm text-subtle mt-0.5">
            {isMock
              ? 'Synthetic data — no backend required.'
              : 'Live overview of tracked products and deals.'}
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs text-subtle">
          <span className="flex items-center gap-1.5">
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-60 animate-ping" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
            </span>
            Updated {relativeTime(stats.lastUpdated) || '…'}
          </span>
          <motion.button
            onClick={stats.refetch}
            className="chip focus-ring"
            whileHover={{ scale: 1.04 }}
            whileTap={{ scale: 0.96 }}
            transition={{ type: 'spring', stiffness: 500, damping: 25 }}
          >
            Refresh
          </motion.button>
        </div>
      </motion.header>

      <motion.div variants={container} className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <motion.div variants={item}><StatCard label="Products Tracked" value={num(s.tracked_products)}    accent="blue" /></motion.div>
        <motion.div variants={item}><StatCard label="Price Checks"     value={num(s.total_price_checks)}  accent="cyan" /></motion.div>
        <motion.div variants={item}><StatCard label="Deals Found"      value={num(s.total_deals_found)}   accent="emerald" /></motion.div>
        <motion.div variants={item}><StatCard label="Total Savings"    value={money(s.total_savings)}     accent="amber" /></motion.div>
        <motion.div variants={item}><StatCard label="Stores"           value={num(s.stores_monitored)}    accent="purple" /></motion.div>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <motion.section variants={item} className="card card-hover" aria-labelledby="deals-by-type">
          <h3 id="deals-by-type" className="text-sm font-semibold text-muted mb-4">Deals by Type</h3>
          {typeData.length > 0 ? (
            <div className="flex items-center gap-6 flex-wrap">
              <div className="w-40 h-40">
                <ResponsiveContainer>
                  <PieChart>
                    <Pie
                      data={typeData} cx="50%" cy="50%"
                      innerRadius={42} outerRadius={66} paddingAngle={3} dataKey="value"
                      stroke="none"
                    >
                      {typeData.map((_, i) => (
                        <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} cursor="pointer" />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <ul className="space-y-2">
                {typeData.map((d, i) => (
                  <li key={d.name} className="flex items-center gap-2 text-sm">
                    <span aria-hidden className="w-3 h-3 rounded-full" style={{ background: PIE_COLORS[i % PIE_COLORS.length] }} />
                    <span className="text-fg capitalize">{d.name}</span>
                    <span className="text-subtle tabular-nums">({d.value})</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <p className="text-sm text-faint">No deals yet.</p>
          )}
        </motion.section>

        <motion.section variants={item} className="card card-hover" aria-labelledby="recent-deals">
          <div className="flex items-center justify-between mb-4">
            <h3 id="recent-deals" className="text-sm font-semibold text-muted">Recent Deals</h3>
            <Link to="/deals" className="text-xs text-emerald-500 hover:underline focus-ring">View all →</Link>
          </div>
          {dealsApi.error ? (
            <ErrorState error={dealsApi.error} onRetry={dealsApi.refetch} title="Couldn't load deals" />
          ) : recentDeals.length > 0 ? (
            <motion.ul
              className="space-y-3"
              variants={{ show: { transition: { staggerChildren: 0.05, delayChildren: 0.1 } } }}
              initial="hidden"
              animate="show"
            >
              {recentDeals.map((d, i) => (
                <motion.li
                  key={i}
                  variants={item}
                  className="flex items-center justify-between text-sm gap-3"
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <span aria-hidden>{DEAL_EMOJI[d.deal_type] || '💰'}</span>
                    <span className="truncate text-fg" title={d.product_name}>
                      {d.product_name}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0 tabular-nums">
                    <span className="text-subtle hidden sm:inline">{d.store}</span>
                    <span className="font-medium">{money(d.current_price)}</span>
                    {d.savings > 0 && <span className="text-emerald-500 text-xs">−{money(d.savings)}</span>}
                  </div>
                </motion.li>
              ))}
            </motion.ul>
          ) : (
            <p className="text-sm text-faint">No deals found yet. Run the agent!</p>
          )}
        </motion.section>
      </div>

      {/* Cumulative savings over time */}
      <motion.section variants={item} className="card card-hover" aria-labelledby="savings-trend">
        <div className="flex items-center justify-between mb-4">
          <h3 id="savings-trend" className="text-sm font-semibold text-muted">Cumulative Savings</h3>
          {cumulativeSavings.length > 0 && (
            <span className="text-xs text-subtle tabular-nums">
              {cumulativeSavings.length} deal{cumulativeSavings.length === 1 ? '' : 's'}
            </span>
          )}
        </div>
        <div className="h-56">
          {cumulativeSavings.length > 1 ? (
            <ResponsiveContainer>
              <AreaChart data={cumulativeSavings} margin={{ top: 5, right: 12, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="savingsFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#14b8a6" stopOpacity={0.45} />
                    <stop offset="100%" stopColor="#14b8a6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="time" tick={{ fontSize: 11, fill: 'var(--text-subtle)' }} stroke="var(--border)" minTickGap={24} />
                <YAxis tick={{ fontSize: 11, fill: 'var(--text-subtle)' }} stroke="var(--border)" tickFormatter={v => `$${v}`} />
                <Tooltip
                  contentStyle={TOOLTIP_STYLE}
                  labelStyle={{ color: 'var(--text-muted)' }}
                  formatter={(v) => [money(v), 'Saved']}
                  cursor={{ stroke: 'var(--border-strong)', strokeDasharray: '3 3' }}
                />
                <Area
                  type="monotone"
                  dataKey="total"
                  stroke="#14b8a6"
                  strokeWidth={2}
                  fill="url(#savingsFill)"
                  isAnimationActive={true}
                  animationDuration={900}
                  animationEasing="ease-out"
                />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-full text-faint text-sm">
              Need more deals to chart savings over time.
            </div>
          )}
        </div>
      </motion.section>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Deals by store */}
        <motion.section variants={item} className="card card-hover" aria-labelledby="deals-by-store">
          <h3 id="deals-by-store" className="text-sm font-semibold text-muted mb-4">Deals by Store</h3>
          <div className="h-56">
            {dealsByStore.length > 0 ? (
              <ResponsiveContainer>
                <BarChart data={dealsByStore} margin={{ top: 5, right: 12, left: 0, bottom: 0 }}>
                  <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="store" tick={{ fontSize: 11, fill: 'var(--text-subtle)' }} stroke="var(--border)" />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: 'var(--text-subtle)' }} stroke="var(--border)" />
                  <Tooltip
                    contentStyle={TOOLTIP_STYLE}
                    labelStyle={{ color: 'var(--text-muted)' }}
                    cursor={{ fill: 'var(--accent-soft)' }}
                  />
                  <Bar dataKey="count" radius={[6, 6, 0, 0]} cursor="pointer">
                    {dealsByStore.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-full text-faint text-sm">No deals to break down.</div>
            )}
          </div>
        </motion.section>

        {/* Top products by checks */}
        <motion.section variants={item} className="card card-hover" aria-labelledby="top-products">
          <h3 id="top-products" className="text-sm font-semibold text-muted mb-4">Most-Checked Products</h3>
          <div className="h-56">
            {topProducts.length > 0 ? (
              <ResponsiveContainer>
                <BarChart data={topProducts} layout="vertical" margin={{ top: 5, right: 16, left: 8, bottom: 0 }}>
                  <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: 'var(--text-subtle)' }} stroke="var(--border)" />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={130}
                    tick={{ fontSize: 11, fill: 'var(--text-subtle)' }}
                    stroke="var(--border)"
                  />
                  <Tooltip
                    contentStyle={TOOLTIP_STYLE}
                    labelStyle={{ color: 'var(--text-muted)' }}
                    cursor={{ fill: 'var(--accent-soft)' }}
                    formatter={(v) => [v, 'Checks']}
                    labelFormatter={(_, payload) => payload?.[0]?.payload?.fullName || ''}
                  />
                  <Bar dataKey="checks" fill="#6366f1" radius={[0, 6, 6, 0]} cursor="pointer" />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-full text-faint text-sm">No products tracked yet.</div>
            )}
          </div>
        </motion.section>
      </div>

      {s.store_names?.length > 0 && (
        <motion.section variants={item} className="card card-hover" aria-labelledby="stores">
          <h3 id="stores" className="text-sm font-semibold text-muted mb-3">Monitored Stores</h3>
          <div className="flex flex-wrap gap-2">
            {s.store_names.map((name, i) => (
              <motion.span
                key={name}
                className="chip"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.25, delay: 0.02 * i, ease: 'easeOut' }}
                whileHover={{ scale: 1.04 }}
              >
                {name}
              </motion.span>
            ))}
          </div>
        </motion.section>
      )}
    </motion.div>
  )
}
