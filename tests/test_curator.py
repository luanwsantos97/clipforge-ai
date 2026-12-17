from backend.core.curator import curate_moments


def test_curate_moments_parses_and_deduplicates():
    words = [
        {"word": f"palavra{i}{'.' if i % 6 == 5 else ''}", "start": i * 0.6, "end": i * 0.6 + 0.5}
        for i in range(120)
    ]

    def fake_llm(prompt, system_prompt, ai_cfg):
        return {
            "clips": [
                {
                    "start": 4.0,
                    "end": 22.0,
                    "title": "Momento Principal",
                    "hook": "Olha isso",
                    "reason": "Alta retenção",
                    "key_quote": "palavra10",
                    "score": 92,
                },
                {
                    "start": 6.0,
                    "end": 23.0,
                    "title": "Momento Sobreposto",
                    "hook": "Duplicado",
                    "reason": "Sobreposição",
                    "score": 70,
                },
                {
                    "start": 40.0,
                    "end": 60.0,
                    "title": "Segundo Momento",
                    "hook": "Dica prática",
                    "reason": "Muito útil",
                    "score": 85,
                },
            ]
        }

    result = curate_moments(
        words=words,
        duration=75.0,
        ai_cfg={"provider": "ollama"},
        preset="podcast",
        max_clips=5,
        min_duration=12.0,
        max_duration=30.0,
        llm_fn=fake_llm,
    )
    assert len(result) == 2
    assert result[0]["title"] == "Momento Principal"
    assert result[1]["title"] == "Segundo Momento"
