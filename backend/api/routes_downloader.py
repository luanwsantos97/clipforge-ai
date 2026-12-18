"""Rotas REST do Downloader Direto de Vídeos (TikTok, YouTube, Instagram e Facebook) para a Biblioteca."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.core.video_downloader import download_manager

router = APIRouter(prefix="/api/downloader", tags=["downloader"])


class DownloaderStartRequest(BaseModel):
    urls: list[str] = Field(..., min_length=1, description="Lista de URLs (TikTok, YouTube, Instagram, Facebook)")
    title: str = Field(default="", description="Título opcional (aplicado quando há 1 link)")
    quality: str = Field(default="best", description="best | 720p")
    strip_metadata: bool = Field(default=True, description="Remover metadados EXIF/encoder automaticamente")
    mute_audio: bool = Field(default=False, description="Remover áudio original (ideal para pôr música depois)")
    apply_page_template: bool = Field(default=False, description="Já aplicar o Card 9:16 da página ativa")


@router.post("/start")
def start_downloads(req: DownloaderStartRequest) -> dict[str, Any]:
    try:
        return download_manager.enqueue(
            urls=req.urls,
            title=req.title,
            quality=req.quality,
            strip_metadata=req.strip_metadata,
            mute_audio=req.mute_audio,
            apply_page_template=req.apply_page_template,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/status")
def downloader_status() -> dict[str, Any]:
    return download_manager.get_status()


@router.post("/clear")
def downloader_clear() -> dict[str, Any]:
    return download_manager.clear()
