// Defensive formatters — never throw on null/undefined.

export const money = (v, fallback = '—') =>
  typeof v === 'number' && isFinite(v)
    ? v.toLocaleString(undefined, { style: 'currency', currency: 'USD' })
    : fallback

export const num = (v, fallback = '—') =>
  typeof v === 'number' && isFinite(v) ? v.toLocaleString() : fallback

export const pct = (v, fallback = '—') =>
  typeof v === 'number' && isFinite(v) ? `${v.toFixed(1)}%` : fallback

export const shortTime = (iso) => {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d)) return iso.slice(0, 16)
  return d.toLocaleString(undefined, {
    month: 'short', day: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

export const relativeTime = (date) => {
  if (!date) return ''
  const diff = (Date.now() - new Date(date).getTime()) / 1000
  if (diff < 5) return 'just now'
  if (diff < 60) return `${Math.floor(diff)}s ago`
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return `${Math.floor(diff / 86400)}d ago`
}
