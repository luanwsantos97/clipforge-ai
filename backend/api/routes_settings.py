"""Rotas de configurações (IA, Transcrição, Estúdio, Marca) e diagnóstico de ambiente."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.core.config import (
    BRAND_DIR,
    CACHE_DIR,
    CLIPS_DIR,
    COOKIES_FILE,
    EXPORTS_DIR,
    TRANSCRIPTS_DIR,
    ensure_dirs,
    find_ffmpeg,
    find_ffprobe,
    load_settings,
    update_section,
)
from backend.core.encoders import probe_working_encoders
from backend.core.llm_providers import list_gemini_models, list_ollama_models, test_ai_connection
from backend.core.transcriber import is_local_whisper_installed
from backend.core.viral_combo import (
    generate_ig_reel_cover,
    generate_page_logo,
    generate_viral_card_headline,
    generate_viral_foreign_caption,
    normalize_reel_cover_image,
    render_page_template_canvas,
)

router = APIRouter(prefix="/api", tags=["settings"])


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


@router.get("/settings")
def get_all_settings() -> dict[str, Any]:
    return load_settings()


@router.put("/settings/{section}")
def patch_settings_section(section: str, body: dict[str, Any]) -> dict[str, Any]:
    if section not in {"ai", "transcription", "studio", "brand", "viral", "radar", "safety"}:
        raise HTTPException(status_code=400, detail=f"Seção inválida: {section}")
    updated = update_section(section, body)
    return {section: updated[section]}


@router.get("/settings/cookies-status")
def get_cookies_status() -> dict[str, Any]:
    """Retorna o status da autenticação oficial do yt-dlp (cookies.txt ou navegador)."""
    ensure_dirs()
    has_file = COOKIES_FILE.exists() and COOKIES_FILE.stat().st_size > 20
    size_kb = round(COOKIES_FILE.stat().st_size / 1024, 1) if has_file else 0.0
    browser = str((load_settings().get("radar") or {}).get("cookies_browser") or "").strip().lower()
    return {"has_file": has_file, "size_kb": size_kb, "browser": browser}


@router.post("/settings/cookies-upload")
async def upload_cookies_file(file: UploadFile = File(...)) -> dict[str, Any]:
    """Recebe o arquivo cookies.txt (formato Netscape) exportado pelo próprio usuário."""
    ensure_dirs()
    raw = await file.read()
    if not raw or len(raw) < 20:
        raise HTTPException(status_code=400, detail="Arquivo cookies.txt vazio ou inválido.")
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Arquivo muito grande (máximo 5 MB).")
    try:
        text = raw.decode("utf-8", errors="replace")
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Não foi possível ler o arquivo de texto.") from exc
    if "\t" not in text and "netscape" not in text.lower():
        raise HTTPException(
            status_code=400,
            detail="O arquivo não parece um cookies.txt no formato Netscape (use a extensão 'Get cookies.txt LOCALLY').",
        )
    COOKIES_FILE.write_bytes(raw)
    return {
        "ok": True,
        "has_file": True,
        "size_kb": round(len(raw) / 1024, 1),
    }


@router.delete("/settings/cookies-file")
def delete_cookies_file() -> dict[str, Any]:
    """Remove o arquivo cookies.txt salvo localmente."""
    COOKIES_FILE.unlink(missing_ok=True)
    return {"ok": True, "has_file": False, "size_kb": 0.0}


@router.post("/viral/profiles/{profile_id}/avatar")
async def upload_profile_avatar(profile_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
    ensure_dirs()
    ext = Path(file.filename or "avatar.png").suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(status_code=400, detail="Envie uma imagem PNG, JPG ou WebP.")
    safe_id = "".join(c for c in profile_id if c.isalnum() or c in ("-", "_"))[:32]
    filename = f"profile_{safe_id}{ext}"
    dest = BRAND_DIR / filename
    with dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    return {"avatar_filename": filename, "avatar_url": f"/api/viral/avatar/{filename}"}


@router.get("/viral/avatar/{filename}")
def get_profile_avatar(filename: str, download: bool = False) -> FileResponse:
    safe_name = Path(filename).name
    p = BRAND_DIR / safe_name
    if not p.exists():
        raise HTTPException(status_code=404, detail="Avatar não encontrado.")
    if download:
        return FileResponse(p, media_type="image/png", filename=safe_name)
    return FileResponse(p)


@router.post("/viral/profiles/{profile_id}/generate-logo")
def generate_profile_logo(profile_id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    settings = load_settings()
    payload = body or {}
    res = generate_page_logo(
        profile_id=profile_id,
        page_name=str(payload.get("name") or "Minha Página"),
        page_theme=str(payload.get("theme") or "memes"),
        custom_style=str(payload.get("custom_style") or ""),
        ai_cfg=settings["ai"],
        logo_provider=str(payload.get("logo_provider") or "auto"),
    )
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error") or "Falha ao gerar logo.")
    return res


@router.post("/viral/profiles/{profile_id}/ig-cover")
async def upload_profile_ig_cover(profile_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
    """Faz upload de uma imagem de capa padrão 9:16 (1080x1920) para Reels do Instagram."""
    ensure_dirs()
    ext = Path(file.filename or "cover.jpg").suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(status_code=400, detail="Envie uma imagem PNG, JPG ou WebP.")
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Arquivo de imagem vazio.")
    safe_id = "".join(c for c in profile_id if c.isalnum() or c in ("-", "_"))[:32]
    import time as _t

    filename = f"ig_cover_{safe_id}_{int(_t.time())}.jpg"
    dest = BRAND_DIR / filename
    try:
        normalize_reel_cover_image(raw, dest)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Não foi possível processar a imagem de capa: {exc}") from exc
    return {"cover_filename": filename, "cover_url": f"/api/viral/ig-cover/{filename}"}


@router.get("/viral/ig-cover/{filename}")
def get_profile_ig_cover(filename: str, download: bool = False) -> FileResponse:
    safe_name = Path(filename).name
    p = BRAND_DIR / safe_name
    if not p.exists():
        raise HTTPException(status_code=404, detail="Capa de Reels não encontrada.")
    if download:
        return FileResponse(p, media_type="image/jpeg", filename=safe_name)
    return FileResponse(p, media_type="image/jpeg")


@router.post("/viral/profiles/{profile_id}/generate-ig-cover")
def generate_profile_ig_cover(profile_id: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Gera capa 9:16 para Reels do Instagram usando IA (ou capa editorial local)."""
    settings = load_settings()
    payload = body or {}
    res = generate_ig_reel_cover(
        profile_id=profile_id,
        page_name=str(payload.get("name") or "Minha Página"),
        page_theme=str(payload.get("theme") or "geral"),
        custom_style=str(payload.get("custom_style") or ""),
        overlay_text=str(payload.get("overlay_text") or ""),
        page_handle=str(payload.get("handle") or ""),
        ai_cfg=settings.get("ai", {}),
        provider=str(payload.get("provider") or "auto"),
    )
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error") or "Falha ao gerar capa.")
    return res


