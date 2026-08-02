import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from '@/context/AuthContext'
import AuthPage from '@/pages/AuthPage'
import OnboardingPage from '@/pages/OnboardingPage'
import LandingPage from '@/components/LandingPage'

// ─── Dashboard placeholder (Phase 6 will replace this) ───────────────────────

/**
 * Temporary stand-in for the real dashboard UI.
 * Proves the auth + tenant redirect works end-to-end without needing the
 * full dashboard build. Remove and replace with DashboardPage once Phase 6 ships.
 */
function DashboardPlaceholder() {
  const { tenant, signOut } = useAuth()
  return (
    <div className="min-h-screen bg-surface-0 flex flex-col items-center justify-center gap-6 px-4 text-center">
      <div className="rounded-xl border border-surface-100 bg-white px-10 py-10 shadow-sm max-w-md w-full">
        <div className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-full bg-brand-muted">
          {/* Simple checkmark — no extra icon dep needed */}
          <svg viewBox="0 0 24 24" className="h-6 w-6 text-brand" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round">
            <path d="M20 6 9 17l-5-5" />
          </svg>
        </div>

        <h1 className="text-subheading font-semibold text-surface-900">
          Guardian Dashboard
        </h1>
        <p className="mt-1 text-caption font-medium text-surface-400 uppercase tracking-wide">
          Placeholder — Phase 6
        </p>

        <div className="mt-6 rounded-lg border border-surface-100 bg-surface-0 px-4 py-3 text-left">
          <p className="text-caption text-surface-500">Tenant autenticado</p>
          <p className="mt-1 text-small font-semibold text-surface-900">
            {tenant?.business_name ?? tenant?.slug ?? '—'}
          </p>
          <p className="text-caption text-surface-400">slug: {tenant?.slug ?? '—'}</p>
        </div>

        <p className="mt-6 text-small text-surface-500">
          Login e redirecionamento funcionando corretamente.<br />
          UI completa chegará na Fase 6.
        </p>

        <button
          type="button"
          onClick={signOut}
          className="mt-6 text-caption font-medium text-surface-400 hover:text-red-500 transition-colors"
        >
          Sair
        </button>
      </div>
    </div>
  )
}

// ─── Shared spinner ───────────────────────────────────────────────────────────

function AppLoader() {
  return (
    <div className="min-h-screen bg-surface-0 flex items-center justify-center">
      <span className="inline-block h-6 w-6 rounded-full border-2 border-brand border-t-transparent animate-spin" />
    </div>
  )
}

// ─── Route guards ─────────────────────────────────────────────────────────────
//
// These three components are the single source of truth for navigation logic.
// They all wait for `loading` to be false before making any routing decision,
// which prevents flickers and race conditions during the auth + tenant check.
//
// Decision matrix:
//
//   State                        ProtectedRoute  TenantRoute     NoTenantRoute
//   ─────────────────────────────────────────────────────────────────────────
//   loading                      spinner         spinner         spinner
//   no user                      → /auth         → /auth         → /auth
//   user, no tenant              renders         → /onboarding   renders       ← new user
//   user, has tenant             renders         renders         → /dashboard  ← returning user ✓

/**
 * Base guard — requires a logged-in user.
 * Used internally by TenantRoute and NoTenantRoute.
 */
function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <AppLoader />
  if (!user) return <Navigate to="/auth" replace />
  return children
}

/**
 * For routes that require BOTH a user AND an existing tenant (e.g. /dashboard).
 *
 * Authenticated user with no tenant → /onboarding
 * This is the guard that fixes the "returning user sees the wizard" bug:
 * it only lets you through if your tenant record is confirmed to exist.
 */
function TenantRoute({ children }) {
  const { user, tenant, loading } = useAuth()
  if (loading) return <AppLoader />
  if (!user)   return <Navigate to="/auth"       replace />
  if (!tenant) return <Navigate to="/onboarding" replace />
  return children
}

/**
 * For routes that are only valid BEFORE a tenant exists (e.g. /onboarding).
 *
 * Authenticated user WITH a tenant → /dashboard
 * This is the guard that fixes the "re-onboarding creates a duplicate tenant" bug:
 * returning users are bounced straight to the dashboard instead of the wizard.
 */
function NoTenantRoute({ children }) {
  const { user, tenant, loading } = useAuth()
  if (loading)  return <AppLoader />
  if (!user)    return <Navigate to="/auth"      replace />
  if (tenant)   return <Navigate to="/dashboard" replace /> // already onboarded
  return children
}

// ─── Router ───────────────────────────────────────────────────────────────────

export default function App() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/auth" element={<AuthPage />} />

      {/* New users only — returning users are redirected to /dashboard */}
      <Route
        path="/onboarding"
        element={
          <NoTenantRoute>
            <OnboardingPage />
          </NoTenantRoute>
        }
      />

      {/* Returning users only — new users are redirected to /onboarding */}
      <Route
        path="/dashboard"
        element={
          <TenantRoute>
            <DashboardPlaceholder />
          </TenantRoute>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
