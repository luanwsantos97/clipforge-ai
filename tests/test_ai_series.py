from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.ai_video_studio import (
    delete_series_project,
    generate_series_script,
    render_series_chapter,
)
from backend.core.config import CLIPS_DIR
from backend.core.media_intake import probe_video

client = TestClient(app)


def test_ai_series_presets_script_and_real_chapter_render():
    pr = client.get("/api/ai-series/presets")
    assert pr.status_code == 200
    data = pr.json()
    assert any(g["id"] == "novela" for g in data["genres"])
    assert len(data["visual_styles"]) >= 4

    def fake_llm(prompt, system, cfg):
        return {
            "series_title": "O Segredo da Faxineira",
            "character_bible": "Maria, Brazilian woman in her 30s, dark hair tied back, blue uniform",
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "Parte 1 — A Humilhação",
                    "hook": "Ela limpava o escritório quando encontrou a foto.",
                    "cliffhanger": "Siga a página para ver a Parte 2!",
                    "caption": "Parte 1 de 2 — O Segredo da Faxineira #novela #parte1",
                    "scenes": [
                        {
                            "scene_number": 1,
                            "narration": "Ela limpava o escritório quando encontrou a foto escondida.",
                            "image_prompt": "Maria holding an old photograph in a modern office at dusk",
                            "motion": "zoom_in",
                        },
                        {
                            "scene_number": 2,
                            "narration": "Siga a página agora para descobrir o segredo na Parte 2!",
                            "image_prompt": "Dramatic close up of Maria looking shocked, moody lighting",
                            "motion": "pan_right",
                        },
                    ],
                }
            ],
        }

    series = generate_series_script(
        premise="Uma faxineira encontra um segredo na mesa do chefe.",
        genre="novela",
        num_chapters=1,
        target_duration=30,
        language="pt",
        visual_style="cinematic",
        cta_mode="follow_next",
        ai_cfg={},
        llm_fn=fake_llm,
    )
    clip_id = None
    try:
        assert series["series_title"] == "O Segredo da Faxineira"
        assert len(series["chapters"]) == 1

        # Render real 1080x1920 com Voz IA neural + Música automática do nicho + Ken Burns + Legendas sincronizadas + Selo PARTE 1
        rec = render_series_chapter(
            series=series,
            chapter_number=1,
            voice="pt-BR-AntonioNeural",
            rate="+5%",
            image_engine="cinematic_card",
            bg_music_filename="__auto_theme__",
            burn_subtitles=True,
            show_chapter_badge=True,
        )
        clip_id = rec["id"]
        out_mp4 = CLIPS_DIR / f"{clip_id}.mp4"
        assert out_mp4.exists()
        meta = probe_video(out_mp4)
        assert meta["width"] == 1080
        assert meta["height"] == 1920
        assert meta["duration"] >= 3.0
        assert rec["mode"] == "ai_series"
        assert len(rec["segments"]) >= 2
    finally:
        if clip_id:
            client.delete(f"/api/clips/{clip_id}")
        delete_series_project(series["id"])


def test_synth_theme_music_and_brazil_retro_prompts(tmp_path):
    import wave
    from backend.core.synth_music import generate_theme_music

    out_wav = tmp_path / "retro_br_theme.wav"
    res_path = generate_theme_music("nostalgia_retro", 4.0, out_wav)
    assert res_path.exists()
    with wave.open(str(res_path), "rb") as wf:
        assert wf.getnchannels() == 2
        assert wf.getframerate() == 48000
        assert wf.getnframes() >= 48000 * 3

    pr = client.get("/api/ai-series/presets")
    assert pr.status_code == 200
    retro_prompts = [p for p in pr.json().get("ready_prompts", []) if p.get("genre") == "nostalgia_retro"]
    assert len(retro_prompts) >= 4
    joined = " ".join(p["premise"] + " " + p["title"] for p in retro_prompts).lower()
    assert "brasil" in joined or "brasileira" in joined
    assert "orkut" in joined or "bombril" in joined or "taco" in joined


