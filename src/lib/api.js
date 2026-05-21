import { supabase } from '@/lib/supabase'

const BASE = import.meta.env.VITE_API_BASE_URL // e.g. http://localhost:8000

async function authedFetch(path, options = {}) {
  const { data: { session } } = await supabase.auth.getSession()
  const token = session?.access_token
  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  })
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText)
  return res.status === 204 ? null : res.json()
}

export const api = {
  get:   (p)       => authedFetch(p),
  post:  (p, body) => authedFetch(p, { method: 'POST',   body: JSON.stringify(body) }),
  patch: (p, body) => authedFetch(p, { method: 'PATCH',  body: JSON.stringify(body) }),
  del:   (p)       => authedFetch(p, { method: 'DELETE' }),
}
