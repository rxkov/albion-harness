import React, { useEffect, useRef } from 'react'
import { Home, LineChart, Wrench, Radio, Search, Menu, X } from 'lucide-react'
import { useI18n } from '../lib/i18n.jsx'

const CATS = [
  ['all','overview'], ['resources','resources'], ['bags','bags'], ['weapons','weapons'], ['armor','armor'],
  ['offhand','offhand'], ['capes','capes'], ['potions','potions'], ['food','food'], ['mounts','mounts'],
]

export function Topbar({ page, onNav, q, setQ, onSearch, onOpenMenu, menuButtonRef, mobileOpen=false }) {
  const { t, lang, setLang } = useI18n()
  const item = (id, label, Icon) => (
    <button onClick={()=>onNav(id)} className={`inline-flex items-center gap-2 px-3 py-2 rounded-md text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b] ${page===id?'bg-[#2b3139] text-[#f5f5f5]':'text-[#aeb4bc] hover:text-white hover:bg-[#1e2329]'}`}>
      <Icon size={15} aria-hidden="true" />{label}
    </button>
  )
  return (
    <header className="sticky top-0 z-40 h-14 bg-[#181a20] border-b border-[#2b3139] flex items-center gap-2 md:gap-3 px-3 md:px-4">
      <button ref={menuButtonRef} onClick={onOpenMenu} className="lg:hidden inline-flex items-center justify-center w-9 h-9 rounded-md border border-[#2b3139] bg-[#0b0e11] text-[#eaecef] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b]" aria-label="Abrir menu" aria-expanded={mobileOpen ? 'true' : 'false'}>
        <Menu size={16} aria-hidden="true" />
      </button>
      <button onClick={()=>onNav('home')} className="flex items-center gap-2 pr-2 md:pr-3 mr-1 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b] rounded" aria-label="Ir para início">
        <div className="w-7 h-7 rounded bg-[#f0b90b] text-[#181a20] grid place-items-center font-black text-sm">A</div>
        <div className="leading-none text-left hidden sm:block">
          <div className="font-extrabold tracking-tight text-[15px]">Albion Harness</div>
          <div className="text-[10px] text-[#848e9c] tracking-wide">{t('app_sub')}</div>
        </div>
      </button>
      <div className="h-6 w-px bg-[#2b3139] hidden md:block" />
      <nav className="hidden md:flex items-center gap-1" aria-label="Navegação principal">
        {item('home',t('home'),Home)}
        {item('market',t('market'),LineChart)}
        {item('tools',t('tools'),Wrench)}
        {item('live',t('live'),Radio)}
      </nav>
      <div className="flex-1" />
      <div className="relative w-full max-w-[420px] min-w-0">
        <button type="button" onClick={()=>onSearch(q)} className="absolute left-2 top-1/2 -translate-y-1/2 p-1 text-[#848e9c] hover:text-[#eaecef]" aria-label="Buscar"><Search size={15} aria-hidden="true" /></button>
        <input value={q} onChange={e=>setQ(e.target.value)} onKeyDown={e=>{ if(e.key==='Enter') onSearch(q)}}
          aria-label="Buscar item" placeholder={t('search_item')}
          className="w-full pl-9 pr-16 py-2 rounded-md bg-[#0b0e11] border border-[#2b3139] text-sm outline-none focus:border-[#f0b90b]/60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b] placeholder:text-[#5e6673]" />
        {q ? <button onClick={()=>{ setQ(''); onSearch('') }} className="absolute right-2 top-1/2 -translate-y-1/2 px-2 py-1 text-[11px] text-[#848e9c] hover:text-[#eaecef]" aria-label="Limpar busca">Limpar</button> : null}
      </div>
      <div className="flex items-center gap-2 ml-1 md:ml-2">
        <label className="sr-only" htmlFor="lang-select">Idioma</label>
        <select id="lang-select" value={lang} onChange={e=>setLang(e.target.value)} className="bg-[#0b0e11] border border-[#2b3139] text-xs px-2 py-1.5 rounded text-[#eaecef] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b]">
          <option value="en">EN</option>
          <option value="pt">PT</option>
          <option value="es">ES</option>
        </select>
        <span className="hidden lg:inline px-2 py-1 rounded text-[11px] font-bold bg-[#2b3139] text-[#eaecef]">WEST</span>
        <span className="hidden lg:inline px-2 py-1 rounded text-[11px] font-bold bg-[#0ecb81]/10 text-[#0ecb81] border border-[#0ecb81]/20">AODP</span>
      </div>
    </header>
  )
}

