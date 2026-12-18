import React from 'react'
import { Home, LineChart, Wrench, Radio, Search, Menu } from 'lucide-react'

const CATS = [
  ['all','Visão geral'], ['resources','Recursos'], ['bags','Bolsas'], ['weapons','Armas'], ['armor','Armaduras'],
  ['offhand','Mão secundária'], ['capes','Capas'], ['potions','Poções'], ['food','Comida'], ['mounts','Montarias'],
]

export function Topbar({ page, onNav, q, setQ, onSearch }) {
  const item = (id, label, Icon) => (
    <button onClick={()=>onNav(id)} className={`inline-flex items-center gap-2 px-3 py-2 rounded-md text-sm font-semibold transition ${page===id?'bg-[#2b3139] text-[#f5f5f5]':'text-[#aeb4bc] hover:text-white hover:bg-[#1e2329]'}`}>
      <Icon size={15} />{label}
    </button>
  )
  return (
    <header className="sticky top-0 z-40 h-14 bg-[#181a20] border-b border-[#2b3139] flex items-center gap-3 px-4">
      <button onClick={()=>onNav('home')} className="flex items-center gap-2 pr-3 mr-1">
        <div className="w-7 h-7 rounded bg-[#f0b90b] text-[#181a20] grid place-items-center font-black text-sm">A</div>
        <div className="leading-none text-left">
          <div className="font-extrabold tracking-tight text-[15px]">Albion Harness</div>
          <div className="text-[10px] text-[#848e9c] tracking-wide">WEST MARKET TERMINAL</div>
        </div>
      </button>
      <div className="h-6 w-px bg-[#2b3139] hidden md:block" />
      <nav className="hidden md:flex items-center gap-1">
        {item('home','Home',Home)}
        {item('market','Mercado',LineChart)}
        {item('tools','Ferramentas',Wrench)}
        {item('live','Live',Radio)}
      </nav>
      <div className="flex-1" />
      <div className="relative w-full max-w-[420px]">
        <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#848e9c]" />
        <input value={q} onChange={e=>setQ(e.target.value)} onKeyDown={e=>{ if(e.key==='Enter') onSearch(q)}}
          placeholder="Buscar item..."
          className="w-full pl-9 pr-3 py-2 rounded-md bg-[#0b0e11] border border-[#2b3139] text-sm outline-none focus:border-[#f0b90b]/60 placeholder:text-[#5e6673]" />
      </div>
      <div className="hidden lg:flex items-center gap-2 ml-2">
        <span className="px-2 py-1 rounded text-[11px] font-bold bg-[#2b3139] text-[#eaecef]">WEST</span>
        <span className="px-2 py-1 rounded text-[11px] font-bold bg-[#0ecb81]/10 text-[#0ecb81] border border-[#0ecb81]/20">AODP</span>
      </div>
    </header>
  )
}

export function Sidebar({ category, setCategory, counts, page, onNav }) {
  return (
    <aside className="w-[240px] shrink-0 border-r border-[#2b3139] bg-[#0f1318] min-h-[calc(100vh-56px)] sticky top-14 hidden lg:block">
      <div className="p-3">
        <div className="px-2 py-2 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Mercado</div>
        {CATS.map(([key,label]) => (
          <button key={key} onClick={()=>{ setCategory(key); onNav('market') }} className={`w-full flex items-center justify-between gap-3 px-3 py-2 rounded-md text-[13px] font-medium transition ${category===key && (page==='market'||page==='home') ?'bg-[#1e2329] text-[#f0b90b]':'text-[#d1d4dc] hover:bg-[#1a1f25] hover:text-white'}`}>
            <span>{label}</span>
            <span className="text-[11px] text-[#848e9c] font-mono">{counts?.[key] ?? (key==='all'?counts?.all:'') ?? ''}</span>
          </button>
        ))}
        <div className="my-3 h-px bg-[#2b3139]" />
        <div className="px-2 py-2 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Sistema</div>
        <button onClick={()=>onNav('tools')} className={`w-full flex items-center gap-2 px-3 py-2 rounded-md text-[13px] font-medium ${page==='tools'?'bg-[#1e2329] text-[#f0b90b]':'text-[#d1d4dc] hover:bg-[#1a1f25]'}`}><Wrench size={14}/>Calculadoras</button>
        <button onClick={()=>onNav('live')} className={`mt-1 w-full flex items-center gap-2 px-3 py-2 rounded-md text-[13px] font-medium ${page==='live'?'bg-[#1e2329] text-[#f0b90b]':'text-[#d1d4dc] hover:bg-[#1a1f25]'}`}><Radio size={14}/>Live / Overlay</button>
      </div>
    </aside>
  )
}
