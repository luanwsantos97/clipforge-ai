import { useEffect, useState } from 'react'
import {
  Plus,
  Trash2,
  Upload,
  Save,
  Eye,
  EyeOff,
  Loader2,
  CheckCircle2,
  Wand2,
  Share2,
  Palette,
  Sparkles,
  Download,
  Lock,
  Unlock,
  AlertTriangle,
  History,
  PlugZap,
  HelpCircle,
  ExternalLink,
  Image as ImageIcon,
  Globe,
  ShieldCheck,
  MonitorSmartphone,
  RefreshCw,
  Copy,
} from 'lucide-react'
import { api } from '../api/client'
import SocialConnectWizard from '../components/SocialConnectWizard'

const PAGE_THEMES = [
  { id: 'religiao', label: 'Fé Cristã / Motivação & Palavra' },
  { id: 'motivacional', label: 'Motivacional / Mindset' },
  { id: 'viagens', label: 'Viagens & Paisagens Paradisíacas' },
  { id: 'memes', label: 'Memes / Shitpost (Dark Anime)' },
  { id: 'anime', label: 'Anime / Edits' },
  { id: 'gaming', label: 'Gaming / Clips' },
  { id: 'podcast', label: 'Podcast / Cortes' },
  { id: 'curiosidades', label: 'Curiosidades / Mistérios' },
  { id: 'nostalgia', label: 'Retrô / Nostalgia (VHS / Anos 80–90)' },
  { id: 'noticias', label: 'Notícias / Atualidades' },
  { id: 'geral', label: 'Geral / Marca Moderna' },
]

const LOGO_PROVIDERS = [
  { id: 'auto', label: 'Automático (Nano Banana → FLUX → SVG IA)' },
  { id: 'nanobanana', label: 'Nano Banana (Gemini 3.1 / 2.5 Image)' },
  { id: 'flux', label: 'FLUX AI (Pollinations — arte completa grátis)' },
  { id: 'gemini_svg', label: 'Gemini 3 Flash (Ilustração Vetorial SVG)' },
  { id: 'ollama_svg', label: 'Ollama Local (Ilustração Vetorial SVG offline)' },
  { id: 'openai', label: 'OpenAI DALL-E 3' },
]

