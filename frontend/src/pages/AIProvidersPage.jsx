import { useEffect, useState } from 'react'
import { Cpu, Mic, Save, PlugZap, RefreshCw, Loader2, CheckCircle2, AlertCircle, BookOpen } from 'lucide-react'
import { api } from '../api/client'
import PhaiGuideModal from '../components/PhaiGuideModal'

const AI_PROVIDERS = [
  { id: 'ollama', name: 'Ollama (Local)', desc: '100% gratuito e privado no seu PC' },
  { id: 'gemini', name: 'Google Gemini', desc: 'Rápido, ótimo em PT-BR e janelas longas' },
  { id: 'groq', name: 'Groq Cloud', desc: 'Llama 3.3 ultrarrápido via API' },
  { id: 'openai', name: 'OpenAI', desc: 'GPT-4o-mini / GPT-4o' },
  { id: 'custom', name: 'OpenAI Compatível', desc: 'OpenRouter, LM Studio, DeepSeek, etc.' },
]

export default function AIProvidersPage({ settings, onSettingsUpdated, notify }) {
  const [ai, setAi] = useState(settings.ai)
  const [transcription, setTranscription] = useState(settings.transcription)
  const [ollamaModels, setOllamaModels] = useState([])
  const [geminiModels, setGeminiModels] = useState([])
  const [loadingGemini, setLoadingGemini] = useState(false)
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState(null)
  const [saving, setSaving] = useState(false)
  const [showPhaiGuide, setShowPhaiGuide] = useState(false)

  const fetchOllama = async (url) => {
    try {
      const res = await api.getOllamaModels(url || ai.ollama_url)
      setOllamaModels(res.models || [])
    } catch {
      setOllamaModels([])
    }
  }

  const fetchGeminiModels = async () => {
    if (!ai.gemini_api_key?.trim()) {
      notify('Informe a Google Gemini API Key primeiro.', 'error')
      return
    }
    setLoadingGemini(true)
    try {
      const res = await api.getGeminiModels(ai.gemini_api_key.trim())
      const list = res.models || []
      setGeminiModels(list)
      if (list.length > 0) {
        if (!list.includes(ai.gemini_model)) {
          const preferred = list.find((m) => m.includes('flash')) || list[0]
          setAi((prev) => ({ ...prev, gemini_model: preferred }))
        }
        notify(`${list.length} modelo(s) Gemini disponíveis carregados!`)
      } else {
        notify('Nenhum modelo retornado para essa chave.', 'error')
      }
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setLoadingGemini(false)
    }
  }

  useEffect(() => {
    fetchOllama(ai.ollama_url)
  }, [])

  const handleSave = async () => {
    setSaving(true)
    try {
      await api.updateSettings('ai', ai)
      await api.updateSettings('transcription', transcription)
      await onSettingsUpdated()
      notify('Configurações de IA e Transcrição salvas!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleTest = async () => {
    setTesting(true)
    setTestResult(null)
    try {
      const res = await api.testAI(ai)
      setTestResult(res)
      notify(res.message, res.ok ? 'success' : 'error')
    } catch (err) {
      setTestResult({ ok: false, message: err.message })
      notify(err.message, 'error')
    } finally {
      setTesting(false)
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Provedor de Curadoria */}
      <div className="lg:col-span-7 rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-5">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold flex items-center gap-2">
            <Cpu className="w-4 h-4 text-violet-400" />
            Provedor de IA para Curadoria (Híbrido)
          </h2>
          <button
            onClick={handleTest}
            disabled={testing}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold cursor-pointer"
          >
            {testing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <PlugZap className="w-3.5 h-3.5 text-amber-400" />}
            Testar Conexão
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          {AI_PROVIDERS.map((p) => (
            <button
              key={p.id}
              onClick={() => setAi({ ...ai, provider: p.id })}
              className={`text-left p-3 rounded-xl border transition-all cursor-pointer ${
                ai.provider === p.id
                  ? 'bg-violet-500/15 border-violet-500'
                  : 'bg-zinc-950/60 border-zinc-800 hover:border-zinc-700'
              }`}
            >
              <div className="font-medium text-sm text-zinc-100">{p.name}</div>
              <div className="text-xs text-zinc-400 mt-0.5">{p.desc}</div>
            </button>
          ))}
        </div>

        {ai.provider === 'ollama' && (
          <div className="space-y-3 pt-2">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">URL do Ollama</label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={ai.ollama_url}
                  onChange={(e) => setAi({ ...ai, ollama_url: e.target.value })}
                  className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
                />
                <button
                  onClick={() => fetchOllama(ai.ollama_url)}
                  className="px-3 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs cursor-pointer"
                  title="Atualizar modelos instalados"
                >
                  <RefreshCw className="w-4 h-4" />
                </button>
              </div>
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Modelo local</label>
              {ollamaModels.length > 0 ? (
                <select
                  value={ai.ollama_model}
                  onChange={(e) => setAi({ ...ai, ollama_model: e.target.value })}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
                >
                  {ollamaModels.map((m) => (
                    <option key={m} value={m}>
                      {m}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="text"
                  value={ai.ollama_model}
                  onChange={(e) => setAi({ ...ai, ollama_model: e.target.value })}
                  placeholder="Ex.: llama3.1:8b ou gemma3:4b"
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
                />
              )}
            </div>
          </div>
        )}

        {ai.provider === 'gemini' && (
          <div className="space-y-3 pt-2">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Google Gemini API Key</label>
              <input
                type="password"
                value={ai.gemini_api_key}
                onChange={(e) => setAi({ ...ai, gemini_api_key: e.target.value })}
                placeholder="AIza..."
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Modelo Gemini</label>
              <div className="flex gap-2">
                {geminiModels.length > 0 ? (
                  <select
                    value={ai.gemini_model}
                    onChange={(e) => setAi({ ...ai, gemini_model: e.target.value })}
                    className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
                  >
                    {geminiModels.map((m) => (
                      <option key={m} value={m}>
                        {m}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="text"
                    value={ai.gemini_model}
                    onChange={(e) => setAi({ ...ai, gemini_model: e.target.value })}
                    placeholder="Ex.: gemini-3.8-flash"
                    className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
                  />
                )}
                <button
                  onClick={fetchGeminiModels}
                  disabled={loadingGemini}
                  className="px-3 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs cursor-pointer shrink-0 inline-flex items-center gap-1.5"
                  title="Listar modelos disponíveis na sua API Key"
                >
                  <RefreshCw className={`w-4 h-4 ${loadingGemini ? 'animate-spin' : ''}`} />
                  Listar
                </button>
              </div>
            </div>
          </div>
        )}

        {ai.provider === 'groq' && (
          <div className="space-y-3 pt-2">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Groq API Key</label>
              <input
                type="password"
                value={ai.groq_api_key}
                onChange={(e) => setAi({ ...ai, groq_api_key: e.target.value })}
                placeholder="gsk_..."
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Modelo Groq</label>
              <input
                type="text"
                value={ai.groq_model}
                onChange={(e) => setAi({ ...ai, groq_model: e.target.value })}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
          </div>
        )}

        {ai.provider === 'openai' && (
          <div className="space-y-3 pt-2">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">OpenAI API Key</label>
              <input
                type="password"
                value={ai.openai_api_key}
                onChange={(e) => setAi({ ...ai, openai_api_key: e.target.value })}
                placeholder="sk-..."
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Modelo OpenAI</label>
              <input
                type="text"
                value={ai.openai_model}
                onChange={(e) => setAi({ ...ai, openai_model: e.target.value })}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
          </div>
        )}

        {ai.provider === 'custom' && (
          <div className="space-y-3 pt-2">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Base URL (OpenAI-compat)</label>
              <input
                type="text"
                value={ai.custom_base_url}
                onChange={(e) => setAi({ ...ai, custom_base_url: e.target.value })}
                placeholder="https://openrouter.ai/api/v1"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">API Key</label>
              <input
                type="password"
                value={ai.custom_api_key}
                onChange={(e) => setAi({ ...ai, custom_api_key: e.target.value })}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Nome do Modelo</label>
              <input
                type="text"
                value={ai.custom_model}
                onChange={(e) => setAi({ ...ai, custom_model: e.target.value })}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
          </div>
        )}

        {testResult && (
          <div
            className={`p-3 rounded-xl border text-xs flex items-center gap-2 ${
              testResult.ok
                ? 'bg-emerald-950/50 border-emerald-800 text-emerald-200'
                : 'bg-red-950/50 border-red-800 text-red-200'
            }`}
          >
            {testResult.ok ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
            <span>{testResult.message}</span>
          </div>
        )}
      </div>

      {/* Transcrição */}
      <div className="lg:col-span-5 space-y-5">
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
          <h2 className="text-base font-semibold flex items-center gap-2">
            <Mic className="w-4 h-4 text-violet-400" />
            Motor de Transcrição
          </h2>

          <div>
            <label className="block text-xs text-zinc-400 mb-1">Provedor</label>
            <select
              value={transcription.provider}
              onChange={(e) => setTranscription({ ...transcription, provider: e.target.value })}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2.5 text-sm"
            >
              <option value="local_whisper">Whisper Local (faster-whisper — sincronia cravada, recomendado)</option>
              <option value="groq_whisper">Groq Whisper Cloud (whisper-large-v3-turbo · sincronia precisa)</option>
              <option value="openai_whisper">OpenAI Whisper Cloud (whisper-1 · sincronia precisa)</option>
              <option value="gemini_audio">Google Gemini Audio (experimental — menor precisão de tempo)</option>
            </select>
          </div>

          {transcription.provider === 'local_whisper' && (
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Tamanho do modelo Whisper</label>
              <select
                value={transcription.whisper_model}
                onChange={(e) => setTranscription({ ...transcription, whisper_model: e.target.value })}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              >
                <option value="large-v3-turbo">large-v3-turbo (Máxima precisão PT-BR — recomendado)</option>
                <option value="medium">medium (alta precisão)</option>
                <option value="small">small (mais leve, menos preciso)</option>
                <option value="base">base (rápido)</option>
                <option value="tiny">tiny (muito rápido, básico)</option>
              </select>
            </div>
          )}

          <div>
            <label className="block text-xs text-zinc-400 mb-1">Idioma do vídeo</label>
            <select
              value={transcription.language}
              onChange={(e) => setTranscription({ ...transcription, language: e.target.value })}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
            >
              <option value="auto">Detectar automaticamente</option>
              <option value="pt">Português (pt)</option>
              <option value="en">Inglês (en)</option>
              <option value="es">Espanhol (es)</option>
            </select>
          </div>

          <p className="text-xs text-zinc-500 leading-relaxed">
            Dica: se você não tiver GPU NVIDIA ou quiser transcrição em poucos segundos, selecione{' '}
            <strong className="text-zinc-300">Groq Whisper Cloud</strong> e informe sua chave Groq ao lado.
          </p>

          <div className="pt-2 border-t border-zinc-800 space-y-3">
            <div className="text-xs font-bold text-zinc-200">
              🎨 Motores de Imagem IA (Nano Banana, FLUX Grátis & Pré-Pagos)
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <label className="text-xs font-semibold text-orange-300">
                  Cloudflare Workers AI FLUX (GRÁTIS 10k/dia · ~3s · sem cartão!)
                </label>
                <a
                  href="https://dash.cloudflare.com/?to=/:account/ai/workers-ai"
                  target="_blank"
                  rel="noreferrer"
                  className="text-[11px] text-sky-300 hover:text-sky-200 underline"
                >
                  Pegar Account ID + Token grátis
                </a>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <input
                  type="text"
                  value={ai.cf_account_id || ''}
                  onChange={(e) => setAi({ ...ai, cf_account_id: e.target.value })}
                  placeholder="Cloudflare Account ID"
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                />
                <input
                  type="password"
                  value={ai.cf_api_token || ''}
                  onChange={(e) => setAi({ ...ai, cf_api_token: e.target.value })}
                  placeholder="Cloudflare Workers AI Token"
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <label className="text-xs font-semibold text-amber-300">
                  HuggingFace Token (GRÁTIS · FLUX + Vídeo Real Wan 2.2 / LTX ZeroGPU · sem cartão)
                </label>
                <a
                  href="https://huggingface.co/settings/tokens"
                  target="_blank"
                  rel="noreferrer"
                  className="text-[11px] text-sky-300 hover:text-sky-200 underline"
                >
                  Criar token grátis
                </a>
              </div>
              <input
                type="password"
                value={ai.hf_api_key || ''}
                onChange={(e) => setAi({ ...ai, hf_api_key: e.target.value })}
                placeholder="hf_... (libera FLUX + cota diária grátis de vídeo Wan 2.2 / LTX-Video!)"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
              />
            </div>

            <div className="rounded-xl bg-[#FF5A36]/10 border border-[#FF5A36]/40 p-3.5 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label className="text-xs font-bold text-[#F4F1EA]">
                  🎬 Phai-M1 · Vídeo Real 9:16 + Áudio Nativo (4Paradigm / Phanthy · API Grátis MyRikko)
                </label>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setShowPhaiGuide(true)}
                    className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-md bg-zinc-900 hover:bg-zinc-800 border border-[#FF5A36]/50 text-[#F4F1EA] text-[11px] font-bold cursor-pointer"
                    title="Abrir passo a passo ilustrado com capturas reais de tela"
                  >
                    <BookOpen className="w-3 h-3 text-[#FF5A36]" />
                    Guia com Imagens
                  </button>
                  <a
                    href="https://myrikko.ai/models/phanthy/phai-m1"
                    target="_blank"
                    rel="noreferrer"
                    className="px-2 py-0.5 rounded-md bg-[#FF5A36] hover:bg-[#e84c2a] text-white text-[11px] font-bold"
                  >
                    Pegar API Key Grátis ↗
                  </a>
                  <a
                    href="https://phai.phanthy.com/console"
                    target="_blank"
                    rel="noreferrer"
                    className="text-[11px] text-sky-300 hover:text-sky-200 underline"
                  >
                    Console Web Phai-M1
                  </a>
                  <a
                    href="https://huggingface.co/PhaiModelLab/Phai-M1"
                    target="_blank"
                    rel="noreferrer"
                    className="text-[11px] text-zinc-400 hover:text-zinc-200 underline"
                  >
                    Pesos 22B (HF)
                  </a>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <input
                  type="password"
                  value={ai.phai_api_key || ''}
                  onChange={(e) => setAi({ ...ai, phai_api_key: e.target.value })}
                  placeholder="Cole sua MyRikko / Phai API Key (grátis)..."
                  className="sm:col-span-2 w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                />
                <select
                  value={ai.phai_resolution || '720p'}
                  onChange={(e) => setAi({ ...ai, phai_resolution: e.target.value })}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                  title="Resolução padrão dos vídeos gerados na Phai-M1"
                >
                  <option value="480p">480p (Mais rápido · 512×896)</option>
                  <option value="720p">720p (Recomendado · 704×1280)</option>
                  <option value="1080p">1080p (Full HD · 1088×1920)</option>
                </select>
              </div>
              <input
                type="url"
                value={ai.phai_base_url || 'https://myrikko.ai/api/v3'}
                onChange={(e) => setAi({ ...ai, phai_base_url: e.target.value })}
                placeholder="https://myrikko.ai/api/v3 (padrão oficial — ou URL de instância própria Ark/Phai)"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-1.5 text-[11px] text-zinc-400 font-mono"
              />
              <p className="text-[10px] text-zinc-300/85 leading-relaxed">
                Gera vídeos 9:16 de <strong>5 a 20 segundos</strong> com <strong>áudio estéreo sincronizado nativo</strong> (fala, SFX e ambiente) direto na nuvem — sem precisar de GPU NVIDIA de 48GB local! Funciona em Texto→Vídeo, Foto→Vídeo e também entra na cascata automática.
              </p>
            </div>

            <div className="rounded-xl bg-emerald-950/20 border border-emerald-500/30 p-3 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label className="text-xs font-semibold text-emerald-300">
                  🚀 Servidor Colab GPU Grátis (LTX-Video / Wan 2.2 · Vídeo Real Ilimitado)
                </label>
                <div className="flex items-center gap-2">
                  <a
                    href="/api/ai-series/colab-notebook"
                    download="ClipForge_Free_GPU_Video_Server.ipynb"
                    className="px-2 py-0.5 rounded-md bg-emerald-600/25 hover:bg-emerald-600/40 border border-emerald-500/40 text-[11px] font-semibold text-emerald-200"
                  >
                    Baixar Notebook (.ipynb)
                  </a>
                  <a
                    href="https://colab.research.google.com/"
                    target="_blank"
                    rel="noreferrer"
                    className="text-[11px] text-sky-300 hover:text-sky-200 underline"
                  >
                    Abrir Colab
                  </a>
                </div>
              </div>
              <input
                type="url"
                value={ai.colab_video_url || ''}
                onChange={(e) => setAi({ ...ai, colab_video_url: e.target.value })}
                placeholder="https://xxxx.trycloudflare.com (URL gerada ao rodar o notebook no Colab GPU T4)"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
              />
              <input
                type="text"
                value={ai.hf_video_space || ''}
                onChange={(e) => setAi({ ...ai, hf_video_space: e.target.value })}
                placeholder="Space HuggingFace opcional (vazio = padrão Wan-AI/Wan2.2-I2V-A14B -> LTX-Video)"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
              />
              <p className="text-[10px] text-zinc-400 leading-relaxed">
                Quando a cota nuvem acabar ou o Colab estiver desligado, o ClipForge usa automaticamente o{' '}
                <strong className="text-zinc-200">Motor Local 3D Parallax + Atmosfera</strong> sem travar!
              </p>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <label className="text-xs font-semibold text-yellow-300">
                  OpenRouter Key (🍌 Nano Banana & Pro c/ crédito pré-pago · 0 surpresas!)
                </label>
                <a
                  href="https://openrouter.ai/keys"
                  target="_blank"
                  rel="noreferrer"
                  className="text-[11px] text-sky-300 hover:text-sky-200 underline"
                >
                  openrouter.ai/keys
                </a>
              </div>
              <input
                type="password"
                value={ai.openrouter_api_key || ''}
                onChange={(e) => setAi({ ...ai, openrouter_api_key: e.target.value })}
                placeholder="sk-or-... (roda Google Nano Banana c/ limite fixo pré-pago, sem billing Google Cloud!)"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <label className="text-xs font-semibold text-cyan-300">
                  Together AI Key (opcional · FLUX.1-schnell ~2s)
                </label>
                <a
                  href="https://api.together.xyz/settings/api-keys"
                  target="_blank"
                  rel="noreferrer"
                  className="text-[11px] text-sky-300 hover:text-sky-200 underline"
                >
                  api.together.xyz
                </a>
              </div>
              <input
                type="password"
                value={ai.together_api_key || ''}
                onChange={(e) => setAi({ ...ai, together_api_key: e.target.value })}
                placeholder="Cole sua Together AI Key (opcional)"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <label className="text-xs font-semibold text-fuchsia-300">
                  fal.ai API Key (opcional · Nano Banana, FLUX Dev e Vídeo IA LTX-Video)
                </label>
                <a
                  href="https://fal.ai/dashboard/keys"
                  target="_blank"
                  rel="noreferrer"
                  className="text-[11px] text-sky-300 hover:text-sky-200 underline"
                >
                  Pegar chave fal.ai
                </a>
              </div>
              <input
                type="password"
                value={ai.fal_api_key || ''}
                onChange={(e) => setAi({ ...ai, fal_api_key: e.target.value })}
                placeholder="Cole sua fal.ai Key (opcional)"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <label className="text-xs font-semibold text-emerald-300">
                  Pollinations API Key (opcional · remove espera de 45s do plano grátis)
                </label>
                <a
                  href="https://enter.pollinations.ai"
                  target="_blank"
                  rel="noreferrer"
                  className="text-[11px] text-sky-300 hover:text-sky-200 underline"
                >
                  enter.pollinations.ai
                </a>
              </div>
              <input
                type="password"
                value={ai.pollinations_api_key || ''}
                onChange={(e) => setAi({ ...ai, pollinations_api_key: e.target.value })}
                placeholder="Cole sua chave Pollinations (opcional)"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
              />
            </div>
          </div>

          <button
            onClick={handleSave}
            disabled={saving}
            className="w-full inline-flex items-center justify-center gap-2 py-2.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-sm font-semibold cursor-pointer"
          >
            <Save className="w-4 h-4" />
            {saving ? 'Salvando...' : 'Salvar Configurações'}
          </button>
        </div>
      </div>
      <PhaiGuideModal open={showPhaiGuide} onClose={() => setShowPhaiGuide(false)} />
    </div>
  )
}
