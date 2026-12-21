import React, { useEffect, useState } from 'react'
import { api, fmt, fmtInt, jstr } from '../lib/api'
import { Panel, Stat, Field, Inp, Btn, GhostBtn, Result } from '../components/ui'

function fmtTime(t) {
  if (!t) return '—'
  const d = new Date(String(t).replace(' ','T') + 'Z')
  if (Number.isNaN(d.getTime())) return String(t).slice(5,16).replace('T',' ')
  return d.toLocaleDateString('pt-BR',{day:'2-digit',month:'2-digit'}) + ' ' + d.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'})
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

export default ToolsPage
