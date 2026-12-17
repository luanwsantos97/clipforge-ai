from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.viral_radar import NICHES, compute_viral_score, suggest_niche_queries_ai

client = TestClient(app)


def test_radar_niches_endpoint():
    r = client.get("/api/radar/niches")
    assert r.status_code == 200
    niches = r.json()["niches"]
    ids = {n["id"] for n in niches}
    assert {"memes", "receitas", "tecnologia", "motivacional", "anime", "religiao", "filmes", "series"}.issubset(ids)
    assert len(niches) == len(NICHES)


def test_viral_score_prefers_high_views_and_short_duration():
    short_viral = compute_viral_score(views=500_000, duration=35)
    low_long = compute_viral_score(views=100, duration=600)
    assert short_viral > low_long
    assert 10 <= short_viral <= 99


def test_suggest_niche_queries_ai_with_mock():
    qs = suggest_niche_queries_ai(
        "receitas",
        {},
        llm_fn=lambda p, s, c: {"queries": ["receita airfryer 3 minutos shorts", "sobremesa fácil shorts"]},
    )
    assert len(qs) == 2
    assert "receita airfryer 3 minutos shorts" in qs


def test_radar_variation_and_exclude_ids(monkeypatch):
    import backend.core.viral_radar as vr

    def fake_yt(niche, query="", limit=40, max_duration=90, language="pt", period="week", page=1):
        return [
            {"id": f"yt_{i}", "platform": "youtube", "title": f"Vid {i}", "url": f"https://yt/{i}", "views": 1000 * (20 - i), "viral_score": 90 - i}
            for i in range(1, 16)
        ]

    monkeypatch.setattr(vr, "search_youtube_shorts", fake_yt)
    monkeypatch.setattr(vr, "search_dailymotion_videos", lambda *a, **kw: [])
    monkeypatch.setattr(vr, "fetch_monitored_profiles", lambda *a, **kw: ([], []))

    res1 = vr.search_viral_videos(niche="receitas", source="youtube", limit=5, page=1, exclude_ids=[])
    first_ids = [x["id"] for x in res1["items"]]
    assert len(first_ids) == 5

    res2 = vr.search_viral_videos(niche="receitas", source="youtube", limit=5, page=2, exclude_ids=first_ids)
    second_ids = [x["id"] for x in res2["items"]]
    assert len(second_ids) == 5
    # Todos os 5 da rodada 2 devem ser inéditos (sem repetir os da rodada 1)
    assert set(first_ids).isdisjoint(set(second_ids))
    assert res2["fresh_count"] == 5


