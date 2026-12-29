"""Rotas REST de Publicação, Agendamento e Teste de Conexão (Instagram, Facebook, TikTok e YouTube)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, Response

from backend.api.schemas import PublishCreateRequest
from backend.core.publisher import (
    clear_jobs_by_status,
    create_publish_jobs,
    delete_publish_job,
    discover_meta_accounts,
    execute_publish_job,
    extend_meta_token,
    inspect_meta_token,
    load_jobs,
    sync_due_meta_scheduled_jobs,
    test_publish_proxy,
    test_social_connection,
)

router = APIRouter(prefix="/api/publish", tags=["publish"])


@router.get("/jobs")
def list_publish_jobs() -> dict[str, Any]:
    sync_due_meta_scheduled_jobs()
    return {"jobs": load_jobs()}


@router.get("/music-options")
def list_publish_music_options() -> dict[str, Any]:
    """Retorna trilhas MP3/WAV enviadas pelo usuário + trilhas instrumentais livres de direitos por nicho."""
    from backend.core.synth_music import GENRE_MUSIC_PROFILES
    from backend.core.tts_audio import list_audio_tracks

    uploaded = list_audio_tracks()
    synth_tracks = [
        {
            "id": f"synth:{gid}",
            "name": f"🎵 {info['name']} (Trilha Livre IA)",
            "genre": gid,
            "kind": "synth",
        }
        for gid, info in GENRE_MUSIC_PROFILES.items()
    ]
    return {"uploaded": uploaded, "synth": synth_tracks}


@router.get("/music-catalog")
def get_music_catalog(
    tab: str = "trending",
    q: str = "",
    mood: str = "virais",
    limit: int = 25,
) -> dict[str, Any]:
    """Biblioteca visual estilo Instagram Reels: Em Alta (Deezer), Sem Copyright (Openverse CC + IA) e Minha Biblioteca."""
    from backend.core.music_library import search_music_catalog

    return search_music_catalog(tab=tab, query=q, mood=mood, limit=max(5, min(40, int(limit))))


@router.post("/music-import")
def import_music_from_catalog(body: dict[str, Any]) -> dict[str, Any]:
    """Baixa uma música escolhida na Biblioteca Visual para data/audio_tracks/ como MP3 pronto para usar no vídeo."""
    from backend.core.music_library import import_catalog_track

    url = str(body.get("url") or "").strip()
    title = str(body.get("title") or "Musica").strip()
    artist = str(body.get("artist") or "").strip()
    source = str(body.get("source") or "deezer").strip()
    try:
        return import_catalog_track(url=url, title=title, artist=artist, source=source)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/music-preview/synth/{genre_id}")
def preview_synth_music(genre_id: str) -> FileResponse:
    """Gera e transmite uma prévia WAV de 16s para ouvir qualquer trilha livre IA antes de adicionar."""
    from backend.core.music_library import get_or_generate_synth_preview

    try:
        wav_path = get_or_generate_synth_preview(genre_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(path=str(wav_path), media_type="audio/wav", filename=wav_path.name)


@router.get("/music-preview/proxy")
def preview_external_music(url: str) -> Response:
    """Proxy seguro (same-origin) para ouvir prévias do catálogo no navegador sem erro de CORS/Referer."""
    from backend.core.music_library import fetch_audio_preview_bytes

    try:
        data, ctype = fetch_audio_preview_bytes(url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return Response(
        content=data,
        media_type=ctype,
        headers={"Cache-Control": "public, max-age=600", "Accept-Ranges": "bytes"},
    )


@router.post("/jobs")
def schedule_or_publish(req: PublishCreateRequest) -> dict[str, Any]:
    created = create_publish_jobs(
        clip_ids=req.clip_ids,
        profile_id=req.profile_id,
        platform=req.platform,
        platforms=req.platforms,
        caption_mode=req.caption_mode,
        custom_caption=req.custom_caption,
        captions_by_clip=req.captions_by_clip,
        scheduled_for=req.scheduled_for,
        interval_hours=req.interval_hours,
        publish_now=req.publish_now,
        schedule_mode=req.schedule_mode,
        ig_cover_enabled=req.ig_cover_enabled,
        ig_cover_filename=req.ig_cover_filename,
        ig_cover_method=req.ig_cover_method,
        music_by_clip=req.music_by_clip,
    )
    if not created:
        raise HTTPException(status_code=400, detail="Nenhum corte válido encontrado para agendar/publicar.")
    return {"jobs": created}


@router.post("/jobs/{job_id}/run-now")
def run_publish_job_now(job_id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    force_now = bool((body or {}).get("force_publish_now", False))
    try:
        return {"job": execute_publish_job(job_id, force_publish_now=force_now)}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/jobs/clear")
def clear_publish_jobs(body: dict[str, Any] | None = None) -> dict[str, Any]:
    statuses = list((body or {}).get("statuses") or ["published", "ready_manual"])
    removed = clear_jobs_by_status(statuses)
    return {"removed": removed}


@router.delete("/jobs/{job_id}")
def remove_publish_job(job_id: str) -> dict[str, Any]:
    if not delete_publish_job(job_id):
        raise HTTPException(status_code=404, detail="Agendamento não encontrado.")
    return {"deleted": job_id}


@router.post("/test-connection")
def test_connection(body: dict[str, Any]) -> dict[str, Any]:
    platform = str(body.get("platform") or "")
    profile = body.get("profile") or {}
    return test_social_connection(platform, profile)


@router.post("/discover-meta")
def discover_meta(body: dict[str, Any]) -> dict[str, Any]:
    token = str(body.get("access_token") or "")
    profile = body.get("profile") if isinstance(body.get("profile"), dict) else None
    return discover_meta_accounts(token, profile=profile)


@router.post("/extend-meta-token")
def extend_meta(body: dict[str, Any]) -> dict[str, Any]:
    profile = body.get("profile") if isinstance(body.get("profile"), dict) else None
    return extend_meta_token(
        app_id=str(body.get("app_id") or ""),
        app_secret=str(body.get("app_secret") or ""),
        short_token=str(body.get("access_token") or ""),
        fb_page_id=str(body.get("fb_page_id") or ""),
        profile=profile,
    )


@router.post("/inspect-meta-token")
def inspect_meta(body: dict[str, Any]) -> dict[str, Any]:
    profile = body.get("profile") if isinstance(body.get("profile"), dict) else None
    return inspect_meta_token(
        access_token=str(body.get("access_token") or ""),
        app_id=str(body.get("app_id") or ""),
        app_secret=str(body.get("app_secret") or ""),
        profile=profile,
    )


@router.post("/test-proxy")
def test_proxy_endpoint(body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Testa um proxy HTTP/HTTPS/SOCKS5 (ou o proxy da página/global) e retorna o IP real de saída + país/ISP + máquina ativa."""
    payload = body or {}
    return test_publish_proxy(
        proxy_url=payload.get("proxy_url"),
        profile=payload.get("profile") if isinstance(payload.get("profile"), dict) else None,
    )


