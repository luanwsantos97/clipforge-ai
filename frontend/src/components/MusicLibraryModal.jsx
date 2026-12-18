import { useEffect, useRef, useState } from 'react'
import {
  Music,
  Search,
  Play,
  Pause,
  X,
  Flame,
  ShieldCheck,
  ListMusic,
  Loader2,
  Check,
  VolumeX,
  Volume2,
  Upload,
  Sparkles,
} from 'lucide-react'
import { api } from '../api/client'

function formatSec(sec) {
  const s = Number(sec || 0)
  if (!s) return ''
  const m = Math.floor(s / 60)
  const r = Math.floor(s % 60)
  return `${m}:${String(r).padStart(2, '0')}`
}

export default function MusicLibraryModal({
  open,
  onClose,
  onSelectTrack,
  initialReplaceOriginal = true,
  currentTrack = '',
  notify,
}) {
  const [tab, setTab] = useState('trending') // trending | royalty_free | my_tracks
  const [mood, setMood] = useState('virais')
  const [query, setQuery] = useState('')
  const [moods, setMoods] = useState([])
  const [items, setItems] = useState([])
  const [warnings, setWarnings] = useState([])
  const [loading, setLoading] = useState(false)
  const [importingId, setImportingId] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [replaceOriginal, setReplaceOriginal] = useState(initialReplaceOriginal)

  // Player inline (1 faixa por vez, estilo Instagram Reels)
  const audioRef = useRef(null)
  const [playingId, setPlayingId] = useState(null)
  const [loadingAudioId, setLoadingAudioId] = useState(null)
  const [playingItem, setPlayingItem] = useState(null)
  const [currentTimeSec, setCurrentTimeSec] = useState(0)
  const [durationSec, setDurationSec] = useState(0)
  const [progress, setProgress] = useState(0)

  const stopPlayback = () => {
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
    }
    setPlayingId(null)
    setLoadingAudioId(null)
    setPlayingItem(null)
    setCurrentTimeSec(0)
    setDurationSec(0)
    setProgress(0)
  }

  useEffect(() => {
    if (!open) {
      stopPlayback()
      return
    }
    setReplaceOriginal(initialReplaceOriginal)
  }, [open, initialReplaceOriginal])

  const fetchCatalog = async (opts = {}) => {
    const effTab = opts.tab ?? tab
    const effMood = opts.mood ?? mood
    const effQ = opts.q !== undefined ? opts.q : query
    setLoading(true)
    setWarnings([])
    stopPlayback()
    try {
      const res = await api.searchMusicCatalog({
        tab: effTab,
        mood: effMood,
        q: effQ,
        limit: 25,
      })
      setItems(res.items || [])
      if (Array.isArray(res.moods) && res.moods.length > 0) {
        setMoods(res.moods)
      }
      setWarnings(res.warnings || [])
    } catch (err) {
      setWarnings([err.message || 'Erro ao carregar biblioteca de músicas.'])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (open) {
      fetchCatalog({ tab, mood, q: query })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, tab, mood])

  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause()
      }
    }
  }, [])

  if (!open) return null

  const togglePlay = (item) => {
    if (!item.preview_url) {
      notify?.('Esta faixa não possui prévia disponível.', 'info')
      return
    }
    const el = audioRef.current
    if (!el) return
    if (playingId === item.id) {
      el.pause()
      setPlayingId(null)
      setLoadingAudioId(null)
      return
    }
    setLoadingAudioId(item.id)
    setPlayingItem(item)
    setProgress(0)
    setCurrentTimeSec(0)
    el.src = item.preview_url
    el.load()
    el.play()
      .then(() => {
        setPlayingId(item.id)
        setLoadingAudioId(null)
      })
      .catch(() => {
        notify?.('Não foi possível reproduzir esta prévia. Tente outra faixa.', 'error')
        setPlayingId(null)
        setLoadingAudioId(null)
      })
  }

  const handleUseTrack = async (item) => {
    stopPlayback()
    // Faixas locais ou synth já existem prontas
    if (item.source === 'local' || item.source === 'synth') {
      const audioName = item.artist && item.source !== 'local'
        ? `${item.title} · ${item.artist}`
        : item.title
      onSelectTrack?.({
        track: item.track_value || item.id,
        audioName,
        coverUrl: item.cover_url || '',
        replaceOriginal,
        volume: replaceOriginal ? 0.92 : 0.38,
        source: item.source,
      })
      onClose?.()
      return
    }

    // Faixas externas (Deezer / Openverse): importa como MP3 para data/audio_tracks/
    setImportingId(item.id)
    try {
      const res = await api.importCatalogMusic({
        url: item.raw_url || item.preview_url,
        title: item.title,
        artist: item.artist,
        source: item.source,
      })
      onSelectTrack?.({
        track: res.filename,
        audioName: res.audio_name || `${item.title} · ${item.artist}`,
        coverUrl: item.cover_url || '',
        replaceOriginal,
        volume: replaceOriginal ? 0.92 : 0.38,
        source: item.source,
        tracks: res.tracks,
      })
      notify?.(
        `Música "${item.title}" aplicada${replaceOriginal ? ' (substituindo áudio original)' : ''}!`
      )
      onClose?.()
    } catch (err) {
      notify?.(err.message || 'Falha ao importar faixa.', 'error')
    } finally {
      setImportingId(null)
    }
  }

  const handleUploadFile = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    try {
      const res = await api.uploadAudioTrack(file)
      const cleanName = (res.filename || file.name).replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ').trim()
      notify?.(`"${res.filename}" enviada e aplicada!`)
      onSelectTrack?.({
        track: res.filename,
        audioName: cleanName,
        coverUrl: '',
        replaceOriginal,
        volume: replaceOriginal ? 0.92 : 0.38,
        source: 'local',
        tracks: res.tracks,
      })
      onClose?.()
    } catch (err) {
      notify?.(err.message, 'error')
    } finally {
      setUploading(false)
      e.target.value = ''
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-3 sm:p-5"
      onClick={onClose}
    >
      <audio
        ref={audioRef}
        onTimeUpdate={(e) => {
          const el = e.currentTarget
          if (el.duration && isFinite(el.duration)) {
            setCurrentTimeSec(el.currentTime)
            setDurationSec(el.duration)
            setProgress((el.currentTime / el.duration) * 100)
          }
        }}
        onEnded={() => {
          setPlayingId(null)
          setProgress(0)
          setCurrentTimeSec(0)
        }}
      />

      <div
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-2xl max-h-[88vh] flex flex-col rounded-3xl bg-zinc-950 border border-zinc-800 shadow-2xl overflow-hidden"
      >
        {/* Header estilo Instagram Reels Audio */}
        <div className="px-5 py-4 bg-gradient-to-r from-fuchsia-950/60 via-zinc-950 to-violet-950/60 border-b border-zinc-800/80 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-fuchsia-500 via-pink-500 to-amber-400 flex items-center justify-center text-white shadow-lg shrink-0">
              <Music className="w-5 h-5" />
            </div>
            <div className="min-w-0">
              <h3 className="text-sm sm:text-base font-bold text-white truncate">
                Biblioteca de Músicas &amp; Áudios em Alta
              </h3>
              <p className="text-[11px] text-zinc-400 truncate">
                Ouça a prévia e escolha o som perfeito para substituir ou acompanhar o áudio do vídeo
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-xl bg-zinc-900 hover:bg-zinc-800 text-zinc-400 hover:text-white cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Busca + Abas */}
        <div className="p-4 space-y-3 border-b border-zinc-800/80 bg-zinc-950/90">
          <form
            onSubmit={(e) => {
              e.preventDefault()
              fetchCatalog({ q: query })
            }}
            className="flex gap-2"
          >
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-zinc-500 absolute left-3.5 top-2.5" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Buscar música, artista, louvor, phonk, lo-fi, funk, sertanejo..."
                className="w-full bg-zinc-900 border border-zinc-800 focus:border-fuchsia-500 focus:outline-none rounded-xl pl-10 pr-3 py-2 text-xs sm:text-sm text-zinc-100"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 rounded-xl bg-gradient-to-r from-fuchsia-600 to-violet-600 hover:from-fuchsia-500 hover:to-violet-500 text-white text-xs font-semibold cursor-pointer shrink-0"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Buscar'}
            </button>
          </form>

          {/* 3 Abas principais */}
          <div className="grid grid-cols-3 gap-1.5 p-1 rounded-xl bg-zinc-900 border border-zinc-800">
            <button
              type="button"
              onClick={() => setTab('trending')}
              className={`inline-flex items-center justify-center gap-1.5 py-2 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                tab === 'trending'
                  ? 'bg-gradient-to-r from-fuchsia-600 to-pink-600 text-white shadow-sm'
                  : 'text-zinc-400 hover:text-zinc-200'
              }`}
            >
              <Flame className="w-3.5 h-3.5" />
              Em Alta Agora
            </button>
            <button
              type="button"
              onClick={() => setTab('royalty_free')}
              className={`inline-flex items-center justify-center gap-1.5 py-2 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                tab === 'royalty_free'
                  ? 'bg-emerald-600 text-white shadow-sm'
                  : 'text-zinc-400 hover:text-zinc-200'
              }`}
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              Sem Copyright
            </button>
            <button
              type="button"
              onClick={() => setTab('my_tracks')}
              className={`inline-flex items-center justify-center gap-1.5 py-2 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                tab === 'my_tracks'
                  ? 'bg-violet-600 text-white shadow-sm'
                  : 'text-zinc-400 hover:text-zinc-200'
              }`}
            >
              <ListMusic className="w-3.5 h-3.5" />
              Minhas Músicas
            </button>
          </div>

          {/* Pills de Vibe / Estilo (quando em Em Alta ou Sem Copyright) */}
          {tab !== 'my_tracks' && moods.length > 0 && (
            <div className="flex gap-1.5 overflow-x-auto pb-1 scrollbar-thin">
              {moods.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => {
                    setMood(m.id)
                    setQuery('')
                  }}
                  className={`px-2.5 py-1 rounded-full text-[11px] font-semibold whitespace-nowrap border transition-all cursor-pointer ${
                    mood === m.id && !query.trim()
                      ? 'bg-fuchsia-500/20 border-fuchsia-400 text-fuchsia-200'
                      : 'bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Lista de Faixas */}
        <div className="flex-1 overflow-y-auto p-3 sm:p-4 space-y-2">
          {warnings.length > 0 && (
            <div className="p-2.5 rounded-xl bg-amber-950/50 border border-amber-700/40 text-[11px] text-amber-200">
              {warnings.join(' · ')}
            </div>
          )}

          {loading ? (
            <div className="py-14 flex flex-col items-center justify-center gap-2 text-zinc-400 text-xs">
              <Loader2 className="w-6 h-6 animate-spin text-fuchsia-400" />
              Buscando músicas em alta...
            </div>
          ) : items.length === 0 ? (
            <div className="py-12 text-center text-xs text-zinc-500 space-y-2">
              <Music className="w-8 h-8 mx-auto text-zinc-700" />
              <div>Nenhuma faixa encontrada para essa busca.</div>
            </div>
          ) : (
            items.map((item) => {
              const isPlaying = playingId === item.id
              const isImporting = importingId === item.id
              const isSelected =
                currentTrack &&
                (currentTrack === item.track_value || currentTrack === item.id)

              return (
                <div
                  key={item.id}
                  className={`relative rounded-2xl border p-2.5 transition-all overflow-hidden ${
                    isPlaying
                      ? 'bg-fuchsia-950/30 border-fuchsia-500/60'
                      : isSelected
                      ? 'bg-violet-950/30 border-violet-500/50'
                      : 'bg-zinc-900/60 border-zinc-800/90 hover:border-zinc-700'
                  }`}
                >
                  <div className="flex items-center gap-3">
                    {/* Capa + Botão Play/Pause estilo Instagram */}
                    <button
                      type="button"
                      onClick={() => togglePlay(item)}
                      className={`relative w-12 h-12 rounded-xl overflow-hidden shrink-0 flex items-center justify-center cursor-pointer group ${
                        item.cover_url
                          ? 'bg-zinc-900'
                          : item.source === 'synth'
                          ? 'bg-gradient-to-br from-emerald-600/40 to-teal-700/40 border border-emerald-500/30'
                          : 'bg-gradient-to-br from-fuchsia-600/40 to-violet-700/40 border border-fuchsia-500/30'
                      }`}
                      title={isPlaying ? 'Pausar prévia' : 'Ouvir prévia'}
                    >
                      {item.cover_url ? (
                        <img
                          src={item.cover_url}
                          alt=""
                          referrerPolicy="no-referrer"
                          className="w-full h-full object-cover"
                        />
                      ) : item.source === 'synth' ? (
                        <Sparkles className="w-5 h-5 text-emerald-300" />
                      ) : (
                        <Music className="w-5 h-5 text-fuchsia-300" />
                      )}
                      <div
                        className={`absolute inset-0 flex items-center justify-center transition-all ${
                          isPlaying
                            ? 'bg-black/55 text-fuchsia-300'
                            : 'bg-black/35 opacity-85 group-hover:bg-black/55 text-white'
                        }`}
                      >
                        {isPlaying ? (
                          <Pause className="w-5 h-5 fill-current" />
                        ) : (
                          <Play className="w-5 h-5 fill-current ml-0.5" />
                        )}
                      </div>
                    </button>

                    {/* Info da Faixa */}
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-1.5">
                        {tab === 'trending' && !query.trim() && item.rank <= 10 && (
                          <span className="text-[10px] font-bold text-amber-400 shrink-0">
                            #{item.rank}
                          </span>
                        )}
                        <div className="text-xs sm:text-sm font-semibold text-zinc-100 truncate">
                          {item.title}
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5 mt-0.5 text-[11px] text-zinc-400">
                        <span className="truncate max-w-[180px]">{item.artist}</span>
                        {item.duration_sec > 0 && (
                          <span className="font-mono text-zinc-500">
                            · {formatSec(item.duration_sec)}
                          </span>
                        )}
                        <span
                          className={`px-1.5 py-0.2 rounded-md text-[10px] font-semibold ${
                            item.license_type === 'royalty_free'
                              ? 'bg-emerald-950/80 text-emerald-300 border border-emerald-700/40'
                              : item.license_type === 'local'
                              ? 'bg-violet-950/80 text-violet-300 border border-violet-700/40'
                              : 'bg-fuchsia-950/80 text-fuchsia-300 border border-fuchsia-700/40'
                          }`}
                        >
                          {item.license_label}
                        </span>
                      </div>
                    </div>

                    {/* Botões explícitos: Ouvir Prévia + Usar Áudio */}
                    <div className="flex items-center gap-1.5 shrink-0">
                      <button
                        type="button"
                        onClick={() => togglePlay(item)}
                        disabled={!item.preview_url || loadingAudioId === item.id}
                        title={isPlaying ? 'Pausar prévia' : 'Ouvir prévia antes de adicionar'}
                        className={`inline-flex items-center gap-1 px-2.5 py-2 rounded-xl text-xs font-semibold border cursor-pointer transition-all ${
                          isPlaying
                            ? 'bg-fuchsia-600 border-fuchsia-400 text-white'
                            : 'bg-zinc-900 hover:bg-zinc-800 border-zinc-700 text-fuchsia-200'
                        }`}
                      >
                        {loadingAudioId === item.id ? (
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        ) : isPlaying ? (
                          <Pause className="w-3.5 h-3.5 fill-current" />
                        ) : (
                          <Play className="w-3.5 h-3.5 fill-current" />
                        )}
                        <span className="hidden sm:inline">{isPlaying ? 'Pausar' : 'Ouvir'}</span>
                      </button>

                      <button
                        type="button"
                        disabled={Boolean(importingId)}
                        onClick={() => handleUseTrack(item)}
                        className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold cursor-pointer transition-all ${
                          isSelected
                            ? 'bg-emerald-600 text-white'
                            : 'bg-zinc-100 hover:bg-white text-zinc-950'
                        }`}
                      >
                        {isImporting ? (
                          <>
                            <Loader2 className="w-3.5 h-3.5 animate-spin" />
                            Baixando...
                          </>
                        ) : isSelected ? (
                          <>
                            <Check className="w-3.5 h-3.5" />
                            Em uso
                          </>
                        ) : (
                          <>
                            <Check className="w-3.5 h-3.5" />
                            Usar
                          </>
                        )}
                      </button>
                    </div>
                  </div>

                  {/* Barra de progresso ao vivo enquanto toca */}
                  {isPlaying && (
                    <div className="mt-2 h-1 w-full rounded-full bg-zinc-800 overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-fuchsia-500 to-amber-400 transition-all duration-150"
                        style={{ width: `${Math.min(100, progress)}%` }}
                      />
                    </div>
                  )}
                </div>
              )
            })
          )}
        </div>

        {/* Mini-player fixo quando alguma faixa estiver tocando */}
        {playingItem && (
          <div className="px-4 py-2.5 bg-fuchsia-950/40 border-t border-fuchsia-500/30 flex items-center gap-3">
            <button
              type="button"
              onClick={() => togglePlay(playingItem)}
              className="w-8 h-8 rounded-full bg-fuchsia-600 hover:bg-fuchsia-500 text-white flex items-center justify-center shrink-0 cursor-pointer"
            >
              {playingId === playingItem.id ? (
                <Pause className="w-4 h-4 fill-current" />
              ) : (
                <Play className="w-4 h-4 fill-current ml-0.5" />
              )}
            </button>
            <div className="min-w-0 flex-1 space-y-1">
              <div className="flex items-center justify-between gap-2 text-[11px]">
                <span className="font-semibold text-white truncate">
                  {playingItem.title} · <span className="text-fuchsia-300 font-normal">{playingItem.artist}</span>
                </span>
                <span className="font-mono text-zinc-400 shrink-0">
                  {formatSec(currentTimeSec) || '0:00'} / {formatSec(durationSec || playingItem.duration_sec) || '0:30'}
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={durationSec || 30}
                step={0.2}
                value={currentTimeSec}
                onChange={(e) => {
                  const t = Number(e.target.value)
                  if (audioRef.current) audioRef.current.currentTime = t
                  setCurrentTimeSec(t)
                }}
                className="w-full h-1 accent-fuchsia-400 cursor-pointer"
              />
            </div>
          </div>
        )}

        {/* Rodapé com opção Substituir Áudio Original + Upload MP3 */}
        <div className="px-4 py-3 bg-zinc-900/90 border-t border-zinc-800 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="inline-flex items-center gap-2 text-xs text-zinc-100 font-semibold cursor-pointer">
              <input
                type="checkbox"
                checked={replaceOriginal}
                onChange={(e) => setReplaceOriginal(e.target.checked)}
                className="w-4 h-4 accent-fuchsia-500"
              />
              {replaceOriginal ? (
                <VolumeX className="w-3.5 h-3.5 text-fuchsia-400" />
              ) : (
                <Volume2 className="w-3.5 h-3.5 text-zinc-400" />
              )}
              Substituir áudio original do vídeo (em vez de misturar)
            </label>

            <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-[11px] font-semibold cursor-pointer">
              {uploading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Upload className="w-3.5 h-3.5" />}
              Subir MP3 do PC
              <input
                type="file"
                accept=".mp3,.wav,.m4a,.ogg,.aac"
                onChange={handleUploadFile}
                className="hidden"
              />
            </label>
          </div>
          <p className="text-[10px] text-zinc-500 leading-relaxed">
            <strong>Em Alta Agora</strong> baixa prévias oficiais de 30s com loop suave automático para vídeos maiores. Para páginas monetizadas sem risco de direitos autorais, prefira a aba <strong>Sem Copyright</strong>.
          </p>
        </div>
      </div>
    </div>
  )
}
