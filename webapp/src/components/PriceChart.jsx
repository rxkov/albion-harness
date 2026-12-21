import React from 'react'
import { ResponsiveContainer, ComposedChart, Bar, Line, XAxis, YAxis, Tooltip, CartesianGrid, ReferenceLine } from 'recharts'
import { fmtInt } from '../lib/api'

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

export default function PriceChart({ series, focusCity }) {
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
  if (!data.length) return <div className="h-[460px] grid place-items-center text-[#848e9c] bg-[#0b0e11] rounded-md border border-[#2b3139]">Sem histórico disponível.</div>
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