def test_scene_prompt_never_truncated_by_bible_and_real_motion_animation(tmp_path):
    import subprocess
    import numpy as np
    from PIL import Image, ImageDraw
    from backend.core.ai_video_studio import _animate_scene_ken_burns, _build_scene_prompt
    from backend.core.config import find_ffmpeg

    # 1. Mesmo com character_bible gigante (600 chars), cada cena gera prompt TOTALMENTE distinto!
    huge_bible = "Ana, 28yo Brazilian baker wearing cream apron and vintage earrings in Sao Paulo. " * 8
    p1 = _build_scene_prompt("Ana crying in front of an empty bakery counter at dawn", huge_bible, "vhs_90s", 1)
    p2 = _build_scene_prompt("A long line of happy neighbors waiting outside the sunny street bakery", huge_bible, "vhs_90s", 2)
    assert p1[:460] != p2[:460]
    assert "empty bakery counter" in p1[:240]
    assert "long line of happy neighbors" in p2[:240]

    # 2. Testa movimento real nos pixels do novo _animate_scene_ken_burns (supersampled, sem -loop 1)
    ffmpeg = find_ffmpeg()
    assert ffmpeg
    img = Image.new("RGB", (1080, 1920), (30, 40, 70))
    d = ImageDraw.Draw(img)
    for y in range(0, 1920, 160):
        for x in range(0, 1080, 160):
            d.rectangle([x + 15, y + 15, x + 120, y + 120], fill=((x * 5) % 255, (y * 3) % 255, 200))
    src_png = tmp_path / "scene.png"
    out_mp4 = tmp_path / "scene_anim.mp4"
    img.save(src_png)

    _animate_scene_ken_burns(src_png, 3.0, "zoom_in", out_mp4, ffmpeg, visual_style="vhs_90s")
    assert out_mp4.exists()

    f1 = tmp_path / "f1.png"
    f2 = tmp_path / "f2.png"
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-ss", "0.3", "-i", str(out_mp4), "-vframes", "1", str(f1)], check=True)
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-ss", "2.5", "-i", str(out_mp4), "-vframes", "1", str(f2)], check=True)
    diff = float(np.abs(np.array(Image.open(f1), dtype=float) - np.array(Image.open(f2), dtype=float)).mean())
    assert diff > 15.0, f"Esperado movimento real visível entre frames, mas diff={diff}"


def test_strict_engine_no_silent_pollinations_and_batch_upload(monkeypatch, tmp_path):
    import io
    import pytest
    from PIL import Image
    import backend.core.ai_video_studio as avs

    # 1. Quando o usuário escolhe gemini_image e recebe 429, NÃO deve cair no Pollinations!
    monkeypatch.setattr(avs, "_try_gemini_image_scene", lambda *a, **k: (False, "429: cota gratuita esgotada"))
    pol_called = {"v": False}

    def fake_pol(*a, **k):
        pol_called["v"] = True
        return True, ""

    monkeypatch.setattr(avs, "_try_pollinations_scene", fake_pol)
    with pytest.raises(RuntimeError, match="Google AI Pro"):
        avs._generate_scene_visual(
            prompt="Brazilian street 1990s",
            character_bible="Kids playing marbles",
            visual_style="vhs_90s",
            image_engine="gemini_image",
            out_png=tmp_path / "out.png",
            chapter_title="Parte 1",
            scene_num=1,
            chapter_num=1,
            settings={"ai": {"gemini_api_key": "fake"}, "radar": {}},
        )
    assert pol_called["v"] is False

    # 2. Testa upload em lote (2 imagens -> Cena 1 e Cena 2) e endpoint de Downloads recentes
    r_dl = client.get("/api/ai-series/downloads/recent")
    assert r_dl.status_code == 200
    assert "files" in r_dl.json()

    series = generate_series_script(
        premise="Teste lote Flow",
        genre="novela",
        num_chapters=1,
        target_duration=30,
        language="pt",
        ai_cfg={},
        llm_fn=lambda p, s, c: {
            "series_title": "Teste Flow",
            "character_bible": "Ana",
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "Parte 1",
                    "hook": "Hook",
                    "cliffhanger": "Fim",
                    "caption": "Cap",
                    "scenes": [
                        {"scene_number": 1, "narration": "Cena um.", "image_prompt": "Scene one", "motion": "zoom_in"},
                        {"scene_number": 2, "narration": "Cena dois.", "image_prompt": "Scene two", "motion": "pan_right"},
                    ],
                }
            ],
        },
    )
    try:
        buf1, buf2 = io.BytesIO(), io.BytesIO()
        Image.new("RGB", (600, 1000), (200, 40, 40)).save(buf1, format="PNG")
        Image.new("RGB", (600, 1000), (40, 200, 80)).save(buf2, format="PNG")
        r_batch = client.post(
            f"/api/ai-series/{series['id']}/chapters/1/upload-batch",
            files=[
                ("files", ("01_cena.png", buf1.getvalue(), "image/png")),
                ("files", ("02_cena.png", buf2.getvalue(), "image/png")),
            ],
        )
        assert r_batch.status_code == 200
        assert r_batch.json()["imported"] == 2
        scs = r_batch.json()["series"]["chapters"][0]["scenes"]
        assert scs[0]["custom_image_imported"] is True
        assert scs[1]["custom_image_imported"] is True
        assert scs[0]["has_preview"] is True
    finally:
        delete_series_project(series["id"])