def test_new_radar_sources_parsers_and_missing_key_warnings(monkeypatch):
    import backend.core.viral_radar as vr

    class FakeResp:
        def __init__(self, code, data):
            self.status_code = code
            self._data = data
            self.text = str(data)

        def json(self):
            return self._data

    def fake_get(url, params=None, headers=None, timeout=10.0):
        if "lighthouse.odysee.tv" in url:
            return FakeResp(200, [{"claimId": "abc1234567890", "name": "guacamole-facil"}])
        if "vimeo.com/api/v2/channel" in url:
            return FakeResp(
                200,
                [
                    {
                        "id": 9988,
                        "title": "Chef Recipe Short",
                        "description": "Quick dish",
                        "duration": 45,
                        "stats_number_of_plays": 12000,
                        "url": "https://vimeo.com/9988",
                        "user_name": "Chef",
                        "thumbnail_large": "https://img/vm.jpg",
                    }
                ],
            )
        if "api.bilibili.com" in url:
            return FakeResp(
                200,
                {
                    "code": 0,
                    "data": {
                        "list": [
                            {
                                "bvid": "BV1TEST123",
                                "title": "Cool Edit",
                                "duration": 60,
                                "pic": "http://i0.hdslb.com/a.jpg",
                                "stat": {"view": 500000},
                                "owner": {"name": "Editor"},
                            }
                        ]
                    },
                },
            )
        if "api.pexels.com" in url:
            return FakeResp(
                200,
                {
                    "videos": [
                        {
                            "id": 77,
                            "duration": 18,
                            "image": "https://img/px.jpg",
                            "user": {"name": "Studio"},
                            "video_files": [{"file_type": "video/mp4", "height": 1920, "link": "https://cdn/px.mp4"}],
                        }
                    ]
                },
            )
        if "pixabay.com/api/videos" in url:
            return FakeResp(
                200,
                {
                    "hits": [
                        {
                            "id": 88,
                            "duration": 22,
                            "views": 9000,
                            "tags": "cooking, kitchen",
                            "user": "Cooker",
                            "videos": {"large": {"url": "https://cdn/pb.mp4", "thumbnail": "https://img/pb.jpg"}},
                        }
                    ]
                },
            )
        if "api.twitch.tv/helix/clips" in url:
            return FakeResp(
                200,
                {
                    "data": [
                        {
                            "id": "Clip1",
                            "title": "Jogada Insana",
                            "duration": 28.4,
                            "view_count": 42000,
                            "language": "pt",
                            "url": "https://clips.twitch.tv/Clip1",
                            "broadcaster_name": "StreamerBR",
                            "thumbnail_url": "https://img/tw.jpg",
                        }
                    ]
                },
            )
        return FakeResp(404, {})

    def fake_post(url, json=None, data=None, headers=None, timeout=10.0):
        if "na-backend.odysee.com" in url:
            return FakeResp(
                200,
                {
                    "result": {
                        "items": [
                            {
                                "claim_id": "abc1234567890",
                                "name": "guacamole-facil",
                                "canonical_url": "lbry://@cozinha#1/guacamole-facil#a",
                                "signing_channel": {"name": "@cozinha"},
                                "value": {
                                    "title": "Guacamole Fácil",
                                    "video": {"duration": 55},
                                    "thumbnail": {"url": "https://img/od.jpg"},
                                },
                                "meta": {"effective_amount": "5.0"},
                            }
                        ]
                    }
                },
            )
        if "id.twitch.tv/oauth2/token" in url:
            return FakeResp(200, {"access_token": "TW_TOK"})
        return FakeResp(404, {})

    monkeypatch.setattr(vr.httpx, "get", fake_get)
    monkeypatch.setattr(vr.httpx, "post", fake_post)

    od = vr.search_odysee_videos("receitas", limit=5)
    assert len(od) == 1 and od[0]["platform"] == "odysee" and od[0]["url"].startswith("https://odysee.com/")

    vm = vr.search_vimeo_videos("receitas", limit=5)
    assert len(vm) == 1 and vm[0]["platform"] == "vimeo"

    bi = vr.search_bilibili_videos("anime", limit=5)
    assert len(bi) == 1 and bi[0]["platform"] == "bilibili" and bi[0]["thumbnail"].startswith("https://")

    px = vr.search_pexels_videos("receitas", limit=5, api_key="FAKE_KEY")
    assert len(px) == 1 and px[0]["platform"] == "pexels" and px[0]["url"].endswith(".mp4")

    pb = vr.search_pixabay_videos("receitas", limit=5, api_key="FAKE_KEY")
    assert len(pb) == 1 and pb[0]["platform"] == "pixabay"

    tw = vr.search_twitch_clips("gaming", limit=5, client_id="CID", client_secret="CSEC")
    assert len(tw) == 1 and tw[0]["platform"] == "twitch"

    # Sem chave configurada, selecionar Pexels explicitamente deve retornar aviso claro
    monkeypatch.setattr(vr, "load_settings", lambda: {"radar": {}})
    warn_res = vr.search_viral_videos(niche="receitas", source="pexels")
    assert any("Pexels não configurado" in w for w in warn_res["warnings"])

    # Modo Seguro (Sem Copyright) chama apenas YouTube CC + Archive (+ Pexels/Pixabay se houver chave)
    monkeypatch.setattr(
        vr,
        "search_youtube_creative_commons",
        lambda *a, **kw: [{"id": "yt_cc1", "platform": "youtube", "license": "cc_by", "license_label": "Livre CC", "title": "CC Vid", "url": "https://yt/cc1", "views": 5000, "viral_score": 80}],
    )
    monkeypatch.setattr(
        vr,
        "search_archive_videos",
        lambda *a, **kw: [{"id": "ar_1", "platform": "archive", "license": "public_domain", "license_label": "Domínio Público", "title": "PD Vid", "url": "https://archive.org/details/1", "views": 3000, "viral_score": 75}],
    )
    safe_res = vr.search_viral_videos(niche="receitas", source="all", safe_copyright_only=True, orientation="all")
    assert len(safe_res["items"]) == 2
    assert all(it.get("license") in ("cc_by", "public_domain", "royalty_free") for it in safe_res["items"])


