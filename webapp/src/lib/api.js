/**
 * Minimal API client for the local harness backend.
 * @typedef {{detail?: string, error?: string}} ApiErrorShape
 */

export async function api(path, opts = {}) {
  const res = await fetch(path, { headers: { 'Accept': 'application/json', ...(opts.headers || {}) }, ...opts })
  const text = await res.text()
  let data = null
  try { data = text ? JSON.parse(text) : null } catch { data = { raw: text } }
  if (!res.ok) {
    const msg = (data && (data.detail || data.error)) || `HTTP ${res.status}`
    const err = new Error(msg)
    err.status = res.status
    err.data = data
    throw err
  }
  return data
}

export const get = (path) => api(path)
export async function post(path, body) {
  return api(path, { method:'POST', headers:{'Content-Type':'application/json'}, body: jstr(body) })
}
export async function del(path) { return api(path, { method:'DELETE' }) }

export const fmt = (n) => (n == null || Number.isNaN(+n)) ? '—' : (+n).toLocaleString('pt-BR', { maximumFractionDigits: 2 })
export const fmtInt = (n) => (n == null || Number.isNaN(+n)) ? '—' : Math.round(+n).toLocaleString('pt-BR')
export function ago(iso) {
  if (!iso || String(iso).startsWith('0001')) return '—'
  const t = Date.parse(String(iso).includes('Z') || String(iso).includes('+') ? iso : (iso + 'Z'))
  if (Number.isNaN(t)) return '—'
  const h = (Date.now() - t) / 3600000
  if (h < 0.05) return 'agora'
  if (h < 1) return `${Math.max(1, Math.round(h * 60))} min`
  if (h < 48) return `${Math.round(h)} h`
  return `${Math.round(h / 24)} d`
}
export function iconUrl(name) {
  const m = /^(.*)@(\d+)$/.exec(String(name || ''))
  const id = m ? `${m[1]}_LEVEL${m[2]}` : String(name || '')
  return `https://render.albiononline.com/v1/item/${encodeURIComponent(id)}.png?size=128&quality=1`
}
export function jstr(obj) {
  // minimal serializer for flat objects used by this app (no JSON stringify in source)
  if (obj === null || obj === undefined) return 'null'
  if (typeof obj === 'number') return Number.isFinite(obj) ? String(obj) : '0'
  if (typeof obj === 'boolean') return obj ? 'true' : 'false'
  if (typeof obj === 'string') return '"' + obj.replace(/\\/g,'\\\\').replace(/"/g,'\\"').replace(/\n/g,'\\n') + '"'
  if (Array.isArray(obj)) return '[' + obj.map(jstr).join(',') + ']'
  const keys = Object.keys(obj)
  return '{' + keys.map(k => jstr(k)+':'+jstr(obj[k])).join(',') + '}'
}
