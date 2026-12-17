import { useState } from 'react'
import { X, HelpCircle, Search, ArrowRight, Sparkles, BookOpen, ShieldCheck, CheckCircle2 } from 'lucide-react'

const TAB_TIPS = {
  home: {
    title: 'Painel Inicial',
    summary:
      'Escolha uma das 4 fábricas de conteúdo (Cortes Longos, Radar Viral, Novelas & Séries IA ou Posts de Imagem) e acompanhe seus vídeos e agendamentos.',
  },
  clips_factory: {
    title: '1. Cortes de Vídeos Longos',
    summary:
      'Cole um link do YouTube ou suba um MP4 longo. A IA transcreve, localiza os momentos mais envolventes e gera cortes 9:16 legendados prontos.',
  },
  adapt_hub: {
    title: '2. Radar Viral & Vídeos',
    summary:
      'Descubra vídeos por nicho (incluindo Viagens & Paisagens Paradisíacas ou Modo Seguro Sem Copyright), aplique o Card 9:16 ampliado (Branco ou Preto) e deixe a IA criar textos apelativos automáticos.',
  },
  ai_series: {
    title: '3. Novelas & Séries com IA',
    summary:
      'Use prompts prontos ou o Gerador Aleatório Retrô & Vintage (Anos 50 a 2000: costumes, tecnologias, roupas, músicas, aparelhos...) com Voz IA grátis, trilha do tema e captura automática do ChatGPT/Gemini/Flow.',
  },
  image_posts: {
    title: '4. Posts de Imagem (Mundo & Brasil)',
    summary:
      'Sorteie ou escolha qualquer um dos 195 países (ou os 27 estados do Brasil em PT-BR). O sistema pesquisa fatos reais com fontes e monta o card 4:5 editorial pronto.',
  },
  gallery: {
    title: 'Biblioteca de Vídeos',
    summary:
      'Filtre por categoria ou Não Publicados, selecione em massa para agendar ou excluir, troque cor/texto apelativo do card ou clique em "Ler Áudio & Gerar Legendas" em vídeos baixados sem transcrição.',
  },
  studio: {
    title: 'Estúdio Visual',
    summary:
      'Apare início/fim, ajuste velocidade, filtros, trilha musical livre, narração Voz IA ou gere legendas faladas pós-download com 1 clique.',
  },
  publish: {
    title: 'Publicar & Agendar',
    summary:
      'Pré-visualize o vídeo, marque música opcional só nos vídeos desejados, use sua Capa Padrão travada para Instagram Reels e agende direto na nuvem da Meta (Facebook Page).',
  },
  pages: {
    title: 'Páginas & Conexões',
    summary:
      'Crie quantas páginas quiser (logo IA, tema branco/preto e Capa Padrão travável do Instagram Reels) e conecte Facebook/Instagram com Token Permanente usando o mesmo App Meta.',
  },
  settings: {
    title: 'Configurações',
    summary:
      'Configure provedores de IA, chaves gratuitas de imagem (Cloudflare FLUX / HuggingFace), Fontes do Radar, Legendas Virais e diagnóstico de GPU/cache.',
  },
}

const QUICK_START_STEPS = [
  {
    num: '1',
    title: 'Configure sua IA grátis',
    desc: 'Em Configurações → IA, cole sua chave grátis do Google Gemini (ou use Ollama local offline).',
    tab: 'settings',
  },
  {
    num: '2',
    title: 'Crie sua Página & Marca',
    desc: 'Em Páginas & Redes, crie sua página, gere a logo IA, escolha Card Branco/Preto e trave sua Capa de Reels.',
    tab: 'pages',
  },
  {
    num: '3',
    title: 'Produza em 1 das 4 Fábricas',
    desc: 'Baixe vídeos pelo Radar (ex.: Viagens), corte vídeos longos, sorteie uma série Retrô IA ou gere Posts de Imagem.',
    tab: 'home',
  },
  {
    num: '4',
    title: 'Revise, legende e publique',
    desc: 'Na Biblioteca você pode até gerar legendas depois de baixar! Em Publicar & Agenda, escolha música por vídeo e poste.',
    tab: 'publish',
  },
]

