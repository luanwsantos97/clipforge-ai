import { useState } from 'react'
import { BookOpen, ChevronDown, ChevronUp, Lightbulb } from 'lucide-react'

/**
 * Guia editorial colapsável no topo de cada tela.
 * Limpo e discreto quando recolhido; passo a passo claro quando expandido.
 */
export default function PageGuideBanner({
  storageKey,
  title,
  subtitle,
  steps = [],
  tip = '',
  accent = 'violet',
}) {
  const lsKey = `clipforge_guide_collapsed_${storageKey}`
  const [collapsed, setCollapsed] = useState(() => {
    try {
      const saved = localStorage.getItem(lsKey)
      return saved === null ? true : saved === '1'
    } catch {
      return true
    }
  })

  const toggle = () => {
    const next = !collapsed
    setCollapsed(next)
    try {
      localStorage.setItem(lsKey, next ? '1' : '0')
    } catch {
      // ignora
    }
  }

  const dotColor =
    {
      emerald: 'bg-emerald-400',
      sky: 'bg-sky-400',
      fuchsia: 'bg-[#FF7C59]',
      violet: 'bg-[#FF5A36]',
    }[accent] || 'bg-[#FF5A36]'

  return (
    <div className="rounded-xl bg-[#131317] border border-white/[0.08] px-4 py-2.5 transition-colors">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${dotColor}`} />
          <span className="text-[10px] font-mono uppercase tracking-[0.12em] text-[#726F69] shrink-0">
            Guia
          </span>
          <span className="text-xs font-medium text-[#E5E1D8] truncate">{title}</span>
          {!collapsed && subtitle && (
            <span className="hidden md:inline text-[11px] text-[#726F69] truncate">— {subtitle}</span>
          )}
        </div>
        <button
          type="button"
          onClick={toggle}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white/[0.04] hover:bg-white/[0.08] border border-white/[0.08] text-[11px] font-medium text-[#CAC5BC] cursor-pointer shrink-0 transition-colors"
        >
          <BookOpen className="w-3 h-3 text-[#9B978F]" />
          {collapsed ? (
            <>
              Passo a passo <ChevronDown className="w-3 h-3" />
            </>
          ) : (
            <>
              Recolher <ChevronUp className="w-3 h-3" />
            </>
          )}
        </button>
      </div>

      {!collapsed && (
        <div className="mt-3 pt-3 border-t border-white/[0.07] space-y-2.5">
          {steps.length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
              {steps.map((st, idx) => (
                <div
                  key={idx}
                  className="p-3 rounded-xl bg-[#0D0D10] border border-white/[0.06] flex items-start gap-2.5"
                >
                  <span className="font-mono text-[11px] font-bold text-[#FF7C59] shrink-0 mt-0.5">
                    0{idx + 1}
                  </span>
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-[#F4F1EA]">{st.title}</div>
                    <div className="text-[11px] text-[#9B978F] leading-relaxed mt-0.5">{st.desc}</div>
                  </div>
                </div>
              ))}
            </div>
          )}
          {tip && (
            <div className="flex items-start gap-2 text-[11px] text-amber-200/90 bg-amber-500/[0.07] border border-amber-500/20 rounded-xl px-3 py-2">
              <Lightbulb className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
              <span>{tip}</span>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
