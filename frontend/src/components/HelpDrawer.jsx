import { useState } from 'react'
import { createPortal } from 'react-dom'
import {
  X,
  HelpCircle,
  Search,
  ArrowRight,
  Sparkles,
  BookOpen,
  ShieldCheck,
  CheckCircle2,
  Compass,
  PlugZap,
  Command,
} from 'lucide-react'

const TAB_TIPS = {
  home: {
    title: 'Painel Studio (Início)',
    summary:
      'Cole um link na entrada rápida para cortar ou baixar na hora, acompanhe a saúde das conexões da página ativa e acesse seus projetos recentes.',
  },
  clips_factory: {
    title: '1. Cortes de Vídeos Longos',
    summary:
      'Cole um link do YouTube, busque episódios mais vistos ou suba um MP4 longo. A IA transcreve, localiza os momentos mais envolventes e gera cortes 9:16 legendados prontos.',
  },
  adapt_hub: {
    title: '2. Radar Viral & Vídeos',
    summary:
      'Descubra vídeos em alta por nicho (Viagens, Humor, Religião, Receitas...) com filtro 9:16/16:9, card ampliado branco ou preto sem cortar laterais e texto apelativo IA.',
  },
  ai_series: {
    title: '3. Novelas & Séries com IA',
    summary:
      'Use prompts prontos (Novelas, Humor Cartoon BR, Viagens ou Retrô/Vintage Anos 50–2000) com Voz IA grátis, trilha musical por tema e captura automática do Gemini/Flow.',
  },
  image_posts: {
    title: '4. Posts de Imagem (Mundo & Brasil)',
    summary:
      'Sorteie ou escolha qualquer um dos 195 países ou os 27 estados do Brasil em PT-BR. O sistema gera curiosidades reais com fontes e card 4:5 pronto para postar.',
  },
  downloader: {
    title: '5. Baixar Vídeos Direto',
    summary:
      'Cole links do TikTok, YouTube, Instagram ou Facebook para baixar vídeos limpos de metadados direto na Biblioteca, mantendo 100% da resolução original.',
  },
  gallery: {
    title: 'Biblioteca de Vídeos',
    summary:
      'Organize por categoria, edite o card ou clique em "Legendas" para abrir o Editor estilo YouTube Studio (Whisper large-v3-turbo com waveform interativa) sem cortar nem redimensionar o vídeo.',
  },
  studio: {
    title: 'Estúdio Visual',
    summary:
      'Player fixo à esquerda e 5 abas organizadas à direita (Visual & Ritmo, Áudio & Música, Narração IA, Legendas e Card & Recorte).',
  },
  publish: {
    title: 'Publicar & Agendar',
    summary:
      'Pré-visualize o post, gere legendas virais únicas, marque música opcional por vídeo, use Capa Padrão travável do Instagram e agende direto na nuvem da Meta.',
  },
  automations: {
    title: 'Piloto Automático',
    summary:
      'Crie rotinas recorrentes para buscar vídeos, produzir novelas em capítulos ou publicar posts de imagem automaticamente na sua agenda.',
  },
  pages: {
    title: 'Páginas & Conexões',
    summary:
      'Gerencie múltiplas páginas (cada uma com logo IA e Capa de Reels própria) e conecte Instagram + Facebook com Token Permanente (♾️) pelo Assistente Pro.',
  },
  settings: {
    title: 'Configurações & IA',
    summary:
      'Configure provedores de IA, Whisper local, Legendas Virais, cookies do YouTube, diagnóstico de GPU e limpeza segura de cache.',
  },
}

const QUICK_START_STEPS = [
  {
    num: '1',
    title: 'Configure sua IA grátis',
    desc: 'Em Configurações → IA, cole sua chave gratuita do Google Gemini (ou use Ollama local).',
    tab: 'settings',
  },
  {
    num: '2',
    title: 'Conecte Instagram + Facebook (Token Permanente ♾️)',
    desc: 'Abra o Assistente Pro de 5 passos com Raio-X ao vivo para conectar ambas as redes com 1 único App Meta.',
    action: 'connect',
  },
  {
    num: '3',
    title: 'Crie ou baixe seu vídeo',
    desc: 'Use a entrada rápida do Início ou uma das 5 Fábricas (Cortes, Radar, Séries IA, Imagens ou Downloader).',
    tab: 'home',
  },
  {
    num: '4',
    title: 'Legende, revise e publique',
    desc: 'Na Biblioteca clique em "Legendas" (editor com waveform) e envie em "Publicar & Agenda".',
    tab: 'publish',
  },
]

