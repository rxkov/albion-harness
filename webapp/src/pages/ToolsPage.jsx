import React, { useEffect, useState } from 'react'
import { api, fmtInt, jstr } from '../lib/api'
import { Panel, Stat, Field, Inp, Btn, GhostBtn, Result } from '../components/ui'

function fmtTime(t) {
  if (!t) return '—'
  const d = new Date(String(t).replace(' ','T') + 'Z')
  if (Number.isNaN(d.getTime())) return String(t).slice(5,16).replace('T',' ')
  return d.toLocaleDateString('pt-BR',{day:'2-digit',month:'2-digit'}) + ' ' + d.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'})
}

const CITIES = ['Caerleon','Bridgewatch','Martlock','Fort Sterling','Thetford','Lymhurst','Brecilien','Black Market']
const ITEM_RE = /^T[1-8]_[A-Z0-9_]+(@[0-4])?$/

function Notice({ kind='info', children }) {
  const cls = kind==='error'
    ? 'bg-[#2b1215] border-[#f6465d]/30 text-[#ff8b98]'
    : kind==='ok'
    ? 'bg-[#102a1d] border-[#0ecb81]/30 text-[#baf2d9]'
    : 'bg-[#1a1f2a] border-[#3b82f6]/25 text-[#c7d7f5]'
  return <div className={`mt-3 rounded-md border px-3 py-2 text-sm ${cls}`}>{children}</div>
}

