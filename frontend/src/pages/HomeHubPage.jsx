import { useEffect, useState } from 'react'
import {
  Scissors,
  Radar,
  Clapperboard,
  Film,
  Sliders,
  CalendarClock,
  LayoutTemplate,
  ArrowUpRight,
  ArrowRight,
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
  TrendingUp,
} from 'lucide-react'
import { api } from '../api/client'

function getTimeGreeting() {
  const h = new Date().getHours()
  if (h < 12) return 'Bom dia'
  if (h < 18) return 'Boa tarde'
  return 'Boa noite'
}

function formatTimecode(sec) {
  const s = Math.max(0, Math.round(Number(sec || 0)))
  const m = Math.floor(s / 60)
  const r = s % 60
  return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`
}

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
      title: 'Motor de IA',
      desc: hasAiText ? `Ativo: ${(ai.provider || 'ollama').toUpperCase()}` : 'Conecte Gemini, OpenAI, Groq ou Ollama.',
      cta: hasAiText ? 'Ajustar' : 'Configurar',
      action: () => onNavigate('settings'),
    },
    {
      id: 'page',
      done: hasPage,
      title: 'Página & Identidade',
      desc: hasPage ? `${profiles.length} perfil(is) · ${activeProfile?.name || '—'}` : 'Defina nome, avatar e capa de Reels.',
      cta: hasPage ? 'Gerenciar' : 'Criar',
      action: () => onNavigate('pages'),
    },
    {
      id: 'social',
      done: hasSocialConnected,
      title: 'Conexão Meta Permanente',
      desc: igOk && fbOk ? 'Instagram + Facebook prontos.' : hasSocialConnected ? 'Conectado parcialmente.' : 'Conecte IG + FB em 5 passos guiados.',
      cta: hasSocialConnected ? 'Raio-X' : 'Conectar',
      action: () => (onOpenConnectWizard ? onOpenConnectWizard() : onNavigate('pages')),
    },
    {
      id: 'img_ai',
      done: hasFastImageApi,
      title: 'Geração de Cenas IA',
      desc: hasFastImageApi ? 'Pronto para séries e posts 4:5.' : 'Configure Gemini ou Cloudflare FLUX.',
      cta: 'Motores',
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
      setRecentClips(clipsList.slice(0, 6))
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
      notify?.('Download iniciado! Acompanhe o progresso na fila.')
      onNavigate('downloader')
    } catch (err) {
      notify?.(err.message || 'Falha ao iniciar download.', 'error')
    } finally {
      setDownloadingQuick(false)
    }
  }

  return (
    <div className="space-y-8">
      {/* =====================================================================
          1. EDITORIAL MASTHEAD + PRECISION INTAKE DECK
          ===================================================================== */}
      <section className="space-y-6">
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-6">
          <div className="space-y-3 max-w-2xl">
            <div className="flex flex-wrap items-center gap-2.5 text-[11px] font-mono uppercase tracking-[0.14em] text-[#9B978F]">
              <span className="inline-flex items-center gap-1.5 text-[#FF7C59]">
                <span className="w-1.5 h-1.5 rounded-full bg-[#FF5A36]" />
                {getTimeGreeting()}
                {activeProfile?.name ? ` · ${activeProfile.name}` : ''}
              </span>
              <span className="text-[#343338]">/</span>
              <span>Estúdio Local</span>
              {onStartTour && (
                <>
                  <span className="text-[#343338]">/</span>
                  <button
                    type="button"
                    onClick={onStartTour}
                    className="inline-flex items-center gap-1 text-[#CAC5BC] hover:text-[#F4F1EA] cursor-pointer transition-colors normal-case font-sans tracking-normal font-medium"
                  >
                    <Compass className="w-3 h-3 text-[#FF7C59]" />
                    Tour de 1 min
                  </button>
                </>
              )}
            </div>

            <h2 className="text-3xl sm:text-[40px] font-bold text-[#F4F1EA] leading-[1.06] tracking-[-0.03em]">
              Produza e distribua em escala,{' '}
              <span className="editorial-serif italic font-normal text-[#FF7C59] tracking-normal">
                sem perder a assinatura.
              </span>
            </h2>
          </div>

          {/* Telemetria Editorial com divisores hairline (zero cards pesados) */}
          <div className="flex flex-wrap items-center gap-6 sm:gap-7 pb-1 border-t lg:border-t-0 pt-4 lg:pt-0 border-white/[0.07]">
            {[
              { label: 'Biblioteca', value: totalVideos, tab: 'gallery', accent: 'text-[#F4F1EA]' },
              {
                label: 'Na Agenda',
                value: stats.scheduledTotal,
                tab: 'publish',
                accent: stats.scheduledTotal > 0 ? 'text-sky-300' : 'text-[#F4F1EA]',
                cloud: stats.scheduledCloud > 0,
              },
              {
                label: 'Automações',
                value: stats.automationsActive,
                tab: 'automations',
                accent: stats.automationsActive > 0 ? 'text-emerald-300' : 'text-[#F4F1EA]',
              },
              { label: 'Posts 4:5', value: stats.imagePosts, tab: 'image_posts', accent: 'text-[#F4F1EA]' },
            ].map((m, idx) => (
              <button
                key={m.label}
                type="button"
                onClick={() => onNavigate(m.tab)}
                className={`group text-left cursor-pointer ${
                  idx > 0 ? 'pl-6 sm:pl-7 border-l border-white/[0.08]' : ''
                }`}
              >
                <div className={`text-2xl sm:text-[28px] font-mono font-semibold tabular-nums leading-none flex items-center gap-1.5 ${m.accent} group-hover:text-white transition-colors`}>
                  {m.value}
                  {m.cloud && <Cloud className="w-4 h-4 text-sky-400" />}
                </div>
                <div className="text-[11px] text-[#726F69] group-hover:text-[#CAC5BC] mt-1.5 transition-colors">
                  {m.label}
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Deck de Entrada Rápida por Link */}
        <div
          data-tour="quick-drop"
          className="rounded-2xl bg-[#131317] border border-white/[0.11] focus-within:border-[#FF5A36]/55 p-2 flex flex-col sm:flex-row items-stretch sm:items-center gap-2 shadow-[0_14px_40px_rgba(0,0,0,0.45)] transition-colors"
        >
          <div className="flex items-center gap-3 flex-1 px-3">
            <Link2 className="w-4 h-4 text-[#FF5A36] shrink-0" />
            <input
              type="text"
              value={quickUrl}
              onChange={(e) => setQuickUrl(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && quickUrl.trim()) handleQuickDownload()
              }}
              placeholder="Cole um link do YouTube, Instagram Reels, TikTok ou Facebook para agir agora..."
              className="flex-1 bg-transparent py-2.5 text-sm text-[#F4F1EA] placeholder:text-[#66635E] focus:outline-none focus:shadow-none"
            />
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={handleQuickDownload}
              disabled={downloadingQuick}
              className="flex-1 sm:flex-none inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#1D1D23] hover:bg-[#25252D] border border-white/[0.09] text-[#E5E1D8] text-xs font-semibold cursor-pointer transition-colors disabled:opacity-50"
            >
              {downloadingQuick ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <Download className="w-3.5 h-3.5 text-[#9B978F]" />
              )}
              Baixar Limpo
            </button>
            <button
              type="button"
              onClick={handleQuickCut}
              className="flex-1 sm:flex-none inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl btn-ivory text-xs cursor-pointer"
            >
              <Scissors className="w-3.5 h-3.5" />
              Gerar Cortes 9:16
            </button>
          </div>
        </div>
      </section>

      {/* =====================================================================
          2. ASYMMETRIC BENTO GRID — AS 5 FÁBRICAS DE PRODUÇÃO
          ===================================================================== */}
      <section className="space-y-3.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <span className="text-[11px] font-mono uppercase tracking-[0.14em] text-[#726F69]">
              Fábricas de Produção
            </span>
            <span className="text-[10px] font-mono text-[#52504C]">01 — 05</span>
          </div>
          <span className="hidden sm:inline text-[11px] text-[#726F69]">
            Atalho global <span className="kbd-chip ml-1">Ctrl K</span>
          </span>
        </div>

        {/* Linha 1: Duas Fábricas Protagonistas (7 + 5 colunas) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          {/* HERO 01: RADAR VIRAL PRO (7 cols) */}
          <div
            onClick={() => onNavigate('adapt_hub')}
            className="lg:col-span-7 group relative overflow-hidden rounded-2xl bg-[#141418] studio-grid-bg border border-white/[0.09] hover:border-[#FF5A36]/50 p-6 flex flex-col justify-between gap-6 cursor-pointer transition-all duration-200 hover:shadow-[0_20px_50px_rgba(0,0,0,0.5)]"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="space-y-2 max-w-md">
                <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.14em]">
                  <span className="text-[#FF5A36] font-semibold">01 · RADAR VIRAL PRO</span>
                  <span className="text-[#343338]">•</span>
                  <span className="text-[#9B978F]">23 nichos calibrados</span>
                </div>
                <h3 className="text-xl sm:text-2xl font-bold text-[#F4F1EA] leading-tight">
                  Mineração de virais prontos para repost
                </h3>
                <p className="text-xs sm:text-[13px] text-[#9B978F] leading-relaxed">
                  Extraia Shorts e vídeos reais acima de <strong className="text-[#E5E1D8]">100k a 100M+ views</strong> com piso configurável, modo anti-spam e adaptação em lote com card branco ou preto.
                </p>
              </div>
              <div className="w-10 h-10 rounded-xl bg-[#1C1C22] border border-white/[0.09] group-hover:border-[#FF5A36]/40 flex items-center justify-center shrink-0 transition-colors">
                <Radar className="w-5 h-5 text-[#FF5A36]" />
              </div>
            </div>

            {/* Micro-preview editorial do ranking viral (zero ícone genérico) */}
            <div className="grid grid-cols-3 gap-2">
              {[
                { tier: 'MEGA', views: '12.0M', niche: 'Religião & Fé', bar: 'w-[92%] bg-amber-400' },
                { tier: 'MEGA', views: '74.0M', niche: 'Viagens 4K', bar: 'w-[98%] bg-[#FF5A36]' },
                { tier: 'VIRAL', views: '4.4M', niche: 'Receitas & Humor', bar: 'w-[76%] bg-emerald-400' },
              ].map((row) => (
                <div
                  key={row.niche}
                  className="rounded-xl bg-[#0D0D10]/90 border border-white/[0.06] px-3 py-2.5 space-y-1.5"
                >
                  <div className="flex items-center justify-between text-[10px] font-mono">
                    <span className="text-[#726F69]">{row.tier}</span>
                    <span className="text-[#F4F1EA] font-semibold tabular-nums inline-flex items-center gap-0.5">
                      <TrendingUp className="w-2.5 h-2.5 text-[#FF5A36]" />
                      {row.views}
                    </span>
                  </div>
                  <div className="text-[11px] font-medium text-[#CAC5BC] truncate">{row.niche}</div>
                  <div className="h-1 rounded-full bg-white/[0.06] overflow-hidden">
                    <div className={`h-full rounded-full ${row.bar}`} />
                  </div>
                </div>
              ))}
            </div>

            <div className="flex items-center justify-between pt-3 border-t border-white/[0.07]">
              <span className="text-[11px] font-mono text-[#726F69] tabular-nums">
                {stats.adapted} adaptado(s) na biblioteca
              </span>
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#F4F1EA] group-hover:text-[#FF7C59] transition-colors">
                Abrir Radar Viral
                <ArrowUpRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
              </span>
            </div>
          </div>

          {/* HERO 02: CORTES DE VÍDEOS LONGOS (5 cols) */}
          <div
            onClick={() => onNavigate('clips_factory')}
            className="lg:col-span-5 group relative overflow-hidden rounded-2xl bg-[#141418] border border-white/[0.09] hover:border-white/[0.2] p-6 flex flex-col justify-between gap-6 cursor-pointer transition-all duration-200 hover:shadow-[0_20px_50px_rgba(0,0,0,0.5)]"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="space-y-2">
                <div className="text-[10px] font-mono uppercase tracking-[0.14em] text-[#9B978F]">
                  02 · CORTES IA · 9:16
                </div>
                <h3 className="text-xl font-bold text-[#F4F1EA] leading-tight">
                  Cortes de Vídeos Longos
                </h3>
                <p className="text-xs sm:text-[13px] text-[#9B978F] leading-relaxed">
                  YouTube, podcasts e episódios clássicos transformados em cortes verticais precisos com legendas sincronizadas por palavra.
                </p>
              </div>
              <div className="w-10 h-10 rounded-xl bg-[#1C1C22] border border-white/[0.09] flex items-center justify-center shrink-0">
                <Scissors className="w-4 h-4 text-[#F4F1EA]" />
              </div>
            </div>

            {/* Motivo gráfico minimalista de timeline de corte */}
            <div className="rounded-xl bg-[#0D0D10] border border-white/[0.06] p-3 space-y-2">
              <div className="flex items-center justify-between text-[10px] font-mono text-[#726F69]">
                <span>TIMELINE · WHISPER LARGE-V3</span>
                <span className="text-[#FF7C59]">00:14 — 00:48</span>
              </div>
              <div className="h-7 flex items-center gap-[3px] px-1">
                {[28, 45, 32, 70, 88, 95, 62, 78, 92, 55, 40, 84, 96, 72, 60, 48, 35, 68, 80, 42, 30, 52, 64, 38].map((h, i) => (
                  <span
                    key={i}
                    style={{ height: `${h}%` }}
                    className={`flex-1 rounded-full ${
                      i >= 3 && i <= 14 ? 'bg-[#FF5A36]/85' : 'bg-white/[0.12]'
                    }`}
                  />
                ))}
              </div>
            </div>

            <div className="flex items-center justify-between pt-3 border-t border-white/[0.07]">
              <span className="text-[11px] font-mono text-[#726F69] tabular-nums">
                {stats.clips} corte(s) gerado(s)
              </span>
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#F4F1EA] group-hover:text-[#FF7C59] transition-colors">
                Gerar Cortes
                <ArrowUpRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
              </span>
            </div>
          </div>
        </div>

        {/* Linha 2: Três Decks Complementares (4 + 4 + 4 colunas) */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[
            {
              id: 'ai_series',
              num: '03',
              tag: '100% ORIGINAL',
              title: 'Novelas & Séries IA',
              desc: 'Histórias em capítulos e gerador retrô 50s–2000s com personagens fixos, narração IA e trilha.',
              meta: `${stats.seriesProjects} série(s) · ${stats.aiSeriesClips} cap.`,
              icon: Clapperboard,
            },
            {
              id: 'image_posts',
              num: '04',
              tag: 'EDITORIAL 4:5',
              title: 'Posts de Imagem',
              desc: 'Curiosidades verificadas com fontes reais de 195 países e 27 estados brasileiros prontas para feed.',
              meta: `${stats.imagePosts} post(s) criado(s)`,
              icon: ImageIcon,
            },
            {
              id: 'downloader',
              num: '05',
              tag: 'MP4 LIMPO',
              title: 'Downloader Direto',
              desc: 'Baixe de TikTok, YouTube, Instagram e Facebook sem metadados EXIF direto para a Biblioteca.',
              meta: `${stats.downloaded} vídeo(s) baixado(s)`,
              icon: Download,
            },
          ].map((deck) => {
            const Icon = deck.icon
            return (
              <div
                key={deck.id}
                onClick={() => onNavigate(deck.id)}
                className="group rounded-2xl studio-card p-5 flex flex-col justify-between gap-5 cursor-pointer hover:bg-[#17171C]"
              >
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-mono uppercase tracking-[0.14em] text-[#726F69]">
                      {deck.num} · {deck.tag}
                    </span>
                    <Icon className="w-4 h-4 text-[#9B978F] group-hover:text-[#FF5A36] transition-colors" />
                  </div>
                  <h4 className="text-base font-bold text-[#F4F1EA]">{deck.title}</h4>
                  <p className="text-xs text-[#9B978F] leading-relaxed">{deck.desc}</p>
                </div>

                <div className="flex items-center justify-between pt-3 border-t border-white/[0.06]">
                  <span className="text-[11px] font-mono text-[#726F69] tabular-nums">{deck.meta}</span>
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#CAC5BC] group-hover:text-[#F4F1EA] transition-colors">
                    Abrir
                    <ArrowRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5" />
                  </span>
                </div>
              </div>
            )
          })}
        </div>
      </section>

      {/* =====================================================================
          3. WORKSPACE INFERIOR (8 cols Filmstrip + 4 cols Saúde & Checklist)
          ===================================================================== */}
      <section className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* Coluna Esquerda (8 cols): Contact Sheet de Projetos + Atalhos de Pós */}
        <div className="xl:col-span-8 space-y-5">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-[11px] font-mono uppercase tracking-[0.14em] text-[#726F69]">
                Projetos Recentes na Biblioteca
              </h3>
              <button
                type="button"
                onClick={() => onNavigate('gallery')}
                className="text-xs font-semibold text-[#CAC5BC] hover:text-[#F4F1EA] inline-flex items-center gap-1 cursor-pointer transition-colors"
              >
                Abrir Biblioteca ({totalVideos}) <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>

            {recentClips.length === 0 ? (
              <div className="rounded-2xl studio-card p-10 text-center space-y-2.5">
                <Film className="w-6 h-6 text-[#52504C] mx-auto" />
                <div className="text-sm font-semibold text-[#E5E1D8]">Sua biblioteca está pronta para o primeiro corte</div>
                <p className="text-xs text-[#726F69] max-w-md mx-auto">
                  Cole um link acima ou abra o Radar Viral para minerar seus primeiros vídeos de alto alcance.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
                {recentClips.map((c) => {
                  const label = (c.page_template?.header_text || '').trim() || c.title || c.id
                  return (
                    <div
                      key={c.id}
                      className="group rounded-2xl studio-card overflow-hidden flex flex-col"
                    >
                      <div
                        onClick={() => onNavigate('gallery')}
                        className="relative h-40 bg-[#08080A] overflow-hidden cursor-pointer flex items-center justify-center"
                      >
                        {c.thumb_url ? (
                          <img
                            src={c.thumb_url}
                            alt={label}
                            className="w-full h-full object-cover opacity-90 group-hover:scale-[1.03] transition-transform duration-300"
                          />
                        ) : (
                          <Play className="w-6 h-6 text-[#52504C]" />
                        )}
                        <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/10 to-transparent" />
                        <span className="absolute bottom-2 left-2.5 px-1.5 py-0.5 rounded bg-black/75 border border-white/10 text-[10px] font-mono tabular-nums text-[#E5E1D8]">
                          {formatTimecode(c.duration)}
                        </span>
                        {c.published && (
                          <span className="absolute top-2.5 right-2.5 px-2 py-0.5 rounded bg-emerald-950/90 border border-emerald-500/40 text-[9px] font-mono font-bold tracking-wider text-emerald-300">
                            PUBLICADO
                          </span>
                        )}
                      </div>
                      <div className="p-3.5 flex-1 flex flex-col justify-between gap-3">
                        <div className="text-xs font-semibold text-[#F4F1EA] line-clamp-2 leading-snug">
                          {label}
                        </div>
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => onNavigate('gallery')}
                            className="flex-1 py-1.5 px-2.5 rounded-lg bg-[#1C1C22] hover:bg-[#24242C] border border-white/[0.07] text-[11px] font-medium text-[#E5E1D8] cursor-pointer transition-colors"
                          >
                            Editar / Legendas
                          </button>
                          {onScheduleClip && (
                            <button
                              type="button"
                              onClick={() => onScheduleClip(c.id)}
                              className="inline-flex items-center gap-1 py-1.5 px-3 rounded-lg bg-[#F4F1EA] hover:bg-white text-[#0B0B0D] text-[11px] font-bold cursor-pointer transition-colors"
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
            )}
          </div>

          {/* Barra de Pós-Produção & Distribuição */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {[
              { id: 'gallery', title: 'Legendas Pro', sub: 'Waveform + revisão', icon: Film },
              { id: 'studio', title: 'Estúdio Visual', sub: 'Cor, corte & Voz IA', icon: Sliders },
              { id: 'publish', title: 'Agenda Meta', sub: 'Capa Reels + nuvem', icon: CalendarClock },
              { id: 'automations', title: 'Piloto Auto', sub: `${stats.automationsActive} rotina(s)`, icon: Bot },
            ].map((item) => {
              const Icon = item.icon
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onNavigate(item.id)}
                  className="group p-3.5 rounded-xl studio-card hover:bg-[#19191F] text-left space-y-2 cursor-pointer"
                >
                  <Icon className="w-4 h-4 text-[#9B978F] group-hover:text-[#FF5A36] transition-colors" />
                  <div>
                    <div className="text-xs font-semibold text-[#F4F1EA]">{item.title}</div>
                    <div className="text-[11px] text-[#726F69] mt-0.5 truncate">{item.sub}</div>
                  </div>
                </button>
              )
            })}
          </div>
        </div>

        {/* Coluna Direita (4 cols): Saúde da Página Ativa + Prontidão do Estúdio */}
        <div className="xl:col-span-4 space-y-4">
          <div className="rounded-2xl studio-card p-5 space-y-4">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5 min-w-0">
                {activeProfile?.avatar_filename ? (
                  <img
                    src={`/api/viral/avatar/${activeProfile.avatar_filename}`}
                    alt=""
                    className="w-9 h-9 rounded-lg object-cover ring-1 ring-white/15 shrink-0"
                  />
                ) : (
                  <div className="w-9 h-9 rounded-lg bg-[#1E1E24] border border-white/10 flex items-center justify-center text-xs font-bold text-[#F4F1EA] shrink-0">
                    {(activeProfile?.name || 'P')[0].toUpperCase()}
                  </div>
                )}
                <div className="min-w-0">
                  <div className="text-xs font-bold text-[#F4F1EA] truncate">
                    {activeProfile ? activeProfile.name : 'Sem página configurada'}
                  </div>
                  <div className="text-[11px] font-mono text-[#726F69] truncate">
                    {activeProfile?.handle || 'Crie uma página'}
                  </div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => onNavigate('pages')}
                className="p-1.5 rounded-lg bg-white/[0.04] hover:bg-white/[0.09] border border-white/[0.08] text-[#9B978F] hover:text-[#F4F1EA] cursor-pointer"
                title="Gerenciar Páginas"
              >
                <LayoutTemplate className="w-3.5 h-3.5" />
              </button>
            </div>

            {/* Matriz de Conexões com linhas limpas */}
            <div className="divide-y divide-white/[0.06] border-y border-white/[0.06]">
              {[
                { label: 'Instagram Reels', ok: igOk, detail: igOk ? 'Conectado' : 'Pendente' },
                { label: 'Facebook Page', ok: fbOk, detail: fbOk ? 'Nuvem Meta' : 'Pendente' },
                { label: 'TikTok', ok: ttOk, detail: ttOk ? 'Ativo' : 'Opcional' },
                { label: 'YouTube Shorts', ok: ytOk, detail: ytOk ? 'Ativo' : 'Opcional' },
                { label: `Motor IA (${(ai.provider || 'ollama').toUpperCase()})`, ok: hasAiText, detail: hasAiText ? 'Pronto' : 'Configurar' },
              ].map((net) => (
                <div key={net.label} className="py-2 flex items-center justify-between text-xs">
                  <span className="text-[#CAC5BC]">{net.label}</span>
                  <span className="inline-flex items-center gap-1.5 font-mono text-[11px]">
                    <span
                      className={`w-1.5 h-1.5 rounded-full ${
                        net.ok ? 'bg-emerald-400' : 'bg-[#52504C]'
                      }`}
                    />
                    <span className={net.ok ? 'text-emerald-300' : 'text-[#726F69]'}>{net.detail}</span>
                  </span>
                </div>
              ))}
            </div>

            <button
              type="button"
              onClick={() => (onOpenConnectWizard ? onOpenConnectWizard() : onNavigate('pages'))}
              className="w-full inline-flex items-center justify-center gap-2 py-2.5 px-3.5 rounded-xl bg-[#1D1D23] hover:bg-[#25252D] border border-white/[0.1] text-xs font-semibold text-[#F4F1EA] cursor-pointer transition-colors"
            >
              <PlugZap className="w-3.5 h-3.5 text-[#FF5A36]" />
              {igOk && fbOk ? 'Raio-X do Token & Conexões' : 'Assistente de Conexão Meta'}
            </button>
          </div>

          {/* Checklist Compacto de Prontidão */}
          <div className="rounded-2xl studio-card p-4 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="text-[11px] font-mono font-semibold text-[#F4F1EA] tabular-nums">
                  {completedCount}/4
                </span>
                <span className="text-xs font-semibold text-[#CAC5BC]">
                  Prontidão do Estúdio
                </span>
              </div>
              <button
                type="button"
                onClick={() => setShowChecklist((v) => !v)}
                className="inline-flex items-center gap-1 text-[11px] text-[#9B978F] hover:text-[#F4F1EA] cursor-pointer"
              >
                {showChecklist ? (
                  <>
                    Ocultar <ChevronUp className="w-3.5 h-3.5" />
                  </>
                ) : (
                  <>
                    Abrir <ChevronDown className="w-3.5 h-3.5" />
                  </>
                )}
              </button>
            </div>

            {/* Barra de progresso fina */}
            <div className="h-1 rounded-full bg-white/[0.07] overflow-hidden">
              <div
                className="h-full rounded-full bg-[#FF5A36] transition-all duration-300"
                style={{ width: `${(completedCount / 4) * 100}%` }}
              />
            </div>

            {showChecklist && (
              <div className="space-y-1.5 pt-1">
                {setupSteps.map((st) => (
                  <button
                    key={st.id}
                    type="button"
                    onClick={st.action}
                    className="w-full p-2.5 rounded-xl bg-[#0F0F12] hover:bg-[#19191F] border border-white/[0.06] text-left flex items-center justify-between gap-2 cursor-pointer transition-colors"
                  >
                    <div className="flex items-start gap-2 min-w-0">
                      {st.done ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                      ) : (
                        <Circle className="w-3.5 h-3.5 text-[#52504C] shrink-0 mt-0.5" />
                      )}
                      <div className="min-w-0">
                        <div className="text-xs font-semibold text-[#E5E1D8] truncate">{st.title}</div>
                        <div className="text-[11px] text-[#726F69] truncate">{st.desc}</div>
                      </div>
                    </div>
                    <span className="text-[10px] font-mono text-[#FF7C59] shrink-0">{st.cta} →</span>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Rodapé Discreto */}
      <footer className="pt-4 border-t border-white/[0.06] flex flex-wrap items-center justify-between gap-3 text-[11px] text-[#726F69]">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
          <span>Processamento 100% local · remoção automática de metadados EXIF antes da publicação.</span>
        </div>
        <div className="flex items-center gap-4">
          {onOpenHelp && (
            <button
              type="button"
              onClick={onOpenHelp}
              className="text-[#9B978F] hover:text-[#F4F1EA] cursor-pointer transition-colors"
            >
              Central de Ajuda
            </button>
          )}
          <button
            type="button"
            onClick={() => onNavigate('viral')}
            className="inline-flex items-center gap-1 text-[#FF7C59] hover:text-[#FFA087] font-medium cursor-pointer transition-colors"
          >
            <Flame className="w-3.5 h-3.5" /> Legendas Virais
          </button>
        </div>
      </footer>
    </div>
  )
}
