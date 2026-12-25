"""Orquestrador assíncrono do pipeline completo com progresso em tempo real e cancelamento."""
from __future__ import annotations

import json
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

from backend.core.auto_crop import apply_manual_trim, detect_active_video_box
from backend.core.composer import render_clip
from backend.core.config import REPORTS_DIR, ensure_dirs, load_settings, update_section
from backend.core.curator import curate_moments
from backend.core.media_intake import probe_video, resolve_input_source
from backend.core.publisher import create_publish_jobs
from backend.core.subtitles import build_review_segments
from backend.core.transcriber import transcribe_clip_for_sync, transcribe_video
from backend.core.viral_combo import (
    generate_publish_kit,
    generate_viral_card_headline,
    generate_viral_foreign_caption,
    proofread_segments_with_ai,
)


class PipelineManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._cancel_event = threading.Event()
        self._state: dict[str, Any] = self._idle_state()

    @staticmethod
    def _idle_state() -> dict[str, Any]:
        return {
            "running": False,
            "stage": "idle",
            "percent": 0,
            "message": "Pronto para iniciar.",
            "current_clip": 0,
            "total_clips": 0,
            "batch_index": 0,
            "batch_total": 0,
            "batch_items": [],
            "created_clips": [],
            "error": None,
            "logs": [],
            "started_at": None,
            "finished_at": None,
        }

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {**self._state, "logs": list(self._state["logs"][-80:])}

    def _log(self, msg: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        with self._lock:
            self._state["logs"].append(f"[{ts}] {msg}")
            self._state["message"] = msg

    def _update(self, **kwargs: Any) -> None:
        with self._lock:
            self._state.update(kwargs)

    def start(self, params: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if self._state["running"]:
                raise RuntimeError("Já existe um pipeline em execução.")
            self._cancel_event.clear()
            self._state = self._idle_state()
            self._state["running"] = True
            self._state["stage"] = "starting"
            self._state["percent"] = 2
            self._state["started_at"] = datetime.now(timezone.utc).isoformat()

        self._thread = threading.Thread(target=self._run, args=(params,), daemon=True)
        self._thread.start()
        return self.status()

    def start_batch(self, batch_params: dict[str, Any]) -> dict[str, Any]:
        sources = [str(s).strip() for s in (batch_params.get("sources") or []) if str(s).strip()]
        if not sources:
            raise RuntimeError("Informe pelo menos 1 vídeo para a fila em lote.")
        with self._lock:
            if self._state["running"]:
                raise RuntimeError("Já existe um pipeline em execução.")
            self._cancel_event.clear()
            self._state = self._idle_state()
            self._state["running"] = True
            self._state["stage"] = "starting"
            self._state["percent"] = 2
            self._state["batch_total"] = len(sources)
            self._state["batch_items"] = [
                {"source": s, "status": "pending", "clips_count": 0, "error": None} for s in sources
            ]
            self._state["started_at"] = datetime.now(timezone.utc).isoformat()

        self._thread = threading.Thread(target=self._run_batch, args=(sources, batch_params), daemon=True)
        self._thread.start()
        return self.status()

    def stop(self) -> dict[str, Any]:
        self._cancel_event.set()
        self._log("Solicitação de cancelamento enviada...")
        return self.status()

    def _run_batch(self, sources: list[str], batch_params: dict[str, Any]) -> None:
        ensure_dirs()
        all_created: list[dict[str, Any]] = []
        used_headlines: list[str] = []
        try:
            for b_idx, src in enumerate(sources, start=1):
                if self._cancel_event.is_set():
                    raise RuntimeError("Fila em lote cancelada pelo usuário.")
                if b_idx > 1 and str(src).startswith(("http://", "https://")):
                    from backend.core.safety import wait_download_cooldown

                    wait_download_cooldown(
                        item_index=b_idx,
                        total_items=len(sources),
                        on_log=self._log,
                        cancel_event=self._cancel_event,
                    )
                    if self._cancel_event.is_set():
                        raise RuntimeError("Fila em lote cancelada pelo usuário.")

                with self._lock:
                    self._state["batch_index"] = b_idx
                    self._state["batch_items"][b_idx - 1]["status"] = "processing"
                    self._state["percent"] = int(((b_idx - 1) / len(sources)) * 95)

                self._log(f"=== Lote {b_idx}/{len(sources)}: iniciando {src} ===")
                item_params = {
                    "source": src,
                    "mode": batch_params.get("mode", "full_video"),
                    "subtitle_enabled": batch_params.get("subtitle_enabled", False),
                    "apply_page_template": batch_params.get("apply_page_template", True),
                    "auto_crop_static": batch_params.get("auto_crop_static", True),
                    "trim_top_pct": batch_params.get("trim_top_pct", 0.0),
                    "trim_bottom_pct": batch_params.get("trim_bottom_pct", 0.0),
                    "header_text": batch_params.get("header_text", ""),
                    "card_theme": batch_params.get("card_theme"),
                    "auto_viral_header": batch_params.get("auto_viral_header", True),
                    "niche": batch_params.get("niche", ""),
                    "_used_headlines": used_headlines,
                    "preset": batch_params.get("preset", "general"),
                    "focus": batch_params.get("focus", ""),
                    "max_clips": batch_params.get("max_clips", 3),
                    "min_duration": batch_params.get("min_duration", 10.0),
                    "max_duration": batch_params.get("max_duration", 75.0),
                    "skip_start": 0.0,
                }
                try:
                    def _batch_pct(sub_pct: float, idx_now: int = b_idx, total_n: int = len(sources)) -> None:
                        overall = int((((idx_now - 1) + max(0.0, min(100.0, sub_pct)) / 100.0) / total_n) * 98)
                        self._update(percent=max(2, min(98, overall)))

                    created_for_item = self._process_single(item_params, on_sub_progress=_batch_pct)
                    all_created.extend(created_for_item)
                    with self._lock:
                        self._state["batch_items"][b_idx - 1]["status"] = "done"
                        self._state["batch_items"][b_idx - 1]["clips_count"] = len(created_for_item)
                        self._state["created_clips"] = list(all_created)
                except Exception as item_exc:
                    if self._cancel_event.is_set():
                        raise
                    self._log(f"Falha no item {b_idx}/{len(sources)} (seguindo para o próximo): {item_exc}")
                    with self._lock:
                        self._state["batch_items"][b_idx - 1]["status"] = "error"
                        self._state["batch_items"][b_idx - 1]["error"] = str(item_exc)

            # Auto-agendamento opcional de todos os vídeos gerados no lote
            if batch_params.get("auto_schedule") and all_created:
                settings = load_settings()
                profile_id = settings.get("viral", {}).get("active_profile_id")
                clip_ids = [c["id"] for c in all_created]
                scheduled = create_publish_jobs(
                    clip_ids=clip_ids,
                    profile_id=profile_id,
                    platform=batch_params.get("schedule_platform", "instagram"),
                    caption_mode=batch_params.get("schedule_caption_mode", "viral_foreign"),
                    scheduled_for=batch_params.get("schedule_start_at"),
                    interval_hours=float(batch_params.get("schedule_interval_hours", 6.0)),
                    publish_now=False,
                )
                self._log(f"Auto-agendamento concluído: {len(scheduled)} vídeo(s) enviados para Publicar & Agenda!")

            self._update(
                running=False,
                stage="done",
                percent=100,
                created_clips=all_created,
                finished_at=datetime.now(timezone.utc).isoformat(),
            )
            self._log(f"Lote concluído! {len(all_created)} vídeo(s) adaptado(s) e pronto(s) na Biblioteca.")
        except Exception as exc:
            cancelled = self._cancel_event.is_set()
            clean_err = _ANSI_RE.sub("", str(exc))
            self._update(
                running=False,
                stage="cancelled" if cancelled else "error",
                error=None if cancelled else clean_err,
                finished_at=datetime.now(timezone.utc).isoformat(),
            )
            self._log(f"Lote interrompido: {clean_err}")

    def _run(self, params: dict[str, Any]) -> None:
        ensure_dirs()
        try:
            created = self._process_single(
                params,
                on_sub_progress=lambda p: self._update(percent=max(2, min(99, int(p)))),
            )
            self._update(
                running=False,
                stage="done",
                percent=100,
                created_clips=created,
                finished_at=datetime.now(timezone.utc).isoformat(),
            )
            self._log(f"Concluído! {len(created)} corte(s) pronto(s) na Biblioteca.")
        except Exception as exc:
            cancelled = self._cancel_event.is_set()
            clean_err = _ANSI_RE.sub("", str(exc))
            self._update(
                running=False,
                stage="cancelled" if cancelled else "error",
                error=None if cancelled else clean_err,
                finished_at=datetime.now(timezone.utc).isoformat(),
            )
            self._log(f"Interrompido: {clean_err}")

    def _process_single(
        self,
        params: dict[str, Any],
        on_sub_progress=None,
    ) -> list[dict[str, Any]]:
        def _set_pct(val: float) -> None:
            if on_sub_progress:
                on_sub_progress(val)

        settings = load_settings()
        source_str = params["source"]
        mode = str(params.get("mode", "clips"))  # clips | full_video
        subtitle_override = params.get("subtitle_enabled")
        template_override = params.get("apply_page_template")
        header_text_override = str(params.get("header_text", "")).strip()
        max_clips = int(params.get("max_clips", 5))
        min_duration = float(params.get("min_duration", 15.0))
        max_duration = float(params.get("max_duration", 75.0))
        skip_start = float(params.get("skip_start", 0.0))
        preset = str(params.get("preset", "general"))
        focus = str(params.get("focus", ""))

        studio_cfg = dict(settings.get("studio", {}))
        if subtitle_override is not None:
            studio_cfg["subtitle_enabled"] = bool(subtitle_override)
        subtitles_on = bool(studio_cfg.get("subtitle_enabled", True))

        # 1. Intake (5% -> 35%)
        self._update(stage="downloading")
        _set_pct(5)
        self._log("Preparando vídeo de entrada...")
        video_path = resolve_input_source(
            source_str,
            on_log=self._log,
            cancel_event=self._cancel_event,
            on_progress=lambda dl_pct: _set_pct(5 + dl_pct * 0.30),
        )
        meta = probe_video(video_path)
        _set_pct(36)
        self._log(f"Vídeo pronto: {meta['name']} ({meta['width']}x{meta['height']}, {meta['duration']:.1f}s)")

        if self._cancel_event.is_set():
            raise RuntimeError("Pipeline cancelado pelo usuário.")

        # 2. Transcrição (36% -> 56%)
        self._update(stage="transcribing")
        if mode == "full_video" and not subtitles_on:
            self._log("Modo Vídeo Inteiro sem legendas: pulando transcrição para renderização ultrarrápida.")
            transcript = {"language": "auto", "text": "", "words": []}
            words = []
            _set_pct(56)
        else:
            _set_pct(42)
            transcript = transcribe_video(video_path, settings, on_log=self._log, cancel_event=self._cancel_event)
            words = transcript.get("words", [])
            _set_pct(56)
            if not words and mode != "full_video":
                raise RuntimeError("A transcrição não detectou falas no vídeo.")

        # 3. Curadoria IA (56% -> 68%)
        self._update(stage="curating")
        _set_pct(60)
        if mode == "full_video":
            self._log("Modo Vídeo Inteiro ativo: mantendo vídeo completo sem cortes.")
            start_t = min(skip_start, max(0.0, meta["duration"] - 1.0))
            moments = [
                {
                    "start": round(start_t, 3),
                    "end": round(meta["duration"], 3),
                    "duration": round(max(0.5, meta["duration"] - start_t), 2),
                    "title": Path(meta["name"]).stem[:70] or "Vídeo Completo",
                    "hook": "",
                    "reason": "Vídeo inteiro sem cortes",
                    "key_quote": "",
                    "score": 100,
                    "mode": "full_video",
                }
            ]
        else:
            moments = curate_moments(
                words=words,
                duration=meta["duration"],
                ai_cfg=settings.get("ai", {}),
                preset=preset,
                focus=focus,
                max_clips=max_clips,
                min_duration=min_duration,
                max_duration=max_duration,
                skip_start=skip_start,
                on_log=self._log,
                cancel_event=self._cancel_event,
            )
            if not moments:
                raise RuntimeError("A IA não encontrou momentos dentro dos critérios configurados.")
        _set_pct(68)

        # Salva relatório
        report_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        (REPORTS_DIR / f"report_{report_id}.json").write_text(
            json.dumps(
                {
                    "source": source_str,
                    "mode": mode,
                    "video_meta": meta,
                    "preset": preset,
                    "focus": focus,
                    "moments": moments,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        # 4. Composição 9:16 + Combo Viral (68% -> 98%)
        self._update(stage="rendering", total_clips=len(moments))
        _set_pct(70)
        created: list[dict[str, Any]] = []
        brand_cfg = settings.get("brand", {})
        ai_cfg = settings.get("ai", {})
        viral_cfg = settings.get("viral", {})

        use_template = (
            bool(template_override)
            if template_override is not None
            else bool(viral_cfg.get("page_template_enabled"))
        )
        page_template: dict[str, Any] | None = None
        active_prof: dict[str, Any] | None = None
        active_id = viral_cfg.get("active_profile_id")
        profiles = viral_cfg.get("profiles") or []
        active_prof = next((p for p in profiles if p.get("id") == active_id), None) or (profiles[0] if profiles else None)
        card_theme_override = params.get("card_theme")
        auto_viral_header = bool(params.get("auto_viral_header", True))
        effective_niche = str(params.get("niche") or (active_prof or {}).get("theme") or "geral").strip()
        used_headlines: list[str] = params.get("_used_headlines") if isinstance(params.get("_used_headlines"), list) else []

        if use_template and active_prof:
            page_template = {
                "profile": active_prof,
                "header_text": header_text_override or active_prof.get("default_header_text", ""),
                "text_align": active_prof.get("text_align", "center"),
                "font_size": int(active_prof.get("font_size", 56)),
                "card_theme": card_theme_override if card_theme_override in ("light", "dark") else active_prof.get("card_theme"),
            }

        # Recorte inteligente de cabeçalhos/bordas estáticas de terceiros + trim manual opcional
        auto_crop_on = bool(params.get("auto_crop_static", use_template))
        detected_box = None
        if auto_crop_on:
            self._log("Analisando frames para recortar cabeçalhos e bordas estáticas de terceiros...")
            detected_box = detect_active_video_box(video_path, duration=meta["duration"])
            if detected_box:
                self._log(
                    f"Recorte automático detectado: x={int(detected_box['x']*100)}%, "
                    f"y={int(detected_box['y']*100)}%, w={int(detected_box['w']*100)}%, h={int(detected_box['h']*100)}%."
                )
            else:
                self._log("Nenhuma borda ou cabeçalho estático relevante detectado — mantendo frame completo.")
        _set_pct(75)

        source_crop_box = apply_manual_trim(
            detected_box,
            trim_top_pct=float(params.get("trim_top_pct", 0.0)),
            trim_bottom_pct=float(params.get("trim_bottom_pct", 0.0)),
            trim_sides_pct=float(params.get("trim_sides_pct", 0.0)),
        )

        recent_themes = list(viral_cfg.get("recent_themes") or [])

        for idx, moment in enumerate(moments, start=1):
            if self._cancel_event.is_set():
                raise RuntimeError("Pipeline cancelado pelo usuário.")

            _set_pct(75 + ((idx - 1) / max(1, len(moments))) * 22)
            self._update(current_clip=idx)
            self._log(f"Renderizando vídeo {idx}/{len(moments)}: {moment['title']} ({moment['duration']}s)")

            clip_words = [
                w
                for w in words
                if moment["start"] <= ((float(w["start"]) + float(w["end"])) / 2.0) <= moment["end"]
            ]
            segments = build_review_segments(clip_words, clip_start=moment["start"])
            clip_id = f"clip_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
            detected_lang = transcript.get("language")

            def _align_and_proofread(base_mp4):
                if mode == "full_video" and moment["start"] <= 0.05 and segments:
                    synced = segments
                else:
                    synced_words = transcribe_clip_for_sync(
                        base_mp4,
                        settings,
                        language_hint=detected_lang,
                        on_log=self._log,
                        cancel_event=self._cancel_event,
                    )
                    synced = build_review_segments(synced_words, clip_start=0.0) if synced_words else segments

                if synced and viral_cfg.get("ai_proofread_subtitles", True):
                    synced = proofread_segments_with_ai(synced, ai_cfg, on_log=self._log)
                return synced

            publish_kit = None
            clip_text_for_ai = " ".join(s.get("text", "") for s in segments) or transcript.get("text", "")
            page_lang = (active_prof or {}).get("language", "pt")
            if viral_cfg.get("generate_publish_kit", True):
                publish_kit = generate_publish_kit(
                    transcript_text=clip_text_for_ai or moment["title"],
                    clip_title=moment["title"],
                    ai_cfg=ai_cfg,
                    language=page_lang,
                    on_log=self._log,
                )

            viral_caption = None
            if viral_cfg.get("foreign_caption_enabled"):
                self._log("Gerando descrição viral aleatória em outro idioma...")
                viral_caption = generate_viral_foreign_caption(
                    ai_cfg=ai_cfg,
                    language=viral_cfg.get("foreign_caption_language", "ja"),
                    custom_theme=viral_cfg.get("foreign_caption_custom_theme", ""),
                    recent_themes=recent_themes,
                    similarity_percent=int(viral_cfg.get("foreign_caption_similarity", 75)),
                    base_caption=viral_cfg.get("foreign_caption_base_text", ""),
                    themes_pt=viral_cfg.get("foreign_caption_themes_pt"),
                )
                if viral_caption and viral_caption.get("theme"):
                    recent_themes.append(viral_caption["theme"])
                    recent_themes = recent_themes[-30:]
                    update_section("viral", {"recent_themes": recent_themes})

            clip_page_template = dict(page_template) if page_template else None
            if clip_page_template and not header_text_override and auto_viral_header:
                try:
                    hook_res = generate_viral_card_headline(
                        source_title=moment.get("title") or meta.get("name") or "",
                        niche=effective_niche,
                        transcript_hint=clip_text_for_ai[:320],
                        ai_cfg=ai_cfg,
                        language=page_lang,
                        exclude_recent=used_headlines,
                    )
                    auto_hl = str(hook_res.get("headline") or "").strip()
                    if auto_hl:
                        clip_page_template["header_text"] = auto_hl
                        used_headlines.append(auto_hl)
                        self._log(f"Texto apelativo automático ({effective_niche}): \"{auto_hl}\"")
                except Exception:
                    pass

            moment_with_src = {
                **moment,
                "niche": effective_niche,
                "source_url": source_str if source_str.startswith(("http://", "https://")) else "",
            }
            record = render_clip(
                source_video=video_path,
                clip_id=clip_id,
                start=moment["start"],
                end=moment["end"],
                segments=segments,
                studio_cfg=studio_cfg,
                brand_cfg=brand_cfg,
                metadata=moment_with_src,
                on_log=self._log,
                align_segments_fn=_align_and_proofread,
                page_template=clip_page_template,
                publish_kit=publish_kit,
                viral_caption=viral_caption,
                source_crop_box=source_crop_box,
            )
            created.append(record)
            self._update(created_clips=created)

        _set_pct(98)
        return created


pipeline_manager = PipelineManager()
