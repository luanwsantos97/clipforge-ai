"""Rotas de execução do pipeline, upload local e geração de frame de preview."""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.api.schemas import PipelineStartRequest, PreviewFrameRequest
from backend.core.config import CACHE_DIR, UPLOADS_DIR, ensure_dirs
from backend.core.curator import PRESETS
from backend.core.media_intake import extract_preview_frame, resolve_input_source
from backend.core.pipeline import pipeline_manager

router = APIRouter(prefix="/api", tags=["pipeline"])


@router.get("/presets")
def get_presets() -> dict[str, Any]:
    return {"presets": PRESETS}


@router.post("/pipeline/start")
def start_pipeline(req: PipelineStartRequest) -> dict[str, Any]:
    try:
        return pipeline_manager.start(req.model_dump())
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/pipeline/stop")
def stop_pipeline() -> dict[str, Any]:
    return pipeline_manager.stop()


@router.get("/pipeline/status")
def pipeline_status() -> dict[str, Any]:
    return pipeline_manager.status()


@router.post("/media/upload")
async def upload_media(file: UploadFile = File(...)) -> dict[str, Any]:
    ensure_dirs()
    ext = Path(file.filename or "video.mp4").suffix.lower() or ".mp4"
    if ext not in {".mp4", ".mkv", ".mov", ".webm", ".avi"}:
        raise HTTPException(status_code=400, detail="Formato de vídeo não suportado.")
    safe_name = f"{uuid.uuid4().hex[:10]}_{Path(file.filename or 'video').stem[:40]}{ext}"
    dest = UPLOADS_DIR / safe_name
    with dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    return {"path": str(dest.resolve()), "filename": file.filename}


@router.post("/media/preview-frame")
def create_preview_frame(req: PreviewFrameRequest) -> dict[str, Any]:
    try:
        video_path = resolve_input_source(req.source)
        frame_path, meta = extract_preview_frame(video_path, timestamp_sec=req.timestamp)
        return {
            "frame_url": f"/api/media/preview-frame/image?t={uuid.uuid4().hex[:8]}",
            "frame_path": str(frame_path),
            "meta": meta,
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/media/preview-frame/image")
def get_preview_frame_image() -> FileResponse:
    frame_path = CACHE_DIR / "preview_frame.jpg"
    if not frame_path.exists():
        raise HTTPException(status_code=404, detail="Nenhum frame de preview gerado ainda.")
    return FileResponse(frame_path, media_type="image/jpeg")
