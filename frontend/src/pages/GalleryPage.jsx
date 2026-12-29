import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  Download,
  Trash2,
  FolderOutput,
  Edit3,
  RefreshCw,
  X,
  Check,
  Sparkles,
  Loader2,
  Copy,
  Flame,
  CalendarClock,
  Mic,
  Captions,
} from 'lucide-react'
import { api } from '../api/client'
import PageGuideBanner from '../components/PageGuideBanner'
import SubtitleEditorModal from '../components/SubtitleEditorModal'

export default function GalleryPage({ notify, onScheduleClip }) {
  const [clips, setClips] = useState([])
  const [filterMode, setFilterMode] = useState('all') // all | clips | full_video
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState(new Set())
  const [editingClip, setEditingClip] = useState(null)
  const [editTab, setEditTab] = useState('card') // card | subtitles
  const [editHeaderText, setEditHeaderText] = useState('')
  const [editTextAlign, setEditTextAlign] = useState('center')
  const [editFontSize, setEditFontSize] = useState(56)
  const [editCardTheme, setEditCardTheme] = useState('') // '' | 'light' | 'dark'
  const [editVideoFit, setEditVideoFit] = useState('fit_width') // 'fit_width' | 'contain' | 'fill'
  const [hookVariants, setHookVariants] = useState([])
  const [generatingHook, setGeneratingHook] = useState(false)
  const [editUseTemplate, setEditUseTemplate] = useState(true)
  const [editSubEnabled, setEditSubEnabled] = useState(true)
  const [editTrimTop, setEditTrimTop] = useState(0)
  const [editTrimBottom, setEditTrimBottom] = useState(0)
  const [editTrimSides, setEditTrimSides] = useState(0)
  const [editResetAutoCrop, setEditResetAutoCrop] = useState(false)
  const [kitClip, setKitClip] = useState(null)
  const [subtitleClip, setSubtitleClip] = useState(null)
  const [editSegments, setEditSegments] = useState([])
  const [transcribing, setTranscribing] = useState(false)
  const [transcribeLang, setTranscribeLang] = useState('auto')
  const [rerendering, setRerendering] = useState(false)
  const [cacheBuster, setCacheBuster] = useState(Date.now())

  const copyText = (txt) => {
    navigator.clipboard.writeText(txt)
    notify('Copiado para a área de transferência!')
  }

  const loadClips = async () => {
    setLoading(true)
    try {
      const res = await api.listClips()
      setClips(res.clips || [])
      setCacheBuster(Date.now())
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadClips()
  }, [])

  const toggleSelect = (id) => {
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const handleExport = async () => {
    if (selected.size === 0) return
    try {
      const res = await api.exportClips([...selected])
      notify(`${res.exported.length} corte(s) exportado(s) para ${res.exports_dir}`)
      setSelected(new Set())
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleDelete = async (clipId) => {
    if (!window.confirm('Excluir este corte permanentemente?')) return
    try {
      await api.deleteClip(clipId)
      setClips((prev) => prev.filter((c) => c.id !== clipId))
      setSelected((prev) => {
        const next = new Set(prev)
        next.delete(clipId)
        return next
      })
      notify('Vídeo excluído.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleBulkDelete = async () => {
    if (selected.size === 0) return
    if (!window.confirm(`Excluir permanentemente os ${selected.size} vídeo(s) selecionado(s)?`)) return
    try {
      const ids = [...selected]
      const res = await api.bulkDeleteClips(ids)
      const delSet = new Set(res.deleted || ids)
      setClips((prev) => prev.filter((c) => !delSet.has(c.id)))
      setSelected(new Set())
      notify(`${res.count || ids.length} vídeo(s) excluído(s) em massa!`)
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const openEditor = (clip) => {
    setEditingClip(clip)
    setEditTab('card')
    setEditHeaderText(clip.page_template?.header_text || '')
    setEditTextAlign(clip.page_template?.text_align || 'center')
    setEditFontSize(Number(clip.page_template?.font_size || 56))
    setEditCardTheme(clip.page_template?.card_theme || '')
    setEditVideoFit(clip.page_template?.video_fit || 'fit_width')
    setHookVariants([])
    setEditUseTemplate(Boolean(clip.page_template))
    setEditSubEnabled(clip.studio?.subtitle_enabled ?? true)
    setEditTrimTop(Number(clip.manual_trim?.top || 0))
    setEditTrimBottom(Number(clip.manual_trim?.bottom || 0))
    setEditTrimSides(Number(clip.manual_trim?.sides || 0))
    setEditResetAutoCrop(false)
    setEditSegments((clip.segments || []).map((s) => ({ ...s })))
  }

  const handleTranscribeInModal = async (burnNow = false) => {
    if (!editingClip) return
    setTranscribing(true)
    try {
      const res = await api.transcribeClip(editingClip.id, {
        language: transcribeLang === 'auto' ? null : transcribeLang,
        burn_subtitles: burnNow,
      })
      const segs = (res.segments || []).map((s) => ({ ...s }))
      setEditSegments(segs)
      setEditSubEnabled(true)
      if (res.clip) {
        setEditingClip(res.clip)
        setClips((prev) => prev.map((c) => (c.id === res.clip.id ? res.clip : c)))
        setCacheBuster(Date.now())
      }
      notify(
        burnNow
          ? `${segs.length} fala(s) transcrita(s) e legendas queimadas no vídeo!`
          : `${segs.length} fala(s) detectada(s) no áudio! Revise abaixo e clique em Reprocessar Vídeo Agora.`
      )
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setTranscribing(false)
    }
  }

  const handleSaveReprocess = async () => {
    if (!editingClip) return
    setRerendering(true)
    try {
      await api.reprocessClip(editingClip.id, {
        header_text: editHeaderText,
        text_align: editTextAlign,
        font_size: Number(editFontSize || 56),
        card_theme: editCardTheme || null,
        video_fit: editVideoFit || 'fit_width',
        apply_page_template: editUseTemplate,
        subtitle_enabled: editSubEnabled,
        segments: editSegments,
        trim_top_pct: Number(editTrimTop || 0),
        trim_bottom_pct: Number(editTrimBottom || 0),
        trim_sides_pct: Number(editTrimSides || 0),
        reset_auto_crop: Boolean(editResetAutoCrop),
      })
      notify('Vídeo reprocessado com sucesso!')
      setEditingClip(null)
      await loadClips()
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setRerendering(false)
    }
  }

  const clipsCount = clips.filter((c) => !c.mode || c.mode === 'clips').length
  const fullCount = clips.filter((c) => c.mode === 'full_video').length
  const seriesCount = clips.filter((c) => c.mode === 'ai_series').length
  const downloadedCount = clips.filter((c) => c.mode === 'downloaded').length
  const unpubCount = clips.filter((c) => !c.published).length

  const filteredClips = clips.filter((c) => {
    if (filterMode === 'full_video') return c.mode === 'full_video'
    if (filterMode === 'ai_series') return c.mode === 'ai_series'
    if (filterMode === 'downloaded') return c.mode === 'downloaded'
    if (filterMode === 'clips') return !c.mode || c.mode === 'clips'
    if (filterMode === 'unpublished') return !c.published
    return true
  })

  const selectAllFiltered = () => {
    if (filteredClips.length === 0) return
    const allSelected = filteredClips.every((c) => selected.has(c.id))
    if (allSelected) {
      setSelected(new Set())
    } else {
      setSelected(new Set(filteredClips.map((c) => c.id)))
    }
  }

  const modeBadge = (m) => {
    if (m === 'ai_series')
      return { label: 'Série IA', cls: 'bg-fuchsia-950/85 border-fuchsia-500/60 text-fuchsia-200' }
    if (m === 'full_video')
      return { label: 'Adaptado', cls: 'bg-sky-950/85 border-sky-500/60 text-sky-200' }
    if (m === 'downloaded')
      return { label: 'Baixado', cls: 'bg-cyan-950/85 border-cyan-500/60 text-cyan-200' }
    return { label: 'Corte', cls: 'bg-violet-950/85 border-violet-500/60 text-violet-200' }
  }

  return (
    <div className="space-y-5">
      <PageGuideBanner
        storageKey="gallery"
        accent="violet"
        title="Gerencie, edite e selecione em massa todos os seus vídeos prontos"
        subtitle="Separados por Cortes, Adaptados, Séries IA e Não Publicados"
        steps={[
          {
            title: 'Filtre pelos Não Publicados',
            desc: 'Vídeos já postados ficam marcados com selo verde ✓ PUBLICADO; os na nuvem da Meta com ☁️ AGENDADO META.',
          },
          {
            title: 'Edite em 1 Clique se Precisar',
            desc: 'Clique em Editar para ajustar texto do card, legendas ou cortar pedaços direto sem perder qualidade.',
          },
          {
            title: 'Selecione Vários de Uma Vez',
            desc: 'Marque vários cards (ou clique em Selecionar Todos) para Agendar em Lote, Exportar limpo ou Excluir em massa.',
          },
        ]}
      />
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex flex-wrap gap-1 p-1 rounded-xl bg-[#131317] border border-white/[0.08]">
          {[
            { id: 'all', label: 'Todos', count: clips.length },
            { id: 'unpublished', label: 'Não Publicados', count: unpubCount },
            { id: 'clips', label: 'Cortes', count: clipsCount },
            { id: 'full_video', label: 'Adaptados', count: fullCount },
            { id: 'ai_series', label: 'Séries IA', count: seriesCount },
            { id: 'downloaded', label: 'Baixados', count: downloadedCount },
          ].map((f) => (
            <button
              key={f.id}
              onClick={() => setFilterMode(f.id)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer transition-colors ${
                filterMode === f.id
                  ? 'bg-[#F4F1EA] text-[#0B0B0D]'
                  : 'text-[#9B978F] hover:text-[#F4F1EA]'
              }`}
            >
              <span>{f.label}</span>
              <span className={`font-mono text-[10px] tabular-nums ${filterMode === f.id ? 'text-[#52504C]' : 'text-[#66635E]'}`}>
                {f.count}
              </span>
            </button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {filteredClips.length > 0 && (
            <button
              onClick={selectAllFiltered}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[#141418] border border-white/[0.09] hover:border-white/[0.18] text-xs font-medium text-[#E5E1D8] cursor-pointer transition-colors"
            >
              <Check className="w-3.5 h-3.5" />
              {filteredClips.every((c) => selected.has(c.id)) ? 'Desmarcar Todos' : 'Selecionar Todos'}
            </button>
          )}
          {selected.size > 0 && (
            <>
              {onScheduleClip && (
                <button
                  onClick={() => onScheduleClip([...selected])}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl btn-ivory text-xs cursor-pointer"
                >
                  <CalendarClock className="w-3.5 h-3.5" />
                  Agendar / Publicar ({selected.size})
                </button>
              )}
              <button
                onClick={handleExport}
                className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/35 text-emerald-200 text-xs font-semibold cursor-pointer transition-colors"
              >
                <FolderOutput className="w-3.5 h-3.5" />
                Exportar ({selected.size})
              </button>
              <button
                onClick={handleBulkDelete}
                className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-red-500/15 hover:bg-red-500/25 border border-red-500/35 text-red-200 text-xs font-semibold cursor-pointer transition-colors"
              >
                <Trash2 className="w-3.5 h-3.5" />
                Excluir ({selected.size})
              </button>
            </>
          )}
          <button
            onClick={loadClips}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-[#141418] border border-white/[0.09] hover:border-white/[0.18] text-xs font-medium text-[#CAC5BC] hover:text-[#F4F1EA] cursor-pointer transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Atualizar
          </button>
        </div>
      </div>

      {loading ? (
        <div className="py-16 text-center text-zinc-500 text-sm">Carregando vídeos...</div>
      ) : filteredClips.length === 0 ? (
        <div className="rounded-2xl bg-zinc-900/50 border border-zinc-800 py-16 text-center space-y-2">
          <Sparkles className="w-8 h-8 text-zinc-600 mx-auto" />
          <p className="text-zinc-300 font-medium">Nenhum vídeo encontrado neste filtro</p>
          <p className="text-xs text-zinc-500">
            Vá em 1. Criar Vídeo para gerar cortes ou vídeos inteiros.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredClips.map((clip) => {
            const isSelected = selected.has(clip.id)
            return (
              <div
                key={clip.id}
                className={`rounded-2xl bg-zinc-900/70 border overflow-hidden flex flex-col transition-all ${
                  isSelected ? 'border-violet-500 ring-1 ring-violet-500/40' : 'border-zinc-800'
                }`}
              >
                <div className="relative bg-black aspect-[9/16] max-h-[420px] flex items-center justify-center">
                  <video
                    src={`${clip.video_url}?t=${cacheBuster}`}
                    poster={clip.thumb_url ? `${clip.thumb_url}?t=${cacheBuster}` : undefined}
                    controls
                    className="w-full h-full object-contain"
                  />
                  <button
                    onClick={() => toggleSelect(clip.id)}
                    className={`absolute top-3 left-3 w-6 h-6 rounded-md border flex items-center justify-center cursor-pointer ${
                      isSelected
                        ? 'bg-violet-600 border-violet-400 text-white'
                        : 'bg-black/60 border-zinc-600 text-transparent hover:border-zinc-400'
                    }`}
                    title="Selecionar para exportação em lote"
                  >
                    <Check className="w-4 h-4" />
                  </button>
                  <span className="absolute top-3 right-3 px-2 py-0.5 rounded-full bg-black/75 border border-zinc-700 text-xs font-semibold text-amber-400">
                    Nota {clip.score ?? '—'}
                  </span>
                  <span
                    className={`absolute bottom-3 left-3 px-2 py-0.5 rounded-full border text-[10px] font-bold ${
                      modeBadge(clip.mode).cls
                    }`}
                  >
                    {modeBadge(clip.mode).label}
                  </span>
                  {clip.published ? (
                    <span
                      title={`Publicado em: ${(clip.published_platforms || []).join(', ')}`}
                      className="absolute bottom-3 right-3 px-2 py-0.5 rounded-full bg-emerald-950/90 border border-emerald-500/70 text-[10px] font-bold text-emerald-300"
                    >
                      ✓ PUBLICADO
                    </span>
                  ) : clip.scheduled_meta ? (
                    <span className="absolute bottom-3 right-3 px-2 py-0.5 rounded-full bg-sky-950/90 border border-sky-500/70 text-[10px] font-bold text-sky-300">
                      ☁️ AGENDADO META
                    </span>
                  ) : null}
                </div>

                <div className="p-4 flex-1 flex flex-col justify-between gap-3">
                  <div className="space-y-1.5">
                    <h3 className="font-semibold text-sm text-[#F4F1EA] line-clamp-2 leading-snug">{clip.title}</h3>
                    <div className="text-[11px] font-mono tabular-nums text-[#726F69]">
                      {clip.duration}s · {clip.encoder || 'FFmpeg'}
                    </div>
                    {clip.reason && (
                      <p className="text-xs text-[#9B978F] line-clamp-2 leading-relaxed">{clip.reason}</p>
                    )}
                  </div>

                  <div className="flex items-center gap-1.5 pt-2.5 border-t border-white/[0.07]">
                    <button
                      onClick={() => openEditor(clip)}
                      className="flex-1 inline-flex items-center justify-center gap-1.5 py-2 rounded-xl bg-[#1C1C22] hover:bg-[#25252D] border border-white/[0.08] text-[#F4F1EA] text-xs font-semibold cursor-pointer transition-colors"
                      title="Editar texto do card, enquadramento ou reprocessar"
                    >
                      <Edit3 className="w-3.5 h-3.5" />
                      Editar
                    </button>
                    <button
                      onClick={() => setSubtitleClip(clip)}
                      className="inline-flex items-center justify-center gap-1 px-2.5 py-2 rounded-xl bg-sky-500/12 hover:bg-sky-500/22 border border-sky-400/30 text-sky-200 text-xs font-semibold cursor-pointer transition-colors"
                      title="Gerar, revisar e sincronizar legendas com o vídeo (estilo YouTube Studio)"
                    >
                      <Captions className="w-3.5 h-3.5" />
                      Legendas
                    </button>
                    {(clip.publish_kit || clip.viral_caption) && (
                      <button
                        onClick={() => setKitClip(clip)}
                        className="inline-flex items-center justify-center gap-1 px-2.5 py-2 rounded-xl bg-amber-500/12 hover:bg-amber-500/22 border border-amber-400/30 text-amber-200 text-xs font-semibold cursor-pointer transition-colors"
                        title="Ver Kit de Publicação e Descrição Viral"
                      >
                        <Flame className="w-3.5 h-3.5" />
                        Kit
                      </button>
                    )}
                    {onScheduleClip && (
                      <button
                        onClick={() => onScheduleClip(clip.id)}
                        className="inline-flex items-center justify-center p-2 rounded-xl btn-ivory cursor-pointer"
                        title="Agendar / Publicar este vídeo"
                      >
                        <CalendarClock className="w-4 h-4" />
                      </button>
                    )}
                    <a
                      href={clip.video_url}
                      download={`${clip.id}.mp4`}
                      className="inline-flex items-center justify-center p-2 rounded-xl bg-[#1C1C22] hover:bg-[#25252D] border border-white/[0.07] text-[#CAC5BC] hover:text-white transition-colors"
                      title="Baixar MP4"
                    >
                      <Download className="w-4 h-4" />
                    </a>
                    <button
                      onClick={() => handleDelete(clip.id)}
                      className="inline-flex items-center justify-center p-2 rounded-xl bg-red-500/12 hover:bg-red-500/22 border border-red-500/25 text-red-300 cursor-pointer transition-colors"
                      title="Excluir corte"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Modal Editor de Legendas Sincronizado (estilo YouTube Studio) */}
      {subtitleClip && (
        <SubtitleEditorModal
          clip={subtitleClip}
          cacheBuster={cacheBuster}
          onClose={() => setSubtitleClip(null)}
          onClipUpdated={(updatedClip, wasBurned) => {
            setClips((prev) => prev.map((c) => (c.id === updatedClip.id ? updatedClip : c)))
            setSubtitleClip(updatedClip)
            if (wasBurned) setCacheBuster(Date.now())
          }}
          notify={notify}
        />
      )}

      {/* Modal Kit de Publicação & Descrição Viral */}
      {kitClip && createPortal(
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-2xl max-h-[85vh] rounded-2xl bg-zinc-900 border border-zinc-700 flex flex-col overflow-hidden">
            <div className="px-5 py-4 border-b border-zinc-800 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-base flex items-center gap-2">
                  <Flame className="w-4 h-4 text-amber-400" />
                  Kit de Publicação & Combo Viral
                </h3>
                <p className="text-xs text-zinc-400">{kitClip.title}</p>
              </div>
              <button
                onClick={() => setKitClip(null)}
                className="p-1.5 rounded-lg hover:bg-zinc-800 text-zinc-400 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-5 space-y-5">
              {kitClip.viral_caption && (
                <div className="rounded-xl bg-amber-950/30 border border-amber-700/40 p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-amber-300">
                      Descrição Viral ({kitClip.viral_caption.language?.toUpperCase()}) · Tema 『{kitClip.viral_caption.theme}』
                    </span>
                    <button
                      onClick={() => copyText(kitClip.viral_caption.caption)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-600/30 hover:bg-amber-600/40 text-amber-100 text-xs cursor-pointer"
                    >
                      <Copy className="w-3 h-3" />
                      Copiar
                    </button>
                  </div>
                  <p className="text-xs text-zinc-200 leading-relaxed break-words">
                    {kitClip.viral_caption.caption}
                  </p>
                </div>
              )}

              {kitClip.publish_kit && (
                <>
                  <div className="space-y-2">
                    <div className="text-xs font-semibold text-zinc-300">Títulos sugeridos (PT-BR)</div>
                    {(kitClip.publish_kit.titles || []).map((t, i) => (
                      <div
                        key={i}
                        className="flex items-center justify-between gap-2 p-2.5 rounded-xl bg-zinc-950 border border-zinc-800"
                      >
                        <span className="text-sm text-zinc-100">{t}</span>
                        <button
                          onClick={() => copyText(t)}
                          className="p-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-300 cursor-pointer shrink-0"
                        >
                          <Copy className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ))}
                  </div>

                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-zinc-300">Descrição + Hashtags</span>
                      <button
                        onClick={() =>
                          copyText(
                            `${kitClip.publish_kit.caption || ''}\n\n${(kitClip.publish_kit.hashtags || []).join(' ')}`.trim()
                          )
                        }
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs cursor-pointer"
                      >
                        <Copy className="w-3 h-3" />
                        Copiar Tudo
                      </button>
                    </div>
                    <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-300 space-y-2">
                      <p>{kitClip.publish_kit.caption}</p>
                      <p className="text-violet-400">
                        {(kitClip.publish_kit.hashtags || []).join(' ')}
                      </p>
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>,
        document.body
      )}

      {/* Modal Editor & Reprocessador Rápido */}
      {editingClip && createPortal(
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-2xl max-h-[88vh] rounded-2xl bg-zinc-900 border border-zinc-700 flex flex-col overflow-hidden">
            <div className="px-5 py-4 border-b border-zinc-800 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-base">Editar & Reprocessar Vídeo</h3>
                <p className="text-xs text-zinc-400">{editingClip.title}</p>
              </div>
              <button
                onClick={() => setEditingClip(null)}
                className="p-1.5 rounded-lg hover:bg-zinc-800 text-zinc-400 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="px-5 pt-3 flex gap-1.5 border-b border-zinc-800 pb-3">
              <button
                onClick={() => setEditTab('card')}
                className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold cursor-pointer ${
                  editTab === 'card'
                    ? 'bg-violet-600 text-white'
                    : 'bg-zinc-800 text-zinc-400 hover:text-zinc-200'
                }`}
              >
                Texto do Card & Enquadramento
              </button>
              <button
                onClick={() => setEditTab('subtitles')}
                className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold cursor-pointer ${
                  editTab === 'subtitles'
                    ? 'bg-violet-600 text-white'
                    : 'bg-zinc-800 text-zinc-400 hover:text-zinc-200'
                }`}
              >
                Legendas Faladas ({editSegments.length})
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-5 space-y-4">
              {editTab === 'card' ? (
                <>
                  <label className="flex items-center justify-between p-3 rounded-xl bg-zinc-950 border border-zinc-800 cursor-pointer">
                    <span className="text-xs font-semibold text-zinc-200">
                      Aplicar Template Visual da Página (avatar + texto acima do vídeo)
                    </span>
                    <input
                      type="checkbox"
                      checked={editUseTemplate}
                      onChange={(e) => setEditUseTemplate(e.target.checked)}
                      className="w-4 h-4 accent-violet-500"
                    />
                  </label>

                  {editUseTemplate && (
                    <>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1.5">
                          Cor do Card (Vídeo Grande 1080px)
                        </label>
                        <div className="grid grid-cols-3 gap-2">
                          <button
                            type="button"
                            onClick={() => setEditCardTheme('light')}
                            className={`py-2 px-2.5 rounded-xl text-xs font-semibold border cursor-pointer transition-all ${
                              editCardTheme === 'light'
                                ? 'bg-white text-zinc-900 border-violet-500 ring-2 ring-violet-500/40'
                                : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                            }`}
                          >
                            ☀️ Fundo Branco · Texto Preto
                          </button>
                          <button
                            type="button"
                            onClick={() => setEditCardTheme('dark')}
                            className={`py-2 px-2.5 rounded-xl text-xs font-semibold border cursor-pointer transition-all ${
                              editCardTheme === 'dark'
                                ? 'bg-zinc-800 text-white border-violet-500 ring-2 ring-violet-500/40'
                                : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                            }`}
                          >
                            🌙 Fundo Preto · Texto Branco
                          </button>
                          <button
                            type="button"
                            onClick={() => setEditCardTheme('')}
                            className={`py-2 px-2.5 rounded-xl text-xs font-semibold border cursor-pointer transition-all ${
                              editCardTheme === ''
                                ? 'bg-violet-600/20 text-violet-200 border-violet-500'
                                : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                            }`}
                          >
                            Padrão da Página
                          </button>
                        </div>
                      </div>

                      <div>
                        <div className="flex items-center justify-between gap-2 mb-1.5">
                          <label className="text-xs text-zinc-400">
                            Texto / Descrição acima do vídeo (no Card)
                          </label>
                          <button
                            type="button"
                            onClick={async () => {
                              setGeneratingHook(true)
                              try {
                                const res = await api.generateViralHook({
                                  title: editingClip.title || '',
                                  niche: editingClip.niche || '',
                                  exclude_recent: editHeaderText ? [editHeaderText] : [],
                                })
                                if (res.headline) setEditHeaderText(res.headline)
                                setHookVariants(res.variants || [])
                              } catch (err) {
                                notify(err.message, 'error')
                              } finally {
                                setGeneratingHook(false)
                              }
                            }}
                            disabled={generatingHook}
                            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/40 text-amber-200 text-[11px] font-semibold cursor-pointer disabled:opacity-50"
                          >
                            {generatingHook ? (
                              <Loader2 className="w-3 h-3 animate-spin" />
                            ) : (
                              <Sparkles className="w-3 h-3" />
                            )}
                            Gerar Texto Apelativo IA
                          </button>
                        </div>
                        <textarea
                          rows={3}
                          value={editHeaderText}
                          onChange={(e) => setEditHeaderText(e.target.value)}
                          placeholder="Ex.: Imagine acordar com essa vista amanhã... Com quem você viria pra cá?"
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-sm focus:outline-none focus:border-violet-500"
                        />
                        {hookVariants.length > 1 && (
                          <div className="mt-2 flex flex-wrap gap-1.5">
                            {hookVariants.map((v, i) => (
                              <button
                                key={i}
                                type="button"
                                onClick={() => setEditHeaderText(v)}
                                className={`text-left px-2.5 py-1 rounded-lg text-[11px] border cursor-pointer transition-all ${
                                  editHeaderText === v
                                    ? 'bg-violet-600/20 border-violet-500 text-violet-100'
                                    : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                                }`}
                              >
                                {v}
                              </button>
                            ))}
                          </div>
                        )}
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div>
                          <label className="block text-xs text-zinc-400 mb-1">Alinhamento do texto</label>
                          <select
                            value={editTextAlign}
                            onChange={(e) => setEditTextAlign(e.target.value)}
                            className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                          >
                            <option value="center">Centralizado (recomendado)</option>
                            <option value="left">Alinhado à esquerda</option>
                          </select>
                        </div>
                        <div>
                          <label className="block text-xs text-zinc-400 mb-1">
                            Tamanho da fonte ({editFontSize}px)
                          </label>
                          <input
                            type="range"
                            min="42"
                            max="72"
                            step="2"
                            value={editFontSize}
                            onChange={(e) => setEditFontSize(Number(e.target.value))}
                            className="w-full accent-violet-500 mt-1.5"
                          />
                        </div>
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1.5">
                          Enquadramento do Vídeo no Card (evita cortar legendas nas laterais)
                        </label>
                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                          {[
                            {
                              id: 'fit_width',
                              label: '📐 Sem Cortar Laterais',
                              desc: '100% largura · preserva textos laterais',
                            },
                            {
                              id: 'contain',
                              label: '🖼️ Vídeo Inteiro (0% Corte)',
                              desc: 'Preserva topo, base e laterais',
                            },
                            {
                              id: 'fill',
                              label: '🔍 Zoom Preencher',
                              desc: 'Amplia altura (pode cortar bordas)',
                            },
                          ].map((opt) => (
                            <button
                              key={opt.id}
                              type="button"
                              onClick={() => setEditVideoFit(opt.id)}
                              className={`text-left px-2.5 py-2 rounded-xl border cursor-pointer transition-all ${
                                editVideoFit === opt.id
                                  ? 'bg-violet-600/20 border-violet-500 text-violet-100'
                                  : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                              }`}
                            >
                              <div className="text-[11px] font-semibold">{opt.label}</div>
                              <div className="text-[10px] opacity-75 mt-0.5">{opt.desc}</div>
                            </button>
                          ))}
                        </div>
                      </div>
                    </>
                  )}

                  <div className="space-y-3 pt-2 border-t border-zinc-800">
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">
                          Corte extra no topo ({editTrimTop}%)
                        </label>
                        <input
                          type="range"
                          min="0"
                          max="40"
                          step="1"
                          value={editTrimTop}
                          onChange={(e) => setEditTrimTop(Number(e.target.value))}
                          className="w-full accent-violet-500"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">
                          Corte extra na base ({editTrimBottom}%)
                        </label>
                        <input
                          type="range"
                          min="0"
                          max="40"
                          step="1"
                          value={editTrimBottom}
                          onChange={(e) => setEditTrimBottom(Number(e.target.value))}
                          className="w-full accent-violet-500"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">
                          Corte extra nas laterais ({editTrimSides}%)
                        </label>
                        <input
                          type="range"
                          min="0"
                          max="25"
                          step="1"
                          value={editTrimSides}
                          onChange={(e) => setEditTrimSides(Number(e.target.value))}
                          className="w-full accent-violet-500"
                        />
                      </div>
                    </div>

                    {(editingClip?.source_crop_box || editingClip?.base_source_crop_box) && (
                      <label className="flex items-center gap-2 text-xs text-zinc-300 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={editResetAutoCrop}
                          onChange={(e) => setEditResetAutoCrop(e.target.checked)}
                          className="accent-violet-500"
                        />
                        Ignorar recorte automático anterior (usar quadro 100% original do vídeo)
                      </label>
                    )}
                  </div>
                </>
              ) : (
                <>
                  <label className="flex items-center justify-between p-3 rounded-xl bg-zinc-950 border border-zinc-800 cursor-pointer">
                    <span className="text-xs font-semibold text-zinc-200">
                      Exibir legendas faladas queimadas no vídeo
                    </span>
                    <input
                      type="checkbox"
                      checked={editSubEnabled}
                      onChange={(e) => setEditSubEnabled(e.target.checked)}
                      className="w-4 h-4 accent-violet-500"
                    />
                  </label>

                  <div className="rounded-xl bg-zinc-950 border border-violet-500/30 p-3.5 space-y-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-violet-200 flex items-center gap-1.5">
                        <Mic className="w-3.5 h-3.5 text-violet-400" />
                        Ler Áudio do Vídeo & Gerar Legendas (Whisper)
                      </span>
                      <select
                        value={transcribeLang}
                        onChange={(e) => setTranscribeLang(e.target.value)}
                        disabled={transcribing}
                        className="bg-zinc-900 border border-zinc-800 rounded-lg px-2 py-1 text-[11px] text-zinc-200"
                      >
                        <option value="auto">Idioma: Automático</option>
                        <option value="pt">Português (BR)</option>
                        <option value="en">Inglês</option>
                        <option value="es">Espanhol</option>
                      </select>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        disabled={transcribing || rerendering}
                        onClick={() => handleTranscribeInModal(false)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-violet-600/25 hover:bg-violet-600/35 border border-violet-500/50 text-violet-100 text-xs font-semibold cursor-pointer disabled:opacity-40"
                      >
                        {transcribing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Mic className="w-3.5 h-3.5" />}
                        {transcribing
                          ? 'Lendo áudio com Whisper...'
                          : editSegments.length > 0
                          ? 'Re-transcrever Áudio'
                          : 'Ler Áudio & Preencher Falas'}
                      </button>
                      <button
                        type="button"
                        disabled={transcribing || rerendering}
                        onClick={() => handleTranscribeInModal(true)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600/25 hover:bg-emerald-600/35 border border-emerald-500/50 text-emerald-100 text-xs font-semibold cursor-pointer disabled:opacity-40"
                      >
                        {transcribing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                        Ler & Já Queimar Legendas no Vídeo
                      </button>
                    </div>
                  </div>

                  {editSegments.length === 0 ? (
                    <p className="text-xs text-zinc-400">
                      Este vídeo ainda não foi transcrito. Clique em <strong>"Ler Áudio & Preencher Falas"</strong> acima (ou marque a caixa acima e clique em <strong>Reprocessar Vídeo Agora</strong> que o ClipForge transcreve automaticamente!).
                    </p>
                  ) : (
                    editSegments.map((seg, idx) => (
                      <div key={idx} className="flex items-center gap-3">
                        <span className="text-[11px] font-mono text-zinc-500 w-24 shrink-0">
                          {seg.start.toFixed(1)}s – {seg.end.toFixed(1)}s
                        </span>
                        <input
                          type="text"
                          value={seg.text}
                          onChange={(e) => {
                            const val = e.target.value
                            setEditSegments((prev) =>
                              prev.map((item, i) => (i === idx ? { ...item, text: val } : item))
                            )
                          }}
                          className="flex-1 bg-zinc-950 border border-zinc-800 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-violet-500"
                        />
                      </div>
                    ))
                  )}
                </>
              )}
            </div>

            <div className="px-5 py-4 border-t border-zinc-800 flex justify-end gap-2">
              <button
                onClick={() => setEditingClip(null)}
                className="px-4 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-sm cursor-pointer"
              >
                Cancelar
              </button>
              <button
                onClick={handleSaveReprocess}
                disabled={rerendering}
                className="inline-flex items-center gap-2 px-5 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-sm font-semibold cursor-pointer"
              >
                {rerendering && <Loader2 className="w-4 h-4 animate-spin" />}
                {rerendering ? 'Reprocessando...' : 'Reprocessar Vídeo Agora'}
              </button>
            </div>
          </div>
        </div>,
        document.body
      )}
    </div>
  )
}
