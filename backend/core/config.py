"""Configuração central, diretórios de dados e persistência de preferências."""
from __future__ import annotations

import copy
import json
import os
import shutil
import threading
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
CLIPS_DIR = DATA_DIR / "clips"
EXPORTS_DIR = DATA_DIR / "exports"
CACHE_DIR = DATA_DIR / "cache"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
REPORTS_DIR = DATA_DIR / "reports"
BRAND_DIR = DATA_DIR / "brand"
UPLOADS_DIR = DATA_DIR / "uploads"
AUDIO_TRACKS_DIR = DATA_DIR / "audio_tracks"
AI_SERIES_DIR = DATA_DIR / "ai_series"
IMAGE_POSTS_DIR = DATA_DIR / "image_posts"
SETTINGS_FILE = DATA_DIR / "settings.json"
COOKIES_FILE = DATA_DIR / "yt_cookies.txt"

ALL_DATA_DIRS = (
    DATA_DIR,
    CLIPS_DIR,
    EXPORTS_DIR,
    CACHE_DIR,
    TRANSCRIPTS_DIR,
    REPORTS_DIR,
    BRAND_DIR,
    UPLOADS_DIR,
    AUDIO_TRACKS_DIR,
    AI_SERIES_DIR,
    IMAGE_POSTS_DIR,
)


def ensure_dirs() -> None:
    for d in ALL_DATA_DIRS:
        d.mkdir(parents=True, exist_ok=True)


DEFAULT_BASE_FOREIGN_CAPTION = (
    "#TV番組『ZECA URUBU NA TV』最新の新情報がついに\n"
    "公開 ⚡\n"
    "新ビジュアルもあわせてお披露目！！\n"
    "懐かしの笑いと新たな展開が再び幕を開ける📺\n"
    "あの頃の伝説が帰ってくる、その全貌とは…！？\n"
    "今後明らかになっていく番組の展開にも注目👀✨◆公式"
)

DEFAULT_THEMES_PT: list[str] = [
    "ARROGÂNCIA",
    "OBSESSÃO",
    "TRAIÇÃO",
    "SILÊNCIO",
    "AMBIÇÃO",
    "VINGANÇA",
    "SOLIDÃO",
    "ILUSÃO",
    "DESTINO",
    "ORGULHO",
    "DOMÍNIO",
    "CAOS",
    "DESPERTAR",
    "INVEJA",
    "GANÂNCIA",
    "VAIDADE",
    "TENTAÇÃO",
    "MISTÉRIO",
    "PODER",
    "FÚRIA",
    "SOMBRA",
    "ECLIPSE",
    "REBELIÃO",
    "REVELAÇÃO",
    "JULGAMENTO",
    "PROIBIDO",
    "ABISMO",
    "ILUMINADO",
    "PARADOXO",
    "IMPÉRIO",
]

DEFAULT_SETTINGS: dict[str, Any] = {
    "ai": {
        "provider": "ollama",  # ollama | gemini | openai | groq | custom
        "ollama_url": "http://127.0.0.1:11434",
        "ollama_model": "llama3.1:8b",
        "gemini_api_key": "",
        "gemini_model": "gemini-3-flash-preview",
        "openai_api_key": "",
        "openai_model": "gpt-4o-mini",
        "groq_api_key": "",
        "groq_model": "llama-3.3-70b-versatile",
        "custom_base_url": "",
        "custom_api_key": "",
        "custom_model": "",
        "fal_api_key": "",
        "hf_api_key": "",
        "pollinations_api_key": "",
        "together_api_key": "",
        "openrouter_api_key": "",
        "cf_account_id": "",
        "cf_api_token": "",
        "replicate_api_token": "",
        "colab_video_url": "",
        "hf_video_space": "",
        "phai_api_key": "",
        "phai_base_url": "https://myrikko.ai/api/v3",
        "phai_resolution": "720p",
    },
    "transcription": {
        "provider": "local_whisper",  # local_whisper | groq_whisper | openai_whisper | gemini_audio
        "whisper_model": "large-v3-turbo",
        "language": "auto",  # auto | pt | en | es
    },
    "studio": {
        "layout": "full",  # full | split | blur
        "content_crop": {"x": 0.22, "y": 0.0, "w": 0.56, "h": 1.0},
        "webcam_crop": {"x": 0.72, "y": 0.65, "w": 0.26, "h": 0.32},
        "split_ratio": 0.62,
        "webcam_position": "bottom",  # bottom | top
        "subtitle_enabled": True,
        "subtitle_style": "highlight",  # highlight | classic | minimal
        "subtitle_font_size": 18,
        "subtitle_color": "#FFFFFF",
        "highlight_color": "#FACC15",
        "subtitle_position": "bottom",  # bottom | center
    },
    "brand": {
        "enabled": False,
        "logo_filename": None,
        "position": "top-right",  # top-right | top-left | bottom-right | bottom-left
        "scale": 0.18,
        "opacity": 0.9,
    },
    "viral": {
        "ai_proofread_subtitles": True,
        "generate_publish_kit": True,
        "foreign_caption_enabled": False,
        "foreign_caption_language": "ja",  # ja | ko | es | en
        "foreign_caption_custom_theme": "",
        "foreign_caption_similarity": 75,  # 50..95 (% parecido com a legenda base)
        "foreign_caption_base_text": DEFAULT_BASE_FOREIGN_CAPTION,
        "foreign_caption_themes_pt": DEFAULT_THEMES_PT,
        "recent_themes": [],
        "page_template_enabled": False,
        "active_profile_id": None,
        "profiles": [],
    },
    "radar": {
        "monitored_sources": [],
        "pexels_api_key": "",
        "pixabay_api_key": "",
        "twitch_client_id": "",
        "twitch_client_secret": "",
        "tiktok_cooldown_minutes": 15,
        "tiktok_tag_last_checked": {},
        "cookies_browser": "",
    },
    "safety": {
        "enabled": False,
        "warmup_mode": False,
        "human_jitter_enabled": False,
        "jitter_max_minutes": 0,
        "quiet_hours_enabled": False,
        "quiet_start_hour": 23,
        "quiet_end_hour": 7,
        "max_posts_per_day": 0,
        "min_interval_minutes": 0,
        "block_cross_page_duplicate": False,
        "download_cooldown_enabled": True,
        "download_cooldown_min_sec": 6,
        "download_cooldown_max_sec": 15,
        "download_rate_limit_mbps": 0,
        "publish_proxy_url": "",
        "publish_proxy_strict": True,
    },
}

