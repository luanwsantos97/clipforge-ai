import { useEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  X,
  Mic,
  Play,
  Pause,
  Plus,
  Trash2,
  Loader2,
  Flame,
  Save,
  RotateCcw,
  RotateCw,
  Clock,
  Scissors,
  Captions,
  Repeat,
  SlidersHorizontal,
} from 'lucide-react'
import { api } from '../api/client'

function fmtTime(sec) {
  const s = Math.max(0, Number(sec || 0))
  const m = Math.floor(s / 60)
  const rem = s % 60
  return `${String(m).padStart(2, '0')}:${rem < 10 ? '0' : ''}${rem.toFixed(1)}`
}

function getPreviewWords(seg) {
  if (!seg) return []
  const rawText = String(seg.text || '').trim()
  if (!rawText) return []
  const start = Math.max(0, Number(seg.start || 0))
  const end = Math.max(start + 0.1, Number(seg.end || start + 1))

  if (Array.isArray(seg.words) && seg.words.length > 0) {
    const joined = seg.words.map((w) => String(w.word || '').trim()).join(' ')
    const firstS = Number(seg.words[0]?.start ?? start)
    const lastE = Number(seg.words[seg.words.length - 1]?.end ?? end)
    if (
      joined.toLowerCase() === rawText.toLowerCase() &&
      Math.abs(firstS - start) <= 0.12 &&
      Math.abs(lastE - end) <= 0.12
    ) {
      return seg.words
    }
  }
  const tokens = rawText.split(/\s+/).filter(Boolean)
  const weights = tokens.map((t) => Math.max(1, t.length))
  const totalW = weights.reduce((a, b) => a + b, 0) || 1
  let cur = start
  const totalDur = end - start
  return tokens.map((tok, i) => {
    const dur = totalDur * (weights[i] / totalW)
    const nxt = i === tokens.length - 1 ? end : Math.min(end, cur + dur)
    const item = { word: tok, start: cur, end: nxt }
    cur = nxt
    return item
  })
}

