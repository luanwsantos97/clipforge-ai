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
  HelpCircle,
  ChevronDown,
  ChevronUp,
  Bot,
} from 'lucide-react'
import { api } from '../api/client'

export default function HomeHubPage({ settings, activeProfile, onNavigate, onOpenHelp }) {
  const [stats, setStats] = useState({
    clips: 0,
    adapted: 0,
    aiSeriesClips: 0,
    seriesProjects: 0,
    imagePosts: 0,
    scheduledCloud: 0,
    scheduledTotal: 0,
  })

  // Detecção automática do estado de configuração para guiar iniciantes sem poluir veteranos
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
  const hasSocialConnected = profiles.some(
    (p) => p.fb_page_id || p.ig_user_id || p.tiktok_access_token || p.yt_refresh_token
  )
  const hasFastImageApi = Boolean(
    (ai.cf_account_id && ai.cf_api_token) ||
      ai.hf_api_key ||
      ai.together_api_key ||
      ai.openrouter_api_key ||
      ai.fal_api_key ||
      ai.openai_api_key
  )

  const setupSteps = [
    {
      id: 'ai',
      done: hasAiText,
      title: '1. IA para Roteiros',
      desc: hasAiText
        ? `Ativo: ${(ai.provider || 'ollama').toUpperCase()}`
        : 'Configure Gemini (grátis) ou Ollama local.',
      cta: hasAiText ? 'Ajustar' : 'Configurar',
      tab: 'settings',
    },
    {
      id: 'page',
      done: hasPage,
      title: '2. Página & Marca',
      desc: hasPage
        ? `${profiles.length} página(s) · ativa: ${activeProfile?.name || '—'}`
        : 'Crie nome, @arroba, logo IA e capa Reels.',
      cta: hasPage ? 'Gerenciar' : 'Criar Página',
      tab: 'pages',
    },
    {
      id: 'social',
      done: hasSocialConnected,
      title: '3. Redes Sociais',
      desc: hasSocialConnected
        ? 'Conectado para publicar e agendar!'
        : 'Conecte Facebook/Instagram ou baixe limpo.',
      cta: hasSocialConnected ? 'Conexões' : 'Conectar',
      tab: 'pages',
    },
    {
      id: 'img_ai',
      done: hasFastImageApi,
      title: '4. Imagens IA',
      desc: hasFastImageApi
        ? 'Motor rápido configurado!'
        : 'Use ChatGPT/Gemini logado ou Cloudflare grátis.',
      cta: 'Motores',
      tab: 'settings',
    },
  ]
  const completedCount = setupSteps.filter((s) => s.done).length
  const [showChecklist, setShowChecklist] = useState(completedCount < 3)

  useEffect(() => {
    if (completedCount >= 3) setShowChecklist(false)
  }, [completedCount])

  useEffect(() => {
    let active = true
    Promise.all([
      api.listClips().catch(() => ({ clips: [] })),
      api.listAiSeries().catch(() => ({ series: [] })),
      api.listImagePosts().catch(() => ({ posts: [] })),
      api.listPublishJobs().catch(() => ({ jobs: [] })),
    ]).then(([cRes, sRes, imgRes, jRes]) => {
      if (!active) return
      const clipsList = cRes.clips || []
      const seriesList = sRes.series || []
      const imgList = imgRes.posts || []
      const jobsList = jRes.jobs || []
      setStats({
        clips: clipsList.filter((c) => !c.mode || c.mode === 'clips').length,
        adapted: clipsList.filter((c) => c.mode === 'full_video').length,
        aiSeriesClips: clipsList.filter((c) => c.mode === 'ai_series').length,
        seriesProjects: seriesList.length,
        imagePosts: imgList.length,
        scheduledCloud: jobsList.filter((j) => j.status === 'scheduled_meta').length,
        scheduledTotal: jobsList.filter((j) => j.status === 'scheduled' || j.status === 'scheduled_meta').length,
      })
    })
    return () => {
      active = false
    }
  }, [])

  const totalVideos = stats.clips + stats.adapted + stats.aiSeriesClips

  const FACTORIES = [
    {
      id: 'clips_factory',
      badge: '1 · VÍDEOS LONGOS',
      idealFor: 'Podcasts, Lives & Entrevistas',
      title: 'Cortes de Vídeos Longos',
      desc: 'Cole um link longo ou MP4. A IA acha os trechos virais, corta em 9:16 e sincroniza legendas.',
      cta: 'Criar Cortes',
      countLabel: `${stats.clips} corte(s) prontos`,
      icon: Scissors,
      accent: 'from-violet-600 to-indigo-600',
      glow: 'hover:border-violet-500/60 hover:shadow-violet-950/50',
      badgeCls: 'bg-violet-500/15 text-violet-200 border-violet-500/35',
    },
    {
      id: 'adapt_hub',
      badge: '2 · RADAR & ADAPTAÇÃO',
      idealFor: 'Viagens, Receitas & Memes',
      title: 'Radar Viral & Vídeos',
      desc: 'Descubra paisagens paradisíacas e virais por nicho com card branco/preto ampliado e texto apelativo IA.',
      cta: 'Abrir Radar',
      countLabel: `${stats.adapted} vídeo(s) adaptados`,
      icon: Radar,
      accent: 'from-sky-500 to-cyan-600',
      glow: 'hover:border-sky-500/60 hover:shadow-sky-950/50',
      badgeCls: 'bg-sky-500/15 text-sky-200 border-sky-500/35',
    },
    {
      id: 'ai_series',
      badge: '3 · 100% ORIGINAL IA',
      idealFor: 'Novelas, Retrô 50–2000 & Viagens',
      title: 'Novelas & Séries IA',
      desc: 'Gere séries em capítulos + sorteador aleatório Retrô & Vintage com Voz IA grátis e trilha musical.',
      cta: 'Criar Série IA',
      countLabel: `${stats.seriesProjects} série(s) · ${stats.aiSeriesClips} cap.`,
      icon: Clapperboard,
      accent: 'from-fuchsia-600 to-pink-600',
      glow: 'hover:border-fuchsia-500/60 hover:shadow-fuchsia-950/50',
      badgeCls: 'bg-fuchsia-500/15 text-fuchsia-200 border-fuchsia-500/35',
    },
    {
      id: 'image_posts',
      badge: '4 · IMAGENS EDITORIAIS',
      idealFor: 'Curiosidades & 195 Países + Brasil',
      title: 'Posts de Imagem',
      desc: 'Cards 4:5 com fatos verificados e fontes reais sobre qualquer país do mundo ou estado brasileiro.',
      cta: 'Criar Post Imagem',
      countLabel: `${stats.imagePosts} post(s) criados`,
      icon: ImageIcon,
      accent: 'from-emerald-500 to-teal-600',
      glow: 'hover:border-emerald-500/60 hover:shadow-emerald-950/50',
      badgeCls: 'bg-emerald-500/15 text-emerald-200 border-emerald-500/35',
    },
  ]

  return (
    <div className="space-y-6">
      {/* Hero Vivo + Métricas Clicáveis */}
      <div className="relative overflow-hidden rounded-3xl glass-panel border border-violet-500/25 p-6 sm:p-7 flex flex-col lg:flex-row lg:items-center justify-between gap-6 shadow-2xl shadow-black/40">
        <div className="pointer-events-none absolute -top-24 -right-24 w-72 h-72 rounded-full bg-fuchsia-600/15 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 -left-24 w-64 h-64 rounded-full bg-violet-600/15 blur-3xl" />

        <div className="relative space-y-2.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-bold text-violet-200 bg-violet-500/15 border border-violet-400/30 px-3 py-0.5 rounded-full">
              <Sparkles className="w-3 h-3 text-violet-300" />
              ClipForge AI Studio v2.0
            </span>
            {onOpenHelp && (
              <button
                type="button"
                onClick={onOpenHelp}
                className="inline-flex items-center gap-1 text-[11px] font-medium text-zinc-200 hover:text-white bg-zinc-900/90 border border-zinc-700/80 hover:border-violet-400/50 px-3 py-0.5 rounded-full cursor-pointer transition-colors"
              >
                <HelpCircle className="w-3 h-3 text-violet-400" />
                Guia Passo a Passo
              </button>
            )}
          </div>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
            O que vamos criar e publicar hoje?
          </h2>
          <p className="text-xs sm:text-sm text-zinc-300/90 max-w-2xl leading-relaxed">
            Escolha uma das <strong className="text-white">4 fábricas</strong> abaixo — tudo sai limpo de metadados, pronto para revisar na Biblioteca e publicar no Instagram, Facebook, TikTok ou YouTube.
          </p>
        </div>

        {/* Métricas Rápidas */}
        <div className="relative grid grid-cols-3 gap-2.5 shrink-0">
          <button
            type="button"
            onClick={() => onNavigate('gallery')}
            className="p-3.5 rounded-2xl bg-zinc-950/80 border border-zinc-800 hover:border-violet-500/60 text-left cursor-pointer transition-all hover:-translate-y-0.5"
          >
            <div className="text-2xl font-extrabold text-white">{totalVideos}</div>
            <div className="text-[11px] text-zinc-400 mt-0.5">Vídeos Prontos</div>
          </button>
          <button
            type="button"
            onClick={() => onNavigate('image_posts')}
            className="p-3.5 rounded-2xl bg-zinc-950/80 border border-zinc-800 hover:border-emerald-500/60 text-left cursor-pointer transition-all hover:-translate-y-0.5"
          >
            <div className="text-2xl font-extrabold text-emerald-300">{stats.imagePosts}</div>
            <div className="text-[11px] text-zinc-400 mt-0.5">Posts Imagem</div>
          </button>
          <button
            type="button"
            onClick={() => onNavigate('publish')}
            className="p-3.5 rounded-2xl bg-zinc-950/80 border border-zinc-800 hover:border-sky-500/60 text-left cursor-pointer transition-all hover:-translate-y-0.5"
          >
            <div className="text-2xl font-extrabold text-sky-300 flex items-center gap-1">
              {stats.scheduledTotal}
              {stats.scheduledCloud > 0 && <Cloud className="w-4 h-4 text-sky-400" />}
            </div>
            <div className="text-[11px] text-zinc-400 mt-0.5">Na Agenda</div>
          </button>
        </div>
      </div>

      {/* As 4 Fábricas de Conteúdo (Protagonistas da tela!) */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {FACTORIES.map((f) => {
          const Icon = f.icon
          return (
            <div
              key={f.id}
              onClick={() => onNavigate(f.id)}
              className={`group rounded-2xl glass-panel border border-zinc-800/90 ${f.glow} p-5 flex flex-col justify-between gap-4 cursor-pointer transition-all duration-200 hover:-translate-y-1 hover:shadow-2xl`}
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${f.badgeCls}`}>
                    {f.badge}
                  </span>
                  <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${f.accent} flex items-center justify-center shadow-lg shrink-0 group-hover:scale-105 transition-transform`}>
                    <Icon className="w-5 h-5 text-white" />
                  </div>
                </div>

                <div>
                  <h3 className="text-base font-bold text-white group-hover:text-violet-200 transition-colors">
                    {f.title}
                  </h3>
                  <div className="text-[11px] text-zinc-400 mt-0.5">{f.idealFor}</div>
                  <p className="text-xs text-zinc-300/85 mt-2.5 leading-relaxed">{f.desc}</p>
                </div>
              </div>

              <div className="space-y-2.5 pt-3 border-t border-zinc-800/70">
                <div className="text-[11px] text-zinc-400">{f.countLabel}</div>
                <div
                  className={`w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-gradient-to-r ${f.accent} text-white text-xs font-bold shadow-md`}
                >
                  {f.cta}
                  <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Atalhos Rápidos de Pós-Produção & Marca */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        {[
          {
            id: 'automations',
            title: 'Piloto Automático',
            sub: 'Posts pontuais, novelas em série e fila',
            icon: Bot,
            color: 'text-emerald-400',
          },
          {
            id: 'gallery',
            title: 'Biblioteca de Vídeos',
            sub: `${totalVideos} vídeos · legendas pós-download`,
            icon: Film,
            color: 'text-violet-400',
          },
          {
            id: 'studio',
            title: 'Estúdio Visual',
            sub: 'Cortar, filtros, música, Voz IA e legendas',
            icon: Sliders,
            color: 'text-fuchsia-400',
          },
          {
            id: 'publish',
            title: 'Publicar & Agenda',
            sub: 'Capa Reels travável, música e nuvem Meta',
            icon: CalendarClock,
            color: 'text-sky-400',
          },
          {
            id: 'pages',
            title: 'Páginas & Conexões',
            sub: activeProfile ? `Ativa: ${activeProfile.name}` : 'Criar página e conectar redes',
            icon: LayoutTemplate,
            color: 'text-emerald-400',
          },
        ].map((item) => {
          const Icon = item.icon
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onNavigate(item.id)}
              className="p-4 rounded-2xl glass-panel border border-zinc-800/80 hover:border-zinc-700 text-left flex items-center gap-3 cursor-pointer transition-all hover:-translate-y-0.5"
            >
              <div className="w-10 h-10 rounded-xl bg-zinc-950/90 border border-zinc-800 flex items-center justify-center shrink-0">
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

      {/* Checklist Compacto de Configuração (colapsa automaticamente quando pronto!) */}
      <div className="rounded-2xl glass-panel border border-zinc-800/80 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span
              className={`px-2.5 py-1 rounded-full text-[11px] font-bold border ${
                completedCount >= 3
                  ? 'bg-emerald-950/70 border-emerald-600/50 text-emerald-300'
                  : 'bg-amber-950/70 border-amber-600/50 text-amber-200'
              }`}
            >
              {completedCount}/4 prontos
            </span>
            <div className="text-xs font-semibold text-zinc-100">
              {completedCount >= 3
                ? 'Estúdio configurado e pronto para produzir!'
                : 'Primeiros passos — configure seu estúdio em 2 minutos'}
            </div>
          </div>
          <button
            type="button"
            onClick={() => setShowChecklist((v) => !v)}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-950 border border-zinc-800 hover:border-zinc-700 text-[11px] text-zinc-300 cursor-pointer"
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
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 mt-3.5 pt-3.5 border-t border-zinc-800/70">
            {setupSteps.map((st) => (
              <button
                key={st.id}
                type="button"
                onClick={() => onNavigate(st.tab)}
                className={`p-3 rounded-xl border text-left transition-all cursor-pointer flex flex-col justify-between gap-2 ${
                  st.done
                    ? 'bg-emerald-950/15 border-emerald-800/40 hover:border-emerald-600/60'
                    : 'bg-zinc-950/70 border-zinc-800 hover:border-violet-500/60'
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
      <div className="rounded-xl bg-zinc-900/35 border border-zinc-800/60 px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 text-[11px] text-zinc-400">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>100% local & privado · metadados EXIF removidos automaticamente antes de exportar ou publicar.</span>
        </div>
        <button
          type="button"
          onClick={() => onNavigate('viral')}
          className="inline-flex items-center gap-1 text-amber-300 hover:text-amber-200 font-semibold cursor-pointer"
        >
          <Flame className="w-3.5 h-3.5" /> Legendas Virais
        </button>
      </div>
    </div>
  )
}
