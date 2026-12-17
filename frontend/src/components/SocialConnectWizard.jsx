import { useState } from 'react'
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
} from 'lucide-react'
import { api } from '../api/client'

const PLATFORMS = [
  {
    id: 'instagram',
    name: 'Instagram Reels',
    badge: 'Meta Graph API',
    color: 'from-fuchsia-600 to-pink-600',
    steps: [
      {
        title: 'Deixe a conta como Profissional e vincule a uma Página do Facebook',
        desc: 'No aplicativo do Instagram: Configurações → Tipo de conta e ferramentas → Mudar para conta profissional (Criador ou Empresa) → Vincule a uma Página do Facebook.',
        links: [],
        copyItems: [],
      },
      {
        title: 'Crie um App no Meta for Developers',
        desc: 'Clique no botão abaixo, vá em "Meus Apps → Criar App", escolha "Outros → Negócios", dê um nome (ex.: ClipForge) e adicione o produto "Instagram Graph API".',
        links: [
          { label: 'Abrir Meta for Developers', url: 'https://developers.facebook.com/apps/' },
        ],
        copyItems: [],
      },
      {
        title: 'Gere o Token e descubra seu Instagram Business User ID',
        desc: 'Abra o Graph API Explorer, selecione o App criado, marque as permissões abaixo, clique em "Generate Access Token" e depois cole a consulta abaixo no campo GET para ver seu ID (começa com 178414...).',
        links: [
          { label: 'Abrir Graph API Explorer', url: 'https://developers.facebook.com/tools/explorer/' },
        ],
        copyItems: [
          { label: 'Permissões para marcar', value: 'instagram_basic, instagram_content_publish, pages_show_list' },
          { label: 'Consulta GET para achar seu ID', value: 'me/accounts?fields=name,instagram_business_account' },
        ],
      },
      {
        title: 'Cole as credenciais, teste e salve',
        desc: 'Cole o Instagram Business User ID e o Meta Access Token abaixo, clique em Testar Conexão e depois em Salvar.',
        isFinal: true,
      },
    ],
  },
  {
    id: 'facebook',
    name: 'Facebook Page',
    badge: 'Meta Graph API',
    color: 'from-blue-600 to-sky-600',
    steps: [
      {
        title: 'Copie o ID da sua Página do Facebook',
        desc: 'Abra sua Página no Facebook → aba "Sobre" → "Transparência da Página" → copie o número em "ID da Página".',
        links: [{ label: 'Abrir minhas Páginas', url: 'https://www.facebook.com/pages/?category=your_pages' }],
        copyItems: [],
      },
      {
        title: 'Gere o Page Access Token com permissão de publicação no Graph Explorer',
        desc: 'No Graph API Explorer: 1) em "Permissões", adicione TODAS as 3 permissões abaixo; 2) em "Usuário ou Página", troque para "Obter token de acesso da Página" (ou selecione o nome da sua Página); 3) clique em "Generate Access Token", marque sua Página na janela do Facebook e autorize tudo!',
        links: [{ label: 'Abrir Graph API Explorer', url: 'https://developers.facebook.com/tools/explorer/' }],
        copyItems: [
          { label: 'Permissões obrigatórias da Página', value: 'pages_manage_posts, pages_read_engagement, pages_show_list' },
        ],
      },
      {
        title: 'Cole as credenciais, teste e salve',
        desc: 'Informe o Facebook Page ID e o Token abaixo para validar o nome da sua página.',
        isFinal: true,
      },
    ],
  },
  {
    id: 'tiktok',
    name: 'TikTok',
    badge: 'Content Posting API v2',
    color: 'from-rose-600 to-cyan-600',
    steps: [
      {
        title: 'Crie um App no TikTok for Developers',
        desc: 'Entre com sua conta em TikTok for Developers → "Manage Apps → Connect a new app" → adicione o produto "Content Posting API".',
        links: [{ label: 'Abrir TikTok for Developers', url: 'https://developers.tiktok.com/' }],
        copyItems: [],
      },
      {
        title: 'Ative os escopos e gere seu Access Token',
        desc: 'Ative os escopos abaixo. Dica: o modo "Rascunhos / Inbox" funciona imediatamente (os vídeos chegam prontos na caixa de entrada do app TikTok no celular sem esperar aprovação comercial!).',
        links: [{ label: 'Documentação Content Posting API', url: 'https://developers.tiktok.com/doc/content-posting-api-get-started' }],
        copyItems: [
          { label: 'Escopos recomendados (Inbox)', value: 'user.info.basic, video.upload' },
          { label: 'Escopo extra (Publicação Direta)', value: 'video.publish' },
        ],
      },
      {
        title: 'Cole o Token, escolha o modo e teste',
        desc: 'Cole o TikTok Access Token abaixo, escolha Inbox ou Direto e clique em Testar Conexão.',
        isFinal: true,
      },
    ],
  },
  {
    id: 'youtube',
    name: 'YouTube Shorts',
    badge: 'YouTube Data API v3',
    color: 'from-red-600 to-orange-600',
    steps: [
      {
        title: 'Ative a YouTube Data API v3 no Google Cloud',
        desc: 'Abra o link abaixo no seu projeto Google Cloud (pode ser o mesmo da sua chave Gemini!) e clique em "Ativar".',
        links: [
          { label: 'Ativar YouTube Data API v3', url: 'https://console.cloud.google.com/apis/library/youtube.googleapis.com' },
        ],
        copyItems: [],
      },
      {
        title: 'Crie um ID do Cliente OAuth 2.0 (Aplicativo Web)',
        desc: 'Em APIs e Serviços → Credenciais → Criar Credenciais → ID do Cliente OAuth → tipo "Aplicativo da Web". Em "URIs de redirecionamento autorizados", adicione a URL abaixo e copie seu Client ID e Client Secret.',
        links: [
          { label: 'Abrir Credenciais Google Cloud', url: 'https://console.cloud.google.com/apis/credentials' },
        ],
        copyItems: [
          { label: 'URI de redirecionamento obrigatório', value: 'https://developers.google.com/oauthplayground' },
        ],
      },
      {
        title: 'Gere o Refresh Token no OAuth Playground',
        desc: 'Abra o OAuth Playground → clique na engrenagem (canto superior direito) → marque "Use your own OAuth credentials" → cole Client ID e Client Secret → cole os escopos abaixo em "Input your own scopes" → clique em "Authorize APIs" → "Exchange authorization code for tokens" e copie o Refresh Token!',
        links: [
          { label: 'Abrir OAuth 2.0 Playground', url: 'https://developers.google.com/oauthplayground/' },
        ],
        copyItems: [
          {
            label: 'Escopos para colar no Playground',
            value: 'https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly',
          },
        ],
      },
      {
        title: 'Cole as 3 chaves, teste e salve',
        desc: 'Cole Client ID, Client Secret e Refresh Token abaixo. Clique em Testar Conexão para confirmar o nome do seu canal!',
        isFinal: true,
      },
    ],
  },
]

