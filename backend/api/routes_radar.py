"""Rotas REST do Radar Viral: busca multi-plataforma, perfis monitorados com cooldown e lote."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException

from backend.api.schemas import BatchAdaptRequest, MonitoredSourceIn, RadarSearchRequest
from backend.core.config import load_settings, update_section
from backend.core.pipeline import pipeline_manager
from backend.core.viral_radar import (
    NICHE_CATEGORIES,
    NICHES,
    detect_platform,
    search_viral_videos,
    suggest_niche_queries_ai,
)

router = APIRouter(prefix="/api/radar", tags=["radar"])


@router.get("/niches")
def get_niches() -> dict[str, Any]:
    return {
        "categories": NICHE_CATEGORIES,
        "niches": [
            {
                "id": k,
                "label": v["label"],
                "category": v.get("category", "Outros"),
                "hashtags": v["hashtags"],
                "visual_universal": bool(v.get("visual_universal", False)),
            }
            for k, v in NICHES.items()
        ],
    }


@router.post("/search")
def radar_search(req: RadarSearchRequest) -> dict[str, Any]:
    return search_viral_videos(
        niche=req.niche,
        query=req.query,
        source=req.source,
        limit=req.limit,
        max_duration=req.max_duration,
        period=req.period,
        language=req.language,
        respect_cooldown=req.respect_cooldown,
        safe_copyright_only=req.safe_copyright_only,
        page=req.page,
        exclude_ids=req.exclude_ids,
        orientation=req.orientation,
        sort_by=req.sort_by,
        strict_niche=req.strict_niche,
        min_views=req.min_views,
        repost_mode=req.repost_mode,
        include_global_visual=req.include_global_visual,
    )


@router.post("/suggest-queries")
def radar_suggest_queries(body: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = body or {}
    niche = str(payload.get("niche") or "memes")
    language = str(payload.get("language") or "pt")
    ai_cfg = load_settings()["ai"]
    queries = suggest_niche_queries_ai(niche, ai_cfg, language=language)
    return {"niche": niche, "language": language, "queries": queries}


@router.get("/monitored")
def list_monitored_sources() -> dict[str, Any]:
    sources = load_settings().get("radar", {}).get("monitored_sources") or []
    return {"sources": sources}


@router.post("/monitored")
def add_monitored_source(req: MonitoredSourceIn) -> dict[str, Any]:
    sources = list(load_settings().get("radar", {}).get("monitored_sources") or [])
    url = req.url.strip()
    if not url.startswith(("http://", "https://")):
        # Permite digitar @usuario do TikTok ou YouTube diretamente
        if url.startswith("@"):
            url = f"https://www.tiktok.com/{url}"
        else:
            raise HTTPException(status_code=400, detail="Informe uma URL completa (https://...) ou @perfil.")
    item = {
        "id": f"src_{uuid.uuid4().hex[:8]}",
        "name": req.name.strip(),
        "url": url,
        "platform": detect_platform(url),
        "niche": req.niche,
        "cooldown_minutes": req.cooldown_minutes,
        "last_checked_at": None,
    }
    sources.append(item)
    update_section("radar", {"monitored_sources": sources})
    return {"source": item, "sources": sources}


@router.delete("/monitored/{source_id}")
def delete_monitored_source(source_id: str) -> dict[str, Any]:
    sources = list(load_settings().get("radar", {}).get("monitored_sources") or [])
    filtered = [s for s in sources if s.get("id") != source_id]
    update_section("radar", {"monitored_sources": filtered})
    return {"sources": filtered}


@router.post("/adapt-batch")
def radar_adapt_batch(req: BatchAdaptRequest) -> dict[str, Any]:
    try:
        return pipeline_manager.start_batch(req.model_dump())
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
