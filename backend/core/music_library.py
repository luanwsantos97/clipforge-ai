"""Biblioteca Visual de Músicas & Áudios em Alta (estilo Instagram Reels):
- Aba 'Em Alta Agora': Top Hits & buscas ao vivo via Deezer API pública (sem chave) com capa + prévia MP3 30s
- Aba 'Sem Copyright (Livre)': Músicas completas Creative Commons via Openverse (Jamendo/Freesound) + Trilhas Livres IA
- Aba 'Minha Biblioteca': Áudios baixados e enviados em data/audio_tracks/
- Importação com 1 clique para substituir o áudio original do vídeo no FFmpeg (com proteção SSRF).
"""
from __future__ import annotations

import re
import subprocess
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

import httpx

from backend.core.config import AUDIO_TRACKS_DIR, CACHE_DIR, ensure_dirs, find_ffmpeg
from backend.core.synth_music import GENRE_MUSIC_PROFILES, generate_theme_music
from backend.core.tts_audio import list_audio_tracks

MUSIC_MOODS: list[dict[str, str]] = [
    {"id": "virais", "label": "🔥 Top Em Alta", "deezer_q": "", "ov_q": "upbeat pop background music"},
    {"id": "gospel", "label": "✝️ Louvor & Fé", "deezer_q": "louvor gospel adoracao brasil", "ov_q": "inspiring peaceful worship piano"},
    {"id": "viagens", "label": "🌴 Viagens / Tropical", "deezer_q": "tropical house summer chill", "ov_q": "tropical house chill travel"},
    {"id": "lofi", "label": "🎧 Lo-fi & Chill", "deezer_q": "lofi chill beats aesthetic", "ov_q": "lofi chill hip hop beat"},
    {"id": "phonk", "label": "⚡ Phonk & Treino", "deezer_q": "phonk brazilian drift workout", "ov_q": "energetic electronic workout bass"},
    {"id": "cinema", "label": "🎬 Cinema / Épico", "deezer_q": "cinematic epic emotional soundtrack", "ov_q": "cinematic epic emotional orchestra"},
    {"id": "funk", "label": "🕺 Funk / Pop BR", "deezer_q": "funk pop brasil viral", "ov_q": "dance party upbeat groove"},
    {"id": "sertanejo", "label": "🤠 Sertanejo BR", "deezer_q": "sertanejo universitario sucessos", "ov_q": "acoustic guitar country folk"},
    {"id": "retro80s", "label": "📼 Retrô 80/90", "deezer_q": "synthwave 80s retro nostalgia", "ov_q": "synthwave 80s retro"},
    {"id": "piano", "label": "🎹 Piano & Calmo", "deezer_q": "piano emotional relaxante instrumental", "ov_q": "emotional solo piano calm"},
]

_MOOD_BY_ID = {m["id"]: m for m in MUSIC_MOODS}

ALLOWED_AUDIO_HOST_SUFFIXES: tuple[str, ...] = (
    "dzcdn.net",
    "deezer.com",
    "jamendo.com",
    "freesound.org",
    "openverse.org",
    "wikimedia.org",
    "archive.org",
    "mzstatic.com",
    "apple.com",
)


def _is_allowed_audio_url(url: str) -> bool:
    try:
        parsed = urlparse((url or "").strip())
        if parsed.scheme != "https":
            return False
        host = (parsed.hostname or "").lower()
        return any(host == suf or host.endswith(f".{suf}") for suf in ALLOWED_AUDIO_HOST_SUFFIXES)
    except Exception:
        return False


def _sanitize_filename(artist: str, title: str) -> str:
    raw = f"{artist} - {title}".strip(" -") if artist else title.strip()
    nfkd = unicodedata.normalize("NFKD", raw)
    ascii_only = "".join(c for c in nfkd if not unicodedata.combining(c))
    clean = re.sub(r"[^a-zA-Z0-9\s_-]", "", ascii_only)
    clean = re.sub(r"\s+", "_", clean).strip("_-")[:68]
    return f"{clean or 'audio_clipforge'}.mp3"


