import { useEffect, useState } from 'react'
import {
  Image as ImageIcon,
  Globe2,
  MapPin,
  Sparkles,
  Shuffle,
  Copy,
  Download,
  Upload,
  Zap,
  Save,
  Trash2,
  Loader2,
  CheckCircle2,
  Cloud,
  ExternalLink,
  Send,
  RefreshCw,
  BookOpen,
  ShieldCheck,
  Search,
  Compass,
} from 'lucide-react'
import { api } from '../api/client'
import PageGuideBanner from '../components/PageGuideBanner'
import HelpTip from '../components/HelpTip'

const FALLBACK_PRESETS = {
  regions: [
    { id: 'BR', label: '🇧🇷 Brasil (Somente PT-BR)', country_scope: 'BR' },
    { id: 'EUROPA', label: '🇪🇺 Europa (PT-BR ou Inglês)', country_scope: 'WORLD' },
    { id: 'ASIA', label: '🌏 Ásia (PT-BR ou Inglês)', country_scope: 'WORLD' },
    { id: 'AMERICAS', label: '🌎 Américas (PT-BR ou Inglês)', country_scope: 'WORLD' },
    { id: 'AFRICA_OCEANIA', label: '🌍 África & Oceania (PT-BR ou Inglês)', country_scope: 'WORLD' },
  ],
  curated_places: { BR: [] },
  badge_colors: [
    { id: 'red', label: 'Vermelho Editorial', hex: '#DC2626' },
    { id: 'emerald', label: 'Verde Natureza', hex: '#059669' },
    { id: 'amber', label: 'Âmbar Dourado', hex: '#D97706' },
    { id: 'blue', label: 'Azul Turismo', hex: '#2563EB' },
    { id: 'violet', label: 'Roxo Cultura', hex: '#7C3AED' },
    { id: 'dark', label: 'Preto Minimal', hex: '#18181B' },
  ],
  aspect_ratios: ['4:5', '1:1', '9:16'],
}

