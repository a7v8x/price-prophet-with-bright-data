import { useState, useEffect, useCallback, useRef } from 'react'

/**
 * Fetch wrapper with abort-on-unmount, error capture, manual refetch,
 * and optional polling. Avoids state updates after unmount.
 */
export function useApi(endpoint, { pollMs = 0, deps = [] } = {}) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [lastUpdated, setLastUpdated] = useState(null)
  const abortRef = useRef(null)
  const mountedRef = useRef(true)

  const fetchData = useCallback(async () => {
    abortRef.current?.abort()
    const ctrl = new AbortController()
    abortRef.current = ctrl
    setError(null)
    try {
      const res = await fetch(`/api${endpoint}`, { signal: ctrl.signal })
      if (!res.ok) throw new Error(`Request failed (${res.status})`)
      const json = await res.json()
      if (!mountedRef.current) return
      setData(json)
      setLastUpdated(new Date())
    } catch (err) {
      if (err.name === 'AbortError' || !mountedRef.current) return
      setError(err.message || 'Network error')
    } finally {
      if (mountedRef.current) setLoading(false)
    }
  }, [endpoint])

  useEffect(() => {
    mountedRef.current = true
    setLoading(true)
    fetchData()
    let id
    if (pollMs > 0) id = setInterval(fetchData, pollMs)
    return () => {
      mountedRef.current = false
      abortRef.current?.abort()
      if (id) clearInterval(id)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchData, pollMs, ...deps])

  return { data, loading, error, lastUpdated, refetch: fetchData }
}
