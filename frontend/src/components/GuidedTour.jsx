import { useEffect, useLayoutEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  Sparkles,
  ChevronRight,
  ChevronLeft,
  X,
  Compass,
  PlugZap,
  CheckCircle2,
} from 'lucide-react'

const TOUR_STEPS = [
  {
    id: 'welcome',
    target: null,
    tab: 'home',
    badge: 'BEM-VINDO AO STUDIO PRO',
    title: 'Conheça o ClipForge AI em 1 minuto',
    desc: 'Vamos fazer um tour rápido pelos pontos-chave do estúdio: onde criar conteúdo, como legendar com precisão, como automatizar postagens e como conectar Instagram + Facebook com Token Permanente (♾️).',
    tip: 'Você pode usar as setas ← → do teclado ou sair a qualquer momento com ESC.',
  },
  {
    id: 'quick-drop',
    target: 'quick-drop',
    tab: 'home',
    badge: 'ENTRADA RÁPIDA · ESTILO OPUSCLIP',
    title: 'Cole um link e comece na hora',
    desc: 'Tem um link do YouTube, Instagram, TikTok ou Facebook? Cole direto nesta barra do Início para gerar cortes virais 9:16 com IA ou baixar o vídeo limpo de metadados para sua Biblioteca em 1 clique.',
  },
  {
    id: 'sidebar-factories',
    target: 'sidebar-factories',
    tab: 'home',
    badge: 'AS 5 FÁBRICAS DE CONTEÚDO',
    title: 'Cada tipo de conteúdo no seu lugar',
    desc: '1) Cortes Longos (YouTube/lives) · 2) Radar Viral (vídeos em alta por nicho) · 3) Novelas & Séries IA (100% original com Voz IA) · 4) Posts de Imagem (195 países + Brasil com fontes reais) · 5) Baixar Vídeos.',
  },
  {
    id: 'sidebar-production',
    target: 'sidebar-production',
    tab: 'home',
    badge: 'PRODUÇÃO, LEGENDAS & AUTOMAÇÃO',
    title: 'Edite, legende e publique no piloto automático',
    desc: 'Na Biblioteca você revisa e gera legendas estilo YouTube Studio (Whisper large-v3-turbo com waveform). No Estúdio Visual ajusta cortes, filtros e músicas. Em Publicar & Agenda posta ou agenda na nuvem da Meta — e no Piloto Automático tudo roda sozinho!',
  },
  {
    id: 'active-profile',
    target: 'active-profile',
    tab: 'home',
    badge: 'SUAS PÁGINAS & CONEXÃO META',
    title: 'Troque de página e conecte suas redes',
    desc: 'Aqui você alterna entre quantas páginas quiser (cada uma com sua logo, capa travável de Reels e redes conectadas). Clique no botão de conexão ao lado para abrir o Assistente Pro de 5 passos (com Raio-X do Token Permanente).',
  },
  {
    id: 'cmd-k',
    target: 'cmd-k',
    tab: 'home',
    badge: 'PRODUTIVIDADE PRO · CTRL + K',
    title: 'Busca rápida de qualquer tela',
    desc: 'Pressione Ctrl + K (ou clique aqui) para abrir o Command Palette: pule para qualquer ferramenta, abra o Assistente Meta, reinicie o servidor ou encontre um vídeo da sua Biblioteca sem precisar caçar menus.',
  },
  {
    id: 'server-help',
    target: 'server-help',
    tab: 'home',
    badge: 'AJUDA & CONTROLE LOCAL',
    title: 'Guia contextual e controle do servidor',
    desc: 'O botão Ajuda mostra dicas exatas da tela em que você está (e permite refazer este tour quando quiser). Ao lado, você vê se o servidor local está online (bolinha verde) e pode reiniciar ou encerrar para economizar memória.',
    isLast: true,
  },
]