const FAQ_ITEMS = [
  {
    q: 'Como conectar Instagram + Facebook com Token Permanente sem travar?',
    a: 'Abra o Assistente Pro (botão acima ou no topo da tela). Ele te guia em 5 passos: 1) Conta Profissional + vínculo IG↔FB; 2) App ID + Chave Secreta (só 1 vez para todas as páginas); 3) Copiar as 6 permissões no Graph Explorer deixando em "Token do Usuário"; 4) 1 clique para converter em Token Permanente (♾️) e puxar IDs automaticamente; 5) Raio-X ao vivo + teste real!',
    action: 'connect',
    actionLabel: 'Abrir Assistente Pro agora',
  },
  {
    q: 'Como conectar uma 2ª ou mais páginas sem criar outro App Meta?',
    a: 'Você NÃO precisa criar outro App Meta! Crie o novo perfil em "Páginas & Redes", abra o Assistente Pro, clique em "Pular para o Passo 3", marque a nova página na janela do Facebook e selecione ela no Passo 4.',
    actionTab: 'pages',
    actionLabel: 'Abrir Páginas & Redes',
  },
  {
    q: 'Como gerar e revisar legendas sincronizadas (estilo YouTube Studio)?',
    a: 'Na Biblioteca, clique no botão azul "Legendas" em qualquer vídeo. O motor Whisper large-v3-turbo transcreve em português com alta fidelidade e abre a waveform interativa com ajuste fino por fala — preservando 100% do tamanho e enquadramento original do vídeo.',
    actionTab: 'gallery',
    actionLabel: 'Abrir Biblioteca',
  },
  {
    q: 'Como colocar uma Capa Padrão fixa em todos os Reels do Instagram?',
    a: 'Em "Páginas & Redes" → seção "Capa Padrão dos Reels" → suba sua imagem ou gere com IA → clique em "Travar em Todos os Reels" e salve.',
    actionTab: 'pages',
    actionLabel: 'Configurar Capa de Reels',
  },
  {
    q: 'Qual o atalho rápido para navegar pelo estúdio?',
    a: 'Pressione Ctrl + K de qualquer tela para abrir o Command Palette (estilo Linear/Raycast) e pular direto para qualquer fábrica, vídeo recente, Assistente Meta ou Tour Guiado.',
  },
]

