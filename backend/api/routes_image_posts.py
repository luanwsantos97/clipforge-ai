"""Rotas REST do Estúdio de Posts de Imagem Editorial (Curiosidades Reais de Lugares)."""
from __future__ import annotations

import io
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image
from pydantic import BaseModel, Field

from backend.core.config import EXPORTS_DIR, IMAGE_POSTS_DIR, load_settings
from backend.core.image_posts import (
    ASPECT_SIZES,
    BADGE_COLORS,
    CURATED_PLACES,
    REGION_GROUPS,
    acquire_post_base_image,
    create_place_image_post,
    delete_image_post,
    list_image_posts,
    load_image_post,
    pick_random_place,
    render_editorial_card,
    save_image_post,
    sync_due_scheduled_image_posts,
)
from backend.core.world_places import (
    discover_tourist_places_for_country,
    get_world_atlas,
    pick_random_world_place,
)
from backend.core.publisher import _find_profile, _parse_iso, publish_facebook_page_photo

router = APIRouter(prefix="/api/image-posts", tags=["image-posts"])


class GenerateImagePostRequest(BaseModel):
    place_name: str = Field(..., min_length=2)
    region_hint: str = Field(default="")
    topic_hint: str = Field(default="")
    country_scope: str = Field(default="BR")  # BR (somente PT-BR) | WORLD
    language: str = Field(default="pt")       # pt | en (ignorado se BR -> sempre pt)
    page_handle: str = Field(default="@suapagina")
    aspect_ratio: str = Field(default="4:5")  # 4:5 | 1:1 | 9:16
    badge_color_hex: str = Field(default="#DC2626")
    image_engine: str = Field(default="auto")


class UpdateImagePostRequest(BaseModel):
    location_badge: str | None = None
    headline: str | None = None
    caption: str | None = None
    page_handle: str | None = None
    aspect_ratio: str | None = None
    badge_color_hex: str | None = None
    headline_size: int | None = None
    image_prompt_pt: str | None = None
    image_prompt_en: str | None = None


class PublishImagePostRequest(BaseModel):
    profile_id: str | None = None
    publish_now: bool = True
    scheduled_for: str | None = None
    export_only: bool = False


@router.get("/presets")
def get_image_post_presets() -> dict[str, Any]:
    s = load_settings()
    ai = s.get("ai") or {}
    radar = s.get("radar") or {}
    return {
        "regions": REGION_GROUPS,
        "curated_places": CURATED_PLACES,
        "badge_colors": BADGE_COLORS,
        "aspect_ratios": list(ASPECT_SIZES.keys()),
        "atlas": get_world_atlas(),
        "configured_engines": {
            "cf_flux": bool((ai.get("cf_account_id") or "").strip() and (ai.get("cf_api_token") or "").strip()),
            "hf_flux": bool((ai.get("hf_api_key") or "").strip()),
            "together_flux": bool((ai.get("together_api_key") or "").strip()),
            "openrouter": bool((ai.get("openrouter_api_key") or "").strip()),
            "fal": bool((ai.get("fal_api_key") or "").strip()),
            "openai": bool((ai.get("openai_api_key") or "").strip()),
            "gemini": bool((ai.get("gemini_api_key") or "").strip()),
            "pollinations_key": bool((ai.get("pollinations_api_key") or "").strip()),
            "pexels": bool((radar.get("pexels_api_key") or "").strip()),
        },
    }


