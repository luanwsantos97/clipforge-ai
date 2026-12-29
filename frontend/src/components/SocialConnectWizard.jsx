import { useState } from 'react'
import { createPortal } from 'react-dom'
import {
  X,
  ExternalLink,
  Copy,
  CheckCircle2,
  Circle,
  PlugZap,
  Save,
  Loader2,
  Sparkles,
  ChevronRight,
  ChevronLeft,
  Search,
  ShieldCheck,
  AlertTriangle,
  KeyRound,
  Eye,
  EyeOff,
  Check,
  Wrench,
  ChevronDown,
  ChevronUp,
  Infinity as InfinityIcon,
  Layers,
  Info,
  Image as ImageIcon,
  ZoomIn,
  Globe,
} from 'lucide-react'
import { api } from '../api/client'

const STEP_VISUAL_GUIDES = {
  meta_0: {
    src: '/guides/meta_passo_1_vinculo.png',
    title: 'Guia Visual · Passo 1: Instagram Profissional & Vínculo',
    caption: 'Onde ativar a conta profissional no celular e confirmar o vínculo em Contas Vinculadas.',
  },
  meta_1: {
    src: '/guides/meta_passo_2_app_meta.png',
    title: 'Guia Visual · Passo 2: Onde pegar o App ID e Chave Secreta',
    caption: 'No menu esquerdo do Meta for Developers: Configurações do app → Básico → Mostrar Chave Secreta.',
  },
  meta_2: {
    src: '/guides/meta_passo_3_graph_explorer.png',
    title: 'Guia Visual · Passo 3: Os 5 pontos exatos no Graph API Explorer',
    caption: 'Mantenha em "Token do usuário" (NÃO Página!) e marque sua Página + Instagram no pop-up do Facebook.',
  },
  meta_3: {
    src: '/guides/meta_passo_4_permanente.png',
    title: 'Guia Visual · Passo 4: Token Permanente + IDs em 1 clique',
    caption: 'Cole o token EAA..., clique no botão verde e escolha sua página na lista abaixo.',
  },
  meta_4: {
    src: '/guides/meta_passo_5_raiox_salvar.png',
    title: 'Guia Visual · Passo 5: Raio-X, Teste ao Vivo e Salvar',
    caption: 'Confirme o selo PERMANENTE + 6/6 permissões OK, teste IG + FB e clique em Salvar Conexão.',
  },
  tiktok_0: {
    src: '/guides/tiktok_guia_conexao.png',
    title: 'Guia Visual · Fluxo completo do TikTok (Modo Inbox)',
    caption: 'Resumo dos 3 passos: Criar App → Ativar escopos Inbox → Colar token OAuth2.',
  },
  tiktok_1: {
    src: '/guides/tiktok_guia_conexao.png',
    title: 'Guia Visual · Escopos recomendados do TikTok',
    caption: 'user.info.basic + video.upload liberam envio imediato para Rascunhos (Inbox).',
  },
  tiktok_2: {
    src: '/guides/tiktok_guia_conexao.png',
    title: 'Guia Visual · Colar Token, Testar e Salvar',
    caption: 'Cole o Access Token OAuth2, deixe em Rascunhos / Inbox, teste e salve.',
  },
  youtube_0: {
    src: '/guides/youtube_guia_conexao.png',
    title: 'Guia Visual · Fluxo completo do YouTube Shorts (OAuth 2.0)',
    caption: 'Ative a YouTube Data API v3, crie credenciais Web e gere o Refresh Token no Playground.',
  },
  youtube_1: {
    src: '/guides/youtube_guia_conexao.png',
    title: 'Guia Visual · Credenciais OAuth Web no Google Cloud',
    caption: 'Lembre de cadastrar developers.google.com/oauthplayground como URI de redirecionamento.',
  },
  youtube_2: {
    src: '/guides/youtube_guia_conexao.png',
    title: 'Guia Visual · Refresh Token no OAuth 2.0 Playground',
    caption: 'Clique na engrenagem → Use your own OAuth credentials → autorize youtube.upload.',
  },
  youtube_3: {
    src: '/guides/youtube_guia_conexao.png',
    title: 'Guia Visual · Colar chaves, Testar e Salvar',
    caption: 'Com Client ID, Client Secret e Refresh Token salvos, o ClipForge renova o token sozinho.',
  },
}

const META_SCOPES = [
  { name: 'pages_show_list', desc: 'Listar suas Páginas do Facebook' },
  { name: 'pages_read_engagement', desc: 'Ler dados e vínculo da Página' },
  { name: 'pages_manage_posts', desc: 'Publicar e agendar no Facebook' },
  { name: 'instagram_basic', desc: 'Ler ID 1784... do Instagram' },
  { name: 'instagram_content_publish', desc: 'Publicar Reels e fotos no IG' },
  { name: 'business_management', desc: 'Acessar contas no Business Suite' },
]

const META_TROUBLESHOOTING = [
  {
    q: 'Minha Página ou conta Instagram não apareceu ao buscar pelo Token',
    a: 'No Graph API Explorer, ao clicar em "Generate Access Token", clique em "Editar configurações anteriores" na janela do Facebook e marque TANTO a Página do Facebook quanto a conta do Instagram (ou selecione "Optar por participar em todas as páginas atuais e futuras"). Confirme também que o Instagram está em modo Profissional e vinculado à Página.',
  },
  {
    q: 'Erro #190 ("Session has expired") ao publicar depois de 2 horas',
    a: 'Tokens gerados direto no Graph API Explorer expiram em ~1 a 2 horas. Preencha o App ID e a Chave Secreta (Passo 2) e clique em "Descobrir Páginas & Tornar Token Permanente" no Passo 4 — o token da Página passará a ser ♾️ PERMANENTE (expires_at = 0).',
  },
  {
    q: 'Erro #100 ("No permission to publish") no Facebook',
    a: 'Faltou marcar "pages_manage_posts" ou "pages_read_engagement" ao gerar o token, ou a página específica não foi marcada no pop-up. Volte ao Passo 3, adicione todas as 6 permissões e gere novamente.',
  },
  {
    q: 'Quero conectar uma 2ª, 3ª ou mais Páginas no ClipForge — preciso criar outro App Meta?',
    a: 'NÃO! Um único App Meta serve para TODAS as suas páginas e contas Instagram. Basta criar a nova página em "Páginas & Redes", pular direto para o Passo 3 deste assistente, marcar a nova página no pop-up do Facebook e escolher ela no Passo 4.',
  },
]

const TABS = [
  {
    id: 'meta',
    name: 'Instagram + Facebook',
    sub: '1 App + 1 Token Permanente conecta ambos',
    badge: 'Meta Graph API',
    color: 'from-fuchsia-600 via-violet-600 to-sky-600',
    steps: [
      { id: 'prep', title: 'Conta Profissional & Vínculo', short: 'Pré-requisitos' },
      { id: 'app', title: 'App Meta (App ID + Secret)', short: 'Só 1 vez na vida' },
      { id: 'perms', title: 'Gerar Token (6 Permissões)', short: 'Graph Explorer' },
      { id: 'convert', title: 'Descobrir & Tornar Permanente', short: '1 clique ♾️' },
      { id: 'verify', title: 'Raio-X, Testar & Salvar', short: 'Validação ao vivo' },
    ],
  },
  {
    id: 'tiktok',
    name: 'TikTok',
    sub: 'Envio para Rascunhos (Inbox) ou Direto',
    badge: 'Content Posting API v2',
    color: 'from-rose-600 to-cyan-600',
    steps: [
      { id: 'tt_app', title: 'Criar App no TikTok Developers', short: 'App + Produto' },
      { id: 'tt_scope', title: 'Ativar Escopos & Token', short: 'Inbox imediato' },
      { id: 'tt_save', title: 'Colar Token, Testar & Salvar', short: 'Finalizar' },
    ],
  },
  {
    id: 'youtube',
    name: 'YouTube Shorts',
    sub: 'Upload automático via YouTube Data API v3',
    badge: 'Google OAuth 2.0',
    color: 'from-red-600 to-orange-600',
    steps: [
      { id: 'yt_api', title: 'Ativar YouTube Data API v3', short: 'Google Cloud' },
      { id: 'yt_oauth', title: 'Criar Credenciais OAuth Web', short: 'Client ID/Secret' },
      { id: 'yt_refresh', title: 'Gerar Refresh Token Permanente', short: 'OAuth Playground' },
      { id: 'yt_save', title: 'Colar Chaves, Testar & Salvar', short: 'Finalizar' },
    ],
  },
]

