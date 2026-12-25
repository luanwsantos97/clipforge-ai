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
        card_theme="light",
        font_size=56,
    )
    assert out_png.exists()
    assert out_png.stat().st_size > 15_000
    assert box["w"] == 1080
    assert box["h"] >= 880
