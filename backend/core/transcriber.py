"""Motor de transcrição plugável: faster-whisper (local) ou Whisper API (Groq / OpenAI)."""
from __future__ import annotations

import base64
import importlib.util
import json
import subprocess
import threading
import time
import wave
from pathlib import Path
from typing import Any, Callable

import httpx
import numpy as np

from backend.core.config import CACHE_DIR, TRANSCRIPTS_DIR, ensure_dirs, find_ffmpeg
from backend.core.llm_providers import _extract_json_block
from backend.core.media_intake import file_signature


def is_local_whisper_installed() -> bool:
    return importlib.util.find_spec("faster_whisper") is not None


def _extract_audio(video_path: Path, out_path: Path, mp3: bool = False) -> Path:
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("FFmpeg não encontrado para extração de áudio.")
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
    ]
    if mp3:
        cmd += ["-c:a", "libmp3lame", "-b:a", "48k", str(out_path)]
    else:
        cmd += ["-c:a", "pcm_s16le", str(out_path)]

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0 or not out_path.exists():
        raise RuntimeError(f"Falha ao extrair áudio: {proc.stderr.strip()}")
    return out_path


_whisper_cache_lock = threading.Lock()
_whisper_model_cache: dict[str, Any] = {}


def _get_whisper_model(model_name: str):
    from faster_whisper import WhisperModel

    with _whisper_cache_lock:
        if model_name not in _whisper_model_cache:
            _whisper_model_cache[model_name] = WhisperModel(model_name, device="cpu", compute_type="int8")
        return _whisper_model_cache[model_name]


def _load_wav_float32_16k(audio_path: Path) -> np.ndarray | str:
    """Lê WAV PCM 16-bit mono 16kHz diretamente como float32 numpy array,
    evitando a chamada interna av.open(..., metadata_errors='ignore') do faster-whisper
    que quebra em versões incompatíveis do PyAV."""
    if audio_path.suffix.lower() == ".wav" and audio_path.exists():
        try:
            with wave.open(str(audio_path), "rb") as wf:
                if wf.getnchannels() == 1 and wf.getsampwidth() == 2 and wf.getframerate() == 16000:
                    raw = wf.readframes(wf.getnframes())
                    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        except Exception:
            pass
    # Fallback universal via FFmpeg -> PCM float32 16kHz mono direto na memória
    ffmpeg = find_ffmpeg()
    if ffmpeg and audio_path.exists():
        proc = subprocess.run(
            [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(audio_path),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-f",
                "f32le",
                "pipe:1",
            ],
            capture_output=True,
        )
        if proc.returncode == 0 and proc.stdout:
            return np.frombuffer(proc.stdout, dtype=np.float32).copy()
    return str(audio_path)