export default function PagesManagerPage({ settings, onSettingsUpdated, notify }) {
  const [viral, setViral] = useState(settings.viral || {})
  const [saving, setSaving] = useState(false)
  const [logoLoading, setLogoLoading] = useState(false)
  const [coverLoading, setCoverLoading] = useState(false)
  const [coverOverlayText, setCoverOverlayText] = useState('')
  const [coverProvider, setCoverProvider] = useState('auto')
  const [confirmRegenOpen, setConfirmRegenOpen] = useState(false)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [previewBox, setPreviewBox] = useState(null)
  const [previewLoading, setPreviewLoading] = useState(false)
  const [socialTab, setSocialTab] = useState('instagram') // instagram | facebook | tiktok | youtube
  const [wizardOpen, setWizardOpen] = useState(false)
  const [showGuide, setShowGuide] = useState(false)
  const [testingNet, setTestingNet] = useState(false)
  const [testNetResult, setTestNetResult] = useState(null)
  const [testingProxy, setTestingProxy] = useState(false)
  const [proxyTestResult, setProxyTestResult] = useState(null)
  const [showProxyPass, setShowProxyPass] = useState(false)
  const [devicePresets, setDevicePresets] = useState([])
  const [brTimezones, setBrTimezones] = useState([])
  const [generatingIdent, setGeneratingIdent] = useState(false)

  useEffect(() => {
    api
      .getDevicePresets()
      .then((res) => {
        setDevicePresets(res.presets || [])
        setBrTimezones(res.timezones || [])
      })
      .catch(() => {})
  }, [])

  const handleGenerateIdentity = async (presetId = 'auto', timezoneId = null) => {
    if (!activeProfile) return
    setGeneratingIdent(true)
    try {
      const otherPresets = (viral.profiles || [])
        .filter((p) => p.id !== activeProfile.id && p.device_identity?.preset_id)
        .map((p) => p.device_identity.preset_id)
      const tz = timezoneId || activeProfile.device_identity?.timezone || 'America/Sao_Paulo'
      const res = await api.generateDeviceIdentity({
        preset_id: presetId,
        timezone: tz,
        exclude_presets: presetId === 'auto' ? otherPresets : [],
      })
      if (res.ok && res.identity) {
        updateActiveProfile({ device_identity: res.identity })
        notify(`Nova máquina gerada: ${res.identity.label} (${res.identity.machine_name})! Clique em Salvar Páginas.`)
      }
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setGeneratingIdent(false)
    }
  }

  const handleCopyAntidetect = async () => {
    if (!activeProfile) return
    try {
      const res = await api.exportAntidetectProfile(activeProfile)
      await navigator.clipboard.writeText(res.copy_text || '')
      notify('Ficha completa (Proxy + SO + User-Agent + Tela + Fuso) copiada para colar no AdsPower / Dolphin{anty}!')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleTestProxy = async () => {
    if (!activeProfile) return
    setTestingProxy(true)
    setProxyTestResult(null)
    try {
      const res = await api.testPublishProxy({
        proxy_url: activeProfile.proxy_url || '',
        profile: activeProfile,
      })
      setProxyTestResult(res)
      notify(res.message, res.ok ? 'success' : 'error')
    } catch (err) {
      setProxyTestResult({ ok: false, message: err.message })
      notify(err.message, 'error')
    } finally {
      setTestingProxy(false)
    }
  }

  const handleTestSocial = async (platform) => {
    if (!activeProfile) return
    setTestingNet(true)
    setTestNetResult(null)
    try {
      const res = await api.testSocialConnection(platform, activeProfile)
      setTestNetResult({ platform, ...res })
      if (platform === 'instagram' && res.resolved_ig_user_id && res.resolved_ig_user_id !== activeProfile.ig_user_id) {
        const patch = { ig_user_id: res.resolved_ig_user_id }
        if (res.resolved_fb_page_id && !activeProfile.fb_page_id) {
          patch.fb_page_id = res.resolved_fb_page_id
        }
        updateActiveProfile(patch)
      }
      notify(res.message, res.ok ? 'success' : 'error')
    } catch (err) {
      setTestNetResult({ platform, ok: false, message: err.message })
      notify(err.message, 'error')
    } finally {
      setTestingNet(false)
    }
  }

  useEffect(() => {
    setViral(settings.viral || {})
  }, [settings.viral])

  const profiles = viral.profiles || []
  const activeProfile =
    profiles.find((p) => p.id === viral.active_profile_id) || profiles[0] || null

  useEffect(() => {
    setProxyTestResult(null)
    setTestNetResult(null)
  }, [activeProfile?.id])

  const updateActiveProfile = (patch) => {
    if (!activeProfile) return
    const nextProfiles = profiles.map((p) =>
      p.id === activeProfile.id ? { ...p, ...patch } : p
    )
    setViral({ ...viral, profiles: nextProfiles })
  }

  const handleAddProfile = () => {
    const id = `page_${Date.now().toString(36)}`
    const newProfile = {
      id,
      name: 'Nova Página',
      handle: '@novapagina',
      language: 'pt',
      theme: 'memes',
      logo_style: '',
      verified: true,
      avatar_filename: null,
      logo_locked: false,
      logo_history: [],
      ig_cover_enabled: false,
      ig_cover_filename: null,
      ig_cover_locked: false,
      ig_cover_history: [],
      ig_cover_url: '',
      ig_cover_method: 'auto',
      ig_cover_style: '',
      bg_color: '#000000',
      text_color: '#FFFFFF',
      default_header_text: '',
      ig_user_id: '',
      fb_page_id: '',
      fb_access_token: '',
      meta_access_token: '',
      tiktok_access_token: '',
      tiktok_post_mode: 'inbox',
      yt_client_id: '',
      yt_client_secret: '',
      yt_refresh_token: '',
      yt_privacy: 'public',
    }
    setViral({
      ...viral,
      profiles: [...profiles, newProfile],
      active_profile_id: id,
    })
  }

  const handleDeleteProfile = (id) => {
    if (!window.confirm('Remover esta página e suas configurações?')) return
    const next = profiles.filter((p) => p.id !== id)
    setViral({
      ...viral,
      profiles: next,
      active_profile_id: next[0]?.id || null,
    })
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      await api.updateSettings('viral', viral)
      await onSettingsUpdated()
      notify('Páginas salvas com sucesso!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const pushLogoWithHistory = (newFilename) => {
    if (!activeProfile) return
    const prev = activeProfile.avatar_filename
    const existingHist = activeProfile.logo_history || []
    const nextHist =
      prev && prev !== newFilename
        ? [prev, ...existingHist.filter((f) => f !== prev && f !== newFilename)].slice(0, 8)
        : existingHist.filter((f) => f !== newFilename)
    updateActiveProfile({ avatar_filename: newFilename, logo_history: nextHist })
  }

  const handleAvatarUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file || !activeProfile) return
    if (activeProfile.logo_locked) {
      notify('A logo desta página está travada. Destrave antes de alterar.', 'error')
      return
    }
    try {
      const res = await api.uploadProfileAvatar(activeProfile.id, file)
      pushLogoWithHistory(res.avatar_filename)
      notify('Logo enviada! Clique em Salvar Páginas.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const pushIgCoverWithHistory = (newFilename) => {
    if (!activeProfile || !newFilename) return
    const prevList = Array.isArray(activeProfile.ig_cover_history) ? activeProfile.ig_cover_history : []
    const cur = activeProfile.ig_cover_filename
    const merged = [cur, ...prevList].filter((f) => f && f !== newFilename)
    updateActiveProfile({
      ig_cover_filename: newFilename,
      ig_cover_enabled: true,
      ig_cover_history: [...new Set(merged)].slice(0, 10),
    })
  }

  const handleIgCoverUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file || !activeProfile) return
    if (activeProfile.ig_cover_locked) {
      notify('A capa de Reels desta página está travada (🔒). Destrave antes de alterar.', 'error')
      return
    }
    setCoverLoading(true)
    try {
      const res = await api.uploadProfileIgCover(activeProfile.id, file)
      pushIgCoverWithHistory(res.cover_filename)
      notify('Capa 9:16 enviada! Clique em Salvar Páginas no topo.')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setCoverLoading(false)
    }
  }

  const handleGenerateIgCoverAI = async () => {
    if (!activeProfile) return
    if (activeProfile.ig_cover_locked) {
      notify('A capa de Reels está travada (🔒). Destrave para gerar uma nova.', 'error')
      return
    }
    setCoverLoading(true)
    try {
      const res = await api.generateProfileIgCover(activeProfile.id, {
        name: activeProfile.name,
        handle: activeProfile.handle,
        theme: activeProfile.theme || 'geral',
        custom_style: activeProfile.ig_cover_style || activeProfile.logo_style || '',
        overlay_text: coverOverlayText,
        provider: coverProvider,
      })
      pushIgCoverWithHistory(res.cover_filename)
      notify(`Capa 9:16 gerada (${res.source})! Clique em Salvar Páginas para confirmar.`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setCoverLoading(false)
    }
  }

  const requestGenerateLogoAI = () => {
    if (!activeProfile) return
    if (activeProfile.logo_locked) {
      notify('Esta logo está travada (🔒) para manter o padrão da página. Destrave se realmente quiser trocar.', 'error')
      return
    }
    if (activeProfile.avatar_filename) {
      setConfirmRegenOpen(true)
      return
    }
    executeGenerateLogoAI()
  }

  const executeGenerateLogoAI = async () => {
    if (!activeProfile) return
    setConfirmRegenOpen(false)
    setLogoLoading(true)
    try {
      const res = await api.generateProfileLogo(activeProfile.id, {
        name: activeProfile.name,
        theme: activeProfile.theme || 'memes',
        custom_style: activeProfile.logo_style || '',
        logo_provider: activeProfile.logo_provider || 'auto',
      })
      pushLogoWithHistory(res.avatar_filename)
      notify(`Logo gerada com IA (${res.source})! Clique em Salvar Páginas e baixe seu backup.`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setLogoLoading(false)
    }
  }

  const handlePreviewTemplate = async () => {
    if (!activeProfile) return
    setPreviewLoading(true)
    try {
      const sampleText =
        activeProfile.default_header_text ||
        (activeProfile.theme === 'viagens'
          ? 'Imagine acordar com essa vista amanhã... Com quem você viria pra cá?'
          : activeProfile.theme === 'religiao'
          ? 'Se esse vídeo chegou em você hoje, não foi por acaso... recebe essa palavra!'
          : 'Você precisa assistir até o final — com quem você dividiria esse momento?')
      const res = await api.previewPageTemplate(activeProfile, sampleText, {
        card_theme: activeProfile.card_theme || null,
        video_aspect: 9 / 16,
      })
      setPreviewUrl(res.preview_url)
      setPreviewBox(res.video_box || null)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setPreviewLoading(false)
    }
  }

  return (
    <div className="space-y-5">
      {/* Barra de ações */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-zinc-900/70 border border-zinc-800 px-5 py-3.5">
        <label className="inline-flex items-center gap-2.5 text-sm font-medium text-zinc-200 cursor-pointer">
          <input
            type="checkbox"
            checked={Boolean(viral.page_template_enabled)}
            onChange={(e) =>
              setViral({ ...viral, page_template_enabled: e.target.checked })
            }
            className="w-4 h-4 accent-violet-500"
          />
          <span>Ativar Template Visual da Página nos vídeos (opcional)</span>
        </label>

        <button
          onClick={handleSave}
          disabled={saving}
          className="inline-flex items-center gap-2 px-5 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-sm font-semibold cursor-pointer"
        >
          <Save className="w-4 h-4" />
          {saving ? 'Salvando...' : 'Salvar Páginas'}
        </button>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Coluna 1: Lista de Páginas */}
        <div className="xl:col-span-3 space-y-3">
          <button
            onClick={handleAddProfile}
            className="w-full inline-flex items-center justify-center gap-2 py-2.5 rounded-xl bg-violet-600/20 hover:bg-violet-600/30 border border-violet-500/40 text-violet-200 text-xs font-semibold cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            Criar Nova Página
          </button>

          <div className="space-y-2">
            {profiles.length === 0 ? (
              <div className="rounded-xl bg-zinc-900/50 border border-zinc-800 p-4 text-center text-xs text-zinc-500">
                Crie sua primeira página para gerar logo com IA, template 9:16 e agendar postagens.
              </div>
            ) : (
              profiles.map((p) => {
                const isActive = activeProfile?.id === p.id
                const connectedCount = [
                  Boolean(p.ig_user_id && p.meta_access_token),
                  Boolean(p.fb_page_id && (p.fb_access_token || p.meta_access_token)),
                  Boolean(p.tiktok_access_token),
                  Boolean(p.yt_client_id && p.yt_client_secret && p.yt_refresh_token),
                ].filter(Boolean).length
                return (
                  <div
                    key={p.id}
                    onClick={() => setViral({ ...viral, active_profile_id: p.id })}
                    className={`flex items-center justify-between gap-2 p-3 rounded-xl border transition-all cursor-pointer ${
                      isActive
                        ? 'bg-violet-500/15 border-violet-500'
                        : 'bg-zinc-900/60 border-zinc-800 hover:border-zinc-700'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      {p.avatar_filename ? (
                        <img
                          src={`/api/viral/avatar/${p.avatar_filename}`}
                          alt=""
                          className="w-10 h-10 rounded-full object-cover border border-zinc-700 shrink-0"
                        />
                      ) : (
                        <div className="w-10 h-10 rounded-full bg-zinc-800 border border-zinc-700 flex items-center justify-center text-xs font-bold text-zinc-400 shrink-0">
                          {(p.name || 'P')[0].toUpperCase()}
                        </div>
                      )}
                      <div className="min-w-0">
                        <div className="text-xs font-semibold text-zinc-100 truncate">{p.name}</div>
                        <div className="text-[11px] text-zinc-400 truncate">{p.handle}</div>
                        <div className="flex flex-wrap items-center gap-1 mt-1">
                          <span
                            className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-medium ${
                              connectedCount > 0
                                ? 'bg-emerald-950/70 text-emerald-300'
                                : 'bg-zinc-800 text-zinc-400'
                            }`}
                          >
                            {connectedCount > 0 ? `${connectedCount} rede(s)` : 'Manual'}
                          </span>
                          {p.proxy_url?.trim() && (
                            <span className="inline-block px-1.5 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/15 border border-emerald-500/30 text-emerald-300">
                              IP ✓
                            </span>
                          )}
                          {p.device_identity?.enabled && (
                            <span className="inline-block px-1.5 py-0.5 rounded text-[10px] font-medium bg-violet-500/15 border border-violet-500/30 text-violet-200 truncate max-w-[92px]">
                              {p.device_identity.os_name}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        handleDeleteProfile(p.id)
                      }}
                      className="p-1.5 text-zinc-500 hover:text-red-400 cursor-pointer"
                      title="Excluir página"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                )
              })
            )}
          </div>
        </div>

        {/* Coluna 2: Editor da Página */}
        <div className="xl:col-span-5 space-y-5">
          {!activeProfile ? (
            <div className="rounded-2xl bg-zinc-900/50 border border-zinc-800 p-10 text-center text-sm text-zinc-500">
              Selecione ou crie uma página ao lado para editar.
            </div>
          ) : (
            <>
              {/* Identidade & Logo IA */}
              <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
                <h3 className="text-sm font-semibold flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-violet-400" />
                  1. Identidade & Logo por Tema (IA)
                </h3>

                <div className="flex flex-wrap items-center gap-3.5">
                  {activeProfile.avatar_filename ? (
                    <img
                      src={`/api/viral/avatar/${activeProfile.avatar_filename}`}
                      alt="Logo"
                      className="w-16 h-16 rounded-full object-cover border-2 border-violet-500"
                    />
                  ) : (
                    <div className="w-16 h-16 rounded-full bg-zinc-950 border border-zinc-800 flex items-center justify-center text-[11px] text-zinc-500">
                      Sem Logo
                    </div>
                  )}
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={requestGenerateLogoAI}
                      disabled={logoLoading || Boolean(activeProfile.logo_locked)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 disabled:opacity-40 text-white text-xs font-semibold cursor-pointer"
                    >
                      {logoLoading ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <Wand2 className="w-3.5 h-3.5" />
                      )}
                      {logoLoading ? 'Gerando...' : 'Gerar Logo com IA'}
                    </button>
                    <label
                      className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-medium ${
                        activeProfile.logo_locked ? 'opacity-40 pointer-events-none' : 'cursor-pointer'
                      }`}
                    >
                      <Upload className="w-3.5 h-3.5" />
                      Subir
                      <input
                        type="file"
                        accept=".png,.jpg,.jpeg,.webp"
                        onChange={handleAvatarUpload}
                        className="hidden"
                      />
                    </label>
                    {activeProfile.avatar_filename && (
                      <>
                        <a
                          href={`/api/viral/avatar/${activeProfile.avatar_filename}?download=1`}
                          download={`${(activeProfile.handle || activeProfile.name || 'logo').replace(/[^a-zA-Z0-9_-]/g, '')}_logo.png`}
                          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-xs font-semibold"
                          title="Baixar logo PNG 512x512 para usar nas suas redes sociais"
                        >
                          <Download className="w-3.5 h-3.5" />
                          Baixar PNG
                        </a>
                        <button
                          onClick={() =>
                            updateActiveProfile({ logo_locked: !activeProfile.logo_locked })
                          }
                          className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold border cursor-pointer ${
                            activeProfile.logo_locked
                              ? 'bg-amber-600/20 border-amber-500/50 text-amber-200'
                              : 'bg-zinc-900 border-zinc-700 text-zinc-300 hover:bg-zinc-800'
                          }`}
                          title="Travar logo evita substituições acidentais"
                        >
                          {activeProfile.logo_locked ? (
                            <>
                              <Lock className="w-3.5 h-3.5" />
                              Travada
                            </>
                          ) : (
                            <>
                              <Unlock className="w-3.5 h-3.5" />
                              Travar
                            </>
                          )}
                        </button>
                      </>
                    )}
                  </div>
                </div>

                {(activeProfile.logo_history || []).length > 0 && (
                  <div className="pt-1 space-y-1.5">
                    <div className="text-[11px] text-zinc-400 flex items-center gap-1.5">
                      <History className="w-3.5 h-3.5" />
                      Logos anteriores desta página (clique para restaurar):
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {activeProfile.logo_history.map((fname) => (
                        <button
                          key={fname}
                          onClick={() => {
                            if (activeProfile.logo_locked) {
                              notify('Destrave a logo antes de restaurar outra.', 'error')
                              return
                            }
                            pushLogoWithHistory(fname)
                            notify('Logo anterior restaurada! Clique em Salvar Páginas.')
                          }}
                          className="w-10 h-10 rounded-full overflow-hidden border border-zinc-700 hover:border-violet-400 transition-all cursor-pointer"
                          title="Restaurar esta logo"
                        >
                          <img
                            src={`/api/viral/avatar/${fname}`}
                            alt="Logo anterior"
                            className="w-full h-full object-cover"
                          />
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs text-zinc-400 mb-1">Nome da Página</label>
                    <input
                      type="text"
                      value={activeProfile.name}
                      onChange={(e) => updateActiveProfile({ name: e.target.value })}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-zinc-400 mb-1">@arroba</label>
                    <input
                      type="text"
                      value={activeProfile.handle}
                      onChange={(e) => updateActiveProfile({ handle: e.target.value })}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-zinc-400 mb-1">Idioma da Página</label>
                    <select
                      value={activeProfile.language || 'pt'}
                      onChange={(e) => updateActiveProfile({ language: e.target.value })}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                    >
                      <option value="pt">Português (BR)</option>
                      <option value="en">Inglês (Gringa)</option>
                      <option value="es">Espanhol</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs text-zinc-400 mb-1">Motor de IA da Logo</label>
                    <select
                      value={activeProfile.logo_provider || 'auto'}
                      onChange={(e) => updateActiveProfile({ logo_provider: e.target.value })}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                    >
                      {LOGO_PROVIDERS.map((lp) => (
                        <option key={lp.id} value={lp.id}>
                          {lp.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-zinc-400 mb-1">Tema / Nicho</label>
                    <select
                      value={activeProfile.theme || 'memes'}
                      onChange={(e) => updateActiveProfile({ theme: e.target.value })}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                    >
                      {PAGE_THEMES.map((t) => (
                        <option key={t.id} value={t.id}>
                          {t.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-xs text-zinc-400 mb-1">Detalhe visual extra (opcional)</label>
                  <input
                    type="text"
                    value={activeProfile.logo_style || ''}
                    onChange={(e) => updateActiveProfile({ logo_style: e.target.value })}
                    placeholder="Ex.: aura azul neon, coroa dourada, olhos brilhando, chapéu natal..."
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                  />
                </div>
              </div>

              {/* Aparência do Card 9:16 */}
              <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-semibold flex items-center gap-2">
                    <Palette className="w-4 h-4 text-violet-400" />
                    2. Aparência do Template 9:16 (Vídeo Grande)
                  </h3>
                  <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 font-medium">
                    Palco Ampliado 1080px
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      updateActiveProfile({
                        card_theme: 'light',
                        bg_color: '#FFFFFF',
                        text_color: '#111827',
                      })
                    }
                    className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
                      activeProfile.card_theme === 'light' ||
                      (activeProfile.bg_color || '').toUpperCase() === '#FFFFFF'
                        ? 'bg-white text-zinc-900 border-violet-500 ring-2 ring-violet-500/40'
                        : 'bg-zinc-950 border-zinc-800 text-zinc-300 hover:border-zinc-600'
                    }`}
                  >
                    <div className="text-xs font-bold">☀️ Fundo Branco · Escrita Preta</div>
                    <div className="text-[10px] opacity-75 mt-0.5">
                      Estilo editorial viral, altíssima leitura no feed
                    </div>
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      updateActiveProfile({
                        card_theme: 'dark',
                        bg_color: '#0A0A0D',
                        text_color: '#FFFFFF',
                      })
                    }
                    className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
                      activeProfile.card_theme === 'dark' ||
                      (!activeProfile.card_theme &&
                        (activeProfile.bg_color || '#000000').toUpperCase() !== '#FFFFFF')
                        ? 'bg-zinc-950 text-white border-violet-500 ring-2 ring-violet-500/40'
                        : 'bg-zinc-950 border-zinc-800 text-zinc-300 hover:border-zinc-600'
                    }`}
                  >
                    <div className="text-xs font-bold">🌙 Fundo Preto · Escrita Branca</div>
                    <div className="text-[10px] opacity-75 mt-0.5">
                      Modo cinema escuro clássico para Reels e Shorts
                    </div>
                  </button>
                </div>

                <div className="flex flex-wrap items-center gap-5">
                  <label className="inline-flex items-center gap-2 text-xs text-zinc-200 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(activeProfile.verified)}
                      onChange={(e) => updateActiveProfile({ verified: e.target.checked })}
                      className="accent-sky-500"
                    />
                    <CheckCircle2 className="w-3.5 h-3.5 text-sky-400" />
                    Selo azul verificado
                  </label>
                  <label className="inline-flex items-center gap-2 text-xs text-zinc-400">
                    Fundo
                    <input
                      type="color"
                      value={activeProfile.bg_color || '#000000'}
                      onChange={(e) =>
                        updateActiveProfile({ bg_color: e.target.value, card_theme: null })
                      }
                      className="w-7 h-7 rounded bg-zinc-950 border border-zinc-800 cursor-pointer"
                    />
                  </label>
                  <label className="inline-flex items-center gap-2 text-xs text-zinc-400">
                    Texto
                    <input
                      type="color"
                      value={activeProfile.text_color || '#FFFFFF'}
                      onChange={(e) =>
                        updateActiveProfile({ text_color: e.target.value, card_theme: null })
                      }
                      className="w-7 h-7 rounded bg-zinc-950 border border-zinc-800 cursor-pointer"
                    />
                  </label>
                </div>

                <div>
                  <label className="block text-xs text-zinc-400 mb-1">
                    Texto padrão acima do vídeo (opcional — vazio gera texto apelativo automático por IA!)
                  </label>
                  <textarea
                    rows={2}
                    value={activeProfile.default_header_text || ''}
                    onChange={(e) => updateActiveProfile({ default_header_text: e.target.value })}
                    placeholder="Deixe vazio para a IA criar um texto chamativo diferente para cada vídeo..."
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm resize-none"
                  />
                </div>
              </div>

              {/* Capa Padrão Travável dos Reels (Instagram) */}
              <div className="rounded-2xl bg-zinc-900/70 border border-fuchsia-500/30 p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-semibold flex items-center gap-2">
                    <ImageIcon className="w-4 h-4 text-fuchsia-400" />
                    2B. Capa Padrão dos Reels (Instagram)
                  </h3>
                  <label className="inline-flex items-center gap-2 text-xs font-semibold text-fuchsia-200 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(activeProfile.ig_cover_enabled || activeProfile.ig_cover_locked)}
                      disabled={Boolean(activeProfile.ig_cover_locked)}
                      onChange={(e) => updateActiveProfile({ ig_cover_enabled: e.target.checked })}
                      className="accent-fuchsia-500"
                    />
                    Usar capa nos Reels
                  </label>
                </div>

                <div className="flex flex-col sm:flex-row gap-4 items-start">
                  {/* Miniatura 9:16 com guia do grid central 1:1 */}
                  <div className="relative w-28 aspect-[9/16] rounded-xl bg-zinc-950 border border-zinc-800 overflow-hidden shrink-0 flex items-center justify-center">
                    {activeProfile.ig_cover_filename ? (
                      <>
                        <img
                          src={`/api/viral/ig-cover/${activeProfile.ig_cover_filename}`}
                          alt="Capa Reels Instagram"
                          className="w-full h-full object-cover"
                        />
                        <div
                          className="absolute inset-x-0 top-[21.8%] h-[56.3%] border-y border-dashed border-white/70 pointer-events-none flex items-end justify-center pb-0.5"
                          title="Área central visível no Grid do perfil do Instagram"
                        >
                          <span className="text-[8px] px-1 rounded bg-black/70 text-white/90">Grid 1:1</span>
                        </div>
                      </>
                    ) : (
                      <span className="text-[10px] text-zinc-500 text-center px-2">Sem capa 9:16</span>
                    )}
                  </div>

                  <div className="flex-1 min-w-0 space-y-2.5 w-full">
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={handleGenerateIgCoverAI}
                        disabled={coverLoading || Boolean(activeProfile.ig_cover_locked)}
                        className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-gradient-to-r from-fuchsia-600 to-violet-600 hover:from-fuchsia-500 hover:to-violet-500 disabled:opacity-40 text-white text-xs font-semibold cursor-pointer"
                      >
                        {coverLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wand2 className="w-3.5 h-3.5" />}
                        {coverLoading ? 'Gerando Capa...' : 'Gerar Capa com IA'}
                      </button>

                      <label
                        className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-medium ${
                          activeProfile.ig_cover_locked ? 'opacity-40 pointer-events-none' : 'cursor-pointer'
                        }`}
                      >
                        <Upload className="w-3.5 h-3.5" />
                        Subir Foto
                        <input
                          type="file"
                          accept=".png,.jpg,.jpeg,.webp"
                          onChange={handleIgCoverUpload}
                          className="hidden"
                        />
                      </label>

                      {activeProfile.ig_cover_filename && (
                        <>
                          <button
                            type="button"
                            onClick={() =>
                              updateActiveProfile({
                                ig_cover_locked: !activeProfile.ig_cover_locked,
                                ig_cover_enabled: true,
                              })
                            }
                            className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold border cursor-pointer ${
                              activeProfile.ig_cover_locked
                                ? 'bg-amber-600/25 border-amber-500/60 text-amber-200'
                                : 'bg-zinc-950 border-zinc-700 text-zinc-300 hover:bg-zinc-800'
                            }`}
                            title="Quando travada, TODOS os Reels desta página usarão sempre esta mesma capa fixa"
                          >
                            {activeProfile.ig_cover_locked ? (
                              <>
                                <Lock className="w-3.5 h-3.5" />
                                Capa Travada (Sempre Igual)
                              </>
                            ) : (
                              <>
                                <Unlock className="w-3.5 h-3.5" />
                                Travar em Todos os Reels
                              </>
                            )}
                          </button>

                          <a
                            href={`/api/viral/ig-cover/${activeProfile.ig_cover_filename}?download=1`}
                            download={`${(activeProfile.handle || 'pagina').replace(/[^a-zA-Z0-9_-]/g, '')}_capa_reels.jpg`}
                            className="inline-flex items-center gap-1 px-2.5 py-2 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-xs font-semibold"
                          >
                            <Download className="w-3.5 h-3.5" />
                            JPG
                          </a>
                        </>
                      )}
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-0.5">Motor IA da Capa</label>
                        <select
                          value={coverProvider}
                          onChange={(e) => setCoverProvider(e.target.value)}
                          disabled={Boolean(activeProfile.ig_cover_locked)}
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                        >
                          <option value="auto">Automático (melhor IA ativa)</option>
                          <option value="nanobanana">Nano Banana (Gemini Image)</option>
                          <option value="openrouter">OpenRouter Image</option>
                          <option value="cloudflare_flux">Cloudflare FLUX</option>
                          <option value="huggingface_flux">HuggingFace FLUX</option>
                          <option value="openai">OpenAI GPT-Image</option>
                          <option value="flux">FLUX Pollinations (grátis)</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-0.5">Modo de envio ao Instagram</label>
                        <select
                          value={activeProfile.ig_cover_method || 'auto'}
                          onChange={(e) => updateActiveProfile({ ig_cover_method: e.target.value })}
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                        >
                          <option value="auto">Automático (Meta cover_url → 1º frame)</option>
                          <option value="meta_cover_url">Somente cover_url oficial (Meta)</option>
                          <option value="frame0">Sempre 1º frame embutido (thumb_offset=0)</option>
                        </select>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      <input
                        type="text"
                        value={coverOverlayText}
                        onChange={(e) => setCoverOverlayText(e.target.value)}
                        disabled={Boolean(activeProfile.ig_cover_locked)}
                        placeholder="Texto opcional sobre a capa (ex.: PARAÍSOS DA TERRA)"
                        className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                      />
                      <input
                        type="text"
                        value={activeProfile.ig_cover_style || ''}
                        onChange={(e) => updateActiveProfile({ ig_cover_style: e.target.value })}
                        disabled={Boolean(activeProfile.ig_cover_locked)}
                        placeholder="Estilo extra IA (ex.: praia turquesa pôr do sol 4k)"
                        className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                      />
                    </div>

                    <input
                      type="text"
                      value={activeProfile.ig_cover_url || ''}
                      onChange={(e) => updateActiveProfile({ ig_cover_url: e.target.value })}
                      placeholder="Opcional: URL HTTPS direta da capa (vazio = envia automaticamente via Meta)"
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-[11px] text-zinc-300"
                    />
                  </div>
                </div>

                {/* Histórico de Capas salvas da página */}
                {Array.isArray(activeProfile.ig_cover_history) && activeProfile.ig_cover_history.length > 0 && (
                  <div className="pt-2 border-t border-zinc-800/80 space-y-1.5">
                    <div className="text-[11px] text-zinc-400 flex items-center gap-1.5">
                      <History className="w-3.5 h-3.5" />
                      Capas anteriores desta página (clique para reutilizar):
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {activeProfile.ig_cover_history.map((fname) => (
                        <button
                          key={fname}
                          type="button"
                          disabled={Boolean(activeProfile.ig_cover_locked)}
                          onClick={() => pushIgCoverWithHistory(fname)}
                          className="w-11 aspect-[9/16] rounded-lg overflow-hidden border border-zinc-700 hover:border-fuchsia-400 disabled:opacity-40 cursor-pointer"
                          title="Usar esta capa"
                        >
                          <img
                            src={`/api/viral/ig-cover/${fname}`}
                            alt="Capa anterior"
                            className="w-full h-full object-cover"
                          />
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Hub de Conexão das 4 Redes Sociais + Guia Passo a Passo */}
              <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-semibold flex items-center gap-2">
                    <Share2 className="w-4 h-4 text-sky-400" />
                    3. Conectar Contas Sociais (4 Redes)
                  </h3>
                  <button
                    onClick={() => setWizardOpen(true)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-sky-600 to-violet-600 hover:from-sky-500 hover:to-violet-500 text-white text-xs font-semibold shadow-sm cursor-pointer"
                  >
                    <HelpCircle className="w-3.5 h-3.5" />
                    Abrir Assistente Passo a Passo
                  </button>
                </div>

                {/* Abas das 4 plataformas */}
                <div className="grid grid-cols-4 gap-1.5">
                  {[
                    {
                      id: 'instagram',
                      label: 'Instagram',
                      ok: Boolean(activeProfile.ig_user_id && activeProfile.meta_access_token),
                    },
                    {
                      id: 'facebook',
                      label: 'Facebook',
                      ok: Boolean(activeProfile.fb_page_id && (activeProfile.fb_access_token || activeProfile.meta_access_token)),
                    },
                    {
                      id: 'tiktok',
                      label: 'TikTok',
                      ok: Boolean(activeProfile.tiktok_access_token),
                    },
                    {
                      id: 'youtube',
                      label: 'YouTube',
                      ok: Boolean(activeProfile.yt_client_id && activeProfile.yt_client_secret && activeProfile.yt_refresh_token),
                    },
                  ].map((net) => (
                    <button
                      key={net.id}
                      onClick={() => {
                        setSocialTab(net.id)
                        setTestNetResult(null)
                      }}
                      className={`py-2 px-2 rounded-xl text-xs font-semibold border flex items-center justify-center gap-1.5 cursor-pointer ${
                        socialTab === net.id
                          ? 'bg-violet-600/20 border-violet-500 text-white'
                          : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      <span
                        className={`w-2 h-2 rounded-full ${
                          net.ok ? 'bg-emerald-400' : 'bg-zinc-600'
                        }`}
                      />
                      {net.label}
                    </button>
                  ))}
                </div>

                {/* Campos + Guia por plataforma */}
                {socialTab === 'instagram' && (
                  <div className="space-y-3">
                    {showGuide && (
                      <div className="p-3 rounded-xl bg-sky-950/30 border border-sky-800/50 text-[11px] text-sky-100 space-y-1.5 leading-relaxed">
                        <div className="font-bold text-sky-300">Passo a passo — Instagram Reels (Meta API oficial):</div>
                        <ol className="list-decimal pl-4 space-y-1">
                          <li>No app do Instagram, mude sua conta para <strong>Profissional / Criador</strong> e vincule-a a uma Página do Facebook.</li>
                          <li>
                            Acesse{' '}
                            <a href="https://developers.facebook.com/apps/" target="_blank" rel="noreferrer" className="underline text-sky-300 inline-flex items-center gap-0.5">
                              Meta for Developers <ExternalLink className="w-3 h-3" />
                            </a>{' '}
                            → <strong>Criar App</strong> → tipo <em>Outros → Negócios</em> → adicione <strong>Instagram Graph API</strong>.
                          </li>
                          <li>
                            Abra o{' '}
                            <a href="https://developers.facebook.com/tools/explorer/" target="_blank" rel="noreferrer" className="underline text-sky-300 inline-flex items-center gap-0.5">
                              Graph API Explorer <ExternalLink className="w-3 h-3" />
                            </a>, marque as permissões <code>instagram_basic</code>, <code>instagram_content_publish</code> e <code>pages_show_list</code>, e clique em <strong>Generate Access Token</strong>.
                          </li>
                          <li>Consulte <code>me/accounts?fields=instagram_business_account</code> no Explorer para copiar o <strong>Instagram User ID</strong> (começa com <code>178414...</code>).</li>
                          <li>Cole os dois campos abaixo, clique em <strong>Testar Conexão</strong> e depois em <strong>Salvar Páginas</strong>.</li>
                        </ol>
                      </div>
                    )}
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Instagram Business User ID</label>
                        <input
                          type="text"
                          value={activeProfile.ig_user_id || ''}
                          onChange={(e) => updateActiveProfile({ ig_user_id: e.target.value })}
                          placeholder="178414..."
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Meta Access Token</label>
                        <input
                          type="password"
                          value={activeProfile.meta_access_token || ''}
                          onChange={(e) => updateActiveProfile({ meta_access_token: e.target.value })}
                          placeholder="EAAG..."
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                    </div>
                  </div>
                )}

                {socialTab === 'facebook' && (
                  <div className="space-y-3">
                    {showGuide && (
                      <div className="p-3 rounded-xl bg-sky-950/30 border border-sky-800/50 text-[11px] text-sky-100 space-y-1.5 leading-relaxed">
                        <div className="font-bold text-sky-300">Passo a passo — Página do Facebook (Meta API oficial):</div>
                        <ol className="list-decimal pl-4 space-y-1">
                          <li>Abra sua Página no Facebook → <strong>Sobre → Transparência da Página</strong> e copie o <strong>ID da Página</strong>.</li>
                          <li>
                            No{' '}
                            <a href="https://developers.facebook.com/tools/explorer/" target="_blank" rel="noreferrer" className="underline text-sky-300 inline-flex items-center gap-0.5">
                              Graph API Explorer <ExternalLink className="w-3 h-3" />
                            </a>, selecione sua Página em <em>Usuário ou Página</em> com as permissões <code>pages_manage_posts</code> e <code>pages_read_engagement</code>.
                          </li>
                          <li>Cole o ID e o Page Access Token abaixo (ou deixe o token vazio para reutilizar o mesmo token da aba Instagram).</li>
                        </ol>
                      </div>
                    )}
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Facebook Page ID</label>
                        <input
                          type="text"
                          value={activeProfile.fb_page_id || ''}
                          onChange={(e) => updateActiveProfile({ fb_page_id: e.target.value })}
                          placeholder="102938..."
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Page Access Token (opcional se já colocou no IG)</label>
                        <input
                          type="password"
                          value={activeProfile.fb_access_token || ''}
                          onChange={(e) => updateActiveProfile({ fb_access_token: e.target.value })}
                          placeholder="EAAG..."
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                    </div>
                  </div>
                )}

                {socialTab === 'tiktok' && (
                  <div className="space-y-3">
                    {showGuide && (
                      <div className="p-3 rounded-xl bg-sky-950/30 border border-sky-800/50 text-[11px] text-sky-100 space-y-1.5 leading-relaxed">
                        <div className="font-bold text-sky-300">Passo a passo — TikTok (Content Posting API v2):</div>
                        <ol className="list-decimal pl-4 space-y-1">
                          <li>
                            Acesse{' '}
                            <a href="https://developers.tiktok.com/" target="_blank" rel="noreferrer" className="underline text-sky-300 inline-flex items-center gap-0.5">
                              TikTok for Developers <ExternalLink className="w-3 h-3" />
                            </a>{' '}
                            e crie um App com o produto <strong>Content Posting API</strong>.
                          </li>
                          <li>Ative os escopos <code>user.info.basic</code> e <code>video.upload</code> (para Rascunhos/Inbox — funciona imediato em modo sandbox) ou <code>video.publish</code> (para publicação direta após revisão).</li>
                          <li>Gere o <strong>Access Token OAuth2</strong> da sua conta e cole abaixo. No modo <strong>Rascunhos (Inbox)</strong>, o vídeo cai pronto na caixa de entrada do seu app TikTok no celular!</li>
                        </ol>
                      </div>
                    )}
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">TikTok Access Token (OAuth2)</label>
                        <input
                          type="password"
                          value={activeProfile.tiktok_access_token || ''}
                          onChange={(e) => updateActiveProfile({ tiktok_access_token: e.target.value })}
                          placeholder="act.xxxx..."
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Modo de envio TikTok</label>
                        <select
                          value={activeProfile.tiktok_post_mode || 'inbox'}
                          onChange={(e) => updateActiveProfile({ tiktok_post_mode: e.target.value })}
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                        >
                          <option value="inbox">Rascunhos / Inbox (mais fácil, sem auditoria)</option>
                          <option value="direct">Publicação Direta (Direct Post)</option>
                        </select>
                      </div>
                    </div>
                  </div>
                )}

                {socialTab === 'youtube' && (
                  <div className="space-y-3">
                    {showGuide && (
                      <div className="p-3 rounded-xl bg-sky-950/30 border border-sky-800/50 text-[11px] text-sky-100 space-y-1.5 leading-relaxed">
                        <div className="font-bold text-sky-300">Passo a passo — YouTube Shorts (YouTube Data API v3):</div>
                        <ol className="list-decimal pl-4 space-y-1">
                          <li>
                            Abra o{' '}
                            <a href="https://console.cloud.google.com/apis/library/youtube.googleapis.com" target="_blank" rel="noreferrer" className="underline text-sky-300 inline-flex items-center gap-0.5">
                              Google Cloud Console <ExternalLink className="w-3 h-3" />
                            </a>{' '}
                            e ative a <strong>YouTube Data API v3</strong>.
                          </li>
                          <li>Vá em <strong>Credenciais → Criar Credenciais → ID do Cliente OAuth 2.0 (Aplicativo Web)</strong> e adicione <code>https://developers.google.com/oauthplayground</code> como URI de redirecionamento. Copie o <strong>Client ID</strong> e <strong>Client Secret</strong>.</li>
                          <li>
                            Abra o{' '}
                            <a href="https://developers.google.com/oauthplayground/" target="_blank" rel="noreferrer" className="underline text-sky-300 inline-flex items-center gap-0.5">
                              OAuth 2.0 Playground <ExternalLink className="w-3 h-3" />
                            </a>, clique na engrenagem (canto superior direito) → marque <em>Use your own OAuth credentials</em> → cole Client ID e Secret.
                          </li>
                          <li>Selecione os escopos <code>https://www.googleapis.com/auth/youtube.upload</code> e <code>youtube.readonly</code> → <strong>Authorize APIs</strong> → <strong>Exchange authorization code for tokens</strong> e copie o <strong>Refresh Token</strong>!</li>
                        </ol>
                      </div>
                    )}
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">OAuth Client ID</label>
                        <input
                          type="text"
                          value={activeProfile.yt_client_id || ''}
                          onChange={(e) => updateActiveProfile({ yt_client_id: e.target.value })}
                          placeholder="xxxx.apps.googleusercontent.com"
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">OAuth Client Secret</label>
                        <input
                          type="password"
                          value={activeProfile.yt_client_secret || ''}
                          onChange={(e) => updateActiveProfile({ yt_client_secret: e.target.value })}
                          placeholder="GOCSPX-..."
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Refresh Token</label>
                        <input
                          type="password"
                          value={activeProfile.yt_refresh_token || ''}
                          onChange={(e) => updateActiveProfile({ yt_refresh_token: e.target.value })}
                          placeholder="1//04..."
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Privacidade dos Shorts</label>
                        <select
                          value={activeProfile.yt_privacy || 'public'}
                          onChange={(e) => updateActiveProfile({ yt_privacy: e.target.value })}
                          className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                        >
                          <option value="public">Público</option>
                          <option value="unlisted">Não listado</option>
                          <option value="private">Privado (revisar antes)</option>
                        </select>
                      </div>
                    </div>
                  </div>
                )}

                {/* Proxy Dedicado da Página (IP Isolado · Anti-Ban) */}
                <div className="p-3.5 rounded-xl bg-zinc-950/75 border border-emerald-500/25 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Globe className="w-4 h-4 text-emerald-400 shrink-0" />
                      <span className="text-xs font-bold text-emerald-200">
                        Proxy Dedicado desta Página (IP Isolado · Anti-Ban)
                      </span>
                      {activeProfile.proxy_url?.trim() ? (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 border border-emerald-500/40 text-emerald-300">
                          IP Próprio Ativo
                        </span>
                      ) : settings?.safety?.publish_proxy_url?.trim() ? (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-sky-500/15 border border-sky-500/35 text-sky-300">
                          Usando Proxy Global
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-zinc-800 text-zinc-400">
                          Opcional (Rede Direta)
                        </span>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => setShowProxyPass((v) => !v)}
                      className="inline-flex items-center gap-1 text-[11px] text-zinc-400 hover:text-white cursor-pointer"
                    >
                      {showProxyPass ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                      {showProxyPass ? 'Ocultar' : 'Mostrar'}
                    </button>
                  </div>

                  <p className="text-[11px] text-zinc-400 leading-relaxed">
                    Todas as publicações, agendamentos e validações de API desta página sairão por este IP (nunca pela sua rede real). Aceita{' '}
                    <code className="text-zinc-300">http://user:senha@ip:porta</code>,{' '}
                    <code className="text-zinc-300">socks5://user:senha@ip:porta</code> ou{' '}
                    <code className="text-zinc-300">ip:porta:user:senha</code>.
                    <br />
                    <span className="text-zinc-500">
                      Dica anti-ban: use 1 <strong>Proxy Residencial ISP Estático</strong> exclusivo por conta (ex.: Proxy-Seller ou IPRoyal, região Brasil). Deixe vazio para herdar o Proxy Global em Configurações → Modo Proteção.
                    </span>
                  </p>

                  <div className="flex flex-col sm:flex-row gap-2">
                    <input
                      type={showProxyPass ? 'text' : 'password'}
                      value={activeProfile.proxy_url || ''}
                      onChange={(e) => {
                        updateActiveProfile({ proxy_url: e.target.value })
                        setProxyTestResult(null)
                      }}
                      placeholder="http://usuario:senha@ip:porta  ou  ip:porta:usuario:senha  ou  socks5://..."
                      className="flex-1 bg-zinc-900 border border-zinc-800 focus:border-emerald-500/60 focus:outline-none rounded-xl px-3 py-2 text-xs font-mono text-zinc-100"
                    />
                    <button
                      type="button"
                      onClick={handleTestProxy}
                      disabled={testingProxy}
                      className="inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-xs font-semibold cursor-pointer disabled:opacity-50 shrink-0"
                    >
                      {testingProxy ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <ShieldCheck className="w-3.5 h-3.5" />
                      )}
                      {testingProxy ? 'Verificando IP...' : 'Testar Proxy & Ver IP'}
                    </button>
                  </div>

                  {proxyTestResult && (
                    <div
                      className={`p-2.5 rounded-xl border text-[11px] leading-relaxed ${
                        proxyTestResult.ok
                          ? 'bg-emerald-950/45 border-emerald-600/50 text-emerald-200'
                          : 'bg-red-950/45 border-red-600/50 text-red-200'
                      }`}
                    >
                      {proxyTestResult.message}
                    </div>
                  )}

                  {/* Identidade de Máquina / SO / Device ID exclusiva por página */}
                  <div className="pt-3 border-t border-zinc-800/80 space-y-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <MonitorSmartphone className="w-4 h-4 text-violet-400 shrink-0" />
                        <span className="text-xs font-bold text-violet-200">
                          Identidade da Máquina, Sistema Operacional &amp; Device ID
                        </span>
                        {activeProfile.device_identity?.enabled ? (
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-violet-500/20 border border-violet-500/40 text-violet-200">
                            {activeProfile.device_identity.os_name} · {activeProfile.device_identity.machine_name}
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-zinc-800 text-zinc-400">
                            Não gerada (padrão)
                          </span>
                        )}
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => handleGenerateIdentity('auto')}
                          disabled={generatingIdent}
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-violet-600/25 hover:bg-violet-600/35 border border-violet-500/45 text-violet-200 text-[11px] font-semibold cursor-pointer disabled:opacity-50"
                          title="Sorteia um SO, modelo de dispositivo, Hostname, Device ID e User-Agent diferentes das suas outras páginas"
                        >
                          {generatingIdent ? (
                            <Loader2 className="w-3 h-3 animate-spin" />
                          ) : (
                            <RefreshCw className="w-3 h-3" />
                          )}
                          {activeProfile.device_identity?.enabled ? 'Trocar Máquina / Novos IDs' : 'Gerar Máquina Única'}
                        </button>
                        {activeProfile.device_identity?.enabled && (
                          <button
                            type="button"
                            onClick={handleCopyAntidetect}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-sky-600/20 hover:bg-sky-600/30 border border-sky-500/40 text-sky-200 text-[11px] font-semibold cursor-pointer"
                            title="Copia Proxy + SO + User-Agent + Resolução + CPU/RAM + Fuso para espelhar esta conta no AdsPower ou Dolphin{anty}"
                          >
                            <Copy className="w-3 h-3" />
                            Copiar p/ AdsPower / Dolphin
                          </button>
                        )}
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      <div>
                        <label className="block text-[10px] text-zinc-400 mb-1">
                          Sistema Operacional &amp; Aparelho desta conta
                        </label>
                        <select
                          value={activeProfile.device_identity?.preset_id || ''}
                          onChange={(e) => {
                            const val = e.target.value
                            if (!val) {
                              updateActiveProfile({ device_identity: null })
                            } else {
                              handleGenerateIdentity(val)
                            }
                          }}
                          className="w-full bg-zinc-900 border border-zinc-800 rounded-xl px-2.5 py-1.5 text-xs text-zinc-100"
                        >
                          <option value="">Padrão (sem perfil de dispositivo)</option>
                          {devicePresets.map((dp) => (
                            <option key={dp.id} value={dp.id}>
                              {dp.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="block text-[10px] text-zinc-400 mb-1">Fuso Horário da Conta (BR)</label>
                        <select
                          value={activeProfile.device_identity?.timezone || 'America/Sao_Paulo'}
                          onChange={(e) => {
                            if (activeProfile.device_identity) {
                              updateActiveProfile({
                                device_identity: { ...activeProfile.device_identity, timezone: e.target.value },
                              })
                            } else {
                              handleGenerateIdentity('auto', e.target.value)
                            }
                          }}
                          className="w-full bg-zinc-900 border border-zinc-800 rounded-xl px-2.5 py-1.5 text-xs text-zinc-100"
                        >
                          {(brTimezones.length
                            ? brTimezones
                            : [{ id: 'America/Sao_Paulo', label: 'São Paulo / Brasília (UTC-3)' }]
                          ).map((tz) => (
                            <option key={tz.id} value={tz.id}>
                              {tz.label}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>

                    {activeProfile.device_identity?.enabled && (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 p-2.5 rounded-xl bg-zinc-900/80 border border-white/8 text-[10px] font-mono text-zinc-300">
                        <div className="truncate">
                          <span className="text-zinc-500">Máquina:</span> {activeProfile.device_identity.device_model} ({activeProfile.device_identity.machine_name})
                        </div>
                        <div className="truncate">
                          <span className="text-zinc-500">Device ID:</span> {activeProfile.device_identity.device_id}
                        </div>
                        <div className="truncate">
                          <span className="text-zinc-500">Tela / HW:</span> {activeProfile.device_identity.screen_resolution} · {activeProfile.device_identity.hardware_concurrency}c / {activeProfile.device_identity.device_memory}GB
                        </div>
                        <div className="truncate">
                          <span className="text-zinc-500">Upload / Meta:</span> {activeProfile.device_identity.upload_prefix}xxxx.mp4 · {activeProfile.meta_app_id ? `App #${activeProfile.meta_app_id.slice(-4)} ✓` : 'Sem App ID próprio'}
                        </div>
                      </div>
                    )}

                    <p className="text-[10px] text-zinc-500 leading-relaxed">
                      Cada conta configurada aqui envia <strong>User-Agent, Client Hints, idioma, nome de arquivo e carimbo MP4 próprios</strong> — nunca repetindo os dados de outra página. Para manter o mesmo isolamento ao abrir o Instagram/Facebook no navegador, use <strong>Copiar p/ AdsPower / Dolphin</strong> (ambos têm plano grátis para até 3–5 contas).
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-zinc-800/80">
                  <button
                    onClick={() => handleTestSocial(socialTab)}
                    disabled={testingNet}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold cursor-pointer"
                  >
                    {testingNet ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <PlugZap className="w-3.5 h-3.5 text-amber-400" />}
                    Testar Conexão ({socialTab.toUpperCase()})
                  </button>
                  <span className="text-[11px] text-zinc-500">
                    Lembre de clicar em <strong>Salvar Páginas</strong> no topo após preencher.
                  </span>
                </div>

                {testNetResult && testNetResult.platform === socialTab && (
                  <div
                    className={`p-2.5 rounded-xl border text-xs ${
                      testNetResult.ok
                        ? 'bg-emerald-950/50 border-emerald-700/60 text-emerald-200'
                        : 'bg-red-950/50 border-red-700/60 text-red-200'
                    }`}
                  >
                    {testNetResult.message}
                  </div>
                )}
              </div>
            </>
          )}
        </div>

        {/* Coluna 3: Preview 9:16 */}
        <div className="xl:col-span-4">
          <div className="sticky top-24 rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 flex flex-col items-center gap-4">
            <div className="w-full flex items-center justify-between">
              <span className="text-sm font-semibold">Preview do Card 9:16</span>
              <button
                onClick={handlePreviewTemplate}
                disabled={!activeProfile || previewLoading}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 disabled:opacity-40 text-xs font-semibold cursor-pointer"
              >
                {previewLoading ? (
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                ) : (
                  <Eye className="w-3.5 h-3.5" />
                )}
                Atualizar
              </button>
            </div>
            <div className="relative w-64 aspect-[9/16] rounded-2xl bg-black border border-zinc-800 overflow-hidden flex items-center justify-center shadow-2xl">
              {previewUrl ? (
                <>
                  <img
                    src={previewUrl}
                    alt="Preview Template 9:16"
                    className="w-full h-full object-contain"
                  />
                  {previewBox && (
                    <div
                      className="absolute pointer-events-none bg-gradient-to-br from-sky-500/35 via-teal-500/25 to-emerald-500/35 border-y border-sky-400/70 flex flex-col items-center justify-center text-center px-3"
                      style={{
                        left: `${(previewBox.x / 1080) * 100}%`,
                        top: `${(previewBox.y / 1920) * 100}%`,
                        width: `${(previewBox.w / 1080) * 100}%`,
                        height: `${(previewBox.h / 1920) * 100}%`,
                      }}
                    >
                      <span className="px-2.5 py-1 rounded-full bg-black/70 text-[10px] font-bold text-white shadow">
                        Área do Vídeo ({previewBox.w}×{previewBox.h}px)
                      </span>
                      <span className="mt-1 text-[9px] text-white/90 bg-black/50 px-2 py-0.5 rounded">
                        {Math.round((previewBox.h / 1920) * 100)}% da altura · Ponta a ponta
                      </span>
                    </div>
                  )}
                </>
              ) : (
                <span className="text-xs text-zinc-600 text-center px-6">
                  Clique em "Atualizar" para visualizar como o cabeçalho da página aparecerá nos seus vídeos
                </span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Assistente Interativo Passo a Passo (4 Redes) */}
      {wizardOpen && activeProfile && (
        <SocialConnectWizard
          profile={activeProfile}
          initialPlatform={socialTab}
          onUpdateProfile={updateActiveProfile}
          onSaveAll={handleSave}
          onClose={() => setWizardOpen(false)}
          notify={notify}
        />
      )}

      {/* Modal de Aviso antes de substituir Logo existente */}
      {confirmRegenOpen && activeProfile?.avatar_filename && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md rounded-2xl bg-zinc-900 border border-amber-600/50 p-5 space-y-4 shadow-2xl">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-xl bg-amber-500/15 border border-amber-500/40 flex items-center justify-center shrink-0">
                <AlertTriangle className="w-5 h-5 text-amber-400" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-white">Substituir a logo padrão desta página?</h3>
                <p className="text-xs text-zinc-400 mt-1 leading-relaxed">
                  A página <strong className="text-zinc-200">{activeProfile.name}</strong> já possui uma logo definida. Gerar outra com IA muda a identidade visual das próximas postagens.
                </p>
                <p className="text-[11px] text-zinc-500 mt-1">
                  Dica: baixe um backup da logo atual antes ou use o botão <strong>Travar</strong> para manter sempre o mesmo padrão. A logo atual também ficará salva no histórico.
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-end gap-2 pt-2 border-t border-zinc-800">
              <a
                href={`/api/viral/avatar/${activeProfile.avatar_filename}?download=1`}
                download={`${(activeProfile.handle || activeProfile.name || 'logo').replace(/[^a-zA-Z0-9_-]/g, '')}_backup.png`}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-xs font-semibold mr-auto"
              >
                <Download className="w-3.5 h-3.5" />
                Baixar Atual
              </a>
              <button
                onClick={() => setConfirmRegenOpen(false)}
                className="px-3.5 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-medium cursor-pointer"
              >
                Cancelar
              </button>
              <button
                onClick={executeGenerateLogoAI}
                className="px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer"
              >
                Gerar Nova Logo
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