@router.get("/device-presets")
def list_device_presets() -> dict[str, Any]:
    """Retorna os presets realistas de Sistema Operacional/Dispositivo (BR) e fusos horários."""
    from backend.core.device_identity import BRAZIL_TIMEZONES, DEVICE_PRESETS

    return {"presets": DEVICE_PRESETS, "timezones": BRAZIL_TIMEZONES}


@router.post("/generate-identity")
def generate_device_identity_endpoint(body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Gera uma identidade única de máquina/SO/Device ID/User-Agent para uma página, evitando repetir presets já usados."""
    from backend.core.device_identity import generate_device_identity

    payload = body or {}
    ident = generate_device_identity(
        preset_id=str(payload.get("preset_id") or "auto"),
        timezone_id=str(payload.get("timezone") or "America/Sao_Paulo"),
        exclude_presets=list(payload.get("exclude_presets") or []),
    )
    return {"ok": True, "identity": ident}


@router.post("/export-antidetect")
def export_antidetect_endpoint(body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Retorna ficha completa pronta para espelhar esta página no AdsPower ou Dolphin{anty}."""
    from backend.core.device_identity import build_antidetect_export

    payload = body or {}
    profile = payload.get("profile") if isinstance(payload.get("profile"), dict) else {}
    return build_antidetect_export(profile)
