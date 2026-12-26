import { useEffect, useMemo, useRef, useState } from 'react'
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
} from 'lucide-react'
import { api } from '../api/client'

function fmtTime(sec) {
  const s = Math.max(0, Number(sec || 0))
  const m = Math.floor(s / 60)
  const rem = s % 60
  return `${String(m).padStart(2, '0')}:${rem < 10 ? '0' : ''}${rem.toFixed(1)}`
}

export default function SubtitleEditorModal({
  clip,
  cacheBuster,
  onClose,
  onClipUpdated,
  notify,
}) {
  const videoRef = useRef(null)
  const [segments, setSegments] = useState(() =>
    (clip?.segments || []).map((s, idx) => ({
      id: s.id || idx + 1,
      start: Number(s.start || 0),
      end: Number(s.end || Math.max(0.5, Number(s.start || 0) + 1.5)),
      text: String(s.text || ''),
      words: s.words || null,
    }))
  )
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(Number(clip?.duration || 10))
  const [isPlaying, setIsPlaying] = useState(false)
  const [playbackRate, setPlaybackRate] = useState(1)
  const [pauseOnType, setPauseOnType] = useState(true)

  const [transcribeLang, setTranscribeLang] = useState('pt')
  const [transcribing, setTranscribing] = useState(false)
  const [savingDraft, setSavingDraft] = useState(false)
  const [burning, setBurning] = useState(false)

  // Estilo rápido das legendas queimadas
  const [subStyle, setSubStyle] = useState(clip?.studio?.subtitle_style || 'highlight')
  const [subPosition, setSubPosition] = useState(clip?.studio?.subtitle_position || 'bottom')
  const [subFontSize, setSubFontSize] = useState(Number(clip?.studio?.subtitle_font_size || 18))

  useEffect(() => {
    const v = videoRef.current
    if (!v) return
    v.playbackRate = playbackRate
  }, [playbackRate])

  const activeIndex = useMemo(() => {
    return segments.findIndex(
      (s) => currentTime >= Number(s.start) - 0.05 && currentTime <= Number(s.end) + 0.05
    )
  }, [segments, currentTime])

  const activeSegment = activeIndex >= 0 ? segments[activeIndex] : null

  const togglePlay = () => {
    const v = videoRef.current
    if (!v) return
    if (v.paused) {
      v.play().catch(() => {})
    } else {
      v.pause()
    }
  }

  const seekTo = (t, autoPlay = false) => {
    const v = videoRef.current
    if (!v) return
    const clamped = Math.max(0, Math.min(duration || 9999, Number(t || 0)))
    v.currentTime = clamped
    setCurrentTime(clamped)
    if (autoPlay) {
      v.play().catch(() => {})
    }
  }

  const pauseIfTyping = () => {
    if (!pauseOnType) return
    const v = videoRef.current
    if (v && !v.paused) {
      v.pause()
    }
  }

  const updateSeg = (idx, patch) => {
    setSegments((prev) =>
      prev.map((item, i) => {
        if (i !== idx) return item
        const next = { ...item, ...patch }
        // Se texto ou tempo mudou, limpa words antigas para re-sincronizar proporcionalmente
        if ('text' in patch || 'start' in patch || 'end' in patch) {
          next.words = null
        }
        return next
      })
    )
  }

  const handleAddSegmentAtNow = () => {
    pauseIfTyping()
    const st = Number(currentTime.toFixed(2))
    const en = Number(Math.min(Math.max(duration || st + 2.5, st + 0.5), st + 2.5).toFixed(2))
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
    const firstTxt = words.slice(0, half).join(' ')
    const secondTxt = words.slice(half).join(' ')
    const first = { ...seg, end: Math.max(Number(seg.start) + 0.2, midTime), text: firstTxt, words: null }
    const second = {
      id: Date.now(),
      start: Math.max(Number(seg.start) + 0.2, midTime),
      end: Math.max(midTime + 0.3, Number(seg.end)),
      text: secondTxt,
      words: null,
    }
    setSegments((prev) => [...prev.slice(0, idx), first, second, ...prev.slice(idx + 1)])
  }

  const handleDeleteSegment = (idx) => {
    setSegments((prev) => prev.filter((_, i) => i !== idx))
  }

  const handleGenerateWhisper = async () => {
    setTranscribing(true)
    try {
      const res = await api.transcribeClip(clip.id, {
        language: transcribeLang === 'auto' ? null : transcribeLang,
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
        `${segs.length} fala(s) detectada(s)! Revise o texto e o tempo sincronizado com o vídeo e clique em "Salvar & Queimar Legendas".`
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
          ? 'Legendas revisadas e queimadas no vídeo com sucesso!'
          : 'Rascunho das legendas salvo! Clique em "Queimar Legendas" quando terminar a revisão.'
      )
      if (burnNow) onClose()
    } catch (err) {
      notify(err.message || 'Falha ao salvar legendas.', 'error')
    } finally {
      setBurning(false)
      setSavingDraft(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-3 sm:p-5">
      <div className="w-full max-w-6xl h-[90vh] rounded-2xl bg-zinc-900 border border-zinc-700 flex flex-col overflow-hidden shadow-2xl">
        {/* Cabeçalho */}
        <div className="px-5 py-3.5 border-b border-zinc-800 flex items-center justify-between gap-3 shrink-0">
          <div className="min-w-0">
            <h3 className="font-semibold text-base text-zinc-100 flex items-center gap-2">
              <Captions className="w-4 h-4 text-violet-400 shrink-0" />
              Editor de Legendas Sincronizado (estilo YouTube Studio)
            </h3>
            <p className="text-xs text-zinc-400 truncate mt-0.5">{clip.title}</p>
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
          {/* Coluna Esquerda: Player Sincronizado + Preview ao Vivo */}
          <div className="lg:col-span-5 border-b lg:border-b-0 lg:border-r border-zinc-800 bg-zinc-950/80 p-4 flex flex-col gap-3 overflow-y-auto">
            <div className="relative mx-auto w-full max-w-[280px] aspect-[9/16] rounded-xl overflow-hidden bg-black border border-zinc-800 shadow-lg">
              <video
                ref={videoRef}
                src={`${clip.video_url}?t=${cacheBuster}`}
                playsInline
                onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
                onLoadedMetadata={(e) => setDuration(e.currentTarget.duration || Number(clip.duration || 10))}
                onPlay={() => setIsPlaying(true)}
                onPause={() => setIsPlaying(false)}
                onClick={togglePlay}
                className="w-full h-full object-contain cursor-pointer"
              />
              {activeSegment && activeSegment.text.trim() && (
                <div
                  className={`pointer-events-none absolute inset-x-3 flex justify-center ${
                    subPosition === 'center' ? 'top-1/2 -translate-y-1/2' : 'bottom-8'
                  }`}
                >
                  <span
                    className={`px-2.5 py-1 rounded-lg text-center font-extrabold leading-snug drop-shadow-[0_2px_4px_rgba(0,0,0,0.95)] ${
                      subStyle === 'minimal'
                        ? 'bg-black/65 text-white text-xs font-semibold'
                        : 'bg-black/50 text-amber-300 text-sm uppercase tracking-wide'
                    }`}
                  >
                    {activeSegment.text}
                  </span>
                </div>
              )}
            </div>

            {/* Controles de Reprodução */}
            <div className="space-y-2">
              <input
                type="range"
                min={0}
                max={Math.max(0.5, duration)}
                step={0.05}
                value={currentTime}
                onChange={(e) => seekTo(Number(e.target.value), false)}
                className="w-full accent-violet-500"
              />
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-mono text-zinc-300">
                  {fmtTime(currentTime)} / {fmtTime(duration)}
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => seekTo(currentTime - 2, false)}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-[11px] text-zinc-200 cursor-pointer"
                    title="Voltar 2 segundos"
                  >
                    <RotateCcw className="w-3 h-3" />
                    -2s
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
                    onClick={() => seekTo(currentTime + 2, false)}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-[11px] text-zinc-200 cursor-pointer"
                    title="Avançar 2 segundos"
                  >
                    +2s
                    <RotateCw className="w-3 h-3" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setPlaybackRate((r) => (r === 1 ? 0.75 : 1))}
                    className={`px-2 py-1 rounded-lg text-[11px] font-mono border cursor-pointer ${
                      playbackRate < 1
                        ? 'bg-amber-600/25 border-amber-500/50 text-amber-200'
                        : 'bg-zinc-800 border-zinc-700 text-zinc-300'
                    }`}
                    title="Alternar velocidade para revisar falas rápidas"
                  >
                    {playbackRate}x
                  </button>
                </div>
              </div>

              <label className="flex items-center justify-between p-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-xs text-zinc-300 cursor-pointer">
                <span>Pausar vídeo automaticamente enquanto digito</span>
                <input
                  type="checkbox"
                  checked={pauseOnType}
                  onChange={(e) => setPauseOnType(e.target.checked)}
                  className="accent-violet-500"
                />
              </label>

              {/* Estilo da Legenda Queimada */}
              <div className="p-2.5 rounded-xl bg-zinc-900 border border-zinc-800 grid grid-cols-3 gap-2">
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
            </div>
          </div>

          {/* Coluna Direita: Lista Sincronizada de Falas */}
          <div className="lg:col-span-7 flex flex-col min-h-0">
            {/* Barra de Ferramentas Whisper + Adicionar */}
            <div className="p-3.5 border-b border-zinc-800 bg-zinc-900/90 flex flex-wrap items-center justify-between gap-2 shrink-0">
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={transcribeLang}
                  onChange={(e) => setTranscribeLang(e.target.value)}
                  disabled={transcribing}
                  className="bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-1.5 text-xs text-zinc-200"
                >
                  <option value="pt">Português (BR)</option>
                  <option value="auto">Idioma: Automático</option>
                  <option value="en">Inglês</option>
                  <option value="es">Espanhol</option>
                </select>
                <button
                  type="button"
                  onClick={handleGenerateWhisper}
                  disabled={transcribing || burning}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
                >
                  {transcribing ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Mic className="w-3.5 h-3.5" />
                  )}
                  {transcribing ? 'Lendo áudio...' : 'Gerar Legendas (Whisper)'}
                </button>
              </div>

              <button
                type="button"
                onClick={handleAddSegmentAtNow}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-xs font-semibold cursor-pointer"
                title="Inserir nova legenda no segundo atual do vídeo"
              >
                <Plus className="w-3.5 h-3.5" />
                Adicionar Fala ({fmtTime(currentTime)})
              </button>
            </div>

            {/* Lista Rolável de Segmentos */}
            <div className="flex-1 overflow-y-auto p-4 space-y-2.5">
              {segments.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-zinc-700 bg-zinc-950/60 p-8 text-center space-y-2">
                  <Mic className="w-7 h-7 text-violet-400 mx-auto" />
                  <p className="text-sm font-semibold text-zinc-200">
                    Nenhuma legenda gerada ainda para este vídeo
                  </p>
                  <p className="text-xs text-zinc-400 max-w-md mx-auto">
                    Clique em <strong>Gerar Legendas (Whisper)</strong> acima para o motor ler o áudio automaticamente — depois revise cada fala sincronizada com o vídeo ao lado ou adicione falas manualmente.
                  </p>
                </div>
              ) : (
                segments.map((seg, idx) => {
                  const isActive = idx === activeIndex
                  return (
                    <div
                      key={seg.id || idx}
                      className={`rounded-xl border p-3 space-y-2 transition-all ${
                        isActive
                          ? 'bg-violet-600/15 border-violet-500 shadow-[0_0_0_1px_rgba(139,92,246,0.4)]'
                          : 'bg-zinc-950/80 border-zinc-800 hover:border-zinc-700'
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => seekTo(seg.start, true)}
                            className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg text-[11px] font-semibold cursor-pointer ${
                              isActive
                                ? 'bg-violet-600 text-white'
                                : 'bg-zinc-800 hover:bg-zinc-700 text-zinc-200'
                            }`}
                            title="Tocar vídeo a partir desta fala"
                          >
                            <Play className="w-3 h-3" />
                            #{idx + 1}
                          </button>

                          {/* Início */}
                          <div className="inline-flex items-center gap-1 bg-zinc-900 border border-zinc-800 rounded-lg px-1.5 py-0.5">
                            <span className="text-[10px] text-zinc-500">Início</span>
                            <input
                              type="number"
                              step="0.1"
                              min={0}
                              value={seg.start}
                              onFocus={pauseIfTyping}
                              onChange={(e) => updateSeg(idx, { start: Math.max(0, Number(e.target.value || 0)) })}
                              className="w-14 bg-transparent text-[11px] font-mono text-zinc-200 focus:outline-none"
                            />
                            <button
                              type="button"
                              onClick={() => updateSeg(idx, { start: Number(currentTime.toFixed(2)) })}
                              className="p-0.5 text-zinc-400 hover:text-violet-300 cursor-pointer"
                              title="Usar tempo atual do vídeo como início"
                            >
                              <Clock className="w-3 h-3" />
                            </button>
                          </div>

                          <span className="text-zinc-600 text-xs">→</span>

                          {/* Fim */}
                          <div className="inline-flex items-center gap-1 bg-zinc-900 border border-zinc-800 rounded-lg px-1.5 py-0.5">
                            <span className="text-[10px] text-zinc-500">Fim</span>
                            <input
                              type="number"
                              step="0.1"
                              min={0.1}
                              value={seg.end}
                              onFocus={pauseIfTyping}
                              onChange={(e) => updateSeg(idx, { end: Math.max(0.1, Number(e.target.value || 0.1)) })}
                              className="w-14 bg-transparent text-[11px] font-mono text-zinc-200 focus:outline-none"
                            />
                            <button
                              type="button"
                              onClick={() =>
                                updateSeg(idx, {
                                  end: Number(Math.max(Number(seg.start) + 0.2, currentTime).toFixed(2)),
                                })
                              }
                              className="p-0.5 text-zinc-400 hover:text-violet-300 cursor-pointer"
                              title="Usar tempo atual do vídeo como fim"
                            >
                              <Clock className="w-3 h-3" />
                            </button>
                          </div>
                        </div>

                        <div className="flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => handleSplitSegment(idx)}
                            className="p-1.5 rounded-lg bg-zinc-800/80 hover:bg-zinc-700 text-zinc-300 cursor-pointer"
                            title="Dividir esta fala em duas"
                          >
                            <Scissors className="w-3 h-3" />
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteSegment(idx)}
                            className="p-1.5 rounded-lg bg-red-950/50 hover:bg-red-900/60 text-red-300 cursor-pointer"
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
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-3 py-1.5 text-xs text-zinc-100 focus:outline-none focus:border-violet-500 resize-none"
                      />
                    </div>
                  )
                })
              )}
            </div>
          </div>
        </div>

        {/* Rodapé */}
        <div className="px-5 py-3.5 border-t border-zinc-800 flex flex-wrap items-center justify-between gap-2 shrink-0 bg-zinc-900">
          <div className="text-[11px] text-zinc-400">
            {segments.length} fala(s) na linha do tempo · clique em <strong>▶</strong> em qualquer fala para conferir o áudio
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
    </div>
  )
}
