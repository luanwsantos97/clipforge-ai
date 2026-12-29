import { useEffect, useState } from 'react'
import {
  Scissors,
  Radar,
  Clapperboard,
  Film,
  Sliders,
  CalendarClock,
  LayoutTemplate,
  ArrowRight,
  Sparkles,
  ShieldCheck,
  Cloud,
  Flame,
  Image as ImageIcon,
  CheckCircle2,
  Circle,
  Compass,
  ChevronDown,
  ChevronUp,
  Bot,
  Download,
  PlugZap,
  Link2,
  Loader2,
  Play,
  Send,
} from 'lucide-react'
import { api } from '../api/client'

export default function HomeHubPage({
  settings,
  activeProfile,
  onNavigate,
  onOpenHelp,
  onStartTour,
  onOpenConnectWizard,
  onQuickLinkAction,
  onScheduleClip,
  notify,
}) {
  const [quickUrl, setQuickUrl] = useState('')
  const [downloadingQuick, setDownloadingQuick] = useState(false)
  const [recentClips, setRecentClips] = useState([])
  const [stats, setStats] = useState({
    clips: 0,
    adapted: 0,
    aiSeriesClips: 0,
    downloaded: 0,
    seriesProjects: 0,
    imagePosts: 0,
    scheduledCloud: 0,
    scheduledTotal: 0,
    automationsActive: 0,
  })

  const ai = settings?.ai || {}
  const profiles = settings?.viral?.profiles || []
  const hasAiText = Boolean(
    ai.provider === 'ollama' ||
      ai.gemini_api_key ||
      ai.openai_api_key ||
      ai.groq_api_key ||
      ai.custom_api_key
  )
  const hasPage = profiles.length > 0
  const igOk = Boolean(activeProfile?.ig_user_id && activeProfile?.meta_access_token)
  const fbOk = Boolean(activeProfile?.fb_page_id && (activeProfile?.fb_access_token || activeProfile?.meta_access_token))
  const ttOk = Boolean(activeProfile?.tiktok_access_token)
  const ytOk = Boolean(activeProfile?.yt_client_id && activeProfile?.yt_client_secret && activeProfile?.yt_refresh_token)
  const hasSocialConnected = igOk || fbOk || ttOk || ytOk
  const hasFastImageApi = Boolean(
    (ai.cf_account_id && ai.cf_api_token) ||
      ai.hf_api_key ||
      ai.together_api_key ||
      ai.openrouter_api_key ||
      ai.fal_api_key ||
      ai.openai_api_key ||
      ai.gemini_api_key
  )

  const setupSteps = [
    {
      id: 'ai',
      done: hasAiText,
      title: '1. Motor de IA',
      desc: hasAiText ? `Ativo: ${(ai.provider || 'ollama').toUpperCase()}` : 'Cole sua chave grátis do Gemini ou use Ollama.',
      cta: hasAiText ? 'Ajustar' : 'Configurar',
      action: () => onNavigate('settings'),
    },
    {
      id: 'page',
      done: hasPage,
      title: '2. Página & Marca',
      desc: hasPage ? `${profiles.length} perfil(is) · ${activeProfile?.name || '—'}` : 'Crie nome, logo IA e capa Reels.',
      cta: hasPage ? 'Gerenciar' : 'Criar Página',
      action: () => onNavigate('pages'),
    },
    {
      id: 'social',
      done: hasSocialConnected,
      title: '3. Redes & Token ♾️',
      desc: igOk && fbOk ? 'Instagram + Facebook conectados!' : hasSocialConnected ? 'Conectado parcialmente — verifique no Raio-X.' : 'Conecte IG + FB com 1 único App Meta.',
      cta: hasSocialConnected ? 'Raio-X / Editar' : 'Abrir Assistente',
      action: () => (onOpenConnectWizard ? onOpenConnectWizard() : onNavigate('pages')),
    },
    {
      id: 'img_ai',
      done: hasFastImageApi,
      title: '4. Imagens & Séries IA',
      desc: hasFastImageApi ? 'Pronto para gerar cenas e posts!' : 'Ative Gemini, Cloudflare FLUX ou Flow.',
      cta: 'Ver Motores',
      action: () => onNavigate('settings'),
    },
  ]
  const completedCount = setupSteps.filter((s) => s.done).length
  const [showChecklist, setShowChecklist] = useState(completedCount < 4)

  useEffect(() => {
    if (completedCount >= 4) setShowChecklist(false)
  }, [completedCount])

  useEffect(() => {
    let active = true
    Promise.all([
      api.listClips().catch(() => ({ clips: [] })),
      api.listAiSeries().catch(() => ({ series: [] })),
      api.listImagePosts().catch(() => ({ posts: [] })),
      api.listPublishJobs().catch(() => ({ jobs: [] })),
      api.listAutomations().catch(() => ({ rules: [] })),
    ]).then(([cRes, sRes, imgRes, jRes, aRes]) => {
      if (!active) return
      const clipsList = cRes.clips || []
      const seriesList = sRes.series || []
      const imgList = imgRes.posts || []
      const jobsList = jRes.jobs || []
      const autoList = aRes.rules || aRes.automations || []
      setRecentClips(clipsList.slice(0, 4))
      setStats({
        clips: clipsList.filter((c) => !c.mode || c.mode === 'clips').length,
        adapted: clipsList.filter((c) => c.mode === 'full_video').length,
        aiSeriesClips: clipsList.filter((c) => c.mode === 'ai_series').length,
        downloaded: clipsList.filter((c) => c.mode === 'downloaded').length,
        seriesProjects: seriesList.length,
        imagePosts: imgList.length,
        scheduledCloud: jobsList.filter((j) => j.status === 'scheduled_meta').length,
        scheduledTotal: jobsList.filter((j) => j.status === 'scheduled' || j.status === 'scheduled_meta').length,
        automationsActive: autoList.filter((r) => r.enabled).length,
      })
    })
    return () => {
      active = false
    }
  }, [])

  const totalVideos = stats.clips + stats.adapted + stats.aiSeriesClips + stats.downloaded

  const handleQuickCut = () => {
    const u = quickUrl.trim()
    if (!u) {
      onNavigate('clips_factory')
      return
    }
    onQuickLinkAction?.(u, 'clips_factory')
    setQuickUrl('')
  }

  const handleQuickDownload = async () => {
    const u = quickUrl.trim()
    if (!u) {
      onNavigate('downloader')
      return
    }
    setDownloadingQuick(true)
    try {
      await api.startVideoDownloads({
        urls: [u],
        title: '',
        quality: 'best',
        strip_metadata: true,
        mute_audio: false,
        apply_page_template: false,
      })
      setQuickUrl('')
      notify?.('Download iniciado! Acompanhe o progresso na fila abaixo.')
      onNavigate('downloader')
    } catch (err) {
      notify?.(err.message || 'Falha ao iniciar download.', 'error')
    } finally {
      setDownloadingQuick(false)
    }
  }

  const FACTORIES = [
    {
      id: 'clips_factory',
      badge: '01 · CORTES IA',
      idealFor: 'YouTube, Podcasts & Desenhos',
      title: 'Cortes de Vídeos Longos',
      desc: 'Busque episódios mais vistos ou cole um link longo. A IA encontra os melhores trechos e corta em 9:16 com legendas.',
      cta: 'Gerar Cortes',
      countLabel: `${stats.clips} corte(s)`,
      icon: Scissors,
      accent: 'from-violet-600 to-indigo-600',
      borderHover: 'hover:border-violet-500/55',
      badgeCls: 'bg-violet-500/15 text-violet-200 border-violet-500/30',
    },
    {
      id: 'adapt_hub',
      badge: '02 · RADAR VIRAL',
      idealFor: 'Viagens, Humor, Fé & Receitas',
      title: 'Radar Viral & Adaptação',
      desc: 'Encontre vídeos em alta ordenados por views em 9:16 ou 16:9, aplique card branco/preto sem cortar laterais e gancho IA.',
      cta: 'Abrir Radar',
      countLabel: `${stats.adapted} adaptado(s)`,
      icon: Radar,
      accent: 'from-sky-500 to-cyan-600',
      borderHover: 'hover:border-sky-500/55',
      badgeCls: 'bg-sky-500/15 text-sky-200 border-sky-500/30',
    },
    {
      id: 'ai_series',
      badge: '03 · ORIGINAL IA',
      idealFor: 'Novelas, Humor Cartoon & Retrô',
      title: 'Novelas & Séries IA',
      desc: 'Crie séries originais em capítulos (100% sem copyright) com Voz IA, trilha musical e movimento 3D cinematográfico.',
      cta: 'Criar Série IA',
      countLabel: `${stats.seriesProjects} série(s) · ${stats.aiSeriesClips} cap.`,
      icon: Clapperboard,
      accent: 'from-fuchsia-600 to-pink-600',
      borderHover: 'hover:border-fuchsia-500/55',
      badgeCls: 'bg-fuchsia-500/15 text-fuchsia-200 border-fuchsia-500/30',
    },
    {
      id: 'image_posts',
      badge: '04 · EDITORIAL 4:5',
      idealFor: '195 Países + 27 Estados BR',
      title: 'Posts de Imagem',
      desc: 'Curiosidades reais com fontes verificadas sobre qualquer lugar do mundo em cards 4:5 prontos para engajar.',
      cta: 'Criar Post',
      countLabel: `${stats.imagePosts} post(s)`,
      icon: ImageIcon,
      accent: 'from-emerald-500 to-teal-600',
      borderHover: 'hover:border-emerald-500/55',
      badgeCls: 'bg-emerald-500/15 text-emerald-200 border-emerald-500/30',
    },
    {
      id: 'downloader',
      badge: '05 · DOWNLOADER',
      idealFor: 'TikTok, IG, FB & YouTube',
      title: 'Baixar Vídeos Limpos',
      desc: 'Salve vídeos direto na Biblioteca sem metadados EXIF, preservando 100% da resolução original para legendar ou postar.',
      cta: 'Baixar Agora',
      countLabel: `${stats.downloaded} baixado(s)`,
      icon: Download,
      accent: 'from-cyan-500 to-blue-600',
      borderHover: 'hover:border-cyan-500/55',
      badgeCls: 'bg-cyan-500/15 text-cyan-200 border-cyan-500/30',
    },
  ]

  return (
    <div className="space-y-6">
      {/* 1. HERO ESTILO OPUSCLIP — Entrada Rápida por Link + Métricas */}
      <div
        data-tour="quick-drop"
        className="relative overflow-hidden rounded-3xl surface-elevated border border-violet-500/25 p-6 sm:p-7 space-y-5"
      >
        <div className="pointer-events-none absolute -top-28 -right-24 w-80 h-80 rounded-full bg-fuchsia-600/15 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-28 -left-24 w-72 h-72 rounded-full bg-violet-600/15 blur-3xl" />

        <div className="relative flex flex-col lg:flex-row lg:items-center justify-between gap-5">
          <div className="space-y-2.5 max-w-2xl">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 text-[11px] font-bold text-violet-200 bg-violet-500/15 border border-violet-400/30 px-3 py-0.5 rounded-full">
                <Sparkles className="w-3 h-3 text-violet-300" />
                ClipForge AI Studio Pro
              </span>
              {onStartTour && (
                <button
                  type="button"
                  onClick={onStartTour}
                  className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-violet-200 hover:text-white bg-white/5 hover:bg-violet-600/25 border border-white/10 hover:border-violet-400/50 px-3 py-0.5 rounded-full cursor-pointer transition-all"
                >
                  <Compass className="w-3 h-3 text-violet-400" />
                  Tour Interativo (1 min)
                </button>
              )}
              {onOpenConnectWizard && (
                <button
                  type="button"
                  onClick={onOpenConnectWizard}
                  className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-emerald-200 hover:text-white bg-emerald-500/10 hover:bg-emerald-500/25 border border-emerald-500/30 px-3 py-0.5 rounded-full cursor-pointer transition-all"
                >
                  <PlugZap className="w-3 h-3 text-emerald-400" />
                  Assistente Meta Pro
                </button>
              )}
            </div>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight leading-tight">
              Crie, legende e publique em escala — tudo em um só lugar.
            </h2>
            <p className="text-xs sm:text-sm text-zinc-400 leading-relaxed">
              Cole um link abaixo para cortar ou baixar agora, ou escolha uma das <strong className="text-zinc-200">5 fábricas</strong>. Seus vídeos saem sem metadados e prontos para Instagram, Facebook, TikTok e YouTube.
            </p>
          </div>

          {/* KPIs Rápidos */}
          <div className="grid grid-cols-3 gap-2.5 shrink-0">
            <button
              type="button"
              onClick={() => onNavigate('gallery')}
              className="px-4 py-3 rounded-2xl bg-black/45 border border-white/8 hover:border-violet-500/50 text-left cursor-pointer transition-all hover:-translate-y-0.5"
            >
              <div className="text-2xl font-extrabold font-mono text-white">{totalVideos}</div>
              <div className="text-[11px] text-zinc-400 mt-0.5">Biblioteca</div>
            </button>
            <button
              type="button"
              onClick={() => onNavigate('publish')}
              className="px-4 py-3 rounded-2xl bg-black/45 border border-white/8 hover:border-sky-500/50 text-left cursor-pointer transition-all hover:-translate-y-0.5"
            >
              <div className="text-2xl font-extrabold font-mono text-sky-300 flex items-center gap-1">
                {stats.scheduledTotal}
                {stats.scheduledCloud > 0 && <Cloud className="w-4 h-4 text-sky-400" />}
              </div>
              <div className="text-[11px] text-zinc-400 mt-0.5">Na Agenda</div>
            </button>
            <button
              type="button"
              onClick={() => onNavigate('automations')}
              className="px-4 py-3 rounded-2xl bg-black/45 border border-white/8 hover:border-emerald-500/50 text-left cursor-pointer transition-all hover:-translate-y-0.5"
            >
              <div className="text-2xl font-extrabold font-mono text-emerald-300">{stats.automationsActive}</div>
              <div className="text-[11px] text-zinc-400 mt-0.5">Automações</div>
            </button>
          </div>
        </div>

        {/* Barra Rápida estilo OpusClip: Cole um link e aja em 1 clique */}
        <div className="relative p-2 rounded-2xl bg-black/55 border border-white/10 focus-within:border-violet-500/60 flex flex-col sm:flex-row items-stretch sm:items-center gap-2 transition-colors">
          <div className="flex items-center gap-2.5 flex-1 px-2.5">
            <Link2 className="w-4 h-4 text-violet-400 shrink-0" />
            <input
              type="text"
              value={quickUrl}
              onChange={(e) => setQuickUrl(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && quickUrl.trim()) handleQuickDownload()
              }}
              placeholder="Cole um link do YouTube, Instagram Reels, TikTok ou Facebook..."
              className="flex-1 bg-transparent py-2 text-xs sm:text-sm text-white placeholder:text-zinc-500 focus:outline-none"
            />
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={handleQuickDownload}
              disabled={downloadingQuick}
              className="flex-1 sm:flex-none inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 border border-white/10 text-zinc-100 text-xs font-semibold cursor-pointer transition-colors disabled:opacity-50"
            >
              {downloadingQuick ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5 text-cyan-400" />}
              Baixar Limpo
            </button>
            <button
              type="button"
              onClick={handleQuickCut}
              className="flex-1 sm:flex-none inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:opacity-95 text-white text-xs font-bold shadow-lg shadow-violet-950/60 cursor-pointer transition-all"
            >
              <Scissors className="w-3.5 h-3.5" />
              Gerar Cortes IA
            </button>
          </div>
        </div>
      </div>

      {/* 2. PAINEL DE SAÚDE DAS CONEXÕES DA PÁGINA ATIVA (ESTILO METRICOOL / MLABS) */}
      <div className="rounded-2xl glass-panel border border-white/8 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 min-w-0">
          {activeProfile?.avatar_filename ? (
            <img
              src={`/api/viral/avatar/${activeProfile.avatar_filename}`}
              alt=""
              className="w-9 h-9 rounded-full object-cover ring-2 ring-violet-500/40 shrink-0"
            />
          ) : (
            <div className="w-9 h-9 rounded-full bg-gradient-to-br from-violet-600/40 to-fuchsia-600/40 flex items-center justify-center text-xs font-bold text-white shrink-0">
              {(activeProfile?.name || 'P')[0].toUpperCase()}
            </div>
          )}
          <div className="min-w-0">
            <div className="text-xs font-bold text-white truncate">
              {activeProfile ? `${activeProfile.name} (${activeProfile.handle})` : 'Nenhuma página configurada'}
            </div>
            <div className="flex flex-wrap items-center gap-1.5 mt-1">
              {[
                { label: 'Instagram', ok: igOk },
                { label: 'Facebook', ok: fbOk },
                { label: 'TikTok', ok: ttOk },
                { label: 'YouTube', ok: ytOk },
                { label: `IA: ${(ai.provider || 'ollama').toUpperCase()}`, ok: hasAiText },
              ].map((net) => (
                <span
                  key={net.label}
                  className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold border ${
                    net.ok
                      ? 'bg-emerald-500/12 border-emerald-500/30 text-emerald-300'
                      : 'bg-zinc-900/90 border-white/8 text-zinc-500'
                  }`}
                >
                  <span className={`w-1.5 h-1.5 rounded-full ${net.ok ? 'bg-emerald-400' : 'bg-zinc-600'}`} />
                  {net.label}
                </span>
              ))}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => (onOpenConnectWizard ? onOpenConnectWizard() : onNavigate('pages'))}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600/15 hover:bg-emerald-600/25 border border-emerald-500/35 text-emerald-200 text-xs font-semibold cursor-pointer transition-colors"
          >
            <PlugZap className="w-3.5 h-3.5 text-emerald-400" />
            {igOk && fbOk ? 'Raio-X & Conexões' : 'Conectar Instagram + Facebook'}
          </button>
          <button
            type="button"
            onClick={() => onNavigate('pages')}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-zinc-200 text-xs font-medium cursor-pointer transition-colors"
          >
            <LayoutTemplate className="w-3.5 h-3.5 text-zinc-400" />
            Gerenciar Páginas
          </button>
        </div>
      </div>

      {/* 3. AS 5 FÁBRICAS DE CONTEÚDO */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-bold uppercase tracking-wider text-zinc-400">
            Fábricas de Produção
          </h3>
          <span className="text-[11px] text-zinc-500">
            Pressione <span className="kbd-chip">Ctrl+K</span> para acesso instantâneo
          </span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-3.5">
          {FACTORIES.map((f) => {
            const Icon = f.icon
            return (
              <div
                key={f.id}
                onClick={() => onNavigate(f.id)}
                className={`group rounded-2xl glass-panel border border-white/8 ${f.borderHover} p-4 flex flex-col justify-between gap-4 cursor-pointer transition-all duration-200 hover:-translate-y-1 hover:shadow-2xl`}
              >
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className={`px-2 py-0.5 rounded-full text-[9px] font-bold border ${f.badgeCls}`}>
                      {f.badge}
                    </span>
                    <div
                      className={`w-9 h-9 rounded-xl bg-gradient-to-br ${f.accent} flex items-center justify-center shadow-lg shrink-0 group-hover:scale-105 transition-transform`}
                    >
                      <Icon className="w-4 h-4 text-white" />
                    </div>
                  </div>
                  <div>
                    <h4 className="text-sm font-bold text-white group-hover:text-violet-200 transition-colors">
                      {f.title}
                    </h4>
                    <div className="text-[10px] text-zinc-500 mt-0.5">{f.idealFor}</div>
                    <p className="text-[11px] text-zinc-300/85 mt-2 leading-relaxed">{f.desc}</p>
                  </div>
                </div>

                <div className="pt-2.5 border-t border-white/6 flex items-center justify-between gap-2">
                  <span className="text-[10px] font-mono text-zinc-400">{f.countLabel}</span>
                  <span className="inline-flex items-center gap-1 text-[11px] font-bold text-violet-300 group-hover:text-white transition-colors">
                    {f.cta}
                    <ArrowRight className="w-3 h-3 group-hover:translate-x-0.5 transition-transform" />
                  </span>
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* 4. PROJETOS RECENTES (ESTILO CAPCUT WEB / OPUSCLIP) */}
      {recentClips.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wider text-zinc-400 flex items-center gap-1.5">
              <Film className="w-3.5 h-3.5 text-violet-400" />
              Projetos Recentes na Biblioteca
            </h3>
            <button
              type="button"
              onClick={() => onNavigate('gallery')}
              className="text-xs font-semibold text-violet-300 hover:text-violet-200 inline-flex items-center gap-1 cursor-pointer"
            >
              Ver todos ({totalVideos}) <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
            {recentClips.map((c) => {
              const label = (c.page_template?.header_text || '').trim() || c.title || c.id
              return (
                <div
                  key={c.id}
                  className="group rounded-2xl glass-panel border border-white/8 hover:border-violet-500/45 overflow-hidden flex flex-col transition-all"
                >
                  <div
                    onClick={() => onNavigate('gallery')}
                    className="relative h-36 bg-black overflow-hidden cursor-pointer flex items-center justify-center"
                  >
                    {c.thumb_url ? (
                      <img
                        src={c.thumb_url}
                        alt={label}
                        className="w-full h-full object-cover opacity-90 group-hover:scale-105 transition-transform duration-300"
                      />
                    ) : (
                      <Play className="w-7 h-7 text-zinc-600" />
                    )}
                    <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-transparent" />
                    <span className="absolute bottom-2 left-2.5 px-2 py-0.5 rounded-md bg-black/75 border border-white/10 text-[10px] font-mono text-zinc-200">
                      {c.duration || 0}s
                    </span>
                    {c.published && (
                      <span className="absolute top-2 right-2 px-2 py-0.5 rounded-full bg-emerald-950/90 border border-emerald-500/50 text-[9px] font-bold text-emerald-300">
                        ✓ PUBLICADO
                      </span>
                    )}
                  </div>
                  <div className="p-3 flex-1 flex flex-col justify-between gap-2.5">
                    <div className="text-xs font-semibold text-zinc-100 line-clamp-2 leading-snug">
                      {label}
                    </div>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => onNavigate('gallery')}
                        className="flex-1 py-1.5 px-2.5 rounded-lg bg-white/5 hover:bg-white/10 border border-white/8 text-[11px] font-medium text-zinc-200 cursor-pointer"
                      >
                        Editar / Legendas
                      </button>
                      {onScheduleClip && (
                        <button
                          type="button"
                          onClick={() => onScheduleClip(c.id)}
                          className="inline-flex items-center gap-1 py-1.5 px-2.5 rounded-lg bg-violet-600/20 hover:bg-violet-600/35 border border-violet-500/40 text-[11px] font-semibold text-violet-200 cursor-pointer"
                          title="Publicar ou agendar este vídeo"
                        >
                          <Send className="w-3 h-3" />
                          Postar
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* 5. ATALHOS DE PÓS-PRODUÇÃO & AUTOMAÇÃO */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {[
          { id: 'gallery', title: 'Biblioteca & Legendas Pro', sub: 'Editor estilo YouTube Studio', icon: Film, color: 'text-violet-400' },
          { id: 'studio', title: 'Estúdio Visual', sub: 'Cortes, filtros, músicas e Voz IA', icon: Sliders, color: 'text-fuchsia-400' },
          { id: 'publish', title: 'Publicar & Agenda', sub: 'Capa Reels, música e nuvem Meta', icon: CalendarClock, color: 'text-sky-400' },
          { id: 'automations', title: 'Piloto Automático', sub: `${stats.automationsActive} rotina(s) ativa(s)`, icon: Bot, color: 'text-emerald-400' },
        ].map((item) => {
          const Icon = item.icon
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onNavigate(item.id)}
              className="p-3.5 rounded-2xl glass-panel border border-white/8 hover:border-white/20 text-left flex items-center gap-3 cursor-pointer transition-all hover:-translate-y-0.5"
            >
              <div className="w-9 h-9 rounded-xl bg-black/50 border border-white/8 flex items-center justify-center shrink-0">
                <Icon className={`w-4 h-4 ${item.color}`} />
              </div>
              <div className="min-w-0">
                <div className="text-xs font-bold text-zinc-100 truncate">{item.title}</div>
                <div className="text-[11px] text-zinc-400 truncate mt-0.5">{item.sub}</div>
              </div>
            </button>
          )
        })}
      </div>

      {/* 6. CHECKLIST DE CONFIGURAÇÃO COMPACTO */}
      <div className="rounded-2xl glass-panel border border-white/8 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span
              className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${
                completedCount >= 3
                  ? 'bg-emerald-950/70 border-emerald-500/40 text-emerald-300'
                  : 'bg-amber-950/70 border-amber-500/40 text-amber-200'
              }`}
            >
              {completedCount}/4 prontos
            </span>
            <div className="text-xs font-semibold text-zinc-100">
              {completedCount >= 4
                ? 'Estúdio 100% configurado e pronto para escalar!'
                : 'Checklist de Configuração — deixe tudo redondo em 2 minutos'}
            </div>
          </div>
          <button
            type="button"
            onClick={() => setShowChecklist((v) => !v)}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white/5 border border-white/10 hover:border-white/20 text-[11px] text-zinc-300 cursor-pointer"
          >
            {showChecklist ? (
              <>
                Recolher <ChevronUp className="w-3.5 h-3.5" />
              </>
            ) : (
              <>
                Ver checklist <ChevronDown className="w-3.5 h-3.5" />
              </>
            )}
          </button>
        </div>

        {showChecklist && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 mt-3.5 pt-3.5 border-t border-white/8">
            {setupSteps.map((st) => (
              <button
                key={st.id}
                type="button"
                onClick={st.action}
                className={`p-3 rounded-xl border text-left transition-all cursor-pointer flex flex-col justify-between gap-2 ${
                  st.done
                    ? 'bg-emerald-950/15 border-emerald-700/35 hover:border-emerald-500/60'
                    : 'bg-black/40 border-white/8 hover:border-violet-500/60'
                }`}
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-zinc-100">
                    {st.done ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    ) : (
                      <Circle className="w-4 h-4 text-zinc-600 shrink-0" />
                    )}
                    <span className="truncate">{st.title}</span>
                  </div>
                  <p className="text-[11px] text-zinc-400 leading-relaxed">{st.desc}</p>
                </div>
                <span className="text-[11px] font-semibold text-violet-300 inline-flex items-center gap-1">
                  {st.cta} <ArrowRight className="w-3 h-3" />
                </span>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Rodapé discreto */}
      <div className="rounded-xl bg-white/[0.02] border border-white/6 px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 text-[11px] text-zinc-400">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>100% local & privado · metadados EXIF removidos automaticamente antes de exportar ou publicar.</span>
        </div>
        <div className="flex items-center gap-4">
          {onOpenHelp && (
            <button
              type="button"
              onClick={onOpenHelp}
              className="text-zinc-300 hover:text-white font-medium cursor-pointer"
            >
              Central de Ajuda
            </button>
          )}
          <button
            type="button"
            onClick={() => onNavigate('viral')}
            className="inline-flex items-center gap-1 text-amber-300 hover:text-amber-200 font-semibold cursor-pointer"
          >
            <Flame className="w-3.5 h-3.5" /> Legendas Virais
          </button>
        </div>
      </div>
    </div>
  )
}
