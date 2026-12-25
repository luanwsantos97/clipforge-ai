"""Modo Proteção (IP Fixo & Ritmo Humano) do ClipForge AI.

Protege o IP fixo do usuário e a saúde das páginas no Instagram/Facebook sem burlar nada:
1. Jitter humano nos agendamentos (evita horários robóticos cravados em :00).
2. Janela de descanso noturno (não dispara posts de madrugada).
3. Limite diário de segurança e intervalo mínimo por página/plataforma (+ Modo Aquecimento para páginas novas).
4. Bloqueio de vídeo duplicado entre páginas diferentes.
5. Cooldown humano aleatório e controle suave de requisições no yt-dlp em lotes de download.
"""
from __future__ import annotations

import random
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from backend.core.config import DEFAULT_SETTINGS, load_settings


def get_safety_cfg(settings: dict[str, Any] | None = None) -> dict[str, Any]:
    st = settings if isinstance(settings, dict) else load_settings()
    base = dict(DEFAULT_SETTINGS.get("safety") or {})
    override = st.get("safety") if isinstance(st.get("safety"), dict) else {}
    base.update(override)
    return base


def effective_limits(safety_cfg: dict[str, Any]) -> tuple[int, int]:
    """Retorna (max_posts_per_day, min_interval_minutes) já aplicando o Modo Aquecimento se ativo."""
    max_day = max(0, int(safety_cfg.get("max_posts_per_day", 5) or 0))
    min_iv = max(0, int(safety_cfg.get("min_interval_minutes", 90) or 0))
    if safety_cfg.get("warmup_mode"):
        max_day = min(max_day, 2) if max_day > 0 else 2
        min_iv = max(min_iv, 180)
    return max_day, min_iv


def is_in_quiet_hours(dt_local: datetime, quiet_start_hour: int, quiet_end_hour: int) -> bool:
    start_h = int(quiet_start_hour) % 24
    end_h = int(quiet_end_hour) % 24
    if start_h == end_h:
        return False
    h = dt_local.hour
    if start_h > end_h:
        # Ex.: 23h até 07h (cruza meia-noite)
        return h >= start_h or h < end_h
    # Ex.: 01h até 06h (mesmo dia)
    return start_h <= h < end_h


def _shift_after_quiet_hours(
    dt_local: datetime,
    quiet_start_hour: int,
    quiet_end_hour: int,
    rng: random.Random,
) -> datetime:
    start_h = int(quiet_start_hour) % 24
    end_h = int(quiet_end_hour) % 24
    # Se já passou da hora de início da pausa (ex.: 23h), vai para a manhã seguinte
    target_date = dt_local.date() + timedelta(days=1) if (start_h > end_h and dt_local.hour >= start_h) else dt_local.date()
    extra_min = rng.randint(18, 44)  # Ex.: 07:18..07:44 (natural)
    return dt_local.replace(
        year=target_date.year,
        month=target_date.month,
        day=target_date.day,
        hour=end_h,
        minute=0,
        second=rng.randint(7, 52),
        microsecond=0,
    ) + timedelta(minutes=extra_min)


