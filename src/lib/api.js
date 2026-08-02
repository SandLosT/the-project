import { supabase } from '@/lib/supabase'

const _RAW_BASE = import.meta.env.VITE_API_BASE_URL
if (!_RAW_BASE) {
  throw new Error(
    'VITE_API_BASE_URL is not set. Copy .env.example → .env and add:\n' +
    '  VITE_API_BASE_URL=http://localhost:8000\n' +
    'Then restart the dev server — Vite reads env vars only at startup.'
  )
}
const BASE = _RAW_BASE.replace(/\/+$/, '') // strip any trailing slashes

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
