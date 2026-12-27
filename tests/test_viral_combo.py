from pathlib import Path
from PIL import Image

from backend.core.viral_combo import (
    PAGE_THEME_STYLES,
    generate_publish_kit,
    generate_viral_card_headline,
    generate_viral_foreign_caption,
    pick_random_theme,
    proofread_segments_with_ai,
    render_page_template_canvas,
)


def test_proofread_preserves_word_timestamps():
    segments = [
        {
            "id": 1,
            "start": 0.5,
            "end": 1.8,
            "text": "voce esta aqui",
            "words": [
                {"word": "voce", "start": 0.5, "end": 0.9},
                {"word": "esta", "start": 0.95, "end": 1.3},
                {"word": "aqui", "start": 1.35, "end": 1.8},
            ],
        }
    ]

    def fake_llm(prompt, system, cfg):
        return {"segments": [{"id": 1, "text": "Você está aqui"}]}

    out = proofread_segments_with_ai(segments, {}, llm_fn=fake_llm)
    assert out[0]["text"] == "Você está aqui"
    assert [w["word"] for w in out[0]["words"]] == ["Você", "está", "aqui"]
    assert out[0]["words"][0]["start"] == 0.5
    assert out[0]["words"][2]["end"] == 1.8


def test_generate_publish_kit_and_foreign_caption():
    kit = generate_publish_kit(
        "Uma história incrível sobre foco.",
        "Foco Total",
        {},
        llm_fn=lambda p, s, c: {
            "titles": ["T1", "T2", "T3"],
            "caption": "Comenta o que achou!",
            "hashtags": ["#foco", "#reels"],
        },
    )
    assert len(kit["titles"]) == 3
    assert "#foco" in kit["hashtags"]

    t1, _ = pick_random_theme([])
    t2, _ = pick_random_theme([t1])
    assert t1 != t2

    cap = generate_viral_foreign_caption(
        {},
        language="ja",
        recent_themes=["ARROGÂNCIA"],
        similarity_percent=75,
        llm_fn=lambda *a: None,
    )
    assert cap["theme"] != "ARROGÂNCIA"
    assert f"『{cap['theme']}』" in cap["caption"]
    assert "#TV番組" in cap["caption"]
    assert 55 <= cap["actual_similarity"] <= 96


def test_render_page_template_canvas(tmp_path: Path):
    out_png = tmp_path / "card.png"
    box = render_page_template_canvas(
        profile={"name": "Meme davs", "handle": "@meme.davs", "verified": True, "bg_color": "#000000"},
        header_text="Motorista de ônibus:\nQuando tudo parece tranquilo:",
        out_png=out_png,
    )
    assert out_png.exists()
    with Image.open(out_png) as im:
        assert im.size == (1080, 1920)
    assert box["w"] == 1080 and box["w"] % 2 == 0 and box["h"] % 2 == 0
    assert box["y"] >= 260
    # Para video_aspect padrão 16:9 com fit_width (0% corte lateral), altura exata é 1080/(16/9)=608
    assert 600 <= box["h"] <= 620


def test_render_page_template_light_theme_and_large_stage(tmp_path: Path):
    out_png = tmp_path / "card_white.png"
    box = render_page_template_canvas(
        profile={"name": "Paraísos da Terra", "handle": "@paraisos.terra", "verified": True},
        header_text="Imagine acordar com essa vista amanhã... Com quem você viria pra cá?",
        out_png=out_png,
        video_aspect=9 / 16,
        card_theme="light",
    )
    assert out_png.exists()
    with Image.open(out_png) as im:
        assert im.size == (1080, 1920)
        # Topo deve ser fundo branco puro (#FFFFFF)
        r, g, b, _ = im.getpixel((10, 10))
        assert (r, g, b) == (255, 255, 255)
    assert box["x"] == 0
    assert box["w"] == 1080
    assert box["h"] >= 1200


def test_viagens_niche_and_viral_card_headline():
    from fastapi.testclient import TestClient

    from backend.core.ai_video_studio import READY_PROMPTS, SERIES_GENRES
    from backend.core.synth_music import GENRE_MUSIC_PROFILES
    from backend.core.viral_radar import NICHES
    from backend.api.main import app

    assert "viagens" in NICHES
    assert "viagens" in PAGE_THEME_STYLES
    assert "viagens" in GENRE_MUSIC_PROFILES
    assert any(g["id"] == "viagens" for g in SERIES_GENRES)
    assert any(p["genre"] == "viagens" for p in READY_PROMPTS)

    h1 = generate_viral_card_headline(source_title="Maldivas 4K", niche="viagens", llm_fn=lambda *a: None)
    assert h1["niche"] == "viagens"
    assert len(h1["headline"]) >= 15
    assert len(h1["variants"]) == 3

    h2 = generate_viral_card_headline(
        source_title="Bora Bora",
        niche="viagens",
        exclude_recent=[h1["headline"]],
        llm_fn=lambda *a: None,
    )
    assert h2["headline"] != h1["headline"]

    client = TestClient(app)
    r_niches = client.get("/api/radar/niches")
    assert r_niches.status_code == 200
    assert any(n["id"] == "viagens" for n in r_niches.json()["niches"])

    r_hook = client.post("/api/viral/generate-hook", json={"title": "Praia paradisíaca", "niche": "viagens"})
    assert r_hook.status_code == 200
    data = r_hook.json()
    assert data["niche"] == "viagens"
    assert len(data["headline"]) >= 12
