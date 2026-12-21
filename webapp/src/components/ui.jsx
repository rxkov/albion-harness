import React from 'react'
import { fmt } from '../lib/api'

export function Stat({label,value,sub,tone}) {
  const color = tone==='up'?'text-[#0ecb81]':tone==='down'?'text-[#f6465d]':'text-[#eaecef]'
  return (
    <div className="bg-[#181a20] border border-[#2b3139] rounded-lg p-4 min-w-0">
      <div className="text-[11px] font-semibold uppercase tracking-wider text-[#848e9c]">{label}</div>
      <div className={`mt-2 text-[22px] leading-none font-bold font-mono ${color}`}>{value}</div>
      {sub ? <div className="mt-2 text-xs text-[#848e9c] truncate">{sub}</div> : null}
    </div>
  )
}

export function Panel({title,right,children,className='',bodyClass='p-4'}) {
  return (
    <div className={`bg-[#181a20] border border-[#2b3139] rounded-lg ${className}`}>
      {(title||right) && <div className="px-4 py-3 border-b border-[#2b3139] flex items-center justify-between gap-3">
        <div className="text-sm font-bold text-[#eaecef]">{title}</div>{right}
      </div>}
      <div className={bodyClass}>{children}</div>
    </div>
  )
}

export function Field({label,children}){ return <label className="block"><div className="text-[11px] font-semibold uppercase tracking-wider text-[#848e9c] mb-2">{label}</div>{children}</label> }
export function Inp(props){ return <input {...props} className={"w-full bg-[#0b0e11] border border-[#2b3139] rounded-md px-3 py-2 text-sm outline-none focus:border-[#f0b90b]/60 "+(props.className||'')} /> }
export function Btn({children,className='',...props}){ return <button {...props} className={"px-3 py-2 rounded-md bg-[#f0b90b] text-[#181a20] text-sm font-bold hover:brightness-105 disabled:opacity-50 "+className}>{children}</button> }
export function GhostBtn({children,className='',...props}){ return <button {...props} className={"px-3 py-2 rounded-md border border-[#2b3139] bg-[#1e2329] text-sm font-semibold hover:border-[#474d57] "+className}>{children}</button> }

export function Result({value}) {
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
