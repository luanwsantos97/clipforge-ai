import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.composer import render_clip, rerender_clip_subtitles
from backend.core.config import CLIPS_DIR, CACHE_DIR, find_ffmpeg
from backend.core.media_intake import probe_video

client = TestClient(app)


def test_health_and_settings_endpoints():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    s = client.get("/api/settings")
    assert s.status_code == 200
    data = s.json()
    assert "ai" in data and "studio" in data and "transcription" in data

    env = client.get("/api/environment")
    assert env.status_code == 200
    assert "ffmpeg" in env.json()


def test_real_ffmpeg_render_and_subtitle_rerender(tmp_path: Path):
    ffmpeg = find_ffmpeg()
    assert ffmpeg is not None, "FFmpeg deve estar instalado para o teste de renderização."

    # Gera vídeo sintético 1280x720 com áudio senoidal de 4 segundos
    src_video = tmp_path / "sample.mp4"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=duration=4:size=1280x720:rate=30",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=4",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(src_video),
        ],
        check=True,
    )

    clip_id = "test_e2e_clip_916"
    segments = [
        {
            "id": 1,
            "start": 0.2,
            "end": 1.8,
            "text": "Teste de legenda animada",
            "words": [
                {"word": "Teste", "start": 0.2, "end": 0.6},
                {"word": "de", "start": 0.65, "end": 0.85},
                {"word": "legenda", "start": 0.9, "end": 1.3},
                {"word": "animada", "start": 1.35, "end": 1.8},
            ],
        }
    ]
    studio_cfg = {
        "layout": "blur",
        "subtitle_enabled": True,
        "subtitle_style": "highlight",
        "subtitle_font_size": 18,
        "subtitle_color": "#FFFFFF",
        "highlight_color": "#FACC15",
        "subtitle_position": "bottom",
    }

    try:
        record = render_clip(
            source_video=src_video,
            clip_id=clip_id,
            start=0.0,
            end=3.0,
            segments=segments,
            studio_cfg=studio_cfg,
            brand_cfg={"enabled": False},
            metadata={"title": "Teste E2E", "score": 95},
        )
        out_mp4 = CLIPS_DIR / f"{clip_id}.mp4"
        assert out_mp4.exists()
        meta = probe_video(out_mp4)
        assert meta["width"] == 1080
        assert meta["height"] == 1920
        assert record["encoder"] is not None

        # Testa re-renderização de legendas editadas a partir da base
        updated = rerender_clip_subtitles(
            clip_id=clip_id,
            updated_segments=[{"id": 1, "start": 0.2, "end": 2.0, "text": "Legenda revisada!"}],
        )
        assert updated["segments"][0]["text"] == "Legenda revisada!"
        assert out_mp4.exists()

        # Testa reprocessamento completo do card (texto, tamanho da fonte e centralização) via API
        resp = client.put(
            f"/api/clips/{clip_id}/reprocess",
            json={
                "header_text": "Receita incrível testada!",
                "text_align": "center",
                "font_size": 60,
                "apply_page_template": True,
                "subtitle_enabled": False,
            },
        )
        assert resp.status_code == 200, resp.text
        reproc = resp.json()["clip"]
        assert reproc["page_template"]["header_text"] == "Receita incrível testada!"
        assert reproc["page_template"]["text_align"] == "center"
        assert reproc["page_template"]["font_size"] == 60
        assert out_mp4.exists()
        meta2 = probe_video(out_mp4)
        assert meta2["width"] == 1080
        assert meta2["height"] == 1920

        # Testa Editor de Vídeo do Estúdio: corte temporal + velocidade + filtro + espelhamento + salvar como cópia
        ed_resp = client.post(
            f"/api/clips/{clip_id}/studio-edit",
            json={
                "trim_start": 0.5,
                "trim_end": 2.5,
                "speed": 1.25,
                "color_preset": "vivid",
                "flip_horizontal": True,
                "volume": 0.9,
                "fade_in": 0.3,
                "fade_out": 0.3,
                "apply_page_template": True,
                "header_text": "Versão Editada no Estúdio!",
                "save_as_copy": True,
            },
        )
        assert ed_resp.status_code == 200, ed_resp.text
        edited = ed_resp.json()["clip"]
        copy_id = edited["id"]
        assert copy_id != clip_id
        copy_mp4 = CLIPS_DIR / f"{copy_id}.mp4"
        assert copy_mp4.exists()
        copy_meta = probe_video(copy_mp4)
        assert copy_meta["width"] == 1080
        assert copy_meta["height"] == 1920
        assert edited["duration"] < 2.0  # 2.0s / 1.25 = 1.6s
        client.delete(f"/api/clips/{copy_id}")
        assert not copy_mp4.exists()

        # Testa endpoints de Voz IA + upload de trilha de fundo + mixagem substituindo áudio original
        v_resp = client.get("/api/clips/studio/tts-voices")
        assert v_resp.status_code == 200 and len(v_resp.json()["voices"]) >= 3

        bgm_wav = tmp_path / "bgm_livre.wav"
        subprocess.run(
            [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=220:duration=2", str(bgm_wav)],
            check=True,
        )
        up_resp = client.post(
            "/api/clips/studio/audio-tracks",
            files={"file": ("bgm_livre.wav", bgm_wav.read_bytes(), "audio/wav")},
        )
        assert up_resp.status_code == 200
        fname = up_resp.json()["filename"]
        try:
            ed_bgm = client.post(
                f"/api/clips/{clip_id}/studio-edit",
                json={
                    "trim_start": 0.0,
                    "trim_end": 2.0,
                    "bg_music_filename": fname,
                    "bg_music_volume": 0.5,
                    "replace_original_audio": True,
                    "save_as_copy": False,
                },
            )
            assert ed_bgm.status_code == 200, ed_bgm.text
            assert ed_bgm.json()["clip"]["studio_edits"]["bg_music_filename"] == fname
        finally:
            client.delete(f"/api/clips/studio/audio-tracks/{fname}")
    finally:
        # Limpeza do corte de teste
        client.delete(f"/api/clips/{clip_id}")
        assert not (CLIPS_DIR / f"{clip_id}.mp4").exists()
        assert not (CACHE_DIR / "review" / clip_id).exists()


def test_post_download_transcribe_and_auto_subtitles_in_reprocess_and_studio(monkeypatch, tmp_path: Path):
    import backend.core.composer as comp

    ffmpeg = find_ffmpeg()
    assert ffmpeg is not None
    src_video = tmp_path / "no_subs_clip.mp4"
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc=duration=3:size=720x1280:rate=30",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", str(src_video),
        ],
        check=True,
    )

    clip_id = "test_post_dl_subs"
    fake_segs = [
        {
            "id": 1,
            "start": 0.2,
            "end": 2.2,
            "text": "Legenda gerada depois de baixar!",
            "words": [
                {"word": "Legenda", "start": 0.2, "end": 0.7},
                {"word": "gerada", "start": 0.75, "end": 1.2},
                {"word": "depois!", "start": 1.25, "end": 2.2},
            ],
        }
    ]
    calls = []

    def fake_transcribe(vpath, language_hint=None, on_log=None, **kwargs):
        calls.append((str(vpath), language_hint))
        return fake_segs

    monkeypatch.setattr(comp, "_transcribe_video_to_segments", fake_transcribe)

    try:
        # 1. Simula vídeo baixado/adaptado SEM legendas (segments=[])
        render_clip(
            source_video=src_video,
            clip_id=clip_id,
            start=0.0,
            end=2.5,
            segments=[],
            studio_cfg={"layout": "blur", "subtitle_enabled": False},
            brand_cfg={"enabled": False},
            metadata={"title": "Vídeo Baixado Sem Legenda", "mode": "full_video"},
        )

        # 2. Testa POST /api/clips/{id}/transcribe (ler áudio e preencher falas)
        r_tr = client.post(f"/api/clips/{clip_id}/transcribe", json={"language": "pt", "burn_subtitles": False})
        assert r_tr.status_code == 200, r_tr.text
        assert r_tr.json()["count"] == 1
        assert r_tr.json()["segments"][0]["text"] == "Legenda gerada depois de baixar!"
        assert len(calls) == 1

        # 3. Limpa segments e testa reprocessamento com subtitle_enabled=True -> deve auto-transcrever!
        import json
        meta_p = CLIPS_DIR / f"{clip_id}.json"
        rec = json.loads(meta_p.read_text(encoding="utf-8"))
        rec["segments"] = []
        rec["orig_segments"] = []
        meta_p.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")

        r_rep = client.put(
            f"/api/clips/{clip_id}/reprocess",
            json={"subtitle_enabled": True, "segments": [], "apply_page_template": False},
        )
        assert r_rep.status_code == 200, r_rep.text
        assert len(r_rep.json()["clip"]["segments"]) == 1
        assert r_rep.json()["clip"]["studio"]["subtitle_enabled"] is True
        assert len(calls) == 2

        # 4. Limpa segments de novo e testa Estúdio Visual com subtitle_enabled=True -> deve auto-transcrever!
        rec = json.loads(meta_p.read_text(encoding="utf-8"))
        rec["segments"] = []
        rec["orig_segments"] = []
        meta_p.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")

        r_st = client.post(
            f"/api/clips/{clip_id}/studio-edit",
            json={"trim_start": 0.0, "trim_end": 2.0, "subtitle_enabled": True, "apply_page_template": False},
        )
        assert r_st.status_code == 200, r_st.text
        assert len(r_st.json()["clip"]["segments"]) == 1
        assert r_st.json()["clip"]["studio"]["subtitle_enabled"] is True
        assert len(calls) == 3
    finally:
        client.delete(f"/api/clips/{clip_id}")


