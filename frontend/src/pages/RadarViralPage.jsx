import { useEffect, useState } from 'react'
import {
  Radar,
  Search,
  Sparkles,
  Check,
  ExternalLink,
  ListPlus,
  Play,
  Loader2,
  Flame,
  CalendarClock,
  Film,
  LayoutTemplate,
  Users,
  Plus,
  Trash2,
  ShieldCheck,
  Shuffle,
  RotateCcw,
  Smartphone,
  Monitor,
  LayoutGrid,
  ArrowDownWideNarrow,
  Target,
  Eye,
  Crown,
  Zap,
  Globe,
  TrendingUp,
  Repeat2,
} from 'lucide-react'
import { api } from '../api/client'

const RADAR_STORAGE_KEY = 'clipforge_radar_state_v2'

const MIN_VIEWS_PRESETS = [
  { value: 0, label: 'Qualquer' },
  { value: 10_000, label: '10k+' },
  { value: 50_000, label: '50k+ ⚡' },
  { value: 100_000, label: '100k+ 🔥' },
  { value: 500_000, label: '500k+ 🚀' },
  { value: 1_000_000, label: '1M+ 👑' },
]

function loadSavedRadarState() {
  try {
    const raw = localStorage.getItem(RADAR_STORAGE_KEY)
    if (!raw) return {}
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch {
    return {}
  }
}

function formatViews(v) {
  if (!v) return '—'
  if (v >= 1_000_000_000) return `${(v / 1_000_000_000).toFixed(1)}B`
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`
  if (v >= 1_000) return `${(v / 1_000).toFixed(1)}k`
  return String(v)
}

function getTierBadge(item) {
  const tier = item.viral_tier || (item.views >= 1_000_000 ? 'mega' : item.views >= 100_000 ? 'viral' : item.views >= 50_000 ? 'hot' : 'low')
  if (tier === 'mega') {
    return {
      label: 'MEGA VIRAL',
      cls: 'bg-gradient-to-r from-amber-500 to-orange-500 text-zinc-950 font-extrabold shadow-md shadow-amber-500/30',
      viewsCls: 'bg-amber-500/20 border border-amber-400/50 text-amber-200',
    }
  }
  if (tier === 'viral') {
    return {
      label: 'VIRAL',
      cls: 'bg-gradient-to-r from-rose-600 to-fuchsia-600 text-white font-bold shadow-sm',
      viewsCls: 'bg-fuchsia-500/20 border border-fuchsia-400/40 text-fuchsia-200',
    }
  }
  if (tier === 'hot') {
    return {
      label: 'EM ALTA',
      cls: 'bg-violet-600/90 text-white font-bold',
      viewsCls: 'bg-violet-500/20 border border-violet-400/40 text-violet-200',
    }
  }
  return {
    label: null,
    cls: '',
    viewsCls: 'bg-zinc-800/90 text-zinc-200',
  }
}

function defaultLocalDatetime() {
  const d = new Date(Date.now() + 60 * 60 * 1000)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

const PLATFORM_BADGES = {
  youtube: 'bg-red-600/85 text-white',
  dailymotion: 'bg-sky-600/85 text-white',
  odysee: 'bg-rose-600/85 text-white',
  vimeo: 'bg-cyan-600/85 text-white',
  bilibili: 'bg-pink-500/85 text-white',
  archive: 'bg-amber-600/85 text-white',
  tiktok: 'bg-fuchsia-600/85 text-white',
  pexels: 'bg-emerald-600/85 text-white',
  pixabay: 'bg-teal-600/85 text-white',
  twitch: 'bg-purple-600/85 text-white',
  instagram: 'bg-fuchsia-600/85 text-white',
  facebook: 'bg-blue-600/85 text-white',
}

export default function RadarViralPage({
  activeProfile,
  status,
  notify,
  onGoPipeline,
  onGoGallery,
}) {
  const [savedInit] = useState(() => loadSavedRadarState())
  const [subTab, setSubTab] = useState(savedInit.subTab || 'discover') // discover | monitored | batch_links
  const [niches, setNiches] = useState([])
  const [nicheCategories, setNicheCategories] = useState([])
  const [activeCategory, setActiveCategory] = useState(savedInit.activeCategory || 'Todos')
  const [selectedNiche, setSelectedNiche] = useState(savedInit.selectedNiche || 'religiao')
  const [orientation, setOrientation] = useState(savedInit.orientation || '9:16') // 9:16 | 16:9 | all
  const [sortBy, setSortBy] = useState(savedInit.sortBy || 'views') // views | velocity | viral_score | balanced
  const [strictNiche, setStrictNiche] = useState(
    savedInit.strictNiche !== undefined ? Boolean(savedInit.strictNiche) : true
  )
  const [minViews, setMinViews] = useState(
    savedInit.minViews !== undefined ? Number(savedInit.minViews) : 50_000
  )
  const [repostMode, setRepostMode] = useState(
    savedInit.repostMode !== undefined ? Boolean(savedInit.repostMode) : true
  )
  const [includeGlobalVisual, setIncludeGlobalVisual] = useState(
    savedInit.includeGlobalVisual !== undefined ? Boolean(savedInit.includeGlobalVisual) : true
  )
  const [language, setLanguage] = useState(savedInit.language || activeProfile?.language || 'pt')
  const [query, setQuery] = useState(savedInit.query || '')
  const [source, setSource] = useState(savedInit.source || 'all')
  const [limit, setLimit] = useState(savedInit.limit || 40)
  const [period, setPeriod] = useState(savedInit.period || 'month')
  const [maxDuration, setMaxDuration] = useState(savedInit.maxDuration ?? 90)
  const [safeCopyrightOnly, setSafeCopyrightOnly] = useState(Boolean(savedInit.safeCopyrightOnly))
  const [searching, setSearching] = useState(false)
  const [suggesting, setSuggesting] = useState(false)
  const [aiQueries, setAiQueries] = useState(savedInit.aiQueries || [])
  const [results, setResults] = useState(savedInit.results || [])
  const [searchStats, setSearchStats] = useState(savedInit.searchStats || null)
  const [filteredOutCount, setFilteredOutCount] = useState(0)
  const [warnings, setWarnings] = useState(savedInit.warnings || [])
  const [searchPage, setSearchPage] = useState(savedInit.searchPage || 1)
  const [seenIds, setSeenIds] = useState(savedInit.seenIds || [])
  const [lastSearchKey, setLastSearchKey] = useState(savedInit.lastSearchKey || '')

  // Perfis monitorados
  const [monitored, setMonitored] = useState([])
  const [newSourceName, setNewSourceName] = useState('')
  const [newSourceUrl, setNewSourceUrl] = useState('')
  const [newSourceNiche, setNewSourceNiche] = useState('all')
  const [newSourceCooldown, setNewSourceCooldown] = useState(15)

  // Seleção para adaptação em lote
  const [selectedUrls, setSelectedUrls] = useState(savedInit.selectedUrls || [])
  const [pastedLinks, setPastedLinks] = useState('')

  // Opções do lote
  const [mode, setMode] = useState('full_video')
  const [subtitleEnabled, setSubtitleEnabled] = useState(false)
  const [applyTemplate, setApplyTemplate] = useState(true)
  const [cardTheme, setCardTheme] = useState('light') // '' | 'light' | 'dark'
  const [autoViralHeader, setAutoViralHeader] = useState(true)
  const [autoCropStatic, setAutoCropStatic] = useState(true)
  const [trimTopPct, setTrimTopPct] = useState(0)
  const [trimBottomPct, setTrimBottomPct] = useState(0)
  const [headerText, setHeaderText] = useState('')
  const [autoSchedule, setAutoSchedule] = useState(false)
  const [schedPlatform, setSchedPlatform] = useState('instagram')
  const [schedCaptionMode, setSchedCaptionMode] = useState('viral_foreign')
  const [schedStartAt, setSchedStartAt] = useState(defaultLocalDatetime())
  const [schedInterval, setSchedInterval] = useState(6)
  const [startingBatch, setStartingBatch] = useState(false)

  useEffect(() => {
    api.getRadarNiches().then((res) => {
      setNiches(res.niches || [])
      setNicheCategories(res.categories || [])
    }).catch(() => {})
    api.listMonitoredSources().then((res) => setMonitored(res.sources || [])).catch(() => {})
  }, [])

  // Persiste buscas e seleção entre trocas de aba e recarregamentos
  useEffect(() => {
    try {
      localStorage.setItem(
        RADAR_STORAGE_KEY,
        JSON.stringify({
          subTab,
          activeCategory,
          selectedNiche,
          orientation,
          sortBy,
          strictNiche,
          minViews,
          repostMode,
          includeGlobalVisual,
          language,
          query,
          source,
          limit,
          period,
          maxDuration,
          safeCopyrightOnly,
          aiQueries,
          results,
          searchStats,
          warnings,
          searchPage,
          seenIds: seenIds.slice(-300),
          lastSearchKey,
          selectedUrls,
        })
      )
    } catch {
      // ignora erro de quota do navegador
    }
  }, [
    subTab,
    activeCategory,
    selectedNiche,
    orientation,
    sortBy,
    strictNiche,
    minViews,
    repostMode,
    includeGlobalVisual,
    language,
    query,
    source,
    limit,
    period,
    maxDuration,
    safeCopyrightOnly,
    aiQueries,
    results,
    searchStats,
    warnings,
    searchPage,
    seenIds,
    lastSearchKey,
    selectedUrls,
  ])

  const handleSearch = async (override = {}) => {
    setSearching(true)
    setWarnings([])
    try {
      const effNiche = override.niche ?? selectedNiche
      const effQuery = override.query !== undefined ? override.query : query
      const effLang = override.language ?? language
      const effSource = override.source ?? source
      const effLimit = Number(override.limit ?? limit)
      const effPeriod = override.period ?? period
      const effSafe = override.safeCopyrightOnly !== undefined ? override.safeCopyrightOnly : safeCopyrightOnly
      const effOrientation = override.orientation ?? orientation
      const effSortBy = override.sortBy ?? sortBy
      const effStrict = override.strictNiche !== undefined ? override.strictNiche : strictNiche
      const effMinViews = override.minViews !== undefined ? Number(override.minViews) : Number(minViews)
      const effRepost = override.repostMode !== undefined ? override.repostMode : repostMode
      const effGlobalVis = override.includeGlobalVisual !== undefined ? override.includeGlobalVisual : includeGlobalVisual
      const effMaxDur = override.maxDuration !== undefined ? Number(override.maxDuration) : Number(maxDuration)
      const key = `${effNiche}|${effQuery.trim().toLowerCase()}|${effLang}|${effSource}|${effPeriod}|${effSafe}|${effOrientation}|${effSortBy}|${effStrict}|${effMinViews}|${effRepost}|${effGlobalVis}|${effMaxDur}`

      let nextPage = 1
      let excl = []
      if (override.vary || (key === lastSearchKey && results.length > 0 && !override.resetPage)) {
        nextPage = (searchPage % 12) + 1
        excl = [...new Set([...seenIds, ...results.map((r) => r.id)])].slice(-300)
      } else if (override.resetPage) {
        nextPage = 1
        excl = []
      }

      const res = await api.searchRadar({
        niche: effNiche,
        query: effQuery,
        language: effLang,
        source: effSource,
        orientation: effOrientation,
        sort_by: effSortBy,
        strict_niche: effStrict,
        min_views: effMinViews,
        repost_mode: effRepost,
        include_global_visual: effGlobalVis,
        limit: effLimit,
        max_duration: effMaxDur,
        period: effPeriod,
        respect_cooldown: true,
        safe_copyright_only: effSafe,
        page: nextPage,
        exclude_ids: excl,
      })
      const items = res.items || []
      setResults(items)
      setSearchStats(res.stats || null)
      setFilteredOutCount(Number(res.filtered_out_count || 0))
      setWarnings(res.warnings || [])
      setSearchPage(nextPage)
      setLastSearchKey(key)
      if (items.length > 0) {
        setSeenIds((prev) => [...new Set([...prev, ...items.map((r) => r.id)])].slice(-300))
      }
      if (items.length === 0) {
        notify('Nenhum vídeo encontrado com esses filtros. Tente reduzir o piso de views ou alternar 9:16/16:9.', 'error')
      } else {
        const freshTxt =
          typeof res.fresh_count === 'number' && excl.length > 0
            ? ` (${res.fresh_count} inéditos nesta rodada #${nextPage})`
            : ''
        const viral100k = res.stats?.viral_100k_count || 0
        const viralTxt = viral100k > 0 ? ` · ${viral100k} acima de 100k views` : ''
        notify(`${items.length} vídeo(s) encontrados em ${effOrientation === 'all' ? 'todos formatos' : effOrientation}${viralTxt}${freshTxt}!`)
      }
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSearching(false)
    }
  }

  const handleSuggestAI = async () => {
    setSuggesting(true)
    try {
      const res = await api.suggestRadarQueries(selectedNiche, language)
      setAiQueries(res.queries || [])
      notify(`Termos virais sugeridos pela IA (${language.toUpperCase()})!`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSuggesting(false)
    }
  }

  const handleAddMonitored = async () => {
    if (!newSourceName.trim() || !newSourceUrl.trim()) {
      notify('Informe o nome e a URL (ou @usuario do TikTok) da fonte.', 'error')
      return
    }
    try {
      const res = await api.addMonitoredSource({
        name: newSourceName.trim(),
        url: newSourceUrl.trim(),
        niche: newSourceNiche,
        cooldown_minutes: Number(newSourceCooldown || 15),
      })
      setMonitored(res.sources || [])
      setNewSourceName('')
      setNewSourceUrl('')
      notify('Perfil/canal adicionado ao Radar!')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleDeleteMonitored = async (id) => {
    try {
      const res = await api.deleteMonitoredSource(id)
      setMonitored(res.sources || [])
      notify('Fonte removida.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const toggleSelectUrl = (url) => {
    setSelectedUrls((prev) =>
      prev.includes(url) ? prev.filter((u) => u !== url) : [...prev, url]
    )
  }

  const selectTopN = (n) => {
    setSelectedUrls(results.slice(0, n).map((r) => r.url))
  }

  const parsePastedList = () =>
    pastedLinks
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => l.startsWith('http://') || l.startsWith('https://'))

  const effectiveBatchSources =
    subTab === 'batch_links'
      ? [...new Set([...selectedUrls, ...parsePastedList()])]
      : selectedUrls

  const handleStartBatch = async () => {
    const sources = effectiveBatchSources
    if (sources.length === 0) {
      notify('Selecione vídeos no Radar ou cole links para iniciar o lote.', 'error')
      return
    }
    setStartingBatch(true)
    try {
      await api.startBatchAdapt({
        sources,
        mode,
        subtitle_enabled: subtitleEnabled,
        apply_page_template: applyTemplate,
        card_theme: cardTheme || null,
        auto_viral_header: autoViralHeader,
        niche: selectedNiche,
        auto_crop_static: autoCropStatic,
        trim_top_pct: Number(trimTopPct || 0),
        trim_bottom_pct: Number(trimBottomPct || 0),
        header_text: headerText,
        auto_schedule: autoSchedule,
        schedule_platform: schedPlatform,
        schedule_caption_mode: schedCaptionMode,
        schedule_start_at: autoSchedule ? schedStartAt : null,
        schedule_interval_hours: Number(schedInterval || 6),
      })
      notify(`Lote iniciado com ${sources.length} vídeo(s)!`)
      setSelectedUrls([])
      setPastedLinks('')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setStartingBatch(false)
    }
  }

  const batchItems = status?.batch_items || []

  return (
    <div className="space-y-6">
      {/* Sub-abas */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex flex-wrap gap-1 p-1 rounded-xl bg-zinc-900 border border-zinc-800">
          <button
            onClick={() => setSubTab('discover')}
            className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-semibold cursor-pointer ${
              subTab === 'discover'
                ? 'bg-violet-600 text-white'
                : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Radar className="w-3.5 h-3.5" />
            Descobrir por Nicho
          </button>
          <button
            onClick={() => setSubTab('monitored')}
            className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-semibold cursor-pointer ${
              subTab === 'monitored'
                ? 'bg-violet-600 text-white'
                : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Users className="w-3.5 h-3.5" />
            Perfis Monitorados ({monitored.length})
          </button>
          <button
            onClick={() => setSubTab('batch_links')}
            className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-semibold cursor-pointer ${
              subTab === 'batch_links'
                ? 'bg-violet-600 text-white'
                : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <ListPlus className="w-3.5 h-3.5" />
            Importar Links (IG / TikTok / FB)
          </button>
        </div>

        <div className="text-xs text-zinc-400">
          Página ativa:{' '}
          <strong className="text-zinc-100">
            {activeProfile ? `${activeProfile.name} (${activeProfile.handle})` : 'Nenhuma selecionada'}
          </strong>
        </div>
      </div>

      {/* Progresso do Lote */}
      {(status?.batch_total || 0) > 0 && (
        <div className="rounded-2xl bg-zinc-900/80 border border-violet-500/40 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-sm font-semibold text-white flex items-center gap-2">
              {status.running ? (
                <Loader2 className="w-4 h-4 animate-spin text-violet-400" />
              ) : (
                <Film className="w-4 h-4 text-emerald-400" />
              )}
              Fila em Lote: vídeo {status.batch_index || 0} de {status.batch_total} ({status.percent}%)
            </div>
            <div className="flex gap-2">
              <button
                onClick={onGoPipeline}
                className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs cursor-pointer"
              >
                Ver Logs
              </button>
              {!status.running && (status.created_clips?.length || 0) > 0 && (
                <button
                  onClick={onGoGallery}
                  className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer"
                >
                  Abrir Biblioteca ({status.created_clips.length})
                </button>
              )}
            </div>
          </div>
          <div className="w-full h-2.5 rounded-full bg-zinc-800 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-violet-500 to-fuchsia-500 transition-all duration-300"
              style={{ width: `${status.percent || 0}%` }}
            />
          </div>
          {status?.message && (
            <div className="text-xs font-mono text-violet-300 truncate">
              {status.message}
            </div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
            {batchItems.map((it, i) => (
              <div
                key={i}
                className="px-3 py-2 rounded-lg bg-zinc-950 border border-zinc-800 flex items-center justify-between gap-2 text-[11px]"
              >
                <span className="truncate text-zinc-300">{it.source}</span>
                <span
                  className={`font-semibold shrink-0 ${
                    it.status === 'done'
                      ? 'text-emerald-400'
                      : it.status === 'error'
                      ? 'text-red-400'
                      : it.status === 'processing'
                      ? 'text-violet-400'
                      : 'text-zinc-500'
                  }`}
                >
                  {it.status === 'done'
                    ? `OK (${it.clips_count})`
                    : it.status === 'processing'
                    ? 'Processando...'
                    : it.status === 'error'
                    ? 'Erro'
                    : 'Na fila'}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Coluna Esquerda */}
        <div className="xl:col-span-8 space-y-5">
          {subTab === 'discover' && (() => {
            const visibleNiches =
              activeCategory === 'Todos'
                ? niches
                : niches.filter((n) => n.category === activeCategory || n.id === selectedNiche)

            const handleSwitchOrientation = (nextOrient) => {
              setOrientation(nextOrient)
              let nextDur = maxDuration
              if (nextOrient === '16:9' && maxDuration > 0 && maxDuration <= 90) {
                nextDur = 300
                setMaxDuration(300)
              } else if (nextOrient === '9:16' && maxDuration >= 300) {
                nextDur = 90
                setMaxDuration(90)
              }
              if (results.length > 0) {
                handleSearch({ orientation: nextOrient, maxDuration: nextDur, resetPage: true })
              }
            }

            return (
            <>
              <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
                {/* Barra de Formato (9:16 vs 16:9) + Ordenação + Filtro Preciso */}
                <div className="flex flex-wrap items-center justify-between gap-2.5 pb-3 border-b border-zinc-800/80">
                  <div className="inline-flex items-center gap-1 p-1 rounded-xl bg-zinc-950 border border-zinc-800">
                    <button
                      onClick={() => handleSwitchOrientation('9:16')}
                      disabled={searching}
                      title="Prioriza vídeos verticais 9:16 (Reels, Shorts, TikTok)"
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                        orientation === '9:16'
                          ? 'bg-gradient-to-r from-violet-600 to-fuchsia-600 text-white shadow-sm'
                          : 'text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      <Smartphone className="w-3.5 h-3.5" />
                      9:16 Vertical (Reels)
                    </button>
                    <button
                      onClick={() => handleSwitchOrientation('16:9')}
                      disabled={searching}
                      title="Prioriza vídeos horizontais 16:9 (YouTube Widescreen, Dailymotion, Vimeo)"
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                        orientation === '16:9'
                          ? 'bg-gradient-to-r from-sky-600 to-cyan-600 text-white shadow-sm'
                          : 'text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      <Monitor className="w-3.5 h-3.5" />
                      16:9 Horizontal
                    </button>
                    <button
                      onClick={() => handleSwitchOrientation('all')}
                      disabled={searching}
                      title="Exibe vídeos verticais 9:16 e horizontais 16:9 juntos"
                      className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                        orientation === 'all'
                          ? 'bg-zinc-800 text-white'
                          : 'text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      <LayoutGrid className="w-3.5 h-3.5" />
                      Todos
                    </button>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <div className="inline-flex items-center gap-1.5 bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-1.5">
                      <ArrowDownWideNarrow className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                      <select
                        value={sortBy}
                        onChange={(e) => {
                          const nextSort = e.target.value
                          setSortBy(nextSort)
                          if (results.length > 0) {
                            handleSearch({ sortBy: nextSort, resetPage: true })
                          }
                        }}
                        className="bg-transparent text-xs font-semibold text-zinc-100 focus:outline-none cursor-pointer"
                        title="Como ordenar os vídeos encontrados"
                      >
                        <option value="views" className="bg-zinc-900">Mais Vistos (Views)</option>
                        <option value="velocity" className="bg-zinc-900">Explodindo Agora (Views/dia)</option>
                        <option value="viral_score" className="bg-zinc-900">Melhor Nota Viral</option>
                        <option value="balanced" className="bg-zinc-900">Precisão + Alcance</option>
                      </select>
                    </div>

                    <button
                      onClick={() => {
                        const next = !repostMode
                        setRepostMode(next)
                        if (results.length > 0) {
                          handleSearch({ repostMode: next, resetPage: true })
                        }
                      }}
                      disabled={searching}
                      title="Remove lives, spam/apostas, videoclipes oficiais e clipes muito curtos — foca em vídeos prontos para repost viral"
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all cursor-pointer ${
                        repostMode
                          ? 'bg-amber-500/15 border-amber-500/50 text-amber-200'
                          : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      <Repeat2 className={`w-3.5 h-3.5 ${repostMode ? 'text-amber-300' : 'text-zinc-500'}`} />
                      {repostMode ? 'Modo Repost: ON' : 'Modo Repost: OFF'}
                    </button>

                    <button
                      onClick={() => {
                        const next = !strictNiche
                        setStrictNiche(next)
                        if (results.length > 0) {
                          handleSearch({ strictNiche: next, resetPage: true })
                        }
                      }}
                      disabled={searching}
                      title="Bloqueia vídeos fora do assunto selecionado e spam de hashtags"
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all cursor-pointer ${
                        strictNiche
                          ? 'bg-violet-600/20 border-violet-500/60 text-violet-200'
                          : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      <Target className={`w-3.5 h-3.5 ${strictNiche ? 'text-violet-300' : 'text-zinc-500'}`} />
                      {strictNiche ? 'Filtro Preciso: ON' : 'Filtro Preciso: OFF'}
                    </button>
                  </div>
                </div>

                {/* Piso Mínimo de Visualizações + Virais Globais Visuais */}
                <div className="flex flex-wrap items-center justify-between gap-2 py-2 px-3 rounded-xl bg-zinc-950/70 border border-zinc-800/80">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-[11px] font-semibold text-zinc-400 inline-flex items-center gap-1 mr-1">
                      <TrendingUp className="w-3.5 h-3.5 text-amber-400" />
                      Mínimo de Views:
                    </span>
                    {MIN_VIEWS_PRESETS.map((p) => (
                      <button
                        key={p.value}
                        type="button"
                        disabled={searching}
                        onClick={() => {
                          setMinViews(p.value)
                          if (results.length > 0) {
                            handleSearch({ minViews: p.value, resetPage: true })
                          }
                        }}
                        className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition-all cursor-pointer ${
                          minViews === p.value
                            ? 'bg-amber-500/20 border-amber-400/70 text-amber-200 shadow-sm'
                            : 'bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200 hover:border-zinc-700'
                        }`}
                      >
                        {p.label}
                      </button>
                    ))}
                  </div>

                  {(() => {
                    const activeNicheObj = niches.find((n) => n.id === selectedNiche)
                    if (!activeNicheObj?.visual_universal || language !== 'pt') return null
                    return (
                      <button
                        type="button"
                        disabled={searching}
                        onClick={() => {
                          const next = !includeGlobalVisual
                          setIncludeGlobalVisual(next)
                          if (results.length > 0) {
                            handleSearch({ includeGlobalVisual: next, resetPage: true })
                          }
                        }}
                        title="Em nichos visuais (Viagens, Natureza, Pets, Carros, Futebol, DIY, Anime, Música, Gaming), busca também mega virais gringos (10M–90M+ views) perfeitos para repostar com legenda em PT-BR"
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition-all cursor-pointer ${
                          includeGlobalVisual
                            ? 'bg-sky-500/15 border-sky-400/50 text-sky-200'
                            : 'bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                        }`}
                      >
                        <Globe className="w-3 h-3" />
                        {includeGlobalVisual ? 'Mega Virais Globais: ON' : 'Apenas PT-BR'}
                      </button>
                    )
                  })()}
                </div>

                {/* Categorias de Nicho + Nichos (23 opções organizadas) */}
                <div className="space-y-2.5">
                  {nicheCategories.length > 0 && (
                    <div className="flex flex-wrap items-center gap-1.5">
                      {['Todos', ...nicheCategories].map((cat) => (
                        <button
                          key={cat}
                          onClick={() => setActiveCategory(cat)}
                          className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all cursor-pointer ${
                            activeCategory === cat
                              ? 'bg-zinc-100 text-zinc-950'
                              : 'bg-zinc-950/70 text-zinc-400 hover:text-zinc-200 border border-zinc-800/80'
                          }`}
                        >
                          {cat === 'Todos' ? `Todos (${niches.length})` : cat}
                        </button>
                      ))}
                    </div>
                  )}

                  <div className="flex flex-wrap gap-1.5">
                    {visibleNiches.map((n) => (
                      <button
                        key={n.id}
                        onClick={() => {
                          setSelectedNiche(n.id)
                          setQuery('')
                          setAiQueries([])
                        }}
                        className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all cursor-pointer ${
                          selectedNiche === n.id
                            ? 'bg-violet-600/25 border-violet-500 text-white shadow-sm'
                            : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200 hover:border-zinc-700'
                        }`}
                      >
                        {n.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-12 gap-2.5">
                  <div className="sm:col-span-4 relative">
                    <Search className="w-4 h-4 text-zinc-500 absolute left-3.5 top-3" />
                    <input
                      type="text"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                      onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                      placeholder="Termo específico opcional..."
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl pl-10 pr-3 py-2.5 text-sm"
                    />
                  </div>
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    className="sm:col-span-2 bg-zinc-950 border border-zinc-800 rounded-xl px-2 py-2.5 text-xs font-semibold text-violet-200"
                    title="Idioma dos vídeos virais buscados"
                  >
                    <option value="pt">Português BR</option>
                    <option value="en">Inglês (Gringa)</option>
                    <option value="es">Espanhol</option>
                    <option value="all">Global (Todos)</option>
                  </select>
                  <select
                    value={source}
                    onChange={(e) => setSource(e.target.value)}
                    className="sm:col-span-2 bg-zinc-950 border border-zinc-800 rounded-xl px-2 py-2.5 text-xs"
                    title="Escolha todas as fontes ativas ou filtre uma plataforma específica"
                  >
                    <option value="all">Todas Ativas</option>
                    <option value="youtube">YouTube ({orientation === '16:9' ? '16:9' : 'Shorts'})</option>
                    <option value="dailymotion">Dailymotion</option>
                    <option value="odysee">Odysee (sem chave)</option>
                    <option value="vimeo">Vimeo (sem chave)</option>
                    <option value="bilibili">Bilibili (sem chave)</option>
                    <option value="archive">Archive.org (Domínio Público)</option>
                    <option value="tiktok">TikTok #hashtags (cooldown)</option>
                    <option value="pexels">Pexels (chave)</option>
                    <option value="pixabay">Pixabay (chave)</option>
                    <option value="twitch">Twitch Clips (chave)</option>
                    <option value="monitored">Perfis Monitorados</option>
                  </select>
                  <select
                    value={limit}
                    onChange={(e) => setLimit(Number(e.target.value))}
                    className="sm:col-span-2 bg-zinc-950 border border-zinc-800 rounded-xl px-2 py-2.5 text-xs"
                  >
                    <option value={20}>20 vídeos</option>
                    <option value={40}>40 vídeos</option>
                    <option value={60}>60 vídeos</option>
                    <option value={80}>80 vídeos</option>
                  </select>
                  <select
                    value={period}
                    onChange={(e) => {
                      const nextP = e.target.value
                      setPeriod(nextP)
                      if (results.length > 0) {
                        handleSearch({ period: nextP, resetPage: true })
                      }
                    }}
                    className="sm:col-span-2 bg-zinc-950 border border-zinc-800 rounded-xl px-2 py-2.5 text-xs"
                    title="Janela de tempo dos virais"
                  >
                    <option value="month">Mês · Virais</option>
                    <option value="year">Ano · Mega Virais</option>
                    <option value="trending">Top Histórico (M+)</option>
                    <option value="week">Semana · Recentes</option>
                    <option value="day">Hoje / 48h</option>
                  </select>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    onClick={() => handleSearch({ resetPage: true })}
                    disabled={searching}
                    className="inline-flex items-center gap-2 px-5 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer"
                  >
                    {searching ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
                    {searching ? 'Buscando melhores vídeos...' : `Buscar até ${limit} Vídeos`}
                  </button>
                  {results.length > 0 && (
                    <button
                      onClick={() => handleSearch({ vary: true })}
                      disabled={searching}
                      title="Rotaciona hashtags, páginas e evita repetir vídeos que você já viu"
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-xs font-semibold cursor-pointer"
                    >
                      <Shuffle className="w-3.5 h-3.5" />
                      Variar / Buscar Novos
                    </button>
                  )}
                  <button
                    onClick={() => {
                      const next = !safeCopyrightOnly
                      setSafeCopyrightOnly(next)
                      handleSearch({ safeCopyrightOnly: next, resetPage: true })
                    }}
                    disabled={searching}
                    title="Busca apenas em YouTube Creative Commons, Pexels, Pixabay e Domínio Público"
                    className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold border cursor-pointer transition-all ${
                      safeCopyrightOnly
                        ? 'bg-emerald-600/25 border-emerald-400 text-emerald-200 ring-1 ring-emerald-500/40'
                        : 'bg-zinc-900 border-zinc-700 text-zinc-300 hover:border-emerald-500/50'
                    }`}
                  >
                    <ShieldCheck className={`w-3.5 h-3.5 ${safeCopyrightOnly ? 'text-emerald-300' : 'text-zinc-400'}`} />
                    {safeCopyrightOnly ? 'Modo Seguro: ATIVO' : 'Modo Seguro (Sem Copyright)'}
                  </button>
                  <button
                    onClick={handleSuggestAI}
                    disabled={suggesting}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-medium cursor-pointer"
                  >
                    {suggesting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5 text-amber-400" />}
                    Sugerir Termos IA
                  </button>
                  {seenIds.length > 0 && (
                    <button
                      onClick={() => {
                        setSeenIds([])
                        setSearchPage(1)
                        notify('Histórico de vistos zerado!')
                      }}
                      title="Permite exibir novamente vídeos de buscas anteriores"
                      className="inline-flex items-center gap-1 px-2.5 py-2 rounded-xl bg-zinc-900 border border-zinc-800 hover:bg-zinc-800 text-[11px] text-zinc-400 cursor-pointer"
                    >
                      <RotateCcw className="w-3 h-3" />
                      Zerar vistos ({seenIds.length})
                    </button>
                  )}
                  <select
                    value={maxDuration}
                    onChange={(e) => setMaxDuration(Number(e.target.value))}
                    className="bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs ml-auto"
                    title="Duração máxima de cada vídeo"
                  >
                    <option value={60}>Até 60s</option>
                    <option value={90}>Até 90s</option>
                    <option value={180}>Até 3 min</option>
                    <option value={300}>Até 5 min</option>
                    <option value={600}>Até 10 min</option>
                    <option value={0}>Qualquer duração</option>
                  </select>
                </div>

                {aiQueries.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {aiQueries.map((q) => (
                      <button
                        key={q}
                        onClick={() => {
                          setQuery(q)
                          handleSearch({ query: q, resetPage: true })
                        }}
                        className="px-2.5 py-1 rounded-lg bg-amber-500/10 hover:bg-amber-500/20 border border-amber-500/30 text-amber-200 text-[11px] cursor-pointer"
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                )}

                {warnings.length > 0 && (
                  <div className="p-2.5 rounded-xl bg-amber-950/40 border border-amber-700/40 text-[11px] text-amber-200 space-y-0.5">
                    {warnings.map((w, i) => (
                      <div key={i}>{w}</div>
                    ))}
                  </div>
                )}
              </div>

              {results.length > 0 && (() => {
                const topV = searchStats?.top_views ?? Math.max(0, ...results.map((r) => Number(r.views || 0)))
                const sortedVs = results.map((r) => Number(r.views || 0)).sort((a, b) => a - b)
                const medV = searchStats?.median_views ?? (sortedVs[Math.floor(sortedVs.length / 2)] || 0)
                const viral100k = searchStats?.viral_100k_count ?? results.filter((r) => Number(r.views || 0) >= 100_000).length
                const mega1m = searchStats?.mega_1m_count ?? results.filter((r) => Number(r.views || 0) >= 1_000_000).length
                return (
                <div className="space-y-3">
                  {/* Barra de Telemetria Viral */}
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                    <div className="rounded-xl bg-zinc-900/80 border border-amber-500/25 px-3 py-2 flex items-center justify-between">
                      <span className="text-[11px] text-zinc-400">Maior Alcance</span>
                      <span className="text-xs font-extrabold text-amber-300 inline-flex items-center gap-1">
                        <Crown className="w-3.5 h-3.5" />
                        {formatViews(topV)}
                      </span>
                    </div>
                    <div className="rounded-xl bg-zinc-900/80 border border-zinc-800 px-3 py-2 flex items-center justify-between">
                      <span className="text-[11px] text-zinc-400">Mediana</span>
                      <span className="text-xs font-bold text-zinc-100">{formatViews(medV)}</span>
                    </div>
                    <div className="rounded-xl bg-zinc-900/80 border border-fuchsia-500/25 px-3 py-2 flex items-center justify-between">
                      <span className="text-[11px] text-zinc-400">Virais 100k+</span>
                      <span className="text-xs font-bold text-fuchsia-300 inline-flex items-center gap-1">
                        <Flame className="w-3.5 h-3.5" />
                        {viral100k}/{results.length}
                      </span>
                    </div>
                    <div className="rounded-xl bg-zinc-900/80 border border-violet-500/25 px-3 py-2 flex items-center justify-between">
                      <span className="text-[11px] text-zinc-400">Mega 1M+</span>
                      <span className="text-xs font-bold text-violet-300 inline-flex items-center gap-1">
                        <Zap className="w-3.5 h-3.5" />
                        {mega1m}
                      </span>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div className="flex flex-wrap items-center gap-2 text-zinc-400">
                      <span>
                        Exibindo <strong className="text-white">{results.length}</strong> vídeo(s) ·{' '}
                        <strong className="text-violet-300">
                          {orientation === '9:16' ? '9:16 Vertical' : orientation === '16:9' ? '16:9 Horizontal' : 'Todos formatos'}
                        </strong>{' '}
                        ·{' '}
                        {sortBy === 'views'
                          ? 'Mais Vistos Primeiro'
                          : sortBy === 'velocity'
                          ? 'Explodindo Agora'
                          : sortBy === 'viral_score'
                          ? 'Melhor Nota Viral'
                          : 'Precisão + Alcance'}
                      </span>
                      {strictNiche && filteredOutCount > 0 && (
                        <span className="px-2 py-0.5 rounded-full bg-violet-950/70 border border-violet-500/30 text-[10px] text-violet-300">
                          🎯 {filteredOutCount} fora do nicho removidos
                        </span>
                      )}
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      <button
                        onClick={() => selectTopN(5)}
                        className="px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 cursor-pointer"
                      >
                        Selecionar Top 5
                      </button>
                      <button
                        onClick={() => selectTopN(10)}
                        className="px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 cursor-pointer"
                      >
                        Selecionar Top 10
                      </button>
                      {mega1m > 0 && (
                        <button
                          onClick={() =>
                            setSelectedUrls(
                              results.filter((r) => Number(r.views || 0) >= 1_000_000).slice(0, 10).map((r) => r.url)
                            )
                          }
                          className="px-2.5 py-1 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/40 text-amber-200 font-semibold cursor-pointer"
                        >
                          👑 Top 1M+
                        </button>
                      )}
                      {selectedUrls.length > 0 && (
                        <button
                          onClick={() => setSelectedUrls([])}
                          className="px-2.5 py-1 rounded-lg bg-zinc-900 border border-zinc-700 text-zinc-400 hover:text-white cursor-pointer"
                        >
                          Limpar
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                    {results.map((item) => {
                      const checked = selectedUrls.includes(item.url)
                      const itemOrient = item.orientation || '9:16'
                      const tier = getTierBadge(item)
                      return (
                        <div
                          key={item.id}
                          onClick={() => toggleSelectUrl(item.url)}
                          className={`rounded-2xl bg-zinc-900/70 border overflow-hidden cursor-pointer transition-all flex flex-col ${
                            checked
                              ? 'border-violet-500 ring-1 ring-violet-500/40'
                              : 'border-zinc-800 hover:border-zinc-700'
                          }`}
                        >
                          <div className="relative aspect-video bg-black">
                            {item.thumbnail ? (
                              <img
                                src={item.thumbnail}
                                alt=""
                                referrerPolicy="no-referrer"
                                className="w-full h-full object-cover"
                              />
                            ) : (
                              <div className="w-full h-full flex items-center justify-center text-zinc-600 text-xs">
                                Sem capa
                              </div>
                            )}
                            <div
                              className={`absolute top-2.5 left-2.5 w-6 h-6 rounded-md border flex items-center justify-center ${
                                checked
                                  ? 'bg-violet-600 border-violet-400 text-white'
                                  : 'bg-black/70 border-zinc-600 text-transparent'
                              }`}
                            >
                              <Check className="w-4 h-4" />
                            </div>
                            <div className="absolute bottom-2 left-2 flex items-center gap-1">
                              <span
                                className={`px-1.5 py-0.5 rounded text-[10px] font-bold uppercase ${
                                  PLATFORM_BADGES[item.platform] || 'bg-zinc-800 text-white'
                                }`}
                              >
                                {item.platform}
                              </span>
                              <span
                                className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                                  itemOrient === '9:16'
                                    ? 'bg-violet-600/90 text-white'
                                    : 'bg-sky-600/90 text-white'
                                }`}
                              >
                                {itemOrient}
                              </span>
                              {tier.label && (
                                <span className={`px-1.5 py-0.5 rounded text-[9px] tracking-wide ${tier.cls}`}>
                                  {tier.label}
                                </span>
                              )}
                            </div>
                            {item.license_label && (
                              <span className="absolute top-2.5 left-10 px-2 py-0.5 rounded-full bg-emerald-950/90 border border-emerald-500/60 text-[10px] font-bold text-emerald-300">
                                ✓ {item.license_label}
                              </span>
                            )}
                            <span className="absolute top-2.5 right-2.5 px-2 py-0.5 rounded-full bg-black/80 border border-amber-500/40 text-[11px] font-bold text-amber-400 inline-flex items-center gap-1">
                              <Flame className="w-3 h-3" />
                              {item.viral_score}
                            </span>
                            {item.duration && (
                              <span className="absolute bottom-2 right-2 px-1.5 py-0.5 rounded bg-black/80 text-[10px] font-mono text-zinc-200">
                                {item.duration}s
                              </span>
                            )}
                          </div>
                          <div className="p-3 flex-1 flex flex-col justify-between gap-2">
                            <div className="text-xs font-semibold text-zinc-100 line-clamp-2">
                              {item.title}
                            </div>
                            <div className="flex items-center justify-between gap-2 text-[11px] text-zinc-400">
                              <span className="truncate">{item.channel}</span>
                              <div className="flex items-center gap-1.5 shrink-0">
                                {item.views_per_day >= 10_000 && (
                                  <span
                                    title="Velocidade estimada de visualizações por dia"
                                    className="px-1.5 py-0.5 rounded-md bg-emerald-500/15 border border-emerald-500/30 text-[10px] font-semibold text-emerald-300"
                                  >
                                    +{formatViews(item.views_per_day)}/d
                                  </span>
                                )}
                                <span className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md font-bold ${tier.viewsCls}`}>
                                  <Eye className="w-3 h-3" />
                                  {formatViews(item.views)}
                                </span>
                                <a
                                  href={item.url}
                                  target="_blank"
                                  rel="noreferrer"
                                  onClick={(e) => e.stopPropagation()}
                                  className="p-1 hover:text-white"
                                  title="Abrir original"
                                >
                                  <ExternalLink className="w-3.5 h-3.5" />
                                </a>
                              </div>
                            </div>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
                )
              })()}
            </>
            )
          })()}

          {subTab === 'monitored' && (
            <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="text-sm font-semibold flex items-center gap-2">
                    <ShieldCheck className="w-4 h-4 text-emerald-400" />
                    Perfis & Canais Monitorados (com Cooldown Anti-Bloqueio)
                  </h3>
                  <p className="text-xs text-zinc-400 mt-0.5">
                    Cadastre perfis públicos do <strong>TikTok</strong> (<code>@usuario</code> ou URL), canais <strong>YouTube Shorts</strong> (<code>https://youtube.com/@canal/shorts</code>) ou páginas públicas. O cooldown limita automaticamente a frequência de consulta para nunca parecer bot.
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-12 gap-2.5">
                <input
                  type="text"
                  value={newSourceName}
                  onChange={(e) => setNewSourceName(e.target.value)}
                  placeholder="Nome (ex.: TikTok Memes BR)"
                  className="sm:col-span-3 bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                />
                <input
                  type="text"
                  value={newSourceUrl}
                  onChange={(e) => setNewSourceUrl(e.target.value)}
                  placeholder="@perfil ou https://www.tiktok.com/@..."
                  className="sm:col-span-4 bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                />
                <select
                  value={newSourceNiche}
                  onChange={(e) => setNewSourceNiche(e.target.value)}
                  className="sm:col-span-2 bg-zinc-950 border border-zinc-800 rounded-xl px-2 py-2 text-xs"
                >
                  <option value="all">Todos nichos</option>
                  {niches.map((n) => (
                    <option key={n.id} value={n.id}>
                      {n.label}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min={1}
                  max={1440}
                  value={newSourceCooldown}
                  onChange={(e) => setNewSourceCooldown(e.target.value)}
                  title="Intervalo mínimo em minutos entre consultas deste perfil"
                  className="sm:col-span-1 bg-zinc-950 border border-zinc-800 rounded-xl px-2 py-2 text-xs text-center"
                />
                <button
                  onClick={handleAddMonitored}
                  className="sm:col-span-2 inline-flex items-center justify-center gap-1 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer"
                >
                  <Plus className="w-3.5 h-3.5" />
                  Adicionar
                </button>
              </div>
              <div className="text-[11px] text-zinc-500">
                * Campo numérico = <strong>cooldown em minutos</strong> (recomendado: 15–30 min para TikTok/Instagram/Facebook; 5 min para YouTube).
              </div>

              <div className="space-y-2 pt-2">
                {monitored.length === 0 ? (
                  <div className="text-xs text-zinc-500 p-6 text-center rounded-xl bg-zinc-950/60 border border-zinc-800">
                    Nenhum perfil monitorado ainda. Adicione seu primeiro perfil do TikTok ou canal do YouTube acima!
                  </div>
                ) : (
                  monitored.map((src) => (
                    <div
                      key={src.id}
                      className="flex items-center justify-between gap-3 p-3 rounded-xl bg-zinc-950 border border-zinc-800"
                    >
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <span
                            className={`px-1.5 py-0.5 rounded text-[10px] font-bold uppercase ${
                              PLATFORM_BADGES[src.platform] || 'bg-zinc-800 text-white'
                            }`}
                          >
                            {src.platform}
                          </span>
                          <span className="text-xs font-semibold text-zinc-100 truncate">{src.name}</span>
                          <span className="text-[10px] text-zinc-500">Cooldown: {src.cooldown_minutes} min</span>
                        </div>
                        <div className="text-[11px] text-zinc-500 truncate mt-0.5">{src.url}</div>
                      </div>
                      <button
                        onClick={() => handleDeleteMonitored(src.id)}
                        className="p-1.5 text-zinc-500 hover:text-red-400 cursor-pointer"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  ))
                )}
              </div>

              {monitored.length > 0 && (
                <button
                  onClick={() => {
                    setSubTab('discover')
                    setSource('monitored')
                    handleSearch({ source: 'monitored' })
                  }}
                  disabled={searching}
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer"
                >
                  <Search className="w-3.5 h-3.5" />
                  Puxar Vídeos dos Perfis Monitorados Agora
                </button>
              )}
            </div>
          )}

          {subTab === 'batch_links' && (
            <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-3">
              <h3 className="text-sm font-semibold">
                Importar Links em Lote (Instagram Reels, TikTok, Facebook, YouTube)
              </h3>
              <p className="text-xs text-zinc-400">
                Cole <strong>1 link por linha</strong>. Ideal para garimpar Reels do Instagram/Facebook no seu navegador e mandar o ClipForge baixar, adaptar e agendar toda a fila de uma vez.
              </p>
              <textarea
                rows={10}
                value={pastedLinks}
                onChange={(e) => setPastedLinks(e.target.value)}
                placeholder={'https://www.instagram.com/reel/...\nhttps://www.tiktok.com/@.../video/...\nhttps://www.facebook.com/reel/...\nhttps://www.youtube.com/shorts/...'}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3.5 text-xs font-mono text-zinc-200 leading-relaxed"
              />
              <div className="text-xs text-zinc-400">
                Links válidos detectados: <strong className="text-violet-400">{parsePastedList().length}</strong>
              </div>
            </div>
          )}
        </div>

        {/* Coluna Direita: Painel de Adaptação em Lote */}
        <div className="xl:col-span-4">
          <div className="sticky top-24 rounded-2xl bg-zinc-900/80 border border-zinc-800 p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold">Adaptar em Lote</h3>
              <span className="px-2.5 py-0.5 rounded-full bg-violet-600/20 border border-violet-500/40 text-violet-300 text-xs font-bold">
                {effectiveBatchSources.length} selecionado(s)
              </span>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-xs text-zinc-400 mb-1">Modo de adaptação</label>
                <select
                  value={mode}
                  onChange={(e) => setMode(e.target.value)}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                >
                  <option value="full_video">Vídeo Inteiro (ideal para Reels/Shorts virais)</option>
                  <option value="clips">Cortes Automáticos com IA (vídeos longos)</option>
                </select>
              </div>

              <label className="flex items-center justify-between p-3 rounded-xl bg-zinc-950 border border-zinc-800 cursor-pointer">
                <span className="text-xs font-medium text-zinc-200 flex items-center gap-1.5">
                  <LayoutTemplate className="w-3.5 h-3.5 text-violet-400" />
                  Aplicar Template da Página Ativa
                </span>
                <input
                  type="checkbox"
                  checked={applyTemplate}
                  onChange={(e) => setApplyTemplate(e.target.checked)}
                  className="accent-violet-500"
                />
              </label>

              <label className="flex items-center justify-between p-3 rounded-xl bg-zinc-950 border border-zinc-800 cursor-pointer">
                <span className="text-xs font-medium text-emerald-300">
                  Recorte Inteligente (remover cabeçalhos/marcas estáticas)
                </span>
                <input
                  type="checkbox"
                  checked={autoCropStatic}
                  onChange={(e) => setAutoCropStatic(e.target.checked)}
                  className="accent-emerald-500"
                />
              </label>

              <div className="grid grid-cols-2 gap-2 px-1">
                <div>
                  <label className="block text-[10px] text-zinc-400">Corte extra topo ({trimTopPct}%)</label>
                  <input
                    type="range"
                    min="0"
                    max="40"
                    step="2"
                    value={trimTopPct}
                    onChange={(e) => setTrimTopPct(Number(e.target.value))}
                    className="w-full accent-violet-500"
                  />
                </div>
                <div>
                  <label className="block text-[10px] text-zinc-400">Corte extra base ({trimBottomPct}%)</label>
                  <input
                    type="range"
                    min="0"
                    max="40"
                    step="2"
                    value={trimBottomPct}
                    onChange={(e) => setTrimBottomPct(Number(e.target.value))}
                    className="w-full accent-violet-500"
                  />
                </div>
              </div>

              <label className="flex items-center justify-between p-3 rounded-xl bg-zinc-950 border border-zinc-800 cursor-pointer">
                <span className="text-xs font-medium text-zinc-200">
                  Incluir legendas sincronizadas (Whisper)
                </span>
                <input
                  type="checkbox"
                  checked={subtitleEnabled}
                  onChange={(e) => setSubtitleEnabled(e.target.checked)}
                  className="accent-violet-500"
                />
              </label>

              {applyTemplate && (
                <div className="rounded-xl bg-zinc-950/90 border border-violet-500/30 p-3 space-y-2.5">
                  <div>
                    <label className="block text-[11px] font-semibold text-zinc-300 mb-1.5">
                      Cor do Card (Vídeo Grande 1080px)
                    </label>
                    <div className="grid grid-cols-3 gap-1.5">
                      <button
                        type="button"
                        onClick={() => setCardTheme('light')}
                        className={`py-1.5 px-2 rounded-lg text-[11px] font-semibold border cursor-pointer transition-all ${
                          cardTheme === 'light'
                            ? 'bg-white text-zinc-900 border-violet-400'
                            : 'bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                        }`}
                      >
                        ☀️ Branco
                      </button>
                      <button
                        type="button"
                        onClick={() => setCardTheme('dark')}
                        className={`py-1.5 px-2 rounded-lg text-[11px] font-semibold border cursor-pointer transition-all ${
                          cardTheme === 'dark'
                            ? 'bg-zinc-800 text-white border-violet-400'
                            : 'bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                        }`}
                      >
                        🌙 Preto
                      </button>
                      <button
                        type="button"
                        onClick={() => setCardTheme('')}
                        className={`py-1.5 px-2 rounded-lg text-[11px] font-semibold border cursor-pointer transition-all ${
                          cardTheme === ''
                            ? 'bg-violet-600/25 text-violet-200 border-violet-400'
                            : 'bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                        }`}
                      >
                        Da Página
                      </button>
                    </div>
                  </div>

                  <label className="flex items-start justify-between gap-2 cursor-pointer pt-1">
                    <div>
                      <div className="text-xs font-semibold text-amber-300 flex items-center gap-1">
                        <Sparkles className="w-3.5 h-3.5" />
                        Texto apelativo automático (IA)
                      </div>
                      <div className="text-[10px] text-zinc-400 mt-0.5">
                        Cria automaticamente uma frase chamativa diferente em cada vídeo para gerar comentários e salvamentos.
                      </div>
                    </div>
                    <input
                      type="checkbox"
                      checked={autoViralHeader}
                      onChange={(e) => setAutoViralHeader(e.target.checked)}
                      className="accent-amber-500 mt-0.5 shrink-0"
                    />
                  </label>

                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">
                      Texto fixo manual (opcional — deixe vazio para usar o automático acima)
                    </label>
                    <input
                      type="text"
                      value={headerText}
                      onChange={(e) => setHeaderText(e.target.value)}
                      placeholder="Vazio = frase apelativa gerada automaticamente..."
                      className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                    />
                  </div>
                </div>
              )}

              <div className="rounded-xl bg-zinc-950/80 border border-zinc-800 p-3 space-y-2.5">
                <label className="flex items-center justify-between cursor-pointer">
                  <span className="text-xs font-semibold text-zinc-200 flex items-center gap-1.5">
                    <CalendarClock className="w-3.5 h-3.5 text-amber-400" />
                    Auto-agendar ao terminar
                  </span>
                  <input
                    type="checkbox"
                    checked={autoSchedule}
                    onChange={(e) => setAutoSchedule(e.target.checked)}
                    className="accent-amber-500"
                  />
                </label>

                {autoSchedule && (
                  <div className="space-y-2 pt-2 border-t border-zinc-800">
                    <select
                      value={schedPlatform}
                      onChange={(e) => setSchedPlatform(e.target.value)}
                      className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                    >
                      <option value="instagram">Instagram Reels</option>
                      <option value="facebook">Facebook Page</option>
                      <option value="both">Instagram + Facebook</option>
                      <option value="export_package">Pacote Pronto (MP4 + TXT)</option>
                    </select>
                    <select
                      value={schedCaptionMode}
                      onChange={(e) => setSchedCaptionMode(e.target.value)}
                      className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                    >
                      <option value="viral_foreign">Legenda Viral (Japonês + Tema PT-BR)</option>
                      <option value="publish_kit">Kit PT-BR + Hashtags</option>
                      <option value="combined">Combinado (PT-BR + Viral)</option>
                    </select>
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <label className="block text-[10px] text-zinc-500 mb-0.5">Início</label>
                        <input
                          type="datetime-local"
                          value={schedStartAt}
                          onChange={(e) => setSchedStartAt(e.target.value)}
                          className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2 py-1 text-[11px]"
                        />
                      </div>
                      <div>
                        <label className="block text-[10px] text-zinc-500 mb-0.5">Intervalo (h)</label>
                        <input
                          type="number"
                          min={1}
                          max={168}
                          value={schedInterval}
                          onChange={(e) => setSchedInterval(e.target.value)}
                          className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2 py-1 text-[11px]"
                        />
                      </div>
                    </div>
                  </div>
                )}
              </div>

              <button
                onClick={handleStartBatch}
                disabled={startingBatch || Boolean(status?.running) || effectiveBatchSources.length === 0}
                className="w-full inline-flex items-center justify-center gap-2 py-3 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 disabled:opacity-40 text-white text-sm font-semibold cursor-pointer shadow-lg shadow-violet-600/20"
              >
                {startingBatch ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-current" />}
                Baixar & Adaptar ({effectiveBatchSources.length})
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
