"""Modelos Pydantic da API ClipForge AI."""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class PipelineStartRequest(BaseModel):
    source: str = Field(..., min_length=1, description="Caminho local do vídeo ou URL (YouTube/Twitch/Kick)")
    mode: str = Field(default="clips", description="clips | full_video")
    subtitle_enabled: bool | None = Field(default=None, description="Override rápido para incluir ou remover legendas no vídeo")
    auto_crop_static: bool = Field(default=True, description="Detectar e cortar automaticamente cabeçalhos/bordas estáticas de terceiros")
    trim_top_pct: float = Field(default=0.0, ge=0.0, le=45.0)
    trim_bottom_pct: float = Field(default=0.0, ge=0.0, le=45.0)
    trim_sides_pct: float = Field(default=0.0, ge=0.0, le=35.0)
    header_text: str = Field(default="", description="Texto opcional acima do vídeo quando Template de Página está ativo")
    card_theme: str | None = Field(default=None, description="Tema do card: light (fundo branco) | dark (fundo preto) | None (usa perfil)")
    auto_viral_header: bool = Field(default=True, description="Gera automaticamente texto apelativo de alto engajamento se header_text estiver vazio")
    niche: str = Field(default="", description="Nicho do vídeo (ex.: viagens, memes, receitas) para textos apelativos")
    preset: str = Field(default="general", description="general | gaming | podcast | education | comedy")
    focus: str = Field(default="", description="O que priorizar na curadoria")
    max_clips: int = Field(default=5, ge=1, le=20)
    min_duration: float = Field(default=15.0, ge=5.0, le=120.0)
    max_duration: float = Field(default=75.0, ge=15.0, le=180.0)
    skip_start: float = Field(default=0.0, ge=0.0)


class PublishCreateRequest(BaseModel):
    clip_ids: list[str] = Field(..., min_length=1)
    profile_id: str | None = None
    platform: str = Field(default="instagram", description="instagram | facebook | tiktok | youtube | both | all | export_package")
    platforms: list[str] | None = Field(default=None, description="Lista explícita de plataformas selecionadas")
    caption_mode: str = Field(default="card_text", description="card_text | viral_foreign | publish_kit | combined | custom")
    custom_caption: str = Field(default="")
    captions_by_clip: dict[str, str] | None = Field(default=None, description="Legenda exata editada por clip_id")
    scheduled_for: str | None = Field(default=None, description="Data/hora ISO para agendamento")
    interval_hours: float = Field(default=0.0, ge=0.0, le=168.0)
    publish_now: bool = Field(default=False)
    schedule_mode: str = Field(default="meta_native", description="meta_native | local_app")
    ig_cover_enabled: bool | None = Field(default=None, description="Usar capa padrão/custom nos Reels do Instagram")
    ig_cover_filename: str | None = Field(default=None, description="Capa específica quando a página não estiver travada")
    ig_cover_method: str | None = Field(default=None, description="auto | meta_cover_url | frame0")
    music_by_clip: dict[str, dict[str, Any]] | None = Field(
        default=None,
        description="Configuração opcional de música por clip_id: {enabled, track, volume, replace_original_audio, audio_name}",
    )


class RadarSearchRequest(BaseModel):
    niche: str = Field(default="memes")
    query: str = Field(default="")
    language: str = Field(default="pt", description="pt | en | es | all")
    source: str = Field(
        default="all",
        description="all | youtube | dailymotion | odysee | vimeo | bilibili | archive | tiktok | pexels | pixabay | twitch | monitored",
    )
    orientation: str = Field(default="9:16", description="9:16 (Vertical Reels/Shorts) | 16:9 (Horizontal) | all")
    sort_by: str = Field(default="views", description="views (Mais Vistos) | viral_score (Melhor Nota) | balanced")
    strict_niche: bool = Field(default=True, description="Filtra rigorosamente vídeos fora do nicho selecionado")
    min_views: int = Field(default=0, ge=0, le=50_000_000, description="Mínimo de visualizações para exibir (0 = sem piso)")
    repost_mode: bool = Field(default=True, description="Remove lives, spam/apostas e prioriza clipes prontos para repost viral")
    include_global_visual: bool = Field(default=True, description="Em nichos visuais (viagens, carros, pets, futebol, natureza, anime), inclui mega virais globais")
    limit: int = Field(default=40, ge=1, le=80)
    max_duration: int = Field(default=90, ge=0, le=1800)
    period: str = Field(default="month", description="day | week | month | year | trending")
    respect_cooldown: bool = Field(default=True)
    safe_copyright_only: bool = Field(default=False, description="Filtra apenas Creative Commons, Pexels, Pixabay e Domínio Público")
    page: int = Field(default=1, ge=1, le=20, description="Página/rodada para variar hashtags e resultados")
    exclude_ids: list[str] = Field(default_factory=list, description="IDs ou URLs já exibidos para evitar repetição")


class MonitoredSourceIn(BaseModel):
    name: str = Field(..., min_length=1)
    url: str = Field(..., min_length=5)
    niche: str = Field(default="all")
    cooldown_minutes: int = Field(default=15, ge=1, le=1440)


