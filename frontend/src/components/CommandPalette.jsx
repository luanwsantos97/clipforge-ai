import { useEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  Search,
  Scissors,
  Radar,
  Clapperboard,
  Image as ImageIcon,
  Download,
  Film,
  Sliders,
  CalendarClock,
  Bot,
  LayoutTemplate,
  Settings,
  Home,
  PlugZap,
  Compass,
  HelpCircle,
  RotateCw,
  CornerDownLeft,
  X,
} from 'lucide-react'
import { api } from '../api/client'

export default function CommandPalette({
  open,
  onClose,
  onNavigate,
  onOpenConnectWizard,
  onStartTour,
  onOpenHelp,
  onRestartServer,
  onScheduleClip,
}) {
  const [query, setQuery] = useState('')
  const [activeIdx, setActiveIdx] = useState(0)
  const [recentClips, setRecentClips] = useState([])
  const inputRef = useRef(null)

  useEffect(() => {
    if (!open) return
    setQuery('')
    setActiveIdx(0)
    setTimeout(() => inputRef.current?.focus(), 20)
    api
      .listClips()
      .then((res) => setRecentClips((res?.clips || []).slice(0, 8)))
      .catch(() => {})
  }, [open])

  const items = useMemo(() => {
    const baseActions = [
      {
        id: 'act_connect',
        group: 'Ações Rápidas',
        label: 'Conectar Instagram + Facebook (Assistente Pro)',
        sub: 'Passo a passo sem furos com Token Permanente ♾️ e Raio-X',
        icon: PlugZap,
        color: 'text-emerald-400',
        run: () => onOpenConnectWizard?.(),
      },
      {
        id: 'act_tour',
        group: 'Ações Rápidas',
        label: 'Iniciar Tour Interativo Guiado',
        sub: 'Conheça todas as áreas do estúdio em 1 minuto',
        icon: Compass,
        color: 'text-violet-400',
        run: () => onStartTour?.(),
      },
      {
        id: 'act_help',
        group: 'Ações Rápidas',
        label: 'Abrir Central de Ajuda & FAQ',
        sub: 'Dicas contextuais e soluções rápidas',
        icon: HelpCircle,
        color: 'text-sky-400',
        run: () => onOpenHelp?.(),
      },
      {
        id: 'act_restart',
        group: 'Ações Rápidas',
        label: 'Reiniciar Servidor Local ClipForge',
        sub: 'Recarrega backend Python em segundo plano',
        icon: RotateCw,
        color: 'text-amber-400',
        run: () => onRestartServer?.(),
      },
      // Navegação
      { id: 'nav_home', group: 'Navegação', label: 'Início (Painel Studio)', sub: 'Visão geral, entrada rápida e projetos recentes', icon: Home, color: 'text-zinc-300', run: () => onNavigate('home') },
      { id: 'nav_clips', group: 'Navegação', label: '1. Cortes de Vídeos Longos', sub: 'YouTube / podcasts → cortes 9:16 virais', icon: Scissors, color: 'text-violet-400', run: () => onNavigate('clips_factory') },
      { id: 'nav_radar', group: 'Navegação', label: '2. Radar Viral & Vídeos', sub: 'Descobrir virais por nicho e adaptar', icon: Radar, color: 'text-sky-400', run: () => onNavigate('adapt_hub') },
      { id: 'nav_series', group: 'Navegação', label: '3. Novelas & Séries IA', sub: 'Séries em capítulos 100% originais com Voz IA', icon: Clapperboard, color: 'text-fuchsia-400', run: () => onNavigate('ai_series') },
      { id: 'nav_img', group: 'Navegação', label: '4. Posts de Imagem', sub: 'Curiosidades verificadas com fontes (195 países + Brasil)', icon: ImageIcon, color: 'text-emerald-400', run: () => onNavigate('image_posts') },
      { id: 'nav_dl', group: 'Navegação', label: '5. Baixar Vídeos Direto', sub: 'TikTok, YouTube, Instagram e Facebook limpos', icon: Download, color: 'text-cyan-400', run: () => onNavigate('downloader') },
      { id: 'nav_gal', group: 'Navegação', label: 'Biblioteca de Vídeos', sub: 'Editar, legendar (YouTube Studio) e exportar', icon: Film, color: 'text-violet-300', run: () => onNavigate('gallery') },
      { id: 'nav_studio', group: 'Navegação', label: 'Estúdio Visual', sub: 'Aparar, velocidade, filtros, música e Voz IA', icon: Sliders, color: 'text-fuchsia-300', run: () => onNavigate('studio') },
      { id: 'nav_pub', group: 'Navegação', label: 'Publicar & Agenda', sub: 'Capa Reels, música por vídeo e nuvem Meta', icon: CalendarClock, color: 'text-sky-300', run: () => onNavigate('publish') },
      { id: 'nav_auto', group: 'Navegação', label: 'Piloto Automático', sub: 'Automações recorrentes por nicho e fila', icon: Bot, color: 'text-emerald-300', run: () => onNavigate('automations') },
      { id: 'nav_pages', group: 'Navegação', label: 'Páginas & Redes', sub: 'Logos IA, Capa Reels e conexões sociais', icon: LayoutTemplate, color: 'text-emerald-300', run: () => onNavigate('pages') },
      { id: 'nav_set', group: 'Navegação', label: 'Configurações & IA', sub: 'Chaves de IA, Whisper, Legendas Virais e Cache', icon: Settings, color: 'text-zinc-400', run: () => onNavigate('settings') },
    ]

    const clipActions = recentClips.map((c) => ({
      id: `clip_${c.id}`,
      group: 'Vídeos Recentes (clique para Publicar)',
      label: (c.page_template?.header_text || c.title || c.id).slice(0, 68),
      sub: `${c.duration || 0}s · ${c.published ? '✓ Publicado' : 'Pronto para publicar'}`,
      icon: Film,
      color: c.published ? 'text-emerald-400' : 'text-violet-400',
      run: () => onScheduleClip?.(c.id),
    }))

    const all = [...baseActions, ...clipActions]
    const q = query.trim().toLowerCase()
    if (!q) return all
    return all.filter(
      (it) => it.label.toLowerCase().includes(q) || it.sub.toLowerCase().includes(q) || it.group.toLowerCase().includes(q)
    )
  }, [query, recentClips])

  useEffect(() => {
    setActiveIdx(0)
  }, [query])

  useEffect(() => {
    if (!open) return
    const onKey = (e) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        onClose()
      } else if (e.key === 'ArrowDown') {
        e.preventDefault()
        setActiveIdx((i) => (items.length ? (i + 1) % items.length : 0))
      } else if (e.key === 'ArrowUp') {
        e.preventDefault()
        setActiveIdx((i) => (items.length ? (i - 1 + items.length) % items.length : 0))
      } else if (e.key === 'Enter' && items[activeIdx]) {
        e.preventDefault()
        const chosen = items[activeIdx]
        onClose()
        chosen.run()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, items, activeIdx, onClose])

  if (!open) return null

  const groups = []
  for (const it of items) {
    let g = groups.find((x) => x.name === it.group)
    if (!g) {
      g = { name: it.group, list: [] }
      groups.push(g)
    }
    g.list.push(it)
  }

  let flatCursor = -1

  return createPortal(
    <div
      className="fixed inset-0 z-[65] bg-black/75 backdrop-blur-sm flex items-start justify-center pt-[10vh] px-3"
      onClick={onClose}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-xl rounded-2xl bg-[#131317] border border-white/14 shadow-[0_28px_80px_rgba(0,0,0,0.92)] overflow-hidden"
      >
        <div className="px-4 py-3.5 border-b border-white/[0.08] flex items-center gap-3">
          <Search className="w-4 h-4 text-[#FF5A36] shrink-0" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Buscar ferramenta, ação ou vídeo (ex.: conectar, radar, legendas, publicar...)"
            className="flex-1 bg-transparent text-sm text-[#F4F1EA] placeholder:text-[#726F69] focus:outline-none focus:shadow-none"
          />
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded-lg hover:bg-white/10 text-zinc-400 hover:text-white cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-[58vh] overflow-y-auto p-2 space-y-3">
          {items.length === 0 ? (
            <div className="py-10 text-center text-xs text-zinc-500">
              Nenhum comando ou vídeo encontrado para "{query}".
            </div>
          ) : (
            groups.map((grp) => (
              <div key={grp.name} className="space-y-0.5">
                <div className="px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-zinc-500">
                  {grp.name}
                </div>
                {grp.list.map((it) => {
                  flatCursor += 1
                  const myIdx = flatCursor
                  const Icon = it.icon
                  const isAct = myIdx === activeIdx
                  return (
                    <button
                      key={it.id}
                      type="button"
                      onMouseEnter={() => setActiveIdx(myIdx)}
                      onClick={() => {
                        onClose()
                        it.run()
                      }}
                      className={`w-full px-3 py-2.5 rounded-xl flex items-center gap-3 text-left cursor-pointer transition-colors ${
                        isAct
                          ? 'bg-violet-600/20 border border-violet-500/40 text-white'
                          : 'border border-transparent text-zinc-300 hover:bg-white/5'
                      }`}
                    >
                      <div className="w-8 h-8 rounded-lg bg-zinc-900 border border-white/8 flex items-center justify-center shrink-0">
                        <Icon className={`w-4 h-4 ${it.color}`} />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="text-xs font-semibold truncate">{it.label}</div>
                        <div className="text-[11px] text-zinc-400 truncate">{it.sub}</div>
                      </div>
                      {isAct && <CornerDownLeft className="w-3.5 h-3.5 text-violet-300 shrink-0" />}
                    </button>
                  )
                })}
              </div>
            ))
          )}
        </div>

        <div className="px-4 py-2 border-t border-white/8 bg-zinc-950/80 flex items-center justify-between text-[10px] text-zinc-500">
          <div className="flex items-center gap-3">
            <span>↑↓ navegar</span>
            <span>↵ abrir</span>
            <span>ESC fechar</span>
          </div>
          <span className="font-mono text-violet-300/80">ClipForge Command · Ctrl+K</span>
        </div>
      </div>
    </div>,
    document.body
  )
}