@router.post("/discover-places")
def discover_country_places(body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Descobre NOVOS pontos turísticos e cidades curiosas reais para QUALQUER país ou estado brasileiro."""
    payload = body or {}
    country_name = str(payload.get("country_name") or "Brasil").strip()
    country_code = str(payload.get("country_code") or "").strip().upper()
    brazil_uf = str(payload.get("brazil_uf") or "").strip().upper()
    limit = max(4, min(20, int(payload.get("limit") or 10)))
    req_excl = [str(x) for x in (payload.get("exclude_places") or []) if x]
    existing = [p.get("place_name", "") for p in list_image_posts()]
    places = discover_tourist_places_for_country(
        country_name=country_name,
        country_code=country_code,
        brazil_uf=brazil_uf,
        exclude_places=req_excl + existing,
        limit=limit,
        ai_cfg=load_settings().get("ai"),
    )
    return {"country_code": country_code, "country_name": country_name, "places": places}


@router.get("/downloads/snapshot")
def snapshot_downloads_folder() -> dict[str, Any]:
    """Tira um retrato dos arquivos atuais na pasta Downloads para detectar automaticamente qualquer nova imagem/vídeo baixado do ChatGPT / Gemini PRO / Flow."""
    import time

    dl_dir = Path.home() / "Downloads"
    files: list[str] = []
    if dl_dir.exists():
        allowed = {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".mov", ".webm", ".mkv"}
        files = [p.name for p in dl_dir.iterdir() if p.is_file() and p.suffix.lower() in allowed]
    return {"server_ts": time.time(), "files": files, "folder": str(dl_dir)}


@router.post("/{post_id}/capture-new-download")
def capture_new_download_for_post(post_id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Verifica se chegou uma nova imagem completa em Downloads desde o snapshot (ex.: baixada do ChatGPT ou Gemini Nano Banana PRO) e monta o card automaticamente!"""
    try:
        post = load_image_post(post_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    payload = body or {}
    since_ts = float(payload.get("since_ts") or 0.0)
    ignore = {str(x) for x in (payload.get("ignore_files") or [])}

    dl_dir = Path.home() / "Downloads"
    if not dl_dir.exists():
        return {"captured": False}

    allowed = {".png", ".jpg", ".jpeg", ".webp"}
    candidates: list[Path] = []
    for p in dl_dir.iterdir():
        if not p.is_file() or p.suffix.lower() not in allowed:
            continue
        if p.name in ignore:
            continue
        try:
            st = p.stat()
            if st.st_size < 4096:
                continue
            if since_ts > 0 and st.st_mtime < since_ts - 2.0:
                continue
            candidates.append(p)
        except Exception:
            continue

    if not candidates:
        return {"captured": False}

    newest = max(candidates, key=lambda p: p.stat().st_mtime)
    try:
        im = Image.open(newest).convert("RGB")
    except Exception:
        # Arquivo ainda terminando de gravar no disco pelo navegador
        return {"captured": False}

    raw_png = IMAGE_POSTS_DIR / f"{post_id}_raw.png"
    card_jpg = IMAGE_POSTS_DIR / f"{post_id}_card.jpg"
    im.save(raw_png, format="PNG")
    render_editorial_card(
        base_image_path=raw_png,
        out_card_jpg=card_jpg,
        location_badge=str(post.get("location_badge") or ""),
        headline=str(post.get("headline") or ""),
        page_handle=str(post.get("page_handle") or ""),
        aspect_ratio=str(post.get("aspect_ratio") or "4:5"),
        badge_color_hex=str(post.get("badge_color_hex") or "#DC2626"),
        headline_size=int(post.get("headline_size") or 58),
    )
    source_tag = str(payload.get("source_label") or "web_pro_capture")
    post["image_engine"] = source_tag
    post["is_ai_image"] = True
    post["awaiting_nano_banana"] = False
    saved = save_image_post(post)
    return {"captured": True, "filename": newest.name, "post": saved}


@router.post("/random-place")
def random_place(body: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = body or {}
    continent_id = str(payload.get("continent_id") or payload.get("region_id") or "ALL").upper()
    country_code = str(payload.get("country_code") or "").upper()
    brazil_uf = str(payload.get("brazil_uf") or "").upper()
    req_excl = [str(x) for x in (payload.get("exclude_places") or []) if x]
    existing = [p.get("place_name", "") for p in list_image_posts()]
    picked = pick_random_world_place(
        continent_id=continent_id,
        country_code=country_code,
        brazil_uf=brazil_uf,
        exclude_places=req_excl + existing,
        ai_cfg=load_settings().get("ai"),
    )
    cc = (picked.get("country_code") or country_code or "BR").upper()
    return {"region_id": continent_id, "country_scope": "BR" if cc == "BR" else "WORLD", **picked}


@router.get("")
def get_all_image_posts() -> dict[str, Any]:
    return {"posts": list_image_posts()}


@router.post("/sync-meta")
def sync_image_posts_meta_status() -> dict[str, Any]:
    """Verifica na Meta Graph API + relógio UTC quais posts de imagem agendados já foram publicados de fato."""
    promoted = sync_due_scheduled_image_posts(verify_meta_api=True)
    return {"promoted": promoted, "posts": list_image_posts()}


@router.post("/generate")
def generate_image_post(req: GenerateImagePostRequest) -> dict[str, Any]:
    try:
        post = create_place_image_post(
            place_name=req.place_name,
            region_hint=req.region_hint,
            topic_hint=req.topic_hint,
            country_scope=req.country_scope,
            language=req.language,
            page_handle=req.page_handle,
            aspect_ratio=req.aspect_ratio,
            badge_color_hex=req.badge_color_hex,
            image_engine=req.image_engine,
        )
        return {"post": post}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.put("/{post_id}")
def update_image_post(post_id: str, req: UpdateImagePostRequest) -> dict[str, Any]:
    try:
        post = load_image_post(post_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    updates = req.model_dump(exclude_none=True)
    post.update(updates)

    raw_png = IMAGE_POSTS_DIR / f"{post_id}_raw.png"
    card_jpg = IMAGE_POSTS_DIR / f"{post_id}_card.jpg"
    if raw_png.exists():
        render_editorial_card(
            base_image_path=raw_png,
            out_card_jpg=card_jpg,
            location_badge=str(post.get("location_badge") or ""),
            headline=str(post.get("headline") or ""),
            page_handle=str(post.get("page_handle") or ""),
            aspect_ratio=str(post.get("aspect_ratio") or "4:5"),
            badge_color_hex=str(post.get("badge_color_hex") or "#DC2626"),
            headline_size=int(post.get("headline_size") or 58),
        )
    saved = save_image_post(post)
    return {"post": saved}


@router.post("/{post_id}/upload-image")
async def upload_post_base_image(post_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
    try:
        post = load_image_post(post_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Arquivo de imagem vazio.")
    try:
        im = Image.open(io.BytesIO(content)).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Arquivo inválido. Envie PNG, JPG ou WEBP.") from exc

    raw_png = IMAGE_POSTS_DIR / f"{post_id}_raw.png"
    card_jpg = IMAGE_POSTS_DIR / f"{post_id}_card.jpg"
    im.save(raw_png, format="PNG")
    render_editorial_card(
        base_image_path=raw_png,
        out_card_jpg=card_jpg,
        location_badge=str(post.get("location_badge") or ""),
        headline=str(post.get("headline") or ""),
        page_handle=str(post.get("page_handle") or ""),
        aspect_ratio=str(post.get("aspect_ratio") or "4:5"),
        badge_color_hex=str(post.get("badge_color_hex") or "#DC2626"),
        headline_size=int(post.get("headline_size") or 58),
    )
    post["image_engine"] = "upload_pro"
    post["is_ai_image"] = True
    post["awaiting_nano_banana"] = False
    return {"post": save_image_post(post)}


@router.post("/{post_id}/import-latest-download")
def import_latest_download_image(post_id: str) -> dict[str, Any]:
    """Puxa automaticamente a foto mais recente da pasta Downloads (ex.: Nano Banana / Gemini PRO) e monta o card."""
    try:
        post = load_image_post(post_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    dl_dir = Path.home() / "Downloads"
    if not dl_dir.exists():
        raise HTTPException(status_code=404, detail="Pasta Downloads não encontrada.")
    allowed = {".png", ".jpg", ".jpeg", ".webp"}
    imgs = [p for p in dl_dir.iterdir() if p.is_file() and p.suffix.lower() in allowed and p.stat().st_size > 2048]
    if not imgs:
        raise HTTPException(status_code=404, detail="Nenhuma imagem recente (PNG/JPG/WEBP) encontrada em Downloads.")
    newest = max(imgs, key=lambda p: p.stat().st_mtime)

    raw_png = IMAGE_POSTS_DIR / f"{post_id}_raw.png"
    card_jpg = IMAGE_POSTS_DIR / f"{post_id}_card.jpg"
    Image.open(newest).convert("RGB").save(raw_png, format="PNG")
    render_editorial_card(
        base_image_path=raw_png,
        out_card_jpg=card_jpg,
        location_badge=str(post.get("location_badge") or ""),
        headline=str(post.get("headline") or ""),
        page_handle=str(post.get("page_handle") or ""),
        aspect_ratio=str(post.get("aspect_ratio") or "4:5"),
        badge_color_hex=str(post.get("badge_color_hex") or "#DC2626"),
        headline_size=int(post.get("headline_size") or 58),
    )
    post["image_engine"] = "nano_banana_download"
    post["is_ai_image"] = True
    return {"post": save_image_post(post), "imported_file": newest.name}


@router.post("/{post_id}/regenerate-image")
def regenerate_post_image(post_id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        post = load_image_post(post_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    eng = str((body or {}).get("image_engine") or "auto")
    raw_png = IMAGE_POSTS_DIR / f"{post_id}_raw.png"
    card_jpg = IMAGE_POSTS_DIR / f"{post_id}_card.jpg"
    try:
        _, actual_eng, is_ai = acquire_post_base_image(
            prompt_en=str(post.get("image_prompt_en") or post.get("place_name") or ""),
            wiki_photo_url="",
            image_engine=eng,
            out_raw_png=raw_png,
            settings=load_settings(),
            aspect_ratio=str(post.get("aspect_ratio") or "4:5"),
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    render_editorial_card(
        base_image_path=raw_png,
        out_card_jpg=card_jpg,
        location_badge=str(post.get("location_badge") or ""),
        headline=str(post.get("headline") or ""),
        page_handle=str(post.get("page_handle") or ""),
        aspect_ratio=str(post.get("aspect_ratio") or "4:5"),
        badge_color_hex=str(post.get("badge_color_hex") or "#DC2626"),
        headline_size=int(post.get("headline_size") or 58),
    )
    post["image_engine"] = actual_eng
    post["is_ai_image"] = is_ai
    return {"post": save_image_post(post)}


@router.get("/{post_id}/card")
def get_image_post_card(post_id: str, download: int = 0):
    card_jpg = IMAGE_POSTS_DIR / f"{post_id}_card.jpg"
    if not card_jpg.exists():
        raise HTTPException(status_code=404, detail="Card ainda não renderizado.")
    headers = {"Cache-Control": "no-store"}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{post_id}_editorial.jpg"'
    return FileResponse(card_jpg, media_type="image/jpeg", headers=headers)


@router.post("/{post_id}/publish")
def publish_image_post(post_id: str, req: PublishImagePostRequest) -> dict[str, Any]:
    """Publica agora, agenda nativamente na Meta (Facebook Page Photos) ou exporta pacote limpo (JPG + legenda.txt)."""
    try:
        post = load_image_post(post_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    card_jpg = IMAGE_POSTS_DIR / f"{post_id}_card.jpg"
    if not card_jpg.exists():
        raise HTTPException(status_code=400, detail="Imagem do card não encontrada.")

    caption = str(post.get("caption") or "").strip()
    profile = _find_profile(req.profile_id)

    if req.export_only or not profile or not (profile.get("fb_page_id") and (profile.get("fb_access_token") or profile.get("meta_access_token"))):
        out_dir = EXPORTS_DIR / "image_posts" / post_id
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"{post_id}_card.jpg").write_bytes(card_jpg.read_bytes())
        (out_dir / "legenda.txt").write_text(caption, encoding="utf-8")
        return {
            "ok": True,
            "mode": "export_package",
            "export_folder": str(out_dir.resolve()),
            "message": f"Pacote limpo (JPG sem metadados + legenda.txt) salvo em: {out_dir}",
            "post": post,
        }

    fb_id = str(profile.get("fb_page_id") or "").strip()
    tok = str(profile.get("fb_access_token") or profile.get("meta_access_token") or "").strip()

    sched_ts: int | None = None
    if not req.publish_now and req.scheduled_for:
        sched_ts = int(_parse_iso(req.scheduled_for).timestamp())

    try:
        remote_id = publish_facebook_page_photo(
            image_path=card_jpg,
            caption=caption,
            fb_page_id=fb_id,
            access_token=tok,
            scheduled_publish_time=sched_ts,
            profile=profile,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if sched_ts:
        post["scheduled_meta"] = True
        post["published"] = False
        post["scheduled_for"] = req.scheduled_for
        post["meta_remote_id"] = remote_id
        post["meta_profile_id"] = profile.get("id")
        msg = f"Foto agendada nativamente no Facebook (Meta ID: {remote_id})!"
    else:
        post["published"] = True
        post["scheduled_meta"] = False
        post["meta_remote_id"] = remote_id
        post["meta_profile_id"] = profile.get("id")
        post["published_at"] = datetime.now(timezone.utc).isoformat()
        msg = f"Foto publicada com sucesso no Facebook (ID: {remote_id})!"
    plats = set(post.get("published_platforms") or [])
    plats.add("facebook")
    post["published_platforms"] = sorted(plats)
    saved = save_image_post(post)
    return {"ok": True, "mode": "facebook", "remote_id": remote_id, "message": msg, "post": saved}


@router.delete("/{post_id}")
def remove_image_post(post_id: str) -> dict[str, Any]:
    if not delete_image_post(post_id):
        raise HTTPException(status_code=404, detail="Post de imagem não encontrado.")
    return {"deleted": post_id}
