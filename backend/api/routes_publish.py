"""Rotas REST de Publicação, Agendamento e Teste de Conexão (Instagram, Facebook, TikTok e YouTube)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from backend.api.schemas import PublishCreateRequest
from backend.core.publisher import (
    clear_jobs_by_status,
    create_publish_jobs,
    delete_publish_job,
    discover_meta_accounts,
    execute_publish_job,
    extend_meta_token,
    load_jobs,
    sync_due_meta_scheduled_jobs,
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
    return discover_meta_accounts(token)


@router.post("/extend-meta-token")
def extend_meta(body: dict[str, Any]) -> dict[str, Any]:
    return extend_meta_token(
        app_id=str(body.get("app_id") or ""),
        app_secret=str(body.get("app_secret") or ""),
        short_token=str(body.get("access_token") or ""),
        fb_page_id=str(body.get("fb_page_id") or ""),
    )
