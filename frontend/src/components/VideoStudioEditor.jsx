import { useEffect, useMemo, useRef, useState } from 'react'
import {
  Scissors,
  Play,
  Pause,
  RotateCcw,
  CopyPlus,
  Loader2,
  RefreshCw,
  Film,
  Sparkles,
  FlipHorizontal2,
  Volume2,
  VolumeX,
  Sun,
  LayoutTemplate,
  Music,
  Mic,
  Upload,
  Trash2,
  ShieldCheck,
  Captions,
  Search,
} from 'lucide-react'
import { api } from '../api/client'
import MusicLibraryModal from './MusicLibraryModal'
import SubtitleEditorModal from './SubtitleEditorModal'

const COLOR_PRESETS = [
  { id: 'none', label: 'Original', css: '' },
  { id: 'vivid', label: 'Vibrante', css: 'contrast(1.12) saturate(1.28) brightness(1.03)' },
  { id: 'cinema', label: 'Cinema', css: 'contrast(1.14) saturate(0.92) sepia(0.14) brightness(0.98)' },
  { id: 'retro_vhs', label: 'VHS Retrô 80/90', css: 'sepia(0.28) contrast(1.08) saturate(0.88) brightness(1.02)' },
  { id: 'dark', label: 'Dramático', css: 'contrast(1.22) saturate(0.82) brightness(0.92)' },
  { id: 'bw', label: 'Preto & Branco', css: 'grayscale(1) contrast(1.15)' },
]

const SPEED_OPTIONS = [0.75, 1.0, 1.05, 1.15, 1.25, 1.5]

function formatSec(sec) {
  const s = Math.max(0, Number(sec) || 0)
  const m = Math.floor(s / 60)
  const rem = (s % 60).toFixed(1).padStart(4, '0')
  return `${m}:${rem}`
}

function getClipLabel(clip) {
  if (!clip) return ''
  return (clip.page_template?.header_text || '').trim() || clip.title || clip.id
}

