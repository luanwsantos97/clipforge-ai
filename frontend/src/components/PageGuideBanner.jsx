import { useState } from 'react'
import { Sparkles, ChevronDown, ChevronUp, Lightbulb } from 'lucide-react'

/**
 * Guia colapsável de 3 passos no topo de cada tela principal.
 * Para iniciantes: explica exatamente o que fazer na ordem certa.
 * Para usuários avançados: recolhe em 1 clique e fica salvo no localStorage.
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
      return localStorage.getItem(lsKey) === '1'
    } catch {
      return false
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

  const palette = {
    violet: {
      box: 'from-violet-950/35 via-zinc-900/80 to-zinc-900/70 border-violet-500/30',
      badge: 'bg-violet-600/25 text-violet-200 border-violet-500/40',
      num: 'bg-violet-600 text-white',
    },
    emerald: {
      box: 'from-emerald-950/35 via-zinc-900/80 to-zinc-900/70 border-emerald-500/30',
      badge: 'bg-emerald-600/25 text-emerald-200 border-emerald-500/40',
      num: 'bg-emerald-600 text-white',
    },
    sky: {
      box: 'from-sky-950/35 via-zinc-900/80 to-zinc-900/70 border-sky-500/30',
      badge: 'bg-sky-600/25 text-sky-200 border-sky-500/40',
      num: 'bg-sky-600 text-white',
    },
    fuchsia: {
      box: 'from-fuchsia-950/35 via-zinc-900/80 to-zinc-900/70 border-fuchsia-500/30',
      badge: 'bg-fuchsia-600/25 text-fuchsia-200 border-fuchsia-500/40',
      num: 'bg-fuchsia-600 text-white',
    },
  }[accent] || {
    box: 'from-violet-950/35 via-zinc-900/80 to-zinc-900/70 border-violet-500/30',
    badge: 'bg-violet-600/25 text-violet-200 border-violet-500/40',
    num: 'bg-violet-600 text-white',
  }

  return (
    <div className={`rounded-2xl bg-gradient-to-r ${palette.box} border px-4 py-3 transition-all`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold uppercase border shrink-0 ${palette.badge}`}>
            <Sparkles className="w-3 h-3" />
            Como funciona
          </span>
          <span className="text-xs font-semibold text-zinc-100 truncate">{title}</span>
          {!collapsed && subtitle && (
            <span className="hidden md:inline text-[11px] text-zinc-400 truncate">— {subtitle}</span>
          )}
        </div>
        <button
          type="button"
          onClick={toggle}
          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-950/70 hover:bg-zinc-800 border border-zinc-800 text-[11px] font-medium text-zinc-300 cursor-pointer shrink-0"
        >
          {collapsed ? (
            <>
              Ver passo a passo <ChevronDown className="w-3.5 h-3.5" />
            </>
          ) : (
            <>
              Ocultar guia <ChevronUp className="w-3.5 h-3.5" />
            </>
          )}
        </button>
      </div>

      {!collapsed && (
        <div className="mt-3 pt-3 border-t border-zinc-800/70 space-y-2.5">
          {steps.length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
              {steps.map((st, idx) => (
                <div
                  key={idx}
                  className="p-2.5 rounded-xl bg-zinc-950/65 border border-zinc-800/80 flex items-start gap-2.5"
                >
                  <span className={`w-5 h-5 rounded-full text-[11px] font-bold flex items-center justify-center shrink-0 mt-0.5 ${palette.num}`}>
                    {idx + 1}
                  </span>
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-zinc-100">{st.title}</div>
                    <div className="text-[11px] text-zinc-400 leading-relaxed mt-0.5">{st.desc}</div>
                  </div>
                </div>
              ))}
            </div>
          )}
          {tip && (
            <div className="flex items-start gap-2 text-[11px] text-amber-200/90 bg-amber-950/25 border border-amber-600/30 rounded-xl px-3 py-2">
              <Lightbulb className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
              <span>{tip}</span>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
