"""Rotas da galeria de cortes: listagem, player, revisão de legendas, exportação e exclusão."""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.api.schemas import (
    ExportClipsRequest,
    ReprocessClipRequest,
    StudioEditClipRequest,
    UpdateSubtitlesRequest,
)
from backend.core.composer import (
    reprocess_clip,
    rerender_clip_subtitles,
    strip_video_metadata,
    studio_edit_clip,
    transcribe_clip_on_demand,
)
from backend.core.config import (
    AUDIO_TRACKS_DIR,
    CACHE_DIR,
    CLIPS_DIR,
    EXPORTS_DIR,
    ensure_dirs,
    load_settings,
)
from backend.core.tts_audio import (
    TTS_VOICES,
    list_audio_tracks,
    safe_audio_filename,
    synthesize_narration,
)

router = APIRouter(prefix="/api/clips", tags=["clips"])


def _load_clip_meta(clip_id: str) -> dict[str, Any]:
    meta_file = CLIPS_DIR / f"{clip_id}.json"
    if not meta_file.exists():
        raise HTTPException(status_code=404, detail=f"Corte não encontrado: {clip_id}")
    data = json.loads(meta_file.read_text(encoding="utf-8"))
    data["has_review_base"] = (CACHE_DIR / "review" / clip_id / "base.mp4").exists()
    data["video_url"] = f"/api/clips/{clip_id}/video"
    data["thumb_url"] = f"/api/clips/{clip_id}/thumb" if (CLIPS_DIR / f"{clip_id}.jpg").exists() else None
    return data


