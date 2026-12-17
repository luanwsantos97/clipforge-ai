import subprocess
from pathlib import Path

from backend.core.auto_crop import apply_manual_trim, detect_active_video_box
from backend.core.config import find_ffmpeg
from backend.core.viral_radar import NICHES, _niche_hashtags, _title_matches_language


def test_auto_crop_removes_static_white_card_header(tmp_path: Path):
    """Simula um vídeo 9:16 com card branco estático no topo (0..35%) e margens brancas,
    com vídeo em movimento apenas em x=10%..90%, y=35%..88% — exatamente como o print do usuário."""
    ffmpeg = find_ffmpeg()
    assert ffmpeg is not None

    sample = tmp_path / "card_inside_video.mp4"
    # Fundo branco 540x960 + texto/bloco estático escuro no topo simulando avatar/@handle + testsrc em movimento no meio
    filter_complex = (
        "color=c=white:s=540x960:d=3[bg];"
        "color=c=0x111111:s=80x80:d=3[avatar];"
        "testsrc=duration=3:size=432x510:rate=20[vid];"
        "[bg][avatar]overlay=54:90[step1];"
        "[step1][vid]overlay=54:336[out]"
    )
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-filter_complex",
            filter_complex,
            "-map",
            "[out]",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            str(sample),
        ],
        check=True,
    )

    box = detect_active_video_box(sample, duration=3.0)
    assert box is not None
    # Deve recortar o cabeçalho estático do topo (y ~ 0.35) e as margens laterais (x ~ 0.10, w ~ 0.80)
    assert 0.30 <= box["y"] <= 0.40
    assert 0.06 <= box["x"] <= 0.16
    assert 0.72 <= box["w"] <= 0.86
    assert 0.46 <= box["h"] <= 0.60


def test_manual_trim_combines_cleanly():
    trimmed = apply_manual_trim({"x": 0.1, "y": 0.3, "w": 0.8, "h": 0.6}, trim_top_pct=10, trim_bottom_pct=10)
    assert trimmed is not None
    assert trimmed["y"] > 0.3
    assert trimmed["h"] < 0.6


def test_radar_language_hashtags_and_filter():
    en_tags = _niche_hashtags(NICHES["memes"], "en")
    pt_tags = _niche_hashtags(NICHES["memes"], "pt")
    assert en_tags != pt_tags
    assert "funnyshorts" in en_tags
    assert _title_matches_language("Funny meme compilation #shorts", "en") is True
    assert _title_matches_language("สมัยน้ำมันเย็นจังวะ #memes", "pt") is False
