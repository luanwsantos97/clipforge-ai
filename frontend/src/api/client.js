const API_BASE = ''

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options)
  if (!res.ok) {
    let detail = `Erro HTTP ${res.status}`
    try {
      const data = await res.json()
      if (data?.detail) detail = data.detail
    } catch {
      // ignore
    }
    throw new Error(detail)
  }
  const ct = res.headers.get('content-type') || ''
  if (ct.includes('application/json')) return res.json()
  return res
}

export const api = {
  getHealth: () => request('/api/health'),
  restartServer: () => request('/api/system/restart', { method: 'POST' }),
  shutdownServer: () => request('/api/system/shutdown', { method: 'POST' }),
  startVideoDownloads: (payload) =>
    request('/api/downloader/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {}),
    }),
  getDownloaderStatus: () => request('/api/downloader/status'),
  clearDownloaderHistory: () => request('/api/downloader/clear', { method: 'POST' }),
  listAutomations: () => request('/api/automations'),
  createAutomation: (payload) =>
    request('/api/automations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {}),
    }),
  updateAutomation: (ruleId, payload) =>
    request(`/api/automations/${encodeURIComponent(ruleId)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {}),
    }),
  deleteAutomation: (ruleId) =>
    request(`/api/automations/${encodeURIComponent(ruleId)}`, { method: 'DELETE' }),
  runAutomationNow: (ruleId) =>
    request(`/api/automations/${encodeURIComponent(ruleId)}/run-now`, { method: 'POST' }),
  getPresets: () => request('/api/presets'),
  getSettings: () => request('/api/settings'),
  getCookiesStatus: () => request('/api/settings/cookies-status'),
  uploadCookiesFile: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request('/api/settings/cookies-upload', { method: 'POST', body: fd })
  },
  deleteCookiesFile: () => request('/api/settings/cookies-file', { method: 'DELETE' }),
  updateSettings: (section, body) =>
    request(`/api/settings/${section}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
  testAI: (body) =>
    request('/api/settings/ai/test', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body || {}),
    }),
  getOllamaModels: (url) =>
    request(`/api/settings/ai/ollama-models${url ? `?url=${encodeURIComponent(url)}` : ''}`),
  getGeminiModels: (apiKey) =>
    request('/api/settings/ai/gemini-models', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ api_key: apiKey || '' }),
    }),

  uploadBrandLogo: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request('/api/settings/brand/logo', { method: 'POST', body: fd })
  },
  deleteBrandLogo: () => request('/api/settings/brand/logo', { method: 'DELETE' }),

  uploadMedia: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request('/api/media/upload', { method: 'POST', body: fd })
  },
  generatePreviewFrame: (source, timestamp = null) =>
    request('/api/media/preview-frame', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ source, timestamp }),
    }),

  startPipeline: (payload) =>
    request('/api/pipeline/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  stopPipeline: () => request('/api/pipeline/stop', { method: 'POST' }),
  getPipelineStatus: () => request('/api/pipeline/status'),

  listClips: () => request('/api/clips'),
  getClipWaveform: (clipId, bars = 180) =>
    request(`/api/clips/${encodeURIComponent(clipId)}/waveform?bars=${bars}`),
  transcribeClip: (clipId, payload = {}) =>
    request(`/api/clips/${encodeURIComponent(clipId)}/transcribe`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateClipSubtitles: (clipId, segments, studio = null, burn = true) =>
    request(`/api/clips/${clipId}/subtitles`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ segments, studio, burn }),
    }),
  reprocessClip: (clipId, payload) =>
    request(`/api/clips/${clipId}/reprocess`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  studioEditClip: (clipId, payload) =>
    request(`/api/clips/${clipId}/studio-edit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  listAudioTracks: () => request('/api/clips/studio/audio-tracks'),
  uploadAudioTrack: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request('/api/clips/studio/audio-tracks', { method: 'POST', body: fd })
  },
  deleteAudioTrack: (filename) =>
    request(`/api/clips/studio/audio-tracks/${encodeURIComponent(filename)}`, { method: 'DELETE' }),
  listTtsVoices: () => request('/api/clips/studio/tts-voices'),
  previewTts: (payload) =>
    request('/api/clips/studio/tts-preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  exportClips: (clipIds) =>
    request('/api/clips/export', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ clip_ids: clipIds }),
    }),
  bulkDeleteClips: (clipIds) =>
    request('/api/clips/bulk-delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ clip_ids: clipIds }),
    }),
  deleteClip: (clipId) => request(`/api/clips/${clipId}`, { method: 'DELETE' }),

  getEnvironment: () => request('/api/environment'),
  clearCache: () => request('/api/environment/clear-cache', { method: 'POST' }),

  uploadProfileAvatar: (profileId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/api/viral/profiles/${encodeURIComponent(profileId)}/avatar`, {
      method: 'POST',
      body: fd,
    })
  },
  generateProfileLogo: (profileId, payload) =>
    request(`/api/viral/profiles/${encodeURIComponent(profileId)}/generate-logo`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {}),
    }),
  uploadProfileIgCover: (profileId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/api/viral/profiles/${encodeURIComponent(profileId)}/ig-cover`, {
      method: 'POST',
      body: fd,
    })
  },
  generateProfileIgCover: (profileId, payload) =>
    request(`/api/viral/profiles/${encodeURIComponent(profileId)}/generate-ig-cover`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {}),
    }),
  listPublishMusicOptions: () => request('/api/publish/music-options'),
  searchMusicCatalog: ({ tab = 'trending', q = '', mood = 'virais', limit = 25 } = {}) => {
    const qs = new URLSearchParams({ tab, q, mood, limit: String(limit) })
    return request(`/api/publish/music-catalog?${qs.toString()}`)
  },
  importCatalogMusic: (payload) =>
    request('/api/publish/music-import', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {}),
    }),
  generateViralCaption: (body) =>
    request('/api/viral/generate-caption', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body || {}),
    }),
  generateViralHook: (body) =>
    request('/api/viral/generate-hook', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body || {}),
    }),
  previewPageTemplate: (profile, headerText, opts = {}) =>
    request('/api/viral/preview-template', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ profile, header_text: headerText || '', ...opts }),
    }),

  listPublishJobs: () => request('/api/publish/jobs'),
  createPublishJobs: (payload) =>
    request('/api/publish/jobs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  runPublishJobNow: (jobId, forcePublishNow = false) =>
    request(`/api/publish/jobs/${encodeURIComponent(jobId)}/run-now`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ force_publish_now: Boolean(forcePublishNow) }),
    }),
  clearPublishJobs: (statuses = ['published', 'ready_manual']) =>
    request('/api/publish/jobs/clear', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ statuses }),
    }),
  deletePublishJob: (jobId) =>
    request(`/api/publish/jobs/${encodeURIComponent(jobId)}`, { method: 'DELETE' }),
  testSocialConnection: (platform, profile) =>
    request('/api/publish/test-connection', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ platform, profile }),
    }),
  discoverMetaPages: (accessToken, profile = null) =>
    request('/api/publish/discover-meta', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(profile ? { access_token: accessToken, profile } : { access_token: accessToken }),
    }),
  extendMetaToken: (payload) =>
    request('/api/publish/extend-meta-token', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  inspectMetaToken: (payload) =>
    request('/api/publish/inspect-meta-token', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  testPublishProxy: (payload) =>
    request('/api/publish/test-proxy', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {}),
    }),
  getDevicePresets: () => request('/api/publish/device-presets'),
  generateDeviceIdentity: (payload) =>
    request('/api/publish/generate-identity', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {}),
    }),
  exportAntidetectProfile: (profile) =>
    request('/api/publish/export-antidetect', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ profile }),
    }),

  getRadarNiches: () => request('/api/radar/niches'),
  searchRadar: (payload) =>
    request('/api/radar/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  suggestRadarQueries: (niche, language = 'pt') =>
    request('/api/radar/suggest-queries', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ niche, language }),
    }),
  listMonitoredSources: () => request('/api/radar/monitored'),
  addMonitoredSource: (payload) =>
    request('/api/radar/monitored', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  deleteMonitoredSource: (id) =>
    request(`/api/radar/monitored/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  startBatchAdapt: (payload) =>
    request('/api/radar/adapt-batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getAiSeriesPresets: () => request('/api/ai-series/presets'),
  getRandomRetroPrompt: (payload = {}) =>
    request('/api/ai-series/random-retro', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  suggestAiSeriesIdeas: (genre, language = 'pt') =>
    request('/api/ai-series/suggest-ideas', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ genre, language }),
    }),
  listAiSeries: () => request('/api/ai-series'),
  getAiSeriesRenderStatus: () => request('/api/ai-series/render-status'),
  generateAiSeriesScript: (payload) =>
    request('/api/ai-series/generate-script', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateAiSeries: (seriesId, payload) =>
    request(`/api/ai-series/${encodeURIComponent(seriesId)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  renderAiSeries: (seriesId, payload) =>
    request(`/api/ai-series/${encodeURIComponent(seriesId)}/render`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  uploadAiSeriesSceneMedia: (seriesId, chapterNumber, sceneNumber, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(
      `/api/ai-series/${encodeURIComponent(seriesId)}/chapters/${chapterNumber}/scenes/${sceneNumber}/upload-media`,
      { method: 'POST', body: fd }
    )
  },
  uploadAiSeriesChapterBatch: (seriesId, chapterNumber, files) => {
    const fd = new FormData()
    for (const f of files) fd.append('files', f)
    return request(
      `/api/ai-series/${encodeURIComponent(seriesId)}/chapters/${chapterNumber}/upload-batch`,
      { method: 'POST', body: fd }
    )
  },
  listRecentDownloads: () => request('/api/ai-series/downloads/recent'),
  importChapterFromDownloads: (seriesId, chapterNumber, payload = {}) =>
    request(
      `/api/ai-series/${encodeURIComponent(seriesId)}/chapters/${chapterNumber}/import-from-downloads`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }
    ),
  captureChapterNewDownload: (seriesId, chapterNumber, payload = {}) =>
    request(
      `/api/ai-series/${encodeURIComponent(seriesId)}/chapters/${chapterNumber}/capture-new-download`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }
    ),
  deleteAiSeries: (seriesId) =>
    request(`/api/ai-series/${encodeURIComponent(seriesId)}`, { method: 'DELETE' }),

  getImagePostPresets: () => request('/api/image-posts/presets'),
  snapshotDownloads: () => request('/api/image-posts/downloads/snapshot'),
  captureImagePostNewDownload: (postId, payload = {}) =>
    request(`/api/image-posts/${encodeURIComponent(postId)}/capture-new-download`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  pickRandomPlace: (payloadOrRegion) => {
    const body =
      typeof payloadOrRegion === 'string'
        ? { region_id: payloadOrRegion }
        : payloadOrRegion || {}
    return request('/api/image-posts/random-place', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  },
  discoverCountryPlaces: (payload) =>
    request('/api/image-posts/discover-places', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {}),
    }),
  listImagePosts: () => request('/api/image-posts'),
  syncImagePostsMeta: () =>
    request('/api/image-posts/sync-meta', {
      method: 'POST',
    }),
  generateImagePost: (payload) =>
    request('/api/image-posts/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateImagePost: (postId, payload) =>
    request(`/api/image-posts/${encodeURIComponent(postId)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  uploadImagePostBase: (postId, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/api/image-posts/${encodeURIComponent(postId)}/upload-image`, {
      method: 'POST',
      body: fd,
    })
  },
  importLatestDownloadForImagePost: (postId) =>
    request(`/api/image-posts/${encodeURIComponent(postId)}/import-latest-download`, {
      method: 'POST',
    }),
  regenerateImagePostBase: (postId, imageEngine) =>
    request(`/api/image-posts/${encodeURIComponent(postId)}/regenerate-image`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ image_engine: imageEngine }),
    }),
  publishImagePost: (postId, payload) =>
    request(`/api/image-posts/${encodeURIComponent(postId)}/publish`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  deleteImagePost: (postId) =>
    request(`/api/image-posts/${encodeURIComponent(postId)}`, { method: 'DELETE' }),

  listAutomations: () => request('/api/automations'),
  createAutomation: (payload) =>
    request('/api/automations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateAutomation: (ruleId, payload) =>
    request(`/api/automations/${encodeURIComponent(ruleId)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  deleteAutomation: (ruleId) =>
    request(`/api/automations/${encodeURIComponent(ruleId)}`, { method: 'DELETE' }),
  runAutomationNow: (ruleId) =>
    request(`/api/automations/${encodeURIComponent(ruleId)}/run-now`, {
      method: 'POST',
    }),
}
