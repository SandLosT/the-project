import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { supabase } from '@/lib/supabase'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  // session === undefined  →  initial load, not yet resolved
  // session === null       →  confirmed logged out
  // session === object     →  confirmed logged in
  const [session, setSession] = useState(undefined)
  const [user, setUser]       = useState(null)

  // tenant === undefined  →  not yet checked (or user just changed)
  // tenant === null       →  checked, confirmed no tenant (new user)
  // tenant === object     →  checked, confirmed has tenant (returning user)
  const [tenant, setTenant] = useState(undefined)

  // ── Fetch tenant whenever the authenticated user changes ─────────────────
  useEffect(() => {
    if (!user) {
      // No authenticated user → there is definitely no tenant to look up.
      setTenant(null)
      return
    }

    // Reset to "checking" state whenever the user identity changes so that
    // route guards show a spinner instead of a stale decision.
    setTenant(undefined)

    let cancelled = false // prevent state update after this effect is torn down

    supabase
      .from('tenants')
      .select('id, slug, business_name')
      .eq('owner_id', user.id)
      // maybeSingle() returns null instead of an error when no row is found,
      // so we don't need to special-case PGRST116 ("no rows returned").
      .maybeSingle()
      .then(({ data, error }) => {
        if (cancelled) return

        if (error) {
          console.error('[AuthContext] tenant lookup failed:', error.message)
          // Treat lookup errors as "no tenant" to avoid blocking the user.
          setTenant(null)
          return
        }

        // data is null when no tenant exists, or a row object when one does.
        setTenant(data ?? null)
      })

    return () => { cancelled = true }
  }, [user])

  // ── Auth state management ─────────────────────────────────────────────────
  useEffect(() => {
    // Resolve the current session on first mount.
    supabase.auth.getSession().then(({ data: { session } }) => {
      setSession(session)
      setUser(session?.user ?? null)
    })

    // Subscribe to future auth events (magic link callback, token refresh, sign-out).
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      setSession(session)
      setUser(session?.user ?? null)
    })

    return () => subscription.unsubscribe()
  }, [])

  const signOut = async () => {
    await supabase.auth.signOut()
    setTenant(null) // clear immediately so route guards don't flash the old state
  }

  /**
   * Imperatively re-fetches the tenant for the current user and updates context.
   *
   * WHY THIS EXISTS:
   * The useEffect above only runs when `user` changes. After onboarding POSTs a
   * new tenant to the backend, `user` does not change — so the effect never
   * re-runs, and `tenant` stays `null` forever in this session. When navigate()
   * fires, TenantRoute sees `tenant === null` and bounces the user back to
   * /onboarding, which then allows a second POST → 409 Conflict.
   *
   * Calling `await refreshTenant()` in useOnboarding.submitOnboarding right
   * after the successful POST syncs `tenant` to the real DB state before any
   * navigation happens, so TenantRoute always sees the correct value.
   *
   * Returns the resolved tenant object (or null) so callers can branch on it
   * without reading stale state.
   */
  const refreshTenant = useCallback(async () => {
    if (!user) {
      setTenant(null)
      return null
    }
    const { data, error } = await supabase
      .from('tenants')
      .select('id, slug, business_name')
      .eq('owner_id', user.id)
      .maybeSingle()
    const resolved = error ? null : (data ?? null)
    setTenant(resolved)
    return resolved
  }, [user])

  // loading is true while either:
  //   a) the initial session has not resolved yet, OR
  //   b) a user is confirmed but we haven't checked their tenant yet.
  // Route guards must wait for this to be false before making routing decisions.
  const loading =
    session === undefined ||
    (user !== null && tenant === undefined)

  return (
    <AuthContext.Provider value={{ session, user, tenant, signOut, loading, refreshTenant }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}
