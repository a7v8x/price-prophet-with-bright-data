import { Routes, Route, NavLink } from 'react-router-dom'
import { motion } from 'motion/react'
import Overview from './pages/Overview'
import Products from './pages/Products'
import ProductDetail from './pages/ProductDetail'
import Deals from './pages/Deals'
import { useTheme } from './hooks/useTheme'

const NAV = [
  { path: '/', label: 'Overview' },
  { path: '/products', label: 'Products' },
  { path: '/deals', label: 'Deals' },
  { path: '/mocked', label: 'Demo' },
]

function ThemeToggle() {
  const { theme, toggle } = useTheme()
  const isDark = theme === 'dark'
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={`Switch to ${isDark ? 'light' : 'dark'} theme`}
      title={`Switch to ${isDark ? 'light' : 'dark'} theme`}
      className="chip hover:opacity-80 focus-ring"
    >
      <span aria-hidden className="text-base leading-none">
        {isDark ? '☀️' : '🌙'}
      </span>
      <span className="ml-1.5 hidden sm:inline">{isDark ? 'Light' : 'Dark'}</span>
    </button>
  )
}

export default function App() {
  return (
    <div className="min-h-screen">
      <a
        href="#main"
        className="sr-only focus:not-sr-only fixed top-2 left-2 z-50 px-3 py-1.5 bg-emerald-500 text-white rounded"
      >
        Skip to content
      </a>
      <header className="border-b border-base surface sticky top-0 z-30 backdrop-blur-md">
        <div className="max-w-6xl mx-auto px-4 flex items-center h-14 gap-6">
          <div className="flex items-center gap-2 min-w-0">
            <span aria-hidden className="text-lg">🏷️</span>
            <span className="font-bold tracking-tight truncate">Price Prophet</span>
            <span className="text-[11px] text-subtle hidden sm:inline border-l border-base pl-2 ml-1">
              Bright Data MCP
            </span>
          </div>
          <nav aria-label="Primary" className="flex gap-1 ml-auto">
            {NAV.map(n => (
              <NavLink
                key={n.path} to={n.path} end={n.path === '/'}
                className={({ isActive }) => `nav-link focus-ring relative ${isActive ? 'active' : ''}`}
              >
                {({ isActive }) => (
                  <>
                    {isActive && (
                      <motion.span
                        layoutId="nav-active-pill"
                        aria-hidden
                        className="absolute inset-0 rounded-lg"
                        style={{
                          background: 'var(--accent-soft)',
                          boxShadow: 'inset 0 0 0 1px var(--accent-soft)',
                        }}
                        transition={{ type: 'spring', stiffness: 500, damping: 38 }}
                      />
                    )}
                    <span className="relative">{n.label}</span>
                  </>
                )}
              </NavLink>
            ))}
          </nav>
          <ThemeToggle />
        </div>
      </header>
      <main id="main" className="max-w-6xl mx-auto p-4 lg:p-8">
        <Routes>
          <Route path="/" element={<Overview source="real" />} />
          <Route path="/mocked" element={<Overview source="mock" />} />
          <Route path="/products" element={<Products />} />
          <Route path="/products/:name" element={<ProductDetail />} />
          <Route path="/deals" element={<Deals />} />
          <Route path="*" element={
            <div className="py-20 text-center text-subtle">
              <p className="text-4xl mb-3" aria-hidden>🧭</p>
              <p>Page not found.</p>
            </div>
          } />
        </Routes>
      </main>
    </div>
  )
}
