import React from 'react'
import { fmtInt } from '../lib/api'
import ItemCard from '../components/ItemCard'
import { Panel, Stat } from '../components/ui'

const CAT_LABEL = {all:'Visão geral',weapons:'Armas',armor:'Armaduras',offhand:'Mão secundária',bags:'Bolsas',capes:'Capas',resources:'Recursos',potions:'Poções',food:'Comida',mounts:'Montarias'}

export default function HomeMarketPage({ route, category, catalog, opps, goldPrice, loadingHome, onOpen }) {
  const topOpps = (opps || []).slice(0,6)
  const catLabel = CAT_LABEL[category] || 'Mercado'
  return (<>
    <div className="mb-5">
      <div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Albion West</div>
      <div className="mt-1 flex items-end justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl md:text-[32px] font-extrabold tracking-tight">{route.page==='home' ? 'Mercado' : catLabel}</h1>
          <p className="mt-1 text-sm text-[#848e9c]">Preços, spread e oportunidades por cidade. Dados AODP (cache local).</p>
        </div>
      </div>
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 mt-4">
        <Stat label="Ouro" value={goldPrice ? fmtInt(goldPrice) : '—'} sub="silver / ouro" />
        <Stat label="Itens no catálogo" value={fmtInt(catalog.total||catalog.items?.length||0)} sub="filtrados/local" />
        <Stat label="Oportunidades" value={fmtInt((opps||[]).length)} sub="rotas detectadas" />
        <Stat label="Fonte" value="AODP West" sub="atualização por cache" />
      </div>
    </div>

    {route.page==='home' && topOpps.length>0 && (
      <Panel title="Oportunidades" right={<span className="text-xs text-[#848e9c]">maior lucro líquido</span>} className="mb-5" bodyClass="p-4">
        <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
          {topOpps.map((o)=> <ItemCard key={o.item} item={o} onOpen={onOpen} subtitle={o.best_route ? `${o.best_route.buy_city} → ${o.best_route.sell_city}` : 'spread'} />)}
        </div>
      </Panel>
    )}

    <Panel title={route.page==='home' ? (category==='all'?'Explorar mercado':catLabel) : catLabel}
      right={<span className="text-xs text-[#848e9c] font-mono">{catalog.items?.length||0} itens</span>}
      bodyClass="p-4">
      {loadingHome && !catalog.items?.length ? <div className="text-[#848e9c] p-6">Carregando itens...</div> :
        (catalog.items?.length ? <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 2xl:grid-cols-6 gap-3">{catalog.items.map(it => <ItemCard key={it.unique_name} item={it} onOpen={onOpen} />)}</div>
        : <div className="text-[#848e9c] p-10 text-center">Nenhum item encontrado.</div>)}
    </Panel>
  </>)
}
