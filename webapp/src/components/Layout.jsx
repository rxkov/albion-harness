import React from 'react'

const CATS = [
  ['all','Mercado'], ['weapons','Armas'], ['armor','Armaduras'], ['offhand','Mão secundária'],
  ['bags','Bolsas'], ['capes','Capas'], ['resources','Recursos'], ['potions','Poções'],
  ['food','Comida'], ['mounts','Montarias'],
]

export function Topbar({ page, onNav, q, setQ, onSearch }) {
  const link = (id, label) => (
    <button onClick={()=>onNav(id)} className={`px-3 py-2 rounded-lg text-sm font-semibold ${page===id?'bg-[#2b3139] text-white':'text-[#848e9c] hover:text-white'}`}>{label}</button>
  )
  return (
    <header className="sticky top-0 z-30 h-16 bg-[#181a20]/95 backdrop-blur border-b border-line flex items-center gap-4 px-5">
      <button onClick={()=>onNav('home')} className="flex items-center gap-2 font-extrabold tracking-tight">
        <span className="w-8 h-8 rounded-lg bg-gold text-[#181a20] grid place-items-center">A</span>
        <span>Albion Harness</span>
      </button>
      <nav className="flex items-center gap-1">
        {link('home','Home')}
        {link('market','Mercado')}
        {link('tools','Ferramentas')}
        <a href="/live" className="px-3 py-2 rounded-lg text-sm font-semibold text-[#848e9c] hover:text-white">Live</a>
      </nav>
      <div className="flex-1" />
      <input value={q} onChange={e=>setQ(e.target.value)} onKeyDown={e=>{ if(e.key==='Enter') onSearch(q)}}
        placeholder="Buscar item (ex: bolsa, espada, T5 wood)..."
        className="hidden md:block w-[420px] max-w-[35vw] px-3 py-2 rounded-lg bg-[#0b0e11] border border-line text-sm outline-none focus:border-[#474d57]" />
    </header>
  )
}

export function Sidebar({ category, setCategory, counts }) {
  return (
    <aside className="hidden lg:block w-60 shrink-0 border-r border-line bg-[#0b0e11] p-3 sticky top-16 h-[calc(100vh-64px)] overflow-auto">
      <div className="px-3 py-2 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Navegação</div>
      {CATS.map(([key,label]) => (
        <button key={key} onClick={()=>setCategory(key)} className={`w-full flex items-center justify-between gap-3 px-3 py-2.5 rounded-lg text-sm font-semibold ${category===key?'bg-[#1e2329] text-gold':'text-[#d7dde3] hover:bg-[#1e2329]'}`}>
          <span>{label}</span>
          <span className="text-xs text-[#848e9c] font-mono">{counts?.[key] ?? (key==='all'?counts?.all:'') ?? ''}</span>
        </button>
      ))}
      <div className="px-3 pt-5 pb-2 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Atalhos</div>
      <button onClick={()=>setCategory('all')} className="w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-semibold text-[#d7dde3] hover:bg-[#1e2329]"><span>Visão geral</span><span className="text-xs text-[#848e9c] font-mono">home</span></button>
      <a href="#/tools" className="w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-semibold text-[#d7dde3] hover:bg-[#1e2329]"><span>Calculadoras</span><span className="text-xs text-[#848e9c] font-mono">tools</span></a>
    </aside>
  )
}
