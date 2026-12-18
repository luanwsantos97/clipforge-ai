import { useEffect, useMemo, useState } from 'react'
import {
  Download,
  ClipboardPaste,
  Loader2,
  CheckCircle2,
  AlertCircle,
  Film,
  CalendarClock,
  Sliders,
  Trash2,
  ShieldCheck,
  VolumeX,
  LayoutTemplate,
  Link2,
  ExternalLink,
} from 'lucide-react'
import { api } from '../api/client'
import PageGuideBanner from '../components/PageGuideBanner'

const PLATFORM_STYLES = {
  tiktok: { label: 'TikTok', cls: 'bg-fuchsia-600/25 border-fuchsia-500/50 text-fuchsia-200' },
  youtube: { label: 'YouTube', cls: 'bg-red-600/25 border-red-500/50 text-red-200' },
  instagram: { label: 'Instagram', cls: 'bg-pink-600/25 border-pink-500/50 text-pink-200' },
  facebook: { label: 'Facebook', cls: 'bg-blue-600/25 border-blue-500/50 text-blue-200' },
  other: { label: 'Vídeo Web', cls: 'bg-zinc-800 border-zinc-700 text-zinc-300' },
}

function detectPlatformLocal(url) {
  const low = (url || '').toLowerCase()
  if (low.includes('tiktok.com') || low.includes('vm.tiktok')) return 'tiktok'
  if (low.includes('instagram.com') || low.includes('instagr.am')) return 'instagram'
  if (low.includes('facebook.com') || low.includes('fb.watch') || low.includes('fb.com')) return 'facebook'
  if (low.includes('youtube.com') || low.includes('youtu.be')) return 'youtube'
  return 'other'
}