def _search_deezer(query: str = "", mood: str = "virais", limit: int = 25) -> list[dict[str, Any]]:
    """Busca músicas em alta (chart) ou por termo/vibe na API pública do Deezer (sem chave)."""
    q = (query or "").strip()
    mood_info = _MOOD_BY_ID.get(mood or "virais", MUSIC_MOODS[0])
    hdr = {"User-Agent": "ClipForgeStudio/2.0 (+local)"}

    if q:
        r = httpx.get(
            "https://api.deezer.com/search",
            params={"q": q, "limit": min(40, max(10, limit))},
            headers=hdr,
            timeout=10.0,
        )
    elif mood_info["deezer_q"]:
        r = httpx.get(
            "https://api.deezer.com/search",
            params={"q": mood_info["deezer_q"], "limit": min(40, max(10, limit))},
            headers=hdr,
            timeout=10.0,
        )
    else:
        r = httpx.get(
            "https://api.deezer.com/chart/0/tracks",
            params={"limit": min(40, max(15, limit))},
            headers=hdr,
            timeout=10.0,
        )

    if r.status_code != 200:
        return []

    raw_tracks = (r.json() or {}).get("data") or []
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for idx, t in enumerate(raw_tracks, start=1):
        tid = str(t.get("id") or "")
        preview = str(t.get("preview") or "").strip()
        if not tid or not preview or tid in seen_ids:
            continue
        seen_ids.add(tid)
        artist = str((t.get("artist") or {}).get("name") or "Artista").strip()
        album = t.get("album") or {}
        cover = str(album.get("cover_medium") or album.get("cover_big") or album.get("cover") or "")
        title = str(t.get("title_short") or t.get("title") or "Faixa").strip()
        out.append(
            {
                "id": f"dz_{tid}",
                "title": title,
                "artist": artist,
                "album": str(album.get("title") or ""),
                "cover_url": cover,
                "raw_url": preview,
                "preview_url": f"/api/publish/music-preview/proxy?url={quote(preview, safe='')}",
                "duration_sec": 30,
                "full_duration_sec": int(t.get("duration") or 30),
                "source": "deezer",
                "license_type": "preview_30s",
                "license_label": "Em Alta · Prévia 30s",
                "rank": idx,
            }
        )
    return out[:limit]


def _search_openverse_cc(query: str = "", mood: str = "virais", limit: int = 20) -> list[dict[str, Any]]:
    """Busca faixas musicais completas 100% Creative Commons no Openverse (Jamendo + Freesound)."""
    mood_info = _MOOD_BY_ID.get(mood or "virais", MUSIC_MOODS[0])
    q = (query or "").strip() or mood_info["ov_q"]
    hdr = {"User-Agent": "ClipForgeStudio/2.0 (+local)"}

    r = httpx.get(
        "https://api.openverse.org/v1/audio/",
        params={"q": q, "page_size": min(30, max(15, limit * 2))},
        headers=hdr,
        timeout=12.0,
    )
    if r.status_code != 200:
        return []

    results = (r.json() or {}).get("results") or []
    out: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    for it in results:
        audio_url = str(it.get("url") or "").strip()
        if not audio_url or audio_url in seen_urls or not _is_allowed_audio_url(audio_url):
            continue
        dur_ms = int(it.get("duration") or 0)
        dur_sec = max(0, int(round(dur_ms / 1000.0)))
        # Ignora efeitos sonoros curtíssimos (< 12s) para focar em músicas de verdade
        if dur_sec and dur_sec < 12:
            continue
        seen_urls.add(audio_url)
        lic = str(it.get("license") or "cc").upper()
        title = str(it.get("title") or "Trilha Livre").strip()
        creator = str(it.get("creator") or it.get("source") or "Creative Commons").strip()
        thumb = str(it.get("thumbnail") or "")
        out.append(
            {
                "id": f"ov_{str(it.get('id') or '')[:12]}",
                "title": title[:80],
                "artist": creator[:50],
                "album": str(it.get("source") or "Openverse").title(),
                "cover_url": thumb,
                "raw_url": audio_url,
                "preview_url": f"/api/publish/music-preview/proxy?url={quote(audio_url, safe='')}",
                "duration_sec": dur_sec or 60,
                "full_duration_sec": dur_sec or 60,
                "source": "openverse",
                "license_type": "royalty_free",
                "license_label": f"Livre {lic}",
                "rank": len(out) + 1,
            }
        )
        if len(out) >= limit:
            break
    return out