class BatchAdaptRequest(BaseModel):
    sources: list[str] = Field(..., min_length=1, description="Lista de URLs ou caminhos de vídeo")
    mode: str = Field(default="full_video", description="full_video | clips")
    subtitle_enabled: bool = Field(default=False)
    apply_page_template: bool = Field(default=True)
    auto_crop_static: bool = Field(default=True)
    trim_top_pct: float = Field(default=0.0, ge=0.0, le=45.0)
    trim_bottom_pct: float = Field(default=0.0, ge=0.0, le=45.0)
    header_text: str = Field(default="")
    card_theme: str | None = Field(default=None, description="light | dark | None")
    auto_viral_header: bool = Field(default=True, description="Gera texto apelativo de alto engajamento automaticamente por vídeo")
    niche: str = Field(default="")
    preset: str = Field(default="general")
    focus: str = Field(default="")
    max_clips: int = Field(default=3, ge=1, le=15)
    min_duration: float = Field(default=10.0, ge=5.0, le=120.0)
    max_duration: float = Field(default=75.0, ge=15.0, le=180.0)
    auto_schedule: bool = Field(default=False)
    schedule_platform: str = Field(default="instagram")
    schedule_caption_mode: str = Field(default="viral_foreign")
    schedule_start_at: str | None = Field(default=None)
    schedule_interval_hours: float = Field(default=6.0, ge=0.0, le=168.0)


class PreviewFrameRequest(BaseModel):
    source: str = Field(..., min_length=1)
    timestamp: float | None = Field(default=None, ge=0.0)


class SubtitleSegmentIn(BaseModel):
    id: int | None = None
    start: float = Field(..., ge=0.0)
    end: float = Field(..., gt=0.0)
    text: str
    words: list[dict[str, Any]] | None = None


class UpdateSubtitlesRequest(BaseModel):
    segments: list[SubtitleSegmentIn]
    studio: dict[str, Any] | None = None
    burn: bool = Field(default=True, description="Se False, apenas salva o rascunho das legendas sem re-renderizar o vídeo")


class ReprocessClipRequest(BaseModel):
    header_text: str | None = None
    text_align: str = Field(default="center", description="center | left")
    font_size: int = Field(default=56, ge=40, le=74)
    card_theme: str | None = Field(default=None, description="light | dark | None")
    video_fit: str | None = Field(default=None, description="fit_width | contain | fill")
    apply_page_template: bool | None = None
    subtitle_enabled: bool | None = None
    segments: list[SubtitleSegmentIn] | None = None
    trim_top_pct: float = Field(default=0.0, ge=0.0, le=45.0)
    trim_bottom_pct: float = Field(default=0.0, ge=0.0, le=45.0)
    trim_sides_pct: float = Field(default=0.0, ge=0.0, le=25.0)
    reset_auto_crop: bool = Field(default=False)


class StudioEditClipRequest(BaseModel):
    trim_start: float = Field(default=0.0, ge=0.0)
    trim_end: float | None = Field(default=None, gt=0.0)
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    color_preset: str = Field(default="none", description="none | vivid | cinema | dark | bw")
    brightness: float = Field(default=0.0, ge=-0.3, le=0.3)
    contrast: float = Field(default=1.0, ge=0.6, le=1.6)
    saturation: float = Field(default=1.0, ge=0.0, le=2.0)
    flip_horizontal: bool = Field(default=False)
    volume: float = Field(default=1.0, ge=0.0, le=2.0)
    fade_in: float = Field(default=0.0, ge=0.0, le=6.0)
    fade_out: float = Field(default=0.0, ge=0.0, le=6.0)
    bg_music_filename: str | None = Field(default=None, description="Trilha MP3 livre de direitos em audio_tracks")
    bg_music_volume: float = Field(default=0.35, ge=0.0, le=1.5)
    replace_original_audio: bool = Field(default=False, description="Substitui totalmente o áudio original pela trilha/narração")
    narration_text: str = Field(default="", description="Texto para narração com Voz IA")
    narration_voice: str = Field(default="pt-BR-AntonioNeural")
    narration_rate: str = Field(default="+0%")
    narration_volume: float = Field(default=1.15, ge=0.1, le=2.0)
    narration_sync_subtitles: bool = Field(default=False, description="Gera legendas sincronizadas diretamente da narração IA")
    apply_page_template: bool | None = None
    header_text: str | None = None
    text_align: str = Field(default="center", description="center | left")
    font_size: int = Field(default=56, ge=40, le=74)
    card_theme: str | None = Field(default=None, description="light | dark | None")
    video_fit: str | None = Field(default=None, description="fit_width | contain | fill")
    trim_top_pct: float = Field(default=0.0, ge=0.0, le=45.0)
    trim_bottom_pct: float = Field(default=0.0, ge=0.0, le=45.0)
    trim_sides_pct: float = Field(default=0.0, ge=0.0, le=25.0)
    reset_auto_crop: bool = Field(default=False)
    subtitle_enabled: bool | None = None
    save_as_copy: bool = Field(default=False)
    new_title: str | None = None


class ExportClipsRequest(BaseModel):
    clip_ids: list[str] = Field(..., min_length=1)


class SettingsPatchRequest(BaseModel):
    data: dict[str, Any]
