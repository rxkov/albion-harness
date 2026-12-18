export async function api(path, opts = {}) {
  const res = await fetch(path, { headers: { 'Accept': 'application/json', ...(opts.headers || {}) }, ...opts })
  const text = await res.text()
  let data = null
  try { data = text ? JSON.parse(text) : null } catch { data = { raw: text } }
  if (!res.ok) throw new Error((data && (data.detail || data.error)) || `HTTP ${res.status}`)
  return data
}
export const fmt = (n) => (n == null || Number.isNaN(+n)) ? '—' : (+n).toLocaleString('pt-BR', { maximumFractionDigits: 2 })
export const fmtInt = (n) => (n == null || Number.isNaN(+n)) ? '—' : Math.round(+n).toLocaleString('pt-BR')
export function ago(iso) {
  if (!iso || String(iso).startsWith('0001')) return '—'
  const t = Date.parse(iso + 'Z'); if (Number.isNaN(t)) return '—'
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
