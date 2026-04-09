// Shared loading / error / empty primitives.
// Theme-aware via semantic CSS classes (.surface, .text-muted, etc.).

import { motion, useMotionValue, useTransform, animate, useReducedMotion } from 'motion/react'
import { useEffect, useState } from 'react'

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
      <p className="text-fg">{title}</p>
      {hint && <p className="text-sm mt-1">{hint}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

// Refreshed palette: indigo, sky, teal, rose, lime.
const ACCENTS = {
  blue:    { from: 'rgba(99,102,241,0.12)',  ring: 'rgba(99,102,241,0.28)' },  // indigo
  cyan:    { from: 'rgba(14,165,233,0.12)',  ring: 'rgba(14,165,233,0.28)' },  // sky
  emerald: { from: 'rgba(20,184,166,0.12)',  ring: 'rgba(20,184,166,0.28)' },  // teal
  amber:   { from: 'rgba(244,63,94,0.10)',   ring: 'rgba(244,63,94,0.28)' },   // rose
  purple:  { from: 'rgba(132,204,22,0.12)',  ring: 'rgba(132,204,22,0.30)' },  // lime
}

/**
 * Animated count-up for numeric strings. Falls back to the raw string when:
 *   - the value isn't numeric (e.g. "$1,234")
 *   - the user prefers reduced motion
 * Preserves the original formatting (commas, $, etc) by templating around
 * the parsed numeric portion.
 */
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

export function StatCard({ label, value, accent = 'blue', hint }) {
  const a = ACCENTS[accent] || ACCENTS.blue
  return (
    <motion.div
      className="card card-hover"
      style={{
        backgroundImage: `linear-gradient(135deg, ${a.from}, transparent 60%)`,
        boxShadow: `inset 0 0 0 1px ${a.ring}`,
      }}
    >
      <p className="text-[11px] text-muted uppercase tracking-wider">{label}</p>
      <p className="text-2xl font-bold mt-1 tabular-nums text-fg">
        <CountUp value={value} />
      </p>
      {hint && <p className="text-xs text-subtle mt-1">{hint}</p>}
    </motion.div>
  )
}
