import { useEffect, useState } from 'react'
import {
  Clapperboard,
  Sparkles,
  Loader2,
  Play,
  Save,
  Trash2,
  Film,
  BookOpen,
  Wand2,
  CheckCircle2,
  CalendarClock,
  ChevronDown,
  ChevronUp,
  Music,
  Mic,
  Image as ImageIcon,
  Rocket,
  Copy,
  Upload,
  ExternalLink,
  AlertTriangle,
  Zap,
  Shuffle,
  Dices,
  Plus,
  Minimize2,
} from 'lucide-react'
import { api } from '../api/client'
import PageGuideBanner from '../components/PageGuideBanner'
import PhaiGuideModal from '../components/PhaiGuideModal'

// Fallback embutido para a tela nunca ficar vazia mesmo antes do servidor recarregar
const FALLBACK_PRESETS = {
  genres: [
    { id: 'novela', label: 'Novela / Drama Emocional', desc: 'Traição, segredo de família, reviravolta justa e ganchos viciantes' },
    { id: 'nostalgia_retro', label: 'Retrô / Vintage & Nostalgia (Anos 50 a 2000)', desc: 'Costumes, tecnologias, aparelhos, hábitos, roupas, músicas, carros e tudo que marcou época' },
    { id: 'suspense', label: 'Suspense / Mistério / Terror', desc: 'Tensão crescente, pistas ocultas e plot twist no último segundo' },
    { id: 'fe', label: 'Fé / Milagre / Superação', desc: 'Histórias emocionantes de fé, esperança e virada inesperada' },
    { id: 'motivacional', label: 'Motivacional / Virada de Vida', desc: 'Da rejeição ao sucesso, lições marcantes' },
    { id: 'curiosidades', label: 'Curiosidades / Mistérios Reais', desc: 'Fatos históricos e enigmas divididos em episódios' },
    { id: 'receitas', label: 'Receita / História que Converte', desc: 'Gancho forte + narrativa envolvente + CTA' },
    { id: 'anime', label: 'Anime / Fantasia Épica', desc: 'Protagonista subestimado e despertar de poder' },
    { id: 'viagens', label: 'Viagens & Paisagens Paradisíacas', desc: 'Praias turquesa, ilhas tropicais, montanhas surreais e destinos dos sonhos' },
    { id: 'custom', label: 'Prompt Livre / Personalizado', desc: 'Você descreve exatamente o estilo e objetivo' },
  ],
  visual_styles: [
    { id: 'cinematic', label: 'Cinematográfico Realista' },
    { id: 'retro_vlog_golden', label: 'Vlog Retrô Realista BR (Golden Hour · Estilo Veo 3)' },
    { id: 'vintage_50s_70s', label: 'Vintage Clássico 35mm (Anos 50, 60 & 70)' },
    { id: 'kodak_80s', label: 'Álbum de Fotos Kodak (Anos 80)' },
    { id: 'vhs_90s', label: 'VHS / TV de Tubo (Anos 80 & 90)' },
    { id: 'retro_2000s', label: 'Nostalgia Anos 2000 (Y2K / Lan House)' },
    { id: 'paradise_4k', label: 'Paisagens Paradisíacas 4K Drone' },
    { id: 'dark_suspense', label: 'Dark / Suspense Noir' },
    { id: 'anime', label: 'Anime Cinematográfico' },
    { id: 'pixar_3d', label: '3D Estilizado / Animação' },
    { id: 'painting', label: 'Pintura Dramática / Épica' },
  ],
  cta_modes: [
    { id: 'follow_next', label: 'Gancho de Série (Siga para a Parte X!)' },
    { id: 'comment_debate', label: 'Pergunta para Comentários (O que você faria?)' },
    { id: 'link_bio', label: 'Conversão Comercial (Link na Bio / Comente EU QUERO)' },
    { id: 'none', label: 'Sem CTA explícito' },
  ],
  ready_prompts: [
    {
      id: 'novela_faxineira_ceo',
      genre: 'novela',
      title: 'A Faxineira e o CEO (Reviravolta de Família)',
      chapters: 5,
      visual_style: 'cinematic',
      cta_mode: 'follow_next',
      premise: 'Uma faxineira humilde que trabalha à noite num prédio de luxo é humilhada na frente de todos pelo CEO milionário, sem que ele saiba que ela é a filha que ele abandonou há 20 anos e que carrega a única prova no cordão no pescoço.',
    },
    {
      id: 'retro_locadora_90',
      genre: 'nostalgia_retro',
      title: 'Sexta-Feira na Locadora de VHS (Anos 90)',
      chapters: 3,
      visual_style: 'vhs_90s',
      cta_mode: 'comment_debate',
      premise: 'A jornada nostálgica de uma sexta-feira à noite nos anos 90: ir de bicicleta até a locadora do bairro, escolher fitas VHS pela capa, prometer rebobinar antes de devolver e assistir na TV de tubo com pipoca.',
    },
    {
      id: 'retro_lan_house_2000',
      genre: 'nostalgia_retro',
      title: 'A Era de Ouro das Lan Houses (Anos 2000)',
      chapters: 4,
      visual_style: 'retro_2000s',
      cta_mode: 'comment_debate',
      premise: 'Juntar moedas para pagar R$ 2 por hora na lan house do bairro nos anos 2000, abrir o MSN, entrar no Orkut, jogar Counter-Strike em rede com os amigos e ouvir o dono gritar que o tempo do PC 7 acabou.',
    },
    {
      id: 'suspense_corrida_3am',
      genre: 'suspense',
      title: 'A Corrida das 3h da Manhã',
      chapters: 4,
      visual_style: 'dark_suspense',
      cta_mode: 'follow_next',
      premise: 'Um motorista de aplicativo aceita uma última corrida às 3h da manhã sob chuva forte. O passageiro não diz uma palavra — até o motorista olhar o GPS e ver que o destino final é exatamente a própria casa dele.',
    },
  ],
}

