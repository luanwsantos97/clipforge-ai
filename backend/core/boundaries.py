"""Refino inteligente de bordas de corte: frases completas e pausas naturais."""
from __future__ import annotations

import math
import re
from typing import Any

SENTENCE_END_RE = re.compile(r"[.!?…]+[\"'”’)\]]*$")

SEARCH_WORDS = 12
MIN_PAUSE = 0.20
DEFAULT_START_PAD = 0.22
DEFAULT_END_PAD = 0.32
PAUSE_RADIUS = 0.75
PAUSE_LEAD_IN = 0.12
PAUSE_TAIL_OUT = 0.26
PAUSE_MARGIN = 0.04


def _valid_word(w: dict[str, Any]) -> bool:
    try:
        start = float(w["start"])
        end = float(w["end"])
        text = str(w.get("word", "")).strip()
    except (KeyError, TypeError, ValueError):
        return False
    return bool(text) and math.isfinite(start) and math.isfinite(end) and end > start >= 0


def ends_sentence(word_item: dict[str, Any]) -> bool:
    return bool(SENTENCE_END_RE.search(str(word_item.get("word", "")).strip()))


def find_pauses(words: list[dict[str, Any]]) -> list[tuple[float, float]]:
    return [
        (float(a["end"]), float(b["start"]))
        for a, b in zip(words, words[1:])
        if float(b["start"]) - float(a["end"]) >= MIN_PAUSE
    ]


def _snap_start_index(words: list[dict[str, Any]], idx: int) -> int:
    if idx <= 0 or ends_sentence(words[idx - 1]):
        return idx
    lo = max(0, idx - SEARCH_WORDS)
    hi = min(len(words) - 1, idx + SEARCH_WORDS)
    best: int | None = None
    best_dist = SEARCH_WORDS + 1
    for i in range(lo, hi + 1):
        if i == 0 or ends_sentence(words[i - 1]):
            dist = abs(i - idx)
            if dist < best_dist:
                best = i
                best_dist = dist
    return best if best is not None else idx


def _snap_end_index(words: list[dict[str, Any]], idx: int) -> int:
    if idx >= len(words) - 1 or ends_sentence(words[idx]):
        return idx
    lo = max(0, idx - SEARCH_WORDS)
    hi = min(len(words) - 1, idx + SEARCH_WORDS)
    best: int | None = None
    best_dist = SEARCH_WORDS + 1
    for i in range(lo, hi + 1):
        if ends_sentence(words[i]):
            dist = abs(i - idx)
            if dist < best_dist:
                best = i
                best_dist = dist
    return best if best is not None else idx


def _enforce_duration(
    words: list[dict[str, Any]],
    first_idx: int,
    last_idx: int,
    min_duration: float,
    max_duration: float,
) -> int | None:
    start_t = float(words[first_idx]["start"])
    duration = float(words[last_idx]["end"]) - start_t

    if duration > max_duration:
        candidate = None
        for i in range(last_idx, first_idx, -1):
            d = float(words[i]["end"]) - start_t
            if d <= max_duration:
                if ends_sentence(words[i]):
                    candidate = i
                    break
                if candidate is None:
                    candidate = i
        if candidate is None:
            return None
        last_idx = candidate
        duration = float(words[last_idx]["end"]) - start_t

    if duration < min_duration:
        candidate = None
        for i in range(last_idx, len(words)):
            d = float(words[i]["end"]) - start_t
            if d > max_duration:
                break
            if d >= min_duration:
                if ends_sentence(words[i]):
                    candidate = i
                    break
                if candidate is None:
                    candidate = i
        if candidate is None:
            return None
        last_idx = candidate

    final_dur = float(words[last_idx]["end"]) - start_t
    if final_dur < min_duration * 0.85 or final_dur > max_duration * 1.05:
        return None
    return last_idx


def _align_start(word_start: float, pauses: list[tuple[float, float]]) -> float:
    for p_start, p_end in reversed(pauses):
        if p_end <= word_start + 0.05 and word_start - p_end <= PAUSE_RADIUS:
            return max(p_start + PAUSE_MARGIN, word_start - PAUSE_LEAD_IN)
    return max(0.0, word_start - DEFAULT_START_PAD)


def _align_end(word_end: float, pauses: list[tuple[float, float]]) -> float:
    for p_start, p_end in pauses:
        if p_start >= word_end - 0.05 and p_start - word_end <= PAUSE_RADIUS:
            return min(p_end - PAUSE_MARGIN, word_end + PAUSE_TAIL_OUT)
    return word_end + DEFAULT_END_PAD


def refine_clip_bounds(
    words: list[dict[str, Any]],
    start: float,
    end: float,
    min_duration: float = 15.0,
    max_duration: float = 90.0,
) -> tuple[float, float] | None:
    """Ajusta (start, end) para frases completas e pausas naturais.

    Retorna (novo_inicio, novo_fim) ou None caso não seja possível refinar
    respeitando as restrições de duração.
    """
    clean = [w for w in words if _valid_word(w)]
    if not clean or end <= start:
        return None

    inside = [i for i, w in enumerate(clean) if float(w["end"]) > start and float(w["start"]) < end]
    if not inside:
        return None

    first_idx = _snap_start_index(clean, inside[0])
    last_idx = _snap_end_index(clean, inside[-1])
    if last_idx <= first_idx:
        return None

    last_idx = _enforce_duration(clean, first_idx, last_idx, min_duration, max_duration)
    if last_idx is None:
        return None

    pauses = find_pauses(clean)
    new_start = round(_align_start(float(clean[first_idx]["start"]), pauses), 3)
    new_end = round(_align_end(float(clean[last_idx]["end"]), pauses), 3)
    if new_end <= new_start:
        return None
    return new_start, new_end