export default function DownloaderPage({
  activeProfile,
  notify,
  onGoGallery,
  onGoStudio,
  onScheduleClip,
}) {
  const [urlsText, setUrlsText] = useState('')
  const [customTitle, setCustomTitle] = useState('')
  const [quality, setQuality] = useState('best')
  const [stripMetadata, setStripMetadata] = useState(true)
  const [muteAudio, setMuteAudio] = useState(false)
  const [applyPageTemplate, setApplyPageTemplate] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [queue, setQueue] = useState({ running: false, items: [], total: 0, done: 0, errors: 0 })

  const parsedUrls = useMemo(() => {
    return urlsText
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => l.startsWith('http://') || l.startsWith('https://'))
  }, [urlsText])

  const fetchStatus = async () => {
    try {
      const st = await api.getDownloaderStatus()
      setQueue(st)
    } catch {
      // ignora erro temporário de polling
    }
  }

  useEffect(() => {
    fetchStatus()
  }, [])

  useEffect(() => {
    const hasActive = queue.running || queue.items.some((x) => x.status === 'pending' || x.status === 'downloading')
    if (!hasActive) return
    const id = setInterval(fetchStatus, 1100)
    return () => clearInterval(id)
  }, [queue.running, queue.items])

  const handlePaste = async () => {
    try {
      const txt = await navigator.clipboard.readText()
      if (!txt?.trim()) {
        notify('A área de transferência está vazia.', 'error')
        return
      }
      setUrlsText((prev) => (prev.trim() ? `${prev.trim()}\n${txt.trim()}` : txt.trim()))
      notify('Link colado!')
    } catch {
      notify('Use Ctrl+V na caixa de links para colar.', 'info')
    }
  }

  const handleStart = async () => {
    if (parsedUrls.length === 0) {
      notify('Cole pelo menos 1 link válido (TikTok, YouTube, Instagram ou Facebook).', 'error')
      return
    }
    setSubmitting(true)
    try {
      const st = await api.startVideoDownloads({
        urls: parsedUrls,
        title: parsedUrls.length === 1 ? customTitle.trim() : '',
        quality,
        strip_metadata: stripMetadata,
        mute_audio: muteAudio,
        apply_page_template: applyPageTemplate,
      })
      setQueue(st)
      setUrlsText('')
      setCustomTitle('')
      notify(
        parsedUrls.length === 1
          ? 'Download iniciado! O vídeo será salvo automaticamente na Biblioteca.'
          : `${parsedUrls.length} downloads adicionados à fila!`
      )
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSubmitting(false)
    }
  }

  const handleClear = async () => {
    try {
      const st = await api.clearDownloaderHistory()
      setQueue(st)
      notify('Histórico da tela limpo (os vídeos continuam salvos na Biblioteca!).')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  return (
    <div className="space-y-5">
      <PageGuideBanner
        storageKey="downloader"
        accent="sky"
        title="Baixe vídeos sem sites externos e salve direto na Biblioteca"
        subtitle="Compatível com TikTok (sem marca d'água), YouTube / Shorts, Instagram Reels e Facebook"
        steps={[
          {
            title: 'Cole 1 ou Vários Links',
            desc: 'Cole links do TikTok, YouTube, Instagram ou Facebook (um por linha para baixar em lote).',
          },
          {
            title: 'Escolha Puro ou Com Card',
            desc: 'Baixe o MP4 original limpo (sem metadados) ou já aplique o Card 9:16 da sua página ativa.',
          },
          {
            title: 'Já Cai Pronto na Biblioteca',
            desc: 'Assim que terminar, o vídeo já aparece na Biblioteca (aba Baixados) pronto para editar, pôr música ou agendar!',
          },
        ]}
      />

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Coluna Esquerda: Formulário de Download */}
        <div className="xl:col-span-6 space-y-4">
          <div className="rounded-2xl bg-zinc-900/75 border border-zinc-800 p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-sky-500 to-cyan-600 flex items-center justify-center text-white shadow-lg">
                  <Download className="w-4 h-4" />
                </div>
                <div>
                  <h2 className="text-sm font-bold text-white">Baixar Vídeos por Link</h2>
                  <p className="text-[11px] text-zinc-400">
                    Salva em MP4 H.264/AAC compatível direto na sua Biblioteca
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={handlePaste}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold text-zinc-200 cursor-pointer"
              >
                <ClipboardPaste className="w-3.5 h-3.5 text-sky-400" />
                Colar Link
              </button>
            </div>

            {/* Selos das plataformas suportadas */}
            <div className="flex flex-wrap gap-1.5">
              {['tiktok', 'youtube', 'instagram', 'facebook'].map((p) => (
                <span
                  key={p}
                  className={`px-2.5 py-1 rounded-full border text-[11px] font-semibold ${PLATFORM_STYLES[p].cls}`}
                >
                  ✓ {PLATFORM_STYLES[p].label}
                </span>
              ))}
            </div>

            {/* Caixa de links (1 ou vários por linha) */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <label className="text-zinc-300 font-semibold flex items-center gap-1.5">
                  <Link2 className="w-3.5 h-3.5 text-sky-400" />
                  Cole 1 ou vários links (um por linha):
                </label>
                {parsedUrls.length > 0 && (
                  <span className="text-[11px] font-semibold text-sky-300">
                    {parsedUrls.length} link(s) pronto(s)
                  </span>
                )}
              </div>
              <textarea
                rows={5}
                value={urlsText}
                onChange={(e) => setUrlsText(e.target.value)}
                placeholder={
                  'https://www.tiktok.com/@usuario/video/...\nhttps://www.instagram.com/reel/...\nhttps://www.youtube.com/shorts/...\nhttps://www.facebook.com/reel/...'
                }
                className="w-full bg-zinc-950 border border-zinc-800 focus:border-sky-500 focus:outline-none rounded-xl px-3.5 py-3 text-xs text-zinc-100 font-mono leading-relaxed"
              />
              {parsedUrls.length > 0 && (
                <div className="flex flex-wrap gap-1 pt-0.5">
                  {parsedUrls.slice(0, 6).map((u, idx) => {
                    const plat = detectPlatformLocal(u)
                    return (
                      <span
                        key={idx}
                        className={`px-2 py-0.5 rounded-md border text-[10px] font-semibold ${PLATFORM_STYLES[plat].cls}`}
                      >
                        #{idx + 1} {PLATFORM_STYLES[plat].label}
                      </span>
                    )
                  })}
                  {parsedUrls.length > 6 && (
                    <span className="text-[10px] text-zinc-500 self-center">
                      +{parsedUrls.length - 6} mais
                    </span>
                  )}
                </div>
              )}
            </div>

            {/* Título opcional (quando 1 link) */}
            {parsedUrls.length <= 1 && (
              <div>
                <label className="block text-xs text-zinc-400 mb-1">
                  Título personalizado (opcional — vazio usa o título original)
                </label>
                <input
                  type="text"
                  value={customTitle}
                  onChange={(e) => setCustomTitle(e.target.value)}
                  placeholder="Ex.: Paisagem Maldivas · Reel 01"
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-zinc-100"
                />
              </div>
            )}

            {/* Opções de qualidade e tratamento */}
            <div className="rounded-xl bg-zinc-950/90 border border-zinc-800/90 p-3.5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold text-zinc-200">Qualidade do Download</span>
                <div className="inline-flex gap-1 p-1 rounded-lg bg-zinc-900 border border-zinc-800">
                  <button
                    type="button"
                    onClick={() => setQuality('best')}
                    className={`px-2.5 py-1 rounded-md text-[11px] font-semibold cursor-pointer ${
                      quality === 'best' ? 'bg-sky-600 text-white' : 'text-zinc-400 hover:text-zinc-200'
                    }`}
                  >
                    Máxima (1080p / Melhor)
                  </button>
                  <button
                    type="button"
                    onClick={() => setQuality('720p')}
                    className={`px-2.5 py-1 rounded-md text-[11px] font-semibold cursor-pointer ${
                      quality === '720p' ? 'bg-sky-600 text-white' : 'text-zinc-400 hover:text-zinc-200'
                    }`}
                  >
                    720p (Mais leve)
                  </button>
                </div>
              </div>

              <div className="space-y-2 pt-2 border-t border-zinc-800/80">
                <label className="flex items-center gap-2 text-xs text-zinc-200 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={stripMetadata}
                    onChange={(e) => setStripMetadata(e.target.checked)}
                    className="w-4 h-4 accent-sky-500"
                  />
                  <ShieldCheck className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                  Remover metadados do arquivo automaticamente (recomendado)
                </label>

                <label className="flex items-center gap-2 text-xs text-zinc-200 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={muteAudio}
                    onChange={(e) => setMuteAudio(e.target.checked)}
                    className="w-4 h-4 accent-sky-500"
                  />
                  <VolumeX className="w-3.5 h-3.5 text-fuchsia-400 shrink-0" />
                  Baixar sem áudio original (ideal para colocar música da Biblioteca depois)
                </label>

                <label className="flex items-center gap-2 text-xs text-zinc-200 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={applyPageTemplate}
                    onChange={(e) => setApplyPageTemplate(e.target.checked)}
                    className="w-4 h-4 accent-violet-500"
                  />
                  <LayoutTemplate className="w-3.5 h-3.5 text-violet-400 shrink-0" />
                  <span>
                    Já aplicar Card 9:16 da página ativa{' '}
                    <strong className="text-violet-300">
                      ({activeProfile?.name || 'Nenhuma'})
                    </strong>
                  </span>
                </label>
              </div>
            </div>

            <button
              type="button"
              onClick={handleStart}
              disabled={submitting || parsedUrls.length === 0}
              className="w-full inline-flex items-center justify-center gap-2 py-3 rounded-xl bg-gradient-to-r from-sky-600 to-cyan-600 hover:from-sky-500 hover:to-cyan-500 disabled:opacity-45 text-white text-sm font-bold shadow-lg shadow-sky-600/20 cursor-pointer transition-all"
            >
              {submitting ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Download className="w-4 h-4" />
              )}
              {parsedUrls.length > 1
                ? `Baixar ${parsedUrls.length} Vídeos para a Biblioteca`
                : 'Baixar Vídeo para a Biblioteca'}
            </button>
          </div>
        </div>

        {/* Coluna Direita: Fila e Vídeos Baixados */}
        <div className="xl:col-span-6 space-y-4">
          <div className="rounded-2xl bg-zinc-900/75 border border-zinc-800 p-5 space-y-4">
            <div className="flex items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-bold text-white flex items-center gap-2">
                  <Film className="w-4 h-4 text-sky-400" />
                  Fila de Downloads ({queue.items.length})
                </h2>
                <p className="text-[11px] text-zinc-400">
                  {queue.running
                    ? 'Baixando em segundo plano — pode navegar pelo app livremente'
                    : 'Todos os vídeos concluídos já estão salvos na Biblioteca'}
                </p>
              </div>
              <div className="flex items-center gap-1.5">
                {queue.done > 0 && (
                  <button
                    type="button"
                    onClick={onGoGallery}
                    className="px-2.5 py-1.5 rounded-lg bg-violet-600/25 hover:bg-violet-600/35 border border-violet-500/40 text-violet-200 text-[11px] font-semibold cursor-pointer"
                  >
                    Abrir Biblioteca
                  </button>
                )}
                {queue.items.length > 0 && (
                  <button
                    type="button"
                    onClick={handleClear}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-[11px] cursor-pointer"
                    title="Limpar histórico visual (os vídeos continuam na Biblioteca)"
                  >
                    <Trash2 className="w-3 h-3" />
                    Limpar lista
                  </button>
                )}
              </div>
            </div>

            {queue.items.length === 0 ? (
              <div className="py-16 text-center space-y-2 rounded-2xl bg-zinc-950/60 border border-dashed border-zinc-800">
                <Download className="w-8 h-8 text-zinc-700 mx-auto" />
                <div className="text-xs font-medium text-zinc-400">
                  Nenhum download nesta sessão ainda.
                </div>
                <div className="text-[11px] text-zinc-500 max-w-xs mx-auto">
                  Cole links do TikTok, YouTube, Instagram ou Facebook à esquerda — os vídeos entram direto na sua Biblioteca!
                </div>
              </div>
            ) : (
              <div className="space-y-3 max-h-[640px] overflow-y-auto pr-1">
                {queue.items.map((it) => {
                  const pStyle = PLATFORM_STYLES[it.platform] || PLATFORM_STYLES.other
                  return (
                    <div
                      key={it.task_id}
                      className={`rounded-2xl border p-3.5 space-y-2.5 transition-all ${
                        it.status === 'done'
                          ? 'bg-emerald-950/15 border-emerald-800/50'
                          : it.status === 'error'
                          ? 'bg-red-950/20 border-red-800/50'
                          : 'bg-zinc-950/80 border-zinc-800'
                      }`}
                    >
                      <div className="flex items-start gap-3">
                        {/* Miniatura quando concluído */}
                        {it.clip?.thumb_url ? (
                          <img
                            src={it.clip.thumb_url}
                            alt=""
                            className="w-16 h-20 rounded-xl object-cover bg-black border border-zinc-800 shrink-0"
                          />
                        ) : (
                          <div className="w-14 h-14 rounded-xl bg-zinc-900 border border-zinc-800 flex items-center justify-center shrink-0">
                            {it.status === 'downloading' ? (
                              <Loader2 className="w-5 h-5 animate-spin text-sky-400" />
                            ) : it.status === 'error' ? (
                              <AlertCircle className="w-5 h-5 text-red-400" />
                            ) : (
                              <Download className="w-5 h-5 text-zinc-600" />
                            )}
                          </div>
                        )}

                        <div className="min-w-0 flex-1 space-y-1">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className={`px-2 py-0.5 rounded-md border text-[10px] font-bold ${pStyle.cls}`}>
                              {pStyle.label}
                            </span>
                            {it.clip?.orientation && (
                              <span className="px-1.5 py-0.5 rounded bg-zinc-800 text-[10px] font-bold text-zinc-200">
                                {it.clip.orientation}
                              </span>
                            )}
                            {it.clip?.duration > 0 && (
                              <span className="text-[10px] font-mono text-zinc-400">
                                {it.clip.duration}s
                              </span>
                            )}
                            {it.status === 'done' && (
                              <span className="inline-flex items-center gap-1 text-[10px] font-bold text-emerald-300 ml-auto">
                                <CheckCircle2 className="w-3.5 h-3.5" />
                                Na Biblioteca
                              </span>
                            )}
                          </div>

                          <div className="text-xs font-semibold text-zinc-100 line-clamp-2">
                            {it.clip?.title || it.custom_title || it.url}
                          </div>

                          <div className="flex items-center gap-1.5 text-[11px] text-zinc-500">
                            <span className="truncate">{it.url}</span>
                            <a
                              href={it.url}
                              target="_blank"
                              rel="noreferrer"
                              className="hover:text-zinc-200 shrink-0"
                              title="Abrir link original"
                            >
                              <ExternalLink className="w-3 h-3" />
                            </a>
                          </div>

                          {(it.status === 'downloading' || it.status === 'pending') && (
                            <div className="space-y-1 pt-1">
                              <div className="flex items-center justify-between text-[10px] text-sky-300">
                                <span>{it.message}</span>
                                <span className="font-mono">{it.percent}%</span>
                              </div>
                              <div className="h-1.5 w-full rounded-full bg-zinc-800 overflow-hidden">
                                <div
                                  className="h-full bg-gradient-to-r from-sky-500 to-cyan-400 transition-all duration-300"
                                  style={{ width: `${Math.max(4, it.percent)}%` }}
                                />
                              </div>
                            </div>
                          )}

                          {it.status === 'error' && it.error && (
                            <div className="text-[11px] text-red-300 bg-red-950/40 border border-red-800/40 rounded-lg px-2.5 py-1.5">
                              {it.error}
                            </div>
                          )}
                        </div>
                      </div>

                      {/* Ações rápidas assim que o vídeo cai na Biblioteca */}
                      {it.status === 'done' && it.clip_id && (
                        <div className="flex flex-wrap gap-1.5 pt-1 border-t border-zinc-800/70">
                          <button
                            type="button"
                            onClick={() => onScheduleClip?.(it.clip_id)}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-violet-600 hover:bg-violet-500 text-white text-[11px] font-semibold cursor-pointer"
                          >
                            <CalendarClock className="w-3 h-3" />
                            Publicar / Agendar
                          </button>
                          <button
                            type="button"
                            onClick={onGoStudio}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-[11px] font-semibold cursor-pointer"
                          >
                            <Sliders className="w-3 h-3" />
                            Estúdio / Música
                          </button>
                          <a
                            href={`/api/clips/${encodeURIComponent(it.clip_id)}/video`}
                            download={`${it.clip_id}.mp4`}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-sky-300 text-[11px] font-semibold ml-auto"
                          >
                            <Download className="w-3 h-3" />
                            Baixar MP4 no PC
                          </a>
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
