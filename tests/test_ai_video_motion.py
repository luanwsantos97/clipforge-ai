"""Testes do Motor Híbrido de Vídeo Real IA (Colab GPU / HF ZeroGPU) + Motor 3D Depth Parallax local."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from backend.api.main import app
from backend.core import ai_video_motion
from backend.core.ai_video_studio import _render_transparent_chapter_badge
from backend.core.config import find_ffmpeg
from backend.core.media_intake import probe_video


def _make_sample_scene_png(path: Path) -> Path:
    im = Image.new("RGB", (720, 1280), (18, 84, 145))
    draw = ImageDraw.Draw(im)
    # Céu + mar turquesa + areia + sujeito central para exercitar o Depth Map
    draw.rectangle([0, 480, 720, 900], fill=(22, 175, 195))
    draw.rectangle([0, 900, 720, 1280], fill=(225, 195, 140))
    draw.ellipse([240, 560, 480, 980], fill=(45, 35, 30), outline=(255, 220, 150), width=6)
    im.save(path, format="PNG")
    return path


def test_real_3d_parallax_render_all_atmospheres_and_badge(tmp_path: Path):
    ffmpeg = find_ffmpeg()
    assert ffmpeg, "FFmpeg precisa estar instalado"

    src_png = _make_sample_scene_png(tmp_path / "scene.png")
    badge_png = _render_transparent_chapter_badge("PARTE 1", tmp_path / "badge.png")
    assert badge_png.exists()

    for idx, (motion, style, genre) in enumerate(
        [
            ("zoom_in", "paradise_4k", "viagens"),
            ("pan_right", "vhs_90s", "nostalgia_retro"),
            ("zoom_out", "dark_suspense", "suspense"),
            ("pan_left", "cinematic", "novela"),
        ]
    ):
        out_mp4 = tmp_path / f"parallax_{idx}.mp4"
        ai_video_motion.render_3d_parallax_clip(
            image_png=src_png,
            duration_sec=1.5,
            motion=motion,
            out_mp4=out_mp4,
            ffmpeg=ffmpeg,
            visual_style=style,
            genre=genre,
            seed=100 + idx,
            badge_overlay_png=badge_png if idx == 0 else None,
        )
        assert out_mp4.exists()
        assert out_mp4.stat().st_size > 20_000
        info = probe_video(out_mp4)
        assert info["width"] == 1080
        assert info["height"] == 1920
        assert info["duration"] >= 1.2


def test_free_cloud_video_cascade_colab_then_hf_fallback(tmp_path: Path, monkeypatch):
    src_png = _make_sample_scene_png(tmp_path / "frame.png")
    out_mp4 = tmp_path / "out.mp4"

    # 1) Colab configurado e respondendo -> usa Colab primeiro!
    def fake_colab_ok(prompt, image_path, colab_url, out_mp4, duration_sec=5.0, seed=42):
        out_mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"0" * 30_000)
        return True, ""

    monkeypatch.setattr(ai_video_motion, "try_colab_video_api", fake_colab_ok)
    ok, eng, err = ai_video_motion.try_free_cloud_video_cascade(
        prompt="Maldives aerial sunset",
        image_path=src_png,
        ai_cfg={"colab_video_url": "https://demo.trycloudflare.com"},
        out_mp4=out_mp4,
    )
    assert ok is True
    assert eng == "colab_wan_ltx"
    assert err == ""

    # 2) Colab offline -> cai para Hugging Face ZeroGPU
    monkeypatch.setattr(ai_video_motion, "try_colab_video_api", lambda *a, **k: (False, "Colab offline"))

    def fake_hf_ok(prompt, image_path, hf_token, out_mp4, space_override=""):
        out_mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"1" * 30_000)
        return True, ""

    monkeypatch.setattr(ai_video_motion, "try_hf_zerogpu_video", fake_hf_ok)
    ok2, eng2, _ = ai_video_motion.try_free_cloud_video_cascade(
        prompt="Maldives aerial sunset",
        image_path=src_png,
        ai_cfg={"colab_video_url": "https://offline.trycloudflare.com", "hf_api_key": "hf_test"},
        out_mp4=out_mp4,
    )
    assert ok2 is True
    assert eng2 == "hf_zerogpu_video"


def test_colab_notebook_download_endpoint():
    client = TestClient(app)
    r = client.get("/api/ai-series/colab-notebook")
    assert r.status_code == 200
    assert "LTXImageToVideoPipeline" in r.text
    assert "trycloudflare.com" in r.text


def test_phai_m1_prompt_api_polling_and_native_audio_render(tmp_path: Path, monkeypatch):
    import subprocess
    import backend.core.ai_video_studio as avs

    # 1) Prompt formatter remove negativas proibidas e preserva fala PT-BR quando solicitado
    p_clean = ai_video_motion.build_phai_m1_prompt(
        scene_prompt="A young man beside a blue payphone in Brazil, strictly no text, no subtitles, no watermark",
        narration="Bizarro pensar que eu vivi na época do orelhão.",
        character_bible="Lucas, 19yo Brazilian",
        visual_style="retro_vlog_golden",
        include_dialogue=True,
        language="pt",
    )
    assert "no text" not in p_clean.lower()
    assert "no subtitles" not in p_clean.lower()
    assert "no watermark" not in p_clean.lower()
    assert "Bizarro pensar que eu vivi na época do orelhão." in p_clean

    # 2) Sem chave API retorna erro claro com link myrikko.ai
    ok_empty, err_empty = ai_video_motion.try_phai_m1_video_api(
        prompt=p_clean,
        api_key="",
        out_mp4=tmp_path / "none.mp4",
    )
    assert ok_empty is False
    assert "myrikko.ai" in err_empty

    # 3) Fluxo completo POST task (com first_frame data URI) -> GET poll (queued -> succeeded) -> GET video_url
    ffmpeg = find_ffmpeg()
    assert ffmpeg
    sample_mp4 = tmp_path / "phai_sample.mp4"
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=0x114477:s=704x1280:r=24:d=5.0",
            "-f", "lavfi", "-i", "sine=frequency=520:sample_rate=44100:duration=5.0",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest",
            str(sample_mp4),
        ],
        check=True,
        capture_output=True,
    )
    sample_bytes = sample_mp4.read_bytes()
    assert len(sample_bytes) > 10_000

    captured_post: dict = {}
    poll_state = {"calls": 0}

    class FakeResp:
        def __init__(self, status_code=200, json_data=None, content=b""):
            self.status_code = status_code
            self._json = json_data
            self.content = content or (b"{}" if json_data is not None else b"")
            self.text = str(json_data) if json_data is not None else ""

        def json(self):
            return self._json

    def fake_post(url, headers=None, json=None, timeout=None, follow_redirects=True):
        captured_post["url"] = url
        captured_post["headers"] = headers
        captured_post["json"] = json
        return FakeResp(200, {"id": "task_phai_001", "status": "queued"})

    def fake_get(url, headers=None, timeout=None, follow_redirects=True):
        if url.endswith("/task_phai_001"):
            poll_state["calls"] += 1
            if poll_state["calls"] == 1:
                return FakeResp(200, {"id": "task_phai_001", "status": "running", "metadata": {"stage": "stage_1"}})
            return FakeResp(
                200,
                {
                    "id": "task_phai_001",
                    "status": "succeeded",
                    "content": {"video_url": "https://cdn.myrikko.ai/out/task_phai_001.mp4"},
                },
            )
        if url == "https://cdn.myrikko.ai/out/task_phai_001.mp4":
            return FakeResp(200, content=sample_bytes)
        raise AssertionError(f"URL inesperada: {url}")

    monkeypatch.setattr(ai_video_motion.httpx, "post", fake_post)
    monkeypatch.setattr(ai_video_motion.httpx, "get", fake_get)

    src_png = _make_sample_scene_png(tmp_path / "first_frame.png")
    out_phai = tmp_path / "phai_out.mp4"
    ok_ph, err_ph = ai_video_motion.try_phai_m1_video_api(
        prompt=p_clean,
        api_key="rk_test_key",
        out_mp4=out_phai,
        duration_sec=8,
        resolution="720p",
        ratio="9:16",
        seed=777,
        first_frame_path=src_png,
        poll_interval_sec=0.01,
    )
    assert ok_ph is True, err_ph
    assert out_phai.exists()
    assert captured_post["url"] == "https://myrikko.ai/api/v3/contents/generations/tasks"
    assert captured_post["headers"]["Authorization"] == "Bearer rk_test_key"
    assert captured_post["json"]["model"] == "phai-m1"
    assert captured_post["json"]["ratio"] == "9:16"
    assert captured_post["json"]["duration"] == 8
    assert captured_post["json"]["content"][1]["role"] == "first_frame"
    assert captured_post["json"]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,")

    # 4) Cascata gratuita usa Phai-M1 quando phai_api_key está configurada
    out_casc = tmp_path / "casc_out.mp4"
    poll_state["calls"] = 0
    ok_c, eng_c, _ = ai_video_motion.try_free_cloud_video_cascade(
        prompt="Golden sunset beach waves",
        image_path=src_png,
        ai_cfg={"phai_api_key": "rk_test_key", "phai_resolution": "720p"},
        out_mp4=out_casc,
    )
    assert ok_c is True
    assert eng_c == "phai_m1"

    # 5) Render completo em render_series_chapter(image_engine='phai_m1', use_clip_audio=True) preserva áudio nativo!
    series = avs.generate_series_script(
        premise="Café coado na casa da avó ao amanhecer no interior do Brasil",
        genre="nostalgia_retro",
        num_chapters=1,
        target_duration=8,
        visual_style="retro_vlog_golden",
        script_format="single_shot",
        scenes_per_chapter=1,
        ai_cfg={},
        llm_fn=lambda *a: None,
    )
    clip_id = None
    try:
        monkeypatch.setattr(
            avs,
            "load_settings",
            lambda: {
                "ai": {"phai_api_key": "rk_test_key", "phai_base_url": "https://myrikko.ai/api/v3", "phai_resolution": "720p"},
                "radar": {},
                "studio": {},
            },
        )
        monkeypatch.setattr(
            avs,
            "synthesize_narration",
            lambda *a, **k: (_ for _ in ()).throw(AssertionError("TTS não deve rodar quando Phai-M1 gera áudio nativo!")),
        )
        poll_state["calls"] = 0
        rec = avs.render_series_chapter(
            series=series,
            chapter_number=1,
            image_engine="phai_m1",
            bg_music_filename=None,
            burn_subtitles=False,
            show_chapter_badge=False,
            use_clip_audio=True,
            transition_mode="hard_cut",
        )
        clip_id = rec["id"]
        assert "phai_m1_audio" in rec["used_engines"]
        final_mp4 = avs.CLIPS_DIR / f"{clip_id}.mp4"
        assert final_mp4.exists()
        assert avs._probe_has_audio(final_mp4) is True
        meta = probe_video(final_mp4)
        assert meta["width"] == 1080
        assert meta["height"] == 1920
        assert meta["duration"] >= 4.5
    finally:
        if clip_id:
            TestClient(app).delete(f"/api/clips/{clip_id}")
        avs.delete_series_project(series["id"])

