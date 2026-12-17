import { useEffect, useRef, useState } from 'react'
import { HelpCircle } from 'lucide-react'

/**
 * Tooltip / Popover explicativo reutilizável (?) para traduzir qualquer termo técnico
 * em linguagem simples para novos usuários.
 */
export default function HelpTip({ title, text, align = 'left' }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)

  useEffect(() => {
    if (!open) return
    const onDocClick = (e) => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false)
    }
    document.addEventListener('mousedown', onDocClick)
    return () => document.removeEventListener('mousedown', onDocClick)
  }, [open])

  return (
    <span ref={ref} className="relative inline-flex items-center align-middle ml-1">
      <button
        type="button"
        onClick={(e) => {
          e.preventDefault()
          e.stopPropagation()
          setOpen((v) => !v)
        }}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        aria-label={title || 'Ajuda'}
        className="text-zinc-500 hover:text-violet-300 transition-colors cursor-pointer focus:outline-none"
      >
        <HelpCircle className="w-3.5 h-3.5" />
      </button>
      {open && (
        <div
          className={`absolute z-50 bottom-full mb-2 w-64 sm:w-72 p-3 rounded-xl bg-zinc-900 border border-violet-500/40 shadow-2xl shadow-black/80 text-left pointer-events-none ${
            align === 'right' ? 'right-0' : 'left-0'
          }`}
        >
          {title && <div className="text-[11px] font-bold text-violet-200 mb-1">{title}</div>}
          <div className="text-[11px] text-zinc-300 leading-relaxed font-normal">{text}</div>
        </div>
      )}
    </span>
  )
}
