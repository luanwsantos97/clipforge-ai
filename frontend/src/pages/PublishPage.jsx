import { useEffect, useMemo, useState } from 'react'
import {
  CalendarClock,
  Send,
  Trash2,
  RefreshCw,
  CheckCircle2,
  Clock,
  AlertCircle,
  FolderCheck,
  Play,
  Loader2,
  HelpCircle,
  Eye,
  Film,
  Check,
  RotateCcw,
  Wrench,
  Sparkles,
  Cloud,
  ExternalLink,
  ShieldCheck,
  Music,
  Upload,
  Lock,
  Unlock,
  Image as ImageIcon,
  Wand2,
} from 'lucide-react'
import { api } from '../api/client'
import SocialConnectWizard from '../components/SocialConnectWizard'
import PageGuideBanner from '../components/PageGuideBanner'
import MusicLibraryModal from '../components/MusicLibraryModal'

function defaultLocalDatetime() {
  const d = new Date(Date.now() + 60 * 60 * 1000)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function getClipDisplayTitle(clip) {
  if (!clip) return 'Vídeo'
  const card = (clip.page_template?.header_text || '').trim()
  if (card) return card
  const kitTitle = (clip.publish_kit?.titles?.[0] || '').trim()
  if (kitTitle) return kitTitle
  return clip.title || clip.id
}

function computePresetCaption(clip, mode) {
  if (!clip) return ''
  if (mode === 'custom') return ''
  if (mode === 'card_text') {
    const card = (clip.page_template?.header_text || '').trim()
    if (card) return card
    const pkCap = (clip.publish_kit?.caption || '').trim()
    const pkTags = (clip.publish_kit?.hashtags || []).join(' ').trim()
    if (pkCap) return `${pkCap}${pkTags ? `\n\n${pkTags}` : ''}`
    return (clip.title || '').trim()
  }
  if (mode === 'publish_kit') {
    const pkCap = (clip.publish_kit?.caption || '').trim()
    const pkTags = (clip.publish_kit?.hashtags || []).join(' ').trim()
    if (pkCap || pkTags) return `${pkCap}${pkTags ? `\n\n${pkTags}` : ''}`.trim()
    return (clip.page_template?.header_text || clip.title || '').trim()
  }
  if (mode === 'viral_foreign') {
    if (clip.viral_caption?.caption) return String(clip.viral_caption.caption).trim()
    return (clip.page_template?.header_text || clip.title || '').trim()
  }
  if (mode === 'combined') {
    const parts = []
    if (clip.publish_kit?.caption) parts.push(String(clip.publish_kit.caption).trim())
    else if (clip.page_template?.header_text) parts.push(String(clip.page_template.header_text).trim())
    if (clip.viral_caption?.caption) parts.push(String(clip.viral_caption.caption).trim())
    return parts.join('\n\n')
  }
  return (clip.title || '').trim()
}

export default function PublishPage({
  settings,
  preselectedClipIds = [],
  preselectedClipId = null,
  clearPreselected,
  onSettingsUpdated,
  notify,
}) {
  const initialPreselected =
    preselectedClipIds && preselectedClipIds.length > 0
      ? preselectedClipIds
      : preselectedClipId
      ? [preselectedClipId]
      : []

  const [clips, setClips] = useState([])
  const [clipCategory, setClipCategory] = useState('all') // all | clips | full_video | ai_series
  const [jobs, setJobs] = useState([])
  const [queueTab, setQueueTab] = useState('all') // all | scheduled | published | error
  const [loading, setLoading] = useState(true)
  const [wizardOpen, setWizardOpen] = useState(false)
  const [wizardPlatform, setWizardPlatform] = useState('facebook')
  const [musicLibraryOpen, setMusicLibraryOpen] = useState(false)
  const [localProfiles, setLocalProfiles] = useState(settings?.viral?.profiles || [])
  const [selectedClips, setSelectedClips] = useState(initialPreselected)
  const [previewClipId, setPreviewClipId] = useState(initialPreselected[0] || null)
  const [profileId, setProfileId] = useState(
    settings?.viral?.active_profile_id || settings?.viral?.profiles?.[0]?.id || ''
  )
  const [selectedPlatforms, setSelectedPlatforms] = useState(['facebook'])
  const [captionMode, setCaptionMode] = useState('card_text')
  const [editedCaptions, setEditedCaptions] = useState({})
  const [scheduledFor, setScheduledFor] = useState(defaultLocalDatetime())
  const [intervalHours, setIntervalHours] = useState(3)
  const [scheduleMode, setScheduleMode] = useState('meta_native')
  const [safetyStatus, setSafetyStatus] = useState(null)
  const [bypassSafetyOnce, setBypassSafetyOnce] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [runningJobId, setRunningJobId] = useState(null)
  const [generatingViralCap, setGeneratingViralCap] = useState(false)

  // Capa Reels Instagram (respeita trava da página ou permite ajuste rápido)
  const [useIgCoverOverride, setUseIgCoverOverride] = useState(true)
  const [coverBusy, setCoverBusy] = useState(false)

  // Música opcional POR VÍDEO (marcada só nos vídeos desejados!)
  const [musicOptions, setMusicOptions] = useState({ uploaded: [], synth: [] })
  const [musicByClip, setMusicByClip] = useState({})
  const [uploadingMusic, setUploadingMusic] = useState(false)

  useEffect(() => {
    const incoming =
      preselectedClipIds && preselectedClipIds.length > 0
        ? preselectedClipIds
        : preselectedClipId
        ? [preselectedClipId]
        : []
    if (incoming.length > 0) {
      setSelectedClips(incoming)
      setPreviewClipId(incoming[0])
      if (clearPreselected) clearPreselected()
    }
  }, [preselectedClipIds, preselectedClipId])

  useEffect(() => {
    if (settings?.viral?.active_profile_id) {
      setProfileId(settings.viral.active_profile_id)
    }
  }, [settings?.viral?.active_profile_id])

  useEffect(() => {
    setLocalProfiles(settings?.viral?.profiles || [])
  }, [settings?.viral?.profiles])

  const profiles = localProfiles
  const activeProfileObj = profiles.find((p) => p.id === profileId) || profiles[0] || null

  // Pré-seleciona automaticamente a primeira plataforma já conectada da página ativa
  useEffect(() => {
    if (!activeProfileObj) return
    const connected = []
    if (activeProfileObj.fb_page_id && (activeProfileObj.fb_access_token || activeProfileObj.meta_access_token)) {
      connected.push('facebook')
    }
    if (activeProfileObj.ig_user_id && activeProfileObj.meta_access_token) {
      connected.push('instagram')
    }
    if (activeProfileObj.tiktok_access_token) {
      connected.push('tiktok')
    }
    if (activeProfileObj.yt_client_id && activeProfileObj.yt_refresh_token) {
      connected.push('youtube')
    }
    if (connected.length > 0) {
      setSelectedPlatforms([connected[0]])
    }
  }, [activeProfileObj?.id])

  const updateLocalProfile = (patch) => {
    if (!activeProfileObj) return
    setLocalProfiles((prev) =>
      prev.map((p) => (p.id === activeProfileObj.id ? { ...p, ...patch } : p))
    )
  }

  const saveWizardProfile = async () => {
    await api.updateSettings('viral', { profiles: localProfiles })
    if (onSettingsUpdated) await onSettingsUpdated()
    notify('Conexão salva com sucesso!')
  }

  const loadAll = async () => {
    setLoading(true)
    try {
      const [cRes, jRes, mRes] = await Promise.all([
        api.listClips(),
        api.listPublishJobs(),
        api.listPublishMusicOptions().catch(() => ({ uploaded: [], synth: [] })),
      ])
      const loadedClips = cRes.clips || []
      setClips(loadedClips)
      setJobs(jRes.jobs || [])
      setMusicOptions({ uploaded: mRes.uploaded || [], synth: mRes.synth || [] })
      if (loadedClips.length > 0) {
        setPreviewClipId((prev) =>
          prev && loadedClips.some((c) => c.id === prev) ? prev : loadedClips[0].id
        )
        setSelectedClips((prev) => {
          const valid = prev.filter((id) => loadedClips.some((c) => c.id === id))
          return valid.length > 0 ? valid : [loadedClips[0].id]
        })
      }
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  const clipById = useMemo(() => {
    const map = {}
    for (const c of clips) map[c.id] = c
    return map
  }, [clips])

  const previewClip =
    clipById[previewClipId] ||
    (selectedClips.length > 0 ? clipById[selectedClips[0]] : null) ||
    clips[0] ||
    null

  const getEffectiveCaption = (clip) => {
    if (!clip) return ''
    if (Object.prototype.hasOwnProperty.call(editedCaptions, clip.id)) {
      return editedCaptions[clip.id]
    }
    return computePresetCaption(clip, captionMode)
  }

  const handleGenerateFreshViralCaptions = async (targetIds = null, modeOverride = null) => {
    const ids = targetIds && targetIds.length > 0
      ? targetIds
      : previewClip
      ? [previewClip.id]
      : []
    if (ids.length === 0) return
    const effMode = modeOverride || captionMode
    setGeneratingViralCap(true)
    try {
      const updates = {}
      const clipPatches = {}
      for (const cid of ids) {
        const res = await api.generateViralCaption({})
        const capTxt = String(res?.caption || '').trim()
        if (!capTxt) continue
        clipPatches[cid] = res
        const clipObj = clipById[cid]
        if (effMode === 'combined' && clipObj) {
          const ptPart =
            (clipObj.publish_kit?.caption || '').trim() ||
            (clipObj.page_template?.header_text || '').trim()
          updates[cid] = ptPart ? `${ptPart}\n\n${capTxt}` : capTxt
        } else {
          updates[cid] = capTxt
        }
      }
      if (Object.keys(updates).length > 0) {
        setEditedCaptions((prev) => ({ ...prev, ...updates }))
        setClips((prev) =>
          prev.map((c) => (clipPatches[c.id] ? { ...c, viral_caption: clipPatches[c.id] } : c))
        )
        notify(
          ids.length > 1
            ? `Legendas virais únicas geradas para ${ids.length} vídeo(s)!`
            : 'Nova legenda viral gerada!'
        )
      }
    } catch (err) {
      notify(err.message || 'Falha ao gerar legenda viral.', 'error')
    } finally {
      setGeneratingViralCap(false)
    }
  }

  const handleChangePreset = async (newMode) => {
    setCaptionMode(newMode)
    if (newMode === 'custom') return
    const next = {}
    for (const c of clips) {
      next[c.id] = computePresetCaption(c, newMode)
    }
    setEditedCaptions(next)

    // Se o usuário escolheu Legenda Viral ou Combinado, garante que vídeos sem legenda viral (ou com modelo antigo) recebam a nova legenda na hora!
    if (newMode === 'viral_foreign' || newMode === 'combined') {
      const baseText = String(settings?.viral?.foreign_caption_base_text || '').trim()
      const baseTagMatch = baseText.match(/^#\S+/)
      const expectedTag = baseTagMatch ? baseTagMatch[0] : ''
      const activeIds =
        selectedClips.length > 0
          ? selectedClips
          : previewClip
          ? [previewClip.id]
          : []
      const needGen = activeIds.filter((cid) => {
        const c = clipById[cid]
        const cur = String(c?.viral_caption?.caption || '').trim()
        if (!cur) return true
        if (expectedTag && !cur.includes(expectedTag)) return true
        return false
      })
      if (needGen.length > 0) {
        await handleGenerateFreshViralCaptions(needGen, newMode)
      }
    }
  }

  const handleEditPreviewCaption = (text) => {
    if (!previewClip) return
    setEditedCaptions((prev) => ({ ...prev, [previewClip.id]: text }))
  }

  const applyCaptionToAllSelected = () => {
    if (!previewClip) return
    const text = getEffectiveCaption(previewClip)
    setEditedCaptions((prev) => {
      const next = { ...prev }
      for (const cid of selectedClips) next[cid] = text
      return next
    })
    notify(`Legenda aplicada aos ${selectedClips.length} vídeo(s) selecionado(s)!`)
  }

  const defaultMusicTrack =
    musicOptions.uploaded[0]?.filename || musicOptions.synth[0]?.id || 'synth:viagens'

  const getClipMusic = (clipId) => {
    const existing = musicByClip[clipId]
    if (existing) return existing
    return {
      enabled: false,
      track: defaultMusicTrack,
      volume: 0.38,
      replace_original_audio: false,
      audio_name: '',
    }
  }

  const updateClipMusic = (clipId, patch) => {
    setMusicByClip((prev) => ({
      ...prev,
      [clipId]: { ...getClipMusic(clipId), ...patch },
    }))
  }

  const applyMusicToAllSelected = (enabledFlag) => {
    if (!previewClip) return
    const cur = getClipMusic(previewClip.id)
    setMusicByClip((prev) => {
      const next = { ...prev }
      for (const cid of selectedClips) {
        next[cid] = { ...cur, enabled: enabledFlag }
      }
      return next
    })
    notify(
      enabledFlag
        ? `Música aplicada aos ${selectedClips.length} vídeo(s) selecionado(s)!`
        : `Música desmarcada em todos os ${selectedClips.length} vídeo(s) selecionado(s).`
    )
  }

  const handleQuickUploadMusic = async (e) => {
    const file = e.target.files?.[0]
    if (!file || !previewClip) return
    setUploadingMusic(true)
    try {
      const res = await api.uploadAudioTrack(file)
      const mRes = await api.listPublishMusicOptions().catch(() => null)
      if (mRes) setMusicOptions({ uploaded: mRes.uploaded || [], synth: mRes.synth || [] })
      const cleanLabel = (res.filename || file.name).replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ').trim()
      updateClipMusic(previewClip.id, {
        enabled: true,
        track: res.filename,
        audio_name: cleanLabel,
      })
      notify(`Música "${file.name}" adicionada e selecionada para este vídeo!`)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setUploadingMusic(false)
      e.target.value = ''
    }
  }

  const persistProfilePatch = async (patch, successMsg) => {
    if (!activeProfileObj) return
    const nextProfiles = localProfiles.map((p) =>
      p.id === activeProfileObj.id ? { ...p, ...patch } : p
    )
    setLocalProfiles(nextProfiles)
    await api.updateSettings('viral', { profiles: nextProfiles })
    if (onSettingsUpdated) await onSettingsUpdated()
    if (successMsg) notify(successMsg)
  }

  const handleQuickIgCoverUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file || !activeProfileObj) return
    if (activeProfileObj.ig_cover_locked) {
      notify('Destrave a capa (🔓) antes de trocar.', 'error')
      return
    }
    setCoverBusy(true)
    try {
      const res = await api.uploadProfileIgCover(activeProfileObj.id, file)
      const prevHist = Array.isArray(activeProfileObj.ig_cover_history) ? activeProfileObj.ig_cover_history : []
      const merged = [activeProfileObj.ig_cover_filename, ...prevHist].filter((f) => f && f !== res.cover_filename)
      await persistProfilePatch(
        {
          ig_cover_filename: res.cover_filename,
          ig_cover_enabled: true,
          ig_cover_history: [...new Set(merged)].slice(0, 10),
        },
        'Capa de Reels atualizada na página!'
      )
      setUseIgCoverOverride(true)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setCoverBusy(false)
      e.target.value = ''
    }
  }

  const handleQuickIgCoverGenerate = async () => {
    if (!activeProfileObj) return
    if (activeProfileObj.ig_cover_locked) {
      notify('Destrave a capa (🔓) antes de gerar outra.', 'error')
      return
    }
    setCoverBusy(true)
    try {
      const res = await api.generateProfileIgCover(activeProfileObj.id, {
        name: activeProfileObj.name,
        handle: activeProfileObj.handle,
        theme: activeProfileObj.theme || 'geral',
        custom_style: activeProfileObj.ig_cover_style || activeProfileObj.logo_style || '',
        provider: 'auto',
      })
      const prevHist = Array.isArray(activeProfileObj.ig_cover_history) ? activeProfileObj.ig_cover_history : []
      const merged = [activeProfileObj.ig_cover_filename, ...prevHist].filter((f) => f && f !== res.cover_filename)
      await persistProfilePatch(
        {
          ig_cover_filename: res.cover_filename,
          ig_cover_enabled: true,
          ig_cover_history: [...new Set(merged)].slice(0, 10),
        },
        `Capa 9:16 gerada (${res.source}) e salva na página!`
      )
      setUseIgCoverOverride(true)
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setCoverBusy(false)
    }
  }

  const toggleClip = (id) => {
    setSelectedClips((prev) => {
      const exists = prev.includes(id)
      const next = exists ? prev.filter((x) => x !== id) : [...prev, id]
      if (!exists) setPreviewClipId(id)
      return next
    })
  }

  const togglePlatform = (p) => {
    setSelectedPlatforms((prev) => {
      if (p === 'export_package') return ['export_package']
      const cleaned = prev.filter((x) => x !== 'export_package')
      if (cleaned.includes(p)) {
        const next = cleaned.filter((x) => x !== p)
        return next.length > 0 ? next : ['export_package']
      }
      return [...cleaned, p]
    })
  }

  const isPlatformConnected = (pid) => {
    if (!activeProfileObj) return false
    if (pid === 'instagram') return Boolean(activeProfileObj.ig_user_id && activeProfileObj.meta_access_token)
    if (pid === 'facebook') return Boolean(activeProfileObj.fb_page_id && (activeProfileObj.fb_access_token || activeProfileObj.meta_access_token))
    if (pid === 'tiktok') return Boolean(activeProfileObj.tiktok_access_token)
    if (pid === 'youtube') return Boolean(activeProfileObj.yt_client_id && activeProfileObj.yt_client_secret && activeProfileObj.yt_refresh_token)
    return true
  }

  useEffect(() => {
    const plat = selectedPlatforms.find((p) => p !== 'export_package') || 'instagram'
    api.getPublishSafetyStatus(profileId || '', plat).then(setSafetyStatus).catch(() => {})
  }, [profileId, selectedPlatforms, jobs.length])

  const handleSubmit = async (publishNow) => {
    if (selectedClips.length === 0) {
      notify('Selecione pelo menos 1 vídeo da biblioteca para publicar ou agendar.', 'error')
      return
    }
    setSubmitting(true)
    try {
      const captionsByClip = {}
      const effectiveMusicByClip = {}
      for (const cid of selectedClips) {
        const clip = clipById[cid]
        if (clip) captionsByClip[cid] = getEffectiveCaption(clip)
        const mcfg = musicByClip[cid]
        if (mcfg && mcfg.enabled && mcfg.track) {
          effectiveMusicByClip[cid] = mcfg
        }
      }
      const igCoverLocked = Boolean(activeProfileObj?.ig_cover_locked)
      const igCoverEnabledFinal = igCoverLocked
        ? true
        : Boolean(activeProfileObj?.ig_cover_filename || activeProfileObj?.ig_cover_url) && useIgCoverOverride
      const res = await api.createPublishJobs({
        clip_ids: selectedClips,
        profile_id: profileId || null,
        platform: selectedPlatforms[0] || 'facebook',
        platforms: selectedPlatforms,
        caption_mode: captionMode,
        custom_caption: selectedClips.length === 1 ? captionsByClip[selectedClips[0]] || '' : '',
        captions_by_clip: captionsByClip,
        scheduled_for: publishNow ? null : scheduledFor,
        interval_hours: Number(intervalHours || 0),
        publish_now: publishNow,
        schedule_mode: scheduleMode,
        ig_cover_enabled: selectedPlatforms.includes('instagram') ? igCoverEnabledFinal : null,
        ig_cover_filename: activeProfileObj?.ig_cover_filename || null,
        ig_cover_method: activeProfileObj?.ig_cover_method || 'auto',
        music_by_clip: Object.keys(effectiveMusicByClip).length > 0 ? effectiveMusicByClip : null,
        bypass_safety: Boolean(bypassSafetyOnce),
      })
      setBypassSafetyOnce(false)
      const hasErr = (res.jobs || []).some((j) => j.status === 'error')
      const hasMetaCloud = (res.jobs || []).some((j) => j.status === 'scheduled_meta')
      notify(
        hasErr
          ? 'Publicação/agendamento retornou erro — veja o detalhe na Fila ao lado.'
          : publishNow
          ? `${res.jobs.length} vídeo(s) publicado(s) com sucesso!`
          : hasMetaCloud
          ? `${res.jobs.length} agendamento(s) enviado(s) para os servidores da Meta! Já pode desligar o PC.`
          : `${res.jobs.length} vídeo(s) agendado(s) na fila!`,
        hasErr ? 'error' : 'success'
      )
      await loadAll()
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setSubmitting(false)
    }
  }

  const handleRunNow = async (jobId, forcePublishNow = false) => {
    setRunningJobId(jobId)
    try {
      const res = await api.runPublishJobNow(jobId, forcePublishNow)
      const st = res?.job?.status
      const ok = st !== 'error'
      notify(
        st === 'scheduled_meta'
          ? 'Reagendado na nuvem da Meta com sucesso!'
          : ok
          ? 'Publicação executada!'
          : 'Erro ao publicar/agendar — veja o detalhe no card.',
        ok ? 'success' : 'error'
      )
      await loadAll()
    } catch (err) {
      notify(err.message, 'error')
    } finally {
      setRunningJobId(null)
    }
  }

  const handleDeleteJob = async (jobId) => {
    try {
      await api.deletePublishJob(jobId)
      setJobs((prev) => prev.filter((j) => j.id !== jobId))
      notify('Item removido da agenda.')
    } catch (err) {
      notify(err.message, 'error')
    }
  }

  const openWizardFor = (plat = 'facebook') => {
    setWizardPlatform(plat === 'export_package' ? 'facebook' : plat)
    setWizardOpen(true)
  }

  const statusBadge = (status) => {
    const map = {
      published: {
        cls: 'bg-emerald-950/60 border-emerald-700 text-emerald-300',
        icon: CheckCircle2,
        label: 'Publicado',
      },
      ready_manual: {
        cls: 'bg-sky-950/60 border-sky-700 text-sky-300',
        icon: FolderCheck,
        label: 'Pacote Pronto',
      },
      scheduled_meta: {
        cls: 'bg-sky-950/70 border-sky-500/70 text-sky-200',
        icon: Cloud,
        label: 'Agendado na Meta ☁️',
      },
      scheduled: {
        cls: 'bg-amber-950/60 border-amber-700 text-amber-300',
        icon: Clock,
        label: 'Agendado (Local)',
      },
      publishing: {
        cls: 'bg-violet-950/60 border-violet-700 text-violet-300',
        icon: Loader2,
        label: 'Publicando...',
      },
      error: {
        cls: 'bg-red-950/60 border-red-700 text-red-300',
        icon: AlertCircle,
        label: 'Erro',
      },
    }
    const cfg = map[status] || map.scheduled
    const Icon = cfg.icon
    return (
      <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${cfg.cls}`}>
        <Icon className={`w-3 h-3 ${status === 'publishing' ? 'animate-spin' : ''}`} />
        {cfg.label}
      </span>
    )
  }

  return (
    <div className="space-y-5">
      <PageGuideBanner
        storageKey="publish"
        accent="sky"
        title="Pré-visualize, revise legendas e agende diretamente na nuvem da Meta"
        subtitle="Metadados removidos automaticamente antes de cada envio"
        steps={[
          {
            title: 'Escolha os Vídeos à Esquerda',
            desc: 'Marque um ou vários vídeos da Biblioteca e confira no player exatamente como vai sair.',
          },
          {
            title: 'Revise a Legenda & Horário',
            desc: 'Edite a legenda individual de cada vídeo, defina o horário inicial e o intervalo entre postagens (ex.: a cada 3 horas).',
          },
          {
            title: 'Agende na Nuvem Meta',
            desc: 'No Facebook Page, o agendamento sobe direto para os servidores da Meta — você pode fechar o app ou desligar o PC!',
          },
        ]}
        tip="Assim que o horário agendado na Meta passa, o vídeo muda sozinho para a aba Publicados e ganha o selo ✓ PUBLICADO na Biblioteca."
      />
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
      {/* Coluna principal: Selecionar Vídeos + Pré-visualização Real & Legenda Editável */}
      <div className="xl:col-span-7 space-y-5">
        {/* Bloco 1: Seletor Visual da Biblioteca */}
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-3.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <Film className="w-4 h-4 text-violet-400" />
              1. Escolha os Vídeos da Biblioteca
            </h2>
            <div className="flex flex-wrap items-center gap-1.5">
              {[
                { id: 'all', label: 'Todos' },
                { id: 'clips', label: 'Cortes' },
                { id: 'full_video', label: 'Adaptados' },
                { id: 'ai_series', label: 'Séries IA' },
                { id: 'downloaded', label: 'Baixados' },
              ].map((cat) => (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => setClipCategory(cat.id)}
                  className={`px-2 py-1 rounded-lg text-[11px] font-semibold cursor-pointer ${
                    clipCategory === cat.id
                      ? 'bg-violet-600 text-white'
                      : 'bg-zinc-800 text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  {cat.label}
                </button>
              ))}
              {clips.length > 1 && (
                <>
                  <button
                    type="button"
                    onClick={() =>
                      setSelectedClips(
                        clips
                          .filter((c) =>
                            clipCategory === 'all'
                              ? true
                              : clipCategory === 'clips'
                              ? !c.mode || c.mode === 'clips'
                              : c.mode === clipCategory
                          )
                          .map((c) => c.id)
                      )
                    }
                    className="px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-[11px] text-zinc-200 cursor-pointer"
                  >
                    Marcar Filtrados
                  </button>
                  <button
                    type="button"
                    onClick={() => setSelectedClips([])}
                    className="px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-[11px] text-zinc-400 cursor-pointer"
                  >
                    Limpar
                  </button>
                </>
              )}
              <span className="text-xs font-semibold text-violet-300 bg-violet-500/15 border border-violet-500/30 px-2.5 py-0.5 rounded-full">
                {selectedClips.length} selecionado(s)
              </span>
            </div>
          </div>

          {clips.length === 0 ? (
            <div className="rounded-xl bg-zinc-950 border border-zinc-800 p-8 text-center text-xs text-zinc-500">
              Nenhum vídeo encontrado na Biblioteca ainda. Crie ou adapte um vídeo primeiro em uma das Fábricas de Criação.
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 max-h-60 overflow-y-auto pr-1">
              {clips
                .filter((c) => {
                  if (clipCategory === 'all') return true
                  if (clipCategory === 'clips') return !c.mode || c.mode === 'clips'
                  return c.mode === clipCategory
                })
                .map((c) => {
                const checked = selectedClips.includes(c.id)
                const isPreviewing = previewClip?.id === c.id
                const displayTitle = getClipDisplayTitle(c)
                return (
                  <div
                    key={c.id}
                    onClick={() => setPreviewClipId(c.id)}
                    className={`flex items-center gap-3 p-2 rounded-xl border cursor-pointer transition-all ${
                      isPreviewing
                        ? 'bg-violet-600/15 border-violet-500 ring-1 ring-violet-500/40'
                        : checked
                        ? 'bg-zinc-900 border-violet-500/50'
                        : 'bg-zinc-950/70 border-zinc-800 hover:border-zinc-700'
                    }`}
                  >
                    {/* Thumbnail real 9:16 */}
                    <div className="relative w-12 h-20 rounded-lg overflow-hidden bg-black border border-zinc-800 shrink-0">
                      {c.thumb_url ? (
                        <img
                          src={c.thumb_url}
                          alt={displayTitle}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <div className="w-full h-full flex items-center justify-center text-zinc-600">
                          <Film className="w-4 h-4" />
                        </div>
                      )}
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation()
                          toggleClip(c.id)
                        }}
                        title={checked ? 'Desmarcar vídeo' : 'Selecionar vídeo para postar'}
                        className={`absolute top-1 left-1 w-5 h-5 rounded-md border flex items-center justify-center cursor-pointer ${
                          checked
                            ? 'bg-violet-600 border-violet-400 text-white'
                            : 'bg-black/70 border-zinc-500 text-transparent hover:border-white'
                        }`}
                      >
                        <Check className="w-3.5 h-3.5" />
                      </button>
                    </div>

                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="text-xs font-semibold text-zinc-100 line-clamp-2 leading-snug">
                        {displayTitle}
                      </div>
                      <div className="flex items-center gap-1.5 text-[11px] text-zinc-400 flex-wrap">
                        <span>{c.duration}s</span>
                        {c.published && (
                          <span className="px-1.5 py-0.2 rounded bg-emerald-950 border border-emerald-600/60 text-emerald-300 text-[10px] font-bold">
                            ✓ Publicado
                          </span>
                        )}
                        {!c.published && c.scheduled_meta && (
                          <span className="px-1.5 py-0.2 rounded bg-sky-950 border border-sky-600/60 text-sky-300 text-[10px] font-bold">
                            ☁️ Agendado
                          </span>
                        )}
                        {musicByClip[c.id]?.enabled && (
                          <span className="px-1.5 py-0.2 rounded bg-fuchsia-950 border border-fuchsia-600/60 text-fuchsia-200 text-[10px] font-bold">
                            🎵 Música
                          </span>
                        )}
                        {isPreviewing && (
                          <span className="inline-flex items-center gap-0.5 text-violet-300 font-medium">
                            <Eye className="w-3 h-3" /> Preview
                          </span>
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation()
                          toggleClip(c.id)
                        }}
                        className={`text-[11px] font-semibold px-2 py-0.5 rounded-md cursor-pointer ${
                          checked
                            ? 'bg-violet-600/30 text-violet-200'
                            : 'bg-zinc-800 text-zinc-300 hover:bg-zinc-700'
                        }`}
                      >
                        {checked ? '✓ Selecionado' : '+ Selecionar'}
                      </button>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>

        {/* Bloco 2: Pré-visualização EXATA do que será postado + Legenda Editável */}
        {previewClip && (
          <div className="rounded-2xl bg-zinc-900/80 border border-violet-500/30 p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold flex items-center gap-2">
                <Eye className="w-4 h-4 text-violet-400" />
                2. Pré-visualização Exata do Post
              </h2>
              {selectedClips.length > 1 && (
                <div className="flex flex-wrap gap-1">
                  {selectedClips.map((cid, idx) => (
                    <button
                      key={cid}
                      type="button"
                      onClick={() => setPreviewClipId(cid)}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold cursor-pointer ${
                        previewClip.id === cid
                          ? 'bg-violet-600 text-white'
                          : 'bg-zinc-800 text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      Vídeo {idx + 1}
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-12 gap-4 items-start">
              {/* Player real do vídeo que vai ser postado */}
              <div className="md:col-span-5">
                <div className="rounded-xl overflow-hidden bg-black border border-zinc-800 aspect-[9/16] max-h-[340px] mx-auto flex items-center justify-center">
                  <video
                    key={previewClip.id}
                    src={previewClip.video_url}
                    poster={previewClip.thumb_url || undefined}
                    controls
                    className="w-full h-full object-contain"
                  />
                </div>
              </div>

              {/* Cabeçalho da Página + Preset + Legenda Editável */}
              <div className="md:col-span-7 space-y-3">
                {activeProfileObj && (
                  <div className="flex items-center gap-2.5 p-2.5 rounded-xl bg-zinc-950 border border-zinc-800">
                    {activeProfileObj.avatar_url ? (
                      <img
                        src={activeProfileObj.avatar_url}
                        alt={activeProfileObj.name}
                        className="w-9 h-9 rounded-full object-cover border border-zinc-700"
                      />
                    ) : (
                      <div className="w-9 h-9 rounded-full bg-zinc-800 flex items-center justify-center text-xs font-bold text-zinc-300">
                        {(activeProfileObj.name || 'P').slice(0, 2).toUpperCase()}
                      </div>
                    )}
                    <div className="min-w-0 flex-1">
                      <div className="text-xs font-semibold text-zinc-100 truncate">
                        {activeProfileObj.name}
                      </div>
                      <div className="text-[11px] text-zinc-400 truncate">
                        {activeProfileObj.handle} · Destino:{' '}
                        <span className="text-violet-300 font-medium">
                          {selectedPlatforms.map((p) => p.toUpperCase()).join(' + ')}
                        </span>
                      </div>
                    </div>
                  </div>
                )}

                <div>
                  <label className="block text-xs text-zinc-400 mb-1">
                    Preencher legenda automaticamente a partir de:
                  </label>
                  <div className="flex flex-wrap gap-2">
                    <select
                      value={captionMode}
                      onChange={(e) => handleChangePreset(e.target.value)}
                      className="flex-1 min-w-[200px] bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-zinc-100"
                    >
                      <option value="card_text">Texto do Card / Título do Vídeo (recomendado)</option>
                      <option value="publish_kit">Kit de Publicação PT-BR + Hashtags</option>
                      <option value="viral_foreign">Descrição Viral em Outro Idioma (Japonês / #TV番組)</option>
                      <option value="combined">Combinado (PT-BR + Descrição Viral)</option>
                      <option value="custom">Texto livre (digitar manualmente)</option>
                    </select>
                    <button
                      type="button"
                      disabled={generatingViralCap}
                      onClick={() => {
                        setCaptionMode('viral_foreign')
                        handleGenerateFreshViralCaptions([previewClip.id], 'viral_foreign')
                      }}
                      title="Gera agora uma variação única da sua Legenda Viral (#TV番組) para este vídeo"
                      className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/40 text-amber-200 text-xs font-semibold cursor-pointer shrink-0 disabled:opacity-50"
                    >
                      {generatingViralCap ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <Sparkles className="w-3.5 h-3.5" />
                      )}
                      Gerar Legenda Viral
                    </button>
                  </div>
                </div>

                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="text-xs font-semibold text-zinc-200 flex items-center gap-1.5">
                      <Sparkles className="w-3.5 h-3.5 text-amber-400" />
                      Legenda EXATA que será publicada (pode editar!):
                    </label>
                    <span className="text-[11px] text-zinc-500">
                      {getEffectiveCaption(previewClip).length} caracteres
                    </span>
                  </div>
                  <textarea
                    rows={5}
                    value={getEffectiveCaption(previewClip)}
                    onChange={(e) => handleEditPreviewCaption(e.target.value)}
                    placeholder="Escreva ou ajuste aqui a legenda exata que vai sair na rede social..."
                    className="w-full bg-zinc-950 border border-zinc-700 focus:border-violet-500 focus:outline-none rounded-xl px-3 py-2.5 text-xs text-zinc-100 leading-relaxed"
                  />
                  {selectedClips.length > 1 && (
                    <div className="mt-1.5 flex flex-wrap items-center gap-3">
                      <button
                        type="button"
                        onClick={applyCaptionToAllSelected}
                        className="text-[11px] text-violet-300 hover:text-violet-200 underline cursor-pointer"
                      >
                        Aplicar esta mesma legenda para todos ({selectedClips.length})
                      </button>
                      <button
                        type="button"
                        disabled={generatingViralCap}
                        onClick={() => {
                          setCaptionMode('viral_foreign')
                          handleGenerateFreshViralCaptions(selectedClips, 'viral_foreign')
                        }}
                        className="text-[11px] text-amber-300 hover:text-amber-200 underline cursor-pointer disabled:opacity-50"
                      >
                        ✨ Gerar Legenda Viral Única para cada um dos {selectedClips.length} vídeos
                      </button>
                    </div>
                  )}
                </div>

                {/* Música opcional POR VÍDEO (marque só nos vídeos que quiser música!) */}
                {(() => {
                  const mcfg = getClipMusic(previewClip.id)
                  const isUploadedTrack =
                    mcfg.track && !String(mcfg.track).startsWith('synth:')
                  return (
                    <div className="rounded-xl bg-zinc-950/90 border border-zinc-800 p-3 space-y-2.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <label className="flex items-center gap-2 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={Boolean(mcfg.enabled)}
                            onChange={(e) =>
                              updateClipMusic(previewClip.id, { enabled: e.target.checked })
                            }
                            className="w-4 h-4 accent-fuchsia-500"
                          />
                          <span className="text-xs font-semibold text-fuchsia-200 flex items-center gap-1.5">
                            <Music className="w-3.5 h-3.5 text-fuchsia-400" />
                            Música / Áudio neste vídeo
                          </span>
                        </label>
                        <button
                          type="button"
                          onClick={() => setMusicLibraryOpen(true)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gradient-to-r from-fuchsia-600 to-pink-600 hover:from-fuchsia-500 hover:to-pink-500 text-white text-[11px] font-semibold shadow-sm cursor-pointer"
                        >
                          <Music className="w-3.5 h-3.5" />
                          Biblioteca &amp; Em Alta
                        </button>
                      </div>

                      {mcfg.enabled ? (
                        <div className="space-y-2.5 pt-2 border-t border-zinc-800/80">
                          {mcfg.cover_url && (
                            <div className="flex items-center gap-2.5 p-2 rounded-lg bg-fuchsia-950/25 border border-fuchsia-500/30">
                              <img
                                src={mcfg.cover_url}
                                alt=""
                                referrerPolicy="no-referrer"
                                className="w-9 h-9 rounded-lg object-cover shrink-0"
                              />
                              <div className="min-w-0 flex-1">
                                <div className="text-xs font-semibold text-white truncate">
                                  {mcfg.audio_name || mcfg.track}
                                </div>
                                <div className="text-[10px] text-fuchsia-300">
                                  {mcfg.replace_original_audio
                                    ? 'Substituindo áudio original do vídeo'
                                    : 'Mixando com o áudio original'}
                                </div>
                              </div>
                            </div>
                          )}
                          <div className="flex flex-wrap gap-2 items-center">
                            <select
                              value={mcfg.track}
                              onChange={(e) => {
                                const val = e.target.value
                                const foundSynth = musicOptions.synth.find((s) => s.id === val)
                                const cleanLabel = foundSynth
                                  ? foundSynth.name.replace(/^🎵\s*/, '').replace(/\s*\(Trilha Livre IA\)$/, '')
                                  : val.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ').trim()
                                updateClipMusic(previewClip.id, {
                                  track: val,
                                  audio_name: mcfg.audio_name || cleanLabel,
                                })
                              }}
                              className="flex-1 min-w-[180px] bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs text-zinc-100"
                            >
                              {musicOptions.uploaded.length > 0 && (
                                <optgroup label="Minhas Músicas / Áudios Enviados (MP3/WAV)">
                                  {musicOptions.uploaded.map((t) => (
                                    <option key={t.filename} value={t.filename}>
                                      🎧 {t.filename}
                                    </option>
                                  ))}
                                </optgroup>
                              )}
                              <optgroup label="Trilhas Livres de Direitos por Nicho (IA)">
                                {musicOptions.synth.map((s) => (
                                  <option key={s.id} value={s.id}>
                                    {s.name}
                                  </option>
                                ))}
                              </optgroup>
                            </select>

                            <label className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-fuchsia-600/20 hover:bg-fuchsia-600/30 border border-fuchsia-500/40 text-fuchsia-200 text-[11px] font-semibold cursor-pointer shrink-0">
                              {uploadingMusic ? (
                                <Loader2 className="w-3 h-3 animate-spin" />
                              ) : (
                                <Upload className="w-3 h-3" />
                              )}
                              + Subir MP3
                              <input
                                type="file"
                                accept=".mp3,.wav,.m4a,.ogg,.aac"
                                onChange={handleQuickUploadMusic}
                                className="hidden"
                              />
                            </label>
                          </div>

                          {mcfg.track && (
                            <div className="space-y-1">
                              <div className="text-[10px] text-fuchsia-300 font-semibold">
                                ▶ Ouvir prévia desta música antes de publicar:
                              </div>
                              <audio
                                key={mcfg.track}
                                controls
                                src={
                                  isUploadedTrack
                                    ? `/api/clips/studio/audio-tracks/${encodeURIComponent(mcfg.track)}`
                                    : `/api/publish/music-preview/synth/${encodeURIComponent(String(mcfg.track).replace(/^synth:/, ''))}`
                                }
                                className="w-full h-9"
                              />
                            </div>
                          )}

                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                            <div>
                              <label className="block text-[10px] text-zinc-400 mb-0.5">
                                Nome da faixa no rodapé do Reels (Instagram)
                              </label>
                              <input
                                type="text"
                                value={mcfg.audio_name || ''}
                                onChange={(e) =>
                                  updateClipMusic(previewClip.id, { audio_name: e.target.value })
                                }
                                placeholder="Ex.: Som Original · Paraíso Tropical"
                                className="w-full bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1.5 text-[11px]"
                              />
                            </div>
                            <div>
                              <label className="block text-[10px] text-zinc-400 mb-0.5">
                                Volume da música ({Math.round((mcfg.volume ?? 0.38) * 100)}%)
                              </label>
                              <input
                                type="range"
                                min="0.1"
                                max="1.2"
                                step="0.05"
                                value={mcfg.volume ?? 0.38}
                                onChange={(e) =>
                                  updateClipMusic(previewClip.id, { volume: Number(e.target.value) })
                                }
                                className="w-full accent-fuchsia-500 mt-1"
                              />
                            </div>
                          </div>

                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <label className="inline-flex items-center gap-1.5 text-[11px] text-zinc-300 cursor-pointer">
                              <input
                                type="checkbox"
                                checked={Boolean(mcfg.replace_original_audio)}
                                onChange={(e) =>
                                  updateClipMusic(previewClip.id, {
                                    replace_original_audio: e.target.checked,
                                  })
                                }
                                className="accent-fuchsia-500"
                              />
                              Substituir áudio original do vídeo
                            </label>
                            {selectedClips.length > 1 && (
                              <div className="flex items-center gap-2">
                                <button
                                  type="button"
                                  onClick={() => applyMusicToAllSelected(true)}
                                  className="text-[10px] text-fuchsia-300 hover:text-fuchsia-200 underline cursor-pointer"
                                >
                                  Aplicar a todos ({selectedClips.length})
                                </button>
                                <button
                                  type="button"
                                  onClick={() => applyMusicToAllSelected(false)}
                                  className="text-[10px] text-zinc-400 hover:text-zinc-200 underline cursor-pointer"
                                >
                                  Desmarcar todos
                                </button>
                              </div>
                            )}
                          </div>

                          <p className="text-[10px] text-zinc-500 leading-snug">
                            Nota: a API oficial da Meta bloqueia músicas comerciais do catálogo interno do app. Aqui o ClipForge embute sua música MP3 ou trilha livre direto no Reel e define o nome da faixa (<code>audio_name</code>) no Instagram.
                          </p>
                        </div>
                      ) : (
                        <p className="text-[11px] text-zinc-500">
                          Desmarcado — este vídeo vai ser publicado com o áudio original intacto (ou livre para você escolher música direto no app do Instagram se preferir).
                        </p>
                      )}
                    </div>
                  )
                })()}
              </div>
            </div>
          </div>
        )}

        {/* Bloco 3: Destino, Plataformas e Agendamento */}
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <CalendarClock className="w-4 h-4 text-violet-400" />
              3. Destino, Plataformas e Horário
            </h2>
            {activeProfileObj && (
              <button
                type="button"
                onClick={() => openWizardFor(selectedPlatforms[0] || 'facebook')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-sky-600/20 hover:bg-sky-600/30 border border-sky-500/40 text-sky-200 text-xs font-semibold cursor-pointer"
              >
                <HelpCircle className="w-3.5 h-3.5" />
                Conectar / Testar Contas
              </button>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Página de destino</label>
              <select
                value={profileId}
                onChange={(e) => setProfileId(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              >
                {profiles.length === 0 ? (
                  <option value="">Página padrão (crie em Páginas & Logos)</option>
                ) : (
                  profiles.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.handle})
                    </option>
                  ))
                )}
              </select>
            </div>

            <div>
              <label className="block text-xs text-zinc-400 mb-1">
                Plataformas (bolinha verde = conectada)
              </label>
              <div className="flex flex-wrap gap-1.5">
                {[
                  { id: 'facebook', label: 'Facebook Page' },
                  { id: 'instagram', label: 'Instagram Reels' },
                  { id: 'tiktok', label: 'TikTok' },
                  { id: 'youtube', label: 'YouTube Shorts' },
                  { id: 'export_package', label: 'Pacote MP4+TXT' },
                ].map((p) => {
                  const active = selectedPlatforms.includes(p.id)
                  const connected = isPlatformConnected(p.id)
                  return (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => togglePlatform(p.id)}
                      className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-xs font-semibold border cursor-pointer transition-all ${
                        active
                          ? 'bg-violet-600/20 border-violet-500 text-white'
                          : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      {p.id !== 'export_package' && (
                        <span
                          className={`w-2 h-2 rounded-full ${
                            connected ? 'bg-emerald-400' : 'bg-zinc-600'
                          }`}
                        />
                      )}
                      {p.label}
                    </button>
                  )
                })}
              </div>
            </div>
          </div>

          {/* Capa Padrão / Travada para Instagram Reels */}
          {selectedPlatforms.includes('instagram') && activeProfileObj && (
            <div className="rounded-xl bg-zinc-950 border border-fuchsia-500/35 p-3.5 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold text-fuchsia-200 flex items-center gap-1.5">
                  <ImageIcon className="w-3.5 h-3.5 text-fuchsia-400" />
                  Capa dos Reels do Instagram
                </span>
                {activeProfileObj.ig_cover_locked ? (
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-500/20 border border-amber-500/50 text-amber-200 text-[10px] font-bold">
                    <Lock className="w-3 h-3" />
                    Travada (sempre igual em todos os Reels)
                  </span>
                ) : (
                  <label className="inline-flex items-center gap-1.5 text-[11px] text-zinc-300 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={
                        Boolean(activeProfileObj.ig_cover_filename || activeProfileObj.ig_cover_url) &&
                        useIgCoverOverride
                      }
                      disabled={!activeProfileObj.ig_cover_filename && !activeProfileObj.ig_cover_url}
                      onChange={(e) => setUseIgCoverOverride(e.target.checked)}
                      className="accent-fuchsia-500"
                    />
                    Aplicar capa padrão neste envio
                  </label>
                )}
              </div>

              <div className="flex items-center gap-3">
                <div className="w-12 aspect-[9/16] rounded-lg bg-zinc-900 border border-zinc-800 overflow-hidden shrink-0 flex items-center justify-center">
                  {activeProfileObj.ig_cover_filename ? (
                    <img
                      src={`/api/viral/ig-cover/${activeProfileObj.ig_cover_filename}`}
                      alt="Capa Reels"
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <ImageIcon className="w-4 h-4 text-zinc-600" />
                  )}
                </div>

                <div className="flex-1 min-w-0 space-y-1.5">
                  <div className="flex flex-wrap gap-1.5">
                    <label
                      className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-[11px] font-semibold ${
                        activeProfileObj.ig_cover_locked ? 'opacity-40 pointer-events-none' : 'cursor-pointer'
                      }`}
                    >
                      <Upload className="w-3 h-3" />
                      Subir Capa
                      <input
                        type="file"
                        accept=".png,.jpg,.jpeg,.webp"
                        onChange={handleQuickIgCoverUpload}
                        className="hidden"
                      />
                    </label>
                    <button
                      type="button"
                      disabled={coverBusy || Boolean(activeProfileObj.ig_cover_locked)}
                      onClick={handleQuickIgCoverGenerate}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-fuchsia-600/25 hover:bg-fuchsia-600/35 border border-fuchsia-500/40 text-fuchsia-200 text-[11px] font-semibold disabled:opacity-40 cursor-pointer"
                    >
                      {coverBusy ? <Loader2 className="w-3 h-3 animate-spin" /> : <Wand2 className="w-3 h-3" />}
                      Gerar Capa IA
                    </button>
                    {activeProfileObj.ig_cover_filename && (
                      <button
                        type="button"
                        onClick={() =>
                          persistProfilePatch(
                            {
                              ig_cover_locked: !activeProfileObj.ig_cover_locked,
                              ig_cover_enabled: true,
                            },
                            activeProfileObj.ig_cover_locked
                              ? 'Capa destravada!'
                              : 'Capa travada como padrão fixo para todos os Reels desta página!'
                          )
                        }
                        className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] font-semibold border cursor-pointer ${
                          activeProfileObj.ig_cover_locked
                            ? 'bg-amber-600/25 border-amber-500/50 text-amber-200'
                            : 'bg-zinc-900 border-zinc-700 text-zinc-300 hover:bg-zinc-800'
                        }`}
                      >
                        {activeProfileObj.ig_cover_locked ? (
                          <>
                            <Unlock className="w-3 h-3" />
                            Destravar
                          </>
                        ) : (
                          <>
                            <Lock className="w-3 h-3" />
                            Travar para Sempre
                          </>
                        )}
                      </button>
                    )}
                  </div>
                  <p className="text-[10px] text-zinc-500">
                    {activeProfileObj.ig_cover_filename
                      ? 'A capa 1080×1920 é enviada via cover_url oficial da Meta (ou 1º frame automático se não houver página do Facebook vinculada).'
                      : 'Suba uma imagem ou gere com IA para padronizar todos os Reels desta página.'}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Modo de Agendamento: Nuvem Meta vs Local */}
          <div className="rounded-xl bg-zinc-950 border border-zinc-800 p-3.5 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-zinc-200 flex items-center gap-1.5">
                <Cloud className="w-3.5 h-3.5 text-sky-400" />
                Onde o agendamento deve rodar?
              </span>
              <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400">
                <ShieldCheck className="w-3.5 h-3.5" />
                Metadados removidos automaticamente
              </span>
            </div>

            {selectedPlatforms.includes('instagram') && !selectedPlatforms.includes('facebook') ? (
              <div className="p-3 rounded-xl bg-amber-950/35 border border-amber-600/45 text-[11px] text-amber-100 space-y-2">
                <div className="font-semibold text-xs text-amber-200">
                  💻 Fila Local para Instagram (limitação oficial da API da Meta)
                </div>
                <p className="leading-relaxed text-amber-100/85">
                  A API oficial do Instagram só libera <strong>publicação imediata</strong> (não aceita <code>scheduled_publish_time</code> na nuvem como o Facebook Page). Por isso, agendamentos do Instagram ficam na <strong>Fila Local</strong> (mantenha o ClipForge aberto no horário) ou clique em <strong>Publicar Agora</strong>.
                </p>
                <a
                  href="https://business.facebook.com/latest/content_calendar"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-600/30 hover:bg-amber-600/40 text-amber-100 font-semibold"
                >
                  Abrir Meta Business Suite <ExternalLink className="w-3 h-3" />
                </a>
              </div>
            ) : (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => setScheduleMode('meta_native')}
                    className={`p-2.5 rounded-xl border text-left cursor-pointer transition-all ${
                      scheduleMode === 'meta_native'
                        ? 'bg-sky-600/20 border-sky-500 text-sky-100'
                        : 'bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                    }`}
                  >
                    <div className="text-xs font-semibold">☁️ Nuvem da Meta (Facebook · PC pode desligar)</div>
                    <div className="text-[11px] opacity-80 mt-0.5">
                      Envia agora para o Planejador da Meta (Facebook Page · mín. 10 min)
                    </div>
                  </button>
                  <button
                    type="button"
                    onClick={() => setScheduleMode('local_app')}
                    className={`p-2.5 rounded-xl border text-left cursor-pointer transition-all ${
                      scheduleMode === 'local_app'
                        ? 'bg-violet-600/20 border-violet-500 text-violet-100'
                        : 'bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200'
                    }`}
                  >
                    <div className="text-xs font-semibold">💻 Fila Local do ClipForge</div>
                    <div className="text-[11px] opacity-80 mt-0.5">
                      Dispara no horário marcado enquanto o ClipForge estiver aberto
                    </div>
                  </button>
                </div>

                {scheduleMode === 'meta_native' && selectedPlatforms.includes('instagram') && (
                  <div className="p-2.5 rounded-lg bg-amber-950/35 border border-amber-700/40 text-[11px] text-amber-200 flex flex-wrap items-center justify-between gap-2">
                    <span>
                      <strong>Combo Facebook + Instagram:</strong> o Facebook sobe direto para a nuvem da Meta (PC pode desligar), enquanto o Instagram fica na fila local (limitação oficial da API Instagram).
                    </span>
                    <a
                      href="https://business.facebook.com/latest/content_calendar"
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-600/30 hover:bg-amber-600/40 text-amber-100 font-semibold shrink-0"
                    >
                      Meta Business Suite <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>
                )}
              </>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Data e hora inicial (para agendar)</label>
              <input
                type="datetime-local"
                value={scheduledFor}
                onChange={(e) => setScheduledFor(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">Intervalo entre vídeos no lote (horas)</label>
              <input
                type="number"
                min={0}
                max={168}
                value={intervalHours}
                onChange={(e) => setIntervalHours(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-sm"
              />
            </div>
          </div>

          {safetyStatus && (
            <div
              className={`rounded-xl border px-3.5 py-2.5 text-[11px] flex flex-wrap items-center justify-between gap-2 ${
                safetyStatus.enabled
                  ? 'bg-emerald-950/25 border-emerald-500/35 text-emerald-100'
                  : 'bg-zinc-950 border-zinc-800 text-zinc-400'
              }`}
            >
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="font-semibold inline-flex items-center gap-1.5">
                  <ShieldCheck className={`w-3.5 h-3.5 ${safetyStatus.enabled ? 'text-emerald-400' : 'text-zinc-500'}`} />
                  {safetyStatus.enabled ? 'Modo Proteção Ativo' : 'Modo Proteção Desativado'}
                </span>
                {safetyStatus.enabled && (
                  <>
                    {safetyStatus.warmup_mode && (
                      <span className="px-1.5 py-0.5 rounded bg-amber-500/20 border border-amber-500/40 text-amber-200 text-[10px] font-bold">
                        🌱 Aquecimento (Página Nova)
                      </span>
                    )}
                    <span className="text-zinc-300">
                      Hoje: <strong>{safetyStatus.today_count}</strong>
                      {safetyStatus.daily_limit > 0 ? `/${safetyStatus.daily_limit}` : ''}
                    </span>
                    {safetyStatus.human_jitter_enabled && (
                      <span className="text-zinc-400">Jitter +{safetyStatus.jitter_max_minutes}m</span>
                    )}
                    {safetyStatus.quiet_hours_enabled && (
                      <span className="text-zinc-400">
                        Pausa {String(safetyStatus.quiet_start_hour).padStart(2, '0')}h–{String(safetyStatus.quiet_end_hour).padStart(2, '0')}h
                      </span>
                    )}
                    {safetyStatus.min_interval_minutes > 0 && (
                      <span className="text-zinc-400">Mín. {safetyStatus.min_interval_minutes}m entre posts</span>
                    )}
                  </>
                )}
              </div>
              {safetyStatus.enabled && (
                <label className="inline-flex items-center gap-1.5 text-[10px] text-zinc-400 hover:text-zinc-200 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={bypassSafetyOnce}
                    onChange={(e) => setBypassSafetyOnce(e.target.checked)}
                    className="accent-amber-500"
                  />
                  Liberar só desta vez
                </label>
              )}
            </div>
          )}

          <div className="flex flex-wrap gap-2 pt-1">
            <button
              type="button"
              onClick={() => handleSubmit(false)}
              disabled={submitting || selectedClips.length === 0}
              className="flex-1 inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl bg-violet-600 hover:bg-violet-500 disabled:opacity-40 text-white text-sm font-semibold cursor-pointer"
            >
              <CalendarClock className="w-4 h-4" />
              Agendar na Fila ({selectedClips.length})
            </button>
            <button
              type="button"
              onClick={() => handleSubmit(true)}
              disabled={submitting || selectedClips.length === 0}
              className="inline-flex items-center justify-center gap-2 py-2.5 px-5 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 text-white text-sm font-semibold cursor-pointer"
            >
              {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              Publicar Agora ({selectedClips.length})
            </button>
          </div>
        </div>
      </div>

      {/* Coluna Direita: Fila de Publicações separada por status */}
      {(() => {
        const scheduledJobs = jobs.filter((j) => ['scheduled', 'scheduled_meta', 'publishing'].includes(j.status))
        const publishedJobs = jobs.filter((j) => ['published', 'ready_manual'].includes(j.status))
        const errorJobs = jobs.filter((j) => j.status === 'error')
        const visibleJobs =
          queueTab === 'scheduled'
            ? scheduledJobs
            : queueTab === 'published'
            ? publishedJobs
            : queueTab === 'error'
            ? errorJobs
            : jobs

        const handleClearTab = async () => {
          if (visibleJobs.length === 0) return
          if (!window.confirm(`Remover os ${visibleJobs.length} item(ns) desta aba?`)) return
          const sts =
            queueTab === 'error'
              ? ['error']
              : queueTab === 'published'
              ? ['published', 'ready_manual']
              : []
          if (sts.length > 0) {
            await api.clearPublishJobs(sts)
          } else {
            for (const item of visibleJobs) {
              try {
                await api.deletePublishJob(item.id)
              } catch {
                // ignora
              }
            }
          }
          await loadAll()
          notify('Itens removidos da fila.')
        }

        const handleClearPublishedGlobal = async () => {
          if (publishedJobs.length === 0) return
          await api.clearPublishJobs(['published', 'ready_manual'])
          await loadAll()
          notify('Publicados removidos da fila!')
        }

        return (
          <div className="xl:col-span-5 rounded-2xl bg-zinc-900/70 border border-zinc-800 p-5 space-y-4 h-fit">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold">Fila de Publicações ({jobs.length})</h2>
              <div className="flex flex-wrap items-center gap-1.5">
                {publishedJobs.length > 0 && (
                  <button
                    type="button"
                    onClick={handleClearPublishedGlobal}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-emerald-950/60 hover:bg-emerald-900/60 border border-emerald-700/50 text-emerald-200 text-xs cursor-pointer"
                  >
                    <Trash2 className="w-3 h-3" />
                    Limpar Publicados ({publishedJobs.length})
                  </button>
                )}
                {queueTab === 'error' && errorJobs.length > 0 && (
                  <button
                    type="button"
                    onClick={handleClearTab}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-red-950/60 hover:bg-red-900/60 text-red-200 text-xs cursor-pointer"
                  >
                    <Trash2 className="w-3 h-3" />
                    Limpar Erros ({errorJobs.length})
                  </button>
                )}
                <button
                  type="button"
                  onClick={loadAll}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-xs cursor-pointer"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
                  Atualizar
                </button>
              </div>
            </div>

            {/* Abas de separação clara por status */}
            <div className="grid grid-cols-4 gap-1 p-1 rounded-xl bg-zinc-950 border border-zinc-800">
              {[
                { id: 'all', label: 'Todos', count: jobs.length, activeCls: 'bg-violet-600 text-white' },
                { id: 'scheduled', label: 'Agendados', count: scheduledJobs.length, activeCls: 'bg-sky-600 text-white' },
                { id: 'published', label: 'Publicados', count: publishedJobs.length, activeCls: 'bg-emerald-600 text-white' },
                { id: 'error', label: 'Erros', count: errorJobs.length, activeCls: 'bg-red-600 text-white' },
              ].map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setQueueTab(t.id)}
                  className={`py-1.5 px-2 rounded-lg text-[11px] font-semibold cursor-pointer transition-all text-center ${
                    queueTab === t.id ? t.activeCls : 'text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  {t.label} ({t.count})
                </button>
              ))}
            </div>

            <div className="space-y-3 max-h-[720px] overflow-y-auto pr-1">
              {visibleJobs.length === 0 ? (
                <div className="py-16 text-center text-xs text-zinc-500">
                  {queueTab === 'all'
                    ? 'Nenhuma publicação na fila ainda. Selecione seus vídeos à esquerda (ou pela Biblioteca), revise o preview e publique ou agende!'
                    : 'Nenhum item nesta categoria.'}
                </div>
              ) : (
                visibleJobs.map((job) => {
              const matchedClip = clipById[job.clip_id]
              const thumb = job.thumb_url || matchedClip?.thumb_url
              const title = job.clip_title || getClipDisplayTitle(matchedClip) || job.clip_id
              const isPermErr =
                job.status === 'error' &&
                /permiss|(#100)|OAuthException|token|Meta/i.test(job.message || '')
              return (
                <div
                  key={job.id}
                  className="rounded-xl bg-zinc-950/80 border border-zinc-800 p-3.5 space-y-2.5"
                >
                  <div className="flex items-start gap-3">
                    {thumb && (
                      <img
                        src={thumb}
                        alt={title}
                        className="w-11 h-16 rounded-lg object-cover border border-zinc-800 shrink-0 bg-black"
                      />
                    )}
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="text-xs font-semibold text-zinc-100 truncate">
                            {job.page_name} · {job.platform.toUpperCase()}
                          </div>
                          <div className="text-[11px] text-zinc-300 truncate">{title}</div>
                          <div className="text-[10px] text-zinc-500">
                            {new Date(job.scheduled_for).toLocaleString('pt-BR')}
                          </div>
                          {Array.isArray(job.safety_notes) && job.safety_notes.length > 0 && (
                            <div className="inline-flex items-center gap-1 mt-0.5 px-1.5 py-0.5 rounded bg-emerald-950/60 border border-emerald-700/40 text-emerald-300 text-[9px]">
                              <ShieldCheck className="w-2.5 h-2.5 shrink-0" />
                              {job.safety_notes.join(' · ')}
                            </div>
                          )}
                        </div>
                        {statusBadge(job.status)}
                      </div>
                    </div>
                  </div>

                  {job.caption && (
                    <div className="p-2.5 rounded-lg bg-zinc-900/90 border border-zinc-800/80 text-[11px] text-zinc-300 whitespace-pre-wrap line-clamp-4">
                      {job.caption}
                    </div>
                  )}

                  <div
                    className={`text-[11px] break-words leading-relaxed ${
                      job.status === 'error'
                        ? 'p-2.5 rounded-lg bg-red-950/40 border border-red-900/60 text-red-200'
                        : 'text-zinc-400'
                    }`}
                  >
                    {job.message}
                  </div>

                  <div className="flex flex-wrap items-center justify-end gap-2 pt-1">
                    {isPermErr && activeProfileObj && (
                      <button
                        type="button"
                        onClick={() => openWizardFor((job.platforms?.[0] || 'facebook'))}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-sky-600/20 hover:bg-sky-600/30 border border-sky-500/40 text-sky-200 text-xs cursor-pointer"
                      >
                        <Wrench className="w-3 h-3" />
                        Corrigir Conexão
                      </button>
                    )}
                    {job.status === 'error' && (() => {
                      const isFutureFb =
                        (job.platforms || []).length === 1 &&
                        (job.platforms || [])[0] === 'facebook' &&
                        new Date(job.scheduled_for).getTime() > Date.now() + 10 * 60 * 1000
                      return (
                        <button
                          type="button"
                          onClick={() => handleRunNow(job.id, false)}
                          disabled={runningJobId === job.id}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-sky-600/20 hover:bg-sky-600/30 border border-sky-500/40 text-sky-200 text-xs cursor-pointer"
                        >
                          {runningJobId === job.id ? (
                            <Loader2 className="w-3 h-3 animate-spin" />
                          ) : isFutureFb ? (
                            <Cloud className="w-3 h-3" />
                          ) : (
                            <RotateCcw className="w-3 h-3" />
                          )}
                          {isFutureFb ? 'Reagendar na Meta' : 'Tentar Novamente'}
                        </button>
                      )
                    })()}
                    {job.status === 'scheduled' && (
                      <button
                        type="button"
                        onClick={() => handleRunNow(job.id, true)}
                        disabled={runningJobId === job.id}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-600/40 text-emerald-200 text-xs cursor-pointer"
                      >
                        {runningJobId === job.id ? (
                          <Loader2 className="w-3 h-3 animate-spin" />
                        ) : (
                          <Play className="w-3 h-3" />
                        )}
                        Disparar Agora
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => handleDeleteJob(job.id)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-red-950/60 hover:bg-red-900/60 text-red-300 text-xs cursor-pointer"
                    >
                      <Trash2 className="w-3 h-3" />
                      Remover
                    </button>
                  </div>
                </div>
              )
            })
          )}
            </div>
          </div>
        )
      })()}

      {wizardOpen && activeProfileObj && (
        <SocialConnectWizard
          profile={activeProfileObj}
          initialPlatform={wizardPlatform}
          onUpdateProfile={updateLocalProfile}
          onSaveAll={saveWizardProfile}
          onClose={() => setWizardOpen(false)}
          notify={notify}
        />
      )}

      <MusicLibraryModal
        open={musicLibraryOpen}
        onClose={() => setMusicLibraryOpen(false)}
        currentTrack={previewClip ? getClipMusic(previewClip.id).track : ''}
        initialReplaceOriginal={true}
        notify={notify}
        onSelectTrack={({ track, audioName, coverUrl, replaceOriginal, volume, tracks }) => {
          if (tracks) {
            setMusicOptions((prev) => ({ ...prev, uploaded: tracks }))
          }
          if (previewClip) {
            updateClipMusic(previewClip.id, {
              enabled: true,
              track,
              audio_name: audioName || '',
              cover_url: coverUrl || '',
              replace_original_audio: Boolean(replaceOriginal),
              volume: volume ?? (replaceOriginal ? 0.92 : 0.38),
            })
          }
        }}
      />
    </div>
    </div>
  )
}
