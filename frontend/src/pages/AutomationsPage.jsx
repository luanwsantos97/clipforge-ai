import { useEffect, useMemo, useRef, useState } from 'react'
import {
  Bot,
  Play,
  Pause,
  Plus,
  Trash2,
  Edit3,
  Clock,
  Calendar,
  CheckCircle2,
  AlertCircle,
  Loader2,
  ChevronDown,
  ChevronUp,
  Sparkles,
  Radar,
  Clapperboard,
  Image as ImageIcon,
  Film,
  Scissors,
  Download,
  Music,
  RefreshCw,
  Terminal,
  Zap,
  Save,
  X,
} from 'lucide-react'
import { api } from '../api/client'
import PageGuideBanner from '../components/PageGuideBanner'

const WEEKDAYS = [
  { id: 0, label: 'Seg' },
  { id: 1, label: 'Ter' },
  { id: 2, label: 'Qua' },
  { id: 3, label: 'Qui' },
  { id: 4, label: 'Sex' },
  { id: 5, label: 'Sáb' },
  { id: 6, label: 'Dom' },
]

const MODE_META = {
  long_clips: {
    label: 'Cortes de Vídeos Longos (IA)',
    short: 'Cortes Longos',
    icon: Scissors,
    badge: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/35',
    ring: 'border-indigo-500/70 bg-indigo-950/35',
  },
  radar_reels: {
    label: 'Busca Automática de Vídeos (Radar)',
    short: 'Busca Vídeos',
    icon: Radar,
    badge: 'bg-sky-500/15 text-sky-300 border-sky-500/35',
    ring: 'border-sky-500/70 bg-sky-950/30',
  },
  ai_series: {
    label: 'Novelas & Séries IA (Capítulos)',
    short: 'Novelas IA',
    icon: Clapperboard,
    badge: 'bg-fuchsia-500/15 text-fuchsia-300 border-fuchsia-500/35',
    ring: 'border-fuchsia-500/70 bg-fuchsia-950/30',
  },
  image_posts: {
    label: 'Posts de Imagem (Curiosidades)',
    short: 'Imagem 4:5',
    icon: ImageIcon,
    badge: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
    ring: 'border-emerald-500/70 bg-emerald-950/30',
  },
  url_batch: {
    label: 'Fila de Links (Downloader)',
    short: 'Fila de Links',
    icon: Download,
    badge: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
    ring: 'border-amber-500/70 bg-amber-950/30',
  },
  library_drip: {
    label: 'Fila da Biblioteca',
    short: 'Biblioteca',
    icon: Film,
    badge: 'bg-violet-500/15 text-violet-300 border-violet-500/35',
    ring: 'border-violet-500/70 bg-violet-950/30',
  },
}

const SERIES_GENRES = [
  { id: 'viagens', label: 'Viagens & Paisagens Paradisíacas' },
  { id: 'novela', label: 'Novela / Drama Emocional' },
  { id: 'nostalgia_retro', label: 'Retrô & Nostalgia Brasil (Anos 50 a 2000)' },
  { id: 'fe', label: 'Fé / Milagre / Superação' },
  { id: 'suspense', label: 'Suspense / Mistério / Terror' },
  { id: 'motivacional', label: 'Motivacional / Virada de Vida' },
  { id: 'curiosidades', label: 'Curiosidades / Mistérios Reais' },
  { id: 'receitas', label: 'Receita + História que Converte' },
  { id: 'anime', label: 'Anime / Fantasia Épica' },
]

const SERIES_VOICES = [
  { id: 'pt-BR-AntonioNeural', label: 'Antônio (PT-BR · Masculina Firme)' },
  { id: 'pt-BR-ThalitaMultilingualNeural', label: 'Thalita (PT-BR · Jovem / Reels)' },
  { id: 'pt-BR-FranciscaNeural', label: 'Francisca (PT-BR · Narrativa Clara)' },
  { id: 'pt-BR-FabioNeural', label: 'Fábio (PT-BR · Documentário)' },
  { id: 'pt-BR-GiovannaNeural', label: 'Giovanna (PT-BR · Expressiva)' },
]

const CAPTION_MODES = [
  { id: 'viral_foreign', label: 'Descrição Viral (#TV番組 · única por post)' },
  { id: 'card_text', label: 'Texto do Card / Roteiro Original' },
  { id: 'publish_kit', label: 'Kit Viral PT-BR (IA)' },
  { id: 'combined', label: 'Combinado (PT-BR + #TV番組)' },
]

function buildDefaultForm(profileId = '') {
  return {
    id: null,
    name: 'Viagens Paradisíacas · 1 Agora + 8 a cada 1h',
    mode: 'radar_reels',
    enabled: false,
    profile_id: profileId || '',
    platforms: ['instagram'],
    schedule_type: 'daily',
    run_at_time: '09:00',
    weekdays: [0, 1, 2, 3, 4, 5, 6],
    repeat_every_hours: 24,
    publish_first_now: true,
    post_count: 9,
    post_interval_hours: 1,
    caption_mode: 'viral_foreign',
    schedule_mode: 'meta_native',
    config: {
      // long_clips + radar_reels
      niche: 'viagens',
      source: 'auto_resilient',
      orientation: '9:16',
      language: 'en',
      strict_niche: true,
      min_duration: 8,
      max_duration: 55,
      apply_page_template: true,
      card_theme: 'light',
      auto_viral_header: true,
      auto_crop_static: true,
      subtitle_enabled: false,
      // long_clips specific
      preset: 'podcast',
      focus: '',
      clip_min_duration: 20,
      clip_max_duration: 65,
      layout: 'full',
      custom_urls: '',
      // url_batch
      urls_text: '',
      // optional music for any video mode
      music_track: '',
      music_replace_original: false,
      music_audio_name: '',
      // ai_series
      genre: 'viagens',
      premise: '',
      num_chapters: 4,
      target_duration: 45,
      visual_style: 'paradise_4k',
      image_engine: 'wan_free_cascade',
      voice: 'pt-BR-AntonioNeural',
      burn_subtitles: true,
      show_chapter_badge: true,
      // image_posts
      country_scope: 'WORLD',
      aspect_ratio: '4:5',
      badge_color_hex: '#DC2626',
      // library_drip
      library_filter: 'all',
    },
  }
}