def test_retro_vintage_catalog_and_randomizer():
    from backend.core.ai_video_studio import (
        READY_PROMPTS,
        RETRO_CATEGORIES,
        RETRO_DECADES,
        VISUAL_STYLES,
        pick_random_retro_prompt,
    )

    # Verifica que todas as categorias essenciais e décadas existem
    cat_ids = {c["id"] for c in RETRO_CATEGORIES}
    for req_cat in ("costumes", "tecnologias", "habitos", "roupas", "musicas", "carros_ruas", "comidas", "tv_cultura"):
        assert req_cat in cat_ids

    dec_ids = {d["id"] for d in RETRO_DECADES}
    assert {"vintage_50_70", "80s", "90s", "2000s"}.issubset(dec_ids)
    style_ids = {s["id"] for s in VISUAL_STYLES}
    assert {"vintage_50s_70s", "kodak_80s", "vhs_90s", "retro_2000s"}.issubset(style_ids)

    retro_prompts = [p for p in READY_PROMPTS if p.get("genre") == "nostalgia_retro"]
    assert len(retro_prompts) >= 24

    # Sorteio sem repetição por categoria + década
    p1 = pick_random_retro_prompt(category="musicas", decade="all", exclude_ids=[])
    assert p1["genre"] == "nostalgia_retro"
    assert p1["retro_category"] == "musicas"
    p2 = pick_random_retro_prompt(category="musicas", decade="all", exclude_ids=[p1["id"]])
    assert p2["id"] != p1["id"]

    # Modo combinatório/IA quando excluímos todos os prontos ou pedimos inédito
    p_ai = pick_random_retro_prompt(
        category="roupas",
        decade="vintage_50_70",
        use_ai=True,
        llm_fn=lambda u, s, c: {
            "title": "Elegância Vintage dos Anos 50",
            "premise": "Vestidos rodados, chapéus e ternos de linho pelas ruas do Brasil antigo.",
            "chapters": 3,
        },
    )
    assert p_ai["source"] == "ai_random"
    assert p_ai["visual_style"] == "vintage_50s_70s"
    assert "Elegância Vintage" in p_ai["title"]

    # Endpoints REST (/presets e /random-retro)
    r_pre = client.get("/api/ai-series/presets")
    assert r_pre.status_code == 200
    pre = r_pre.json()
    assert len(pre["retro_categories"]) >= 8
    assert len(pre["retro_decades"]) >= 5

    r_rand = client.post("/api/ai-series/random-retro", json={"category": "tecnologias", "decade": "all"})
    assert r_rand.status_code == 200
    assert r_rand.json()["prompt"]["genre"] == "nostalgia_retro"
    assert r_rand.json()["prompt"]["retro_category"] == "tecnologias"


