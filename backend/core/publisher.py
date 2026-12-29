"""Publicação oficial multi-plataforma (Instagram Reels, Facebook Page, TikTok e YouTube Shorts) + Agendador em lote."""
from __future__ import annotations

import contextlib
import contextvars
import json
import shutil
import subprocess
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

import httpx

from backend.core.composer import strip_video_metadata
from backend.core.device_identity import (
    build_identity_http_headers,
    format_upload_filename,
    get_profile_device_identity,
)
from backend.core.config import (
    AUDIO_TRACKS_DIR,
    BRAND_DIR,
    CACHE_DIR,
    CLIPS_DIR,
    DATA_DIR,
    EXPORTS_DIR,
    ensure_dirs,
    find_ffmpeg,
    find_ffprobe,
    load_settings,
)

SCHEDULE_FILE = DATA_DIR / "schedule.json"
PUBLISHED_HISTORY_FILE = DATA_DIR / "published_history.json"
GRAPH_VERSION = "v21.0"

_sched_lock = threading.Lock()

# ---------------------------------------------------------------------------
# Proxy de Publicação (Por Página + Fallback Global + Bloqueio Anti-Vazamento)
# ---------------------------------------------------------------------------

_ALLOWED_PROXY_SCHEMES = {"http", "https", "socks5", "socks5h", "socks4"}
_active_proxy_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "clipforge_publish_proxy", default=None
)
_active_proxy_source_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "clipforge_publish_proxy_source", default="direct"
)
_active_headers_var: contextvars.ContextVar[dict[str, str] | None] = contextvars.ContextVar(
    "clipforge_publish_headers", default=None
)
_active_profile_var: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar(
    "clipforge_publish_profile", default=None
)


def normalize_proxy_url(raw: str | None) -> str:
    """Aceita todos os formatos comuns copiados de provedores de proxy e normaliza para URL httpx válida:
    - http://user:pass@ip:port  /  https://...  /  socks5://user:pass@ip:port  /  socks5h://...
    - user:pass@ip:port
    - ip:port:user:pass  (padrão Proxy-Seller / IPRoyal / Webshare)
    - ip:port
    """
    s = (raw or "").strip()
    if not s:
        return ""

    if "://" in s:
        parsed = urlsplit(s)
        scheme = (parsed.scheme or "").lower()
        if scheme not in _ALLOWED_PROXY_SCHEMES or not parsed.hostname:
            raise ValueError(
                "Proxy inválido. Use http://, https:// ou socks5:// seguido de usuario:senha@ip:porta."
            )
        return s

    parts = s.split(":", 3)
    if (
        len(parts) == 4
        and parts[0].strip()
        and "@" not in parts[0]
        and parts[1].strip().isdigit()
    ):
        host, port, user, pwd = parts[0].strip(), parts[1].strip(), parts[2], parts[3]
        return f"http://{quote(user, safe='')}:{quote(pwd, safe='')}@{host}:{port}"

    if "@" in s:
        candidate = f"http://{s}"
        parsed = urlsplit(candidate)
        if not parsed.hostname:
            raise ValueError("Proxy inválido. Exemplo: usuario:senha@ip:porta")
        return candidate

    if len(parts) == 2 and parts[0].strip() and parts[1].strip().isdigit():
        return f"http://{parts[0].strip()}:{parts[1].strip()}"

    raise ValueError(
        "Formato de proxy não reconhecido. Use http://usuario:senha@ip:porta, "
        "socks5://usuario:senha@ip:porta ou ip:porta:usuario:senha."
    )


def mask_proxy_url(proxy_url: str | None) -> str:
    """Oculta a senha do proxy para exibir com segurança em logs, badges e mensagens de erro."""
    s = (proxy_url or "").strip()
    if not s:
        return ""
    try:
        parsed = urlsplit(s)
        scheme = parsed.scheme or "http"
        host = parsed.hostname or "?"
        port = f":{parsed.port}" if parsed.port else ""
        if parsed.username:
            return f"{scheme}://{parsed.username}:***@{host}{port}"
        return f"{scheme}://{host}{port}"
    except Exception:
        return "proxy-configurado"


def resolve_publish_proxy(
    profile: dict[str, Any] | None = None,
    explicit_proxy: str | None = None,
) -> tuple[str | None, str]:
    """Resolve qual proxy deve ser usado na publicação.
    Prioridade: explicit_proxy -> profile['proxy_url'] (dedicado da página) -> settings['safety']['publish_proxy_url'] (global) -> direto.
    """
    if explicit_proxy is not None and str(explicit_proxy).strip():
        return normalize_proxy_url(str(explicit_proxy)), "explicit"

    if isinstance(profile, dict):
        prof_raw = str(profile.get("proxy_url") or "").strip()
        if prof_raw:
            return normalize_proxy_url(prof_raw), "profile"

    try:
        safety = (load_settings().get("safety") or {})
        glob_raw = str(safety.get("publish_proxy_url") or "").strip()
        if glob_raw:
            return normalize_proxy_url(glob_raw), "global"
    except Exception:
        pass

    return None, "direct"


def _is_publish_proxy_strict() -> bool:
    try:
        safety = (load_settings().get("safety") or {})
        return bool(safety.get("publish_proxy_strict", True))
    except Exception:
        return True


@contextlib.contextmanager
def _publish_proxy_context(
    profile: dict[str, Any] | None = None,
    explicit_proxy: str | None = None,
):
    if profile is None and explicit_proxy is None and (
        _active_proxy_var.get() is not None or _active_headers_var.get() is not None
    ):
        yield _active_proxy_var.get(), _active_proxy_source_var.get()
        return
    proxy_url, source = resolve_publish_proxy(profile=profile, explicit_proxy=explicit_proxy)
    ident_headers = build_identity_http_headers(profile) or None
    t_url = _active_proxy_var.set(proxy_url)
    t_src = _active_proxy_source_var.set(source)
    t_hdr = _active_headers_var.set(ident_headers)
    t_prof = _active_profile_var.set(profile if isinstance(profile, dict) else None)
    try:
        yield proxy_url, source
    finally:
        _active_proxy_var.reset(t_url)
        _active_proxy_source_var.reset(t_src)
        _active_headers_var.reset(t_hdr)
        _active_profile_var.reset(t_prof)


def _merge_identity_headers(explicit_headers: dict[str, Any] | None) -> dict[str, str] | None:
    ident_headers = _active_headers_var.get()
    if not ident_headers:
        return explicit_headers
    merged: dict[str, str] = dict(ident_headers)
    if explicit_headers:
        existing_lower = {k.lower(): k for k in merged}
        for k, v in explicit_headers.items():
            prev = existing_lower.get(k.lower())
            if prev and prev != k:
                merged.pop(prev, None)
            merged[k] = v
    return merged


def _pub_request(method: str, url: str, **kwargs: Any) -> httpx.Response:
    """Executa requisição HTTP de publicação/API social respeitando proxy + identidade de dispositivo ativos.
    Sem proxy nem identidade configurados: delega direto ao httpx.<method> (preservando compatibilidade total).
    Com identidade ativa: aplica User-Agent, Accept-Language e Client Hints exclusivos da página.
    Com proxy configurado: roteia 100% via httpx.Client(proxy=...) e, se strict=True (padrão),
    NUNCA vaza o IP real caso o proxy caia ou recuse autenticação.
    """
    proxy_url = _active_proxy_var.get()
    merged_headers = _merge_identity_headers(kwargs.get("headers"))
    if merged_headers is not None:
        kwargs["headers"] = merged_headers

    if not proxy_url:
        return getattr(httpx, method.lower())(url, **kwargs)

    timeout = kwargs.pop("timeout", 30.0)
    follow_redirects = kwargs.pop("follow_redirects", False)
    try:
        with httpx.Client(
            proxy=proxy_url,
            timeout=timeout,
            follow_redirects=follow_redirects,
        ) as cli:
            return cli.request(method.upper(), url, **kwargs)
    except (httpx.ProxyError, httpx.ConnectError, httpx.ConnectTimeout) as exc:
        if not _is_publish_proxy_strict():
            return getattr(httpx, method.lower())(
                url, timeout=timeout, follow_redirects=follow_redirects, **kwargs
            )
        masked = mask_proxy_url(proxy_url)
        hint = ""
        err_low = str(exc).lower()
        if "407" in err_low or "authentication" in err_low:
            hint = " (Erro 407: confira usuário e senha do proxy.)"
        elif "socks" in err_low:
            hint = " (Verifique se o provedor exige http:// em vez de socks5:// ou vice-versa.)"
        raise RuntimeError(
            f"Proxy de publicação ({masked}) falhou — envio abortado para proteger seu IP real!{hint} Detalhe: {exc}"
        ) from exc


def _pub_get(url: str, **kwargs: Any) -> httpx.Response:
    return _pub_request("GET", url, **kwargs)


def _pub_post(url: str, **kwargs: Any) -> httpx.Response:
    return _pub_request("POST", url, **kwargs)


def _pub_put(url: str, **kwargs: Any) -> httpx.Response:
    return _pub_request("PUT", url, **kwargs)


