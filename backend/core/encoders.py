"""Detecção de encoders de hardware (NVENC, AMF, QSV, libx264) e normalização -14 LUFS."""
from __future__ import annotations

import json
import math
import subprocess
import threading
from pathlib import Path
from typing import Callable

from backend.core.config import find_ffmpeg

ENCODERS: tuple[tuple[str, str, list[str]], ...] = (
    ("NVIDIA NVENC", "h264_nvenc", ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "22", "-maxrate", "10M", "-bufsize", "16M"]),
    ("AMD AMF", "h264_amf", ["-c:v", "h264_amf", "-quality", "balanced", "-rc", "vbr_peak", "-b:v", "7M", "-maxrate", "10M", "-bufsize", "16M"]),
    ("Intel QuickSync", "h264_qsv", ["-c:v", "h264_qsv", "-preset", "medium", "-global_quality", "22", "-maxrate", "10M", "-bufsize", "16M"]),
    ("CPU libx264", "libx264", ["-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-maxrate", "10M", "-bufsize", "16M"]),
)

LOUDNORM_FILTER = "loudnorm=I=-14:TP=-1.5:LRA=11"
_LOUDNORM_FIELDS = (
    ("measured_I", "input_i"),
    ("measured_TP", "input_tp"),
    ("measured_LRA", "input_lra"),
    ("measured_thresh", "input_thresh"),
    ("offset", "target_offset"),
)

_lock = threading.Lock()
_failed_encoders: set[str] = set()


def reset_failed_encoders() -> None:
    with _lock:
        _failed_encoders.clear()


def available_encoder_candidates() -> list[tuple[str, str, list[str]]]:
    with _lock:
        return [item for item in ENCODERS if item[0] not in _failed_encoders]


def audio_args(measurement: dict[str, float] | None = None) -> list[str]:
    # Se o áudio for silencioso/mudo (ex.: -inf LUFS), NÃO aplica loudnorm porque o filtro
    # loudnorm do FFmpeg gera amostras NaN/+-Inf em silêncio absoluto e aborta o encoder AAC!
    if measurement and (measurement.get("silent") or float(measurement.get("measured_I", 0.0)) <= -65.0):
        return ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    flt = LOUDNORM_FILTER
    if measurement and all(k in measurement for k, _ in _LOUDNORM_FIELDS):
        params = "".join(f":{key}={measurement[key]:.2f}" for key, _ in _LOUDNORM_FIELDS)
        flt += params + ":linear=true"
    return ["-af", flt, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def measure_loudness(media_path: Path, ffmpeg_bin: str | None = None) -> dict[str, float] | None:
    ffmpeg = ffmpeg_bin or find_ffmpeg()
    if not ffmpeg:
        return None
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-nostats",
        "-i",
        str(media_path),
        "-vn",
        "-af",
        f"{LOUDNORM_FILTER}:print_format=json",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        return None
    stderr = proc.stderr or ""
    start_idx = stderr.rfind("{")
    end_idx = stderr.rfind("}")
    if start_idx == -1 or end_idx <= start_idx:
        return None
    try:
        data = json.loads(stderr[start_idx : end_idx + 1])
        raw_i = str(data.get("input_i", "")).strip().lower()
        if raw_i in ("-inf", "inf", "nan"):
            return {"silent": 1.0}
        measured = {key: float(data[src]) for key, src in _LOUDNORM_FIELDS}
    except (ValueError, KeyError, TypeError):
        return None
    if not all(math.isfinite(v) for v in measured.values()):
        return {"silent": 1.0}
    if measured["measured_I"] <= -65.0:
        return {"silent": 1.0}
    return measured


def probe_working_encoders(ffmpeg_bin: str | None = None) -> list[dict[str, object]]:
    """Testa rapidamente quais encoders realmente funcionam nesta máquina."""
    ffmpeg = ffmpeg_bin or find_ffmpeg()
    if not ffmpeg:
        return []
    results: list[dict[str, object]] = []
    for label, codec_name, codec_args in ENCODERS:
        cmd = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=256x256:d=0.1",
            "-frames:v",
            "2",
            *codec_args,
            "-f",
            "null",
            "-",
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=8,
                encoding="utf-8",
                errors="replace",
            )
            ok = proc.returncode == 0
        except Exception:
            ok = False
        results.append({"name": label, "codec": codec_name, "available": ok})
    return results


def render_with_fallback(
    build_cmd: Callable[[list[str]], list[str]],
    run_cmd: Callable[[list[str]], subprocess.CompletedProcess],
    on_attempt: Callable[[str], None] | None = None,
) -> tuple[str | None, subprocess.CompletedProcess | None]:
    """Tenta encoders em ordem de prioridade, lembrando falhas de hardware na sessão."""
    candidates = available_encoder_candidates()
    failed_in_call: list[str] = []
    last_result: subprocess.CompletedProcess | None = None

    for label, _codec_name, codec_args in candidates:
        if on_attempt:
            on_attempt(label)
        cmd = build_cmd(codec_args)
        result = run_cmd(cmd)
        last_result = result
        if result.returncode == 0:
            if failed_in_call:
                with _lock:
                    _failed_encoders.update(failed_in_call)
            return label, result
        failed_in_call.append(label)

    return None, last_result
