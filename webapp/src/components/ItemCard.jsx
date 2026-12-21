import React from 'react'
import { fmtInt, iconUrl } from '../lib/api'
import { useI18n } from '../lib/i18n.jsx'

export default function ItemCard({ item, onOpen, subtitle }) {
  const { t } = useI18n()
  const name = item.name_pt || item.name_en || item.name || item.unique_name
  const id = item.unique_name || item.item
  const tier = item.tier ? `T${item.tier}` : ''
  const quality = Number(item.quality || 1)
  const profit = item.best_route?.profit
  const spread = item.spread
  const meta = profit != null
    ? <span className="text-[#0ecb81] font-bold font-mono">+{fmtInt(profit)}</span>
    : (spread != null
      ? <span className={`${spread>=0?'text-[#0ecb81]':'text-[#f6465d]'} font-bold font-mono`}>{fmtInt(spread)}</span>
      : <span className="text-[#848e9c]">{t('price')}</span>)
  return (
    <button onClick={()=>onOpen(id, item)} className="text-left bg-[#12161c] border border-[#2b3139] rounded-lg overflow-hidden hover:border-[#474d57] hover:bg-[#161b22] transition group focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#f0b90b]">
      <div className="h-[118px] relative grid place-items-center bg-[radial-gradient(circle_at_50%_35%,rgba(240,185,11,.12),transparent_55%),linear-gradient(180deg,#1a2028,#10141a)]">
        {tier ? <span className="absolute top-2 left-2 px-1.5 py-0.5 rounded bg-black/40 border border-[#3a414a] text-[10px] font-mono font-bold text-[#fcd535]">{tier}{item.enchantment?`.${item.enchantment}`:''}</span> : null}
        {quality > 1 ? <span className="absolute top-2 right-2 px-1.5 py-0.5 rounded bg-[#0ecb81]/15 border border-[#0ecb81]/30 text-[10px] font-mono font-bold text-[#0ecb81]">Q{quality}</span> : null}
        <img src={iconUrl(id)} alt="" loading="lazy" className="w-[68px] h-[68px] object-contain drop-shadow-[0_8px_16px_rgba(0,0,0,.55)] group-hover:scale-[1.03] transition" onError={(e)=>{e.currentTarget.style.visibility='hidden'}} />
      </div>
      <div className="p-3">
        <div className="font-semibold text-[13px] leading-snug min-h-[34px] line-clamp-2 text-[#eaecef]" title={name}>{name}</div>
        <div className="mt-2 flex items-center justify-between gap-2 text-[11px] text-[#848e9c]">
          <span className="truncate">{subtitle || (quality > 1 ? `Q${quality} · ${tier || id}` : (tier || id))}</span>
          {meta}
        </div>
      </div>
    </button>
  )
}