@router.post("/viral/generate-caption")
def test_generate_viral_caption(body: dict[str, Any] | None = None) -> dict[str, Any]:
    settings = load_settings()
    ai_cfg = settings["ai"]
    viral_cfg = settings.get("viral", {})
    payload = body or {}
    language = payload.get("language") or viral_cfg.get("foreign_caption_language", "ja")
    custom_theme = payload.get("custom_theme") if "custom_theme" in payload else viral_cfg.get("foreign_caption_custom_theme", "")
    similarity = int(payload.get("similarity_percent") or viral_cfg.get("foreign_caption_similarity", 75))
    base_caption = payload.get("base_caption") if "base_caption" in payload else viral_cfg.get("foreign_caption_base_text", "")
    themes_pt = payload.get("themes_pt") if "themes_pt" in payload else viral_cfg.get("foreign_caption_themes_pt")
    recent = list(viral_cfg.get("recent_themes") or [])
    result = generate_viral_foreign_caption(
        ai_cfg=ai_cfg,
        language=language,
        custom_theme=custom_theme,
        recent_themes=recent,
        similarity_percent=similarity,
        base_caption=base_caption,
        themes_pt=themes_pt,
    )
    if result.get("theme"):
        recent.append(result["theme"])
        update_section("viral", {"recent_themes": recent[-30:]})
    return result