def test_retro_antes_hoje_veo3_lipsync_and_hard_cut_render(monkeypatch, tmp_path):
    import subprocess
    import backend.core.ai_video_studio as avs
    from backend.core.config import AI_SERIES_DIR, find_ffmpeg

    # 1. Presets contêm estilo retro_vlog_golden, categoria antes_hoje e >= 4 prompts prontos Antes x Hoje
    pr = client.get("/api/ai-series/presets")
    assert pr.status_code == 200
    pdata = pr.json()
    assert any(s["id"] == "retro_vlog_golden" for s in pdata["visual_styles"])
    assert any(c["id"] == "antes_hoje" for c in pdata["retro_categories"])
    vlog_prompts = [p for p in pdata["ready_prompts"] if p.get("script_format") == "antes_hoje_host"]
    assert len(vlog_prompts) >= 4

    # 2. Geração determinística de roteiro Antes x Hoje (13 cenas x ~4s + Foto-Âncora + Veo 3 Lip-Sync)
    series = generate_series_script(
        premise="Antes x Hoje: do orelhão ao iPhone, 4shared ao Spotify e ruas vazias",
        genre="nostalgia_retro",
        num_chapters=1,
        target_duration=55,
        language="pt",
        visual_style="retro_vlog_golden",
        cta_mode="none",
        script_format="antes_hoje_host",
        ai_cfg={},
        llm_fn=lambda u, s, c: None,
    )
    clip_id = None
    try:
        assert series["script_format"] == "antes_hoje_host"
        assert "portrait photo" in (series.get("host_anchor_prompt") or "").lower()
        ch = series["chapters"][0]
        assert len(ch["scenes"]) == 13
        assert ch["scenes"][0]["era"] == "hook"
        assert ch["scenes"][0]["shot_role"] == "host"
        assert ch["scenes"][1]["era"] == "antes"
        assert ch["scenes"][2]["era"] == "hoje"
        assert "Brazilian Portuguese" in ch["scenes"][0]["veo_flow_prompt"]
        assert ch["scenes"][0]["narration"] in ch["scenes"][0]["veo_flow_prompt"]

        # 3. Testa preservação de áudio nativo Lip-Sync + cortes secos (hard_cut) com 2 MP4s reais
        ffmpeg = find_ffmpeg()
        assert ffmpeg
        ch["scenes"] = ch["scenes"][:2]
        assets_dir = AI_SERIES_DIR / series["id"] / "ch_1"
        assets_dir.mkdir(parents=True, exist_ok=True)
        for idx, (color, freq) in enumerate([("0x224466", 440), ("0x664422", 660)], start=1):
            mp4_p = assets_dir / f"sc_{idx}_custom.mp4"
            subprocess.run(
                [
                    ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", f"color=c={color}:s=540x960:r=30:d=2.4",
                    "-f", "lavfi", "-i", f"sine=frequency={freq}:sample_rate=44100:duration=2.4",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k",
                    "-shortest",
                    str(mp4_p),
                ],
                check=True,
                capture_output=True,
            )
            ch["scenes"][idx - 1]["custom_video_file"] = mp4_p.name

        # Garante que Edge-TTS NUNCA é chamado quando use_clip_audio=True e os clipes já têm fala nativa!
        tts_called = {"v": False}

        def fail_if_tts(*a, **k):
            tts_called["v"] = True
            raise AssertionError("synthesize_narration não deve ser chamado quando use_clip_audio=True com MP4 contendo áudio!")

        monkeypatch.setattr(avs, "synthesize_narration", fail_if_tts)

        rec = render_series_chapter(
            series=series,
            chapter_number=1,
            image_engine="flow_local",
            bg_music_filename=None,
            burn_subtitles=False,
            show_chapter_badge=False,
            use_clip_audio=True,
            transition_mode="hard_cut",
        )
        clip_id = rec["id"]
        assert tts_called["v"] is False
        assert "flow_lipsync" in rec["used_engines"]
        out_mp4 = CLIPS_DIR / f"{clip_id}.mp4"
        assert out_mp4.exists()
        assert avs._probe_has_audio(out_mp4) is True
        meta = probe_video(out_mp4)
        assert meta["width"] == 1080
        assert meta["height"] == 1920
        # 2 clipes de 2.4s em hard_cut => ~4.8s (sem sobreposição xfade)
        assert 4.4 <= meta["duration"] <= 5.2
    finally:
        if clip_id:
            client.delete(f"/api/clips/{clip_id}")
        delete_series_project(series["id"])