function mapInitialTab(initialPlatform) {
  if (initialPlatform === 'tiktok') return 'tiktok'
  if (initialPlatform === 'youtube') return 'youtube'
  return 'meta'
}

export default function SocialConnectWizard({
  profile,
  initialPlatform = 'meta',
  onUpdateProfile,
  onSaveAll,
  onClose,
  notify,
}) {
  const [tabId, setTabId] = useState(() => mapInitialTab(initialPlatform))
  const [stepIdx, setStepIdx] = useState(0)
  const [doneSteps, setDoneSteps] = useState({})
  const [showSecrets, setShowSecrets] = useState(false)
  const [copiedKey, setCopiedKey] = useState('')
  const [showTrouble, setShowTrouble] = useState(false)
  const [showVisualGuide, setShowVisualGuide] = useState(true)
  const [zoomedGuide, setZoomedGuide] = useState(null)

  // Estados de ações Meta / Redes
  const [rawInputToken, setRawInputToken] = useState(
    () => profile?.meta_access_token || profile?.fb_access_token || ''
  )
  const [discovering, setDiscovering] = useState(false)
  const [discoveredPages, setDiscoveredPages] = useState([])
  const [inspecting, setInspecting] = useState(false)
  const [tokenXray, setTokenXray] = useState(null)
  const [testing, setTesting] = useState(false)
  const [testResults, setTestResults] = useState({}) // { instagram: {...}, facebook: {...}, tiktok: {...}, youtube: {...} }
  const [saving, setSaving] = useState(false)
  const [actionBanner, setActionBanner] = useState(null)

  const currentTab = TABS.find((t) => t.id === tabId) || TABS[0]
  const totalSteps = currentTab.steps.length
  const currentStep = currentTab.steps[stepIdx] || currentTab.steps[0]
  const progressPct = Math.round(((stepIdx + 1) / totalSteps) * 100)
  const currentVisualGuide = STEP_VISUAL_GUIDES[`${tabId}_${stepIdx}`] || null

  const igConnected = Boolean(profile?.ig_user_id && profile?.meta_access_token)
  const fbConnected = Boolean(profile?.fb_page_id && (profile?.fb_access_token || profile?.meta_access_token))
  const ttConnected = Boolean(profile?.tiktok_access_token)
  const ytConnected = Boolean(profile?.yt_client_id && profile?.yt_client_secret && profile?.yt_refresh_token)

  const tabStatus = (id) => {
    if (id === 'meta') {
      if (igConnected && fbConnected) return { ok: true, label: 'IG + FB Conectados ✓' }
      if (igConnected) return { ok: true, label: 'IG Conectado (falta FB)' }
      if (fbConnected) return { ok: true, label: 'FB Conectado (falta IG)' }
      return { ok: false, label: 'Não conectado' }
    }
    if (id === 'tiktok') return ttConnected ? { ok: true, label: 'Conectado ✓' } : { ok: false, label: 'Opcional' }
    if (id === 'youtube') return ytConnected ? { ok: true, label: 'Conectado ✓' } : { ok: false, label: 'Opcional' }
    return { ok: false, label: '' }
  }

  const copyVal = (txt, key = txt) => {
    navigator.clipboard.writeText(txt)
    setCopiedKey(key)
    notify('Copiado para a área de transferência!')
    setTimeout(() => setCopiedKey((prev) => (prev === key ? '' : prev)), 1800)
  }

  const switchTab = (nextId) => {
    setTabId(nextId)
    setStepIdx(0)
    setActionBanner(null)
  }

  const markDone = (idx) => {
    setDoneSteps((prev) => ({ ...prev, [`${tabId}_${idx}`]: true }))
  }

  const toggleDone = (idx) => {
    const k = `${tabId}_${idx}`
    setDoneSteps((prev) => ({ ...prev, [k]: !prev[k] }))
  }

  const getActiveMetaToken = () =>
    (rawInputToken || profile?.meta_access_token || profile?.fb_access_token || '').trim()

  // Fluxo mágico de 1 clique: converte em Permanente (se App ID+Secret preenchidos) + descobre todas as páginas!
  const handleDiscoverAndExtendMeta = async () => {
    const tok = getActiveMetaToken()
    if (!tok) {
      notify('Cole o Token gerado no Graph API Explorer (começa com EAA...) primeiro.', 'error')
      return
    }
    setDiscovering(true)
    setActionBanner(null)
    try {
      const hasAppCreds = Boolean(profile?.meta_app_id?.trim() && profile?.meta_app_secret?.trim())
      if (hasAppCreds) {
        const res = await api.extendMetaToken({
          app_id: profile.meta_app_id.trim(),
          app_secret: profile.meta_app_secret.trim(),
          access_token: tok,
          fb_page_id: profile?.fb_page_id || '',
          profile,
        })
        if (res.ok && res.pages?.length > 0) {
          setDiscoveredPages(res.pages)
          if (res.pages.length === 1) {
            const pg = res.pages[0]
            onUpdateProfile({
              fb_page_id: pg.fb_page_id || '',
              fb_access_token: pg.fb_access_token || res.permanent_page_token || tok,
              meta_access_token: pg.fb_access_token || res.permanent_page_token || tok,
              ig_user_id: pg.ig_user_id || '',
            })
            setRawInputToken(pg.fb_access_token || res.permanent_page_token || tok)
            markDone(3)
          }
          setActionBanner({
            ok: true,
            title: `♾️ Token Permanente gerado! ${res.pages.length} página(s) encontrada(s).`,
            desc:
              res.pages.length === 1
                ? `Tudo já foi preenchido automaticamente para "${res.pages[0].name}". Avance para o Passo 5 para validar no Raio-X e salvar!`
                : 'Clique na página desejada abaixo para preencher Facebook + Instagram + Token Permanente automaticamente.',
          })
          notify('Token Permanente e páginas carregados!')
          return
        }
        // Se extendMetaToken não achou /me/accounts (ex.: usuário colou um Page Token), cai no discoverMetaPages
        const disc = await api.discoverMetaPages(tok, profile)
        if (disc.ok && disc.pages?.length) {
          setDiscoveredPages(disc.pages)
          setActionBanner({
            ok: true,
            title: `${disc.pages.length} página(s) encontrada(s) (Token ainda temporário)`,
            desc:
              res.message ||
              'Dica: para tornar permanente, no Passo 3 deixe o seletor do Graph Explorer em "Token do Usuário" (não Página) e clique aqui de novo.',
          })
          notify(disc.message)
          return
        }
        setActionBanner({
          ok: false,
          title: 'Não foi possível converter/descobrir suas páginas',
          desc: res.message || disc.message || 'Verifique se o token não expirou e se marcou as 6 permissões.',
        })
        notify(res.message || disc.message, 'error')
      } else {
        // Sem App ID/Secret: apenas descobre as páginas e avisa sobre permanente
        const disc = await api.discoverMetaPages(tok, profile)
        setDiscoveredPages(disc.pages || [])
        if (disc.ok) {
          setActionBanner({
            ok: true,
            title: `${disc.pages.length} página(s) encontrada(s) — falta App ID + Secret para tornar permanente`,
            desc: 'Você pode selecionar sua página abaixo agora. Para que o token nunca expire em 2 horas, preencha App ID + Chave Secreta no Passo 2 e clique aqui novamente.',
          })
          notify(disc.message)
        } else {
          setActionBanner({ ok: false, title: 'Nenhuma página liberada neste token', desc: disc.message })
          notify(disc.message, 'error')
        }
      }
    } catch (err) {
      setActionBanner({ ok: false, title: 'Erro ao consultar a API da Meta', desc: err.message })
      notify(err.message, 'error')
    } finally {
      setDiscovering(false)
    }
  }

  const applyDiscoveredPage = (pg) => {
    const chosenTok = pg.fb_access_token || getActiveMetaToken()
    onUpdateProfile({
      fb_page_id: pg.fb_page_id || profile?.fb_page_id || '',
      fb_access_token: chosenTok,
      meta_access_token: chosenTok,
      ig_user_id: pg.ig_user_id || '',
    })
    setRawInputToken(chosenTok)
    markDone(3)
    setActionBanner({
      ok: true,
      title: `Página "${pg.name}" vinculada com sucesso!`,
      desc: `Facebook Page ID: ${pg.fb_page_id}${
        pg.ig_user_id ? ` · Instagram Business ID: ${pg.ig_user_id} (@${pg.ig_username || 'conectado'})` : ' · ⚠️ Sem Instagram vinculado a esta Página'
      }. Agora avance para o Passo 5 (Raio-X, Testar & Salvar).`,
    })
    notify(`Credenciais de "${pg.name}" preenchidas!`)
  }

  const handleInspectMetaToken = async () => {
    const tok = (profile?.meta_access_token || profile?.fb_access_token || rawInputToken || '').trim()
    if (!tok) {
      notify('Cole ou gere um Token Meta no Passo 4 primeiro.', 'error')
      return
    }
    setInspecting(true)
    try {
      const res = await api.inspectMetaToken({
        access_token: tok,
        app_id: profile?.meta_app_id || '',
        app_secret: profile?.meta_app_secret || '',
        profile,
      })
      setTokenXray(res)
      notify(res.message, res.ok ? 'success' : 'error')
    } catch (err) {
      setTokenXray({ ok: false, is_valid: false, message: err.message })
      notify(err.message, 'error')
    } finally {
      setInspecting(false)
    }
  }

  const handleTestConnections = async (targetList) => {
    setTesting(true)
    const nextResults = { ...testResults }
    try {
      for (const plat of targetList) {
        try {
          const res = await api.testSocialConnection(plat, profile)
          nextResults[plat] = res
          if (res.ok && plat === 'facebook' && res.resolved_page_token && res.resolved_page_token !== profile?.fb_access_token) {
            onUpdateProfile({ fb_access_token: res.resolved_page_token })
          }
        } catch (err) {
          nextResults[plat] = { ok: false, message: err.message }
        }
      }
      setTestResults(nextResults)
      const allOk = targetList.every((p) => nextResults[p]?.ok)
      if (allOk) {
        markDone(stepIdx)
        notify('Todas as conexões testadas passaram com sucesso!')
      } else {
        const failed = targetList.filter((p) => !nextResults[p]?.ok)
        notify(`Verifique o resultado de: ${failed.join(', ')}`, 'error')
      }
    } finally {
      setTesting(false)
    }
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      await onSaveAll()
      markDone(stepIdx)
    } finally {
      setSaving(false)
    }
  }

  return createPortal(
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-md flex items-center justify-center p-2 sm:p-4">
      <div className="w-full max-w-5xl max-h-[92vh] rounded-3xl bg-[#090910] border border-white/10 shadow-[0_32px_90px_rgba(0,0,0,0.85)] flex flex-col overflow-hidden">
        {/* Top Bar */}
        <div className="px-6 py-4 border-b border-white/8 flex items-center justify-between gap-4 bg-gradient-to-r from-violet-950/40 via-[#0d0d16] to-sky-950/30 shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-violet-600 via-fuchsia-600 to-sky-500 flex items-center justify-center shadow-lg shadow-violet-600/30 shrink-0">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-base font-extrabold text-white tracking-tight truncate">
                  Assistente Pro de Conexão — {profile?.name || 'Sua Página'}
                </h2>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 border border-emerald-500/35 text-emerald-300">
                  Passo a Passo Blindado
                </span>
              </div>
              <p className="text-xs text-zinc-400 truncate mt-0.5">
                Conecte Instagram + Facebook com Token Permanente (♾️), TikTok ou YouTube Shorts sem travar em nenhum passo
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-xl hover:bg-white/10 text-zinc-400 hover:text-white cursor-pointer transition-colors"
            title="Fechar assistente"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Seletor das 3 Integrações */}
        <div className="px-6 py-3 border-b border-white/8 grid grid-cols-1 sm:grid-cols-3 gap-2.5 bg-[#07070c] shrink-0">
          {TABS.map((t) => {
            const active = t.id === tabId
            const st = tabStatus(t.id)
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => switchTab(t.id)}
                className={`p-3 rounded-2xl border text-left transition-all cursor-pointer ${
                  active
                    ? 'bg-zinc-900/90 border-violet-500/70 ring-1 ring-violet-500/35 shadow-lg shadow-violet-950/30'
                    : 'bg-zinc-900/35 border-white/8 hover:border-white/15'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-white flex items-center gap-1.5">
                    {t.id === 'meta' && <Layers className="w-3.5 h-3.5 text-fuchsia-400" />}
                    {t.name}
                  </span>
                  <span
                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                      st.ok
                        ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
                        : 'bg-zinc-800 text-zinc-400 border border-zinc-700/60'
                    }`}
                  >
                    <span className={`w-1.5 h-1.5 rounded-full ${st.ok ? 'bg-emerald-400' : 'bg-zinc-500'}`} />
                    {st.label}
                  </span>
                </div>
                <div className="text-[11px] text-zinc-400 mt-1 truncate">{t.sub}</div>
              </button>
            )
          })}
        </div>

        {/* Corpo Principal */}
        <div className="flex-1 min-h-0 overflow-y-auto grid grid-cols-1 md:grid-cols-12">
          {/* Sidebar de Passos (Esquerda) */}
          <div className="md:col-span-4 border-b md:border-b-0 md:border-r border-white/8 p-5 space-y-4 bg-[#0b0b13]">
            <div className="space-y-2">
              <div className="flex items-center justify-between text-[11px] text-zinc-400">
                <span className="font-semibold text-zinc-300">{currentTab.name}</span>
                <span className="font-mono text-violet-300 font-semibold">
                  Passo {stepIdx + 1}/{totalSteps}
                </span>
              </div>
              <div className="w-full h-1.5 rounded-full bg-zinc-800 overflow-hidden">
                <div
                  className={`h-full bg-gradient-to-r ${currentTab.color} transition-all duration-300`}
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            <div className="space-y-1.5">
              {currentTab.steps.map((s, idx) => {
                const isCurrent = idx === stepIdx
                const isDone = Boolean(doneSteps[`${tabId}_${idx}`])
                return (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => setStepIdx(idx)}
                    className={`w-full text-left p-2.5 rounded-xl border flex items-start gap-2.5 transition-all cursor-pointer ${
                      isCurrent
                        ? 'bg-violet-600/15 border-violet-500/60 text-white shadow-sm'
                        : 'bg-zinc-950/60 border-white/5 text-zinc-400 hover:border-white/15 hover:text-zinc-200'
                    }`}
                  >
                    <span
                      onClick={(e) => {
                        e.stopPropagation()
                        toggleDone(idx)
                      }}
                      className="mt-0.5 shrink-0"
                      title="Marcar passo como concluído"
                    >
                      {isDone ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      ) : isCurrent ? (
                        <span className="w-4 h-4 rounded-full bg-violet-600 text-white text-[10px] font-bold flex items-center justify-center">
                          {idx + 1}
                        </span>
                      ) : (
                        <Circle className="w-4 h-4 text-zinc-600" />
                      )}
                    </span>
                    <div className="min-w-0">
                      <div className="text-xs font-semibold leading-snug">{s.title}</div>
                      <div className="text-[10px] text-zinc-500 mt-0.5">{s.short}</div>
                    </div>
                  </button>
                )
              })}
            </div>

            {tabId === 'meta' && (
              <div className="p-3 rounded-xl bg-sky-950/25 border border-sky-500/25 space-y-2">
                <div className="text-[11px] font-bold text-sky-300 flex items-center gap-1.5">
                  <Info className="w-3.5 h-3.5 shrink-0" />
                  Já conectou outra página antes?
                </div>
                <p className="text-[11px] text-zinc-400 leading-relaxed">
                  Você <strong className="text-zinc-200">não precisa criar outro App Meta</strong>! O mesmo App serve para todas as suas páginas.
                </p>
                {stepIdx < 2 && (
                  <button
                    type="button"
                    onClick={() => setStepIdx(2)}
                    className="w-full py-1.5 px-2.5 rounded-lg bg-sky-500/20 hover:bg-sky-500/30 border border-sky-500/40 text-sky-200 text-[11px] font-semibold cursor-pointer"
                  >
                    Pular para o Passo 3 →
                  </button>
                )}
              </div>
            )}
          </div>

          {/* Conteúdo Interativo do Passo (Direita) */}
          <div className="md:col-span-8 p-6 flex flex-col justify-between gap-6 bg-[#090910]">
            <div className="space-y-4">
              {/* Cabeçalho do Passo */}
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <span
                    className={`inline-block px-2.5 py-0.5 rounded-full text-[10px] font-bold text-white bg-gradient-to-r ${currentTab.color}`}
                  >
                    PASSO {stepIdx + 1} DE {totalSteps} · {currentTab.name.toUpperCase()}
                  </span>
                  <h3 className="text-lg font-extrabold text-white mt-2 tracking-tight">
                    {currentStep.title}
                  </h3>
                </div>
                {currentVisualGuide && (
                  <button
                    type="button"
                    onClick={() => setShowVisualGuide((v) => !v)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-zinc-900 hover:bg-zinc-800 border border-white/10 text-[11px] font-semibold text-zinc-200 cursor-pointer shrink-0"
                  >
                    <ImageIcon className="w-3.5 h-3.5 text-violet-400" />
                    {showVisualGuide ? 'Ocultar guia visual' : 'Ver imagem de referência'}
                  </button>
                )}
              </div>

              {/* Guia Visual Ilustrado do Passo Atual (clique para ampliar em tela cheia) */}
              {currentVisualGuide && showVisualGuide && (
                <div className="rounded-2xl bg-zinc-950/90 border border-violet-500/25 overflow-hidden shadow-lg shadow-black/40">
                  <div className="px-3.5 py-2 border-b border-white/8 flex items-center justify-between gap-2 bg-zinc-900/60">
                    <div className="flex items-center gap-2 min-w-0">
                      <ImageIcon className="w-3.5 h-3.5 text-violet-400 shrink-0" />
                      <span className="text-[11px] font-bold text-zinc-200 truncate">
                        {currentVisualGuide.title}
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setZoomedGuide(currentVisualGuide)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-violet-600/20 hover:bg-violet-600/35 border border-violet-500/40 text-violet-200 text-[10px] font-bold cursor-pointer shrink-0"
                    >
                      <ZoomIn className="w-3 h-3" />
                      Ampliar imagem
                    </button>
                  </div>
                  <button
                    type="button"
                    onClick={() => setZoomedGuide(currentVisualGuide)}
                    className="block w-full relative group cursor-zoom-in bg-[#0b0b12]"
                    title="Clique para abrir a imagem em tela cheia"
                  >
                    <img
                      src={currentVisualGuide.src}
                      alt={currentVisualGuide.title}
                      className="w-full h-auto max-h-[250px] object-contain mx-auto transition-transform duration-200 group-hover:scale-[1.01]"
                    />
                    <span className="absolute bottom-2 right-2 px-2.5 py-1 rounded-lg bg-black/75 border border-white/15 text-[10px] font-semibold text-white opacity-85 group-hover:opacity-100 inline-flex items-center gap-1">
                      <ZoomIn className="w-3 h-3 text-violet-300" />
                      Clique para ampliar
                    </span>
                  </button>
                  <div className="px-3.5 py-2 text-[11px] text-zinc-400 border-t border-white/5 bg-zinc-900/35">
                    {currentVisualGuide.caption}
                  </div>
                </div>
              )}

              {/* ================= META PASSO 1: PRÉ-REQUISITOS ================= */}
              {tabId === 'meta' && stepIdx === 0 && (
                <div className="space-y-3.5">
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    Antes de gerar o token, a Meta exige 2 pré-requisitos rápidos (leva 1 minuto e evita o erro de o Instagram não aparecer na lista):
                  </p>
                  <div className="space-y-2.5">
                    <div className="p-3.5 rounded-2xl bg-zinc-900/70 border border-white/8 space-y-1">
                      <div className="text-xs font-bold text-white">1. Deixe seu Instagram como Conta Profissional</div>
                      <p className="text-xs text-zinc-400 leading-relaxed">
                        No celular: abra o Instagram → <strong className="text-zinc-200">Configurações e privacidade → Tipo de conta e ferramentas → Mudar para conta profissional</strong> (pode escolher <em>Criador de conteúdo</em> ou <em>Empresa</em> — ambos funcionam grátis).
                      </p>
                    </div>
                    <div className="p-3.5 rounded-2xl bg-zinc-900/70 border border-white/8 space-y-1.5">
                      <div className="text-xs font-bold text-white">2. Vincule o Instagram à sua Página do Facebook</div>
                      <p className="text-xs text-zinc-400 leading-relaxed">
                        A API oficial da Meta só enxerga o Instagram através de uma Página do Facebook vinculada. Se ainda não tiver uma Página, crie uma em 30 segundos e vincule o Instagram em <strong className="text-zinc-200">Configurações da Página → Contas vinculadas → Instagram</strong> (ou pelo Meta Business Suite).
                      </p>
                      <div className="flex flex-wrap gap-2 pt-1">
                        <a
                          href="https://business.facebook.com/latest/settings/instagram_account"
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-gradient-to-r from-fuchsia-600 to-violet-600 text-white text-xs font-semibold hover:opacity-95"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                          Vincular no Meta Business Suite
                        </a>
                        <a
                          href="https://www.facebook.com/pages/?category=your_pages"
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs font-semibold"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                          Ver minhas Páginas Facebook
                        </a>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ================= META PASSO 2: CRIAR APP + APP ID & SECRET ================= */}
              {tabId === 'meta' && stepIdx === 1 && (
                <div className="space-y-4">
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    Crie um único aplicativo gratuito no Meta for Developers (você faz isso <strong className="text-white">só 1 vez</strong> e usa para todas as suas páginas). Ele libera o <strong className="text-emerald-300">Token Permanente que nunca expira</strong>.
                  </p>
                  <ol className="space-y-2 text-xs text-zinc-300 list-decimal list-inside bg-zinc-900/60 border border-white/8 rounded-2xl p-4">
                    <li>
                      Clique em <strong className="text-white">Abrir Meta for Developers</strong> → <strong className="text-white">Criar app</strong>.
                    </li>
                    <li>
                      Em casos de uso, escolha <strong className="text-white">Outros → Empresa / Negócios</strong> (ou <em>Gerenciar conteúdo no Instagram/Facebook</em>) e dê um nome (ex.: <code className="text-violet-300">ClipForge</code>).
                    </li>
                    <li>
                      No menu esquerdo do app criado, abra <strong className="text-white">Configurações do app → Básico</strong>, clique em <strong className="text-white">Mostrar</strong> na Chave Secreta e cole os dois valores abaixo:
                    </li>
                  </ol>

                  <a
                    href="https://developers.facebook.com/apps/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-sky-600 text-white text-xs font-semibold shadow-lg hover:opacity-95"
                  >
                    <ExternalLink className="w-4 h-4" />
                    Abrir Meta for Developers (Meus Apps)
                  </a>

                  <div className="p-4 rounded-2xl bg-emerald-950/20 border border-emerald-500/30 space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-bold text-emerald-300 flex items-center gap-1.5">
                        <KeyRound className="w-4 h-4" />
                        Chaves do seu App Meta (para Token Permanente ♾️)
                      </span>
                      <button
                        type="button"
                        onClick={() => setShowSecrets((v) => !v)}
                        className="inline-flex items-center gap-1 text-[11px] text-zinc-400 hover:text-white cursor-pointer"
                      >
                        {showSecrets ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                        {showSecrets ? 'Ocultar' : 'Mostrar'}
                      </button>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-1">ID do App (Meta App ID)</label>
                        <input
                          type="text"
                          value={profile?.meta_app_id || ''}
                          onChange={(e) => onUpdateProfile({ meta_app_id: e.target.value })}
                          placeholder="Ex.: 1877051993437068"
                          className="w-full bg-zinc-950 border border-zinc-700 focus:border-violet-500 focus:outline-none rounded-xl px-3 py-2 text-xs font-mono text-zinc-100"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] text-zinc-400 mb-1">Chave Secreta (App Secret)</label>
                        <input
                          type={showSecrets ? 'text' : 'password'}
                          value={profile?.meta_app_secret || ''}
                          onChange={(e) => onUpdateProfile({ meta_app_secret: e.target.value })}
                          placeholder="Cole a Chave Secreta do App..."
                          className="w-full bg-zinc-950 border border-zinc-700 focus:border-violet-500 focus:outline-none rounded-xl px-3 py-2 text-xs font-mono text-zinc-100"
                        />
                      </div>
                    </div>
                    {profile?.meta_app_id && profile?.meta_app_secret && (
                      <div className="text-[11px] text-emerald-300 font-medium flex items-center gap-1.5">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        Chaves preenchidas! O Passo 4 vai gerar seu Token Permanente automaticamente.
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* ================= META PASSO 3: GRAPH API EXPLORER + 6 PERMISSÕES ================= */}
              {tabId === 'meta' && stepIdx === 2 && (
                <div className="space-y-4">
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    Abra o <strong className="text-white">Graph API Explorer</strong>, selecione seu App no topo direito, adicione <strong className="text-white">todas as 6 permissões abaixo</strong> e clique em <strong className="text-white">Generate Access Token</strong>:
                  </p>

                  <div className="flex flex-wrap items-center gap-2">
                    <a
                      href="https://developers.facebook.com/tools/explorer/"
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-fuchsia-600 to-violet-600 text-white text-xs font-semibold shadow-lg hover:opacity-95"
                    >
                      <ExternalLink className="w-4 h-4" />
                      Abrir Graph API Explorer
                    </a>
                    <button
                      type="button"
                      onClick={() => copyVal(META_SCOPES.map((s) => s.name).join(', '), 'all_scopes')}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-100 text-xs font-semibold cursor-pointer"
                    >
                      {copiedKey === 'all_scopes' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                      Copiar lista das 6 permissões
                    </button>
                  </div>

                  {/* Chips individuais copiáveis */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {META_SCOPES.map((sc) => (
                      <button
                        key={sc.name}
                        type="button"
                        onClick={() => copyVal(sc.name, sc.name)}
                        className="p-2.5 rounded-xl bg-zinc-900/80 hover:bg-zinc-800/90 border border-white/8 hover:border-violet-500/50 text-left flex items-center justify-between gap-2 cursor-pointer transition-all group"
                      >
                        <div className="min-w-0">
                          <code className="text-xs font-mono text-violet-300 font-semibold block truncate">
                            {sc.name}
                          </code>
                          <span className="text-[10px] text-zinc-400 block truncate">{sc.desc}</span>
                        </div>
                        <span className="shrink-0 p-1.5 rounded-lg bg-zinc-950 text-zinc-400 group-hover:text-white">
                          {copiedKey === sc.name ? (
                            <Check className="w-3.5 h-3.5 text-emerald-400" />
                          ) : (
                            <Copy className="w-3.5 h-3.5" />
                          )}
                        </span>
                      </button>
                    ))}
                  </div>

                  {/* Alertas Anti-Furo */}
                  <div className="p-3.5 rounded-2xl bg-amber-950/30 border border-amber-500/35 space-y-2 text-xs text-amber-100/95">
                    <div className="font-bold text-amber-300 flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      Atenção a estes 2 detalhes (onde 90% das pessoas travam):
                    </div>
                    <ul className="space-y-1.5 text-[11px] text-amber-100/90 list-disc list-inside leading-relaxed">
                      <li>
                        Em <strong>"Usuário ou Página"</strong>, deixe em <strong>Token do Usuário</strong> (NÃO troque para Token da Página aqui — o ClipForge converte automaticamente para Token Permanente da Página no próximo passo!).
                      </li>
                      <li>
                        Na janela pop-up do Facebook, clique em <strong>"Editar configurações anteriores"</strong> (se aparecer) e marque <strong>sua Página do Facebook E sua Conta do Instagram</strong> nas duas telas (ou marque <em>"Todas as páginas atuais e futuras"</em>).
                      </li>
                    </ul>
                  </div>
                </div>
              )}

              {/* ================= META PASSO 4: CONVERTER + DESCOBRIR PÁGINAS ================= */}
              {tabId === 'meta' && stepIdx === 3 && (
                <div className="space-y-4">
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    Cole o token <code className="text-violet-300">EAA...</code> gerado no Passo 3 e clique no botão abaixo. O ClipForge vai <strong className="text-emerald-300">transformá-lo em Token Permanente (♾️)</strong> e buscar automaticamente o ID da sua Página do Facebook e do seu Instagram Business (<code className="text-fuchsia-300">178414...</code>).
                  </p>

                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <label className="text-xs font-semibold text-zinc-200">
                        Token recém-gerado no Graph API Explorer
                      </label>
                      <button
                        type="button"
                        onClick={() => setShowSecrets((v) => !v)}
                        className="inline-flex items-center gap-1 text-[11px] text-zinc-400 hover:text-white cursor-pointer"
                      >
                        {showSecrets ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                        {showSecrets ? 'Ocultar' : 'Mostrar'}
                      </button>
                    </div>
                    <input
                      type={showSecrets ? 'text' : 'password'}
                      value={rawInputToken}
                      onChange={(e) => {
                        const v = e.target.value
                        setRawInputToken(v)
                        onUpdateProfile({ meta_access_token: v, fb_access_token: v })
                      }}
                      placeholder="Cole aqui o token que começa com EAA..."
                      className="w-full bg-zinc-950 border border-zinc-700 focus:border-violet-500 focus:outline-none rounded-xl px-3.5 py-2.5 text-xs font-mono text-zinc-100"
                    />
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={handleDiscoverAndExtendMeta}
                      disabled={discovering}
                      className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/50 cursor-pointer disabled:opacity-50"
                    >
                      {discovering ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <InfinityIcon className="w-4 h-4" />
                      )}
                      {discovering
                        ? 'Convertendo e buscando páginas...'
                        : profile?.meta_app_id && profile?.meta_app_secret
                        ? 'Descobrir Páginas & Tornar Token Permanente (1 Clique)'
                        : 'Descobrir minhas Páginas e IDs pelo Token'}
                    </button>
                    {(!profile?.meta_app_id || !profile?.meta_app_secret) && (
                      <button
                        type="button"
                        onClick={() => setStepIdx(1)}
                        className="inline-flex items-center gap-1.5 px-3 py-2.5 rounded-xl bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/40 text-amber-200 text-xs font-semibold cursor-pointer"
                      >
                        <KeyRound className="w-3.5 h-3.5" />
                        Preencher App ID/Secret (Passo 2)
                      </button>
                    )}
                  </div>

                  {actionBanner && (
                    <div
                      className={`p-3.5 rounded-2xl border text-xs space-y-1 ${
                        actionBanner.ok
                          ? 'bg-emerald-950/35 border-emerald-500/40 text-emerald-200'
                          : 'bg-red-950/40 border-red-500/40 text-red-200'
                      }`}
                    >
                      <div className="font-bold">{actionBanner.title}</div>
                      <div className="text-[11px] opacity-90 leading-relaxed">{actionBanner.desc}</div>
                    </div>
                  )}

                  {discoveredPages.length > 0 && (
                    <div className="rounded-2xl bg-zinc-900/70 border border-sky-500/35 p-3.5 space-y-2">
                      <div className="text-[11px] font-bold text-sky-300">
                        Selecione a página que deseja vincular a "{profile?.name || 'este perfil'}":
                      </div>
                      <div className="space-y-1.5 max-h-44 overflow-y-auto">
                        {discoveredPages.map((pg) => {
                          const isSelected = profile?.fb_page_id === pg.fb_page_id
                          return (
                            <button
                              key={pg.fb_page_id}
                              type="button"
                              onClick={() => applyDiscoveredPage(pg)}
                              className={`w-full text-left px-3.5 py-2.5 rounded-xl border flex items-center justify-between gap-2 cursor-pointer transition-all ${
                                isSelected
                                  ? 'bg-violet-600/20 border-violet-500 text-white'
                                  : 'bg-zinc-950 hover:bg-violet-600/10 border-white/8 hover:border-violet-500/50'
                              }`}
                            >
                              <div className="min-w-0">
                                <div className="text-xs font-bold text-white truncate">{pg.name}</div>
                                <div className="text-[11px] font-mono text-zinc-400 truncate mt-0.5">
                                  FB: {pg.fb_page_id}
                                  {pg.ig_user_id ? (
                                    <span className="text-emerald-300">
                                      {' '}· IG: {pg.ig_user_id} (@{pg.ig_username || 'vinculado'})
                                    </span>
                                  ) : (
                                    <span className="text-amber-300"> · ⚠️ Sem IG Business vinculado</span>
                                  )}
                                </div>
                              </div>
                              <span className="text-[11px] font-bold text-violet-300 shrink-0">
                                {isSelected ? 'Selecionada ✓' : 'Usar esta →'}
                              </span>
                            </button>
                          )
                        })}
                      </div>
                    </div>
                  )}

                  {/* IDs preenchidos */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                    <div>
                      <label className="block text-[11px] text-zinc-400 mb-1">Facebook Page ID</label>
                      <input
                        type="text"
                        value={profile?.fb_page_id || ''}
                        onChange={(e) => onUpdateProfile({ fb_page_id: e.target.value })}
                        placeholder="Auto-preenchido ao selecionar acima"
                        className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs font-mono text-zinc-100"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] text-zinc-400 mb-1">
                        Instagram Business ID (começa com 1784...)
                      </label>
                      <input
                        type="text"
                        value={profile?.ig_user_id || ''}
                        onChange={(e) => onUpdateProfile({ ig_user_id: e.target.value })}
                        placeholder="Auto-preenchido ao selecionar acima"
                        className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs font-mono text-zinc-100"
                      />
                    </div>
                  </div>
                </div>
              )}

              {/* ================= META PASSO 5: RAIO-X + TESTAR + SALVAR ================= */}
              {tabId === 'meta' && stepIdx === 4 && (
                <div className="space-y-4">
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    Valide agora a saúde real da conexão (permanência do token, permissões e acesso às duas redes) e clique em <strong className="text-emerald-300">Salvar Conexão</strong>.
                  </p>

                  {/* Resumo atual */}
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                    <div className="p-3 rounded-xl bg-zinc-900/70 border border-white/8 text-xs">
                      <div className="text-[10px] uppercase tracking-wider text-zinc-500 font-bold">Facebook Page</div>
                      <div className="font-mono text-zinc-200 mt-1 truncate">
                        {profile?.fb_page_id || <span className="text-zinc-500">Não preenchido</span>}
                      </div>
                    </div>
                    <div className="p-3 rounded-xl bg-zinc-900/70 border border-white/8 text-xs">
                      <div className="text-[10px] uppercase tracking-wider text-zinc-500 font-bold">Instagram Business</div>
                      <div className="font-mono text-zinc-200 mt-1 truncate">
                        {profile?.ig_user_id || <span className="text-zinc-500">Não preenchido</span>}
                      </div>
                    </div>
                    <div className="p-3 rounded-xl bg-zinc-900/70 border border-white/8 text-xs">
                      <div className="text-[10px] uppercase tracking-wider text-zinc-500 font-bold flex items-center gap-1">
                        <Globe className="w-3 h-3 text-emerald-400" />
                        Proxy de Saída
                      </div>
                      <div className="mt-1 truncate text-[11px]">
                        {profile?.proxy_url?.trim() ? (
                          <span className="text-emerald-300 font-semibold">IP Dedicado configurado ✓</span>
                        ) : (
                          <span className="text-zinc-400">Herdando Global / Direto</span>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Ações de Verificação e Salvamento */}
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={handleInspectMetaToken}
                      disabled={inspecting}
                      className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-sky-600/20 hover:bg-sky-600/30 border border-sky-500/40 text-sky-200 text-xs font-semibold cursor-pointer disabled:opacity-50"
                    >
                      {inspecting ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
                      Raio-X do Token (Validade + Permissões)
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        const list = []
                        if (profile?.ig_user_id) list.push('instagram')
                        if (profile?.fb_page_id) list.push('facebook')
                        if (list.length === 0) {
                          notify('Preencha pelo menos 1 ID (Facebook ou Instagram) no Passo 4.', 'error')
                          return
                        }
                        handleTestConnections(list)
                      }}
                      disabled={testing}
                      className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-100 text-xs font-semibold cursor-pointer disabled:opacity-50"
                    >
                      {testing ? <Loader2 className="w-4 h-4 animate-spin" /> : <PlugZap className="w-4 h-4 text-amber-400" />}
                      Testar Instagram + Facebook
                    </button>
                    <button
                      type="button"
                      onClick={handleSave}
                      disabled={saving}
                      className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg cursor-pointer disabled:opacity-50"
                    >
                      {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                      {saving ? 'Salvando...' : 'Salvar Conexão'}
                    </button>
                  </div>

                  {/* Painel Raio-X ao vivo */}
                  {tokenXray && (
                    <div className="p-4 rounded-2xl bg-zinc-900/80 border border-white/10 space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span
                            className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${
                              tokenXray.is_permanent
                                ? 'bg-emerald-500/20 border-emerald-500/50 text-emerald-300'
                                : tokenXray.is_valid
                                ? 'bg-amber-500/20 border-amber-500/50 text-amber-200'
                                : 'bg-red-500/20 border-red-500/50 text-red-200'
                            }`}
                          >
                            {tokenXray.is_permanent
                              ? '♾️ PERMANENTE (nunca expira)'
                              : tokenXray.expires_label || 'Token inválido'}
                          </span>
                          {tokenXray.token_type && tokenXray.token_type !== 'UNKNOWN' && (
                            <span className="px-2 py-0.5 rounded-md bg-zinc-800 text-[10px] font-mono text-zinc-300">
                              Tipo: {tokenXray.token_type}
                            </span>
                          )}
                        </div>
                        {tokenXray.account_name && (
                          <span className="text-xs font-semibold text-zinc-200">{tokenXray.account_name}</span>
                        )}
                      </div>

                      {(tokenXray.scope_checks || []).length > 0 && (
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                          {tokenXray.scope_checks.map((sc) => (
                            <div
                              key={sc.scope}
                              className={`px-2.5 py-1.5 rounded-lg border text-[11px] flex items-center justify-between gap-2 ${
                                sc.granted
                                  ? 'bg-emerald-950/25 border-emerald-700/35 text-emerald-200'
                                  : 'bg-red-950/30 border-red-700/40 text-red-200'
                              }`}
                            >
                              <code className="font-mono text-[10px] truncate">{sc.scope}</code>
                              <span className="font-bold shrink-0">{sc.granted ? '✓ OK' : '✕ Falta'}</span>
                            </div>
                          ))}
                        </div>
                      )}

                      {(tokenXray.recommendations || []).length > 0 && (
                        <div className="space-y-1 text-[11px] text-amber-200/90 pt-1">
                          {tokenXray.recommendations.map((rec, i) => (
                            <div key={i} className="flex items-start gap-1.5">
                              <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
                              <span>{rec}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Resultados individuais de teste IG + FB */}
                  {(testResults.instagram || testResults.facebook) && (
                    <div className="space-y-2">
                      {['instagram', 'facebook'].map((p) => {
                        const r = testResults[p]
                        if (!r) return null
                        return (
                          <div
                            key={p}
                            className={`p-3 rounded-xl border text-xs font-medium ${
                              r.ok
                                ? 'bg-emerald-950/45 border-emerald-600/50 text-emerald-200'
                                : 'bg-red-950/45 border-red-600/50 text-red-200'
                            }`}
                          >
                            <strong className="uppercase mr-1.5">{p}:</strong>
                            {r.message}
                          </div>
                        )
                      })}
                    </div>
                  )}
                </div>
              )}

              {/* ================= TIKTOK PASSOS ================= */}
              {tabId === 'tiktok' && stepIdx === 0 && (
                <div className="space-y-3">
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    Entre com sua conta em <strong className="text-white">TikTok for Developers → Manage Apps → Connect a new app</strong> e adicione o produto <strong className="text-white">Content Posting API</strong>.
                  </p>
                  <a
                    href="https://developers.tiktok.com/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-rose-600 to-cyan-600 text-white text-xs font-semibold"
                  >
                    <ExternalLink className="w-4 h-4" />
                    Abrir TikTok for Developers
                  </a>
                </div>
              )}
              {tabId === 'tiktok' && stepIdx === 1 && (
                <div className="space-y-3">
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    Ative os escopos abaixo. Dica de ouro: o modo <strong className="text-emerald-300">Rascunhos / Inbox</strong> funciona na hora sem esperar aprovação comercial — os vídeos prontos chegam direto na caixa de entrada do seu app TikTok no celular!
                  </p>
                  {[
                    { label: 'Escopos recomendados (Rascunhos / Inbox)', value: 'user.info.basic, video.upload' },
                    { label: 'Escopo extra (Publicação Direta)', value: 'video.publish' },
                  ].map((ci) => (
                    <div
                      key={ci.label}
                      className="rounded-xl bg-zinc-900 border border-white/8 p-3 flex items-center justify-between gap-3"
                    >
                      <div className="min-w-0">
                        <div className="text-[11px] text-zinc-400">{ci.label}</div>
                        <code className="text-xs text-violet-300 font-mono break-all">{ci.value}</code>
                      </div>
                      <button
                        type="button"
                        onClick={() => copyVal(ci.value, ci.label)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold shrink-0 cursor-pointer"
                      >
                        <Copy className="w-3.5 h-3.5" />
                        Copiar
                      </button>
                    </div>
                  ))}
                </div>
              )}
              {tabId === 'tiktok' && stepIdx === 2 && profile && (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1">TikTok Access Token (OAuth2)</label>
                      <input
                        type="password"
                        value={profile.tiktok_access_token || ''}
                        onChange={(e) => onUpdateProfile({ tiktok_access_token: e.target.value })}
                        placeholder="act.xxxx..."
                        className="w-full bg-zinc-950 border border-zinc-700 rounded-xl px-3 py-2.5 text-xs font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1">Modo de envio</label>
                      <select
                        value={profile.tiktok_post_mode || 'inbox'}
                        onChange={(e) => onUpdateProfile({ tiktok_post_mode: e.target.value })}
                        className="w-full bg-zinc-950 border border-zinc-700 rounded-xl px-3 py-2.5 text-xs"
                      >
                        <option value="inbox">Rascunhos / Inbox (recomendado)</option>
                        <option value="direct">Publicação Direta</option>
                      </select>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => handleTestConnections(['tiktok'])}
                      disabled={testing}
                      className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold cursor-pointer"
                    >
                      {testing ? <Loader2 className="w-4 h-4 animate-spin" /> : <PlugZap className="w-4 h-4 text-amber-400" />}
                      Testar Conexão
                    </button>
                    <button
                      type="button"
                      onClick={handleSave}
                      disabled={saving}
                      className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold cursor-pointer"
                    >
                      {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                      Salvar Conexão
                    </button>
                  </div>
                  {testResults.tiktok && (
                    <div
                      className={`p-3 rounded-xl border text-xs ${
                        testResults.tiktok.ok
                          ? 'bg-emerald-950/50 border-emerald-600/50 text-emerald-200'
                          : 'bg-red-950/50 border-red-600/50 text-red-200'
                      }`}
                    >
                      {testResults.tiktok.message}
                    </div>
                  )}
                </div>
              )}

              {/* ================= YOUTUBE PASSOS ================= */}
              {tabId === 'youtube' && stepIdx === 0 && (
                <div className="space-y-3">
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    No seu projeto Google Cloud (pode usar o mesmo projeto da sua chave Gemini!), ative a <strong className="text-white">YouTube Data API v3</strong>.
                  </p>
                  <a
                    href="https://console.cloud.google.com/apis/library/youtube.googleapis.com"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-red-600 to-orange-600 text-white text-xs font-semibold"
                  >
                    <ExternalLink className="w-4 h-4" />
                    Ativar YouTube Data API v3
                  </a>
                </div>
              )}
              {tabId === 'youtube' && stepIdx === 1 && (
                <div className="space-y-3">
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    Em <strong className="text-white">APIs e Serviços → Credenciais → Criar Credenciais → ID do Cliente OAuth → Aplicativo da Web</strong>, adicione o URI de redirecionamento abaixo e copie Client ID e Client Secret.
                  </p>
                  <div className="rounded-xl bg-zinc-900 border border-white/8 p-3 flex items-center justify-between gap-3">
                    <div className="min-w-0">
                      <div className="text-[11px] text-zinc-400">URI de redirecionamento autorizado</div>
                      <code className="text-xs text-violet-300 font-mono break-all">
                        https://developers.google.com/oauthplayground
                      </code>
                    </div>
                    <button
                      type="button"
                      onClick={() => copyVal('https://developers.google.com/oauthplayground', 'yt_uri')}
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold shrink-0 cursor-pointer"
                    >
                      <Copy className="w-3.5 h-3.5" />
                      Copiar
                    </button>
                  </div>
                  <a
                    href="https://console.cloud.google.com/apis/credentials"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-white text-xs font-semibold"
                  >
                    <ExternalLink className="w-4 h-4" />
                    Abrir Credenciais Google Cloud
                  </a>
                </div>
              )}
              {tabId === 'youtube' && stepIdx === 2 && (
                <div className="space-y-3">
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    Abra o OAuth Playground → engrenagem (canto superior direito) → marque <strong className="text-white">Use your own OAuth credentials</strong> → cole Client ID e Secret → cole os escopos abaixo → <strong className="text-white">Authorize APIs → Exchange authorization code for tokens</strong> e copie o <strong className="text-emerald-300">Refresh Token</strong>.
                  </p>
                  <div className="rounded-xl bg-zinc-900 border border-white/8 p-3 flex items-center justify-between gap-3">
                    <div className="min-w-0">
                      <div className="text-[11px] text-zinc-400">Escopos para colar no OAuth Playground</div>
                      <code className="text-xs text-violet-300 font-mono break-all">
                        https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly
                      </code>
                    </div>
                    <button
                      type="button"
                      onClick={() =>
                        copyVal(
                          'https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly',
                          'yt_scopes'
                        )
                      }
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold shrink-0 cursor-pointer"
                    >
                      <Copy className="w-3.5 h-3.5" />
                      Copiar
                    </button>
                  </div>
                  <a
                    href="https://developers.google.com/oauthplayground/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-red-600 to-orange-600 text-white text-xs font-semibold"
                  >
                    <ExternalLink className="w-4 h-4" />
                    Abrir OAuth 2.0 Playground
                  </a>
                </div>
              )}
              {tabId === 'youtube' && stepIdx === 3 && profile && (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1">OAuth Client ID</label>
                      <input
                        type="text"
                        value={profile.yt_client_id || ''}
                        onChange={(e) => onUpdateProfile({ yt_client_id: e.target.value })}
                        placeholder="xxxx.apps.googleusercontent.com"
                        className="w-full bg-zinc-950 border border-zinc-700 rounded-xl px-3 py-2 text-xs font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1">OAuth Client Secret</label>
                      <input
                        type="password"
                        value={profile.yt_client_secret || ''}
                        onChange={(e) => onUpdateProfile({ yt_client_secret: e.target.value })}
                        placeholder="GOCSPX-..."
                        className="w-full bg-zinc-950 border border-zinc-700 rounded-xl px-3 py-2 text-xs font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1">Refresh Token</label>
                      <input
                        type="password"
                        value={profile.yt_refresh_token || ''}
                        onChange={(e) => onUpdateProfile({ yt_refresh_token: e.target.value })}
                        placeholder="1//04..."
                        className="w-full bg-zinc-950 border border-zinc-700 rounded-xl px-3 py-2 text-xs font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-zinc-400 mb-1">Privacidade padrão</label>
                      <select
                        value={profile.yt_privacy || 'public'}
                        onChange={(e) => onUpdateProfile({ yt_privacy: e.target.value })}
                        className="w-full bg-zinc-950 border border-zinc-700 rounded-xl px-3 py-2 text-xs"
                      >
                        <option value="public">Público</option>
                        <option value="unlisted">Não listado</option>
                        <option value="private">Privado</option>
                      </select>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => handleTestConnections(['youtube'])}
                      disabled={testing}
                      className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold cursor-pointer"
                    >
                      {testing ? <Loader2 className="w-4 h-4 animate-spin" /> : <PlugZap className="w-4 h-4 text-amber-400" />}
                      Testar Conexão
                    </button>
                    <button
                      type="button"
                      onClick={handleSave}
                      disabled={saving}
                      className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold cursor-pointer"
                    >
                      {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                      Salvar Conexão
                    </button>
                  </div>
                  {testResults.youtube && (
                    <div
                      className={`p-3 rounded-xl border text-xs ${
                        testResults.youtube.ok
                          ? 'bg-emerald-950/50 border-emerald-600/50 text-emerald-200'
                          : 'bg-red-950/50 border-red-600/50 text-red-200'
                      }`}
                    >
                      {testResults.youtube.message}
                    </div>
                  )}
                </div>
              )}

              {/* Solução Rápida de Problemas (Meta) */}
              {tabId === 'meta' && (
                <div className="pt-2">
                  <button
                    type="button"
                    onClick={() => setShowTrouble((v) => !v)}
                    className="w-full px-3.5 py-2 rounded-xl bg-zinc-900/60 hover:bg-zinc-900 border border-white/8 flex items-center justify-between text-xs text-zinc-300 cursor-pointer"
                  >
                    <span className="inline-flex items-center gap-2 font-semibold">
                      <Wrench className="w-3.5 h-3.5 text-amber-400" />
                      Algo deu errado? Solução rápida dos 4 problemas mais comuns
                    </span>
                    {showTrouble ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                  </button>
                  {showTrouble && (
                    <div className="mt-2 space-y-2">
                      {META_TROUBLESHOOTING.map((item, i) => (
                        <div key={i} className="p-3 rounded-xl bg-zinc-950 border border-white/8 space-y-1">
                          <div className="text-[11px] font-bold text-amber-200">{item.q}</div>
                          <p className="text-[11px] text-zinc-400 leading-relaxed">{item.a}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Rodapé de Navegação */}
            <div className="pt-4 border-t border-white/8 flex items-center justify-between gap-3">
              <button
                type="button"
                onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
                disabled={stepIdx === 0}
                className="inline-flex items-center gap-1 px-4 py-2 rounded-xl bg-zinc-900 hover:bg-zinc-800 border border-white/8 disabled:opacity-30 text-xs font-semibold cursor-pointer"
              >
                <ChevronLeft className="w-4 h-4" />
                Passo Anterior
              </button>

              {stepIdx < totalSteps - 1 ? (
                <button
                  type="button"
                  onClick={() => {
                    markDone(stepIdx)
                    setStepIdx((i) => Math.min(totalSteps - 1, i + 1))
                  }}
                  className="inline-flex items-center gap-1 px-5 py-2.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-bold shadow-lg shadow-violet-950/50 cursor-pointer"
                >
                  Próximo Passo
                  <ChevronRight className="w-4 h-4" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={onClose}
                  className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-100 text-xs font-semibold cursor-pointer"
                >
                  Concluir e Fechar
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Lightbox de Ampliação em Tela Cheia da Imagem Guia */}
      {zoomedGuide && (
        <div
          onClick={() => setZoomedGuide(null)}
          className="fixed inset-0 z-[60] bg-black/90 backdrop-blur-md flex items-center justify-center p-4 cursor-zoom-out"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-6xl rounded-2xl bg-[#0b0b12] border border-white/15 overflow-hidden shadow-2xl cursor-default"
          >
            <div className="px-4 py-3 border-b border-white/10 flex items-center justify-between gap-3 bg-zinc-900/80">
              <div className="min-w-0">
                <div className="text-sm font-bold text-white truncate">{zoomedGuide.title}</div>
                <div className="text-xs text-zinc-400 truncate">{zoomedGuide.caption}</div>
              </div>
              <button
                type="button"
                onClick={() => setZoomedGuide(null)}
                className="p-1.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-200 cursor-pointer shrink-0"
                title="Fechar visualização"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="p-3 bg-[#090910] flex items-center justify-center max-h-[82vh] overflow-auto">
              <img
                src={zoomedGuide.src}
                alt={zoomedGuide.title}
                className="max-w-full max-h-[78vh] object-contain rounded-xl"
              />
            </div>
          </div>
        </div>
      )}
    </div>,
    document.body
  )
}