export default function GuidedTour({ open, onClose, onNavigate, onOpenConnectWizard }) {
  const [idx, setIdx] = useState(0)
  const [rect, setRect] = useState(null)

  const step = TOUR_STEPS[idx] || TOUR_STEPS[0]

  useEffect(() => {
    if (!open) return
    setIdx(0)
  }, [open])

  // Garante que estamos na aba esperada pelo passo atual
  useEffect(() => {
    if (!open || !step.tab) return
    onNavigate?.(step.tab)
  }, [open, step.tab])

  const measureTarget = () => {
    if (!open || !step.target) {
      setRect(null)
      return
    }
    const el = document.querySelector(`[data-tour="${step.target}"]`)
    if (!el) {
      setRect(null)
      return
    }
    el.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'nearest' })
    const r = el.getBoundingClientRect()
    if (r.width === 0 && r.height === 0) {
      setRect(null)
      return
    }
    setRect({
      top: r.top,
      left: r.left,
      width: r.width,
      height: r.height,
      bottom: r.bottom,
      right: r.right,
    })
  }

  useLayoutEffect(() => {
    if (!open) return
    const t1 = setTimeout(measureTarget, 80)
    const t2 = setTimeout(measureTarget, 320)
    const onResizeOrScroll = () => measureTarget()
    window.addEventListener('resize', onResizeOrScroll)
    window.addEventListener('scroll', onResizeOrScroll, true)
    return () => {
      clearTimeout(t1)
      clearTimeout(t2)
      window.removeEventListener('resize', onResizeOrScroll)
      window.removeEventListener('scroll', onResizeOrScroll, true)
    }
  }, [open, idx])

  useEffect(() => {
    if (!open) return
    const onKey = (e) => {
      if (e.key === 'Escape') {
        finishTour()
      } else if (e.key === 'ArrowRight' || e.key === 'Enter') {
        e.preventDefault()
        if (idx < TOUR_STEPS.length - 1) setIdx((i) => i + 1)
        else finishTour()
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault()
        setIdx((i) => Math.max(0, i - 1))
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, idx])

  const finishTour = () => {
    try {
      localStorage.setItem('clipforge_tour_seen_v2', '1')
    } catch {
      // ignora
    }
    onClose?.()
  }

  if (!open) return null

  const vw = typeof window !== 'undefined' ? window.innerWidth : 1280
  const vh = typeof window !== 'undefined' ? window.innerHeight : 800
  const cardW = Math.min(390, vw - 24)
  const cardEstH = 260

  let cardStyle = {}
  if (rect) {
    // Escolhe a posição mais confortável (direita, abaixo, acima ou esquerda) sem vazar da tela
    const spaceRight = vw - rect.right
    const spaceBelow = vh - rect.bottom
    const spaceAbove = rect.top
    let left = Math.max(12, Math.min(vw - cardW - 12, rect.left))
    let top = rect.bottom + 16

    if (rect.width < 320 && spaceRight >= cardW + 24) {
      left = rect.right + 18
      top = Math.max(16, Math.min(vh - cardEstH - 16, rect.top))
    } else if (spaceBelow >= cardEstH + 20) {
      top = rect.bottom + 16
      left = Math.max(12, Math.min(vw - cardW - 12, rect.left + rect.width / 2 - cardW / 2))
    } else if (spaceAbove >= cardEstH + 20) {
      top = Math.max(16, rect.top - cardEstH - 16)
      left = Math.max(12, Math.min(vw - cardW - 12, rect.left + rect.width / 2 - cardW / 2))
    } else {
      top = Math.max(16, Math.min(vh - cardEstH - 16, (vh - cardEstH) / 2))
      left = Math.max(12, Math.min(vw - cardW - 12, (vw - cardW) / 2))
    }

    cardStyle = {
      position: 'fixed',
      top: `${top}px`,
      left: `${left}px`,
      width: `${cardW}px`,
    }
  } else {
    cardStyle = {
      position: 'fixed',
      top: '50%',
      left: '50%',
      transform: 'translate(-50%, -50%)',
      width: `${Math.min(460, vw - 24)}px`,
    }
  }

  return createPortal(
    <div className="fixed inset-0 z-[70] pointer-events-auto">
      {/* Backdrop escuro com recorte spotlight luminoso */}
      {rect ? (
        <div
          onClick={finishTour}
          className="fixed rounded-2xl pointer-events-auto transition-all duration-300 ease-out"
          style={{
            top: `${Math.max(4, rect.top - 6)}px`,
            left: `${Math.max(4, rect.left - 6)}px`,
            width: `${rect.width + 12}px`,
            height: `${rect.height + 12}px`,
            boxShadow: '0 0 0 9999px rgba(4, 4, 10, 0.78), 0 0 0 2px rgba(139, 92, 246, 0.9), 0 0 32px rgba(139, 92, 246, 0.45)',
          }}
        />
      ) : (
        <div
          onClick={finishTour}
          className="fixed inset-0 bg-black/75 backdrop-blur-xs"
        />
      )}

      {/* Cartão Flutuante do Passo */}
      <div
        style={cardStyle}
        className="z-[75] rounded-2xl bg-[#0e0e18] border border-violet-500/45 shadow-[0_24px_70px_rgba(0,0,0,0.9)] p-5 space-y-4 transition-all duration-300"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1.5 min-w-0">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-violet-500/15 border border-violet-400/35 text-[10px] font-bold text-violet-200 tracking-wide">
              <Compass className="w-3 h-3 text-violet-300" />
              {step.badge}
            </span>
            <h3 className="text-base font-extrabold text-white tracking-tight leading-snug">
              {step.title}
            </h3>
          </div>
          <button
            type="button"
            onClick={finishTour}
            className="p-1.5 rounded-lg hover:bg-white/10 text-zinc-400 hover:text-white cursor-pointer shrink-0"
            title="Pular tour (ESC)"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <p className="text-xs text-zinc-300 leading-relaxed">{step.desc}</p>

        {step.tip && (
          <div className="px-3 py-2 rounded-xl bg-zinc-950/90 border border-white/8 text-[11px] text-zinc-400 flex items-center gap-2">
            <Sparkles className="w-3.5 h-3.5 text-violet-400 shrink-0" />
            <span>{step.tip}</span>
          </div>
        )}

        {/* Indicadores de progresso */}
        <div className="flex items-center gap-1.5 pt-1">
          {TOUR_STEPS.map((s, i) => (
            <button
              key={s.id}
              type="button"
              onClick={() => setIdx(i)}
              className={`h-1.5 rounded-full transition-all cursor-pointer ${
                i === idx
                  ? 'w-6 bg-violet-500'
                  : i < idx
                  ? 'w-2.5 bg-emerald-500/70'
                  : 'w-2 bg-zinc-700 hover:bg-zinc-600'
              }`}
              title={`Ir para passo ${i + 1}`}
            />
          ))}
          <span className="ml-auto text-[11px] font-mono text-zinc-500">
            {idx + 1}/{TOUR_STEPS.length}
          </span>
        </div>

        {/* Botões */}
        <div className="flex items-center justify-between gap-2 pt-2 border-t border-white/8">
          {idx > 0 ? (
            <button
              type="button"
              onClick={() => setIdx((i) => Math.max(0, i - 1))}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-zinc-900 hover:bg-zinc-800 border border-white/8 text-xs font-semibold text-zinc-300 cursor-pointer"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              Voltar
            </button>
          ) : (
            <button
              type="button"
              onClick={finishTour}
              className="px-3 py-1.5 rounded-xl text-xs font-medium text-zinc-400 hover:text-zinc-200 cursor-pointer"
            >
              Pular tour
            </button>
          )}

          <div className="flex items-center gap-2">
            {step.isLast && onOpenConnectWizard && (
              <button
                type="button"
                onClick={() => {
                  finishTour()
                  onOpenConnectWizard()
                }}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-xs font-semibold cursor-pointer"
              >
                <PlugZap className="w-3.5 h-3.5" />
                Conectar Redes
              </button>
            )}

            {idx < TOUR_STEPS.length - 1 ? (
              <button
                type="button"
                onClick={() => setIdx((i) => i + 1)}
                className="inline-flex items-center gap-1 px-4 py-1.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-bold shadow-lg shadow-violet-950/50 cursor-pointer"
              >
                Próximo
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            ) : (
              <button
                type="button"
                onClick={finishTour}
                className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:opacity-95 text-white text-xs font-bold cursor-pointer"
              >
                <CheckCircle2 className="w-3.5 h-3.5" />
                Começar!
              </button>
            )}
          </div>
        </div>
      </div>
    </div>,
    document.body
  )
}
