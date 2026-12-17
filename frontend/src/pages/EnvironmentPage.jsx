import { useEffect, useState } from 'react'
import { Activity, CheckCircle2, XCircle, Trash2, RefreshCw, HardDrive } from 'lucide-react'
import { api } from '../api/client'

function formatBytes(bytes) {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  let i = 0
  let v = bytes
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024
    i++
  }
  return `${v.toFixed(1)} ${units[i]}`
}

export default function EnvironmentPage({ notify }) {
  const [env, setEnv] = useState(null)
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const data = await api.getEnvironment()
      setEnv(data)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleClearCache = async () => {
    if (!window.confirm('Limpar arquivos temporários e bases de revisão do cache?')) return
    try {
      const res = await api.clearCache()
      notify(`Cache limpo! ${formatBytes(res.freed_bytes)} liberados.`)
      await load()
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const Badge = ({ ok, label }) => (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
        ok
          ? 'bg-emerald-950/60 border-emerald-700/60 text-emerald-300'
          : 'bg-zinc-900 border-zinc-700 text-zinc-400'
      }`}
    >
      {ok ? <CheckCircle2 className="w-3.5 h-3.5" /> : <XCircle className="w-3.5 h-3.5" />}
      {label}
    </span>
  )

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <Activity className="w-5 h-5 text-violet-400" />
          Diagnóstico do Ambiente Local
        </h2>
        <button
          onClick={load}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-zinc-900 border border-zinc-800 hover:bg-zinc-800 text-sm cursor-pointer"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Reverificar
        </button>
      </div>

      {loading || !env ? (
        <div className="py-12 text-center text-zinc-500 text-sm">Verificando dependências e encoders...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {/* Dependências */}
          <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
            <h3 className="text-sm font-semibold text-zinc-200">Dependências Principais</h3>
            <div className="space-y-3 text-sm">
              <div className="flex items-center justify-between">
                <span className="text-zinc-400">Python</span>
                <span className="font-mono text-zinc-200">{env.python_version}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-400">FFmpeg</span>
                <Badge ok={env.ffmpeg.installed} label={env.ffmpeg.installed ? 'Instalado' : 'Ausente'} />
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-400">Whisper Local (faster-whisper)</span>
                <Badge
                  ok={env.whisper_local_installed}
                  label={env.whisper_local_installed ? 'Instalado' : 'Opcional (use nuvem ou instale)'}
                />
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-400">Ollama Local</span>
                <Badge
                  ok={env.ollama.online}
                  label={env.ollama.online ? `${env.ollama.models.length} modelo(s)` : 'Offline'}
                />
              </div>
            </div>
          </div>

          {/* Encoders de Hardware */}
          <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
            <h3 className="text-sm font-semibold text-zinc-200">Encoders de Vídeo (Ordem de Prioridade)</h3>
            <div className="space-y-2.5">
              {(env.encoders || []).map((enc) => (
                <div key={enc.codec} className="flex items-center justify-between text-sm">
                  <span className="text-zinc-300">
                    {enc.name} <span className="text-xs font-mono text-zinc-500">({enc.codec})</span>
                  </span>
                  <Badge ok={enc.available} label={enc.available ? 'Disponível' : 'Indisponível'} />
                </div>
              ))}
            </div>
          </div>

          {/* Armazenamento */}
          <div className="md:col-span-2 rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-2">
              <h3 className="text-sm font-semibold text-zinc-200 flex items-center gap-2">
                <HardDrive className="w-4 h-4 text-violet-400" />
                Armazenamento Local
              </h3>
              <div className="flex flex-wrap gap-4 text-xs text-zinc-400">
                <span>Cache: <strong className="text-zinc-200">{formatBytes(env.storage.cache_bytes)}</strong></span>
                <span>Transcrições: <strong className="text-zinc-200">{formatBytes(env.storage.transcripts_bytes)}</strong></span>
                <span>Cortes: <strong className="text-zinc-200">{formatBytes(env.storage.clips_bytes)}</strong></span>
                <span>Exportados: <strong className="text-zinc-200">{formatBytes(env.storage.exports_bytes)}</strong></span>
              </div>
            </div>
            <button
              onClick={handleClearCache}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-red-950/70 hover:bg-red-900/70 border border-red-800/50 text-red-200 text-xs font-semibold cursor-pointer shrink-0"
            >
              <Trash2 className="w-3.5 h-3.5" />
              Limpar Cache Temporário
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
