import { motion, useMotionValue, useTransform, animate, useReducedMotion } from 'motion/react'
import { useEffect } from 'react'
import { Info } from 'lucide-react'

export function Skeleton({ className = '' }) {
  return <div className={`animate-pulse rounded-md surface-2 ${className}`} />
}

export function CardSkeleton({ lines = 3 }) {
  return (
    <div className="card space-y-3">
      <Skeleton className="h-3 w-24" />
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton key={i} className="h-4 w-full" />
      ))}
    </div>
  )
}

export function PageLoading({ rows = 3 }) {
  return (
    <div className="space-y-4" aria-busy="true" aria-live="polite">
      <Skeleton className="h-6 w-40" />
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <CardSkeleton key={i} lines={2} />
        ))}
      </div>
      {Array.from({ length: rows }).map((_, i) => (
        <CardSkeleton key={i} />
      ))}
    </div>
  )
}

export function ErrorState({ error, onRetry, title = 'Something went wrong' }) {
  return (
    <div
      className="card card-hover"
      role="alert"
      style={{
        background: 'var(--danger-bg)',
        borderColor: 'var(--danger-bd)',
        color: 'var(--danger-tx)',
      }}
    >
      <div className="flex items-start gap-3">
        <span aria-hidden className="text-2xl">⚠️</span>
        <div className="flex-1 min-w-0">
          <p className="font-medium">{title}</p>
          <p className="text-sm opacity-90 mt-1 break-words">{error}</p>
          {onRetry && (
            <button
              onClick={onRetry}
              className="mt-3 px-3 py-1.5 text-sm rounded-lg border focus-ring"
              style={{ borderColor: 'var(--danger-bd)', background: 'transparent' }}
            >
              Try again
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

export function EmptyState({ icon = '📭', title, hint, action }) {
  return (
    <div className="py-16 text-center text-subtle">
      <p className="text-4xl mb-3" aria-hidden>{icon}</p>
      <p className="text-fg font-medium">{title}</p>
      {hint && <p className="text-sm mt-1">{hint}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

function CountUp({ value }) {
  const reduce = useReducedMotion()
  const str = String(value ?? '')
  const match = str.match(/-?[\d,]+(\.\d+)?/)
  const parsed = match ? parseFloat(match[0].replace(/,/g, '')) : NaN
  const target = Number.isFinite(parsed) ? parsed : null
  const decimals = match && match[1] ? match[1].length - 1 : 0

  const mv = useMotionValue(0)
  const formatted = useTransform(mv, (n) => {
    if (target === null) return str
    const rounded = decimals > 0 ? n.toFixed(decimals) : Math.round(n).toString()
    const [intPart, decPart] = rounded.split('.')
    const withCommas = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
    const num = decPart ? `${withCommas}.${decPart}` : withCommas
    return str.replace(match[0], num)
  })

  useEffect(() => {
    if (target === null || reduce) return
    const controls = animate(mv, target, { duration: 0.9, ease: [0.16, 1, 0.3, 1] })
    return controls.stop
  }, [target, reduce, mv])

  if (target === null || reduce) return <>{str}</>
  return <motion.span>{formatted}</motion.span>
}

export function StatCard({ label, value, icon: Icon, change, hint }) {
  return (
    <motion.div className="card card-hover h-full">
      <div className="flex items-center justify-between mb-4 min-w-0">
        <div className="flex items-center gap-2.5 text-subtle min-w-0">
          {Icon && <Icon size={18} strokeWidth={1.8} className="flex-shrink-0" />}
          <span className="text-sm font-medium truncate">{label}</span>
        </div>
        <Info size={15} className="text-faint opacity-50 flex-shrink-0" />
      </div>
      <div className="flex items-baseline gap-3">
        <p className="text-3xl font-bold tabular-nums text-fg tracking-tight whitespace-nowrap">
          <CountUp value={value} />
        </p>
        {change != null && change !== 0 && (
          <span className={change > 0 ? 'badge-up' : 'badge-down'}>
            {change > 0 ? '↗' : '↘'} {Math.abs(change).toFixed(1)}%
          </span>
        )}
      </div>
      {hint && <p className="text-xs text-subtle mt-2">{hint}</p>}
    </motion.div>
  )
}
