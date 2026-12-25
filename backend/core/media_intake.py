"""Entrada de mídia: arquivos locais, download via yt-dlp, FFprobe e frame de preview."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import threading
from pathlib import Path
from typing import Any, Callable

from backend.core.config import CACHE_DIR, apply_ytdlp_auth_options, ensure_dirs, find_ffmpeg, find_ffprobe

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def is_url(value: str) -> bool:
    v = (value or "").strip().lower()
    return v.startswith("http://") or v.startswith("https://")


def file_signature(path: Path) -> str:
    stat = path.stat()
    raw = f"{path.resolve()}|{stat.st_size}|{int(stat.st_mtime)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def probe_video(video_path: Path) -> dict[str, Any]:
    ffprobe = find_ffprobe()
    if not ffprobe:
        raise RuntimeError("ffprobe não encontrado. Instale o FFmpeg para analisar vídeos.")
    if not video_path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {video_path}")

    cmd = [
        ffprobe,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"Falha ao analisar vídeo com ffprobe: {proc.stderr.strip()}")

    info = json.loads(proc.stdout or "{}")
    streams = info.get("streams", [])
    fmt = info.get("format", {})

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not video_stream:
        raise RuntimeError("O arquivo selecionado não possui faixa de vídeo válida.")

    fps = 30.0
    rate = video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate") or "30/1"
    if "/" in str(rate):
        num, den = str(rate).split("/", 1)
        try:
            fps = float(num) / float(den) if float(den) != 0 else 30.0
        except ValueError:
            fps = 30.0

    return {
        "path": str(video_path.resolve()),
        "name": video_path.name,
        "duration": float(fmt.get("duration") or video_stream.get("duration") or 0.0),
        "width": int(video_stream.get("width") or 1920),
        "height": int(video_stream.get("height") or 1080),
        "fps": round(fps, 2),
        "codec": video_stream.get("codec_name", "unknown"),
        "has_audio": audio_stream is not None,
        "size_bytes": int(fmt.get("size") or video_path.stat().st_size),
    }


def extract_preview_frame(video_path: Path, timestamp_sec: float | None = None) -> tuple[Path, dict[str, Any]]:
    ensure_dirs()
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("FFmpeg não encontrado.")

    meta = probe_video(video_path)
    duration = meta["duration"]
    if timestamp_sec is None:
        ts = min(max(duration * 0.15, 1.0), max(0.0, duration - 0.5)) if duration > 2 else 0.0
    else:
        ts = max(0.0, min(float(timestamp_sec), max(0.0, duration - 0.1)))

    out_path = CACHE_DIR / "preview_frame.jpg"
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{ts:.2f}",
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0 or not out_path.exists():
        raise RuntimeError(f"Não foi possível gerar frame de preview: {proc.stderr.strip()}")
    return out_path, meta


def download_media(
    url: str,
    on_log: Callable[[str], None] | None = None,
    cancel_event: threading.Event | None = None,
    on_progress: Callable[[float], None] | None = None,
) -> Path:
    ensure_dirs()
    downloads_dir = CACHE_DIR / "downloads"
    downloads_dir.mkdir(parents=True, exist_ok=True)

    url_hash = hashlib.sha256(url.strip().encode("utf-8")).hexdigest()[:14]
    existing = list(downloads_dir.glob(f"{url_hash}.*"))
    for cand in existing:
        if cand.suffix.lower() in {".mp4", ".mkv", ".webm", ".mov"} and cand.stat().st_size > 0:
            if on_log:
                on_log(f"Reaproveitando download em cache: {cand.name}")
            if on_progress:
                on_progress(100.0)
            return cand

    import yt_dlp

    out_template = str(downloads_dir / f"{url_hash}.%(ext)s")

    def progress_hook(d: dict[str, Any]) -> None:
        if cancel_event and cancel_event.is_set():
            raise RuntimeError("Download cancelado pelo usuário.")
        if d.get("status") == "downloading":
            pct_str = _ANSI_RE.sub("", d.get("_percent_str", "")).strip()
            speed = _ANSI_RE.sub("", d.get("_speed_str", "")).strip()
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes") or 0
            if on_progress:
                if total > 0:
                    on_progress(min(100.0, (downloaded / total) * 100.0))
                else:
                    try:
                        on_progress(float(pct_str.replace("%", "").strip()))
                    except ValueError:
                        pass
            if pct_str and on_log:
                on_log(f"Baixando mídia... {pct_str} ({speed})")
        elif d.get("status") == "finished" and on_progress:
            on_progress(100.0)

    ydl_opts: dict[str, Any] = {
        "format": "bestvideo[height<=1920][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=1920]+bestaudio/best[ext=mp4]/best",
        "merge_output_format": "mp4",
        "outtmpl": out_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [progress_hook],
    }

    ffmpeg = find_ffmpeg()
    if ffmpeg:
        ydl_opts["ffmpeg_location"] = str(Path(ffmpeg).parent)
    apply_ytdlp_auth_options(ydl_opts)
    from backend.core.safety import apply_ytdlp_safety_options

    apply_ytdlp_safety_options(ydl_opts)

    if on_log:
        on_log(f"Iniciando download via yt-dlp: {url}")

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info and info.get("is_live"):
                raise RuntimeError("Lives ao vivo em andamento não são suportadas. Use o link da VOD.")
    except Exception as exc:
        low = str(exc).lower()
        if "confirm you" in low or "not a bot" in low or "sign in" in low or "cookies" in low:
            raise RuntimeError(
                "YouTube/plataforma pediu login para confirmar sua conta ('Sign in to confirm you're not a bot'). "
                "Abra Configurações → Fontes & Downloads → Autenticação de Downloads e envie seu arquivo cookies.txt "
                "(ou escolha seu navegador) para baixar autenticado com sua conta."
            ) from exc
        raise

    for cand in downloads_dir.glob(f"{url_hash}.*"):
        if cand.suffix.lower() in {".mp4", ".mkv", ".webm", ".mov"} and cand.stat().st_size > 0:
            return cand
    raise RuntimeError("Download concluído, mas o arquivo de vídeo não foi encontrado.")


def resolve_input_source(
    source: str,
    on_log: Callable[[str], None] | None = None,
    cancel_event: threading.Event | None = None,
    on_progress: Callable[[float], None] | None = None,
) -> Path:
    src = (source or "").strip().strip('"').strip("'")
    if not src:
        raise ValueError("Informe o caminho de um vídeo local ou uma URL válida.")
    if is_url(src):
        return download_media(src, on_log=on_log, cancel_event=cancel_event, on_progress=on_progress)
    path = Path(src)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Arquivo de vídeo não encontrado: {src}")
    if on_progress:
        on_progress(100.0)
    return path