_settings_lock = threading.Lock()


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result


def load_settings() -> dict[str, Any]:
    ensure_dirs()
    with _settings_lock:
        if not SETTINGS_FILE.exists():
            return copy.deepcopy(DEFAULT_SETTINGS)
        try:
            raw = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return copy.deepcopy(DEFAULT_SETTINGS)
            return _deep_merge(DEFAULT_SETTINGS, raw)
        except Exception:
            return copy.deepcopy(DEFAULT_SETTINGS)


def save_settings(new_settings: dict[str, Any]) -> dict[str, Any]:
    ensure_dirs()
    merged = _deep_merge(DEFAULT_SETTINGS, new_settings)
    with _settings_lock:
        SETTINGS_FILE.write_text(
            json.dumps(merged, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    return merged


def update_section(section: str, patch: dict[str, Any]) -> dict[str, Any]:
    current = load_settings()
    existing = current.get(section, {})
    if isinstance(existing, dict):
        current[section] = _deep_merge(existing, patch)
    else:
        current[section] = patch
    return save_settings(current)


def _find_binary(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA", "")
        candidates = [
            Path(local_app) / "Microsoft" / "WinGet" / "Links" / f"{name}.exe",
            Path(local_app) / "Microsoft" / "WinGet" / "Packages",
            Path("C:/ffmpeg/bin") / f"{name}.exe",
            Path("C:/Program Files/ffmpeg/bin") / f"{name}.exe",
        ]
        for cand in candidates:
            if cand.is_file():
                return str(cand)
            if cand.is_dir():
                for match in cand.rglob(f"{name}.exe"):
                    return str(match)
    return None


def find_ffmpeg() -> str | None:
    return _find_binary("ffmpeg")


def find_ffprobe() -> str | None:
    return _find_binary("ffprobe")


def apply_ytdlp_auth_options(ydl_opts: dict[str, Any]) -> dict[str, Any]:
    """Aplica runtime JS oficial (Node/Deno + yt-dlp-ejs para decodificar player do YouTube)
    e autenticação oficial do yt-dlp (cookies.txt enviado pelo usuário ou navegador selecionado)."""
    # Habilita Node.js / Deno se disponíveis para o yt-dlp-ejs decodificar os formatos do YouTube
    js_rt: dict[str, dict[str, Any]] = {}
    node_bin = shutil.which("node")
    if not node_bin and os.name == "nt":
        for cand in (r"C:\Program Files\nodejs\node.exe", r"C:\Program Files (x86)\nodejs\node.exe"):
            if Path(cand).exists():
                node_bin = cand
                break
    if node_bin:
        js_rt["node"] = {"path": node_bin}
    deno_bin = shutil.which("deno")
    if deno_bin:
        js_rt["deno"] = {"path": deno_bin}
    if js_rt:
        ydl_opts.setdefault("js_runtimes", js_rt)

    if COOKIES_FILE.exists() and COOKIES_FILE.stat().st_size > 20:
        ydl_opts["cookiefile"] = str(COOKIES_FILE)
        return ydl_opts
    try:
        browser = str((load_settings().get("radar") or {}).get("cookies_browser") or "").strip().lower()
        if browser in {"firefox", "edge", "chrome", "brave", "opera", "chromium"}:
            ydl_opts["cookiesfrombrowser"] = (browser,)
    except Exception:
        pass
    return ydl_opts