def test_publish_proxy(
    proxy_url: str | None = None,
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Testa conectividade do proxy (explícito, da página ou global), descobre o IP de saída,
    país/cidade/ISP e compara com o IP direto local para comprovar isolamento real."""
    try:
        resolved, source = resolve_publish_proxy(profile=profile, explicit_proxy=proxy_url)
    except ValueError as exc:
        return {"ok": False, "source": "invalid", "message": str(exc)}

    if not resolved:
        return {
            "ok": False,
            "source": "direct",
            "message": (
                "Nenhum proxy configurado nesta página nem no Proxy Global. "
                "Cole um proxy (ex.: http://usuario:senha@ip:porta, socks5://... ou ip:porta:usuario:senha) para testar."
            ),
        }

    masked = mask_proxy_url(resolved)
    t0 = time.perf_counter()
    exit_ip = ""
    country = ""
    country_code = ""
    city = ""
    isp = ""

    ident = get_profile_device_identity(profile)
    ident_headers = build_identity_http_headers(profile)

    try:
        with httpx.Client(proxy=resolved, timeout=15.0, follow_redirects=True) as cli:
            r = cli.get("https://ipwho.is/", headers=ident_headers or None)
            if r.status_code == 200:
                d = r.json()
                if isinstance(d, dict) and d.get("ip"):
                    exit_ip = str(d.get("ip") or "")
                    country = str(d.get("country") or "")
                    country_code = str(d.get("country_code") or "")
                    city = str(d.get("city") or "")
                    conn = d.get("connection") or {}
                    isp = str(conn.get("isp") or conn.get("org") or "")
            if not exit_ip:
                r2 = cli.get("https://api.ipify.org?format=json", headers=ident_headers or None)
                if r2.status_code == 200:
                    exit_ip = str((r2.json() or {}).get("ip") or "")
    except httpx.ProxyError as exc:
        err_low = str(exc).lower()
        tip = (
            "Usuário ou senha recusados pelo servidor proxy (HTTP 407)."
            if ("407" in err_low or "auth" in err_low)
            else "Não foi possível autenticar ou negociar túnel com o proxy."
        )
        return {
            "ok": False,
            "proxy_masked": masked,
            "source": source,
            "message": f"Falha no proxy ({masked}): {tip} Detalhe: {exc}",
        }
    except httpx.TimeoutException:
        return {
            "ok": False,
            "proxy_masked": masked,
            "source": source,
            "message": (
                f"Tempo esgotado (15s) ao conectar no proxy ({masked}). "
                "Verifique IP, porta, protocolo (http:// vs socks5://) e se o IP está ativo no provedor."
            ),
        }
    except Exception as exc:
        return {
            "ok": False,
            "proxy_masked": masked,
            "source": source,
            "message": f"Erro ao conectar no proxy ({masked}): {exc}",
        }

    latency_ms = int((time.perf_counter() - t0) * 1000)
    if not exit_ip:
        return {
            "ok": False,
            "proxy_masked": masked,
            "source": source,
            "message": f"Proxy ({masked}) respondeu, mas não foi possível ler o IP de saída.",
        }

    # Descobre IP real local (best-effort rápido) apenas para confirmar visualmente que o IP mudou
    direct_ip = ""
    try:
        r_dir = httpx.get("https://api.ipify.org?format=json", timeout=4.0)
        if r_dir.status_code == 200:
            direct_ip = str((r_dir.json() or {}).get("ip") or "")
    except Exception:
        pass

    ip_isolated = bool(exit_ip and (not direct_ip or exit_ip != direct_ip))
    loc_parts = [p for p in [city, country_code or country] if p]
    loc_txt = ", ".join(loc_parts)
    isp_txt = f" · {isp}" if isp else ""
    iso_txt = (
        " · IP isolado da sua rede real ✓"
        if (direct_ip and exit_ip != direct_ip)
        else (" · Atenção: mesmo IP da sua rede local!" if direct_ip and exit_ip == direct_ip else "")
    )
    src_label = {"profile": "Proxy da Página", "global": "Proxy Global", "explicit": "Proxy informado"}.get(
        source, "Proxy"
    )
    dev_txt = (
        f" · Máquina: {ident.get('label')} ({ident.get('machine_name')})"
        if ident
        else ""
    )
    msg = (
        f"{src_label} funcionando! IP de saída: {exit_ip}"
        + (f" ({loc_txt})" if loc_txt else "")
        + isp_txt
        + f" · {latency_ms}ms"
        + iso_txt
        + dev_txt
    )

    return {
        "ok": True,
        "proxy_masked": masked,
        "source": source,
        "exit_ip": exit_ip,
        "direct_ip": direct_ip,
        "ip_isolated": ip_isolated,
        "country": country,
        "country_code": country_code,
        "city": city,
        "isp": isp,
        "latency_ms": latency_ms,
        "device_label": ident.get("label") if ident else "",
        "machine_name": ident.get("machine_name") if ident else "",
        "user_agent": ident.get("user_agent") if ident else "",
        "message": msg,
    }


def _normalize_url_key(url: str) -> str:
    return (url or "").strip().rstrip("/").lower()


def load_published_history() -> dict[str, Any]:
    ensure_dirs()
    with _sched_lock:
        if not PUBLISHED_HISTORY_FILE.exists():
            return {"clip_ids": [], "source_urls": []}
        try:
            data = json.loads(PUBLISHED_HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {
                    "clip_ids": list(data.get("clip_ids") or []),
                    "source_urls": list(data.get("source_urls") or []),
                }
        except Exception:
            pass
        return {"clip_ids": [], "source_urls": []}


def get_published_source_urls() -> set[str]:
    hist = load_published_history()
    return {_normalize_url_key(u) for u in hist.get("source_urls", []) if u}


def mark_clip_publish_status(
    clip_id: str,
    platforms: list[str],
    published: bool = False,
    scheduled_meta: bool = False,
) -> None:
    """Marca flag de publicado/agendado direto no JSON do vídeo na Biblioteca e, se realmente publicado,
    registra sua source_url no histórico para o Radar não trazê-lo novamente."""
    meta_file = CLIPS_DIR / f"{clip_id}.json"
    source_url = ""
    if meta_file.exists():
        try:
            rec = json.loads(meta_file.read_text(encoding="utf-8"))
            source_url = str(rec.get("source_url") or "").strip()
            existing_plats = set(rec.get("published_platforms") or [])
            existing_plats.update(platforms)
            if published:
                rec["published"] = True
                rec["scheduled_meta"] = False
                rec["published_at"] = _now_utc().isoformat()
                rec["published_platforms"] = sorted(existing_plats)
            elif scheduled_meta:
                rec["scheduled_meta"] = True
                rec["published_platforms"] = sorted(existing_plats)
            meta_file.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    if published:
        ensure_dirs()
        with _sched_lock:
            hist = {"clip_ids": [], "source_urls": []}
            if PUBLISHED_HISTORY_FILE.exists():
                try:
                    raw = json.loads(PUBLISHED_HISTORY_FILE.read_text(encoding="utf-8"))
                    if isinstance(raw, dict):
                        hist["clip_ids"] = list(raw.get("clip_ids") or [])
                        hist["source_urls"] = list(raw.get("source_urls") or [])
                except Exception:
                    pass
            if clip_id not in hist["clip_ids"]:
                hist["clip_ids"].append(clip_id)
            norm_url = _normalize_url_key(source_url)
            if norm_url and norm_url not in hist["source_urls"]:
                hist["source_urls"].append(norm_url)
            PUBLISHED_HISTORY_FILE.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


def clear_jobs_by_status(statuses: list[str]) -> int:
    ensure_dirs()
    target_set = set(statuses)
    with _sched_lock:
        jobs = _read_jobs_unlocked()
        kept = [j for j in jobs if j.get("status") not in target_set]
        removed = len(jobs) - len(kept)
        if removed:
            _write_jobs_unlocked(kept)
        return removed


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _parse_iso(dt_str: str | None) -> datetime:
    if not dt_str:
        return _now_utc()
    cleaned = dt_str.strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        dt = dt.astimezone()
    return dt.astimezone(timezone.utc)


def _read_jobs_unlocked() -> list[dict[str, Any]]:
    if not SCHEDULE_FILE.exists():
        return []
    try:
        data = json.loads(SCHEDULE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _write_jobs_unlocked(jobs: list[dict[str, Any]]) -> None:
    SCHEDULE_FILE.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")


def load_jobs() -> list[dict[str, Any]]:
    ensure_dirs()
    with _sched_lock:
        return _read_jobs_unlocked()


def save_jobs(jobs: list[dict[str, Any]]) -> None:
    ensure_dirs()
    with _sched_lock:
        _write_jobs_unlocked(jobs)


def _update_job_atomic(job_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
    """Atualiza APENAS um job sob lock sem sobrescrever alterações concorrentes de outros jobs."""
    ensure_dirs()
    with _sched_lock:
        jobs = _read_jobs_unlocked()
        target = next((j for j in jobs if j["id"] == job_id), None)
        if not target:
            return None
        target.update(patch)
        target["updated_at"] = _now_utc().isoformat()
        _write_jobs_unlocked(jobs)
        return dict(target)


def recover_stuck_publishing_jobs() -> int:
    """Destrava jobs que ficaram em 'publishing' após fechamento brusco ou corrida anterior."""
    ensure_dirs()
    changed = 0
    with _sched_lock:
        jobs = _read_jobs_unlocked()
        for j in jobs:
            if j.get("status") == "publishing":
                j["status"] = "error"
                j["message"] = (
                    "Status recuperado após reinício/concorrência (verifique no Facebook se já foi publicado antes de tentar novamente)."
                )
                j["updated_at"] = _now_utc().isoformat()
                changed += 1
        if changed:
            _write_jobs_unlocked(jobs)
    return changed


def _find_profile(profile_id: str | None) -> dict[str, Any] | None:
    settings = load_settings()
    profiles = settings.get("viral", {}).get("profiles") or []
    if profile_id:
        for p in profiles:
            if p.get("id") == profile_id:
                return p
    return profiles[0] if profiles else None


def _resolve_clip_caption(
    clip_id: str,
    caption_mode: str,
    custom_caption: str = "",
    explicit_caption: str | None = None,
) -> str:
    if explicit_caption is not None and str(explicit_caption).strip():
        return str(explicit_caption).strip()
    if caption_mode == "custom":
        if custom_caption and custom_caption.strip():
            return custom_caption.strip()
        if explicit_caption is not None:
            return str(explicit_caption).strip()
    if custom_caption.strip():
        return custom_caption.strip()
    meta_file = CLIPS_DIR / f"{clip_id}.json"
    if not meta_file.exists():
        return ""
    data = json.loads(meta_file.read_text(encoding="utf-8"))
    if caption_mode == "card_text":
        pt = data.get("page_template") or {}
        if str(pt.get("header_text") or "").strip():
            return str(pt["header_text"]).strip()
        pk = data.get("publish_kit") or {}
        if str(pk.get("caption") or "").strip():
            tags = " ".join(pk.get("hashtags") or [])
            return f"{str(pk['caption']).strip()}\n\n{tags}".strip()
        return str(data.get("title") or "").strip()
    def _ensure_viral_caption() -> str:
        vc = data.get("viral_caption") or {}
        if vc.get("caption"):
            return str(vc["caption"]).strip()
        try:
            from backend.core.viral_combo import generate_viral_foreign_caption

            st = load_settings()
            vcfg = st.get("viral") or {}
            gen = generate_viral_foreign_caption(
                ai_cfg=st.get("ai") or {},
                language=str(vcfg.get("foreign_caption_language") or "ja"),
                custom_theme=str(vcfg.get("foreign_caption_custom_theme") or ""),
                similarity_percent=int(vcfg.get("foreign_caption_similarity") or 75),
                base_caption=str(vcfg.get("foreign_caption_base_text") or ""),
                themes_pt=vcfg.get("foreign_caption_themes") or None,
            )
            return str((gen or {}).get("caption") or "").strip()
        except Exception:
            return ""

    if caption_mode == "viral_foreign":
        vc_txt = _ensure_viral_caption()
        if vc_txt:
            return vc_txt
    if caption_mode == "publish_kit":
        pk = data.get("publish_kit") or {}
        cap = str(pk.get("caption") or "").strip()
        tags = " ".join(pk.get("hashtags") or [])
        return f"{cap}\n\n{tags}".strip()
    if caption_mode == "combined":
        parts = []
        pk = data.get("publish_kit") or {}
        if pk.get("caption"):
            parts.append(str(pk["caption"]).strip())
        vc_txt = _ensure_viral_caption()
        if vc_txt:
            parts.append(vc_txt)
        if parts:
            return "\n\n".join(parts)
    return str(data.get("title") or "").strip()


def _resolve_clip_title(clip_id: str) -> str:
    meta_file = CLIPS_DIR / f"{clip_id}.json"
    if not meta_file.exists():
        return "Vídeo ClipForge"
    try:
        data = json.loads(meta_file.read_text(encoding="utf-8"))
        return str(data.get("title") or "Vídeo ClipForge").strip()[:95]
    except Exception:
        return "Vídeo ClipForge"


# ---------------------------------------------------------------------------
# Publicadores oficiais por rede
# ---------------------------------------------------------------------------

def _upload_meta_temp_cover_url(cover_path: Path, fb_page_id: str, access_token: str) -> str | None:
    """Sobe a capa como foto temporária não-publicada na Página do Facebook vinculada para obter
    uma URL HTTPS pública hospedada pela própria Meta (scontent.fbcdn.net) para usar em cover_url do Reels."""
    if not cover_path.exists() or not fb_page_id or not access_token:
        return None
    try:
        page_token, _ = _resolve_facebook_page_token(fb_page_id, access_token)
        mime = "image/png" if cover_path.suffix.lower() == ".png" else "image/jpeg"
        with cover_path.open("rb") as fh:
            up = _pub_post(
                f"https://graph.facebook.com/{GRAPH_VERSION}/{fb_page_id}/photos",
                data={
                    "published": "false",
                    "temporary": "true",
                    "access_token": page_token,
                },
                files={"source": (cover_path.name, fh, mime)},
                timeout=45.0,
            )
        if up.status_code >= 400:
            return None
        photo_id = str(up.json().get("id") or "").strip()
        if not photo_id:
            return None
        info = _pub_get(
            f"https://graph.facebook.com/{GRAPH_VERSION}/{photo_id}",
            params={"fields": "images,source", "access_token": page_token},
            timeout=20.0,
        )
        if info.status_code != 200:
            return None
        d = info.json()
        imgs = d.get("images") or []
        if imgs and imgs[0].get("source"):
            return str(imgs[0]["source"])
        if d.get("source"):
            return str(d["source"])
    except Exception:
        return None
    return None


def _probe_video_stream_info(video_path: Path) -> dict[str, Any]:
    ffprobe = find_ffprobe()
    info = {"width": 1080, "height": 1920, "duration": 15.0, "has_audio": True}
    if not ffprobe or not video_path.exists():
        return info
    try:
        proc = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=codec_type,width,height",
                "-of",
                "json",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            parsed = json.loads(proc.stdout)
            dur = float((parsed.get("format") or {}).get("duration") or 15.0)
            info["duration"] = max(1.0, dur)
            streams = parsed.get("streams") or []
            has_aud = False
            for s in streams:
                if s.get("codec_type") == "video":
                    if s.get("width"):
                        info["width"] = int(s["width"])
                    if s.get("height"):
                        info["height"] = int(s["height"])
                elif s.get("codec_type") == "audio":
                    has_aud = True
            info["has_audio"] = has_aud
    except Exception:
        pass
    return info


def _mix_music_into_publish_mp4(
    src_mp4: Path,
    out_mp4: Path,
    music_cfg: dict[str, Any],
    job_id: str,
) -> tuple[Path, str]:
    """Mixagem não-destrutiva de música de fundo (MP3 enviado ou trilha procedural livre) numa cópia
    temporária do MP4 sem recodificar o vídeo (-c:v copy). Retorna (caminho_mp4, nome_faixa)."""
    ffmpeg = find_ffmpeg()
    track = str(music_cfg.get("track") or "").strip()
    if not ffmpeg or not track:
        return src_mp4, ""

    vinfo = _probe_video_stream_info(src_mp4)
    dur = vinfo["duration"]
    has_orig_audio = vinfo["has_audio"]
    vol = max(0.05, min(1.5, float(music_cfg.get("volume", 0.38))))
    replace_orig = bool(music_cfg.get("replace_original_audio", False)) or (not has_orig_audio)
    custom_audio_name = str(music_cfg.get("audio_name") or "").strip()

    tmp_wav: Path | None = None
    music_path: Path | None = None
    display_name = custom_audio_name

    if track.startswith("synth:"):
        from backend.core.synth_music import GENRE_MUSIC_PROFILES, generate_theme_music

        genre_id = track.split(":", 1)[1].strip() or "viagens"
        prof = GENRE_MUSIC_PROFILES.get(genre_id) or GENRE_MUSIC_PROFILES.get("viagens") or {}
        if not display_name:
            display_name = str(prof.get("name") or f"Trilha {genre_id.title()}")
        tmp_wav = CACHE_DIR / "publish_clean" / f"{job_id}_synth.wav"
        tmp_wav.parent.mkdir(parents=True, exist_ok=True)
        generate_theme_music(genre_id, dur + 1.5, tmp_wav)
        music_path = tmp_wav
    else:
        cand = (AUDIO_TRACKS_DIR / Path(track).name).resolve()
        if cand.exists() and cand.parent == AUDIO_TRACKS_DIR.resolve():
            music_path = cand
            if not display_name:
                display_name = cand.stem.replace("_", " ").replace("-", " ").strip()

    if not music_path or not music_path.exists():
        return src_mp4, ""

    fade_in_dur = min(1.5, dur * 0.25)
    fade_out_dur = min(3.0, dur * 0.4)
    fade_out_start = max(0.0, dur - fade_out_dur)
    try:
        if replace_orig:
            af = (
                f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,"
                f"volume={vol:.2f},afade=t=in:st=0:d={fade_in_dur:.2f}:curve=qsin,"
                f"afade=t=out:st={fade_out_start:.3f}:d={fade_out_dur:.2f}:curve=qsin[aout]"
            )
        else:
            af = (
                f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo[orig];"
                f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,"
                f"aformat=sample_rates=48000:channel_layouts=stereo,volume={vol:.2f},"
                f"afade=t=in:st=0:d={fade_in_dur:.2f}:curve=qsin,"
                f"afade=t=out:st={fade_out_start:.3f}:d={fade_out_dur:.2f}:curve=qsin[mus];"
                f"[orig][mus]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
            )
        cmd = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(src_mp4),
            "-i",
            str(music_path),
            "-filter_complex",
            af,
            "-map",
            "0:v:0",
            "-map",
            "[aout]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-shortest",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        if proc.returncode == 0 and out_mp4.exists() and out_mp4.stat().st_size > 1000:
            return out_mp4, display_name
    finally:
        if tmp_wav and tmp_wav.exists():
            tmp_wav.unlink(missing_ok=True)
    return src_mp4, ""


def _prepend_cover_frame_to_mp4(src_mp4: Path, cover_path: Path, out_mp4: Path) -> Path:
    """Injeta a imagem de capa como 1 frame ultracurto (0.04s) no início de uma cópia do MP4
    para funcionar com thumb_offset=0 no Instagram (e também em uploads manuais)."""
    ffmpeg = find_ffmpeg()
    if not ffmpeg or not cover_path.exists() or not src_mp4.exists():
        return src_mp4
    vinfo = _probe_video_stream_info(src_mp4)
    w, h = vinfo["width"], vinfo["height"]
    has_aud = vinfo["has_audio"]

    if has_aud:
        fc = (
            f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps=30,format=yuv420p[cv];"
            f"anullsrc=r=48000:cl=stereo,atrim=0:0.04,asetpts=PTS-STARTPTS[ca];"
            f"[1:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[mv];"
            f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo[ma];"
            f"[cv][ca][mv][ma]concat=n=2:v=1:a=1[vout][aout]"
        )
        maps = ["-map", "[vout]", "-map", "[aout]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    else:
        fc = (
            f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps=30,format=yuv420p[cv];"
            f"[1:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[mv];"
            f"[cv][mv]concat=n=2:v=1:a=0[vout]"
        )
        maps = ["-map", "[vout]", "-an"]

    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-loop",
        "1",
        "-t",
        "0.04",
        "-i",
        str(cover_path),
        "-i",
        str(src_mp4),
        "-filter_complex",
        fc,
        *maps,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    if proc.returncode == 0 and out_mp4.exists() and out_mp4.stat().st_size > 1000:
        return out_mp4
    return src_mp4


def _resolve_instagram_business_id(
    ig_user_id: str,
    fb_page_id: str,
    access_token: str,
) -> tuple[str, str | None, str | None]:
    """Valida e auto-resolve o Instagram Business Account ID (178414...).
    Se o usuário colou o Facebook Page ID no campo ig_user_id (ex.: 1472767202591232),
    consulta /{id}?fields=instagram_business_account para extrair automaticamente o ID 178414... real.
    Retorna (resolved_ig_id, resolved_fb_page_id, error_message)."""
    ig_id = (ig_user_id or "").strip()
    fb_id = (fb_page_id or "").strip()
    tok = (access_token or "").strip()
    if not tok:
        return ig_id, fb_id or None, "Token de acesso da Meta não configurado."

    base = f"https://graph.facebook.com/{GRAPH_VERSION}"

    # Se já parece um IG Business ID (1784...), devolve direto
    if ig_id.startswith("1784") and len(ig_id) >= 10:
        return ig_id, fb_id or None, None

    # Tenta descobrir instagram_business_account ou connected_instagram_account a partir do ID informado (caso seja Facebook Page ID!)
    for cand_page in [x for x in (ig_id, fb_id) if x]:
        try:
            r = _pub_get(
                f"{base}/{cand_page}",
                params={
                    "fields": "id,name,instagram_business_account{id,username},connected_instagram_account{id,username}",
                    "access_token": tok,
                },
                timeout=15.0,
            )
            if r.status_code == 200:
                d = r.json()
                ig_acc = d.get("instagram_business_account") or d.get("connected_instagram_account") or {}
                if ig_acc.get("id"):
                    return str(ig_acc["id"]), str(d.get("id") or cand_page), None
        except Exception:
            pass

    # Tenta também em /me/accounts (quando o token é User Token com páginas autorizadas)
    try:
        r_acc = _pub_get(
            f"{base}/me/accounts",
            params={
                "fields": "id,name,instagram_business_account{id,username},connected_instagram_account{id,username}",
                "limit": 50,
                "access_token": tok,
            },
            timeout=15.0,
        )
        if r_acc.status_code == 200:
            for item in r_acc.json().get("data") or []:
                pid = str(item.get("id") or "")
                ig_acc = item.get("instagram_business_account") or item.get("connected_instagram_account") or {}
                if ig_acc.get("id") and (not ig_id or pid in (ig_id, fb_id) or str(ig_acc["id"]) == ig_id):
                    return str(ig_acc["id"]), pid or fb_id or None, None
    except Exception:
        pass

    # Não conseguiu resolver para um 1784... — retorna diagnóstico claro para o usuário!
    return (
        ig_id,
        fb_id or None,
        (
            f"O ID '{ig_id}' é o ID da Página do Facebook (e não o ID da conta Instagram Business, que começa com 178414...). "
            "Para publicar Reels no Instagram: 1) Vincule sua conta Instagram Profissional/Criador à sua Página do Facebook "
            "(Configurações da Página → Contas vinculadas → Instagram); 2) No Graph API Explorer marque as permissões "
            "'instagram_basic', 'instagram_content_publish', 'pages_show_list' e 'pages_read_engagement' e gere o token; "
            "3) Clique em 'Descobrir minhas Páginas' no Assistente para preencher o Instagram User ID (178414...) automaticamente."
        ),
    )


def _instagram_target_dims(width: int, height: int, max_short_side: int) -> tuple[int, int]:
    """Calcula dimensões pares preservando proporção limitando o menor lado a max_short_side."""
    w = max(2, int(width or 1080))
    h = max(2, int(height or 1920))
    short_side = min(w, h)
    if short_side <= max_short_side:
        return (w // 2) * 2, (h // 2) * 2
    scale = max_short_side / float(short_side)
    tw = max(2, int(round(w * scale)) // 2 * 2)
    th = max(2, int(round(h * scale)) // 2 * 2)
    return tw, th


def _transcode_instagram_safe_mp4(
    src_mp4: Path,
    out_mp4: Path,
    mode: str = "standard",
) -> Path:
    """Recodifica para MP4 100% compatível com o rupload da Meta (Instagram Reels API).

    Modos:
    - standard: até 1080p, 30fps, High 4.0, GOP 2s, maxrate 5M (ideal para vídeos <= 35s)
    - compact_720p: até 720p, 25fps, High 3.1, GOP 2s, maxrate 2.5M (2.7x mais rápido no rupload — evita timeout de 32s em vídeos longos!)
    - ultra_fast: até 540p, 24fps, High 3.1, GOP 2s, maxrate 1.6M (fallback extremo para vídeos muito longos)
    Sempre garante faixa de áudio AAC 48kHz stereo (gera silêncio se o vídeo for mudo) e -shortest para alinhar vídeo/áudio.
    """
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        return src_mp4
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    vinfo = _probe_video_stream_info(src_mp4)
    has_audio = bool(vinfo.get("has_audio", True))
    src_w = int(vinfo.get("width") or 1080)
    src_h = int(vinfo.get("height") or 1920)

    if mode == "ultra_fast":
        max_short, fps, gop, level, crf, maxrate, bufsize = 540, 24, 48, "3.1", "25", "1600k", "3200k"
    elif mode == "compact_720p":
        max_short, fps, gop, level, crf, maxrate, bufsize = 720, 25, 50, "3.1", "24", "2500k", "5000k"
    else:
        max_short, fps, gop, level, crf, maxrate, bufsize = 1080, 30, 60, "4.0", "23", "5000k", "10000k"

    tw, th = _instagram_target_dims(src_w, src_h, max_short)
    vf = f"scale={tw}:{th}:flags=lanczos,setsar=1,format=yuv420p"

    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src_mp4)]
    if not has_audio:
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]

    cmd += [
        "-map", "0:v:0",
        "-map", "0:a:0" if has_audio else "1:a:0",
        "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast",
        "-profile:v", "high", "-level", level,
        "-pix_fmt", "yuv420p",
        "-crf", crf, "-maxrate", maxrate, "-bufsize", bufsize,
        "-r", str(fps), "-g", str(gop), "-sc_threshold", "0",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
        "-shortest",
        "-map_metadata", "-1",
        "-map_chapters", "-1",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    if proc.returncode == 0 and out_mp4.exists() and out_mp4.stat().st_size > 20_000:
        return out_mp4
    return src_mp4


def _instagram_optimize_mode(video_path: Path) -> str | None:
    """Decide se o MP4 deve ser pré-otimizado antes do rupload da Meta (e em qual perfil).

    O rupload.facebook.com tem timeout síncrono interno de ~32s: vídeos > 35s em 1080p costumam
    estourar esse tempo retornando 400 ProcessingFailedError. Pré-otimizá-los em compact_720p
    reduz em ~2.7x o volume de pixels processados pela Meta e garante upload em ~20s.
    """
    try:
        size = video_path.stat().st_size
        from backend.core.media_intake import probe_video

        info = probe_video(video_path)
        dur = max(1.0, float(info.get("duration") or 1.0))
        width = int(info.get("width") or 1080)
        height = int(info.get("height") or 1920)
        short_side = min(width, height)
        bitrate_mbps = (size * 8.0) / dur / 1_000_000.0

        # Vídeos longos (> 35s) acima de 720p ou > 12 MB correm alto risco de timeout de 32s no rupload
        if dur > 35.0 and (short_side > 720 or size > 12 * 1024 * 1024):
            return "compact_720p"
        if size > 25 * 1024 * 1024 or bitrate_mbps > 10.0:
            return "compact_720p" if dur > 25.0 else "standard"
        if str(info.get("codec") or "").lower() != "h264" or not info.get("has_audio", True) or short_side > 1080:
            return "standard"
    except Exception:
        try:
            if video_path.stat().st_size > 25 * 1024 * 1024:
                return "compact_720p"
        except Exception:
            pass
    return None


def _needs_instagram_optimize(video_path: Path) -> bool:
    """Compatibilidade: retorna True se o MP4 precisar de pré-otimização para o Instagram Reels API."""
    return _instagram_optimize_mode(video_path) is not None


def _publish_instagram_reel(
    video_path: Path,
    caption: str,
    ig_user_id: str,
    access_token: str,
    cover_url: str | None = None,
    thumb_offset: int | None = None,
    audio_name: str | None = None,
) -> str:
    base = f"https://graph.facebook.com/{GRAPH_VERSION}"
    tmp_ig_files: list[Path] = []
    tried_modes: set[str] = set()
    upload_path = video_path

    init_mode = _instagram_optimize_mode(video_path)
    if init_mode:
        cand_out = CACHE_DIR / "publish_clean" / f"ig_opt_{init_mode}_{uuid.uuid4().hex[:8]}.mp4"
        opt_path = _transcode_instagram_safe_mp4(video_path, cand_out, mode=init_mode)
        if opt_path != video_path:
            tmp_ig_files.append(opt_path)
            upload_path = opt_path
            tried_modes.add(init_mode)

    def _init_and_upload(cur_path: Path) -> tuple[str, httpx.Response]:
        init_data_payload: dict[str, Any] = {
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "access_token": access_token,
        }
        if cover_url and str(cover_url).strip().startswith(("http://", "https://")):
            init_data_payload["cover_url"] = str(cover_url).strip()
        elif thumb_offset is not None:
            init_data_payload["thumb_offset"] = str(max(0, int(thumb_offset)))
        if audio_name and str(audio_name).strip():
            init_data_payload["audio_name"] = str(audio_name).strip()[:60]

        init_resp = _pub_post(
            f"{base}/{ig_user_id}/media",
            data=init_data_payload,
            timeout=30.0,
        )
        # Fallback seguro: se a Meta rejeitar especificamente audio_name ou cover_url, tenta novamente sem o campo rejeitado
        if init_resp.status_code >= 400 and (
            "audio_name" in init_data_payload or "cover_url" in init_data_payload
        ):
            err_low = init_resp.text.lower()
            retry_payload = dict(init_data_payload)
            retried = False
            if "audio_name" in retry_payload and ("audio" in err_low or "audio_name" in err_low):
                retry_payload.pop("audio_name", None)
                retried = True
            if "cover_url" in retry_payload and ("cover" in err_low or "image" in err_low or "url" in err_low):
                retry_payload.pop("cover_url", None)
                retried = True
            if retried:
                init_resp = _pub_post(f"{base}/{ig_user_id}/media", data=retry_payload, timeout=30.0)

        if init_resp.status_code >= 400:
            raise RuntimeError(f"Instagram init falhou ({init_resp.status_code}): {init_resp.text[:300]}")
        init_data = init_resp.json()
        cid = init_data.get("id")
        u_uri = init_data.get("uri")
        if not cid or not u_uri:
            raise RuntimeError(f"Resposta inesperada ao iniciar upload no Instagram: {init_data}")

        video_bytes = cur_path.read_bytes()
        u_resp = _pub_post(
            u_uri,
            headers={
                "Authorization": f"OAuth {access_token}",
                "offset": "0",
                "file_size": str(len(video_bytes)),
                "Content-Type": "application/octet-stream",
            },
            content=video_bytes,
            timeout=300.0,
        )
        return str(cid), u_resp

    def _container_is_finished(cid: str) -> bool:
        try:
            st = _pub_get(
                f"{base}/{cid}",
                params={"fields": "status_code,status", "access_token": access_token},
                timeout=20.0,
            )
            return st.status_code == 200 and st.json().get("status_code") == "FINISHED"
        except Exception:
            return False

    try:
        container_id, up_resp = _init_and_upload(upload_path)
        upload_accepted = up_resp.status_code < 400

        # Mesmo se o gateway do rupload estourar 32s e devolver 400 ProcessingFailedError,
        # às vezes o container já concluiu no backend da Meta — checa antes de refazer upload!
        if not upload_accepted:
            time.sleep(2)
            if _container_is_finished(container_id):
                upload_accepted = True

        # Retentativa automática em cascata (compact_720p -> ultra_fast) para contornar ProcessingFailedError / timeout do rupload
        if not upload_accepted:
            for fallback_mode in ("compact_720p", "ultra_fast"):
                if fallback_mode in tried_modes:
                    continue
                cand_out = CACHE_DIR / "publish_clean" / f"ig_retry_{fallback_mode}_{uuid.uuid4().hex[:8]}.mp4"
                opt_path = _transcode_instagram_safe_mp4(video_path, cand_out, mode=fallback_mode)
                tried_modes.add(fallback_mode)
                if opt_path != video_path:
                    tmp_ig_files.append(opt_path)
                    time.sleep(2)
                    container_id, up_resp = _init_and_upload(opt_path)
                    if up_resp.status_code < 400:
                        upload_accepted = True
                        break
                    time.sleep(2)
                    if _container_is_finished(container_id):
                        upload_accepted = True
                        break

        if not upload_accepted:
            raise RuntimeError(f"Upload do MP4 no Instagram falhou ({up_resp.status_code}): {up_resp.text[:300]}")

        ready_to_publish = False
        last_status: dict[str, Any] = {}
        for _ in range(40):
            st = _pub_get(
                f"{base}/{container_id}",
                params={"fields": "status_code,status", "access_token": access_token},
                timeout=20.0,
            )
            if st.status_code == 200:
                last_status = st.json()
                code = last_status.get("status_code")
                if code == "FINISHED":
                    ready_to_publish = True
                    break
                if code in {"ERROR", "EXPIRED"}:
                    raise RuntimeError(f"Instagram rejeitou processamento do vídeo: {last_status}")
            time.sleep(3)

        if not ready_to_publish:
            raise RuntimeError(
                f"Instagram ainda não concluiu o processamento do vídeo após 2 minutos ({last_status}). Tente novamente."
            )

        pub_resp = _pub_post(
            f"{base}/{ig_user_id}/media_publish",
            data={"creation_id": container_id, "access_token": access_token},
            timeout=30.0,
        )
        if pub_resp.status_code >= 400:
            raise RuntimeError(f"Publicação no Instagram falhou ({pub_resp.status_code}): {pub_resp.text[:300]}")
        return str(pub_resp.json().get("id", container_id))
    finally:
        for tf in tmp_ig_files:
            if tf.exists():
                tf.unlink(missing_ok=True)


def _resolve_facebook_page_token(fb_page_id: str, access_token: str) -> tuple[str, bool]:
    """Garante uso do Page Access Token da Página (se o usuário salvou um User Token,
    troca automaticamente via /{fb_page_id}?fields=access_token). Retorna (token_final, trocado)."""
    tok = (access_token or "").strip()
    if not tok or not fb_page_id:
        return tok, False
    try:
        r = _pub_get(
            f"https://graph.facebook.com/{GRAPH_VERSION}/{fb_page_id}",
            params={"fields": "access_token", "access_token": tok},
            timeout=15.0,
        )
        if r.status_code == 200:
            page_tok = str(r.json().get("access_token") or "").strip()
            if page_tok:
                return page_tok, (page_tok != tok)
    except Exception:
        pass
    return tok, False


def _publish_facebook_page_video(
    video_path: Path,
    caption: str,
    fb_page_id: str,
    access_token: str,
    scheduled_publish_time: int | None = None,
) -> str:
    page_token, _ = _resolve_facebook_page_token(fb_page_id, access_token)
    url = f"https://graph-video.facebook.com/{GRAPH_VERSION}/{fb_page_id}/videos"
    form_data: dict[str, str] = {"description": caption, "access_token": page_token}

    if scheduled_publish_time is not None:
        now_ts = int(_now_utc().timestamp())
        delta = int(scheduled_publish_time) - now_ts
        if delta < 600:
            raise RuntimeError(
                "Para agendamento nativo na Meta (nuvem do Facebook), escolha um horário com pelo menos "
                "10 minutos de antecedência a partir de agora (regra oficial da Meta)."
            )
        if delta > 75 * 86400:
            raise RuntimeError(
                "A Meta permite agendamento nativo no Facebook com no máximo 75 dias de antecedência."
            )
        form_data["published"] = "false"
        form_data["scheduled_publish_time"] = str(int(scheduled_publish_time))

    upload_fname = format_upload_filename(_active_profile_var.get(), ".mp4")
    with video_path.open("rb") as f:
        resp = _pub_post(
            url,
            data=form_data,
            files={"source": (upload_fname, f, "video/mp4")},
            timeout=300.0,
        )
    if resp.status_code >= 400:
        body = resp.text[:320]
        if '"code":190' in body or "Session has expired" in body or "Error validating access token" in body:
            raise RuntimeError(
                "Token da Meta expirado (#190): tokens rápidos gerados no Graph API Explorer duram cerca de 1 a 2 horas. "
                "Clique em 'Corrigir Conexão' → gere um novo token e use a opção 'Transformar em Token Permanente' "
                "(com App ID + Chave Secreta do seu App Meta) para nunca mais expirar! "
                f"(Detalhe Meta: {body})"
            )
        if "No permission to publish" in body or '"code":100' in body or '"code":200' in body:
            raise RuntimeError(
                "Sem permissão de publicação no Facebook (#100): seu token precisa ser um Page Access Token "
                "com as permissões 'pages_manage_posts' e 'pages_read_engagement'. "
                "Abra 'Conectar Contas → Facebook Page' → no Graph API Explorer adicione 'pages_manage_posts', "
                "'pages_read_engagement' e 'pages_show_list', troque 'Usuário ou Página' para a sua Página, "
                "gere um novo token, clique em 'Descobrir minhas Páginas' e Salve. "
                f"(Detalhe Meta: {body})"
            )
        raise RuntimeError(f"Publicação no Facebook falhou ({resp.status_code}): {body}")
    return str(resp.json().get("id", "ok"))


def _publish_tiktok_video(
    video_path: Path,
    caption: str,
    access_token: str,
    mode: str = "inbox",
) -> str:
    """Publica vídeo no TikTok via Content Posting API v2 (Inbox/Rascunhos ou Direct Post)."""
    video_bytes = video_path.read_bytes()
    size = len(video_bytes)
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8",
    }
    if mode == "direct":
        init_url = "https://open.tiktokapis.com/v2/post/publish/video/init/"
        payload: dict[str, Any] = {
            "post_info": {
                "title": caption[:2200],
                "privacy_level": "PUBLIC_TO_EVERYONE",
                "disable_duet": False,
                "disable_comment": False,
                "disable_stitch": False,
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": size,
                "chunk_size": size,
                "total_chunk_count": 1,
            },
        }
    else:
        init_url = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"
        payload = {
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": size,
                "chunk_size": size,
                "total_chunk_count": 1,
            }
        }

    init_resp = _pub_post(init_url, headers=headers, json=payload, timeout=30.0)
    if init_resp.status_code >= 400:
        raise RuntimeError(f"TikTok init falhou ({init_resp.status_code}): {init_resp.text[:300]}")
    data = init_resp.json().get("data") or {}
    upload_url = data.get("upload_url")
    publish_id = data.get("publish_id")
    if not upload_url:
        raise RuntimeError(f"TikTok não retornou upload_url: {init_resp.text[:300]}")

    put_resp = _pub_put(
        upload_url,
        headers={
            "Content-Type": "video/mp4",
            "Content-Range": f"bytes 0-{size - 1}/{size}",
        },
        content=video_bytes,
        timeout=300.0,
    )
    if put_resp.status_code >= 400:
        raise RuntimeError(f"Upload MP4 no TikTok falhou ({put_resp.status_code}): {put_resp.text[:300]}")
    return str(publish_id or "ok")


def _refresh_youtube_access_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    resp = _pub_post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=20.0,
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"Falha OAuth2 YouTube ({resp.status_code}): {resp.text[:260]}")
    token = resp.json().get("access_token")
    if not token:
        raise RuntimeError("Google OAuth2 não retornou access_token.")
    return str(token)


def _publish_youtube_short(
    video_path: Path,
    title: str,
    caption: str,
    client_id: str,
    client_secret: str,
    refresh_token: str,
    privacy: str = "public",
) -> str:
    """Envia vídeo vertical como YouTube Short via YouTube Data API v3 (resumable upload)."""
    access_token = _refresh_youtube_access_token(client_id, client_secret, refresh_token)
    short_title = title if "#shorts" in title.lower() else f"{title[:90]} #Shorts"
    desc = caption if "#shorts" in caption.lower() else f"{caption}\n\n#Shorts".strip()
    meta = {
        "snippet": {
            "title": short_title[:100],
            "description": desc[:4900],
            "categoryId": "24",  # Entertainment
        },
        "status": {
            "privacyStatus": privacy if privacy in ("public", "unlisted", "private") else "public",
            "selfDeclaredMadeForKids": False,
        },
    }
    video_bytes = video_path.read_bytes()
    init_resp = _pub_post(
        "https://www.googleapis.com/upload/youtube/v3/videos",
        params={"uploadType": "resumable", "part": "snippet,status"},
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(len(video_bytes)),
            "X-Upload-Content-Type": "video/mp4",
        },
        json=meta,
        timeout=30.0,
    )
    if init_resp.status_code >= 400:
        raise RuntimeError(f"YouTube init falhou ({init_resp.status_code}): {init_resp.text[:300]}")
    upload_url = init_resp.headers.get("Location")
    if not upload_url:
        raise RuntimeError("YouTube não retornou URL de upload resumable.")

    up_resp = _pub_put(
        upload_url,
        headers={"Authorization": f"Bearer {access_token}", "Content-Type": "video/mp4"},
        content=video_bytes,
        timeout=300.0,
    )
    if up_resp.status_code >= 400:
        raise RuntimeError(f"Upload MP4 no YouTube falhou ({up_resp.status_code}): {up_resp.text[:300]}")
    return str(up_resp.json().get("id", "ok"))


# ---------------------------------------------------------------------------
# Teste de Conexão por Rede Social
# ---------------------------------------------------------------------------

def extend_meta_token(
    app_id: str,
    app_secret: str,
    short_token: str,
    fb_page_id: str = "",
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Troca um User Access Token curto (1–2h) por um Long-Lived Token (60 dias) e obtém o
    Page Access Token PERMANENTE (sem data de expiração) para a Página do Facebook."""
    aid = (app_id or "").strip()
    asec = (app_secret or "").strip()
    tok = (short_token or "").strip()
    if not aid or not asec or not tok:
        return {
            "ok": False,
            "message": "Preencha App ID, App Secret e um Token atual válido gerado agora no Graph API Explorer.",
        }
    base = f"https://graph.facebook.com/{GRAPH_VERSION}"
    _proxy_stack = contextlib.ExitStack()
    try:
        _proxy_stack.enter_context(_publish_proxy_context(profile))
        # 1. Troca token curto -> Long-Lived User Token (~60 dias)
        r = _pub_get(
            f"{base}/oauth/access_token",
            params={
                "grant_type": "fb_exchange_token",
                "client_id": aid,
                "client_secret": asec,
                "fb_exchange_token": tok,
            },
            timeout=15.0,
        )
        if r.status_code != 200:
            return {"ok": False, "message": f"Meta recusou a troca do token ({r.status_code}): {r.text[:240]}"}
        long_user_tok = str(r.json().get("access_token") or "").strip()
        if not long_user_tok:
            return {"ok": False, "message": "Meta não retornou o token estendido."}

        # 2. Obtém o Page Access Token PERMANENTE (derivado de Long-Lived User Token nunca expira!)
        pages: list[dict[str, Any]] = []
        r_acc = _pub_get(
            f"{base}/me/accounts",
            params={
                "fields": "id,name,access_token,instagram_business_account{id,username},connected_instagram_account{id,username}",
                "limit": 50,
                "access_token": long_user_tok,
            },
            timeout=15.0,
        )
        if r_acc.status_code == 200:
            for item in r_acc.json().get("data") or []:
                ig = item.get("instagram_business_account") or item.get("connected_instagram_account") or {}
                pages.append(
                    {
                        "fb_page_id": str(item.get("id", "")),
                        "name": str(item.get("name", "")),
                        "fb_access_token": str(item.get("access_token") or long_user_tok),
                        "ig_user_id": str(ig.get("id") or ""),
                        "ig_username": str(ig.get("username") or ""),
                    }
                )

        chosen = None
        if fb_page_id.strip():
            chosen = next((p for p in pages if p["fb_page_id"] == fb_page_id.strip()), None)
        if not chosen and pages:
            chosen = pages[0]

        if chosen:
            return {
                "ok": True,
                "long_lived_user_token": long_user_tok,
                "permanent_page_token": chosen["fb_access_token"],
                "fb_page_id": chosen["fb_page_id"],
                "ig_user_id": chosen["ig_user_id"],
                "page_name": chosen["name"],
                "pages": pages,
                "message": (
                    f"Token PERMANENTE gerado com sucesso para \"{chosen['name']}\" (Page ID: {chosen['fb_page_id']})! "
                    "Esse token de Página não expira em 2 horas. Clique em Salvar Conexão!"
                ),
            }

        return {
            "ok": True,
            "long_lived_user_token": long_user_tok,
            "permanent_page_token": long_user_tok,
            "pages": pages,
            "message": (
                "Token estendido para 60 dias! (Nenhuma página veio em /me/accounts — "
                "verifique se 'pages_show_list' e sua Página foram marcados ao gerar o token)."
            ),
        }
    except Exception as exc:
        return {"ok": False, "message": str(exc)}
    finally:
        _proxy_stack.close()


def discover_meta_accounts(
    access_token: str,
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Usa o Token Meta (User Token ou Page Token) para listar automaticamente as Páginas do Facebook,
    seus IDs reais da Graph API, o Page Access Token de cada uma e o Instagram Business ID vinculado."""
    tok = (access_token or "").strip()
    if not tok:
        return {"ok": False, "pages": [], "message": "Cole primeiro o Meta Access Token."}
    base = f"https://graph.facebook.com/{GRAPH_VERSION}"
    pages: list[dict[str, Any]] = []

    _proxy_stack = contextlib.ExitStack()
    try:
        _proxy_stack.enter_context(_publish_proxy_context(profile))
        # 1. Tenta como User Access Token -> /me/accounts
        r = _pub_get(
            f"{base}/me/accounts",
            params={
                "fields": "id,name,access_token,instagram_business_account{id,username},connected_instagram_account{id,username}",
                "limit": 50,
                "access_token": tok,
            },
            timeout=15.0,
        )
        if r.status_code == 200:
            for item in r.json().get("data") or []:
                ig = item.get("instagram_business_account") or item.get("connected_instagram_account") or {}
                pages.append(
                    {
                        "fb_page_id": str(item.get("id", "")),
                        "name": str(item.get("name", "")),
                        "fb_access_token": str(item.get("access_token") or tok),
                        "ig_user_id": str(ig.get("id") or ""),
                        "ig_username": str(ig.get("username") or ""),
                    }
                )
            if pages:
                has_any_ig = any(p["ig_user_id"] for p in pages)
                hint = (
                    ""
                    if has_any_ig
                    else " (Obs.: nenhum Instagram Business veio vinculado — confira se o Instagram é Profissional, está vinculado à Página e se marcou 'instagram_basic' + a conta do Instagram ao gerar o token.)"
                )
                return {"ok": True, "pages": pages, "message": f"{len(pages)} página(s) encontrada(s)!{hint}"}

        # 2. Se veio vazio ou deu erro (ex.: já é um Page Access Token), consulta /me diretamente
        r2 = _pub_get(
            f"{base}/me",
            params={
                "fields": "id,name,instagram_business_account{id,username},connected_instagram_account{id,username}",
                "access_token": tok,
            },
            timeout=15.0,
        )
        if r2.status_code == 200:
            d = r2.json()
            ig = d.get("instagram_business_account") or d.get("connected_instagram_account") or {}
            # Se r (me/accounts) retornou 200 vazio, é um User Token sem páginas autorizadas!
            if r.status_code == 200 and not ig:
                return {
                    "ok": False,
                    "pages": [],
                    "message": (
                        f"Token pertence à conta '{d.get('name', 'Usuário')}', mas nenhuma Página foi liberada! "
                        "Volte ao Graph API Explorer → adicione 'pages_show_list', 'pages_read_engagement' e 'business_management' → "
                        "clique em Generate Access Token → clique em 'Editar configurações anteriores' e MARQUE sua Página e seu Instagram."
                    ),
                }
            pages.append(
                {
                    "fb_page_id": str(d.get("id", "")),
                    "name": str(d.get("name", "")),
                    "fb_access_token": tok,
                    "ig_user_id": str(ig.get("id") or ""),
                    "ig_username": str(ig.get("username") or ""),
                }
            )
            return {"ok": True, "pages": pages, "message": f"Página detectada: {d.get('name', '')}!"}

        err_txt = r.text[:220] if r.status_code >= 400 else r2.text[:220]
        return {"ok": False, "pages": [], "message": f"Token inválido ou expirado ({r2.status_code}): {err_txt}"}
    except Exception as exc:
        return {"ok": False, "pages": [], "message": str(exc)}
    finally:
        _proxy_stack.close()


META_REQUIRED_SCOPES: tuple[tuple[str, str, str], ...] = (
    ("pages_show_list", "Listar suas Páginas do Facebook", "both"),
    ("pages_read_engagement", "Ler dados e páginas vinculadas", "both"),
    ("pages_manage_posts", "Publicar e agendar vídeos/fotos no Facebook", "facebook"),
    ("instagram_basic", "Identificar sua conta Instagram Business (1784...)", "instagram"),
    ("instagram_content_publish", "Publicar Reels e imagens no Instagram", "instagram"),
    ("business_management", "Acessar contas gerenciadas pelo Meta Business Suite", "both"),
)


def inspect_meta_token(
    access_token: str,
    app_id: str = "",
    app_secret: str = "",
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Faz um Raio-X completo do Token Meta (validade, permanente vs 2h, tipo PAGE/USER e checklist das 6 permissões)."""
    tok = (access_token or "").strip()
    aid = (app_id or "").strip()
    asec = (app_secret or "").strip()
    if not tok:
        return {"ok": False, "is_valid": False, "message": "Cole um Meta Access Token para inspecionar."}

    base = f"https://graph.facebook.com/{GRAPH_VERSION}"
    granted: set[str] = set()
    token_type = "UNKNOWN"
    is_valid = False
    is_permanent = False
    expires_at: int | None = None
    expires_label = "Não verificado (informe App ID + App Secret para ver validade exata)"
    account_name = ""
    app_name = ""
    recommendations: list[str] = []

    _proxy_stack = contextlib.ExitStack()
    try:
        _proxy_stack.enter_context(_publish_proxy_context(profile))
        # 1. Se temos App ID + App Secret, usa /debug_token oficial (dá validade exata, tipo e escopos!)
        if aid and asec:
            rd = _pub_get(
                f"{base}/debug_token",
                params={"input_token": tok, "access_token": f"{aid}|{asec}"},
                timeout=15.0,
            )
            if rd.status_code == 200:
                data = (rd.json() or {}).get("data") or {}
                is_valid = bool(data.get("is_valid"))
                token_type = str(data.get("type") or "UNKNOWN").upper()
                app_name = str(data.get("application") or "")
                raw_exp = data.get("expires_at")
                if raw_exp is not None:
                    expires_at = int(raw_exp)
                    if is_valid and expires_at == 0:
                        is_permanent = True
                        expires_label = "PERMANENTE (nunca expira)"
                    elif not is_valid:
                        expires_label = "Expirado ou revogado"
                    else:
                        rem = max(0, expires_at - int(_now_utc().timestamp()))
                        if rem >= 86400:
                            expires_label = f"Temporário — expira em ~{rem // 86400} dia(s)"
                        elif rem >= 3600:
                            expires_label = f"Curto — expira em ~{rem // 3600}h {(rem % 3600) // 60}min"
                        else:
                            expires_label = f"Curto — expira em ~{max(1, rem // 60)} min"
                for sc in data.get("scopes") or []:
                    granted.add(str(sc))
                for gs in data.get("granular_scopes") or []:
                    if isinstance(gs, dict) and gs.get("scope"):
                        granted.add(str(gs["scope"]))

        # 2. Complementa com /me e /me/permissions (funciona mesmo sem App ID/Secret!)
        rme = _pub_get(
            f"{base}/me",
            params={"fields": "id,name,instagram_business_account{id,username}", "access_token": tok},
            timeout=15.0,
        )
        if rme.status_code == 200:
            is_valid = True
            me_data = rme.json() or {}
            account_name = str(me_data.get("name") or "")
            if token_type == "UNKNOWN" and me_data.get("instagram_business_account"):
                token_type = "PAGE"
        elif not is_valid:
            return {
                "ok": False,
                "is_valid": False,
                "token_type": token_type,
                "is_permanent": False,
                "expires_label": "Token inválido ou expirado",
                "message": f"Token recusado pela Meta ({rme.status_code}): {rme.text[:220]}",
            }

        if not granted:
            rperm = _pub_get(f"{base}/me/permissions", params={"access_token": tok}, timeout=15.0)
            if rperm.status_code == 200:
                for row in (rperm.json() or {}).get("data") or []:
                    if row.get("status") == "granted" and row.get("permission"):
                        granted.add(str(row["permission"]))

        scope_checks = [
            {
                "scope": sc,
                "label": desc,
                "target": tgt,
                "granted": sc in granted,
            }
            for sc, desc, tgt in META_REQUIRED_SCOPES
        ]
        missing = [item["scope"] for item in scope_checks if not item["granted"]]
        can_fb = ("pages_manage_posts" in granted) and ("pages_read_engagement" in granted)
        can_ig = ("instagram_basic" in granted) and ("instagram_content_publish" in granted)

        if not is_valid:
            recommendations.append("Este token expirou ou foi revogado. Gere um novo no Graph API Explorer.")
        else:
            if not is_permanent:
                recommendations.append(
                    "Token ainda NÃO é permanente (expira automaticamente). Preencha App ID + App Secret e clique em 'Converter para Token Permanente' para nunca mais expirar."
                )
            if missing:
                recommendations.append(
                    f"Faltam permissões: {', '.join(missing)}. Adicione-as no Graph API Explorer e gere o token novamente."
                )
            if token_type == "USER" and not is_permanent:
                recommendations.append(
                    "Ótimo: este é um Token de Usuário — está pronto para converter em Token Permanente da Página em 1 clique!"
                )

        summary = (
            f"Token válido ({token_type})"
            + (f" · {account_name}" if account_name else "")
            + f" · {expires_label}"
            + (f" · {6 - len(missing)}/6 permissões OK" if granted else "")
        )
        return {
            "ok": is_valid,
            "is_valid": is_valid,
            "token_type": token_type,
            "is_permanent": is_permanent,
            "expires_at": expires_at,
            "expires_label": expires_label,
            "account_name": account_name,
            "app_name": app_name,
            "scopes": sorted(granted),
            "scope_checks": scope_checks,
            "missing_scopes": missing,
            "can_publish_fb": can_fb,
            "can_publish_ig": can_ig,
            "recommendations": recommendations,
            "message": summary,
        }
    except Exception as exc:
        return {"ok": False, "is_valid": False, "message": str(exc)}
    finally:
        _proxy_stack.close()


def test_social_connection(platform: str, profile: dict[str, Any]) -> dict[str, Any]:
    try:
        with _publish_proxy_context(profile) as (active_proxy, _):
            res = _test_social_connection_inner(platform, profile)
            if active_proxy and res.get("ok") and res.get("message"):
                res["proxy_masked"] = mask_proxy_url(active_proxy)
                res["message"] = f"{res['message']} [via proxy {mask_proxy_url(active_proxy)}]"
            return res
    except Exception as exc:
        return {"ok": False, "message": str(exc)}


def _test_social_connection_inner(platform: str, profile: dict[str, Any]) -> dict[str, Any]:
    plat = (platform or "").lower()
    try:
        if plat == "instagram":
            ig_id = (profile.get("ig_user_id") or "").strip()
            fb_id = (profile.get("fb_page_id") or "").strip()
            token = (profile.get("meta_access_token") or "").strip()
            if not ig_id or not token:
                return {"ok": False, "message": "Preencha o Instagram User ID e o Meta Access Token."}

            resolved_ig, resolved_fb, resolve_err = _resolve_instagram_business_id(ig_id, fb_id, token)
            if resolve_err:
                return {"ok": False, "message": resolve_err}

            r = _pub_get(
                f"https://graph.facebook.com/{GRAPH_VERSION}/{resolved_ig}",
                params={"fields": "id,username,followers_count", "access_token": token},
                timeout=15.0,
            )
            if r.status_code != 200:
                return {"ok": False, "message": f"Erro Meta ({r.status_code}): {r.text[:220]}"}
            d = r.json()

            # Verifica permissões essenciais para publicar Reels no Instagram
            missing_ig_perms: list[str] = []
            try:
                p_resp = _pub_get(
                    f"https://graph.facebook.com/{GRAPH_VERSION}/me/permissions",
                    params={"access_token": token},
                    timeout=12.0,
                )
                if p_resp.status_code == 200:
                    granted = {
                        item.get("permission")
                        for item in (p_resp.json().get("data") or [])
                        if item.get("status") == "granted"
                    }
                    if granted and "instagram_content_publish" not in granted:
                        missing_ig_perms.append("instagram_content_publish")
                    if granted and "instagram_basic" not in granted:
                        missing_ig_perms.append("instagram_basic")
            except Exception:
                pass

            if missing_ig_perms:
                return {
                    "ok": False,
                    "resolved_ig_user_id": resolved_ig,
                    "resolved_fb_page_id": resolved_fb,
                    "message": (
                        f"Conta Instagram @{d.get('username', resolved_ig)} localizada (ID {resolved_ig}), "
                        f"MAS faltam permissões no token: {', '.join(missing_ig_perms)}! "
                        "Adicione essas permissões no Graph API Explorer, gere um novo token e salve."
                    ),
                }

            auto_note = (
                f" (ID corrigido automaticamente de Página FB '{ig_id}' para Instagram Business '{resolved_ig}' — clique em Salvar Páginas!)"
                if resolved_ig != ig_id
                else ""
            )
            return {
                "ok": True,
                "resolved_ig_user_id": resolved_ig,
                "resolved_fb_page_id": resolved_fb,
                "message": f"Conectado ao Instagram @{d.get('username', resolved_ig)}!{auto_note}",
            }

        if plat == "facebook":
            fb_id = (profile.get("fb_page_id") or "").strip()
            token = (profile.get("fb_access_token") or profile.get("meta_access_token") or "").strip()
            if not fb_id or not token:
                return {"ok": False, "message": "Preencha o Facebook Page ID e o Access Token."}
            r = _pub_get(
                f"https://graph.facebook.com/{GRAPH_VERSION}/{fb_id}",
                params={"fields": "id,name,access_token", "access_token": token},
                timeout=15.0,
            )
            if r.status_code != 200:
                return {"ok": False, "message": f"Erro Meta ({r.status_code}): {r.text[:220]}"}
            d = r.json()
            page_name = d.get("name", fb_id)
            resolved_page_token = str(d.get("access_token") or "").strip() or token

            # Verifica se o token realmente tem permissão de publicar (pages_manage_posts)
            missing_perms: list[str] = []
            try:
                p_resp = _pub_get(
                    f"https://graph.facebook.com/{GRAPH_VERSION}/me/permissions",
                    params={"access_token": token},
                    timeout=12.0,
                )
                if p_resp.status_code == 200:
                    granted = {
                        item.get("permission")
                        for item in (p_resp.json().get("data") or [])
                        if item.get("status") == "granted"
                    }
                    if granted and "pages_manage_posts" not in granted:
                        missing_perms.append("pages_manage_posts")
                    if granted and "pages_read_engagement" not in granted:
                        missing_perms.append("pages_read_engagement")
            except Exception:
                pass

            if missing_perms:
                return {
                    "ok": False,
                    "resolved_page_token": resolved_page_token,
                    "message": (
                        f"Página \"{page_name}\" localizada, MAS faltam permissões de publicação no seu token: "
                        f"{', '.join(missing_perms)}! Volte ao Graph API Explorer → adicione 'pages_manage_posts', "
                        "'pages_read_engagement' e 'pages_show_list' → em 'Usuário ou Página' selecione a sua Página → "
                        "clique em 'Generate Access Token' e cole o novo token aqui."
                    ),
                }

            # Confirma se é um Page Token (ou se conseguimos trocar para Page Token)
            if not d.get("access_token"):
                try:
                    me_r = _pub_get(
                        f"https://graph.facebook.com/{GRAPH_VERSION}/me",
                        params={"fields": "id,name", "access_token": token},
                        timeout=12.0,
                    )
                    if me_r.status_code == 200 and str(me_r.json().get("id") or "") != fb_id:
                        return {
                            "ok": False,
                            "message": (
                                f"Página \"{page_name}\" encontrada, MAS este token é de USUÁRIO pessoal "
                                "(não tem acesso de publicação na Página)! No Graph API Explorer, troque "
                                "'Usuário ou Página' para 'Obter token de acesso da Página' (ou selecione "
                                f"'{page_name}') com 'pages_manage_posts' e 'pages_read_engagement' marcados."
                            ),
                        }
                except Exception:
                    pass

            return {
                "ok": True,
                "resolved_page_token": resolved_page_token,
                "message": f"Conectado à Página Facebook \"{page_name}\" com permissão de publicação!",
            }

        if plat == "tiktok":
            token = (profile.get("tiktok_access_token") or "").strip()
            if not token:
                return {"ok": False, "message": "Preencha o TikTok Access Token."}
            r = _pub_get(
                "https://open.tiktokapis.com/v2/user/info/",
                params={"fields": "display_name,username"},
                headers={"Authorization": f"Bearer {token}"},
                timeout=15.0,
            )
            if r.status_code != 200:
                return {"ok": False, "message": f"Erro TikTok ({r.status_code}): {r.text[:220]}"}
            u = (r.json().get("data") or {}).get("user") or {}
            return {"ok": True, "message": f"Conectado ao TikTok ({u.get('display_name') or u.get('username') or 'OK'})!"}

        if plat == "youtube":
            cid = (profile.get("yt_client_id") or "").strip()
            csec = (profile.get("yt_client_secret") or "").strip()
            rtok = (profile.get("yt_refresh_token") or "").strip()
            if not cid or not csec or not rtok:
                return {"ok": False, "message": "Preencha Client ID, Client Secret e Refresh Token do YouTube."}
            access = _refresh_youtube_access_token(cid, csec, rtok)
            r = _pub_get(
                "https://www.googleapis.com/youtube/v3/channels",
                params={"part": "snippet", "mine": "true"},
                headers={"Authorization": f"Bearer {access}"},
                timeout=15.0,
            )
            if r.status_code != 200:
                return {"ok": False, "message": f"Erro YouTube ({r.status_code}): {r.text[:220]}"}
            items = r.json().get("items") or []
            title = items[0]["snippet"]["title"] if items else "Canal autenticado"
            return {"ok": True, "message": f"Conectado ao canal YouTube \"{title}\"!"}

        return {"ok": False, "message": f"Plataforma desconhecida: {platform}"}
    except Exception as exc:
        return {"ok": False, "message": str(exc)}


# ---------------------------------------------------------------------------
# Execução e Fila de Agendamentos
# ---------------------------------------------------------------------------

def _export_manual_package(video_path: Path, caption: str, page_slug: str, job_id: str) -> str:
    safe_slug = "".join(c for c in (page_slug or "geral") if c.isalnum() or c in ("-", "_", "."))[:40] or "geral"
    out_dir = EXPORTS_DIR / "agendados" / safe_slug
    out_dir.mkdir(parents=True, exist_ok=True)
    dst_mp4 = out_dir / f"{job_id}.mp4"
    dst_txt = out_dir / f"{job_id}_legenda.txt"
    strip_video_metadata(video_path, dst_mp4)
    dst_txt.write_text(caption or "", encoding="utf-8")
    return str(out_dir.resolve())


def _normalize_platforms(platform: str, platforms: list[str] | None) -> list[str]:
    if platforms:
        return [p.lower() for p in platforms if p]
    p = (platform or "instagram").lower()
    if p == "both":
        return ["instagram", "facebook"]
    if p == "all":
        return ["instagram", "facebook", "tiktok", "youtube"]
    return [p]


def _prepare_clean_upload_mp4(video_path: Path, job_id: str) -> Path:
    """Gera cópia temporária sem metadados (EXIF/título/encoder) imediatamente antes do upload.
    Quando a página possui Identidade de Máquina ativa no contexto, aplica carimbo temporal natural único no contêiner."""
    clean_dir = CACHE_DIR / "publish_clean"
    clean_dir.mkdir(parents=True, exist_ok=True)
    clean_mp4 = clean_dir / f"{job_id}.mp4"
    if get_profile_device_identity(_active_profile_var.get()) is not None:
        return strip_video_metadata(video_path, clean_mp4, unique_creation_time=True)
    return strip_video_metadata(video_path, clean_mp4)


def execute_publish_job(
    job_id: str,
    native_schedule_ts: int | None = None,
    force_publish_now: bool = False,
) -> dict[str, Any]:
    with _sched_lock:
        jobs = _read_jobs_unlocked()
        found = next((j for j in jobs if j["id"] == job_id), None)
        if not found:
            raise FileNotFoundError(f"Agendamento não encontrado: {job_id}")
        job = dict(found)

    video_path = CLIPS_DIR / f"{job['clip_id']}.mp4"
    if not video_path.exists():
        return _update_job_atomic(job_id, {"status": "error", "message": "Arquivo MP4 do corte não encontrado."}) or job

    profile = _find_profile(job.get("profile_id")) or {}
    targets = _normalize_platforms(job.get("platform", "instagram"), job.get("platforms"))
    caption = str(job.get("caption") or "").strip()
    if not caption and str(job.get("caption_mode") or "") != "custom":
        caption = _resolve_clip_caption(job["clip_id"], str(job.get("caption_mode") or "viral_foreign"))
        if caption:
            job["caption"] = caption
            _update_job_atomic(job_id, {"caption": caption})
    title = _resolve_clip_title(job["clip_id"])

    # Proteção crítica: ao clicar em "Tentar Novamente" num agendamento futuro do Facebook,
    # REAGENDA nativamente na Meta (published=false + scheduled_publish_time) em vez de publicar na hora!
    effective_sched_ts = native_schedule_ts
    if not force_publish_now and effective_sched_ts is None and targets == ["facebook"]:
        try:
            sched_dt = _parse_iso(job.get("scheduled_for"))
            if (sched_dt - _now_utc()).total_seconds() >= 600:
                effective_sched_ts = int(sched_dt.timestamp())
        except Exception:
            pass

    _update_job_atomic(
        job_id,
        {
            "status": "publishing",
            "message": (
                "Enviando agendamento nativo para a nuvem da Meta..."
                if effective_sched_ts is not None
                else "Enviando vídeo (metadados removidos) para publicação..."
            ),
        },
    )

    tmp_files: list[Path] = []
    _proxy_stack = contextlib.ExitStack()
    try:
        active_proxy, _proxy_src = _proxy_stack.enter_context(_publish_proxy_context(profile))
        active_ident = get_profile_device_identity(profile)
        clean_mp4 = _prepare_clean_upload_mp4(video_path, job_id)
        if clean_mp4 != video_path:
            tmp_files.append(clean_mp4)
        # 1. Mixagem opcional de música de fundo por vídeo (só aplica se o usuário marcou neste vídeo!)
        publish_mp4 = clean_mp4
        applied_music_name = ""
        music_cfg = job.get("music_config") or {}
        if isinstance(music_cfg, dict) and music_cfg.get("enabled") and music_cfg.get("track"):
            mus_out = CACHE_DIR / "publish_clean" / f"{job_id}_music.mp4"
            mus_out.parent.mkdir(parents=True, exist_ok=True)
            mixed_mp4, applied_music_name = _mix_music_into_publish_mp4(clean_mp4, mus_out, music_cfg, job_id)
            if mixed_mp4 != clean_mp4:
                publish_mp4 = mixed_mp4
                tmp_files.append(mixed_mp4)

        published_ids: list[str] = []
        skipped: list[str] = []
        notes: list[str] = []
        if active_proxy:
            notes.append(f"proxy: {mask_proxy_url(active_proxy)}")
        if active_ident:
            notes.append(f"dispositivo: {active_ident.get('os_name')} ({active_ident.get('machine_name')})")
        if applied_music_name:
            notes.append(f"música: {applied_music_name}")

        # Agendamento nativo na Meta para Facebook (envia agora e Meta publica na nuvem no horário!)
        if effective_sched_ts is not None and targets == ["facebook"]:
            fb_id = (profile.get("fb_page_id") or "").strip()
            tok = (profile.get("fb_access_token") or profile.get("meta_access_token") or "").strip()
            if not fb_id or not tok:
                raise RuntimeError("Conecte sua Página do Facebook antes de usar o agendamento nativo na Meta.")
            fb_vid_id = _publish_facebook_page_video(
                publish_mp4, caption, fb_id, tok, scheduled_publish_time=effective_sched_ts
            )
            mark_clip_publish_status(job["clip_id"], ["facebook"], published=False, scheduled_meta=True)
            extra_note = f" ({', '.join(notes)})" if notes else ""
            return (
                _update_job_atomic(
                    job_id,
                    {
                        "status": "scheduled_meta",
                        "schedule_mode": "meta_native",
                        "remote_ids": [f"FB_META_SCHED:{fb_vid_id}"],
                        "message": (
                            f"Agendado nativamente nos servidores da Meta (Facebook ID: {fb_vid_id}) com metadados removidos{extra_note}! "
                            "Pode fechar o app ou desligar o PC — a Meta publicará no horário marcado (Meta Business Suite → Planejador)."
                        ),
                    },
                )
                or job
            )

        if "instagram" in targets:
            ig_id = (profile.get("ig_user_id") or "").strip()
            fb_id_prof = (profile.get("fb_page_id") or "").strip()
            tok = (profile.get("meta_access_token") or "").strip()
            if ig_id and tok:
                resolved_ig_id, resolved_fb_id, ig_res_err = _resolve_instagram_business_id(ig_id, fb_id_prof, tok)
                if ig_res_err:
                    raise RuntimeError(ig_res_err)
                ig_id = resolved_ig_id
                # 2. Resolução da Capa Padrão travada ou selecionada para Instagram Reels
                ig_mp4 = publish_mp4
                cover_url_to_send: str | None = None
                thumb_offset_to_send: int | None = None

                cover_locked = bool(profile.get("ig_cover_locked"))
                if cover_locked:
                    use_ig_cover = True
                    cover_fname = str(profile.get("ig_cover_filename") or "").strip()
                    direct_cover_url = str(profile.get("ig_cover_url") or "").strip()
                else:
                    job_cov_flag = job.get("ig_cover_enabled")
                    use_ig_cover = bool(job_cov_flag) if job_cov_flag is not None else bool(profile.get("ig_cover_enabled"))
                    cover_fname = str(job.get("ig_cover_filename") or profile.get("ig_cover_filename") or "").strip()
                    direct_cover_url = str(profile.get("ig_cover_url") or "").strip()

                cover_method = str(job.get("ig_cover_method") or profile.get("ig_cover_method") or "auto").strip().lower()
                cover_path = (BRAND_DIR / Path(cover_fname).name) if cover_fname else None

                if use_ig_cover:
                    if direct_cover_url.startswith(("http://", "https://")) and cover_method != "frame0":
                        cover_url_to_send = direct_cover_url
                        notes.append("capa Reels (URL direta)")
                    elif cover_path and cover_path.exists():
                        fb_id_for_cov = fb_id_prof or (resolved_fb_id or "")
                        fb_tok_for_cov = (profile.get("fb_access_token") or profile.get("meta_access_token") or "").strip()
                        if cover_method != "frame0" and fb_id_for_cov and fb_tok_for_cov:
                            meta_cov = _upload_meta_temp_cover_url(cover_path, fb_id_for_cov, fb_tok_for_cov)
                            if meta_cov:
                                cover_url_to_send = meta_cov
                                notes.append("capa Reels oficial (Meta)")
                        if not cover_url_to_send and cover_method in ("auto", "frame0"):
                            cov_mp4 = CACHE_DIR / "publish_clean" / f"{job_id}_ig_cover.mp4"
                            cov_mp4.parent.mkdir(parents=True, exist_ok=True)
                            pre_mp4 = _prepend_cover_frame_to_mp4(publish_mp4, cover_path, cov_mp4)
                            if pre_mp4 != publish_mp4:
                                ig_mp4 = pre_mp4
                                tmp_files.append(pre_mp4)
                                thumb_offset_to_send = 0
                                notes.append("capa Reels (1º frame)")

                ig_audio_name = str(music_cfg.get("audio_name") or applied_music_name or "").strip() if (isinstance(music_cfg, dict) and music_cfg.get("enabled")) else None
                published_ids.append(
                    f"IG:{_publish_instagram_reel(ig_mp4, caption, ig_id, tok, cover_url=cover_url_to_send, thumb_offset=thumb_offset_to_send, audio_name=ig_audio_name)}"
                )
            else:
                skipped.append("Instagram")

        if "facebook" in targets:
            fb_id = (profile.get("fb_page_id") or "").strip()
            tok = (profile.get("fb_access_token") or profile.get("meta_access_token") or "").strip()
            if fb_id and tok:
                published_ids.append(f"FB:{_publish_facebook_page_video(publish_mp4, caption, fb_id, tok)}")
            else:
                skipped.append("Facebook")

        if "tiktok" in targets:
            tok = (profile.get("tiktok_access_token") or "").strip()
            if tok:
                tt_mode = profile.get("tiktok_post_mode", "inbox")
                published_ids.append(f"TT:{_publish_tiktok_video(publish_mp4, caption, tok, mode=tt_mode)}")
            else:
                skipped.append("TikTok")

        if "youtube" in targets:
            cid = (profile.get("yt_client_id") or "").strip()
            csec = (profile.get("yt_client_secret") or "").strip()
            rtok = (profile.get("yt_refresh_token") or "").strip()
            if cid and csec and rtok:
                priv = profile.get("yt_privacy", "public")
                published_ids.append(f"YT:{_publish_youtube_short(publish_mp4, title, caption, cid, csec, rtok, privacy=priv)}")
            else:
                skipped.append("YouTube")

        if published_ids:
            mark_clip_publish_status(job["clip_id"], targets, published=True, scheduled_meta=False)
            extra = f" (Sem credencial em: {', '.join(skipped)})" if skipped else ""
            notes_txt = f" · {' · '.join(notes)}" if notes else ""
            res_job = (
                _update_job_atomic(
                    job_id,
                    {
                        "status": "published",
                        "remote_ids": published_ids,
                        "message": f"Publicado oficialmente ({', '.join(published_ids)}) · metadados removidos{notes_txt}.{extra}",
                    },
                )
                or job
            )
            # Remove da fila ativa se a limpeza automática de publicados estiver ligada
            if job.get("auto_clear_published", True):
                delete_publish_job(job_id)
            return res_job
        else:
            folder = _export_manual_package(publish_mp4, caption, profile.get("handle") or profile.get("name") or "pagina", job_id)
            notes_txt = f" ({', '.join(notes)})" if notes else ""
            return (
                _update_job_atomic(
                    job_id,
                    {
                        "status": "ready_manual",
                        "export_folder": folder,
                        "message": (
                            f"Pacote limpo sem metadados{notes_txt} (MP4 + legenda.txt) exportado em: {folder}. "
                            "Conecte as contas em Páginas & Logos para publicação direta."
                        ),
                    },
                )
                or job
            )
    except Exception as exc:
        return _update_job_atomic(job_id, {"status": "error", "message": str(exc)}) or job
    finally:
        _proxy_stack.close()
        for tf in tmp_files:
            if tf != video_path and tf.exists():
                tf.unlink(missing_ok=True)


def create_publish_jobs(
    clip_ids: list[str],
    profile_id: str | None,
    platform: str = "instagram",
    platforms: list[str] | None = None,
    caption_mode: str = "card_text",
    custom_caption: str = "",
    captions_by_clip: dict[str, str] | None = None,
    scheduled_for: str | None = None,
    interval_hours: float = 0.0,
    publish_now: bool = False,
    schedule_mode: str = "meta_native",
    ig_cover_enabled: bool | None = None,
    ig_cover_filename: str | None = None,
    ig_cover_method: str | None = None,
    music_by_clip: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    profile = _find_profile(profile_id)
    base_dt = _now_utc() if publish_now else _parse_iso(scheduled_for)
    norm_plats = _normalize_platforms(platform, platforms)
    jobs = load_jobs()
    created: list[dict[str, Any]] = []
    meta_native_fb_queue: list[tuple[str, int]] = []
    cap_map = captions_by_clip or {}
    music_map = music_by_clip or {}
    use_meta_native = (not publish_now) and (schedule_mode == "meta_native")

    for idx, clip_id in enumerate(clip_ids):
        if not (CLIPS_DIR / f"{clip_id}.mp4").exists():
            continue
        run_dt = base_dt + timedelta(hours=float(interval_hours) * idx) if idx > 0 and interval_hours > 0 else base_dt
        explicit_cap = cap_map.get(clip_id) if clip_id in cap_map else None
        caption = _resolve_clip_caption(
            clip_id,
            caption_mode,
            custom_caption=custom_caption if (caption_mode == "custom" or len(clip_ids) == 1) else "",
            explicit_caption=explicit_cap,
        )
        clip_title = _resolve_clip_title(clip_id)
        thumb_url = f"/api/clips/{clip_id}/thumb" if (CLIPS_DIR / f"{clip_id}.jpg").exists() else None
        clip_music_cfg = music_map.get(clip_id) if isinstance(music_map.get(clip_id), dict) else None

        # No modo Agendamento Nativo na Meta, separa Facebook para envio imediato à nuvem da Meta!
        if use_meta_native and "facebook" in norm_plats:
            fb_job_id = f"pub_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:5]}"
            fb_job = {
                "id": fb_job_id,
                "clip_id": clip_id,
                "clip_title": clip_title,
                "thumb_url": thumb_url,
                "profile_id": profile.get("id") if profile else None,
                "page_name": (profile.get("name") if profile else "Página padrão"),
                "page_handle": (profile.get("handle") if profile else ""),
                "platform": "facebook",
                "platforms": ["facebook"],
                "schedule_mode": "meta_native",
                "caption_mode": caption_mode,
                "caption": caption,
                "music_config": clip_music_cfg,
                "scheduled_for": run_dt.isoformat(),
                "status": "scheduled",
                "message": "Enviando agendamento nativo para os servidores da Meta...",
                "created_at": _now_utc().isoformat(),
                "updated_at": _now_utc().isoformat(),
            }
            jobs.insert(0, fb_job)
            created.append(fb_job)
            meta_native_fb_queue.append((fb_job_id, int(run_dt.timestamp())))

            other_plats = [p for p in norm_plats if p != "facebook"]
            if not other_plats:
                continue
            plats_for_local = other_plats
        else:
            plats_for_local = norm_plats

        local_msg = "Aguardando horário agendado (requer ClipForge aberto)."
        if use_meta_native and "instagram" in plats_for_local:
            local_msg = (
                "Fila local: a API oficial do Instagram não libera agendamento nativo externo (apenas o Facebook Page libera). "
                "Mantenha o ClipForge aberto no horário ou exporte o MP4 limpo para agendar no Meta Business Suite."
            )

        job = {
            "id": f"pub_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:5]}",
            "clip_id": clip_id,
            "clip_title": clip_title,
            "thumb_url": thumb_url,
            "profile_id": profile.get("id") if profile else None,
            "page_name": (profile.get("name") if profile else "Página padrão"),
            "page_handle": (profile.get("handle") if profile else ""),
            "platform": "+".join(plats_for_local),
            "platforms": plats_for_local,
            "schedule_mode": "local_app",
            "caption_mode": caption_mode,
            "caption": caption,
            "ig_cover_enabled": ig_cover_enabled,
            "ig_cover_filename": ig_cover_filename,
            "ig_cover_method": ig_cover_method,
            "music_config": clip_music_cfg,
            "scheduled_for": run_dt.isoformat(),
            "status": "scheduled",
            "message": local_msg,
            "created_at": _now_utc().isoformat(),
            "updated_at": _now_utc().isoformat(),
        }
        jobs.insert(0, job)
        created.append(job)

    save_jobs(jobs)

    if publish_now:
        return [execute_publish_job(item["id"], force_publish_now=True) for item in created]

    if meta_native_fb_queue:
        fb_results = {jid: execute_publish_job(jid, native_schedule_ts=ts) for jid, ts in meta_native_fb_queue}
        return [fb_results.get(item["id"], item) for item in created]

    return created


def delete_publish_job(job_id: str) -> bool:
    ensure_dirs()
    with _sched_lock:
        jobs = _read_jobs_unlocked()
        filtered = [j for j in jobs if j["id"] != job_id]
        if len(filtered) == len(jobs):
            return False
        _write_jobs_unlocked(filtered)
        return True


def sync_due_meta_scheduled_jobs() -> int:
    """Promove automaticamente para 'published' os jobs agendados na nuvem da Meta (scheduled_meta)
    cujo horário agendado já passou, atualizando a fila E o selo do vídeo na Biblioteca + histórico do Radar."""
    ensure_dirs()
    now = _now_utc()
    promoted: list[tuple[str, list[str]]] = []
    with _sched_lock:
        jobs = _read_jobs_unlocked()
        changed = False
        for j in jobs:
            if j.get("status") != "scheduled_meta":
                continue
            sched_raw = j.get("scheduled_for")
            if not sched_raw:
                continue
            try:
                sched_dt = _parse_iso(sched_raw)
            except Exception:
                continue
            if sched_dt <= now:
                j["status"] = "published"
                j["published_at"] = sched_dt.isoformat()
                j["updated_at"] = now.isoformat()
                j["message"] = (
                    "Publicado automaticamente na Meta no horário agendado! "
                    "(Movido para Publicados e marcado na Biblioteca.)"
                )
                plats = list(j.get("platforms") or [j.get("platform") or "facebook"])
                cid = str(j.get("clip_id") or "").strip()
                if cid:
                    promoted.append((cid, plats))
                changed = True
        if changed:
            _write_jobs_unlocked(jobs)

    for cid, plats in promoted:
        mark_clip_publish_status(cid, plats, published=True, scheduled_meta=False)
    try:
        from backend.core.image_posts import sync_due_scheduled_image_posts

        promoted_imgs = sync_due_scheduled_image_posts(verify_meta_api=False)
    except Exception:
        promoted_imgs = 0
    return len(promoted) + promoted_imgs


def publish_facebook_page_photo(
    image_path: Path,
    caption: str,
    fb_page_id: str,
    access_token: str,
    scheduled_publish_time: int | None = None,
    profile: dict[str, Any] | None = None,
) -> str:
    """Publica ou agenda nativamente uma imagem (JPG/PNG) numa Página do Facebook via Graph API /{page_id}/photos."""
    with _publish_proxy_context(profile):
        page_token, _ = _resolve_facebook_page_token(fb_page_id, access_token)
        data: dict[str, Any] = {
            "access_token": page_token,
            "caption": caption[:60000],
        }
        if scheduled_publish_time:
            now_ts = int(time.time())
            if scheduled_publish_time < now_ts + 660:
                raise RuntimeError(
                    "Agendamento nativo na Meta exige pelo menos 11 minutos no futuro (ou publique agora)."
                )
            if scheduled_publish_time > now_ts + 74 * 86400:
                raise RuntimeError("Agendamento nativo na Meta aceita no máximo 74 dias no futuro.")
            data["published"] = "false"
            data["scheduled_publish_time"] = str(int(scheduled_publish_time))
        else:
            data["published"] = "true"

        mime = "image/png" if image_path.suffix.lower() == ".png" else "image/jpeg"
        ext = ".png" if mime == "image/png" else ".jpg"
        upload_img_name = format_upload_filename(_active_profile_var.get(), ext)
        with image_path.open("rb") as fh:
            r = _pub_post(
                f"https://graph.facebook.com/{GRAPH_VERSION}/{fb_page_id}/photos",
                data=data,
                files={"source": (upload_img_name, fh, mime)},
                timeout=120.0,
            )
        if r.status_code >= 400:
            raise RuntimeError(f"Publicação de foto no Facebook falhou ({r.status_code}): {r.text[:260]}")
        res = r.json()
        return str(res.get("post_id") or res.get("id") or "ok")


class ScheduleWorker:
    def __init__(self, poll_seconds: float = 20.0) -> None:
        self._poll = poll_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        recover_stuck_publishing_jobs()
        sync_due_meta_scheduled_jobs()
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="ClipForgeScheduler")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                sync_due_meta_scheduled_jobs()
                now = _now_utc()
                due = [
                    j["id"]
                    for j in load_jobs()
                    if j.get("status") == "scheduled" and _parse_iso(j.get("scheduled_for")) <= now
                ]
                for job_id in due:
                    if self._stop.is_set():
                        break
                    try:
                        execute_publish_job(job_id)
                    except Exception:
                        pass
            except Exception:
                pass
            self._stop.wait(self._poll)


scheduler_worker = ScheduleWorker()
