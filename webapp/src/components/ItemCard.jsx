import React from 'react'
import { fmt, iconUrl } from '../lib/api'

export default function ItemCard({ item, onOpen, subtitle }) {
  const name = item.name_pt || item.name_en || item.name || item.unique_name
  const id = item.unique_name || item.item
  const tier = item.tier ? `T${item.tier}` : ''
  const profit = item.best_route?.profit
  const spread = item.spread
  const meta = profit != null ? <span className="text-up font-bold">+{fmt(profit)}</span>
    : (spread != null ? <span className={spread>=0?'text-up font-bold':'text-down font-bold'}>{fmt(spread)}</span>
    : <span className="text-[#848e9c]">ver preços</span>)
  return (
    <button onClick={()=>onOpen(id, item)} className="text-left bg-panel border border-line rounded-xl overflow-hidden hover:-translate-y-1 hover:border-[#474d57] hover:shadow-panel transition">
      <div className="h-32 relative grid place-items-center bg-gradient-to-b from-[#232a33] to-[#14181d]">
        {tier ? <span className="absolute top-2 left-2 px-1.5 py-1 rounded-md bg-black/45 border border-[#3a414a] text-[10px] font-mono font-bold text-[#fcd535]">{tier}{item.enchantment?`.${item.enchantment}`:''}</span> : null}
        <img src={iconUrl(id)} alt="" loading="lazy" className="w-[72px] h-[72px] object-contain drop-shadow-[0_8px_16px_rgba(0,0,0,.5)]" onError={(e)=>{e.currentTarget.style.visibility='hidden'}} />
      </div>
      <div className="p-3">
        <div className="font-semibold text-sm leading-snug min-h-[34px] line-clamp-2" title={name}>{name}</div>
        <div className="mt-2 flex items-center justify-between gap-2 text-xs font-mono text-[#848e9c]">
          <span>{subtitle || tier || '—'}</span>
          {meta}
        </div>
      </div>
    </button>
  )
}