export default function ImagePostsPage({ settings, activeProfile, notify }) {
  const [presets, setPresets] = useState(FALLBACK_PRESETS)
  const [posts, setPosts] = useState([])
  const [activePost, setActivePost] = useState(null)

  const [continentId, setContinentId] = useState('BR')
  const [countryCode, setCountryCode] = useState('BR')
  const [countrySearch, setCountrySearch] = useState('')
  const [brazilUf, setBrazilUf] = useState('')
  const [discoveredPlaces, setDiscoveredPlaces] = useState([])
  const [discovering, setDiscovering] = useState(false)
  const [randomizing, setRandomizing] = useState(false)
  const [recentPlaces, setRecentPlaces] = useState([])
  const [activeCountryCode, setActiveCountryCode] = useState('BR')

  const [placeName, setPlaceName] = useState('Monte Alegre de Minas')
  const [regionHint, setRegionHint] = useState('Triângulo Mineiro • MG')
  const [topicHint, setTopicHint] = useState('história e produção de abacaxi')
  const [language, setLanguage] = useState('pt')
  const [aspectRatio, setAspectRatio] = useState('4:5')
  const [badgeColor, setBadgeColor] = useState('#DC2626')
  const [imageEngine, setImageEngine] = useState('auto')
  const [pageHandle, setPageHandle] = useState(activeProfile?.handle || '@suapagina')

  const [generating, setGenerating] = useState(false)
  const [saving, setSaving] = useState(false)
  const [importingImg, setImportingImg] = useState(false)
  const [regenImg, setRegenImg] = useState(false)
  const [publishing, setPublishing] = useState(false)
  const [syncingMeta, setSyncingMeta] = useState(false)
  const [postFilter, setPostFilter] = useState('all') // all | unpublished | scheduled | published
  const [watchingWeb, setWatchingWeb] = useState(null) // { postId, providerLabel, sourceTag, sinceTs, ignoreFiles }
  const [publishMode, setPublishMode] = useState('now') // now | schedule | export
  const [scheduledFor, setScheduledFor] = useState(() => {
    const d = new Date(Date.now() + 60 * 60 * 1000)
    d.setMinutes(0, 0, 0)
    const pad = (n) => String(n).padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
  })
  const [selectedProfileId, setSelectedProfileId] = useState(activeProfile?.id || '')

  const profiles = settings?.viral?.profiles || []
  const atlas = presets?.atlas || { continents: [], countries: [], total_countries: 0, brazil_states: [] }
  const allCountries = atlas.countries || []
  const brazilStates = atlas.brazil_states || []
  const selectedCountry = countryCode
    ? allCountries.find((c) => c.code === countryCode) || { code: countryCode, name_pt: countryCode, name_en: countryCode, flag: '🌍', places: [] }
    : { code: '', name_pt: continentId === 'ALL' ? 'Mundo Todo' : (atlas.continents?.find((x) => x.id === continentId)?.label || 'Continente'), name_en: 'World', flag: '🌍', places: [] }
  const isBrazil = countryCode === 'BR' || (continentId === 'BR' && !countryCode) || activeCountryCode === 'BR'

  const filteredCountries = allCountries.filter((c) => {
    const matchCont = continentId === 'ALL' || c.continent === continentId
    const q = countrySearch.trim().toLowerCase()
    const matchSearch =
      !q ||
      c.name_pt.toLowerCase().includes(q) ||
      c.name_en.toLowerCase().includes(q) ||
      c.code.toLowerCase().includes(q)
    return matchCont && matchSearch
  })

  useEffect(() => {
    if (activeProfile?.handle) setPageHandle(activeProfile.handle)
    if (activeProfile?.id && !selectedProfileId) setSelectedProfileId(activeProfile.id)
  }, [activeProfile?.id, activeProfile?.handle])

  useEffect(() => {
    if (isBrazil && language !== 'pt') setLanguage('pt')
  }, [isBrazil])

  useEffect(() => {
    Promise.all([
      api.getImagePostPresets().catch(() => null),
      api.listImagePosts().catch(() => ({ posts: [] })),
    ]).then(([pr, ls]) => {
      if (pr?.regions || pr?.atlas) setPresets(pr)
      const list = ls?.posts || []
      setPosts(list)
      if (list.length > 0 && !activePost) setActivePost(list[0])
    })
  }, [])

  // Atualiza automaticamente a cada 30s enquanto houver post agendado na Meta, para mudar sozinho para "Publicado" no horário!
  const hasScheduledPosts = posts.some((p) => p.scheduled_meta && !p.published)
  useEffect(() => {
    if (!hasScheduledPosts) return
    const id = setInterval(async () => {
      try {
        const res = await api.listImagePosts()
        const list = res?.posts || []
        setPosts(list)
        setActivePost((prev) => (prev ? list.find((x) => x.id === prev.id) || prev : prev))
      } catch {
        // silencioso
      }
    }, 30000)
    return () => clearInterval(id)
  }, [hasScheduledPosts])

  const handleSyncMetaStatus = async () => {
    setSyncingMeta(true)
    try {
      const res = await api.syncImagePostsMeta()
      const list = res?.posts || []
      setPosts(list)
      setActivePost((prev) => (prev ? list.find((x) => x.id === prev.id) || prev : prev))
      notify(
        res.promoted > 0
          ? `${res.promoted} post(s) agendado(s) atualizado(s) para ✓ Publicado!`
          : 'Status sincronizado com a Meta!'
      )
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSyncingMeta(false)
    }
  }

  const syncPostInList = (updated) => {
    setActivePost(updated)
    setPosts((prev) => {
      const exists = prev.some((x) => x.id === updated.id)
      return exists ? prev.map((x) => (x.id === updated.id ? updated : x)) : [updated, ...prev]
    })
  }

  const handleRandomPlace = async () => {
    setRandomizing(true)
    try {
      const excl = Array.from(new Set([...recentPlaces, placeName].filter(Boolean)))
      const res = await api.pickRandomPlace({
        continent_id: continentId,
        country_code: countryCode,
        brazil_uf: countryCode === 'BR' ? brazilUf : '',
        exclude_places: excl,
      })
      const pickedCode = (res.country_code || countryCode || 'BR').toUpperCase()
      setActiveCountryCode(pickedCode)
      if (pickedCode === 'BR') setLanguage('pt')
      setPlaceName(res.place || '')
      setRegionHint(res.region || '')
      setTopicHint(res.topic || '')
      setRecentPlaces((prev) => Array.from(new Set([...prev.slice(-45), placeName, res.place].filter(Boolean))))
      notify(`🎲 Sorteado: ${res.place} (${res.region})`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setRandomizing(false)
    }
  }

  const handleDiscoverPlaces = async () => {
    setDiscovering(true)
    try {
      const effCode = countryCode || (continentId === 'BR' ? 'BR' : '')
      const stObj = effCode === 'BR' && brazilUf ? brazilStates.find((s) => s.uf === brazilUf) : null
      const contObj = atlas.continents?.find((c) => c.id === continentId)
      const targetName = stObj
        ? `${stObj.name}, Brasil`
        : effCode
        ? selectedCountry.name_pt
        : continentId === 'ALL'
        ? 'vários países do mundo'
        : contObj?.label || 'Europa e Mundo'

      const excl = Array.from(
        new Set([...recentPlaces, placeName, ...discoveredPlaces.map((d) => d.place)].filter(Boolean))
      )
      const res = await api.discoverCountryPlaces({
        country_name: targetName,
        country_code: effCode,
        brazil_uf: effCode === 'BR' ? brazilUf : '',
        exclude_places: excl,
        limit: 10,
      })
      const found = res.places || []
      setDiscoveredPlaces(found)
      if (found.length > 0) {
        const first = found[0]
        setPlaceName(first.place || '')
        setRegionHint(first.region || targetName)
        setTopicHint(first.topic || '')
        if (first.country_code) setActiveCountryCode(first.country_code)
        setRecentPlaces((prev) => Array.from(new Set([...prev.slice(-40), ...found.map((x) => x.place)].filter(Boolean))))
      }
      notify(`🧭 ${found.length} novos lugares turísticos reais descobertos em ${stObj ? stObj.name : targetName}!`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setDiscovering(false)
    }
  }

  const handleGenerate = async () => {
    if (!placeName.trim()) {
      notify('Informe o nome de uma cidade ou lugar (ou clique em Sortear Lugar Real).', 'error')
      return
    }
    setGenerating(true)
    try {
      const res = await api.generateImagePost({
        place_name: placeName.trim(),
        region_hint: regionHint.trim(),
        topic_hint: topicHint.trim(),
        country_scope: isBrazil ? 'BR' : 'WORLD',
        language: isBrazil ? 'pt' : language,
        page_handle: pageHandle.trim() || '@suapagina',
        aspect_ratio: aspectRatio,
        badge_color_hex: badgeColor,
        image_engine: imageEngine,
      })
      syncPostInList(res.post)
      notify(`Post editorial de ${res.post.place_name} criado com fatos verificados e fontes!`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setGenerating(false)
    }
  }

  const handleSaveAndRerender = async () => {
    if (!activePost) return
    setSaving(true)
    try {
      const res = await api.updateImagePost(activePost.id, {
        location_badge: activePost.location_badge,
        headline: activePost.headline,
        caption: activePost.caption,
        page_handle: activePost.page_handle,
        aspect_ratio: activePost.aspect_ratio,
        badge_color_hex: activePost.badge_color_hex,
        headline_size: Number(activePost.headline_size || 58),
        image_prompt_pt: activePost.image_prompt_pt,
        image_prompt_en: activePost.image_prompt_en,
      })
      syncPostInList(res.post)
      notify('Card atualizado e salvo!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleUploadImage = async (file) => {
    if (!activePost || !file) return
    setImportingImg(true)
    try {
      const res = await api.uploadImagePostBase(activePost.id, file)
      syncPostInList(res.post)
      notify('Sua imagem foi aplicada no card editorial!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setImportingImg(false)
    }
  }

  const handleImportLatestDownload = async () => {
    if (!activePost) return
    setImportingImg(true)
    try {
      const res = await api.importLatestDownloadForImagePost(activePost.id)
      syncPostInList(res.post)
      notify(`Imagem puxada de Downloads (${res.imported_file}) e aplicada no card!`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setImportingImg(false)
    }
  }

  const handleRegenImage = async (eng) => {
    if (!activePost) return
    setRegenImg(true)
    try {
      const res = await api.regenerateImagePostBase(activePost.id, eng)
      syncPostInList(res.post)
      notify(`Nova imagem aplicada (${res.post.image_engine})!`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setRegenImg(false)
    }
  }

  const handlePublish = async () => {
    if (!activePost) return
    setPublishing(true)
    try {
      // Garante que edições recentes da legenda/card estejam salvas antes de publicar
      await api.updateImagePost(activePost.id, {
        location_badge: activePost.location_badge,
        headline: activePost.headline,
        caption: activePost.caption,
        page_handle: activePost.page_handle,
        aspect_ratio: activePost.aspect_ratio,
        badge_color_hex: activePost.badge_color_hex,
      })
      const payload = {
        profile_id: selectedProfileId || activeProfile?.id || null,
        publish_now: publishMode === 'now',
        scheduled_for: publishMode === 'schedule' ? new Date(scheduledFor).toISOString() : null,
        export_only: publishMode === 'export',
      }
      const res = await api.publishImagePost(activePost.id, payload)
      if (res.post) syncPostInList(res.post)
      notify(res.message || 'Publicado com sucesso!')
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setPublishing(false)
    }
  }

  const handleDeletePost = async (pid) => {
    try {
      await api.deleteImagePost(pid)
      const next = posts.filter((x) => x.id !== pid)
      setPosts(next)
      if (activePost?.id === pid) setActivePost(next[0] || null)
      notify('Post excluído.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const copyText = (txt, label) => {
    if (!txt) return
    navigator.clipboard.writeText(txt)
    notify(`${label} copiado!`)
  }

  useEffect(() => {
    if (!watchingWeb?.postId) return
    let stopped = false
    const tick = async () => {
      try {
        const res = await api.captureImagePostNewDownload(watchingWeb.postId, {
          since_ts: watchingWeb.sinceTs,
          ignore_files: watchingWeb.ignoreFiles,
          source_label: watchingWeb.sourceTag,
        })
        if (!stopped && res?.captured && res?.post) {
          syncPostInList(res.post)
          setWatchingWeb(null)
          notify(`🎉 Imagem do ${watchingWeb.providerLabel} capturada automaticamente (${res.filename}) e montada no card!`)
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
  }, [watchingWeb])

  const launchWebAiWithAutoCapture = async (provider) => {
    if (!activePost) return
    const promptPt = (activePost.image_prompt_pt || '').trim()
    const promptEn = (activePost.image_prompt_en || '').trim()
    const chosenPrompt =
      provider === 'gemini' || provider === 'chatgpt'
        ? promptPt || promptEn
        : promptEn || promptPt
    const fullPrompt =
      provider === 'chatgpt'
        ? `Gere uma imagem fotográfica ultra-realista na proporção ${activePost.aspect_ratio || '4:5'} (sem nenhum texto, sem letras e sem marca d'água na imagem): ${chosenPrompt}`
        : `Gere uma imagem fotográfica ultra-realista na proporção ${activePost.aspect_ratio || '4:5'}, sem nenhum texto nem marca d'água: ${chosenPrompt}`

    try {
      await navigator.clipboard.writeText(fullPrompt)
    } catch {
      // ignora se navegador bloquear clipboard
    }

    let snap = { server_ts: Date.now() / 1000, files: [] }
    try {
      snap = await api.snapshotDownloads()
    } catch {
      // fallback timestamp
    }

    const meta = {
      chatgpt: {
        label: 'ChatGPT',
        tag: 'chatgpt_web',
        url: `https://chatgpt.com/?q=${encodeURIComponent(fullPrompt)}`,
      },
      gemini: {
        label: 'Gemini / Nano Banana PRO',
        tag: 'gemini_pro_web',
        url: 'https://gemini.google.com/app',
      },
      meta_ai: {
        label: 'Meta AI',
        tag: 'meta_ai_web',
        url: 'https://www.meta.ai/',
      },
    }[provider]

    setWatchingWeb({
      postId: activePost.id,
      providerLabel: meta.label,
      sourceTag: meta.tag,
      sinceTs: snap.server_ts,
      ignoreFiles: snap.files || [],
    })
    window.open(meta.url, '_blank', 'noopener,noreferrer')
    notify(
      provider === 'chatgpt'
        ? 'ChatGPT aberto com o prompt pronto! Aperte Enter, clique em Baixar na imagem e eu monto o card aqui automaticamente.'
        : `Prompt copiado e ${meta.label} aberto! Cole (Ctrl+V), gere a foto e clique em Baixar — eu capturo automaticamente!`
    )
  }

  const currentSuggestedPlaces = (() => {
    if (discoveredPlaces.length > 0) return discoveredPlaces
    if (countryCode === 'BR' || (continentId === 'BR' && !countryCode)) {
      if (brazilUf) {
        const st = brazilStates.find((s) => s.uf === brazilUf)
        return st?.places || []
      }
      return brazilStates.slice(0, 10).map((s) => s.places[0]).filter(Boolean)
    }
    if (!countryCode) {
      return filteredCountries
        .slice(0, 12)
        .filter((c) => c.places?.[0])
        .map((c) => ({
          place: c.places[0].place,
          region: c.name_pt,
          topic: c.places[0].topic,
          country_code: c.code,
        }))
    }
    return (selectedCountry.places || []).map((p) => ({
      place: p.place,
      region: selectedCountry.name_pt,
      topic: p.topic,
      country_code: selectedCountry.code,
    }))
  })()

  const cardImgUrl = activePost?.card_url
    ? `${activePost.card_url}?t=${encodeURIComponent(activePost.updated_at || '1')}`
    : null

  return (
    <div className="space-y-5">
      <PageGuideBanner
        storageKey="image_posts"
        accent="emerald"
        title="Crie cards editoriais virais de qualquer lugar do Brasil ou dos 195 países do mundo"
        subtitle="Fatos reais verificados na Wikipédia + fontes + prompts PT-BR/EN"
        steps={[
          {
            title: 'Escolha o País e o Lugar',
            desc: 'Filtre pelos 195 países (ou pelos 27 estados do Brasil em PT-BR), sorteie ou descubra pontos turísticos reais.',
          },
          {
            title: 'Gere o Post & a Foto',
            desc: 'O sistema busca os fatos verdadeiros com fontes e monta o card 4:5 — ou use sua conta ChatGPT/Gemini PRO com captura automática!',
          },
          {
            title: 'Baixe ou Agende no Facebook',
            desc: 'Edite manchete, cor da faixa ou legenda e publique/agende direto na nuvem da Meta sem metadados.',
          },
        ]}
        tip="No Brasil o idioma fica travado em Português-BR automaticamente. Em qualquer outro país você escolhe Português-BR ou Inglês — e sempre ganha prompts de imagem nos 2 idiomas!"
      />

    <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
      {/* Coluna Esquerda: Atlas Mundial (195 países + 27 estados BR) + Gerador + Lista */}
      <div className="xl:col-span-5 space-y-5">
        <div className="rounded-2xl bg-zinc-900/75 border border-zinc-800 p-5 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <Globe2 className="w-4 h-4 text-emerald-400" />
              Atlas Mundial ({atlas.total_countries || 195} Países)
            </h2>
            <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-emerald-950/70 border border-emerald-600/50 text-emerald-300">
              <ShieldCheck className="w-3 h-3" />
              Fatos + Fontes Reais
            </span>
          </div>

          {/* Filtro por Continente */}
          <div className="space-y-1.5">
            <label className="block text-xs text-zinc-400">
              1. Continente / Alcance
              <HelpTip
                title="Cobertura Mundial Completa"
                text="Filtre por continente ou selecione Brasil para explorar os 27 estados brasileiros com curiosidades 100% em Português-BR."
              />
            </label>
            <div className="flex flex-wrap gap-1.5">
              {(atlas.continents?.length
                ? atlas.continents
                : [
                    { id: 'BR', label: '🇧🇷 Brasil (27 Estados)' },
                    { id: 'ALL', label: '🌍 Mundo Todo' },
                  ]
              ).map((ct) => (
                <button
                  key={ct.id}
                  type="button"
                  onClick={() => {
                    setContinentId(ct.id)
                    setDiscoveredPlaces([])
                    setBrazilUf('')
                    if (ct.id === 'BR') {
                      setCountryCode('BR')
                      setActiveCountryCode('BR')
                      setLanguage('pt')
                    } else {
                      // Deixa país como "Todos deste continente/mundo" para Sortear explorar TODOS os países!
                      setCountryCode('')
                      const sample = allCountries.find((c) => (ct.id === 'ALL' ? c.code !== 'BR' : c.continent === ct.id) && c.places?.[0])
                      if (sample) {
                        setActiveCountryCode(sample.code)
                        setPlaceName(sample.places[0].place)
                        setRegionHint(sample.name_pt)
                        setTopicHint(sample.places[0].topic || '')
                      }
                    }
                  }}
                  className={`px-2 py-1 rounded-lg text-[11px] font-semibold border cursor-pointer transition-all ${
                    continentId === ct.id
                      ? 'bg-emerald-600/20 border-emerald-500 text-white'
                      : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  {ct.label}
                </button>
              ))}
            </div>
          </div>

          {/* Busca + Seletor de TODOS os 195 Países */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Buscar País (PT ou EN)</label>
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-zinc-500 absolute left-2.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={countrySearch}
                  onChange={(e) => {
                    setCountrySearch(e.target.value)
                    if (e.target.value.trim() && continentId !== 'ALL') setContinentId('ALL')
                  }}
                  placeholder="Ex.: Japão, Itália, Egito..."
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl pl-8 pr-2.5 py-2 text-xs text-white"
                />
              </div>
            </div>
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">
                País ({filteredCountries.length} exibidos)
              </label>
              <select
                value={countryCode}
                onChange={(e) => {
                  const code = e.target.value
                  setCountryCode(code)
                  setDiscoveredPlaces([])
                  setBrazilUf('')
                  if (!code) {
                    setActiveCountryCode(continentId === 'BR' ? 'BR' : '')
                    return
                  }
                  setActiveCountryCode(code)
                  const cObj = allCountries.find((x) => x.code === code)
                  if (cObj) {
                    if (code === 'BR') setLanguage('pt')
                    if (cObj.places?.[0]) {
                      setPlaceName(cObj.places[0].place)
                      setRegionHint(code === 'BR' ? 'Triângulo Mineiro • MG' : cObj.name_pt)
                      setTopicHint(cObj.places[0].topic || '')
                    } else {
                      setPlaceName(cObj.name_pt)
                      setRegionHint(cObj.name_pt)
                      setTopicHint('')
                    }
                  }
                }}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs text-white"
              >
                {continentId !== 'BR' && (
                  <option value="">
                    🌐 Todos os países ({continentId === 'ALL' ? 'Mundo Todo' : `${filteredCountries.length} neste continente`})
                  </option>
                )}
                {filteredCountries.map((c) => (
                  <option key={c.code} value={c.code}>
                    {c.flag} {c.name_pt}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Seletor dos 27 Estados do Brasil quando Brasil estiver selecionado */}
          {isBrazil && brazilStates.length > 0 && (
            <div>
              <label className="block text-[11px] text-emerald-300 mb-1">
                Estado Brasileiro (27 UFs · curiosidades locais em Português-BR)
              </label>
              <select
                value={brazilUf}
                onChange={(e) => {
                  const uf = e.target.value
                  setBrazilUf(uf)
                  setDiscoveredPlaces([])
                  const st = brazilStates.find((s) => s.uf === uf)
                  if (st?.places?.[0]) {
                    setPlaceName(st.places[0].place)
                    setRegionHint(`${st.name} • ${st.uf}`)
                    setTopicHint(st.places[0].topic || '')
                  }
                }}
                className="w-full bg-zinc-950 border border-emerald-700/50 rounded-xl px-3 py-2 text-xs text-white"
              >
                <option value="">🇧🇷 Todos os 27 Estados do Brasil</option>
                {brazilStates.map((st) => (
                  <option key={st.uf} value={st.uf}>
                    {st.uf} — {st.name} ({st.region})
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Descoberta Dinâmica + Sorteio de Pontos Turísticos Reais */}
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-1.5">
              <span className="text-[11px] text-zinc-400">
                Pontos turísticos & cidades reais ({selectedCountry.flag} {selectedCountry.name_pt}):
              </span>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  disabled={discovering}
                  onClick={handleDiscoverPlaces}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-sky-500/15 hover:bg-sky-500/25 border border-sky-500/40 text-sky-200 text-[11px] font-semibold cursor-pointer"
                  title="Pesquisa ao vivo na Wikipédia mais pontos turísticos e cidades curiosas neste país/estado"
                >
                  {discovering ? <Loader2 className="w-3 h-3 animate-spin" /> : <Compass className="w-3 h-3" />}
                  Descobrir Mais Lugares
                </button>
                <button
                  type="button"
                  disabled={randomizing}
                  onClick={handleRandomPlace}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/40 text-amber-200 text-[11px] font-semibold cursor-pointer"
                >
                  {randomizing ? <Loader2 className="w-3 h-3 animate-spin" /> : <Shuffle className="w-3 h-3" />}
                  Sortear
                </button>
              </div>
            </div>
            {currentSuggestedPlaces.length > 0 && (
              <div className="flex flex-wrap gap-1.5 max-h-28 overflow-y-auto pr-1">
                {currentSuggestedPlaces.map((item) => (
                  <button
                    key={`${item.place}_${item.region}`}
                    type="button"
                    onClick={() => {
                      setPlaceName(item.place)
                      setRegionHint(item.region || selectedCountry.name_pt)
                      setTopicHint(item.topic || '')
                      if (item.country_code) setActiveCountryCode(item.country_code)
                    }}
                    className={`px-2 py-1 rounded-lg text-[11px] border cursor-pointer ${
                      placeName === item.place
                        ? 'bg-violet-600/25 border-violet-500 text-white'
                        : 'bg-zinc-950 border-zinc-800 text-zinc-300 hover:border-zinc-600'
                    }`}
                  >
                    {item.place}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Campos do lugar */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Cidade / Lugar</label>
              <input
                type="text"
                value={placeName}
                onChange={(e) => setPlaceName(e.target.value)}
                placeholder="Ex.: Monte Alegre de Minas, Hallstatt..."
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Estado / Região / País</label>
              <input
                type="text"
                value={regionHint}
                onChange={(e) => setRegionHint(e.target.value)}
                placeholder="Ex.: Triângulo Mineiro • MG ou Áustria"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-white"
              />
            </div>
          </div>

          <div>
            <label className="block text-[11px] text-zinc-400 mb-1">
              Curiosidade / Foco opcional (deixe vazio para a IA escolher o fato mais marcante!)
            </label>
            <input
              type="text"
              value={topicHint}
              onChange={(e) => setTopicHint(e.target.value)}
              placeholder="Ex.: produção de abacaxi, arquitetura, culinária típica, recorde histórico..."
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-zinc-200"
            />
          </div>

          {/* Idioma + Formato + Arroba */}
          <div className="grid grid-cols-3 gap-2.5">
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Idioma do Post</label>
              <select
                value={isBrazil ? 'pt' : language}
                disabled={isBrazil}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs disabled:opacity-60"
              >
                <option value="pt">Português BR</option>
                {!isBrazil && <option value="en">English (Global)</option>}
              </select>
              {isBrazil && (
                <div className="text-[10px] text-emerald-400 mt-0.5">Brasil: sempre PT-BR</div>
              )}
            </div>
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Formato</label>
              <select
                value={aspectRatio}
                onChange={(e) => setAspectRatio(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs"
              >
                <option value="4:5">4:5 Feed (1080×1350)</option>
                <option value="1:1">1:1 Quadrado</option>
                <option value="9:16">9:16 Stories</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">@ da Página</label>
              <input
                type="text"
                value={pageHandle}
                onChange={(e) => setPageHandle(e.target.value)}
                placeholder="@guiaminas"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs"
              />
            </div>
          </div>

          {/* Cor da faixa + Fonte da imagem */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Cor da Faixa Local</label>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {(presets.badge_colors || []).map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => setBadgeColor(c.hex)}
                    title={c.label}
                    className={`w-7 h-7 rounded-lg border-2 cursor-pointer transition-transform ${
                      badgeColor === c.hex ? 'border-white scale-110' : 'border-zinc-700'
                    }`}
                    style={{ backgroundColor: c.hex }}
                  />
                ))}
              </div>
            </div>
            <div>
              <label className="block text-[11px] text-zinc-400 mb-1">Imagem Inicial</label>
              <select
                value={imageEngine}
                onChange={(e) => setImageEngine(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs"
              >
                <option value="auto">✨ Auto (Cloudflare/HF/Together/Nano Banana → Wiki → FLUX)</option>
                <option value="gemini_image">🍌 Google Nano Banana (Gemini API ou OpenRouter pré-pago)</option>
                <option value="gemini_pro_image">🍌 Google Nano Banana Pro (Máxima qualidade editorial)</option>
                <option value="cf_flux">⚡ Cloudflare FLUX.1-schnell (GRÁTIS 10k/dia · ~3s · sem cartão)</option>
                <option value="hf_flux">⚡ HuggingFace Multi-FLUX (Token GRÁTIS · ~3s · sem marca)</option>
                <option value="together_flux">⚡ Together AI FLUX.1-schnell (Ultra-rápido ~2s)</option>
                <option value="fal_nano_banana">🍌 Nano Banana via fal.ai (Pré-pago c/ teto fixo)</option>
                <option value="fal_flux">🖼️ fal.ai FLUX Dev (Chave pré-paga)</option>
                <option value="openai">🖼️ OpenAI GPT-Image-1 / DALL-E 3 (Chave)</option>
                <option value="flux">🎨 Pollinations FLUX IA (Grátis sem chave · 4:5 exato)</option>
                <option value="wikimedia">📸 Foto Real do Lugar (Wikimedia · grátis)</option>
                <option value="openverse">📷 Openverse Foto CC (Grátis)</option>
              </select>
            </div>
          </div>

          <button
            type="button"
            onClick={handleGenerate}
            disabled={generating}
            className="w-full inline-flex items-center justify-center gap-2 py-3 px-4 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 disabled:opacity-40 text-white text-sm font-semibold cursor-pointer shadow-lg shadow-emerald-600/20"
          >
            {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            {generating ? 'Pesquisando Fatos Reais e Montando Card...' : 'Pesquisar Fatos Reais & Gerar Post Editorial'}
          </button>
          <p className="text-[11px] text-zinc-500 leading-relaxed">
            Sempre gera <strong>prompts de imagem em Português-BR e Inglês</strong> para você também colar no{' '}
            <strong className="text-amber-300">Nano Banana / Gemini PRO</strong> e aplicar no card com 1 clique!
          </p>
        </div>

        {/* Lista de Posts de Imagem Salvos */}
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-xs font-semibold text-zinc-300 flex items-center gap-2">
              <BookOpen className="w-4 h-4 text-emerald-400" />
              Posts de Imagem Criados ({posts.length})
            </h3>
            <button
              type="button"
              disabled={syncingMeta}
              onClick={handleSyncMetaStatus}
              className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-zinc-950 hover:bg-zinc-800 border border-zinc-800 text-[10px] font-semibold text-sky-300 cursor-pointer"
              title="Verifica na Meta quais posts agendados já foram publicados de fato"
            >
              <RefreshCw className={`w-3 h-3 ${syncingMeta ? 'animate-spin' : ''}`} />
              Sincronizar Meta
            </button>
          </div>
          {posts.length > 0 && (
            <div className="flex flex-wrap gap-1">
              {[
                { id: 'all', label: `Todos (${posts.length})` },
                { id: 'unpublished', label: `Não Publ. (${posts.filter((x) => !x.published && !x.scheduled_meta).length})` },
                { id: 'scheduled', label: `Agendados (${posts.filter((x) => !x.published && x.scheduled_meta).length})` },
                { id: 'published', label: `Publicados (${posts.filter((x) => x.published).length})` },
              ].map((f) => (
                <button
                  key={f.id}
                  type="button"
                  onClick={() => setPostFilter(f.id)}
                  className={`px-2 py-1 rounded-lg text-[10px] font-semibold cursor-pointer ${
                    postFilter === f.id
                      ? 'bg-emerald-600 text-white'
                      : 'bg-zinc-950 border border-zinc-800 text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
          )}
          {posts.length === 0 ? (
            <p className="text-xs text-zinc-500 py-3 text-center">
              Nenhum post de imagem criado ainda. Escolha um lugar acima e gere seu primeiro card!
            </p>
          ) : (
            <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
              {posts
                .filter((p) => {
                  if (postFilter === 'published') return Boolean(p.published)
                  if (postFilter === 'scheduled') return !p.published && Boolean(p.scheduled_meta)
                  if (postFilter === 'unpublished') return !p.published && !p.scheduled_meta
                  return true
                })
                .map((p) => {
                const isAct = activePost?.id === p.id
                const schedLabel = p.scheduled_for
                  ? new Date(p.scheduled_for).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
                  : ''
                return (
                  <div
                    key={p.id}
                    onClick={() => setActivePost(p)}
                    className={`p-2.5 rounded-xl border flex items-center justify-between gap-2.5 cursor-pointer ${
                      isAct
                        ? 'bg-emerald-600/20 border-emerald-500'
                        : 'bg-zinc-950/70 border-zinc-800 hover:border-zinc-700'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      {p.card_url && (
                        <img
                          src={`${p.card_url}?t=${encodeURIComponent(p.updated_at || '1')}`}
                          alt={p.place_name}
                          className="w-10 h-12 object-cover rounded-lg border border-zinc-700 shrink-0"
                        />
                      )}
                      <div className="min-w-0">
                        <div className="text-xs font-semibold text-zinc-100 truncate">{p.location_badge || p.place_name}</div>
                        <div className="text-[11px] text-zinc-400 truncate">{p.headline}</div>
                        <div className="flex flex-wrap items-center gap-1.5 mt-0.5">
                          <span className="text-[10px] uppercase px-1.5 py-0.2 rounded bg-zinc-800 text-zinc-300">
                            {p.language === 'en' ? 'EN' : 'PT-BR'}
                          </span>
                          {p.published && (
                            <span className="text-[10px] font-semibold px-1.5 py-0.2 rounded bg-emerald-950/80 border border-emerald-600/50 text-emerald-300">
                              ✓ Publicado
                            </span>
                          )}
                          {!p.published && p.scheduled_meta && (
                            <span className="text-[10px] font-semibold px-1.5 py-0.2 rounded bg-sky-950/80 border border-sky-600/50 text-sky-300">
                              ☁️ Agendado Meta{schedLabel ? ` · ${schedLabel}` : ''}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation()
                        handleDeletePost(p.id)
                      }}
                      className="p-1.5 rounded-lg bg-red-950/50 hover:bg-red-900/60 text-red-300 cursor-pointer shrink-0"
                      title="Excluir post"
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

      {/* Coluna Direita: Preview do Card + Prompts PT/EN + Editor + Publicação */}
      <div className="xl:col-span-7 space-y-5">
        {!activePost ? (
          <div className="rounded-2xl bg-zinc-900/60 border border-zinc-800 py-16 px-6 text-center space-y-3">
            <ImageIcon className="w-10 h-10 text-emerald-500/60 mx-auto" />
            <p className="text-sm font-semibold text-zinc-200">
              Crie posts de imagem no estilo editorial viral com fatos reais e fontes
            </p>
            <p className="text-xs text-zinc-400 max-w-lg mx-auto leading-relaxed">
              Escolha um lugar do <strong className="text-emerald-300">Brasil (sempre PT-BR)</strong> ou de{' '}
              <strong className="text-sky-300">qualquer país do mundo (PT-BR ou Inglês)</strong>. Pesquisamos os fatos
              verdadeiros na Wikipédia, geramos legenda completa com fontes e montamos o card pronto para Facebook e Instagram!
            </p>
          </div>
        ) : (
          <>
            {/* Preview Visual + Ações de Imagem (Nano Banana PRO / Upload / Download) */}
            <div className="rounded-2xl bg-zinc-900/80 border border-zinc-800 p-5 grid grid-cols-1 md:grid-cols-12 gap-5 items-start">
              <div className="md:col-span-5 space-y-2.5">
                {activePost.published ? (
                  <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-950/80 border border-emerald-600/50 text-emerald-300 text-[11px] font-semibold">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    ✓ Publicado no Facebook
                  </div>
                ) : activePost.scheduled_meta ? (
                  <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-sky-950/80 border border-sky-600/50 text-sky-300 text-[11px] font-semibold">
                    <Cloud className="w-3.5 h-3.5" />
                    Agendado na Meta{activePost.scheduled_for ? ` · ${new Date(activePost.scheduled_for).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })}` : ''}
                  </div>
                ) : null}
                <div className="rounded-xl overflow-hidden border border-zinc-700 bg-black shadow-2xl">
                  {cardImgUrl ? (
                    <img src={cardImgUrl} alt={activePost.headline} className="w-full h-auto block" />
                  ) : (
                    <div className="aspect-[4/5] flex items-center justify-center text-xs text-zinc-500">
                      Sem preview
                    </div>
                  )}
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <a
                    href={`${activePost.card_url}?download=1`}
                    download={`${activePost.id}_editorial.jpg`}
                    className="inline-flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Baixar JPG
                  </a>
                  <button
                    type="button"
                    onClick={() => copyText(activePost.caption, 'Legenda completa')}
                    className="inline-flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer"
                  >
                    <Copy className="w-3.5 h-3.5" />
                    Copiar Legenda
                  </button>
                </div>
              </div>

              <div className="md:col-span-7 space-y-4">
                {/* Gerar com SUA conta logada (ChatGPT, Gemini Nano Banana PRO, Meta AI) + Captura Automática de Downloads */}
                <div className="rounded-xl bg-gradient-to-br from-emerald-950/40 via-zinc-950 to-amber-950/35 border border-emerald-600/45 p-3.5 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-emerald-200 flex items-center gap-1.5">
                      <Zap className="w-3.5 h-3.5 text-amber-400" />
                      Usar sua conta logada (0% API Key · Captura Automática ao Baixar!)
                    </span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                    <button
                      type="button"
                      onClick={() => launchWebAiWithAutoCapture('gemini')}
                      className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold cursor-pointer shadow-sm"
                    >
                      🍌 Gemini / Nano Banana PRO
                    </button>
                    <button
                      type="button"
                      onClick={() => launchWebAiWithAutoCapture('chatgpt')}
                      className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer shadow-sm"
                    >
                      🟢 ChatGPT (Prompt já vai preenchido!)
                    </button>
                    <button
                      type="button"
                      onClick={() => launchWebAiWithAutoCapture('meta_ai')}
                      className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold cursor-pointer shadow-sm"
                    >
                      🔵 Meta AI (Grátis)
                    </button>
                  </div>

                  {watchingWeb && watchingWeb.postId === activePost.id && (
                    <div className="rounded-lg bg-emerald-950/75 border border-emerald-500/60 px-3 py-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-emerald-100 animate-pulse">
                      <span className="flex items-center gap-2 font-semibold">
                        <Loader2 className="w-3.5 h-3.5 animate-spin text-emerald-300 shrink-0" />
                        Vigiando sua pasta Downloads ({watchingWeb.providerLabel}) — assim que clicar em Baixar na imagem lá, o card monta aqui sozinho!
                      </span>
                      <button
                        type="button"
                        onClick={() => setWatchingWeb(null)}
                        className="px-2 py-0.5 rounded bg-zinc-900 border border-zinc-700 text-zinc-200 hover:text-white cursor-pointer"
                      >
                        Cancelar
                      </button>
                    </div>
                  )}

                  <div className="flex flex-wrap gap-2 pt-1 border-t border-zinc-800/80">
                    <button
                      type="button"
                      disabled={importingImg}
                      onClick={handleImportLatestDownload}
                      className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-zinc-100 text-[11px] font-semibold cursor-pointer"
                    >
                      {importingImg ? <Loader2 className="w-3 h-3 animate-spin" /> : <Zap className="w-3 h-3 text-amber-400" />}
                      Puxar Última Foto de Downloads
                    </button>
                    <label className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-zinc-100 text-[11px] font-semibold cursor-pointer">
                      <Upload className="w-3 h-3" />
                      Subir Foto
                      <input
                        type="file"
                        accept=".png,.jpg,.jpeg,.webp"
                        onChange={(e) => {
                          const f = e.target.files?.[0]
                          e.target.value = ''
                          if (f) handleUploadImage(f)
                        }}
                        className="hidden"
                      />
                    </label>
                    <button
                      type="button"
                      disabled={regenImg}
                      onClick={() => handleRegenImage('gemini_image')}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-amber-200 text-[11px] font-semibold cursor-pointer"
                      title="Gerar via API (requer billing Google Cloud ou OpenRouter pré-pago)"
                    >
                      {regenImg ? <Loader2 className="w-3 h-3 animate-spin" /> : <Sparkles className="w-3 h-3" />}
                      Nano Banana API
                    </button>
                    <button
                      type="button"
                      disabled={regenImg}
                      onClick={() => handleRegenImage(imageEngine === 'auto' ? 'flux' : imageEngine)}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-300 text-[11px] font-semibold cursor-pointer"
                    >
                      {regenImg ? <Loader2 className="w-3 h-3 animate-spin" /> : <RefreshCw className="w-3 h-3" />}
                      Gerar c/ {imageEngine === 'auto' ? 'FLUX' : imageEngine}
                    </button>
                  </div>
                </div>

                {/* Prompts Prontos em Português-BR e Inglês */}
                <div className="grid grid-cols-1 gap-2.5">
                  <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] font-bold text-emerald-300">🇧🇷 Prompt da Imagem (Português-BR)</span>
                      <button
                        type="button"
                        onClick={() => copyText(activePost.image_prompt_pt, 'Prompt PT-BR')}
                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-600/20 hover:bg-emerald-600/35 border border-emerald-500/40 text-emerald-200 text-[10px] font-semibold cursor-pointer"
                      >
                        <Copy className="w-3 h-3" /> Copiar PT-BR
                      </button>
                    </div>
                    <textarea
                      rows={3}
                      value={activePost.image_prompt_pt || ''}
                      onChange={(e) => setActivePost({ ...activePost, image_prompt_pt: e.target.value })}
                      className="w-full bg-zinc-900/70 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-[11px] text-zinc-200"
                    />
                  </div>

                  <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] font-bold text-sky-300">🇺🇸 Image Prompt (English)</span>
                      <button
                        type="button"
                        onClick={() => copyText(activePost.image_prompt_en, 'Prompt Inglês')}
                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-sky-600/20 hover:bg-sky-600/35 border border-sky-500/40 text-sky-200 text-[10px] font-semibold cursor-pointer"
                      >
                        <Copy className="w-3 h-3" /> Copy EN
                      </button>
                    </div>
                    <textarea
                      rows={3}
                      value={activePost.image_prompt_en || ''}
                      onChange={(e) => setActivePost({ ...activePost, image_prompt_en: e.target.value })}
                      className="w-full bg-zinc-900/70 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-[11px] text-zinc-300"
                    />
                  </div>
                </div>

                {/* Fonte Verificada */}
                {activePost.verified_url && (
                  <div className="p-2.5 rounded-xl bg-emerald-950/30 border border-emerald-700/40 text-[11px] text-emerald-200 flex items-center justify-between gap-2">
                    <span className="truncate flex items-center gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                      Fato verificado na Wikipédia ({(activePost.sources || []).join(' · ')})
                    </span>
                    <a
                      href={activePost.verified_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-emerald-300 underline shrink-0"
                    >
                      Abrir Fonte <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>
                )}
              </div>
            </div>

            {/* Editor do Card + Legenda Verdadeira */}
            <div className="rounded-2xl bg-zinc-900/80 border border-zinc-800 p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-rose-400" />
                  Editar Textos do Card & Descrição Completa
                </h3>
                <button
                  type="button"
                  onClick={handleSaveAndRerender}
                  disabled={saving}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold cursor-pointer"
                >
                  {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
                  Salvar & Atualizar Card
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Faixa de Localização</label>
                  <input
                    type="text"
                    value={activePost.location_badge || ''}
                    onChange={(e) => setActivePost({ ...activePost, location_badge: e.target.value })}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs font-semibold uppercase"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">@ da Página</label>
                  <input
                    type="text"
                    value={activePost.page_handle || ''}
                    onChange={(e) => setActivePost({ ...activePost, page_handle: e.target.value })}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-zinc-400 mb-1">Cor da Faixa</label>
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {(presets.badge_colors || []).map((c) => (
                      <button
                        key={c.id}
                        type="button"
                        onClick={() => setActivePost({ ...activePost, badge_color_hex: c.hex })}
                        className={`w-6 h-6 rounded-md border-2 cursor-pointer ${
                          activePost.badge_color_hex === c.hex ? 'border-white scale-110' : 'border-zinc-700'
                        }`}
                        style={{ backgroundColor: c.hex }}
                      />
                    ))}
                  </div>
                </div>
              </div>

              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">Manchete Principal (sobre a imagem)</label>
                <input
                  type="text"
                  value={activePost.headline || ''}
                  onChange={(e) => setActivePost({ ...activePost, headline: e.target.value })}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs font-bold uppercase text-white"
                />
              </div>

              <div>
                <label className="block text-[11px] text-zinc-400 mb-1">
                  Descrição Verdadeira + Fontes + Hashtags (pronta para Facebook / Instagram)
                </label>
                <textarea
                  rows={10}
                  value={activePost.caption || ''}
                  onChange={(e) => setActivePost({ ...activePost, caption: e.target.value })}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-xs text-zinc-100 leading-relaxed"
                />
              </div>

              {/* Publicar ou Agendar Foto Direto no Facebook (Meta) */}
              <div className="rounded-xl bg-zinc-950 border border-zinc-800 p-4 space-y-3">
                <div className="text-xs font-semibold text-zinc-200 flex items-center gap-2">
                  <Send className="w-3.5 h-3.5 text-sky-400" />
                  Publicar ou Agendar Post de Imagem no Facebook (Meta)
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                  <select
                    value={selectedProfileId}
                    onChange={(e) => setSelectedProfileId(e.target.value)}
                    className="bg-zinc-900 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs"
                  >
                    <option value="">Página ativa ({activeProfile?.name || 'Exportar pacote'})</option>
                    {profiles.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} ({p.handle || 'sem @'})
                      </option>
                    ))}
                  </select>
                  <select
                    value={publishMode}
                    onChange={(e) => setPublishMode(e.target.value)}
                    className="bg-zinc-900 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs"
                  >
                    <option value="now">Publicar Agora no Facebook</option>
                    <option value="schedule">☁️ Agendar na Nuvem Meta (Facebook)</option>
                    <option value="export">Exportar Pacote Limpo (JPG + legenda.txt)</option>
                  </select>
                  {publishMode === 'schedule' ? (
                    <input
                      type="datetime-local"
                      value={scheduledFor}
                      onChange={(e) => setScheduledFor(e.target.value)}
                      className="bg-zinc-900 border border-zinc-800 rounded-xl px-2.5 py-2 text-xs"
                    />
                  ) : (
                    <button
                      type="button"
                      onClick={handlePublish}
                      disabled={publishing}
                      className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 disabled:opacity-40 text-white text-xs font-semibold cursor-pointer"
                    >
                      {publishing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
                      {publishMode === 'export' ? 'Exportar Pacote' : 'Publicar Foto'}
                    </button>
                  )}
                </div>
                {publishMode === 'schedule' && (
                  <button
                    type="button"
                    onClick={handlePublish}
                    disabled={publishing}
                    className="w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-sky-600 hover:bg-sky-500 disabled:opacity-40 text-white text-xs font-semibold cursor-pointer"
                  >
                    {publishing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Cloud className="w-4 h-4" />}
                    Agendar Foto na Nuvem da Meta (pode fechar o app!)
                  </button>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
    </div>
  )
}
