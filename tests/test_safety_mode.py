"""Testes do Modo Proteção (IP Fixo & Ritmo Humano)."""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.safety import (
    apply_human_schedule_slot,
    apply_ytdlp_safety_options,
    check_cross_page_duplicate,
    check_publish_now_guard,
    effective_limits,
)


def _local_tz():
    return datetime.now().astimezone().tzinfo or timezone.utc


def test_human_jitter_and_quiet_hours_shift():
    tz = _local_tz()
    cfg = {
        "enabled": True,
        "warmup_mode": False,
        "human_jitter_enabled": True,
        "jitter_max_minutes": 15,
        "quiet_hours_enabled": True,
        "quiet_start_hour": 23,
        "quiet_end_hour": 7,
        "max_posts_per_day": 5,
        "min_interval_minutes": 90,
    }

    # Horário diurno cravado 14:00 -> aplica jitter e não cai em :00
    day_dt = datetime(2026, 12, 26, 14, 0, 0, tzinfo=tz).astimezone(timezone.utc)
    adj, notes = apply_human_schedule_slot(day_dt, cfg, occupied_utc=[], rng=random.Random(42))
    adj_local = adj.astimezone(tz)
    assert adj_local.hour == 14
    assert 3 <= adj_local.minute <= 20
    assert any("horário natural" in n for n in notes)

    # Horário de madrugada 01:30 -> empurrado para manhã (>= 07:18)
    night_dt = datetime(2026, 12, 26, 1, 30, 0, tzinfo=tz).astimezone(timezone.utc)
    adj_n, notes_n = apply_human_schedule_slot(night_dt, cfg, occupied_utc=[], rng=random.Random(7))
    adj_n_local = adj_n.astimezone(tz)
    assert adj_n_local.date() == night_dt.astimezone(tz).date()
    assert adj_n_local.hour == 7 and adj_n_local.minute >= 18
    assert any("pausa noturna" in n for n in notes_n)


def test_warmup_mode_daily_cap_and_min_interval_rollover():
    tz = _local_tz()
    cfg = {
        "enabled": True,
        "warmup_mode": True,  # força máx 2/dia e mín 180 min
        "human_jitter_enabled": True,
        "jitter_max_minutes": 10,
        "quiet_hours_enabled": True,
        "quiet_start_hour": 23,
        "quiet_end_hour": 7,
        "max_posts_per_day": 5,
        "min_interval_minutes": 90,
    }
    max_day, min_iv = effective_limits(cfg)
    assert max_day == 2
    assert min_iv == 180

    base = datetime(2026, 12, 26, 9, 0, 0, tzinfo=tz).astimezone(timezone.utc)
    occ: list[datetime] = []
    scheduled_locals: list[datetime] = []
    rng = random.Random(101)
    for _ in range(3):
        slot, _ = apply_human_schedule_slot(base, cfg, occupied_utc=occ, rng=rng)
        occ.append(slot)
        scheduled_locals.append(slot.astimezone(tz))

    # 1º e 2º no dia 26 espaçados >= 180 min; 3º rola automaticamente para o dia 27!
    assert scheduled_locals[0].date() == datetime(2026, 12, 26).date()
    assert scheduled_locals[1].date() == datetime(2026, 12, 26).date()
    assert (scheduled_locals[1] - scheduled_locals[0]).total_seconds() >= 180 * 60
    assert scheduled_locals[2].date() == datetime(2026, 12, 27).date()


def test_cross_page_duplicate_and_publish_now_guard():
    cfg = {
        "enabled": True,
        "warmup_mode": False,
        "max_posts_per_day": 2,
        "min_interval_minutes": 90,
        "block_cross_page_duplicate": True,
    }
    now = datetime.now(timezone.utc)
    jobs = [
        {
            "id": "j1",
            "clip_id": "clip_abc",
            "profile_id": "page_1",
            "page_name": "Página 1",
            "platform": "instagram",
            "platforms": ["instagram"],
            "status": "published",
            "published_at": (now - timedelta(minutes=20)).isoformat(),
        }
    ]
    # Mesmo clip em OUTRA página -> bloqueado
    dup = check_cross_page_duplicate("clip_abc", "page_2", jobs, cfg)
    assert dup is not None and dup["page_name"] == "Página 1"
    # Mesmo clip na MESMA página -> permitido por este check
    assert check_cross_page_duplicate("clip_abc", "page_1", jobs, cfg) is None

    # Publicar agora na page_1 após apenas 20 min (mínimo 90 min) -> bloqueado
    guard = check_publish_now_guard("page_1", ["instagram"], jobs, cfg, now_utc=now)
    assert guard["allowed"] is False
    assert "90 min" in guard["reason"]

    # Exportação local de pacote (export_package) -> sempre permitida
    guard_exp = check_publish_now_guard("page_1", ["export_package"], jobs, cfg, now_utc=now)
    assert guard_exp["allowed"] is True


def test_ytdlp_safety_options():
    opts = apply_ytdlp_safety_options(
        {},
        {"enabled": True, "download_cooldown_enabled": True, "download_rate_limit_mbps": 4},
    )
    assert opts["sleep_interval_requests"] == 1
    assert opts["ratelimit"] == 4 * 1024 * 1024


def test_safety_api_endpoints():
    client = TestClient(app)
    r_st = client.get("/api/settings")
    assert r_st.status_code == 200
    assert "safety" in r_st.json()

    r_status = client.get("/api/publish/safety-status?platform=instagram")
    assert r_status.status_code == 200
    body = r_status.json()
    assert "enabled" in body and "today_count" in body and "daily_limit" in body