@router.post("/viral/generate-hook")
def generate_viral_hook(body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Gera texto apelativo curto e de alto engajamento (IA + banco por nicho) para o topo do Card 9:16."""
    data = body or {}
    settings = load_settings()
    ai_cfg = settings.get("ai", {})
    viral = settings.get("viral", {})
    profiles = viral.get("profiles") or []
    active_id = viral.get("active_profile_id")
    active_prof = next((p for p in profiles if p.get("id") == active_id), None) or (profiles[0] if profiles else {})
    niche = str(data.get("niche") or (active_prof or {}).get("theme") or "geral").strip()
    language = str(data.get("language") or (active_prof or {}).get("language") or "pt").strip()
    return generate_viral_card_headline(
        source_title=str(data.get("title") or ""),
        niche=niche,
        transcript_hint=str(data.get("transcript_hint") or ""),
        ai_cfg=ai_cfg,
        language=language,
        exclude_recent=data.get("exclude_recent") or [],
    )


@router.post("/viral/preview-template")
def preview_page_template(body: dict[str, Any]) -> dict[str, Any]:
    ensure_dirs()
    profile = body.get("profile") or {}
    header_text = body.get("header_text", "")
    card_theme = body.get("card_theme")
    text_align = body.get("text_align", "center")
    font_size = int(body.get("font_size", 56))
    video_aspect = body.get("video_aspect")
    out_png = CACHE_DIR / "viral_template_preview.png"
    box = render_page_template_canvas(
        profile,
        header_text,
        out_png,
        video_aspect=video_aspect,
        text_align=text_align,
        font_size=font_size,
        card_theme=card_theme,
    )
    return {"preview_url": f"/api/viral/preview-template/image?t={out_png.stat().st_mtime_ns}", "video_box": box}


@router.get("/viral/preview-template/image")
def get_preview_template_image() -> FileResponse:
    p = CACHE_DIR / "viral_template_preview.png"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Preview ainda não gerado.")
    return FileResponse(p, media_type="image/png")


@router.post("/settings/ai/test")
def test_ai(body: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = load_settings()["ai"]
    if body:
        cfg = {**cfg, **body}
    return test_ai_connection(cfg)


@router.get("/settings/ai/ollama-models")
def get_ollama_models(url: str | None = None) -> dict[str, Any]:
    cfg = load_settings()["ai"]
    target_url = url or cfg.get("ollama_url", "http://127.0.0.1:11434")
    models = list_ollama_models(target_url)
    return {"url": target_url, "online": len(models) > 0, "models": models}


@router.post("/settings/ai/gemini-models")
def get_gemini_models(body: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = load_settings()["ai"]
    api_key = (body or {}).get("api_key") or cfg.get("gemini_api_key", "")
    models = list_gemini_models(api_key)
    return {"models": models}


@router.post("/settings/brand/logo")
async def upload_brand_logo(file: UploadFile = File(...)) -> dict[str, Any]:
    ensure_dirs()
    ext = Path(file.filename or "logo.png").suffix.lower()
    if ext not in {".png", ".webp"}:
        raise HTTPException(status_code=400, detail="Envie uma imagem PNG ou WebP com transparência.")
    filename = f"channel_logo{ext}"
    dest = BRAND_DIR / filename
    with dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    updated = update_section("brand", {"logo_filename": filename, "enabled": True})
    return {"brand": updated["brand"], "logo_url": "/api/settings/brand/logo"}


@router.get("/settings/brand/logo")
def get_brand_logo() -> FileResponse:
    brand = load_settings().get("brand", {})
    fname = brand.get("logo_filename")
    if not fname:
        raise HTTPException(status_code=404, detail="Nenhuma logo configurada.")
    p = BRAND_DIR / fname
    if not p.exists():
        raise HTTPException(status_code=404, detail="Arquivo da logo não encontrado.")
    media_type = "image/webp" if p.suffix.lower() == ".webp" else "image/png"
    return FileResponse(p, media_type=media_type)


@router.delete("/settings/brand/logo")
def delete_brand_logo() -> dict[str, Any]:
    brand = load_settings().get("brand", {})
    fname = brand.get("logo_filename")
    if fname:
        (BRAND_DIR / fname).unlink(missing_ok=True)
    updated = update_section("brand", {"logo_filename": None, "enabled": False})
    return {"brand": updated["brand"]}


@router.get("/environment")
def environment_diagnostics() -> dict[str, Any]:
    ensure_dirs()
    ffmpeg = find_ffmpeg()
    ffprobe = find_ffprobe()
    encoders = probe_working_encoders(ffmpeg) if ffmpeg else []
    ai_cfg = load_settings()["ai"]
    ollama_models = list_ollama_models(ai_cfg.get("ollama_url", "http://127.0.0.1:11434"))

    return {
        "python_version": sys.version.split()[0],
        "ffmpeg": {"installed": bool(ffmpeg), "path": ffmpeg},
        "ffprobe": {"installed": bool(ffprobe), "path": ffprobe},
        "encoders": encoders,
        "whisper_local_installed": is_local_whisper_installed(),
        "ollama": {
            "url": ai_cfg.get("ollama_url"),
            "online": len(ollama_models) > 0,
            "models": ollama_models,
        },
        "storage": {
            "cache_bytes": _dir_size_bytes(CACHE_DIR),
            "transcripts_bytes": _dir_size_bytes(TRANSCRIPTS_DIR),
            "clips_bytes": _dir_size_bytes(CLIPS_DIR),
            "exports_bytes": _dir_size_bytes(EXPORTS_DIR),
        },
    }


@router.post("/environment/clear-cache")
def clear_cache() -> dict[str, Any]:
    """Limpa arquivos temporários de cache e pastas de revisão órfãs, preservando o base.mp4 dos vídeos ativos na Biblioteca."""
    ensure_dirs()
    before = _dir_size_bytes(CACHE_DIR)
    active_clip_ids = {p.stem for p in CLIPS_DIR.glob("*.json")}
    protected_files = {"server_tray.log", ".restart_requested", ".shutdown_requested"}

    for child in CACHE_DIR.iterdir():
        if child.name in protected_files:
            continue
        if child.is_dir() and child.name == "review":
            for rev_sub in child.iterdir():
                if rev_sub.is_dir() and rev_sub.name not in active_clip_ids:
                    shutil.rmtree(rev_sub, ignore_errors=True)
            continue
        if child.is_dir():
            shutil.rmtree(child, ignore_errors=True)
        else:
            child.unlink(missing_ok=True)
    after = _dir_size_bytes(CACHE_DIR)
    return {"freed_bytes": max(0, before - after)}