export function Sidebar({ category, setCategory, counts, page, onNav, mobileOpen=false, onClose, menuButtonRef }) {
  const { t } = useI18n()
  const closeBtnRef = useRef(null)
  const drawerRef = useRef(null)
  const wasOpen = useRef(false)

  useEffect(() => {
    if (!mobileOpen) return
    const onKey = (e) => {
      if (e.key === 'Escape') { e.preventDefault(); onClose && onClose(); return }
      if (e.key !== 'Tab') return
      const root = drawerRef.current
      if (!root) return
      const focusables = root.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')
      const items = Array.from(focusables).filter(el => !el.disabled && el.offsetParent !== null)
      if (!items.length) { e.preventDefault(); return }
      const first = items[0]
      const last = items[items.length - 1]
      const active = document.activeElement
      if (e.shiftKey) {
        if (active === first || !root.contains(active)) { e.preventDefault(); last.focus() }
      } else {
        if (active === last) { e.preventDefault(); first.focus() }
      }
    }
    window.addEventListener('keydown', onKey)
    const t = setTimeout(() => { closeBtnRef.current && closeBtnRef.current.focus() }, 0)
    return () => { window.removeEventListener('keydown', onKey); clearTimeout(t) }
  }, [mobileOpen, onClose])

  useEffect(() => {
    if (mobileOpen) { wasOpen.current = true; return }
    if (wasOpen.current) {
      wasOpen.current = false
      if (menuButtonRef && menuButtonRef.current) menuButtonRef.current.focus()
    }
  }, [mobileOpen, menuButtonRef])
  const content = (
    <div className="p-3">
      <div className="px-2 py-2 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">{t('market')}</div>
      {CATS.map(([key,label]) => (
        <button key={key} onClick={()=>{ setCategory(key); onNav('market'); onClose && onClose() }} className={`w-full flex items-center justify-between gap-3 px-3 py-2 rounded-md text-[13px] font-medium transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b] ${category===key && (page==='market'||page==='home') ?'bg-[#1e2329] text-[#f0b90b]':'text-[#d1d4dc] hover:bg-[#1a1f25] hover:text-white'}`}>
          <span>{t(label)}</span>
          <span className="text-[11px] text-[#848e9c] font-mono">{counts?.[key] ?? (key==='all'?counts?.all:'') ?? ''}</span>
        </button>
      ))}
      <div className="my-3 h-px bg-[#2b3139]" />
      <div className="px-2 py-2 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">{t('system')}</div>
      <button onClick={()=>{ onNav('tools'); onClose && onClose() }} className={`w-full flex items-center gap-2 px-3 py-2 rounded-md text-[13px] font-medium focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b] ${page==='tools'?'bg-[#1e2329] text-[#f0b90b]':'text-[#d1d4dc] hover:bg-[#1a1f25]'}`}><Wrench size={14} aria-hidden="true"/>{t('calculators')}</button>
      <button onClick={()=>{ onNav('live'); onClose && onClose() }} className={`mt-1 w-full flex items-center gap-2 px-3 py-2 rounded-md text-[13px] font-medium focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b] ${page==='live'?'bg-[#1e2329] text-[#f0b90b]':'text-[#d1d4dc] hover:bg-[#1a1f25]'}`}><Radio size={14} aria-hidden="true"/>{t('live_overlay')}</button>
    </div>
  )
  return (
    <>
      <aside className="w-[240px] shrink-0 border-r border-[#2b3139] bg-[#0f1318] min-h-[calc(100vh-56px)] sticky top-14 hidden lg:block" aria-label="Categorias e sistema">
        {content}
      </aside>
      {mobileOpen ? (
        <div className="lg:hidden fixed inset-0 z-50">
          <button className="absolute inset-0 bg-black/50" aria-label="Fechar menu" onClick={onClose} />
          <aside ref={drawerRef} className="absolute left-0 top-0 bottom-0 w-[280px] max-w-[85vw] bg-[#0f1318] border-r border-[#2b3139] overflow-y-auto" aria-label="Menu mobile">
            <div className="h-14 px-3 border-b border-[#2b3139] flex items-center justify-between">
              <span className="font-bold text-sm">Menu</span>
              <button ref={closeBtnRef} onClick={onClose} className="inline-flex items-center justify-center w-9 h-9 rounded-md border border-[#2b3139] bg-[#0b0e11] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b]" aria-label="Fechar menu"><X size={16} aria-hidden="true"/></button>
            </div>
            <div className="p-3 border-b border-[#2b3139]">
              <div className="px-2 py-2 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Páginas</div>
              {[
                ['home',t('home'),Home],['market',t('market'),LineChart],['tools',t('tools'),Wrench],['live',t('live'),Radio]
              ].map(([id,label,Icon]) => (
                <button key={id} onClick={()=>{ onNav(id); onClose && onClose() }} className={`w-full flex items-center gap-2 px-3 py-2 rounded-md text-[13px] font-medium focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b] ${page===id?'bg-[#1e2329] text-[#f0b90b]':'text-[#d1d4dc] hover:bg-[#1a1f25]'}`}>
                  <Icon size={14} aria-hidden="true"/>{label}
                </button>
              ))}
            </div>
            {content}
          </aside>
        </div>
      ) : null}
    </>
  )
}
