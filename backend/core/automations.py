"""Piloto Automático (Automações Pontuais) do ClipForge AI Studio:
Suporta 4 modos completos e organizados, com controle de qualidade, anti-duplicação e agendamento pontual:
  1. radar_reels  -> Busca no Radar com filtro preciso de nicho + fallback resiliente -> Adapta 9:16 -> Publica 1 agora + agenda N a cada X horas
  2. ai_series    -> Cria roteiro inédito (Novela / Retrô 80-90-2000 / Fé / Suspense) -> Renderiza Capítulos 1..N -> Agenda em sequência exata
  3. image_posts  -> Sorteia lugares reais do Mundo/Brasil -> Gera cards 4:5 com fontes reais -> Publica/agenda na Meta a cada X horas
  4. library_drip -> Seleciona vídeos ainda não publicados da Biblioteca -> Gera legendas únicas -> Publica 1 agora + agenda os demais
"""
from __future__ import annotations

import json
import re
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from backend.core.config import CLIPS_DIR, DATA_DIR, ensure_dirs, load_settings

AUTOMATIONS_FILE = DATA_DIR / "automations.json"
_file_lock = threading.Lock()

AUTOMATION_MODES: list[dict[str, str]] = [
    {
        "id": "long_clips",
        "label": "Cortes de Vídeos Longos (IA)",
        "desc": "Busca vídeos longos/podcasts do nicho (ou seus links), transcreve, corta os melhores momentos 9:16 com legendas e agenda.",
    },
    {
        "id": "radar_reels",
        "label": "Busca Automática de Vídeos (Radar)",
        "desc": "Busca vídeos virais do nicho (9:16 ou 16:9), adapta com card/legenda/música e publica 1 agora + agenda os demais.",
    },
    {
        "id": "ai_series",
        "label": "Novelas & Séries IA (Capítulos)",
        "desc": "Cria roteiro completo (Novela, Retrô 80/90/2000, Fé...), renderiza Parte 1, 2, 3... e agenda em sequência exata.",
    },
    {
        "id": "image_posts",
        "label": "Posts de Imagem (Curiosidades)",
        "desc": "Sorteia lugares reais do Brasil/Mundo, gera cards 4:5 verificados com fontes e agenda no Facebook.",
    },
    {
        "id": "url_batch",
        "label": "Fila de Links (Downloader)",
        "desc": "Pega os próximos links inéditos (TikTok, YouTube, IG, FB), baixa limpo, adapta e publica/agenda automaticamente.",
    },
    {
        "id": "library_drip",
        "label": "Fila da Biblioteca (Já Prontos)",
        "desc": "Pega vídeos inéditos já prontos na Biblioteca (Cortes, Adaptados, Séries ou Baixados) e distribui na agenda.",
    },
]

AUTOMATION_PRESETS: list[dict[str, Any]] = [
    {
        "preset_id": "cortes_podcast_diario",
        "name": "Cortes de Podcasts & Entrevistas 9:16 (Auto-busca · 5 cortes · a cada 2h)",
        "badge": "Cortes Longos",
        "mode": "long_clips",
        "platforms": ["instagram"],
        "schedule_type": "daily",
        "run_at_time": "08:00",
        "publish_first_now": True,
        "post_count": 5,
        "post_interval_hours": 2.0,
        "caption_mode": "viral_foreign",
        "config": {
            "niche": "podcasts",
            "source": "auto_resilient",
            "language": "pt",
            "strict_niche": True,
            "preset": "podcast",
            "focus": "cortes polêmicos, insights fortes e histórias virais",
            "clip_min_duration": 20,
            "clip_max_duration": 65,
            "layout": "full",
            "subtitle_enabled": True,
            "apply_page_template": False,
            "custom_urls": "",
        },
    },
    {
        "preset_id": "cortes_fe_pregacao",
        "name": "Cortes Cristãos · Pregações & Mensagens 9:16 (4 cortes · a cada 3h)",
        "badge": "Cortes Fé",
        "mode": "long_clips",
        "platforms": ["instagram"],
        "schedule_type": "daily",
        "run_at_time": "07:00",
        "publish_first_now": True,
        "post_count": 4,
        "post_interval_hours": 3.0,
        "caption_mode": "card_text",
        "config": {
            "niche": "religiao",
            "source": "auto_resilient",
            "language": "pt",
            "strict_niche": True,
            "preset": "general",
            "focus": "mensagens emocionantes de fé, esperança, Bíblia e superação",
            "clip_min_duration": 25,
            "clip_max_duration": 70,
            "layout": "full",
            "subtitle_enabled": True,
            "apply_page_template": False,
            "custom_urls": "",
        },
    },
    {
        "preset_id": "viagens_diario_ig",
        "name": "Viagens Paradisíacas 9:16 · 1 Agora + 8 a cada 1h",
        "badge": "Mais usado",
        "mode": "radar_reels",
        "platforms": ["instagram"],
        "schedule_type": "daily",
        "run_at_time": "09:00",
        "publish_first_now": True,
        "post_count": 9,
        "post_interval_hours": 1.0,
        "caption_mode": "viral_foreign",
        "config": {
            "niche": "viagens",
            "source": "auto_resilient",
            "orientation": "9:16",
            "language": "en",
            "strict_niche": True,
            "min_duration": 8,
            "max_duration": 55,
            "apply_page_template": True,
            "card_theme": "light",
            "auto_viral_header": True,
            "auto_crop_static": True,
            "subtitle_enabled": False,
        },
    },
    {
        "preset_id": "fe_biblia_diario",
        "name": "Religião Cristã · Fé & Bíblia 9:16 (6/dia · a cada 2h)",
        "badge": "Busca Vídeos",
        "mode": "radar_reels",
        "platforms": ["instagram"],
        "schedule_type": "daily",
        "run_at_time": "07:30",
        "publish_first_now": True,
        "post_count": 6,
        "post_interval_hours": 2.0,
        "caption_mode": "card_text",
        "config": {
            "niche": "religiao",
            "source": "auto_resilient",
            "orientation": "9:16",
            "language": "pt",
            "strict_niche": True,
            "min_duration": 8,
            "max_duration": 60,
            "apply_page_template": True,
            "card_theme": "light",
            "auto_viral_header": True,
            "auto_crop_static": True,
            "subtitle_enabled": False,
        },
    },
    {
        "preset_id": "novela_viagens_serie",
        "name": "Série Viagens & Paraísos IA · 4 Capítulos em Sequência (4K Drone)",
        "badge": "Viagens IA",
        "mode": "ai_series",
        "platforms": ["instagram"],
        "schedule_type": "daily",
        "run_at_time": "10:00",
        "publish_first_now": True,
        "post_count": 4,
        "post_interval_hours": 3.0,
        "caption_mode": "viral_foreign",
        "config": {
            "genre": "viagens",
            "premise": "",
            "num_chapters": 4,
            "target_duration": 45,
            "visual_style": "paradise_4k",
            "image_engine": "wan_free_cascade",
            "voice": "pt-BR-ThalitaMultilingualNeural",
            "burn_subtitles": True,
            "show_chapter_badge": True,
        },
    },
    {
        "preset_id": "novela_retro_serie",
        "name": "Série Retrô Brasil 80/90/2000 · 3 Capítulos em Sequência",
        "badge": "Novela / Série",
        "mode": "ai_series",
        "platforms": ["instagram"],
        "schedule_type": "daily",
        "run_at_time": "10:30",
        "publish_first_now": True,
        "post_count": 3,
        "post_interval_hours": 3.0,
        "caption_mode": "viral_foreign",
        "config": {
            "genre": "nostalgia_retro",
            "premise": "",
            "num_chapters": 3,
            "target_duration": 45,
            "visual_style": "vhs_90s",
            "image_engine": "wan_free_cascade",
            "voice": "pt-BR-AntonioNeural",
            "burn_subtitles": True,
            "show_chapter_badge": True,
        },
    },
    {
        "preset_id": "novela_drama_serie",
        "name": "Mini-Novela Drama Emocional IA · 4 Capítulos (a cada 3h)",
        "badge": "Alta Retenção",
        "mode": "ai_series",
        "platforms": ["instagram"],
        "schedule_type": "daily",
        "run_at_time": "11:00",
        "publish_first_now": True,
        "post_count": 4,
        "post_interval_hours": 3.0,
        "caption_mode": "card_text",
        "config": {
            "genre": "novela",
            "premise": "",
            "num_chapters": 4,
            "target_duration": 45,
            "visual_style": "cinematic",
            "image_engine": "wan_free_cascade",
            "voice": "pt-BR-ThalitaMultilingualNeural",
            "burn_subtitles": True,
            "show_chapter_badge": True,
        },
    },
    {
        "preset_id": "humor_cartoon_caloteiro",
        "name": "Humor Caloteiro · Memes Cartoon BR 100% Original (2/dia · Aquecimento)",
        "badge": "0% Copyright",
        "mode": "ai_series",
        "platforms": ["instagram"],
        "schedule_type": "daily",
        "run_at_time": "12:00",
        "publish_first_now": True,
        "post_count": 2,
        "post_interval_hours": 4.0,
        "caption_mode": "card_text",
        "config": {
            "genre": "humor_cartoon",
            "premise": "",
            "num_chapters": 2,
            "target_duration": 25,
            "visual_style": "cartoon_retro_br",
            "image_engine": "wan_free_cascade",
            "voice": "pt-BR-AntonioNeural",
            "burn_subtitles": True,
            "show_chapter_badge": False,
        },
    },
    {
        "preset_id": "curiosidades_mundo_img",
        "name": "Posts de Imagem · Curiosidades do Mundo (🍌 Nano Banana · 4 Posts)",
        "badge": "Nano Banana",
        "mode": "image_posts",
        "platforms": ["facebook"],
        "schedule_type": "daily",
        "run_at_time": "08:30",
        "publish_first_now": True,
        "post_count": 4,
        "post_interval_hours": 4.0,
        "caption_mode": "card_text",
        "config": {
            "country_scope": "WORLD",
            "language": "pt",
            "aspect_ratio": "4:5",
            "badge_color_hex": "#DC2626",
            "image_engine": "gemini_web_pro",
        },
    },
    {
        "preset_id": "downloader_fila_links",
        "name": "Fila de Links (TikTok / YouTube / IG / FB · Baixar + Agendar)",
        "badge": "Downloader",
        "mode": "url_batch",
        "platforms": ["instagram"],
        "schedule_type": "manual",
        "run_at_time": "09:00",
        "publish_first_now": True,
        "post_count": 5,
        "post_interval_hours": 2.0,
        "caption_mode": "viral_foreign",
        "config": {
            "urls_text": "",
            "apply_page_template": True,
            "card_theme": "light",
            "auto_viral_header": True,
            "auto_crop_static": True,
            "subtitle_enabled": False,
        },
    },
    {
        "preset_id": "escoar_biblioteca",
        "name": "Publicar Fila da Biblioteca (1 Agora + 6 a cada 1h · #TV番組)",
        "badge": "Biblioteca",
        "mode": "library_drip",
        "platforms": ["instagram"],
        "schedule_type": "manual",
        "run_at_time": "09:00",
        "publish_first_now": True,
        "post_count": 7,
        "post_interval_hours": 1.0,
        "caption_mode": "viral_foreign",
        "config": {
            "library_filter": "all",
        },
    },
]


