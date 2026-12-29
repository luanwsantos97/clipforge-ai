import { useState } from 'react'
import { createPortal } from 'react-dom'
import { X, ChevronLeft, ChevronRight, ExternalLink, BookOpen, CheckCircle2 } from 'lucide-react'

const PHAI_STEPS = [
  {
    num: 1,
    title: 'Criar conta grátis e gerar sua API Key no MyRikko',
    subtitle: 'Grátis ($0.00) · até 10 vídeos por dia sem cartão de crédito',
    image: '/guides/phai_passo_1_myrikko.png',
    bullets: [
      'Clique no botão abaixo (ou em "Pegar API Key Grátis") para abrir a página oficial da Phai-M1 no MyRikko.',
      'Clique em Sign up no canto superior direito e crie sua conta gratuita.',
      'Depois de entrar, clique em Call API ↗ → API Keys → Create Key e copie a chave gerada.',
    ],
    ctaLabel: 'Abrir MyRikko (Phai-M1 Grátis)',
    ctaHref: 'https://myrikko.ai/models/phanthy/phai-m1',
  },
  {
    num: 2,
    title: 'Colar a chave no ClipForge em Configurações → IA',
    subtitle: 'Configuração única — depois basta 1 clique para gerar vídeos',
    image: '/guides/phai_passo_2_config.png',
    bullets: [
      'No menu lateral do ClipForge, abra Configurações e role até o card Phai-M1.',
      'Cole a chave copiada no campo "Cole sua MyRikko / Phai API Key (grátis)...".',
      'Escolha 720p (Recomendado · 704×1280) ou 480p (mais rápido para testes) e mantenha a URL padrão https://myrikko.ai/api/v3.',
      'Clique no botão laranja Salvar Configurações no final da tela.',
    ],
    ctaLabel: null,
    ctaHref: null,
  },
  {
    num: 3,
    title: 'Gerar seus vídeos 9:16 + áudio nativo em Novelas & Séries IA',
    subtitle: 'Funciona no modo Vídeo Único (1 cena) e em Séries / Cenas',
    image: '/guides/phai_passo_3_gerar.png',
    bullets: [
      'Em Novelas & Séries IA, crie seu roteiro (escolha 🎬 Vídeo Único se quiser 1 vídeo inteiro de 5–20s sem cortes!).',
      'Em Motor de Cenas 9:16, selecione 🌊 Phai-M1 · Vídeo + Áudio Nativo (Texto→Vídeo) ou Phai-M1 Image-to-Video (Foto→Vídeo).',
      'Marque "Voz/áudio original dos clipes" para preservar o áudio sincronizado da Phai-M1 — ou deixe desmarcado para usar a Voz IA do ClipForge.',
      'Clique em Renderizar! (Dica: se preferir sem chave, o botão 🌊 Phai-M1 na cena abre o console web e captura o MP4 da pasta Downloads automaticamente.)',
    ],
    ctaLabel: 'Abrir Console Web Phai-M1',
    ctaHref: 'https://phai.phanthy.com/console',
  },
]

export default function PhaiGuideModal({ open, onClose }) {
  const [stepIdx, setStepIdx] = useState(0)

  if (!open) return null
  const step = PHAI_STEPS[stepIdx]

  return createPortal(
    <div
      className="fixed inset-0 z-[9999] bg-black/80 backdrop-blur-sm flex items-center justify-center p-3 sm:p-5"
      onClick={onClose}
    >
      <div
        className="w-full max-w-4xl max-h-[92vh] overflow-y-auto rounded-2xl bg-[#111216] border border-zinc-800 shadow-2xl flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between gap-3 px-5 py-3.5 border-b border-zinc-800 sticky top-0 bg-[#111216]/95 backdrop-blur z-10">
          <div className="flex items-center gap-2.5">
            <span className="w-8 h-8 rounded-xl bg-[#FF5A36]/15 border border-[#FF5A36]/40 text-[#FF5A36] flex items-center justify-center shrink-0">
              <BookOpen className="w-4 h-4" />
            </span>
            <div>
              <h3 className="text-sm font-bold text-[#F4F1EA]">
                Guia Visual · Como Configurar e Usar a Phai-M1 (Grátis)
              </h3>
              <p className="text-[11px] text-zinc-400">
                Passo {step.num} de {PHAI_STEPS.length} — siga as marcações numeradas na imagem
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 text-zinc-400 hover:text-white cursor-pointer"
            title="Fechar guia"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Step selector tabs */}
        <div className="grid grid-cols-3 gap-2 px-5 pt-3.5">
          {PHAI_STEPS.map((st, idx) => (
            <button
              key={st.num}
              type="button"
              onClick={() => setStepIdx(idx)}
              className={`text-left px-3 py-2 rounded-xl border text-xs font-semibold cursor-pointer transition-all ${
                idx === stepIdx
                  ? 'bg-[#FF5A36]/15 border-[#FF5A36] text-white'
                  : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
              }`}
            >
              <div className="text-[10px] uppercase tracking-wide opacity-75">Passo {st.num}</div>
              <div className="truncate">{st.num === 1 ? 'Pegar Chave MyRikko' : st.num === 2 ? 'Salvar no ClipForge' : 'Gerar Vídeo 9:16'}</div>
            </button>
          ))}
        </div>

        {/* Body: Image + Checklist */}
        <div className="p-5 space-y-4">
          <div className="rounded-xl overflow-hidden border border-zinc-800 bg-black">
            <img
              src={step.image}
              alt={`Passo ${step.num}: ${step.title}`}
              className="w-full h-auto block"
            />
          </div>

          <div className="rounded-xl bg-zinc-950 border border-zinc-800 p-4 space-y-2.5">
            <div>
              <div className="text-sm font-bold text-[#F4F1EA]">{step.title}</div>
              <div className="text-[11px] text-zinc-400">{step.subtitle}</div>
            </div>
            <ul className="space-y-1.5">
              {step.bullets.map((b, i) => (
                <li key={i} className="flex items-start gap-2 text-xs text-zinc-200 leading-relaxed">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                  <span>{b}</span>
                </li>
              ))}
            </ul>
            {step.ctaHref && (
              <div className="pt-1">
                <a
                  href={step.ctaHref}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#FF5A36] hover:bg-[#e84c2a] text-white text-xs font-bold"
                >
                  {step.ctaLabel}
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            )}
          </div>
        </div>

        {/* Footer nav */}
        <div className="flex items-center justify-between gap-3 px-5 py-3.5 border-t border-zinc-800 bg-[#0D0E12]">
          <button
            type="button"
            disabled={stepIdx === 0}
            onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-zinc-900 hover:bg-zinc-800 disabled:opacity-35 text-zinc-200 text-xs font-semibold cursor-pointer"
          >
            <ChevronLeft className="w-4 h-4" />
            Anterior
          </button>
          <span className="text-[11px] font-mono text-zinc-500">
            {stepIdx + 1} / {PHAI_STEPS.length}
          </span>
          {stepIdx < PHAI_STEPS.length - 1 ? (
            <button
              type="button"
              onClick={() => setStepIdx((i) => Math.min(PHAI_STEPS.length - 1, i + 1))}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#FF5A36] hover:bg-[#e84c2a] text-white text-xs font-bold cursor-pointer"
            >
              Próximo Passo
              <ChevronRight className="w-4 h-4" />
            </button>
          ) : (
            <button
              type="button"
              onClick={onClose}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold cursor-pointer"
            >
              Entendi, vamos gerar!
            </button>
          )}
        </div>
      </div>
    </div>,
    document.body
  )
}