def _transcribe_local(
    audio_path: Path,
    model_name: str,
    language: str,
    on_log: Callable[[str], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    if not is_local_whisper_installed():
        raise RuntimeError(
            "faster-whisper não está instalado neste ambiente Python. "
            "Troque o provedor de transcrição para Groq/OpenAI na aba IA ou instale faster-whisper."
        )

    if on_log:
        on_log(f"Carregando modelo Whisper local ({model_name}, CPU int8)...")

    model = _get_whisper_model(model_name)
    lang_arg = None if not language or language == "auto" else language
    audio_input = _load_wav_float32_16k(audio_path)
    segments_iter, info = model.transcribe(
        audio_input,
        language=lang_arg,
        word_timestamps=True,
        vad_filter=True,
    )

    words: list[dict[str, Any]] = []
    texts: list[str] = []
    for seg in segments_iter:
        if cancel_event and cancel_event.is_set():
            raise RuntimeError("Transcrição cancelada pelo usuário.")
        if seg.text:
            texts.append(seg.text.strip())
        if seg.words:
            for w in seg.words:
                tok = (w.word or "").strip()
                if tok:
                    words.append({"word": tok, "start": round(float(w.start), 3), "end": round(float(w.end), 3)})

    return {
        "language": getattr(info, "language", language or "auto"),
        "text": " ".join(texts).strip(),
        "words": words,
    }


def _transcribe_cloud_whisper(
    audio_path: Path,
    provider: str,
    api_key: str,
    language: str,
    on_log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    if not api_key:
        raise RuntimeError(f"Chave de API não configurada para o provedor de transcrição ({provider}).")

    if provider == "groq_whisper":
        endpoint = "https://api.groq.com/openai/v1/audio/transcriptions"
        model = "whisper-large-v3-turbo"
    else:
        endpoint = "https://api.openai.com/v1/audio/transcriptions"
        model = "whisper-1"

    if on_log:
        on_log(f"Enviando áudio para transcrição em nuvem ({provider} / {model})...")

    data: dict[str, Any] = {
        "model": model,
        "response_format": "verbose_json",
        "timestamp_granularities[]": "word",
    }
    if language and language != "auto":
        data["language"] = language

    with audio_path.open("rb") as f:
        files = {"file": (audio_path.name, f, "audio/mpeg")}
        headers = {"Authorization": f"Bearer {api_key}"}
        resp = httpx.post(endpoint, headers=headers, data=data, files=files, timeout=300.0)

    if resp.status_code >= 400:
        raise RuntimeError(f"Erro na API de transcrição ({resp.status_code}): {resp.text[:300]}")

    payload = resp.json()
    words: list[dict[str, Any]] = []
    for w in payload.get("words") or []:
        tok = str(w.get("word", "")).strip()
        if tok:
            words.append({"word": tok, "start": round(float(w["start"]), 3), "end": round(float(w["end"]), 3)})

    # Fallback se a API retornar apenas segments sem words
    if not words and payload.get("segments"):
        for seg in payload["segments"]:
            tokens = str(seg.get("text", "")).split()
            if not tokens:
                continue
            s = float(seg.get("start", 0.0))
            e = max(s + 0.1, float(seg.get("end", s + 1.0)))
            step = (e - s) / len(tokens)
            for i, tok in enumerate(tokens):
                words.append({"word": tok, "start": round(s + i * step, 3), "end": round(s + (i + 1) * step, 3)})

    return {
        "language": payload.get("language", language or "auto"),
        "text": str(payload.get("text", "")).strip(),
        "words": words,
    }


def _segments_to_words(segments: list[dict[str, Any]], offset: float = 0.0) -> list[dict[str, Any]]:
    words: list[dict[str, Any]] = []
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        tokens = text.split()
        if not tokens:
            continue
        try:
            s = max(0.0, float(seg.get("start", 0.0))) + offset
            e = max(s + 0.15, float(seg.get("end", s + 1.0)) + offset)
        except (TypeError, ValueError):
            continue
        weights = [max(1, len(tok)) for tok in tokens]
        total_w = sum(weights)
        cursor = s
        dur_total = e - s
        for tok, w in zip(tokens, weights):
            nxt = min(e, cursor + dur_total * (w / total_w))
            words.append({"word": tok, "start": round(cursor, 3), "end": round(max(cursor + 0.02, nxt), 3)})
            cursor = nxt
    return words


def _transcribe_gemini_audio(
    video_path: Path,
    sig: str,
    ai_cfg: dict[str, Any],
    language: str,
    on_log: Callable[[str], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    api_key = (ai_cfg.get("gemini_api_key") or "").strip()
    if not api_key:
        raise RuntimeError("Chave de API do Google Gemini não configurada na aba IA & Provedores.")

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("FFmpeg não encontrado para extração de áudio.")

    chunk_dir = CACHE_DIR / "audio" / f"{sig}_chunks"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    for old in chunk_dir.glob("*.mp3"):
        old.unlink(missing_ok=True)

    chunk_sec = 480  # 8 minutos por bloco (~2.8 MB cada em 48kbps)
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "libmp3lame",
        "-b:a",
        "48k",
        "-f",
        "segment",
        "-segment_time",
        str(chunk_sec),
        "-reset_timestamps",
        "1",
        str(chunk_dir / "part_%03d.mp3"),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    chunks = sorted(chunk_dir.glob("part_*.mp3"))
    if proc.returncode != 0 or not chunks:
        raise RuntimeError(f"Falha ao preparar áudio para o Gemini: {proc.stderr.strip()}")

    primary = (ai_cfg.get("gemini_model") or "gemini-3-flash-preview").strip()
    candidates = [primary]
    for fb in ("gemini-3-flash-preview", "gemini-2.5-flash-lite", "gemini-flash-latest"):
        if fb not in candidates:
            candidates.append(fb)

    lang_hint = f"no idioma {language}" if language and language != "auto" else "no idioma original falado"
    prompt_text = (
        f"Transcreva fielmente todo o áudio {lang_hint} em segmentos curtos (frases de 2 a 6 segundos) "
        "com timestamps precisos em segundos a partir de 0.0. "
        'Responda EXCLUSIVAMENTE em JSON no formato: '
        '{"language": "pt", "segments": [{"start": 0.0, "end": 3.4, "text": "frase falada"}]}'
    )

    all_words: list[dict[str, Any]] = []
    all_texts: list[str] = []
    detected_lang = language or "auto"

    for idx, chunk_path in enumerate(chunks):
        if cancel_event and cancel_event.is_set():
            raise RuntimeError("Transcrição cancelada pelo usuário.")
        if on_log:
            on_log(f"Transcrevendo áudio com Google Gemini (bloco {idx + 1}/{len(chunks)})...")

        audio_b64 = base64.b64encode(chunk_path.read_bytes()).decode("ascii")
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"inline_data": {"mime_type": "audio/mp3", "data": audio_b64}},
                        {"text": prompt_text},
                    ],
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
            },
        }

        raw_text = None
        last_err = ""
        for m_idx, model in enumerate(candidates):
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            resp = httpx.post(url, json=payload, timeout=240.0)
            if resp.status_code == 200:
                data = resp.json()
                cands = data.get("candidates") or []
                if cands:
                    raw_text = "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", []))
                    break
            last_err = f"Gemini Audio ({model}) erro ({resp.status_code}): {resp.text[:250]}"
            if resp.status_code in (404, 429, 503) and m_idx + 1 < len(candidates):
                time.sleep(0.8)
                continue
            raise RuntimeError(last_err)

        if not raw_text:
            raise RuntimeError(last_err or "Gemini não retornou transcrição.")

        parsed = _extract_json_block(raw_text)
        segs = parsed.get("segments", []) if isinstance(parsed, dict) else (parsed if isinstance(parsed, list) else [])
        if isinstance(parsed, dict) and parsed.get("language"):
            detected_lang = str(parsed["language"])

        offset = idx * float(chunk_sec)
        all_words.extend(_segments_to_words(segs, offset=offset))
        all_texts.extend(str(s.get("text", "")).strip() for s in segs if str(s.get("text", "")).strip())

    return {
        "language": detected_lang,
        "text": " ".join(all_texts).strip(),
        "words": all_words,
    }


