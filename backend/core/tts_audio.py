"""Narração por Voz IA (Edge Neural TTS gratuita com sincronia palavra a palavra) e gerenciador de trilhas livres."""
from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any

from backend.core.config import AUDIO_TRACKS_DIR, ensure_dirs

ALLOWED_AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".ogg"}

TTS_VOICES: list[dict[str, str]] = [
    {"id": "pt-BR-AntonioNeural", "label": "Antônio (PT-BR · Masculina grave)", "lang": "pt"},
    {"id": "pt-BR-FranciscaNeural", "label": "Francisca (PT-BR · Feminina natural)", "lang": "pt"},
    {"id": "pt-BR-ThalitaMultilingualNeural", "label": "Thalita (PT-BR · Jovem / Reels)", "lang": "pt"},
    {"id": "en-US-AndrewNeural", "label": "Andrew (Inglês US · Masculina)", "lang": "en"},
    {"id": "en-US-AvaNeural", "label": "Ava (Inglês US · Feminina)", "lang": "en"},
    {"id": "es-MX-DaliaNeural", "label": "Dalia (Espanhol · Feminina)", "lang": "es"},
    {"id": "es-ES-AlvaroNeural", "label": "Alvaro (Espanhol · Masculina)", "lang": "es"},
]


def list_audio_tracks() -> list[dict[str, Any]]:
    ensure_dirs()
    out: list[dict[str, Any]] = []
    for p in sorted(AUDIO_TRACKS_DIR.iterdir(), key=lambda f: f.stat().st_mtime, reverse=True):
        if p.is_file() and p.suffix.lower() in ALLOWED_AUDIO_EXTS:
            out.append(
                {
                    "filename": p.name,
                    "size_kb": round(p.stat().st_size / 1024, 1),
                    "url": f"/api/clips/studio/audio-tracks/{p.name}",
                }
            )
    return out


def safe_audio_filename(raw_name: str) -> str:
    stem = Path(raw_name or "trilha").stem
    ext = Path(raw_name or ".mp3").suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTS:
        ext = ".mp3"
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_")[:48] or "trilha"
    return f"{cleaned}{ext}"


def _group_tts_words_to_segments(words: list[dict[str, Any]], max_words: int = 6) -> list[dict[str, Any]]:
    """Agrupa WordBoundaries em segmentos de legenda limpos compatíveis com generate_ass()."""
    if not words:
        return []
    segments: list[dict[str, Any]] = []
    buf: list[dict[str, Any]] = []
    seg_id = 1
    for w in words:
        buf.append(w)
        txt = str(w.get("word") or "")
        hit_punct = bool(re.search(r"[.!?…,;:]$", txt))
        if len(buf) >= max_words or hit_punct:
            segments.append(
                {
                    "id": seg_id,
                    "start": buf[0]["start"],
                    "end": buf[-1]["end"],
                    "text": " ".join(x["word"] for x in buf),
                    "words": list(buf),
                }
            )
            seg_id += 1
            buf = []
    if buf:
        segments.append(
            {
                "id": seg_id,
                "start": buf[0]["start"],
                "end": buf[-1]["end"],
                "text": " ".join(x["word"] for x in buf),
                "words": list(buf),
            }
        )
    return segments


async def _run_edge_tts(text: str, voice: str, rate: str, out_mp3: Path) -> list[dict[str, Any]]:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, boundary="WordBoundary")
    words: list[dict[str, Any]] = []
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with out_mp3.open("wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                wtxt = str(chunk.get("text") or "").strip()
                if not wtxt:
                    continue
                start_s = round(float(chunk.get("offset", 0)) / 1e7, 3)
                end_s = round((float(chunk.get("offset", 0)) + float(chunk.get("duration", 0))) / 1e7, 3)
                words.append({"word": wtxt, "start": start_s, "end": max(start_s + 0.04, end_s)})
    return words


def synthesize_narration(
    text: str,
    out_mp3: Path,
    voice: str = "pt-BR-AntonioNeural",
    rate: str = "+0%",
) -> tuple[Path, list[dict[str, Any]]]:
    """Gera MP3 de narração neural e retorna (caminho_mp3, segmentos_sincronizados)."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise ValueError("Digite o texto da narração antes de gerar.")
    valid_rate = rate if re.match(r"^[+-]\d{1,2}%$", str(rate or "")) else "+0%"
    valid_voice = voice if any(v["id"] == voice for v in TTS_VOICES) else "pt-BR-AntonioNeural"

    try:
        loop = asyncio.new_event_loop()
        try:
            words = loop.run_until_complete(_run_edge_tts(cleaned, valid_voice, valid_rate, out_mp3))
        finally:
            loop.close()
    except Exception as exc:
        raise RuntimeError(f"Falha ao gerar narração com Voz IA ({valid_voice}): {exc}") from exc

    if not out_mp3.exists() or out_mp3.stat().st_size == 0:
        raise RuntimeError("A Voz IA não retornou áudio válido.")
    segments = _group_tts_words_to_segments(words)
    return out_mp3, segments
