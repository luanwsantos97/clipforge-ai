"""Testes do renderizador de emojis coloridos no template do card e do gerador de textos apelativos informais."""
from __future__ import annotations

from pathlib import Path

from backend.core.emoji_text import tokenize_text_and_emojis
from backend.core.viral_combo import (
    _clean_card_headline,
    generate_viral_card_headline,
    render_page_template_canvas,
)


def test_tokenize_emojis_preserves_sequences_and_flags():
    tokens = tokenize_text_and_emojis("mano olha issu 😂😂😂 🇧🇷 🔥")
    emojis = [chunk for is_em, chunk in tokens if is_em]
    assert emojis == ["😂", "😂", "😂", "🇧🇷", "🔥"]


def test_clean_card_headline_keeps_emojis_and_caps_length():
    txt = _clean_card_headline('"o final me quebro mt vei 😭😭😭"')
    assert "😭😭😭" in txt
    assert not txt.startswith('"')
    assert len(txt) <= 78


def test_generate_viral_card_headline_informal_short_and_with_emojis():
    res = generate_viral_card_headline(source_title="Video engracado", niche="humor", ai_cfg={})
    assert res["niche"] == "memes"
    assert len(res["variants"]) == 3
    for h in res["variants"]:
        assert len(h) <= 78
        assert any(is_em for is_em, _ in tokenize_text_and_emojis(h))


def test_render_page_template_canvas_with_emojis(tmp_path: Path):
    out_png = tmp_path / "card_emoji.png"
    box = render_page_template_canvas(
        profile={"name": "Pica Pau Sincero 🔥", "handle": "@picapau_sincero", "verified": True},
        header_text="mano eu to passano mal kkkkk 😂😂😂",
        out_png=out_png,
        video_aspect=1.0,
        card_theme="light",
        font_size=56,
    )
    assert out_png.exists()
    assert out_png.stat().st_size > 15_000
    assert box["w"] == 1080
    assert box["h"] == 1080
    assert box["video_fit"] == "fit_width"


def test_card_stage_geometry_maximizes_fill_without_side_crop(tmp_path: Path):
    prof = {"name": "Pica Pau Sincero", "handle": "@picapau_sincero", "verified": True}
    # 1:1 quadrado -> 1080x1080 (0% corte lateral)
    b11 = render_page_template_canvas(prof, "olha isso kkk 😂", tmp_path / "c11.png", video_aspect=1.0, card_theme="light")
    assert (b11["w"], b11["h"]) == (1080, 1080)

    # 4:5 Instagram feed -> 1080x1350 (0% corte lateral, preenchimento alto!)
    b45 = render_page_template_canvas(prof, "olha isso kkk 😂", tmp_path / "c45.png", video_aspect=0.8, card_theme="light")
    assert (b45["w"], b45["h"]) == (1080, 1350)

    # 9:16 vertical -> palco bem alto (>= 1440px, ~75%+ da tela!)
    b916 = render_page_template_canvas(prof, "olha isso kkk 😂", tmp_path / "c916.png", video_aspect=9.0 / 16.0, card_theme="light")
    assert b916["w"] == 1080
    assert b916["h"] >= 1440


def test_auto_crop_finalize_box_preserves_narrow_horizontal_margins():
    from backend.core.auto_crop import _finalize_box

    # Margem lateral estreita (3% na esquerda/direita) NÃO deve ser raspada para proteger legendas nas bordas
    box = _finalize_box(x0=10, y0=80, x1=349, y1=560, w=360, h=640, inset_margin=0.012)
    assert box is not None
    assert box["x"] == 0.0
    assert box["w"] == 1.0
    assert box["y"] > 0.1


def test_render_square_video_preserves_left_and_right_edge_captions(tmp_path: Path):
    """Render real com FFmpeg: vídeo 1:1 com faixas coloridas coladas nas bordas esquerda e direita
    deve preservar 100% das duas bordas no card final 1080x1920 (ZERO corte lateral!)."""
    import subprocess
    import numpy as np
    from PIL import Image
    from backend.core.composer import _render_from_base
    from backend.core.config import find_ffmpeg

    ffmpeg = find_ffmpeg()
    assert ffmpeg

    # Cria um frame 720x720 com fundo cinza escuro, faixa VERDE na borda esquerda (x=4..28) e AZUL na direita (x=692..716)
    img = Image.new("RGB", (720, 720), (40, 40, 40))
    px = img.load()
    for y in range(720):
        for x in range(4, 28):
            px[x, y] = (0, 255, 0)
        for x in range(692, 716):
            px[x, y] = (0, 120, 255)
    src_png = tmp_path / "src_sq.png"
    img.save(src_png)

    base_mp4 = tmp_path / "base_sq.mp4"
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-loop", "1", "-t", "1.0", "-i", str(src_png),
            "-f", "lavfi", "-t", "1.0", "-i", "sine=frequency=440:sample_rate=48000",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
            str(base_mp4),
        ],
        check=True,
    )

    out_mp4 = tmp_path / "out_card.mp4"
    thumb_jpg = tmp_path / "out_thumb.jpg"
    _render_from_base(
        base_video=base_mp4,
        out_video=out_mp4,
        thumb_path=thumb_jpg,
        segments=[],
        studio_cfg={"subtitle_enabled": False},
        brand_cfg={"enabled": False},
        work_dir=tmp_path,
        page_template={
            "profile": {"name": "Pica Pau Sincero", "handle": "@picapau_sincero", "verified": True},
            "header_text": "mano olha issu kkkk 😂😂😂",
            "card_theme": "light",
            "video_fit": "fit_width",
        },
    )
    assert out_mp4.exists()

    frame_png = tmp_path / "frame0.png"
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(out_mp4), "-frames:v", "1", str(frame_png)],
        check=True,
    )
    arr = np.asarray(Image.open(frame_png).convert("RGB"))
    assert arr.shape == (1920, 1080, 3)

    # Verifica que a faixa VERDE da borda esquerda (x=10..30) e AZUL da borda direita (x=1050..1070) sobreviveram intactas!
    mid_y = 960
    left_sample = arr[mid_y - 20 : mid_y + 20, 12:30, :].mean(axis=(0, 1))
    right_sample = arr[mid_y - 20 : mid_y + 20, 1050:1068, :].mean(axis=(0, 1))
    assert left_sample[1] > 180 and left_sample[0] < 80, f"Borda esquerda cortada! RGB={left_sample}"
    assert right_sample[2] > 180 and right_sample[0] < 80, f"Borda direita cortada! RGB={right_sample}"
