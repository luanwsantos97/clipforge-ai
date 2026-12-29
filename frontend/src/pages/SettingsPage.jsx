import { useEffect, useState } from 'react'
import { Cpu, Activity, Radar, Save, ExternalLink, CheckCircle2, ShieldCheck, Flame, KeyRound, Upload, Trash2, Globe, Loader2, Eye, EyeOff } from 'lucide-react'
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
  const [safetyCfg, setSafetyCfg] = useState({
    enabled: settings?.safety?.enabled ?? true,
    warmup_mode: settings?.safety?.warmup_mode ?? false,
    human_jitter_enabled: settings?.safety?.human_jitter_enabled ?? true,
    jitter_max_minutes: settings?.safety?.jitter_max_minutes ?? 17,
    quiet_hours_enabled: settings?.safety?.quiet_hours_enabled ?? true,
    quiet_start_hour: settings?.safety?.quiet_start_hour ?? 23,
    quiet_end_hour: settings?.safety?.quiet_end_hour ?? 7,
    max_posts_per_day: settings?.safety?.max_posts_per_day ?? 5,
    min_interval_minutes: settings?.safety?.min_interval_minutes ?? 90,
    block_cross_page_duplicate: settings?.safety?.block_cross_page_duplicate ?? true,
    download_cooldown_enabled: settings?.safety?.download_cooldown_enabled ?? true,
    download_cooldown_min_sec: settings?.safety?.download_cooldown_min_sec ?? 6,
    download_cooldown_max_sec: settings?.safety?.download_cooldown_max_sec ?? 15,
    download_rate_limit_mbps: settings?.safety?.download_rate_limit_mbps ?? 0,
    publish_proxy_url: settings?.safety?.publish_proxy_url || '',
    publish_proxy_strict: settings?.safety?.publish_proxy_strict ?? true,
  })
  const [savingSafety, setSavingSafety] = useState(false)
  const [testingGlobalProxy, setTestingGlobalProxy] = useState(false)
  const [globalProxyResult, setGlobalProxyResult] = useState(null)
  const [showGlobalProxyPass, setShowGlobalProxyPass] = useState(false)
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

  useEffect(() => {
    if (!settings?.safety) return
    setSafetyCfg({
      enabled: settings.safety.enabled ?? true,
      warmup_mode: settings.safety.warmup_mode ?? false,
      human_jitter_enabled: settings.safety.human_jitter_enabled ?? true,
      jitter_max_minutes: settings.safety.jitter_max_minutes ?? 17,
      quiet_hours_enabled: settings.safety.quiet_hours_enabled ?? true,
      quiet_start_hour: settings.safety.quiet_start_hour ?? 23,
      quiet_end_hour: settings.safety.quiet_end_hour ?? 7,
      max_posts_per_day: settings.safety.max_posts_per_day ?? 5,
      min_interval_minutes: settings.safety.min_interval_minutes ?? 90,
      block_cross_page_duplicate: settings.safety.block_cross_page_duplicate ?? true,
      download_cooldown_enabled: settings.safety.download_cooldown_enabled ?? true,
      download_cooldown_min_sec: settings.safety.download_cooldown_min_sec ?? 6,
      download_cooldown_max_sec: settings.safety.download_cooldown_max_sec ?? 15,
      download_rate_limit_mbps: settings.safety.download_rate_limit_mbps ?? 0,
      publish_proxy_url: settings.safety.publish_proxy_url || '',
      publish_proxy_strict: settings.safety.publish_proxy_strict ?? true,
    })
  }, [settings?.safety])

  const handleTestGlobalProxy = async () => {
    setTestingGlobalProxy(true)
    setGlobalProxyResult(null)
    try {
      const res = await api.testPublishProxy({
        proxy_url: safetyCfg.publish_proxy_url || '',
      })
      setGlobalProxyResult(res)
      notify(res.message, res.ok ? 'success' : 'error')
    } catch (err) {
      setGlobalProxyResult({ ok: false, message: err.message })
      notify(err.message, 'error')
    } finally {
      setTestingGlobalProxy(false)
    }
  }

  const handleSaveSafety = async () => {
    setSavingSafety(true)
    try {
      const minS = Math.max(1, Math.min(60, Number(safetyCfg.download_cooldown_min_sec || 6)))
      const maxS = Math.max(minS, Math.min(90, Number(safetyCfg.download_cooldown_max_sec || 15)))
      await api.updateSettings('safety', {
        ...safetyCfg,
        jitter_max_minutes: Math.max(0, Math.min(45, Number(safetyCfg.jitter_max_minutes || 0))),
        quiet_start_hour: Math.max(0, Math.min(23, Number(safetyCfg.quiet_start_hour ?? 23))),
        quiet_end_hour: Math.max(0, Math.min(23, Number(safetyCfg.quiet_end_hour ?? 7))),
        max_posts_per_day: Math.max(0, Math.min(30, Number(safetyCfg.max_posts_per_day || 0))),
        min_interval_minutes: Math.max(0, Math.min(720, Number(safetyCfg.min_interval_minutes || 0))),
        download_cooldown_min_sec: minS,
        download_cooldown_max_sec: maxS,
        download_rate_limit_mbps: Math.max(0, Math.min(50, Number(safetyCfg.download_rate_limit_mbps || 0))),
      })
      if (onSettingsUpdated) await onSettingsUpdated()
      notify('Modo Proteção (IP Fixo & Ritmo Humano) salvo com sucesso!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSavingSafety(false)
    }
  }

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
      <div className="inline-flex flex-wrap gap-1 p-1 rounded-xl bg-[#131317] border border-white/[0.08]">
        <button
          onClick={() => setSubTab('ai')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer transition-colors ${
            subTab === 'ai'
              ? 'bg-[#F4F1EA] text-[#0B0B0D]'
              : 'text-[#9B978F] hover:text-[#F4F1EA]'
          }`}
        >
          <Cpu className="w-3.5 h-3.5" />
          IA &amp; Transcrição
        </button>
        <button
          onClick={() => setSubTab('radar')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer transition-colors ${
            subTab === 'radar'
              ? 'bg-[#F4F1EA] text-[#0B0B0D]'
              : 'text-[#9B978F] hover:text-[#F4F1EA]'
          }`}
        >
          <Radar className="w-3.5 h-3.5" />
          Fontes &amp; Downloads
        </button>
        <button
          onClick={() => setSubTab('viral')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer transition-colors ${
            subTab === 'viral'
              ? 'bg-[#F4F1EA] text-[#0B0B0D]'
              : 'text-[#9B978F] hover:text-[#F4F1EA]'
          }`}
        >
          <Flame className="w-3.5 h-3.5" />
          Legendas Virais
        </button>
        <button
          onClick={() => setSubTab('env')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer transition-colors ${
            subTab === 'env'
              ? 'bg-[#F4F1EA] text-[#0B0B0D]'
              : 'text-[#9B978F] hover:text-[#F4F1EA]'
          }`}
        >
          <Activity className="w-3.5 h-3.5" />
          Sistema, GPU &amp; Cache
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

      {subTab === 'safety' && (
        <div className="space-y-4">
          <div className="rounded-2xl bg-zinc-900/70 border border-emerald-500/35 p-5 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold flex items-center gap-2 text-emerald-100">
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  Modo Proteção · IP Fixo &amp; Ritmo Humano
                </h2>
                <p className="text-xs text-zinc-400 mt-1">
                  Protege seu IP fixo contra rate-limit em downloads em lote e mantém suas publicações no Instagram/Facebook com cadência natural (sem rajadas robóticas, sem madrugada e sem duplicatas entre páginas).
                </p>
              </div>
              <button
                type="button"
                onClick={handleSaveSafety}
                disabled={savingSafety}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
              >
                <Save className="w-3.5 h-3.5" />
                {savingSafety ? 'Salvando...' : 'Salvar Modo Proteção'}
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <label className="flex items-start justify-between gap-3 p-4 rounded-xl bg-emerald-950/25 border border-emerald-500/35 cursor-pointer">
                <div>
                  <div className="text-xs font-semibold text-emerald-200">
                    🛡️ Ativar Modo Proteção Global
                  </div>
                  <div className="text-[11px] text-zinc-400 mt-0.5">
                    Aplica horários naturais, janela de descanso, limites diários e pausas em lotes de download automaticamente.
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={Boolean(safetyCfg.enabled)}
                  onChange={(e) => setSafetyCfg({ ...safetyCfg, enabled: e.target.checked })}
                  className="w-4 h-4 accent-emerald-500 mt-0.5 shrink-0"
                />
              </label>

              <label className="flex items-start justify-between gap-3 p-4 rounded-xl bg-amber-950/25 border border-amber-500/35 cursor-pointer">
                <div>
                  <div className="text-xs font-semibold text-amber-200">
                    🌱 Modo Aquecimento (Página Nova)
                  </div>
                  <div className="text-[11px] text-zinc-400 mt-0.5">
                    Recomendado nas 2 primeiras semanas de uma página nova: limita automaticamente a <strong>2 posts/dia</strong> e mínimo de <strong>3 horas</strong> entre envios.
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={Boolean(safetyCfg.warmup_mode)}
                  onChange={(e) => setSafetyCfg({ ...safetyCfg, warmup_mode: e.target.checked })}
                  className="w-4 h-4 accent-amber-500 mt-0.5 shrink-0"
                />
              </label>
            </div>

            {/* Bloco Publicações Instagram / Facebook */}
            <div className="p-4 rounded-xl bg-zinc-950/75 border border-zinc-800 space-y-4">
              <div className="text-xs font-semibold text-zinc-200">
                📅 Cadência Humana nas Publicações (Instagram &amp; Facebook)
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <label className="flex items-center justify-between text-xs text-zinc-300 cursor-pointer">
                    <span>Horários naturais (Jitter aleatório)</span>
                    <input
                      type="checkbox"
                      checked={Boolean(safetyCfg.human_jitter_enabled)}
                      onChange={(e) => setSafetyCfg({ ...safetyCfg, human_jitter_enabled: e.target.checked })}
                      className="accent-emerald-500"
                    />
                  </label>
                  <div className="flex items-center justify-between text-[11px] text-zinc-400">
                    <span>Variação máxima (+3 até +{safetyCfg.jitter_max_minutes} min)</span>
                    <span className="font-mono text-emerald-300">{safetyCfg.jitter_max_minutes} min</span>
                  </div>
                  <input
                    type="range"
                    min="3"
                    max="30"
                    step="1"
                    value={safetyCfg.jitter_max_minutes}
                    onChange={(e) => setSafetyCfg({ ...safetyCfg, jitter_max_minutes: Number(e.target.value) })}
                    className="w-full accent-emerald-500"
                  />
                  <p className="text-[10px] text-zinc-500">
                    Evita postar sempre no minuto :00 exato (ex.: 12:14, 15:23, 18:41).
                  </p>
                </div>

                <div className="space-y-2">
                  <label className="flex items-center justify-between text-xs text-zinc-300 cursor-pointer">
                    <span>Janela de descanso noturno (não postar de madrugada)</span>
                    <input
                      type="checkbox"
                      checked={Boolean(safetyCfg.quiet_hours_enabled)}
                      onChange={(e) => setSafetyCfg({ ...safetyCfg, quiet_hours_enabled: e.target.checked })}
                      className="accent-emerald-500"
                    />
                  </label>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="block text-[10px] text-zinc-400 mb-0.5">Pausar a partir das</label>
                      <select
                        value={safetyCfg.quiet_start_hour}
                        onChange={(e) => setSafetyCfg({ ...safetyCfg, quiet_start_hour: Number(e.target.value) })}
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                      >
                        {[20, 21, 22, 23, 0, 1].map((h) => (
                          <option key={h} value={h}>{String(h).padStart(2, '0')}:00</option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="block text-[10px] text-zinc-400 mb-0.5">Retomar às</label>
                      <select
                        value={safetyCfg.quiet_end_hour}
                        onChange={(e) => setSafetyCfg({ ...safetyCfg, quiet_end_hour: Number(e.target.value) })}
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                      >
                        {[5, 6, 7, 8, 9, 10].map((h) => (
                          <option key={h} value={h}>{String(h).padStart(2, '0')}:30</option>
                        ))}
                      </select>
                    </div>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-zinc-800/80">
                <div>
                  <label className="block text-xs text-zinc-300 mb-1">
                    Limite diário por página ({safetyCfg.max_posts_per_day === 0 ? 'Sem limite' : `${safetyCfg.max_posts_per_day} posts/dia`})
                  </label>
                  <input
                    type="range"
                    min="0"
                    max="12"
                    step="1"
                    value={safetyCfg.max_posts_per_day}
                    onChange={(e) => setSafetyCfg({ ...safetyCfg, max_posts_per_day: Number(e.target.value) })}
                    className="w-full accent-emerald-500"
                  />
                  <p className="text-[10px] text-zinc-500">
                    Recomendado: 3 a 5/dia para páginas aquecidas. Excedentes vão automaticamente para o dia seguinte.
                  </p>
                </div>

                <div>
                  <label className="block text-xs text-zinc-300 mb-1">
                    Intervalo mínimo entre posts ({safetyCfg.min_interval_minutes} min)
                  </label>
                  <input
                    type="range"
                    min="0"
                    max="360"
                    step="15"
                    value={safetyCfg.min_interval_minutes}
                    onChange={(e) => setSafetyCfg({ ...safetyCfg, min_interval_minutes: Number(e.target.value) })}
                    className="w-full accent-emerald-500"
                  />
                  <p className="text-[10px] text-zinc-500">
                    Bloqueia rajadas acidentais e garante espaçamento saudável entre cada vídeo.
                  </p>
                </div>
              </div>

              <label className="flex items-center justify-between pt-2 border-t border-zinc-800/80 text-xs text-zinc-300 cursor-pointer">
                <span>Bloquear tentativa de postar o mesmo vídeo em páginas diferentes (evita conteúdo duplicado)</span>
                <input
                  type="checkbox"
                  checked={Boolean(safetyCfg.block_cross_page_duplicate)}
                  onChange={(e) => setSafetyCfg({ ...safetyCfg, block_cross_page_duplicate: e.target.checked })}
                  className="accent-emerald-500"
                />
              </label>
            </div>

            {/* Bloco Proxy Global de Publicação (IP Isolado · Anti-Ban) */}
            <div className="p-4 rounded-xl bg-zinc-950/75 border border-emerald-500/30 space-y-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs font-semibold text-emerald-200">
                  <Globe className="w-4 h-4 text-emerald-400" />
                  Proxy Global de Publicação (Saída Isolada · Anti-Ban por IP)
                </div>
                <button
                  type="button"
                  onClick={() => setShowGlobalProxyPass((v) => !v)}
                  className="inline-flex items-center gap-1 text-[11px] text-zinc-400 hover:text-white cursor-pointer"
                >
                  {showGlobalProxyPass ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                  {showGlobalProxyPass ? 'Ocultar' : 'Mostrar'}
                </button>
              </div>
              <p className="text-[11px] text-zinc-400 leading-relaxed">
                Quando preenchido, <strong className="text-zinc-200">todas as publicações, agendamentos na Meta, fotos e testes de conta</strong> passam por este proxy em vez do seu IP real. Se alguma página tiver seu próprio proxy dedicado em{' '}
                <strong className="text-zinc-200">Páginas &amp; Redes</strong>, o proxy dedicado da página tem prioridade (ideal para separar cada conta em 1 IP diferente).
              </p>

              <div className="flex flex-col sm:flex-row gap-2">
                <input
                  type={showGlobalProxyPass ? 'text' : 'password'}
                  value={safetyCfg.publish_proxy_url || ''}
                  onChange={(e) => {
                    setSafetyCfg({ ...safetyCfg, publish_proxy_url: e.target.value })
                    setGlobalProxyResult(null)
                  }}
                  placeholder="http://usuario:senha@ip:porta  ou  socks5://usuario:senha@ip:porta  ou  ip:porta:usuario:senha"
                  className="flex-1 bg-zinc-900 border border-zinc-800 focus:border-emerald-500/60 focus:outline-none rounded-xl px-3 py-2 text-xs font-mono text-zinc-100"
                />
                <button
                  type="button"
                  onClick={handleTestGlobalProxy}
                  disabled={testingGlobalProxy}
                  className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-xs font-semibold cursor-pointer disabled:opacity-50 shrink-0"
                >
                  {testingGlobalProxy ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <ShieldCheck className="w-3.5 h-3.5" />
                  )}
                  {testingGlobalProxy ? 'Testando IP...' : 'Testar Proxy & Ver IP'}
                </button>
              </div>

              {globalProxyResult && (
                <div
                  className={`p-2.5 rounded-xl border text-[11px] leading-relaxed ${
                    globalProxyResult.ok
                      ? 'bg-emerald-950/50 border-emerald-600/50 text-emerald-200'
                      : 'bg-red-950/50 border-red-600/50 text-red-200'
                  }`}
                >
                  {globalProxyResult.message}
                </div>
              )}

              <label className="flex items-start justify-between gap-3 pt-2 border-t border-zinc-800/80 cursor-pointer">
                <div>
                  <div className="text-xs font-semibold text-zinc-200">
                    🛡️ Bloqueio Anti-Vazamento de IP Real (Strict Mode — Recomendado)
                  </div>
                  <div className="text-[11px] text-zinc-400 mt-0.5">
                    Se o proxy configurado cair ou recusar conexão, o ClipForge <strong>aborta o envio</strong> com erro em vez de publicar pelo seu IP real sem você perceber.
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={Boolean(safetyCfg.publish_proxy_strict)}
                  onChange={(e) => setSafetyCfg({ ...safetyCfg, publish_proxy_strict: e.target.checked })}
                  className="w-4 h-4 accent-emerald-500 mt-0.5 shrink-0"
                />
              </label>
            </div>

            {/* Bloco Downloads IP Fixo */}
            <div className="p-4 rounded-xl bg-zinc-950/75 border border-zinc-800 space-y-3.5">
              <div className="flex items-center justify-between gap-2">
                <div className="text-xs font-semibold text-zinc-200">
                  🌐 Proteção de IP Fixo em Downloads em Lote (YouTube / IG / TikTok / FB)
                </div>
                <label className="inline-flex items-center gap-1.5 text-xs text-zinc-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={Boolean(safetyCfg.download_cooldown_enabled)}
                    onChange={(e) => setSafetyCfg({ ...safetyCfg, download_cooldown_enabled: e.target.checked })}
                    className="accent-emerald-500"
                  />
                  Ativo
                </label>
              </div>
              <p className="text-[11px] text-zinc-400">
                Ao baixar vários links de uma vez, aguarda uma pausa aleatória entre cada vídeo e adiciona respiro entre requisições do <code>yt-dlp</code> para não acionar bloqueio temporário (429) no seu IP fixo.
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">
                    Pausa mínima entre links (seg)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={45}
                    value={safetyCfg.download_cooldown_min_sec}
                    onChange={(e) => setSafetyCfg({ ...safetyCfg, download_cooldown_min_sec: Number(e.target.value) })}
                    className="w-full bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-1.5 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">
                    Pausa máxima entre links (seg)
                  </label>
                  <input
                    type="number"
                    min={2}
                    max={90}
                    value={safetyCfg.download_cooldown_max_sec}
                    onChange={(e) => setSafetyCfg({ ...safetyCfg, download_cooldown_max_sec: Number(e.target.value) })}
                    className="w-full bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-1.5 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">
                    Limite de banda MB/s (0 = livre)
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={50}
                    value={safetyCfg.download_rate_limit_mbps}
                    onChange={(e) => setSafetyCfg({ ...safetyCfg, download_rate_limit_mbps: Number(e.target.value) })}
                    className="w-full bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-1.5 text-xs"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {subTab === 'env' && <EnvironmentPage notify={notify} />}
    </div>
  )
}
