import { useEffect, useRef, useState } from 'react'
import {
  Scissors,
  Sliders,
  Film,
  CalendarClock,
  Settings,
  LayoutTemplate,
  Sparkles,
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

const NAV_GROUPS = [
  {
    title: 'Painel',
    items: [
      {
        id: 'home',
        label: 'Início',
        subtitle: 'Visão geral, início rápido e atalhos para todas as fábricas',
        icon: Home,
        accent: 'violet',
      },
    ],
  },
  {
    title: 'Fábricas de Conteúdo',
    items: [
      {
        id: 'clips_factory',
        step: '1',
        label: 'Cortes Longos',
        subtitle: 'Podcasts, lives e YouTube longo → cortes verticais 9:16 com legendas',
        icon: Scissors,
        accent: 'violet',
      },
      {
        id: 'adapt_hub',
        step: '2',
        label: 'Radar Viral',
        subtitle: 'Vídeos em alta (Viagens, Receitas, Memes...) com card grande branco/preto e texto apelativo IA',
        icon: Radar,
        accent: 'sky',
      },
      {
        id: 'ai_series',
        step: '3',
        label: 'Novelas & Séries IA',
        subtitle: 'Séries em capítulos + Gerador Aleatório Retrô & Vintage (Anos 50 a 2000) com Voz IA e trilha',
        icon: Clapperboard,
        accent: 'fuchsia',
      },
      {
        id: 'image_posts',
        step: '4',
        label: 'Posts de Imagem',
        subtitle: 'Curiosidades verificadas com fontes de 195 países + 27 estados do Brasil em cards 4:5',
        icon: ImageIcon,
        accent: 'emerald',
      },
      {
        id: 'downloader',
        step: '5',
        label: 'Baixar Vídeos',
        subtitle: 'Downloader direto (TikTok, YouTube, Instagram e Facebook) que salva limpo na Biblioteca',
        icon: Download,
        accent: 'sky',
      },
    ],
  },
  {
    title: 'Produção & Publicação',
    items: [
      {
        id: 'gallery',
        label: 'Biblioteca',
        subtitle: 'Organize por categoria, transcreva legendas pós-download, edite ou agende em massa',
        icon: Film,
        accent: 'violet',
      },
      {
        id: 'studio',
        label: 'Estúdio Visual',
        subtitle: 'Aparar, velocidade, filtros, música livre, Voz IA e legendas sob demanda',
        icon: Sliders,
        accent: 'fuchsia',
      },
      {
        id: 'publish',
        label: 'Publicar & Agenda',
        subtitle: 'Prévia real, capa padrão travável do Instagram, música por vídeo e nuvem Meta',
        icon: CalendarClock,
        accent: 'sky',
      },
      {
        id: 'automations',
        label: 'Piloto Automático',
        subtitle: 'Automações pontuais por nicho, sequência de novelas IA, posts de imagem e fila agendada',
        icon: Bot,
        accent: 'emerald',
      },
    ],
  },
  {
    title: 'Marca & Sistema',
    items: [
      {
        id: 'pages',
        label: 'Páginas & Redes',
        subtitle: 'Logos IA, Capa Padrão travável do Instagram e conexões permanentes Meta / TikTok / YouTube',
        icon: LayoutTemplate,
        accent: 'emerald',
      },
      {
        id: 'settings',
        label: 'Configurações',
        subtitle: 'Motores de IA, Fontes do Radar, Legendas Virais, GPU e limpeza de cache',
        icon: Settings,
        accent: 'zinc',
      },
    ],
  },
]

const ALL_ITEMS = NAV_GROUPS.flatMap((g) => g.items)

const STEP_ACCENTS = {
  violet: 'bg-violet-500 text-white shadow-sm shadow-violet-500/40',
  sky: 'bg-sky-500 text-white shadow-sm shadow-sky-500/40',
  fuchsia: 'bg-fuchsia-500 text-white shadow-sm shadow-fuchsia-500/40',
  emerald: 'bg-emerald-500 text-white shadow-sm shadow-emerald-500/40',
  zinc: 'bg-zinc-600 text-white',
}

export default function App() {
  const [activeTab, setActiveTab] = useState('home')
  const [settingsSubTab, setSettingsSubTab] = useState('ai')
  const [settings, setSettings] = useState(null)
  const [serverOnline, setServerOnline] = useState(true)
  const [pipelineStatus, setPipelineStatus] = useState(null)
  const [sourceInput, setSourceInput] = useState('')
  const [preselectedClipIds, setPreselectedClipIds] = useState([])
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [helpOpen, setHelpOpen] = useState(false)
  const [tourOpen, setTourOpen] = useState(false)
  const [cmdOpen, setCmdOpen] = useState(false)
  const [connectWizardOpen, setConnectWizardOpen] = useState(false)
  const [wizardDraftProfile, setWizardDraftProfile] = useState(null)
  const [navCounts, setNavCounts] = useState({ clips: 0, scheduled: 0 })
  const [serverAction, setServerAction] = useState(null) // null | 'restarting' | 'stopped'
  const [toast, setToast] = useState(null)
  const toastTimerRef = useRef(null)

  // Atalho global Ctrl+K / Cmd+K para o Command Palette (estilo Linear/Raycast)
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

  // Contadores vivos da sidebar + abertura gentil do Tour apenas na 1ª visita sem vídeos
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
    // Aguarda o servidor subir novamente e recarrega limpo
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
        notify('ClipForge AI reiniciado com sucesso!')
      } catch {
        // ainda reiniciando...
      }
    }, 650)
  }

  const handleShutdownServer = async () => {
    if (serverAction) return
    if (!window.confirm('Encerrar o servidor local do ClipForge AI agora? Isso para o processo em segundo plano para economizar CPU/memória.')) {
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

  const SidebarContent = () => (
    <div className="flex flex-col h-full">
      <div className="h-16 px-5 flex items-center justify-between border-b border-white/8 shrink-0">
        <button
          type="button"
          onClick={() => navigateTo('home')}
          className="flex items-center gap-3 cursor-pointer text-left group"
        >
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-violet-500 via-fuchsia-500 to-pink-500 flex items-center justify-center shadow-lg shadow-violet-500/25 group-hover:scale-105 transition-transform">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="font-extrabold tracking-tight text-sm leading-none text-white">
              ClipForge AI
            </div>
            <div className="text-[11px] text-zinc-400 mt-1 flex items-center gap-1.5">
              <span>Studio Pro</span>
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  serverOnline ? 'bg-emerald-400 shadow-[0_0_6px_#34d399]' : 'bg-red-500'
                }`}
                title={serverOnline ? 'Servidor local conectado' : 'Servidor offline'}
              />
            </div>
          </div>
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        {NAV_GROUPS.map((group) => {
          const tourAttr =
            group.title === 'Fábricas de Conteúdo'
              ? 'sidebar-factories'
              : group.title === 'Produção & Publicação'
              ? 'sidebar-production'
              : undefined
          return (
            <div key={group.title} data-tour={tourAttr} className="space-y-1">
              <div className="px-3 pb-1 text-[10px] font-bold uppercase tracking-wider text-zinc-500">
                {group.title}
              </div>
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
                    className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-[13px] font-medium transition-all cursor-pointer ${
                      active
                        ? 'bg-gradient-to-r from-violet-600/25 via-fuchsia-600/12 to-transparent text-white border border-violet-500/35 shadow-sm'
                        : 'text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.04] border border-transparent'
                    }`}
                  >
                    {item.step ? (
                      <span
                        className={`w-5 h-5 rounded-md text-[11px] font-bold flex items-center justify-center shrink-0 transition-all ${
                          active
                            ? STEP_ACCENTS[item.accent] || STEP_ACCENTS.violet
                            : 'bg-zinc-800/90 text-zinc-400'
                        }`}
                      >
                        {item.step}
                      </span>
                    ) : (
                      <Icon
                        className={`w-4 h-4 shrink-0 ${
                          active ? 'text-violet-400' : 'text-zinc-500'
                        }`}
                      />
                    )}
                    <span className="truncate flex-1 text-left">{item.label}</span>
                    {countBadge !== null && (
                      <span
                        className={`px-1.5 py-0.5 rounded-md text-[10px] font-mono font-semibold ${
                          item.id === 'publish'
                            ? 'bg-sky-500/20 text-sky-300 border border-sky-500/30'
                            : 'bg-white/6 text-zinc-400'
                        }`}
                      >
                        {countBadge}
                      </span>
                    )}
                  </button>
                )
              })}
            </div>
          )
        })}
      </nav>

      <div className="p-3 border-t border-white/8 text-[11px] text-zinc-500 space-y-2">
        <div className="grid grid-cols-2 gap-1.5">
          <button
            type="button"
            onClick={() => {
              setTourOpen(true)
              setMobileMenuOpen(false)
            }}
            className="inline-flex items-center justify-center gap-1 py-2 px-2 rounded-xl bg-violet-600/20 hover:bg-violet-600/30 border border-violet-500/35 text-violet-100 text-[11px] font-semibold cursor-pointer transition-all"
          >
            <Compass className="w-3.5 h-3.5 text-violet-300" />
            Tour
          </button>
          <button
            type="button"
            onClick={() => {
              setHelpOpen(true)
              setMobileMenuOpen(false)
            }}
            className="inline-flex items-center justify-center gap-1 py-2 px-2 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-zinc-200 text-[11px] font-semibold cursor-pointer transition-all"
          >
            <HelpCircle className="w-3.5 h-3.5 text-zinc-400" />
            Ajuda
          </button>
        </div>
        <div className="flex items-center justify-between px-2 pt-0.5">
          <span>Motor IA</span>
          <span className="font-mono font-semibold text-zinc-300 uppercase">
            {settings?.ai?.provider || '—'}
          </span>
        </div>
        <div className="flex items-center justify-between px-2">
          <span>Whisper</span>
          <span className="font-mono font-semibold text-zinc-300 truncate max-w-[120px]">
            {settings?.transcription?.provider === 'local_whisper'
              ? settings?.transcription?.whisper_model || 'Local'
              : settings?.transcription?.provider || '—'}
          </span>
        </div>
      </div>
    </div>
  )

  return (
    <div className="min-h-screen text-zinc-100 flex">
      {/* Sidebar Desktop */}
      <aside className="hidden lg:block w-64 shrink-0 border-r border-zinc-800/70 bg-[#090910]/90 backdrop-blur-md sticky top-0 h-screen">
        <SidebarContent />
      </aside>

      {/* Drawer Mobile */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 bg-[#090910] border-r border-zinc-800 h-full relative z-10">
            <button
              onClick={() => setMobileMenuOpen(false)}
              className="absolute top-4 right-4 p-1.5 rounded-lg bg-zinc-900 text-zinc-400 cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
            <SidebarContent />
          </div>
          <div
            onClick={() => setMobileMenuOpen(false)}
            className="flex-1 bg-black/70 backdrop-blur-xs"
          />
        </div>
      )}

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Header Contextual */}
        <header className="sticky top-0 z-30 h-16 border-b border-zinc-800/70 bg-[#090910]/85 backdrop-blur-md px-4 sm:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-lg bg-zinc-900 border border-zinc-800 text-zinc-300 cursor-pointer"
            >
              <Menu className="w-4 h-4" />
            </button>
            <div className="min-w-0">
              <h1 className="font-bold text-base text-white truncate">
                {currentMeta.step ? `${currentMeta.step}. ` : ''}
                {currentMeta.label}
              </h1>
              <p className="text-xs text-zinc-400 truncate hidden sm:block">
                {currentMeta.subtitle}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {/* Busca Rápida Command Palette (Ctrl+K — estilo Linear/Raycast) */}
            <button
              type="button"
              data-tour="cmd-k"
              onClick={() => setCmdOpen(true)}
              className="hidden xl:inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white/[0.04] hover:bg-white/[0.08] border border-white/10 text-xs text-zinc-400 hover:text-zinc-200 cursor-pointer transition-colors"
              title="Abrir busca rápida e atalhos (Ctrl+K)"
            >
              <Search className="w-3.5 h-3.5 text-zinc-400" />
              <span>Buscar...</span>
              <span className="kbd-chip ml-1">Ctrl K</span>
            </button>

            {/* Seletor Global de Página Ativa + Botão Direto Assistente de Conexão */}
            <div
              data-tour="active-profile"
              className="hidden sm:flex items-center gap-1.5 bg-zinc-900/90 border border-white/10 hover:border-white/20 rounded-xl pl-2 pr-1.5 py-1 transition-colors"
            >
              {activeProfile?.avatar_filename ? (
                <img
                  src={`/api/viral/avatar/${activeProfile.avatar_filename}`}
                  alt=""
                  className="w-6 h-6 rounded-full object-cover ring-1 ring-violet-500/40"
                />
              ) : (
                <div className="w-6 h-6 rounded-full bg-gradient-to-br from-violet-600/40 to-fuchsia-600/40 flex items-center justify-center text-[10px] font-bold text-violet-200">
                  {(activeProfile?.name || 'P')[0].toUpperCase()}
                </div>
              )}
              <select
                value={activeProfile?.id || ''}
                onChange={(e) => handleSwitchGlobalProfile(e.target.value)}
                className="bg-transparent text-xs font-medium text-zinc-200 focus:outline-none cursor-pointer pr-1 max-w-[165px]"
                title="Página ativa no fluxo de produção"
              >
                {profiles.length === 0 ? (
                  <option value="" className="bg-zinc-900">
                    Sem página ativa
                  </option>
                ) : (
                  profiles.map((p) => (
                    <option key={p.id} value={p.id} className="bg-zinc-900">
                      {p.name} ({p.handle})
                    </option>
                  ))
                )}
              </select>
              <button
                type="button"
                onClick={openGlobalConnectWizard}
                className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg text-[10px] font-bold cursor-pointer transition-colors ${
                  metaConnectedCount === 2
                    ? 'bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-300 border border-emerald-500/30'
                    : 'bg-amber-500/15 hover:bg-amber-500/25 text-amber-200 border border-amber-500/35'
                }`}
                title="Abrir Assistente Pro de Conexão Meta (Instagram + Facebook)"
              >
                <PlugZap className="w-3 h-3" />
                {metaConnectedCount === 2 ? 'Meta ✓' : 'Conectar'}
              </button>
            </div>

            <div data-tour="server-help" className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setTourOpen(true)}
                className="hidden md:inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-violet-600/15 hover:bg-violet-600/25 border border-violet-500/35 text-xs font-semibold text-violet-200 cursor-pointer transition-all"
                title="Fazer tour interativo pelo estúdio"
              >
                <Compass className="w-3.5 h-3.5 text-violet-300" />
                <span>Tour</span>
              </button>

              <button
                type="button"
                onClick={() => setHelpOpen(true)}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-zinc-900/90 hover:bg-zinc-800 border border-white/10 hover:border-violet-500/40 text-xs font-medium text-zinc-200 cursor-pointer transition-all"
                title="Abrir guia passo a passo e dúvidas frequentes"
              >
                <HelpCircle className="w-3.5 h-3.5 text-violet-400" />
                <span className="hidden md:inline">Ajuda</span>
              </button>

              {/* Controle do Servidor Local (Reiniciar / Encerrar) */}
              <div className="inline-flex items-center gap-1 p-1 rounded-xl bg-zinc-900/90 border border-white/10">
                <span
                  className={`w-2 h-2 rounded-full ml-1.5 mr-0.5 ${
                    serverOnline ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.7)]' : 'bg-red-500'
                  }`}
                  title={serverOnline ? 'Servidor ClipForge rodando localmente' : 'Servidor parado'}
                />
                <button
                  type="button"
                  onClick={handleRestartServer}
                  disabled={Boolean(serverAction)}
                  className="p-1.5 rounded-lg hover:bg-zinc-800 text-zinc-300 hover:text-amber-300 cursor-pointer transition-colors disabled:opacity-40"
                  title="Reiniciar servidor ClipForge AI"
                >
                  <RotateCw className={`w-3.5 h-3.5 ${serverAction === 'restarting' ? 'animate-spin text-amber-300' : ''}`} />
                </button>
                <button
                  type="button"
                  onClick={handleShutdownServer}
                  disabled={Boolean(serverAction)}
                  className="p-1.5 rounded-lg hover:bg-red-950/70 text-zinc-300 hover:text-red-400 cursor-pointer transition-colors disabled:opacity-40"
                  title="Parar e encerrar o ClipForge AI (economizar memória)"
                >
                  <Power className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {pipelineStatus?.running && (
              <button
                onClick={() =>
                  setActiveTab((pipelineStatus?.batch_total || 0) > 0 ? 'adapt_hub' : 'clips_factory')
                }
                className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-violet-500/20 border border-violet-500/50 text-violet-200 text-xs font-semibold animate-pulse cursor-pointer"
                title="Clique para acompanhar o processamento em andamento"
              >
                <Loader2 className="w-3.5 h-3.5 animate-spin text-violet-300" />
                {pipelineStatus.percent}%
              </button>
            )}
          </div>
        </header>

        {/* Overlay limpo de Reinício ou Encerramento */}
        {serverAction && (
          <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-md flex items-center justify-center p-4">
            <div className="max-w-md w-full rounded-3xl bg-zinc-950 border border-zinc-800 p-6 text-center space-y-4 shadow-2xl">
              {serverAction === 'restarting' ? (
                <>
                  <Loader2 className="w-10 h-10 text-violet-400 animate-spin mx-auto" />
                  <h2 className="text-lg font-bold text-white">Reiniciando ClipForge AI...</h2>
                  <p className="text-xs text-zinc-400">
                    Aguarde alguns segundos. A página será reconectada automaticamente assim que o servidor voltar.
                  </p>
                </>
              ) : (
                <>
                  <div className="w-12 h-12 rounded-2xl bg-red-950/60 border border-red-800/60 flex items-center justify-center mx-auto">
                    <Power className="w-6 h-6 text-red-400" />
                  </div>
                  <h2 className="text-lg font-bold text-white">ClipForge AI Encerrado</h2>
                  <p className="text-xs text-zinc-400 leading-relaxed">
                    O servidor local foi fechado com segurança e não está mais rodando em segundo plano. Você já pode fechar esta aba ou abrir novamente pelo ícone do ClipForge na bandeja/atalho do Windows.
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
                        notify('Ainda encerrado. Abra o Iniciar_ClipForge.bat ou clique em Iniciar no ícone da bandeja.', 'info')
                      }
                    }}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer"
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                    Reconectar (se já reiniciou)
                  </button>
                </>
              )}
            </div>
          </div>
        )}

        {/* Banner caso o servidor local esteja offline */}
        {!serverOnline && !serverAction && (
          <div className="bg-red-950/80 border-b border-red-800/60 px-6 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs text-red-100">
            <span>
              <strong>Servidor local offline:</strong> abra o <code>Iniciar_ClipForge.bat</code> na pasta do programa para reconectar.
            </span>
            <button
              type="button"
              onClick={refreshSettings}
              className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-red-800/60 hover:bg-red-700/70 font-semibold cursor-pointer"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Tentar reconectar
            </button>
          </div>
        )}

        {/* Main Content */}
        <main key={activeTab} className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 animate-studio-in">
          {!settings && activeTab !== 'home' && activeTab !== 'gallery' ? (
            <div className="rounded-2xl glass-panel border border-zinc-800 p-12 flex flex-col items-center justify-center gap-3 text-zinc-400">
              <Loader2 className="w-7 h-7 animate-spin text-violet-400" />
              <div className="text-sm font-medium text-zinc-200">Carregando seu estúdio ClipForge AI...</div>
              <button
                type="button"
                onClick={refreshSettings}
                className="mt-1 px-3 py-1.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs text-zinc-200 cursor-pointer"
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

      {/* Central de Ajuda Contextual */}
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

      {/* Command Palette Global (Ctrl + K) */}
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

      {/* Assistente Pro de Conexão Global (acessível de qualquer tela!) */}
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

      {/* Toast */}
      {toast && (
        <div
          className={`fixed bottom-5 right-5 z-50 flex items-center gap-2.5 px-4 py-3 rounded-xl border shadow-2xl text-sm font-medium animate-studio-in max-w-md ${
            toast.type === 'error'
              ? 'bg-red-950/95 border-red-700/60 text-red-100'
              : 'bg-emerald-950/95 border-emerald-700/60 text-emerald-100'
          }`}
        >
          {toast.type === 'error' ? (
            <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
          ) : (
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          )}
          <span className="leading-snug">{toast.message}</span>
        </div>
      )}
    </div>
  )
}
