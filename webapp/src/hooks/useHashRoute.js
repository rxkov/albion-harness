import { useEffect, useState } from 'react'

export function useHashRoute() {
  const read = () => {
    const h = (location.hash || '').replace(/^#/, '')
    const raw = h || location.pathname || '/'
    const [pathPart, queryPart] = raw.split('?')
    const path = pathPart || '/'
    const qp = new URLSearchParams(queryPart || '')
    if (path.startsWith('/item/')) return { page: 'item', item: decodeURIComponent(path.slice(6)), quality: Math.max(1, Math.min(5, +(qp.get('q')||1)||1)) }
    if (path.startsWith('/tools')) return { page: 'tools' }
    if (path.startsWith('/live')) return { page: 'live' }
    if (path.startsWith('/market')) return { page: 'market' }
    return { page: 'home' }
  }
  const [r, setR] = useState(read)
  useEffect(() => {
    const fn = () => setR(read())
    window.addEventListener('hashchange', fn)
    window.addEventListener('popstate', fn)
    return () => { window.removeEventListener('hashchange', fn); window.removeEventListener('popstate', fn) }
  }, [])
  const nav = (page, item, quality) => {
    const q = quality ? `?q=${encodeURIComponent(String(quality))}` : ''
    const next = page==='item' ? `#/item/${encodeURIComponent(item)}${q}` : (page==='home' ? '#/' : `#/${page}`)
    if (location.hash !== next) location.hash = next
    else setR(read())
  }
  return [r, nav]
}
