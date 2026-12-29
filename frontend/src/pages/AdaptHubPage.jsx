import { useState } from 'react'
import { Radar, Link2 } from 'lucide-react'
import RadarViralPage from './RadarViralPage'
import PipelinePage from './PipelinePage'
import PageGuideBanner from '../components/PageGuideBanner'

export default function AdaptHubPage({
  settings,
  activeProfile,
  status,
  sourceInput,
  setSourceInput,
  onSettingsUpdated,
  notify,
  onGoGallery,
  onGoStudio,
  onGoPages,
}) {
  const [tab, setTab] = useState('radar') // radar | direct_link

  return (
    <div className="space-y-5">
      <PageGuideBanner
        storageKey="adapt_hub"
        accent="sky"
        title="Descubra vídeos prontos no Radar Viral ou adapte qualquer link/MP4 para sua página"
        subtitle="Remove marcas antigas e aplica o visual da sua marca"
        steps={[
          {
            title: 'Escolha Nicho & Idioma',
            desc: 'Selecione o nicho da sua página e ative o "Modo Seguro" se quiser apenas vídeos 100% livres de direitos autorais.',
          },
          {
            title: 'Selecione os Melhores Vídeos',
            desc: 'Clique nos cards desejados (vídeos que você já publicou não voltam mais na busca!) e clique em Importar em Lote.',
          },
          {
            title: 'Revise na Biblioteca',
            desc: 'Os vídeos chegam prontos em 9:16 com a logo e o cabeçalho da sua página, prontos para agendar na Meta.',
          },
        ]}
        tip="Dica: em Configurações → Fontes do Radar você pode adicionar chaves gratuitas do Pexels e Pixabay para liberar milhares de vídeos Full HD sem copyright."
      />
      <div className="inline-flex flex-wrap gap-1 p-1 rounded-xl bg-[#131317] border border-white/[0.08]">
        <button
          type="button"
          onClick={() => setTab('radar')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer transition-colors ${
            tab === 'radar'
              ? 'bg-[#F4F1EA] text-[#0B0B0D]'
              : 'text-[#9B978F] hover:text-[#F4F1EA]'
          }`}
        >
          <Radar className="w-3.5 h-3.5" />
          Descobrir no Radar &amp; Lote
        </button>
        <button
          type="button"
          onClick={() => setTab('direct_link')}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer transition-colors ${
            tab === 'direct_link'
              ? 'bg-[#F4F1EA] text-[#0B0B0D]'
              : 'text-[#9B978F] hover:text-[#F4F1EA]'
          }`}
        >
          <Link2 className="w-3.5 h-3.5" />
          Adaptar 1 Link ou Arquivo MP4
        </button>
      </div>

      {tab === 'radar' ? (
        <RadarViralPage
          settings={settings}
          activeProfile={activeProfile}
          status={status}
          notify={notify}
          onGoPipeline={() => setTab('direct_link')}
          onGoGallery={onGoGallery}
        />
      ) : (
        <PipelinePage
          fixedMode="full_video"
          sourceInput={sourceInput}
          setSourceInput={setSourceInput}
          status={status}
          settings={settings}
          activeProfile={activeProfile}
          onSettingsUpdated={onSettingsUpdated}
          notify={notify}
          onGoGallery={onGoGallery}
          onGoStudio={onGoStudio}
          onGoPages={onGoPages}
        />
      )}
    </div>
  )
}