export default function HelpDrawer({
  open,
  onClose,
  activeTab,
  onNavigate,
  onStartTour,
  onOpenConnectWizard,
}) {
  const [search, setSearch] = useState('')
  if (!open) return null

  const currentTip = TAB_TIPS[activeTab] || TAB_TIPS.home
  const q = search.trim().toLowerCase()
  const filteredFaq = FAQ_ITEMS.filter(
    (item) => !q || item.q.toLowerCase().includes(q) || item.a.toLowerCase().includes(q)
  )

  return createPortal(
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="fixed inset-0 bg-black/75 backdrop-blur-sm" onClick={onClose} />
      <aside className="relative z-10 w-full max-w-md bg-[#0a0a12] border-l border-white/10 h-full flex flex-col shadow-2xl">
        <div className="p-5 border-b border-white/8 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-violet-600 to-fuchsia-600 flex items-center justify-center shadow-lg">
              <HelpCircle className="w-4 h-4 text-white" />
            </div>
            <div>
              <h2 className="text-sm font-extrabold text-white">Central de Ajuda & Tour</h2>
              <p className="text-[11px] text-zinc-400">Passo a passo claro + atalhos rápidos</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-lg text-zinc-400 hover:text-white hover:bg-white/10 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {/* Ações Rápidas em Destaque: Tour + Assistente de Conexão */}
          <div className="grid grid-cols-2 gap-2">
            {onStartTour && (
              <button
                type="button"
                onClick={() => {
                  onClose()
                  onStartTour()
                }}
                className="p-3 rounded-xl bg-gradient-to-br from-violet-600/25 to-fuchsia-600/20 hover:from-violet-600/35 hover:to-fuchsia-600/30 border border-violet-500/40 text-left space-y-1 cursor-pointer transition-all"
              >
                <Compass className="w-4 h-4 text-violet-300" />
                <div className="text-xs font-bold text-white">Iniciar Tour</div>
                <div className="text-[10px] text-violet-200/80">Guia visual de 1 min</div>
              </button>
            )}
            {onOpenConnectWizard && (
              <button
                type="button"
                onClick={() => {
                  onClose()
                  onOpenConnectWizard()
                }}
                className="p-3 rounded-xl bg-gradient-to-br from-emerald-600/25 to-teal-600/15 hover:from-emerald-600/35 hover:to-teal-600/25 border border-emerald-500/40 text-left space-y-1 cursor-pointer transition-all"
              >
                <PlugZap className="w-4 h-4 text-emerald-300" />
                <div className="text-xs font-bold text-white">Conectar Redes</div>
                <div className="text-[10px] text-emerald-200/80">Assistente Meta Pro</div>
              </button>
            )}
          </div>

          {/* Contexto da tela atual */}
          <div className="p-4 rounded-2xl bg-gradient-to-br from-violet-950/50 to-zinc-900/90 border border-violet-500/30 space-y-1.5">
            <div className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase text-violet-300">
              <Sparkles className="w-3 h-3" />
              Tela atual: {currentTip.title}
            </div>
            <p className="text-xs text-zinc-200 leading-relaxed">{currentTip.summary}</p>
          </div>

          {/* Passo a Passo do Zero ao Primeiro Post */}
          {!q && (
            <div className="space-y-2">
              <div className="text-[11px] font-bold uppercase tracking-wider text-zinc-500 flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                Do Zero ao Primeiro Post
              </div>
              <div className="space-y-2">
                {QUICK_START_STEPS.map((st) => (
                  <button
                    key={st.num}
                    type="button"
                    onClick={() => {
                      onClose()
                      if (st.action === 'connect') onOpenConnectWizard?.()
                      else if (st.tab) onNavigate?.(st.tab)
                    }}
                    className="w-full text-left p-3 rounded-xl bg-zinc-900/70 hover:bg-zinc-900 border border-white/8 hover:border-violet-500/50 flex items-start gap-2.5 cursor-pointer transition-all"
                  >
                    <span className="w-5 h-5 rounded-full bg-violet-600 text-white text-[11px] font-bold flex items-center justify-center shrink-0 mt-0.5">
                      {st.num}
                    </span>
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-white">{st.title}</div>
                      <div className="text-[11px] text-zinc-400 leading-relaxed mt-0.5">{st.desc}</div>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Busca no FAQ */}
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Pesquisar dúvida (ex.: token, capa, legenda, 2ª página...)"
              className="w-full bg-zinc-900 border border-white/10 rounded-xl pl-9 pr-3 py-2 text-xs text-zinc-100 focus:outline-none focus:border-violet-500"
            />
          </div>

          {/* Perguntas Frequentes */}
          <div className="space-y-2.5">
            <div className="text-[11px] font-bold uppercase tracking-wider text-zinc-500 flex items-center gap-1.5">
              <BookOpen className="w-3.5 h-3.5" />
              Dúvidas Frequentes ({filteredFaq.length})
            </div>
            {filteredFaq.map((item, idx) => (
              <div
                key={idx}
                className="p-3.5 rounded-xl bg-zinc-900/70 border border-white/8 space-y-2"
              >
                <div className="text-xs font-semibold text-white">{item.q}</div>
                <p className="text-[11px] text-zinc-400 leading-relaxed whitespace-pre-line">
                  {item.a}
                </p>
                {(item.actionTab || item.action) && (
                  <button
                    type="button"
                    onClick={() => {
                      onClose()
                      if (item.action === 'connect') onOpenConnectWizard?.()
                      else if (item.actionTab) onNavigate?.(item.actionTab)
                    }}
                    className="inline-flex items-center gap-1 text-[11px] font-semibold text-violet-300 hover:text-violet-200 cursor-pointer pt-0.5"
                  >
                    {item.actionLabel} <ArrowRight className="w-3 h-3" />
                  </button>
                )}
              </div>
            ))}
          </div>

          <div className="p-3.5 rounded-xl bg-zinc-900/60 border border-white/8 text-[11px] text-zinc-300 flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5">
              <Command className="w-3.5 h-3.5 text-violet-400" />
              Atalho global de busca rápida
            </span>
            <span className="kbd-chip">Ctrl + K</span>
          </div>

          <div className="p-3.5 rounded-xl bg-emerald-950/30 border border-emerald-700/35 text-[11px] text-emerald-200 flex items-start gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <span>
              <strong>100% Local & Privado:</strong> suas chaves, roteiros, vídeos e tokens ficam salvos exclusivamente no seu computador (pasta <code>data/</code>).
            </span>
          </div>
        </div>
      </aside>
    </div>,
    document.body
  )
}