def search_music_catalog(
    tab: str = "trending",
    query: str = "",
    mood: str = "virais",
    limit: int = 25,
) -> dict[str, Any]:
    """Retorna catálogo visual unificado para o modal estilo Instagram Reels."""
    tab_norm = (tab or "trending").strip().lower()
    items: list[dict[str, Any]] = []
    warnings: list[str] = []

    if tab_norm == "trending":
        try:
            items = _search_deezer(query=query, mood=mood, limit=limit)
        except Exception as exc:
            warnings.append(f"Não foi possível consultar músicas em alta agora: {str(exc)[:120]}")
    elif tab_norm == "royalty_free":
        try:
            items = _search_openverse_cc(query=query, mood=mood, limit=limit)
        except Exception as exc:
            warnings.append(f"Openverse indisponível no momento ({str(exc)[:100]}). Exibindo trilhas livres locais.")
        # Inclui sempre as trilhas livres procedurais do ClipForge no final (ou quando sem internet)
        q_low = (query or "").strip().lower()
        for gid, info in GENRE_MUSIC_PROFILES.items():
            name = str(info.get("name") or gid)
            if q_low and q_low not in name.lower() and q_low not in gid.lower():
                continue
            items.append(
                {
                    "id": f"synth:{gid}",
                    "title": name,
                    "artist": "ClipForge Trilha Livre IA",
                    "album": "100% Sem Copyright (Offline)",
                    "cover_url": "",
                    "raw_url": "",
                    "preview_url": f"/api/publish/music-preview/synth/{gid}",
                    "duration_sec": 16,
                    "full_duration_sec": 60,
                    "source": "synth",
                    "track_value": f"synth:{gid}",
                    "license_type": "royalty_free",
                    "license_label": "100% Livre · IA",
                    "rank": len(items) + 1,
                }
            )
    else:
        # my_tracks: biblioteca local (áudios baixados + enviados pelo usuário)
        q_low = (query or "").strip().lower()
        for t in list_audio_tracks():
            fname = str(t.get("filename") or "")
            if q_low and q_low not in fname.lower():
                continue
            pretty = Path(fname).stem.replace("_", " ").strip()
            parts = [p.strip() for p in pretty.split(" - ", 1)]
            artist = parts[0] if len(parts) == 2 else "Minha Biblioteca"
            title = parts[1] if len(parts) == 2 else pretty
            items.append(
                {
                    "id": f"local_{fname}",
                    "title": title,
                    "artist": artist,
                    "album": f"{t.get('size_kb', 0)} KB",
                    "cover_url": "",
                    "preview_url": str(t.get("url") or f"/api/clips/studio/audio-tracks/{fname}"),
                    "duration_sec": 0,
                    "full_duration_sec": 0,
                    "source": "local",
                    "track_value": fname,
                    "license_type": "local",
                    "license_label": "Na Biblioteca",
                    "rank": len(items) + 1,
                }
            )

    return {
        "tab": tab_norm,
        "mood": mood,
        "query": query,
        "moods": MUSIC_MOODS,
        "count": len(items),
        "items": items,
        "warnings": warnings,
    }