def transcribe_video(
    video_path: Path,
    settings: dict[str, Any],
    on_log: Callable[[str], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    ensure_dirs()
    sig = file_signature(video_path)
    tr_cfg = settings.get("transcription", {})
    ai_cfg = settings.get("ai", {})
    provider = tr_cfg.get("provider", "local_whisper")
    language = tr_cfg.get("language", "auto")
    model_name = tr_cfg.get("whisper_model", "small")

    cache_file = TRANSCRIPTS_DIR / f"{sig}_{language}.json"
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if cached.get("words"):
                if on_log:
                    on_log(f"Transcrição reaproveitada do cache ({len(cached['words'])} palavras).")
                return cached
        except Exception:
            pass

    audio_tmp_dir = CACHE_DIR / "audio"
    audio_tmp_dir.mkdir(parents=True, exist_ok=True)

    if provider == "gemini_audio":
        result = _transcribe_gemini_audio(
            video_path, sig, ai_cfg, language, on_log=on_log, cancel_event=cancel_event
        )
    elif provider == "local_whisper":
        audio_file = _extract_audio(video_path, audio_tmp_dir / f"{sig}.wav", mp3=False)
        result = _transcribe_local(audio_file, model_name, language, on_log=on_log, cancel_event=cancel_event)
    elif provider == "groq_whisper":
        audio_file = _extract_audio(video_path, audio_tmp_dir / f"{sig}.mp3", mp3=True)
        result = _transcribe_cloud_whisper(audio_file, provider, ai_cfg.get("groq_api_key", ""), language, on_log=on_log)
    elif provider == "openai_whisper":
        audio_file = _extract_audio(video_path, audio_tmp_dir / f"{sig}.mp3", mp3=True)
        result = _transcribe_cloud_whisper(audio_file, provider, ai_cfg.get("openai_api_key", ""), language, on_log=on_log)
    else:
        raise ValueError(f"Provedor de transcrição desconhecido: {provider}")

    cache_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if on_log:
        on_log(f"Transcrição concluída: {len(result.get('words', []))} palavras detectadas.")
    return result


def transcribe_clip_for_sync(
    clip_video_path: Path,
    settings: dict[str, Any],
    language_hint: str | None = None,
    on_log: Callable[[str], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> list[dict[str, Any]] | None:
    """Re-transcreve diretamente o áudio do corte (base.mp4 em 0.000s) para sincronia cravada.

    Usa apenas motores ASR acústicos reais (Whisper local, Groq Whisper ou OpenAI Whisper).
    """
    tr_cfg = settings.get("transcription", {})
    ai_cfg = settings.get("ai", {})
    provider = tr_cfg.get("provider", "local_whisper")
    language = language_hint or tr_cfg.get("language", "auto")
    model_name = tr_cfg.get("whisper_model", "small")

    # Se o usuário escolheu Gemini Audio mas Whisper local está instalado, usa Whisper local para cravar a sincronia!
    effective_provider = provider
    if provider == "gemini_audio" and is_local_whisper_installed():
        effective_provider = "local_whisper"

    if effective_provider not in {"local_whisper", "groq_whisper", "openai_whisper"}:
        return None

    audio_tmp = clip_video_path.parent / "sync_audio"
    if effective_provider == "local_whisper":
        if not is_local_whisper_installed():
            return None
        wav = _extract_audio(clip_video_path, audio_tmp.with_suffix(".wav"), mp3=False)
        if on_log:
            on_log("Cravando sincronia das legendas com Whisper no áudio do corte...")
        res = _transcribe_local(wav, model_name, language, on_log=None, cancel_event=cancel_event)
        wav.unlink(missing_ok=True)
        return res.get("words") or None

    mp3 = _extract_audio(clip_video_path, audio_tmp.with_suffix(".mp3"), mp3=True)
    if on_log:
        on_log(f"Cravando sincronia das legendas com {effective_provider} no áudio do corte...")
    key = ai_cfg.get("groq_api_key", "") if effective_provider == "groq_whisper" else ai_cfg.get("openai_api_key", "")
    res = _transcribe_cloud_whisper(mp3, effective_provider, key, language, on_log=None)
    mp3.unlink(missing_ok=True)
    return res.get("words") or None
