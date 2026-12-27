from backend.core.subtitles import build_review_segments, estimate_word_timings, generate_ass, group_words


def test_group_words_splits_on_punctuation_and_limit():
    words = [
        {"word": "Olha", "start": 0.0, "end": 0.3},
        {"word": "só", "start": 0.31, "end": 0.5},
        {"word": "isso!", "start": 0.51, "end": 0.9},
        {"word": "Agora", "start": 1.0, "end": 1.3},
        {"word": "vai", "start": 1.35, "end": 1.6},
        {"word": "ficar", "start": 1.65, "end": 1.9},
        {"word": "muito", "start": 1.95, "end": 2.2},
        {"word": "melhor", "start": 2.25, "end": 2.5},
        {"word": "ainda", "start": 2.55, "end": 2.8},
    ]
    groups = group_words(words)
    assert len(groups) == 3
    assert [w["word"] for w in groups[0]] == ["Olha", "só", "isso!"]


def test_generate_ass_styles():
    words = [
        {"word": "Teste", "start": 10.0, "end": 10.4},
        {"word": "de", "start": 10.45, "end": 10.6},
        {"word": "legenda!", "start": 10.65, "end": 11.2},
    ]
    segments = build_review_segments(words, clip_start=10.0)
    assert len(segments) == 1

    ass_hi = generate_ass(segments, style="highlight")
    assert r"\fscx122\fscy122" in ass_hi
    assert "TESTE" in ass_hi

    ass_cl = generate_ass(segments, style="classic")
    assert "Dialogue: 0," in ass_cl
    assert r"\fscx122" not in ass_cl

    ass_min = generate_ass(segments, style="minimal")
    assert "Segoe UI" in ass_min
    assert "Teste de legenda!" in ass_min


def test_estimate_word_timings_on_edited_text():
    seg = {"start": 1.0, "end": 3.0, "text": "Texto totalmente editado"}
    est = estimate_word_timings(seg)
    assert len(est) == 3
    assert est[0]["start"] == 1.0
    assert est[-1]["end"] == 3.0


def test_original_and_vertical_layouts_never_crop_or_resize_on_reprocess(tmp_path):
    import subprocess
    from backend.core.composer import _build_filter_complex, _render_from_base
    from backend.core.config import find_ffmpeg
    from backend.core.media_intake import probe_video

    # 1. layout="original" (vídeo baixado): ZERO crop e ZERO scale forçado 1080x1920
    fc_orig, _ = _build_filter_complex(
        studio_cfg={"layout": "original", "subtitle_enabled": False},
        brand_cfg={"enabled": False},
        ass_path=None,
        has_logo=False,
        template_box=None,
        source_crop_box=None,
        base_width=720,
        base_height=1280,
    )
    assert "crop=" not in fc_orig
    assert "1080:1920" not in fc_orig

    # 2. layout="full" em vídeo já vertical (1080x1920): nunca aplica content_crop 16:9 (0.56)
    fc_vert, _ = _build_filter_complex(
        studio_cfg={"layout": "full", "content_crop": {"x": 0.22, "y": 0.0, "w": 0.56, "h": 1.0}, "subtitle_enabled": False},
        brand_cfg={"enabled": False},
        ass_path=None,
        has_logo=False,
        template_box=None,
        source_crop_box=None,
        base_width=1080,
        base_height=1920,
    )
    assert "crop=" not in fc_vert

    # 3. layout="full" em vídeo horizontal 16:9 continua aplicando content_crop normalmente
    fc_land, _ = _build_filter_complex(
        studio_cfg={"layout": "full", "content_crop": {"x": 0.22, "y": 0.0, "w": 0.56, "h": 1.0}, "subtitle_enabled": False},
        brand_cfg={"enabled": False},
        ass_path=None,
        has_logo=False,
        template_box=None,
        source_crop_box=None,
        base_width=1920,
        base_height=1080,
    )
    assert "crop=iw*0.5600" in fc_land

    # 4. PlayRes proporcional em generate_ass para 9:16, 16:9 e 1:1
    segs = [{"id": 1, "start": 0.1, "end": 0.9, "text": "Olá mundo"}]
    ass_9_16 = generate_ass(segs, video_width=1080, video_height=1920)
    assert "PlayResX: 384" in ass_9_16 and "PlayResY: 682" in ass_9_16
    ass_16_9 = generate_ass(segs, video_width=1920, video_height=1080)
    assert "PlayResX: 682" in ass_16_9 and "PlayResY: 384" in ass_16_9
    ass_1_1 = generate_ass(segs, video_width=1080, video_height=1080)
    assert "PlayResX: 682" in ass_1_1 and "PlayResY: 682" in ass_1_1

    # 5. Render real com FFmpeg preservando resolução original exata (720x1280 e 640x360) com legendas
    ffmpeg = find_ffmpeg()
    assert ffmpeg is not None
    for w, h in ((720, 1280), (640, 360)):
        base = tmp_path / f"base_{w}x{h}.mp4"
        out = tmp_path / f"out_{w}x{h}.mp4"
        thumb = tmp_path / f"thumb_{w}x{h}.jpg"
        subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", f"testsrc=duration=1.2:size={w}x{h}:rate=25",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=1.2",
                "-t", "1.2", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", str(base),
            ],
            check=True,
        )
        _render_from_base(
            base_video=base,
            out_video=out,
            thumb_path=thumb,
            segments=segs,
            studio_cfg={"layout": "original", "subtitle_enabled": True, "subtitle_style": "highlight"},
            brand_cfg={"enabled": False},
            work_dir=tmp_path,
            page_template=None,
            source_crop_box=None,
        )
        meta = probe_video(out)
        assert meta["width"] == w
        assert meta["height"] == h

    # 6. Vídeo com faixa de áudio completamente silenciosa (anullsrc) nunca pode quebrar o loudnorm/AAC
    silent_base = tmp_path / "silent.mp4"
    silent_out = tmp_path / "silent_out.mp4"
    silent_thumb = tmp_path / "silent_thumb.jpg"
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc=duration=1.0:size=480x854:rate=25",
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-t", "1.0", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", str(silent_base),
        ],
        check=True,
    )
    _render_from_base(
        base_video=silent_base,
        out_video=silent_out,
        thumb_path=silent_thumb,
        segments=segs,
        studio_cfg={"layout": "original", "subtitle_enabled": True},
        brand_cfg={"enabled": False},
        work_dir=tmp_path,
        page_template=None,
        source_crop_box=None,
    )
    assert silent_out.exists()
    smeta = probe_video(silent_out)
    assert smeta["width"] == 480 and smeta["height"] == 854