export default function SocialConnectWizard({
  profile,
  initialPlatform = 'instagram',
  onUpdateProfile,
  onSaveAll,
  onClose,
  notify,
}) {
  const [platformId, setPlatformId] = useState(initialPlatform)
  const [stepIdx, setStepIdx] = useState(0)
  const [doneSteps, setDoneSteps] = useState({})
  const [testing, setTesting] = useState(false)
  const [discovering, setDiscovering] = useState(false)
  const [extending, setExtending] = useState(false)
  const [discoveredPages, setDiscoveredPages] = useState([])
  const [saving, setSaving] = useState(false)
  const [testResult, setTestResult] = useState(null)

  const handleExtendMetaToken = async () => {
    const tok =
      (platformId === 'facebook'
        ? profile?.fb_access_token || profile?.meta_access_token
        : profile?.meta_access_token || profile?.fb_access_token) || ''
    if (!profile?.meta_app_id?.trim() || !profile?.meta_app_secret?.trim() || !tok.trim()) {
      notify(
        'Preencha App ID, App Secret e um Token atual recém-gerado no Graph API Explorer.',
        'error'
      )
      return
    }
    setExtending(true)
    setTestResult(null)
    try {
      const res = await api.extendMetaToken({
        app_id: profile.meta_app_id.trim(),
        app_secret: profile.meta_app_secret.trim(),
        access_token: tok.trim(),
        fb_page_id: profile.fb_page_id || '',
      })
      setTestResult({ ok: res.ok, message: res.message })
      if (res.ok && res.permanent_page_token) {
        onUpdateProfile({
          fb_access_token: res.permanent_page_token,
          meta_access_token: res.permanent_page_token,
          fb_page_id: res.fb_page_id || profile.fb_page_id || '',
          ig_user_id: res.ig_user_id || profile.ig_user_id || '',
        })
        if (res.pages?.length) setDiscoveredPages(res.pages)
        notify(res.message)
      } else {
        notify(res.message, 'error')
      }
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setExtending(false)
    }
  }

  const handleDiscoverMeta = async () => {
    const tok =
      (platformId === 'facebook'
        ? profile?.fb_access_token || profile?.meta_access_token
        : profile?.meta_access_token || profile?.fb_access_token) || ''
    if (!tok.trim()) {
      notify('Cole o Meta Access Token no campo abaixo antes de buscar suas páginas.', 'error')
      return
    }
    setDiscovering(true)
    setTestResult(null)
    try {
      const res = await api.discoverMetaPages(tok.trim())
      setDiscoveredPages(res.pages || [])
      if (!res.ok) {
        setTestResult({ ok: false, message: res.message })
        notify(res.message, 'error')
      } else {
        notify(res.message)
      }
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setDiscovering(false)
    }
  }

  const applyDiscoveredPage = (pg) => {
    onUpdateProfile({
      fb_page_id: pg.fb_page_id || profile?.fb_page_id || '',
      fb_access_token: pg.fb_access_token || profile?.fb_access_token || '',
      meta_access_token: pg.fb_access_token || profile?.meta_access_token || '',
      ig_user_id: pg.ig_user_id || profile?.ig_user_id || '',
    })
    setTestResult({
      ok: true,
      message: `Preenchido automaticamente para "${pg.name}" (Page ID: ${pg.fb_page_id}${
        pg.ig_user_id ? ` · IG ID: ${pg.ig_user_id}` : ''
      })! Agora clique em Testar Conexão e Salvar.`,
    })
    notify(`IDs de "${pg.name}" preenchidos automaticamente!`)
  }

  const currentPlat = PLATFORMS.find((p) => p.id === platformId) || PLATFORMS[0]
  const step = currentPlat.steps[stepIdx] || currentPlat.steps[0]

  const isConnected = (pid) => {
    if (!profile) return false
    if (pid === 'instagram') return Boolean(profile.ig_user_id && profile.meta_access_token)
    if (pid === 'facebook') return Boolean(profile.fb_page_id && (profile.fb_access_token || profile.meta_access_token))
    if (pid === 'tiktok') return Boolean(profile.tiktok_access_token)
    if (pid === 'youtube') return Boolean(profile.yt_client_id && profile.yt_client_secret && profile.yt_refresh_token)
    return false
  }

  const switchPlatform = (pid) => {
    setPlatformId(pid)
    setStepIdx(0)
    setTestResult(null)
  }

  const toggleStepDone = (idx) => {
    const key = `${platformId}_${idx}`
    setDoneSteps((prev) => ({ ...prev, [key]: !prev[key] }))
  }

  const copyVal = (txt) => {
    navigator.clipboard.writeText(txt)
    notify('Copiado!')
  }

  const handleTest = async () => {
    setTesting(true)
    setTestResult(null)
    try {
      const res = await api.testSocialConnection(platformId, profile)
      if (res.ok && platformId === 'facebook' && res.resolved_page_token && res.resolved_page_token !== profile?.fb_access_token) {
        onUpdateProfile({ fb_access_token: res.resolved_page_token })
      }
      setTestResult(res)
      notify(res.message, res.ok ? 'success' : 'error')
    } catch (err) {
      setTestResult({ ok: false, message: err.message })
      notify(err.message, 'error')
    } finally {
      setTesting(false)
    }
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      await onSaveAll()
    } finally {
      setSaving(false)
    }
  }

  const totalSteps = currentPlat.steps.length
  const progressPct = Math.round(((stepIdx + 1) / totalSteps) * 100)

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-4xl max-h-[90vh] rounded-3xl bg-zinc-950 border border-zinc-800 shadow-2xl flex flex-col overflow-hidden">
        {/* Top Bar */}
        <div className="px-6 py-4 border-b border-zinc-800 flex items-center justify-between gap-4 bg-zinc-900/60">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-violet-600 to-fuchsia-600 flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white">
                Assistente Interativo de Conexão — {profile?.name || 'Sua Página'}
              </h2>
              <p className="text-xs text-zinc-400">
                Siga o passo a passo guiado para conectar Instagram, Facebook, TikTok e YouTube Shorts
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl hover:bg-zinc-800 text-zinc-400 hover:text-white cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Seletor das 4 Plataformas */}
        <div className="px-6 py-3 border-b border-zinc-800/80 grid grid-cols-2 sm:grid-cols-4 gap-2 bg-zinc-950">
          {PLATFORMS.map((p) => {
            const active = p.id === platformId
            const connected = isConnected(p.id)
            return (
              <button
                key={p.id}
                onClick={() => switchPlatform(p.id)}
                className={`p-3 rounded-xl border text-left transition-all cursor-pointer ${
                  active
                    ? 'bg-zinc-900 border-violet-500 ring-1 ring-violet-500/40'
                    : 'bg-zinc-900/40 border-zinc-800 hover:border-zinc-700'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white">{p.name}</span>
                  <span
                    className={`w-2.5 h-2.5 rounded-full ${
                      connected ? 'bg-emerald-400' : 'bg-zinc-600'
                    }`}
                  />
                </div>
                <div className="text-[10px] text-zinc-400 mt-0.5">
                  {connected ? 'Conectado ✓' : p.badge}
                </div>
              </button>
            )
          })}
        </div>

        {/* Corpo do Wizard */}
        <div className="flex-1 overflow-y-auto grid grid-cols-1 md:grid-cols-12">
          {/* Coluna Esquerda: Lista de Passos */}
          <div className="md:col-span-4 border-b md:border-b-0 md:border-r border-zinc-800/80 p-5 space-y-3 bg-zinc-900/30">
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-[11px] text-zinc-400">
                <span>Progresso ({currentPlat.name})</span>
                <span className="font-mono text-violet-400">
                  Passo {stepIdx + 1}/{totalSteps}
                </span>
              </div>
              <div className="w-full h-1.5 rounded-full bg-zinc-800 overflow-hidden">
                <div
                  className={`h-full bg-gradient-to-r ${currentPlat.color} transition-all duration-300`}
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            <div className="space-y-2 pt-1">
              {currentPlat.steps.map((s, idx) => {
                const isCurrent = idx === stepIdx
                const isDone = Boolean(doneSteps[`${platformId}_${idx}`])
                return (
                  <button
                    key={idx}
                    onClick={() => setStepIdx(idx)}
                    className={`w-full text-left p-2.5 rounded-xl border flex items-start gap-2.5 transition-all cursor-pointer ${
                      isCurrent
                        ? 'bg-violet-600/15 border-violet-500/60 text-white'
                        : 'bg-zinc-950/60 border-zinc-800/80 text-zinc-400 hover:border-zinc-700'
                    }`}
                  >
                    <span
                      onClick={(e) => {
                        e.stopPropagation()
                        toggleStepDone(idx)
                      }}
                      className="mt-0.5 shrink-0"
                      title="Marcar passo como concluído"
                    >
                      {isDone ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      ) : (
                        <Circle className="w-4 h-4 text-zinc-600" />
                      )}
                    </span>
                    <div className="min-w-0">
                      <div className="text-[11px] font-bold text-zinc-500">PASSO {idx + 1}</div>
                      <div className="text-xs font-medium leading-snug">{s.title}</div>
                    </div>
                  </button>
                )
              })}
            </div>
          </div>

          {/* Coluna Direita: Conteúdo do Passo Atual */}
          <div className="md:col-span-8 p-6 space-y-5 flex flex-col justify-between">
            <div className="space-y-4">
              <div>
                <span
                  className={`inline-block px-2.5 py-0.5 rounded-full text-[10px] font-bold text-white bg-gradient-to-r ${currentPlat.color}`}
                >
                  PASSO {stepIdx + 1} DE {totalSteps} · {currentPlat.name.toUpperCase()}
                </span>
                <h3 className="text-lg font-bold text-white mt-2">{step.title}</h3>
                <p className="text-sm text-zinc-300 mt-1.5 leading-relaxed">{step.desc}</p>
              </div>

              {/* Links diretos clicáveis */}
              {(step.links || []).length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {step.links.map((lk) => (
                    <a
                      key={lk.url}
                      href={lk.url}
                      target="_blank"
                      rel="noreferrer"
                      className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r ${currentPlat.color} text-white text-xs font-semibold shadow-lg hover:opacity-95`}
                    >
                      <ExternalLink className="w-4 h-4" />
                      {lk.label}
                    </a>
                  ))}
                </div>
              )}

              {/* Blocos de cópia rápida (escopos, URLs, queries) */}
              {(step.copyItems || []).length > 0 && (
                <div className="space-y-2.5">
                  {step.copyItems.map((ci) => (
                    <div
                      key={ci.label}
                      className="rounded-xl bg-zinc-900 border border-zinc-800 p-3 flex items-center justify-between gap-3"
                    >
                      <div className="min-w-0">
                        <div className="text-[11px] text-zinc-400">{ci.label}</div>
                        <code className="text-xs text-violet-300 break-all">{ci.value}</code>
                      </div>
                      <button
                        onClick={() => copyVal(ci.value)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold shrink-0 cursor-pointer"
                      >
                        <Copy className="w-3.5 h-3.5" />
                        Copiar
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {/* Formulário final no último passo */}
              {step.isFinal && profile && (
                <div className="space-y-4 pt-1">
                  {platformId === 'instagram' && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Instagram Business User ID</label>
                        <input
                          type="text"
                          value={profile.ig_user_id || ''}
                          onChange={(e) => onUpdateProfile({ ig_user_id: e.target.value })}
                          placeholder="178414..."
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2.5 text-sm"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Meta Access Token</label>
                        <input
                          type="password"
                          value={profile.meta_access_token || ''}
                          onChange={(e) => onUpdateProfile({ meta_access_token: e.target.value })}
                          placeholder="EAAG..."
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2.5 text-sm"
                        />
                      </div>
                    </div>
                  )}

                  {platformId === 'facebook' && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Facebook Page ID</label>
                        <input
                          type="text"
                          value={profile.fb_page_id || ''}
                          onChange={(e) => onUpdateProfile({ fb_page_id: e.target.value })}
                          placeholder="102938..."
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2.5 text-sm"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Page Access Token (opcional se já salvou no IG)</label>
                        <input
                          type="password"
                          value={profile.fb_access_token || ''}
                          onChange={(e) => onUpdateProfile({ fb_access_token: e.target.value })}
                          placeholder="EAAG..."
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2.5 text-sm"
                        />
                      </div>
                    </div>
                  )}

                  {(platformId === 'facebook' || platformId === 'instagram') && (
                    <div className="p-3.5 rounded-xl bg-emerald-950/25 border border-emerald-600/35 space-y-2.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <div className="text-xs font-semibold text-emerald-300">
                            🔑 Transformar em Token Permanente (Nunca Expira em 2 horas!)
                          </div>
                          <div className="text-[11px] text-zinc-400">
                            No Meta for Developers → Configurações do App → Básico, copie o <strong>ID do App</strong> e a <strong>Chave Secreta</strong>, cole um token recém-gerado acima e clique no botão:
                          </div>
                        </div>
                        <a
                          href="https://developers.facebook.com/apps/"
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-[11px] text-emerald-300 hover:text-emerald-200 underline shrink-0"
                        >
                          Abrir Meus Apps <ExternalLink className="w-3 h-3" />
                        </a>
                      </div>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                        <input
                          type="text"
                          value={profile.meta_app_id || ''}
                          onChange={(e) => onUpdateProfile({ meta_app_id: e.target.value })}
                          placeholder="Meta App ID (ex.: 123456789012345)"
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2 text-xs"
                        />
                        <input
                          type="password"
                          value={profile.meta_app_secret || ''}
                          onChange={(e) => onUpdateProfile({ meta_app_secret: e.target.value })}
                          placeholder="Meta App Secret (Chave Secreta)"
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                      <button
                        type="button"
                        onClick={handleExtendMetaToken}
                        disabled={extending}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600/25 hover:bg-emerald-600/35 border border-emerald-500/50 text-emerald-100 text-xs font-semibold cursor-pointer"
                      >
                        {extending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                        {extending ? 'Gerando Token Permanente...' : 'Gerar Token Permanente da Página'}
                      </button>
                    </div>
                  )}

                  {platformId === 'tiktok' && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">TikTok Access Token (OAuth2)</label>
                        <input
                          type="password"
                          value={profile.tiktok_access_token || ''}
                          onChange={(e) => onUpdateProfile({ tiktok_access_token: e.target.value })}
                          placeholder="act.xxxx..."
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2.5 text-sm"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Modo de envio</label>
                        <select
                          value={profile.tiktok_post_mode || 'inbox'}
                          onChange={(e) => onUpdateProfile({ tiktok_post_mode: e.target.value })}
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2.5 text-sm"
                        >
                          <option value="inbox">Rascunhos / Inbox (recomendado)</option>
                          <option value="direct">Publicação Direta</option>
                        </select>
                      </div>
                    </div>
                  )}

                  {platformId === 'youtube' && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">OAuth Client ID</label>
                        <input
                          type="text"
                          value={profile.yt_client_id || ''}
                          onChange={(e) => onUpdateProfile({ yt_client_id: e.target.value })}
                          placeholder="xxxx.apps.googleusercontent.com"
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">OAuth Client Secret</label>
                        <input
                          type="password"
                          value={profile.yt_client_secret || ''}
                          onChange={(e) => onUpdateProfile({ yt_client_secret: e.target.value })}
                          placeholder="GOCSPX-..."
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Refresh Token</label>
                        <input
                          type="password"
                          value={profile.yt_refresh_token || ''}
                          onChange={(e) => onUpdateProfile({ yt_refresh_token: e.target.value })}
                          placeholder="1//04..."
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2 text-xs"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-zinc-400 mb-1">Privacidade padrão</label>
                        <select
                          value={profile.yt_privacy || 'public'}
                          onChange={(e) => onUpdateProfile({ yt_privacy: e.target.value })}
                          className="w-full bg-zinc-900 border border-zinc-700 rounded-xl px-3 py-2 text-xs"
                        >
                          <option value="public">Público</option>
                          <option value="unlisted">Não listado</option>
                          <option value="private">Privado</option>
                        </select>
                      </div>
                    </div>
                  )}

                  <div className="flex flex-wrap gap-2">
                    {(platformId === 'instagram' || platformId === 'facebook') && (
                      <button
                        onClick={handleDiscoverMeta}
                        disabled={discovering}
                        className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-sky-600/20 hover:bg-sky-600/30 border border-sky-500/40 text-sky-200 text-xs font-semibold cursor-pointer"
                      >
                        {discovering ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
                        Buscar minhas Páginas e IDs pelo Token
                      </button>
                    )}
                    <button
                      onClick={handleTest}
                      disabled={testing}
                      className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold cursor-pointer"
                    >
                      {testing ? <Loader2 className="w-4 h-4 animate-spin" /> : <PlugZap className="w-4 h-4 text-amber-400" />}
                      Testar Conexão
                    </button>
                    <button
                      onClick={handleSave}
                      disabled={saving}
                      className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer"
                    >
                      {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                      Salvar Conexão
                    </button>
                  </div>

                  {discoveredPages.length > 0 && (platformId === 'instagram' || platformId === 'facebook') && (
                    <div className="rounded-xl bg-zinc-900 border border-sky-500/40 p-3 space-y-2">
                      <div className="text-[11px] font-semibold text-sky-300">
                        Clique na sua página abaixo para preencher os IDs reais automaticamente:
                      </div>
                      <div className="space-y-1.5">
                        {discoveredPages.map((pg) => (
                          <button
                            key={pg.fb_page_id}
                            onClick={() => applyDiscoveredPage(pg)}
                            className="w-full text-left px-3 py-2 rounded-lg bg-zinc-950 hover:bg-violet-600/20 border border-zinc-800 hover:border-violet-500/60 flex items-center justify-between gap-2 cursor-pointer"
                          >
                            <div>
                              <div className="text-xs font-bold text-white">{pg.name}</div>
                              <div className="text-[11px] font-mono text-zinc-400">
                                FB ID: {pg.fb_page_id}
                                {pg.ig_user_id ? ` · IG: ${pg.ig_user_id} (@${pg.ig_username || 'conectado'})` : ' · Sem IG vinculado'}
                              </div>
                            </div>
                            <span className="text-[11px] font-semibold text-violet-300 shrink-0">
                              Usar esta →
                            </span>
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {testResult && (
                    <div
                      className={`p-3 rounded-xl border text-xs font-medium ${
                        testResult.ok
                          ? 'bg-emerald-950/60 border-emerald-700 text-emerald-200'
                          : 'bg-red-950/60 border-red-700 text-red-200'
                      }`}
                    >
                      {testResult.message}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Rodapé de navegação do passo */}
            <div className="pt-4 border-t border-zinc-800 flex items-center justify-between">
              <button
                onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
                disabled={stepIdx === 0}
                className="inline-flex items-center gap-1 px-3.5 py-2 rounded-xl bg-zinc-900 hover:bg-zinc-800 disabled:opacity-30 text-xs font-semibold cursor-pointer"
              >
                <ChevronLeft className="w-4 h-4" />
                Passo Anterior
              </button>

              {stepIdx < totalSteps - 1 ? (
                <button
                  onClick={() => {
                    setDoneSteps((prev) => ({ ...prev, [`${platformId}_${stepIdx}`]: true }))
                    setStepIdx((i) => Math.min(totalSteps - 1, i + 1))
                  }}
                  className="inline-flex items-center gap-1 px-5 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer"
                >
                  Concluí, Próximo Passo
                  <ChevronRight className="w-4 h-4" />
                </button>
              ) : (
                <button
                  onClick={onClose}
                  className="px-4 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold cursor-pointer"
                >
                  Fechar Assistente
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