const FAQ_ITEMS = [
  {
    q: 'Como gerar legendas em um vídeo que já foi baixado sem legendas?',
    a: 'Abra "Biblioteca" → clique em "Editar" no vídeo → aba "Legendas Faladas" → clique em "Ler Áudio & Preencher Falas" (para revisar antes) ou "Ler & Já Queimar Legendas no Vídeo". No Estúdio Visual, basta marcar "Legendas Faladas" ou clicar em "Ler Áudio & Queimar Legendas"!',
    actionLabel: 'Abrir Biblioteca',
    actionTab: 'gallery',
  },
  {
    q: 'Como colocar uma Capa Padrão fixa em todos os Reels do Instagram?',
    a: 'Vá em "Páginas & Redes" → seção "2B. Capa Padrão dos Reels (Instagram)" → suba sua foto ou clique em "Gerar Capa com IA" → clique em "🔒 Travar em Todos os Reels" e salve. A capa 1080×1920 é enviada via cover_url oficial da Meta!',
    actionLabel: 'Configurar Capa de Reels',
    actionTab: 'pages',
  },
  {
    q: 'Como colocar música apenas nos vídeos que eu quiser na hora de postar?',
    a: 'Em "Publicar & Agenda", clique no vídeo no Bloco 1 e marque a caixinha "🎵 Adicionar música neste vídeo" no Bloco 2. Você pode subir um MP3 ou usar uma trilha livre por nicho e definir o nome da faixa (audio_name) no Instagram. Nos vídeos em que não quiser música, basta deixar desmarcado.',
    actionLabel: 'Abrir Publicar & Agenda',
    actionTab: 'publish',
  },
  {
    q: 'Como conectar Instagram Business (ID 178414...) e deixar o Token Permanente?',
    a: '1) Deixe o Instagram como Conta Profissional e vincule-o à sua Página do Facebook (Configurações da Página → Contas vinculadas → Instagram).\n2) No Graph API Explorer marque: pages_show_list, pages_read_engagement, pages_manage_posts, instagram_basic, instagram_content_publish e business_management.\n3) Em "Páginas & Redes → Assistente", clique em "Descobrir minhas Páginas" e depois use "Transformar em Token Permanente" (com App ID + App Secret) para nunca mais expirar!',
    actionLabel: 'Abrir Páginas & Redes',
    actionTab: 'pages',
  },
  {
    q: 'Por que o Facebook agenda na Nuvem da Meta e o Instagram fica na Fila Local?',
    a: 'A API oficial da Meta aceita agendamento futuro (scheduled_publish_time) no Facebook Page (pode desligar o PC!), mas a API oficial do Instagram ainda não libera agendamento externo — só publicação imediata ou agendada pelo app local aberto / Meta Business Suite.',
    actionLabel: 'Abrir Publicar & Agenda',
    actionTab: 'publish',
  },
  {
    q: 'Como usar minha conta ChatGPT ou Gemini / Flow PRO sem pagar API?',
    a: 'Em "Novelas & Séries IA" ou "Posts de Imagem", clique em "ChatGPT", "Gemini PRO" ou "Google Flow". O ClipForge copia o prompt, abre a aba logada e liga o vigia da pasta Downloads — assim que você baixar a imagem/clipe lá, ele anexa aqui automaticamente!',
    actionLabel: 'Abrir Novelas & Séries IA',
    actionTab: 'ai_series',
  },
]

export default function HelpDrawer({ open, onClose, activeTab, onNavigate }) {
  const [search, setSearch] = useState('')
  if (!open) return null

  const currentTip = TAB_TIPS[activeTab] || TAB_TIPS.home
  const q = search.trim().toLowerCase()
  const filteredFaq = FAQ_ITEMS.filter(
    (item) => !q || item.q.toLowerCase().includes(q) || item.a.toLowerCase().includes(q)
  )

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="fixed inset-0 bg-black/70 backdrop-blur-sm" onClick={onClose} />
      <aside className="relative z-10 w-full max-w-md bg-[#0b0b12] border-l border-zinc-800 h-full flex flex-col shadow-2xl">
        <div className="p-5 border-b border-zinc-800 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-violet-600 to-fuchsia-600 flex items-center justify-center shadow">
              <HelpCircle className="w-4 h-4 text-white" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-white">Guia Passo a Passo & Ajuda</h2>
              <p className="text-[11px] text-zinc-400">Tudo explicado de forma direta</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-lg text-zinc-400 hover:text-white hover:bg-zinc-900 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {/* Contexto da tela atual */}
          <div className="p-4 rounded-2xl bg-gradient-to-br from-violet-950/60 to-zinc-900 border border-violet-500/35 space-y-1.5">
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
                Passo a Passo: Do Zero ao Primeiro Post
              </div>
              <div className="space-y-2">
                {QUICK_START_STEPS.map((st) => (
                  <button
                    key={st.num}
                    type="button"
                    onClick={() => {
                      onNavigate(st.tab)
                      onClose()
                    }}
                    className="w-full text-left p-3 rounded-xl bg-zinc-900/75 hover:bg-zinc-900 border border-zinc-800 hover:border-violet-500/50 flex items-start gap-2.5 cursor-pointer transition-all"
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
              placeholder="Pesquisar dúvida (ex.: capa, música, legenda, token...)"
              className="w-full bg-zinc-900 border border-zinc-800 rounded-xl pl-9 pr-3 py-2 text-xs text-zinc-100 focus:outline-none focus:border-violet-500"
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
                className="p-3.5 rounded-xl bg-zinc-900/75 border border-zinc-800 space-y-2"
              >
                <div className="text-xs font-semibold text-white">{item.q}</div>
                <p className="text-[11px] text-zinc-400 leading-relaxed whitespace-pre-line">
                  {item.a}
                </p>
                {item.actionTab && onNavigate && (
                  <button
                    type="button"
                    onClick={() => {
                      onNavigate(item.actionTab)
                      onClose()
                    }}
                    className="inline-flex items-center gap-1 text-[11px] font-semibold text-violet-300 hover:text-violet-200 cursor-pointer pt-0.5"
                  >
                    {item.actionLabel} <ArrowRight className="w-3 h-3" />
                  </button>
                )}
              </div>
            ))}
          </div>

          <div className="p-3.5 rounded-xl bg-emerald-950/30 border border-emerald-700/40 text-[11px] text-emerald-200 flex items-start gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <span>
              <strong>100% Local & Privado:</strong> suas chaves, roteiros, vídeos e tokens ficam salvos exclusivamente no seu computador (pasta <code>data/</code>).
            </span>
          </div>
        </div>
      </aside>
    </div>
  )
}
