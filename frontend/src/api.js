// All calls to the backend go through here.
import { useCallback, useEffect, useState } from 'react'

// Sent with changes so the case history can say who made them (demo, not verified).
function staffId() {
  try { return (JSON.parse(sessionStorage.getItem('session'))?.staffId ?? '').replace(/[^A-Za-z0-9_-]/g, '') } catch { return '' }
}

export async function api(path, body) {
  const options = body === undefined
    ? undefined
    : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Staff-Id': staffId() }, body: JSON.stringify(body) }
  const response = await fetch(`/api${path}`, options)
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    throw new Error(typeof data?.detail === 'string' ? data.detail
      : `Request failed (${response.status}). Is the backend running on port 8000?`)
  }
  return data
}

/** Load data for a page. Returns { data, error, reload }. */
export function useApi(path) {
  const [state, setState] = useState({ path: null, data: null, error: null })
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let current = true // ignore answers that arrive after the page changed
    api(path)
      .then((data) => current && setState({ path, data, error: null }))
      .catch((e) => current && setState({ path, data: null, error: e.message }))
    return () => { current = false }
  }, [path, version])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  const fresh = state.path === path
  return { data: fresh ? state.data : null, error: fresh ? state.error : null, reload }
}

export const percent = (value) => `${Math.round(value * 100)}%`
