import { useRef, useState } from 'react'
import {
  Camera,
  Save,
  Upload,
  Trash2,
  Loader2,
  Layers,
  Type,
  Image as ImageIcon,
  Scissors,
} from 'lucide-react'
import { api } from '../api/client'
import VideoStudioEditor from '../components/VideoStudioEditor'

export default function StudioPage({
  settings,
  sourceInput,
  setSourceInput,
  onSettingsUpdated,
  notify,
}) {
  const [subTab, setSubTab] = useState('editor')
  const [studio, setStudio] = useState(settings.studio)
  const [brand, setBrand] = useState(settings.brand)
  const [frameUrl, setFrameUrl] = useState(null)
  const [loadingFrame, setLoadingFrame] = useState(false)
  const [saving, setSaving] = useState(false)
  const [logoTick, setLogoTick] = useState(Date.now())

  const containerRef = useRef(null)

  const handleLoadFrame = async () => {
    if (!sourceInput.trim()) {
      notify('Informe uma URL ou arquivo para gerar o preview.', 'error')
      return
    }
    setLoadingFrame(true)
    try {
      const res = await api.generatePreviewFrame(sourceInput.trim())
      setFrameUrl(res.frame_url)
      notify(`Frame carregado (${res.meta.width}x${res.meta.height})`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setLoadingFrame(false)
    }
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      await api.updateSettings('studio', studio)
      await api.updateSettings('brand', brand)
      await onSettingsUpdated()
      notify('Configurações do Estúdio salvas!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleLogoUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    try {
      const res = await api.uploadBrandLogo(file)
      setBrand(res.brand)
      setLogoTick(Date.now())
      await onSettingsUpdated()
      notify('Marca d’água enviada!')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleDeleteLogo = async () => {
    try {
      const res = await api.deleteBrandLogo()
      setBrand(res.brand)
      await onSettingsUpdated()
      notify('Marca d’água removida.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const startDrag = (boxKey, mode, e) => {
    e.preventDefault()
    e.stopPropagation()
    const rect = containerRef.current?.getBoundingClientRect()
    if (!rect) return
    const startX = e.clientX
    const startY = e.clientY
    const orig = { ...studio[boxKey] }

    const onMove = (ev) => {
      const dx = (ev.clientX - startX) / rect.width
      const dy = (ev.clientY - startY) / rect.height
      setStudio((prev) => {
        const next = { ...orig }
        if (mode === 'move') {
          next.x = Math.max(0, Math.min(1 - orig.w, orig.x + dx))
          next.y = Math.max(0, Math.min(1 - orig.h, orig.y + dy))
        } else {
          next.w = Math.max(0.12, Math.min(1 - orig.x, orig.w + dx))
          next.h = Math.max(0.12, Math.min(1 - orig.y, orig.h + dy))
        }
        return { ...prev, [boxKey]: next }
      })
    }

    const onUp = () => {
      window.removeEventListener('pointermove', onMove)
      window.removeEventListener('pointerup', onUp)
    }
    window.addEventListener('pointermove', onMove)
    window.addEventListener('pointerup', onUp)
  }

  const renderBox = (boxKey, label, colorClass) => {
    const box = studio[boxKey]
    return (
      <div
        onPointerDown={(e) => startDrag(boxKey, 'move', e)}
        style={{
          left: `${box.x * 100}%`,
          top: `${box.y * 100}%`,
          width: `${box.w * 100}%`,
          height: `${box.h * 100}%`,
        }}
        className={`absolute border-2 ${colorClass} cursor-move select-none rounded-md flex items-start justify-start`}
      >
        <span className="px-2 py-0.5 text-[11px] font-bold bg-black/75 text-white rounded-br-md">
          {label}
        </span>
        <div
          onPointerDown={(e) => startDrag(boxKey, 'resize', e)}
          className="absolute -right-2 -bottom-2 w-4 h-4 rounded-full bg-white border-2 border-zinc-900 cursor-nwse-resize"
        />
      </div>
    )
  }

  return (
    <div className="space-y-5">
      {/* Cabeçalho limpo separando Editor de Vídeo dos Padrões Globais */}
      <div className="rounded-2xl bg-zinc-900/75 border border-zinc-800 p-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setSubTab('editor')}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold cursor-pointer transition-all ${
              subTab === 'editor'
                ? 'bg-violet-600 text-white shadow-sm shadow-violet-600/30'
                : 'bg-zinc-950 border border-zinc-800 text-zinc-300 hover:text-white'
            }`}
          >
            <Scissors className="w-3.5 h-3.5" />
            Editor de Vídeos
          </button>

          <span className="hidden sm:inline-block h-5 w-px bg-zinc-800 mx-1" />
          <span className="text-[10px] uppercase tracking-wider text-zinc-500 font-semibold hidden md:inline">
            Padrões globais:
          </span>

          <div className="inline-flex flex-wrap gap-1 p-1 rounded-xl bg-zinc-950 border border-zinc-800/90">
            {[
              { id: 'crop', label: 'Enquadramento 9:16', icon: Layers },
              { id: 'subtitles', label: 'Aparência Legendas', icon: Type },
              { id: 'brand', label: 'Marca d’Água PNG', icon: ImageIcon },
            ].map((t) => {
              const Icon = t.icon
              return (
                <button
                  key={t.id}
                  onClick={() => setSubTab(t.id)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium cursor-pointer transition-all ${
                    subTab === t.id
                      ? 'bg-zinc-800 text-white'
                      : 'text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {t.label}
                </button>
              )
            })}
          </div>
        </div>

        {subTab !== 'editor' && (
          <button
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer"
          >
            <Save className="w-3.5 h-3.5" />
            {saving ? 'Salvando...' : 'Salvar Padrões Globais'}
          </button>
        )}
      </div>

      {/* Sub-aba 0: Editor de Vídeo interativo */}
      {subTab === 'editor' && <VideoStudioEditor notify={notify} />}

      {/* Sub-aba 1: Cropper */}
      {subTab === 'crop' && (
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
          <div className="flex flex-col sm:flex-row gap-2.5">
            <input
              type="text"
              value={sourceInput}
              onChange={(e) => setSourceInput(e.target.value)}
              placeholder="Caminho do vídeo local ou URL para capturar frame de referência..."
              className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-sm"
            />
            <button
              onClick={handleLoadFrame}
              disabled={loadingFrame}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-sm font-medium cursor-pointer shrink-0"
            >
              {loadingFrame ? <Loader2 className="w-4 h-4 animate-spin" /> : <Camera className="w-4 h-4" />}
              Capturar Frame
            </button>
          </div>

          <div className="flex flex-wrap gap-2">
            {[
              { id: 'full', label: 'Tela Cheia 9:16' },
              { id: 'split', label: 'Split Conteúdo + Webcam' },
              { id: 'blur', label: 'Fundo Desfocado (Blur)' },
            ].map((m) => (
              <button
                key={m.id}
                onClick={() => setStudio({ ...studio, layout: m.id })}
                className={`px-3.5 py-2 rounded-xl text-xs font-semibold cursor-pointer border ${
                  studio.layout === m.id
                    ? 'bg-violet-600/20 border-violet-500 text-white'
                    : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>

          <div
            ref={containerRef}
            className="relative aspect-video max-w-4xl mx-auto w-full rounded-xl overflow-hidden bg-zinc-950 border border-zinc-800 select-none"
          >
            {frameUrl ? (
              <img
                src={frameUrl}
                alt="Preview do vídeo"
                className="w-full h-full object-contain pointer-events-none"
              />
            ) : (
              <div className="w-full h-full flex flex-col items-center justify-center text-zinc-500 text-sm gap-2">
                <Camera className="w-8 h-8 opacity-40" />
                <span>Capture um frame do vídeo para posicionar os recortes</span>
              </div>
            )}

            {studio.layout !== 'blur' &&
              renderBox('content_crop', 'Conteúdo', 'border-violet-400 bg-violet-500/15')}
            {studio.layout === 'split' &&
              renderBox('webcam_crop', 'Webcam', 'border-emerald-400 bg-emerald-500/15')}
          </div>

          {studio.layout === 'split' && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 max-w-4xl mx-auto pt-2">
              <div>
                <label className="block text-xs text-zinc-400 mb-1">
                  Proporção Conteúdo ({Math.round(studio.split_ratio * 100)}%)
                </label>
                <input
                  type="range"
                  min="0.4"
                  max="0.72"
                  step="0.02"
                  value={studio.split_ratio}
                  onChange={(e) => setStudio({ ...studio, split_ratio: parseFloat(e.target.value) })}
                  className="w-full accent-violet-500"
                />
              </div>
              <div>
                <label className="block text-xs text-zinc-400 mb-1">Posição da Webcam</label>
                <select
                  value={studio.webcam_position}
                  onChange={(e) => setStudio({ ...studio, webcam_position: e.target.value })}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
                >
                  <option value="bottom">Embaixo</option>
                  <option value="top">Em cima</option>
                </select>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Sub-aba 2: Legendas */}
      {subTab === 'subtitles' && (
        <div className="max-w-2xl rounded-2xl bg-zinc-900/70 border border-zinc-800 p-6 space-y-5">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">Aparência Padrão das Legendas</h3>
            <label className="inline-flex items-center gap-2 text-xs text-zinc-300 cursor-pointer">
              <input
                type="checkbox"
                checked={studio.subtitle_enabled}
                onChange={(e) => setStudio({ ...studio, subtitle_enabled: e.target.checked })}
                className="accent-violet-500"
              />
              Ativadas por padrão
            </label>
          </div>

          <div className="grid grid-cols-3 gap-3">
            {[
              { id: 'highlight', label: 'Destaque (Karaokê)' },
              { id: 'classic', label: 'Clássico' },
              { id: 'minimal', label: 'Minimalista' },
            ].map((st) => (
              <button
                key={st.id}
                onClick={() => setStudio({ ...studio, subtitle_style: st.id })}
                className={`py-3 rounded-xl text-xs font-semibold border cursor-pointer ${
                  studio.subtitle_style === st.id
                    ? 'bg-violet-500/20 border-violet-500 text-white'
                    : 'bg-zinc-950 border-zinc-800 text-zinc-400'
                }`}
              >
                {st.label}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Tamanho da fonte</label>
              <input
                type="number"
                min={12}
                max={30}
                value={studio.subtitle_font_size}
                onChange={(e) => setStudio({ ...studio, subtitle_font_size: Number(e.target.value) })}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Cor Base</label>
              <input
                type="color"
                value={studio.subtitle_color}
                onChange={(e) => setStudio({ ...studio, subtitle_color: e.target.value })}
                className="w-full h-10 rounded-xl bg-zinc-950 border border-zinc-800 p-1 cursor-pointer"
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Cor Destaque</label>
              <input
                type="color"
                value={studio.highlight_color}
                onChange={(e) => setStudio({ ...studio, highlight_color: e.target.value })}
                className="w-full h-10 rounded-xl bg-zinc-950 border border-zinc-800 p-1 cursor-pointer"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-zinc-400 mb-1">Posição vertical</label>
            <select
              value={studio.subtitle_position}
              onChange={(e) => setStudio({ ...studio, subtitle_position: e.target.value })}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2.5 text-sm"
            >
              <option value="bottom">Inferior (acima dos ícones do Reels/TikTok)</option>
              <option value="center">Centro da tela</option>
            </select>
          </div>
        </div>
      )}

      {/* Sub-aba 3: Marca d'Água */}
      {subTab === 'brand' && (
        <div className="max-w-2xl rounded-2xl bg-zinc-900/70 border border-zinc-800 p-6 space-y-5">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">Marca d’Água Flutuante (PNG)</h3>
            <label className="inline-flex items-center gap-2 text-xs text-zinc-300 cursor-pointer">
              <input
                type="checkbox"
                checked={brand.enabled}
                onChange={(e) => setBrand({ ...brand, enabled: e.target.checked })}
                className="accent-violet-500"
              />
              Exibir marca d’água
            </label>
          </div>

          <div className="flex items-center gap-4">
            {brand.logo_filename ? (
              <img
                src={`/api/settings/brand/logo?t=${logoTick}`}
                alt="Marca d'água"
                className="w-16 h-16 object-contain rounded-xl bg-zinc-950 border border-zinc-800 p-1.5"
              />
            ) : (
              <div className="w-16 h-16 rounded-xl bg-zinc-950 border border-zinc-800 flex items-center justify-center text-zinc-600 text-xs">
                Sem PNG
              </div>
            )}
            <div className="flex gap-2">
              <label className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-medium cursor-pointer">
                <Upload className="w-3.5 h-3.5" />
                Enviar PNG
                <input type="file" accept=".png,.webp" onChange={handleLogoUpload} className="hidden" />
              </label>
              {brand.logo_filename && (
                <button
                  onClick={handleDeleteLogo}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-red-950/70 hover:bg-red-900/70 text-red-300 text-xs font-medium cursor-pointer"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  Remover
                </button>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Posição</label>
              <select
                value={brand.position}
                onChange={(e) => setBrand({ ...brand, position: e.target.value })}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
              >
                <option value="top-right">Topo Dir.</option>
                <option value="top-left">Topo Esq.</option>
                <option value="bottom-right">Base Dir.</option>
                <option value="bottom-left">Base Esq.</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">
                Escala ({Math.round(brand.scale * 100)}%)
              </label>
              <input
                type="range"
                min="0.08"
                max="0.35"
                step="0.01"
                value={brand.scale}
                onChange={(e) => setBrand({ ...brand, scale: parseFloat(e.target.value) })}
                className="w-full accent-violet-500"
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">
                Opacidade ({Math.round(brand.opacity * 100)}%)
              </label>
              <input
                type="range"
                min="0.2"
                max="1"
                step="0.05"
                value={brand.opacity}
                onChange={(e) => setBrand({ ...brand, opacity: parseFloat(e.target.value) })}
                className="w-full accent-violet-500"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
