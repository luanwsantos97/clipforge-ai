"""Curadoria inteligente de melhores momentos com presets por tipo de conteúdo."""
from __future__ import annotations

import threading
from typing import Any, Callable

from backend.core.boundaries import refine_clip_bounds
from backend.core.llm_providers import generate_json

PRESETS: dict[str, dict[str, str]] = {
    "general": {
        "label": "Uso Geral",
        "guidance": "Priorize momentos de alto impacto, histórias completas, insights surpreendentes, humor genuíno ou opiniões fortes que prendam atenção nos primeiros 3 segundos.",
    },
    "gaming": {
        "label": "VOD / Gaming",
        "guidance": "Priorize jogadas intensas, reações engraçadas, sustos, vitórias épicas, falhas memoráveis e interações marcantes com o chat.",
    },
    "podcast": {
        "label": "Podcast / Entrevista",
        "guidance": "Priorize trechos com início, meio e fim claros: histórias marcantes, conselhos práticos, debates quentes, revelações e frases de impacto.",
    },
    "education": {
        "label": "Aulas / Educacional",
        "guidance": "Priorize explicações didáticas completas, dicas práticas rápidas, mitos desmentidos e resumos de alto valor para quem assiste em formato curto.",
    },
    "comedy": {
        "label": "Humor / Desenhos & Memes (10–35s)",
        "guidance": (
            "Priorize diálogos icônicos, falas engraçadas, piadas completas, bordões famosos, reações absurdas e punchlines rápidas (10s a 35s). "
            "Corte com precisão cirúrgica: comece exatamente na preparação da piada (sem silêncio morto antes) e termine logo após a fala final/punchline, "
            "nunca cortando no meio de uma frase ou antes da graça acontecer."
        ),
    },
}

SYSTEM_PROMPT = """Você é um editor sênior especialista em cortes virais verticais (Reels, TikTok, Shorts).
Sua tarefa é analisar uma transcrição com timestamps em segundos e selecionar os melhores trechos para virar cortes curtos.

REGRAS OBRIGATÓRIAS:
1. Cada corte deve ter início e fim coerentes (sem cortar no meio de um pensamento).
2. Respeite a duração alvo informada pelo usuário.
3. Evite trechos vazios, cumprimentos genéricos ou conversa sem gancho.
4. Responda EXCLUSIVAMENTE em JSON no formato:
{
  "clips": [
    {
      "start": 12.5,
      "end": 54.0,
      "title": "Título curto e chamativo (máx 60 caracteres)",
      "hook": "Frase de gancho inicial",
      "reason": "Por que este momento retém atenção",
      "key_quote": "Fala-chave literal da transcrição",
      "score": 88
    }
  ]
}"""


def _format_transcript_window(words: list[dict[str, Any]]) -> str:
    """Agrupa palavras em linhas com timestamp a cada ~8s ou final de frase."""
    lines: list[str] = []
    buf: list[str] = []
    line_start: float | None = None

    for w in words:
        s = float(w["start"])
        tok = str(w["word"]).strip()
        if not tok:
            continue
        if line_start is None:
            line_start = s
        buf.append(tok)
        if tok.endswith((".", "!", "?", "…")) or (s - line_start >= 8.0 and len(buf) >= 12):
            lines.append(f"[{line_start:.1f}s] {' '.join(buf)}")
            buf = []
            line_start = None
    if buf and line_start is not None:
        lines.append(f"[{line_start:.1f}s] {' '.join(buf)}")
    return "\n".join(lines)


def _split_windows(
    words: list[dict[str, Any]],
    window_sec: float = 600.0,
    overlap_sec: float = 45.0,
) -> list[list[dict[str, Any]]]:
    if not words:
        return []
    first_t = float(words[0]["start"])
    last_t = float(words[-1]["end"])
    if last_t - first_t <= window_sec * 1.15:
        return [words]

    windows: list[list[dict[str, Any]]] = []
    cursor = first_t
    while cursor < last_t:
        end_t = cursor + window_sec
        chunk = [w for w in words if float(w["end"]) >= cursor and float(w["start"]) <= end_t]
        if chunk:
            windows.append(chunk)
        if end_t >= last_t:
            break
        cursor = end_t - overlap_sec
    return windows