def test_radar_christian_niche_and_expanded_categories():
    r = client.get("/api/radar/niches")
    assert r.status_code == 200
    payload = r.json()
    assert len(payload["categories"]) >= 5
    niches = {n["id"]: n for n in payload["niches"]}
    assert len(niches) >= 20
    assert "Cristã" in niches["religiao"]["label"]
    assert {"financas", "fitness", "pets", "carros", "futebol", "beleza", "historia", "psicologia", "natureza", "musica"}.issubset(niches.keys())


def test_radar_orientation_strict_niche_and_sort_by_views(monkeypatch):
    import backend.core.viral_radar as vr

    sample_yt = [
        {"id": "yt_1", "platform": "youtube", "orientation": "9:16", "title": "Oração poderosa de Jesus hoje #shorts", "channel": "Canal Cristão", "url": "https://www.youtube.com/shorts/1", "views": 850_000, "viral_score": 92},
        {"id": "yt_2", "platform": "youtube", "orientation": "9:16", "title": "Salmo 91 Palavra de Deus #shorts", "channel": "Bíblia Viva", "url": "https://www.youtube.com/shorts/2", "views": 2_400_000, "viral_score": 96},
        {"id": "yt_3", "platform": "youtube", "orientation": "9:16", "title": "Versículo bíblico do evangelho #shorts", "channel": "Fé Diária", "url": "https://www.youtube.com/shorts/3", "views": 120_000, "viral_score": 98},
        {"id": "yt_4", "platform": "youtube", "orientation": "9:16", "title": "Pregação cristã que toca a alma #shorts", "channel": "Igreja Brasil", "url": "https://www.youtube.com/shorts/4", "views": 400_000, "viral_score": 90},
        {"id": "yt_5", "platform": "youtube", "orientation": "9:16", "title": "Louvor e adoração a Cristo #shorts", "channel": "Gospel BR", "url": "https://www.youtube.com/shorts/5", "views": 600_000, "viral_score": 91},
        # Vídeo fora do nicho (excluído por exclude_keywords)
        {"id": "yt_bad", "platform": "youtube", "orientation": "9:16", "title": "Fortnite gameplay vitória épica #shorts", "channel": "Gamer", "url": "https://www.youtube.com/shorts/bad", "views": 9_999_999, "viral_score": 99},
        # Vídeo horizontal 16:9 do mesmo nicho
        {"id": "yt_wide", "platform": "youtube", "orientation": "16:9", "title": "Estudo bíblico completo do Evangelho de João", "channel": "Bíblia Estudo", "url": "https://www.youtube.com/watch?v=wide1", "views": 1_500_000, "viral_score": 94},
    ]

    monkeypatch.setattr(vr, "search_youtube_shorts", lambda *a, **kw: list(sample_yt))
    monkeypatch.setattr(vr, "fetch_monitored_profiles", lambda *a, **kw: ([], []))
    monkeypatch.setattr(vr, "search_dailymotion_videos", lambda *a, **kw: [])
    monkeypatch.setattr(vr, "search_odysee_videos", lambda *a, **kw: [])
    monkeypatch.setattr(vr, "search_vimeo_videos", lambda *a, **kw: [])
    monkeypatch.setattr(vr, "search_bilibili_videos", lambda *a, **kw: [])
    monkeypatch.setattr(vr, "load_settings", lambda: {"radar": {}})

    # 1. Modo 9:16 + Ordenado por Mais Vistos + Filtro Preciso ON
    res_vert = vr.search_viral_videos(niche="religiao", source="all", orientation="9:16", sort_by="views", strict_niche=True, limit=10)
    ids_vert = [x["id"] for x in res_vert["items"]]
    assert "yt_bad" not in ids_vert
    assert "yt_wide" not in ids_vert
    assert all(x["orientation"] == "9:16" for x in res_vert["items"])
    # Deve vir estritamente ordenado do maior número de views para o menor
    assert ids_vert == ["yt_2", "yt_1", "yt_5", "yt_4", "yt_3"]

    # 2. Modo 9:16 + Ordenado por Melhor Pontuação Viral
    res_score = vr.search_viral_videos(niche="religiao", source="all", orientation="9:16", sort_by="viral_score", strict_niche=True, limit=10)
    assert res_score["items"][0]["id"] == "yt_3"

    # 3. Modo 16:9 retorna apenas o vídeo horizontal
    res_wide = vr.search_viral_videos(niche="religiao", source="all", orientation="16:9", sort_by="views", strict_niche=True, limit=10)
    assert [x["id"] for x in res_wide["items"]] == ["yt_wide"]
    assert res_wide["items"][0]["orientation"] == "16:9"