export default function ToolsPage({ goldPrice, onOpenItem }) {
  const [form, setForm] = useState({buy:10000,sell:12000,tax:6.5,setup:2.5})
  const [res, setRes] = useState(null)
  const [flipBusy, setFlipBusy] = useState(false)

  const [gold, setGold] = useState(null)
  const [goldBusy, setGoldBusy] = useState(false)
  const [goldErr, setGoldErr] = useState('')

  const [marketItem, setMarketItem] = useState('T4_BAG')
  const [market, setMarket] = useState(null)
  const [marketBusy, setMarketBusy] = useState(false)
  const [marketErr, setMarketErr] = useState('')

  const [watch, setWatch] = useState([])
  const [watchBusy, setWatchBusy] = useState('')
  const [watchErr, setWatchErr] = useState('')
  const [watchMsg, setWatchMsg] = useState('')
  const [wItem, setWItem] = useState('T4_BAG')
  const [wCity, setWCity] = useState('Lymhurst')
  const [wKind, setWKind] = useState('sell_below')
  const [wThr, setWThr] = useState('1000')
  const [wQuality, setWQuality] = useState('1')

  const [alerts, setAlerts] = useState(null)
  const [alertsBusy, setAlertsBusy] = useState(false)
  const [alertsErr, setAlertsErr] = useState('')

  const [playerName, setPlayerName] = useState('')
  const [player, setPlayer] = useState(null)
  const [playerBusy, setPlayerBusy] = useState(false)
  const [playerErr, setPlayerErr] = useState('')

  const [chatMsg, setChatMsg] = useState('')
  const [chatRes, setChatRes] = useState(null)
  const [chatBusy, setChatBusy] = useState(false)
  const [chatErr, setChatErr] = useState('')

  const loadGold = async () => { setGoldBusy(true); setGoldErr(''); try { setGold(await api('/api/gold')) } catch(e){ setGoldErr(String(e.message||e)) } finally { setGoldBusy(false) } }
  const loadMarket = async () => {
    const item = marketItem.trim().toUpperCase()
    if (!ITEM_RE.test(item)) { setMarketErr('Item inválido. Use formato T4_BAG ou T4_BAG@1.'); return }
    setMarketBusy(true); setMarketErr(''); try { setMarket(await api(`/api/market/top?item=${encodeURIComponent(item)}`)) } catch(e){ setMarketErr(String(e.message||e)); setMarket(null) } finally { setMarketBusy(false) }
  }
  const loadWatch = async () => { setWatchBusy('list'); setWatchErr(''); try { const d=await api('/api/watchlist'); setWatch(d.items||[]) } catch(e){ setWatchErr(String(e.message||e)) } finally { setWatchBusy('') } }
  const loadAlerts = async ()=>{ setAlertsBusy(true); setAlertsErr(''); try{ setAlerts(await api('/api/alerts')) } catch(e){ setAlertsErr(String(e.message||e)); setAlerts(null) } finally { setAlertsBusy(false) } }

  const addWatch = async () => {
    const item = wItem.trim().toUpperCase()
    const city = wCity.trim()
    const kind = wKind
    const threshold = Number(wThr)
    const quality = Number(wQuality)
    if (!ITEM_RE.test(item)) { setWatchErr('Item inválido. Ex.: T4_BAG ou T4_BAG@1.'); return }
    if (!CITIES.includes(city)) { setWatchErr('Selecione uma cidade válida.'); return }
    if (!['sell_below','buy_above'].includes(kind)) { setWatchErr('Tipo inválido.'); return }
    if (!Number.isFinite(threshold) || threshold <= 0) { setWatchErr('Preço alvo deve ser um número maior que zero.'); return }
    if (!Number.isInteger(quality) || quality < 1 || quality > 5) { setWatchErr('Quality deve ser entre 1 e 5.'); return }
    setWatchBusy('add'); setWatchErr(''); setWatchMsg('')
    try {
      await api('/api/watchlist', {method:'POST', headers:{'Content-Type':'application/json'}, body:jstr({item, city, kind, threshold, quality})})
      setWatchMsg(`Watchlist atualizada: ${item} (Q${quality}) em ${city}.`)
      await loadWatch()
    } catch(e){ setWatchErr(String(e.message||e)) } finally { setWatchBusy('') }
  }
  const delWatch = async (w) => {
    setWatchBusy('del:'+String(w.item)+String(w.city)+String(w.kind)); setWatchErr(''); setWatchMsg('')
    try {
      const p = new URLSearchParams({ item: String(w.item||''), city: String(w.city||''), kind: String(w.kind||''), quality: String(w.quality||1) })
      await api('/api/watchlist?'+p.toString(), {method:'DELETE'})
      setWatchMsg(`Alerta removido: ${w.item} (${w.city}).`)
      await loadWatch()
    } catch(e){ setWatchErr(String(e.message||e)) } finally { setWatchBusy('') }
  }

  const loadPlayer = async ()=>{
    const name = playerName.trim()
    if (!name) { setPlayerErr('Informe o nome do jogador.'); return }
    if (name.length < 2) { setPlayerErr('Nome muito curto.'); return }
    setPlayerBusy(true); setPlayerErr(''); setPlayer(null)
    try{ setPlayer(await api('/api/player?name='+encodeURIComponent(name))) } catch(e){ setPlayerErr(String(e.message||e)) } finally { setPlayerBusy(false) }
  }

  const sendChat = async ()=>{
    const msg = chatMsg.trim()
    if (!msg) { setChatErr('Digite uma pergunta antes de enviar.'); return }
    setChatBusy(true); setChatErr(''); setChatRes(null)
    try{
      setChatRes(await api('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:jstr({message:msg, thread:'tools', context:{item:marketItem, city:wCity}})}))
    } catch(e){
      const m = String(e.message||e)
      setChatErr(m.includes('chat desabilitado') || m.includes('indisponível') || m.includes('indisponivel')
        ? m + ' (verifique HARNESS_CHAT_ENABLED/HARNESS_CHAT_AUTOSTART e o serviço opencode).'
        : m)
    } finally { setChatBusy(false) }
  }

  const runFlip = async () => {
    const {buy,sell,tax,setup} = form
    if ([buy,sell,tax,setup].some(v => !Number.isFinite(+v) || +v < 0)) { setRes({error:'Valores inválidos. Use números >= 0.'}); return }
    setFlipBusy(true); try { setRes(await api(`/api/calc?kind=flip&buy=${+buy}&sell=${+sell}&tax=${+tax}&setup=${+setup}`)) } catch(e){ setRes({error:String(e.message||e)}) } finally { setFlipBusy(false) }
  }

  useEffect(()=>{ loadWatch(); loadGold(); loadAlerts() },[])
  const num = (k) => (e)=>setForm({...form,[k]:e.target.value === '' ? '' : +e.target.value})
  const profit = res?.result?.profit ?? res?.profit
  const goldPts = (gold?.points||[]).slice(-8).reverse()

  return (
    <section>
      <div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Ferramentas</div>
      <h1 className="mt-1 text-2xl md:text-[32px] font-extrabold tracking-tight">Ferramentas</h1>
      <p className="mt-1 text-sm text-[#848e9c]">Calculadora, ouro, top de mercado, watchlist e alertas. Feedback por painel.</p>
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 mt-4">
        <Stat label="Ouro" value={goldPrice?fmtInt(goldPrice):'—'} sub="silver / ouro" />
        <Stat label="Taxa" value={`${form.tax}%`} sub="order tax" />
        <Stat label="Setup" value={`${form.setup}%`} sub="setup fee" />
        <Stat label="Modo" value="Local" sub="cálculo no harness" />
      </div>

      <div className="grid xl:grid-cols-2 gap-4 mt-4">
        <Panel title="Calculadora de flip" right={<span className="text-xs text-[#848e9c]">lucro líquido</span>}>
          <div className="grid sm:grid-cols-2 gap-3">
            <Field label="Preço de compra"><Inp value={form.buy} onChange={num('buy')} type="number" min="0" /></Field>
            <Field label="Preço de venda"><Inp value={form.sell} onChange={num('sell')} type="number" min="0" /></Field>
            <Field label="Taxa %"><Inp value={form.tax} onChange={num('tax')} type="number" step="0.1" min="0" /></Field>
            <Field label="Setup %"><Inp value={form.setup} onChange={num('setup')} type="number" step="0.1" min="0" /></Field>
          </div>
          <div className="mt-3 flex items-center gap-3"><Btn onClick={runFlip} disabled={flipBusy}>{flipBusy?'Calculando...':'Calcular'}</Btn>
            {res && !res.error ? <span className={`text-sm font-bold font-mono ${profit>=0?'text-[#0ecb81]':'text-[#f6465d]'}`}>Lucro: {fmtInt(profit)}</span> : null}
          </div>
          {res?.error ? <Notice kind="error">{res.error}</Notice> : <Result value={res?.result || null} />}
        </Panel>

        <Panel title="Ouro (AODP)" right={<GhostBtn onClick={loadGold} disabled={goldBusy}>{goldBusy?'Carregando...':'Carregar'}</GhostBtn>}>
          {goldErr ? <Notice kind="error">{goldErr}</Notice> : null}
          {gold?.latest ? <div className="mb-3 text-2xl font-extrabold font-mono">{fmtInt(gold.latest.price)} <span className="text-sm text-[#848e9c] font-sans">silver</span></div> : <div className="text-sm text-[#848e9c] mb-3">Carregue para ver histórico.</div>}
          <div className="space-y-1">
            {goldPts.map((p,i)=> (
              <div key={i} className="flex items-center justify-between text-sm px-3 py-2 rounded bg-[#0b0e11] border border-[#1f252c]">
                <span className="text-[#848e9c]">{fmtTime(p.t || p.time)}</span>
                <span className="font-mono text-[#eaecef]">{fmtInt(p.price)}</span>
              </div>
            ))}
            {!goldPts.length && !goldErr ? <div className="text-sm text-[#5e6673]">Sem pontos de ouro carregados.</div> : null}
          </div>
        </Panel>

        <Panel title="Top mercado por item" right={<GhostBtn onClick={loadMarket} disabled={marketBusy}>{marketBusy?'Buscando...':'Buscar'}</GhostBtn>}>
          <div className="flex gap-2">
            <Inp value={marketItem} onChange={e=>{ setMarketItem(e.target.value.toUpperCase()); setMarketErr('') }} placeholder="T4_BAG" />
            <GhostBtn onClick={()=>{ const item=marketItem.trim().toUpperCase(); if(!ITEM_RE.test(item)){ setMarketErr('Item inválido.'); return } onOpenItem(item) }}>Abrir item</GhostBtn>
          </div>
          {marketErr ? <Notice kind="error">{marketErr}</Notice> : null}
          {market ? (
            <div className="grid sm:grid-cols-2 gap-3 mt-3">
              <div>
                <div className="text-[11px] uppercase tracking-wider text-[#848e9c] mb-2">Menores asks</div>
                <div className="space-y-1">{(market.best_sells||[]).slice(0,5).map((r,i)=>(<div key={i} className="flex justify-between px-3 py-2 rounded bg-[#0b0e11] border border-[#1f252c] text-sm"><span>{r.city}</span><span className="font-mono text-[#f6465d]">{fmtInt(r.sell_price_min)}</span></div>))}{!(market.best_sells||[]).length ? <div className="text-sm text-[#5e6673]">Sem asks.</div> : null}</div>
              </div>
              <div>
                <div className="text-[11px] uppercase tracking-wider text-[#848e9c] mb-2">Maiores bids</div>
                <div className="space-y-1">{(market.best_buys||[]).slice(0,5).map((r,i)=>(<div key={i} className="flex justify-between px-3 py-2 rounded bg-[#0b0e11] border border-[#1f252c] text-sm"><span>{r.city}</span><span className="font-mono text-[#0ecb81]">{fmtInt(r.buy_price_max)}</span></div>))}{!(market.best_buys||[]).length ? <div className="text-sm text-[#5e6673]">Sem bids.</div> : null}</div>
              </div>
            </div>
          ) : !marketErr ? <div className="mt-3 text-sm text-[#848e9c]">Busque um item para ver melhores ordens.</div> : null}
        </Panel>

        <Panel title="Watchlist" right={<GhostBtn onClick={loadWatch} disabled={watchBusy==='list'}>{watchBusy==='list'?'Atualizando...':'Atualizar'}</GhostBtn>}>
          <div className="grid sm:grid-cols-2 gap-2">
            <Field label="Item"><Inp value={wItem} onChange={e=>{ setWItem(e.target.value.toUpperCase()); setWatchErr('') }} placeholder="T4_BAG" /></Field>
            <Field label="Cidade">
              <select value={wCity} onChange={e=>setWCity(e.target.value)} className="w-full bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2 text-sm">
                {CITIES.map(c => <option key={c} value={c}>{c}</option>)}
              </select>
            </Field>
            <Field label="Tipo">
              <select value={wKind} onChange={e=>setWKind(e.target.value)} className="w-full bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2 text-sm">
                <option value="sell_below">sell_below (ask &lt;= alvo)</option>
                <option value="buy_above">buy_above (bid &gt;= alvo)</option>
              </select>
            </Field>
            <Field label="Preço alvo"><Inp value={wThr} onChange={e=>setWThr(e.target.value)} type="number" min="1" /></Field>
            <Field label="Quality (1-5)"><Inp value={wQuality} onChange={e=>setWQuality(e.target.value)} type="number" min="1" max="5" /></Field>
          </div>
          <div className="mt-3 flex items-center gap-2">
            <Btn onClick={addWatch} disabled={watchBusy==='add'}>{watchBusy==='add'?'Salvando...':'Adicionar alerta'}</Btn>
            {watchBusy.startsWith('del:') ? <span className="text-xs text-[#848e9c]">Removendo...</span> : null}
          </div>
          {watchErr ? <Notice kind="error">{watchErr}</Notice> : null}
          {watchMsg ? <Notice kind="ok">{watchMsg}</Notice> : null}
          <div className="mt-3 space-y-1">
            {watch.map((w,i)=>{
              const key = String(w.item)+'|'+String(w.city)+'|'+String(w.kind)+'|'+String(w.quality||1)
              return (
                <div key={key+':'+i} className="flex items-center justify-between gap-2 px-3 py-2 rounded bg-[#0b0e11] border border-[#1f252c] text-sm">
                  <div className="min-w-0">
                    <span className="font-mono text-[#eaecef]">{w.item}</span>
                    <span className="text-[#848e9c]"> · Q{w.quality || 1} · {w.city} · {w.kind === 'sell_below' ? 'ask <= ' : 'bid >= '}{fmtInt(w.threshold)}</span>
                  </div>
                  <button onClick={()=>delWatch(w)} disabled={!!watchBusy} className="text-[#848e9c] hover:text-[#f6465d] text-xs disabled:opacity-50">remover</button>
                </div>
              )
            })}
            {!watch.length && !watchErr ? <div className="text-sm text-[#848e9c]">Nenhum alerta salvo. Adicione um item/cidade/threshold para monitorar.</div> : null}
          </div>
        </Panel>

        <Panel title="Alertas disparados" right={<GhostBtn onClick={loadAlerts} disabled={alertsBusy}>{alertsBusy?'Verificando...':'Verificar'}</GhostBtn>}>
          {alertsErr ? <Notice kind="error">{alertsErr}</Notice> : null}
          <div className="space-y-1">
            {(alerts?.alerts||[]).slice(0,12).map((a,i)=>{
              const w = a.watch || {}
              const hit = a.hit || {}
              return (
                <div key={i} className="px-3 py-2 rounded bg-[#0b0e11] border border-[#1f252c] text-sm">
                  <div className="font-mono text-[#eaecef]">{a.item || w.item} <span className="text-[#848e9c] font-sans">· Q{w.quality || 1} · {hit.city || w.city || '—'}</span></div>
                  <div className="text-[#cfd6de]">Condição: <span className="text-[#f0b90b]">{w.kind || '—'}</span> · alvo {fmtInt(w.threshold)} · atual ({hit.side || '—'}) {fmtInt(hit.price)}</div>
                </div>
              )
            })}
            {alerts && !(alerts.alerts||[]).length && !alertsErr ? <div className="text-sm text-[#848e9c]">Nenhum alerta disparado no momento.</div> : null}
            {!alerts && !alertsErr ? <div className="text-sm text-[#848e9c]">Clique em verificar para avaliar a watchlist.</div> : null}
          </div>
        </Panel>

        <Panel title="Player intel" right={<span className="text-xs text-[#848e9c]">/api/player</span>}>
          <div className="grid gap-2">
            <Field label="Nome do jogador"><Inp value={playerName} onChange={e=>{ setPlayerName(e.target.value); setPlayerErr('') }} placeholder="Nome no Albion" /></Field>
            <div className="flex gap-2"><Btn onClick={loadPlayer} disabled={playerBusy}>{playerBusy?'Consultando...':'Consultar intel'}</Btn><GhostBtn onClick={()=>{ setPlayer(null); setPlayerErr('') }}>Limpar</GhostBtn></div>
            {playerErr ? <Notice kind="error">{playerErr}</Notice> : null}
            {player && !playerErr && (() => {
              const p = player.player || {}
              const top = [
                ['nome', p.name || player.name || playerName],
                ['guild', p.guild || player.guild || '—'],
                ['alliance', p.alliance || player.alliance || '—'],
                ['kills', player.stats?.kills ?? p.kills ?? '—'],
                ['deaths', player.stats?.deaths ?? p.deaths ?? '—'],
                ['fame', player.stats?.fame ?? p.fame ?? '—'],
              ]
              return <div className="mt-1 space-y-3">
                <div className="grid sm:grid-cols-2 gap-2">
                  {top.map(([k,v]) => (
                    <div key={k} className="bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2">
                      <div className="text-[10px] uppercase tracking-wider text-[#848e9c]">{k}</div>
                      <div className="text-sm font-mono text-[#eaecef] break-words">{v==null || v==='' ? '—' : String(v)}</div>
                    </div>
                  ))}
                </div>
                <details className="bg-[#0b0e11] border border-[#2b3139] rounded-md">
                  <summary className="px-3 py-2 text-xs text-[#848e9c] cursor-pointer select-none">Ver JSON bruto</summary>
                  <pre className="px-3 pb-3 text-[11px] text-[#cfd6de] overflow-auto whitespace-pre-wrap break-all">{jstr(player)}</pre>
                </details>
              </div>
            })()}
            {!player && !playerErr ? <div className="text-sm text-[#848e9c]">Consulte um jogador para ver intel resumida.</div> : null}
          </div>
        </Panel>

        <Panel title="Chat assistente" right={<span className="text-xs text-[#848e9c]">/api/chat</span>}>
          <div className="grid gap-2">
            <Field label="Pergunta"><Inp value={chatMsg} onChange={e=>{ setChatMsg(e.target.value); setChatErr('') }} placeholder="Ex: onde vender T4_BAG agora? como funciona farming?" /></Field>
            <div className="flex gap-2"><Btn onClick={sendChat} disabled={chatBusy}>{chatBusy?'Enviando...':'Enviar'}</Btn><GhostBtn onClick={()=>{ setChatRes(null); setChatErr('') }}>Limpar</GhostBtn></div>
            {chatErr ? <Notice kind="error">{chatErr}</Notice> : null}
            {chatRes?.answer ? <div className="p-3 rounded-md bg-[#0b0e11] border border-[#2b3139] text-sm whitespace-pre-wrap mt-2">{chatRes.answer}</div> : !chatErr ? <div className="text-sm text-[#848e9c] mt-2">Pergunte sobre preço, rota, flip, black market, farming, crafting, transporte.</div> : null}
          </div>
        </Panel>
      </div>
    </section>
  )
}
