"""Downloader direto de vídeos (TikTok, YouTube, Instagram, Facebook) com integração nativa à Biblioteca:
- Baixa em alta qualidade (MP4 H.264/AAC compatível com Reels/Facebook, sem marca d'água no TikTok)
- Remove metadados automaticamente (-map_metadata -1)
- Opção de remover áudio original (mudo) ou já aplicar o Card 9:16 da página ativa
- Salva direto na Biblioteca (data/clips/) + base de revisão para o Estúdio de Edição e Legendas
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from backend.core.config import (
    CACHE_DIR,
    CLIPS_DIR,
    apply_ytdlp_auth_options,
    ensure_dirs,
    find_ffmpeg,
    load_settings,
)


def detect_download_platform(url: str) -> str:
    low = (url or "").strip().lower()
    if "tiktok.com" in low or "vm.tiktok" in low:
        return "tiktok"
    if "instagram.com" in low or "instagr.am" in low:
        return "instagram"
    if "facebook.com" in low or "fb.watch" in low or "fb.com" in low:
        return "facebook"
    if "youtube.com" in low or "youtu.be" in low:
        return "youtube"
    return "other"


def _probe_media(path: Path) -> dict[str, Any]:
    ffmpeg = find_ffmpeg()
    info = {"duration": 0.0, "width": 0, "height": 0, "vcodec": "", "acodec": "", "has_audio": False}
    if not ffmpeg or not path.exists():
        return info
    ffprobe = str(Path(ffmpeg).with_name("ffprobe.exe" if Path(ffmpeg).suffix == ".exe" else "ffprobe"))
    if not Path(ffprobe).exists():
        ffprobe = shutil.which("ffprobe") or ""
    if ffprobe:
        try:
            r = subprocess.run(
                [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if r.returncode == 0 and r.stdout.strip():
                data = json.loads(r.stdout)
                fmt = data.get("format") or {}
                info["duration"] = float(fmt.get("duration") or 0.0)
                for st in data.get("streams") or []:
                    if st.get("codec_type") == "video" and not info["vcodec"]:
                        info["vcodec"] = str(st.get("codec_name") or "").lower()
                        info["width"] = int(st.get("width") or 0)
                        info["height"] = int(st.get("height") or 0)
                    elif st.get("codec_type") == "audio" and not info["acodec"]:
                        info["acodec"] = str(st.get("codec_name") or "").lower()
                        info["has_audio"] = True
                return info
        except Exception:
            pass
    # Fallback via ffmpeg -i stderr
    try:
        r = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True, timeout=12)
        err = r.stderr or ""
        m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
        if m_dur:
            info["duration"] = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))
        m_dim = re.search(r"Video:.*?,\s*(\d{3,5})x(\d{3,5})", err)
        if m_dim:
            info["width"] = int(m_dim.group(1))
            info["height"] = int(m_dim.group(2))
        if "Audio:" in err:
            info["has_audio"] = True
    except Exception:
        pass
    return info


def _friendly_download_error(exc: Exception, platform: str) -> str:
    msg = str(exc or "").strip()
    low = msg.lower()
    if "not a bot" in low or "confirm you" in low or "login" in low or "sign in" in low or "cookies" in low or "authentication" in low or "private" in low:
        if platform == "youtube":
            return (
                "O YouTube pediu confirmação de conta ('Sign in to confirm you're not a bot'). "
                "Abra Configurações → Fontes & Downloads → Autenticação de Downloads e envie seu arquivo cookies.txt "
                "(ou selecione seu navegador) para baixar autenticado."
            )
        if platform == "instagram":
            return (
                "Este vídeo do Instagram exige login ou é privado. Para baixar Reels que pedem conta, "
                "envie seu cookies.txt em Configurações → Fontes & Downloads."
            )
        if platform == "facebook":
            return (
                "Este vídeo do Facebook exige login ou é privado. Para baixar vídeos que pedem conta, "
                "envie seu cookies.txt em Configurações → Fontes & Downloads."
            )
        return "Este link exige login/autenticação para download. Envie seu cookies.txt em Configurações → Fontes & Downloads."
    if "unavailable" in low or "not available" in low or "404" in low:
        return "Vídeo indisponível, removido ou link inválido."
    if "unsupported url" in low:
        return "Link não reconhecido. Cole a URL completa do vídeo (TikTok, YouTube, Instagram ou Facebook)."
    return msg[:220] or "Falha desconhecida ao baixar vídeo."


def download_video_to_library(
    url: str,
    title: str = "",
    quality: str = "best",
    strip_metadata: bool = True,
    mute_audio: bool = False,
    apply_page_template: bool = False,
    on_progress: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """Baixa um vídeo de TikTok, YouTube, Instagram ou Facebook e registra direto na Biblioteca (CLIPS_DIR)."""
    import yt_dlp

    ensure_dirs()
    clean_url = (url or "").strip()
    if not clean_url.startswith(("http://", "https://")):
        raise ValueError("Informe uma URL válida começando com https://")

    platform = detect_download_platform(clean_url)
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("FFmpeg não encontrado no sistema.")

    clip_id = f"dl_{uuid.uuid4().hex[:10]}"
    work_dir = CACHE_DIR / "downloads_tmp" / clip_id
    work_dir.mkdir(parents=True, exist_ok=True)

    def _emit(pct: int, msg: str) -> None:
        if on_progress:
            try:
                on_progress(pct, msg)
            except Exception:
                pass

    _emit(5, f"Conectando ({platform.upper()})...")

    def _ydl_hook(d: dict[str, Any]) -> None:
        st = d.get("status")
        if st == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            if total > 0:
                pct = 10 + int(min(1.0, done / total) * 65)
                _emit(pct, f"Baixando vídeo ({int(done / total * 100)}%)...")
        elif st == "finished":
            _emit(76, "Download concluído! Preparando MP4 limpo...")

    fmt = (
        "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]/best"
        if quality == "720p"
        else "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best[ext=mp4]/best"
    )

    ydl_opts: dict[str, Any] = {
        "format": fmt,
        "outtmpl": str(work_dir / "raw.%(ext)s"),
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "retries": 3,
        "socket_timeout": 25,
        "ffmpeg_location": str(Path(ffmpeg).parent),
        "progress_hooks": [_ydl_hook],
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            )
        },
    }
    apply_ytdlp_auth_options(ydl_opts)
    from backend.core.safety import apply_ytdlp_safety_options

    apply_ytdlp_safety_options(ydl_opts)

    extracted_title = ""
    extracted_uploader = ""
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(clean_url, download=True) or {}
            extracted_title = str(info.get("title") or "").strip()
            extracted_uploader = str(info.get("uploader") or info.get("channel") or "").strip()
    except Exception as exc:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise RuntimeError(_friendly_download_error(exc, platform)) from exc

    # Localiza o arquivo baixado na pasta temporária
    raw_files = sorted(
        [p for p in work_dir.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".mkv", ".webm", ".mov", ".m4v")],
        key=lambda p: p.stat().st_size,
        reverse=True,
    )
    if not raw_files:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise RuntimeError("Não foi possível localizar o arquivo de vídeo após o download.")
    raw_path = raw_files[0]

    final_title = (title or "").strip() or extracted_title or f"Vídeo {platform.upper()} #{clip_id[-5:]}"
    final_title = final_title[:140]

    # Gera automaticamente a Descrição Viral em outro idioma (#TV番組) se habilitada nas configurações
    settings = load_settings()
    viral_cfg = settings.get("viral") or {}
    viral_caption_obj: dict[str, Any] | None = None
    if viral_cfg.get("foreign_caption_enabled", True):
        try:
            from backend.core.viral_combo import generate_viral_foreign_caption

            viral_caption_obj = generate_viral_foreign_caption(
                ai_cfg=settings.get("ai") or {},
                language=str(viral_cfg.get("foreign_caption_language") or "ja"),
                custom_theme=str(viral_cfg.get("foreign_caption_custom_theme") or ""),
                similarity_percent=int(viral_cfg.get("foreign_caption_similarity") or 75),
                base_caption=str(viral_cfg.get("foreign_caption_base_text") or ""),
                themes_pt=viral_cfg.get("foreign_caption_themes") or None,
            )
        except Exception:
            viral_caption_obj = None

    try:
        if apply_page_template:
            # Aplica o Card 9:16 da página ativa automaticamente
            from backend.core.composer import render_clip
            from backend.core.viral_combo import generate_viral_card_headline

            _emit(82, "Aplicando Card 9:16 da página ativa...")
            profiles = viral_cfg.get("profiles") or []
            active_id = viral_cfg.get("active_profile_id")
            active_prof = next((p for p in profiles if p.get("id") == active_id), profiles[0] if profiles else None)
            media_meta = _probe_media(raw_path)
            dur = max(1.0, float(media_meta["duration"] or 15.0))
            if (title or "").strip():
                header_txt = title.strip()
            else:
                hl_res = generate_viral_card_headline(
                    source_title=final_title,
                    niche=str((active_prof or {}).get("niche") or ""),
                    ai_cfg=settings.get("ai"),
                )
                header_txt = (
                    str(hl_res.get("headline") or "").strip()
                    if isinstance(hl_res, dict)
                    else str(hl_res or "").strip()
                ) or final_title
            page_tpl = None
            if active_prof:
                page_tpl = {
                    "enabled": True,
                    "profile": active_prof,
                    "header_text": header_txt,
                    "card_theme": active_prof.get("card_theme") or "light",
                }
            src_for_render = raw_path
            if mute_audio:
                muted = work_dir / "muted.mp4"
                subprocess.run(
                    [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_path), "-c:v", "copy", "-an", str(muted)],
                    check=True,
                    timeout=90,
                )
                src_for_render = muted

            record = render_clip(
                source_video=src_for_render,
                clip_id=clip_id,
                start=0.0,
                end=dur,
                segments=[],
                studio_cfg={**settings.get("studio", {}), "subtitle_enabled": False},
                brand_cfg={"enabled": False},
                metadata={
                    "title": final_title,
                    "mode": "downloaded",
                    "source_url": clean_url,
                    "platform": platform,
                    "uploader": extracted_uploader,
                    "score": 90,
                },
                page_template=page_tpl,
                viral_caption=viral_caption_obj,
            )
            record["platform"] = platform
            record["orientation"] = "9:16"
            record["video_url"] = f"/api/clips/{clip_id}/video"
            record["thumb_url"] = f"/api/clips/{clip_id}/thumb" if record.get("thumb_file") else None
            (CLIPS_DIR / f"{clip_id}.json").write_text(
                json.dumps(record, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            _emit(100, "Vídeo salvo na Biblioteca com Card da Página!")
            return record

        # Modo Download Puro (Original Limpo -> MP4 compatível H.264/AAC + remoção de metadados)
        _emit(82, "Otimizando MP4 e removendo metadados...")
        media_meta = _probe_media(raw_path)
        out_video = CLIPS_DIR / f"{clip_id}.mp4"
        thumb_path = CLIPS_DIR / f"{clip_id}.jpg"
        review_dir = CACHE_DIR / "review" / clip_id
        review_dir.mkdir(parents=True, exist_ok=True)
        review_base = review_dir / "base.mp4"

        v_compat = media_meta["vcodec"] in ("h264", "avc1") and raw_path.suffix.lower() == ".mp4"
        a_compat = (not media_meta["has_audio"]) or (media_meta["acodec"] in ("aac",)) or mute_audio

        cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_path)]
        if strip_metadata:
            cmd += ["-map_metadata", "-1", "-map_chapters", "-1"]

        if v_compat:
            cmd += ["-c:v", "copy"]
        else:
            cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]

        if mute_audio:
            cmd += ["-an"]
        elif a_compat and media_meta["has_audio"]:
            cmd += ["-c:a", "copy"]
        elif media_meta["has_audio"]:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2"]

        cmd += ["-movflags", "+faststart", str(out_video)]
        subprocess.run(cmd, check=True, timeout=180)

        # Salva base de revisão para funcionar no Estúdio de Edição, Legendas e Reprocessar
        shutil.copy2(out_video, review_base)

        # Gera miniatura JPEG
        _emit(92, "Gerando miniatura e salvando na Biblioteca...")
        final_meta = _probe_media(out_video)
        dur = round(float(final_meta["duration"] or media_meta["duration"] or 0.0), 2)
        seek_t = min(1.0, max(0.0, dur * 0.2)) if dur > 0 else 0.0
        subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-ss", f"{seek_t:.2f}", "-i", str(out_video),
                "-frames:v", "1", "-q:v", "3", str(thumb_path),
            ],
            timeout=25,
        )

        w = final_meta["width"] or media_meta["width"]
        h = final_meta["height"] or media_meta["height"]
        orient = "9:16" if (w > 0 and h > w) else ("16:9" if w > 0 else "9:16")

        clip_record: dict[str, Any] = {
            "id": clip_id,
            "title": final_title,
            "hook": "",
            "reason": f"Baixado diretamente de {platform.upper()}" + (f" · {extracted_uploader}" if extracted_uploader else ""),
            "key_quote": "",
            "score": 90,
            "mode": "downloaded",
            "platform": platform,
            "orientation": orient,
            "width": w,
            "height": h,
            "source_url": clean_url,
            "start": 0.0,
            "end": dur,
            "duration": dur,
            "encoder": "copy" if v_compat else "libx264",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "video_file": out_video.name,
            "thumb_file": thumb_path.name if thumb_path.exists() else None,
            "video_url": f"/api/clips/{clip_id}/video",
            "thumb_url": f"/api/clips/{clip_id}/thumb" if thumb_path.exists() else None,
            "has_review_base": True,
            "segments": [],
            "studio": {"subtitle_enabled": False, "layout": "original"},
            "brand": {"enabled": False},
            "page_template": None,
            "publish_kit": None,
            "viral_caption": viral_caption_obj,
        }
        (CLIPS_DIR / f"{clip_id}.json").write_text(
            json.dumps(clip_record, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        _emit(100, "Pronto na Biblioteca!")
        return clip_record
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


class DownloadQueueManager:
    """Gerencia fila de downloads em background com progresso em tempo real por link."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: list[dict[str, Any]] = []
        self._running = False

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "running": self._running,
                "items": [dict(x) for x in self._items],
                "total": len(self._items),
                "done": sum(1 for x in self._items if x["status"] == "done"),
                "errors": sum(1 for x in self._items if x["status"] == "error"),
            }

    def clear(self) -> dict[str, Any]:
        with self._lock:
            self._items = [x for x in self._items if x["status"] in ("pending", "downloading")]
        return self.get_status()

    def enqueue(
        self,
        urls: list[str],
        title: str = "",
        quality: str = "best",
        strip_metadata: bool = True,
        mute_audio: bool = False,
        apply_page_template: bool = False,
    ) -> dict[str, Any]:
        cleaned = []
        for u in urls:
            s = str(u or "").strip()
            if s.startswith(("http://", "https://")):
                cleaned.append(s)
        if not cleaned:
            raise ValueError("Cole pelo menos 1 link válido (TikTok, YouTube, Instagram ou Facebook).")

        new_entries: list[dict[str, Any]] = []
        for idx, u in enumerate(cleaned):
            entry = {
                "task_id": f"dlt_{uuid.uuid4().hex[:8]}",
                "url": u,
                "platform": detect_download_platform(u),
                "custom_title": title.strip() if (len(cleaned) == 1 and title.strip()) else "",
                "quality": quality,
                "strip_metadata": bool(strip_metadata),
                "mute_audio": bool(mute_audio),
                "apply_page_template": bool(apply_page_template),
                "status": "pending",
                "percent": 0,
                "message": "Na fila...",
                "clip_id": None,
                "clip": None,
                "error": None,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            new_entries.append(entry)

        should_start = False
        with self._lock:
            self._items = new_entries + self._items
            # Mantém últimos 40 registros no histórico visual
            self._items = self._items[:40]
            if not self._running:
                self._running = True
                should_start = True

        if should_start:
            threading.Thread(target=self._worker_loop, daemon=True).start()

        return self.get_status()

    def _worker_loop(self) -> None:
        from backend.core.safety import wait_download_cooldown

        burst_count = 0
        while True:
            next_item: dict[str, Any] | None = None
            with self._lock:
                for it in reversed(self._items):
                    if it["status"] == "pending":
                        it["status"] = "downloading"
                        it["percent"] = 3
                        it["message"] = "Iniciando download..."
                        next_item = it
                        break
                if next_item is None:
                    self._running = False
                    return

            tid = next_item["task_id"]
            burst_count += 1

            def _prog(pct: int, msg: str, _tid: str = tid) -> None:
                with self._lock:
                    for x in self._items:
                        if x["task_id"] == _tid:
                            x["percent"] = pct
                            x["message"] = msg
                            break

            # Pausa humana entre links de um lote para proteger o IP fixo contra rate-limit (429)
            if burst_count > 1:
                wait_download_cooldown(
                    item_index=burst_count,
                    total_items=burst_count + 1,
                    on_log=lambda m: _prog(2, m),
                )

            try:
                clip = download_video_to_library(
                    url=next_item["url"],
                    title=next_item["custom_title"],
                    quality=next_item["quality"],
                    strip_metadata=next_item["strip_metadata"],
                    mute_audio=next_item["mute_audio"],
                    apply_page_template=next_item["apply_page_template"],
                    on_progress=_prog,
                )
                with self._lock:
                    for x in self._items:
                        if x["task_id"] == tid:
                            x["status"] = "done"
                            x["percent"] = 100
                            x["message"] = "Salvo na Biblioteca!"
                            x["clip_id"] = clip["id"]
                            x["clip"] = clip
                            break
            except Exception as exc:
                with self._lock:
                    for x in self._items:
                        if x["task_id"] == tid:
                            x["status"] = "error"
                            x["percent"] = 0
                            x["message"] = "Falha no download"
                            x["error"] = str(exc)
                            break


download_manager = DownloadQueueManager()
