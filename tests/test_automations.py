"""Testes completos do Piloto Automático (Automações Pontuais - 4 modos, CRUD, agendador e REST)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core import automations


def test_compute_next_run_iso_all_schedule_types():
    base = datetime(2026, 12, 20, 8, 30, 0, tzinfo=timezone.utc).astimezone()

    # Desativada -> None
    assert automations.compute_next_run_iso({"enabled": False, "schedule_type": "daily", "run_at_time": "09:00"}, after=base) is None
    # Manual -> None
    assert automations.compute_next_run_iso({"enabled": True, "schedule_type": "manual"}, after=base) is None

    # Diário no mesmo dia (horário ainda vai chegar)
    future_hh = (base.hour + 1) % 24
    rule_daily = {"enabled": True, "schedule_type": "daily", "run_at_time": f"{future_hh:02d}:15"}
    nxt = datetime.fromisoformat(automations.compute_next_run_iso(rule_daily, after=base))
    assert nxt.hour == future_hh and nxt.minute == 15
    assert nxt > base

    # Intervalo em horas
    rule_int = {"enabled": True, "schedule_type": "interval_hours", "repeat_every_hours": 6}
    nxt_int = datetime.fromisoformat(automations.compute_next_run_iso(rule_int, after=base))
    diff_h = (nxt_int - base).total_seconds() / 3600.0
    assert 5.9 <= diff_h <= 6.1

    # Dias específicos da semana (ex: apenas segunda-feira = 0)
    rule_wd = {"enabled": True, "schedule_type": "weekdays", "weekdays": [0], "run_at_time": "10:00"}
    nxt_wd = datetime.fromisoformat(automations.compute_next_run_iso(rule_wd, after=base))
    assert nxt_wd.weekday() == 0
    assert nxt_wd.hour == 10 and nxt_wd.minute == 0


def test_automations_rest_crud(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(automations, "AUTOMATIONS_FILE", tmp_path / "automations.json")
    client = TestClient(app)

    # Lista inicial (vazia, mas retorna 6 modes + 9 presets)
    r0 = client.get("/api/automations")
    assert r0.status_code == 200
    body0 = r0.json()
    assert body0["rules"] == []
    assert len(body0["modes"]) == 6
    assert len(body0["presets"]) >= 9

    # Cria regra
    r1 = client.post(
        "/api/automations",
        json={
            "name": "Viagens 9:16 Teste",
            "mode": "radar_reels",
            "enabled": True,
            "platforms": ["instagram"],
            "schedule_type": "daily",
            "run_at_time": "10:00",
            "publish_first_now": True,
            "post_count": 9,
            "post_interval_hours": 1.0,
            "caption_mode": "viral_foreign",
            "config": {"niche": "viagens", "orientation": "9:16", "strict_niche": True},
        },
    )
    assert r1.status_code == 200
    rule = r1.json()["rule"]
    assert rule["id"].startswith("auto_")
    assert rule["enabled"] is True
    assert rule["next_run_at"] is not None

    # Atualiza (pausa)
    r2 = client.put(f"/api/automations/{rule['id']}", json={"enabled": False, "post_count": 5})
    assert r2.status_code == 200
    updated = r2.json()["rule"]
    assert updated["enabled"] is False
    assert updated["next_run_at"] is None
    assert updated["post_count"] == 5

    # Modo inválido -> 400
    r_bad = client.post("/api/automations", json={"name": "X", "mode": "invalido"})
    assert r_bad.status_code == 400

    # Exclui
    r3 = client.delete(f"/api/automations/{rule['id']}")
    assert r3.status_code == 200
    assert r3.json()["rules"] == []


def test_execute_radar_reels_unique_captions_and_dispatch(tmp_path: Path, monkeypatch):
    clips_dir = tmp_path / "clips"
    clips_dir.mkdir()
    monkeypatch.setattr(automations, "CLIPS_DIR", clips_dir)
    monkeypatch.setattr(automations, "_collect_used_source_urls", lambda: {"https://dm.test/already-used"})

    # Mock search_viral_videos retornando 1 já usado + 3 inéditos
    from backend.core import auto_crop, composer, media_intake, publisher, viral_combo, viral_radar

    monkeypatch.setattr(
        viral_radar,
        "search_viral_videos",
        lambda **kw: {
            "items": [
                {"url": "https://dm.test/already-used", "title": "Repetido", "duration": 20, "platform": "dailymotion", "viral_score": 99},
                {"url": "https://dm.test/v1", "title": "Maldives Beach 1", "duration": 18, "platform": "dailymotion", "viral_score": 95},
                {"url": "https://dm.test/v2", "title": "Swiss Alps 2", "duration": 22, "platform": "dailymotion", "viral_score": 93},
                {"url": "https://dm.test/v3", "title": "Amalfi Coast 3", "duration": 25, "platform": "dailymotion", "viral_score": 91},
            ]
        },
    )

    fake_src = tmp_path / "src.mp4"
    fake_src.write_bytes(b"0" * 50_000)
    monkeypatch.setattr(media_intake, "download_media", lambda url: fake_src)
    monkeypatch.setattr(media_intake, "probe_video", lambda p: {"duration": 20.0})
    monkeypatch.setattr(auto_crop, "detect_active_video_box", lambda p: None)

    themes_seq = iter(["PARADISO", "HORIZONTE", "LENDÁRIO"])
    monkeypatch.setattr(
        viral_combo,
        "generate_viral_card_headline",
        lambda **kw: {"headline": f"Destino incrível #{len(kw.get('exclude_recent') or []) + 1}"},
    )
    monkeypatch.setattr(
        viral_combo,
        "generate_viral_foreign_caption",
        lambda **kw: (lambda t: {"theme": t, "caption": f"#TV番組『{t}』テスト◆公式"})(next(themes_seq)),
    )

    def fake_render_clip(**kw):
        cid = kw["clip_id"]
        (clips_dir / f"{cid}.mp4").write_bytes(b"1" * 60_000)
        (clips_dir / f"{cid}.json").write_text(
            json.dumps({"id": cid, "title": kw["metadata"]["title"], "viral_caption": kw["viral_caption"]}),
            encoding="utf-8",
        )

    monkeypatch.setattr(composer, "render_clip", fake_render_clip)

    dispatched_calls: list[dict] = []

    def fake_create_jobs(**kw):
        dispatched_calls.append(kw)
        if kw.get("publish_now"):
            return [{"id": "j_now", "platform": "instagram", "status": "published"}]
        return [{"id": f"j_{i}", "platform": "instagram", "status": "scheduled"} for i in range(len(kw["clip_ids"]))]

    monkeypatch.setattr(publisher, "create_publish_jobs", fake_create_jobs)

    rule = {
        "id": "auto_t1",
        "name": "Viagens",
        "mode": "radar_reels",
        "profile_id": "prof1",
        "platforms": ["instagram"],
        "publish_first_now": True,
        "post_count": 3,
        "post_interval_hours": 1.0,
        "caption_mode": "viral_foreign",
        "config": {"niche": "viagens", "orientation": "9:16", "strict_niche": True},
    }
    settings = {
        "ai": {},
        "studio": {},
        "viral": {
            "active_profile_id": "prof1",
            "profiles": [{"id": "prof1", "name": "Ao Redor do Mundo", "handle": "@ao.redor_do_mundo"}],
            "foreign_caption_base_text": "#TV番組『ZECA URUBU NA TV』◆公式",
        },
    }
    logs: list[str] = []
    res = automations._execute_radar_reels(rule, settings, logs.append)

    assert len(res["created_clips"]) == 3
    assert res["published_now"] == 1
    assert res["scheduled"] == 2
    assert len(dispatched_calls) == 2
    assert dispatched_calls[0]["publish_now"] is True
    assert len(dispatched_calls[0]["clip_ids"]) == 1
    assert dispatched_calls[1]["publish_now"] is False
    assert len(dispatched_calls[1]["clip_ids"]) == 2


def test_execute_ai_series_sequential_chapters(tmp_path: Path, monkeypatch):
    clips_dir = tmp_path / "clips"
    clips_dir.mkdir()
    monkeypatch.setattr(automations, "CLIPS_DIR", clips_dir)

    from backend.core import ai_video_studio, publisher

    monkeypatch.setattr(
        ai_video_studio,
        "pick_random_retro_prompt",
        lambda **kw: {"title": "Locadora de VHS", "premise": "A magia das locadoras dos anos 90 no Brasil"},
    )
    monkeypatch.setattr(
        ai_video_studio,
        "generate_series_script",
        lambda **kw: {
            "id": "ser_001",
            "title": "Noites de Locadora",
            "chapters": [
                {"chapter_number": 1, "title": "Parte 1"},
                {"chapter_number": 2, "title": "Parte 2"},
                {"chapter_number": 3, "title": "Parte 3"},
            ],
        },
    )

    def fake_render_ch(series, chapter_number, **kw):
        cid = f"ser_001_p{chapter_number}"
        (clips_dir / f"{cid}.mp4").write_bytes(b"2" * 50_000)
        (clips_dir / f"{cid}.json").write_text(
            json.dumps({"id": cid, "title": f"Parte {chapter_number}", "mode": "ai_series"}),
            encoding="utf-8",
        )
        return {"id": cid}

    monkeypatch.setattr(ai_video_studio, "render_series_chapter", fake_render_ch)

    order_sent: list[str] = []

    def fake_create_jobs(**kw):
        order_sent.extend(kw["clip_ids"])
        return [{"id": f"j_{c}", "platform": "instagram", "status": "published" if kw.get("publish_now") else "scheduled"} for c in kw["clip_ids"]]

    monkeypatch.setattr(publisher, "create_publish_jobs", fake_create_jobs)

    rule = {
        "id": "auto_ser",
        "name": "Série Retrô",
        "mode": "ai_series",
        "platforms": ["instagram"],
        "publish_first_now": True,
        "post_count": 3,
        "post_interval_hours": 3.0,
        "caption_mode": "card_text",
        "config": {"genre": "nostalgia_retro", "num_chapters": 3},
    }
    res = automations._execute_ai_series(rule, {"ai": {}, "viral": {}}, lambda m: None)
    assert res["created_clips"] == ["ser_001_p1", "ser_001_p2", "ser_001_p3"]
    assert order_sent == ["ser_001_p1", "ser_001_p2", "ser_001_p3"]
    assert res["published_now"] == 1
    assert res["scheduled"] == 2


def test_execute_image_posts_and_library_drip(tmp_path: Path, monkeypatch):
    # 1) Image posts — mocks com assinaturas EXATAS (sem **kw!) para detectar qualquer parâmetro errado
    img_dir = tmp_path / "image_posts"
    img_dir.mkdir()
    from backend.core import config as cfg_mod, image_posts, publisher, world_places

    monkeypatch.setattr(cfg_mod, "IMAGE_POSTS_DIR", img_dir)
    monkeypatch.setattr(image_posts, "list_image_posts", lambda: [])
    monkeypatch.setattr(image_posts, "save_image_post", lambda p: p)
    monkeypatch.setattr(
        publisher,
        "_find_profile",
        lambda pid: {"id": "p1", "handle": "@guia", "fb_page_id": "123", "fb_access_token": "tok_xyz"},
    )

    places = iter([
        {"place": "Gramado", "region": "Rio Grande do Sul • RS", "topic": "chocolate artesanal", "country_code": "BR", "country_name": "Brasil"},
        {"place": "Ouro Preto", "region": "Minas Gerais • MG", "topic": "ciclo do ouro", "country_code": "BR", "country_name": "Brasil"},
    ])

    def fake_pick_world(continent_id="ALL", country_code="", brazil_uf="", exclude_places=None, ai_cfg=None, llm_fn=None):
        assert continent_id in ("BR", "ALL")
        return next(places)

    monkeypatch.setattr(world_places, "pick_random_world_place", fake_pick_world)

    def fake_create_post(
        place_name,
        region_hint="",
        topic_hint="",
        country_scope="BR",
        language="pt",
        page_handle="@suapagina",
        aspect_ratio="4:5",
        badge_color_hex="#DC2626",
        image_engine="auto",
        ai_cfg=None,
        llm_fn=None,
        facts_fn=None,
    ):
        pid = f"img_{place_name[:4].strip()}"
        (img_dir / f"{pid}_card.jpg").write_bytes(b"jpgdata")
        return {"id": pid, "place_name": place_name, "caption": f"Curiosidade sobre {place_name}"}

    monkeypatch.setattr(image_posts, "create_place_image_post", fake_create_post)

    def fake_fb_photo(image_path, caption, fb_page_id, access_token, scheduled_publish_time=None):
        assert fb_page_id == "123" and access_token == "tok_xyz"
        return "fb_999"

    monkeypatch.setattr(publisher, "publish_facebook_page_photo", fake_fb_photo)

    res_img = automations._execute_image_posts(
        {
            "id": "auto_img",
            "mode": "image_posts",
            "platforms": ["facebook"],
            "publish_first_now": True,
            "post_count": 2,
            "post_interval_hours": 4.0,
            "config": {"country_scope": "BR"},
        },
        {"viral": {}, "ai": {}},
        lambda m: None,
    )
    assert len(res_img["created_posts"]) == 2
    assert res_img["published_now"] == 1
    assert res_img["scheduled"] == 1

    # 1b) Modo Nano Banana Browser (gemini_web_pro): NUNCA publica placeholder, enfileira p/ captura!
    places_nb = iter([
        {"place": "Bonito", "region": "Mato Grosso do Sul • MS", "topic": "rios cristalinos", "country_code": "BR", "country_name": "Brasil"},
    ])
    monkeypatch.setattr(world_places, "pick_random_world_place", lambda **kw: next(places_nb))
    fb_called = []
    monkeypatch.setattr(publisher, "publish_facebook_page_photo", lambda *a, **k: fb_called.append(True) or "should_not_call")
    res_nb = automations._execute_image_posts(
        {
            "id": "auto_img_nb",
            "mode": "image_posts",
            "platforms": ["facebook"],
            "publish_first_now": True,
            "post_count": 1,
            "post_interval_hours": 4.0,
            "config": {"country_scope": "BR", "image_engine": "gemini_web_pro"},
        },
        {"viral": {}, "ai": {}},
        lambda m: None,
    )
    assert res_nb["awaiting_nano_banana"] == 1
    assert res_nb["published_now"] == 0
    assert fb_called == []

    # 2) Library drip (pula já publicados e pega apenas inéditos)
    clips_dir = tmp_path / "clips_drip"
    clips_dir.mkdir()
    monkeypatch.setattr(automations, "CLIPS_DIR", clips_dir)
    for cid in ("clip_used", "clip_new_1", "clip_new_2"):
        (clips_dir / f"{cid}.mp4").write_bytes(b"3" * 50_000)
        (clips_dir / f"{cid}.json").write_text(json.dumps({"id": cid, "title": cid, "mode": "full_video"}), encoding="utf-8")

    monkeypatch.setattr(publisher, "load_jobs", lambda: [{"clip_id": "clip_used", "platform": "instagram", "status": "published"}])
    monkeypatch.setattr(
        publisher,
        "create_publish_jobs",
        lambda **kw: [{"id": f"j_{c}", "platform": "instagram", "status": "published" if kw.get("publish_now") else "scheduled"} for c in kw["clip_ids"]],
    )

    res_lib = automations._execute_library_drip(
        {
            "id": "auto_lib",
            "mode": "library_drip",
            "platforms": ["instagram"],
            "publish_first_now": True,
            "post_count": 5,
            "post_interval_hours": 1.0,
            "caption_mode": "card_text",
            "config": {"library_filter": "full_video"},
        },
        {"viral": {}},
        lambda m: None,
    )
    assert set(res_lib["created_clips"]) == {"clip_new_1", "clip_new_2"}
    assert "clip_used" not in res_lib["created_clips"]
    assert res_lib["published_now"] == 1
    assert res_lib["scheduled"] == 1


def test_execute_long_clips_and_url_batch(tmp_path: Path, monkeypatch):
    clips_dir = tmp_path / "clips_all"
    clips_dir.mkdir()
    monkeypatch.setattr(automations, "CLIPS_DIR", clips_dir)
    monkeypatch.setattr(automations, "_collect_used_source_urls", lambda: {"https://tiktok.test/already-posted"})

    from backend.core import auto_crop, composer, curator, media_intake, publisher, subtitles, transcriber, viral_combo, viral_radar

    fake_src = tmp_path / "long_podcast.mp4"
    fake_src.write_bytes(b"0" * 60_000)

    monkeypatch.setattr(
        viral_radar,
        "search_viral_videos",
        lambda **kw: {
            "items": [
                {"url": "https://dm.test/pod1", "title": "Podcast Empreendedorismo Completo", "duration": 1800, "platform": "dailymotion", "viral_score": 96},
            ]
        },
    )
    monkeypatch.setattr(media_intake, "download_media", lambda url: fake_src)
    monkeypatch.setattr(media_intake, "probe_video", lambda p: {"duration": 1800.0})
    monkeypatch.setattr(auto_crop, "detect_active_video_box", lambda p: None)
    monkeypatch.setattr(
        transcriber,
        "transcribe_video",
        lambda p, s: {
            "language": "pt",
            "words": [
                {"start": 10.0, "end": 12.0, "word": "Segredo"},
                {"start": 12.1, "end": 15.0, "word": "revelado"},
                {"start": 100.0, "end": 103.0, "word": "Virada"},
            ],
        },
    )
    monkeypatch.setattr(
        curator,
        "curate_moments",
        lambda **kw: [
            {"start": 10.0, "end": 40.0, "title": "O segredo do sucesso", "reason": "Gancho forte", "score": 95},
            {"start": 95.0, "end": 135.0, "title": "A virada improvável", "reason": "História viral", "score": 92},
        ],
    )
    monkeypatch.setattr(subtitles, "build_review_segments", lambda words, clip_start=0.0: [{"start": 0.0, "end": 2.0, "text": "Teste"}])

    themes = iter(["PODCAST1", "PODCAST2", "LINK1", "LINK2"])
    monkeypatch.setattr(
        viral_combo,
        "generate_viral_foreign_caption",
        lambda **kw: (lambda t: {"theme": t, "caption": f"#TV番組『{t}』テスト◆公式"})(next(themes)),
    )
    monkeypatch.setattr(
        viral_combo,
        "generate_viral_card_headline",
        lambda **kw: {"headline": "Veja até o final!"},
    )

    def fake_render(**kw):
        cid = kw["clip_id"]
        (clips_dir / f"{cid}.mp4").write_bytes(b"9" * 60_000)
        (clips_dir / f"{cid}.json").write_text(
            json.dumps({"id": cid, "title": kw["metadata"]["title"], "mode": kw["metadata"]["mode"], "viral_caption": kw["viral_caption"]}),
            encoding="utf-8",
        )

    monkeypatch.setattr(composer, "render_clip", fake_render)
    monkeypatch.setattr(
        publisher,
        "create_publish_jobs",
        lambda **kw: [{"id": f"j_{c}", "platform": "instagram", "status": "published" if kw.get("publish_now") else "scheduled"} for c in kw["clip_ids"]],
    )

    settings = {"ai": {}, "studio": {}, "viral": {"foreign_caption_base_text": "#TV番組『ZECA』◆公式"}}

    # 1) Cortes de Vídeos Longos (auto-busca)
    res_long = automations._execute_long_clips(
        {
            "id": "auto_long",
            "mode": "long_clips",
            "platforms": ["instagram"],
            "publish_first_now": True,
            "post_count": 2,
            "post_interval_hours": 2.0,
            "caption_mode": "viral_foreign",
            "config": {"niche": "podcasts", "subtitle_enabled": True},
        },
        settings,
        lambda m: None,
    )
    assert len(res_long["created_clips"]) == 2
    assert res_long["published_now"] == 1
    assert res_long["scheduled"] == 1

    # 2) Fila de Links (Downloader Automático) — pula o link já postado e processa os 2 novos
    res_url = automations._execute_url_batch(
        {
            "id": "auto_url",
            "mode": "url_batch",
            "platforms": ["instagram"],
            "publish_first_now": True,
            "post_count": 5,
            "post_interval_hours": 1.0,
            "caption_mode": "viral_foreign",
            "config": {
                "urls_text": "https://tiktok.test/already-posted\nhttps://tiktok.test/new-1\nhttps://youtube.test/shorts/new-2",
                "apply_page_template": False,
            },
        },
        settings,
        lambda m: None,
    )
    assert len(res_url["created_clips"]) == 2
    assert res_url["published_now"] == 1
    assert res_url["scheduled"] == 1

