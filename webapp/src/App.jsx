import React, { useEffect, useRef, useState } from 'react'
import { Topbar, Sidebar } from './components/Layout'
import { useHashRoute } from './hooks/useHashRoute'
import { api } from './lib/api'
import HomeMarketPage from './pages/HomeMarketPage'
import ItemPage from './pages/ItemPage'
import ToolsPage from './pages/ToolsPage'
import LivePage from './pages/LivePage'

export default function App() {
  const [route, nav] = useHashRoute()
  const [q, setQ] = useState('')
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const menuButtonRef = useRef(null)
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
  const [itemLoading, setItemLoading] = useState(false)
  const [itemError, setItemError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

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
    setPrices(null); setHistory(null); setItemError('')
    setItemLoading(true)
    const name = route.item
    try {
      const scale = rangeDays<=1?1:rangeDays<=7?6:24
      const [pr, hi] = await Promise.all([
        api('/api/prices?item='+encodeURIComponent(name)+'&quality='+encodeURIComponent(String(quality))),
        api('/api/history?item='+encodeURIComponent(name)+'&time_scale='+scale+'&quality='+encodeURIComponent(String(quality))).catch(()=>({series:[], error:String('')})),
      ])
      setPrices(pr); setHistory(hi)
      const withPts = (hi.series||[]).find(s=>s.points?.length); if (withPts) setHistCity(withPts.city)
    } catch(e){ setItemError(String(e.message||e)) } finally { setItemLoading(false) }
  })() },[route.page, route.item, rangeDays, quality, refreshKey])

  const onOpen = (id) => nav('item', id, quality || 1)
  const onSearch = async (query) => {
    const qq=(query||'').trim(); setQ(qq); nav('market');
    try {
      const p=new URLSearchParams(); if(category!=='all') p.set('category',category); if(qq) p.set('q',qq); p.set('limit','120');
      setCatalog(await api('/api/catalog?'+p.toString()))
    } catch(e){ setError(String(e.message||e)) }
  }

  const goldPrice = gold?.latest?.price ?? (gold?.points?.length ? gold.points[gold.points.length-1].price : null)
  const page = route.page==='item' ? 'market' : route.page

  return (
    <div className="min-h-screen bg-[#0b0e11] text-[#eaecef]">
      <Topbar page={page} onNav={(p)=>{ nav(p); setMobileMenuOpen(false) }} q={q} setQ={setQ} onSearch={onSearch} onOpenMenu={()=>setMobileMenuOpen(true)} menuButtonRef={menuButtonRef} mobileOpen={mobileMenuOpen} />
      <div className="flex">
        <Sidebar category={category} setCategory={(c)=>{setCategory(c); nav('market')}} counts={catalog.counts} page={page} onNav={(p)=>{ nav(p); setMobileMenuOpen(false) }} mobileOpen={mobileMenuOpen} onClose={()=>setMobileMenuOpen(false)} menuButtonRef={menuButtonRef} />
        <main className="flex-1 min-w-0 px-4 md:px-6 py-5 max-w-[1760px] overflow-x-hidden">
          {error ? <div className="mb-4 bg-[#2b1215] border border-[#f6465d]/30 text-[#ff8b98] rounded-lg px-4 py-3 text-sm">{error}</div> : null}

          {(route.page==='home' || route.page==='market') && (
            <HomeMarketPage route={route} category={category} catalog={catalog} opps={opps} goldPrice={goldPrice} loadingHome={loadingHome} onOpen={onOpen} />
          )}

          {route.page==='tools' && <ToolsPage goldPrice={goldPrice} onOpenItem={(id)=>nav('item', id, quality || 1)} />}
          {route.page==='live' && <LivePage />}
          {route.page==='item' && <ItemPage id={route.item} quality={quality} setQuality={(q)=>{ setQuality(q); nav('item', route.item, q) }} onChangeEnchant={(en)=>{ const base = String(route.item||'').split('@')[0]; const next = en>0 ? base+'@'+en : base; nav('item', next, quality||1) }} prices={prices} history={history} histCity={histCity} setHistCity={setHistCity} rangeDays={rangeDays} setRangeDays={setRangeDays} onBack={()=>nav('market')} onRefresh={()=>setRefreshKey(k=>k+1)} loading={itemLoading} error={itemError} />}
        </main>
      </div>
    </div>
  )
}