export default function SubtitleEditorModal({
  clip,
  cacheBuster,
  onClose,
  onClipUpdated,
  notify,
}) {
  const videoRef = useRef(null)
  const rowRefs = useRef({})
  const [segments, setSegments] = useState(() =>
    (clip?.segments || []).map((s, idx) => ({
      id: s.id || idx + 1,
      start: Number(s.start || 0),
      end: Number(s.end || Math.max(0.5, Number(s.start || 0) + 1.5)),
      text: String(s.text || ''),
      words: s.words || null,
    }))
  )
  const [waveform, setWaveform] = useState([])
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(Number(clip?.duration || 10))
  const [isPlaying, setIsPlaying] = useState(false)
  const [playbackRate, setPlaybackRate] = useState(1)
  const [pauseOnType, setPauseOnType] = useState(true)
  const [loopSegIdx, setLoopSegIdx] = useState(null)

  const [transcribeLang, setTranscribeLang] = useState('pt')
  const [whisperModel, setWhisperModel] = useState('large-v3-turbo')
  const [contextHint, setContextHint] = useState('')
  const [transcribing, setTranscribing] = useState(false)
  const [savingDraft, setSavingDraft] = useState(false)
  const [burning, setBurning] = useState(false)

  // Estilo rápido das legendas queimadas
  const [subStyle, setSubStyle] = useState(clip?.studio?.subtitle_style || 'highlight')
  const [subPosition, setSubPosition] = useState(clip?.studio?.subtitle_position || 'bottom')
  const [subFontSize, setSubFontSize] = useState(Number(clip?.studio?.subtitle_font_size || 18))

  useEffect(() => {
    api
      .getClipWaveform(clip.id, 180)
      .then((res) => {
        if (Array.isArray(res?.peaks)) setWaveform(res.peaks)
        if (res?.duration > 0) setDuration(res.duration)
      })
      .catch(() => {})
  }, [clip.id])

  useEffect(() => {
    const v = videoRef.current
    if (!v) return
    v.playbackRate = playbackRate
  }, [playbackRate])

  const activeIndex = useMemo(() => {
    return segments.findIndex(
      (s) => currentTime >= Number(s.start) - 0.04 && currentTime <= Number(s.end) + 0.04
    )
  }, [segments, currentTime])

  const activeSegment = activeIndex >= 0 ? segments[activeIndex] : null
  const activeWords = useMemo(() => getPreviewWords(activeSegment), [activeSegment])

  // Auto-scroll suave na lista acompanhando a fala atual enquanto toca
  useEffect(() => {
    if (!isPlaying || activeIndex < 0) return
    const el = rowRefs.current[activeIndex]
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    }
  }, [activeIndex, isPlaying])

  const handleVideoTimeUpdate = (e) => {
    const t = e.currentTarget.currentTime
    setCurrentTime(t)
    if (loopSegIdx !== null && segments[loopSegIdx]) {
      const seg = segments[loopSegIdx]
      if (t >= Number(seg.end)) {
        e.currentTarget.currentTime = Math.max(0, Number(seg.start))
      }
    }
  }

  const togglePlay = () => {
    const v = videoRef.current
    if (!v) return
    setLoopSegIdx(null)
    if (v.paused) v.play().catch(() => {})
    else v.pause()
  }

  const seekTo = (t, autoPlay = false, loopIndex = null) => {
    const v = videoRef.current
    if (!v) return
    const clamped = Math.max(0, Math.min(duration || 9999, Number(t || 0)))
    setLoopSegIdx(loopIndex)
    v.currentTime = clamped
    setCurrentTime(clamped)
    if (autoPlay) v.play().catch(() => {})
  }

  const pauseIfTyping = () => {
    if (!pauseOnType) return
    const v = videoRef.current
    if (v && !v.paused) v.pause()
  }

  const updateSeg = (idx, patch) => {
    setSegments((prev) =>
      prev.map((item, i) => {
        if (i !== idx) return item
        const next = { ...item, ...patch }
        if ('text' in patch || 'start' in patch || 'end' in patch) {
          next.words = null
        }
        return next
      })
    )
  }

  const nudgeTime = (idx, field, delta) => {
    setSegments((prev) =>
      prev.map((item, i) => {
        if (i !== idx) return item
        const curStart = Number(item.start || 0)
        const curEnd = Number(item.end || curStart + 0.5)
        let ns = curStart
        let ne = curEnd
        if (field === 'start') {
          ns = Number(Math.max(0, Math.min(curEnd - 0.1, curStart + delta)).toFixed(2))
        } else {
          ne = Number(Math.max(curStart + 0.1, Math.min(duration || 9999, curEnd + delta)).toFixed(2))
        }
        return { ...item, start: ns, end: ne, words: null }
      })
    )
  }

  const applyGlobalOffset = (deltaSec) => {
    setSegments((prev) =>
      prev.map((s) => {
        const ns = Number(Math.max(0, Number(s.start || 0) + deltaSec).toFixed(2))
        const ne = Number(Math.max(ns + 0.15, Number(s.end || ns + 0.5) + deltaSec).toFixed(2))
        const shiftedWords = Array.isArray(s.words)
          ? s.words.map((w) => {
              const ws = Number(Math.max(ns, Number(w.start || ns) + deltaSec).toFixed(3))
              const we = Number(Math.max(ws + 0.03, Math.min(ne, Number(w.end || ne) + deltaSec)).toFixed(3))
              return { ...w, start: ws, end: we }
            })
          : null
        return { ...s, start: ns, end: ne, words: shiftedWords }
      })
    )
    notify(`Todas as falas deslocadas em ${deltaSec > 0 ? `+${deltaSec}s` : `${deltaSec}s`}!`)
  }

  const handleAddSegmentAtNow = () => {
    pauseIfTyping()
    const st = Number(currentTime.toFixed(2))
    const en = Number(Math.min(Math.max(duration || st + 2.2, st + 0.5), st + 2.2).toFixed(2))
    const newSeg = {
      id: Date.now(),
      start: st,
      end: Math.max(st + 0.4, en),
      text: '',
      words: null,
    }
    setSegments((prev) => [...prev, newSeg].sort((a, b) => a.start - b.start))
  }

  const handleSplitSegment = (idx) => {
    const seg = segments[idx]
    if (!seg) return
    const words = String(seg.text || '').trim().split(/\s+/).filter(Boolean)
    const midTime = Number(((Number(seg.start) + Number(seg.end)) / 2).toFixed(2))
    const half = Math.max(1, Math.ceil(words.length / 2))
    const first = {
      ...seg,
      end: Math.max(Number(seg.start) + 0.2, midTime),
      text: words.slice(0, half).join(' '),
      words: null,
    }
    const second = {
      id: Date.now(),
      start: Math.max(Number(seg.start) + 0.2, midTime),
      end: Math.max(midTime + 0.3, Number(seg.end)),
      text: words.slice(half).join(' '),
      words: null,
    }
    setSegments((prev) => [...prev.slice(0, idx), first, second, ...prev.slice(idx + 1)])
  }

  const handleDeleteSegment = (idx) => {
    if (loopSegIdx === idx) setLoopSegIdx(null)
    setSegments((prev) => prev.filter((_, i) => i !== idx))
  }

  const handleGenerateWhisper = async () => {
    setTranscribing(true)
    try {
      const res = await api.transcribeClip(clip.id, {
        language: transcribeLang === 'auto' ? null : transcribeLang,
        whisper_model: whisperModel,
        context_hint: contextHint.trim(),
        burn_subtitles: false,
      })
      const segs = (res.segments || []).map((s, i) => ({
        id: s.id || i + 1,
        start: Number(s.start || 0),
        end: Number(s.end || 0.5),
        text: String(s.text || ''),
        words: s.words || null,
      }))
      setSegments(segs)
      if (res.clip && onClipUpdated) onClipUpdated(res.clip, false)
      notify(
        `${segs.length} fala(s) transcrita(s) com Whisper ${whisperModel}! Confira na waveform ao lado e clique em "Salvar & Queimar".`
      )
    } catch (err) {
      notify(err.message || 'Falha ao ler áudio com Whisper.', 'error')
    } finally {
      setTranscribing(false)
    }
  }

  const handleSave = async (burnNow) => {
    const cleaned = segments
      .map((s, idx) => ({
        id: idx + 1,
        start: Math.max(0, Number(s.start || 0)),
        end: Math.max(Math.max(0, Number(s.start || 0)) + 0.1, Number(s.end || 0.5)),
        text: String(s.text || '').trim(),
        words: s.words || null,
      }))
      .filter((s) => s.text.length > 0)
      .sort((a, b) => a.start - b.start)

    if (burnNow && cleaned.length === 0) {
      notify('Adicione ou gere pelo menos 1 fala antes de queimar as legendas no vídeo.', 'error')
      return
    }

    if (burnNow) setBurning(true)
    else setSavingDraft(true)
    try {
      const studioPatch = {
        subtitle_enabled: burnNow ? true : Boolean(clip?.studio?.subtitle_enabled),
        subtitle_style: subStyle,
        subtitle_position: subPosition,
        subtitle_font_size: Number(subFontSize || 18),
      }
      const res = await api.updateClipSubtitles(clip.id, cleaned, studioPatch, burnNow)
      if (res.clip && onClipUpdated) onClipUpdated(res.clip, burnNow)
      notify(
        burnNow
          ? 'Legendas revisadas e queimadas no vídeo com sincronia exata!'
          : 'Rascunho das legendas salvo!'
      )
      if (burnNow) onClose()
    } catch (err) {
      notify(err.message || 'Falha ao salvar legendas.', 'error')
    } finally {
      setBurning(false)
      setSavingDraft(false)
    }
  }

  const handleWaveformClick = (e) => {
    const rect = e.currentTarget.getBoundingClientRect()
    if (!rect.width || !duration) return
    const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
    seekTo(ratio * duration, false)
  }

  const playheadPct = duration > 0 ? Math.min(100, (currentTime / duration) * 100) : 0

  return createPortal(
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-2 sm:p-4">
      <div className="w-full max-w-6xl h-[92vh] rounded-2xl bg-zinc-900 border border-zinc-700 flex flex-col overflow-hidden shadow-2xl">
        {/* Cabeçalho */}
        <div className="px-5 py-3 border-b border-zinc-800 flex items-center justify-between gap-3 shrink-0">
          <div className="min-w-0">
            <h3 className="font-semibold text-sm sm:text-base text-zinc-100 flex items-center gap-2">
              <Captions className="w-4 h-4 text-violet-400 shrink-0" />
              Editor de Legendas Pro (Sincronizado com Waveform)
            </h3>
            <p className="text-[11px] text-zinc-400 truncate">{clip.title}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-zinc-800 text-zinc-400 hover:text-zinc-100 cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Corpo Lado-a-Lado */}
        <div className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-12 overflow-hidden">
          {/* ESQUERDA: Player com Karaokê Palavra-por-Palavra + Waveform Interativa */}
          <div className="lg:col-span-5 border-b lg:border-b-0 lg:border-r border-zinc-800 bg-zinc-950/85 p-3.5 flex flex-col gap-3 overflow-y-auto">
            <div className="relative mx-auto w-full max-w-[260px] aspect-[9/16] rounded-xl overflow-hidden bg-black border border-zinc-800 shadow-lg">
              <video
                ref={videoRef}
                src={`${clip.video_url}?t=${cacheBuster}`}
                playsInline
                onTimeUpdate={handleVideoTimeUpdate}
                onLoadedMetadata={(e) => {
                  if (e.currentTarget.duration > 0) setDuration(e.currentTarget.duration)
                }}
                onPlay={() => setIsPlaying(true)}
                onPause={() => setIsPlaying(false)}
                onClick={togglePlay}
                className="w-full h-full object-contain cursor-pointer"
              />
              {/* Preview ao vivo palavra por palavra */}
              {activeSegment && activeWords.length > 0 && (
                <div
                  className={`pointer-events-none absolute inset-x-2.5 flex justify-center ${
                    subPosition === 'center' ? 'top-1/2 -translate-y-1/2' : 'bottom-7'
                  }`}
                >
                  <div
                    className={`px-2.5 py-1 rounded-lg text-center leading-snug drop-shadow-[0_2px_4px_rgba(0,0,0,0.95)] ${
                      subStyle === 'minimal'
                        ? 'bg-black/70 text-white text-xs font-semibold'
                        : 'bg-black/55 text-white text-sm font-black uppercase tracking-wide'
                    }`}
                  >
                    {subStyle === 'highlight'
                      ? activeWords.map((w, wi) => {
                          const spoken = currentTime >= Number(w.start) - 0.04 && currentTime <= Number(w.end) + 0.04
                          return (
                            <span
                              key={wi}
                              className={`inline-block mx-0.5 transition-transform ${
                                spoken ? 'text-amber-300 scale-110' : 'text-white'
                              }`}
                            >
                              {w.word}
                            </span>
                          )
                        })
                      : activeSegment.text}
                  </div>
                </div>
              )}
              {loopSegIdx !== null && (
                <div className="absolute top-2 left-2 px-2 py-0.5 rounded-full bg-amber-600/85 text-white text-[10px] font-semibold">
                  🔁 Loop fala #{loopSegIdx + 1}
                </div>
              )}
            </div>

            {/* Waveform Visual Interativa (estilo YouTube Studio) */}
            <div className="rounded-xl bg-zinc-900 border border-zinc-800 p-2.5 space-y-1.5">
              <div className="flex items-center justify-between text-[10px] text-zinc-400">
                <span>Linha do Tempo de Áudio (clique na onda para pular)</span>
                <span className="font-mono text-zinc-200">
                  {fmtTime(currentTime)} / {fmtTime(duration)}
                </span>
              </div>
              <div
                onClick={handleWaveformClick}
                className="relative h-14 rounded-lg bg-zinc-950 border border-zinc-800/90 overflow-hidden cursor-pointer select-none"
                title="Clique em qualquer ponto da onda de voz para ir direto ao segundo exato"
              >
                {/* Barras da onda de áudio */}
                <div className="absolute inset-0 flex items-center gap-[1px] px-0.5">
                  {(waveform.length > 0 ? waveform : Array.from({ length: 100 }, () => 0.15)).map((pk, idx) => (
                    <div
                      key={idx}
                      style={{ height: `${Math.max(8, Math.round(pk * 92))}%` }}
                      className="flex-1 rounded-full bg-sky-500/45"
                    />
                  ))}
                </div>
                {/* Blocos das legendas posicionados exatamente no tempo */}
                {duration > 0 &&
                  segments.map((s, idx) => {
                    const leftPct = Math.max(0, Math.min(100, (Number(s.start) / duration) * 100))
                    const wPct = Math.max(
                      0.8,
                      Math.min(100 - leftPct, ((Number(s.end) - Number(s.start)) / duration) * 100)
                    )
                    return (
                      <div
                        key={s.id || idx}
                        style={{ left: `${leftPct}%`, width: `${wPct}%` }}
                        className={`absolute bottom-0.5 h-3.5 rounded-sm border transition-colors ${
                          idx === activeIndex
                            ? 'bg-violet-500/90 border-white'
                            : 'bg-violet-600/45 border-violet-400/50'
                        }`}
                      />
                    )
                  })}
                {/* Playhead ao vivo */}
                <div
                  style={{ left: `${playheadPct}%` }}
                  className="absolute top-0 bottom-0 w-0.5 bg-amber-400 shadow-[0_0_6px_rgba(251,191,36,0.9)] pointer-events-none"
                />
              </div>

              {/* Controles de Reprodução */}
              <div className="flex flex-wrap items-center justify-between gap-1.5 pt-1">
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => seekTo(currentTime - 1.5, false)}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-[11px] text-zinc-200 cursor-pointer"
                  >
                    <RotateCcw className="w-3 h-3" />
                    -1.5s
                  </button>
                  <button
                    type="button"
                    onClick={togglePlay}
                    className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer"
                  >
                    {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                    {isPlaying ? 'Pausar' : 'Tocar'}
                  </button>
                  <button
                    type="button"
                    onClick={() => seekTo(currentTime + 1.5, false)}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-[11px] text-zinc-200 cursor-pointer"
                  >
                    +1.5s
                    <RotateCw className="w-3 h-3" />
                  </button>
                </div>
                <button
                  type="button"
                  onClick={() => setPlaybackRate((r) => (r === 1 ? 0.75 : 1))}
                  className={`px-2 py-1 rounded-lg text-[11px] font-mono border cursor-pointer ${
                    playbackRate < 1
                      ? 'bg-amber-600/25 border-amber-500/50 text-amber-200'
                      : 'bg-zinc-800 border-zinc-700 text-zinc-300'
                  }`}
                >
                  Vel. {playbackRate}x
                </button>
              </div>
            </div>

            {/* Estilo + Pausar ao digitar */}
            <div className="p-2.5 rounded-xl bg-zinc-900 border border-zinc-800 space-y-2">
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-[10px] text-zinc-400 mb-0.5">Estilo</label>
                  <select
                    value={subStyle}
                    onChange={(e) => setSubStyle(e.target.value)}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2 py-1 text-[11px]"
                  >
                    <option value="highlight">Karaokê</option>
                    <option value="classic">Clássico</option>
                    <option value="minimal">Minimal</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[10px] text-zinc-400 mb-0.5">Posição</label>
                  <select
                    value={subPosition}
                    onChange={(e) => setSubPosition(e.target.value)}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2 py-1 text-[11px]"
                  >
                    <option value="bottom">Inferior</option>
                    <option value="center">Centro</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[10px] text-zinc-400 mb-0.5">Fonte ({subFontSize})</label>
                  <input
                    type="range"
                    min={14}
                    max={28}
                    step={1}
                    value={subFontSize}
                    onChange={(e) => setSubFontSize(Number(e.target.value))}
                    className="w-full accent-violet-500 mt-1"
                  />
                </div>
              </div>
              <label className="flex items-center justify-between pt-1 text-[11px] text-zinc-300 cursor-pointer">
                <span>Pausar vídeo automaticamente enquanto digito</span>
                <input
                  type="checkbox"
                  checked={pauseOnType}
                  onChange={(e) => setPauseOnType(e.target.checked)}
                  className="accent-violet-500"
                />
              </label>
            </div>
          </div>

          {/* DIREITA: Motor Whisper Alta Precisão + Sync Global + Lista de Falas */}
          <div className="lg:col-span-7 flex flex-col min-h-0">
            {/* Barra do Motor de Transcrição */}
            <div className="p-3.5 border-b border-zinc-800 bg-zinc-900/95 space-y-2.5 shrink-0">
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={whisperModel}
                  onChange={(e) => setWhisperModel(e.target.value)}
                  disabled={transcribing}
                  className="bg-zinc-950 border border-violet-500/40 rounded-xl px-2.5 py-1.5 text-xs text-violet-100 font-medium"
                >
                  <option value="large-v3-turbo">🚀 Whisper Large-v3 Turbo (Máxima Precisão)</option>
                  <option value="medium">🎯 Whisper Medium (Alta Precisão)</option>
                  <option value="small">⚡ Whisper Small (Mais Rápido)</option>
                </select>

                <select
                  value={transcribeLang}
                  onChange={(e) => setTranscribeLang(e.target.value)}
                  disabled={transcribing}
                  className="bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-1.5 text-xs text-zinc-200"
                >
                  <option value="pt">Português (BR)</option>
                  <option value="auto">Automático</option>
                  <option value="en">Inglês</option>
                  <option value="es">Espanhol</option>
                </select>

                <button
                  type="button"
                  onClick={handleGenerateWhisper}
                  disabled={transcribing || burning}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer disabled:opacity-50 ml-auto"
                >
                  {transcribing ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Mic className="w-3.5 h-3.5" />
                  )}
                  {transcribing ? 'Transcrevendo em alta precisão...' : 'Gerar Legendas (Whisper)'}
                </button>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <input
                  type="text"
                  value={contextHint}
                  onChange={(e) => setContextHint(e.target.value)}
                  placeholder="Dica opcional de nomes/termos do vídeo (ex.: Pica-Pau, Zeca Urubu, Fortinho) — melhora muito a precisão!"
                  className="flex-1 min-w-[200px] bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-1.5 text-[11px] text-zinc-200 focus:outline-none focus:border-violet-500"
                />
                <button
                  type="button"
                  onClick={handleAddSegmentAtNow}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-xs font-semibold cursor-pointer shrink-0"
                >
                  <Plus className="w-3.5 h-3.5" />
                  + Fala ({fmtTime(currentTime)})
                </button>
              </div>

              {/* Barra de Ajuste Fino de Sincronia Global */}
              {segments.length > 0 && (
                <div className="flex flex-wrap items-center justify-between gap-2 pt-1 border-t border-zinc-800/80 text-[11px]">
                  <span className="text-zinc-400 inline-flex items-center gap-1.5">
                    <SlidersHorizontal className="w-3 h-3 text-sky-400" />
                    Deslocar TODAS as falas (ajuste global de sincronia):
                  </span>
                  <div className="flex items-center gap-1">
                    {[-0.25, -0.1, 0.1, 0.25].map((d) => (
                      <button
                        key={d}
                        type="button"
                        onClick={() => applyGlobalOffset(d)}
                        className="px-2 py-0.5 rounded-md bg-zinc-950 hover:bg-zinc-800 border border-zinc-800 font-mono text-[10px] text-zinc-200 cursor-pointer"
                      >
                        {d > 0 ? `+${d}s` : `${d}s`}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Lista Rolável de Falas */}
            <div className="flex-1 overflow-y-auto p-3.5 space-y-2">
              {segments.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-zinc-700 bg-zinc-950/60 p-8 text-center space-y-2">
                  <Mic className="w-7 h-7 text-violet-400 mx-auto" />
                  <p className="text-sm font-semibold text-zinc-200">
                    Pronto para transcrever com Whisper Large-v3 Turbo
                  </p>
                  <p className="text-xs text-zinc-400 max-w-md mx-auto">
                    Se o vídeo tiver nomes específicos (ex.: <em>Pica-Pau, Zeca Urubu</em>), coloque na caixinha de dica acima e clique em <strong>Gerar Legendas (Whisper)</strong>. Depois revise sincronizado com a onda de áudio ao lado!
                  </p>
                </div>
              ) : (
                segments.map((seg, idx) => {
                  const isActive = idx === activeIndex
                  const isLooping = idx === loopSegIdx
                  return (
                    <div
                      key={seg.id || idx}
                      ref={(el) => {
                        rowRefs.current[idx] = el
                      }}
                      className={`rounded-xl border p-2.5 space-y-2 transition-all ${
                        isActive
                          ? 'bg-violet-600/15 border-violet-500 shadow-[0_0_0_1px_rgba(139,92,246,0.45)]'
                          : 'bg-zinc-950/80 border-zinc-800 hover:border-zinc-700'
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-1.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => seekTo(seg.start, true, null)}
                            className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg text-[11px] font-semibold cursor-pointer ${
                              isActive
                                ? 'bg-violet-600 text-white'
                                : 'bg-zinc-800 hover:bg-zinc-700 text-zinc-200'
                            }`}
                            title="Tocar a partir desta fala"
                          >
                            <Play className="w-3 h-3" />
                            #{idx + 1}
                          </button>

                          <button
                            type="button"
                            onClick={() =>
                              isLooping ? setLoopSegIdx(null) : seekTo(seg.start, true, idx)
                            }
                            className={`p-1 rounded-lg border cursor-pointer ${
                              isLooping
                                ? 'bg-amber-600/30 border-amber-500 text-amber-200'
                                : 'bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                            }`}
                            title="Repetir em loop só esta fala enquanto você edita"
                          >
                            <Repeat className="w-3 h-3" />
                          </button>

                          {/* Início com ajuste fino -0.1 / +0.1 e snap */}
                          <div className="inline-flex items-center gap-0.5 bg-zinc-900 border border-zinc-800 rounded-lg px-1 py-0.5">
                            <button
                              type="button"
                              onClick={() => nudgeTime(idx, 'start', -0.1)}
                              className="px-1 text-[10px] text-zinc-400 hover:text-white cursor-pointer"
                              title="Adiantar início em 0.1s"
                            >
                              −
                            </button>
                            <input
                              type="number"
                              step="0.1"
                              min={0}
                              value={seg.start}
                              onFocus={pauseIfTyping}
                              onChange={(e) => updateSeg(idx, { start: Math.max(0, Number(e.target.value || 0)) })}
                              className="w-12 bg-transparent text-[11px] font-mono text-center text-zinc-200 focus:outline-none"
                            />
                            <button
                              type="button"
                              onClick={() => nudgeTime(idx, 'start', 0.1)}
                              className="px-1 text-[10px] text-zinc-400 hover:text-white cursor-pointer"
                              title="Atrasar início em 0.1s"
                            >
                              +
                            </button>
                            <button
                              type="button"
                              onClick={() => updateSeg(idx, { start: Number(currentTime.toFixed(2)) })}
                              className="p-0.5 text-zinc-400 hover:text-violet-300 cursor-pointer"
                              title="Definir início para o tempo atual do player"
                            >
                              <Clock className="w-3 h-3" />
                            </button>
                          </div>

                          <span className="text-zinc-600 text-xs">→</span>

                          {/* Fim com ajuste fino -0.1 / +0.1 e snap */}
                          <div className="inline-flex items-center gap-0.5 bg-zinc-900 border border-zinc-800 rounded-lg px-1 py-0.5">
                            <button
                              type="button"
                              onClick={() => nudgeTime(idx, 'end', -0.1)}
                              className="px-1 text-[10px] text-zinc-400 hover:text-white cursor-pointer"
                              title="Encurtar fim em 0.1s"
                            >
                              −
                            </button>
                            <input
                              type="number"
                              step="0.1"
                              min={0.1}
                              value={seg.end}
                              onFocus={pauseIfTyping}
                              onChange={(e) => updateSeg(idx, { end: Math.max(0.1, Number(e.target.value || 0.1)) })}
                              className="w-12 bg-transparent text-[11px] font-mono text-center text-zinc-200 focus:outline-none"
                            />
                            <button
                              type="button"
                              onClick={() => nudgeTime(idx, 'end', 0.1)}
                              className="px-1 text-[10px] text-zinc-400 hover:text-white cursor-pointer"
                              title="Estender fim em 0.1s"
                            >
                              +
                            </button>
                            <button
                              type="button"
                              onClick={() =>
                                updateSeg(idx, {
                                  end: Number(Math.max(Number(seg.start) + 0.2, currentTime).toFixed(2)),
                                })
                              }
                              className="p-0.5 text-zinc-400 hover:text-violet-300 cursor-pointer"
                              title="Definir fim para o tempo atual do player"
                            >
                              <Clock className="w-3 h-3" />
                            </button>
                          </div>
                        </div>

                        <div className="flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => handleSplitSegment(idx)}
                            className="p-1 rounded-lg bg-zinc-800/80 hover:bg-zinc-700 text-zinc-300 cursor-pointer"
                            title="Dividir fala em duas"
                          >
                            <Scissors className="w-3 h-3" />
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteSegment(idx)}
                            className="p-1 rounded-lg bg-red-950/50 hover:bg-red-900/60 text-red-300 cursor-pointer"
                            title="Remover fala"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </div>
                      </div>

                      <textarea
                        rows={2}
                        value={seg.text}
                        onFocus={pauseIfTyping}
                        onChange={(e) => {
                          pauseIfTyping()
                          updateSeg(idx, { text: e.target.value })
                        }}
                        placeholder="Digite ou corrija a fala exatamente como dita no vídeo..."
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs text-zinc-100 focus:outline-none focus:border-violet-500 resize-none"
                      />
                    </div>
                  )
                })
              )}
            </div>
          </div>
        </div>

        {/* Rodapé */}
        <div className="px-5 py-3 border-t border-zinc-800 flex flex-wrap items-center justify-between gap-2 shrink-0 bg-zinc-900">
          <div className="text-[11px] text-zinc-400">
            {segments.length} fala(s) · use <strong>🔁</strong> para ouvir em loop só 1 frase ou clique na onda de áudio
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={onClose}
              className="px-3.5 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-medium text-zinc-200 cursor-pointer"
            >
              Fechar
            </button>
            <button
              type="button"
              onClick={() => handleSave(false)}
              disabled={savingDraft || burning}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-zinc-100 text-xs font-semibold cursor-pointer disabled:opacity-40"
            >
              {savingDraft ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
              Salvar Rascunho
            </button>
            <button
              type="button"
              onClick={() => handleSave(true)}
              disabled={burning || savingDraft || segments.length === 0}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer disabled:opacity-40"
            >
              {burning ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Flame className="w-3.5 h-3.5" />}
              {burning ? 'Queimando legendas no MP4...' : 'Salvar & Queimar Legendas no Vídeo'}
            </button>
          </div>
        </div>
      </div>
    </div>,
    document.body
  )
}
