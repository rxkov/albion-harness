import React, { useEffect, useMemo, useState } from 'react'
import { ResponsiveContainer, ComposedChart, Bar, Line, XAxis, YAxis, Tooltip, CartesianGrid, ReferenceLine } from 'recharts'
import { ArrowLeft, RefreshCw, TrendingUp, TrendingDown, Activity } from 'lucide-react'
import { Topbar, Sidebar } from './components/Layout'
import ItemCard from './components/ItemCard'
import { api, fmt, fmtInt, ago, iconUrl, jstr } from './lib/api'

function useHashRoute() {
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

const CAT_LABEL = {all:'Visão geral',weapons:'Armas',armor:'Armaduras',offhand:'Mão secundária',bags:'Bolsas',capes:'Capas',resources:'Recursos',potions:'Poções',food:'Comida',mounts:'Montarias'}

function Stat({label,value,sub,tone}) {
  const color = tone==='up'?'text-[#0ecb81]':tone==='down'?'text-[#f6465d]':'text-[#eaecef]'
  return (
    <div className="bg-[#181a20] border border-[#2b3139] rounded-lg p-4 min-w-0">
      <div className="text-[11px] font-semibold uppercase tracking-wider text-[#848e9c]">{label}</div>
      <div className={`mt-2 text-[22px] leading-none font-bold font-mono ${color}`}>{value}</div>
      {sub ? <div className="mt-2 text-xs text-[#848e9c] truncate">{sub}</div> : null}
    </div>
  )
}

function Panel({title,right,children,className='',bodyClass='p-4'}) {
  return (
    <div className={`bg-[#181a20] border border-[#2b3139] rounded-lg ${className}`}>
      {(title||right) && <div className="px-4 py-3 border-b border-[#2b3139] flex items-center justify-between gap-3">
        <div className="text-sm font-bold text-[#eaecef]">{title}</div>{right}
      </div>}
      <div className={bodyClass}>{children}</div>
    </div>
  )
}

function fmtTime(t) {
  if (!t) return '—'
  const d = new Date(String(t).replace(' ','T') + 'Z')
  if (Number.isNaN(d.getTime())) return String(t).slice(5,16).replace('T',' ')
  return d.toLocaleDateString('pt-BR',{day:'2-digit',month:'2-digit'}) + ' ' + d.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'})
}
function fmtAxis(v) {
  const n = +v; if (!Number.isFinite(n)) return ''
  if (Math.abs(n)>=1000000) return (n/1000000).toFixed(1)+'M'
  if (Math.abs(n)>=1000) return (n/1000).toFixed(1)+'k'
  return String(Math.round(n))
}

const CITY_COLORS = { 'Caerleon':'#f0b90b','Bridgewatch':'#f59e0b','Martlock':'#3b82f6','Fort Sterling':'#e5e7eb','Thetford':'#a78bfa','Lymhurst':'#0ecb81','Brecilien':'#ec4899','Black Market':'#f6465d' }
const PICK_CITIES = ['Caerleon','Lymhurst','Bridgewatch','Martlock','Thetford','Fort Sterling','Black Market','Brecilien']
function PriceChart({ series, focusCity }) {
  const active = (series||[]).filter(s => (s.points||[]).length)
  const picked = active.filter(s => PICK_CITIES.includes(s.city))
  const base = (picked.length?picked:active).slice(0,6)
  const rows = new Map()
  for (const s of base) {
    for (const p of (s.points||[])) {
      const tms = Date.parse(String(p.t||'').replace(' ','T')+'Z')
      if (!tms) continue
      const r = rows.get(tms) || { tms }
      r[s.city] = +p.price || 0
      r[`${s.city}__vol`] = +p.count || 0
      rows.set(tms, r)
    }
  }
  const data = Array.from(rows.values()).sort((a,b)=>a.tms-b.tms)
  if (!data.length) return <div className="h-[460px] grid place-items-center text-[#848e9c] bg-[#0b0e11] rounded-md border border-[#2b3139]">{t('no_history')}</div>
  const vals = data.flatMap(r => base.map(s=>r[s.city]).filter(v=>typeof v==='number' && v>0))
  const min = Math.min(...vals), max = Math.max(...vals), pad=Math.max((max-min)*0.08,1)
  const main = base.find(s=>s.city===focusCity) || base[0]
  const last = data[data.length-1]?.[main?.city]
  return (
    <div className="h-[460px] bg-[#0b0e11] rounded-md border border-[#2b3139] p-2">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={data} margin={{top:12,right:18,left:0,bottom:0}}>
          <CartesianGrid stroke="#1f252d" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="tms" tickFormatter={(v)=>{const d=new Date(v); return `${String(d.getUTCDate()).padStart(2,'0')}/${String(d.getUTCMonth()+1).padStart(2,'0')} ${String(d.getUTCHours()).padStart(2,'0')}h`}} tick={{fill:'#848e9c',fontSize:11}} axisLine={{stroke:'#2b3139'}} tickLine={false} minTickGap={50} />
          <YAxis yAxisId="price" domain={[Math.floor(min-pad), Math.ceil(max+pad)]} tickFormatter={fmtAxis} tick={{fill:'#848e9c',fontSize:11}} axisLine={false} tickLine={false} width={72} orientation="right" />
          <YAxis yAxisId="vol" orientation="left" hide domain={[0,(m)=>Math.max(m*4,1)]} />
          <Tooltip cursor={{stroke:'#474d57', strokeDasharray:'4 4'}} contentStyle={{background:'#1e2329',border:'1px solid #474d57',borderRadius:8,color:'#eaecef',fontSize:12}} labelFormatter={(v)=>fmtTime(new Date(v).toISOString())} formatter={(value,name)=>[fmtInt(value), String(name).replace('__vol',' vol')]} />
          {main ? <Bar yAxisId="vol" dataKey={`${main.city}__vol`} fill="#2f3942" radius={[2,2,0,0]} isAnimationActive={false} /> : null}
          {base.map(s => <Line key={s.city} yAxisId="price" type="monotone" dataKey={s.city} stroke={CITY_COLORS[s.city]||'#9ca3af'} strokeWidth={s.city===main?.city?2.4:1.4} dot={false} activeDot={{r:3}} isAnimationActive={false} connectNulls />)}
          {last!=null ? <ReferenceLine yAxisId="price" y={last} stroke={CITY_COLORS[main?.city]||'#f0b90b'} strokeDasharray="4 4" strokeOpacity="0.35" /> : null}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  )
}

function useApi(getter, deps) {
  const [state, setState] = useState({loading:true,data:null,error:''})
  useEffect(()=>{ let on=true; setState(s=>({...s,loading:true,error:''})); Promise.resolve().then(getter).then(d=>on&&setState({loading:false,data:d,error:''})).catch(e=>on&&setState({loading:false,data:null,error:String(e.message||e)})); return ()=>{on=false} }, deps) // eslint-disable-line
  return state
}

export default function App() {
  const { t } = useI18n()
  const [route, nav] = useHashRoute()
  const [q, setQ] = useState('')
  const [category, setCategory] = useState('all')
  const [catalog, setCatalog] = useState({items:[],counts:{},total:0})
  const [opps, setOpps] = useState([])
  const [gold, setGold] = useState(null)
  const [loadingHome, setLoadingHome] = useState(true)
  const [prices, setPrices] = useState(null)
  const [history, setHistory] = useState(null)
  const [histCity, setHistCity] = useState('Caerleon')
  const [rangeDays, setRangeDays] = useState(7)
  const [quality, setQuality] = useState(1)
  const [error, setError] = useState('')

  const loadCatalog = async (cat=category, query='') => {
    const p = new URLSearchParams()
    if (cat && cat!=='all') p.set('category', cat)
    if (query) p.set('q', query)
    p.set('enchant','0'); p.set('limit','120')
    setCatalog(await api('/api/catalog?'+p.toString()))
  }

  useEffect(()=>{ (async()=>{
    try {
      setLoadingHome(true)
      const [cat, op, g] = await Promise.all([
        api('/api/catalog?enchant=0&limit=120'),
        api('/api/opportunities?limit=8').catch(()=>({items:[]})),
        api('/api/gold').catch(()=>null),
      ])
      setCatalog(cat); setOpps(op.items||[]); setGold(g)
    } catch(e){ setError(String(e.message||e)) } finally { setLoadingHome(false) }
  })() },[])

  useEffect(()=>{ if(route.page==='home' || route.page==='market') loadCatalog(category,'').catch(e=>setError(String(e.message||e))) },[category])

  useEffect(()=>{ if (route.page==='item' && route.quality) setQuality(route.quality) }, [route.page, route.item, route.quality])

  useEffect(()=>{ (async()=>{
    if (route.page!=='item' || !route.item) return
    setPrices(null); setHistory(null); setError('')
    const name = route.item
    try {
      const scale = rangeDays<=1?1:rangeDays<=7?6:24
      const [pr, hi] = await Promise.all([
        api('/api/prices?item='+encodeURIComponent(name)+'&quality='+encodeURIComponent(String(quality))),
        api('/api/history?item='+encodeURIComponent(name)+'&time_scale='+scale+'&quality='+encodeURIComponent(String(quality))).catch(()=>({series:[]})),
      ])
      setPrices(pr); setHistory(hi)
      const withPts = (hi.series||[]).find(s=>s.points?.length); if (withPts) setHistCity(withPts.city)
    } catch(e){ setError(String(e.message||e)) }
  })() },[route.page, route.item, rangeDays, quality])

  const onOpen = (id) => nav('item', id, quality || 1)
  const onSearch = async (query) => {
    const qq=(query||'').trim(); setQ(qq); nav('market');
    try {
      const p=new URLSearchParams(); if(category!=='all') p.set('category',category); if(qq) p.set('q',qq); p.set('limit','120');
      setCatalog(await api('/api/catalog?'+p.toString()))
    } catch(e){ setError(String(e.message||e)) }
  }

  const goldPrice = gold?.latest?.price ?? (gold?.points?.length ? gold.points[gold.points.length-1].price : null)
  const topOpps = opps.slice(0,6)
  const catLabel = CAT_LABEL[category] || 'Mercado'
  const page = route.page==='item' ? 'market' : route.page

  return (
    <div className="min-h-screen bg-[#0b0e11] text-[#eaecef]">
      <Topbar page={page} onNav={(p)=>nav(p)} q={q} setQ={setQ} onSearch={onSearch} />
      <div className="flex">
        <Sidebar category={category} setCategory={(c)=>{setCategory(c); nav('market')}} counts={catalog.counts} page={page} onNav={(p)=>nav(p)} />
        <main className="flex-1 min-w-0 px-4 md:px-6 py-5 max-w-[1760px]">
          {error ? <div className="mb-4 bg-[#2b1215] border border-[#f6465d]/30 text-[#ff8b98] rounded-lg px-4 py-3 text-sm">{error}</div> : null}

          {(route.page==='home' || route.page==='market') && (<>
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
                <Stat label="{t('opportunities')}" value={fmtInt(opps.length)} sub="rotas detectadas" />
                <Stat label="Fonte" value="AODP West" sub="atualização por cache" />
              </div>
            </div>

            {route.page==='home' && topOpps.length>0 && (
              <Panel title="{t('opportunities')}" right={<span className="text-xs text-[#848e9c]">{t('best_net_profit')}</span>} className="mb-5" bodyClass="p-4">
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
                : <div className="text-[#848e9c] p-10 text-center">{t('no_items')}</div>)}
            </Panel>
          </>)}

          {route.page==='tools' && <ToolsPage goldPrice={goldPrice} />}
          {route.page==='live' && <LivePage />}
          {route.page==='item' && <ItemPage id={route.item} quality={quality} setQuality={(q)=>{ setQuality(q); nav('item', route.item, q) }} prices={prices} history={history} histCity={histCity} setHistCity={setHistCity} rangeDays={rangeDays} setRangeDays={setRangeDays} onBack={()=>nav('market')} />}
        </main>
      </div>
    </div>
  )
}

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

function Field({label,children}){ return <label className="block"><div className="text-[11px] font-semibold uppercase tracking-wider text-[#848e9c] mb-2">{label}</div>{children}</label> }
function Inp(props){ return <input {...props} className={"w-full bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2 text-sm outline-none focus:border-[#f0b90b]/60 "+(props.className||'')} /> }
function Btn({children,className='',...props}){ return <button {...props} className={"px-3 py-2 rounded-md bg-[#f0b90b] text-[#181a20] text-sm font-bold hover:brightness-105 disabled:opacity-50 "+className}>{children}</button> }
function GhostBtn({children,className='',...props}){ return <button {...props} className={"px-3 py-2 rounded-md border border-[#2b3139] bg-[#1e2329] text-sm font-semibold hover:border-[#474d57] "+className}>{children}</button> }
function Result({value}) {
  if (value == null) return <div className="mt-3 text-sm text-[#5e6673]">Sem resultado ainda.</div>
  if (typeof value === 'string') return <div className="mt-3 text-sm text-[#eaecef] whitespace-pre-wrap">{value}</div>
  const entries = Object.entries(value)
  return <div className="mt-3 grid sm:grid-cols-2 gap-2">
    {entries.map(([k,v]) => (
      <div key={k} className="bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2">
        <div className="text-[10px] uppercase tracking-wider text-[#848e9c]">{k.replace(/_/g,' ')}</div>
        <div className="mt-1 text-sm font-mono text-[#eaecef]">{typeof v === 'number' ? fmt(v) : (v==null?'—':String(v))}</div>
      </div>
    ))}
  </div>
}

function LivePage() {
  const [state, setState] = useState(null)
  const [err, setErr] = useState('')
  const load = async () => { try { setState(await api('/api/overlay/state')); setErr('') } catch(e){ setErr(String(e.message||e)) } }
  useEffect(()=>{ load(); const t=setInterval(load, 2000); return ()=>clearInterval(t) },[])
  const s = state || {}
  return (
    <section>
      <div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Sistema</div>
      <h1 className="mt-1 text-2xl md:text-[32px] font-extrabold tracking-tight">{t('live_overlay')}</h1>
      <p className="mt-1 text-sm text-[#848e9c]">{t('live_sub')}</p>
      {err ? <div className="mt-4 bg-[#2b1215] border border-[#f6465d]/30 text-[#ff8b98] rounded-lg px-4 py-3 text-sm">{err}</div> : null}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 mt-4">
        <Stat label="Status" value={s.status || '—'} sub={s.age!=null ? `há ${Math.round(s.age)}s` : '—'} />
        <Stat label="Cidade" value={s.city || '—'} sub="detectada" />
        <Stat label="Item" value={s.item || '—'} sub="detectado" />
        <Stat label="Linhas OCR" value={fmtInt((s.lines||[]).length)} sub="última captura" />
      </div>
      <div className="grid xl:grid-cols-2 gap-4 mt-4">
        <Panel title="Estado atual" right={<GhostBtn onClick={load}><RefreshCw size={14} className="inline mr-1"/>Atualizar</GhostBtn>}>
          <div className="grid sm:grid-cols-2 gap-2">
            {[
              ['player', s.player_name || s.player || '—'],
              ['guilda', s.guild || '—'],
              ['mapa', s.map || s.zone || '—'],
              ['UI aberta', s.open_ui || s.ui || '—'],
              ['IP', s.ip || '—'],
              ['loot', s.loot_value || '—'],
            ].map(([k,v])=> (
              <div key={k} className="bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2">
                <div className="text-[10px] uppercase tracking-wider text-[#848e9c]">{k}</div>
                <div className="mt-1 text-sm font-mono text-[#eaecef]">{String(v||'—')}</div>
              </div>
            ))}
          </div>
          {s.advice ? <div className="mt-3 p-3 rounded-md bg-[#0ecb81]/8 border border-[#0ecb81]/20 text-sm text-[#d7f7ea]"><span className="font-bold text-[#0ecb81]">Advice: </span>{s.advice}</div> : null}
        </Panel>
        <Panel title="OCR (últimas linhas)">
          <div className="max-h-[360px] overflow-auto space-y-1 font-mono text-xs">
            {(s.lines||[]).slice(0,60).map((l,i)=>{
              const text = typeof l === 'string' ? l : (l.text || l.line || '')
              return <div key={i} className="px-2 py-1.5 rounded bg-[#0b0e11] border border-[#1f252c] text-[#cfd6de]">{text || '—'}</div>
            })}
            {!(s.lines||[]).length ? <div className="text-[#848e9c]">Sem linhas ainda.</div> : null}
          </div>
        </Panel>
      </div>
    </section>
  )
}

function ToolsPage({ goldPrice, onOpenItem }) {
  const [form, setForm] = useState({buy:10000,sell:12000,tax:6.5,setup:2.5})
  const [res, setRes] = useState(null)
  const [gold, setGold] = useState(null)
  const [marketItem, setMarketItem] = useState('T4_BAG')
  const [market, setMarket] = useState(null)
  const [watch, setWatch] = useState([])
  const [wItem, setWItem] = useState('T4_BAG')
  const [wCity, setWCity] = useState('Lymhurst')
  const [wKind, setWKind] = useState('sell_below')
  const [wThr, setWThr] = useState(1000)
  const [busy, setBusy] = useState('')
  const [chatMsg, setChatMsg] = useState('')
  const [chatRes, setChatRes] = useState(null)
  const [playerName, setPlayerName] = useState('')
  const [player, setPlayer] = useState(null)
  const [alerts, setAlerts] = useState(null)
  const loadAlerts = async ()=>{ setBusy('alerts'); try{ setAlerts(await api('/api/alerts')) } catch(e){ setAlerts({error:String(e.message||e)}) } finally { setBusy('') } }
  const loadPlayer = async ()=>{ if(!playerName.trim()) return; setBusy('player'); try{ setPlayer(await api('/api/player?name='+encodeURIComponent(playerName))) } catch(e){ setPlayer({error:String(e.message||e)}) } finally { setBusy('') } }
  const sendChat = async ()=>{ if(!chatMsg.trim()) return; setBusy('chat'); try{ setChatRes(await api('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:jstr({message:chatMsg, thread:'tools', context:{item:marketItem, city:wCity}})})) } catch(e){ setChatRes({error:String(e.message||e)}) } finally { setBusy('') } }

  const runFlip = async () => { setBusy('flip'); try { setRes(await api(`/api/calc?kind=flip&buy=${form.buy}&sell=${form.sell}&tax=${form.tax}&setup=${form.setup}`)) } catch(e){ setRes({error:String(e.message||e)}) } finally { setBusy('') } }
  const loadGold = async () => { setBusy('gold'); try { setGold(await api('/api/gold')) } catch(e){ setGold({error:String(e.message||e)}) } finally { setBusy('') } }
  const loadMarket = async () => { setBusy('market'); try { setMarket(await api(`/api/market/top?item=${encodeURIComponent(marketItem)}`)) } catch(e){ setMarket({error:String(e.message||e)}) } finally { setBusy('') } }
  const loadWatch = async () => { try { const d=await api('/api/watchlist'); setWatch(d.items||[]) } catch(e){} }
  const addWatch = async () => {
    setBusy('watch')
    try {
      const body = `{"item":"${String(wItem).replace(/"/g,'')}",`+
        `"city":"${String(wCity).replace(/"/g,'')}",`+
        `"kind":"${String(wKind).replace(/"/g,'')}",`+
        `"threshold":${Number(wThr)||0}}`
      await api('/api/watchlist', {method:'POST', headers:{'Content-Type':'application/json'}, body})
      await loadWatch()
    } catch(e){ setErrorSafe(setRes, e) } finally { setBusy('') }
  }
  const delWatch = async (name) => { try { await api(`/api/watchlist?item=${encodeURIComponent(name)}`, {method:'DELETE'}); await loadWatch() } catch(e){} }
  useEffect(()=>{ loadWatch(); loadGold(); loadAlerts() },[])
  const num = (k) => (e)=>setForm({...form,[k]:+e.target.value||0})
  const profit = res?.result?.profit ?? res?.profit
  const goldPts = (gold?.points||[]).slice(-8).reverse()

  return (
    <section>
      <div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Ferramentas</div>
      <h1 className="mt-1 text-2xl md:text-[32px] font-extrabold tracking-tight">{t('tools_title')}</h1>
      <p className="mt-1 text-sm text-[#848e9c]">Calculadora, ouro, top de mercado e watchlist. Tudo no mesmo sistema.</p>
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 mt-4">
        <Stat label="Ouro" value={goldPrice?fmtInt(goldPrice):'—'} sub="silver / ouro" />
        <Stat label="Taxa" value={`${form.tax}%`} sub="order tax" />
        <Stat label="Setup" value={`${form.setup}%`} sub="setup fee" />
        <Stat label="Modo" value="Local" sub="cálculo no harness" />
      </div>

      <div className="grid xl:grid-cols-2 gap-4 mt-4">
        <Panel title="Calculadora de flip" right={<span className="text-xs text-[#848e9c]">lucro líquido</span>}>
          <div className="grid sm:grid-cols-2 gap-3">
            <Field label="Preço de compra"><Inp value={form.buy} onChange={num('buy')} type="number" /></Field>
            <Field label="Preço de venda"><Inp value={form.sell} onChange={num('sell')} type="number" /></Field>
            <Field label="Taxa %"><Inp value={form.tax} onChange={num('tax')} type="number" step="0.1" /></Field>
            <Field label="Setup %"><Inp value={form.setup} onChange={num('setup')} type="number" step="0.1" /></Field>
          </div>
          <div className="mt-3 flex items-center gap-3"><Btn onClick={runFlip} disabled={busy==='flip'}>{busy==='flip'?'Calculando...':'Calcular'}</Btn>
            {res && !res.error ? <span className={`text-sm font-bold font-mono ${profit>=0?'text-[#0ecb81]':'text-[#f6465d]'}`}>Lucro: {fmtInt(profit)}</span> : null}
          </div>
          {res?.error ? <div className="mt-3 text-sm text-[#f6465d]">{res.error}</div> : <Result value={res?.result || null} />}
        </Panel>

        <Panel title="Ouro (AODP)" right={<GhostBtn onClick={loadGold} disabled={busy==='gold'}>{busy==='gold'?'...':'Carregar'}</GhostBtn>}>
          {gold?.error ? <div className="text-sm text-[#f6465d]">{gold.error}</div> : null}
          {gold?.latest ? <div className="mb-3 text-2xl font-extrabold font-mono">{fmtInt(gold.latest.price)} <span className="text-sm text-[#848e9c] font-sans">silver</span></div> : <div className="text-sm text-[#848e9c] mb-3">Carregue para ver histórico.</div>}
          <div className="space-y-1">
            {goldPts.map((p,i)=> (
              <div key={i} className="flex items-center justify-between text-sm px-3 py-2 rounded bg-[#0b0e11] border border-[#1f252c]">
                <span className="text-[#848e9c]">{fmtTime(p.t || p.time)}</span>
                <span className="font-mono text-[#eaecef]">{fmtInt(p.price)}</span>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Top mercado por item" right={<GhostBtn onClick={loadMarket} disabled={busy==='market'}>{busy==='market'?'...':'Buscar'}</GhostBtn>}>
          <div className="flex gap-2">
            <Inp value={marketItem} onChange={e=>setMarketItem(e.target.value.toUpperCase())} placeholder="T4_BAG" />
            <GhostBtn onClick={()=>onOpenItem(marketItem)}>Abrir item</GhostBtn>
          </div>
          {market?.error ? <div className="mt-3 text-sm text-[#f6465d]">{market.error}</div> : null}
          {market ? (
            <div className="grid sm:grid-cols-2 gap-3 mt-3">
              <div>
                <div className="text-[11px] uppercase tracking-wider text-[#848e9c] mb-2">Menores asks</div>
                <div className="space-y-1">{(market.best_sells||[]).slice(0,5).map((r,i)=>(<div key={i} className="flex justify-between px-3 py-2 rounded bg-[#0b0e11] border border-[#1f252c] text-sm"><span>{r.city}</span><span className="font-mono text-[#f6465d]">{fmtInt(r.sell_price_min)}</span></div>))}</div>
              </div>
              <div>
                <div className="text-[11px] uppercase tracking-wider text-[#848e9c] mb-2">Maiores bids</div>
                <div className="space-y-1">{(market.best_buys||[]).slice(0,5).map((r,i)=>(<div key={i} className="flex justify-between px-3 py-2 rounded bg-[#0b0e11] border border-[#1f252c] text-sm"><span>{r.city}</span><span className="font-mono text-[#0ecb81]">{fmtInt(r.buy_price_max)}</span></div>))}</div>
              </div>
            </div>
          ) : <div className="mt-3 text-sm text-[#848e9c]">Busque um item para ver melhores ordens.</div>}
        </Panel>

        <Panel title="Watchlist" right={<GhostBtn onClick={loadWatch}>Atualizar</GhostBtn>}>
          <div className="grid sm:grid-cols-2 gap-2">
            <Field label="Item"><Inp value={wItem} onChange={e=>setWItem(e.target.value.toUpperCase())} /></Field>
            <Field label="Cidade"><Inp value={wCity} onChange={e=>setWCity(e.target.value)} /></Field>
            <Field label="Tipo">
              <select value={wKind} onChange={e=>setWKind(e.target.value)} className="w-full bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2 text-sm">
                <option value="sell_below">sell_below</option>
                <option value="buy_above">buy_above</option>
              </select>
            </Field>
            <Field label="Preço alvo"><Inp value={wThr} onChange={e=>setWThr(e.target.value)} type="number" /></Field>
          </div>
          <div className="mt-3"><Btn onClick={addWatch} disabled={busy==='watch'}>Adicionar</Btn></div>
          <div className="mt-3 space-y-1">
            {watch.map((w,i)=>(
              <div key={i} className="flex items-center justify-between gap-2 px-3 py-2 rounded bg-[#0b0e11] border border-[#1f252c] text-sm">
                <div className="min-w-0"><span className="font-mono text-[#eaecef]">{w.item}</span> <span className="text-[#848e9c]">{w.city} · {w.kind} · {fmtInt(w.threshold)}</span></div>
                <button onClick={()=>delWatch(w.item)} className="text-[#848e9c] hover:text-[#f6465d] text-xs">remover</button>
              </div>
            ))}
            {!watch.length ? <div className="text-sm text-[#848e9c]">Nenhum alerta salvo.</div> : null}
          </div>
        </Panel>

        <Panel title="{t('alerts')}" right={<GhostBtn onClick={loadAlerts} disabled={busy==='alerts'}>{busy==='alerts'?'...':'Verificar'}</GhostBtn>}>
          {alerts?.error ? <div className="text-sm text-[#f6465d]">{alerts.error}</div> : null}
          <div className="space-y-1">
            {(alerts?.alerts||[]).slice(0,12).map((a,i)=>(
              <div key={i} className="px-3 py-2 rounded bg-[#0b0e11] border border-[#1f252c] text-sm">
                <div className="font-mono text-[#eaecef]">{a.item} <span className="text-[#848e9c] font-sans">· {a.city}</span></div>
                <div className="text-[#848e9c]">{a.kind} alvo {fmtInt(a.threshold)} · atual {fmtInt(a.price||a.current||0)}</div>
              </div>
            ))}
            {alerts && !(alerts.alerts||[]).length && !alerts.error ? <div className="text-sm text-[#848e9c]">Nenhum alerta disparado.</div> : null}
            {!alerts ? <div className="text-sm text-[#848e9c]">Clique em verificar.</div> : null}
          </div>
        </Panel>

        <Panel title="{t('player_intel')}" right={<span className="text-xs text-[#848e9c]">/api/player</span>}>
          <div className="grid gap-2">
            <Field label="Nome do jogador"><Inp value={playerName} onChange={e=>setPlayerName(e.target.value)} placeholder="Nome no Albion" /></Field>
            <div className="flex gap-2"><Btn onClick={loadPlayer} disabled={busy==='player'}>{busy==='player'?'...':'Consultar intel'}</Btn><GhostBtn onClick={()=>setPlayer(null)}>Limpar</GhostBtn></div>
            {player?.error && <div className="text-sm text-[#f6465d]">{player.error}</div>}
            {player && !player.error && (
              <div className="grid sm:grid-cols-2 gap-2 mt-1">
                {Object.entries(player).map(([k,v]) => {
                  if (v && typeof v === 'object' && !Array.isArray(v)) {
                    return <div key={k} className="sm:col-span-2 bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2">
                      <div className="text-[10px] uppercase tracking-wider text-[#f0b90b] mb-2">{String(k).replace(/_/g,' ')}</div>
                      <div className="grid sm:grid-cols-2 gap-2">{Object.entries(v).map(([kk,vv])=>(
                        <div key={kk}><div className="text-[10px] uppercase tracking-wider text-[#848e9c]">{String(kk).replace(/_/g,' ')}</div><div className="text-sm font-mono text-[#eaecef] break-words">{Array.isArray(vv)?vv.join(', '):(vv==null?'—':String(vv))}</div></div>
                      ))}</div>
                    </div>
                  }
                  return <div key={k} className="bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2">
                    <div className="text-[10px] uppercase tracking-wider text-[#848e9c]">{String(k).replace(/_/g,' ')}</div>
                    <div className="text-sm font-mono text-[#eaecef] break-words">{Array.isArray(v)?v.join(', '):(v==null?'—':String(v))}</div>
                  </div>
                })}
              </div>
            )}
          </div>
        </Panel>

        <Panel title="{t('chat_assistant')}" right={<span className="text-xs text-[#848e9c]">/api/chat</span>}>
          <div className="grid gap-2">
            <Field label="Pergunta"><Inp value={chatMsg} onChange={e=>setChatMsg(e.target.value)} placeholder="Ex: onde vender T4_BAG agora? como funciona farming?" /></Field>
            <div className="flex gap-2"><Btn onClick={sendChat} disabled={busy==='chat'}>{busy==='chat'?'...':'Enviar'}</Btn><GhostBtn onClick={()=>setChatRes(null)}>Limpar</GhostBtn></div>
            {chatRes?.error ? <div className="text-sm text-[#f6465d]">{chatRes.error}</div> : chatRes?.answer ? <div className="p-3 rounded-md bg-[#0b0e11] border border-[#2b3139] text-sm whitespace-pre-wrap">{chatRes.answer}</div> : <div className="text-sm text-[#848e9c]">Pergunte sobre preço, rota, flip, black market, farming, crafting, transporte.</div>}
          </div>
        </Panel>
      </div>
    </section>
  )
}
function setErrorSafe(setter, e){ setter({error:String(e.message||e)}) }
