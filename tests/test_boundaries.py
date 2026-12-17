from backend.core.boundaries import refine_clip_bounds


def _make_sentence(text: str, start: float, step: float = 0.45):
    words = []
    t = start
    for tok in text.split():
        words.append({"word": tok, "start": round(t, 2), "end": round(t + step - 0.05, 2)})
        t += step
    return words


def test_refine_snaps_to_sentence_boundaries():
    words = (
        _make_sentence("Primeira frase introdutória.", 0.0)
        + _make_sentence("Segunda frase que começa o grande momento do corte.", 3.5)
        + _make_sentence("Terceira frase continuando a história com detalhes interessantes.", 9.0)
        + _make_sentence("Quarta frase fechando tudo com chave de ouro!", 15.0)
        + _make_sentence("Quinta frase já fora do assunto.", 22.0)
    )
    # Sugestão crua no meio da segunda frase até o meio da quarta
    refined = refine_clip_bounds(words, start=5.0, end=17.0, min_duration=10.0, max_duration=30.0)
    assert refined is not None
    new_start, new_end = refined
    # Deve recuar para perto do início da segunda frase (3.5s) e ir até o fim da quarta (~19s)
    assert 3.0 <= new_start <= 3.6
    assert 18.5 <= new_end <= 20.5


def test_refine_respects_max_duration():
    words = _make_sentence(" ".join(f"palavra{i}." for i in range(60)), 0.0, step=0.5)
    refined = refine_clip_bounds(words, start=0.0, end=29.0, min_duration=8.0, max_duration=15.0)
    assert refined is not None
    new_start, new_end = refined
    assert new_end - new_start <= 16.0
