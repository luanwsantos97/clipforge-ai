import { useState } from 'react'
import {
  Play,
  Square,
  Upload,
  Link2,
  Sparkles,
  Terminal,
  Film,
  Sliders,
  Loader2,
  ChevronDown,
  ChevronUp,
  LayoutTemplate,
} from 'lucide-react'
import { api } from '../api/client'
import PageGuideBanner from '../components/PageGuideBanner'

const PRESET_LIST = [
  { id: 'general', name: 'Uso Geral', desc: 'Histórias completas, insights e ganchos fortes' },
  { id: 'gaming', name: 'VOD / Gaming', desc: 'Jogadas intensas, reações, sustos e chat' },
  { id: 'podcast', name: 'Podcast / Entrevista', desc: 'Debates, conselhos práticos e revelações' },
  { id: 'education', name: 'Aulas / Educacional', desc: 'Explicações didáticas e dicas rápidas' },
]

const STAGES = [
  { id: 'downloading', label: 'Entrada' },
  { id: 'transcribing', label: 'Transcrição' },
  { id: 'curating', label: 'Curadoria' },
  { id: 'rendering', label: 'Render 9:16' },
  { id: 'done', label: 'Pronto' },
]

export default function PipelinePage({
  fixedMode = null, // 'clips' | 'full_video' | null
  sourceInput,
  setSourceInput,
  status,
  settings,
  activeProfile,
  onSettingsUpdated,
  notify,
  onGoGallery,
  onGoStudio,
  onGoPages,
}) {
  const [internalMode, setInternalMode] = useState(fixedMode || 'clips')
  const mode = fixedMode || internalMode
  const [includeSubtitles, setIncludeSubtitles] = useState(
    fixedMode === 'full_video' ? false : (settings?.studio?.subtitle_enabled ?? true)
  )
  const [autoCropStatic, setAutoCropStatic] = useState(true)
  const [trimTopPct, setTrimTopPct] = useState(0)
  const [trimBottomPct, setTrimBottomPct] = useState(0)
  const [headerText, setHeaderText] = useState('')
  const [cardTheme, setCardTheme] = useState('') // '' | 'light' | 'dark'
  const [autoViralHeader, setAutoViralHeader] = useState(true)
  const [generatingHook, setGeneratingHook] = useState(false)
  const [preset, setPreset] = useState('general')
  const [focus, setFocus] = useState('')
  const [maxClips, setMaxClips] = useState(5)
  const [minDuration, setMinDuration] = useState(15)
  const [maxDuration, setMaxDuration] = useState(75)
  const [skipStart, setSkipStart] = useState(0)
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [uploading, setUploading] = useState(false)

  const running = Boolean(status?.running)
  const templateEnabled = Boolean(settings?.viral?.page_template_enabled)

  const togglePageTemplate = async (checked) => {
    try {
      await api.updateSettings('viral', { page_template_enabled: checked })
      await onSettingsUpdated()
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    try {
      const res = await api.uploadMedia(file)
      setSourceInput(res.path)
      notify(`Vídeo "${res.filename}" carregado!`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setUploading(false)
    }
  }

  const handleStart = async () => {
    if (!sourceInput.trim()) {
      notify('Informe uma URL ou envie um vídeo MP4 local.', 'error')
      return
    }
    try {
      await api.startPipeline({
        source: sourceInput.trim(),
        mode,
        subtitle_enabled: includeSubtitles,
        auto_crop_static: autoCropStatic,
        trim_top_pct: Number(trimTopPct || 0),
        trim_bottom_pct: Number(trimBottomPct || 0),
        header_text: headerText,
        card_theme: cardTheme || null,
        auto_viral_header: autoViralHeader,
        niche: activeProfile?.theme || '',
        preset,
        focus,
        max_clips: Number(maxClips),
        min_duration: Number(minDuration),
        max_duration: Number(maxDuration),
        skip_start: Number(skipStart),
      })
      notify(mode === 'full_video' ? 'Processando vídeo inteiro!' : 'Pipeline iniciado!')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleStop = async () => {
    try {
      await api.stopPipeline()
      notify('Cancelamento solicitado.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  return (
    <div className="space-y-5">
      {fixedMode === 'clips' && (
        <PageGuideBanner
          storageKey="clips_factory"
          accent="violet"
          title="Transforme podcasts, lives e vídeos longos em vários cortes virais 9:16"
          subtitle="Transcrição automática + Curadoria IA + Legendas sincronizadas"
          steps={[
            {
              title: 'Cole o Link ou Envie MP4',
              desc: 'Suporta YouTube, Twitch, arquivos locais MP4/MOV/MKV de qualquer duração.',
            },
            {
              title: 'Escolha o Estilo do Conteúdo',
              desc: 'Selecione Podcast, Gaming, Educacional ou Geral para a IA priorizar os melhores ganchos.',
            },
            {
              title: 'Inicie e Acompanhe ao Vivo',
              desc: 'Acompanhe o progresso em tempo real ao lado — os cortes prontos aparecem na Biblioteca com nota viral.',
            },
          ]}
        />
      )}
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Fluxo Guiado */}
      <div className="lg:col-span-7 space-y-5">
        {/* Bloco 1: Mídia de Origem */}
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-3.5">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <span className="w-5 h-5 rounded-md bg-violet-600/20 text-violet-300 text-xs font-bold flex items-center justify-center">
                A
              </span>
              Vídeo de Origem
            </h2>
            <button
              onClick={onGoStudio}
              className="text-xs text-violet-400 hover:text-violet-300 inline-flex items-center gap-1 cursor-pointer"
            >
              <Sliders className="w-3.5 h-3.5" />
              Estúdio Visual
            </button>
          </div>

          <div className="flex flex-col sm:flex-row gap-2">
            <div className="relative flex-1">
              <Link2 className="w-4 h-4 text-zinc-500 absolute left-3.5 top-3" />
              <input
                type="text"
                value={sourceInput}
                onChange={(e) => setSourceInput(e.target.value)}
                placeholder="Cole URL (YouTube, Reels, Twitch, Kick) ou caminho do MP4..."
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl pl-10 pr-3.5 py-2.5 text-sm focus:outline-none focus:border-violet-500"
              />
            </div>
            <label className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-sm font-medium cursor-pointer shrink-0">
              {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
              {uploading ? 'Enviando...' : 'Subir MP4'}
              <input
                type="file"
                accept=".mp4,.mkv,.mov,.webm,.avi"
                onChange={handleUpload}
                className="hidden"
                disabled={uploading}
              />
            </label>
          </div>
        </div>

        {/* Bloco 2: Formato & Opções Rápidas */}
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <span className="w-5 h-5 rounded-md bg-violet-600/20 text-violet-300 text-xs font-bold flex items-center justify-center">
                B
              </span>
              Formato & Opções do Vídeo
            </h2>
          </div>

          {!fixedMode && (
            <div className="grid grid-cols-2 gap-2.5">
              <button
                onClick={() => setInternalMode('clips')}
                className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
                  mode === 'clips'
                    ? 'bg-violet-600/15 border-violet-500 text-white'
                    : 'bg-zinc-950/60 border-zinc-800 text-zinc-400 hover:border-zinc-700'
                }`}
              >
                <div className="text-sm font-semibold">Cortes Automáticos (IA)</div>
                <div className="text-[11px] text-zinc-400 mt-0.5">
                  Encontra e recorta os melhores momentos
                </div>
              </button>
              <button
                onClick={() => setInternalMode('full_video')}
                className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
                  mode === 'full_video'
                    ? 'bg-violet-600/15 border-violet-500 text-white'
                    : 'bg-zinc-950/60 border-zinc-800 text-zinc-400 hover:border-zinc-700'
                }`}
              >
                <div className="text-sm font-semibold">Vídeo Inteiro (Sem Cortes)</div>
                <div className="text-[11px] text-zinc-400 mt-0.5">
                  Mantém o vídeo completo em 9:16
                </div>
              </button>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <label className="flex items-center justify-between gap-2 p-3 rounded-xl bg-zinc-950/70 border border-zinc-800 cursor-pointer">
              <div>
                <div className="text-xs font-semibold text-zinc-100">Legendas no vídeo</div>
                <div className="text-[11px] text-zinc-500">
                  {includeSubtitles ? 'Sincronia Whisper ativa' : 'Vídeo limpo sem legendas'}
                </div>
              </div>
              <input
                type="checkbox"
                checked={includeSubtitles}
                onChange={(e) => setIncludeSubtitles(e.target.checked)}
                className="w-4 h-4 accent-violet-500"
              />
            </label>

            <label className="flex items-center justify-between gap-2 p-3 rounded-xl bg-zinc-950/70 border border-zinc-800 cursor-pointer">
              <div className="min-w-0">
                <div className="text-xs font-semibold text-zinc-100 flex items-center gap-1">
                  <LayoutTemplate className="w-3.5 h-3.5 text-violet-400 shrink-0" />
                  Template da Página
                </div>
                <div className="text-[11px] text-zinc-500 truncate">
                  {activeProfile ? `${activeProfile.name} (${activeProfile.handle})` : 'Nenhuma página'}
                </div>
              </div>
              <input
                type="checkbox"
                checked={templateEnabled}
                onChange={(e) => togglePageTemplate(e.target.checked)}
                className="w-4 h-4 accent-violet-500"
              />
            </label>
          </div>

          <div className="rounded-xl bg-zinc-950/70 border border-zinc-800 p-3 space-y-2.5">
            <label className="flex items-center justify-between gap-2 cursor-pointer">
              <div>
                <div className="text-xs font-semibold text-emerald-300">
                  Recorte Inteligente (remover cabeçalhos/bordas de outras páginas)
                </div>
                <div className="text-[11px] text-zinc-500">
                  Detecta automaticamente onde o vídeo se move e corta fora cards estáticos, @arrobas e faixas brancas/pretas.
                </div>
              </div>
              <input
                type="checkbox"
                checked={autoCropStatic}
                onChange={(e) => setAutoCropStatic(e.target.checked)}
                className="w-4 h-4 accent-emerald-500 shrink-0"
              />
            </label>
            <div className="grid grid-cols-2 gap-3 pt-1">
              <div>
                <label className="block text-[11px] text-zinc-400 mb-0.5">
                  Corte extra topo ({trimTopPct}%)
                </label>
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
                <label className="block text-[11px] text-zinc-400 mb-0.5">
                  Corte extra base ({trimBottomPct}%)
                </label>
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
          </div>

          {templateEnabled && (
            <div className="p-3.5 rounded-xl bg-violet-500/10 border border-violet-500/30 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label className="text-xs font-semibold text-violet-200">
                  Card da Página (Vídeo Grande 1080px + Texto Apelativo)
                </label>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={async () => {
                      setGeneratingHook(true)
                      try {
                        const res = await api.generateViralHook({
                          title: sourceInput.trim(),
                          niche: activeProfile?.theme || 'geral',
                        })
                        if (res.headline) setHeaderText(res.headline)
                      } catch (err) {
                        notify(err.message, 'error')
                      } finally {
                        setGeneratingHook(false)
                      }
                    }}
                    disabled={generatingHook}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/40 text-amber-200 text-[11px] font-semibold cursor-pointer disabled:opacity-50"
                  >
                    {generatingHook ? <Loader2 className="w-3 h-3 animate-spin" /> : <Sparkles className="w-3 h-3" />}
                    Sugerir Texto Apelativo IA
                  </button>
                  {!activeProfile && (
                    <button
                      onClick={onGoPages}
                      className="text-[11px] text-violet-300 underline cursor-pointer"
                    >
                      Criar página primeiro
                    </button>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-3 gap-1.5">
                <button
                  type="button"
                  onClick={() => setCardTheme('light')}
                  className={`py-1.5 px-2 rounded-lg text-[11px] font-semibold border cursor-pointer ${
                    cardTheme === 'light'
                      ? 'bg-white text-zinc-900 border-violet-400'
                      : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  ☀️ Fundo Branco · Texto Preto
                </button>
                <button
                  type="button"
                  onClick={() => setCardTheme('dark')}
                  className={`py-1.5 px-2 rounded-lg text-[11px] font-semibold border cursor-pointer ${
                    cardTheme === 'dark'
                      ? 'bg-zinc-800 text-white border-violet-400'
                      : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  🌙 Fundo Preto · Texto Branco
                </button>
                <button
                  type="button"
                  onClick={() => setCardTheme('')}
                  className={`py-1.5 px-2 rounded-lg text-[11px] font-semibold border cursor-pointer ${
                    cardTheme === ''
                      ? 'bg-violet-600/25 text-violet-200 border-violet-400'
                      : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  Usar Cor da Página
                </button>
              </div>

              <label className="flex items-center justify-between gap-2 text-xs text-amber-200 cursor-pointer">
                <span>Gerar texto apelativo automático com IA se o campo abaixo ficar vazio</span>
                <input
                  type="checkbox"
                  checked={autoViralHeader}
                  onChange={(e) => setAutoViralHeader(e.target.checked)}
                  className="accent-amber-500"
                />
              </label>

              <textarea
                rows={2}
                value={headerText}
                onChange={(e) => setHeaderText(e.target.value)}
                placeholder="Deixe vazio para a IA gerar um texto chamativo automático ou digite sua frase..."
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm resize-none"
              />
            </div>
          )}
        </div>

        {/* Bloco 3: Curadoria (apenas se modo = Cortes) */}
        {mode === 'clips' && (
          <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <span className="w-5 h-5 rounded-md bg-violet-600/20 text-violet-300 text-xs font-bold flex items-center justify-center">
                C
              </span>
              Curadoria Inteligente
            </h2>

            <div className="grid grid-cols-2 gap-2">
              {PRESET_LIST.map((item) => (
                <button
                  key={item.id}
                  onClick={() => setPreset(item.id)}
                  className={`text-left p-2.5 rounded-xl border transition-all cursor-pointer ${
                    preset === item.id
                      ? 'bg-violet-500/15 border-violet-500 text-zinc-100'
                      : 'bg-zinc-950/60 border-zinc-800 text-zinc-400 hover:border-zinc-700'
                  }`}
                >
                  <div className="font-medium text-xs text-zinc-100">{item.name}</div>
                  <div className="text-[11px] text-zinc-500 mt-0.5">{item.desc}</div>
                </button>
              ))}
            </div>

            <input
              type="text"
              value={focus}
              onChange={(e) => setFocus(e.target.value)}
              placeholder="O que priorizar (opcional): momentos engraçados, dicas práticas, reações..."
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-sm focus:outline-none focus:border-violet-500"
            />

            <div>
              <button
                onClick={() => setShowAdvanced(!showAdvanced)}
                className="inline-flex items-center gap-1.5 text-xs text-zinc-400 hover:text-zinc-200 cursor-pointer"
              >
                {showAdvanced ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                Ajustes avançados ({maxClips} cortes · {minDuration}s–{maxDuration}s)
              </button>

              {showAdvanced && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-3">
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Máx. cortes</label>
                    <input
                      type="number"
                      min={1}
                      max={20}
                      value={maxClips}
                      onChange={(e) => setMaxClips(e.target.value)}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-3 py-1.5 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Mín. (seg)</label>
                    <input
                      type="number"
                      min={5}
                      max={120}
                      value={minDuration}
                      onChange={(e) => setMinDuration(e.target.value)}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-3 py-1.5 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Máx. (seg)</label>
                    <input
                      type="number"
                      min={15}
                      max={180}
                      value={maxDuration}
                      onChange={(e) => setMaxDuration(e.target.value)}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-3 py-1.5 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-zinc-400 mb-1">Ignorar início (s)</label>
                    <input
                      type="number"
                      min={0}
                      value={skipStart}
                      onChange={(e) => setSkipStart(e.target.value)}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-3 py-1.5 text-sm"
                    />
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Botão Principal */}
        <div className="flex items-center justify-end">
          {running ? (
            <button
              onClick={handleStop}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-red-600 hover:bg-red-500 text-white font-semibold text-sm cursor-pointer"
            >
              <Square className="w-4 h-4 fill-current" />
              Parar Processamento
            </button>
          ) : (
            <button
              onClick={handleStart}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-8 py-3 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-white font-semibold text-sm shadow-lg shadow-violet-600/25 cursor-pointer"
            >
              <Play className="w-4 h-4 fill-current" />
              {mode === 'full_video' ? 'Processar Vídeo Inteiro' : 'Gerar Cortes Agora'}
            </button>
          )}
        </div>
      </div>

      {/* Monitor de Execução */}
      <div className="lg:col-span-5 space-y-5">
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-violet-400" />
              Monitor de Execução
            </h2>
            <span className="text-sm font-mono font-bold text-violet-400">
              {status?.percent ?? 0}%
            </span>
          </div>

          <div className="w-full h-2.5 rounded-full bg-zinc-800 overflow-hidden">
            <div
              className={`h-full transition-all duration-500 rounded-full ${
                status?.stage === 'error'
                  ? 'bg-red-500'
                  : status?.stage === 'done'
                  ? 'bg-emerald-500'
                  : 'bg-gradient-to-r from-violet-500 to-fuchsia-500'
              }`}
              style={{ width: `${status?.percent ?? 0}%` }}
            />
          </div>

          <div className="grid grid-cols-5 gap-1 text-center">
            {STAGES.map((st) => {
              const active = status?.stage === st.id
              return (
                <div
                  key={st.id}
                  className={`py-1.5 px-1 rounded-lg text-[10px] font-medium border ${
                    active
                      ? 'bg-violet-500/20 border-violet-500/60 text-violet-200'
                      : 'bg-zinc-950/60 border-zinc-800/80 text-zinc-500'
                  }`}
                >
                  {st.label}
                </div>
              )
            })}
          </div>

          <p className="text-xs text-zinc-300">
            {status?.message || 'Pronto para processar seu próximo vídeo.'}
          </p>

          {status?.error && (
            <div className="p-3 rounded-xl bg-red-950/60 border border-red-800/60 text-xs text-red-200">
              {status.error}
            </div>
          )}

          {status?.stage === 'done' && (status?.created_clips?.length || 0) > 0 && (
            <button
              onClick={onGoGallery}
              className="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold flex items-center justify-center gap-2 cursor-pointer"
            >
              <Film className="w-4 h-4" />
              Ir para Biblioteca ({status.created_clips.length} pronto{status.created_clips.length > 1 ? 's' : ''})
            </button>
          )}
        </div>

        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider flex items-center gap-2 text-zinc-400">
            <Terminal className="w-3.5 h-3.5" />
            Logs em tempo real
          </h3>
          <div className="h-72 overflow-y-auto rounded-xl bg-zinc-950 border border-zinc-800/90 p-3 font-mono text-[11px] text-zinc-400 space-y-1">
            {(status?.logs || []).length === 0 ? (
              <div className="text-zinc-600">Nenhum evento registrado ainda.</div>
            ) : (
              status.logs.map((line, i) => (
                <div key={i} className="leading-relaxed">
                  {line}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
    </div>
  )
}
