"""Identidade de Dispositivo, Sistema Operacional e Fingerprint HTTP por Página (Multi-Contas Anti-Ban).

Cada página pode possuir uma identidade persistente e exclusiva (SO, modelo de máquina, hostname,
Device ID UUID, User-Agent, Client Hints, Accept-Language, fuso horário e padrão de nome de arquivo)
além do seu próprio Proxy ISP Estático, garantindo que múltiplas contas nunca enviem a mesma
assinatura HTTP/arquivo nem compartilhem sessão.
"""
from __future__ import annotations

import hashlib
import random
import uuid
from datetime import datetime, timezone
from typing import Any

BRAZIL_TIMEZONES: list[dict[str, str]] = [
    {"id": "America/Sao_Paulo", "label": "São Paulo / Brasília (UTC-3)"},
    {"id": "America/Fortaleza", "label": "Fortaleza / Nordeste (UTC-3)"},
    {"id": "America/Recife", "label": "Recife / Pernambuco (UTC-3)"},
    {"id": "America/Bahia", "label": "Salvador / Bahia (UTC-3)"},
    {"id": "America/Belem", "label": "Belém / Norte (UTC-3)"},
    {"id": "America/Manaus", "label": "Manaus / Amazonas (UTC-4)"},
    {"id": "America/Cuiaba", "label": "Cuiabá / Centro-Oeste (UTC-4)"},
]

DEVICE_PRESETS: list[dict[str, Any]] = [
    {
        "id": "iphone_ios_br",
        "label": "iPhone 15 Pro · iOS 18.2 (Safari)",
        "os_name": "iOS 18.2",
        "os_platform": "iOS",
        "device_type": "mobile",
        "device_model": "iPhone16,1",
        "browser_name": "Safari Mobile 18.2",
        "user_agent": (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1"
        ),
        "sec_ch_ua": "",
        "sec_ch_ua_platform": "",
        "sec_ch_ua_mobile": "",
        "accept_language": "pt-BR,pt;q=0.9",
        "screen_resolution": "1179x2556",
        "hardware_concurrency": 6,
        "device_memory": 8,
        "hostname_prefix": "iPhone-de-Usuario",
        "upload_prefix": "IMG_",
        "antidetect_os": "iOS",
    },
    {
        "id": "samsung_android_br",
        "label": "Samsung Galaxy S24 · Android 14 (Chrome)",
        "os_name": "Android 14",
        "os_platform": "Android",
        "device_type": "mobile",
        "device_model": "SM-S921B",
        "browser_name": "Chrome Mobile 131",
        "user_agent": (
            "Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.6778.135 Mobile Safari/537.36"
        ),
        "sec_ch_ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "sec_ch_ua_platform": '"Android"',
        "sec_ch_ua_mobile": "?1",
        "accept_language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        "screen_resolution": "1080x2340",
        "hardware_concurrency": 8,
        "device_memory": 8,
        "hostname_prefix": "Galaxy-S24",
        "upload_prefix": "VID_",
        "antidetect_os": "Android",
    },
    {
        "id": "windows_chrome_br",
        "label": "Windows 11 Pro · Dell XPS · Chrome 131",
        "os_name": "Windows 11",
        "os_platform": "Windows",
        "device_type": "desktop",
        "device_model": "Dell XPS 15 9530",
        "browser_name": "Chrome 131",
        "user_agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        "sec_ch_ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "sec_ch_ua_platform": '"Windows"',
        "sec_ch_ua_mobile": "?0",
        "accept_language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        "screen_resolution": "1920x1080",
        "hardware_concurrency": 12,
        "device_memory": 16,
        "hostname_prefix": "DESKTOP",
        "upload_prefix": "CLIP_",
        "antidetect_os": "Windows",
    },
    {
        "id": "macos_safari_br",
        "label": "macOS 15 Sequoia · MacBook Air M3 · Safari 18",
        "os_name": "macOS 15.2",
        "os_platform": "macOS",
        "device_type": "desktop",
        "device_model": "MacBookAir15,12",
        "browser_name": "Safari 18.2",
        "user_agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
            "(KHTML, like Gecko) Version/18.2 Safari/605.1.15"
        ),
        "sec_ch_ua": "",
        "sec_ch_ua_platform": "",
        "sec_ch_ua_mobile": "",
        "accept_language": "pt-BR,pt;q=0.9",
        "screen_resolution": "1440x900",
        "hardware_concurrency": 8,
        "device_memory": 16,
        "hostname_prefix": "MacBook-Air",
        "upload_prefix": "MOV_",
        "antidetect_os": "macOS",
    },
    {
        "id": "motorola_android_br",
        "label": "Motorola Edge 50 · Android 14 (Chrome)",
        "os_name": "Android 14",
        "os_platform": "Android",
        "device_type": "mobile",
        "device_model": "XT2407-1",
        "browser_name": "Chrome Mobile 130",
        "user_agent": (
            "Mozilla/5.0 (Linux; Android 14; motorola edge 50 pro) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/130.0.6723.107 Mobile Safari/537.36"
        ),
        "sec_ch_ua": '"Chromium";v="130", "Google Chrome";v="130", "Not?A_Brand";v="99"',
        "sec_ch_ua_platform": '"Android"',
        "sec_ch_ua_mobile": "?1",
        "accept_language": "pt-BR,pt;q=0.9,en;q=0.8",
        "screen_resolution": "1220x2712",
        "hardware_concurrency": 8,
        "device_memory": 12,
        "hostname_prefix": "Moto-Edge50",
        "upload_prefix": "VID_",
        "antidetect_os": "Android",
    },
    {
        "id": "windows_edge_br",
        "label": "Windows 10 Pro · Lenovo ThinkPad · Edge 131",
        "os_name": "Windows 10",
        "os_platform": "Windows",
        "device_type": "desktop",
        "device_model": "ThinkPad T14 Gen 4",
        "browser_name": "Microsoft Edge 131",
        "user_agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
        ),
        "sec_ch_ua": '"Microsoft Edge";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "sec_ch_ua_platform": '"Windows"',
        "sec_ch_ua_mobile": "?0",
        "accept_language": "pt-BR,pt;q=0.9,en-US;q=0.8",
        "screen_resolution": "1366x768",
        "hardware_concurrency": 8,
        "device_memory": 8,
        "hostname_prefix": "WIN10-TP",
        "upload_prefix": "REC_",
        "antidetect_os": "Windows",
    },
]

