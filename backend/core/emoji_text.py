"""Renderização de emojis coloridos (Twemoji PNG em cache local + fallback Windows) para cards Pillow."""
from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageDraw, ImageFont

from backend.core.config import CACHE_DIR

EMOJI_CACHE_DIR = CACHE_DIR / "emoji_png"
_MEM_CACHE: dict[str, Image.Image | None] = {}

# Regex para capturar sequências completas de emoji (incluindo bandeiras, modificadores de pele, ZWJ e VS16)
_EMOJI_BASE = (
    r"(?:[\U0001F1E6-\U0001F1FF]{2}"
    r"|[0-9#*]\uFE0F?\u20E3"
    r"|[\U0001F300-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\u2B50\u2B55\u2934\u2935\u25AA\u25AB\u25B6\u25C0\u25FB-\u25FE\u3030\u303D\u3297\u3299\u203C\u2049]"
    r"[\uFE0E\uFE0F]?[\U0001F3FB-\U0001F3FF]?)"
)
EMOJI_SEQ_RE = re.compile(rf"{_EMOJI_BASE}(?:\u200D{_EMOJI_BASE})*", flags=re.UNICODE)


def tokenize_text_and_emojis(text: str) -> list[tuple[bool, str]]:
    """Divide o texto em segmentos [(is_emoji, chunk), ...] preservando ordem exata."""
    if not text:
        return []
    out: list[tuple[bool, str]] = []
    pos = 0
    for m in EMOJI_SEQ_RE.finditer(text):
        if m.start() > pos:
            out.append((False, text[pos : m.start()]))
        out.append((True, m.group(0)))
        pos = m.end()
    if pos < len(text):
        out.append((False, text[pos:]))
    return out


def _emoji_to_twemoji_codes(emoji_seq: str) -> list[str]:
    """Gera candidatos de nome de arquivo Twemoji (com e sem FE0F) para a sequência Unicode."""
    cps = [f"{ord(ch):x}" for ch in emoji_seq]
    full = "-".join(cps)
    # Twemoji geralmente omite fe0f quando NÃO há ZWJ (200d)
    no_fe0f = "-".join(c for c in cps if c != "fe0f")
    cands = [no_fe0f, full] if "200d" not in cps else [full, no_fe0f]
    seen: list[str] = []
    for c in cands:
        if c and c not in seen:
            seen.append(c)
    return seen


def _load_emoji_png(emoji_seq: str) -> Image.Image | None:
    """Obtém imagem RGBA 72x72 colorida do emoji (cache em memória + disco + Twemoji CDN)."""
    if emoji_seq in _MEM_CACHE:
        return _MEM_CACHE[emoji_seq]

    EMOJI_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    codes = _emoji_to_twemoji_codes(emoji_seq)

    # 1. Cache local em disco
    for code in codes:
        fp = EMOJI_CACHE_DIR / f"{code}.png"
        if fp.exists() and fp.stat().st_size > 100:
            try:
                im = Image.open(fp).convert("RGBA")
                _MEM_CACHE[emoji_seq] = im
                return im
            except Exception:
                pass

    # 2. Download leve do Twemoji CDN oficial (72x72 PNG transparente) e salva em cache permanente
    urls = [
        f"https://cdn.jsdelivr.net/gh/jdecked/twemoji@latest/assets/72x72/{code}.png"
        for code in codes
    ] + [
        f"https://cdnjs.cloudflare.com/ajax/libs/twemoji/14.0.2/72x72/{code}.png"
        for code in codes
    ]
    for url in urls:
        try:
            r = httpx.get(url, timeout=6.0, follow_redirects=True)
            if r.status_code == 200 and len(r.content) > 150:
                im = Image.open(io.BytesIO(r.content)).convert("RGBA")
                save_code = codes[0]
                (EMOJI_CACHE_DIR / f"{save_code}.png").write_bytes(r.content)
                _MEM_CACHE[emoji_seq] = im
                return im
        except Exception:
            continue

    _MEM_CACHE[emoji_seq] = None
    return None


def _font_px_size(font: ImageFont.FreeTypeFont | ImageFont.ImageFont) -> int:
    sz = getattr(font, "size", None)
    return int(sz) if isinstance(sz, (int, float)) and sz > 0 else 44


def measure_text_with_emoji(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> float:
    """Mede a largura exata em pixels de uma linha contendo texto normal + emojis coloridos."""
    if not text:
        return 0.0
    px = _font_px_size(font)
    em_advance = int(round(px * 1.08))
    total = 0.0
    for is_em, chunk in tokenize_text_and_emojis(text):
        if is_em:
            total += em_advance
        else:
            total += float(draw.textlength(chunk, font=font))
    return total


def wrap_text_with_emoji(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    """Quebra linhas respeitando a largura real com emojis coloridos."""
    lines: list[str] = []
    for raw_para in (text or "").splitlines():
        para = raw_para.strip()
        if not para:
            lines.append("")
            continue
        words = para.split()
        cur = ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if measure_text_with_emoji(draw, trial, font) <= max_width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines


def _load_windows_emoji_fallback(size: int) -> ImageFont.FreeTypeFont | None:
    p = Path("C:/Windows/Fonts/seguiemj.ttf")
    if p.exists():
        try:
            return ImageFont.truetype(str(p), size=size)
        except Exception:
            return None
    return None


def draw_text_with_emoji(
    img: Image.Image,
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: Any,
) -> float:
    """Desenha texto + emojis coloridos alinhados à linha de base sobre `img` (RGBA) e retorna largura total."""
    if not text:
        return 0.0
    x = float(xy[0])
    y = int(xy[1])
    px = _font_px_size(font)
    em_size = max(14, int(round(px * 1.02)))
    em_advance = int(round(px * 1.08))
    # Alinhamento vertical natural em relação às letras maiúsculas/minúsculas da Segoe UI
    em_y = y + int(round(px * 0.10))

    fallback_font: ImageFont.FreeTypeFont | None = None
    start_x = x

    for is_em, chunk in tokenize_text_and_emojis(text):
        if is_em:
            em_im = _load_emoji_png(chunk)
            if em_im is not None:
                resized = em_im.resize((em_size, em_size), Image.Resampling.LANCZOS)
                paste_x = int(round(x + (em_advance - em_size) * 0.5))
                img.paste(resized, (paste_x, em_y), resized)
            else:
                if fallback_font is None:
                    fallback_font = _load_windows_emoji_fallback(px)
                if fallback_font is not None:
                    try:
                        draw.text((int(round(x)), y), chunk, font=fallback_font, fill=fill, embedded_color=True)
                    except TypeError:
                        draw.text((int(round(x)), y), chunk, font=fallback_font, fill=fill)
            x += em_advance
        else:
            draw.text((int(round(x)), y), chunk, font=font, fill=fill)
            x += float(draw.textlength(chunk, font=font))

    return x - start_x