function formatDateTimePt(iso) {
  if (!iso) return '—'
  try {
    const d = new Date(iso)
    if (Number.isNaN(d.getTime())) return '—'
    return d.toLocaleString('pt-BR', {
      day: '2-digit',
      month: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return '—'
  }
}

function describeSchedule(rule) {
  const st = rule.schedule_type || 'manual'
  if (st === 'manual') return 'Manual (sob demanda)'
  if (st === 'daily') return `Diário às ${rule.run_at_time || '09:00'}`
  if (st === 'interval_hours') return `A cada ${rule.repeat_every_hours || 24}h`
  if (st === 'weekdays') {
    const names = (rule.weekdays || [])
      .map((d) => WEEKDAYS.find((w) => w.id === Number(d))?.label)
      .filter(Boolean)
    return `${names.join(', ') || 'Dias escolhidos'} às ${rule.run_at_time || '09:00'}`
  }
  return st
}

export default function AutomationsPage({ settings, activeProfile, notify, onGoPublish, onGoGallery }) {
  const profiles = settings?.viral?.profiles || []
  const defaultProfileId = activeProfile?.id || profiles[0]?.id || ''

  const [rules, setRules] = useState([])
  const [presets, setPresets] = useState([])
  const [presetFilter, setPresetFilter] = useState('all')
  const [runner, setRunner] = useState({ running: false, running_rule_id: null, live_logs: [] })
  const [niches, setNiches] = useState([])
  const [musicOptions, setMusicOptions] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [expandedHistoryId, setExpandedHistoryId] = useState(null)
  const [form, setForm] = useState(() => buildDefaultForm(defaultProfileId))
  const [pendingNanoPosts, setPendingNanoPosts] = useState([])
  const [nanoWatcher, setNanoWatcher] = useState(null) // { postId, placeName, sinceTs, ignoreFiles, autoPublish }
  const [autoPublishNano, setAutoPublishNano] = useState(true)
  const logEndRef = useRef(null)

  const refreshPendingNano = async () => {
    try {
      const res = await api.listImagePosts()
      const list = (res.posts || []).filter((p) => p.awaiting_nano_banana && !p.published && !p.scheduled_meta)
      setPendingNanoPosts(list)
    } catch {
      // silencioso
    }
  }

  const loadAll = async (silent = false) => {
    if (!silent) setLoading(true)
    try {
      const [autoRes, nicheRes, musicRes] = await Promise.all([
        api.listAutomations(),
        niches.length ? Promise.resolve({ niches }) : api.getRadarNiches().catch(() => ({ niches: [] })),
        musicOptions.length
          ? Promise.resolve({ options: musicOptions })
          : api.listPublishMusicOptions().catch(() => ({ options: [] })),
      ])
      setRules(autoRes.rules || [])
      setPresets(autoRes.presets || [])
      setRunner(autoRes.runner || { running: false, running_rule_id: null, live_logs: [] })
      if (!niches.length && nicheRes?.niches) setNiches(nicheRes.niches)
      if (!musicOptions.length && musicRes?.options) setMusicOptions(musicRes.options)
      await refreshPendingNano()
    } catch (err) {
      if (!silent) notify(err.message, 'error')
    } finally {
      if (!silent) setLoading(false)
    }
  }

  useEffect(() => {
    loadAll(false)
  }, [])

  useEffect(() => {
    const ms = runner.running ? 2000 : 12000
    const timer = setInterval(() => {
      api
        .listAutomations()
        .then((res) => {
          setRules(res.rules || [])
          setRunner(res.runner || { running: false, running_rule_id: null, live_logs: [] })
        })
        .catch(() => {})
      refreshPendingNano()
    }, ms)
    return () => clearInterval(timer)
  }, [runner.running])

  // Vigia pasta Downloads quando o usuário abre o Gemini PRO para um post da Fila Nano Banana
  useEffect(() => {
    if (!nanoWatcher?.postId) return
    let stopped = false
    const tick = async () => {
      try {
        const res = await api.captureImagePostNewDownload(nanoWatcher.postId, {
          since_ts: nanoWatcher.sinceTs,
          ignore_files: nanoWatcher.ignoreFiles,
          source_label: 'gemini_pro_web',
        })
        if (!stopped && res?.captured && res?.post) {
          setNanoWatcher(null)
          const post = res.post
          if (nanoWatcher.autoPublish) {
            try {
              const pubRes = await api.publishImagePost(post.id, {
                profile_id: post.planned_profile_id || defaultProfileId,
                publish_now: Boolean(post.planned_publish_now),
                scheduled_for: post.planned_publish_now ? null : post.planned_scheduled_for || null,
                export_only: false,
              })
              notify(`🍌 ${post.place_name}: imagem capturada do Gemini e ${pubRes.message || 'enviada para a Meta!'}`)
            } catch (pubErr) {
              notify(`🍌 ${post.place_name}: card montado com sucesso! (Envio Meta: ${pubErr.message})`, 'error')
            }
          } else {
            notify(`🍌 ${post.place_name}: imagem Nano Banana capturada e card 4:5 pronto em Posts de Imagem!`)
          }
          await refreshPendingNano()
        }
      } catch {
        // continua aguardando download
      }
    }
    const id = setInterval(tick, 1800)
    return () => {
      stopped = true
      clearInterval(id)
    }
  }, [nanoWatcher])

  const launchNanoBananaForPost = async (post) => {
    const rawPrompt = post.image_prompt_pt || post.image_prompt_en || `Fotografia editorial ultra-realista de ${post.place_name}`
    const fullPrompt = `Gere uma imagem vertical ${post.aspect_ratio || '4:5'} ultra-realista, SEM nenhum texto nem marca d'água na imagem: ${rawPrompt}`
    try {
      await navigator.clipboard.writeText(fullPrompt)
    } catch {
      // ignora erro de clipboard
    }
    let snap = { server_ts: Date.now() / 1000, files: [] }
    try {
      snap = await api.snapshotDownloads()
    } catch {
      // fallback
    }
    setNanoWatcher({
      postId: post.id,
      placeName: post.place_name,
      sinceTs: snap.server_ts,
      ignoreFiles: snap.files || [],
      autoPublish: autoPublishNano,
    })
    window.open('https://gemini.google.com/app', '_blank', 'noopener,noreferrer')
    notify(
      `🍌 Prompt de "${post.place_name}" copiado e Gemini aberto! Cole (Ctrl+V), gere e clique em Baixar — vou montar o card e ${
        autoPublishNano ? 'agendar na Meta' : 'salvar pronto'
      } automaticamente!`
    )
  }

  const handleUploadNanoPost = async (post, file) => {
    try {
      await api.uploadImagePostBase(post.id, file)
      if (autoPublishNano) {
        const pubRes = await api.publishImagePost(post.id, {
          profile_id: post.planned_profile_id || defaultProfileId,
          publish_now: Boolean(post.planned_publish_now),
          scheduled_for: post.planned_publish_now ? null : post.planned_scheduled_for || null,
          export_only: false,
        })
        notify(`✓ ${post.place_name}: ${pubRes.message || 'card montado e agendado na Meta!'}`)
      } else {
        notify(`✓ ${post.place_name}: card montado e salvo em Posts de Imagem!`)
      }
      await refreshPendingNano()
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleDiscardNanoPost = async (post) => {
    try {
      await api.deleteImagePost(post.id)
      await refreshPendingNano()
      notify(`Rascunho "${post.place_name}" descartado.`)
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  useEffect(() => {
    if (runner.running && logEndRef.current) {
      logEndRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    }
  }, [runner.live_logs?.length, runner.running])

  const profileMap = useMemo(() => {
    const m = {}
    for (const p of profiles) m[p.id] = p
    return m
  }, [profiles])

  const filteredPresets = useMemo(() => {
    if (presetFilter === 'all') return presets
    return presets.filter((p) => p.mode === presetFilter)
  }, [presets, presetFilter])

  const setCfg = (key, val) => {
    setForm((prev) => ({
      ...prev,
      config: { ...(prev.config || {}), [key]: val },
    }))
  }

  const togglePlatform = (plat) => {
    setForm((prev) => {
      const cur = new Set(prev.platforms || [])
      if (cur.has(plat)) {
        if (cur.size > 1) cur.delete(plat)
      } else {
        cur.add(plat)
      }
      return { ...prev, platforms: Array.from(cur) }
    })
  }

  const toggleWeekday = (dayId) => {
    setForm((prev) => {
      const cur = new Set(prev.weekdays || [])
      if (cur.has(dayId)) {
        if (cur.size > 1) cur.delete(dayId)
      } else {
        cur.add(dayId)
      }
      return { ...prev, weekdays: Array.from(cur).sort((a, b) => a - b) }
    })
  }

  const applyPresetToForm = (preset) => {
    const base = buildDefaultForm(defaultProfileId)
    setForm({
      ...base,
      id: null,
      name: preset.name,
      mode: preset.mode,
      enabled: false,
      profile_id: defaultProfileId,
      platforms: preset.platforms || ['instagram'],
      schedule_type: preset.schedule_type || 'daily',
      run_at_time: preset.run_at_time || '09:00',
      publish_first_now: Boolean(preset.publish_first_now),
      post_count: Number(preset.post_count || 6),
      post_interval_hours: Number(preset.post_interval_hours || 1),
      caption_mode: preset.caption_mode || 'viral_foreign',
      config: { ...base.config, ...(preset.config || {}) },
    })
    notify(`Modelo "${preset.name}" carregado no editor! Ajuste o que quiser e clique em Salvar.`)
  }

  const quickCreatePreset = async (preset) => {
    setSaving(true)
    try {
      const payload = {
        name: preset.name,
        mode: preset.mode,
        enabled: false,
        profile_id: defaultProfileId,
        platforms: preset.platforms || ['instagram'],
        schedule_type: preset.schedule_type || 'daily',
        run_at_time: preset.run_at_time || '09:00',
        publish_first_now: Boolean(preset.publish_first_now),
        post_count: Number(preset.post_count || 6),
        post_interval_hours: Number(preset.post_interval_hours || 1),
        caption_mode: preset.caption_mode || 'viral_foreign',
        config: preset.config || {},
      }
      const res = await api.createAutomation(payload)
      setRules(res.rules || [])
      notify(`Automação "${preset.name}" criada! Clique em "Rodar Agora" ou ative o horário.`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const startEditRule = (rule) => {
    const base = buildDefaultForm(defaultProfileId)
    setForm({
      ...base,
      ...rule,
      config: { ...base.config, ...(rule.config || {}) },
    })
  }

  const resetForm = () => {
    setForm(buildDefaultForm(defaultProfileId))
  }

  const handleSave = async (e) => {
    e.preventDefault()
    if (!form.name.trim()) {
      notify('Dê um nome claro para sua automação.', 'error')
      return
    }
    setSaving(true)
    try {
      const payload = {
        name: form.name.trim(),
        mode: form.mode,
        enabled: Boolean(form.enabled),
        profile_id: form.profile_id || defaultProfileId,
        platforms: form.platforms?.length ? form.platforms : ['instagram'],
        schedule_type: form.schedule_type,
        run_at_time: form.run_at_time,
        weekdays: form.weekdays,
        repeat_every_hours: Number(form.repeat_every_hours || 24),
        publish_first_now: Boolean(form.publish_first_now),
        post_count:
          form.mode === 'ai_series'
            ? Number(form.config?.num_chapters || form.post_count || 3)
            : Number(form.post_count || 6),
        post_interval_hours: Number(form.post_interval_hours || 1),
        caption_mode: form.caption_mode,
        schedule_mode: form.schedule_mode || 'meta_native',
        config: form.config || {},
      }

      if (form.id) {
        const res = await api.updateAutomation(form.id, payload)
        setRules(res.rules || [])
        notify('Automação atualizada com sucesso!')
      } else {
        const res = await api.createAutomation(payload)
        setRules(res.rules || [])
        notify('Nova automação criada e pronta!')
      }
      resetForm()
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleToggleEnabled = async (rule) => {
    try {
      const next = !rule.enabled
      const res = await api.updateAutomation(rule.id, { enabled: next })
      setRules(res.rules || [])
      notify(
        next
          ? `Automação "${rule.name}" ATIVADA! Vai rodar pontualmente no horário configurado.`
          : `Automação "${rule.name}" pausada.`
      )
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleRunNow = async (rule) => {
    if (runner.running) {
      notify('Já existe uma automação rodando agora. Aguarde terminar.', 'error')
      return
    }
    try {
      const res = await api.runAutomationNow(rule.id)
      setRunner(res.runner || { running: true, running_rule_id: rule.id, live_logs: [] })
      setRules(res.rules || [])
      notify(`Executando "${rule.name}" agora! Acompanhe o log ao vivo abaixo.`)
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleDelete = async (rule) => {
    if (!window.confirm(`Excluir a automação "${rule.name}"? (Os posts já agendados continuam intactos.)`)) {
      return
    }
    try {
      const res = await api.deleteAutomation(rule.id)
      setRules(res.rules || [])
      if (form.id === rule.id) resetForm()
      notify('Automação removida.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const runningRule = rules.find((r) => r.id === runner.running_rule_id)
  const fallbackNiches = [
    { id: 'podcasts', label: 'Podcasts & Entrevistas' },
    { id: 'viagens', label: 'Viagens & Paisagens Paradisíacas' },
    { id: 'religiao', label: 'Religião Cristã · Fé & Bíblia' },
    { id: 'receitas', label: 'Receitas & Culinária' },
    { id: 'curiosidades', label: 'Curiosidades & Fatos' },
    { id: 'humor', label: 'Humor & Memes' },
  ]
  const nicheList = niches.length ? niches : fallbackNiches

  return (
    <div className="space-y-6">
      <PageGuideBanner
        storageKey="automations_v2"
        accent="emerald"
        title="Piloto Automático Total — Cortes, Vídeos, Novelas IA, Imagens, Links & Biblioteca"
        subtitle="Todas as 6 fábricas do app no automático com pontualidade e zero repetição"
        steps={[
          {
            title: 'Escolha qualquer Fábrica do App',
            desc: 'Automatize Cortes de Vídeos Longos, Busca de Vídeos do Radar, Sequências de Novelas IA, Posts de Imagem, Fila de Links ou Biblioteca.',
          },
          {
            title: 'Filtro Preciso + Zero Repetição',
            desc: 'Nunca repete vídeos/links/lugares já usados, faz failover automático se uma fonte pedir login e gera legendas #TV番組 únicas.',
          },
          {
            title: 'Disparo Pontual + Log Detalhado',
            desc: 'Publique o 1º post na hora e agende os demais a cada X horas — rodando sob demanda ou todo dia no horário exato.',
          },
        ]}
        tip="No Facebook o agendamento sobe direto para a Nuvem Meta (PC pode desligar). Para Instagram e disparos diários pontuais, mantenha o ícone roxo CF aberto na bandeja do Windows."
      />

      {/* Modelos Prontos em 1 Clique com filtro por fábrica */}
      <div className="rounded-2xl glass-panel border border-zinc-800/90 p-5 space-y-3.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-emerald-400" />
            <h2 className="text-sm font-bold text-zinc-100">Modelos Prontos (1 Clique)</h2>
            <span className="text-[11px] text-zinc-400">
              — Todas as fábricas pré-configuradas
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onGoPublish}
              className="text-[11px] px-2.5 py-1 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-sky-300 font-medium cursor-pointer"
            >
              Ver Fila de Publicação →
            </button>
            <button
              type="button"
              onClick={onGoGallery}
              className="text-[11px] px-2.5 py-1 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-violet-300 font-medium cursor-pointer"
            >
              Biblioteca →
            </button>
          </div>
        </div>

        {/* Filtro rápido de categoria dos presets */}
        <div className="flex flex-wrap gap-1.5">
          {[
            { id: 'all', label: `Todos (${presets.length})` },
            { id: 'long_clips', label: 'Cortes Longos' },
            { id: 'radar_reels', label: 'Busca Vídeos' },
            { id: 'ai_series', label: 'Novelas IA' },
            { id: 'image_posts', label: 'Imagens 4:5' },
            { id: 'url_batch', label: 'Fila de Links' },
            { id: 'library_drip', label: 'Biblioteca' },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setPresetFilter(tab.id)}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold border cursor-pointer transition-all ${
                presetFilter === tab.id
                  ? 'bg-emerald-600/20 border-emerald-500/50 text-emerald-200'
                  : 'bg-zinc-950/70 border-zinc-800 text-zinc-400 hover:text-zinc-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
          {filteredPresets.map((p) => {
            const meta = MODE_META[p.mode] || MODE_META.radar_reels
            const Icon = meta.icon
            return (
              <div
                key={p.preset_id}
                className="rounded-xl bg-zinc-950/75 border border-zinc-800/90 hover:border-zinc-700 p-3.5 flex flex-col justify-between gap-3 transition-all"
              >
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-bold border ${meta.badge}`}
                    >
                      <Icon className="w-3 h-3" />
                      {meta.short}
                    </span>
                    <span className="text-[10px] font-semibold text-zinc-400 bg-zinc-900 border border-zinc-800 px-2 py-0.5 rounded-full">
                      {p.badge}
                    </span>
                  </div>
                  <div className="text-xs font-bold text-zinc-100 leading-snug">{p.name}</div>
                  <div className="text-[11px] text-zinc-400">
                    {p.publish_first_now ? '1º agora + ' : ''}
                    {p.post_count} post(s) · a cada {p.post_interval_hours}h ·{' '}
                    {(p.platforms || []).map((x) => x.toUpperCase()).join(' + ')}
                  </div>
                </div>
                <div className="flex items-center gap-2 pt-1">
                  <button
                    type="button"
                    disabled={saving}
                    onClick={() => quickCreatePreset(p)}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/35 border border-emerald-500/40 text-emerald-200 text-[11px] font-semibold cursor-pointer disabled:opacity-50"
                  >
                    <Plus className="w-3.5 h-3.5" /> Criar Agora
                  </button>
                  <button
                    type="button"
                    onClick={() => applyPresetToForm(p)}
                    className="px-2.5 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 text-[11px] font-medium cursor-pointer"
                  >
                    Personalizar
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* Fila Nano Banana / Gemini PRO (Posts de Imagem aguardando foto no Browser) */}
      {pendingNanoPosts.length > 0 && (
        <div className="rounded-2xl bg-gradient-to-r from-amber-950/35 via-zinc-900/95 to-emerald-950/25 border border-amber-500/45 p-5 space-y-3.5 shadow-lg shadow-amber-950/20">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-amber-200 flex items-center gap-2">
                🍌 Fila Nano Banana / Gemini PRO ({pendingNanoPosts.length} aguardando imagem)
              </h2>
              <p className="text-[11px] text-zinc-300 mt-0.5">
                Textos verificados com fontes já estão prontos — clique em <strong>Gerar no Gemini PRO</strong>, cole (Ctrl+V) e clique em Baixar lá que eu monto o card e agendo na Meta automaticamente!
              </p>
            </div>
            <label className="inline-flex items-center gap-2 text-[11px] font-semibold text-emerald-200 bg-emerald-950/40 border border-emerald-500/35 px-3 py-1.5 rounded-xl cursor-pointer">
              <input
                type="checkbox"
                checked={autoPublishNano}
                onChange={(e) => setAutoPublishNano(e.target.checked)}
                className="accent-emerald-500"
              />
              Agendar/Publicar na Meta assim que baixar
            </label>
          </div>

          {nanoWatcher && (
            <div className="rounded-xl bg-emerald-950/70 border border-emerald-500/60 px-3.5 py-2 flex flex-wrap items-center justify-between gap-2 text-xs text-emerald-100 animate-pulse">
              <span className="flex items-center gap-2 font-semibold">
                <Loader2 className="w-4 h-4 animate-spin text-emerald-300" />
                Vigiando sua pasta Downloads para &quot;{nanoWatcher.placeName}&quot; — assim que você baixar do Gemini, encaixo e agendo sozinho!
              </span>
              <button
                type="button"
                onClick={() => setNanoWatcher(null)}
                className="px-2.5 py-1 rounded-lg bg-zinc-900 border border-zinc-700 text-[11px] text-zinc-200 cursor-pointer"
              >
                Cancelar
              </button>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            {pendingNanoPosts.map((post) => (
              <div
                key={post.id}
                className="rounded-xl bg-zinc-950/85 border border-amber-500/30 p-3.5 flex flex-col justify-between gap-2.5"
              >
                <div className="space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="px-2 py-0.5 rounded bg-red-600/85 text-white text-[10px] font-bold uppercase truncate">
                      {post.location_badge || post.place_name}
                    </span>
                    <span className="text-[10px] text-amber-300 font-semibold shrink-0">
                      {post.planned_publish_now
                        ? 'Publicar agora'
                        : post.planned_scheduled_for
                        ? `Agendar ${formatDateTimePt(post.planned_scheduled_for)}`
                        : 'Pronto p/ agendar'}
                    </span>
                  </div>
                  <div className="text-xs font-bold text-zinc-100 leading-snug line-clamp-2">
                    {post.headline || post.place_name}
                  </div>
                </div>
                <div className="flex items-center gap-1.5 pt-1">
                  <button
                    type="button"
                    onClick={() => launchNanoBananaForPost(post)}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-amber-500/25 hover:bg-amber-500/40 border border-amber-400/50 text-amber-100 text-[11px] font-bold cursor-pointer"
                  >
                    🍌 Gerar no Gemini PRO
                  </button>
                  <label className="px-2 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-300 text-[11px] font-medium cursor-pointer">
                    Foto
                    <input
                      type="file"
                      accept=".png,.jpg,.jpeg,.webp"
                      onChange={(e) => {
                        const f = e.target.files?.[0]
                        e.target.value = ''
                        if (f) handleUploadNanoPost(post, f)
                      }}
                      className="hidden"
                    />
                  </label>
                  <button
                    type="button"
                    onClick={() => handleDiscardNanoPost(post)}
                    className="p-1.5 rounded-lg bg-zinc-900 hover:bg-red-950/60 border border-zinc-800 text-zinc-400 hover:text-red-300 cursor-pointer"
                    title="Descartar rascunho"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Monitor ao Vivo */}
      {runner.running && (
        <div className="rounded-2xl bg-gradient-to-r from-emerald-950/45 via-zinc-900/95 to-violet-950/35 border border-emerald-500/45 p-4 space-y-2.5 shadow-lg shadow-emerald-950/30">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-bold text-emerald-200">
              <Loader2 className="w-4 h-4 animate-spin text-emerald-400" />
              <span>Executando ao vivo: {runningRule?.name || runner.running_rule_id}</span>
            </div>
            <span className="text-[10px] font-mono text-emerald-300/80 bg-emerald-950/80 px-2 py-0.5 rounded-full border border-emerald-500/30">
              AUTO-ATUALIZAÇÃO 2s
            </span>
          </div>
          <div className="rounded-xl bg-zinc-950/90 border border-zinc-800 p-3 max-h-52 overflow-y-auto font-mono text-[11px] text-zinc-300 space-y-1">
            {(runner.live_logs || []).length === 0 ? (
              <div className="text-zinc-500">Iniciando motor da automação...</div>
            ) : (
              runner.live_logs.map((line, i) => (
                <div
                  key={i}
                  className={
                    line.includes('✓')
                      ? 'text-emerald-300'
                      : line.includes('✗')
                      ? 'text-red-300'
                      : 'text-zinc-300'
                  }
                >
                  {line}
                </div>
              ))
            )}
            <div ref={logEndRef} />
          </div>
        </div>
      )}

      {/* Grid Principal: Lista + Editor */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* Coluna Esquerda: Minhas Automações */}
        <div className="lg:col-span-7 space-y-3.5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Bot className="w-4 h-4 text-emerald-400" />
              <h2 className="text-sm font-bold text-zinc-100">
                Minhas Automações ({rules.length})
              </h2>
            </div>
            <button
              type="button"
              onClick={() => loadAll(false)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-[11px] text-zinc-300 cursor-pointer"
            >
              <RefreshCw className="w-3 h-3" /> Atualizar
            </button>
          </div>

          {loading ? (
            <div className="rounded-2xl glass-panel border border-zinc-800 p-10 flex items-center justify-center gap-2 text-xs text-zinc-400">
              <Loader2 className="w-4 h-4 animate-spin text-emerald-400" /> Carregando automações...
            </div>
          ) : rules.length === 0 ? (
            <div className="rounded-2xl glass-panel border border-dashed border-zinc-800 p-10 text-center space-y-2">
              <Bot className="w-8 h-8 text-zinc-600 mx-auto" />
              <div className="text-sm font-semibold text-zinc-200">
                Nenhuma automação configurada ainda
              </div>
              <p className="text-xs text-zinc-400 max-w-md mx-auto">
                Clique em <strong>Criar Agora</strong> em qualquer Modelo Pronto acima ou monte sua
                regra personalizada no painel ao lado.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {rules.map((rule) => {
                const meta = MODE_META[rule.mode] || MODE_META.radar_reels
                const Icon = meta.icon
                const prof = profileMap[rule.profile_id]
                const isRunningThis = runner.running && runner.running_rule_id === rule.id
                const historyOpen = expandedHistoryId === rule.id
                const history = rule.run_history || []

                return (
                  <div
                    key={rule.id}
                    className={`rounded-2xl glass-panel border p-4 space-y-3 transition-all ${
                      isRunningThis
                        ? 'border-emerald-500/60 shadow-lg shadow-emerald-950/30'
                        : rule.enabled
                        ? 'border-zinc-700/90'
                        : 'border-zinc-800/80 opacity-90'
                    }`}
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="space-y-1 min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-bold border ${meta.badge}`}
                          >
                            <Icon className="w-3 h-3" /> {meta.short}
                          </span>
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                              rule.enabled
                                ? 'bg-emerald-950/80 border-emerald-500/40 text-emerald-300'
                                : 'bg-zinc-900 border-zinc-700 text-zinc-400'
                            }`}
                          >
                            <span
                              className={`w-1.5 h-1.5 rounded-full ${
                                rule.enabled ? 'bg-emerald-400' : 'bg-zinc-500'
                              }`}
                            />
                            {rule.enabled ? 'ATIVA' : 'PAUSADA'}
                          </span>
                          {rule.last_status === 'success' && (
                            <span className="inline-flex items-center gap-1 text-[10px] text-emerald-400 font-semibold">
                              <CheckCircle2 className="w-3 h-3" /> Última OK
                            </span>
                          )}
                          {rule.last_status === 'error' && (
                            <span className="inline-flex items-center gap-1 text-[10px] text-red-400 font-semibold">
                              <AlertCircle className="w-3 h-3" /> Erro na última
                            </span>
                          )}
                        </div>
                        <div className="text-sm font-bold text-zinc-100 leading-snug">
                          {rule.name}
                        </div>
                        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-zinc-400">
                          <span>
                            Página:{' '}
                            <strong className="text-zinc-200">
                              {prof ? `${prof.name} (${prof.handle || ''})` : 'Página ativa'}
                            </strong>
                          </span>
                          <span>
                            Destino:{' '}
                            <strong className="text-zinc-200">
                              {(rule.platforms || []).map((p) => p.toUpperCase()).join(' + ')}
                            </strong>
                          </span>
                          <span>
                            Lote:{' '}
                            <strong className="text-zinc-200">
                              {rule.publish_first_now ? '1 agora + ' : ''}
                              {rule.post_count} post(s) · a cada {rule.post_interval_hours}h
                            </strong>
                          </span>
                        </div>
                      </div>

                      <div className="flex items-center gap-1.5 shrink-0">
                        <button
                          type="button"
                          disabled={runner.running}
                          onClick={() => handleRunNow(rule)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold shadow-sm cursor-pointer disabled:opacity-45"
                          title="Executar esta automação agora mesmo"
                        >
                          {isRunningThis ? (
                            <Loader2 className="w-3.5 h-3.5 animate-spin" />
                          ) : (
                            <Play className="w-3.5 h-3.5" />
                          )}
                          Rodar Agora
                        </button>
                        <button
                          type="button"
                          onClick={() => handleToggleEnabled(rule)}
                          className={`p-1.5 rounded-xl border cursor-pointer ${
                            rule.enabled
                              ? 'bg-amber-950/40 border-amber-600/40 text-amber-300 hover:bg-amber-900/50'
                              : 'bg-zinc-900 border-zinc-700 text-emerald-300 hover:bg-zinc-800'
                          }`}
                          title={rule.enabled ? 'Pausar agendamento automático' : 'Ativar agendamento automático'}
                        >
                          {rule.enabled ? <Pause className="w-4 h-4" /> : <Zap className="w-4 h-4" />}
                        </button>
                        <button
                          type="button"
                          onClick={() => startEditRule(rule)}
                          className="p-1.5 rounded-xl bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 cursor-pointer"
                          title="Editar automação"
                        >
                          <Edit3 className="w-4 h-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(rule)}
                          className="p-1.5 rounded-xl bg-zinc-900 hover:bg-red-950/60 border border-zinc-800 hover:border-red-700/50 text-zinc-400 hover:text-red-300 cursor-pointer"
                          title="Excluir automação"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-[11px] bg-zinc-950/65 border border-zinc-800/80 rounded-xl p-2.5">
                      <div className="flex items-center gap-1.5 text-zinc-300">
                        <Calendar className="w-3.5 h-3.5 text-sky-400 shrink-0" />
                        <span className="truncate">{describeSchedule(rule)}</span>
                      </div>
                      <div className="flex items-center gap-1.5 text-zinc-300">
                        <Clock className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                        <span className="truncate">
                          Próxima:{' '}
                          <strong className="text-zinc-100">
                            {rule.enabled ? formatDateTimePt(rule.next_run_at) : 'Pausada'}
                          </strong>
                        </span>
                      </div>
                      <div className="flex items-center gap-1.5 text-zinc-400">
                        <Terminal className="w-3.5 h-3.5 text-violet-400 shrink-0" />
                        <span className="truncate">Última: {formatDateTimePt(rule.last_run_at)}</span>
                      </div>
                    </div>

                    {(rule.last_summary || history.length > 0) && (
                      <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
                        <div
                          className={`text-[11px] truncate flex-1 ${
                            rule.last_status === 'error' ? 'text-red-300' : 'text-zinc-300'
                          }`}
                        >
                          {rule.last_summary || 'Pronta para executar.'}
                        </div>
                        {history.length > 0 && (
                          <button
                            type="button"
                            onClick={() => setExpandedHistoryId(historyOpen ? null : rule.id)}
                            className="inline-flex items-center gap-1 text-[11px] text-violet-300 hover:text-violet-200 font-semibold cursor-pointer shrink-0"
                          >
                            Histórico ({history.length})
                            {historyOpen ? (
                              <ChevronUp className="w-3.5 h-3.5" />
                            ) : (
                              <ChevronDown className="w-3.5 h-3.5" />
                            )}
                          </button>
                        )}
                      </div>
                    )}

                    {historyOpen && history.length > 0 && (
                      <div className="space-y-2.5 pt-2 border-t border-zinc-800/80">
                        {history.slice(0, 5).map((run) => (
                          <div
                            key={run.run_id}
                            className="rounded-xl bg-zinc-950/90 border border-zinc-800 p-3 space-y-2"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                              <div className="flex items-center gap-2">
                                <span
                                  className={`px-2 py-0.5 rounded-full font-bold text-[10px] ${
                                    run.status === 'success'
                                      ? 'bg-emerald-950 text-emerald-300 border border-emerald-600/40'
                                      : 'bg-red-950 text-red-300 border border-red-600/40'
                                  }`}
                                >
                                  {run.status === 'success' ? 'SUCESSO' : 'ERRO'}
                                </span>
                                <span className="text-zinc-400">
                                  {formatDateTimePt(run.started_at)} ({run.trigger})
                                </span>
                              </div>
                              <span className="text-zinc-400">
                                Criados: {run.details?.created_count || 0} · Agora:{' '}
                                {run.details?.published_now || 0} · Agendados:{' '}
                                {run.details?.scheduled || 0}
                              </span>
                            </div>
                            <div className="text-[11px] text-zinc-200">{run.summary}</div>
                            {run.logs?.length > 0 && (
                              <div className="rounded-lg bg-black/50 border border-zinc-800/80 p-2 max-h-36 overflow-y-auto font-mono text-[10px] text-zinc-400 space-y-0.5">
                                {run.logs.map((l, idx) => (
                                  <div key={idx}>{l}</div>
                                ))}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          )}
        </div>

        {/* Coluna Direita: Editor 4 Blocos para TODOS os 6 Modos */}
        <form
          onSubmit={handleSave}
          className="lg:col-span-5 rounded-2xl glass-panel border border-zinc-800/90 p-5 space-y-5 sticky top-20"
        >
          <div className="flex items-center justify-between gap-2 border-b border-zinc-800/80 pb-3">
            <div>
              <h3 className="text-sm font-bold text-zinc-100">
                {form.id ? 'Editar Automação' : 'Nova Automação Pontual'}
              </h3>
              <p className="text-[11px] text-zinc-400">
                Escolha qualquer fábrica do app e configure com precisão.
              </p>
            </div>
            {form.id && (
              <button
                type="button"
                onClick={resetForm}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-900 border border-zinc-700 text-[11px] text-zinc-300 hover:text-white cursor-pointer"
              >
                <X className="w-3.5 h-3.5" /> Cancelar edição
              </button>
            )}
          </div>

          {/* BLOCO 1: Fábrica & Página */}
          <div className="space-y-3">
            <div className="text-[11px] font-bold uppercase tracking-wider text-emerald-300">
              1. Fábrica & Página de Destino
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {Object.entries(MODE_META).map(([mId, m]) => {
                const MIcon = m.icon
                const active = form.mode === mId
                return (
                  <button
                    key={mId}
                    type="button"
                    onClick={() => {
                      const nextPlats =
                        mId === 'image_posts'
                          ? ['facebook']
                          : form.platforms?.length
                          ? form.platforms
                          : ['instagram']
                      setForm((prev) => ({
                        ...prev,
                        mode: mId,
                        platforms: nextPlats,
                        config:
                          mId === 'long_clips'
                            ? { ...prev.config, subtitle_enabled: true, niche: prev.config.niche || 'podcasts' }
                            : mId === 'image_posts'
                            ? { ...prev.config, image_engine: 'gemini_web_pro' }
                            : prev.config,
                      }))
                    }}
                    className={`p-2 rounded-xl border text-left transition-all cursor-pointer flex items-center gap-1.5 ${
                      active
                        ? m.ring
                        : 'bg-zinc-950/70 border-zinc-800 hover:border-zinc-700 text-zinc-400'
                    }`}
                  >
                    <MIcon className="w-3.5 h-3.5 shrink-0 text-zinc-200" />
                    <span className="text-[11px] font-semibold text-zinc-100 leading-tight truncate">
                      {m.short}
                    </span>
                  </button>
                )
              })}
            </div>

            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Nome da Automação</label>
              <input
                type="text"
                value={form.name}
                onChange={(e) => setForm((p) => ({ ...p, name: e.target.value }))}
                placeholder="Ex.: Cortes Podcast Diário · 5 cortes a cada 2h"
                className="w-full px-3 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100 focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Página / Perfil</label>
                <select
                  value={form.profile_id || defaultProfileId}
                  onChange={(e) => setForm((p) => ({ ...p, profile_id: e.target.value }))}
                  className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                >
                  {profiles.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.handle || 'sem @'})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Redes de Publicação</label>
                <div className="flex items-center gap-2 pt-1">
                  {form.mode !== 'image_posts' && (
                    <label className="inline-flex items-center gap-1.5 text-xs text-zinc-200 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={(form.platforms || []).includes('instagram')}
                        onChange={() => togglePlatform('instagram')}
                        className="accent-emerald-500"
                      />
                      Instagram
                    </label>
                  )}
                  <label className="inline-flex items-center gap-1.5 text-xs text-zinc-200 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={(form.platforms || []).includes('facebook')}
                      onChange={() => togglePlatform('facebook')}
                      className="accent-emerald-500"
                    />
                    Facebook
                  </label>
                </div>
              </div>
            </div>
          </div>

          {/* BLOCO 2: Conteúdo & Precisão por Modo */}
          <div className="space-y-3 pt-3 border-t border-zinc-800/80">
            <div className="text-[11px] font-bold uppercase tracking-wider text-sky-300">
              2. Conteúdo & Filtro Preciso do Nicho
            </div>

            {form.mode === 'long_clips' && (
              <div className="space-y-2.5">
                <div className="grid grid-cols-2 gap-2.5">
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Nicho (Auto-busca 16:9)</label>
                    <select
                      value={form.config.niche || 'podcasts'}
                      onChange={(e) => setCfg('niche', e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      {nicheList.map((n) => (
                        <option key={n.id} value={n.id}>
                          {n.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Estilo de Curadoria IA</label>
                    <select
                      value={form.config.preset || 'podcast'}
                      onChange={(e) => setCfg('preset', e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      <option value="podcast">Podcast / Entrevista</option>
                      <option value="general">Viral Geral / Histórias</option>
                      <option value="educational">Aulas / Dicas / Fé</option>
                      <option value="humor">Humor / Momentos Engraçados</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-2">
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Idioma</label>
                    <select
                      value={form.config.language || 'pt'}
                      onChange={(e) => setCfg('language', e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      <option value="pt">Português BR</option>
                      <option value="en">Inglês</option>
                      <option value="es">Espanhol</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Corte Mín (s)</label>
                    <input
                      type="number"
                      min={10}
                      max={60}
                      value={form.config.clip_min_duration || 20}
                      onChange={(e) => setCfg('clip_min_duration', Number(e.target.value || 20))}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Corte Máx (s)</label>
                    <input
                      type="number"
                      min={20}
                      max={120}
                      value={form.config.clip_max_duration || 65}
                      onChange={(e) => setCfg('clip_max_duration', Number(e.target.value || 65))}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">
                    Foco dos cortes para a IA (opcional)
                  </label>
                  <input
                    type="text"
                    value={form.config.focus || ''}
                    onChange={(e) => setCfg('focus', e.target.value)}
                    placeholder="Ex.: frases de impacto, viradas emocionantes, dicas práticas..."
                    className="w-full px-3 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                  />
                </div>

                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">
                    Links específicos de vídeos longos (opcional — vazio = busca automática por nicho!)
                  </label>
                  <textarea
                    rows={2}
                    value={form.config.custom_urls || ''}
                    onChange={(e) => setCfg('custom_urls', e.target.value)}
                    placeholder="Cole links de podcasts/lives (1 por linha) ou deixe vazio para auto-busca..."
                    className="w-full px-3 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                  />
                </div>

                <div className="flex flex-wrap items-center gap-4 text-[11px] text-zinc-300">
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.subtitle_enabled)}
                      onChange={(e) => setCfg('subtitle_enabled', e.target.checked)}
                      className="accent-indigo-500"
                    />
                    Legendas sincronizadas (Whisper)
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.apply_page_template)}
                      onChange={(e) => setCfg('apply_page_template', e.target.checked)}
                      className="accent-indigo-500"
                    />
                    Card da Página
                  </label>
                </div>
              </div>
            )}

            {form.mode === 'radar_reels' && (
              <div className="space-y-2.5">
                <div className="grid grid-cols-2 gap-2.5">
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Nicho Exato</label>
                    <select
                      value={form.config.niche || 'viagens'}
                      onChange={(e) => setCfg('niche', e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      {nicheList.map((n) => (
                        <option key={n.id} value={n.id}>
                          {n.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Fonte dos Vídeos</label>
                    <select
                      value={form.config.source || 'auto_resilient'}
                      onChange={(e) => setCfg('source', e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      <option value="auto_resilient">Automático Resiliente (Recomendado)</option>
                      <option value="dailymotion">Dailymotion (Sem cookies)</option>
                      <option value="youtube">YouTube (Requer cookies válidos)</option>
                      <option value="pexels">Pexels (Stock HD)</option>
                      <option value="pixabay">Pixabay (Stock HD)</option>
                      <option value="all">Todas as Fontes</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-2">
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Formato</label>
                    <select
                      value={form.config.orientation || '9:16'}
                      onChange={(e) => setCfg('orientation', e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      <option value="9:16">9:16 Vertical</option>
                      <option value="16:9">16:9 Horizontal</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Idioma Busca</label>
                    <select
                      value={form.config.language || 'en'}
                      onChange={(e) => setCfg('language', e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      <option value="en">Inglês (Global)</option>
                      <option value="pt">Português BR</option>
                      <option value="es">Espanhol</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Tema do Card</label>
                    <select
                      value={form.config.card_theme || 'light'}
                      onChange={(e) => setCfg('card_theme', e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      <option value="light">Branco (Engajamento)</option>
                      <option value="dark">Escuro Premium</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2 pt-1 text-[11px] text-zinc-300">
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.strict_niche)}
                      onChange={(e) => setCfg('strict_niche', e.target.checked)}
                      className="accent-emerald-500"
                    />
                    Filtro preciso do nicho
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.apply_page_template)}
                      onChange={(e) => setCfg('apply_page_template', e.target.checked)}
                      className="accent-emerald-500"
                    />
                    Aplicar Card da Página
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.auto_viral_header)}
                      onChange={(e) => setCfg('auto_viral_header', e.target.checked)}
                      className="accent-emerald-500"
                    />
                    Texto apelativo IA único
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.auto_crop_static)}
                      onChange={(e) => setCfg('auto_crop_static', e.target.checked)}
                      className="accent-emerald-500"
                    />
                    Cortar tarjas automaticamente
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer col-span-2">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.subtitle_enabled)}
                      onChange={(e) => setCfg('subtitle_enabled', e.target.checked)}
                      className="accent-emerald-500"
                    />
                    Gerar legendas automáticas (Whisper) nos vídeos com fala
                  </label>
                </div>
              </div>
            )}

            {form.mode === 'ai_series' && (
              <div className="space-y-2.5">
                <div className="grid grid-cols-2 gap-2.5">
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Gênero da Série</label>
                    <select
                      value={form.config.genre || 'viagens'}
                      onChange={(e) => {
                        const g = e.target.value
                        setCfg('genre', g)
                        if (g === 'viagens') setCfg('visual_style', 'paradise_4k')
                        else if (g === 'nostalgia_retro') setCfg('visual_style', 'vhs_90s')
                        else if (g === 'suspense') setCfg('visual_style', 'dark_suspense')
                        else if (g === 'anime') setCfg('visual_style', 'anime')
                      }}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      {SERIES_GENRES.map((g) => (
                        <option key={g.id} value={g.id}>
                          {g.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Capítulos em Sequência</label>
                    <select
                      value={Number(form.config.num_chapters || 3)}
                      onChange={(e) => {
                        const n = Number(e.target.value)
                        setCfg('num_chapters', n)
                        setForm((p) => ({ ...p, post_count: n }))
                      }}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      {[2, 3, 4, 5, 6].map((n) => (
                        <option key={n} value={n}>
                          {n} capítulos (Parte 1..{n})
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">
                    Premissa (opcional — vazio = sorteio inédito a cada rodada!)
                  </label>
                  <textarea
                    rows={2}
                    value={form.config.premise || ''}
                    onChange={(e) => setCfg('premise', e.target.value)}
                    placeholder="Vazio = sorteio automático de novela/tema retrô inédito..."
                    className="w-full px-3 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100 focus:outline-none focus:border-fuchsia-500"
                  />
                </div>

                <div className="grid grid-cols-2 gap-2.5">
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Voz IA</label>
                    <select
                      value={form.config.voice || 'pt-BR-AntonioNeural'}
                      onChange={(e) => setCfg('voice', e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      {SERIES_VOICES.map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Estilo Visual</label>
                    <select
                      value={form.config.visual_style || 'cinematic'}
                      onChange={(e) => setCfg('visual_style', e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                    >
                      <option value="paradise_4k">Paisagens Paradisíacas 4K Drone</option>
                      <option value="cinematic">Cinematográfico Realista</option>
                      <option value="vhs_90s">VHS / TV de Tubo (Anos 80 &amp; 90)</option>
                      <option value="kodak_80s">Álbum de Fotos Kodak (Anos 80)</option>
                      <option value="vintage_50s_70s">Vintage Clássico 35mm (Anos 50–70)</option>
                      <option value="retro_2000s">Nostalgia Anos 2000 (Y2K)</option>
                      <option value="dark_suspense">Dark / Suspense Noir</option>
                      <option value="anime">Anime Cinematográfico</option>
                      <option value="pixar_3d">3D Estilizado / Animação</option>
                      <option value="painting">Pintura Dramática / Épica</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Motor de Vídeo / Cenas 9:16</label>
                  <select
                    value={form.config.image_engine || 'wan_free_cascade'}
                    onChange={(e) => setCfg('image_engine', e.target.value)}
                    className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                  >
                    <option value="phai_m1">🎬 Phai-M1 · Vídeo + Áudio Nativo (API Grátis MyRikko · 5–20s)</option>
                    <option value="phai_m1_i2v">🎬 Phai-M1 Image-to-Video (Foto → Vídeo Real + Áudio)</option>
                    <option value="wan_free_cascade">🚀 Vídeo Real IA Grátis (Colab / Phai-M1 / Wan 2.2 + 3D Parallax)</option>
                    <option value="parallax_3d">✨ Motor 3D Parallax + Atmosfera (Ilimitado Local)</option>
                    <option value="colab_gpu">🔥 Meu Colab GPU Grátis (LTX-Video / Wan 2.2)</option>
                    <option value="auto">⚡ Auto Inteligente + 3D Parallax</option>
                    <option value="pexels_video">🎬 Pexels Vídeos Reais 9:16</option>
                  </select>
                </div>

                <div className="flex items-center gap-4 text-[11px] text-zinc-300 pt-1">
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.burn_subtitles)}
                      onChange={(e) => setCfg('burn_subtitles', e.target.checked)}
                      className="accent-fuchsia-500"
                    />
                    Legendas sincronizadas
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.show_chapter_badge)}
                      onChange={(e) => setCfg('show_chapter_badge', e.target.checked)}
                      className="accent-fuchsia-500"
                    />
                    Selo &quot;PARTE X&quot;
                  </label>
                </div>
              </div>
            )}

            {form.mode === 'image_posts' && (
              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Abrangência</label>
                  <select
                    value={form.config.country_scope || 'WORLD'}
                    onChange={(e) => setCfg('country_scope', e.target.value)}
                    className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                  >
                    <option value="WORLD">Mundo Inteiro (195 países)</option>
                    <option value="BR">Brasil (27 estados · PT-BR)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Idioma do Texto</label>
                  <select
                    value={form.config.country_scope === 'BR' ? 'pt' : form.config.language || 'pt'}
                    disabled={form.config.country_scope === 'BR'}
                    onChange={(e) => setCfg('language', e.target.value)}
                    className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100 disabled:opacity-60"
                  >
                    <option value="pt">Português (BR)</option>
                    <option value="en">English</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Formato Card</label>
                  <select
                    value={form.config.aspect_ratio || '4:5'}
                    onChange={(e) => setCfg('aspect_ratio', e.target.value)}
                    className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                  >
                    <option value="4:5">4:5 Feed Retrato (Ideal)</option>
                    <option value="1:1">1:1 Quadrado</option>
                    <option value="9:16">9:16 Stories</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Motor de Imagem</label>
                  <select
                    value={form.config.image_engine || 'gemini_web_pro'}
                    onChange={(e) => setCfg('image_engine', e.target.value)}
                    className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                  >
                    <option value="gemini_web_pro">🍌 Nano Banana / Gemini PRO (Browser + Captura Automática · Recomendado)</option>
                    <option value="cf_flux">⚡ Cloudflare FLUX (100% Automático · Grátis c/ chave)</option>
                    <option value="hf_flux">⚡ HuggingFace FLUX (100% Automático · Grátis c/ token)</option>
                    <option value="gemini_image">🍌 Google Nano Banana via API / OpenRouter</option>
                    <option value="auto">🤖 Auto Filtrado (sem bandeiras/mapas — se faltar, vai p/ Fila Nano Banana)</option>
                  </select>
                </div>
              </div>
            )}

            {form.mode === 'url_batch' && (
              <div className="space-y-2.5">
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">
                    Fila de Links (TikTok, YouTube, Instagram, Facebook — 1 por linha)
                  </label>
                  <textarea
                    rows={4}
                    value={form.config.urls_text || ''}
                    onChange={(e) => setCfg('urls_text', e.target.value)}
                    placeholder={'https://www.tiktok.com/...\nhttps://www.instagram.com/reel/...\nhttps://www.youtube.com/shorts/...'}
                    className="w-full px-3 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100 font-mono"
                  />
                  <div className="text-[10px] text-zinc-500 mt-1">
                    Links já baixados/postados são pulados automaticamente na próxima rodada.
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px] text-zinc-300">
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.apply_page_template)}
                      onChange={(e) => setCfg('apply_page_template', e.target.checked)}
                      className="accent-amber-500"
                    />
                    Aplicar Card da Página
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.auto_viral_header)}
                      onChange={(e) => setCfg('auto_viral_header', e.target.checked)}
                      className="accent-amber-500"
                    />
                    Texto apelativo IA
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.auto_crop_static)}
                      onChange={(e) => setCfg('auto_crop_static', e.target.checked)}
                      className="accent-amber-500"
                    />
                    Cortar tarjas
                  </label>
                  <label className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.subtitle_enabled)}
                      onChange={(e) => setCfg('subtitle_enabled', e.target.checked)}
                      className="accent-amber-500"
                    />
                    Legendas Whisper
                  </label>
                </div>
              </div>
            )}

            {form.mode === 'library_drip' && (
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">
                  Quais vídeos inéditos da Biblioteca puxar?
                </label>
                <select
                  value={form.config.library_filter || 'all'}
                  onChange={(e) => setCfg('library_filter', e.target.value)}
                  className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                >
                  <option value="all">Todos os vídeos inéditos</option>
                  <option value="clips">Apenas Cortes de Vídeos Longos</option>
                  <option value="full_video">Apenas Vídeos Adaptados (Radar)</option>
                  <option value="ai_series">Apenas Novelas & Séries IA</option>
                  <option value="downloaded">Apenas Vídeos Baixados</option>
                </select>
              </div>
            )}

            {/* Música opcional para todos os modos de vídeo */}
            {form.mode !== 'image_posts' && musicOptions.length > 0 && (
              <div className="pt-2 border-t border-zinc-800/60 space-y-2">
                <label className="flex items-center gap-1.5 text-[11px] text-zinc-300 font-medium">
                  <Music className="w-3.5 h-3.5 text-fuchsia-400" />
                  Música / Trilha de Fundo (opcional)
                </label>
                <select
                  value={form.config.music_track || ''}
                  onChange={(e) => setCfg('music_track', e.target.value)}
                  className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                >
                  <option value="">Manter áudio original do vídeo (sem música extra)</option>
                  {musicOptions.map((m) => (
                    <option key={m.value || m.id} value={m.value || m.id}>
                      {m.label}
                    </option>
                  ))}
                </select>
                {form.config.music_track && (
                  <label className="inline-flex items-center gap-1.5 text-[11px] text-zinc-300 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(form.config.music_replace_original)}
                      onChange={(e) => setCfg('music_replace_original', e.target.checked)}
                      className="accent-fuchsia-500"
                    />
                    Substituir 100% o áudio original pela música selecionada
                  </label>
                )}
              </div>
            )}
          </div>

          {/* BLOCO 3: Legenda & Cadência */}
          <div className="space-y-3 pt-3 border-t border-zinc-800/80">
            <div className="text-[11px] font-bold uppercase tracking-wider text-violet-300">
              3. Legenda & Distribuição dos Posts
            </div>

            {form.mode !== 'image_posts' && (
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Padrão de Legenda</label>
                <select
                  value={form.caption_mode}
                  onChange={(e) => setForm((p) => ({ ...p, caption_mode: e.target.value }))}
                  className="w-full px-2.5 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                >
                  {CAPTION_MODES.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.label}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="grid grid-cols-2 gap-2.5">
              {form.mode !== 'ai_series' && (
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">
                    {form.mode === 'long_clips' ? 'Cortes por rodada' : 'Quantidade por rodada'}
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={form.post_count}
                    onChange={(e) =>
                      setForm((p) => ({
                        ...p,
                        post_count: Math.max(1, Math.min(20, Number(e.target.value || 1))),
                      }))
                    }
                    className="w-full px-3 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                  />
                </div>
              )}
              <div className={form.mode === 'ai_series' ? 'col-span-2' : ''}>
                <label className="block text-[11px] text-zinc-400 mb-1">
                  Intervalo entre cada post (horas)
                </label>
                <input
                  type="number"
                  min={0.5}
                  max={24}
                  step={0.5}
                  value={form.post_interval_hours}
                  onChange={(e) =>
                    setForm((p) => ({
                      ...p,
                      post_interval_hours: Math.max(0.5, Math.min(24, Number(e.target.value || 1))),
                    }))
                  }
                  className="w-full px-3 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                />
              </div>
            </div>

            <label className="flex items-center gap-2 text-xs text-zinc-200 cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(form.publish_first_now)}
                onChange={(e) => setForm((p) => ({ ...p, publish_first_now: e.target.checked }))}
                className="accent-emerald-500"
              />
              Publicar o 1º post imediatamente e agendar os demais a cada {form.post_interval_hours}h
            </label>
          </div>

          {/* BLOCO 4: Agendamento Pontual */}
          <div className="space-y-3 pt-3 border-t border-zinc-800/80">
            <div className="text-[11px] font-bold uppercase tracking-wider text-amber-300">
              4. Horário Pontual do Piloto Automático
            </div>

            <div className="grid grid-cols-2 gap-2">
              {[
                { id: 'daily', label: 'Todo dia (Horário fixo)' },
                { id: 'weekdays', label: 'Dias da semana' },
                { id: 'interval_hours', label: 'A cada X horas' },
                { id: 'manual', label: 'Apenas manual' },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => setForm((p) => ({ ...p, schedule_type: opt.id }))}
                  className={`px-2.5 py-2 rounded-xl border text-[11px] font-semibold cursor-pointer ${
                    form.schedule_type === opt.id
                      ? 'bg-amber-950/40 border-amber-500/60 text-amber-200'
                      : 'bg-zinc-950/70 border-zinc-800 text-zinc-400 hover:border-zinc-700'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>

            {(form.schedule_type === 'daily' || form.schedule_type === 'weekdays') && (
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Horário exato (local)</label>
                <input
                  type="time"
                  value={form.run_at_time || '09:00'}
                  onChange={(e) => setForm((p) => ({ ...p, run_at_time: e.target.value }))}
                  className="w-full px-3 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                />
              </div>
            )}

            {form.schedule_type === 'weekdays' && (
              <div className="flex flex-wrap gap-1.5">
                {WEEKDAYS.map((w) => {
                  const sel = (form.weekdays || []).includes(w.id)
                  return (
                    <button
                      key={w.id}
                      type="button"
                      onClick={() => toggleWeekday(w.id)}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-bold border cursor-pointer ${
                        sel
                          ? 'bg-emerald-600/25 border-emerald-500/60 text-emerald-200'
                          : 'bg-zinc-950 border-zinc-800 text-zinc-400'
                      }`}
                    >
                      {w.label}
                    </button>
                  )
                })}
              </div>
            )}

            {form.schedule_type === 'interval_hours' && (
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Repetir a cada (horas)</label>
                <input
                  type="number"
                  min={1}
                  max={168}
                  value={form.repeat_every_hours || 24}
                  onChange={(e) =>
                    setForm((p) => ({
                      ...p,
                      repeat_every_hours: Math.max(1, Math.min(168, Number(e.target.value || 24))),
                    }))
                  }
                  className="w-full px-3 py-2 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-100"
                />
              </div>
            )}

            <label className="flex items-center gap-2 text-xs font-semibold text-emerald-200 bg-emerald-950/25 border border-emerald-600/30 rounded-xl px-3 py-2.5 cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(form.enabled)}
                onChange={(e) => setForm((p) => ({ ...p, enabled: e.target.checked }))}
                className="accent-emerald-500"
              />
              Ativar disparo automático pontual ao salvar
            </label>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40 cursor-pointer disabled:opacity-50"
          >
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
            {form.id ? 'Atualizar Automação' : 'Salvar Automação'}
          </button>
        </form>
      </div>
    </div>
  )
}