def _local_now() -> datetime:
    return datetime.now().astimezone()


def compute_next_run_iso(rule: dict[str, Any], after: datetime | None = None) -> str | None:
    """Calcula exatamente a próxima data/hora de execução (em horário local com fuso) para uma regra."""
    if not rule.get("enabled"):
        return None
    stype = str(rule.get("schedule_type") or "manual").lower()
    if stype == "manual":
        return None

    now = (after or _local_now()).astimezone()

    if stype == "interval_hours":
        hrs = max(1.0, min(168.0, float(rule.get("repeat_every_hours") or 24.0)))
        nxt = (now + timedelta(hours=hrs)).replace(second=0, microsecond=0)
        return nxt.isoformat()

    # daily ou weekdays em horário fixo HH:MM
    raw_time = str(rule.get("run_at_time") or "09:00").strip()
    try:
        hh_s, mm_s = raw_time.split(":", 1)
        hh = max(0, min(23, int(hh_s)))
        mm = max(0, min(59, int(mm_s)))
    except Exception:
        hh, mm = 9, 0

    cand = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if cand <= now + timedelta(seconds=15):
        cand += timedelta(days=1)

    if stype == "weekdays":
        days = rule.get("weekdays") or [0, 1, 2, 3, 4, 5, 6]
        valid_days = {int(d) % 7 for d in days} or {0, 1, 2, 3, 4, 5, 6}
        for _ in range(8):
            if cand.weekday() in valid_days:
                break
            cand += timedelta(days=1)

    return cand.isoformat()


