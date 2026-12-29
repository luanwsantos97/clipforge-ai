"""Testes do roteamento de proxy de publicação (por página, global, anti-vazamento e endpoint de teste)."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core import publisher


def test_normalize_proxy_url_formats():
    assert publisher.normalize_proxy_url("") == ""
    assert publisher.normalize_proxy_url("   ") == ""
    assert (
        publisher.normalize_proxy_url("http://user:pass@1.2.3.4:8080")
        == "http://user:pass@1.2.3.4:8080"
    )
    assert (
        publisher.normalize_proxy_url("socks5://u1:p1@5.6.7.8:1080")
        == "socks5://u1:p1@5.6.7.8:1080"
    )
    assert (
        publisher.normalize_proxy_url("198.51.100.10:3128:luan:segredo@123")
        == "http://luan:segredo%40123@198.51.100.10:3128"
    )
    assert (
        publisher.normalize_proxy_url("luan:abc@203.0.113.5:8000")
        == "http://luan:abc@203.0.113.5:8000"
    )
    assert publisher.normalize_proxy_url("203.0.113.5:8000") == "http://203.0.113.5:8000"

    with pytest.raises(ValueError):
        publisher.normalize_proxy_url("ftp://1.2.3.4:21")
    with pytest.raises(ValueError):
        publisher.normalize_proxy_url("nao-e-um-proxy")


def test_mask_proxy_url_hides_password():
    masked = publisher.mask_proxy_url("http://luan:MinhaSenhaSuperSecreta@187.10.20.30:8080")
    assert "MinhaSenhaSuperSecreta" not in masked
    assert masked == "http://luan:***@187.10.20.30:8080"
    assert publisher.mask_proxy_url("socks5://10.0.0.1:1080") == "socks5://10.0.0.1:1080"


def test_resolve_publish_proxy_priority(monkeypatch):
    monkeypatch.setattr(
        publisher,
        "load_settings",
        lambda: {"safety": {"publish_proxy_url": "10.0.0.9:3128:glob:pass", "publish_proxy_strict": True}},
    )
    prof = {"proxy_url": "socks5://pageuser:pagepass@10.0.0.2:1080"}

    # 1. Explicit vence tudo
    url, src = publisher.resolve_publish_proxy(profile=prof, explicit_proxy="10.0.0.1:8080")
    assert url == "http://10.0.0.1:8080"
    assert src == "explicit"

    # 2. Profile vence global
    url, src = publisher.resolve_publish_proxy(profile=prof)
    assert url == "socks5://pageuser:pagepass@10.0.0.2:1080"
    assert src == "profile"

    # 3. Sem profile proxy -> usa global
    url, src = publisher.resolve_publish_proxy(profile={"proxy_url": ""})
    assert url == "http://glob:pass@10.0.0.9:3128"
    assert src == "global"

    # 4. Tudo vazio -> direct
    monkeypatch.setattr(publisher, "load_settings", lambda: {"safety": {"publish_proxy_url": ""}})
    url, src = publisher.resolve_publish_proxy(profile={})
    assert url is None
    assert src == "direct"


def test_proxy_strict_mode_never_leaks_real_ip(monkeypatch):
    monkeypatch.setattr(
        publisher,
        "load_settings",
        lambda: {"safety": {"publish_proxy_url": "", "publish_proxy_strict": True}},
    )

    direct_called = {"count": 0}

    def fake_direct_post(*args, **kwargs):
        direct_called["count"] += 1
        return SimpleNamespace(status_code=200, text="direct", json=lambda: {})

    class FailingProxyClient:
        def __init__(self, *args, **kwargs):
            self.proxy = kwargs.get("proxy")

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def request(self, method, url, **kwargs):
            raise httpx.ProxyError("407 Proxy Authentication Required")

    monkeypatch.setattr(publisher.httpx, "post", fake_direct_post)
    monkeypatch.setattr(publisher.httpx, "Client", FailingProxyClient)

    with publisher._publish_proxy_context({"proxy_url": "http://u:secret@198.51.100.2:8080"}):
        with pytest.raises(RuntimeError) as exc_info:
            publisher._pub_post("https://graph.facebook.com/v21.0/123/media", data={"a": "1"})

    assert direct_called["count"] == 0, "NUNCA pode vazar para conexão direta quando strict=True!"
    msg = str(exc_info.value)
    assert "proteger seu IP real" in msg
    assert "secret" not in msg
    assert "407" in msg


def test_proxy_routes_via_httpx_client_when_configured(monkeypatch):
    monkeypatch.setattr(
        publisher,
        "load_settings",
        lambda: {"safety": {"publish_proxy_url": "", "publish_proxy_strict": True}},
    )
    captured = {}

    class FakeProxyClient:
        def __init__(self, *args, **kwargs):
            captured["proxy"] = kwargs.get("proxy")

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def request(self, method, url, **kwargs):
            captured["method"] = method
            captured["url"] = url
            return SimpleNamespace(status_code=200, text='{"id":"999"}', json=lambda: {"id": "999"})

    monkeypatch.setattr(publisher.httpx, "Client", FakeProxyClient)

    with publisher._publish_proxy_context({"proxy_url": "198.51.100.50:9000:usr:pwd"}):
        resp = publisher._pub_post("https://graph.facebook.com/v21.0/me/photos", data={"published": "true"})

    assert resp.status_code == 200
    assert captured["proxy"] == "http://usr:pwd@198.51.100.50:9000"
    assert captured["method"] == "POST"


def test_api_test_publish_proxy_endpoint(monkeypatch):
    class FakeProxyClient:
        def __init__(self, *args, **kwargs):
            self.proxy = kwargs.get("proxy")

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def get(self, url, **kwargs):
            assert "ipwho.is" in url
            return SimpleNamespace(
                status_code=200,
                json=lambda: {
                    "ip": "187.45.10.22",
                    "country": "Brazil",
                    "country_code": "BR",
                    "city": "Sao Paulo",
                    "connection": {"isp": "Vivo ISP Residencial"},
                },
            )

    monkeypatch.setattr(publisher.httpx, "Client", FakeProxyClient)
    monkeypatch.setattr(
        publisher.httpx,
        "get",
        lambda url, **kw: SimpleNamespace(status_code=200, json=lambda: {"ip": "201.10.20.30"}),
    )

    client = TestClient(app)
    res = client.post(
        "/api/publish/test-proxy",
        json={"proxy_url": "187.45.10.22:8080:meuuser:MinhaSenha123"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is True
    assert body["exit_ip"] == "187.45.10.22"
    assert body["direct_ip"] == "201.10.20.30"
    assert body["ip_isolated"] is True
    assert body["country_code"] == "BR"
    assert "MinhaSenha123" not in body["proxy_masked"]
    assert "MinhaSenha123" not in body["message"]
    assert "IP isolado" in body["message"]


def test_device_identity_generation_and_http_header_isolation(monkeypatch):
    from backend.core import device_identity

    # Simula 3 contas diferentes sem repetir o mesmo SO/dispositivo
    id1 = device_identity.generate_device_identity("auto", exclude_presets=[])
    id2 = device_identity.generate_device_identity("auto", exclude_presets=[id1["preset_id"]])
    id3 = device_identity.generate_device_identity(
        "auto", exclude_presets=[id1["preset_id"], id2["preset_id"]]
    )

    assert len({id1["preset_id"], id2["preset_id"], id3["preset_id"]}) == 3
    assert len({id1["device_id"], id2["device_id"], id3["device_id"]}) == 3
    assert len({id1["machine_name"], id2["machine_name"], id3["machine_name"]}) == 3
    assert "python-httpx" not in id1["user_agent"].lower()

    # Verifica que headers da identidade são injetados SEM sobrescrever Authorization explícito
    monkeypatch.setattr(publisher, "load_settings", lambda: {"safety": {"publish_proxy_url": ""}})
    captured = {}

    def fake_post(url, **kwargs):
        captured["headers"] = kwargs.get("headers") or {}
        return SimpleNamespace(status_code=200, text="{}", json=lambda: {})

    monkeypatch.setattr(publisher.httpx, "post", fake_post)

    prof = {"name": "Fé Diária", "handle": "@fediaria", "device_identity": id1}
    with publisher._publish_proxy_context(prof):
        publisher._pub_post(
            "https://graph.facebook.com/v21.0/me/media",
            headers={"Authorization": "Bearer TOKEN_EXPLICITO"},
        )

    assert captured["headers"]["User-Agent"] == id1["user_agent"]
    assert captured["headers"]["Accept-Language"] == id1["accept_language"]
    assert captured["headers"]["Authorization"] == "Bearer TOKEN_EXPLICITO"

    # Nome de arquivo realista compatível com o dispositivo
    fname = device_identity.format_upload_filename(prof, ".mp4")
    assert fname.startswith(id1["upload_prefix"]) and fname.endswith(".mp4")

    # Endpoints REST de presets, geração e exportação Antidetect
    client = TestClient(app)
    r_presets = client.get("/api/publish/device-presets")
    assert r_presets.status_code == 200
    assert len(r_presets.json()["presets"]) >= 6

    r_gen = client.post(
        "/api/publish/generate-identity",
        json={"preset_id": "iphone_ios_br", "timezone": "America/Sao_Paulo"},
    )
    assert r_gen.status_code == 200
    gen_id = r_gen.json()["identity"]
    assert gen_id["os_platform"] == "iOS"
    assert gen_id["timezone"] == "America/Sao_Paulo"

    r_exp = client.post(
        "/api/publish/export-antidetect",
        json={
            "profile": {
                "name": "Fé Cristã",
                "handle": "@fecrista",
                "proxy_url": "187.10.20.30:8080:u:p",
                "device_identity": gen_id,
            }
        },
    )
    assert r_exp.status_code == 200
    copy_txt = r_exp.json()["copy_text"]
    assert "iOS 18.2" in copy_txt
    assert "187.10.20.30:8080:u:p" in copy_txt
    assert gen_id["device_id"] in copy_txt

