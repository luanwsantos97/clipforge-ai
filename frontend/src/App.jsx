import { useEffect, useRef, useState } from 'react'
import {
  Scissors,
  Sliders,
  Film,
  CalendarClock,
  Settings,
  LayoutTemplate,
  CheckCircle2,
  AlertCircle,
  Menu,
  X,
  Radar,
  Clapperboard,
  Home,
  Image as ImageIcon,
  HelpCircle,
  Loader2,
  RefreshCw,
  Power,
  RotateCw,
  Download,
  Bot,
  Search,
  Compass,
  PlugZap,
  PanelLeftClose,
  PanelLeftOpen,
  ChevronRight,
} from 'lucide-react'
import { api } from './api/client'
import HelpDrawer from './components/HelpDrawer'
import GuidedTour from './components/GuidedTour'
import CommandPalette from './components/CommandPalette'
import SocialConnectWizard from './components/SocialConnectWizard'
import HomeHubPage from './pages/HomeHubPage'
import AdaptHubPage from './pages/AdaptHubPage'
import PipelinePage from './pages/PipelinePage'
import AIVideoCreatorPage from './pages/AIVideoCreatorPage'
import ImagePostsPage from './pages/ImagePostsPage'
import DownloaderPage from './pages/DownloaderPage'
import StudioPage from './pages/StudioPage'
import GalleryPage from './pages/GalleryPage'
import PagesManagerPage from './pages/PagesManagerPage'
import PublishPage from './pages/PublishPage'
import AutomationsPage from './pages/AutomationsPage'
import SettingsPage from './pages/SettingsPage'

/** Marca geométrica autoral do ClipForge Studio (lâmina de corte + tally REC) */
function ClipForgeMark({ className = 'w-8 h-8' }) {
  return (
    <svg viewBox="0 0 36 36" fill="none" className={className} aria-hidden="true">
      <rect width="36" height="36" rx="9" fill="#18181D" />
      <rect x="0.75" y="0.75" width="34.5" height="34.5" rx="8.25" stroke="#F4F1EA" strokeOpacity="0.14" strokeWidth="1.5" />
      <path d="M11 10.5H19.5L16.5 17.5H25L15 26.5L17.2 19.2H10L11 10.5Z" fill="#F4F1EA" />
      <circle cx="26.5" cy="10.5" r="2.75" fill="#FF5A36" />
    </svg>
  )
}

const NAV_GROUPS = [
  {
    title: 'Painel',
    short: 'Geral',
    items: [
      {
        id: 'home',
        label: 'Início',
        subtitle: 'Visão geral, entrada rápida e produção recente',
        icon: Home,
      },
    ],
  },
  {
    title: 'Fábricas',
    short: 'Fábricas',
    items: [
      {
        id: 'clips_factory',
        step: '01',
        label: 'Cortes Longos',
        subtitle: 'YouTube, podcasts e desenhos → cortes verticais 9:16 com legendas',
        icon: Scissors,
      },
      {
        id: 'adapt_hub',
        step: '02',
        label: 'Radar Viral',
        subtitle: 'Descoberta de virais 100k–100M+ views em 23 nichos para repost',
        icon: Radar,
      },
      {
        id: 'ai_series',
        step: '03',
        label: 'Novelas & Séries IA',
        subtitle: 'Séries em capítulos e retrô 100% originais com Voz IA e trilha',
        icon: Clapperboard,
      },
      {
        id: 'image_posts',
        step: '04',
        label: 'Posts de Imagem',
        subtitle: 'Curiosidades verificadas com fontes de 195 países + 27 estados BR',
        icon: ImageIcon,
      },
      {
        id: 'downloader',
        step: '05',
        label: 'Baixar Vídeos',
        subtitle: 'TikTok, YouTube, Instagram e Facebook limpos direto na Biblioteca',
        icon: Download,
      },
    ],
  },
  {
    title: 'Produção',
    short: 'Produção',
    items: [
      {
        id: 'gallery',
        label: 'Biblioteca',
        subtitle: 'Organize, legende no padrão YouTube Studio, edite e agende em massa',
        icon: Film,
      },
      {
        id: 'studio',
        label: 'Estúdio Visual',
        subtitle: 'Aparar, velocidade, cor, trilhas livres e narração com Voz IA',
        icon: Sliders,
      },
      {
        id: 'publish',
        label: 'Publicar & Agenda',
        subtitle: 'Prévia real, capa travável do Reels, música por vídeo e nuvem Meta',
        icon: CalendarClock,
      },
      {
        id: 'automations',
        label: 'Piloto Automático',
        subtitle: 'Rotinas programadas por nicho, novelas em série e fila contínua',
        icon: Bot,
      },
    ],
  },
  {
    title: 'Marca & Sistema',
    short: 'Sistema',
    items: [
      {
        id: 'pages',
        label: 'Páginas & Redes',
        subtitle: 'Identidade, logos, capa Reels e tokens permanentes Meta / TikTok / YT',
        icon: LayoutTemplate,
      },
      {
        id: 'settings',
        label: 'Configurações',
        subtitle: 'Motores de IA, fontes do Radar, legendas virais, GPU e cache',
        icon: Settings,
      },
    ],
  },
]

