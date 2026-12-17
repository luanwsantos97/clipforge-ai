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
