import React, { useEffect, useState } from 'react'
import { Topbar, Sidebar } from './components/Layout'
import ItemCard from './components/ItemCard'
import { api, fmt, fmtInt, ago, iconUrl } from './lib/api'

function useHashRoute() {
  const read = () => {
    const h = (location.hash || '').replace(/^#/, '')
    const path = h || location.pathname || '/'
    if (path.startsWith('/item/')) return { page: 'item', item: decodeURIComponent(path.slice(6)) }
    if (path.startsWith('/tools')) return { page: 'tools' }
    if (path.startsWith('/market')) return { page: 'market' }
    return { page: 'home' }
  }
  const [r, setR] = useState(read)
  useEffect(() => {
    const fn = () => setR(read());
    window.addEventListener('hashchange', fn);
    window.addEventListener('popstate', fn);
    return () => { window.removeEventListener('hashchange', fn); window.removeEventListener('popstate', fn); }
  }, [])
  const nav = (page, item) => {
    const next = page==='item' ? `#/item/${encodeURIComponent(item)}` : (page==='home' ? '#/' : `#/${page}`)
    if (location.hash !== next) location.hash = next
    else setR(read())
  }
  return [r, nav]
}

function Kpi({k,v,s,cls=''}) {
  return <div className="bg-panel border border-line rounded-xl p-4">
    <div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">{k}</div>
    <div className={`mt-2 text-2xl font-extrabold font-mono ${cls}`}>{v}</div>
    {s ? <div className="mt-1.5 text-xs text-[#848e9c]">{s}</div> : null}
  </div>
}

function PriceChart({ series, city }) {
  const s = (series||[]).find(x=>x.city===city) || (series||[]).find(x=>x.points?.length) || null
  const pts = s?.points || []
  if (!pts.length) return <div className="h-[320px] rounded-xl border border-[#23282f] bg-[#0b0e11] grid place-items-center text-[#848e9c]">Sem histórico de vendas para este item.</div>
  const W=900,H=320,pad={l:16,r:58,t:14,b:24}, cw=W-pad.l-pad.r, ch=H-pad.t-pad.b
  const xs = pts.map(p=>Date.parse(String(p.t||'').replace(' ','T')+'Z'))
  const ys = pts.map(p=>+p.price||0)
  const minX=Math.min(...xs), maxX=Math.max(...xs)||minX+1
  let minY=Math.min(...ys), maxY=Math.max(...ys)
  if (minY===maxY){minY-=1;maxY+=1}
  const yPad=(maxY-minY)*0.12; minY-=yPad; maxY+=yPad; if (Math.min(...ys)>=0) minY=Math.max(0,minY)
  const X=t=>pad.l+((t-minX)/(maxX-minX||1))*cw
  const Y=v=>pad.t+(1-((v-minY)/(maxY-minY||1)))*ch
  const coords = pts.map((p,i)=>[X(xs[i]),Y(ys[i])])
  const line = coords.map((c,i)=>`${i?'L':'M'}${c[0].toFixed(1)} ${c[1].toFixed(1)}`).join(' ')
  const area = `${line} L ${coords.at(-1)[0].toFixed(1)} ${(pad.t+ch).toFixed(1)} L ${coords[0][0].toFixed(1)} ${(pad.t+ch).toFixed(1)} Z`
  const up = ys.at(-1) >= ys[0]
  const color = up ? '#0ecb81' : '#f6465d'
  return <div className="h-[320px] rounded-xl border border-[#23282f] bg-[#0b0e11] overflow-hidden">
    <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="w-full h-full block">
      <defs><linearGradient id="ga" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={color} stopOpacity=".28"/><stop offset="100%" stopColor={color} stopOpacity="0"/></linearGradient></defs>
      {[0,1,2,3,4].map(i=>{ const val=minY+((maxY-minY)*i/4); const y=Y(val); return <g key={i}><line x1={pad.l} x2={pad.l+cw} y1={y} y2={y} stroke="#23282f"/><text x={W-6} y={y+4} fill="#848e9c" fontSize="10" textAnchor="end" fontFamily="ui-monospace,monospace">{fmtInt(val)}</text></g> })}
      <path d={area} fill="url(#ga)" />
      <path d={line} fill="none" stroke={color} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
      {coords.length ? <circle cx={coords.at(-1)[0]} cy={coords.at(-1)[1]} r="3.5" fill={color} /> : null}
    </svg>
  </div>
}

export default function App() {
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

  useEffect(()=>{ if(route.page==='home' || route.page==='market') loadCatalog(category,'').catch(()=>{}) },[category])

  useEffect(()=>{ (async()=>{
    if (route.page!=='item' || !route.item) return
    setPrices(null); setHistory(null); setError('')
    const name = route.item
    try {
      const [pr, hi] = await Promise.all([
        api('/api/prices?item='+encodeURIComponent(name)+'&quality=1'),
        api('/api/history?item='+encodeURIComponent(name)+'&time_scale=6').catch(()=>({series:[]})),
      ])
      setPrices(pr); setHistory(hi)
      const withPts = (hi.series||[]).find(s=>s.points?.length); if (withPts) setHistCity(withPts.city)
    } catch(e){ setError(String(e.message||e)) }
  })() },[route.page, route.item])

  const onOpen = (id) => nav('item', id)
  const onSearch = async (query) => {
    const qq=(query||'').trim(); setQ(qq); nav('market');
    try {
      const p=new URLSearchParams(); if(category!=='all') p.set('category',category); if(qq) p.set('q',qq); p.set('limit','120');
      setCatalog(await api('/api/catalog?'+p.toString()))
    } catch(e){ setError(String(e.message||e)) }
  }

  const goldPrice = gold?.latest?.price ?? (gold?.points?.length ? gold.points[gold.points.length-1].price : null)
  const topOpps = opps.slice(0,6)
  const catLabel = {all:'Destaques',weapons:'Armas',armor:'Armaduras',offhand:'Mão secundária',bags:'Bolsas',capes:'Capas',resources:'Recursos',potions:'Poções',food:'Comida',mounts:'Montarias'}[category]||'Mercado'

  return <div className="min-h-screen bg-bg text-[#eaecef]">
    <Topbar page={route.page==='item'?'market':route.page} onNav={(p)=>nav(p)} q={q} setQ={setQ} onSearch={onSearch} />
    <div className="flex">
      <Sidebar category={category} setCategory={(c)=>{setCategory(c); if(route.page==='item') nav('market')}} counts={catalog.counts} />
      <main className="flex-1 min-w-0 px-4 md:px-7 py-6 max-w-[1680px]">
        {error ? <div className="mb-4 bg-panel border border-line rounded-xl p-4 text-[#f6465d]">Erro: {error}</div> : null}

        {(route.page==='home' || route.page==='market') && (<>
          <section className="pb-2">
            <div className="text-gold text-xs font-bold uppercase tracking-wider">Albion West · Mercado</div>
            <h1 className="mt-2 text-3xl md:text-5xl font-extrabold tracking-tight">{route.page==='home' ? 'Preços e oportunidades' : catLabel}</h1>
            <p className="mt-2 text-[#848e9c] max-w-3xl">Acompanhe preços por cidade, spread e oportunidades de flip. Clique em um item para abrir o detalhe.</p>
            <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 mt-5">
              <Kpi k="Ouro" v={goldPrice ? fmtInt(goldPrice) : '—'} s="preço atual (silver)" />
              <Kpi k="Itens" v={fmtInt(catalog.total||catalog.items?.length||0)} s="no catálogo local" />
              <Kpi k="Oportunidades" v={fmtInt(opps.length)} s="rotas encontradas" />
              <Kpi k="Fonte" v="AODP" s="cache local / west" />
            </div>
          </section>

          {route.page==='home' && topOpps.length>0 && (
            <section className="mt-7">
              <div className="flex items-end justify-between gap-4 mb-3">
                <div><h2 className="text-2xl font-extrabold">Oportunidades agora</h2><p className="text-sm text-[#848e9c] mt-1">Maior lucro líquido estimado entre cidades.</p></div>
              </div>
              <div className="grid grid-flow-col auto-cols-[220px] gap-3 overflow-auto pb-2">
                {topOpps.map((o)=> <ItemCard key={o.item} item={o} onOpen={onOpen} subtitle={o.best_route ? `${o.best_route.buy_city} → ${o.best_route.sell_city}` : 'spread'} />)}
              </div>
            </section>
          )}

          <section className="mt-7">
            <div className="flex items-end justify-between gap-4 mb-3">
              <div>
                <h2 className="text-2xl font-extrabold">{route.page==='home' ? (category==='all'?'Explorar mercado':catLabel) : catLabel}</h2>
                <p className="text-sm text-[#848e9c] mt-1">{catalog.items?.length||0} itens {q?`para "${q}"`:''}</p>
              </div>
            </div>
            {loadingHome && !catalog.items?.length ? <div className="text-[#848e9c] p-4">Carregando itens...</div> :
              (catalog.items?.length ? <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 2xl:grid-cols-6 gap-3">{catalog.items.map(it => <ItemCard key={it.unique_name} item={it} onOpen={onOpen} />)}</div>
              : <div className="bg-panel border border-line rounded-xl p-10 text-center text-[#848e9c]">Nenhum item encontrado.</div>)}
          </section>
        </>)}

        {route.page==='tools' && <ToolsPage goldPrice={goldPrice} />}

        {route.page==='item' && <ItemPage id={route.item} prices={prices} history={history} histCity={histCity} setHistCity={setHistCity} onBack={()=>nav('market')} />}
      </main>
    </div>
  </div>
}

function ItemPage({ id, prices, history, histCity, setHistCity, onBack }) {
  const rows = (prices?.cities||[]).filter(r=>r.sell_price_min>0 || r.buy_price_max>0)
  const bestSell = rows.filter(r=>r.sell_price_min>0).sort((a,b)=>a.sell_price_min-b.sell_price_min)[0]
  const bestBuy = rows.filter(r=>r.buy_price_max>0).sort((a,b)=>b.buy_price_max-a.buy_price_max)[0]
  const spread = (bestSell && bestBuy) ? (bestBuy.buy_price_max - bestSell.sell_price_min) : null
  const name = prices?.name_pt || prices?.name_en || id
  const series = history?.series || []
  const cities = series.filter(s=>s.points?.length).map(s=>s.city)
  const chartCity = cities.includes(histCity) ? histCity : (cities[0] || histCity)
  return <section>
    <div className="mb-4"><button className="px-3 py-2 rounded-lg border border-line bg-panel2 text-sm font-semibold hover:border-[#474d57]" onClick={onBack}>← Voltar</button></div>
    <div className="grid xl:grid-cols-[minmax(0,1.4fr)_minmax(320px,.8fr)] gap-4">
      <div className="bg-panel border border-line rounded-xl p-4">
        <div className="flex gap-4 items-center flex-wrap">
          <img src={iconUrl(id)} alt="" width="56" height="56" className="object-contain" onError={(e)=>{e.currentTarget.style.visibility='hidden'}}/>
          <div>
            <div className="text-gold text-xs font-bold uppercase tracking-wider">Item</div>
            <h2 className="mt-1 text-2xl md:text-3xl font-extrabold">{name}</h2>
            <div className="text-[#848e9c] text-sm">{id}</div>
          </div>
          <div className="ml-auto text-right">
            <div className="text-xs text-[#848e9c]">Melhor venda (menor ask)</div>
            <div className="mt-1 text-3xl font-extrabold font-mono">{bestSell ? fmtInt(bestSell.sell_price_min) : '—'}</div>
            <div className="text-xs text-[#848e9c]">{bestSell ? bestSell.city : 'sem ordens'}</div>
          </div>
        </div>
        <div className="grid sm:grid-cols-2 gap-3 mt-4">
          <div className="bg-[#12161c] border border-[#23282f] rounded-xl p-3"><div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Melhor compra (maior bid)</div><div className="mt-2 text-xl font-bold font-mono text-up">{bestBuy ? fmtInt(bestBuy.buy_price_max) : '—'}</div><div className="text-xs text-[#848e9c] mt-1">{bestBuy?bestBuy.city:'—'}</div></div>
          <div className="bg-[#12161c] border border-[#23282f] rounded-xl p-3"><div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Spread</div><div className={`mt-2 text-xl font-bold font-mono ${spread!=null&&spread>=0?'text-up':'text-down'}`}>{spread!=null?fmtInt(spread):'—'}</div><div className="text-xs text-[#848e9c] mt-1">{spread!=null?'bid - ask':'—'}</div></div>
        </div>
        <div className="mt-4 flex items-center gap-2 flex-wrap">
          <div className="text-xs font-bold text-[#848e9c]">Histórico:</div>
          <select value={chartCity} onChange={e=>setHistCity(e.target.value)} className="bg-[#12161c] border border-line text-sm px-3 py-2 rounded-lg">
            {(cities.length?cities:['Caerleon','Bridgewatch','Lymhurst','Martlock','Thetford','Fort Sterling']).map(c=> <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div className="mt-3"><PriceChart series={series} city={chartCity} /></div>
      </div>
      <div className="bg-panel border border-line rounded-xl p-4">
        <h3 className="text-sm font-bold text-[#d7dde3] mb-3">Ordens por cidade</h3>
        {!prices ? <div className="text-[#848e9c] p-2">Carregando preços...</div> : (
          <div className="overflow-auto max-h-[560px]">
            <table className="w-full text-sm">
              <thead><tr className="text-[#848e9c] text-[11px] uppercase tracking-wider border-b border-[#23282f]"><th className="text-left py-2 pr-2">Cidade</th><th className="text-left py-2 pr-2">Sell</th><th className="text-left py-2 pr-2">Buy</th><th className="text-left py-2">Idade</th></tr></thead>
              <tbody>
                {(prices.cities||[]).map(r => (
                  <tr key={r.city} className="border-b border-[#1f252c] hover:bg-[#1e2329]">
                    <td className="py-2 pr-2">{r.city}</td>
                    <td className={`py-2 pr-2 font-mono ${r.sell_price_min>0?'text-down':'text-[#5e6673]'}`}>{r.sell_price_min>0?fmtInt(r.sell_price_min):'—'}</td>
                    <td className={`py-2 pr-2 font-mono ${r.buy_price_max>0?'text-up':'text-[#5e6673]'}`}>{r.buy_price_max>0?fmtInt(r.buy_price_max):'—'}</td>
                    <td className="py-2 text-[#848e9c]">{ago(r.sell_price_min_date || r.buy_price_max_date)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  </section>
}

function ToolsPage({ goldPrice }) {
  const [form, setForm] = useState({buy:10000,sell:12000,tax:6.5,setup:2.5})
  const [res, setRes] = useState(null)
  const run = async () => { try { setRes(await api(`/api/calc?kind=flip&buy=${form.buy}&sell=${form.sell}&tax=${form.tax}&setup=${form.setup}`)) } catch(e){ setRes({error:String(e.message||e)}) } }
  const num = (k) => (e)=>setForm({...form,[k]:+e.target.value||0})
  const inp = "mt-2 w-full bg-[#0b0e11] border border-line rounded-lg px-3 py-2 outline-none focus:border-[#474d57]"
  return <section>
    <div className="text-gold text-xs font-bold uppercase tracking-wider">Ferramentas</div>
    <h1 className="mt-2 text-3xl md:text-5xl font-extrabold tracking-tight">Calculadoras</h1>
    <p className="mt-2 text-[#848e9c] max-w-3xl">Ferramentas práticas no mesmo contexto do mercado.</p>
    <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 mt-5">
      <Kpi k="Ouro" v={goldPrice?fmtInt(goldPrice):'—'} s="silver" />
      <Kpi k="Taxa padrão" v={`${form.tax}%`} s="order tax" />
      <Kpi k="Setup" v={`${form.setup}%`} s="setup fee" />
      <Kpi k="Modo" v="Manual" s="cálculo local" />
    </div>
    <div className="grid xl:grid-cols-[minmax(0,1.2fr)_minmax(320px,.8fr)] gap-4 mt-5">
      <div className="bg-panel border border-line rounded-xl p-4">
        <h3 className="font-bold mb-3">Calculadora de flip</h3>
        <div className="grid sm:grid-cols-2 gap-3">
          <label className="bg-[#12161c] border border-[#23282f] rounded-xl p-3 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Compra<input className={inp} value={form.buy} onChange={num('buy')} /></label>
          <label className="bg-[#12161c] border border-[#23282f] rounded-xl p-3 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Venda<input className={inp} value={form.sell} onChange={num('sell')} /></label>
          <label className="bg-[#12161c] border border-[#23282f] rounded-xl p-3 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Taxa %<input className={inp} value={form.tax} onChange={num('tax')} /></label>
          <label className="bg-[#12161c] border border-[#23282f] rounded-xl p-3 text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Setup %<input className={inp} value={form.setup} onChange={num('setup')} /></label>
        </div>
        <button onClick={run} className="mt-4 px-4 py-2 rounded-lg bg-gold text-[#181a20] font-bold hover:brightness-105">Calcular</button>
      </div>
      <div className="bg-panel border border-line rounded-xl p-4">
        <h3 className="font-bold mb-3">Resultado</h3>
        {res?.error ? <div className="text-[#f6465d]">{res.error}</div> : <>
          <div className="bg-[#12161c] border border-[#23282f] rounded-xl p-3"><div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Lucro</div><div className={`mt-2 text-2xl font-extrabold font-mono ${ (res?.profit??0) >= 0 ? 'text-up':'text-down'}`}>{res?.profit!=null?fmtInt(res.profit):'—'}</div></div>
          <div className="grid grid-cols-2 gap-3 mt-3">
            <div className="bg-[#12161c] border border-[#23282f] rounded-xl p-3"><div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">ROI</div><div className="mt-2 text-xl font-bold font-mono">{res?.roi!=null?`${fmt(res.roi)}%`:'—'}</div></div>
            <div className="bg-[#12161c] border border-[#23282f] rounded-xl p-3"><div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Taxas</div><div className="mt-2 text-xl font-bold font-mono">{res?.fees!=null?fmtInt(res.fees):'—'}</div></div>
          </div>
        </>}
      </div>
    </div>
  </section>
}
