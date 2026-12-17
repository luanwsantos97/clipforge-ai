import { useEffect, useState } from 'react'
import {
  Languages,
  Sparkles,
  Save,
  Copy,
  Shuffle,
  Loader2,
  Plus,
  X,
  Tag,
} from 'lucide-react'
import { api } from '../api/client'

export default function ViralEnginePage({ settings, onSettingsUpdated, notify }) {
  const [viral, setViral] = useState(settings.viral || {})
  const [newTheme, setNewTheme] = useState('')
  const [saving, setSaving] = useState(false)
  const [genLoading, setGenLoading] = useState(false)
  const [sample, setSample] = useState(null)

  useEffect(() => {
    setViral(settings.viral || {})
  }, [settings.viral])

  const themesPt = viral.foreign_caption_themes_pt || []
  const similarity = Number(viral.foreign_caption_similarity ?? 75)

  const addTheme = () => {
    const cleaned = newTheme.trim().toUpperCase()
    if (!cleaned) return
    if (themesPt.includes(cleaned)) {
      setNewTheme('')
      return
    }
    setViral({ ...viral, foreign_caption_themes_pt: [...themesPt, cleaned] })
    setNewTheme('')
  }

  const removeTheme = (theme) => {
    setViral({
      ...viral,
      foreign_caption_themes_pt: themesPt.filter((t) => t !== theme),
    })
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      await api.updateSettings('viral', viral)
      await onSettingsUpdated()
      notify('Motor Viral salvo com sucesso!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleTestGenerate = async () => {
    setGenLoading(true)
    try {
      const res = await api.generateViralCaption({
        language: viral.foreign_caption_language || 'ja',
        custom_theme: viral.foreign_caption_custom_theme || '',
        similarity_percent: similarity,
        base_caption: viral.foreign_caption_base_text || '',
        themes_pt: themesPt,
      })
      setSample(res)
      notify(`Tema PT-BR: 『${res.theme}』 · Similaridade real: ${res.actual_similarity}%`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setGenLoading(false)
    }
  }

  const copyText = (txt) => {
    navigator.clipboard.writeText(txt)
    notify('Copiado!')
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Coluna Principal: Legenda Base + Similaridade + Temas PT-BR */}
      <div className="lg:col-span-8 space-y-5">
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <Languages className="w-4 h-4 text-amber-400" />
              Legenda Viral em Outro Idioma (Variação Controlada)
            </h2>
            <label className="inline-flex items-center gap-2 text-xs font-semibold text-zinc-200 cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(viral.foreign_caption_enabled)}
                onChange={(e) =>
                  setViral({ ...viral, foreign_caption_enabled: e.target.checked })
                }
                className="w-4 h-4 accent-amber-500"
              />
              Gerar automaticamente em cada vídeo
            </label>
          </div>

          <div>
            <label className="block text-xs text-zinc-400 mb-1.5">
              Legenda Base (quebras de linha, estrutura, #TVアニメ e emojis serão preservados)
            </label>
            <textarea
              rows={5}
              value={viral.foreign_caption_base_text || ''}
              onChange={(e) =>
                setViral({ ...viral, foreign_caption_base_text: e.target.value })
              }
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-xs text-zinc-200 font-mono leading-relaxed"
            />
          </div>

          <div className="p-3.5 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-2">
            <div className="flex items-center justify-between text-xs">
              <span className="text-zinc-300 font-medium">
                Fidelidade à Legenda Base (variação sutil sem descaracterizar)
              </span>
              <span className="font-mono font-bold text-amber-400">
                Manter ~{similarity}% · Variar ~{100 - similarity}%
              </span>
            </div>
            <input
              type="range"
              min="50"
              max="95"
              step="5"
              value={similarity}
              onChange={(e) =>
                setViral({ ...viral, foreign_caption_similarity: Number(e.target.value) })
              }
              className="w-full accent-amber-500"
            />
            <div className="flex justify-between text-[10px] text-zinc-500">
              <span>50% (mais criativo)</span>
              <span>75% (equilíbrio sutil — recomendado)</span>
              <span>95% (quase idêntico, nunca igual)</span>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Idioma do corpo</label>
              <select
                value={viral.foreign_caption_language || 'ja'}
                onChange={(e) =>
                  setViral({ ...viral, foreign_caption_language: e.target.value })
                }
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              >
                <option value="ja">Japonês (#TVアニメ — padrão)</option>
                <option value="ko">Coreano (#애니메이션)</option>
                <option value="es">Espanhol (#Anime)</option>
                <option value="en">Inglês (#TVAnime)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">
                Forçar tema em PT-BR (opcional — vazio = sorteio)
              </label>
              <input
                type="text"
                value={viral.foreign_caption_custom_theme || ''}
                onChange={(e) =>
                  setViral({ ...viral, foreign_caption_custom_theme: e.target.value })
                }
                placeholder="Ex.: AMBIÇÃO (vazio sorteia da lista abaixo)"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 pt-1">
            <button
              onClick={handleTestGenerate}
              disabled={genLoading}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-amber-600/20 hover:bg-amber-600/30 border border-amber-500/40 text-amber-200 text-xs font-semibold cursor-pointer"
            >
              {genLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Shuffle className="w-3.5 h-3.5" />}
              {genLoading ? 'Gerando...' : 'Testar Geração Agora'}
            </button>
            <button
              onClick={handleSave}
              disabled={saving}
              className="inline-flex items-center gap-2 px-5 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer ml-auto"
            >
              <Save className="w-3.5 h-3.5" />
              {saving ? 'Salvando...' : 'Salvar Alterações'}
            </button>
          </div>

          {sample && (
            <div className="rounded-xl bg-zinc-950 border border-amber-500/30 p-4 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-[11px] font-mono">
                  <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 font-bold">
                    『{sample.theme}』
                  </span>
                  <span className="text-zinc-400">
                    Similaridade real: <strong className="text-emerald-400">{sample.actual_similarity}%</strong> (meta {sample.similarity}%)
                  </span>
                </div>
                <button
                  onClick={() => copyText(sample.caption)}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs cursor-pointer"
                >
                  <Copy className="w-3 h-3" />
                  Copiar
                </button>
              </div>
              <p className="text-xs text-zinc-100 leading-relaxed whitespace-pre-wrap break-words">
                {sample.caption}
              </p>
            </div>
          )}
        </div>

        {/* Banco de Temas em PT-BR */}
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-3">
          <h3 className="text-sm font-semibold flex items-center gap-2">
            <Tag className="w-4 h-4 text-violet-400" />
            Banco de Temas em PT-BR para 『...』 ({themesPt.length})
          </h3>
          <p className="text-xs text-zinc-400">
            A cada vídeo publicado, um tema diferente desta lista é sorteado em PT-BR sem repetir os últimos 20.
          </p>

          <div className="flex gap-2">
            <input
              type="text"
              value={newTheme}
              onChange={(e) => setNewTheme(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && addTheme()}
              placeholder="Adicionar novo tema em PT-BR (ex.: LEALDADE, CORAGEM)..."
              className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
            />
            <button
              onClick={addTheme}
              className="inline-flex items-center gap-1 px-3.5 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              Adicionar
            </button>
          </div>

          <div className="flex flex-wrap gap-1.5 pt-1">
            {themesPt.map((t) => (
              <span
                key={t}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-zinc-950 border border-zinc-800 text-[11px] font-medium text-zinc-300"
              >
                {t}
                <button
                  onClick={() => removeTheme(t)}
                  className="text-zinc-500 hover:text-red-400 cursor-pointer"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Coluna Direita: Kit PT-BR e Revisão Ortográfica */}
      <div className="lg:col-span-4 space-y-5">
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
          <h3 className="text-sm font-semibold flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-violet-400" />
            Automações Complementares
          </h3>

          <label className="flex items-start gap-3 p-3.5 rounded-xl bg-zinc-950/70 border border-zinc-800 cursor-pointer">
            <input
              type="checkbox"
              checked={Boolean(viral.generate_publish_kit)}
              onChange={(e) =>
                setViral({ ...viral, generate_publish_kit: e.target.checked })
              }
              className="mt-1 accent-violet-500"
            />
            <div>
              <div className="text-sm font-medium text-zinc-100">
                Kit de Publicação PT-BR
              </div>
              <div className="text-xs text-zinc-400 mt-0.5">
                Gera 3 títulos virais, descrição com CTA e hashtags para cada vídeo na Biblioteca.
              </div>
            </div>
          </label>

          <label className="flex items-start gap-3 p-3.5 rounded-xl bg-zinc-950/70 border border-zinc-800 cursor-pointer">
            <input
              type="checkbox"
              checked={Boolean(viral.ai_proofread_subtitles)}
              onChange={(e) =>
                setViral({ ...viral, ai_proofread_subtitles: e.target.checked })
              }
              className="mt-1 accent-violet-500"
            />
            <div>
              <div className="text-sm font-medium text-zinc-100">
                Revisão Ortográfica IA nas Legendas
              </div>
              <div className="text-xs text-zinc-400 mt-0.5">
                Corrige acentos e pontuação das legendas do vídeo preservando 100% da sincronia acústica do Whisper.
              </div>
            </div>
          </label>
        </div>
      </div>
    </div>
  )
}