def test_system_restart_and_shutdown_endpoints(monkeypatch):
    import backend.api.main as m

    triggered = []
    monkeypatch.setattr(m, "_schedule_process_exit", lambda restart=False: triggered.append(restart))

    r_res = client.post("/api/system/restart")
    assert r_res.status_code == 200
    assert r_res.json()["status"] == "restarting"

    r_shut = client.post("/api/system/shutdown")
    assert r_shut.status_code == 200
    assert r_shut.json()["status"] == "shutting_down"

    assert triggered == [True, False]


def test_direct_video_downloader_to_library(monkeypatch, tmp_path: Path):
    import backend.core.video_downloader as vd
    import yt_dlp

    assert vd.detect_download_platform("https://www.tiktok.com/@user/video/123") == "tiktok"
    assert vd.detect_download_platform("https://www.instagram.com/reel/abc/") == "instagram"
    assert vd.detect_download_platform("https://fb.watch/xyz/") == "facebook"
    assert vd.detect_download_platform("https://www.youtube.com/shorts/abc") == "youtube"

    ffmpeg = find_ffmpeg()
    assert ffmpeg is not None

    # Simula yt_dlp baixando um vídeo vertical MP4 real via FFmpeg
    class FakeYDL:
        def __init__(self, opts):
            self.outtmpl = opts["outtmpl"]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def extract_info(self, url, download=True):
            out_file = Path(self.outtmpl.replace("%(ext)s", "mp4"))
            out_file.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [
                    ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "testsrc=duration=2:size=720x1280:rate=25",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", str(out_file),
                ],
                check=True,
            )
            return {"title": "Reel Incrível TikTok", "uploader": "@criador_top"}

    monkeypatch.setattr(yt_dlp, "YoutubeDL", FakeYDL)

    rec = vd.download_video_to_library(
        url="https://www.tiktok.com/@criador_top/video/999",
        quality="best",
        strip_metadata=True,
        mute_audio=False,
    )
    clip_id = rec["id"]
    try:
        assert rec["mode"] == "downloaded"
        assert rec["platform"] == "tiktok"
        assert rec["orientation"] == "9:16"
        assert rec["title"] == "Reel Incrível TikTok"
        assert (CLIPS_DIR / f"{clip_id}.mp4").exists()
        assert (CLIPS_DIR / f"{clip_id}.jpg").exists()
        assert (CACHE_DIR / "review" / clip_id / "base.mp4").exists()

        # Deve aparecer na listagem da Biblioteca (/api/clips)
        r_list = client.get("/api/clips")
        assert r_list.status_code == 200
        assert any(c["id"] == clip_id and c["mode"] == "downloaded" for c in r_list.json()["clips"])

        # Valida rotas REST /api/downloader/status e /api/downloader/clear
        assert client.get("/api/downloader/status").status_code == 200
        assert client.post("/api/downloader/clear").status_code == 200
    finally:
        client.delete(f"/api/clips/{clip_id}")

    # Regressão: apply_page_template=True com título vazio (gera headline viral sem erro dict.strip!)
    rec_tpl = vd.download_video_to_library(
        url="https://www.youtube.com/shorts/abc999",
        title="",
        quality="720p",
        apply_page_template=True,
    )
    clip_tpl_id = rec_tpl["id"]
    try:
        assert rec_tpl["mode"] == "downloaded"
        assert rec_tpl["orientation"] == "9:16"
        assert (CLIPS_DIR / f"{clip_tpl_id}.mp4").exists()
        assert (CLIPS_DIR / f"{clip_tpl_id}.jpg").exists()
    finally:
        client.delete(f"/api/clips/{clip_tpl_id}")