def test_single_shot_video_mode_no_scene_partitioning():
    # 1. Mesmo se o LLM tentar devolver 2 cenas, script_format='single_shot' colapsa em EXATAMENTE 1 capítulo e 1 cena contínua!
    series = generate_series_script(
        premise="Um pôr do sol nostálgico na rua de paralelepípedo do Brasil nos anos 90.",
        genre="nostalgia_retro",
        num_chapters=3,
        target_duration=8,
        language="pt",
        visual_style="retro_vlog_golden",
        cta_mode="none",
        script_format="single_shot",
        scenes_per_chapter=1,
        ai_cfg={},
        llm_fn=lambda u, s, c: {
            "series_title": "Tarde Dourada 1995",
            "character_bible": "Lucas 19yo Brazilian",
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "Tarde Dourada 1995",
                    "scenes": [
                        {"scene_number": 1, "narration": "Saudade daquela tarde dourada na rua.", "image_prompt": "Golden hour street in Brazil", "motion": "zoom_in"},
                        {"scene_number": 2, "narration": "Sem celular, só amigos e risadas.", "image_prompt": "Kids playing", "motion": "pan_left"},
                    ],
                }
            ],
        },
    )
    clip_id = None
    try:
        assert series["script_format"] == "single_shot"
        assert len(series["chapters"]) == 1
        ch = series["chapters"][0]
        assert len(ch["scenes"]) == 1
        assert "Saudade daquela tarde dourada" in ch["scenes"][0]["narration"]
        assert "Sem celular, só amigos" in ch["scenes"][0]["narration"]
        assert ch["scenes"][0].get("veo_flow_prompt")

        # 2. Render real de 1 cena única sem selo "PARTE 1"
        rec = render_series_chapter(
            series=series,
            chapter_number=1,
            image_engine="cinematic_card",
            bg_music_filename=None,
            burn_subtitles=False,
            show_chapter_badge=False,
            transition_mode="hard_cut",
        )
        clip_id = rec["id"]
        assert "Parte 1" not in rec["title"]
        out_mp4 = CLIPS_DIR / f"{clip_id}.mp4"
        assert out_mp4.exists()
        meta = probe_video(out_mp4)
        assert meta["width"] == 1080
        assert meta["height"] == 1920
    finally:
        if clip_id:
            client.delete(f"/api/clips/{clip_id}")
        delete_series_project(series["id"])

    # 3. API REST aceita target_duration=8 e script_format='single_shot' + scenes_per_chapter=1
    r = client.post(
        "/api/ai-series/generate-script",
        json={
            "premise": "Vídeo curto único sobre café coado na casa da avó",
            "genre": "nostalgia_retro",
            "num_chapters": 1,
            "target_duration": 8,
            "visual_style": "retro_vlog_golden",
            "script_format": "single_shot",
            "scenes_per_chapter": 1,
        },
    )
    assert r.status_code == 200
    s_rest = r.json()["series"]
    try:
        assert s_rest["script_format"] == "single_shot"
        assert len(s_rest["chapters"]) == 1
        assert len(s_rest["chapters"][0]["scenes"]) == 1
    finally:
        delete_series_project(s_rest["id"])