def parse_and_dedupe_candidates(
    raw_items: list[dict[str, Any]],
    words: list[dict[str, Any]],
    duration: float,
    min_duration: float,
    max_duration: float,
    max_clips: int,
) -> list[dict[str, Any]]:
    valid: list[dict[str, Any]] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        try:
            start = max(0.0, float(item["start"]))
            end = min(duration if duration > 0 else float(item["end"]), float(item["end"]))
        except (KeyError, TypeError, ValueError):
            continue
        if end - start < max(5.0, min_duration * 0.5):
            continue

        refined = refine_clip_bounds(words, start, end, min_duration=min_duration, max_duration=max_duration)
        if refined:
            start, end = refined
            if duration > 0:
                end = min(end, duration)

        if end <= start:
            continue

        try:
            score = int(float(item.get("score", 75)))
        except (TypeError, ValueError):
            score = 75
        score = max(1, min(100, score))

        valid.append(
            {
                "start": round(start, 3),
                "end": round(end, 3),
                "duration": round(end - start, 2),
                "title": str(item.get("title") or "Corte selecionado").strip()[:80],
                "hook": str(item.get("hook") or "").strip()[:140],
                "reason": str(item.get("reason") or "").strip()[:260],
                "key_quote": str(item.get("key_quote") or "").strip()[:200],
                "score": score,
            }
        )

    # Ordena por score descendente e remove sobreposições significativas (>35%)
    valid.sort(key=lambda c: c["score"], reverse=True)
    selected: list[dict[str, Any]] = []
    for cand in valid:
        overlaps = False
        for chosen in selected:
            inter = min(cand["end"], chosen["end"]) - max(cand["start"], chosen["start"])
            if inter > 0:
                shortest = min(cand["duration"], chosen["duration"])
                if shortest > 0 and (inter / shortest) > 0.35:
                    overlaps = True
                    break
        if not overlaps:
            selected.append(cand)
        if len(selected) >= max_clips:
            break

    selected.sort(key=lambda c: c["start"])
    return selected


def curate_moments(
    words: list[dict[str, Any]],
    duration: float,
    ai_cfg: dict[str, Any],
    preset: str = "general",
    focus: str = "",
    max_clips: int = 5,
    min_duration: float = 15.0,
    max_duration: float = 75.0,
    skip_start: float = 0.0,
    on_log: Callable[[str], None] | None = None,
    cancel_event: threading.Event | None = None,
    llm_fn: Callable[[str, str, dict[str, Any]], Any] | None = None,
) -> list[dict[str, Any]]:
    filtered_words = [w for w in words if float(w["start"]) >= skip_start]
    if not filtered_words:
        raise RuntimeError("Não há palavras transcritas suficientes após o tempo inicial ignorado.")

    preset_info = PRESETS.get(preset, PRESETS["general"])
    windows = _split_windows(filtered_words)
    call_llm = llm_fn or generate_json
    all_raw: list[dict[str, Any]] = []

    for idx, win in enumerate(windows, start=1):
        if cancel_event and cancel_event.is_set():
            raise RuntimeError("Curadoria cancelada pelo usuário.")
        if on_log:
            on_log(f"Analisando janela {idx}/{len(windows)} com IA ({ai_cfg.get('provider', 'ollama')})...")

        formatted = _format_transcript_window(win)
        per_window_target = max(2, max_clips if len(windows) == 1 else (max_clips + 1) // len(windows) + 1)

        user_prompt = (
            f"Perfil de conteúdo: {preset_info['label']}\n"
            f"Diretrizes: {preset_info['guidance']}\n"
            f"Foco extra do usuário: {focus.strip() or 'Nenhum foco específico; escolha os melhores momentos naturais.'}\n"
            f"Duração desejada por corte: entre {int(min_duration)}s e {int(max_duration)}s.\n"
            f"Sugira até {per_window_target} melhores momentos desta janela.\n\n"
            f"TRANSCRIÇÃO:\n{formatted}"
        )

        response = call_llm(user_prompt, SYSTEM_PROMPT, ai_cfg)
        clips_list = response.get("clips", []) if isinstance(response, dict) else response
        if isinstance(clips_list, list):
            all_raw.extend(clips_list)

    selected = parse_and_dedupe_candidates(
        raw_items=all_raw,
        words=filtered_words,
        duration=duration,
        min_duration=min_duration,
        max_duration=max_duration,
        max_clips=max_clips,
    )
    if on_log:
        on_log(f"Curadoria concluída: {len(selected)} cortes aprovados.")
    return selected