def apply_human_schedule_slot(
    target_utc: datetime,
    safety_cfg: dict[str, Any],
    occupied_utc: list[datetime] | None = None,
    rng: random.Random | None = None,
) -> tuple[datetime, list[str]]:
    """Ajusta um horário de agendamento para seguir ritmo humano natural:
    - Aplica variação aleatória (jitter) em minutos/segundos
    - Respeita janela de descanso noturno
    - Garante intervalo mínimo entre publicações da mesma página/plataforma
    - Respeita o limite diário de segurança (empurra excedente para o dia seguinte)
    """
    if not safety_cfg.get("enabled", True):
        return target_utc, []

    rand = rng or random.Random()
    notes: list[str] = []
    local_tz = datetime.now().astimezone().tzinfo or timezone.utc
    cand = target_utc.astimezone(local_tz)

    # 1. Jitter humano (+3 a +jitter_max min, evitando minuto :00 exato)
    if safety_cfg.get("human_jitter_enabled", True):
        max_j = max(0, min(45, int(safety_cfg.get("jitter_max_minutes", 17) or 0)))
        if max_j > 0:
            low_j = min(3, max_j)
            j_min = rand.randint(low_j, max_j)
            cand = cand + timedelta(minutes=j_min)
            cand = cand.replace(second=rand.randint(8, 53), microsecond=0)
            if cand.minute == 0:
                cand = cand + timedelta(minutes=rand.randint(2, 6))
            notes.append(f"horário natural (+{j_min} min)")

    quiet_on = bool(safety_cfg.get("quiet_hours_enabled", True))
    q_start = int(safety_cfg.get("quiet_start_hour", 23))
    q_end = int(safety_cfg.get("quiet_end_hour", 7))
    max_day, min_iv = effective_limits(safety_cfg)

    occ_local = sorted(dt.astimezone(local_tz) for dt in (occupied_utc or []))

    # 2. Loop convergente para janela noturna + intervalo mínimo + teto diário
    for _ in range(90):
        changed = False

        if quiet_on and is_in_quiet_hours(cand, q_start, q_end):
            cand = _shift_after_quiet_hours(cand, q_start, q_end, rand)
            notes.append(f"pausa noturna ({q_start:02d}h–{q_end:02d}h)")
            changed = True
            continue

        if min_iv > 0 and occ_local:
            too_close: datetime | None = None
            for occ in occ_local:
                if abs((cand - occ).total_seconds()) < (min_iv * 60):
                    too_close = occ
                    break
            if too_close is not None:
                pad_min = rand.randint(2, 9) if safety_cfg.get("human_jitter_enabled", True) else 0
                cand = too_close + timedelta(minutes=min_iv + pad_min)
                notes.append(f"espaçamento mínimo ({min_iv} min)")
                changed = True
                continue

        if max_day > 0 and occ_local:
            same_day_count = sum(1 for occ in occ_local if occ.date() == cand.date())
            if same_day_count >= max_day:
                next_day = cand.date() + timedelta(days=1)
                start_hour = q_end if quiet_on else 8
                extra_min = rand.randint(15, 48) if safety_cfg.get("human_jitter_enabled", True) else 15
                cand = cand.replace(
                    year=next_day.year,
                    month=next_day.month,
                    day=next_day.day,
                    hour=start_hour,
                    minute=0,
                    second=rand.randint(7, 52),
                    microsecond=0,
                ) + timedelta(minutes=extra_min)
                notes.append(f"limite diário ({max_day}/dia → próximo dia)")
                changed = True
                continue

        if not changed:
            break

    # Remove notas duplicadas mantendo ordem
    dedup_notes: list[str] = []
    for n in notes:
        if n not in dedup_notes:
            dedup_notes.append(n)
    return cand.astimezone(timezone.utc), dedup_notes


