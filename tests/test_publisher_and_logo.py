from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.config import BRAND_DIR, CLIPS_DIR
from backend.core.publisher import (
    _resolve_facebook_page_token,
    create_publish_jobs,
    delete_publish_job,
    test_social_connection as check_social_connection,
)
from backend.core.viral_combo import generate_page_logo, generate_viral_foreign_caption

client = TestClient(app)


def test_similarity_slider_and_base_caption_passed_to_llm():
    captured = {}

    def fake_llm(prompt, system, cfg):
        captured["prompt"] = prompt
        captured["system"] = system
        return {"theme": "ECLIPSE", "caption": "#TVアニメ 『ECLIPSE』\nTeste linha 2"}

    res = generate_viral_foreign_caption(
        ai_cfg={},
        language="ja",
        custom_theme="ECLIPSE",
        similarity_percent=55,
        base_caption="Linha base 1\nLinha base 2",
        llm_fn=fake_llm,
    )
    assert res["similarity"] == 55
    assert "55%" in captured["system"]
    assert "Linha base 1" in captured["prompt"]


def test_generate_page_logo_fallback_creates_512_png():
    res = generate_page_logo(
        profile_id="test_logo_page",
        page_name="Meme Davs",
        page_theme="memes",
        custom_style="",
        ai_cfg={"gemini_api_key": ""},
    )
    assert res["ok"] is True
    logo_path = BRAND_DIR / res["avatar_filename"]
    try:
        assert logo_path.exists()
        with Image.open(logo_path) as im:
            assert im.size == (512, 512)
    finally:
        logo_path.unlink(missing_ok=True)


def test_publish_schedule_and_export_package():
    # Cria um arquivo MP4 dummy para testar agendamento + disparo manual
    clip_id = "test_sched_dummy"
    mp4 = CLIPS_DIR / f"{clip_id}.mp4"
    mp4.parent.mkdir(parents=True, exist_ok=True)
    mp4.write_bytes(b"fake-mp4-bytes")

    try:
        jobs = create_publish_jobs(
            clip_ids=[clip_id],
            profile_id=None,
            platform="export_package",
            caption_mode="custom",
            custom_caption="Legenda agendada de teste",
            publish_now=True,
        )
        assert len(jobs) == 1
        job = jobs[0]
        assert job["status"] == "ready_manual"
        assert Path(job["export_folder"]).exists()

        r = client.get("/api/publish/jobs")
        assert r.status_code == 200
        assert any(j["id"] == job["id"] for j in r.json()["jobs"])

        assert delete_publish_job(job["id"]) is True
    finally:
        mp4.unlink(missing_ok=True)