def test_cookies_auth_upload_status_and_ydl_opts(monkeypatch, tmp_path: Path):
    import backend.api.routes_settings as rs
    import backend.core.config as cfg

    fake_cookies = tmp_path / "yt_cookies.txt"
    monkeypatch.setattr(cfg, "COOKIES_FILE", fake_cookies)
    monkeypatch.setattr(rs, "COOKIES_FILE", fake_cookies)

    r0 = client.get("/api/settings/cookies-status")
    assert r0.status_code == 200
    assert r0.json()["has_file"] is False

    # Rejeita arquivo que não é Netscape cookies
    r_bad = client.post("/api/settings/cookies-upload", files={"file": ("bad.txt", b"hello world without tabs or header", "text/plain")})
    assert r_bad.status_code == 400

    # Aceita arquivo Netscape válido
    sample = b"# Netscape HTTP Cookie File\n.youtube.com\tTRUE\t/\tTRUE\t2000000000\tSID\tfake_sid\n"
    r_ok = client.post("/api/settings/cookies-upload", files={"file": ("cookies.txt", sample, "text/plain")})
    assert r_ok.status_code == 200
    assert r_ok.json()["has_file"] is True

    opts: dict = {}
    cfg.apply_ytdlp_auth_options(opts)
    assert opts.get("cookiefile") == str(fake_cookies)

    # Remove arquivo
    r_del = client.delete("/api/settings/cookies-file")
    assert r_del.status_code == 200
    assert r_del.json()["has_file"] is False