def _parse_job_dt(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        cleaned = str(raw).strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.astimezone()
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def collect_occupied_slots(
    jobs: list[dict[str, Any]],
    profile_id: str | None,
    platforms: list[str],
) -> list[datetime]:
    """Coleta horários já ocupados (publicados ou agendados) para a mesma página e plataforma."""
    target_plats = set(platforms or [])
    slots: list[datetime] = []
    for j in jobs:
        if j.get("status") not in ("scheduled", "scheduled_meta", "publishing", "published"):
            continue
        if profile_id and j.get("profile_id") != profile_id:
            continue
        j_plats = set(j.get("platforms") or ([j.get("platform")] if j.get("platform") else []))
        if target_plats and j_plats and not (target_plats & j_plats):
            continue
        dt = _parse_job_dt(j.get("published_at") or j.get("scheduled_for") or j.get("created_at"))
        if dt is not None:
            slots.append(dt)
    return slots


def check_cross_page_duplicate(
    clip_id: str,
    profile_id: str | None,
    jobs: list[dict[str, Any]],
    safety_cfg: dict[str, Any],
) -> dict[str, Any] | None:
    """Detecta se o mesmo vídeo já foi publicado/agendado em OUTRA página para evitar conteúdo duplicado."""
    if not safety_cfg.get("enabled", True) or not safety_cfg.get("block_cross_page_duplicate", True):
        return None
    if not profile_id:
        return None
    for j in jobs:
        if j.get("clip_id") != clip_id:
            continue
        if j.get("status") not in ("published", "scheduled", "scheduled_meta", "publishing"):
            continue
        other_pid = j.get("profile_id")
        if other_pid and other_pid != profile_id:
            return j
    return None


def check_publish_now_guard(
    profile_id: str | None,
    platforms: list[str],
    jobs: list[dict[str, Any]],
    safety_cfg: dict[str, Any],
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Verifica se publicar AGORA respeita o teto diário e o intervalo mínimo da página."""
    active_plats = [p for p in (platforms or []) if p != "export_package"]
    max_day, min_iv = effective_limits(safety_cfg)

    if not safety_cfg.get("enabled", True) or not active_plats:
        return {
            "allowed": True,
            "reason": "",
            "today_count": 0,
            "daily_limit": max_day,
            "next_safe_iso": None,
        }

    now = (now_utc or datetime.now(timezone.utc)).astimezone()
    occupied = collect_occupied_slots(jobs, profile_id, active_plats)
    today_slots = [dt.astimezone(now.tzinfo) for dt in occupied if dt.astimezone(now.tzinfo).date() == now.date()]
    today_count = len(today_slots)

    # 1. Teto diário atingido
    if max_day > 0 and today_count >= max_day:
        next_slot, _ = apply_human_schedule_slot(now.astimezone(timezone.utc), safety_cfg, occupied)
        next_local = next_slot.astimezone(now.tzinfo).strftime("%d/%m às %H:%M")
        return {
            "allowed": False,
            "reason": (
                f"Modo Proteção: esta página já atingiu o limite seguro de {max_day} post(s) hoje "
                f"{'(Modo Aquecimento ativo) ' if safety_cfg.get('warmup_mode') else ''}"
                f"— próximo horário seguro sugerido: {next_local}. Use 'Agendar na Fila' para programar automaticamente "
                f"ou ajuste em Configurações → Modo Proteção."
            ),
            "today_count": today_count,
            "daily_limit": max_day,
            "next_safe_iso": next_slot.isoformat(),
        }

    # 2. Proteção contra rajada imediata (intervalo mínimo desde o último post publicado)
    if min_iv > 0:
        recent_published: list[datetime] = []
        for j in jobs:
            if j.get("status") not in ("published", "publishing"):
                continue
            if profile_id and j.get("profile_id") != profile_id:
                continue
            j_plats = set(j.get("platforms") or ([j.get("platform")] if j.get("platform") else []))
            if not (set(active_plats) & j_plats):
                continue
            dt = _parse_job_dt(j.get("published_at") or j.get("updated_at") or j.get("created_at"))
            if dt is not None:
                recent_published.append(dt)
        if recent_published:
            latest = max(recent_published)
            elapsed_min = (now.astimezone(timezone.utc) - latest).total_seconds() / 60.0
            if 0 <= elapsed_min < min_iv:
                wait_left = max(1, int(round(min_iv - elapsed_min)))
                next_slot = latest + timedelta(minutes=min_iv + 3)
                return {
                    "allowed": False,
                    "reason": (
                        f"Modo Proteção: a última publicação nesta página foi há {int(elapsed_min)} min "
                        f"(intervalo seguro mínimo: {min_iv} min — aguarde ~{wait_left} min ou use 'Agendar na Fila' "
                        f"para disparar automaticamente no horário seguro)."
                    ),
                    "today_count": today_count,
                    "daily_limit": max_day,
                    "next_safe_iso": next_slot.isoformat(),
                }

    return {
        "allowed": True,
        "reason": "",
        "today_count": today_count,
        "daily_limit": max_day,
        "next_safe_iso": None,
    }


def apply_ytdlp_safety_options(
    ydl_opts: dict[str, Any],
    safety_cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Aplica opções suaves de cadência no yt-dlp para proteger o IP fixo contra rate-limit (429)."""
    cfg = safety_cfg if isinstance(safety_cfg, dict) else get_safety_cfg()
    if not cfg.get("enabled", True):
        return ydl_opts
    if cfg.get("download_cooldown_enabled", True):
        ydl_opts.setdefault("sleep_interval_requests", 1)
    mbps = float(cfg.get("download_rate_limit_mbps", 0) or 0)
    if mbps > 0:
        ydl_opts["ratelimit"] = int(mbps * 1024 * 1024)
    return ydl_opts


def wait_download_cooldown(
    item_index: int,
    total_items: int,
    safety_cfg: dict[str, Any] | None = None,
    on_log: Callable[[str], None] | None = None,
    cancel_event: threading.Event | None = None,
    rng: random.Random | None = None,
) -> float:
    """Pausa humana aleatória entre downloads em lote para evitar rajadas rápidas no IP fixo."""
    if item_index <= 1 or total_items <= 1:
        return 0.0
    cfg = safety_cfg if isinstance(safety_cfg, dict) else get_safety_cfg()
    if not cfg.get("enabled", True) or not cfg.get("download_cooldown_enabled", True):
        return 0.0

    min_s = max(1.0, min(60.0, float(cfg.get("download_cooldown_min_sec", 6) or 6)))
    max_s = max(min_s, min(90.0, float(cfg.get("download_cooldown_max_sec", 15) or 15)))
    rand = rng or random.Random()
    wait_s = round(rand.uniform(min_s, max_s), 1)
    if on_log:
        on_log(f"🛡️ Modo Proteção (IP Fixo): pausa humana de {wait_s:.0f}s antes do próximo download...")

    slept = 0.0
    step = 0.25
    while slept < wait_s:
        if cancel_event is not None and cancel_event.is_set():
            break
        chunk = min(step, wait_s - slept)
        time.sleep(chunk)
        slept += chunk
    return round(slept, 2)


def get_safety_status_summary(
    jobs: list[dict[str, Any]],
    profile_id: str | None = None,
    platform: str = "instagram",
    settings: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Resumo em tempo real do Modo Proteção para exibição na tela de Publicar & Agenda."""
    cfg = get_safety_cfg(settings)
    max_day, min_iv = effective_limits(cfg)
    now_local = datetime.now().astimezone()
    plats = [platform] if platform and platform != "all" else ["instagram", "facebook"]
    occ = collect_occupied_slots(jobs, profile_id, plats)
    today_count = sum(1 for dt in occ if dt.astimezone(now_local.tzinfo).date() == now_local.date())
    next_slot, _ = apply_human_schedule_slot(datetime.now(timezone.utc), cfg, occ)
    return {
        "enabled": bool(cfg.get("enabled", True)),
        "warmup_mode": bool(cfg.get("warmup_mode", False)),
        "today_count": today_count,
        "daily_limit": max_day,
        "remaining_today": max(0, max_day - today_count) if max_day > 0 else None,
        "min_interval_minutes": min_iv,
        "human_jitter_enabled": bool(cfg.get("human_jitter_enabled", True)),
        "jitter_max_minutes": int(cfg.get("jitter_max_minutes", 17)),
        "quiet_hours_enabled": bool(cfg.get("quiet_hours_enabled", True)),
        "quiet_start_hour": int(cfg.get("quiet_start_hour", 23)),
        "quiet_end_hour": int(cfg.get("quiet_end_hour", 7)),
        "block_cross_page_duplicate": bool(cfg.get("block_cross_page_duplicate", True)),
        "download_cooldown_enabled": bool(cfg.get("download_cooldown_enabled", True)),
        "download_cooldown_min_sec": int(cfg.get("download_cooldown_min_sec", 6)),
        "download_cooldown_max_sec": int(cfg.get("download_cooldown_max_sec", 15)),
        "next_safe_iso": next_slot.isoformat(),
    }