const ALL_ITEMS = NAV_GROUPS.flatMap((g) =>
  g.items.map((it) => ({ ...it, groupTitle: g.title }))
)

export default function App() {
  const [activeTab, setActiveTab] = useState('home')
  const [settingsSubTab, setSettingsSubTab] = useState('ai')
  const [settings, setSettings] = useState(null)
  const [serverOnline, setServerOnline] = useState(true)
  const [pipelineStatus, setPipelineStatus] = useState(null)
  const [sourceInput, setSourceInput] = useState('')
  const [preselectedClipIds, setPreselectedClipIds] = useState([])
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => {
    try {
      return localStorage.getItem('clipforge_sidebar_collapsed') === '1'
    } catch {
      return false
    }
  })
  const [helpOpen, setHelpOpen] = useState(false)
  const [tourOpen, setTourOpen] = useState(false)
  const [cmdOpen, setCmdOpen] = useState(false)
  const [connectWizardOpen, setConnectWizardOpen] = useState(false)
  const [wizardDraftProfile, setWizardDraftProfile] = useState(null)
  const [navCounts, setNavCounts] = useState({ clips: 0, scheduled: 0 })
  const [serverAction, setServerAction] = useState(null) // null | 'restarting' | 'stopped'
  const [toast, setToast] = useState(null)
  const toastTimerRef = useRef(null)

  const toggleSidebarCollapsed = () => {
    setSidebarCollapsed((prev) => {
      const next = !prev
      try {
        localStorage.setItem('clipforge_sidebar_collapsed', next ? '1' : '0')
      } catch {
        // ignora
      }
      return next
    })
  }

  // Atalho global Ctrl+K / Cmd+K para o Command Palette
  useEffect(() => {
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setCmdOpen((v) => !v)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const refreshNavCounts = async () => {
    try {
      const [cRes, jRes] = await Promise.all([
        api.listClips().catch(() => ({ clips: [] })),
        api.listPublishJobs().catch(() => ({ jobs: [] })),
      ])
      const cLen = (cRes?.clips || []).length
      const sLen = (jRes?.jobs || []).filter((j) =>
        ['scheduled', 'scheduled_meta', 'publishing'].includes(j.status)
      ).length
      setNavCounts({ clips: cLen, scheduled: sLen })
      try {
        if (!localStorage.getItem('clipforge_tour_seen_v2') && cLen === 0) {
          setTourOpen(true)
        }
      } catch {
        // ignora
      }
    } catch {
      // ignora
    }
  }

  useEffect(() => {
    refreshNavCounts()
  }, [activeTab])

  const handleRestartServer = async () => {
    if (serverAction) return
    setServerAction('restarting')
    try {
      await api.restartServer()
    } catch {
      // conexão pode fechar imediatamente durante reinício
    }
    const startMs = Date.now()
    const timer = setInterval(async () => {
      if (Date.now() - startMs > 25000) {
        clearInterval(timer)
        setServerAction(null)
        setServerOnline(false)
        notify('Demorou para reconectar. Clique em Iniciar no ícone da bandeja do Windows.', 'error')
        return
      }
      if (Date.now() - startMs < 1300) return
      try {
        await api.getHealth()
        clearInterval(timer)
        setServerAction(null)
        setServerOnline(true)
        await refreshSettings()
        notify('ClipForge Studio reiniciado com sucesso!')
      } catch {
        // ainda reiniciando...
      }
    }, 650)
  }

  const handleShutdownServer = async () => {
    if (serverAction) return
    if (
      !window.confirm(
        'Encerrar o servidor local do ClipForge agora? Isso interrompe o processo em segundo plano para economizar CPU/memória.'
      )
    ) {
      return
    }
    setServerAction('stopped')
    setServerOnline(false)
    try {
      await api.shutdownServer()
    } catch {
      // esperado quando o servidor encerra rápido
    }
  }

  const notify = (message, type = 'success') => {
    setToast({ message, type })
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current)
    toastTimerRef.current = setTimeout(() => setToast(null), 4500)
  }

  const refreshSettings = async () => {
    try {
      const data = await api.getSettings()
      setSettings(data)
      setServerOnline(true)
    } catch (err) {
      setServerOnline(false)
      notify(err.message, 'error')
    }
  }

  useEffect(() => {
    refreshSettings()
    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current)
    }
  }, [])

  useEffect(() => {
    let active = true
    const poll = async () => {
      try {
        const st = await api.getPipelineStatus()
        if (active) {
          setPipelineStatus(st)
          setServerOnline(true)
        }
      } catch {
        if (active) setServerOnline(false)
      }
    }
    poll()
    const id = setInterval(poll, 2000)
    return () => {
      active = false
      clearInterval(id)
    }
  }, [])

  const navigateTo = (tabId) => {
    if (tabId === 'viral') {
      setSettingsSubTab('viral')
      setActiveTab('settings')
    } else {
      if (tabId === 'settings') setSettingsSubTab('ai')
      setActiveTab(tabId)
    }
    setMobileMenuOpen(false)
    if (typeof window !== 'undefined') {
      window.scrollTo({ top: 0, behavior: 'instant' })
    }
  }

  const profiles = settings?.viral?.profiles || []
  const activeProfile =
    profiles.find((p) => p.id === settings?.viral?.active_profile_id) ||
    profiles[0] ||
    null

  const handleSwitchGlobalProfile = async (profileId) => {
    try {
      await api.updateSettings('viral', { active_profile_id: profileId || null })
      await refreshSettings()
      notify('Página ativa alterada!')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const currentMeta = ALL_ITEMS.find((i) => i.id === activeTab) || ALL_ITEMS[0]

  const goScheduleClip = (clipOrIds) => {
    const ids = Array.isArray(clipOrIds) ? clipOrIds : clipOrIds ? [clipOrIds] : []
    setPreselectedClipIds(ids)
    setActiveTab('publish')
  }

  const handleQuickLinkAction = (url, targetTab = 'clips_factory') => {
    setSourceInput(url)
    navigateTo(targetTab)
  }

  const openGlobalConnectWizard = () => {
    if (!activeProfile) {
      notify('Crie primeiro uma página em Páginas & Redes para conectar suas redes.', 'info')
      navigateTo('pages')
      return
    }
    setWizardDraftProfile({ ...activeProfile })
    setConnectWizardOpen(true)
  }

  const handleWizardUpdateDraft = (patch) => {
    setWizardDraftProfile((prev) => (prev ? { ...prev, ...patch } : prev))
  }

  const handleWizardSaveDraft = async () => {
    if (!wizardDraftProfile) return
    const nextProfiles = profiles.map((p) =>
      p.id === wizardDraftProfile.id ? { ...p, ...wizardDraftProfile } : p
    )
    await api.updateSettings('viral', { profiles: nextProfiles })
    await refreshSettings()
    notify('Conexão salva com sucesso!')
  }

  const metaConnectedCount =
    (activeProfile?.ig_user_id && activeProfile?.meta_access_token ? 1 : 0) +
    (activeProfile?.fb_page_id && (activeProfile?.fb_access_token || activeProfile?.meta_access_token) ? 1 : 0)

  const renderSidebar = (compact = false) => (
    <div className="flex flex-col h-full select-none">
      {/* Cabeçalho da Marca */}
      <div
        className={`h-14 border-b border-[var(--studio-hairline)] flex items-center shrink-0 ${
          compact ? 'justify-center px-2' : 'justify-between px-4'
        }`}
      >
        <button
          type="button"
          onClick={() => navigateTo('home')}
          className="flex items-center gap-2.5 cursor-pointer text-left group min-w-0"
          title="Ir para o Início"
        >
          <ClipForgeMark className="w-8 h-8 shrink-0 transition-transform duration-200 group-hover:scale-105" />
          {!compact && (
            <div className="min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="font-extrabold tracking-[-0.03em] text-[14px] text-[#F4F1EA] leading-none">
                  CLIPFORGE
                </span>
                <span className="px-1.5 py-[1px] rounded text-[9px] font-mono font-semibold uppercase tracking-wider bg-[#FF5A36]/15 text-[#FF8A6B] border border-[#FF5A36]/25">
                  PRO
                </span>
              </div>
              <div className="text-[10px] font-mono text-[#726F69] mt-1 tracking-wide truncate">
                ATELIER · LOCAL
              </div>
            </div>
          )}
        </button>

        {!compact && (
          <button
            type="button"
            onClick={toggleSidebarCollapsed}
            className="hidden lg:inline-flex p-1.5 rounded-lg text-[#726F69] hover:text-[#F4F1EA] hover:bg-white/[0.05] cursor-pointer transition-colors"
            title="Recolher barra lateral"
          >
            <PanelLeftClose className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Seletor de Página Ativa Integrado (Estilo Linear / Figma / Metricool) */}
      <div
        data-tour="active-profile"
        className={`border-b border-[var(--studio-hairline)] shrink-0 ${
          compact ? 'p-2 flex flex-col items-center gap-2' : 'p-3 space-y-2'
        }`}
      >
        {compact ? (
          <>
            <button
              type="button"
              onClick={openGlobalConnectWizard}
              className="relative cursor-pointer"
              title={activeProfile ? `${activeProfile.name} (${activeProfile.handle}) — Clique para conexões` : 'Conectar Página'}
            >
              {activeProfile?.avatar_filename ? (
                <img
                  src={`/api/viral/avatar/${activeProfile.avatar_filename}`}
                  alt=""
                  className="w-8 h-8 rounded-full object-cover ring-1 ring-white/15"
                />
              ) : (
                <div className="w-8 h-8 rounded-full bg-[#1D1D23] border border-white/12 flex items-center justify-center text-xs font-bold text-[#F4F1EA]">
                  {(activeProfile?.name || 'P')[0].toUpperCase()}
                </div>
              )}
              <span
                className={`absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 rounded-full border-2 border-[#101013] ${
                  metaConnectedCount === 2 ? 'bg-emerald-400' : 'bg-[#FF5A36]'
                }`}
              />
            </button>
            <button
              type="button"
              onClick={toggleSidebarCollapsed}
              className="p-1.5 rounded-lg text-[#726F69] hover:text-[#F4F1EA] hover:bg-white/[0.05] cursor-pointer"
              title="Expandir barra lateral"
            >
              <PanelLeftOpen className="w-4 h-4" />
            </button>
          </>
        ) : (
          <div className="rounded-xl bg-[#16161B] border border-white/[0.07] p-2.5 space-y-2">
            <div className="flex items-center gap-2.5">
              {activeProfile?.avatar_filename ? (
                <img
                  src={`/api/viral/avatar/${activeProfile.avatar_filename}`}
                  alt=""
                  className="w-8 h-8 rounded-lg object-cover ring-1 ring-white/15 shrink-0"
                />
              ) : (
                <div className="w-8 h-8 rounded-lg bg-[#222229] border border-white/10 flex items-center justify-center text-xs font-bold text-[#F4F1EA] shrink-0">
                  {(activeProfile?.name || 'P')[0].toUpperCase()}
                </div>
              )}
              <div className="min-w-0 flex-1">
                <div className="text-[9px] font-mono uppercase tracking-[0.12em] text-[#726F69]">
                  Página ativa
                </div>
                <select
                  value={activeProfile?.id || ''}
                  onChange={(e) => handleSwitchGlobalProfile(e.target.value)}
                  className="w-full bg-transparent text-xs font-semibold text-[#F4F1EA] focus:outline-none focus:shadow-none cursor-pointer truncate -ml-0.5 mt-0.5"
                  title="Alternar página ativa do estúdio"
                >
                  {profiles.length === 0 ? (
                    <option value="" className="bg-[#141418]">
                      Sem página ativa
                    </option>
                  ) : (
                    profiles.map((p) => (
                      <option key={p.id} value={p.id} className="bg-[#141418]">
                        {p.name}
                      </option>
                    ))
                  )}
                </select>
                {activeProfile?.handle && (
                  <div className="text-[10px] font-mono text-[#726F69] truncate">
                    {activeProfile.handle}
                  </div>
                )}
              </div>
            </div>

            <div className="flex items-center justify-between gap-2 pt-1.5 border-t border-white/[0.06]">
              <span className="inline-flex items-center gap-1.5 text-[10px] font-mono text-[#9B978F]">
                <span
                  className={`w-1.5 h-1.5 rounded-full ${
                    metaConnectedCount === 2
                      ? 'bg-emerald-400'
                      : metaConnectedCount === 1
                      ? 'bg-amber-400'
                      : 'bg-[#726F69]'
                  }`}
                />
                {metaConnectedCount === 2
                  ? 'IG + FB ativos'
                  : metaConnectedCount === 1
                  ? '1 rede conectada'
                  : 'Não conectado'}
              </span>
              <button
                type="button"
                onClick={openGlobalConnectWizard}
                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-semibold cursor-pointer transition-colors ${
                  metaConnectedCount === 2
                    ? 'bg-emerald-500/12 hover:bg-emerald-500/20 text-emerald-300 border border-emerald-500/25'
                    : 'bg-[#FF5A36]/15 hover:bg-[#FF5A36]/25 text-[#FFA087] border border-[#FF5A36]/30'
                }`}
                title="Abrir Assistente de Conexão Meta (IG + FB)"
              >
                <PlugZap className="w-2.5 h-2.5" />
                {metaConnectedCount === 2 ? 'Raio-X' : 'Conectar'}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Navegação Arquitetônica */}
      <nav className={`flex-1 overflow-y-auto py-3.5 space-y-4 ${compact ? 'px-2' : 'px-3'}`}>
        {NAV_GROUPS.map((group) => {
          const tourAttr =
            group.title === 'Fábricas'
              ? 'sidebar-factories'
              : group.title === 'Produção'
              ? 'sidebar-production'
              : undefined
          return (
            <div key={group.title} data-tour={tourAttr} className="space-y-0.5">
              {!compact && (
                <div className="px-2.5 pb-1.5 text-[10px] font-mono font-medium uppercase tracking-[0.14em] text-[#66635E]">
                  {group.title}
                </div>
              )}
              {group.items.map((item) => {
                const Icon = item.icon
                const active = activeTab === item.id
                const countBadge =
                  item.id === 'gallery' && navCounts.clips > 0
                    ? navCounts.clips
                    : item.id === 'publish' && navCounts.scheduled > 0
                    ? navCounts.scheduled
                    : null
                return (
                  <button
                    key={item.id}
                    onClick={() => navigateTo(item.id)}
                    title={compact ? item.label : undefined}
                    className={`relative w-full flex items-center rounded-lg text-[13px] transition-all cursor-pointer ${
                      compact ? 'justify-center p-2.5' : 'gap-2.5 px-2.5 py-[7px]'
                    } ${
                      active
                        ? 'bg-[#1B1B21] text-[#F4F1EA] font-semibold'
                        : 'text-[#9B978F] hover:text-[#F4F1EA] hover:bg-white/[0.035] font-medium'
                    }`}
                  >
                    {/* Indicador tally vertical 2px em Cinema Coral quando ativo */}
                    {active && (
                      <span className="absolute left-0 top-1.5 bottom-1.5 w-[2.5px] rounded-r-full bg-[#FF5A36]" />
                    )}

                    <Icon
                      className={`w-[15px] h-[15px] shrink-0 transition-colors ${
                        active ? 'text-[#FF5A36]' : 'text-[#726F69]'
                      }`}
                    />

                    {!compact && (
                      <>
                        <span className="truncate flex-1 text-left">{item.label}</span>
                        {item.step && !countBadge && (
                          <span
                            className={`text-[10px] font-mono tabular-nums ${
                              active ? 'text-[#FF7C59]' : 'text-[#52504C]'
                            }`}
                          >
                            {item.step}
                          </span>
                        )}
                        {countBadge !== null && (
                          <span
                            className={`px-1.5 py-[1px] rounded text-[10px] font-mono tabular-nums font-semibold ${
                              item.id === 'publish'
                                ? 'bg-sky-500/15 text-sky-300 border border-sky-500/25'
                                : 'bg-white/[0.06] text-[#CAC5BC]'
                            }`}
                          >
                            {countBadge}
                          </span>
                        )}
                      </>
                    )}
                  </button>
                )
              })}
            </div>
          )
        })}
      </nav>

      {/* Rodapé Técnico do Estúdio */}
      <div className={`border-t border-[var(--studio-hairline)] shrink-0 ${compact ? 'p-2 space-y-1.5' : 'p-3 space-y-2.5'}`}>
        {!compact ? (
          <>
            <div className="grid grid-cols-2 gap-1.5">
              <button
                type="button"
                onClick={() => {
                  setTourOpen(true)
                  setMobileMenuOpen(false)
                }}
                className="inline-flex items-center justify-center gap-1.5 py-1.5 px-2 rounded-lg bg-white/[0.04] hover:bg-white/[0.08] border border-white/[0.08] text-[#E5E1D8] text-[11px] font-medium cursor-pointer transition-colors"
              >
                <Compass className="w-3.5 h-3.5 text-[#FF7C59]" />
                Tour
              </button>
              <button
                type="button"
                onClick={() => {
                  setHelpOpen(true)
                  setMobileMenuOpen(false)
                }}
                className="inline-flex items-center justify-center gap-1.5 py-1.5 px-2 rounded-lg bg-white/[0.04] hover:bg-white/[0.08] border border-white/[0.08] text-[#E5E1D8] text-[11px] font-medium cursor-pointer transition-colors"
              >
                <HelpCircle className="w-3.5 h-3.5 text-[#9B978F]" />
                Guia
              </button>
            </div>
            <div className="flex items-center justify-between px-1 text-[10px] font-mono text-[#726F69]">
              <span className="truncate">
                IA <strong className="text-[#CAC5BC] uppercase">{settings?.ai?.provider || '—'}</strong>
              </span>
              <span className="text-[#343338]">|</span>
              <span className="truncate max-w-[110px]">
                ASR{' '}
                <strong className="text-[#CAC5BC]">
                  {settings?.transcription?.provider === 'local_whisper'
                    ? settings?.transcription?.whisper_model || 'local'
                    : settings?.transcription?.provider || '—'}
                </strong>
              </span>
            </div>
          </>
        ) : (
          <div className="flex flex-col items-center gap-1">
            <button
              type="button"
              onClick={() => setTourOpen(true)}
              className="p-2 rounded-lg text-[#9B978F] hover:text-[#F4F1EA] hover:bg-white/[0.06] cursor-pointer"
              title="Tour Interativo"
            >
              <Compass className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => setHelpOpen(true)}
              className="p-2 rounded-lg text-[#9B978F] hover:text-[#F4F1EA] hover:bg-white/[0.06] cursor-pointer"
              title="Central de Ajuda"
            >
              <HelpCircle className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </div>
  )

  return (
    <div className="studio-grain min-h-screen text-[#F4F1EA] flex relative">
      {/* Sidebar Desktop */}
      <aside
        className={`hidden lg:block shrink-0 border-r border-[var(--studio-hairline)] bg-[#101013]/95 backdrop-blur-md sticky top-0 h-screen transition-[width] duration-200 z-20 ${
          sidebarCollapsed ? 'w-[68px]' : 'w-[248px]'
        }`}
      >
        {renderSidebar(sidebarCollapsed)}
      </aside>

      {/* Drawer Mobile */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 bg-[#101013] border-r border-[var(--studio-hairline)] h-full relative z-10">
            <button
              onClick={() => setMobileMenuOpen(false)}
              className="absolute top-3.5 right-3.5 p-1.5 rounded-lg bg-[#1A1A20] text-[#9B978F] hover:text-white cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
            {renderSidebar(false)}
          </div>
          <div
            onClick={() => setMobileMenuOpen(false)}
            className="flex-1 bg-black/75 backdrop-blur-xs"
          />
        </div>
      )}

      {/* Coluna Principal */}
      <div className="flex-1 flex flex-col min-w-0 relative z-10">
        {/* Topbar Editorial Limpa (56px) */}
        <header className="sticky top-0 z-30 h-14 border-b border-[var(--studio-hairline)] bg-[#0B0B0D]/88 backdrop-blur-md px-4 sm:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-lg bg-[#16161B] border border-white/10 text-[#CAC5BC] cursor-pointer"
            >
              <Menu className="w-4 h-4" />
            </button>

            <div className="flex items-center gap-2 min-w-0">
              <span className="hidden sm:inline text-[11px] font-mono uppercase tracking-[0.12em] text-[#726F69] shrink-0">
                {currentMeta.groupTitle}
              </span>
              <ChevronRight className="hidden sm:inline w-3.5 h-3.5 text-[#3F3E44] shrink-0" />
              <h1 className="font-bold text-[15px] text-[#F4F1EA] truncate tracking-[-0.02em]">
                {currentMeta.label}
              </h1>
              {currentMeta.step && (
                <span className="hidden md:inline-block px-1.5 py-[1px] rounded bg-white/[0.05] border border-white/[0.08] text-[10px] font-mono text-[#9B978F]">
                  {currentMeta.step}
                </span>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {/* Progresso Vivo da Pipeline */}
            {pipelineStatus?.running && (
              <button
                onClick={() =>
                  setActiveTab((pipelineStatus?.batch_total || 0) > 0 ? 'adapt_hub' : 'clips_factory')
                }
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#FF5A36]/15 border border-[#FF5A36]/40 text-[#FFD3C4] text-xs font-mono font-semibold cursor-pointer"
                title="Acompanhar processamento em andamento"
              >
                <Loader2 className="w-3.5 h-3.5 animate-spin text-[#FF5A36]" />
                <span className="tabular-nums">{pipelineStatus.percent}%</span>
              </button>
            )}

            {/* Busca Rápida Command Palette (Ctrl+K) */}
            <button
              type="button"
              data-tour="cmd-k"
              onClick={() => setCmdOpen(true)}
              className="inline-flex items-center gap-2.5 px-3 py-1.5 rounded-lg bg-[#141418] hover:bg-[#1B1B21] border border-white/[0.09] hover:border-white/[0.16] text-xs text-[#9B978F] hover:text-[#F4F1EA] cursor-pointer transition-colors"
              title="Abrir busca rápida e comandos (Ctrl+K)"
            >
              <Search className="w-3.5 h-3.5 text-[#726F69]" />
              <span className="hidden md:inline">Comando rápido...</span>
              <span className="kbd-chip">Ctrl K</span>
            </button>

            {/* Controles do Motor Local + Ajuda */}
            <div data-tour="server-help" className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setHelpOpen(true)}
                className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[#141418] hover:bg-[#1B1B21] border border-white/[0.09] text-xs font-medium text-[#CAC5BC] hover:text-[#F4F1EA] cursor-pointer transition-colors"
                title="Abrir guia passo a passo"
              >
                <HelpCircle className="w-3.5 h-3.5 text-[#9B978F]" />
                <span className="hidden lg:inline">Ajuda</span>
              </button>

              <div className="inline-flex items-center gap-0.5 p-0.5 rounded-lg bg-[#141418] border border-white/[0.09]">
                <span
                  className="inline-flex items-center gap-1.5 pl-2 pr-1.5 text-[10px] font-mono text-[#9B978F]"
                  title={serverOnline ? 'Motor local ClipForge ativo' : 'Motor offline'}
                >
                  <span
                    className={`w-1.5 h-1.5 rounded-full ${
                      serverOnline
                        ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.65)]'
                        : 'bg-red-500'
                    }`}
                  />
                  <span className="hidden xl:inline">{serverOnline ? 'LIVE' : 'OFF'}</span>
                </span>
                <button
                  type="button"
                  onClick={handleRestartServer}
                  disabled={Boolean(serverAction)}
                  className="p-1.5 rounded-md hover:bg-white/[0.07] text-[#9B978F] hover:text-amber-300 cursor-pointer transition-colors disabled:opacity-40"
                  title="Reiniciar motor local"
                >
                  <RotateCw
                    className={`w-3.5 h-3.5 ${serverAction === 'restarting' ? 'animate-spin text-amber-300' : ''}`}
                  />
                </button>
                <button
                  type="button"
                  onClick={handleShutdownServer}
                  disabled={Boolean(serverAction)}
                  className="p-1.5 rounded-md hover:bg-red-500/15 text-[#9B978F] hover:text-red-400 cursor-pointer transition-colors disabled:opacity-40"
                  title="Encerrar motor local"
                >
                  <Power className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>
        </header>

        {/* Overlay limpo de Reinício / Encerramento */}
        {serverAction && (
          <div className="fixed inset-0 z-50 bg-black/82 backdrop-blur-md flex items-center justify-center p-4">
            <div className="max-w-md w-full rounded-2xl bg-[#131317] border border-white/12 p-7 text-center space-y-4 shadow-2xl">
              {serverAction === 'restarting' ? (
                <>
                  <Loader2 className="w-9 h-9 text-[#FF5A36] animate-spin mx-auto" />
                  <h2 className="text-lg font-bold text-[#F4F1EA]">Reiniciando ClipForge Studio</h2>
                  <p className="text-xs text-[#9B978F] leading-relaxed">
                    Aguarde alguns segundos. A interface será reconectada automaticamente assim que o motor subir.
                  </p>
                </>
              ) : (
                <>
                  <div className="w-11 h-11 rounded-xl bg-red-500/12 border border-red-500/30 flex items-center justify-center mx-auto">
                    <Power className="w-5 h-5 text-red-400" />
                  </div>
                  <h2 className="text-lg font-bold text-[#F4F1EA]">ClipForge Encerrado</h2>
                  <p className="text-xs text-[#9B978F] leading-relaxed">
                    O motor local foi finalizado com segurança. Você pode fechar esta aba ou abrir novamente pelo ícone da bandeja do Windows.
                  </p>
                  <button
                    type="button"
                    onClick={async () => {
                      try {
                        await api.getHealth()
                        setServerAction(null)
                        setServerOnline(true)
                        refreshSettings()
                      } catch {
                        notify('Ainda encerrado. Abra o Iniciar_ClipForge.bat ou clique em Iniciar na bandeja.', 'info')
                      }
                    }}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-xl btn-ivory text-xs cursor-pointer"
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                    Reconectar
                  </button>
                </>
              )}
            </div>
          </div>
        )}

        {/* Banner caso offline */}
        {!serverOnline && !serverAction && (
          <div className="bg-red-950/75 border-b border-red-500/30 px-6 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs text-red-100">
            <span>
              <strong>Motor local offline:</strong> abra o <code>Iniciar_ClipForge.bat</code> na pasta do estúdio para reconectar.
            </span>
            <button
              type="button"
              onClick={refreshSettings}
              className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-red-500/25 hover:bg-red-500/35 border border-red-400/30 font-semibold cursor-pointer"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Tentar reconectar
            </button>
          </div>
        )}

        {/* Conteúdo Principal */}
        <main key={activeTab} className="flex-1 max-w-[1380px] w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 lg:py-7 animate-studio-in">
          {!settings && activeTab !== 'home' && activeTab !== 'gallery' ? (
            <div className="rounded-2xl studio-card p-14 flex flex-col items-center justify-center gap-3 text-[#9B978F]">
              <Loader2 className="w-7 h-7 animate-spin text-[#FF5A36]" />
              <div className="text-sm font-medium text-[#E5E1D8]">Inicializando estúdio local...</div>
              <button
                type="button"
                onClick={refreshSettings}
                className="mt-1 px-3.5 py-1.5 rounded-lg bg-white/[0.06] hover:bg-white/[0.1] border border-white/10 text-xs text-[#F4F1EA] cursor-pointer"
              >
                Recarregar
              </button>
            </div>
          ) : (
            <>
              {activeTab === 'home' && (
                <HomeHubPage
                  settings={settings}
                  activeProfile={activeProfile}
                  onNavigate={navigateTo}
                  onOpenHelp={() => setHelpOpen(true)}
                  onStartTour={() => setTourOpen(true)}
                  onOpenConnectWizard={openGlobalConnectWizard}
                  onQuickLinkAction={handleQuickLinkAction}
                  onScheduleClip={goScheduleClip}
                  notify={notify}
                />
              )}
              {activeTab === 'clips_factory' && (
                <PipelinePage
                  fixedMode="clips"
                  sourceInput={sourceInput}
                  setSourceInput={setSourceInput}
                  status={pipelineStatus}
                  settings={settings}
                  activeProfile={activeProfile}
                  onSettingsUpdated={refreshSettings}
                  notify={notify}
                  onGoGallery={() => navigateTo('gallery')}
                  onGoStudio={() => navigateTo('studio')}
                  onGoPages={() => navigateTo('pages')}
                />
              )}
              {activeTab === 'adapt_hub' && settings && (
                <AdaptHubPage
                  settings={settings}
                  activeProfile={activeProfile}
                  status={pipelineStatus}
                  sourceInput={sourceInput}
                  setSourceInput={setSourceInput}
                  onSettingsUpdated={refreshSettings}
                  notify={notify}
                  onGoGallery={() => navigateTo('gallery')}
                  onGoStudio={() => navigateTo('studio')}
                  onGoPages={() => navigateTo('pages')}
                />
              )}
              {activeTab === 'ai_series' && settings && (
                <AIVideoCreatorPage
                  activeProfile={activeProfile}
                  notify={notify}
                  onGoGallery={() => navigateTo('gallery')}
                  onScheduleClip={goScheduleClip}
                />
              )}
              {activeTab === 'image_posts' && settings && (
                <ImagePostsPage
                  settings={settings}
                  activeProfile={activeProfile}
                  notify={notify}
                />
              )}
              {activeTab === 'downloader' && (
                <DownloaderPage
                  activeProfile={activeProfile}
                  notify={notify}
                  onGoGallery={() => navigateTo('gallery')}
                  onGoStudio={() => navigateTo('studio')}
                  onScheduleClip={goScheduleClip}
                />
              )}
              {activeTab === 'gallery' && (
                <GalleryPage notify={notify} onScheduleClip={goScheduleClip} />
              )}
              {activeTab === 'publish' && settings && (
                <PublishPage
                  settings={settings}
                  preselectedClipIds={preselectedClipIds}
                  clearPreselected={() => setPreselectedClipIds([])}
                  onSettingsUpdated={refreshSettings}
                  notify={notify}
                />
              )}
              {activeTab === 'automations' && settings && (
                <AutomationsPage
                  settings={settings}
                  activeProfile={activeProfile}
                  notify={notify}
                  onGoPublish={() => navigateTo('publish')}
                  onGoGallery={() => navigateTo('gallery')}
                />
              )}
              {activeTab === 'pages' && settings && (
                <PagesManagerPage
                  settings={settings}
                  onSettingsUpdated={refreshSettings}
                  notify={notify}
                />
              )}
              {activeTab === 'studio' && settings && (
                <StudioPage
                  settings={settings}
                  sourceInput={sourceInput}
                  setSourceInput={setSourceInput}
                  onSettingsUpdated={refreshSettings}
                  notify={notify}
                />
              )}
              {activeTab === 'settings' && settings && (
                <SettingsPage
                  settings={settings}
                  initialSubTab={settingsSubTab}
                  onSettingsUpdated={refreshSettings}
                  notify={notify}
                />
              )}
            </>
          )}
        </main>
      </div>

      {/* Central de Ajuda */}
      <HelpDrawer
        open={helpOpen}
        onClose={() => setHelpOpen(false)}
        activeTab={activeTab}
        onNavigate={navigateTo}
        onStartTour={() => setTourOpen(true)}
        onOpenConnectWizard={openGlobalConnectWizard}
      />

      {/* Tour Interativo com Spotlight */}
      <GuidedTour
        open={tourOpen}
        onClose={() => setTourOpen(false)}
        onNavigate={navigateTo}
        onOpenConnectWizard={openGlobalConnectWizard}
      />

      {/* Command Palette (Ctrl + K) */}
      <CommandPalette
        open={cmdOpen}
        onClose={() => setCmdOpen(false)}
        onNavigate={navigateTo}
        onOpenConnectWizard={openGlobalConnectWizard}
        onStartTour={() => setTourOpen(true)}
        onOpenHelp={() => setHelpOpen(true)}
        onRestartServer={handleRestartServer}
        onScheduleClip={goScheduleClip}
      />

      {/* Assistente Pro de Conexão Global */}
      {connectWizardOpen && wizardDraftProfile && (
        <SocialConnectWizard
          profile={wizardDraftProfile}
          initialPlatform="meta"
          onUpdateProfile={handleWizardUpdateDraft}
          onSaveAll={handleWizardSaveDraft}
          onClose={() => setConnectWizardOpen(false)}
          notify={notify}
        />
      )}

      {/* Toast Arquitetônico */}
      {toast && (
        <div
          className={`fixed bottom-5 right-5 z-50 flex items-center gap-3 pl-3.5 pr-4 py-3 rounded-xl bg-[#16161B] border shadow-[0_18px_50px_rgba(0,0,0,0.65)] text-xs font-medium animate-studio-in max-w-md ${
            toast.type === 'error'
              ? 'border-red-500/35 text-red-100'
              : 'border-white/14 text-[#F4F1EA]'
          }`}
        >
          <span
            className={`w-1 self-stretch rounded-full shrink-0 ${
              toast.type === 'error' ? 'bg-red-500' : 'bg-emerald-400'
            }`}
          />
          {toast.type === 'error' ? (
            <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
          ) : (
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          )}
          <span className="leading-snug flex-1">{toast.message}</span>
          <button
            type="button"
            onClick={() => setToast(null)}
            className="text-[#726F69] hover:text-[#F4F1EA] cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}
    </div>
  )
}