def import_catalog_track(
    url: str,
    title: str,
    artist: str = "",
    source: str = "deezer",
) -> dict[str, Any]:
    """Baixa uma música do catálogo (Deezer prévia 30s ou Openverse CC) para data/audio_tracks/
    como MP3 pronto para substituir o áudio original do vídeo."""
    ensure_dirs()
    clean_url = (url or "").strip()
    if not _is_allowed_audio_url(clean_url):
        raise ValueError("URL de áudio não autorizada. Selecione uma faixa diretamente da Biblioteca de Músicas.")

    filename = _sanitize_filename(artist, title)
    dest = (AUDIO_TRACKS_DIR / filename).resolve()
    if dest.parent != AUDIO_TRACKS_DIR.resolve():
        raise ValueError("Nome de arquivo inválido.")

    audio_name = f"{title.strip()} · {artist.strip()}" if artist.strip() else title.strip()

    if dest.exists() and dest.stat().st_size > 2048:
        return {
            "filename": filename,
            "audio_url": f"/api/clips/studio/audio-tracks/{filename}",
            "audio_name": audio_name[:120],
            "size_kb": round(dest.stat().st_size / 1024, 1),
            "already_existed": True,
            "tracks": list_audio_tracks(),
        }

    hdr = {"User-Agent": "ClipForgeStudio/2.0 (+local)"}
    resp = httpx.get(clean_url, headers=hdr, follow_redirects=True, timeout=25.0)
    if resp.status_code != 200 or len(resp.content) < 2048:
        raise RuntimeError(f"Falha ao baixar áudio (HTTP {resp.status_code}).")
    if len(resp.content) > 25 * 1024 * 1024:
        raise RuntimeError("Arquivo de áudio muito grande (limite de 25 MB).")

    ctype = (resp.headers.get("content-type") or "").lower()
    is_mp3 = "mpeg" in ctype or clean_url.lower().endswith(".mp3") or "format=mp3" in clean_url.lower()

    if is_mp3:
        dest.write_bytes(resp.content)
    else:
        # Converte WAV/OGG/M4A para MP3 leve via FFmpeg
        tmp_raw = AUDIO_TRACKS_DIR / f".tmp_{dest.stem}.raw"
        tmp_raw.write_bytes(resp.content)
        ffmpeg = find_ffmpeg()
        try:
            if ffmpeg:
                subprocess.run(
                    [
                        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(tmp_raw),
                        "-vn", "-ar", "44100", "-ac", "2", "-b:a", "192k",
                        str(dest),
                    ],
                    check=True,
                    timeout=45,
                )
            else:
                dest.write_bytes(resp.content)
        finally:
            tmp_raw.unlink(missing_ok=True)

    return {
        "filename": filename,
        "audio_url": f"/api/clips/studio/audio-tracks/{filename}",
        "audio_name": audio_name[:120],
        "size_kb": round(dest.stat().st_size / 1024, 1),
        "already_existed": False,
        "tracks": list_audio_tracks(),
    }


def get_or_generate_synth_preview(genre_id: str) -> Path:
    """Gera e faz cache de uma prévia WAV de 16s para qualquer trilha livre IA (synth:*)."""
    ensure_dirs()
    gid = (genre_id or "").strip().lower()
    if gid not in GENRE_MUSIC_PROFILES:
        raise ValueError(f"Gênero musical desconhecido: {genre_id}")
    prev_dir = CACHE_DIR / "synth_previews"
    prev_dir.mkdir(parents=True, exist_ok=True)
    wav_path = (prev_dir / f"{gid}.wav").resolve()
    if wav_path.parent != prev_dir.resolve():
        raise ValueError("Caminho inválido.")
    if not wav_path.exists() or wav_path.stat().st_size < 4096:
        generate_theme_music(gid, 16.0, wav_path)
    return wav_path


def fetch_audio_preview_bytes(url: str) -> tuple[bytes, str]:
    """Proxy seguro (com allowlist SSRF) para reproduzir prévias de áudio no navegador sem bloqueio CORS."""
    clean_url = (url or "").strip()
    if not _is_allowed_audio_url(clean_url):
        raise ValueError("URL de prévia não autorizada.")
    hdr = {"User-Agent": "ClipForgeStudio/2.0 (+local)"}
    resp = httpx.get(clean_url, headers=hdr, follow_redirects=True, timeout=20.0)
    if resp.status_code != 200 or not resp.content:
        raise RuntimeError(f"Não foi possível carregar prévia (HTTP {resp.status_code}).")
    if len(resp.content) > 25 * 1024 * 1024:
        raise RuntimeError("Prévia excede o limite de 25 MB.")
    ctype = (resp.headers.get("content-type") or "audio/mpeg").split(";")[0].strip()
    if not ctype.startswith("audio/"):
        ctype = "audio/mpeg"
    return resp.content, ctype