export default function VideoStudioEditor({ notify }) {
  const [clips, setClips] = useState([])
  const [clipSearch, setClipSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [selectedId, setSelectedId] = useState(null)
  const [cacheBust, setCacheBust] = useState(Date.now())
  const [applying, setApplying] = useState(false)
  const [toolTab, setToolTab] = useState('visual') // visual | audio | voice | subtitles | card
  const [subtitleModalOpen, setSubtitleModalOpen] = useState(false)

  // Controles do player e corte
  const videoRef = useRef(null)
  const [currentTime, setCurrentTime] = useState(0)
  const [videoDuration, setVideoDuration] = useState(10)
  const [isPlaying, setIsPlaying] = useState(false)
  const [previewRangeActive, setPreviewRangeActive] = useState(false)

  // Parâmetros de edição
  const [trimStart, setTrimStart] = useState(0)
  const [trimEnd, setTrimEnd] = useState(10)
  const [speed, setSpeed] = useState(1.0)
  const [colorPreset, setColorPreset] = useState('none')
  const [brightness, setBrightness] = useState(0)
  const [contrast, setContrast] = useState(1.0)
  const [saturation, setSaturation] = useState(1.0)
  const [flipH, setFlipH] = useState(false)
  const [volume, setVolume] = useState(1.0)
  const [fadeIn, setFadeIn] = useState(0)
  const [fadeOut, setFadeOut] = useState(0)

  // Música de fundo livre & Narração Voz IA
  const [audioTracks, setAudioTracks] = useState([])
  const [bgMusicFile, setBgMusicFile] = useState('')
  const [bgMusicVol, setBgMusicVol] = useState(0.35)
  const [replaceOrigAudio, setReplaceOrigAudio] = useState(false)
  const [uploadingAudio, setUploadingAudio] = useState(false)
  const [musicLibraryOpen, setMusicLibraryOpen] = useState(false)

  const [ttsVoices, setTtsVoices] = useState([])
  const [narrationText, setNarrationText] = useState('')
  const [narrationVoice, setNarrationVoice] = useState('pt-BR-AntonioNeural')
  const [narrationRate, setNarrationRate] = useState('+0%')
  const [narrationVol, setNarrationVol] = useState(1.15)
  const [narrationSyncSubs, setNarrationSyncSubs] = useState(true)
  const [previewingTts, setPreviewingTts] = useState(false)
  const [ttsPreviewUrl, setTtsPreviewUrl] = useState(null)

  // Card da página e enquadramento
  const [useTemplate, setUseTemplate] = useState(true)
  const [cardTheme, setCardTheme] = useState('')
  const [headerText, setHeaderText] = useState('')
  const [textAlign, setTextAlign] = useState('center')
  const [fontSize, setFontSize] = useState(56)
  const [videoFit, setVideoFit] = useState('fit_width')
  const [trimTopPct, setTrimTopPct] = useState(0)
  const [trimBottomPct, setTrimBottomPct] = useState(0)
  const [trimSidesPct, setTrimSidesPct] = useState(0)
  const [resetAutoCrop, setResetAutoCrop] = useState(false)
  const [subtitleEnabled, setSubtitleEnabled] = useState(false)
  const [transcribingSubs, setTranscribingSubs] = useState(false)
  const [transcribeLang, setTranscribeLang] = useState('pt')

  const loadClips = async (keepId = null) => {
    setLoading(true)
    try {
      const res = await api.listClips()
      const list = res.clips || []
      setClips(list)
      if (list.length > 0) {
        const desired = keepId || selectedId || list[0].id
        const chosen = list.find((c) => c.id === desired) || list[0]
        setSelectedId(chosen.id)
        hydrateFromClip(chosen)
      }
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  const hydrateFromClip = (clip) => {
    const dur = Math.max(0.5, Number(clip.orig_duration || clip.duration || 10))
    const ed = clip.studio_edits || {}
    setVideoDuration(dur)
    setTrimStart(Number(ed.trim_start ?? 0))
    setTrimEnd(Number(ed.trim_end ?? dur))
    setSpeed(Number(ed.speed ?? 1.0))
    setColorPreset(ed.color_preset || 'none')
    setBrightness(Number(ed.brightness ?? 0))
    setContrast(Number(ed.contrast ?? 1.0))
    setSaturation(Number(ed.saturation ?? 1.0))
    setFlipH(Boolean(ed.flip_horizontal))
    setVolume(Number(ed.volume ?? 1.0))
    setFadeIn(Number(ed.fade_in ?? 0))
    setFadeOut(Number(ed.fade_out ?? 0))
    setBgMusicFile(ed.bg_music_filename || '')
    setBgMusicVol(Number(ed.bg_music_volume ?? 0.35))
    setReplaceOrigAudio(Boolean(ed.replace_original_audio))
    setNarrationText(ed.narration_text || '')
    setNarrationVoice(ed.narration_voice || 'pt-BR-AntonioNeural')
    setNarrationRate(ed.narration_rate || '+0%')
    setNarrationVol(Number(ed.narration_volume ?? 1.15))
    setNarrationSyncSubs(ed.narration_sync_subtitles !== undefined ? Boolean(ed.narration_sync_subtitles) : true)
    setTtsPreviewUrl(null)

    setUseTemplate(Boolean(clip.page_template))
    setCardTheme(clip.page_template?.card_theme || '')
    setHeaderText(clip.page_template?.header_text || '')
    setTextAlign(clip.page_template?.text_align || 'center')
    setFontSize(Number(clip.page_template?.font_size || 56))
    setVideoFit(clip.page_template?.video_fit || ed.video_fit || 'fit_width')
    setTrimTopPct(Number(ed.trim_top_pct ?? clip.manual_trim?.top ?? 0))
    setTrimBottomPct(Number(ed.trim_bottom_pct ?? clip.manual_trim?.bottom ?? 0))
    setTrimSidesPct(Number(ed.trim_sides_pct ?? clip.manual_trim?.sides ?? 0))
    setResetAutoCrop(false)
    setSubtitleEnabled(Boolean(clip.studio?.subtitle_enabled))
    setCurrentTime(0)
    setPreviewRangeActive(false)
  }

  useEffect(() => {
    loadClips()
    api.listAudioTracks().then((r) => setAudioTracks(r.tracks || [])).catch(() => {})
    api.listTtsVoices().then((r) => setTtsVoices(r.voices || [])).catch(() => {})
  }, [])

  const handleUploadAudio = async (e) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setUploadingAudio(true)
    try {
      const res = await api.uploadAudioTrack(file)
      setAudioTracks(res.tracks || [])
      if (res.filename) setBgMusicFile(res.filename)
      notify(`Trilha "${res.filename}" adicionada ao Estúdio!`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setUploadingAudio(false)
    }
  }

  const handleDeleteAudio = async (fname) => {
    try {
      const res = await api.deleteAudioTrack(fname)
      setAudioTracks(res.tracks || [])
      if (bgMusicFile === fname) setBgMusicFile('')
      notify('Trilha removida.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handlePreviewTts = async () => {
    if (!narrationText.trim()) {
      notify('Digite o texto da narração primeiro.', 'error')
      return
    }
    setPreviewingTts(true)
    try {
      const res = await api.previewTts({
        text: narrationText.trim(),
        voice: narrationVoice,
        rate: narrationRate,
      })
      setTtsPreviewUrl(res.audio_url)
      notify('Prévia da Voz IA pronta!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setPreviewingTts(false)
    }
  }

  const selectedClip = useMemo(
    () => clips.find((c) => c.id === selectedId) || null,
    [clips, selectedId]
  )

  const filteredClips = useMemo(() => {
    const q = clipSearch.trim().toLowerCase()
    if (!q) return clips
    return clips.filter((c) => getClipLabel(c).toLowerCase().includes(q))
  }, [clips, clipSearch])

  const selectClip = (clip) => {
    setSelectedId(clip.id)
    hydrateFromClip(clip)
  }

  useEffect(() => {
    const el = videoRef.current
    if (!el) return
    try {
      el.playbackRate = speed
      el.volume = Math.min(1, Math.max(0, volume))
      el.muted = volume === 0
    } catch {
      // ignora
    }
  }, [speed, volume, selectedId])

  const liveCssFilter = useMemo(() => {
    const presetObj = COLOR_PRESETS.find((p) => p.id === colorPreset)
    const parts = []
    if (presetObj?.css) parts.push(presetObj.css)
    if (Math.abs(brightness) > 0.005) parts.push(`brightness(${(1 + brightness).toFixed(2)})`)
    if (Math.abs(contrast - 1.0) > 0.01) parts.push(`contrast(${contrast.toFixed(2)})`)
    if (Math.abs(saturation - 1.0) > 0.01) parts.push(`saturate(${saturation.toFixed(2)})`)
    return parts.join(' ') || 'none'
  }, [colorPreset, brightness, contrast, saturation])

  const handleTimeUpdate = () => {
    const el = videoRef.current
    if (!el) return
    setCurrentTime(el.currentTime)
    if (previewRangeActive && el.currentTime >= trimEnd) {
      el.pause()
      setIsPlaying(false)
      setPreviewRangeActive(false)
    }
  }

  const handleLoadedMetadata = () => {
    const el = videoRef.current
    if (!el || !el.duration || Number.isNaN(el.duration)) return
    const d = Number(el.duration.toFixed(2))
    if (!selectedClip?.studio_edits?.trim_end) {
      setVideoDuration(d)
      setTrimEnd(d)
    } else if (d > videoDuration) {
      setVideoDuration(d)
    }
  }

  const handlePlayCut = () => {
    const el = videoRef.current
    if (!el) return
    el.currentTime = Math.max(0, trimStart)
    setPreviewRangeActive(true)
    el.play().catch(() => {})
    setIsPlaying(true)
  }

  const togglePlay = () => {
    const el = videoRef.current
    if (!el) return
    setPreviewRangeActive(false)
    if (el.paused) {
      el.play().catch(() => {})
      setIsPlaying(true)
    } else {
      el.pause()
      setIsPlaying(false)
    }
  }

  const markStartHere = () => {
    const t = Number(currentTime.toFixed(2))
    const clamped = Math.max(0, Math.min(trimEnd - 0.5, t))
    setTrimStart(clamped)
    notify(`Início marcado em ${formatSec(clamped)}`)
  }

  const markEndHere = () => {
    const t = Number(currentTime.toFixed(2))
    const clamped = Math.min(videoDuration, Math.max(trimStart + 0.5, t))
    setTrimEnd(clamped)
    notify(`Fim marcado em ${formatSec(clamped)}`)
  }

  const resetEdits = () => {
    const maxD = Number(selectedClip?.orig_duration || videoDuration || 10)
    setTrimStart(0)
    setTrimEnd(maxD)
    setSpeed(1.0)
    setColorPreset('none')
    setBrightness(0)
    setContrast(1.0)
    setSaturation(1.0)
    setFlipH(false)
    setVolume(1.0)
    setFadeIn(0)
    setFadeOut(0)
    setBgMusicFile('')
    setBgMusicVol(0.35)
    setReplaceOrigAudio(false)
    setNarrationText('')
    setTtsPreviewUrl(null)
    setTrimTopPct(0)
    setTrimBottomPct(0)
    setTrimSidesPct(0)
    setResetAutoCrop(false)
    notify('Ajustes restaurados para o padrão original.')
  }

  const handleApplyEdit = async (saveAsCopy) => {
    if (!selectedClip) return
    setApplying(true)
    try {
      const res = await api.studioEditClip(selectedClip.id, {
        trim_start: Number(trimStart),
        trim_end: Number(trimEnd),
        speed: Number(speed),
        color_preset: colorPreset,
        brightness: Number(brightness),
        contrast: Number(contrast),
        saturation: Number(saturation),
        flip_horizontal: flipH,
        volume: Number(volume),
        fade_in: Number(fadeIn),
        fade_out: Number(fadeOut),
        bg_music_filename: bgMusicFile || null,
        bg_music_volume: Number(bgMusicVol),
        replace_original_audio: replaceOrigAudio,
        narration_text: narrationText,
        narration_voice: narrationVoice,
        narration_rate: narrationRate,
        narration_volume: Number(narrationVol),
        narration_sync_subtitles: Boolean(narrationText.trim() && narrationSyncSubs),
        apply_page_template: useTemplate,
        card_theme: cardTheme || null,
        header_text: headerText,
        text_align: textAlign,
        font_size: Number(fontSize),
        video_fit: videoFit || 'fit_width',
        trim_top_pct: Number(trimTopPct),
        trim_bottom_pct: Number(trimBottomPct),
        trim_sides_pct: Number(trimSidesPct),
        reset_auto_crop: Boolean(resetAutoCrop),
        subtitle_enabled: subtitleEnabled,
        save_as_copy: saveAsCopy,
      })
      const newClip = res.clip
      setCacheBust(Date.now())
      await loadClips(newClip.id)
      notify(
        saveAsCopy
          ? 'Nova cópia editada salva na Biblioteca!'
          : 'Edições aplicadas e vídeo renderizado com sucesso!'
      )
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setApplying(false)
    }
  }

  const resultingDuration = Math.max(0.5, (trimEnd - trimStart) / Math.max(0.5, speed))
  const startPct = Math.min(100, (trimStart / Math.max(0.5, videoDuration)) * 100)
  const endPct = Math.min(100, (trimEnd / Math.max(0.5, videoDuration)) * 100)
  const curPct = Math.min(100, (currentTime / Math.max(0.5, videoDuration)) * 100)

  const hasVisualEdits =
    colorPreset !== 'none' || flipH || Math.abs(speed - 1.0) > 0.01 || fadeIn > 0 || fadeOut > 0 || Math.abs(brightness) > 0.01 || Math.abs(contrast - 1.0) > 0.01 || Math.abs(saturation - 1.0) > 0.01
  const hasAudioEdits = Boolean(bgMusicFile) || Math.abs(volume - 1.0) > 0.01 || replaceOrigAudio
  const hasVoiceEdits = Boolean(narrationText.trim())
  const hasSubEdits = subtitleEnabled || (selectedClip?.segments?.length || 0) > 0
  const hasCardEdits = useTemplate || trimTopPct > 0 || trimBottomPct > 0 || trimSidesPct > 0

  if (loading && clips.length === 0) {
    return (
      <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 py-16 text-center text-sm text-zinc-400">
        <Loader2 className="w-5 h-5 animate-spin mx-auto mb-2 text-violet-400" />
        Carregando vídeos da Biblioteca...
      </div>
    )
  }

  if (clips.length === 0) {
    return (
      <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 py-16 text-center space-y-2">
        <Film className="w-8 h-8 text-zinc-600 mx-auto" />
        <p className="text-zinc-200 font-medium text-sm">Nenhum vídeo na Biblioteca para editar ainda</p>
        <p className="text-xs text-zinc-500">
          Gere um corte, baixe um vídeo ou crie uma Série IA e volte aqui para editar.
        </p>
      </div>
    )
  }

  const TOOL_TABS = [
    { id: 'visual', label: 'Visual & Ritmo', icon: Sun, activeDot: hasVisualEdits },
    { id: 'audio', label: 'Áudio & Música', icon: Music, activeDot: hasAudioEdits },
    { id: 'voice', label: 'Narração IA', icon: Mic, activeDot: hasVoiceEdits },
    { id: 'subtitles', label: 'Legendas', icon: Captions, activeDot: hasSubEdits },
    { id: 'card', label: 'Card & Recorte', icon: LayoutTemplate, activeDot: hasCardEdits },
  ]

  return (
    <div className="space-y-4">
      {/* 1. Seletor Compacto de Vídeo da Biblioteca */}
      <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-3.5 space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="text-xs font-semibold text-zinc-200 flex items-center gap-2">
            <Film className="w-4 h-4 text-violet-400" />
            Vídeos da Biblioteca ({clips.length})
          </div>
          <div className="flex items-center gap-2">
            {clips.length > 4 && (
              <div className="relative">
                <Search className="w-3 h-3 text-zinc-500 absolute left-2.5 top-2" />
                <input
                  type="text"
                  value={clipSearch}
                  onChange={(e) => setClipSearch(e.target.value)}
                  placeholder="Filtrar vídeo..."
                  className="bg-zinc-950 border border-zinc-800 rounded-lg pl-7 pr-2.5 py-1 text-[11px] text-zinc-200 w-40 focus:outline-none focus:border-violet-500"
                />
              </div>
            )}
            <button
              type="button"
              onClick={() => loadClips(selectedId)}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-[11px] text-zinc-300 cursor-pointer"
            >
              <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
              Atualizar
            </button>
          </div>
        </div>

        <div className="flex gap-2 overflow-x-auto pb-1">
          {filteredClips.map((c) => {
            const active = c.id === selectedId
            const label = getClipLabel(c)
            const segCount = c.segments?.length || 0
            return (
              <button
                key={c.id}
                type="button"
                onClick={() => selectClip(c)}
                className={`flex items-center gap-2 p-1.5 pr-3 rounded-xl border text-left shrink-0 w-52 cursor-pointer transition-all ${
                  active
                    ? 'bg-violet-600/20 border-violet-500 ring-1 ring-violet-500/40'
                    : 'bg-zinc-950/70 border-zinc-800 hover:border-zinc-700'
                }`}
              >
                <div className="w-9 h-14 rounded-lg overflow-hidden bg-black border border-zinc-800 shrink-0">
                  {c.thumb_url ? (
                    <img
                      src={`${c.thumb_url}?t=${cacheBust}`}
                      alt={label}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center text-zinc-600">
                      <Film className="w-3.5 h-3.5" />
                    </div>
                  )}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="text-[11px] font-semibold text-zinc-100 line-clamp-2 leading-tight">
                    {label}
                  </div>
                  <div className="text-[10px] text-zinc-400 mt-1 flex items-center gap-1.5">
                    <span>{c.duration}s</span>
                    {segCount > 0 && (
                      <span className="px-1 py-0.2 rounded bg-sky-950/80 border border-sky-700/40 text-sky-300 text-[9px]">
                        {segCount} falas
                      </span>
                    )}
                  </div>
                </div>
              </button>
            )
          })}
        </div>
      </div>

      {/* 2. Workspace Lado-a-Lado: Player Fixo + Corte + Ações (esquerda) | Inspetor com 5 Abas Limpas (direita) */}
      {selectedClip && (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
          {/* ESQUERDA (STICKY): Player + Timeline de Corte + Ações Sempre Visíveis */}
          <div className="xl:col-span-5 xl:sticky xl:top-4 rounded-2xl bg-zinc-900/75 border border-zinc-800 p-4 space-y-3.5">
            <div className="relative rounded-xl overflow-hidden bg-black border border-zinc-800 aspect-[9/16] max-h-[410px] mx-auto flex items-center justify-center">
              <video
                ref={videoRef}
                key={`${selectedClip.id}_${cacheBust}`}
                src={`${selectedClip.video_url}?t=${cacheBust}`}
                poster={selectedClip.thumb_url ? `${selectedClip.thumb_url}?t=${cacheBust}` : undefined}
                onTimeUpdate={handleTimeUpdate}
                onLoadedMetadata={handleLoadedMetadata}
                onPlay={() => setIsPlaying(true)}
                onPause={() => setIsPlaying(false)}
                controls
                style={{
                  filter: liveCssFilter,
                  transform: flipH ? 'scaleX(-1)' : 'none',
                }}
                className="w-full h-full object-contain transition-all"
              />
              {(colorPreset !== 'none' || flipH || speed !== 1.0) && (
                <div className="absolute top-2 left-2 px-2 py-0.5 rounded-full bg-black/80 border border-violet-500/40 text-[10px] font-semibold text-violet-200 pointer-events-none">
                  Preview · {speed}x {flipH ? '· Espelhado' : ''}
                </div>
              )}
            </div>

            {/* Timeline de Corte Início / Fim */}
            <div className="rounded-xl bg-zinc-950 border border-zinc-800 p-3 space-y-2.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-zinc-200 flex items-center gap-1.5">
                  <Scissors className="w-3.5 h-3.5 text-violet-400" />
                  Corte (Início / Fim)
                </span>
                <span className="font-mono text-[11px] text-violet-300">
                  Final: {formatSec(resultingDuration)}
                </span>
              </div>

              <div className="relative h-2.5 rounded-full bg-zinc-800 overflow-hidden">
                <div
                  style={{ left: `${startPct}%`, width: `${Math.max(1, endPct - startPct)}%` }}
                  className="absolute top-0 bottom-0 bg-gradient-to-r from-violet-600 to-fuchsia-500 rounded-full"
                />
                <div
                  style={{ left: `${curPct}%` }}
                  className="absolute top-0 bottom-0 w-0.5 bg-white shadow"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[10px] text-zinc-400 mb-0.5">
                    Início: <strong className="text-zinc-200">{formatSec(trimStart)}</strong>
                  </label>
                  <input
                    type="range"
                    min={0}
                    max={Math.max(0.5, videoDuration - 0.5)}
                    step={0.1}
                    value={trimStart}
                    onChange={(e) => {
                      const v = Number(e.target.value)
                      setTrimStart(Math.min(v, trimEnd - 0.5))
                      if (videoRef.current) videoRef.current.currentTime = v
                    }}
                    className="w-full accent-violet-500"
                  />
                </div>
                <div>
                  <label className="block text-[10px] text-zinc-400 mb-0.5">
                    Fim: <strong className="text-zinc-200">{formatSec(trimEnd)}</strong>
                  </label>
                  <input
                    type="range"
                    min={0.5}
                    max={videoDuration}
                    step={0.1}
                    value={trimEnd}
                    onChange={(e) => {
                      const v = Number(e.target.value)
                      setTrimEnd(Math.max(v, trimStart + 0.5))
                      if (videoRef.current) videoRef.current.currentTime = v
                    }}
                    className="w-full accent-fuchsia-500"
                  />
                </div>
              </div>

              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  onClick={togglePlay}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-[11px] font-medium cursor-pointer"
                >
                  {isPlaying ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
                  {isPlaying ? 'Pausar' : 'Play'}
                </button>
                <button
                  type="button"
                  onClick={markStartHere}
                  className="px-2 py-1 rounded-lg bg-violet-600/20 hover:bg-violet-600/30 border border-violet-500/40 text-violet-200 text-[10px] font-semibold cursor-pointer"
                >
                  [ Início ({formatSec(currentTime)})
                </button>
                <button
                  type="button"
                  onClick={markEndHere}
                  className="px-2 py-1 rounded-lg bg-fuchsia-600/20 hover:bg-fuchsia-600/30 border border-fuchsia-500/40 text-fuchsia-200 text-[10px] font-semibold cursor-pointer"
                >
                  Fim ({formatSec(currentTime)}) ]
                </button>
                <button
                  type="button"
                  onClick={handlePlayCut}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-[10px] font-semibold cursor-pointer ml-auto"
                >
                  <Play className="w-3 h-3" />
                  Testar
                </button>
              </div>
            </div>

            {/* Ações Finais Sempre Visíveis (sem precisar rolar!) */}
            <div className="space-y-2 pt-1">
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => handleApplyEdit(false)}
                  disabled={applying}
                  className="inline-flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl bg-violet-600 hover:bg-violet-500 disabled:opacity-40 text-white text-xs font-semibold cursor-pointer shadow-lg shadow-violet-600/20"
                >
                  {applying ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                  {applying ? 'Renderizando...' : 'Aplicar no Vídeo'}
                </button>
                <button
                  type="button"
                  onClick={() => handleApplyEdit(true)}
                  disabled={applying}
                  className="inline-flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl bg-sky-600/20 hover:bg-sky-600/30 disabled:opacity-40 border border-sky-500/40 text-sky-200 text-xs font-semibold cursor-pointer"
                >
                  <CopyPlus className="w-3.5 h-3.5" />
                  Salvar Cópia
                </button>
              </div>
              <div className="flex items-center justify-between text-[11px]">
                <button
                  type="button"
                  onClick={resetEdits}
                  disabled={applying}
                  className="inline-flex items-center gap-1 text-zinc-400 hover:text-zinc-200 cursor-pointer"
                >
                  <RotateCcw className="w-3 h-3" />
                  Restaurar ajustes
                </button>
                <span className="inline-flex items-center gap-1 text-emerald-400/90 text-[10px]">
                  <ShieldCheck className="w-3 h-3" />
                  Metadados limpos
                </span>
              </div>
            </div>
          </div>

          {/* DIREITA: Painel Limpo Organizado em 5 Abas */}
          <div className="xl:col-span-7 rounded-2xl bg-zinc-900/75 border border-zinc-800 overflow-hidden">
            {/* Barra de Abas das Ferramentas */}
            <div className="p-2 border-b border-zinc-800 bg-zinc-950/70 grid grid-cols-2 sm:grid-cols-5 gap-1">
              {TOOL_TABS.map((t) => {
                const Icon = t.icon
                const isAct = toolTab === t.id
                return (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => setToolTab(t.id)}
                    className={`relative flex items-center justify-center gap-1.5 px-2.5 py-2.5 rounded-xl text-xs font-semibold cursor-pointer transition-all ${
                      isAct
                        ? 'bg-violet-600 text-white shadow-sm'
                        : 'text-zinc-400 hover:text-zinc-100 hover:bg-zinc-900'
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5 shrink-0" />
                    <span className="truncate">{t.label}</span>
                    {t.activeDot && (
                      <span
                        className={`w-1.5 h-1.5 rounded-full shrink-0 ${
                          isAct ? 'bg-emerald-300' : 'bg-emerald-400'
                        }`}
                      />
                    )}
                  </button>
                )
              })}
            </div>

            {/* Conteúdo da Aba Selecionada */}
            <div className="p-5 space-y-5">
              {/* ABA 1: VISUAL & RITMO */}
              {toolTab === 'visual' && (
                <>
                  <div className="space-y-2.5">
                    <label className="block text-xs font-semibold text-zinc-200">
                      Velocidade e Transições
                    </label>
                    <div className="flex flex-wrap gap-1.5">
                      {SPEED_OPTIONS.map((sp) => (
                        <button
                          key={sp}
                          type="button"
                          onClick={() => setSpeed(sp)}
                          className={`px-3 py-1.5 rounded-xl text-xs font-semibold border cursor-pointer ${
                            Math.abs(speed - sp) < 0.01
                              ? 'bg-violet-600 border-violet-400 text-white'
                              : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                          }`}
                        >
                          {sp}x
                        </button>
                      ))}
                    </div>

                    <div className="flex flex-wrap items-center gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => setFlipH(!flipH)}
                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border cursor-pointer ${
                          flipH
                            ? 'bg-violet-600/20 border-violet-500 text-violet-200'
                            : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                        }`}
                      >
                        <FlipHorizontal2 className="w-3.5 h-3.5" />
                        Espelhar vídeo {flipH ? '(Ativo)' : ''}
                      </button>

                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => setFadeIn(fadeIn > 0 ? 0 : 3.0)}
                          className={`px-3 py-1.5 rounded-xl text-xs font-semibold border cursor-pointer ${
                            fadeIn > 0
                              ? 'bg-sky-600/20 border-sky-500 text-sky-200'
                              : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                          }`}
                        >
                          Fade In {fadeIn > 0 ? `(${fadeIn}s)` : ''}
                        </button>
                        {fadeIn > 0 && (
                          <select
                            value={fadeIn}
                            onChange={(e) => setFadeIn(Number(e.target.value))}
                            className="bg-zinc-950 border border-sky-500/50 rounded-lg px-1.5 py-1 text-[11px] text-sky-200"
                          >
                            {[1, 2, 3, 4, 5].map((s) => (
                              <option key={s} value={s}>{s}s</option>
                            ))}
                          </select>
                        )}
                      </div>

                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => setFadeOut(fadeOut > 0 ? 0 : 3.0)}
                          className={`px-3 py-1.5 rounded-xl text-xs font-semibold border cursor-pointer ${
                            fadeOut > 0
                              ? 'bg-sky-600/20 border-sky-500 text-sky-200'
                              : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                          }`}
                        >
                          Fade Out {fadeOut > 0 ? `(últimos ${fadeOut}s)` : ''}
                        </button>
                        {fadeOut > 0 && (
                          <select
                            value={fadeOut}
                            onChange={(e) => setFadeOut(Number(e.target.value))}
                            className="bg-zinc-950 border border-sky-500/50 rounded-lg px-1.5 py-1 text-[11px] text-sky-200"
                          >
                            {[1, 2, 3, 4, 5].map((s) => (
                              <option key={s} value={s}>{s}s</option>
                            ))}
                          </select>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="pt-4 border-t border-zinc-800 space-y-3.5">
                    <label className="block text-xs font-semibold text-zinc-200">
                      Filtros de Cor (preview ao vivo no player)
                    </label>
                    <div className="flex flex-wrap gap-1.5">
                      {COLOR_PRESETS.map((p) => (
                        <button
                          key={p.id}
                          type="button"
                          onClick={() => setColorPreset(p.id)}
                          className={`px-3 py-1.5 rounded-xl text-xs font-semibold border cursor-pointer ${
                            colorPreset === p.id
                              ? 'bg-amber-500/20 border-amber-400 text-amber-100'
                              : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                          }`}
                        >
                          {p.label}
                        </button>
                      ))}
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-1">
                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-1">
                          Brilho ({brightness >= 0 ? `+${Math.round(brightness * 100)}` : Math.round(brightness * 100)}%)
                        </label>
                        <input
                          type="range"
                          min={-0.25}
                          max={0.25}
                          step={0.02}
                          value={brightness}
                          onChange={(e) => setBrightness(Number(e.target.value))}
                          className="w-full accent-amber-400"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-1">
                          Contraste ({Math.round(contrast * 100)}%)
                        </label>
                        <input
                          type="range"
                          min={0.7}
                          max={1.5}
                          step={0.05}
                          value={contrast}
                          onChange={(e) => setContrast(Number(e.target.value))}
                          className="w-full accent-amber-400"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-1">
                          Saturação ({Math.round(saturation * 100)}%)
                        </label>
                        <input
                          type="range"
                          min={0}
                          max={1.8}
                          step={0.05}
                          value={saturation}
                          onChange={(e) => setSaturation(Number(e.target.value))}
                          className="w-full accent-amber-400"
                        />
                      </div>
                    </div>
                  </div>
                </>
              )}

              {/* ABA 2: ÁUDIO & MÚSICA */}
              {toolTab === 'audio' && (
                <>
                  <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 space-y-2.5">
                    <div className="flex items-center justify-between">
                      <label className="text-xs font-semibold text-zinc-200 flex items-center gap-1.5">
                        {volume === 0 ? (
                          <VolumeX className="w-4 h-4 text-red-400" />
                        ) : (
                          <Volume2 className="w-4 h-4 text-emerald-400" />
                        )}
                        Volume do Áudio Original ({Math.round(volume * 100)}%)
                      </label>
                      <button
                        type="button"
                        onClick={() => setVolume(volume === 0 ? 1.0 : 0)}
                        className="text-xs text-zinc-400 hover:text-zinc-200 underline cursor-pointer"
                      >
                        {volume === 0 ? 'Reativar som' : 'Deixar mudo'}
                      </button>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={2}
                      step={0.05}
                      value={volume}
                      onChange={(e) => setVolume(Number(e.target.value))}
                      className="w-full accent-emerald-500"
                    />
                  </div>

                  <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 space-y-3.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="text-xs font-semibold text-zinc-200 flex items-center gap-1.5">
                        <Music className="w-4 h-4 text-fuchsia-400" />
                        Música de Fundo
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          onClick={() => setMusicLibraryOpen(true)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-gradient-to-r from-fuchsia-600 to-pink-600 hover:from-fuchsia-500 hover:to-pink-500 text-white text-xs font-semibold cursor-pointer"
                        >
                          <Music className="w-3.5 h-3.5" />
                          Biblioteca &amp; Em Alta
                        </button>
                        <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-xs font-semibold cursor-pointer">
                          {uploadingAudio ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Upload className="w-3.5 h-3.5" />}
                          Subir MP3 / WAV
                          <input
                            type="file"
                            accept=".mp3,.wav,.m4a,.aac,.ogg,audio/*"
                            onChange={handleUploadAudio}
                            className="hidden"
                          />
                        </label>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-12 gap-3 items-center">
                      <div className="sm:col-span-7 flex items-center gap-1.5">
                        <select
                          value={bgMusicFile}
                          onChange={(e) => setBgMusicFile(e.target.value)}
                          className="flex-1 bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-zinc-100"
                        >
                          <option value="">Sem música extra (manter original)</option>
                          {audioTracks.map((t) => (
                            <option key={t.filename} value={t.filename}>
                              {t.filename} ({t.size_kb} KB)
                            </option>
                          ))}
                        </select>
                        {bgMusicFile && (
                          <button
                            type="button"
                            onClick={() => handleDeleteAudio(bgMusicFile)}
                            title="Excluir esta trilha"
                            className="p-2 rounded-xl bg-red-950/60 hover:bg-red-900/60 text-red-300 cursor-pointer"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </div>
                      <div className="sm:col-span-5">
                        <label className="block text-[11px] text-zinc-400 mb-1">
                          Volume da música ({Math.round(bgMusicVol * 100)}%)
                        </label>
                        <input
                          type="range"
                          min={0.05}
                          max={1.4}
                          step={0.05}
                          value={bgMusicVol}
                          onChange={(e) => setBgMusicVol(Number(e.target.value))}
                          className="w-full accent-emerald-500"
                        />
                      </div>
                    </div>

                    <label className="flex items-center gap-2 text-xs text-zinc-300 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={replaceOrigAudio}
                        onChange={(e) => setReplaceOrigAudio(e.target.checked)}
                        className="accent-emerald-500"
                      />
                      Substituir completamente o áudio original do vídeo
                    </label>

                    {bgMusicFile && !bgMusicFile.startsWith('synth:') && (
                      <audio
                        controls
                        src={`/api/clips/studio/audio-tracks/${encodeURIComponent(bgMusicFile)}`}
                        className="w-full h-9"
                      />
                    )}
                  </div>
                </>
              )}

              {/* ABA 3: NARRAÇÃO IA */}
              {toolTab === 'voice' && (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="text-xs font-semibold text-zinc-100">
                        Narração por Voz IA Neural (Gratuita)
                      </div>
                      <div className="text-[11px] text-zinc-400 mt-0.5">
                        Adicione comentário, reação ou roteiro narrado por cima do vídeo (ótimo para deixar o corte original!).
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={handlePreviewTts}
                      disabled={previewingTts || !narrationText.trim()}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-fuchsia-600/20 hover:bg-fuchsia-600/30 disabled:opacity-40 border border-fuchsia-500/40 text-fuchsia-200 text-xs font-semibold cursor-pointer"
                    >
                      {previewingTts ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                      Ouvir Prévia
                    </button>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-12 gap-2.5">
                    <select
                      value={narrationVoice}
                      onChange={(e) => setNarrationVoice(e.target.value)}
                      className="sm:col-span-6 bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-zinc-100"
                    >
                      {(ttsVoices.length > 0
                        ? ttsVoices
                        : [
                            { id: 'pt-BR-AntonioNeural', label: 'Antônio (PT-BR · Masculina)' },
                            { id: 'pt-BR-FranciscaNeural', label: 'Francisca (PT-BR · Feminina)' },
                          ]
                      ).map((v) => (
                        <option key={v.id} value={v.id}>{v.label}</option>
                      ))}
                    </select>
                    <select
                      value={narrationRate}
                      onChange={(e) => setNarrationRate(e.target.value)}
                      className="sm:col-span-3 bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs text-zinc-100"
                    >
                      <option value="-10%">Devagar (-10%)</option>
                      <option value="+0%">Normal</option>
                      <option value="+10%">Dinâmico (+10%)</option>
                      <option value="+20%">Rápido (+20%)</option>
                    </select>
                    <div className="sm:col-span-3 flex flex-col justify-center">
                      <label className="text-[10px] text-zinc-400">Vol. Voz ({Math.round(narrationVol * 100)}%)</label>
                      <input
                        type="range"
                        min={0.5}
                        max={1.8}
                        step={0.05}
                        value={narrationVol}
                        onChange={(e) => setNarrationVol(Number(e.target.value))}
                        className="w-full accent-fuchsia-500"
                      />
                    </div>
                  </div>

                  <textarea
                    rows={4}
                    value={narrationText}
                    onChange={(e) => setNarrationText(e.target.value)}
                    placeholder="Digite o texto para a Voz IA narrar por cima do vídeo (deixe vazio se não quiser narração)..."
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-xs text-zinc-100 focus:outline-none focus:border-fuchsia-500"
                  />

                  {ttsPreviewUrl && <audio controls src={ttsPreviewUrl} className="w-full h-9" />}

                  <label className="flex items-center gap-2 text-xs text-zinc-300 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={narrationSyncSubs}
                      onChange={(e) => setNarrationSyncSubs(e.target.checked)}
                      className="accent-fuchsia-500"
                    />
                    Gerar e queimar legendas sincronizadas palavra por palavra a partir desta narração
                  </label>
                </div>
              )}

              {/* ABA 4: LEGENDAS (SEPARADA E INTEGRADA AO EDITOR TIPO YOUTUBE STUDIO!) */}
              {toolTab === 'subtitles' && (
                <div className="space-y-4">
                  <label className="flex items-center justify-between p-3.5 rounded-xl bg-zinc-950 border border-zinc-800 cursor-pointer">
                    <div>
                      <div className="text-xs font-semibold text-zinc-100">
                        Exibir Legendas Faladas no Vídeo
                      </div>
                      <div className="text-[11px] text-zinc-400 mt-0.5">
                        {(selectedClip.segments?.length || 0) > 0
                          ? `${selectedClip.segments.length} fala(s) sincronizada(s) neste vídeo`
                          : 'Nenhuma transcrição ainda — gere com Whisper abaixo'}
                      </div>
                    </div>
                    <input
                      type="checkbox"
                      checked={subtitleEnabled}
                      onChange={(e) => setSubtitleEnabled(e.target.checked)}
                      className="w-4 h-4 accent-violet-500"
                    />
                  </label>

                  {/* Botão Principal: Abrir Editor Completo Sincronizado */}
                  <div className="p-4 rounded-xl bg-sky-950/25 border border-sky-500/35 space-y-3">
                    <div>
                      <div className="text-xs font-semibold text-sky-200 flex items-center gap-1.5">
                        <Captions className="w-4 h-4 text-sky-400" />
                        Editor de Legendas Sincronizado (estilo YouTube Studio)
                      </div>
                      <p className="text-[11px] text-zinc-400 mt-1 leading-relaxed">
                        Gere as falas com o Whisper, revise palavra por palavra ouvindo o vídeo ao lado, corrija erros, adicione falas que faltaram, ajuste tempos e queime no vídeo com 1 clique.
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setSubtitleModalOpen(true)}
                      className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold cursor-pointer"
                    >
                      <Captions className="w-4 h-4" />
                      Abrir Editor de Legendas Sincronizado
                    </button>
                  </div>

                  {/* Atalho Rápido: Ler e Queimar Direto */}
                  <div className="p-3.5 rounded-xl bg-zinc-950 border border-zinc-800 flex flex-wrap items-center justify-between gap-2.5">
                    <div className="text-[11px] text-zinc-400">
                      Ou prefere automático direto sem revisar antes?
                    </div>
                    <div className="flex items-center gap-2">
                      <select
                        value={transcribeLang}
                        onChange={(e) => setTranscribeLang(e.target.value)}
                        disabled={transcribingSubs || applying}
                        className="bg-zinc-900 border border-zinc-800 rounded-lg px-2 py-1.5 text-[11px] text-zinc-200"
                      >
                        <option value="pt">PT-BR</option>
                        <option value="auto">Auto</option>
                        <option value="en">EN</option>
                        <option value="es">ES</option>
                      </select>
                      <button
                        type="button"
                        disabled={transcribingSubs || applying}
                        onClick={async () => {
                          setTranscribingSubs(true)
                          try {
                            const res = await api.transcribeClip(selectedClip.id, {
                              language: transcribeLang === 'auto' ? null : transcribeLang,
                              burn_subtitles: true,
                            })
                            setSubtitleEnabled(true)
                            setCacheBust(Date.now())
                            await loadClips(selectedClip.id)
                            notify(`${res.count || 0} fala(s) lidas e legendas queimadas no vídeo!`)
                          } catch (err) {
                            notify(err.message, 'error')
                          } finally {
                            setTranscribingSubs(false)
                          }
                        }}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-violet-600/25 hover:bg-violet-600/35 border border-violet-500/45 text-violet-100 text-xs font-semibold cursor-pointer disabled:opacity-40"
                      >
                        {transcribingSubs ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Mic className="w-3.5 h-3.5" />}
                        {transcribingSubs ? 'Lendo áudio...' : 'Ler Áudio & Queimar Direto'}
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {/* ABA 5: CARD & RECORTE */}
              {toolTab === 'card' && (
                <div className="space-y-4">
                  <label className="flex items-center justify-between p-3 rounded-xl bg-zinc-950 border border-zinc-800 cursor-pointer">
                    <span className="text-xs font-semibold text-zinc-100">
                      Aplicar Template Visual da Página (avatar + texto acima do vídeo)
                    </span>
                    <input
                      type="checkbox"
                      checked={useTemplate}
                      onChange={(e) => setUseTemplate(e.target.checked)}
                      className="w-4 h-4 accent-violet-500"
                    />
                  </label>

                  {useTemplate && (
                    <>
                      <div className="grid grid-cols-3 gap-2">
                        {[
                          { id: 'light', label: '☀️ Fundo Branco' },
                          { id: 'dark', label: '🌙 Fundo Preto' },
                          { id: '', label: 'Padrão da Página' },
                        ].map((th) => (
                          <button
                            key={th.id}
                            type="button"
                            onClick={() => setCardTheme(th.id)}
                            className={`py-2 px-2.5 rounded-xl text-xs font-semibold border cursor-pointer ${
                              cardTheme === th.id
                                ? 'bg-violet-600/20 border-violet-500 text-violet-100'
                                : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                            }`}
                          >
                            {th.label}
                          </button>
                        ))}
                      </div>

                      <textarea
                        rows={2}
                        value={headerText}
                        onChange={(e) => setHeaderText(e.target.value)}
                        placeholder="Texto / descrição acima do vídeo (aceita emojis coloridos 😂🔥)..."
                        className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-zinc-100 focus:outline-none focus:border-violet-500"
                      />

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div>
                          <label className="block text-[11px] text-zinc-400 mb-1">Alinhamento</label>
                          <select
                            value={textAlign}
                            onChange={(e) => setTextAlign(e.target.value)}
                            className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-1.5 text-xs"
                          >
                            <option value="center">Centralizado</option>
                            <option value="left">Esquerda</option>
                          </select>
                        </div>
                        <div>
                          <label className="block text-[11px] text-zinc-400 mb-1">
                            Tamanho da fonte ({fontSize}px)
                          </label>
                          <input
                            type="range"
                            min={42}
                            max={72}
                            step={2}
                            value={fontSize}
                            onChange={(e) => setFontSize(Number(e.target.value))}
                            className="w-full accent-violet-500 mt-1"
                          />
                        </div>
                      </div>

                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-1.5">
                          Enquadramento do Vídeo no Card
                        </label>
                        <div className="grid grid-cols-3 gap-2">
                          {[
                            { id: 'fit_width', label: '📐 Sem Corte Lateral' },
                            { id: 'contain', label: '🖼️ Inteiro (0% Corte)' },
                            { id: 'fill', label: '🔍 Zoom Preencher' },
                          ].map((opt) => (
                            <button
                              key={opt.id}
                              type="button"
                              onClick={() => setVideoFit(opt.id)}
                              className={`px-2 py-2 rounded-xl text-[11px] font-medium border cursor-pointer transition-all ${
                                videoFit === opt.id
                                  ? 'bg-violet-600/20 border-violet-500 text-violet-100'
                                  : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                              }`}
                            >
                              {opt.label}
                            </button>
                          ))}
                        </div>
                      </div>
                    </>
                  )}

                  <div className="pt-3 border-t border-zinc-800 space-y-3">
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-1">
                          Corte extra topo ({trimTopPct}%)
                        </label>
                        <input
                          type="range"
                          min={0}
                          max={40}
                          step={1}
                          value={trimTopPct}
                          onChange={(e) => setTrimTopPct(Number(e.target.value))}
                          className="w-full accent-violet-500"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-1">
                          Corte extra base ({trimBottomPct}%)
                        </label>
                        <input
                          type="range"
                          min={0}
                          max={40}
                          step={1}
                          value={trimBottomPct}
                          onChange={(e) => setTrimBottomPct(Number(e.target.value))}
                          className="w-full accent-violet-500"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-1">
                          Corte extra laterais ({trimSidesPct}%)
                        </label>
                        <input
                          type="range"
                          min={0}
                          max={25}
                          step={1}
                          value={trimSidesPct}
                          onChange={(e) => setTrimSidesPct(Number(e.target.value))}
                          className="w-full accent-violet-500"
                        />
                      </div>
                    </div>

                    {(selectedClip?.source_crop_box || selectedClip?.base_source_crop_box) && (
                      <label className="flex items-center gap-2 text-[11px] text-zinc-300 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={resetAutoCrop}
                          onChange={(e) => setResetAutoCrop(e.target.checked)}
                          className="accent-violet-500"
                        />
                        Ignorar auto-crop anterior (usar quadro 100% original)
                      </label>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {subtitleModalOpen && selectedClip && (
        <SubtitleEditorModal
          clip={selectedClip}
          cacheBuster={cacheBust}
          onClose={() => setSubtitleModalOpen(false)}
          onClipUpdated={(updatedClip, wasBurned) => {
            setClips((prev) => prev.map((c) => (c.id === updatedClip.id ? updatedClip : c)))
            if (wasBurned) {
              setSubtitleEnabled(true)
              setCacheBust(Date.now())
            }
          }}
          notify={notify}
        />
      )}

      <MusicLibraryModal
        open={musicLibraryOpen}
        onClose={() => setMusicLibraryOpen(false)}
        currentTrack={bgMusicFile}
        initialReplaceOriginal={true}
        notify={notify}
        onSelectTrack={({ track, replaceOriginal, volume, tracks }) => {
          if (tracks) setAudioTracks(tracks)
          if (track && !track.startsWith('synth:')) {
            setBgMusicFile(track)
            setReplaceOrigAudio(Boolean(replaceOriginal))
            setBgMusicVol(volume ?? (replaceOriginal ? 0.92 : 0.35))
          } else {
            notify('No Estúdio escolha uma música da aba Em Alta, Sem Copyright (CC) ou Minhas Músicas!', 'info')
          }
        }}
      />
    </div>
  )
}
