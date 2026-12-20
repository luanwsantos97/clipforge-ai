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