_PRESET_MAP: dict[str, dict[str, Any]] = {p["id"]: p for p in DEVICE_PRESETS}


def _random_machine_code(rng: random.Random, length: int = 7) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(rng.choice(alphabet) for _ in range(length))


def generate_device_identity(
    preset_id: str | None = None,
    timezone_id: str = "America/Sao_Paulo",
    exclude_presets: list[str] | None = None,
) -> dict[str, Any]:
    """Gera uma identidade de máquina/SO realista e única para uma conta/página.
    Quando preset_id='auto' (ou None), evita repetir presets já atribuídos a outras contas.
    """
    rng = random.SystemRandom()
    chosen_key = (preset_id or "").strip()
    if not chosen_key or chosen_key == "auto" or chosen_key not in _PRESET_MAP:
        excl = set(exclude_presets or [])
        avail = [p for p in DEVICE_PRESETS if p["id"] not in excl] or DEVICE_PRESETS
        base = dict(rng.choice(avail))
    else:
        base = dict(_PRESET_MAP[chosen_key])

    suffix = _random_machine_code(rng, 7 if base["device_type"] == "desktop" else 4)
    machine_name = f"{base['hostname_prefix']}-{suffix}"
    dev_uuid = str(uuid.uuid4())
    mac_bytes = [0x02, rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255)]
    mac_hint = ":".join(f"{b:02X}" for b in mac_bytes)

    tz_valid = {t["id"] for t in BRAZIL_TIMEZONES}
    tz_clean = timezone_id if timezone_id in tz_valid else "America/Sao_Paulo"

    return {
        "enabled": True,
        "preset_id": base["id"],
        "label": base["label"],
        "os_name": base["os_name"],
        "os_platform": base["os_platform"],
        "device_type": base["device_type"],
        "device_model": base["device_model"],
        "browser_name": base["browser_name"],
        "machine_name": machine_name,
        "device_id": dev_uuid,
        "mac_hint": mac_hint,
        "user_agent": base["user_agent"],
        "sec_ch_ua": base["sec_ch_ua"],
        "sec_ch_ua_platform": base["sec_ch_ua_platform"],
        "sec_ch_ua_mobile": base["sec_ch_ua_mobile"],
        "accept_language": base["accept_language"],
        "timezone": tz_clean,
        "screen_resolution": base["screen_resolution"],
        "hardware_concurrency": base["hardware_concurrency"],
        "device_memory": base["device_memory"],
        "upload_prefix": base["upload_prefix"],
        "antidetect_os": base["antidetect_os"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def get_profile_device_identity(profile: dict[str, Any] | None) -> dict[str, Any] | None:
    """Retorna a identidade de dispositivo ativa da página, ou None se não configurada."""
    if not isinstance(profile, dict):
        return None
    ident = profile.get("device_identity")
    if not isinstance(ident, dict) or not ident.get("enabled", True):
        return None
    if not str(ident.get("user_agent") or "").strip():
        return None
    return ident


def build_identity_http_headers(profile: dict[str, Any] | None) -> dict[str, str]:
    """Constrói cabeçalhos HTTP realistas e exclusivos da identidade configurada na página.
    Nunca envia o padrão 'python-httpx/...' quando a página tem identidade ativa.
    """
    ident = get_profile_device_identity(profile)
    if not ident:
        return {}
    headers: dict[str, str] = {
        "User-Agent": str(ident["user_agent"]).strip(),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": str(ident.get("accept_language") or "pt-BR,pt;q=0.9"),
    }
    if ident.get("sec_ch_ua"):
        headers["Sec-CH-UA"] = str(ident["sec_ch_ua"])
    if ident.get("sec_ch_ua_platform"):
        headers["Sec-CH-UA-Platform"] = str(ident["sec_ch_ua_platform"])
    if ident.get("sec_ch_ua_mobile"):
        headers["Sec-CH-UA-Mobile"] = str(ident["sec_ch_ua_mobile"])
    return headers


def format_upload_filename(profile: dict[str, Any] | None, ext: str = ".mp4") -> str:
    """Gera nome de arquivo realista compatível com o dispositivo da página (ex.: IMG_4821.mp4 ou VID_20261229_174012.mp4)."""
    clean_ext = ext if ext.startswith(".") else f".{ext}"
    ident = get_profile_device_identity(profile)
    prefix = str((ident or {}).get("upload_prefix") or "VID_")
    now = datetime.now()
    rand_num = random.SystemRandom().randint(1000, 9999)
    if prefix in ("IMG_", "MOV_"):
        return f"{prefix}{rand_num}{clean_ext}"
    return f"{prefix}{now.strftime('%Y%m%d_%H%M%S')}_{rand_num % 900 + 100}{clean_ext}"


def build_antidetect_export(profile: dict[str, Any]) -> dict[str, Any]:
    """Gera pacote pronto para espelhar exatamente a mesma máquina + proxy no AdsPower ou Dolphin{anty}."""
    ident = get_profile_device_identity(profile)
    if not ident:
        ident = generate_device_identity("auto")
    proxy_raw = str(profile.get("proxy_url") or "").strip()
    page_name = str(profile.get("name") or "Minha Página")
    handle = str(profile.get("handle") or "")
    fp_hash = hashlib.sha256(f"{ident.get('device_id', '')}:{ident.get('machine_name', '')}".encode()).hexdigest()[:12]

    lines = [
        f"=== PERFIL ANTIDETECT (AdsPower / Dolphin{{anty}}) ===",
        f"Conta / Página: {page_name} ({handle})",
        f"Proxy (IP Fixo ISP): {proxy_raw or '[PREENCHA SEU PROXY ISP BRASIL]'}",
        f"Sistema Operacional: {ident.get('os_name')} ({ident.get('antidetect_os')})",
        f"Modelo / Máquina: {ident.get('device_model')} | Hostname: {ident.get('machine_name')}",
        f"Device ID: {ident.get('device_id')}",
        f"MAC Virtual sugerido: {ident.get('mac_hint', '')}",
        f"User-Agent: {ident.get('user_agent')}",
        f"Resolução de Tela: {ident.get('screen_resolution')} | CPU: {ident.get('hardware_concurrency')} cores | RAM: {ident.get('device_memory')} GB",
        f"Idioma: {ident.get('accept_language')} | Fuso Horário: {ident.get('timezone')}",
        f"Fingerprint Seed: {fp_hash}",
    ]
    return {
        "ok": True,
        "page_name": page_name,
        "handle": handle,
        "fingerprint_seed": fp_hash,
        "identity": ident,
        "has_proxy": bool(proxy_raw),
        "copy_text": "\n".join(lines),
    }