def test_captions_by_clip_and_facebook_permission_checks(monkeypatch):
    import backend.core.publisher as pub

    clip_id = "test_cap_override_dummy"
    mp4 = CLIPS_DIR / f"{clip_id}.mp4"
    mp4.parent.mkdir(parents=True, exist_ok=True)
    mp4.write_bytes(b"fake-mp4-bytes")

    try:
        jobs = create_publish_jobs(
            clip_ids=[clip_id],
            profile_id=None,
            platform="export_package",
            caption_mode="card_text",
            captions_by_clip={clip_id: "Receita de guacamole editada na pré-visualização!"},
            publish_now=False,
        )
        assert len(jobs) == 1
        assert jobs[0]["caption"] == "Receita de guacamole editada na pré-visualização!"
        delete_publish_job(jobs[0]["id"])
    finally:
        mp4.unlink(missing_ok=True)

    # Mock Graph API: troca User Token por Page Token e detecta falta de pages_manage_posts
    class FakeResp:
        def __init__(self, status_code, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = str(payload)

        def json(self):
            return self._payload

    def fake_get(url, params=None, timeout=15.0):
        if url.endswith("/123456"):
            return FakeResp(200, {"id": "123456", "name": "Portal de Receitas", "access_token": "PAGE_TOKEN_XYZ"})
        if url.endswith("/me/permissions"):
            return FakeResp(200, {"data": [{"permission": "pages_show_list", "status": "granted"}]})
        return FakeResp(404, {})

    monkeypatch.setattr(pub.httpx, "get", fake_get)
    tok, swapped = _resolve_facebook_page_token("123456", "USER_TOKEN_ABC")
    assert tok == "PAGE_TOKEN_XYZ"
    assert swapped is True

    res = check_social_connection("facebook", {"fb_page_id": "123456", "fb_access_token": "USER_TOKEN_ABC"})
    assert res["ok"] is False
    assert "pages_manage_posts" in res["message"]


def test_meta_native_facebook_scheduling_and_metadata_strip(monkeypatch, tmp_path: Path):
    import subprocess
    from datetime import datetime, timedelta, timezone
    import backend.core.publisher as pub
    from backend.core.composer import strip_video_metadata
    from backend.core.config import find_ffmpeg

    ffmpeg = find_ffmpeg()
    assert ffmpeg is not None
    # Cria MP4 com metadados (title/comment) e verifica remoção completa via ffprobe
    raw_mp4 = tmp_path / "with_meta.mp4"
    clean_mp4 = tmp_path / "clean.mp4"
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc=duration=1:size=320x240:rate=25",
            "-metadata", "title=TituloOriginalSecreto",
            "-metadata", "comment=FonteComCopyright",
            "-c:v", "libx264", "-preset", "ultrafast", str(raw_mp4),
        ],
        check=True,
    )
    strip_video_metadata(raw_mp4, clean_mp4)
    assert clean_mp4.exists()
    raw_bytes = clean_mp4.read_bytes()
    assert b"TituloOriginalSecreto" not in raw_bytes
    assert b"FonteComCopyright" not in raw_bytes

    # Testa agendamento nativo na Meta (published=false + scheduled_publish_time)
    captured = {}

    class FakeResp:
        def __init__(self, code, payload):
            self.status_code = code
            self._p = payload
            self.text = str(payload)

        def json(self):
            return self._p

    def fake_post(url, data=None, files=None, timeout=300.0):
        captured["url"] = url
        captured["data"] = data
        return FakeResp(200, {"id": "FB_SCHED_999"})

    monkeypatch.setattr(pub, "_resolve_facebook_page_token", lambda pid, tok: ("PAGE_TOK", False))
    monkeypatch.setattr(pub.httpx, "post", fake_post)
    monkeypatch.setattr(pub, "_find_profile", lambda pid: {"id": "p1", "name": "Portal", "fb_page_id": "111", "fb_access_token": "PAGE_TOK"})

    clip_id = "test_meta_sched_clip"
    clip_mp4 = CLIPS_DIR / f"{clip_id}.mp4"
    clip_mp4.parent.mkdir(parents=True, exist_ok=True)
    clip_mp4.write_bytes(clean_mp4.read_bytes())

    try:
        future_iso = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        jobs = create_publish_jobs(
            clip_ids=[clip_id],
            profile_id="p1",
            platforms=["facebook", "instagram"],
            caption_mode="custom",
            custom_caption="Post agendado na nuvem Meta!",
            scheduled_for=future_iso,
            publish_now=False,
            schedule_mode="meta_native",
        )
        fb_job = next(j for j in jobs if j["platform"] == "facebook")
        ig_job = next(j for j in jobs if j["platform"] == "instagram")
        assert fb_job["status"] == "scheduled_meta"
        assert captured["data"]["published"] == "false"
        assert "scheduled_publish_time" in captured["data"]
        assert ig_job["status"] == "scheduled"
        assert "Meta Business Suite" in ig_job["message"]
        for j in jobs:
            delete_publish_job(j["id"])
    finally:
        clip_mp4.unlink(missing_ok=True)


def test_extend_meta_token_to_permanent_page_token(monkeypatch):
    import backend.core.publisher as pub

    class FakeResp:
        def __init__(self, code, payload):
            self.status_code = code
            self._p = payload
            self.text = str(payload)

        def json(self):
            return self._p

    def fake_get(url, params=None, timeout=15.0):
        if "oauth/access_token" in url:
            assert params["grant_type"] == "fb_exchange_token"
            return FakeResp(200, {"access_token": "LONG_USER_TOK_60D"})
        if url.endswith("/me/accounts"):
            return FakeResp(
                200,
                {
                    "data": [
                        {
                            "id": "999888",
                            "name": "Portal de Receitas",
                            "access_token": "PERMANENT_PAGE_TOKEN_XYZ",
                            "instagram_business_account": {"id": "178414000", "username": "portaldereceitas"},
                        }
                    ]
                },
            )
        return FakeResp(404, {})

    monkeypatch.setattr(pub.httpx, "get", fake_get)
    res = pub.extend_meta_token("APP_ID", "APP_SECRET", "SHORT_TOK_2H", fb_page_id="999888")
    assert res["ok"] is True
    assert res["permanent_page_token"] == "PERMANENT_PAGE_TOKEN_XYZ"
    assert res["fb_page_id"] == "999888"
    assert res["ig_user_id"] == "178414000"


