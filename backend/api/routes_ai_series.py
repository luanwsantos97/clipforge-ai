"""Rotas REST do Criador de Vídeos com IA (Novelas & Séries por Capítulos)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.core.ai_video_studio import (
    CTA_MODES,
    READY_PROMPTS,
    RETRO_CATEGORIES,
    RETRO_DECADES,
    SERIES_GENRES,
    VISUAL_STYLES,
    delete_series_project,
    generate_series_script,
    list_series_projects,
    load_series_project,
    pick_random_retro_prompt,
    save_series_project,
    series_render_manager,
    suggest_series_ideas,
)
from backend.core.config import AI_SERIES_DIR, load_settings

router = APIRouter(prefix="/api/ai-series", tags=["ai-series"])


class SeriesGenerateScriptRequest(BaseModel):
    premise: str = Field(..., min_length=4)
    genre: str = Field(default="novela")
    num_chapters: int = Field(default=3, ge=1, le=10)
    target_duration: int = Field(default=45, ge=5, le=90)
    language: str = Field(default="pt")
    visual_style: str = Field(default="cinematic")
    cta_mode: str = Field(default="follow_next")
    extra_instructions: str = Field(default="")
    script_format: str = Field(default="standard")
    scenes_per_chapter: int | None = Field(default=None, ge=1, le=15)


class SeriesRenderRequest(BaseModel):
    chapter_numbers: list[int] = Field(..., min_length=1)
    voice: str = Field(default="pt-BR-AntonioNeural")
    rate: str = Field(default="+5%")
    image_engine: str = Field(default="auto")
    bg_music_filename: str | None = None
    bg_music_volume: float = Field(default=0.22, ge=0.05, le=1.0)
    burn_subtitles: bool = Field(default=True)
    show_chapter_badge: bool = Field(default=True)
    force_regenerate_images: bool = Field(default=False)
    use_clip_audio: bool = Field(default=False)
    transition_mode: str = Field(default="xfade")


@router.get("/presets")
def get_series_presets() -> dict[str, Any]:
    return {
        "genres": SERIES_GENRES,
        "visual_styles": VISUAL_STYLES,
        "cta_modes": CTA_MODES,
        "ready_prompts": READY_PROMPTS,
        "retro_categories": RETRO_CATEGORIES,
        "retro_decades": RETRO_DECADES,
    }


@router.post("/random-retro")
def get_random_retro_prompt(body: dict[str, Any] | None = None) -> dict[str, Any]:
    """Sorteia um prompt Retrô/Vintage pronto (sem repetir) ou inventa um inédito com IA."""
    payload = body or {}
    item = pick_random_retro_prompt(
        category=str(payload.get("category") or "all"),
        decade=str(payload.get("decade") or "all"),
        exclude_ids=list(payload.get("exclude_ids") or []),
        use_ai=bool(payload.get("use_ai", False)),
        ai_cfg=load_settings().get("ai", {}),
    )
    return {"prompt": item}


@router.post("/suggest-ideas")
def suggest_ideas(body: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = body or {}
    genre = str(payload.get("genre") or "novela")
    language = str(payload.get("language") or "pt")
    ideas = suggest_series_ideas(genre=genre, language=language, ai_cfg=load_settings()["ai"])
    return {"ideas": ideas}


@router.get("")
def list_all_series() -> dict[str, Any]:
    return {"series": list_series_projects()}


@router.get("/render-status")
def get_render_status() -> dict[str, Any]:
    return series_render_manager.status()


@router.post("/generate-script")
def create_series_script(req: SeriesGenerateScriptRequest) -> dict[str, Any]:
    try:
        series = generate_series_script(
            premise=req.premise,
            genre=req.genre,
            num_chapters=req.num_chapters,
            target_duration=req.target_duration,
            language=req.language,
            visual_style=req.visual_style,
            cta_mode=req.cta_mode,
            extra_instructions=req.extra_instructions,
            script_format=req.script_format,
            scenes_per_chapter=req.scenes_per_chapter,
            ai_cfg=load_settings()["ai"],
        )
        return {"series": series}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.put("/{series_id}")
def update_series_script(series_id: str, body: dict[str, Any]) -> dict[str, Any]:
    try:
        existing = load_series_project(series_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    for key in (
        "series_title",
        "character_bible",
        "host_anchor_prompt",
        "script_format",
        "chapters",
        "visual_style",
        "genre",
        "language",
    ):
        if key in body:
            existing[key] = body[key]
    saved = save_series_project(existing)
    return {"series": saved}


@router.post("/{series_id}/render")
def start_series_render(series_id: str, req: SeriesRenderRequest) -> dict[str, Any]:
    try:
        load_series_project(series_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    try:
        st = series_render_manager.start_render(
            series_id=series_id,
            chapter_numbers=req.chapter_numbers,
            voice=req.voice,
            rate=req.rate,
            image_engine=req.image_engine,
            bg_music_filename=req.bg_music_filename,
            bg_music_volume=req.bg_music_volume,
            burn_subtitles=req.burn_subtitles,
            show_chapter_badge=req.show_chapter_badge,
            force_regenerate_images=req.force_regenerate_images,
            use_clip_audio=req.use_clip_audio,
            transition_mode=req.transition_mode,
        )
        return {"status": st}
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


def _store_scene_media_bytes(
    assets_dir: Path,
    sc: dict[str, Any],
    scene_number: int,
    filename: str,
    content: bytes,
) -> str:
    ext = Path(filename or "clip.mp4").suffix.lower()
    assets_dir.mkdir(parents=True, exist_ok=True)
    raw_png = assets_dir / f"sc_{scene_number}_raw.png"

    if ext in (".mp4", ".mov", ".webm", ".mkv"):
        fname = f"sc_{scene_number}_custom{ext}"
        vid_path = assets_dir / fname
        vid_path.write_bytes(content)
        sc["custom_video_file"] = fname
        sc["custom_image_imported"] = False
        sc["visual_engine"] = "flow_upload"
        # Extrai thumbnail da cena para preview imediato na interface
        from backend.core.config import find_ffmpeg
        import subprocess

        ffmpeg = find_ffmpeg()
        if ffmpeg:
            subprocess.run(
                [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", "0.3", "-i", str(vid_path), "-frames:v", "1", str(raw_png)],
                capture_output=True,
            )
        sc["has_preview"] = raw_png.exists()
        return "video"

    if ext in (".png", ".jpg", ".jpeg", ".webp"):
        from PIL import Image
        import io
        from backend.core.ai_video_studio import _fit_cover_916

        im = _fit_cover_916(Image.open(io.BytesIO(content)))
        im.save(raw_png, format="PNG")
        sc["custom_video_file"] = None
        sc["custom_image_imported"] = True
        sc["visual_engine"] = "pro_image_upload"
        sc["has_preview"] = True
        return "image"

    raise HTTPException(status_code=400, detail="Use MP4/MOV/WEBM (Google Flow/Veo) ou PNG/JPG/WEBP (Nano Banana / Gemini PRO).")


@router.get("/downloads/recent")
def list_recent_downloads(limit: int = 24) -> dict[str, Any]:
    """Lista vídeos e imagens recentes na pasta Downloads do usuário (ideal para puxar clipes do Google Flow / Nano Banana PRO)."""
    dl_dir = Path.home() / "Downloads"
    if not dl_dir.exists():
        return {"folder": str(dl_dir), "files": []}
    allowed = {".mp4", ".mov", ".webm", ".mkv", ".png", ".jpg", ".jpeg", ".webp"}
    found: list[dict[str, Any]] = []
    for p in dl_dir.iterdir():
        if not p.is_file() or p.suffix.lower() not in allowed:
            continue
        try:
            st = p.stat()
            if st.st_size < 2048:
                continue
            found.append(
                {
                    "filename": p.name,
                    "kind": "video" if p.suffix.lower() in {".mp4", ".mov", ".webm", ".mkv"} else "image",
                    "size_kb": round(st.st_size / 1024.0, 1),
                    "mtime": st.st_mtime,
                }
            )
        except Exception:
            continue
    found.sort(key=lambda x: x["mtime"], reverse=True)
    return {"folder": str(dl_dir), "files": found[: max(1, min(60, int(limit or 24)))]}


@router.post("/{series_id}/chapters/{chapter_number}/scenes/{scene_number}/upload-media")
async def upload_scene_media(
    series_id: str,
    chapter_number: int,
    scene_number: int,
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """Permite subir um clipe MP4 gerado no Google Flow / Veo / Kling (ou imagem PNG/JPG) direto numa cena."""
    try:
        series = load_series_project(series_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    ch = next((c for c in (series.get("chapters") or []) if int(c.get("chapter_number", 0)) == chapter_number), None)
    if not ch:
        raise HTTPException(status_code=404, detail="Capítulo não encontrado.")
    sc = next((s for s in (ch.get("scenes") or []) if int(s.get("scene_number", 0)) == scene_number), None)
    if not sc:
        raise HTTPException(status_code=404, detail="Cena não encontrada.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")

    assets_dir = AI_SERIES_DIR / series_id / f"ch_{chapter_number}"
    _store_scene_media_bytes(assets_dir, sc, scene_number, file.filename or "clip.mp4", content)
    saved = save_series_project(series)
    return {"series": saved}


@router.post("/{series_id}/chapters/{chapter_number}/upload-batch")
async def upload_chapter_batch_media(
    series_id: str,
    chapter_number: int,
    files: list[UploadFile] = File(...),
) -> dict[str, Any]:
    """Importa vários clipes MP4 do Google Flow ou imagens do Nano Banana PRO de uma só vez para as Cenas 1..N."""
    try:
        series = load_series_project(series_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    ch = next((c for c in (series.get("chapters") or []) if int(c.get("chapter_number", 0)) == chapter_number), None)
    if not ch:
        raise HTTPException(status_code=404, detail="Capítulo não encontrado.")
    scenes = ch.get("scenes") or []
    if not scenes:
        raise HTTPException(status_code=400, detail="Capítulo sem cenas.")

    assets_dir = AI_SERIES_DIR / series_id / f"ch_{chapter_number}"
    imported = 0
    for sc, uf in zip(scenes, files):
        content = await uf.read()
        if not content:
            continue
        _store_scene_media_bytes(assets_dir, sc, int(sc["scene_number"]), uf.filename or "clip.mp4", content)
        imported += 1

    saved = save_series_project(series)
    return {"series": saved, "imported": imported}


@router.post("/{series_id}/chapters/{chapter_number}/import-from-downloads")
def import_chapter_from_downloads(
    series_id: str,
    chapter_number: int,
    body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Puxa automaticamente da pasta Downloads os clipes/imagens recém-baixados do Google Flow / Gemini PRO para as Cenas 1..N."""
    try:
        series = load_series_project(series_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    ch = next((c for c in (series.get("chapters") or []) if int(c.get("chapter_number", 0)) == chapter_number), None)
    if not ch:
        raise HTTPException(status_code=404, detail="Capítulo não encontrado.")
    scenes = ch.get("scenes") or []
    if not scenes:
        raise HTTPException(status_code=400, detail="Capítulo sem cenas.")

    payload = body or {}
    dl_dir = (Path.home() / "Downloads").resolve()
    if not dl_dir.exists():
        raise HTTPException(status_code=404, detail="Pasta Downloads não encontrada.")

    req_names = payload.get("filenames")
    chosen_paths: list[Path] = []
    if isinstance(req_names, list) and req_names:
        for fn in req_names:
            cand = (dl_dir / Path(str(fn)).name).resolve()
            if cand.exists() and cand.is_file() and cand.parent == dl_dir:
                chosen_paths.append(cand)
    else:
        # Auto-pega os últimos N arquivos de mídia (vídeo ou imagem conforme filtro) em ordem cronológica (1º baixado -> Cena 1)
        kind_filter = str(payload.get("kind") or "all").lower()
        vid_ext = {".mp4", ".mov", ".webm", ".mkv"}
        img_ext = {".png", ".jpg", ".jpeg", ".webp"}
        allowed = vid_ext if kind_filter == "video" else (img_ext if kind_filter == "image" else (vid_ext | img_ext))
        cands = [p for p in dl_dir.iterdir() if p.is_file() and p.suffix.lower() in allowed and p.stat().st_size > 2048]
        cands.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        latest_n = cands[: len(scenes)]
        latest_n.reverse()  # Mais antigo dos N primeiros -> Cena 1; mais recente -> Última cena!
        chosen_paths = latest_n

    if not chosen_paths:
        raise HTTPException(status_code=400, detail="Nenhum vídeo ou imagem recente encontrado na pasta Downloads.")

    assets_dir = AI_SERIES_DIR / series_id / f"ch_{chapter_number}"
    imported_files: list[str] = []
    for sc, fp in zip(scenes, chosen_paths):
        _store_scene_media_bytes(assets_dir, sc, int(sc["scene_number"]), fp.name, fp.read_bytes())
        imported_files.append(fp.name)

    saved = save_series_project(series)
    return {"series": saved, "imported": len(imported_files), "files": imported_files}


@router.post("/{series_id}/chapters/{chapter_number}/capture-new-download")
def capture_new_download_for_chapter(
    series_id: str,
    chapter_number: int,
    body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Captura automaticamente qualquer novo MP4/imagem baixado do Google Flow, Gemini PRO ou ChatGPT para a próxima cena livre do capítulo."""
    try:
        series = load_series_project(series_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    ch = next((c for c in (series.get("chapters") or []) if int(c.get("chapter_number", 0)) == chapter_number), None)
    if not ch:
        raise HTTPException(status_code=404, detail="Capítulo não encontrado.")
    scenes = ch.get("scenes") or []
    if not scenes:
        return {"captured": False}

    payload = body or {}
    since_ts = float(payload.get("since_ts") or 0.0)
    ignore = {str(x) for x in (payload.get("ignore_files") or [])}
    target_scene_num = payload.get("scene_number")

    dl_dir = Path.home() / "Downloads"
    if not dl_dir.exists():
        return {"captured": False}

    allowed = {".mp4", ".mov", ".webm", ".mkv", ".png", ".jpg", ".jpeg", ".webp"}
    cands: list[Path] = []
    for p in dl_dir.iterdir():
        if not p.is_file() or p.suffix.lower() not in allowed or p.name in ignore:
            continue
        try:
            st = p.stat()
            if st.st_size < 4096:
                continue
            if since_ts > 0 and st.st_mtime < since_ts - 2.0:
                continue
            cands.append(p)
        except Exception:
            continue

    if not cands:
        return {"captured": False}

    newest = max(cands, key=lambda p: p.stat().st_mtime)
    # Escolhe cena alvo explícita OU a primeira cena ainda sem mídia importada do Flow/PRO
    target_sc = None
    if target_scene_num is not None:
        target_sc = next((s for s in scenes if int(s.get("scene_number", 0)) == int(target_scene_num)), None)
    if target_sc is None:
        target_sc = next(
            (s for s in scenes if not s.get("custom_video_file") and not s.get("custom_image_imported")),
            scenes[0],
        )

    try:
        raw_bytes = newest.read_bytes()
        assets_dir = AI_SERIES_DIR / series_id / f"ch_{chapter_number}"
        kind = _store_scene_media_bytes(assets_dir, target_sc, int(target_sc["scene_number"]), newest.name, raw_bytes)
    except Exception:
        return {"captured": False}

    saved = save_series_project(series)
    return {
        "captured": True,
        "filename": newest.name,
        "kind": kind,
        "scene_number": int(target_sc["scene_number"]),
        "series": saved,
    }


@router.get("/colab-notebook")
def download_colab_gpu_notebook():
    """Baixa o notebook pronto de 1 clique do Google Colab (GPU T4 Grátis · LTX-Video) para conectar no ClipForge."""
    from backend.core.config import BASE_DIR

    nb_path = BASE_DIR / "notebooks" / "ClipForge_Free_GPU_Video_Server.ipynb"
    if not nb_path.exists():
        raise HTTPException(status_code=404, detail="Notebook Colab não encontrado.")
    return FileResponse(
        nb_path,
        media_type="application/x-ipynb+json",
        filename="ClipForge_Free_GPU_Video_Server.ipynb",
    )


@router.get("/{series_id}/chapters/{chapter_number}/scenes/{scene_number}/preview")
def get_scene_preview(series_id: str, chapter_number: int, scene_number: int):
    img = AI_SERIES_DIR / series_id / f"ch_{chapter_number}" / f"sc_{scene_number}_raw.png"
    if not img.exists():
        raise HTTPException(status_code=404, detail="Preview da cena ainda não gerado.")
    return FileResponse(img, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.delete("/{series_id}")
def remove_series(series_id: str) -> dict[str, Any]:
    if not delete_series_project(series_id):
        raise HTTPException(status_code=404, detail="Série não encontrada.")
    return {"deleted": series_id}
