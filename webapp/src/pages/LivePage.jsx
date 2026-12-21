import React, { useEffect, useState } from 'react'
import { RefreshCw } from 'lucide-react'
import { api, fmtInt } from '../lib/api'
import { Panel, Stat, GhostBtn } from '../components/ui'

export default function LivePage() {
  const [state, setState] = useState(null)
  const [err, setErr] = useState('')
  const load = async () => { try { setState(await api('/api/overlay/state')); setErr('') } catch(e){ setErr(String(e.message||e)) } }
  useEffect(()=>{ load(); const t=setInterval(load, 2000); return ()=>clearInterval(t) },[])
  const s = (state && typeof state === 'object') ? state : {}
  const lines = Array.isArray(s.lines) ? s.lines : []
  const meta = (s.meta && typeof s.meta === 'object') ? s.meta : {}
  return (
    <section>
      <div className="text-[11px] font-bold uppercase tracking-wider text-[#848e9c]">Sistema</div>
      <h1 className="mt-1 text-2xl md:text-[32px] font-extrabold tracking-tight">Live / Overlay</h1>
      <p className="mt-1 text-sm text-[#848e9c]">Estado em tempo real enviado pelo overlay do Windows (contrato v{String(s.version || 1)}).</p>
      {err ? <div className="mt-4 bg-[#2b1215] border border-[#f6465d]/30 text-[#ff8b98] rounded-lg px-4 py-3 text-sm">{err}</div> : null}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 mt-4">
        <Stat label="Status" value={s.status || '—'} sub={s.age!=null ? `há ${Math.round(Number(s.age)||0)}s` : '—'} />
        <Stat label="Cidade" value={s.city || '—'} sub="detectada" />
        <Stat label="Item" value={s.item || '—'} sub="detectado" />
        <Stat label="Linhas OCR" value={fmtInt(lines.length)} sub="última captura" />
      </div>
      <div className="grid xl:grid-cols-2 gap-4 mt-4">
        <Panel title="Estado atual" right={<GhostBtn onClick={load}><RefreshCw size={14} className="inline mr-1"/>Atualizar</GhostBtn>}>
          <div className="grid sm:grid-cols-2 gap-2">
            {[
              ['player', s.player_name || s.player || '—'],
              ['guilda', s.guild || meta.guild || '—'],
              ['mapa', s.map || s.zone || meta.map || '—'],
              ['UI aberta', s.open_ui || s.ui || '—'],
              ['version', s.version ?? 1],
              ['ts', s.ts ? new Date((Number(s.ts)||0)*1000).toLocaleTimeString('pt-BR') : '—'],
            ].map(([k,v])=> (
              <div key={k} className="bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2">
                <div className="text-[10px] uppercase tracking-wider text-[#848e9c]">{k}</div>
                <div className="mt-1 text-sm font-mono text-[#eaecef]">{String(v ?? '—')}</div>
              </div>
            ))}
          </div>
          {s.advice ? <div className="mt-3 p-3 rounded-md bg-[#0ecb81]/8 border border-[#0ecb81]/20 text-sm text-[#d7f7ea]"><span className="font-bold text-[#0ecb81]">Advice: </span>{String(s.advice)}</div> : null}
        </Panel>
        <Panel title="OCR (últimas linhas)">
          <div className="max-h-[360px] overflow-auto space-y-1 font-mono text-xs">
            {lines.slice(0,60).map((l,i)=>{
              const text = typeof l === 'string' ? l : (l && typeof l === 'object' ? (l.text || l.line || '') : '')
              return <div key={i} className="px-2 py-1.5 rounded bg-[#0b0e11] border border-[#1f252c] text-[#cfd6de]">{text || '—'}</div>
            })}
            {!lines.length ? <div className="text-[#848e9c]">Sem linhas ainda.</div> : null}
          </div>
        </Panel>
      </div>
    </section>
  )
}