def load_automations() -> list[dict[str, Any]]:
    ensure_dirs()
    with _file_lock:
        if not AUTOMATIONS_FILE.exists():
            return []
        try:
            data = json.loads(AUTOMATIONS_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []


def save_automations(rules: list[dict[str, Any]]) -> None:
    ensure_dirs()
    with _file_lock:
        AUTOMATIONS_FILE.write_text(json.dumps(rules, ensure_ascii=False, indent=2), encoding="utf-8")


def _get_rule(rule_id: str) -> dict[str, Any] | None:
    return next((r for r in load_automations() if r.get("id") == rule_id), None)


def _update_rule_fields(rule_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
    rules = load_automations()
    updated = None
    for idx, r in enumerate(rules):
        if r.get("id") == rule_id:
            rules[idx] = {**r, **patch, "updated_at": _local_now().isoformat()}
            updated = rules[idx]
            break
    if updated is not None:
        save_automations(rules)
    return updated


def create_automation_rule(payload: dict[str, Any]) -> dict[str, Any]:
    settings = load_settings()
    viral = settings.get("viral") or {}
    default_profile_id = viral.get("active_profile_id") or ((viral.get("profiles") or [{}])[0].get("id") if viral.get("profiles") else "")

    mode = str(payload.get("mode") or "radar_reels").strip()
    if mode not in {"long_clips", "radar_reels", "ai_series", "image_posts", "url_batch", "library_drip"}:
        raise ValueError(f"Modo de automação inválido: {mode}")

    platforms = [str(p).lower() for p in (payload.get("platforms") or ["instagram"]) if str(p).strip()]
    if not platforms:
        platforms = ["instagram"]

    rule: dict[str, Any] = {
        "id": f"auto_{uuid.uuid4().hex[:8]}",
        "name": str(payload.get("name") or "Nova Automação").strip()[:100],
        "mode": mode,
        "enabled": bool(payload.get("enabled", False)),
        "profile_id": str(payload.get("profile_id") or default_profile_id or ""),
        "platforms": platforms,
        "schedule_type": str(payload.get("schedule_type") or "manual"),
        "run_at_time": str(payload.get("run_at_time") or "09:00"),
        "weekdays": list(payload.get("weekdays") or [0, 1, 2, 3, 4, 5, 6]),
        "repeat_every_hours": float(payload.get("repeat_every_hours") or 24.0),
        "publish_first_now": bool(payload.get("publish_first_now", True)),
        "post_count": max(1, min(20, int(payload.get("post_count") or 6))),
        "post_interval_hours": max(0.25, min(24.0, float(payload.get("post_interval_hours") or 1.0))),
        "caption_mode": str(payload.get("caption_mode") or "viral_foreign"),
        "schedule_mode": str(payload.get("schedule_mode") or "meta_native"),
        "config": dict(payload.get("config") or {}),
        "created_at": _local_now().isoformat(),
        "updated_at": _local_now().isoformat(),
        "last_run_at": None,
        "next_run_at": None,
        "last_status": "idle",
        "last_summary": "",
        "run_history": [],
    }
    rule["next_run_at"] = compute_next_run_iso(rule)

    rules = load_automations()
    rules.insert(0, rule)
    save_automations(rules)
    return rule


def update_automation_rule(rule_id: str, patch: dict[str, Any]) -> dict[str, Any]:
    rules = load_automations()
    for idx, r in enumerate(rules):
        if r.get("id") == rule_id:
            merged = {**r}
            for k in (
                "name", "mode", "enabled", "profile_id", "platforms",
                "schedule_type", "run_at_time", "weekdays", "repeat_every_hours",
                "publish_first_now", "post_count", "post_interval_hours",
                "caption_mode", "schedule_mode", "config",
            ):
                if k in patch:
                    merged[k] = patch[k]
            merged["post_count"] = max(1, min(20, int(merged.get("post_count") or 6)))
            merged["post_interval_hours"] = max(0.25, min(24.0, float(merged.get("post_interval_hours") or 1.0)))
            merged["next_run_at"] = compute_next_run_iso(merged)
            merged["updated_at"] = _local_now().isoformat()
            rules[idx] = merged
            save_automations(rules)
            return merged
    raise KeyError(f"Automação não encontrada: {rule_id}")


def delete_automation_rule(rule_id: str) -> list[dict[str, Any]]:
    rules = [r for r in load_automations() if r.get("id") != rule_id]
    save_automations(rules)
    return rules


def _collect_used_source_urls() -> set[str]:
    """Coleta todas as URLs já usadas (publicadas, agendadas ou na Biblioteca) para NUNCA repetir vídeos."""
    from backend.core.publisher import get_published_source_urls, load_jobs

    used = set(get_published_source_urls())
    if CLIPS_DIR.exists():
        for jf in CLIPS_DIR.glob("*.json"):
            try:
                d = json.loads(jf.read_text(encoding="utf-8"))
                u = str(d.get("source_url") or "").strip().rstrip("/").lower()
                if u:
                    used.add(u)
            except Exception:
                pass
    for j in load_jobs():
        if j.get("status") in ("published", "scheduled", "scheduled_meta", "publishing"):
            u = str(j.get("source_url") or "").strip().rstrip("/").lower()
            if u:
                used.add(u)
    return used


def _ensure_unique_captions_for_clips(
    clip_ids: list[str],
    caption_mode: str,
    settings: dict[str, Any],
    log_fn,
) -> dict[str, str]:
    """Garante legenda limpa e única para cada clipe (especialmente no modo viral_foreign #TV番組)."""
    from backend.core.viral_combo import generate_viral_foreign_caption

    viral_cfg = settings.get("viral") or {}
    ai_cfg = settings.get("ai") or {}
    base_txt = str(viral_cfg.get("foreign_caption_base_text") or "")
    tag_m = re.match(r"^(#[^\s『「(\[]+)", base_txt.strip())
    expected_tag = tag_m.group(1) if tag_m else ""
    used_themes: list[str] = []
    captions: dict[str, str] = {}

    for cid in clip_ids:
        meta_p = CLIPS_DIR / f"{cid}.json"
        if not meta_p.exists():
            continue
        data = json.loads(meta_p.read_text(encoding="utf-8"))
        if caption_mode in ("viral_foreign", "combined"):
            vc = data.get("viral_caption") or {}
            cur_cap = str(vc.get("caption") or "").strip()
            cur_theme = str(vc.get("theme") or "").strip().upper()
            need_regen = (
                not cur_cap
                or (expected_tag and expected_tag not in cur_cap)
                or (cur_theme and cur_theme in used_themes)
            )
            if need_regen:
                gen = generate_viral_foreign_caption(
                    ai_cfg=ai_cfg,
                    language=str(viral_cfg.get("foreign_caption_language") or "ja"),
                    custom_theme=str(viral_cfg.get("foreign_caption_custom_theme") or ""),
                    recent_themes=used_themes,
                    similarity_percent=int(viral_cfg.get("foreign_caption_similarity") or 75),
                    base_caption=base_txt,
                    themes_pt=viral_cfg.get("foreign_caption_themes_pt") or None,
                )
                data["viral_caption"] = gen
                meta_p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                cur_cap = str(gen.get("caption") or "").strip()
                cur_theme = str(gen.get("theme") or "").strip().upper()
            if cur_theme:
                used_themes.append(cur_theme)
            if caption_mode == "combined":
                pt = (
                    str((data.get("publish_kit") or {}).get("caption") or "").strip()
                    or str((data.get("page_template") or {}).get("header_text") or "").strip()
                )
                captions[cid] = f"{pt}\n\n{cur_cap}".strip() if pt else cur_cap
            else:
                captions[cid] = cur_cap
        elif caption_mode == "card_text":
            pt = str((data.get("page_template") or {}).get("header_text") or "").strip()
            pk = str((data.get("publish_kit") or {}).get("caption") or "").strip()
            captions[cid] = pt or pk or str(data.get("title") or "").strip()
        elif caption_mode == "publish_kit":
            pk = data.get("publish_kit") or {}
            cap = str(pk.get("caption") or "").strip()
            tags = " ".join(pk.get("hashtags") or [])
            captions[cid] = f"{cap}\n\n{tags}".strip() or str(data.get("title") or "").strip()
        else:
            captions[cid] = str(data.get("title") or "").strip()

    log_fn(f"Legendas validadas para {len(captions)} vídeo(s) no modo '{caption_mode}' (sem repetição de temas).")
    return captions


def _dispatch_clips_to_schedule(
    rule: dict[str, Any],
    clip_ids: list[str],
    settings: dict[str, Any],
    log_fn,
) -> dict[str, Any]:
    """Publica o 1º vídeo agora (se publish_first_now=True) e agenda os demais a cada post_interval_hours."""
    from backend.core.publisher import create_publish_jobs

    if not clip_ids:
        return {"published_now": 0, "scheduled": 0, "jobs": []}

    profile_id = rule.get("profile_id") or (settings.get("viral") or {}).get("active_profile_id")
    platforms = rule.get("platforms") or ["instagram"]
    caption_mode = str(rule.get("caption_mode") or "viral_foreign")
    publish_first_now = bool(rule.get("publish_first_now", True))
    interval_h = max(0.25, float(rule.get("post_interval_hours") or 1.0))
    schedule_mode = str(rule.get("schedule_mode") or "meta_native")
    cfg = rule.get("config") or {}

    captions_map = _ensure_unique_captions_for_clips(clip_ids, caption_mode, settings, log_fn)

    # Música opcional configurada na regra
    music_by_clip: dict[str, dict[str, Any]] | None = None
    music_track = str(cfg.get("music_track") or "").strip()
    if music_track:
        music_by_clip = {
            cid: {
                "enabled": True,
                "track": music_track,
                "volume": 0.92 if cfg.get("music_replace_original") else 0.38,
                "replace_original_audio": bool(cfg.get("music_replace_original", False)),
                "audio_name": str(cfg.get("music_audio_name") or ""),
            }
            for cid in clip_ids
        }

    all_jobs: list[dict[str, Any]] = []
    pub_now_count = 0
    sched_count = 0

    if publish_first_now:
        first_id = clip_ids[0]
        rest_ids = clip_ids[1:]
        log_fn(f"Publicando 1º vídeo agora ({first_id}) em {', '.join(p.upper() for p in platforms)}...")
        try:
            j_now = create_publish_jobs(
                clip_ids=[first_id],
                profile_id=profile_id,
                platform=platforms[0],
                platforms=platforms,
                caption_mode=caption_mode,
                captions_by_clip={first_id: captions_map.get(first_id, "")},
                publish_now=True,
                schedule_mode=schedule_mode,
                music_by_clip={first_id: music_by_clip[first_id]} if music_by_clip else None,
            )
            all_jobs.extend(j_now)
            pub_now_count = len([j for j in j_now if j.get("status") in ("published", "publishing")])
            for j in j_now:
                if j.get("status") == "error":
                    log_fn(f"Aviso ao publicar 1º vídeo ({j.get('platform')}): {j.get('error')}")
                else:
                    log_fn(f"✓ 1º vídeo disparado ({j.get('platform').upper()} · status={j.get('status')}).")
        except ValueError as safe_exc:
            # Se o Modo Proteção segurou o disparo imediato (ex.: teto diário ou intervalo mínimo),
            # move o 1º vídeo automaticamente para o próximo horário seguro na fila!
            log_fn(f"🛡️ {safe_exc} — movendo 1º vídeo para agendamento automático no próximo horário seguro.")
            rest_ids = list(clip_ids)
    else:
        rest_ids = list(clip_ids)

    if rest_ids:
        first_slot = (_local_now() + timedelta(hours=interval_h)).replace(second=0, microsecond=0)
        log_fn(
            f"Agendando {len(rest_ids)} vídeo(s) a cada {interval_h:g}h começando às {first_slot.strftime('%H:%M')}..."
        )
        j_sched = create_publish_jobs(
            clip_ids=rest_ids,
            profile_id=profile_id,
            platform=platforms[0],
            platforms=platforms,
            caption_mode=caption_mode,
            captions_by_clip={cid: captions_map.get(cid, "") for cid in rest_ids},
            scheduled_for=first_slot.strftime("%Y-%m-%dT%H:%M"),
            interval_hours=interval_h,
            publish_now=False,
            schedule_mode=schedule_mode,
            music_by_clip={cid: music_by_clip[cid] for cid in rest_ids} if music_by_clip else None,
        )
        all_jobs.extend(j_sched)
        sched_count = len([j for j in j_sched if j.get("status") in ("scheduled", "scheduled_meta")])
        log_fn(f"✓ {sched_count} post(s) agendado(s) com sucesso!")

    return {"published_now": pub_now_count, "scheduled": sched_count, "jobs": all_jobs}


def _execute_radar_reels(rule: dict[str, Any], settings: dict[str, Any], log_fn) -> dict[str, Any]:
    """Modo 1: Busca filtrada no Radar (com failover resiliente) -> Adapta 9:16 -> Publica/Agenda."""
    from backend.core.auto_crop import detect_active_video_box
    from backend.core.composer import render_clip
    from backend.core.media_intake import download_media, probe_video
    from backend.core.viral_combo import generate_viral_card_headline, generate_viral_foreign_caption
    from backend.core.viral_radar import search_viral_videos

    cfg = rule.get("config") or {}
    niche = str(cfg.get("niche") or "viagens")
    source_pref = str(cfg.get("source") or "auto_resilient")
    orient = str(cfg.get("orientation") or "9:16")
    lang = str(cfg.get("language") or "pt")
    strict_niche = bool(cfg.get("strict_niche", True))
    min_dur = max(3, int(cfg.get("min_duration") or 8))
    max_dur = max(15, int(cfg.get("max_duration") or 60))
    target_count = max(1, min(20, int(rule.get("post_count") or 6)))
    apply_tpl = bool(cfg.get("apply_page_template", True))
    card_theme = str(cfg.get("card_theme") or "light")
    auto_header = bool(cfg.get("auto_viral_header", True))
    auto_crop = bool(cfg.get("auto_crop_static", True))

    viral_cfg = settings.get("viral") or {}
    ai_cfg = settings.get("ai") or {}
    profiles = viral_cfg.get("profiles") or []
    profile_id = rule.get("profile_id") or viral_cfg.get("active_profile_id")
    active_prof = next((p for p in profiles if p.get("id") == profile_id), profiles[0] if profiles else None)

    used_urls = _collect_used_source_urls()
    log_fn(f"Buscando {target_count} vídeos inéditos do nicho '{niche}' ({orient}, filtro preciso={'ON' if strict_niche else 'OFF'})...")

    # Estratégia resiliente: busca fontes em ordem para nunca falhar se uma plataforma exigir cookies
    if source_pref == "auto_resilient":
        source_plan = [("all", lang), ("dailymotion", "en" if niche == "viagens" else lang), ("dailymotion", "pt")]
    else:
        source_plan = [(source_pref, lang)]

    candidates: list[dict[str, Any]] = []
    seen_cand: set[str] = set(used_urls)

    for src, s_lang in source_plan:
        for page in (1, 2):
            try:
                res = search_viral_videos(
                    niche=niche,
                    source=src,
                    orientation=orient,
                    sort_by="views",
                    strict_niche=strict_niche,
                    language=s_lang,
                    max_duration=max_dur,
                    limit=max(25, target_count * 3),
                    page=page,
                )
                for it in res.get("items") or []:
                    u = str(it.get("url") or "").strip()
                    norm = u.rstrip("/").lower()
                    dur = it.get("duration")
                    if not u or norm in seen_cand:
                        continue
                    if dur is not None and (int(dur) < min_dur or int(dur) > max_dur):
                        continue
                    seen_cand.add(norm)
                    candidates.append(it)
            except Exception as exc:
                log_fn(f"Aviso ao consultar fonte '{src}' ({s_lang}): {str(exc)[:100]}")
            if len(candidates) >= target_count * 3:
                break
        if len(candidates) >= target_count * 3:
            break

    log_fn(f"Pool filtrado: {len(candidates)} candidato(s) inéditos e dentro do nicho '{niche}'.")
    if not candidates:
        raise RuntimeError(f"Nenhum vídeo inédito encontrado para o nicho '{niche}' ({orient}).")

    created_ids: list[str] = []
    recent_headers: list[str] = []
    recent_themes: list[str] = []
    failed_attempts = 0

    for cand in candidates:
        if len(created_ids) >= target_count:
            break
        url = str(cand["url"])
        try:
            log_fn(f"[{len(created_ids) + 1}/{target_count}] Baixando ({cand.get('platform', '').upper()}): {str(cand.get('title', ''))[:55]}...")
            src_path = download_media(url)
            info = probe_video(src_path)
            dur = float(info.get("duration") or 0.0)
            if dur < min_dur or (max_dur > 0 and dur > max_dur + 8):
                log_fn(f"Pulando vídeo fora da duração ({dur:.1f}s).")
                continue

            crop_box = detect_active_video_box(src_path) if auto_crop else None
            header_txt = ""
            if apply_tpl and auto_header:
                hl = generate_viral_card_headline(
                    source_title=str(cand.get("title") or src_path.stem),
                    niche=niche,
                    ai_cfg=ai_cfg,
                    exclude_recent=recent_headers,
                )
                header_txt = str(hl.get("headline") or "").strip() if isinstance(hl, dict) else str(hl or "").strip()
                if header_txt:
                    recent_headers.append(header_txt)

            page_tpl = None
            if apply_tpl and active_prof:
                page_tpl = {
                    "profile": active_prof,
                    "header_text": header_txt,
                    "text_align": "center",
                    "font_size": 56,
                    "card_theme": card_theme,
                }

            vc = None
            if rule.get("caption_mode") in ("viral_foreign", "combined") or viral_cfg.get("foreign_caption_enabled"):
                vc = generate_viral_foreign_caption(
                    ai_cfg=ai_cfg,
                    language=str(viral_cfg.get("foreign_caption_language") or "ja"),
                    custom_theme=str(viral_cfg.get("foreign_caption_custom_theme") or ""),
                    recent_themes=recent_themes,
                    similarity_percent=int(viral_cfg.get("foreign_caption_similarity") or 75),
                    base_caption=str(viral_cfg.get("foreign_caption_base_text") or ""),
                    themes_pt=viral_cfg.get("foreign_caption_themes_pt") or None,
                )
                if vc and vc.get("theme"):
                    recent_themes.append(str(vc["theme"]))

            subtitles_on = bool(cfg.get("subtitle_enabled", False))
            segments: list[dict[str, Any]] = []
            if subtitles_on:
                try:
                    from backend.core.subtitles import build_review_segments
                    from backend.core.transcriber import transcribe_video

                    tr = transcribe_video(src_path, settings)
                    words = tr.get("words") or []
                    if words:
                        segments = build_review_segments(words, clip_start=0.0)
                except Exception as sub_exc:
                    log_fn(f"Aviso nas legendas automáticas (seguindo sem legenda): {str(sub_exc)[:90]}")

            clip_id = f"clip_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
            render_clip(
                source_video=src_path,
                clip_id=clip_id,
                start=0.0,
                end=dur,
                segments=segments,
                studio_cfg={**settings.get("studio", {}), "layout": "full", "subtitle_enabled": bool(subtitles_on and segments)},
                brand_cfg={"enabled": False},
                metadata={
                    "title": str(cand.get("title") or src_path.stem)[:120],
                    "reason": f"Piloto Automático ({niche})",
                    "score": int(cand.get("viral_score") or 90),
                    "mode": "full_video",
                    "source_url": url,
                },
                page_template=page_tpl,
                source_crop_box=crop_box,
                viral_caption=vc,
            )
            out_mp4 = CLIPS_DIR / f"{clip_id}.mp4"
            if out_mp4.exists() and out_mp4.stat().st_size > 40_000:
                created_ids.append(clip_id)
                log_fn(f"✓ Vídeo {len(created_ids)}/{target_count} pronto: {clip_id} ({dur:.1f}s)")
        except Exception as exc:
            failed_attempts += 1
            log_fn(f"Candidato ignorado ({cand.get('platform')}): {str(exc)[:110]} — tentando próximo...")
            if failed_attempts >= 12 and not created_ids:
                break

    if not created_ids:
        raise RuntimeError("Não foi possível adaptar nenhum vídeo nesta rodada (verifique cookies/fontes).")

    dispatch = _dispatch_clips_to_schedule(rule, created_ids, settings, log_fn)
    return {
        "created_clips": created_ids,
        "published_now": dispatch["published_now"],
        "scheduled": dispatch["scheduled"],
        "summary": f"{len(created_ids)} vídeo(s) do nicho '{niche}' criados · {dispatch['published_now']} publicado(s) agora · {dispatch['scheduled']} agendado(s).",
    }


def _execute_ai_series(rule: dict[str, Any], settings: dict[str, Any], log_fn) -> dict[str, Any]:
    """Modo 2: Cria roteiro inédito de Novela/Série IA -> Renderiza Capítulos 1..N -> Agenda em sequência exata."""
    from backend.core.ai_video_studio import (
        READY_PROMPTS,
        generate_series_script,
        pick_random_retro_prompt,
        render_series_chapter,
        suggest_series_ideas,
    )

    cfg = rule.get("config") or {}
    genre = str(cfg.get("genre") or "novela")
    num_chapters = max(1, min(8, int(cfg.get("num_chapters") or rule.get("post_count") or 3)))
    target_duration = max(25, min(75, int(cfg.get("target_duration") or 45)))
    default_style = "paradise_4k" if genre == "viagens" else ("vhs_90s" if genre == "nostalgia_retro" else "cinematic")
    visual_style = str(cfg.get("visual_style") or default_style)
    image_engine = str(cfg.get("image_engine") or "auto")
    voice = str(cfg.get("voice") or "pt-BR-AntonioNeural")
    burn_subs = bool(cfg.get("burn_subtitles", True))
    show_badge = bool(cfg.get("show_chapter_badge", True))
    premise = str(cfg.get("premise") or "").strip()

    ai_cfg = settings.get("ai") or {}
    if not premise:
        if genre == "nostalgia_retro":
            picked = pick_random_retro_prompt(category="all", decade="all", use_ai=False, ai_cfg=ai_cfg)
            premise = str(picked.get("premise") or picked.get("title") or "Memórias nostálgicas dos anos 90 no Brasil")
            log_fn(f"Tema Retrô sorteado automaticamente: {picked.get('title')}")
        elif genre == "viagens":
            import random
            travel_pool = [p for p in READY_PROMPTS if p.get("genre") == "viagens"]
            ideas = suggest_series_ideas(genre="viagens", language="pt", ai_cfg=ai_cfg)
            if ideas:
                premise = str((ideas[0].get("premise") if isinstance(ideas[0], dict) else ideas[0]))
            elif travel_pool:
                picked_t = random.choice(travel_pool)
                premise = str(picked_t.get("premise") or picked_t.get("title"))
            else:
                premise = "Os 4 paraísos escondidos na Terra com águas tão cristalinas que parecem irreais."
            log_fn(f"Premissa de Viagens selecionada automaticamente: {premise[:85]}...")
        else:
            ideas = suggest_series_ideas(genre=genre, language="pt", ai_cfg=ai_cfg)
            premise = str((ideas[0].get("premise") if isinstance(ideas[0], dict) else ideas[0])) if ideas else f"História envolvente de {genre} em capítulos com reviravoltas."
            log_fn(f"Premissa gerada pela IA para '{genre}': {premise[:85]}...")

    log_fn(f"Escrevendo roteiro completo de {num_chapters} capítulo(s) ({genre})...")
    series = generate_series_script(
        premise=premise,
        genre=genre,
        num_chapters=num_chapters,
        target_duration=target_duration,
        language="pt",
        visual_style=visual_style,
        cta_mode="follow_next",
        ai_cfg=ai_cfg,
    )
    log_fn(f"Roteiro pronto: '{series.get('series_title') or series.get('title')}' ({len(series.get('chapters') or [])} capítulos).")

    created_ids: list[str] = []
    for ch in series.get("chapters") or []:
        ch_num = int(ch.get("chapter_number") or len(created_ids) + 1)
        log_fn(f"Renderizando Capítulo {ch_num}/{num_chapters}: {ch.get('title', '')}...")
        rec = render_series_chapter(
            series=series,
            chapter_number=ch_num,
            voice=voice,
            image_engine=image_engine,
            burn_subtitles=burn_subs,
            show_chapter_badge=show_badge,
        )
        created_ids.append(rec["id"])
        log_fn(f"✓ Capítulo {ch_num} pronto na Biblioteca ({rec['id']}).")

    if not created_ids:
        raise RuntimeError("Nenhum capítulo da série foi renderizado.")

    dispatch = _dispatch_clips_to_schedule(rule, created_ids, settings, log_fn)
    series_name = series.get("series_title") or series.get("title") or "Série IA"
    return {
        "series_id": series.get("id"),
        "series_title": series_name,
        "created_clips": created_ids,
        "published_now": dispatch["published_now"],
        "scheduled": dispatch["scheduled"],
        "summary": f"Série '{series_name}' ({len(created_ids)} capítulos em sequência) · {dispatch['published_now']} publicado agora · {dispatch['scheduled']} agendados.",
    }


def _execute_image_posts(rule: dict[str, Any], settings: dict[str, Any], log_fn) -> dict[str, Any]:
    """Modo 3: Sorteia lugares reais -> Gera Posts de Imagem 4:5 com fontes -> Publica/Agenda no Facebook."""
    from backend.core.config import IMAGE_POSTS_DIR
    from backend.core.image_posts import create_place_image_post, list_image_posts, save_image_post
    from backend.core.publisher import _find_profile, _publish_proxy_context, publish_facebook_page_photo
    from backend.core.world_places import pick_random_world_place

    cfg = rule.get("config") or {}
    scope = str(cfg.get("country_scope") or "WORLD").upper()
    lang = "pt" if scope == "BR" else str(cfg.get("language") or "pt")
    aspect = str(cfg.get("aspect_ratio") or "4:5")
    badge_color = str(cfg.get("badge_color_hex") or "#DC2626")
    image_engine = str(cfg.get("image_engine") or "auto")
    count = max(1, min(12, int(rule.get("post_count") or 4)))
    publish_first_now = bool(rule.get("publish_first_now", True))
    interval_h = max(0.5, float(rule.get("post_interval_hours") or 4.0))

    viral_cfg = settings.get("viral") or {}
    ai_cfg = settings.get("ai") or {}
    profile_id = rule.get("profile_id") or viral_cfg.get("active_profile_id")
    profile = _find_profile(profile_id)
    handle = str((profile or {}).get("handle") or "@suapagina")
    fb_id = str((profile or {}).get("fb_page_id") or "").strip()
    fb_tok = str((profile or {}).get("fb_access_token") or (profile or {}).get("meta_access_token") or "").strip()

    existing_places = [str(p.get("place_name") or "") for p in list_image_posts()]
    created_posts: list[dict[str, Any]] = []
    pub_now = 0
    sched = 0

    for idx in range(count):
        place = pick_random_world_place(
            continent_id="BR" if scope == "BR" else "ALL",
            exclude_places=existing_places,
            ai_cfg=ai_cfg,
        )
        p_name = str(place.get("place") or place.get("place_name") or "Brasil").strip()
        p_region = str(place.get("region") or place.get("region_hint") or "").strip()
        p_topic = str(place.get("topic") or place.get("topic_hint") or "").strip()
        cc = str(place.get("country_code") or ("BR" if scope == "BR" else "")).upper()
        eff_scope = "BR" if (scope == "BR" or cc == "BR") else "WORLD"
        eff_lang = "pt" if eff_scope == "BR" else lang
        existing_places.append(p_name)

        log_fn(f"[{idx + 1}/{count}] Criando Post de Imagem verificado: {p_name} ({p_region or eff_scope})...")
        post = create_place_image_post(
            place_name=p_name,
            region_hint=p_region,
            topic_hint=p_topic,
            country_scope=eff_scope,
            language=eff_lang,
            page_handle=handle,
            aspect_ratio=aspect,
            badge_color_hex=badge_color,
            image_engine=image_engine,
            ai_cfg=ai_cfg,
        )
        created_posts.append(post)

        is_now = publish_first_now and idx == 0
        sched_dt = None
        sched_ts: int | None = None
        if not is_now:
            offset_h = interval_h * (idx if publish_first_now else idx + 1)
            sched_dt = (_local_now() + timedelta(hours=offset_h)).replace(second=0, microsecond=0)
            sched_ts = int(sched_dt.astimezone(timezone.utc).timestamp())

        # Modo Nano Banana Browser (ou se não houve imagem real válida): coloca na Fila de Captura Nano Banana
        # SEM jamais publicar placeholder ou imagem nada a ver na Meta!
        if image_engine == "gemini_web_pro" or post.get("image_engine") in ("awaiting_nano_banana", "placeholder"):
            post["awaiting_nano_banana"] = True
            post["planned_profile_id"] = (profile or {}).get("id")
            post["planned_publish_now"] = bool(is_now)
            post["planned_scheduled_for"] = sched_dt.isoformat() if sched_dt else None
            save_image_post(post)
            slot_txt = "publicar agora" if is_now else f"agendar {sched_dt.strftime('%d/%m %H:%M')}"
            log_fn(f"🍌 Post '{p_name}' pronto na Fila Nano Banana ({slot_txt}) — clique em Gerar no Gemini PRO!")
            continue

        # Publica ou agenda nativamente no Facebook Page se configurado
        if fb_id and fb_tok and "facebook" in (rule.get("platforms") or ["facebook"]):
            try:
                card_jpg = IMAGE_POSTS_DIR / f"{post['id']}_card.jpg"
                with _publish_proxy_context(profile):
                    remote_id = publish_facebook_page_photo(
                        image_path=card_jpg,
                        caption=str(post.get("caption") or ""),
                        fb_page_id=fb_id,
                        access_token=fb_tok,
                        scheduled_publish_time=sched_ts,
                    )
                post["meta_remote_id"] = remote_id
                post["meta_profile_id"] = (profile or {}).get("id")
                plats = set(post.get("published_platforms") or [])
                plats.add("facebook")
                post["published_platforms"] = sorted(plats)
                if is_now:
                    post["published"] = True
                    post["scheduled_meta"] = False
                    post["published_at"] = datetime.now(timezone.utc).isoformat()
                    pub_now += 1
                    log_fn(f"✓ Post '{p_name}' publicado agora no Facebook (ID: {remote_id})!")
                else:
                    post["published"] = False
                    post["scheduled_meta"] = True
                    post["scheduled_for"] = sched_dt.isoformat() if sched_dt else None
                    sched += 1
                    log_fn(f"✓ Post '{p_name}' agendado na Meta para {sched_dt.strftime('%d/%m %H:%M')} (ID: {remote_id})!")
                save_image_post(post)
            except Exception as exc:
                log_fn(f"Post '{p_name}' salvo localmente (envio Meta falhou: {str(exc)[:110]}).")
        else:
            log_fn(f"✓ Post '{p_name}' salvo em Posts de Imagem (sem token Facebook ativo na página).")

    awaiting_nb = len([p for p in created_posts if p.get("awaiting_nano_banana")])
    if awaiting_nb:
        summary_msg = (
            f"{len(created_posts)} post(s) criados na Fila Nano Banana — abra no Gemini PRO (1 clique) para capturar e agendar na Meta!"
        )
    else:
        summary_msg = f"{len(created_posts)} post(s) de imagem gerados · {pub_now} publicado agora · {sched} agendados na Meta."

    return {
        "created_posts": [p["id"] for p in created_posts],
        "published_now": pub_now,
        "scheduled": sched,
        "awaiting_nano_banana": awaiting_nb,
        "summary": summary_msg,
    }


def _execute_long_clips(rule: dict[str, Any], settings: dict[str, Any], log_fn) -> dict[str, Any]:
    """Modo 0: Cortes Automáticos de Vídeos Longos (Podcasts, Pregações, Entrevistas, Lives).
    Busca vídeo longo inédito do nicho (ou usa links fornecidos) -> Whisper -> Curadoria IA -> Cortes 9:16 -> Agenda.
    """
    from backend.core.composer import render_clip
    from backend.core.curator import curate_moments
    from backend.core.media_intake import download_media, probe_video
    from backend.core.subtitles import build_review_segments
    from backend.core.transcriber import transcribe_video
    from backend.core.viral_combo import generate_publish_kit, generate_viral_foreign_caption
    from backend.core.viral_radar import search_viral_videos

    cfg = rule.get("config") or {}
    niche = str(cfg.get("niche") or "podcasts")
    source_pref = str(cfg.get("source") or "auto_resilient")
    lang = str(cfg.get("language") or "pt")
    strict_niche = bool(cfg.get("strict_niche", True))
    preset = str(cfg.get("preset") or "podcast")
    focus = str(cfg.get("focus") or "").strip()
    max_clips = max(1, min(12, int(rule.get("post_count") or 5)))
    clip_min_dur = max(10.0, float(cfg.get("clip_min_duration") or 20.0))
    clip_max_dur = max(clip_min_dur + 10.0, float(cfg.get("clip_max_duration") or 65.0))
    layout = str(cfg.get("layout") or "full")
    subtitles_on = bool(cfg.get("subtitle_enabled", True))
    apply_tpl = bool(cfg.get("apply_page_template", False))
    card_theme = str(cfg.get("card_theme") or "light")

    viral_cfg = settings.get("viral") or {}
    ai_cfg = settings.get("ai") or {}
    profiles = viral_cfg.get("profiles") or []
    profile_id = rule.get("profile_id") or viral_cfg.get("active_profile_id")
    active_prof = next((p for p in profiles if p.get("id") == profile_id), profiles[0] if profiles else None)

    used_urls = _collect_used_source_urls()

    # 1) Links manuais (se fornecidos) OU busca automática de vídeos longos do nicho
    raw_custom = str(cfg.get("custom_urls") or "").strip()
    candidate_urls: list[dict[str, Any]] = []
    if raw_custom:
        for line in raw_custom.splitlines():
            u = line.strip()
            if u.startswith("http") and u.rstrip("/").lower() not in used_urls:
                candidate_urls.append({"url": u, "title": u, "platform": "custom"})
        log_fn(f"Fila manual de vídeos longos: {len(candidate_urls)} link(s) ainda não cortados.")
    else:
        log_fn(f"Buscando vídeos longos inéditos (16:9) do nicho '{niche}' (idioma={lang})...")
        if source_pref == "auto_resilient":
            plan = [("all", lang), ("dailymotion", lang), ("dailymotion", "en")]
        else:
            plan = [(source_pref, lang)]
        seen = set(used_urls)
        for src, s_lang in plan:
            try:
                res = search_viral_videos(
                    niche=niche,
                    source=src,
                    orientation="16:9",
                    sort_by="views",
                    strict_niche=strict_niche,
                    language=s_lang,
                    max_duration=5400,
                    limit=25,
                    page=1,
                )
                for it in res.get("items") or []:
                    u = str(it.get("url") or "").strip()
                    norm = u.rstrip("/").lower()
                    dur = it.get("duration")
                    if not u or norm in seen:
                        continue
                    # Precisa ter duração suficiente para gerar cortes (pelo menos 90s)
                    if dur is not None and int(dur) < 90:
                        continue
                    seen.add(norm)
                    candidate_urls.append(it)
            except Exception as exc:
                log_fn(f"Aviso ao buscar vídeos longos em '{src}': {str(exc)[:100]}")
            if len(candidate_urls) >= 8:
                break

    if not candidate_urls:
        raise RuntimeError(f"Nenhum vídeo longo inédito encontrado para o nicho '{niche}'.")

    # 2) Baixa o primeiro vídeo longo válido e faz transcrição + curadoria IA
    chosen_src: Path | None = None
    chosen_cand: dict[str, Any] | None = None
    meta: dict[str, Any] = {}
    for cand in candidate_urls[:6]:
        try:
            log_fn(f"Baixando vídeo longo ({cand.get('platform', '').upper()}): {str(cand.get('title', ''))[:60]}...")
            p = download_media(str(cand["url"]))
            m = probe_video(p)
            if float(m.get("duration") or 0) < max(45.0, clip_min_dur + 10.0):
                log_fn(f"Pulando vídeo curto demais para cortes ({m.get('duration', 0):.1f}s).")
                continue
            chosen_src, chosen_cand, meta = p, cand, m
            break
        except Exception as exc:
            log_fn(f"Candidato longo ignorado: {str(exc)[:100]} — tentando próximo...")

    if not chosen_src or not chosen_cand:
        raise RuntimeError("Não foi possível baixar nenhum vídeo longo válido nesta rodada.")

    log_fn(f"Vídeo longo pronto ({meta['duration']:.0f}s). Iniciando transcrição Whisper...")
    transcript = transcribe_video(chosen_src, settings)
    words = transcript.get("words") or []
    if not words:
        raise RuntimeError("A transcrição não detectou falas no vídeo longo escolhido.")

    log_fn(f"Curadoria IA selecionando até {max_clips} momentos virais ({clip_min_dur:.0f}s–{clip_max_dur:.0f}s)...")
    moments = curate_moments(
        words=words,
        duration=float(meta["duration"]),
        ai_cfg=ai_cfg,
        preset=preset,
        focus=focus,
        max_clips=max_clips,
        min_duration=clip_min_dur,
        max_duration=clip_max_dur,
        skip_start=0.0,
    )
    if not moments:
        raise RuntimeError("A IA não encontrou momentos virais suficientes neste vídeo longo.")

    created_ids: list[str] = []
    recent_themes: list[str] = []
    for idx, moment in enumerate(moments[:max_clips], start=1):
        start_t = float(moment["start"])
        end_t = float(moment["end"])
        title = str(moment.get("title") or f"Corte {idx}")[:120]
        log_fn(f"Renderizando corte {idx}/{len(moments[:max_clips])}: {title} ({end_t - start_t:.1f}s)...")

        clip_words = [
            w for w in words
            if start_t <= ((float(w["start"]) + float(w["end"])) / 2.0) <= end_t
        ]
        segments = build_review_segments(clip_words, clip_start=start_t) if subtitles_on else []

        page_tpl = None
        if apply_tpl and active_prof:
            page_tpl = {
                "profile": active_prof,
                "header_text": title,
                "text_align": "center",
                "font_size": 54,
                "card_theme": card_theme,
            }

        publish_kit = None
        if rule.get("caption_mode") in ("publish_kit", "combined"):
            clip_txt = " ".join(s.get("text", "") for s in segments) or title
            publish_kit = generate_publish_kit(
                transcript_text=clip_txt,
                clip_title=title,
                ai_cfg=ai_cfg,
                language=lang,
            )

        vc = None
        if rule.get("caption_mode") in ("viral_foreign", "combined") or viral_cfg.get("foreign_caption_enabled"):
            vc = generate_viral_foreign_caption(
                ai_cfg=ai_cfg,
                language=str(viral_cfg.get("foreign_caption_language") or "ja"),
                custom_theme=str(viral_cfg.get("foreign_caption_custom_theme") or ""),
                recent_themes=recent_themes,
                similarity_percent=int(viral_cfg.get("foreign_caption_similarity") or 75),
                base_caption=str(viral_cfg.get("foreign_caption_base_text") or ""),
                themes_pt=viral_cfg.get("foreign_caption_themes_pt") or None,
            )
            if vc and vc.get("theme"):
                recent_themes.append(str(vc["theme"]))

        clip_id = f"clip_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        render_clip(
            source_video=chosen_src,
            clip_id=clip_id,
            start=start_t,
            end=end_t,
            segments=segments,
            studio_cfg={**settings.get("studio", {}), "layout": layout, "subtitle_enabled": bool(subtitles_on and segments)},
            brand_cfg=settings.get("brand", {"enabled": False}),
            metadata={
                "title": title,
                "reason": str(moment.get("reason") or f"Corte IA ({niche})"),
                "score": int(moment.get("score") or 90),
                "mode": "clips",
                "source_url": str(chosen_cand["url"]),
            },
            page_template=page_tpl,
            publish_kit=publish_kit,
            viral_caption=vc,
        )
        out_mp4 = CLIPS_DIR / f"{clip_id}.mp4"
        if out_mp4.exists() and out_mp4.stat().st_size > 40_000:
            created_ids.append(clip_id)
            log_fn(f"✓ Corte {idx} pronto na Biblioteca ({clip_id}).")

    if not created_ids:
        raise RuntimeError("Nenhum corte foi renderizado com sucesso.")

    dispatch = _dispatch_clips_to_schedule(rule, created_ids, settings, log_fn)
    return {
        "created_clips": created_ids,
        "published_now": dispatch["published_now"],
        "scheduled": dispatch["scheduled"],
        "summary": f"{len(created_ids)} corte(s) 9:16 gerados de vídeo longo ({niche}) · {dispatch['published_now']} publicado agora · {dispatch['scheduled']} agendados.",
    }


def _execute_url_batch(rule: dict[str, Any], settings: dict[str, Any], log_fn) -> dict[str, Any]:
    """Modo 5: Fila de Links (Downloader Automático — TikTok, YouTube, Instagram, Facebook).
    Pega os próximos N links ainda não usados da fila -> Baixa limpo -> Adapta (opcional) -> Publica/Agenda.
    """
    from backend.core.auto_crop import detect_active_video_box
    from backend.core.composer import render_clip
    from backend.core.media_intake import download_media, probe_video
    from backend.core.viral_combo import generate_viral_card_headline, generate_viral_foreign_caption

    cfg = rule.get("config") or {}
    raw_urls = str(cfg.get("urls_text") or "").strip()
    target_count = max(1, min(20, int(rule.get("post_count") or 5)))
    apply_tpl = bool(cfg.get("apply_page_template", True))
    card_theme = str(cfg.get("card_theme") or "light")
    auto_header = bool(cfg.get("auto_viral_header", True))
    auto_crop = bool(cfg.get("auto_crop_static", True))
    subtitles_on = bool(cfg.get("subtitle_enabled", False))

    viral_cfg = settings.get("viral") or {}
    ai_cfg = settings.get("ai") or {}
    profiles = viral_cfg.get("profiles") or []
    profile_id = rule.get("profile_id") or viral_cfg.get("active_profile_id")
    active_prof = next((p for p in profiles if p.get("id") == profile_id), profiles[0] if profiles else None)

    used_urls = _collect_used_source_urls()
    pending_urls: list[str] = []
    seen = set(used_urls)
    for line in raw_urls.splitlines():
        u = line.strip()
        norm = u.rstrip("/").lower()
        if u.startswith("http") and norm not in seen:
            seen.add(norm)
            pending_urls.append(u)

    if not pending_urls:
        raise RuntimeError("Nenhum link inédito pendente na fila. Cole novos links (1 por linha) nesta automação.")

    log_fn(f"Fila de Links: {len(pending_urls)} link(s) inédito(s) encontrados. Processando até {target_count}...")
    created_ids: list[str] = []
    recent_headers: list[str] = []
    recent_themes: list[str] = []

    for url in pending_urls:
        if len(created_ids) >= target_count:
            break
        try:
            log_fn(f"[{len(created_ids) + 1}/{target_count}] Baixando link: {url[:65]}...")
            src_path = download_media(url)
            info = probe_video(src_path)
            dur = float(info.get("duration") or 0.0)
            if dur < 2.0:
                log_fn("Pulando mídia inválida ou sem duração.")
                continue

            crop_box = detect_active_video_box(src_path) if auto_crop else None
            header_txt = ""
            if apply_tpl and auto_header:
                hl = generate_viral_card_headline(
                    source_title=src_path.stem,
                    niche=str((active_prof or {}).get("theme") or "geral"),
                    ai_cfg=ai_cfg,
                    exclude_recent=recent_headers,
                )
                header_txt = str(hl.get("headline") or "").strip() if isinstance(hl, dict) else str(hl or "").strip()
                if header_txt:
                    recent_headers.append(header_txt)

            page_tpl = None
            if apply_tpl and active_prof:
                page_tpl = {
                    "profile": active_prof,
                    "header_text": header_txt,
                    "text_align": "center",
                    "font_size": 56,
                    "card_theme": card_theme,
                }

            segments: list[dict[str, Any]] = []
            if subtitles_on:
                try:
                    from backend.core.subtitles import build_review_segments
                    from backend.core.transcriber import transcribe_video

                    tr = transcribe_video(src_path, settings)
                    words = tr.get("words") or []
                    if words:
                        segments = build_review_segments(words, clip_start=0.0)
                except Exception:
                    pass

            vc = None
            if rule.get("caption_mode") in ("viral_foreign", "combined") or viral_cfg.get("foreign_caption_enabled"):
                vc = generate_viral_foreign_caption(
                    ai_cfg=ai_cfg,
                    language=str(viral_cfg.get("foreign_caption_language") or "ja"),
                    custom_theme=str(viral_cfg.get("foreign_caption_custom_theme") or ""),
                    recent_themes=recent_themes,
                    similarity_percent=int(viral_cfg.get("foreign_caption_similarity") or 75),
                    base_caption=str(viral_cfg.get("foreign_caption_base_text") or ""),
                    themes_pt=viral_cfg.get("foreign_caption_themes_pt") or None,
                )
                if vc and vc.get("theme"):
                    recent_themes.append(str(vc["theme"]))

            clip_id = f"clip_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
            render_clip(
                source_video=src_path,
                clip_id=clip_id,
                start=0.0,
                end=dur,
                segments=segments,
                studio_cfg={**settings.get("studio", {}), "layout": "full", "subtitle_enabled": bool(subtitles_on and segments)},
                brand_cfg={"enabled": False},
                metadata={
                    "title": header_txt or src_path.stem[:100],
                    "reason": "Piloto Automático (Fila de Links)",
                    "score": 92,
                    "mode": "downloaded",
                    "source_url": url,
                },
                page_template=page_tpl,
                source_crop_box=crop_box,
                viral_caption=vc,
            )
            out_mp4 = CLIPS_DIR / f"{clip_id}.mp4"
            if out_mp4.exists() and out_mp4.stat().st_size > 40_000:
                created_ids.append(clip_id)
                log_fn(f"✓ Link {len(created_ids)}/{target_count} pronto na Biblioteca ({clip_id}).")
        except Exception as exc:
            log_fn(f"Falha no link ({str(exc)[:100]}) — seguindo para o próximo...")

    if not created_ids:
        raise RuntimeError("Não foi possível baixar/adaptar nenhum link da fila nesta rodada.")

    dispatch = _dispatch_clips_to_schedule(rule, created_ids, settings, log_fn)
    return {
        "created_clips": created_ids,
        "published_now": dispatch["published_now"],
        "scheduled": dispatch["scheduled"],
        "summary": f"{len(created_ids)} vídeo(s) baixados da fila · {dispatch['published_now']} publicado agora · {dispatch['scheduled']} agendados.",
    }


def _execute_library_drip(rule: dict[str, Any], settings: dict[str, Any], log_fn) -> dict[str, Any]:
    """Modo 4: Pega vídeos ainda não publicados da Biblioteca -> Gera legendas únicas -> Publica/Agenda."""
    from backend.core.publisher import load_jobs

    cfg = rule.get("config") or {}
    lib_filter = str(cfg.get("library_filter") or "all")
    count = max(1, min(20, int(rule.get("post_count") or 6)))
    platforms = set(rule.get("platforms") or ["instagram"])

    used_clip_ids = {
        j.get("clip_id")
        for j in load_jobs()
        if j.get("platform") in platforms and j.get("status") in ("published", "scheduled", "scheduled_meta", "publishing")
    }

    candidates: list[str] = []
    if CLIPS_DIR.exists():
        for jf in sorted(CLIPS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                d = json.loads(jf.read_text(encoding="utf-8"))
                cid = d.get("id")
                if not cid or cid in used_clip_ids or not (CLIPS_DIR / f"{cid}.mp4").exists():
                    continue
                mode = d.get("mode") or "clips"
                if lib_filter != "all" and mode != lib_filter:
                    continue
                candidates.append(cid)
                if len(candidates) >= count:
                    break
            except Exception:
                pass

    if not candidates:
        raise RuntimeError("Nenhum vídeo inédito disponível na Biblioteca para este filtro.")

    log_fn(f"Selecionados {len(candidates)} vídeo(s) inéditos da Biblioteca (filtro='{lib_filter}').")
    dispatch = _dispatch_clips_to_schedule(rule, candidates, settings, log_fn)
    return {
        "created_clips": candidates,
        "published_now": dispatch["published_now"],
        "scheduled": dispatch["scheduled"],
        "summary": f"{len(candidates)} vídeo(s) da Biblioteca processados · {dispatch['published_now']} publicado agora · {dispatch['scheduled']} agendados.",
    }


class AutomationRunner:
    """Executor seguro + Agendador pontual em segundo plano para todas as automações."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._running_rule_id: str | None = None
        self._live_logs: list[str] = []
        self._stop_event = threading.Event()
        self._sched_thread: threading.Thread | None = None

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "running": self._running_rule_id is not None,
                "running_rule_id": self._running_rule_id,
                "live_logs": list(self._live_logs[-80:]),
            }

    def start_scheduler(self) -> None:
        if self._sched_thread and self._sched_thread.is_alive():
            return
        self._stop_event.clear()
        self._sched_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self._sched_thread.start()

    def stop_scheduler(self) -> None:
        self._stop_event.set()

    def _scheduler_loop(self) -> None:
        while not self._stop_event.wait(20.0):
            try:
                now = _local_now()
                rules = load_automations()
                for r in rules:
                    if not r.get("enabled") or r.get("schedule_type") == "manual":
                        continue
                    nxt_iso = r.get("next_run_at")
                    if not nxt_iso:
                        _update_rule_fields(r["id"], {"next_run_at": compute_next_run_iso(r, after=now)})
                        continue
                    try:
                        nxt_dt = datetime.fromisoformat(str(nxt_iso).replace("Z", "+00:00")).astimezone()
                    except Exception:
                        continue
                    if nxt_dt <= now:
                        # Avança next_run_at imediatamente para não disparar duplicado
                        _update_rule_fields(r["id"], {"next_run_at": compute_next_run_iso(r, after=now + timedelta(seconds=30))})
                        try:
                            self.trigger_run(r["id"], trigger_source="schedule")
                        except RuntimeError:
                            # Outra automação já está rodando; tenta na próxima volta
                            pass
                        break
            except Exception:
                pass

    def trigger_run(self, rule_id: str, trigger_source: str = "manual") -> dict[str, Any]:
        rule = _get_rule(rule_id)
        if not rule:
            raise KeyError(f"Automação não encontrada: {rule_id}")
        with self._lock:
            if self._running_rule_id is not None:
                raise RuntimeError("Já existe uma automação em execução. Aguarde concluir para rodar outra.")
            self._running_rule_id = rule_id
            self._live_logs = []

        _update_rule_fields(rule_id, {"last_status": "running", "last_summary": "Executando..."})
        threading.Thread(target=self._run_worker, args=(rule, trigger_source), daemon=True).start()
        return self.status()

    def _run_worker(self, rule: dict[str, Any], trigger_source: str) -> None:
        rule_id = rule["id"]
        started_at = _local_now().isoformat()
        logs: list[str] = []

        def log_fn(msg: str) -> None:
            stamp = _local_now().strftime("%H:%M:%S")
            line = f"[{stamp}] {msg}"
            logs.append(line)
            with self._lock:
                self._live_logs.append(line)

        log_fn(f"Iniciando automação '{rule.get('name')}' (modo={rule.get('mode')}, origem={trigger_source})...")
        settings = load_settings()

        status = "success"
        summary = ""
        details: dict[str, Any] = {}
        error_msg = None
        try:
            mode = rule.get("mode")
            if mode == "long_clips":
                details = _execute_long_clips(rule, settings, log_fn)
            elif mode == "radar_reels":
                details = _execute_radar_reels(rule, settings, log_fn)
            elif mode == "ai_series":
                details = _execute_ai_series(rule, settings, log_fn)
            elif mode == "image_posts":
                details = _execute_image_posts(rule, settings, log_fn)
            elif mode == "url_batch":
                details = _execute_url_batch(rule, settings, log_fn)
            elif mode == "library_drip":
                details = _execute_library_drip(rule, settings, log_fn)
            else:
                raise ValueError(f"Modo desconhecido: {mode}")
            summary = str(details.get("summary") or "Automação concluída com sucesso!")
            log_fn(f"✓ Concluído: {summary}")
        except Exception as exc:
            status = "error"
            error_msg = str(exc)
            summary = f"Erro: {error_msg[:180]}"
            log_fn(f"✗ Falha: {error_msg}")
        finally:
            finished_at = _local_now().isoformat()
            latest = _get_rule(rule_id) or rule
            hist = list(latest.get("run_history") or [])
            hist.insert(
                0,
                {
                    "run_id": f"run_{uuid.uuid4().hex[:8]}",
                    "trigger": trigger_source,
                    "started_at": started_at,
                    "finished_at": finished_at,
                    "status": status,
                    "summary": summary,
                    "error": error_msg,
                    "details": {
                        "published_now": details.get("published_now", 0),
                        "scheduled": details.get("scheduled", 0),
                        "created_count": len(details.get("created_clips") or details.get("created_posts") or []),
                    },
                    "logs": logs[-80:],
                },
            )
            _update_rule_fields(
                rule_id,
                {
                    "last_run_at": finished_at,
                    "next_run_at": compute_next_run_iso(latest),
                    "last_status": status,
                    "last_summary": summary,
                    "run_history": hist[:10],
                },
            )
            with self._lock:
                self._running_rule_id = None


automation_runner = AutomationRunner()
