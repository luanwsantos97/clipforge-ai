"""Geração de legendas animadas em ASS (Destaque/Karaokê, Clássico e Minimalista)."""
from __future__ import annotations

import math
from typing import Any

STYLES = ("highlight", "classic", "minimal")
HIGHLIGHT_SCALE = 122


def hex_to_ass_bgr(hex_color: str, fallback: str = "&H00FFFFFF") -> str:
    cleaned = (hex_color or "").strip().lstrip("#")
    if len(cleaned) != 6:
        return fallback
    try:
        r = int(cleaned[0:2], 16)
        g = int(cleaned[2:4], 16)
        b = int(cleaned[4:6], 16)
    except ValueError:
        return fallback
    return f"&H00{b:02X}{g:02X}{r:02X}"


def format_ass_time(seconds: float) -> str:
    sec = max(0.0, float(seconds))
    hours = int(sec // 3600)
    minutes = int((sec % 3600) // 60)
    rem = sec % 60
    whole = int(rem)
    centis = int(round((rem - whole) * 100))
    if centis >= 100:
        whole += 1
        centis = 0
    if whole >= 60:
        minutes += 1
        whole = 0
    return f"{hours}:{minutes:02d}:{whole:02d}.{centis:02d}"


def escape_ass_text(text: str) -> str:
    return (
        text.replace("\\", r"\\")
        .replace("{", r"\{")
        .replace("}", r"\}")
        .replace("\n", r"\N")
    )


def group_words(
    words: list[dict[str, Any]],
    max_words: int = 4,
    max_gap: float = 0.35,
    max_duration: float = 2.8,
) -> list[list[dict[str, Any]]]:
    """Agrupa palavras em blocos curtos respeitando pausas e pontuação."""
    groups: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []

    def flush() -> None:
        if not current:
            return
        chunks = math.ceil(len(current) / max_words)
        base_size, extra = divmod(len(current), chunks)
        pos = 0
        for idx in range(chunks):
            end_pos = pos + base_size + (1 if idx < extra else 0)
            groups.append(current[pos:end_pos])
            pos = end_pos

    for raw in words:
        try:
            start = max(0.0, float(raw["start"]))
            end = float(raw["end"])
            text = str(raw.get("word", "")).strip()
        except (KeyError, TypeError, ValueError):
            continue
        if not text or not math.isfinite(start) or not math.isfinite(end) or end <= start:
            continue

        item = {"start": start, "end": end, "word": text}
        if current and (start - current[-1]["end"] >= max_gap or end - current[0]["start"] > max_duration):
            flush()
            current = []
        current.append(item)
        if text.endswith((".", "!", "?", "…")):
            flush()
            current = []

    if current:
        flush()
    return groups


def build_review_segments(words: list[dict[str, Any]], clip_start: float = 0.0) -> list[dict[str, Any]]:
    """Converte palavras em segmentos relativos ao início do corte para edição/revisão."""
    shifted: list[dict[str, Any]] = []
    for w in words:
        s = float(w["start"]) - clip_start
        e = float(w["end"]) - clip_start
        if e <= 0:
            continue
        shifted.append({"start": max(0.0, s), "end": max(0.01, e), "word": str(w["word"]).strip()})

    segments: list[dict[str, Any]] = []
    for idx, grp in enumerate(group_words(shifted)):
        segments.append(
            {
                "id": idx + 1,
                "start": round(grp[0]["start"], 3),
                "end": round(max(p["end"] for p in grp), 3),
                "text": " ".join(p["word"] for p in grp),
                "words": grp,
            }
        )
    return segments


def estimate_word_timings(segment: dict[str, Any]) -> list[dict[str, Any]]:
    """Estima tempos por palavra proporcionalmente ao tamanho quando o texto foi editado."""
    tokens = str(segment.get("text", "")).split()
    if not tokens:
        return []
    start = max(0.0, float(segment.get("start", 0.0)))
    end = max(start + 0.1, float(segment.get("end", start + 1.0)))
    total_dur = end - start
    weights = [max(1, len(tok)) for tok in tokens]
    total_w = sum(weights)

    out: list[dict[str, Any]] = []
    cursor = start
    for tok, weight in zip(tokens, weights):
        dur = total_dur * (weight / total_w)
        nxt = min(end, cursor + dur)
        out.append({"word": tok, "start": round(cursor, 3), "end": round(nxt, 3)})
        cursor = nxt
    if out:
        out[-1]["end"] = round(end, 3)
    return out


def generate_ass(
    segments: list[dict[str, Any]],
    style: str = "highlight",
    font_size: int = 18,
    primary_hex: str = "#FFFFFF",
    highlight_hex: str = "#FACC15",
    position: str = "bottom",
    video_width: int = 1080,
    video_height: int = 1920,
) -> str:
    """Gera o conteúdo completo de um arquivo ASS proporcional à resolução real do vídeo."""
    style = style if style in STYLES else "highlight"
    primary_ass = hex_to_ass_bgr(primary_hex, "&H00FFFFFF")
    highlight_ass = hex_to_ass_bgr(highlight_hex, "&H0015CCFA")

    if style == "minimal":
        font_name = "Segoe UI"
        bold = 1
        outline = 1.5
        shadow = 1.2
        uppercase = False
    else:
        font_name = "Arial Black"
        bold = 1
        outline = 2.6
        shadow = 1.0
        uppercase = True

    vw = max(16, int(video_width or 1080))
    vh = max(16, int(video_height or 1920))
    if vh >= vw:
        # Vertical / Quadrado (para 1080x1920 mantém exato 384x682)
        play_res_y = 682
        play_res_x = max(200, int(round(682.0 * vw / vh)))
    else:
        # Horizontal (16:9, 4:3 etc.) — evita esticar ou encolher a legenda
        play_res_x = 682
        play_res_y = max(200, int(round(682.0 * vh / vw)))

    alignment = 5 if position == "center" else 2
    margin_v = 0 if position == "center" else max(24, int(round(play_res_y * (92.0 / 682.0))))
    margin_lr = max(18, int(round(play_res_x * (22.0 / 384.0))))

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {play_res_x}
PlayResY: {play_res_y}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{int(font_size)},{primary_ass},{highlight_ass},&H00000000,&H64000000,{bold},0,0,0,100,100,0,0,1,{outline},{shadow},{alignment},{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    lines: list[str] = [header.rstrip("\n")]

    ordered_segments = sorted(
        segments,
        key=lambda s: (float(s.get("start", 0.0)), float(s.get("end", 0.0))),
    )

    for seg in ordered_segments:
        raw_text = str(seg.get("text", "")).strip()
        if not raw_text:
            continue
        seg_start = max(0.0, float(seg.get("start", 0.0)))
        seg_end = max(seg_start + 0.05, float(seg.get("end", seg_start + 0.5)))

        if style != "highlight":
            display = raw_text.upper() if uppercase else raw_text
            lines.append(
                f"Dialogue: 0,{format_ass_time(seg_start)},{format_ass_time(seg_end)},Default,,0,0,0,,{escape_ass_text(display)}"
            )
            continue

        words = seg.get("words") or []
        original_joined = " ".join(str(w.get("word", "")).strip() for w in words)
        timing_changed = bool(
            words
            and (
                abs(float(words[0].get("start", seg_start)) - seg_start) > 0.08
                or abs(float(words[-1].get("end", seg_end)) - seg_end) > 0.08
            )
        )
        if not words or original_joined.lower() != raw_text.lower() or timing_changed:
            words = estimate_word_timings({"start": seg_start, "end": seg_end, "text": raw_text})

        for active_idx, active_word in enumerate(words):
            w_start = max(seg_start, float(active_word["start"]))
            w_end = min(seg_end, float(active_word["end"]))
            if active_idx + 1 < len(words):
                next_start = float(words[active_idx + 1]["start"])
                if next_start > w_end:
                    w_end = min(seg_end, next_start)
            if w_end <= w_start:
                continue

            parts: list[str] = []
            for idx, item in enumerate(words):
                tok = str(item["word"]).upper() if uppercase else str(item["word"])
                escaped = escape_ass_text(tok)
                if idx == active_idx:
                    parts.append(
                        f"{{\\c{highlight_ass}\\fscx{HIGHLIGHT_SCALE}\\fscy{HIGHLIGHT_SCALE}}}{escaped}{{\\r}}"
                    )
                else:
                    parts.append(escaped)
            lines.append(
                f"Dialogue: 0,{format_ass_time(w_start)},{format_ass_time(w_end)},Default,,0,0,0,,{' '.join(parts)}"
            )

    return "\n".join(lines) + "\n"
