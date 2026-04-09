import { useApi } from './useApi'
import { useMemo } from 'react'
import { MOCK_STATS, MOCK_DEALS, MOCK_PRODUCTS } from '../lib/mockData'

// Returns the same { data, loading, error, lastUpdated, refetch } shape that
// useApi returns, so pages can swap real / mocked sources transparently.
function staticSource(data) {
  return {
    data,
    loading: false,
    error: null,
    lastUpdated: new Date(),
    refetch: () => {},
  }
}

/**
 * Returns the three datasets used by the Overview page, either from the
 * live API or from the bundled mock fixture.
 */
export function useDataSource(source = 'real') {
  const real = {
    stats:    useApi('/stats',          { pollMs: 30000 }),
    deals:    useApi('/deals?limit=200', { pollMs: 30000 }),
    products: useApi('/products',        { pollMs: 60000 }),
  }

  const mock = useMemo(() => ({
    stats:    staticSource(MOCK_STATS),
    deals:    staticSource(MOCK_DEALS),
    products: staticSource(MOCK_PRODUCTS),
  }), [])

  return source === 'mock' ? mock : real
}
