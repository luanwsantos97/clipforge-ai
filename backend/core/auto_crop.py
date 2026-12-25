"""Detecção precisa da área ativa do vídeo para remover cards estáticos de outras páginas
(avatar + @arroba + texto estático) e bordas brancas ou pretas.

Estratégia em 2 estágios (Computer Vision com NumPy):
1. Segmentação por faixas de fundo + semente de movimento:
   - Estima a cor de fundo do card pelas bordas (ex.: branco ou preto).
   - Identifica blocos verticais contínuos separados por linhas de fundo limpo
     (ex.: [avatar/@arroba] — faixa limpa — [texto meme] — faixa limpa — [VÍDEO REAL]).
   - Seleciona o bloco contínuo com maior energia de movimento (e área) e recorta
     exatamente as margens esquerda/direita dentro desse bloco.
2. Fallback por variância temporal pura (para cards sem espaçamento entre texto e vídeo).
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from backend.core.config import find_ffmpeg
from backend.core.media_intake import probe_video


def _sample_frames(video_path: Path, duration: float, count: int = 5) -> list[np.ndarray]:
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        return []
    dur = max(1.0, float(duration or 4.0))
    fractions = [0.12, 0.30, 0.50, 0.70, 0.88][:count]
    frames: list[np.ndarray] = []

    with tempfile.TemporaryDirectory(prefix="cf_crop_") as tmp:
        tmp_dir = Path(tmp)
        for idx, frac in enumerate(fractions):
            ts = min(max(0.05, dur * frac), max(0.05, dur - 0.1))
            out_img = tmp_dir / f"f_{idx}.jpg"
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
                "-vf",
                "scale=360:-2",
                "-q:v",
                "3",
                str(out_img),
            ]
            proc = subprocess.run(cmd, capture_output=True)
            if proc.returncode == 0 and out_img.exists():
                try:
                    arr = np.asarray(Image.open(out_img).convert("RGB"), dtype=np.float32)
                    frames.append(arr)
                except Exception:
                    continue
    return frames


def _find_contiguous_bands(mask_1d: np.ndarray, min_len: int = 8) -> list[tuple[int, int]]:
    bands: list[tuple[int, int]] = []
    in_band = False
    start = 0
    for i, val in enumerate(mask_1d):
        if val and not in_band:
            start = i
            in_band = True
        elif not val and in_band:
            if i - start >= min_len:
                bands.append((start, i - 1))
            in_band = False
    if in_band and len(mask_1d) - start >= min_len:
        bands.append((start, len(mask_1d) - 1))
    return bands


def _estimate_card_bg(mean_frame: np.ndarray) -> tuple[np.ndarray, bool]:
    """Retorna (cor_bg_rgb, tem_fundo_uniforme) analisando as faixas das 4 bordas."""
    h, w, _ = mean_frame.shape
    pad_y = max(4, int(h * 0.04))
    pad_x = max(4, int(w * 0.04))
    border_pixels = np.concatenate(
        [
            mean_frame[:pad_y, :, :].reshape(-1, 3),
            mean_frame[-pad_y:, :, :].reshape(-1, 3),
            mean_frame[:, :pad_x, :].reshape(-1, 3),
            mean_frame[:, -pad_x:, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_color = np.median(border_pixels, axis=0)
    dist = np.abs(border_pixels - bg_color).mean(axis=1)
    uniform_ratio = float((dist < 18.0).mean())
    return bg_color, uniform_ratio >= 0.72


def _finalize_box(
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    w: int,
    h: int,
    inset_margin: float,
) -> dict[str, float] | None:
    raw_x = x0 / w
    raw_y = y0 / h
    raw_x2 = (x1 + 1) / w
    raw_y2 = (y1 + 1) / h

    # Protege legendas próximas às bordas laterais: nunca raspa faixas estreitas (< 4.5%) na esquerda/direita
    nx = 0.0 if raw_x < 0.045 else max(0.0, raw_x + min(inset_margin, 0.004))
    nx2 = 1.0 if raw_x2 > 0.955 else min(1.0, raw_x2 - min(inset_margin, 0.004))
    ny = 0.0 if raw_y < 0.02 else max(0.0, raw_y + inset_margin)
    ny2 = 1.0 if raw_y2 > 0.98 else min(1.0, raw_y2 - inset_margin)

    nw = nx2 - nx
    nh = ny2 - ny
    if nw < 0.35 or nh < 0.28:
        return None
    if nw >= 0.95 and nh >= 0.95:
        return None
    return {
        "x": round(nx, 4),
        "y": round(ny, 4),
        "w": round(nw, 4),
        "h": round(nh, 4),
    }


def detect_active_video_box(
    video_path: Path,
    duration: float | None = None,
    inset_margin: float = 0.012,
) -> dict[str, float] | None:
    """Detecta a caixa normalizada {x, y, w, h} (0..1) do vídeo real, removendo
    cabeçalhos estáticos (avatar, @handle, textos de meme) e bordas brancas/pretas.
    """
    if duration is None:
        try:
            duration = probe_video(video_path).get("duration", 5.0)
        except Exception:
            duration = 5.0

    frames = _sample_frames(video_path, duration=float(duration or 5.0), count=5)
    if len(frames) < 2:
        return None

    h, w, _ = frames[0].shape
    aligned = [f for f in frames if f.shape == (h, w, 3)]
    if len(aligned) < 2:
        return None

    stack = np.stack(aligned, axis=0)  # (N, H, W, 3)
    mean_frame = stack.mean(axis=0)  # (H, W, 3)
    motion_map = stack.std(axis=0).mean(axis=2)  # (H, W)

    # Estágio 1: Segmentação por cor de fundo do card + seleção da faixa com movimento real
    bg_color, has_uniform_bg = _estimate_card_bg(mean_frame)
    if has_uniform_bg:
        non_bg = np.abs(mean_frame - bg_color).mean(axis=2) > 16.0  # (H, W)
        # Uma linha pertence a um bloco de conteúdo se > 8% da largura difere do fundo
        row_has_content = non_bg.mean(axis=1) > 0.08
        bands = _find_contiguous_bands(row_has_content, min_len=max(12, int(h * 0.04)))

        if bands:
            # Pontua cada faixa pela energia de movimento real + largura preenchida
            best_band = None
            best_score = -1.0
            for y0, y1 in bands:
                band_h = y1 - y0 + 1
                if band_h < int(h * 0.22):
                    continue
                band_motion = float(motion_map[y0 : y1 + 1, :].mean())
                band_fill = float(non_bg[y0 : y1 + 1, :].mean())
                score = (band_motion * 10.0) + (band_fill * (band_h / h))
                if score > best_score:
                    best_score = score
                    best_band = (y0, y1)

            if best_band is not None:
                y0, y1 = best_band
                col_fill = non_bg[y0 : y1 + 1, :].mean(axis=0)
                active_cols = np.where(col_fill > 0.15)[0]
                if len(active_cols) > 0:
                    x0, x1 = int(active_cols[0]), int(active_cols[-1])
                    box = _finalize_box(x0, y0, x1, y1, w, h, inset_margin)
                    if box is not None:
                        return box

    # Estágio 2: Fallback por mapa de movimento puro (quando não há faixa de separação limpa)
    row_motion = np.percentile(motion_map, 90, axis=1)
    col_motion = np.percentile(motion_map, 90, axis=0)
    thresh = max(3.0, float(np.percentile(motion_map, 96)) * 0.12)
    y_idx = np.where(row_motion > thresh)[0]
    x_idx = np.where(col_motion > thresh)[0]
    if len(y_idx) == 0 or len(x_idx) == 0:
        return None
    return _finalize_box(int(x_idx[0]), int(y_idx[0]), int(x_idx[-1]), int(y_idx[-1]), w, h, inset_margin)


def apply_manual_trim(
    base_box: dict[str, float] | None,
    trim_top_pct: float = 0.0,
    trim_bottom_pct: float = 0.0,
    trim_sides_pct: float = 0.0,
) -> dict[str, float] | None:
    """Combina o auto-crop com cortes manuais extras em % (0..45%)."""
    t = max(0.0, min(0.45, float(trim_top_pct or 0.0) / 100.0))
    b = max(0.0, min(0.45, float(trim_bottom_pct or 0.0) / 100.0))
    s = max(0.0, min(0.35, float(trim_sides_pct or 0.0) / 100.0))

    if base_box is None and t == 0 and b == 0 and s == 0:
        return None

    bx = base_box["x"] if base_box else 0.0
    by = base_box["y"] if base_box else 0.0
    bw = base_box["w"] if base_box else 1.0
    bh = base_box["h"] if base_box else 1.0

    nx = bx + bw * s
    nw = bw * max(0.25, 1.0 - 2.0 * s)
    ny = by + bh * t
    nh = bh * max(0.25, 1.0 - t - b)

    return {
        "x": round(max(0.0, min(0.9, nx)), 4),
        "y": round(max(0.0, min(0.9, ny)), 4),
        "w": round(max(0.1, min(1.0 - nx, nw)), 4),
        "h": round(max(0.1, min(1.0 - ny, nh)), 4),
    }
