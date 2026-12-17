import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from backend.api.main import app
from backend.core.config import CLIPS_DIR, IMAGE_POSTS_DIR
from backend.core.image_posts import create_place_image_post, delete_image_post
import backend.core.publisher as pub

client = TestClient(app)


def test_sync_due_meta_scheduled_jobs_promotes_past_and_keeps_future(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(pub, "PUBLISHED_HISTORY_FILE", tmp_path / "published_history.json")

    cid_past = "test_meta_past_clip"
    cid_future = "test_meta_future_clip"
    src_past = "https://www.youtube.com/watch?v=META_PAST_SYNC_1"
    src_future = "https://www.youtube.com/watch?v=META_FUTURE_SYNC_2"

    for cid, src in [(cid_past, src_past), (cid_future, src_future)]:
        (CLIPS_DIR / f"{cid}.mp4").write_bytes(b"mp4")
        (CLIPS_DIR / f"{cid}.json").write_text(
            json.dumps({"id": cid, "title": cid, "source_url": src, "scheduled_meta": True, "published": False}),
            encoding="utf-8",
        )

    jid_past = "pub_meta_sync_past"
    jid_future = "pub_meta_sync_future"
    try:
        jobs = pub.load_jobs()
        jobs.insert(
            0,
            {
                "id": jid_past,
                "clip_id": cid_past,
                "platform": "facebook",
                "platforms": ["facebook"],
                "status": "scheduled_meta",
                "scheduled_for": (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat(),
                "message": "Agendado na Meta",
            },
        )
        jobs.insert(
            0,
            {
                "id": jid_future,
                "clip_id": cid_future,
                "platform": "facebook",
                "platforms": ["facebook"],
                "status": "scheduled_meta",
                "scheduled_for": (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat(),
                "message": "Agendado na Meta futuro",
            },
        )
        pub.save_jobs(jobs)

        r = client.get("/api/publish/jobs")
        assert r.status_code == 200
        by_id = {j["id"]: j for j in r.json()["jobs"]}
        assert by_id[jid_past]["status"] == "published"
        assert by_id[jid_future]["status"] == "scheduled_meta"

        meta_past = json.loads((CLIPS_DIR / f"{cid_past}.json").read_text(encoding="utf-8"))
        meta_future = json.loads((CLIPS_DIR / f"{cid_future}.json").read_text(encoding="utf-8"))
        assert meta_past["published"] is True
        assert meta_past["scheduled_meta"] is False
        assert meta_future["published"] is False
        assert meta_future["scheduled_meta"] is True

        pub_urls = pub.get_published_source_urls()
        assert src_past.lower() in pub_urls
        assert src_future.lower() not in pub_urls
    finally:
        pub.delete_publish_job(jid_past)
        pub.delete_publish_job(jid_future)
        for cid in (cid_past, cid_future):
            (CLIPS_DIR / f"{cid}.mp4").unlink(missing_ok=True)
            (CLIPS_DIR / f"{cid}.json").unlink(missing_ok=True)


def test_place_image_post_brazil_pt_only_and_card_render(monkeypatch):
    import backend.core.image_posts as ip

    # Evita rede externa no teste unitário simulando fatos reais da Wikipédia e imagem base
    def fake_facts(**kwargs):
        return {
            "title": "Monte Alegre de Minas",
            "lang": "pt",
            "extract": "Monte Alegre de Minas é um município do Triângulo Mineiro famoso pela produção de abacaxi desde 1943.",
            "url": "https://pt.wikipedia.org/wiki/Monte_Alegre_de_Minas",
            "photo_url": "",
            "source_label": "Wikipédia (PT) — Monte Alegre de Minas",
        }

    def fake_llm(prompt, system, cfg):
        return {
            "location_badge": "MONTE ALEGRE DE MINAS • MG",
            "headline": "ESTA CIDADE MINEIRA JÁ PRODUZIU 149 MILHÕES DE ABACAXIS EM UM ÚNICO ANO",
            "caption": "Você sabia que Monte Alegre de Minas já produziu 149 milhões de abacaxis?\n\nFontes: Wikipédia (PT), Geo UERJ.\nImagem ilustrativa gerada por inteligência artificial.",
            "sources": ["Wikipédia (PT) — Monte Alegre de Minas", "Geo UERJ"],
            "image_prompt_pt": "Plantação de abacaxis em Monte Alegre de Minas ao pôr do sol dourado, foto editorial 4:5.",
            "image_prompt_en": "Golden sunset over pineapple plantation in Minas Gerais Brazil, editorial photography 4:5.",
        }

    def fake_acquire(prompt_en, wiki_photo_url, image_engine, out_raw_png, settings, aspect_ratio="4:5"):
        Image.new("RGB", (1080, 1350), (210, 140, 40)).save(out_raw_png, format="PNG")
        return out_raw_png, "test_mock", True

    monkeypatch.setattr(ip, "acquire_post_base_image", fake_acquire)

    post = create_place_image_post(
        place_name="Monte Alegre de Minas",
        region_hint="Triângulo Mineiro • MG",
        country_scope="BR",
        language="en",  # Mesmo pedindo 'en', Brasil DEVE forçar 'pt'!
        page_handle="@guiaminas",
        aspect_ratio="4:5",
        badge_color_hex="#DC2626",
        llm_fn=fake_llm,
        facts_fn=fake_facts,
    )
    pid = post["id"]
    try:
        assert post["language"] == "pt"
        assert "Monte Alegre de Minas" in post["image_prompt_pt"]
        assert "pineapple" in post["image_prompt_en"].lower()
        card_path = IMAGE_POSTS_DIR / f"{pid}_card.jpg"
        assert card_path.exists()
        with Image.open(card_path) as im:
            assert im.size == (1080, 1350)

        # Testa rota GET /card + upload de foto personalizada + export pacote
        r_card = client.get(f"/api/image-posts/{pid}/card")
        assert r_card.status_code == 200
        assert r_card.headers["content-type"] == "image/jpeg"

        buf = io.BytesIO()
        Image.new("RGB", (900, 1200), (40, 120, 80)).save(buf, format="PNG")
        r_up = client.post(
            f"/api/image-posts/{pid}/upload-image",
            files={"file": ("nano_banana.png", buf.getvalue(), "image/png")},
        )
        assert r_up.status_code == 200
        assert r_up.json()["post"]["image_engine"] == "upload_pro"

        r_pub = client.post(f"/api/image-posts/{pid}/publish", json={"export_only": True})
        assert r_pub.status_code == 200
        assert r_pub.json()["mode"] == "export_package"
    finally:
        delete_image_post(pid)


def test_unified_image_engines_nano_banana_openrouter_and_cloudflare(monkeypatch, tmp_path: Path):
    import base64
    import backend.core.image_engines as ie

    buf = io.BytesIO()
    Image.new("RGB", (800, 1000), (220, 160, 40)).save(buf, format="PNG")
    raw_png_bytes = buf.getvalue()
    b64_png = base64.b64encode(raw_png_bytes).decode("ascii")

    class FakeResp:
        def __init__(self, code, payload=None, content=b"", ct="application/json"):
            self.status_code = code
            self._p = payload or {}
            self.content = content
            self.headers = {"content-type": ct}
            self.text = str(payload or "")

        def json(self):
            return self._p

    # 1. Nano Banana: se Gemini API retornar 429, cai automaticamente no OpenRouter pré-pago com 4:5 exato!
    def fake_post(url, **kwargs):
        if "generativelanguage.googleapis.com" in url:
            return FakeResp(429, {"error": {"message": "quota exceeded"}})
        if "openrouter.ai" in url:
            return FakeResp(
                200,
                {
                    "choices": [
                        {
                            "message": {
                                "images": [{"image_url": {"url": f"data:image/png;base64,{b64_png}"}}]
                            }
                        }
                    ]
                },
            )
        if "api.cloudflare.com" in url:
            return FakeResp(200, {"result": {"image": b64_png}})
        return FakeResp(404)

    monkeypatch.setattr(ie.httpx, "post", fake_post)

    nb_out = tmp_path / "nb_45.png"
    ok, err = ie.try_nano_banana(
        prompt="Golden sunset pineapple field in Minas Gerais",
        gemini_key="fake_free_gem",
        out_png=nb_out,
        aspect_ratio="4:5",
        openrouter_key="sk-or-fake",
    )
    assert ok is True and err == ""
    with Image.open(nb_out) as im:
        assert im.size == (1080, 1350)

    # 2. Cloudflare Workers AI FLUX.1-schnell (grátis 10k neurons/dia)
    cf_out = tmp_path / "cf_916.png"
    ok_cf, err_cf = ie.try_cloudflare_flux(
        prompt="1990s Brazilian street kids playing marbles",
        account_id="acc123",
        api_token="tok456",
        out_png=cf_out,
        aspect_ratio="9:16",
    )
    assert ok_cf is True and err_cf == ""
    with Image.open(cf_out) as im:
        assert im.size == (1080, 1920)


def test_downloads_snapshot_and_auto_capture_for_image_post(monkeypatch, tmp_path: Path):
    import backend.core.image_posts as ip

    # Isola pasta Home/Downloads num tmp_path seguro
    dl_dir = tmp_path / "Downloads"
    dl_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))

    def fake_acquire(prompt_en, wiki_photo_url, image_engine, out_raw_png, settings, aspect_ratio="4:5"):
        Image.new("RGB", (1080, 1350), (30, 30, 30)).save(out_raw_png, format="PNG")
        return out_raw_png, "placeholder", True

    monkeypatch.setattr(ip, "acquire_post_base_image", fake_acquire)
    post = create_place_image_post(
        place_name="Ouro Preto",
        region_hint="Minas Gerais • MG",
        country_scope="BR",
        page_handle="@guiaminas",
        llm_fn=lambda p, s, c: {
            "location_badge": "OURO PRETO • MG",
            "headline": "A CIDADE HISTÓRICA QUE GUARDAVA O OURO DO BRASIL",
            "caption": "Fato real sobre Ouro Preto.",
            "sources": ["Wikipédia"],
            "image_prompt_pt": "Ouro Preto ao pôr do sol.",
            "image_prompt_en": "Ouro Preto sunset.",
        },
        facts_fn=lambda **k: {"title": "Ouro Preto", "lang": "pt", "extract": "Ouro Preto é patrimônio mundial.", "url": "", "photo_url": "", "source_label": "Wikipédia"},
    )
    pid = post["id"]
    try:
        snap = client.get("/api/image-posts/downloads/snapshot")
        assert snap.status_code == 200
        snap_data = snap.json()

        # Antes de baixar nada -> captured=False
        r0 = client.post(
            f"/api/image-posts/{pid}/capture-new-download",
            json={"since_ts": snap_data["server_ts"], "ignore_files": snap_data["files"]},
        )
        assert r0.status_code == 200
        assert r0.json()["captured"] is False

        # Simula usuário clicando em Baixar no ChatGPT / Gemini PRO -> nova imagem chega em Downloads!
        new_img = dl_dir / "gemini_nano_banana_ouro_preto.png"
        Image.new("RGB", (1024, 1280), (220, 180, 70)).save(new_img, format="PNG")

        r1 = client.post(
            f"/api/image-posts/{pid}/capture-new-download",
            json={"since_ts": snap_data["server_ts"], "ignore_files": snap_data["files"], "source_label": "gemini_pro_web"},
        )
        assert r1.status_code == 200
        assert r1.json()["captured"] is True
        assert r1.json()["filename"] == "gemini_nano_banana_ouro_preto.png"
        assert r1.json()["post"]["image_engine"] == "gemini_pro_web"
    finally:
        delete_image_post(pid)


def test_world_atlas_all_countries_and_brazil_27_states():
    r = client.get("/api/image-posts/presets")
    assert r.status_code == 200
    atlas = r.json()["atlas"]
    assert atlas["total_countries"] >= 190
    assert len(atlas["brazil_states"]) == 27
    codes = {c["code"] for c in atlas["countries"]}
    for must_have in ("BR", "PT", "JP", "IT", "FR", "US", "EG", "AU", "MA", "IS", "BT", "NZ"):
        assert must_have in codes

    # Sorteio por estado do Brasil -> sempre country_scope='BR'
    r_br = client.post("/api/image-posts/random-place", json={"country_code": "BR", "brazil_uf": "MG"})
    assert r_br.status_code == 200
    assert r_br.json()["country_scope"] == "BR"
    assert "MG" in r_br.json()["region"]

    # Sorteio por país específico (Japão)
    r_jp = client.post("/api/image-posts/random-place", json={"country_code": "JP"})
    assert r_jp.status_code == 200
    assert r_jp.json()["country_scope"] == "WORLD"
    assert r_jp.json()["country_code"] == "JP"


def test_scheduled_image_posts_auto_promote_to_published():
    pid_past = "test_img_sched_past"
    pid_future = "test_img_sched_future"
    try:
        (IMAGE_POSTS_DIR / f"{pid_past}.json").write_text(
            json.dumps(
                {
                    "id": pid_past,
                    "place_name": "Ouro Preto",
                    "scheduled_meta": True,
                    "published": False,
                    "scheduled_for": (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat(),
                    "published_platforms": ["facebook"],
                }
            ),
            encoding="utf-8",
        )
        (IMAGE_POSTS_DIR / f"{pid_future}.json").write_text(
            json.dumps(
                {
                    "id": pid_future,
                    "place_name": "Paraty",
                    "scheduled_meta": True,
                    "published": False,
                    "scheduled_for": (datetime.now(timezone.utc) + timedelta(hours=4)).isoformat(),
                    "published_platforms": ["facebook"],
                }
            ),
            encoding="utf-8",
        )

        r = client.get("/api/image-posts")
        assert r.status_code == 200
        by_id = {p["id"]: p for p in r.json()["posts"]}
        assert by_id[pid_past]["published"] is True
        assert by_id[pid_past]["scheduled_meta"] is False
        assert by_id[pid_future]["published"] is False
        assert by_id[pid_future]["scheduled_meta"] is True
    finally:
        delete_image_post(pid_past)
        delete_image_post(pid_future)