export default function AIVideoCreatorPage({
  activeProfile,
  notify,
  onGoGallery,
  onScheduleClip,
}) {
  const [presets, setPresets] = useState(FALLBACK_PRESETS)
  const [backendNeedsRestart, setBackendNeedsRestart] = useState(false)
  const [seriesList, setSeriesList] = useState([])
  const [activeSeries, setActiveSeries] = useState(null)
  const [expandedCh, setExpandedCh] = useState(1)

  // Formulário de geração de roteiro
  const [genre, setGenre] = useState('novela')
  const [premise, setPremise] = useState('')
  const [numChapters, setNumChapters] = useState(3)
  const [targetDuration, setTargetDuration] = useState(45)
  const [language, setLanguage] = useState(activeProfile?.language || 'pt')
  const [visualStyle, setVisualStyle] = useState('cinematic')
  const [scriptFormat, setScriptFormat] = useState('standard') // 'standard' | 'antes_hoje_host'
  const [ctaMode, setCtaMode] = useState('follow_next')
  const [extraInstructions, setExtraInstructions] = useState('')
  const [suggestedIdeas, setSuggestedIdeas] = useState([])
  const [suggesting, setSuggesting] = useState(false)
  const [retroCategory, setRetroCategory] = useState('all')
  const [retroDecade, setRetroDecade] = useState('all')
  const [recentRetroIds, setRecentRetroIds] = useState([])
  const [rollingRetro, setRollingRetro] = useState(false)
  const [generatingScript, setGeneratingScript] = useState(false)
  const [savingScript, setSavingScript] = useState(false)
  const [uploadingSceneKey, setUploadingSceneKey] = useState(null)
  const [sceneWatcher, setSceneWatcher] = useState(null) // { seriesId, chapterNumber, sceneNumber, providerLabel, sinceTs, ignoreFiles }

  // Configurações de renderização 9:16
  const [ttsVoices, setTtsVoices] = useState([])
  const [audioTracks, setAudioTracks] = useState([])
  const [voice, setVoice] = useState('pt-BR-AntonioNeural')
  const [rate, setRate] = useState('+5%')
  const [imageEngine, setImageEngine] = useState('wan_free_cascade')
  const [bgMusic, setBgMusic] = useState('__auto_theme__')
  const [bgMusicVol, setBgMusicVol] = useState(0.22)
  const [burnSubtitles, setBurnSubtitles] = useState(true)
  const [showBadge, setShowBadge] = useState(true)
  const [forceRegenImages, setForceRegenImages] = useState(false)
  const [useClipAudio, setUseClipAudio] = useState(false)
  const [transitionMode, setTransitionMode] = useState('xfade') // 'xfade' | 'hard_cut'
  const [renderStatus, setRenderStatus] = useState(null)
  const [showPhaiGuide, setShowPhaiGuide] = useState(false)

  const syncRenderDefaultsForSeries = (ser) => {
    if (!ser) return
    const isSingle = ser.script_format === 'single_shot' || ((ser.chapters || []).length === 1 && ((ser.chapters?.[0]?.scenes || []).length === 1))
    const isVlog = ser.script_format === 'antes_hoje_host' || ser.visual_style === 'retro_vlog_golden'
    const hasUploadedVideos = (ser.chapters || []).some((c) =>
      (c.scenes || []).some((s) => Boolean(s.custom_video_file))
    )
    if (isSingle) {
      setShowBadge(false)
      setTransitionMode('hard_cut')
      if (hasUploadedVideos) setUseClipAudio(true)
    } else if (isVlog) {
      setUseClipAudio(true)
      setTransitionMode('hard_cut')
      setBurnSubtitles(false)
      setShowBadge(false)
    } else if (hasUploadedVideos) {
      setTransitionMode('xfade')
    }
  }

  const loadInitial = async () => {
    try {
      const pRes = await api.getAiSeriesPresets()
      if (pRes?.genres?.length) {
        setPresets(pRes)
        setBackendNeedsRestart(false)
      }
    } catch {
      setBackendNeedsRestart(true)
    }
    try {
      const [sRes, vRes, tRes, stRes] = await Promise.all([
        api.listAiSeries().catch(() => ({ series: [] })),
        api.listTtsVoices().catch(() => ({ voices: [] })),
        api.listAudioTracks().catch(() => ({ tracks: [] })),
        api.getAiSeriesRenderStatus().catch(() => null),
      ])
      const list = sRes.series || []
      setSeriesList(list)
      if (!activeSeries && list.length > 0) setActiveSeries(list[0])
      setTtsVoices(vRes.voices || [])
      setAudioTracks(tRes.tracks || [])
      if (stRes) setRenderStatus(stRes)
    } catch {
      // silencioso
    }
  }

  useEffect(() => {
    loadInitial()
  }, [])

  // Polling de progresso real durante a renderização da série
  useEffect(() => {
    if (!renderStatus?.running) return
    const id = setInterval(async () => {
      try {
        const st = await api.getAiSeriesRenderStatus()
        setRenderStatus(st)
        if (!st.running) {
          const sRes = await api.listAiSeries()
          const list = sRes.series || []
          setSeriesList(list)
          if (st.series_id) {
            const updated = list.find((x) => x.id === st.series_id)
            if (updated) setActiveSeries(updated)
          }
          if (st.error) {
            notify(st.error, 'error')
          } else if (st.rendered_clip_ids?.length) {
            notify(`${st.rendered_clip_ids.length} capítulo(s) renderizado(s) e salvo(s) na Biblioteca!`)
          }
        }
      } catch {
        // ignora erro temporário
      }
    }, 1400)
    return () => clearInterval(id)
  }, [renderStatus?.running])

  const selectProductionFormat = (mode) => {
    if (mode === 'single_shot') {
      setScriptFormat('single_shot')
      setNumChapters(1)
      if (targetDuration > 45 || targetDuration === 55) setTargetDuration(15)
      setShowBadge(false)
      setTransitionMode('hard_cut')
      notify('🎬 Modo Vídeo Único (1 cena contínua, sem particionar) ativado!')
    } else if (mode === 'antes_hoje_host') {
      activateRetroAntesHojeMode()
    } else {
      setScriptFormat('standard')
      if (numChapters === 1) setNumChapters(3)
      if (targetDuration < 20) setTargetDuration(45)
      if (visualStyle === 'retro_vlog_golden') setVisualStyle('vhs_90s')
      setTransitionMode('xfade')
      notify('🎞️ Modo Série / Cenas ativado!')
    }
  }

  const applyReadyPrompt = (tpl) => {
    const isVlog = tpl.script_format === 'antes_hoje_host' || tpl.visual_style === 'retro_vlog_golden'
    const keepSingle = scriptFormat === 'single_shot' && !isVlog
    setGenre(tpl.genre)
    setPremise(tpl.premise)
    setVisualStyle(tpl.visual_style || 'cinematic')
    if (keepSingle) {
      setNumChapters(1)
      setCtaMode(tpl.cta_mode === 'follow_next' ? 'comment_debate' : (tpl.cta_mode || 'none'))
      notify(`🎬 Prompt "${tpl.title}" carregado no modo Vídeo Único (1 cena sem cortes)!`)
      return
    }
    setNumChapters(tpl.chapters || (isVlog ? 1 : 3))
    setScriptFormat(isVlog ? 'antes_hoje_host' : 'standard')
    setCtaMode(tpl.cta_mode || (isVlog ? 'none' : 'follow_next'))
    if (isVlog) {
      setTargetDuration(tpl.target_duration || 55)
      setUseClipAudio(true)
      setTransitionMode('hard_cut')
      setBurnSubtitles(false)
      setShowBadge(false)
      notify(`🎬 Modo Vlog Antes × Hoje carregado: "${tpl.title}"! Clique em Só Gerar Roteiro (para Google Flow / Veo 3) ou Piloto Automático.`)
      return
    }
    if (tpl.genre === 'humor_cartoon') setTargetDuration(25)
    notify(`Prompt "${tpl.title}" carregado! Clique em Gerar ou Piloto Automático.`)
  }

  const activateRetroAntesHojeMode = () => {
    const featured = (presets.ready_prompts || []).find(
      (p) => p.id === 'retro_antes_hoje_tecnologia' || p.script_format === 'antes_hoje_host'
    )
    setGenre('nostalgia_retro')
    setRetroCategory('antes_hoje')
    setRetroDecade('all')
    setScriptFormat('antes_hoje_host')
    setVisualStyle('retro_vlog_golden')
    setNumChapters(1)
    setTargetDuration(55)
    setCtaMode('none')
    setUseClipAudio(true)
    setTransitionMode('hard_cut')
    setBurnSubtitles(false)
    setShowBadge(false)
    if (featured?.premise) {
      setPremise(featured.premise)
    } else {
      setPremise(
        'Vídeo viral estilo Vlog Nostálgico Antes × Hoje com jovem apresentador brasileiro em cena sob luz dourada: orelhão × iPhone, 4shared × Spotify, locadora × Netflix, calçada × celular, álbum de fotos × galeria e ruas cheias × ruas vazias.'
      )
    }
    notify('🎬 Modo Viral "Antes × Hoje (Apresentador em Cena · Veo 3)" ativado! Clique em "Só Gerar Roteiro" para gerar os 13 prompts Lip-Sync.')
  }

  const handleRollRandomRetro = async ({ useAi = false, autoCreateScript = false, autoRenderAll = false } = {}) => {
    setRollingRetro(true)
    try {
      const res = await api.getRandomRetroPrompt({
        category: retroCategory,
        decade: retroDecade,
        exclude_ids: recentRetroIds,
        use_ai: useAi,
      })
      const picked = res?.prompt
      if (!picked || !picked.premise) {
        notify('Não foi possível sortear um tema retrô agora.', 'error')
        return
      }
      const isVlog = picked.script_format === 'antes_hoje_host' || picked.visual_style === 'retro_vlog_golden'
      setGenre('nostalgia_retro')
      setPremise(picked.premise)
      const chCount = picked.chapters || (isVlog ? 1 : numChapters || 3)
      const visStyle = picked.visual_style || 'vhs_90s'
      const cta = picked.cta_mode || (isVlog ? 'none' : 'comment_debate')
      const dur = picked.target_duration || (isVlog ? 55 : targetDuration)
      const fmt = isVlog ? 'antes_hoje_host' : 'standard'
      setNumChapters(chCount)
      setVisualStyle(visStyle)
      setScriptFormat(fmt)
      setTargetDuration(dur)
      setCtaMode(cta)
      if (picked.id) {
        setRecentRetroIds((prev) => [...prev.slice(-24), picked.id])
      }
      if (!autoCreateScript) {
        notify(
          picked.source === 'ai_random'
            ? `✨ Retrô inédito criado pela IA: "${picked.title}"!`
            : `🎲 Sorteado: "${picked.title}"!`
        )
        return
      }
      // Já dispara a criação do roteiro (e opcionalmente renderização 100% automática!)
      setGeneratingScript(true)
      try {
        const sRes = await api.generateAiSeriesScript({
          premise: picked.premise,
          genre: 'nostalgia_retro',
          num_chapters: Number(chCount),
          target_duration: Number(dur),
          language,
          visual_style: visStyle,
          cta_mode: cta,
          extra_instructions: extraInstructions,
          script_format: fmt,
        })
        const created = sRes.series
        setActiveSeries(created)
        syncRenderDefaultsForSeries(created)
        setSeriesList((prev) => [created, ...prev.filter((x) => x.id !== created.id)])
        setExpandedCh(1)
        if (autoRenderAll && created?.chapters?.length) {
          notify(`🎲 "${picked.title}" — roteiro pronto! Iniciando renderização 9:16...`)
          const rRes = await api.renderAiSeries(created.id, {
            chapter_numbers: created.chapters.map((c) => c.chapter_number),
            voice,
            rate,
            image_engine: imageEngine,
            bg_music_filename: bgMusic || null,
            bg_music_volume: Number(bgMusicVol),
            burn_subtitles: isVlog ? false : burnSubtitles,
            show_chapter_badge: isVlog ? false : showBadge,
            force_regenerate_images: false,
            use_clip_audio: isVlog ? true : useClipAudio,
            transition_mode: isVlog ? 'hard_cut' : transitionMode,
          })
          setRenderStatus(rRes.status)
        } else {
          notify(`🎲 Roteiro retrô gerado: "${created.series_title}" (${created.chapters?.length || 0} cap.)!`)
        }
      } finally {
        setGeneratingScript(false)
      }
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setRollingRetro(false)
    }
  }

  const handleSuggestIdeas = async () => {
    setSuggesting(true)
    try {
      const res = await api.suggestAiSeriesIdeas(genre, language)
      setSuggestedIdeas(res.ideas || [])
      notify('Ideias virais sugeridas pela IA!')
    } catch (err) {
      if (/Method Not Allowed|Not Found/i.test(err.message)) {
        setBackendNeedsRestart(true)
        notify('Feche e abra novamente o Iniciar_ClipForge.bat para ativar as novas rotas do servidor!', 'error')
      } else {
        notify(err.message, 'error')
      }
    } finally {
      setSuggesting(false)
    }
  }

  const handleGenerateScript = async (autoRenderAll = false) => {
    if (!premise.trim()) {
      notify('Escolha um Prompt Pré-Pronto acima ou digite a ideia da sua história.', 'error')
      return
    }
    const isSingle = scriptFormat === 'single_shot'
    const effFormat = isSingle
      ? 'single_shot'
      : scriptFormat === 'antes_hoje_host' || (genre === 'nostalgia_retro' && visualStyle === 'retro_vlog_golden')
      ? 'antes_hoje_host'
      : 'standard'
    setGeneratingScript(true)
    try {
      const res = await api.generateAiSeriesScript({
        premise: premise.trim(),
        genre,
        num_chapters: isSingle ? 1 : Number(numChapters),
        target_duration: Number(targetDuration),
        language,
        visual_style: visualStyle,
        cta_mode: ctaMode,
        extra_instructions: extraInstructions,
        script_format: effFormat,
        scenes_per_chapter: isSingle ? 1 : null,
      })
      const created = res.series
      setActiveSeries(created)
      syncRenderDefaultsForSeries(created)
      setSeriesList((prev) => [created, ...prev.filter((x) => x.id !== created.id)])
      setExpandedCh(1)

      if (autoRenderAll && created?.chapters?.length) {
        const isVlog = created.script_format === 'antes_hoje_host'
        const createdSingle = created.script_format === 'single_shot'
        notify(
          createdSingle
            ? '🎬 Roteiro de vídeo único pronto! Iniciando renderização 9:16...'
            : `Roteiro criado (${created.chapters.length} cap.)! Iniciando renderização automática 9:16...`
        )
        const rRes = await api.renderAiSeries(created.id, {
          chapter_numbers: created.chapters.map((c) => c.chapter_number),
          voice,
          rate,
          image_engine: imageEngine,
          bg_music_filename: bgMusic || null,
          bg_music_volume: Number(bgMusicVol),
          burn_subtitles: isVlog ? false : burnSubtitles,
          show_chapter_badge: (isVlog || createdSingle) ? false : showBadge,
          force_regenerate_images: false,
          use_clip_audio: isVlog ? true : useClipAudio,
          transition_mode: (isVlog || createdSingle) ? 'hard_cut' : transitionMode,
        })
        setRenderStatus(rRes.status)
      } else {
        const scCnt = created?.chapters?.[0]?.scenes?.length || 0
        notify(
          created?.script_format === 'single_shot'
            ? '🎬 Roteiro de Vídeo Único (1 cena sem cortes) criado! Revise, gere no Flow ou clique em Renderizar Vídeo Único.'
            : created?.script_format === 'antes_hoje_host'
            ? `🎬 Roteiro Antes × Hoje criado (${scCnt} cenas × ~4s + Prompt Foto-Âncora + Prompts Veo 3 Lip-Sync)!`
            : `Roteiro criado com ${created.chapters?.length || 0} capítulo(s)! Revise ou clique em Renderizar.`
        )
      }
    } catch (err) {
      if (/Method Not Allowed|Not Found/i.test(err.message)) {
        setBackendNeedsRestart(true)
        notify('Servidor desatualizado em memória: feche a janela preta do Iniciar_ClipForge.bat e abra-o novamente!', 'error')
      } else {
        notify(err.message, 'error')
      }
    } finally {
      setGeneratingScript(false)
    }
  }

  const handleSaveSeries = async () => {
    if (!activeSeries) return
    setSavingScript(true)
    try {
      const res = await api.updateAiSeries(activeSeries.id, {
        series_title: activeSeries.series_title,
        character_bible: activeSeries.character_bible,
        host_anchor_prompt: activeSeries.host_anchor_prompt,
        script_format: activeSeries.script_format,
        chapters: activeSeries.chapters,
        visual_style: activeSeries.visual_style,
      })
      setActiveSeries(res.series)
      setSeriesList((prev) => prev.map((x) => (x.id === res.series.id ? res.series : x)))
      notify('Edições do roteiro salvas!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSavingScript(false)
    }
  }

  const handleDeleteSeries = async (sid) => {
    try {
      await api.deleteAiSeries(sid)
      const next = seriesList.filter((x) => x.id !== sid)
      setSeriesList(next)
      if (activeSeries?.id === sid) setActiveSeries(next[0] || null)
      notify('Projeto de série excluído.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleStartRender = async (chapterNumbers) => {
    if (!activeSeries) return
    try {
      await api.updateAiSeries(activeSeries.id, {
        series_title: activeSeries.series_title,
        character_bible: activeSeries.character_bible,
        host_anchor_prompt: activeSeries.host_anchor_prompt,
        script_format: activeSeries.script_format,
        chapters: activeSeries.chapters,
      })
      const res = await api.renderAiSeries(activeSeries.id, {
        chapter_numbers: chapterNumbers,
        voice,
        rate,
        image_engine: imageEngine,
        bg_music_filename: bgMusic || null,
        bg_music_volume: Number(bgMusicVol),
        burn_subtitles: burnSubtitles,
        show_chapter_badge: showBadge,
        force_regenerate_images: forceRegenImages,
        use_clip_audio: useClipAudio,
        transition_mode: transitionMode,
      })
      setRenderStatus(res.status)
      notify(`Renderização iniciada (${chapterNumbers.length} capítulo(s))!`)
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const handleUploadSceneMedia = async (chNum, scNum, file) => {
    if (!activeSeries || !file) return
    const key = `${chNum}_${scNum}`
    setUploadingSceneKey(key)
    try {
      const res = await api.uploadAiSeriesSceneMedia(activeSeries.id, chNum, scNum, file)
      setActiveSeries(res.series)
      setSeriesList((prev) => prev.map((x) => (x.id === res.series.id ? res.series : x)))
      if (/\.(mp4|mov|webm|mkv)$/i.test(file.name || '') && res.series?.script_format === 'antes_hoje_host') {
        setUseClipAudio(true)
        setTransitionMode('hard_cut')
      }
      notify(`Mídia da Cena ${scNum} (Parte ${chNum}) carregada!`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setUploadingSceneKey(null)
    }
  }

  const handleUploadChapterBatch = async (chNum, fileList) => {
    if (!activeSeries || !fileList?.length) return
    const key = `batch_${chNum}`
    setUploadingSceneKey(key)
    try {
      const sorted = Array.from(fileList).sort((a, b) =>
        a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: 'base' })
      )
      const res = await api.uploadAiSeriesChapterBatch(activeSeries.id, chNum, sorted)
      setActiveSeries(res.series)
      setSeriesList((prev) => prev.map((x) => (x.id === res.series.id ? res.series : x)))
      setImageEngine('flow_local')
      if (sorted.some((f) => /\.(mp4|mov|webm|mkv)$/i.test(f.name || '')) && res.series?.script_format === 'antes_hoje_host') {
        setUseClipAudio(true)
        setTransitionMode('hard_cut')
      }
      notify(`${res.imported} cena(s) da Parte ${chNum} importadas em lote! Agora clique em Renderizar Parte ${chNum}.`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setUploadingSceneKey(null)
    }
  }

  const handleImportFromDownloads = async (chNum, kind = 'all') => {
    if (!activeSeries) return
    const key = `dl_${chNum}_${kind}`
    setUploadingSceneKey(key)
    try {
      const res = await api.importChapterFromDownloads(activeSeries.id, chNum, { kind })
      setActiveSeries(res.series)
      setSeriesList((prev) => prev.map((x) => (x.id === res.series.id ? res.series : x)))
      setImageEngine('flow_local')
      if (kind === 'video' && res.series?.script_format === 'antes_hoje_host') {
        setUseClipAudio(true)
        setTransitionMode('hard_cut')
      }
      notify(
        `${res.imported} arquivo(s) puxados da pasta Downloads para a Parte ${chNum}! (${(res.files || []).slice(0, 3).join(', ')})`
      )
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setUploadingSceneKey(null)
    }
  }

  useEffect(() => {
    if (!sceneWatcher?.seriesId) return
    let stopped = false
    const tick = async () => {
      try {
        const res = await api.captureChapterNewDownload(
          sceneWatcher.seriesId,
          sceneWatcher.chapterNumber,
          {
            since_ts: sceneWatcher.sinceTs,
            ignore_files: sceneWatcher.ignoreFiles,
            scene_number: sceneWatcher.sceneNumber,
          }
        )
        if (!stopped && res?.captured && res?.series) {
          setActiveSeries(res.series)
          setSeriesList((prev) => prev.map((x) => (x.id === res.series.id ? res.series : x)))
          setImageEngine('flow_local')
          if (res.kind === 'video' && res.series?.script_format === 'antes_hoje_host') {
            setUseClipAudio(true)
            setTransitionMode('hard_cut')
          }
          setSceneWatcher(null)
          notify(
            `🎉 Cena ${res.scene_number} capturada automaticamente do ${sceneWatcher.providerLabel} (${res.filename})!`
          )
        }
      } catch {
        // continua aguardando download
      }
    }
    const id = setInterval(tick, 1800)
    return () => {
      stopped = true
      clearInterval(id)
    }
  }, [sceneWatcher])

  const buildVeoFlowPromptForScene = (sc) => {
    if (!activeSeries) return ''
    if (sc?.veo_flow_prompt && sc.veo_flow_prompt.trim()) {
      return sc.veo_flow_prompt.trim()
    }
    const bible = (activeSeries.character_bible || '').trim()
    const narr = (sc?.narration || '').trim().replace(/"/g, "'")
    if (activeSeries.script_format === 'antes_hoje_host' || activeSeries.visual_style === 'retro_vlog_golden') {
      const speech =
        sc?.shot_role === 'broll'
          ? `Off-screen warm nostalgic young Brazilian male voiceover speaking naturally in authentic Brazilian Portuguese: "${narr}".`
          : `The presenter looks directly into the camera and speaks warmly in authentic Brazilian Portuguese (natural lip-sync, conversational nostalgic tone): "${narr}".`
      return `Vertical 9:16 hyper-realistic live-action video in Brazil (4-second shot). Keep the EXACT same presenter from the reference image (${bible}). ${sc.image_prompt}. ${speech} Warm late-afternoon golden-hour lighting, subtle ambient sound, strictly no on-screen subtitles, no text, no watermark.`
    }
    return `${sc.image_prompt}. Consistent character & setting: ${bible}. Vertical 9:16 cinematic shot, high detail, strictly no text, no watermark.`
  }

  const copyHostAnchorPrompt = async (openTool = null) => {
    if (!activeSeries?.host_anchor_prompt) return
    try {
      await navigator.clipboard.writeText(activeSeries.host_anchor_prompt)
    } catch {
      // ignora erro de clipboard
    }
    if (openTool === 'gemini') {
      window.open('https://gemini.google.com/app', '_blank', 'noopener,noreferrer')
      notify('Prompt da Foto-Âncora copiado e Gemini aberto! Gere a foto do apresentador e anexe no Google Flow → Ingredients.')
    } else if (openTool === 'flow') {
      window.open('https://labs.google/fx/tools/flow', '_blank', 'noopener,noreferrer')
      notify('Prompt da Foto-Âncora copiado e Google Flow aberto! Gere/suba a foto do apresentador em Ingredients (Elementos).')
    } else {
      notify('Prompt da Foto-Âncora do apresentador copiado! Use para fixar o rosto no Google Flow → Ingredients.')
    }
  }

  const buildPhaiPromptForScene = (sc) => {
    if (!activeSeries) return ''
    const bible = (activeSeries.character_bible || '').trim()
    const cleanVis = String(sc?.image_prompt || '')
      .replace(/,?\s*\b(?:strictly\s+)?no\s+(?:on-screen\s+)?(?:text|subtitles|captions|watermark|watermarks|overlays)\b\.?/gi, '')
      .replace(/\s+/g, ' ')
      .trim()
    const narr = String(sc?.narration || '').trim().replace(/"/g, "'")
    const parts = [cleanVis]
    if (bible && !cleanVis.toLowerCase().includes(bible.slice(0, 35).toLowerCase())) {
      parts.push(`Main subject and setting: ${bible.slice(0, 160)}`)
    }
    if (useClipAudio && narr) {
      parts.push(`Clear synchronized speech in natural Brazilian Portuguese: "${narr}", with subtle realistic ambient sound matching the scene`)
    } else {
      parts.push('Smooth continuous cinematic camera motion with realistic ambient stereo sound matching the scene')
    }
    return parts.filter(Boolean).join('. ') + '.'
  }

  const launchSceneWebAi = async (ch, sc, provider) => {
    if (!activeSeries) return
    const bible = (activeSeries.character_bible || '').trim()
    const isVideoTool = ['flow', 'phai', 'dreamina', 'pixverse', 'kling'].includes(provider)
    const isVlog = activeSeries.script_format === 'antes_hoje_host' || Boolean(sc.veo_flow_prompt)
    const stillPrompt = `${sc.image_prompt}. Consistent character & setting: ${bible}. Vertical 9:16 cinematic shot, high detail, strictly no text, no watermark.`
    const basePrompt =
      provider === 'phai'
        ? buildPhaiPromptForScene(sc)
        : isVideoTool && isVlog
        ? buildVeoFlowPromptForScene(sc)
        : stillPrompt
    const chatPrompt =
      provider === 'chatgpt'
        ? `Gere uma imagem vertical 9:16 cinematográfica (sem texto e sem marca d'água): ${stillPrompt}`
        : basePrompt

    try {
      await navigator.clipboard.writeText(chatPrompt)
    } catch {
      // ignora erro de clipboard
    }

    let snap = { server_ts: Date.now() / 1000, files: [] }
    try {
      snap = await api.snapshotDownloads()
    } catch {
      // fallback
    }

    const cfg = {
      chatgpt: { label: 'ChatGPT', url: `https://chatgpt.com/?q=${encodeURIComponent(chatPrompt)}` },
      gemini: { label: 'Gemini / Nano Banana PRO', url: 'https://gemini.google.com/app' },
      flow: { label: 'Google Flow PRO', url: 'https://labs.google/fx/tools/flow' },
      phai: { label: 'Phai-M1 (Console Web Grátis)', url: 'https://phai.phanthy.com/console' },
      dreamina: { label: 'Dreamina (Grátis/dia)', url: 'https://dreamina.capcut.com/' },
      pixverse: { label: 'PixVerse (Grátis/dia)', url: 'https://app.pixverse.ai/' },
      kling: { label: 'Kling AI (Grátis/dia)', url: 'https://app.klingai.com/' },
    }[provider]

    setSceneWatcher({
      seriesId: activeSeries.id,
      chapterNumber: ch.chapter_number,
      sceneNumber: sc.scene_number,
      providerLabel: cfg.label,
      sinceTs: snap.server_ts,
      ignoreFiles: snap.files || [],
    })
    window.open(cfg.url, '_blank', 'noopener,noreferrer')
    notify(
      provider === 'chatgpt'
        ? `ChatGPT aberto com o prompt da Cena ${sc.scene_number}! Clique em Baixar na imagem e eu anexo na Cena ${sc.scene_number} automaticamente.`
        : provider === 'phai'
        ? `🌊 Prompt otimizado Phai-M1 (LTX-2.5 + áudio) da Cena ${sc.scene_number} copiado! Cole no console da Phai-M1 em 9:16 e clique em baixar — capturo automaticamente!`
        : provider === 'flow' && isVlog
        ? `🎬 Prompt Veo 3 com fala PT-BR Lip-Sync da Cena ${sc.scene_number} copiado! Cole no Google Flow (com a Foto-Âncora em Ingredients) e baixe o MP4 — capturo automaticamente!`
        : `Prompt da Cena ${sc.scene_number} copiado e ${cfg.label} aberto! Cole (Ctrl+V) e baixe o clipe/foto — capturo automaticamente!`
    )
  }

  const copySingleScenePrompt = (ch, sc) => {
    if (!activeSeries) return
    const txt = buildVeoFlowPromptForScene(sc)
    navigator.clipboard.writeText(txt)
    notify(
      activeSeries.script_format === 'antes_hoje_host'
        ? `Prompt Veo 3 (Lip-Sync PT-BR) da Cena ${sc.scene_number} copiado! Cole direto no Google Flow.`
        : `Prompt da Cena ${sc.scene_number} (Parte ${ch.chapter_number}) copiado! Cole no Google Flow ou Gemini PRO.`
    )
  }

  const copyFlowPromptsForChapter = (ch) => {
    if (!activeSeries) return
    const bible = activeSeries.character_bible || ''
    const isVlog = activeSeries.script_format === 'antes_hoje_host'
    const headerLines = [
      `=== SÉRIE: ${activeSeries.series_title} — PARTE ${ch.chapter_number}: ${ch.title} ===`,
      `PERSONAGEM FIXO: ${bible}`,
    ]
    if (activeSeries.host_anchor_prompt) {
      headerLines.push(
        '',
        '=== PASSO 0 · FOTO-ÂNCORA DO APRESENTADOR (gere 1 foto e anexe no Google Flow → Ingredients/Elementos) ===',
        activeSeries.host_anchor_prompt,
        ''
      )
    } else {
      headerLines.push('')
    }
    const sceneLines = (ch.scenes || []).map((sc) => {
      const eraTag = sc.era ? ` · ${sc.era.toUpperCase()}` : ''
      const roleTag = sc.shot_role ? ` · ${sc.shot_role === 'host' ? 'Apresentador Lip-Sync' : 'B-Roll / Off'}` : ''
      const promptTxt = isVlog
        ? buildVeoFlowPromptForScene(sc)
        : `${bible}. ${sc.image_prompt}. Vertical 9:16 cinematic shot, consistent character face and outfit, no text, no watermark.`
      return (
        `[CENA ${sc.scene_number}${eraTag}${roleTag} · 9:16 Vertical]\n` +
        `PROMPT GOOGLE FLOW / VEO 3:\n${promptTxt}\n` +
        `FALA PT-BR: "${sc.narration}"\n`
      )
    })
    navigator.clipboard.writeText([...headerLines, ...sceneLines].join('\n'))
    notify(
      isVlog
        ? `🎬 Todos os ${ch.scenes?.length || 0} prompts Veo 3 Lip-Sync + Foto-Âncora copiados! Cole no Google Flow.`
        : `Prompts consistentes da Parte ${ch.chapter_number} copiados para colar no Google Flow!`
    )
  }

  const updateChapterField = (chIdx, field, val) => {
    setActiveSeries((prev) => {
      if (!prev) return prev
      const nextChs = prev.chapters.map((c, i) => (i === chIdx ? { ...c, [field]: val } : c))
      return { ...prev, chapters: nextChs }
    })
  }

  const updateSceneField = (chIdx, scIdx, field, val) => {
    setActiveSeries((prev) => {
      if (!prev) return prev
      const nextChs = prev.chapters.map((c, i) => {
        if (i !== chIdx) return c
        const nextScs = c.scenes.map((s, j) => {
          if (j !== scIdx) return s
          const updated = { ...s, [field]: val }
          if (field === 'narration' && s.veo_flow_prompt && s.narration) {
            const oldQ = `"${String(s.narration).trim().replace(/"/g, "'")}"`
            const newQ = `"${String(val || '').trim().replace(/"/g, "'")}"`
            if (s.veo_flow_prompt.includes(oldQ)) {
              updated.veo_flow_prompt = s.veo_flow_prompt.replace(oldQ, newQ)
            }
          }
          return updated
        })
        return { ...c, scenes: nextScs }
      })
      return { ...prev, chapters: nextChs }
    })
  }

  const mergeChapterIntoSingleScene = (chIdx) => {
    setActiveSeries((prev) => {
      if (!prev) return prev
      const nextChs = prev.chapters.map((c, i) => {
        if (i !== chIdx) return c
        const scs = c.scenes || []
        if (scs.length <= 1) return c
        const combinedNarration = scs
          .map((s) => String(s.narration || '').trim())
          .filter(Boolean)
          .join(' ')
        const first = scs[0]
        return {
          ...c,
          scenes: [
            {
              ...first,
              scene_number: 1,
              narration: combinedNarration,
              era: undefined,
            },
          ],
        }
      })
      return {
        ...prev,
        script_format: nextChs.length === 1 ? 'single_shot' : prev.script_format,
        chapters: nextChs,
      }
    })
    setShowBadge(false)
    setTransitionMode('hard_cut')
    notify('Cenas unificadas em 1 único vídeo contínuo (1 cena)! Clique em Salvar ou Renderizar.')
  }

  const addSceneToChapter = (chIdx) => {
    setActiveSeries((prev) => {
      if (!prev) return prev
      const nextChs = prev.chapters.map((c, i) => {
        if (i !== chIdx) return c
        const scs = c.scenes || []
        const nextNum = scs.length + 1
        const last = scs[scs.length - 1]
        return {
          ...c,
          scenes: [
            ...scs,
            {
              scene_number: nextNum,
              narration: '',
              image_prompt: last?.image_prompt || '',
              motion: ['zoom_in', 'pan_right', 'zoom_out', 'pan_left'][(nextNum - 1) % 4],
            },
          ],
        }
      })
      return { ...prev, chapters: nextChs }
    })
  }

  const removeSceneFromChapter = (chIdx, scIdx) => {
    setActiveSeries((prev) => {
      if (!prev) return prev
      const nextChs = prev.chapters.map((c, i) => {
        if (i !== chIdx) return c
        const scs = c.scenes || []
        if (scs.length <= 1) return c
        const filtered = scs
          .filter((_, j) => j !== scIdx)
          .map((s, idx) => ({ ...s, scene_number: idx + 1 }))
        return { ...c, scenes: filtered }
      })
      return { ...prev, chapters: nextChs }
    })
  }

  const currentGenreObj = (presets.genres || []).find((g) => g.id === genre)
  const retroCategories = presets.retro_categories || [
    { id: 'all', label: 'Tudo Retrô & Vintage' },
    { id: 'antes_hoje', label: 'Antes × Hoje (Apresentador em Cena · Viral)' },
    { id: 'costumes', label: 'Costumes & Vida em Casa' },
    { id: 'tecnologias', label: 'Tecnologias & Aparelhos' },
    { id: 'habitos', label: 'Hábitos, Escola & Rua' },
    { id: 'roupas', label: 'Roupas, Moda & Cabelos' },
    { id: 'musicas', label: 'Músicas, Vinil, K7 & Rádio' },
    { id: 'carros_ruas', label: 'Carros Clássicos & Ruas' },
    { id: 'comidas', label: 'Doces, Comidas & Cozinha' },
    { id: 'tv_cultura', label: 'TV, Novelas & Desenhos' },
  ]
  const retroDecades = presets.retro_decades || [
    { id: 'all', label: 'Todas as Épocas (Anos 50 a 2000)' },
    { id: 'vintage_50_70', label: 'Vintage Clássico (Anos 50, 60 & 70)' },
    { id: '80s', label: 'Anos 80' },
    { id: '90s', label: 'Anos 90' },
    { id: '2000s', label: 'Anos 2000 (Y2K)' },
  ]
  const readyForGenre = (presets.ready_prompts || []).filter((rp) => {
    if (genre === 'custom') return true
    if (rp.genre !== genre) return false
    if (genre === 'nostalgia_retro') {
      if (retroCategory !== 'all' && rp.retro_category && rp.retro_category !== retroCategory) return false
      if (retroDecade !== 'all' && rp.decade && rp.decade !== retroDecade) return false
    }
    return true
  })
  const displayedReadyPrompts =
    readyForGenre.length > 0
      ? readyForGenre
      : (presets.ready_prompts || []).filter((rp) => rp.genre === genre).slice(0, 6) ||
        (presets.ready_prompts || []).slice(0, 4)

  return (
    <div className="space-y-5">
      <PageGuideBanner
        storageKey="ai_series"
        accent="fuchsia"
        title="Crie novelas e séries virais 100% originais em capítulos (Parte 1, 2, 3...)"
        subtitle="Voz IA neural grátis + trilha livre do nicho + legendas sincronizadas"
        steps={[
          {
            title: 'Escolha um Prompt Pré-Pronto',
            desc: 'Selecione Novela, Retrô Brasil 80/90/2000, Suspense ou Fé e clique em Só Gerar Roteiro ou Piloto Automático.',
          },
          {
            title: 'Escolha como Gerar as Cenas',
            desc: 'Use um motor grátis (Cloudflare/HuggingFace FLUX ou Pexels Vídeos) OU clique em 🟢 ChatGPT / 🍌 Gemini / 🎬 Flow em cada cena com captura automática!',
          },
          {
            title: 'Renderize & Agende a Série',
            desc: 'Cada capítulo ganha movimento suave de câmera, transições, música do tema e selo PARTE X — pronto na Biblioteca.',
          },
        ]}
        tip="Quer usar seu Google Flow / Gemini PRO ou ChatGPT sem gastar API paga? Gere o roteiro primeiro e clique nos botões 🟢 ChatGPT / 🍌 Gemini / 🎬 Flow dentro das cenas!"
      />
      {/* Aviso claro se o uvicorn ainda não foi reiniciado */}
      {backendNeedsRestart && (
        <div className="rounded-2xl bg-red-950/50 border border-red-600/60 p-4 flex items-center gap-3 text-xs text-red-100">
          <AlertTriangle className="w-5 h-5 text-red-400 shrink-0" />
          <div>
            <strong>Atenção: reinicie o servidor local!</strong> O navegador carregou a interface nova, mas a janela preta do{' '}
            <code className="px-1.5 py-0.5 rounded bg-black/50">Iniciar_ClipForge.bat</code> ainda está na versão antiga (por isso deu <em>Method Not Allowed</em>). Feche a janela preta, abra o <strong>Iniciar_ClipForge.bat</strong> novamente e aperte <strong>F5</strong>!
          </div>
        </div>
      )}

      {/* Barra de progresso em tempo real da renderização da série */}
      {renderStatus && (renderStatus.running || renderStatus.percent === 100 || renderStatus.error) && (
        <div
          className={`rounded-2xl border p-4 space-y-2.5 ${
            renderStatus.error
              ? 'bg-red-950/35 border-red-700/50'
              : renderStatus.running
              ? 'bg-violet-950/35 border-violet-500/40'
              : 'bg-emerald-950/35 border-emerald-600/40'
          }`}
        >
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex items-center gap-2 font-semibold text-zinc-100">
              {renderStatus.running ? (
                <Loader2 className="w-4 h-4 animate-spin text-violet-400" />
              ) : renderStatus.error ? (
                <Clapperboard className="w-4 h-4 text-red-400" />
              ) : (
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              )}
              <span>
                {renderStatus.running
                  ? `Renderizando Série IA — ${renderStatus.percent || 0}%`
                  : renderStatus.error
                  ? 'Erro na renderização'
                  : 'Série IA Renderizada com Sucesso!'}
              </span>
            </div>
            {!renderStatus.running && renderStatus.rendered_clip_ids?.length > 0 && onGoGallery && (
              <button
                type="button"
                onClick={onGoGallery}
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer"
              >
                <Film className="w-3.5 h-3.5" />
                Abrir na Biblioteca ({renderStatus.rendered_clip_ids.length})
              </button>
            )}
          </div>
          <div className="h-2 rounded-full bg-zinc-900 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-violet-500 to-fuchsia-500 transition-all duration-300"
              style={{ width: `${renderStatus.percent || 0}%` }}
            />
          </div>
          <div className="text-[11px] font-mono text-zinc-300">{renderStatus.message}</div>
          {Array.isArray(renderStatus.warnings) && renderStatus.warnings.length > 0 && (
            <div className="rounded-xl bg-amber-950/50 border border-amber-600/50 px-3 py-2 space-y-1 text-[11px] text-amber-200">
              <div className="font-semibold flex items-center gap-1.5">
                <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                Avisos do Motor Visual:
              </div>
              {renderStatus.warnings.map((w, idx) => (
                <div key={idx} className="leading-snug">• {w}</div>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* Coluna Esquerda: Criar Novo Roteiro de Série + Prompts Pré-Prontos + Séries Salvas */}
        <div className="xl:col-span-5 space-y-5">
          <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-base font-semibold flex items-center gap-2">
                <Wand2 className="w-4 h-4 text-violet-400" />
                1. Criar Roteiro ou Vídeo Único IA
              </h2>
              <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-emerald-950/70 border border-emerald-600/50 text-emerald-300">
                100% Original
              </span>
            </div>

            {/* Seletor de Formato: Vídeo Único (1 cena) vs Série em Cenas vs Vlog Antes × Hoje */}
            <div className="space-y-1.5">
              <label className="block text-xs text-zinc-400">Formato de Produção</label>
              <div className="grid grid-cols-3 gap-1.5">
                <button
                  type="button"
                  onClick={() => selectProductionFormat('single_shot')}
                  className={`px-2 py-2 rounded-xl text-[11px] font-bold border cursor-pointer transition-all text-center ${
                    scriptFormat === 'single_shot'
                      ? 'bg-[#FF5A36]/20 border-[#FF5A36] text-white shadow-sm'
                      : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  🎬 Vídeo Único
                  <div className="text-[9px] font-normal opacity-80 mt-0.5">1 cena · sem cortes</div>
                </button>
                <button
                  type="button"
                  onClick={() => selectProductionFormat('standard')}
                  className={`px-2 py-2 rounded-xl text-[11px] font-bold border cursor-pointer transition-all text-center ${
                    scriptFormat === 'standard'
                      ? 'bg-violet-600/20 border-violet-500 text-white shadow-sm'
                      : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  🎞️ Série / Cenas
                  <div className="text-[9px] font-normal opacity-80 mt-0.5">Partes 1, 2, 3...</div>
                </button>
                <button
                  type="button"
                  onClick={() => selectProductionFormat('antes_hoje_host')}
                  className={`px-2 py-2 rounded-xl text-[11px] font-bold border cursor-pointer transition-all text-center ${
                    scriptFormat === 'antes_hoje_host'
                      ? 'bg-amber-500/20 border-amber-500 text-amber-100 shadow-sm'
                      : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  🔥 Antes × Hoje
                  <div className="text-[9px] font-normal opacity-80 mt-0.5">13 cenas · Veo 3</div>
                </button>
              </div>
            </div>

            {/* Gêneros que convertem */}
            <div className="space-y-1.5">
              <label className="block text-xs text-zinc-400">Estilo / Gênero de Alta Conversão</label>
              <div className="flex flex-wrap gap-1.5">
                {(presets.genres || []).map((g) => (
                  <button
                    key={g.id}
                    type="button"
                    onClick={() => {
                      setGenre(g.id)
                      setSuggestedIdeas([])
                      if (g.id === 'nostalgia_retro') {
                        if (scriptFormat !== 'antes_hoje_host') {
                          setVisualStyle(scriptFormat === 'single_shot' ? 'retro_vlog_golden' : 'vhs_90s')
                          setCtaMode('comment_debate')
                        }
                      } else if (scriptFormat === 'antes_hoje_host') {
                        setScriptFormat('standard')
                      }
                    }}
                    className={`px-2.5 py-1.5 rounded-xl text-xs font-semibold border cursor-pointer transition-all ${
                      genre === g.id
                        ? 'bg-violet-600/20 border-violet-500 text-white'
                        : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                    }`}
                  >
                    {g.label}
                  </button>
                ))}
              </div>
              {currentGenreObj?.desc && (
                <p className="text-[11px] text-zinc-500">{currentGenreObj.desc}</p>
              )}
            </div>

            {/* Sorteador Retrô & Vintage Aleatório (1 Clique — Costumes, Tecnologias, Roupas, Músicas, Aparelhos...) */}
            <div className="rounded-xl bg-gradient-to-br from-amber-950/35 via-fuchsia-950/25 to-zinc-950 border border-amber-500/35 p-3.5 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-xs font-bold text-amber-200 flex items-center gap-1.5">
                  <Dices className="w-4 h-4 text-amber-400" />
                  Gerador Aleatório Retrô & Vintage (Anos 50 a 2000)
                </div>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-200 font-semibold">
                  Costumes · Roupas · Músicas · Aparelhos
                </span>
              </div>

              {/* Atalho 1-Clique: Formato Viral Vlog Antes × Hoje (Apresentador em Cena · Veo 3 / Flow) */}
              <button
                type="button"
                onClick={activateRetroAntesHojeMode}
                className={`w-full text-left p-2.5 rounded-xl border transition-all cursor-pointer flex items-center justify-between gap-2 ${
                  scriptFormat === 'antes_hoje_host'
                    ? 'bg-[#FF5A36]/20 border-[#FF5A36] text-white shadow-sm'
                    : 'bg-zinc-950/85 hover:bg-zinc-900 border-amber-500/40 text-amber-100'
                }`}
              >
                <div className="min-w-0">
                  <div className="text-xs font-bold flex items-center gap-1.5">
                    🎬 Formato Viral: Antes × Hoje (Apresentador em Cena · Estilo Veo 3)
                  </div>
                  <div className="text-[10px] text-zinc-300 mt-0.5 leading-snug">
                    Gera <strong>13 cenas rápidas de 4s</strong> + <strong>Foto-Âncora</strong> (Google Flow Ingredients) + <strong>prompts com fala PT-BR Lip-Sync</strong> e cortes secos!
                  </div>
                </div>
                <span className="shrink-0 text-[10px] font-bold px-2 py-1 rounded-lg bg-[#FF5A36] text-white">
                  {scriptFormat === 'antes_hoje_host' ? 'Ativo ✓' : 'Ativar'}
                </span>
              </button>

              {/* Filtros de Tema & Década */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <select
                  value={retroCategory}
                  onChange={(e) => {
                    setRetroCategory(e.target.value)
                    setGenre('nostalgia_retro')
                  }}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-[11px] text-zinc-200"
                  title="Filtrar categoria retrô/vintage"
                >
                  {retroCategories.map((c) => (
                    <option key={c.id} value={c.id}>
                      Tema: {c.label}
                    </option>
                  ))}
                </select>
                <select
                  value={retroDecade}
                  onChange={(e) => {
                    setRetroDecade(e.target.value)
                    setGenre('nostalgia_retro')
                  }}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-[11px] text-zinc-200"
                  title="Filtrar década / estilo visual"
                >
                  {retroDecades.map((d) => (
                    <option key={d.id} value={d.id}>
                      Época: {d.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  disabled={rollingRetro || generatingScript}
                  onClick={() => handleRollRandomRetro({ useAi: false, autoCreateScript: false })}
                  className="flex-1 min-w-[130px] inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/50 text-amber-100 text-[11px] font-bold cursor-pointer disabled:opacity-40"
                >
                  {rollingRetro ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Shuffle className="w-3.5 h-3.5" />}
                  Sortear Pronto
                </button>
                <button
                  type="button"
                  disabled={rollingRetro || generatingScript}
                  onClick={() => handleRollRandomRetro({ useAi: true, autoCreateScript: false })}
                  className="flex-1 min-w-[135px] inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-fuchsia-600/25 hover:bg-fuchsia-600/35 border border-fuchsia-500/50 text-fuchsia-100 text-[11px] font-bold cursor-pointer disabled:opacity-40"
                >
                  {rollingRetro ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                  Inventar Inédito (IA)
                </button>
                <button
                  type="button"
                  disabled={rollingRetro || generatingScript}
                  onClick={() => handleRollRandomRetro({ useAi: false, autoCreateScript: true, autoRenderAll: false })}
                  className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-gradient-to-r from-amber-600 to-fuchsia-600 hover:from-amber-500 hover:to-fuchsia-500 text-white text-xs font-bold cursor-pointer disabled:opacity-40 shadow"
                >
                  {generatingScript || rollingRetro ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Rocket className="w-3.5 h-3.5" />
                  )}
                  Sortear Tema Retrô & Já Criar Roteiro Completo!
                </button>
              </div>
            </div>

            {/* Prompts Pré-Prontos de 1 Clique */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <div className="text-xs font-semibold text-amber-300 flex items-center gap-1.5">
                  <Zap className="w-3.5 h-3.5" />
                  Prompts Pré-Prontos ({displayedReadyPrompts.length}) — clique para preencher!
                </div>
              </div>
              <div className="grid grid-cols-1 gap-1.5 max-h-56 overflow-y-auto pr-1">
                {displayedReadyPrompts.map((tpl) => {
                  const decadeTag =
                    tpl.decade === 'vintage_50_70'
                      ? 'Vintage 50–70'
                      : tpl.decade === '80s'
                      ? 'Anos 80'
                      : tpl.decade === '90s'
                      ? 'Anos 90'
                      : tpl.decade === '2000s'
                      ? 'Anos 2000'
                      : null
                  return (
                    <button
                      key={tpl.id}
                      type="button"
                      onClick={() => applyReadyPrompt(tpl)}
                      className="text-left p-2.5 rounded-xl bg-zinc-950 hover:bg-violet-950/35 border border-zinc-800 hover:border-violet-500/50 transition-all cursor-pointer"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-zinc-100">{tpl.title}</span>
                        <div className="flex items-center gap-1 shrink-0">
                          {tpl.script_format === 'antes_hoje_host' && (
                            <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#FF5A36]/20 border border-[#FF5A36]/40 text-[#FF9B82] font-bold">
                              Veo 3 · 13 cenas
                            </span>
                          )}
                          {decadeTag && (
                            <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300 font-semibold">
                              {decadeTag}
                            </span>
                          )}
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-violet-500/15 text-violet-300">
                            {tpl.chapters === 1 ? '1 vídeo' : `${tpl.chapters} partes`}
                          </span>
                        </div>
                      </div>
                      <p className="text-[11px] text-zinc-400 line-clamp-2 mt-0.5">{tpl.premise}</p>
                    </button>
                  )
                })}
              </div>
            </div>

            {/* Premissa + Sugestões IA */}
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                <label className="text-xs text-zinc-400">Premissa / Prompt da História</label>
                <button
                  type="button"
                  onClick={handleSuggestIdeas}
                  disabled={suggesting}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/40 text-amber-200 text-[11px] font-semibold cursor-pointer"
                >
                  {suggesting ? <Loader2 className="w-3 h-3 animate-spin" /> : <Sparkles className="w-3 h-3" />}
                  Sugerir Novas Ideias IA
                </button>
              </div>
              <textarea
                rows={3}
                value={premise}
                onChange={(e) => setPremise(e.target.value)}
                placeholder="Clique num Prompt Pré-Pronto acima ou escreva sua própria ideia de novela/série..."
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-xs text-zinc-100 focus:outline-none focus:border-violet-500"
              />
              {suggestedIdeas.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-[11px] text-amber-300 font-semibold">Ideias geradas agora (clique para usar):</div>
                  {suggestedIdeas.map((idea, i) => (
                    <button
                      key={i}
                      type="button"
                      onClick={() => setPremise(idea)}
                      className="w-full text-left p-2 rounded-xl bg-amber-950/25 hover:bg-amber-950/45 border border-amber-700/40 text-[11px] text-zinc-200 cursor-pointer"
                    >
                      {idea}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Capítulos, Idioma, Duração */}
            <div className="grid grid-cols-3 gap-2.5">
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">
                  {scriptFormat === 'single_shot' ? 'Estrutura' : 'Capítulos (Série)'}
                </label>
                {scriptFormat === 'single_shot' ? (
                  <div className="w-full bg-[#FF5A36]/15 border border-[#FF5A36]/45 rounded-xl px-2.5 py-2 text-xs font-bold text-[#FFB19C] text-center">
                    1 vídeo · 1 cena
                  </div>
                ) : (
                  <select
                    value={numChapters}
                    onChange={(e) => setNumChapters(Number(e.target.value))}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs font-semibold"
                  >
                    {[1, 2, 3, 4, 5, 6, 8, 10].map((n) => (
                      <option key={n} value={n}>
                        {n === 1 ? '1 vídeo único' : `${n} capítulos`}
                      </option>
                    ))}
                  </select>
                )}
              </div>
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Idioma</label>
                <select
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs"
                >
                  <option value="pt">Português BR</option>
                  <option value="en">Inglês (Gringa)</option>
                  <option value="es">Espanhol</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">
                  {scriptFormat === 'single_shot' ? 'Duração do vídeo' : 'Duração/cap.'}
                </label>
                <select
                  value={targetDuration}
                  onChange={(e) => setTargetDuration(Number(e.target.value))}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs"
                >
                  {scriptFormat === 'single_shot' ? (
                    <>
                      <option value={8}>~8s (1 clipe Veo 3 / Flow)</option>
                      <option value={15}>~15s (1 cena · Reels curto)</option>
                      <option value={25}>~25s (1 cena contínua)</option>
                      <option value={35}>~35s (1 cena)</option>
                      <option value={45}>~45s (1 cena longa)</option>
                    </>
                  ) : (
                    <>
                      <option value={20}>~20s (3 cenas · Meme Rápido)</option>
                      <option value={25}>~25s (3 cenas · Humor Curto)</option>
                      <option value={30}>~30s (4 cenas)</option>
                      <option value={45}>~45s (5 cenas · ou 11 no Vlog)</option>
                      <option value={55}>~55s (13 cenas × 4s · Vlog Antes × Hoje)</option>
                      <option value={60}>~60s (6 cenas · ou 13 no Vlog)</option>
                    </>
                  )}
                </select>
              </div>
            </div>

            {/* Estilo Visual & CTA de Conversão */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Estilo Visual das Cenas</label>
                <select
                  value={visualStyle}
                  onChange={(e) => setVisualStyle(e.target.value)}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs"
                >
                  {(presets.visual_styles || []).map((st) => (
                    <option key={st.id} value={st.id}>
                      {st.label}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Fechamento / Conversão (CTA)</label>
                <select
                  value={ctaMode}
                  onChange={(e) => setCtaMode(e.target.value)}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs"
                >
                  {(presets.cta_modes || []).map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <input
              type="text"
              value={extraInstructions}
              onChange={(e) => setExtraInstructions(e.target.value)}
              placeholder="Instrução extra opcional (ex.: mencionar meu produto no fim, tom dramático...)"
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
            />

            {/* Botões: Só Roteiro vs Piloto Automático 1-Clique */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => handleGenerateScript(false)}
                disabled={generatingScript || renderStatus?.running}
                className="inline-flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl bg-zinc-800 hover:bg-zinc-700 disabled:opacity-40 text-zinc-100 text-xs font-semibold cursor-pointer"
              >
                {generatingScript ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4 text-violet-400" />}
                Só Gerar Roteiro
              </button>
              <button
                type="button"
                onClick={() => handleGenerateScript(true)}
                disabled={generatingScript || renderStatus?.running}
                className="inline-flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 disabled:opacity-40 text-white text-xs font-semibold cursor-pointer shadow-lg shadow-violet-600/20"
              >
                {generatingScript ? <Loader2 className="w-4 h-4 animate-spin" /> : <Rocket className="w-4 h-4" />}
                {scriptFormat === 'single_shot'
                  ? 'Piloto Automático (1 vídeo único)'
                  : numChapters === 1
                  ? 'Piloto Automático (1 vídeo)'
                  : `Piloto Automático (${numChapters} cap.)`}
              </button>
            </div>
          </div>

          {/* Lista de Séries Salvas */}
          <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-4 space-y-3">
            <h3 className="text-xs font-semibold text-zinc-300 flex items-center gap-2">
              <BookOpen className="w-4 h-4 text-violet-400" />
              Minhas Séries & Novelas Salvas ({seriesList.length})
            </h3>
            {seriesList.length === 0 ? (
              <p className="text-xs text-zinc-500 py-3 text-center">
                Nenhuma série criada ainda. Escolha um prompt pré-pronto acima e teste!
              </p>
            ) : (
              <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
                {seriesList.map((s) => {
                  const isAct = activeSeries?.id === s.id
                  const renderedCount = (s.chapters || []).filter((c) => c.rendered_clip_id).length
                  return (
                    <div
                      key={s.id}
                      onClick={() => {
                        setActiveSeries(s)
                        syncRenderDefaultsForSeries(s)
                        setExpandedCh(1)
                      }}
                      className={`p-3 rounded-xl border flex items-center justify-between gap-2 cursor-pointer ${
                        isAct
                          ? 'bg-violet-600/20 border-violet-500'
                          : 'bg-zinc-950/70 border-zinc-800 hover:border-zinc-700'
                      }`}
                    >
                      <div className="min-w-0">
                        <div className="text-xs font-semibold text-zinc-100 truncate">{s.series_title}</div>
                        <div className="text-[11px] text-zinc-400">
                          {s.chapters?.length || 0} cap. · {renderedCount} pronto(s) · {s.language?.toUpperCase()}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation()
                          handleDeleteSeries(s.id)
                        }}
                        className="p-1.5 rounded-lg bg-red-950/50 hover:bg-red-900/60 text-red-300 cursor-pointer shrink-0"
                        title="Excluir série"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        </div>

        {/* Coluna Direita: Editor da Série + Produção 9:16 em Lote + Integração Google Flow */}
        <div className="xl:col-span-7 space-y-5">
          {!activeSeries ? (
            <div className="rounded-2xl bg-zinc-900/60 border border-zinc-800 py-16 px-6 text-center space-y-3">
              <Clapperboard className="w-10 h-10 text-violet-500/60 mx-auto" />
              <p className="text-sm font-semibold text-zinc-200">
                Crie sua primeira mini-novela ou série viral em 1 clique
              </p>
              <p className="text-xs text-zinc-400 max-w-lg mx-auto leading-relaxed">
                Clique num <strong>Prompt Pré-Pronto</strong> à esquerda e aperte{' '}
                <strong className="text-violet-300">Piloto Automático</strong> para gerar todos os capítulos em 9:16 — ou gere o roteiro para usar seus próprios clipes do{' '}
                <strong className="text-sky-300">Google Flow / Veo / fal.ai</strong> mantendo os mesmos personagens!
              </p>
            </div>
          ) : (
            <>
              {/* Cabeçalho + Painel de Produção 9:16 */}
              <div className="rounded-2xl bg-zinc-900/80 border border-violet-500/30 p-5 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="flex-1 min-w-[200px] space-y-1.5">
                    <label className="text-[11px] text-zinc-400">Título da Série</label>
                    <input
                      type="text"
                      value={activeSeries.series_title || ''}
                      onChange={(e) =>
                        setActiveSeries({ ...activeSeries, series_title: e.target.value })
                      }
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm font-semibold text-white"
                    />
                  </div>
                  <button
                    type="button"
                    onClick={handleSaveSeries}
                    disabled={savingScript}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold text-zinc-200 cursor-pointer mt-5"
                  >
                    <Save className="w-3.5 h-3.5" />
                    {savingScript ? 'Salvando...' : 'Salvar Roteiro'}
                  </button>
                </div>

                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">
                    Bíblia Visual dos Personagens (fixada com mesma Seed em todos os capítulos para manter os rostos/roupas!)
                  </label>
                  <textarea
                    rows={2}
                    value={activeSeries.character_bible || ''}
                    onChange={(e) =>
                      setActiveSeries({ ...activeSeries, character_bible: e.target.value })
                    }
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-zinc-300"
                  />
                </div>

                {/* Passo 0 · Foto-Âncora do Apresentador (Fixar rosto no Google Flow → Ingredients) */}
                {(activeSeries.host_anchor_prompt || activeSeries.script_format === 'antes_hoje_host') && (
                  <div className="rounded-xl bg-[#FF5A36]/10 border border-[#FF5A36]/40 p-3.5 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="text-xs font-bold text-[#F4F1EA] flex items-center gap-1.5">
                        🎯 Passo 0 · Foto-Âncora do Apresentador (Mesmo rosto em todas as cenas no Google Flow)
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => copyHostAnchorPrompt()}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-100 text-[11px] font-semibold cursor-pointer"
                        >
                          <Copy className="w-3 h-3" />
                          Copiar Prompt
                        </button>
                        <button
                          type="button"
                          onClick={() => copyHostAnchorPrompt('gemini')}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-600/25 hover:bg-amber-600/40 border border-amber-500/50 text-amber-100 text-[11px] font-semibold cursor-pointer"
                        >
                          🍌 Gerar no Gemini
                        </button>
                        <button
                          type="button"
                          onClick={() => copyHostAnchorPrompt('flow')}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#FF5A36] hover:bg-[#e84c2a] text-white text-[11px] font-bold cursor-pointer"
                        >
                          🎬 Abrir Google Flow
                        </button>
                      </div>
                    </div>
                    <p className="text-[11px] text-zinc-300 leading-relaxed">
                      Gere <strong>1 única foto</strong> do apresentador com este prompt e anexe-a em <strong>Ingredients / Elementos</strong> no Google Flow. Depois clique em <strong>🎬 Flow</strong> em cada cena abaixo — cada prompt já leva a fala em PT-BR com <strong>Lip-Sync nativo do Veo 3</strong>!
                    </p>
                    <textarea
                      rows={2}
                      value={activeSeries.host_anchor_prompt || ''}
                      onChange={(e) =>
                        setActiveSeries({ ...activeSeries, host_anchor_prompt: e.target.value })
                      }
                      className="w-full bg-zinc-950/90 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-[11px] text-zinc-200 font-mono"
                    />
                  </div>
                )}

                {/* Controles de Voz, Motor de Imagens/Vídeos e Música */}
                <div className="rounded-xl bg-zinc-950 border border-zinc-800 p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="text-xs font-semibold text-zinc-200 flex items-center gap-2">
                      <Clapperboard className="w-4 h-4 text-violet-400" />
                      2. Produção dos Vídeos 9:16 (Voz IA + Cenas + Legendas)
                    </div>
                    <div className="flex flex-wrap items-center gap-3">
                      <a
                        href="/api/ai-series/colab-notebook"
                        download="ClipForge_Free_GPU_Video_Server.ipynb"
                        className="inline-flex items-center gap-1 text-[11px] text-emerald-300 hover:text-emerald-200 underline font-semibold"
                        title="Notebook 1-clique para rodar LTX-Video / Wan 2.2 na GPU T4 grátis do Google Colab"
                      >
                        Baixar Colab GPU Grátis (.ipynb)
                      </a>
                      <a
                        href="https://phai.phanthy.com/console"
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-[11px] text-cyan-300 hover:text-cyan-200 underline font-semibold"
                        title="Console oficial Phai-M1 (4Paradigm · vídeo 9:16 com áudio sincronizado)"
                      >
                        Phai-M1 <ExternalLink className="w-3 h-3" />
                      </a>
                      <a
                        href="https://labs.google/fx/tools/flow"
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-[11px] text-sky-300 hover:text-sky-200 underline"
                      >
                        Google Flow <ExternalLink className="w-3 h-3" />
                      </a>
                      <a
                        href="https://dreamina.capcut.com/"
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-[11px] text-fuchsia-300 hover:text-fuchsia-200 underline"
                      >
                        Dreamina <ExternalLink className="w-3 h-3" />
                      </a>
                      <a
                        href="https://app.klingai.com/"
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-[11px] text-amber-300 hover:text-amber-200 underline"
                      >
                        Kling AI <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                    <div>
                      <label className="text-[11px] text-zinc-400 flex items-center gap-1 mb-1">
                        <Mic className="w-3 h-3 text-fuchsia-400" /> Voz IA (Grátis)
                      </label>
                      <select
                        value={voice}
                        onChange={(e) => setVoice(e.target.value)}
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                      >
                        {(ttsVoices.length > 0
                          ? ttsVoices
                          : [{ id: 'pt-BR-AntonioNeural', label: 'Antônio (PT-BR)' }]
                        ).map((v) => (
                          <option key={v.id} value={v.id}>
                            {v.label}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="text-[11px] text-zinc-400 flex items-center gap-1 mb-1">
                        <ImageIcon className="w-3 h-3 text-sky-400" /> Motor de Cenas 9:16
                      </label>
                      <select
                        value={imageEngine}
                        onChange={(e) => setImageEngine(e.target.value)}
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                      >
                        <option value="phai_m1">🌊 Phai-M1 · Vídeo + Áudio Nativo (API Grátis MyRikko · 5–20s 9:16)</option>
                        <option value="phai_m1_i2v">🌊 Phai-M1 Image-to-Video (Foto → Vídeo Real + Áudio Nativo)</option>
                        <option value="wan_free_cascade">🚀 Vídeo Real IA Grátis (Colab / Phai-M1 / Wan 2.2 + 3D Parallax)</option>
                        <option value="parallax_3d">✨ Motor 3D Parallax + Atmosfera (Ilimitado Local · Rápido)</option>
                        <option value="colab_gpu">🔥 Meu Colab GPU Grátis (LTX-Video / Wan 2.2 · Notebook 1-Clique)</option>
                        <option value="auto">⚡ Auto Inteligente (melhor motor grátis/configurado + 3D)</option>
                        <option value="flow_local">🎬 Meus Clipes MP4/Fotos (Flow / Phai-M1 / Dreamina / Kling · 0% API)</option>
                        <option value="cf_flux">⚡ Cloudflare FLUX.1-schnell (GRÁTIS 10k/dia · ~3s · sem cartão)</option>
                        <option value="hf_flux">⚡ HuggingFace Multi-FLUX (Chave grátis · ~15s · sem cartão)</option>
                        <option value="together_flux">⚡ Together AI FLUX.1-schnell (Ultra-rápido ~2s)</option>
                        <option value="pexels_video">🎬 Pexels Vídeos Reais 9:16 (MP4 em movimento · chave grátis)</option>
                        <option value="pixabay_video">🎬 Pixabay Vídeos Reais (MP4 em movimento · chave grátis)</option>
                        <option value="openverse">📸 Openverse Fotos Reais CC (Grátis · instantâneo)</option>
                        <option value="flux">🎨 Pollinations FLUX IA (Grátis · 40s/cena sem chave)</option>
                        <option value="gemini_image">🍌 Google Nano Banana (Gemini API ou OpenRouter pré-pago)</option>
                        <option value="gemini_pro_image">🍌 Google Nano Banana Pro (Máxima qualidade · API/OpenRouter)</option>
                        <option value="fal_nano_banana">🍌 Nano Banana via fal.ai (Pré-pago c/ teto fixo)</option>
                        <option value="fal_video">🎥 fal.ai Vídeo IA (LTX-Video · chave pré-paga)</option>
                        <option value="fal_flux">🖼️ fal.ai FLUX Dev (Chave pré-paga)</option>
                        <option value="veo">🎥 Google Veo 2 via API (Exige billing Google Cloud)</option>
                        <option value="pexels">📷 Pexels Fotos 9:16 (Chave grátis)</option>
                        <option value="openai">🖼️ OpenAI GPT-Image-1 / DALL-E 3 (Chave)</option>
                        <option value="cinematic_card">🎞️ Cinematográfico Offline (Fundo atmosférico)</option>
                      </select>
                    </div>
                    <div>
                      <label className="text-[11px] text-zinc-400 flex items-center gap-1 mb-1">
                        <Music className="w-3 h-3 text-emerald-400" /> Música de Fundo Livre
                      </label>
                      <select
                        value={bgMusic}
                        onChange={(e) => setBgMusic(e.target.value)}
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                      >
                        <option value="__auto_theme__">🎵 Automática do Tema / Nicho (100% Livre)</option>
                        <option value="">Sem música de fundo</option>
                        {audioTracks.map((t) => (
                          <option key={t.filename} value={t.filename}>
                            {t.filename}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  {(imageEngine === 'phai_m1' || imageEngine === 'phai_m1_i2v') && (
                    <div className="rounded-lg bg-cyan-950/35 border border-cyan-500/35 px-3 py-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-cyan-100">
                      <span>
                        🌊 <strong>Phai-M1 (4Paradigm · LTX-2.5 22B na nuvem):</strong> gera vídeo real 9:16 (5–20s) + áudio nativo. Salve sua chave grátis da MyRikko em <strong>Configurações → IA</strong> — ou use o botão <strong>🌊 Phai-M1</strong> em cada cena para gerar direto no console web!
                      </span>
                      <div className="flex items-center gap-1.5 shrink-0">
                        <button
                          type="button"
                          onClick={() => setShowPhaiGuide(true)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-zinc-900 hover:bg-zinc-800 border border-cyan-500/45 text-cyan-100 text-[10px] font-bold cursor-pointer"
                        >
                          <BookOpen className="w-3 h-3" />
                          Guia com Imagens
                        </button>
                        <a
                          href="https://myrikko.ai/models/phanthy/phai-m1"
                          target="_blank"
                          rel="noreferrer"
                          className="px-2.5 py-1 rounded-md bg-cyan-600 hover:bg-cyan-500 text-white text-[10px] font-bold"
                        >
                          Pegar API Key Grátis ↗
                        </a>
                      </div>
                    </div>
                  )}

                  <div className="flex flex-wrap items-center gap-3.5 text-xs text-zinc-300 pt-1">
                    <label
                      className="inline-flex items-center gap-1.5 cursor-pointer font-semibold text-amber-200"
                      title="Preserva a voz/áudio nativo dos clipes gerados no Google Flow / Veo 3 ou Phai-M1 em vez de substituir por Voz IA!"
                    >
                      <input
                        type="checkbox"
                        checked={useClipAudio}
                        onChange={(e) => setUseClipAudio(e.target.checked)}
                        className="accent-[#FF5A36]"
                      />
                      Voz/áudio original dos clipes (Flow / Veo 3 / Phai-M1)
                    </label>
                    <label className="inline-flex items-center gap-1.5 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={burnSubtitles}
                        onChange={(e) => setBurnSubtitles(e.target.checked)}
                        className="accent-[#FF5A36]"
                      />
                      Legendas sincronizadas
                    </label>
                    <label className="inline-flex items-center gap-1.5 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={showBadge}
                        onChange={(e) => setShowBadge(e.target.checked)}
                        className="accent-[#FF5A36]"
                      />
                      Selo “PARTE X”
                    </label>
                    <label className="inline-flex items-center gap-1.5 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={forceRegenImages}
                        onChange={(e) => setForceRegenImages(e.target.checked)}
                        className="accent-[#FF5A36]"
                      />
                      Recriar imagens
                    </label>
                    <div className="flex items-center gap-2 ml-auto">
                      <select
                        value={transitionMode}
                        onChange={(e) => setTransitionMode(e.target.value)}
                        title="Cortes Secos mantém o ritmo exato de vlog Veo 3 sem borrar o rosto entre cenas"
                        className="bg-zinc-900 border border-zinc-800 rounded-lg px-2 py-1 text-[11px] text-zinc-200"
                      >
                        <option value="hard_cut">✂️ Cortes Secos (Vlog / Veo 3)</option>
                        <option value="xfade">🎞️ Transições Suaves (Novela)</option>
                      </select>
                      <select
                        value={rate}
                        onChange={(e) => setRate(e.target.value)}
                        className="bg-zinc-900 border border-zinc-800 rounded-lg px-2 py-1 text-[11px]"
                      >
                        <option value="+0%">Voz Normal</option>
                        <option value="+5%">Voz +5% (Ideal Reels)</option>
                        <option value="+10%">Voz +10% (Ágil)</option>
                        <option value="+15%">Voz +15% (Rápida)</option>
                      </select>
                    </div>
                  </div>

                  <button
                    type="button"
                    disabled={renderStatus?.running || !(activeSeries.chapters?.length)}
                    onClick={() =>
                      handleStartRender((activeSeries.chapters || []).map((c) => c.chapter_number))
                    }
                    className="w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 text-white text-sm font-semibold cursor-pointer"
                  >
                    {renderStatus?.running ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Play className="w-4 h-4" />
                    )}
                    {(activeSeries.chapters?.length || 0) === 1
                      ? (activeSeries.chapters?.[0]?.scenes?.length || 0) === 1
                        ? 'Renderizar Vídeo Único (1 cena) em 9:16'
                        : 'Renderizar Vídeo Completo em 9:16'
                      : `Renderizar Série Completa (${activeSeries.chapters?.length || 0} capítulos) em 9:16`}
                  </button>
                </div>
              </div>

              {/* Lista de Capítulos Editáveis */}
              <div className="space-y-3">
                {(activeSeries.chapters || []).map((ch, chIdx) => {
                  const isOpen = expandedCh === ch.chapter_number
                  const isSingleVideoCh =
                    (activeSeries.chapters?.length || 0) === 1 &&
                    (activeSeries.script_format === 'single_shot' || (ch.scenes?.length || 0) === 1)
                  const scCount = ch.scenes?.length || 0
                  return (
                    <div
                      key={ch.chapter_number}
                      className="rounded-2xl bg-zinc-900/70 border border-zinc-800 overflow-hidden"
                    >
                      <div
                        onClick={() => setExpandedCh(isOpen ? null : ch.chapter_number)}
                        className="p-4 flex flex-wrap items-center justify-between gap-2 cursor-pointer hover:bg-zinc-800/40"
                      >
                        <div className="flex items-center gap-2.5 min-w-0">
                          <span className="px-2.5 py-1 rounded-lg bg-[#FF5A36]/20 border border-[#FF5A36]/45 text-[#FFB19C] text-xs font-bold shrink-0">
                            {isSingleVideoCh ? 'Vídeo Único' : `Parte ${ch.chapter_number}`}
                          </span>
                          <div className="min-w-0">
                            <div className="text-sm font-semibold text-zinc-100 truncate">
                              {ch.title}
                            </div>
                            <div className="text-[11px] text-zinc-400 truncate">
                              {scCount === 1 ? '1 cena contínua (sem cortes)' : `${scCount} cenas`} · Gancho: {ch.hook}
                            </div>
                          </div>
                        </div>

                        <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation()
                              copyFlowPromptsForChapter(ch)
                            }}
                            title="Copiar prompt(s) deste vídeo para colar no Google Flow"
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-sky-600/20 hover:bg-sky-600/30 border border-sky-500/40 text-sky-200 text-[11px] font-semibold cursor-pointer"
                          >
                            <Copy className="w-3 h-3" />
                            {scCount === 1 ? 'Prompt Flow' : 'Prompts Flow'}
                          </button>
                          {ch.rendered_clip_id && (
                            <>
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-950/70 border border-emerald-600/50 text-emerald-300 text-[10px] font-semibold">
                                <CheckCircle2 className="w-3 h-3" /> Pronto
                              </span>
                              {onScheduleClip && (
                                <button
                                  type="button"
                                  onClick={(e) => {
                                    e.stopPropagation()
                                    onScheduleClip(ch.rendered_clip_id)
                                  }}
                                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-200 text-[11px] font-semibold cursor-pointer"
                                >
                                  <CalendarClock className="w-3 h-3" />
                                  Agendar
                                </button>
                              )}
                            </>
                          )}
                          <button
                            type="button"
                            disabled={renderStatus?.running}
                            onClick={(e) => {
                              e.stopPropagation()
                              handleStartRender([ch.chapter_number])
                            }}
                            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#FF5A36] hover:bg-[#e84c2a] disabled:opacity-40 text-white text-xs font-semibold cursor-pointer"
                          >
                            <Play className="w-3 h-3" />
                            {isSingleVideoCh ? 'Renderizar Vídeo' : `Renderizar Parte ${ch.chapter_number}`}
                          </button>
                          {isOpen ? (
                            <ChevronUp className="w-4 h-4 text-zinc-400" />
                          ) : (
                            <ChevronDown className="w-4 h-4 text-zinc-400" />
                          )}
                        </div>
                      </div>

                      {isOpen && (
                        <div className="p-4 pt-0 space-y-3 border-t border-zinc-800/80">
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-3">
                            <div>
                              <label className="block text-[11px] text-zinc-400 mb-1">
                                {isSingleVideoCh ? 'Título do Vídeo' : 'Título do Capítulo'}
                              </label>
                              <input
                                type="text"
                                value={ch.title || ''}
                                onChange={(e) => updateChapterField(chIdx, 'title', e.target.value)}
                                className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                              />
                            </div>
                            <div>
                              <label className="block text-[11px] text-zinc-400 mb-1">Legenda pronta para postar</label>
                              <input
                                type="text"
                                value={ch.caption || ''}
                                onChange={(e) => updateChapterField(chIdx, 'caption', e.target.value)}
                                className="w-full bg-zinc-950 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs"
                              />
                            </div>
                          </div>

                          {/* Ponte Rápida Google Flow & Nano Banana PRO (usa seus créditos PRO com 0% cobrança na API!) */}
                          <div className="rounded-xl bg-sky-950/30 border border-sky-700/40 p-3 space-y-2">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="text-[11px] font-semibold text-sky-200">
                                ⚡ Ponte Google Flow / Nano Banana PRO (0% cobrança Google Cloud):
                              </span>
                              <div className="flex flex-wrap items-center gap-1.5">
                                <button
                                  type="button"
                                  disabled={uploadingSceneKey === `dl_${ch.chapter_number}_video`}
                                  onClick={() => handleImportFromDownloads(ch.chapter_number, 'video')}
                                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-[11px] font-semibold cursor-pointer"
                                  title="Puxa automaticamente os últimos vídeos MP4 baixados do Google Flow na sua pasta Downloads"
                                >
                                  {uploadingSceneKey === `dl_${ch.chapter_number}_video` ? (
                                    <Loader2 className="w-3 h-3 animate-spin" />
                                  ) : (
                                    <Zap className="w-3 h-3" />
                                  )}
                                  {scCount === 1
                                    ? 'Puxar Vídeo de Downloads (Flow)'
                                    : `Puxar ${scCount} Vídeos de Downloads (Flow)`}
                                </button>
                                <button
                                  type="button"
                                  disabled={uploadingSceneKey === `dl_${ch.chapter_number}_image`}
                                  onClick={() => handleImportFromDownloads(ch.chapter_number, 'image')}
                                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-600/80 hover:bg-amber-500 text-white text-[11px] font-semibold cursor-pointer"
                                  title="Puxa automaticamente as últimas imagens baixadas do Gemini / Nano Banana PRO na sua pasta Downloads"
                                >
                                  {uploadingSceneKey === `dl_${ch.chapter_number}_image` ? (
                                    <Loader2 className="w-3 h-3 animate-spin" />
                                  ) : (
                                    <ImageIcon className="w-3 h-3" />
                                  )}
                                  {scCount === 1
                                    ? 'Puxar Foto de Downloads (Nano Banana)'
                                    : `Puxar ${scCount} Fotos de Downloads (Nano Banana)`}
                                </button>
                                <label className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-zinc-100 text-[11px] font-semibold cursor-pointer">
                                  {uploadingSceneKey === `batch_${ch.chapter_number}` ? (
                                    <Loader2 className="w-3 h-3 animate-spin" />
                                  ) : (
                                    <Upload className="w-3 h-3" />
                                  )}
                                  {scCount === 1 ? 'Subir 1 MP4 / Foto' : `Selecionar Lote (Cenas 1..${scCount})`}
                                  <input
                                    type="file"
                                    multiple={scCount > 1}
                                    accept=".mp4,.mov,.webm,.png,.jpg,.jpeg,.webp"
                                    onChange={(e) => {
                                      const fl = e.target.files
                                      if (fl?.length) handleUploadChapterBatch(ch.chapter_number, fl)
                                      e.target.value = ''
                                    }}
                                    className="hidden"
                                  />
                                </label>
                              </div>
                            </div>
                            <p className="text-[10px] text-sky-200/75 leading-relaxed">
                              Fluxo relâmpago com sua conta logada (0% cobrança API): em cada cena abaixo, clique em{' '}
                              <strong>🟢 ChatGPT</strong>, <strong>🍌 Gemini</strong> ou <strong>🎬 Flow</strong> — ao clicar em Baixar lá, a cena entra aqui automaticamente!
                            </p>
                            {sceneWatcher && sceneWatcher.chapterNumber === ch.chapter_number && (
                              <div className="rounded-lg bg-emerald-950/75 border border-emerald-500/60 px-3 py-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-emerald-100 animate-pulse">
                                <span className="flex items-center gap-1.5 font-semibold">
                                  <Loader2 className="w-3.5 h-3.5 animate-spin text-emerald-300 shrink-0" />
                                  Vigiando Downloads para Cena {sceneWatcher.sceneNumber} ({sceneWatcher.providerLabel}) — assim que baixar lá, encaixo aqui sozinho!
                                </span>
                                <button
                                  type="button"
                                  onClick={() => setSceneWatcher(null)}
                                  className="px-2 py-0.5 rounded bg-zinc-900 border border-zinc-700 text-zinc-200 cursor-pointer"
                                >
                                  Cancelar
                                </button>
                              </div>
                            )}
                          </div>

                          <div className="space-y-2.5">
                            {(ch.scenes || []).map((sc, scIdx) => {
                              const upKey = `${ch.chapter_number}_${sc.scene_number}`
                              return (
                                <div
                                  key={sc.scene_number}
                                  className="p-3 rounded-xl bg-zinc-950/90 border border-zinc-800 space-y-2"
                                >
                                  <div className="flex flex-wrap items-center justify-between gap-2">
                                    <div className="flex flex-wrap items-center gap-1.5">
                                      <span className="text-[11px] font-bold text-violet-300">
                                        Cena {sc.scene_number}
                                      </span>
                                      {sc.era && (
                                        <span
                                          className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                                            sc.era === 'hook'
                                              ? 'bg-amber-500/20 border border-amber-500/50 text-amber-200'
                                              : sc.era === 'antes'
                                              ? 'bg-[#FF5A36]/20 border border-[#FF5A36]/50 text-[#FFB19C]'
                                              : 'bg-sky-500/20 border border-sky-500/50 text-sky-200'
                                          }`}
                                        >
                                          {sc.era === 'hook' ? 'GANCHO' : sc.era === 'antes' ? 'ANTES' : 'HOJE'}
                                        </span>
                                      )}
                                      {sc.shot_role && (
                                        <span className="px-2 py-0.5 rounded-full bg-zinc-900 border border-zinc-700 text-[10px] text-zinc-300">
                                          {sc.shot_role === 'host' ? '🎤 Apresentador (Lip-Sync)' : '🎞️ B-Roll / Off'}
                                        </span>
                                      )}
                                      {sc.visual_engine && (
                                        <span className="px-2 py-0.5 rounded-full bg-zinc-800 border border-zinc-700 text-[10px] font-mono text-zinc-300">
                                          {sc.visual_engine}
                                        </span>
                                      )}
                                      {sc.custom_video_file && (
                                        <span className="px-2 py-0.5 rounded-full bg-sky-950 border border-sky-500/50 text-[10px] font-semibold text-sky-300">
                                          ✓ Clipe Flow/MP4 anexado
                                        </span>
                                      )}
                                      {sc.custom_image_imported && !sc.custom_video_file && (
                                        <span className="px-2 py-0.5 rounded-full bg-amber-950 border border-amber-500/50 text-[10px] font-semibold text-amber-300">
                                          ✓ Foto Nano Banana/PRO anexada
                                        </span>
                                      )}
                                    </div>
                                    <div className="flex flex-wrap items-center gap-1.5">
                                      <button
                                        type="button"
                                        onClick={() => launchSceneWebAi(ch, sc, 'chatgpt')}
                                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-600/25 hover:bg-emerald-600/40 border border-emerald-500/50 text-emerald-200 text-[10px] font-semibold cursor-pointer"
                                        title="Abre o ChatGPT já com o prompt preenchido e captura a imagem assim que você baixar!"
                                      >
                                        🟢 ChatGPT
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => launchSceneWebAi(ch, sc, 'gemini')}
                                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-amber-600/25 hover:bg-amber-600/40 border border-amber-500/50 text-amber-200 text-[10px] font-semibold cursor-pointer"
                                        title="Copia o prompt, abre o Gemini Nano Banana PRO e captura a foto automaticamente ao baixar!"
                                      >
                                        🍌 Gemini
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => launchSceneWebAi(ch, sc, 'flow')}
                                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-sky-600/25 hover:bg-sky-600/40 border border-sky-500/50 text-sky-200 text-[10px] font-semibold cursor-pointer"
                                        title="Copia o prompt, abre o Google Flow PRO e captura o MP4 automaticamente ao baixar!"
                                      >
                                        🎬 Flow
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => launchSceneWebAi(ch, sc, 'phai')}
                                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-cyan-600/25 hover:bg-cyan-600/40 border border-cyan-500/50 text-cyan-200 text-[10px] font-semibold cursor-pointer"
                                        title="Copia o prompt otimizado Phai-M1 (LTX-2.5 + áudio nativo), abre o console Phai-M1 e captura o MP4 automaticamente ao baixar!"
                                      >
                                        🌊 Phai-M1
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => launchSceneWebAi(ch, sc, 'dreamina')}
                                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-fuchsia-600/25 hover:bg-fuchsia-600/40 border border-fuchsia-500/50 text-fuchsia-200 text-[10px] font-semibold cursor-pointer"
                                        title="Copia o prompt, abre o Dreamina (créditos grátis diários) e captura o MP4 automaticamente ao baixar!"
                                      >
                                        ✨ Dreamina
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => launchSceneWebAi(ch, sc, 'pixverse')}
                                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-violet-600/25 hover:bg-violet-600/40 border border-violet-500/50 text-violet-200 text-[10px] font-semibold cursor-pointer"
                                        title="Copia o prompt, abre o PixVerse (créditos grátis diários) e captura o MP4 automaticamente ao baixar!"
                                      >
                                        🎥 PixVerse
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => launchSceneWebAi(ch, sc, 'kling')}
                                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-orange-600/25 hover:bg-orange-600/40 border border-orange-500/50 text-orange-200 text-[10px] font-semibold cursor-pointer"
                                        title="Copia o prompt, abre o Kling AI (créditos grátis diários) e captura o MP4 automaticamente ao baixar!"
                                      >
                                        ⚡ Kling
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => copySingleScenePrompt(ch, sc)}
                                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-violet-600/20 hover:bg-violet-600/35 border border-violet-500/40 text-violet-200 text-[10px] font-semibold cursor-pointer"
                                        title="Copiar prompt desta cena"
                                      >
                                        <Copy className="w-3 h-3" />
                                        Prompt
                                      </button>
                                      <label className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-sky-600/20 hover:bg-sky-600/30 border border-sky-500/40 text-sky-200 text-[10px] font-semibold cursor-pointer">
                                        {uploadingSceneKey === upKey ? (
                                          <Loader2 className="w-3 h-3 animate-spin" />
                                        ) : (
                                          <Upload className="w-3 h-3" />
                                        )}
                                        Subir MP4 do Flow / Foto
                                        <input
                                          type="file"
                                          accept=".mp4,.mov,.webm,.png,.jpg,.jpeg,.webp"
                                          onChange={(e) => {
                                            const f = e.target.files?.[0]
                                            e.target.value = ''
                                            if (f) handleUploadSceneMedia(ch.chapter_number, sc.scene_number, f)
                                          }}
                                          className="hidden"
                                        />
                                      </label>
                                      <select
                                        value={sc.motion || 'zoom_in'}
                                        onChange={(e) =>
                                          updateSceneField(chIdx, scIdx, 'motion', e.target.value)
                                        }
                                        className="bg-zinc-900 border border-zinc-800 rounded-md px-2 py-0.5 text-[10px] text-zinc-300"
                                      >
                                        <option value="zoom_in">Câmera: Zoom In</option>
                                        <option value="zoom_out">Câmera: Zoom Out</option>
                                        <option value="pan_right">Câmera: Pan Direita</option>
                                        <option value="pan_left">Câmera: Pan Esquerda</option>
                                      </select>
                                      {(ch.scenes?.length || 0) > 1 && (
                                        <button
                                          type="button"
                                          onClick={() => removeSceneFromChapter(chIdx, scIdx)}
                                          title="Remover esta cena"
                                          className="p-1 rounded-md bg-red-950/50 hover:bg-red-900/60 border border-red-800/50 text-red-300 cursor-pointer"
                                        >
                                          <Trash2 className="w-3 h-3" />
                                        </button>
                                      )}
                                    </div>
                                  </div>
                                  <div className="flex gap-3 items-start">
                                    {sc.has_preview && (
                                      <img
                                        src={`/api/ai-series/${activeSeries.id}/chapters/${ch.chapter_number}/scenes/${sc.scene_number}/preview?t=${encodeURIComponent(ch.rendered_at || '1')}`}
                                        alt={`Cena ${sc.scene_number}`}
                                        className="w-14 h-24 object-cover rounded-lg border border-zinc-700 bg-black shrink-0"
                                      />
                                    )}
                                    <div className="flex-1 min-w-0 space-y-2">
                                      <div>
                                        <label className="block text-[10px] text-zinc-500 mb-0.5">
                                          Narração falada (Voz IA + Legenda):
                                        </label>
                                        <textarea
                                          rows={2}
                                          value={sc.narration || ''}
                                          onChange={(e) =>
                                            updateSceneField(chIdx, scIdx, 'narration', e.target.value)
                                          }
                                          className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs text-zinc-100"
                                        />
                                      </div>
                                      <div>
                                        <label className="block text-[10px] text-zinc-500 mb-0.5">
                                          Prompt visual da cena (em inglês · já usa a Bíblia dos Personagens acima):
                                        </label>
                                        <input
                                          type="text"
                                          value={sc.image_prompt || ''}
                                          onChange={(e) =>
                                            updateSceneField(chIdx, scIdx, 'image_prompt', e.target.value)
                                          }
                                          className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-[11px] text-zinc-400"
                                        />
                                      </div>
                                      {(sc.veo_flow_prompt || activeSeries.script_format === 'antes_hoje_host') && (
                                        <div>
                                          <label className="block text-[10px] text-sky-300/80 mb-0.5 font-semibold">
                                            🎬 Prompt pronto Google Flow / Veo 3 (já inclui fala PT-BR Lip-Sync — enviado automaticamente ao clicar em 🎬 Flow):
                                          </label>
                                          <textarea
                                            rows={2}
                                            value={sc.veo_flow_prompt || buildVeoFlowPromptForScene(sc)}
                                            onChange={(e) =>
                                              updateSceneField(chIdx, scIdx, 'veo_flow_prompt', e.target.value)
                                            }
                                            className="w-full bg-zinc-900/90 border border-sky-800/50 rounded-lg px-2.5 py-1.5 text-[11px] text-sky-100/90 font-mono"
                                          />
                                        </div>
                                      )}
                                    </div>
                                  </div>
                                </div>
                              )
                            })}

                            {/* Ações rápidas de estrutura: Unificar tudo em 1 vídeo contínuo OU Adicionar cena */}
                            <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                              <button
                                type="button"
                                onClick={() => addSceneToChapter(chIdx)}
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-200 text-[11px] font-semibold cursor-pointer"
                              >
                                <Plus className="w-3.5 h-3.5" />
                                Adicionar Cena
                              </button>
                              {(ch.scenes?.length || 0) > 1 && (
                                <button
                                  type="button"
                                  onClick={() => mergeChapterIntoSingleScene(chIdx)}
                                  title="Junta todas as falas em 1 única cena contínua (sem particionar)"
                                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#FF5A36]/15 hover:bg-[#FF5A36]/25 border border-[#FF5A36]/45 text-[#FFB19C] text-[11px] font-semibold cursor-pointer"
                                >
                                  <Minimize2 className="w-3.5 h-3.5" />
                                  Unificar tudo em 1 cena única (sem cortes)
                                </button>
                              )}
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            </>
          )}
        </div>
      </div>
      <PhaiGuideModal open={showPhaiGuide} onClose={() => setShowPhaiGuide(false)} />
    </div>
  )
}
