import { useEffect, useState } from 'react'
import { Cpu, Activity, Radar, Save, ExternalLink, CheckCircle2, ShieldCheck, Flame, KeyRound, Upload, Trash2 } from 'lucide-react'
import { api } from '../api/client'
import AIProvidersPage from './AIProvidersPage'
import EnvironmentPage from './EnvironmentPage'
import ViralEnginePage from './ViralEnginePage'

export default function SettingsPage({ settings, initialSubTab = 'ai', onSettingsUpdated, notify }) {
  const [subTab, setSubTab] = useState(initialSubTab || 'ai')

  useEffect(() => {
    if (initialSubTab) setSubTab(initialSubTab)
  }, [initialSubTab])
  const [radarCfg, setRadarCfg] = useState({
    pexels_api_key: settings?.radar?.pexels_api_key || '',
    pixabay_api_key: settings?.radar?.pixabay_api_key || '',
    twitch_client_id: settings?.radar?.twitch_client_id || '',
    twitch_client_secret: settings?.radar?.twitch_client_secret || '',
    tiktok_cooldown_minutes: settings?.radar?.tiktok_cooldown_minutes || 15,
    cookies_browser: settings?.radar?.cookies_browser || '',
  })
  const [savingRadar, setSavingRadar] = useState(false)
  const [cookiesStatus, setCookiesStatus] = useState({ has_file: false, size_kb: 0, browser: '' })
  const [uploadingCookies, setUploadingCookies] = useState(false)

  useEffect(() => {
    api.getCookiesStatus().then(setCookiesStatus).catch(() => {})
  }, [])

  useEffect(() => {
    setRadarCfg({
      pexels_api_key: settings?.radar?.pexels_api_key || '',
      pixabay_api_key: settings?.radar?.pixabay_api_key || '',
      twitch_client_id: settings?.radar?.twitch_client_id || '',
      twitch_client_secret: settings?.radar?.twitch_client_secret || '',
      tiktok_cooldown_minutes: settings?.radar?.tiktok_cooldown_minutes || 15,
      cookies_browser: settings?.radar?.cookies_browser || '',
    })
  }, [settings?.radar])

  const handleUploadCookies = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadingCookies(true)
    try {
      const res = await api.uploadCookiesFile(file)
      setCookiesStatus((prev) => ({ ...prev, has_file: res.has_file, size_kb: res.size_kb }))
      notify('Arquivo cookies.txt salvo! Seus downloads do YouTube/IG/FB agora usarão sua sessão autenticada.')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setUploadingCookies(false)
      e.target.value = ''
    }
  }

  const handleDeleteCookies = async () => {
    try {
      await api.deleteCookiesFile()
      setCookiesStatus((prev) => ({ ...prev, has_file: false, size_kb: 0 }))
      notify('Arquivo cookies.txt removido.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleSaveRadar = async () => {
    setSavingRadar(true)
    try {
      await api.updateSettings('radar', {
        pexels_api_key: radarCfg.pexels_api_key.trim(),
        pixabay_api_key: radarCfg.pixabay_api_key.trim(),
        twitch_client_id: radarCfg.twitch_client_id.trim(),
        twitch_client_secret: radarCfg.twitch_client_secret.trim(),
        tiktok_cooldown_minutes: Math.max(5, Number(radarCfg.tiktok_cooldown_minutes || 15)),
        cookies_browser: radarCfg.cookies_browser || '',
      })
      if (onSettingsUpdated) await onSettingsUpdated()
      notify('Configurações das Fontes e Downloads salvas!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSavingRadar(false)
    }
  }

  return (
    <div className="space-y-5">
      <div className="inline-flex flex-wrap gap-1 p-1 rounded-xl bg-zinc-900 border border-zinc-800">
        <button
          onClick={() => setSubTab('ai')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer ${
            subTab === 'ai'
              ? 'bg-violet-600 text-white'
              : 'text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Cpu className="w-3.5 h-3.5" />
          IA & Transcrição
        </button>
        <button
          onClick={() => setSubTab('radar')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer ${
            subTab === 'radar'
              ? 'bg-violet-600 text-white'
              : 'text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Radar className="w-3.5 h-3.5" />
          Fontes &amp; Downloads
        </button>
        <button
          onClick={() => setSubTab('viral')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer ${
            subTab === 'viral'
              ? 'bg-amber-600 text-white'
              : 'text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Flame className="w-3.5 h-3.5" />
          Legendas Virais
        </button>
        <button
          onClick={() => setSubTab('env')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer ${
            subTab === 'env'
              ? 'bg-violet-600 text-white'
              : 'text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Activity className="w-3.5 h-3.5" />
          Sistema, GPU & Cache
        </button>
      </div>

      {subTab === 'ai' && (
        <AIProvidersPage
          settings={settings}
          onSettingsUpdated={onSettingsUpdated}
          notify={notify}
        />
      )}

      {subTab === 'viral' && (
        <ViralEnginePage
          settings={settings}
          onSettingsUpdated={onSettingsUpdated}
          notify={notify}
        />
      )}

      {subTab === 'radar' && (
        <div className="space-y-5 max-w-4xl">
          {/* Autenticação Oficial para Downloads (YouTube / Instagram / Facebook) */}
          <div className="rounded-2xl bg-zinc-900/70 border border-amber-500/35 p-5 space-y-3.5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-sm font-bold text-white flex items-center gap-2">
                  <KeyRound className="w-4 h-4 text-amber-400" />
                  Autenticação para Downloads (YouTube / Instagram / Facebook)
                </h2>
                <p className="text-xs text-zinc-400 mt-1 leading-relaxed">
                  Quando o YouTube exibir <code>&quot;Sign in to confirm you&apos;re not a bot&quot;</code> ou o Instagram/Facebook pedir login, conecte aqui os cookies da sua própria conta (recurso oficial do <code>yt-dlp</code>). Tudo fica salvo apenas no seu PC (<code>data/yt_cookies.txt</code>).
                </p>
              </div>
              {cookiesStatus.has_file && (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-950/70 border border-emerald-500/50 text-emerald-200 text-xs font-semibold shrink-0">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  cookies.txt ativo ({cookiesStatus.size_kb} KB)
                </span>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {/* Opção 1: Enviar cookies.txt (Mais confiável no Windows!) */}
              <div className="p-3.5 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-2.5">
                <div className="text-xs font-semibold text-amber-200">
                  Opção 1 (Recomendada): Enviar arquivo <code>cookies.txt</code>
                </div>
                <ol className="text-[11px] text-zinc-400 space-y-1 list-decimal list-inside leading-relaxed">
                  <li>Abra o YouTube logado na sua conta no Chrome ou Edge.</li>
                  <li>Use a extensão <strong>Get cookies.txt LOCALLY</strong> e clique em <strong>Export</strong>.</li>
                  <li>Envie o arquivo <code>.txt</code> baixado clicando no botão abaixo:</li>
                </ol>
                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <label className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold cursor-pointer">
                    <Upload className="w-3.5 h-3.5" />
                    {uploadingCookies ? 'Enviando...' : cookiesStatus.has_file ? 'Atualizar cookies.txt' : 'Enviar cookies.txt'}
                    <input
                      type="file"
                      accept=".txt"
                      onChange={handleUploadCookies}
                      className="hidden"
                    />
                  </label>
                  {cookiesStatus.has_file && (
                    <button
                      type="button"
                      onClick={handleDeleteCookies}
                      className="inline-flex items-center gap-1 px-3 py-2 rounded-xl bg-red-950/60 hover:bg-red-900/60 text-red-300 text-xs font-semibold cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                      Remover
                    </button>
                  )}
                </div>
              </div>

              {/* Opção 2: Ler cookies direto do navegador */}
              <div className="p-3.5 rounded-xl bg-zinc-950/80 border border-zinc-800 space-y-2.5">
                <div className="text-xs font-semibold text-zinc-200">
                  Opção 2: Ler cookies direto do navegador
                </div>
                <p className="text-[11px] text-zinc-400 leading-relaxed">
                  Usado automaticamente caso você não envie um <code>cookies.txt</code>. No Windows, o <strong>Firefox</strong> funciona mesmo aberto; já Chrome/Edge podem exigir o navegador fechado (por isso a Opção 1 é mais prática).
                </p>
                <div className="flex items-center gap-2 pt-1">
                  <select
                    value={radarCfg.cookies_browser}
                    onChange={(e) => setRadarCfg({ ...radarCfg, cookies_browser: e.target.value })}
                    className="flex-1 bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-zinc-100"
                  >
                    <option value="">Desativado (usar apenas cookies.txt)</option>
                    <option value="firefox">Firefox</option>
                    <option value="edge">Microsoft Edge</option>
                    <option value="chrome">Google Chrome</option>
                    <option value="brave">Brave</option>
                  </select>
                  <button
                    type="button"
                    onClick={handleSaveRadar}
                    disabled={savingRadar}
                    className="inline-flex items-center gap-1 px-3 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer shrink-0"
                  >
                    <Save className="w-3.5 h-3.5" />
                    Salvar
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Fontes gratuitas sem chave já ativas */}
          <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-3">
            <h2 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              Fontes Gratuitas já Ativas (sem precisar de chave)
            </h2>
            <div className="flex flex-wrap gap-2">
              {[
                'YouTube Shorts',
                'Dailymotion',
                'Odysee',
                'Vimeo',
                'Bilibili',
                'TikTok #hashtags (com cooldown)',
              ].map((src) => (
                <span
                  key={src}
                  className="px-3 py-1 rounded-full bg-emerald-950/50 border border-emerald-700/50 text-emerald-200 text-xs font-medium"
                >
                  ✓ {src}
                </span>
              ))}
            </div>

            <div className="pt-2 flex flex-wrap items-center gap-3 text-xs text-zinc-300">
              <ShieldCheck className="w-4 h-4 text-sky-400 shrink-0" />
              <span>Cooldown de segurança para busca por #hashtag no TikTok (minutos):</span>
              <input
                type="number"
                min={5}
                max={120}
                value={radarCfg.tiktok_cooldown_minutes}
                onChange={(e) =>
                  setRadarCfg({ ...radarCfg, tiktok_cooldown_minutes: Number(e.target.value) })
                }
                className="w-20 bg-zinc-950 border border-zinc-800 rounded-lg px-2.5 py-1 text-xs text-center"
              />
            </div>
          </div>

          {/* Fontes opcionais com chave gratuita */}
          <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-semibold text-zinc-100">
                  Fontes Extras Opcionais (Chaves Gratuitas)
                </h2>
                <p className="text-xs text-zinc-400 mt-0.5">
                  Assim que salvar qualquer chave abaixo, a fonte entra automaticamente nas buscas do Radar Viral.
                </p>
              </div>
              <button
                type="button"
                onClick={handleSaveRadar}
                disabled={savingRadar}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer"
              >
                <Save className="w-3.5 h-3.5" />
                {savingRadar ? 'Salvando...' : 'Salvar Fontes'}
              </button>
            </div>

            {/* Pexels */}
            <div className="p-4 rounded-xl bg-zinc-950/70 border border-zinc-800 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <div className="text-xs font-semibold text-emerald-300">
                    Pexels Vídeos (Vertical 9:16 Full HD sem marca d’água)
                  </div>
                  <div className="text-[11px] text-zinc-400">
                    Ótimo para Receitas, Motivacional, Fé, Tecnologia e Curiosidades livres de direitos autorais.
                  </div>
                </div>
                <a
                  href="https://www.pexels.com/api/"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[11px] text-sky-300 hover:text-sky-200 shrink-0"
                >
                  Pegar chave grátis <ExternalLink className="w-3 h-3" />
                </a>
              </div>
              <input
                type="password"
                value={radarCfg.pexels_api_key}
                onChange={(e) => setRadarCfg({ ...radarCfg, pexels_api_key: e.target.value })}
                placeholder="Cole aqui sua Pexels API Key (opcional)..."
                className="w-full bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
              />
            </div>

            {/* Pixabay */}
            <div className="p-4 rounded-xl bg-zinc-950/70 border border-zinc-800 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <div className="text-xs font-semibold text-teal-300">
                    Pixabay Vídeos (Acervo HD gratuito)
                  </div>
                  <div className="text-[11px] text-zinc-400">
                    Vídeos curtos limpos por idioma e categoria, sem copyright.
                  </div>
                </div>
                <a
                  href="https://pixabay.com/api/docs/"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[11px] text-sky-300 hover:text-sky-200 shrink-0"
                >
                  Pegar chave grátis <ExternalLink className="w-3 h-3" />
                </a>
              </div>
              <input
                type="password"
                value={radarCfg.pixabay_api_key}
                onChange={(e) => setRadarCfg({ ...radarCfg, pixabay_api_key: e.target.value })}
                placeholder="Cole aqui sua Pixabay API Key (opcional)..."
                className="w-full bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
              />
            </div>

            {/* Twitch */}
            <div className="p-4 rounded-xl bg-zinc-950/70 border border-zinc-800 space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <div className="text-xs font-semibold text-purple-300">
                    Twitch Clips (API Oficial Helix)
                  </div>
                  <div className="text-[11px] text-zinc-400">
                    Ideal para Gaming, Memes e Cortes de lives ordenados pelos clips mais vistos.
                  </div>
                </div>
                <a
                  href="https://dev.twitch.tv/console/apps"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[11px] text-sky-300 hover:text-sky-200 shrink-0"
                >
                  Criar App Twitch grátis <ExternalLink className="w-3 h-3" />
                </a>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <input
                  type="text"
                  value={radarCfg.twitch_client_id}
                  onChange={(e) => setRadarCfg({ ...radarCfg, twitch_client_id: e.target.value })}
                  placeholder="Twitch Client ID (opcional)..."
                  className="w-full bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                />
                <input
                  type="password"
                  value={radarCfg.twitch_client_secret}
                  onChange={(e) => setRadarCfg({ ...radarCfg, twitch_client_secret: e.target.value })}
                  placeholder="Twitch Client Secret (opcional)..."
                  className="w-full bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                />
              </div>
            </div>
          </div>
        </div>
      )}

      {subTab === 'env' && <EnvironmentPage notify={notify} />}
    </div>
  )
}
