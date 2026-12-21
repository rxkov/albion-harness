import React from 'react'
import { ArrowLeft, TrendingUp, TrendingDown } from 'lucide-react'
import { api, fmt, fmtInt, ago, iconUrl } from '../lib/api'
import { Panel, Stat } from '../components/ui'
import PriceChart from '../components/PriceChart'

function ItemPage({ id, quality, setQuality, prices, history, histCity, setHistCity, rangeDays, setRangeDays, onBack }) {
  const rows = (prices?.cities||[]).filter(r=>r.sell_price_min>0 || r.buy_price_max>0)
  const asks = rows.filter(r=>r.sell_price_min>0).sort((a,b)=>a.sell_price_min-b.sell_price_min)
  const bids = rows.filter(r=>r.buy_price_max>0).sort((a,b)=>b.buy_price_max-a.buy_price_max)
  const bestSell = asks[0]
  const bestBuy = bids[0]
  const spread = (bestSell && bestBuy) ? (bestBuy.buy_price_max - bestSell.sell_price_min) : null
  const spreadPct = (bestSell && bestBuy && bestSell.sell_price_min>0) ? ((bestBuy.buy_price_max - bestSell.sell_price_min) / bestSell.sell_price_min * 100) : null
  const name = prices?.name_pt || prices?.name_en || id
  const series = history?.series || []
  const cities = series.filter(s=>s.points?.length).map(s=>s.city)
  const chartCity = cities.includes(histCity) ? histCity : (cities[0] || histCity)
  const activeSeries = series.find(s=>s.city===chartCity) || series.find(s=>s.points?.length)
  const pts = activeSeries?.points || []
  const last = pts.length ? +pts[pts.length-1].price : (bestSell?.sell_price_min || null)
  const prev = pts.length>1 ? +pts[0].price : null
  const change = (last!=null && prev!=null) ? (last-prev) : null
  const changePct = (change!=null && prev) ? (change/prev*100) : null
  const up = (change ?? 0) >= 0

  return (
    <section>
      <div className="mb-4 flex items-center gap-3">
        <button className="inline-flex items-center gap-2 px-3 py-2 rounded-md border border-[#2b3139] bg-[#1e2329] text-sm font-semibold hover:border-[#474d57]" onClick={onBack}><ArrowLeft size={15}/>Voltar</button>
        <div className="text-sm text-[#848e9c]">{t('market_item')}</div>
      </div>

      <div className="bg-[#181a20] border border-[#2b3139] rounded-lg p-4 mb-4">
        <div className="flex gap-4 items-start flex-wrap">
          <div className="w-14 h-14 rounded-lg bg-[#0b0e11] border border-[#2b3139] grid place-items-center overflow-hidden">
            <img src={iconUrl(id)} alt="" className="w-12 h-12 object-contain" onError={(e)=>{e.currentTarget.style.display='none'}}/>
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-2xl font-extrabold tracking-tight">{name}</h1>
              <span className="px-2 py-1 rounded text-[11px] font-mono font-bold bg-[#2b3139] text-[#d1d4dc]">{id}</span>
              <span className="px-2 py-1 rounded text-[11px] font-mono font-bold bg-[#1e3a2f] text-[#0ecb81]">Q{quality || prices?.quality || 1}</span>
              {String(id).includes('@') ? <span className="px-2 py-1 rounded text-[11px] font-mono font-bold bg-[#2a2235] text-[#c4a7f5]">ENCHANT @{String(id).split('@').pop()}</span> : null}
            </div>
            <div className="mt-2 flex items-center gap-2 flex-wrap">
              <span className="text-[11px] uppercase tracking-wider text-[#848e9c]">Quality</span>
              {[1,2,3,4,5].map(q => (
                <button key={q} onClick={()=>setQuality(q)} className={`px-2.5 py-1 rounded text-xs font-bold border ${(quality||1)===q?'bg-[#0ecb81] text-[#0b0e11] border-[#0ecb81]':'bg-[#0b0e11] text-[#848e9c] border-[#2b3139] hover:text-[#eaecef]'}`}>Q{q}</button>
              ))}
              <span className="text-[11px] text-[#848e9c] ml-2">Item: <span className="font-mono text-[#eaecef]">{prices?.item || id}</span></span>
            </div>
            <div className="mt-2 flex items-end gap-3 flex-wrap">
              <div className="text-3xl font-extrabold font-mono">{last!=null ? fmtInt(last) : '—'}</div>
              <div className="text-sm text-[#848e9c] pb-1">silver</div>
              {change!=null && (
                <div className={`inline-flex items-center gap-1 text-sm font-bold pb-1 ${up?'text-[#0ecb81]':'text-[#f6465d]'}`}>
                  {up ? <TrendingUp size={15}/> : <TrendingDown size={15}/>}
                  {up?'+':''}{fmtInt(change)} ({up?'+':''}{fmt(changePct)}%)
                </div>
              )}
              <div className="text-xs text-[#848e9c] pb-1">período selecionado</div>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 xl:grid-cols-6 gap-3 mt-4">
          <Stat label="Melhor ask" value={bestSell?fmtInt(bestSell.sell_price_min):'—'} sub={bestSell?.city||'—'} tone="down" />
          <Stat label="Melhor bid" value={bestBuy?fmtInt(bestBuy.buy_price_max):'—'} sub={bestBuy?.city||'—'} tone="up" />
          <Stat label="Spread" value={spread!=null?fmtInt(spread):'—'} sub={spreadPct!=null?`${fmt(spreadPct)}%`:'—'} tone={spread!=null && spread>=0 ? 'up':'down'} />
          <Stat label="Cidades c/ ask" value={fmtInt(asks.length)} sub="ordens de venda" />
          <Stat label="Cidades c/ bid" value={fmtInt(bids.length)} sub="ordens de compra" />
          <Stat label="Atualização" value={ago(prices?.fetched_at ? new Date(prices.fetched_at*1000).toISOString() : (bestSell?.sell_price_min_date || bestBuy?.buy_price_max_date))} sub={chartCity || '—'} />
        </div>
      </div>

      <div className="grid xl:grid-cols-[minmax(0,1.7fr)_minmax(340px,.9fr)] gap-4">
        <Panel title="{t('chart_price')}" right={
          <div className="flex items-center gap-2 flex-wrap">
            {[1,7,14,30].map(d => <button key={d} onClick={()=>setRangeDays(d)} className={`px-2.5 py-1 rounded text-xs font-bold border ${rangeDays===d?'bg-[#f0b90b] text-[#181a20] border-[#f0b90b]':'bg-[#0b0e11] text-[#848e9c] border-[#2b3139] hover:text-[#eaecef]'}`}>{d}D</button>)}
          </div>
        } bodyClass="p-3">
          <PriceChart series={series} focusCity={chartCity} />
          <div className="mt-3 flex items-center gap-3 text-xs text-[#848e9c] flex-wrap">
            <span className="inline-flex items-center gap-2"><span className="w-3 h-2 rounded-sm bg-[#2f3942]"></span>Volume ({chartCity})</span>
            {(series||[]).filter(s=>(s.points||[]).length).slice(0,6).map(s => <button key={s.city} onClick={()=>setHistCity(s.city)} className={`inline-flex items-center gap-2 ${chartCity===s.city?'text-[#eaecef]':'hover:text-[#eaecef]'}`}><span className="w-3 h-0.5" style={{backgroundColor:CITY_COLORS[s.city]||'#9ca3af'}}></span>{s.city}</button>)}
            <span className="ml-auto font-mono">{pts.length} pts foco</span>
          </div>
        </Panel>

        <Panel title="{t('city_book')}" right={<span className="text-xs text-[#848e9c]">ask / bid</span>} bodyClass="p-0">
          {!prices ? <div className="p-4 text-[#848e9c]">{t('loading_prices')}</div> : (
            <div className="overflow-auto max-h-[520px]">
              <table className="w-full text-sm">
                <thead className="sticky top-0 bg-[#181a20]">
                  <tr className="text-[#848e9c] text-[11px] uppercase tracking-wider border-b border-[#2b3139]">
                    <th className="text-left px-4 py-2.5 font-semibold">Cidade</th>
                    <th className="text-right px-4 py-2.5 font-semibold">Ask</th>
                    <th className="text-right px-4 py-2.5 font-semibold">Bid</th>
                    <th className="text-right px-4 py-2.5 font-semibold">Idade</th>
                  </tr>
                </thead>
                <tbody>
                  {(prices.cities||[]).map(r => {
                    const isBestAsk = bestSell && r.city===bestSell.city && r.sell_price_min===bestSell.sell_price_min
                    const isBestBid = bestBuy && r.city===bestBuy.city && r.buy_price_max===bestBuy.buy_price_max
                    return (
                      <tr key={r.city} className={`border-b border-[#1f252c] hover:bg-[#1e2329] cursor-pointer ${chartCity===r.city?'bg-[#1e2329]':''}`} onClick={()=>setHistCity(r.city)}>
                        <td className="px-4 py-2.5 font-medium">{r.city}</td>
                        <td className={`px-4 py-2.5 text-right font-mono ${r.sell_price_min>0?'text-[#f6465d]':'text-[#5e6673]'} ${isBestAsk?'font-bold':''}`}>{r.sell_price_min>0?fmtInt(r.sell_price_min):'—'}</td>
                        <td className={`px-4 py-2.5 text-right font-mono ${r.buy_price_max>0?'text-[#0ecb81]':'text-[#5e6673]'} ${isBestBid?'font-bold':''}`}>{r.buy_price_max>0?fmtInt(r.buy_price_max):'—'}</td>
                        <td className="px-4 py-2.5 text-right text-[#848e9c]">{ago(r.sell_price_min_date || r.buy_price_max_date)}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      </div>
    </section>
  )
}


export default ItemPage