def test_retry_future_fb_job_reschedules_and_concurrent_updates_never_stick(monkeypatch):
    import threading
    import time
    from datetime import datetime, timedelta, timezone
    import backend.core.publisher as pub

    calls = []

    class FakeResp:
        def __init__(self, vid_id):
            self.status_code = 200
            self._id = vid_id
            self.text = "{}"

        def json(self):
            return {"id": self._id}

    def fake_post(url, data=None, files=None, timeout=300.0):
        time.sleep(0.05)  # simula latência real de rede concorrente
        calls.append(dict(data or {}))
        return FakeResp(f"FB_RESCHED_{len(calls)}")

    def fake_strip(src, dst=None):
        if dst:
            dst.write_bytes(src.read_bytes())
            return dst
        return src

    monkeypatch.setattr(pub, "_resolve_facebook_page_token", lambda pid, tok: ("PAGE_TOK", False))
    monkeypatch.setattr(pub, "strip_video_metadata", fake_strip)
    monkeypatch.setattr(pub.httpx, "post", fake_post)
    monkeypatch.setattr(pub, "_find_profile", lambda pid: {"id": "p1", "name": "Portal", "fb_page_id": "111", "fb_access_token": "PAGE_TOK"})

    clip_id = "test_retry_concurrent_clip"
    clip_mp4 = CLIPS_DIR / f"{clip_id}.mp4"
    clip_mp4.parent.mkdir(parents=True, exist_ok=True)
    clip_mp4.write_bytes(b"fake-mp4")

    job_ids = []
    try:
        # Cria 4 jobs com status error e horário futuro (+2h..+5h)
        jobs = pub.load_jobs()
        for i in range(4):
            jid = f"pub_test_conc_{i}"
            job_ids.append(jid)
            jobs.insert(
                0,
                {
                    "id": jid,
                    "clip_id": clip_id,
                    "profile_id": "p1",
                    "page_name": "Portal",
                    "platform": "facebook",
                    "platforms": ["facebook"],
                    "schedule_mode": "meta_native",
                    "caption": f"Cap {i}",
                    "scheduled_for": (datetime.now(timezone.utc) + timedelta(hours=2 + i)).isoformat(),
                    "status": "error",
                    "message": "Token expirado",
                },
            )
        pub.save_jobs(jobs)

        # Dispara retry concorrente nos 4 jobs simultaneamente!
        threads = [
            threading.Thread(target=lambda _j=jid: client.post(f"/api/publish/jobs/{_j}/run-now", json={"force_publish_now": False}))
            for jid in job_ids
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Todos os 4 devem estar 'scheduled_meta' (ZERO travado em 'publishing' e TODOS com published='false'!)
        final_map = {j["id"]: j for j in pub.load_jobs()}
        for jid in job_ids:
            assert final_map[jid]["status"] == "scheduled_meta"
        assert len(calls) == 4
        assert all(c.get("published") == "false" and "scheduled_publish_time" in c for c in calls)
    finally:
        for jid in job_ids:
            delete_publish_job(jid)
        clip_mp4.unlink(missing_ok=True)


def test_bulk_delete_clear_jobs_published_flag_and_radar_dedup(monkeypatch, tmp_path: Path):
    import json
    import backend.core.publisher as pub
    import backend.core.viral_radar as radar

    # Isola arquivo de histórico publicado em tmp_path para não sujar data/
    monkeypatch.setattr(pub, "PUBLISHED_HISTORY_FILE", tmp_path / "published_history.json")

    cid1 = "test_bulk_del_1"
    cid2 = "test_bulk_del_2"
    pub_url = "https://www.youtube.com/watch?v=PUBLISHED_VID_123"
    unpub_url = "https://www.youtube.com/watch?v=UNPUBLISHED_VID_456"

    for cid, src in [(cid1, pub_url), (cid2, unpub_url)]:
        (CLIPS_DIR / f"{cid}.mp4").write_bytes(b"mp4")
        (CLIPS_DIR / f"{cid}.json").write_text(
            json.dumps({"id": cid, "title": cid, "source_url": src}),
            encoding="utf-8",
        )

    try:
        # 1. Marca cid1 como publicado de fato e cid2 apenas como agendado
        pub.mark_clip_publish_status(cid1, platforms=["facebook"], published=True)
        pub.mark_clip_publish_status(cid2, platforms=["facebook"], scheduled_meta=True)

        meta1 = json.loads((CLIPS_DIR / f"{cid1}.json").read_text(encoding="utf-8"))
        meta2 = json.loads((CLIPS_DIR / f"{cid2}.json").read_text(encoding="utf-8"))
        assert meta1["published"] is True
        assert "facebook" in meta1["published_platforms"]
        assert meta2.get("published") is not True
        assert meta2.get("scheduled_meta") is True

        # 2. Radar Viral deve pular APENAS o vídeo realmente publicado (pub_url) e manter unpub_url!
        published_urls = pub.get_published_source_urls()
        assert pub_url.lower() in published_urls
        assert unpub_url.lower() not in published_urls

        def fake_yt(niche, query="", limit=10, **kwargs):
            return [
                {"id": "PUBLISHED_VID_123", "title": "Já publicado", "url": pub_url, "platform": "youtube", "duration": 30, "views": 10000, "viral_score": 88},
                {"id": "UNPUBLISHED_VID_456", "title": "Ainda não publicado", "url": unpub_url, "platform": "youtube", "duration": 30, "views": 9000, "viral_score": 85},
            ]

        monkeypatch.setattr(radar, "search_youtube_shorts", fake_yt)
        res = radar.search_viral_videos(
            niche="receitas",
            source="youtube",
            limit=10,
        )
        urls_returned = [v["url"] for v in res["items"]]
        assert pub_url not in urls_returned
        assert unpub_url in urls_returned

        # 3. Limpeza de jobs por status (published / error)
        jobs = pub.load_jobs()
        jobs.insert(0, {"id": "pub_clear_test_1", "clip_id": cid1, "status": "published", "platform": "facebook"})
        jobs.insert(0, {"id": "pub_clear_test_2", "clip_id": cid2, "status": "error", "platform": "facebook"})
        pub.save_jobs(jobs)

        r_clr = client.post("/api/publish/jobs/clear", json={"statuses": ["published", "error"]})
        assert r_clr.status_code == 200
        assert r_clr.json()["removed"] >= 2
        remaining_ids = {j["id"] for j in pub.load_jobs()}
        assert "pub_clear_test_1" not in remaining_ids
        assert "pub_clear_test_2" not in remaining_ids

        # 4. Exclusão em massa na Biblioteca
        r_del = client.post("/api/clips/bulk-delete", json={"clip_ids": [cid1, cid2]})
        assert r_del.status_code == 200
        assert len(r_del.json()["deleted"]) == 2
        assert not (CLIPS_DIR / f"{cid1}.mp4").exists()
        assert not (CLIPS_DIR / f"{cid2}.mp4").exists()
    finally:
        for cid in (cid1, cid2):
            (CLIPS_DIR / f"{cid}.mp4").unlink(missing_ok=True)
            (CLIPS_DIR / f"{cid}.json").unlink(missing_ok=True)
        for jid in ("pub_clear_test_1", "pub_clear_test_2"):
            delete_publish_job(jid)


def test_ig_cover_upload_generate_and_music_options_endpoints():
    import io
    from PIL import Image
    from backend.core.config import BRAND_DIR

    buf = io.BytesIO()
    Image.new("RGB", (1600, 900), (14, 165, 233)).save(buf, format="PNG")
    buf.seek(0)

    r_up = client.post(
        "/api/viral/profiles/test_prof_cov/ig-cover",
        files={"file": ("capa.png", buf.getvalue(), "image/png")},
    )
    assert r_up.status_code == 200
    cov_name = r_up.json()["cover_filename"]
    cov_path = BRAND_DIR / cov_name
    try:
        assert cov_path.exists()
        with Image.open(cov_path) as im:
            assert im.size == (1080, 1920)
        r_get = client.get(f"/api/viral/ig-cover/{cov_name}")
        assert r_get.status_code == 200
    finally:
        cov_path.unlink(missing_ok=True)

    # Teste do endpoint de opções de música (uploaded + synth)
    r_mus = client.get("/api/publish/music-options")
    assert r_mus.status_code == 200
    synth_ids = [s["id"] for s in r_mus.json()["synth"]]
    assert "synth:viagens" in synth_ids


def test_instagram_publish_locked_cover_and_per_clip_optional_music(monkeypatch, tmp_path: Path):
    import backend.core.publisher as pub
    from backend.core.config import BRAND_DIR

    cid_with_music = "test_ig_mus_yes"
    cid_no_music = "test_ig_mus_no"
    mp4_1 = CLIPS_DIR / f"{cid_with_music}.mp4"
    mp4_2 = CLIPS_DIR / f"{cid_no_music}.mp4"
    mp4_1.write_bytes(b"fake_mp4_1")
    mp4_2.write_bytes(b"fake_mp4_2")

    cover_fname = "test_locked_ig_cover.jpg"
    cover_file = BRAND_DIR / cover_fname
    from PIL import Image

    Image.new("RGB", (1080, 1920), (30, 120, 200)).save(cover_file, format="JPEG")

    fake_profile = {
        "id": "prof_ig_lock",
        "name": "Paraísos IG",
        "handle": "@paraisos.ig",
        "ig_user_id": "178414000001",
        "fb_page_id": "999888777",
        "meta_access_token": "IG_TOKEN_TEST",
        "fb_access_token": "FB_TOKEN_TEST",
        "ig_cover_enabled": True,
        "ig_cover_locked": True,
        "ig_cover_filename": cover_fname,
        "ig_cover_method": "auto",
    }

    monkeypatch.setattr(pub, "_find_profile", lambda pid: fake_profile)
    monkeypatch.setattr(pub, "_prepare_clean_upload_mp4", lambda src, jid: src)
    monkeypatch.setattr(pub, "mark_clip_publish_status", lambda *a, **kw: None)
    monkeypatch.setattr(
        pub,
        "_upload_meta_temp_cover_url",
        lambda cpath, fbid, tok: "https://scontent.fbcdn.net/v/locked_cover.jpg",
    )

    mixed_calls = []

    def fake_mix(src, out, mcfg, jid):
        mixed_calls.append((jid, mcfg))
        out.write_bytes(b"mixed_mp4")
        return out, mcfg.get("audio_name") or "Paraíso Tropical"

    monkeypatch.setattr(pub, "_mix_music_into_publish_mp4", fake_mix)

    ig_calls = []

    def fake_ig_publish(vpath, caption, ig_id, tok, cover_url=None, thumb_offset=None, audio_name=None):
        ig_calls.append(
            {
                "caption": caption,
                "cover_url": cover_url,
                "thumb_offset": thumb_offset,
                "audio_name": audio_name,
            }
        )
        return f"IG_REEL_{len(ig_calls)}"

    monkeypatch.setattr(pub, "_publish_instagram_reel", fake_ig_publish)

    job_ids = []
    try:
        # Mesmo enviando ig_cover_enabled=False, como a capa está TRAVADA na página, deve aplicar nos 2 Reels!
        # E apenas cid_with_music tem música marcada; cid_no_music fica desmarcado!
        jobs = pub.create_publish_jobs(
            clip_ids=[cid_with_music, cid_no_music],
            profile_id="prof_ig_lock",
            platform="instagram",
            platforms=["instagram"],
            publish_now=True,
            ig_cover_enabled=False,
            music_by_clip={
                cid_with_music: {
                    "enabled": True,
                    "track": "synth:viagens",
                    "volume": 0.4,
                    "replace_original_audio": False,
                    "audio_name": "Brisa das Maldivas",
                }
            },
        )
        job_ids = [j["id"] for j in jobs]
        assert len(ig_calls) == 2
        # Ambos receberam a capa travada oficial da Meta!
        assert ig_calls[0]["cover_url"] == "https://scontent.fbcdn.net/v/locked_cover.jpg"
        assert ig_calls[1]["cover_url"] == "https://scontent.fbcdn.net/v/locked_cover.jpg"
        # Só o vídeo 1 mixou música e enviou audio_name; vídeo 2 ficou sem música!
        assert len(mixed_calls) == 1
        assert ig_calls[0]["audio_name"] == "Brisa das Maldivas"
        assert ig_calls[1]["audio_name"] is None
    finally:
        for jid in job_ids:
            delete_publish_job(jid)
        mp4_1.unlink(missing_ok=True)
        mp4_2.unlink(missing_ok=True)
        cover_file.unlink(missing_ok=True)


def test_resolve_instagram_business_id_from_fb_page_id(monkeypatch):
    import backend.core.publisher as pub

    class FakeResp:
        def __init__(self, status_code, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = str(payload)

        def json(self):
            return self._payload

    # Caso 1: usuário colou Facebook Page ID (1472767202591232), mas ela tem Instagram Business vinculado -> resolve!
    def fake_get_linked(url, params=None, timeout=None):
        if "/1472767202591232" in url:
            return FakeResp(
                200,
                {
                    "id": "1472767202591232",
                    "name": "Ao Redor do Mundo",
                    "instagram_business_account": {"id": "17841499999999999", "username": "ao.redor_do_mundo"},
                },
            )
        return FakeResp(200, {"data": []})

    monkeypatch.setattr(pub.httpx, "get", fake_get_linked)
    ig_id, fb_id, err = pub._resolve_instagram_business_id("1472767202591232", "", "FAKE_TOK")
    assert err is None
    assert ig_id == "17841499999999999"
    assert fb_id == "1472767202591232"

    # Caso 2: Facebook Page ID sem conta Instagram vinculada -> retorna erro claro (sem falso positivo!)
    monkeypatch.setattr(
        pub.httpx,
        "get",
        lambda url, params=None, timeout=None: FakeResp(200, {"id": "1472767202591232", "name": "Página Sem IG"}),
    )
    _, _, err2 = pub._resolve_instagram_business_id("1472767202591232", "", "FAKE_TOK")
    assert err2 is not None
    assert "178414" in err2


def test_music_catalog_and_import_endpoints(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from backend.api.main import app
    import backend.core.music_library as ml

    monkeypatch.setattr(ml, "AUDIO_TRACKS_DIR", tmp_path)
    monkeypatch.setattr(ml, "list_audio_tracks", lambda: [{"filename": "saved.mp3", "size_kb": 42.0, "url": "/api/clips/studio/audio-tracks/saved.mp3"}])

    class FakeResp:
        def __init__(self, status_code, payload=None, content=b"", headers=None):
            self.status_code = status_code
            self._payload = payload
            self.content = content
            self.headers = headers or {}

        def json(self):
            return self._payload

    def fake_get(url, params=None, headers=None, follow_redirects=False, timeout=10.0):
        if "api.deezer.com/chart" in url:
            return FakeResp(
                200,
                {
                    "data": [
                        {
                            "id": 101,
                            "title_short": "Hit do Momento",
                            "duration": 180,
                            "preview": "https://cdnt-preview.dzcdn.net/api/1/test.mp3",
                            "artist": {"name": "Artista Top"},
                            "album": {"title": "Album Viral", "cover_medium": "https://cdn-images.dzcdn.net/cover.jpg"},
                        }
                    ]
                },
            )
        if "api.openverse.org/v1/audio" in url:
            return FakeResp(
                200,
                {
                    "results": [
                        {
                            "id": "ov123",
                            "title": "Tropical Sunset",
                            "creator": "FreeArtist",
                            "source": "jamendo",
                            "license": "by",
                            "duration": 95000,
                            "url": "https://prod-1.storage.jamendo.com/?trackid=123&format=mp32",
                            "thumbnail": "",
                        }
                    ]
                },
            )
        if "cdnt-preview.dzcdn.net" in url:
            return FakeResp(200, content=b"ID3" + b"\x00" * 4096, headers={"content-type": "audio/mpeg"})
        return FakeResp(404, {})

    monkeypatch.setattr(ml.httpx, "get", fake_get)
    client = TestClient(app)

    # 1. Aba Em Alta (Deezer)
    r_trend = client.get("/api/publish/music-catalog?tab=trending&mood=virais")
    assert r_trend.status_code == 200
    assert r_trend.json()["count"] == 1
    assert r_trend.json()["items"][0]["title"] == "Hit do Momento"

    # 2. Aba Sem Copyright (Openverse CC + Trilhas Livres IA)
    r_cc = client.get("/api/publish/music-catalog?tab=royalty_free&mood=viagens")
    assert r_cc.status_code == 200
    assert any(it["source"] == "openverse" for it in r_cc.json()["items"])
    assert any(it["source"] == "synth" for it in r_cc.json()["items"])

    # 3. Proteção SSRF: bloqueia URL fora da allowlist
    r_bad = client.post("/api/publish/music-import", json={"url": "http://127.0.0.1:8000/secret", "title": "Bad"})
    assert r_bad.status_code == 400

    # 4. Importação válida de MP3 da Biblioteca
    r_ok = client.post(
        "/api/publish/music-import",
        json={"url": "https://cdnt-preview.dzcdn.net/api/1/test.mp3", "title": "Hit do Momento", "artist": "Artista Top"},
    )
    assert r_ok.status_code == 200
    fname = r_ok.json()["filename"]
    assert fname.endswith(".mp3")
    assert (tmp_path / fname).exists()

    # 5. Prévia de áudio via proxy same-origin (200) e bloqueio SSRF (400)
    r_proxy = client.get("/api/publish/music-preview/proxy?url=https://cdnt-preview.dzcdn.net/api/1/test.mp3")
    assert r_proxy.status_code == 200
    assert r_proxy.headers["content-type"].startswith("audio/")
    r_proxy_bad = client.get("/api/publish/music-preview/proxy?url=http://127.0.0.1:8000/secret")
    assert r_proxy_bad.status_code == 400

    # 6. Prévia WAV real para trilha livre IA (synth:viagens)
    monkeypatch.setattr(ml, "CACHE_DIR", tmp_path)
    r_synth = client.get("/api/publish/music-preview/synth/viagens")
    assert r_synth.status_code == 200
    assert "audio/wav" in r_synth.headers["content-type"]
    assert len(r_synth.content) > 4096


def test_instagram_optimize_mode_and_target_dims(tmp_path, monkeypatch):
    import backend.core.media_intake as mi
    import backend.core.publisher as pub

    # Dimensões pares preservando proporção
    assert pub._instagram_target_dims(1080, 1920, 720) == (720, 1280)
    assert pub._instagram_target_dims(1920, 1080, 720) == (1280, 720)
    assert pub._instagram_target_dims(1080, 1920, 540) == (540, 960)
    assert pub._instagram_target_dims(720, 1280, 720) == (720, 1280)

    sample = tmp_path / "clip.mp4"
    sample.write_bytes(b"\x00" * (14 * 1024 * 1024))  # 14 MB

    # Vídeo longo (54s, 1080p) -> pré-otimiza direto em compact_720p para evitar timeout de 32s no rupload
    monkeypatch.setattr(
        mi,
        "probe_video",
        lambda p: {"duration": 54.0, "width": 1080, "height": 1920, "codec": "h264", "has_audio": True},
    )
    assert pub._instagram_optimize_mode(sample) == "compact_720p"

    # Vídeo curto (15s, 1080p, 5 MB, h264 + áudio) -> não precisa transcode prévio
    small = tmp_path / "short.mp4"
    small.write_bytes(b"\x00" * (5 * 1024 * 1024))
    monkeypatch.setattr(
        mi,
        "probe_video",
        lambda p: {"duration": 15.0, "width": 1080, "height": 1920, "codec": "h264", "has_audio": True},
    )
    assert pub._instagram_optimize_mode(small) is None

    # Vídeo curto sem áudio -> standard (sintetiza faixa AAC silenciosa)
    monkeypatch.setattr(
        mi,
        "probe_video",
        lambda p: {"duration": 15.0, "width": 1080, "height": 1920, "codec": "h264", "has_audio": False},
    )
    assert pub._instagram_optimize_mode(small) == "standard"


def test_instagram_reel_recovers_from_rupload_processing_failed_error(tmp_path, monkeypatch):
    import backend.core.publisher as pub

    src = tmp_path / "long_reel.mp4"
    src.write_bytes(b"fake-video-1080p")

    transcoded_modes: list[str] = []

    def fake_transcode(src_mp4, out_mp4, mode="standard"):
        transcoded_modes.append(mode)
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        out_mp4.write_bytes(f"transcoded-{mode}".encode())
        return out_mp4

    class FakeResp:
        def __init__(self, code, payload):
            self.status_code = code
            self._p = payload
            self.text = str(payload)

        def json(self):
            return self._p

    upload_attempts = {"n": 0}

    def fake_post(url, data=None, headers=None, content=None, timeout=30.0):
        if url.endswith("/media"):
            return FakeResp(200, {"id": f"CID_{upload_attempts['n']}", "uri": f"https://rupload.facebook.com/ig/{upload_attempts['n']}"})
        if "rupload.facebook.com" in url:
            upload_attempts["n"] += 1
            if upload_attempts["n"] == 1:
                # 1ª tentativa (standard) estoura ProcessingFailedError (400)
                return FakeResp(
                    400,
                    {"debug_info": {"retriable": False, "type": "ProcessingFailedError", "message": "Request processing failed"}},
                )
            # 2ª tentativa (compact_720p) passa com 200!
            assert content == b"transcoded-compact_720p"
            return FakeResp(200, {"success": True})
        if url.endswith("/media_publish"):
            return FakeResp(200, {"id": "IG_PUBLISHED_777"})
        return FakeResp(404, {})

    def fake_get(url, params=None, timeout=20.0):
        if "CID_0" in url:
            return FakeResp(200, {"status_code": "IN_PROGRESS"})
        return FakeResp(200, {"status_code": "FINISHED"})

    monkeypatch.setattr(pub, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(pub, "_instagram_optimize_mode", lambda p: "standard")
    monkeypatch.setattr(pub, "_transcode_instagram_safe_mp4", fake_transcode)
    monkeypatch.setattr(pub.httpx, "post", fake_post)
    monkeypatch.setattr(pub.httpx, "get", fake_get)
    monkeypatch.setattr(pub.time, "sleep", lambda s: None)

    pub_id = pub._publish_instagram_reel(src, "Legenda", "178414000", "TOKEN")
    assert pub_id == "IG_PUBLISHED_777"
    assert transcoded_modes == ["standard", "compact_720p"]
    assert upload_attempts["n"] == 2


def test_resolve_clip_caption_never_publishes_blank_on_empty_explicit(tmp_path, monkeypatch):
    import json
    import backend.core.publisher as pub

    monkeypatch.setattr(pub, "CLIPS_DIR", tmp_path)
    (tmp_path / "c_empty.json").write_text(
        json.dumps(
            {
                "id": "c_empty",
                "title": "Titulo Fallback",
                "viral_caption": {"caption": "#TV番組『TESTE』Legenda viral completa!"},
            }
        ),
        encoding="utf-8",
    )

    # Mesmo se o frontend enviar explicit_caption="", não pode publicar vazio fora do modo custom!
    assert "#TV番組『TESTE』" in pub._resolve_clip_caption("c_empty", "viral_foreign", explicit_caption="")
    assert "#TV番組『TESTE』" in pub._resolve_clip_caption("c_empty", "combined", explicit_caption="   ")
    assert pub._resolve_clip_caption("c_empty", "card_text", explicit_caption="") == "Titulo Fallback"
    # Se o usuário enviou uma legenda explícita preenchida, ela continua prevalecendo
    assert pub._resolve_clip_caption("c_empty", "viral_foreign", explicit_caption="Minha legenda editada") == "Minha legenda editada"


def test_inspect_meta_token_endpoint_permanent_and_missing_scopes(monkeypatch):
    from fastapi.testclient import TestClient
    import backend.core.publisher as pub
    from backend.api.main import app

    class FakeResp:
        def __init__(self, code, payload):
            self.status_code = code
            self._p = payload
            self.text = str(payload)

        def json(self):
            return self._p

    def fake_get(url, params=None, timeout=15.0):
        if "debug_token" in url:
            if params["input_token"] == "PERM_TOK":
                return FakeResp(
                    200,
                    {
                        "data": {
                            "is_valid": True,
                            "type": "PAGE",
                            "application": "Clipforge",
                            "expires_at": 0,
                            "scopes": [
                                "pages_show_list",
                                "pages_read_engagement",
                                "pages_manage_posts",
                                "instagram_basic",
                                "instagram_content_publish",
                                "business_management",
                            ],
                        }
                    },
                )
            return FakeResp(
                200,
                {
                    "data": {
                        "is_valid": True,
                        "type": "USER",
                        "expires_at": 1999999999,
                        "scopes": ["pages_show_list", "instagram_basic"],
                    }
                },
            )
        if url.endswith("/me"):
            return FakeResp(200, {"id": "123", "name": "Minha Página"})
        return FakeResp(200, {"data": []})

    monkeypatch.setattr(pub.httpx, "get", fake_get)
    client = TestClient(app)

    r1 = client.post(
        "/api/publish/inspect-meta-token",
        json={"access_token": "PERM_TOK", "app_id": "111", "app_secret": "SEC"},
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["ok"] is True
    assert d1["is_permanent"] is True
    assert d1["token_type"] == "PAGE"
    assert d1["missing_scopes"] == []
    assert d1["can_publish_fb"] is True
    assert d1["can_publish_ig"] is True

    r2 = client.post(
        "/api/publish/inspect-meta-token",
        json={"access_token": "SHORT_TOK", "app_id": "111", "app_secret": "SEC"},
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["is_permanent"] is False
    assert "pages_manage_posts" in d2["missing_scopes"]
    assert "instagram_content_publish" in d2["missing_scopes"]
    assert len(d2["recommendations"]) >= 2