@router.get("")
def list_clips() -> dict[str, Any]:
    ensure_dirs()
    from backend.core.publisher import sync_due_meta_scheduled_jobs

    sync_due_meta_scheduled_jobs()
    clips: list[dict[str, Any]] = []
    for meta_file in sorted(CLIPS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        clip_id = meta_file.stem
        if not (CLIPS_DIR / f"{clip_id}.mp4").exists():
            continue
        try:
            clips.append(_load_clip_meta(clip_id))
        except Exception:
            continue
    return {"clips": clips, "exports_dir": str(EXPORTS_DIR.resolve())}


@router.get("/studio/audio-tracks")
def get_audio_tracks() -> dict[str, Any]:
    return {"tracks": list_audio_tracks()}


@router.post("/studio/audio-tracks")
async def upload_audio_track(file: UploadFile = File(...)) -> dict[str, Any]:
    ensure_dirs()
    fname = safe_audio_filename(file.filename or "trilha.mp3")
    dest = AUDIO_TRACKS_DIR / fname
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Arquivo de áudio vazio.")
    dest.write_bytes(content)
    return {"filename": fname, "tracks": list_audio_tracks()}


@router.get("/studio/audio-tracks/{filename}")
def serve_audio_track(filename: str) -> FileResponse:
    p = (AUDIO_TRACKS_DIR / Path(filename).name).resolve()
    if not p.exists() or p.parent != AUDIO_TRACKS_DIR.resolve():
        raise HTTPException(status_code=404, detail="Trilha de áudio não encontrada.")
    return FileResponse(p)


@router.delete("/studio/audio-tracks/{filename}")
def delete_audio_track(filename: str) -> dict[str, Any]:
    p = (AUDIO_TRACKS_DIR / Path(filename).name).resolve()
    if p.exists() and p.parent == AUDIO_TRACKS_DIR.resolve():
        p.unlink(missing_ok=True)
    return {"tracks": list_audio_tracks()}


@router.get("/studio/tts-voices")
def get_tts_voices() -> dict[str, Any]:
    return {"voices": TTS_VOICES}


@router.post("/studio/tts-preview")
def preview_tts(body: dict[str, Any]) -> dict[str, Any]:
    ensure_dirs()
    text = str(body.get("text") or "").strip()
    voice = str(body.get("voice") or "pt-BR-AntonioNeural")
    rate = str(body.get("rate") or "+0%")
    if not text:
        raise HTTPException(status_code=400, detail="Digite um texto para ouvir a prévia da narração.")
    preview_dir = CACHE_DIR / "tts_preview"
    preview_dir.mkdir(parents=True, exist_ok=True)
    fname = f"tts_{uuid.uuid4().hex[:8]}.mp3"
    out_mp3 = preview_dir / fname
    try:
        _, segs = synthesize_narration(text=text[:600], out_mp3=out_mp3, voice=voice, rate=rate)
        return {
            "audio_url": f"/api/clips/studio/tts-preview/{fname}",
            "segments_count": len(segs),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/studio/tts-preview/{filename}")
def serve_tts_preview(filename: str) -> FileResponse:
    preview_dir = (CACHE_DIR / "tts_preview").resolve()
    p = (preview_dir / Path(filename).name).resolve()
    if not p.exists() or p.parent != preview_dir:
        raise HTTPException(status_code=404, detail="Prévia de narração não encontrada.")
    return FileResponse(p, media_type="audio/mpeg")


@router.get("/{clip_id}")
def get_clip(clip_id: str) -> dict[str, Any]:
    return _load_clip_meta(clip_id)


@router.get("/{clip_id}/video")
def get_clip_video(clip_id: str) -> FileResponse:
    video_path = CLIPS_DIR / f"{clip_id}.mp4"
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Arquivo de vídeo do corte não encontrado.")
    return FileResponse(video_path, media_type="video/mp4", filename=f"{clip_id}.mp4")


@router.get("/{clip_id}/thumb")
def get_clip_thumb(clip_id: str) -> FileResponse:
    thumb_path = CLIPS_DIR / f"{clip_id}.jpg"
    if not thumb_path.exists():
        raise HTTPException(status_code=404, detail="Thumbnail não encontrada.")
    return FileResponse(thumb_path, media_type="image/jpeg")


@router.get("/{clip_id}/waveform")
def get_clip_waveform(clip_id: str, bars: int = 200) -> dict[str, Any]:
    """Retorna o envelope de amplitude do áudio (0..1) para a linha do tempo visual estilo YouTube Studio."""
    from backend.core.transcriber import extract_audio_waveform

    base_video = CACHE_DIR / "review" / clip_id / "base.mp4"
    video_path = base_video if base_video.exists() else (CLIPS_DIR / f"{clip_id}.mp4")
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Arquivo de vídeo não encontrado.")
    return extract_audio_waveform(video_path, bars=bars)


@router.post("/{clip_id}/transcribe")
def transcribe_clip_endpoint(clip_id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Lê o áudio de um vídeo já baixado/salvo na Biblioteca e gera legendas faladas sincronizadas."""
    payload = body or {}
    settings = load_settings()
    viral = settings.get("viral", {})
    profiles = viral.get("profiles") or []
    active_id = viral.get("active_profile_id")
    active_prof = next((p for p in profiles if p.get("id") == active_id), None) or (profiles[0] if profiles else None)
    try:
        updated = transcribe_clip_on_demand(
            clip_id=clip_id,
            language_hint=payload.get("language"),
            model_override=payload.get("whisper_model"),
            context_hint=str(payload.get("context_hint") or ""),
            burn_subtitles=bool(payload.get("burn_subtitles", False)),
            active_profile=active_prof,
            brand_override=settings.get("brand"),
        )
        updated["video_url"] = f"/api/clips/{clip_id}/video"
        updated["thumb_url"] = f"/api/clips/{clip_id}/thumb" if (CLIPS_DIR / f"{clip_id}.jpg").exists() else None
        segs = updated.get("segments") or []
        return {"clip": updated, "segments": segs, "count": len(segs)}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.put("/{clip_id}/subtitles")
def update_clip_subtitles(clip_id: str, req: UpdateSubtitlesRequest) -> dict[str, Any]:
    settings = load_settings()
    try:
        updated = rerender_clip_subtitles(
            clip_id=clip_id,
            updated_segments=[s.model_dump() for s in req.segments],
            studio_override=req.studio,
            brand_override=settings.get("brand"),
            burn=req.burn,
        )
        updated["video_url"] = f"/api/clips/{clip_id}/video"
        updated["thumb_url"] = f"/api/clips/{clip_id}/thumb" if (CLIPS_DIR / f"{clip_id}.jpg").exists() else None
        return {"clip": updated}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.put("/{clip_id}/reprocess")
def reprocess_clip_endpoint(clip_id: str, req: ReprocessClipRequest) -> dict[str, Any]:
    settings = load_settings()
    viral = settings.get("viral", {})
    profiles = viral.get("profiles") or []
    active_id = viral.get("active_profile_id")
    active_prof = next((p for p in profiles if p.get("id") == active_id), None) or (profiles[0] if profiles else None)
    try:
        updated = reprocess_clip(
            clip_id=clip_id,
            header_text=req.header_text,
            text_align=req.text_align,
            font_size=req.font_size,
            card_theme=req.card_theme,
            video_fit=req.video_fit,
            apply_page_template=req.apply_page_template,
            subtitle_enabled=req.subtitle_enabled,
            updated_segments=[s.model_dump() for s in req.segments] if req.segments is not None else None,
            trim_top_pct=req.trim_top_pct,
            trim_bottom_pct=req.trim_bottom_pct,
            trim_sides_pct=req.trim_sides_pct,
            reset_auto_crop=req.reset_auto_crop,
            active_profile=active_prof,
            brand_override=settings.get("brand"),
        )
        updated["video_url"] = f"/api/clips/{clip_id}/video"
        updated["thumb_url"] = f"/api/clips/{clip_id}/thumb" if (CLIPS_DIR / f"{clip_id}.jpg").exists() else None
        return {"clip": updated}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/{clip_id}/studio-edit")
def studio_edit_clip_endpoint(clip_id: str, req: StudioEditClipRequest) -> dict[str, Any]:
    settings = load_settings()
    viral = settings.get("viral", {})
    profiles = viral.get("profiles") or []
    active_id = viral.get("active_profile_id")
    active_prof = next((p for p in profiles if p.get("id") == active_id), None) or (profiles[0] if profiles else None)
    try:
        updated = studio_edit_clip(
            clip_id=clip_id,
            trim_start=req.trim_start,
            trim_end=req.trim_end,
            speed=req.speed,
            color_preset=req.color_preset,
            brightness=req.brightness,
            contrast=req.contrast,
            saturation=req.saturation,
            flip_horizontal=req.flip_horizontal,
            volume=req.volume,
            fade_in=req.fade_in,
            fade_out=req.fade_out,
            bg_music_filename=req.bg_music_filename,
            bg_music_volume=req.bg_music_volume,
            replace_original_audio=req.replace_original_audio,
            narration_text=req.narration_text,
            narration_voice=req.narration_voice,
            narration_rate=req.narration_rate,
            narration_volume=req.narration_volume,
            narration_sync_subtitles=req.narration_sync_subtitles,
            apply_page_template=req.apply_page_template,
            header_text=req.header_text,
            text_align=req.text_align,
            font_size=req.font_size,
            card_theme=req.card_theme,
            video_fit=req.video_fit,
            trim_top_pct=req.trim_top_pct,
            trim_bottom_pct=req.trim_bottom_pct,
            trim_sides_pct=req.trim_sides_pct,
            reset_auto_crop=req.reset_auto_crop,
            subtitle_enabled=req.subtitle_enabled,
            save_as_copy=req.save_as_copy,
            new_title=req.new_title,
            active_profile=active_prof,
            brand_override=settings.get("brand"),
        )
        out_id = updated["id"]
        updated["video_url"] = f"/api/clips/{out_id}/video"
        updated["thumb_url"] = f"/api/clips/{out_id}/thumb" if (CLIPS_DIR / f"{out_id}.jpg").exists() else None
        return {"clip": updated}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/export")
def export_clips(req: ExportClipsRequest) -> dict[str, Any]:
    ensure_dirs()
    exported: list[str] = []
    missing: list[str] = []
    for clip_id in req.clip_ids:
        src = CLIPS_DIR / f"{clip_id}.mp4"
        if not src.exists():
            missing.append(clip_id)
            continue
        dst = EXPORTS_DIR / src.name
        strip_video_metadata(src, dst)
        exported.append(dst.name)
    return {
        "exported": exported,
        "missing": missing,
        "exports_dir": str(EXPORTS_DIR.resolve()),
    }


@router.post("/bulk-delete")
def bulk_delete_clips(req: ExportClipsRequest) -> dict[str, Any]:
    deleted: list[str] = []
    for clip_id in req.clip_ids:
        removed = False
        for ext in (".mp4", ".json", ".jpg"):
            p = CLIPS_DIR / f"{clip_id}{ext}"
            if p.exists():
                p.unlink(missing_ok=True)
                removed = True
        review_dir = CACHE_DIR / "review" / clip_id
        if review_dir.exists():
            shutil.rmtree(review_dir, ignore_errors=True)
        if removed:
            deleted.append(clip_id)
    return {"deleted": deleted, "count": len(deleted)}


@router.delete("/{clip_id}")
def delete_clip(clip_id: str) -> dict[str, Any]:
    removed = False
    for ext in (".mp4", ".json", ".jpg"):
        p = CLIPS_DIR / f"{clip_id}{ext}"
        if p.exists():
            p.unlink(missing_ok=True)
            removed = True
    review_dir = CACHE_DIR / "review" / clip_id
    if review_dir.exists():
        shutil.rmtree(review_dir, ignore_errors=True)
    if not removed:
        raise HTTPException(status_code=404, detail="Corte não encontrado.")
    return {"deleted": clip_id}
