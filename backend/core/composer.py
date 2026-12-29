"""Composição de vídeos verticais 9:16 com FFmpeg, layouts, marca d'água e revisão rápida."""
from __future__ import annotations

import json
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from backend.core.config import AUDIO_TRACKS_DIR, BRAND_DIR, CACHE_DIR, CLIPS_DIR, ensure_dirs, find_ffmpeg
from backend.core.encoders import audio_args, measure_loudness, render_with_fallback
from backend.core.media_intake import probe_video
from backend.core.subtitles import generate_ass
from backend.core.viral_combo import render_page_template_canvas

OUT_W = 1080
OUT_H = 1920


def _escape_ffmpeg_path(path: Path) -> str:
    """Escapa caminhos Windows para filtros libass do FFmpeg."""
    s = str(path.resolve()).replace("\\", "/")
    s = s.replace(":", r"\:")
    s = s.replace("'", r"\'")
    return s


def _clamp_box(box: dict[str, Any], default: dict[str, float]) -> tuple[float, float, float, float]:
    try:
        x = max(0.0, min(0.95, float(box.get("x", default["x"]))))
        y = max(0.0, min(0.95, float(box.get("y", default["y"]))))
        w = max(0.05, min(1.0 - x, float(box.get("w", default["w"]))))
        h = max(0.05, min(1.0 - y, float(box.get("h", default["h"]))))
        return x, y, w, h
    except (TypeError, ValueError):
        return default["x"], default["y"], default["w"], default["h"]


def _build_filter_complex(
    studio_cfg: dict[str, Any],
    brand_cfg: dict[str, Any],
    ass_path: Path | None,
    has_logo: bool,
    template_box: dict[str, int] | None = None,
    source_crop_box: dict[str, float] | None = None,
    base_width: int = 0,
    base_height: int = 0,
) -> tuple[str, str]:
    layout = str(studio_cfg.get("layout") or "full").strip().lower()
    filters: list[str] = []

    # Pré-recorte limpo da fonte (somente quando o usuário/auto-crop definiu um box explícito)
    src_label = "0:v"
    if source_crop_box is not None:
        sx, sy, sw, sh = _clamp_box(source_crop_box, {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0})
        filters.append(f"[0:v]crop=iw*{sw:.4f}:ih*{sh:.4f}:iw*{sx:.4f}:ih*{sy:.4f}[clean_src]")
        src_label = "clean_src"

    out_w_for_logo = OUT_W
    is_already_vertical_or_square = bool(base_width > 0 and base_height > 0 and base_height >= base_width)

    if template_box is not None:
        # Input 1 é o canvas PNG 1080x1920 gerado pelo Pillow com perfil + texto
        vx, vy, vw, vh = template_box["x"], template_box["y"], template_box["w"], template_box["h"]
        fit_mode = str(template_box.get("video_fit") or "fit_width").strip().lower()
        bg_hex = str(template_box.get("bg_hex") or "#000000").strip()
        eff_aspect = float(template_box.get("video_aspect") or (vw / max(1, vh)))
        stage_aspect = vw / max(1, vh)

        if fit_mode == "contain":
            # 0% corte nos 4 lados (preserva integralmente legendas no topo, base e laterais)
            filters.append(
                f"[{src_label}]scale={vw}:{vh}:force_original_aspect_ratio=decrease,"
                f"pad={vw}:{vh}:(ow-iw)/2:(oh-ih)/2:color={bg_hex},setsar=1[vid]"
            )
        elif fit_mode == "fill":
            # Zoom preenchimento total do palco
            filters.append(
                f"[{src_label}]scale={vw}:{vh}:force_original_aspect_ratio=increase,crop={vw}:{vh},setsar=1[vid]"
            )
        else:
            # Padrão 'fit_width' (Sem Cortar Laterais):
            # - Vídeos 16:9, 4:3, 1:1, 4:5, 3:4 (eff_aspect >= stage_aspect): decrease+pad garante
            #   MATEMATICAMENTE 0px de corte lateral e 1080px ponta a ponta!
            # - Vídeos bem altos (9:16): 1080px largura cheia (0px corte lateral) + recorte vertical suave
            #   preservando a parte superior (14% do excedente no topo) para não cortar legendas embutidas!
            if eff_aspect >= stage_aspect - 0.015:
                filters.append(
                    f"[{src_label}]scale={vw}:{vh}:force_original_aspect_ratio=decrease,"
                    f"pad={vw}:{vh}:(ow-iw)/2:(oh-ih)/2:color={bg_hex},setsar=1[vid]"
                )
            else:
                filters.append(
                    f"[{src_label}]scale={vw}:{vh}:force_original_aspect_ratio=increase,"
                    f"crop={vw}:{vh}:(iw-ow)/2:floor((ih-oh)*0.14),setsar=1[vid]"
                )
        filters.append(
            f"[1:v][vid]overlay={vx}:{vy}[base]"
        )
        logo_input_idx = 2
    elif layout == "original":
        # Preserva 100% do tamanho, proporção e aparência originais do vídeo (0% recorte, 0% redimensionamento)
        filters.append(f"[{src_label}]scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1[base]")
        if base_width > 0:
            out_w_for_logo = max(320, (base_width // 2) * 2)
        logo_input_idx = 1
    elif layout == "split":
        cx, cy, cw, ch = _clamp_box(studio_cfg.get("content_crop", {}), {"x": 0.1, "y": 0.0, "w": 0.8, "h": 1.0})
        wx, wy, ww, wh = _clamp_box(studio_cfg.get("webcam_crop", {}), {"x": 0.72, "y": 0.65, "w": 0.26, "h": 0.32})
        ratio = max(0.35, min(0.75, float(studio_cfg.get("split_ratio", 0.62))))
        content_h = int((OUT_H * ratio) // 2 * 2)
        webcam_h = OUT_H - content_h

        filters.append(
            f"[{src_label}]crop=iw*{cw:.4f}:ih*{ch:.4f}:iw*{cx:.4f}:ih*{cy:.4f},"
            f"scale={OUT_W}:{content_h}:force_original_aspect_ratio=increase,"
            f"crop={OUT_W}:{content_h},setsar=1[content]"
        )
        filters.append(
            f"[{src_label}]crop=iw*{ww:.4f}:ih*{wh:.4f}:iw*{wx:.4f}:ih*{wy:.4f},"
            f"scale={OUT_W}:{webcam_h}:force_original_aspect_ratio=increase,"
            f"crop={OUT_W}:{webcam_h},setsar=1[webcam]"
        )
        if studio_cfg.get("webcam_position") == "top":
            filters.append("[webcam][content]vstack=inputs=2[base]")
        else:
            filters.append("[content][webcam]vstack=inputs=2[base]")
        logo_input_idx = 1

    elif layout == "blur":
        filters.append(
            f"[{src_label}]scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase,"
            f"crop={OUT_W}:{OUT_H},boxblur=24:4,setsar=1[bg]"
        )
        filters.append(f"[{src_label}]scale={OUT_W}:-2:force_original_aspect_ratio=decrease,setsar=1[fg]")
        filters.append("[bg][fg]overlay=(W-w)/2:(H-h)/2[base]")
        logo_input_idx = 1

    else:  # full
        if is_already_vertical_or_square and source_crop_box is None:
            # Vídeo já vertical/quadrado (Reels/Shorts/TikTok/Série IA): nunca aplica content_crop 16:9 (que cortaria 44% das laterais!)
            # nem redimensiona/distorce o quadro original!
            filters.append(f"[{src_label}]scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1[base]")
            out_w_for_logo = max(320, (base_width // 2) * 2)
        elif source_crop_box is not None:
            filters.append(
                f"[{src_label}]scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase,"
                f"crop={OUT_W}:{OUT_H},setsar=1[base]"
            )
        else:
            cx, cy, cw, ch = _clamp_box(studio_cfg.get("content_crop", {}), {"x": 0.22, "y": 0.0, "w": 0.56, "h": 1.0})
            filters.append(
                f"[{src_label}]crop=iw*{cw:.4f}:ih*{ch:.4f}:iw*{cx:.4f}:ih*{cy:.4f},"
                f"scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase,"
                f"crop={OUT_W}:{OUT_H},setsar=1[base]"
            )
        logo_input_idx = 1

    current = "base"

    if has_logo and brand_cfg.get("enabled"):
        scale = max(0.06, min(0.45, float(brand_cfg.get("scale", 0.18))))
        opacity = max(0.1, min(1.0, float(brand_cfg.get("opacity", 0.9))))
        logo_w = max(32, int(out_w_for_logo * scale))
        pos = brand_cfg.get("position", "top-right")
        margin = max(16, int(round(out_w_for_logo * (36.0 / 1080.0))))
        pos_map = {
            "top-left": f"{margin}:{margin}",
            "top-right": f"W-w-{margin}:{margin}",
            "bottom-left": f"{margin}:H-h-{margin}",
            "bottom-right": f"W-w-{margin}:H-h-{margin}",
        }
        xy = pos_map.get(pos, pos_map["top-right"])
        filters.append(f"[{logo_input_idx}:v]scale={logo_w}:-1,format=rgba,colorchannelmixer=aa={opacity:.2f}[logo]")
        filters.append(f"[{current}][logo]overlay={xy}[branded]")
        current = "branded"

    if ass_path and studio_cfg.get("subtitle_enabled", True):
        escaped = _escape_ffmpeg_path(ass_path)
        filters.append(f"[{current}]setpts=PTS-STARTPTS,ass='{escaped}'[subbed]")
        current = "subbed"
    else:
        filters.append(f"[{current}]setpts=PTS-STARTPTS[vout]")
        current = "vout"

    return ";".join(filters), f"[{current}]"


def _cut_base_clip(source_video: Path, start: float, end: float, out_base: Path) -> None:
    """Corte frame-accurate com PTS de vídeo e áudio zerados em 0.000s (elimina drift de seek/VFR)."""
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("FFmpeg não encontrado.")
    start = max(0.0, float(start))
    duration = max(0.5, float(end) - start)

    # Seek em 2 estágios: rápido até 2s antes + frame-accurate após -i
    coarse_seek = max(0.0, start - 2.0)
    fine_seek = start - coarse_seek

    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
    ]
    if coarse_seek > 0:
        cmd += ["-ss", f"{coarse_seek:.3f}"]
    cmd += [
        "-i",
        str(source_video),
        "-ss",
        f"{fine_seek:.3f}",
        "-t",
        f"{duration:.3f}",
        "-vf",
        "setpts=PTS-STARTPTS",
        "-af",
        "asetpts=PTS-STARTPTS",
        "-fps_mode",
        "cfr",
        "-avoid_negative_ts",
        "make_zero",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-crf",
        "18",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        str(out_base),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0 or not out_base.exists():
        raise RuntimeError(f"Falha ao extrair trecho base do corte: {proc.stderr.strip()}")


def _render_from_base(
    base_video: Path,
    out_video: Path,
    thumb_path: Path,
    segments: list[dict[str, Any]],
    studio_cfg: dict[str, Any],
    brand_cfg: dict[str, Any],
    work_dir: Path,
    on_log: Callable[[str], None] | None = None,
    page_template: dict[str, Any] | None = None,
    source_crop_box: dict[str, float] | None = None,
) -> str:
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("FFmpeg não encontrado.")

    base_w, base_h = 0, 0
    try:
        bm = probe_video(base_video)
        base_w = int(bm.get("width") or 0)
        base_h = int(bm.get("height") or 0)
    except Exception:
        pass

    template_png: Path | None = None
    template_box: dict[str, int] | None = None
    if page_template and page_template.get("profile"):
        # Calcula a proporção real do vídeo (já considerando o recorte!) para eliminar buracos pretos
        vid_aspect = 16.0 / 9.0
        bw = float(base_w or 1920)
        bh = float(base_h or 1080)
        if source_crop_box:
            bw *= float(source_crop_box.get("w", 1.0))
            bh *= float(source_crop_box.get("h", 1.0))
        if bh > 0:
            vid_aspect = bw / bh
        template_png = work_dir / "page_template.png"
        template_box = render_page_template_canvas(
            profile=page_template["profile"],
            header_text=page_template.get("header_text", ""),
            out_png=template_png,
            video_aspect=vid_aspect,
            text_align=page_template.get("text_align", "center"),
            font_size=int(page_template.get("font_size", 56)),
            card_theme=page_template.get("card_theme"),
            video_fit=page_template.get("video_fit"),
        )

    # Calcula resolução real de saída para que as legendas ASS nunca fiquem esticadas ou cortadas
    layout_low = str(studio_cfg.get("layout") or "full").strip().lower()
    preserves_native = template_box is None and (
        layout_low == "original"
        or (layout_low == "full" and source_crop_box is None and base_w > 0 and base_h >= base_w)
    )
    if preserves_native and base_w > 0 and base_h > 0:
        eff_w = float(base_w) * float(source_crop_box.get("w", 1.0)) if source_crop_box else float(base_w)
        eff_h = float(base_h) * float(source_crop_box.get("h", 1.0)) if source_crop_box else float(base_h)
        ass_w, ass_h = max(16, int(round(eff_w))), max(16, int(round(eff_h)))
    else:
        ass_w, ass_h = OUT_W, OUT_H

    ass_path: Path | None = None
    if studio_cfg.get("subtitle_enabled", True) and segments:
        ass_content = generate_ass(
            segments=segments,
            style=studio_cfg.get("subtitle_style", "highlight"),
            font_size=int(studio_cfg.get("subtitle_font_size", 18)),
            primary_hex=studio_cfg.get("subtitle_color", "#FFFFFF"),
            highlight_hex=studio_cfg.get("highlight_color", "#FACC15"),
            position=studio_cfg.get("subtitle_position", "bottom"),
            video_width=ass_w,
            video_height=ass_h,
        )
        ass_path = work_dir / "subtitles.ass"
        ass_path.write_text(ass_content, encoding="utf-8")

    logo_path: Path | None = None
    if brand_cfg.get("enabled") and brand_cfg.get("logo_filename"):
        cand = BRAND_DIR / str(brand_cfg["logo_filename"])
        if cand.exists():
            logo_path = cand

    filter_complex, out_label = _build_filter_complex(
        studio_cfg=studio_cfg,
        brand_cfg=brand_cfg,
        ass_path=ass_path,
        has_logo=logo_path is not None,
        template_box=template_box,
        source_crop_box=source_crop_box,
        base_width=base_w,
        base_height=base_h,
    )

    loudness = measure_loudness(base_video, ffmpeg_bin=ffmpeg)
    a_args = audio_args(loudness)

    def build_cmd(codec_args: list[str]) -> list[str]:
        cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(base_video)]
        if template_png is not None:
            cmd += ["-i", str(template_png)]
        if logo_path is not None:
            cmd += ["-i", str(logo_path)]
        cmd += [
            "-filter_complex",
            filter_complex,
            "-map",
            out_label,
            "-map",
            "0:a?",
            *codec_args,
            "-pix_fmt",
            "yuv420p",
            *a_args,
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-movflags",
            "+faststart",
            str(out_video),
        ]
        return cmd

    def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")

    encoder_used, proc = render_with_fallback(
        build_cmd=build_cmd,
        run_cmd=run_cmd,
        on_attempt=(lambda name: on_log(f"Renderizando com {name}...") if on_log else None),
    )
    if not encoder_used or not out_video.exists():
        err = proc.stderr.strip() if proc else "Erro desconhecido"
        raise RuntimeError(f"Falha ao renderizar vídeo final: {err}")

    # Gera thumbnail JPEG
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            "0.5",
            "-i",
            str(out_video),
            "-frames:v",
            "1",
            "-q:v",
            "3",
            str(thumb_path),
        ],
        capture_output=True,
    )
    return encoder_used


def render_clip(
    source_video: Path,
    clip_id: str,
    start: float,
    end: float,
    segments: list[dict[str, Any]],
    studio_cfg: dict[str, Any],
    brand_cfg: dict[str, Any],
    metadata: dict[str, Any],
    on_log: Callable[[str], None] | None = None,
    align_segments_fn: Callable[[Path], list[dict[str, Any]] | None] | None = None,
    page_template: dict[str, Any] | None = None,
    publish_kit: dict[str, Any] | None = None,
    viral_caption: dict[str, Any] | None = None,
    source_crop_box: dict[str, float] | None = None,
) -> dict[str, Any]:
    ensure_dirs()
    review_dir = CACHE_DIR / "review" / clip_id
    review_dir.mkdir(parents=True, exist_ok=True)
    base_video = review_dir / "base.mp4"

    _cut_base_clip(source_video, start, end, base_video)

    # Re-sincronia acústica direta no áudio do corte (base.mp4 inicia em 0.000s exatos)
    if align_segments_fn is not None and studio_cfg.get("subtitle_enabled", True):
        try:
            aligned = align_segments_fn(base_video)
            if aligned:
                segments = aligned
        except Exception as exc:
            if on_log:
                on_log(f"Aviso na re-sincronia do corte (usando tempos originais): {exc}")

    out_video = CLIPS_DIR / f"{clip_id}.mp4"
    thumb_path = CLIPS_DIR / f"{clip_id}.jpg"

    encoder_used = _render_from_base(
        base_video=base_video,
        out_video=out_video,
        thumb_path=thumb_path,
        segments=segments,
        studio_cfg=studio_cfg,
        brand_cfg=brand_cfg,
        work_dir=review_dir,
        on_log=on_log,
        page_template=page_template,
        source_crop_box=source_crop_box,
    )

    clip_record: dict[str, Any] = {
        "id": clip_id,
        "title": metadata.get("title", clip_id),
        "hook": metadata.get("hook", ""),
        "reason": metadata.get("reason", ""),
        "key_quote": metadata.get("key_quote", ""),
        "score": metadata.get("score", 80),
        "mode": metadata.get("mode", "clips"),
        "source_url": metadata.get("source_url", ""),
        "start": round(start, 3),
        "end": round(end, 3),
        "duration": round(end - start, 2),
        "encoder": encoder_used,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "video_file": out_video.name,
        "thumb_file": thumb_path.name if thumb_path.exists() else None,
        "has_review_base": True,
        "segments": segments,
        "studio": studio_cfg,
        "brand": brand_cfg,
        "page_template": page_template,
        "source_crop_box": source_crop_box,
        "publish_kit": publish_kit,
        "viral_caption": viral_caption,
    }

    (CLIPS_DIR / f"{clip_id}.json").write_text(
        json.dumps(clip_record, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return clip_record


def rerender_clip_subtitles(
    clip_id: str,
    updated_segments: list[dict[str, Any]],
    studio_override: dict[str, Any] | None = None,
    brand_override: dict[str, Any] | None = None,
    burn: bool = True,
    on_log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    meta_path = CLIPS_DIR / f"{clip_id}.json"
    review_dir = CACHE_DIR / "review" / clip_id
    review_dir.mkdir(parents=True, exist_ok=True)
    base_video = review_dir / "base.mp4"
    rendered_mp4 = CLIPS_DIR / f"{clip_id}.mp4"

    if not meta_path.exists():
        raise FileNotFoundError(f"Corte não encontrado: {clip_id}")

    record = json.loads(meta_path.read_text(encoding="utf-8"))
    studio_cfg = dict(record.get("studio") or {})
    if isinstance(studio_override, dict):
        studio_cfg.update(studio_override)
    brand_cfg = brand_override or record.get("brand", {})

    # Ordena falas cronologicamente e garante IDs limpos
    cleaned_segs = sorted(
        [dict(s) for s in (updated_segments or []) if str(s.get("text", "")).strip()],
        key=lambda s: (float(s.get("start", 0.0)), float(s.get("end", 0.0))),
    )
    for idx, seg in enumerate(cleaned_segs, start=1):
        seg["id"] = idx

    if not burn:
        record["segments"] = cleaned_segs
        record["studio"] = studio_cfg
        record["updated_at"] = datetime.now(timezone.utc).isoformat()
        meta_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        return record

    copied_from_rendered = bool(record.get("base_is_rendered"))
    if not base_video.exists():
        if rendered_mp4.exists():
            shutil.copy2(rendered_mp4, base_video)
            copied_from_rendered = True
            record["base_is_rendered"] = True
        else:
            raise FileNotFoundError("Base de revisão não encontrada em cache. Não é possível re-renderizar.")

    studio_cfg["subtitle_enabled"] = bool(cleaned_segs)
    render_studio_cfg = dict(studio_cfg)
    render_template = record.get("page_template")
    render_crop = record.get("source_crop_box")
    # Proteção contra encolhimento / card duplo: se base.mp4 veio do MP4 já renderizado,
    # nunca reaplica template ou recorte por cima — preserva 100% do quadro original!
    if copied_from_rendered:
        render_studio_cfg["layout"] = "original"
        render_template = None
        render_crop = None

    out_video = CLIPS_DIR / f"{clip_id}.mp4"
    thumb_path = CLIPS_DIR / f"{clip_id}.jpg"

    encoder_used = _render_from_base(
        base_video=base_video,
        out_video=out_video,
        thumb_path=thumb_path,
        segments=cleaned_segs,
        studio_cfg=render_studio_cfg,
        brand_cfg=brand_cfg,
        work_dir=review_dir,
        on_log=on_log,
        page_template=render_template,
        source_crop_box=render_crop,
    )

    record["segments"] = cleaned_segs
    record["studio"] = studio_cfg
    record["brand"] = brand_cfg
    record["encoder"] = encoder_used
    record["updated_at"] = datetime.now(timezone.utc).isoformat()
    meta_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return record


def _transcribe_video_to_segments(
    video_path: Path,
    language_hint: str | None = None,
    model_override: str | None = None,
    context_hint: str = "",
    on_log: Callable[[str], None] | None = None,
) -> list[dict[str, Any]]:
    """Transcreve o áudio de um vídeo MP4 já baixado/renderizado usando Whisper (local ou API)
    + revisão opcional por IA, retornando segmentos prontos para edição e queima de legendas."""
    from backend.core.config import load_settings
    from backend.core.subtitles import build_review_segments
    from backend.core.transcriber import transcribe_clip_for_sync
    from backend.core.viral_combo import proofread_segments_with_ai

    settings = load_settings()
    hint = (language_hint or "").strip() or None
    if hint == "auto":
        hint = None
    words = transcribe_clip_for_sync(
        clip_video_path=video_path,
        settings=settings,
        language_hint=hint,
        model_override=model_override,
        context_hint=context_hint,
        on_log=on_log,
    )
    if not words:
        return []
    segments = build_review_segments(words, clip_start=0.0)
    viral_cfg = settings.get("viral") or {}
    if segments and viral_cfg.get("ai_proofread_subtitles", True):
        try:
            segments = proofread_segments_with_ai(segments, settings.get("ai") or {}, on_log=on_log)
        except Exception:
            pass
    return segments


def transcribe_clip_on_demand(
    clip_id: str,
    language_hint: str | None = None,
    model_override: str | None = None,
    context_hint: str = "",
    burn_subtitles: bool = False,
    active_profile: dict[str, Any] | None = None,
    brand_override: dict[str, Any] | None = None,
    on_log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Lê o áudio de um vídeo já salvo na Biblioteca (mesmo baixado sem legendas), gera as falas
    sincronizadas palavra por palavra e opcionalmente já re-renderiza com legendas queimadas."""
    meta_path = CLIPS_DIR / f"{clip_id}.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"Vídeo não encontrado: {clip_id}")

    record = json.loads(meta_path.read_text(encoding="utf-8"))
    review_dir = CACHE_DIR / "review" / clip_id
    review_dir.mkdir(parents=True, exist_ok=True)
    orig_base = review_dir / "base_orig.mp4"
    base_video = review_dir / "base.mp4"
    rendered_mp4 = CLIPS_DIR / f"{clip_id}.mp4"

    # Garante base de revisão disponível mesmo após limpeza de cache ou vídeos de Série IA
    if not base_video.exists() and rendered_mp4.exists():
        shutil.copy2(rendered_mp4, base_video)
        record["base_is_rendered"] = True

    # Prioriza o vídeo final (rendered_mp4) caso tenha sido cortado/acelerado no Estúdio, para sincronia 100% exata!
    audio_src = base_video if base_video.exists() else (orig_base if orig_base.exists() else rendered_mp4)
    if not audio_src.exists():
        raise FileNotFoundError("Arquivo de vídeo não encontrado para transcrição.")

    segments = _transcribe_video_to_segments(
        audio_src,
        language_hint=language_hint,
        model_override=model_override,
        context_hint=context_hint,
        on_log=on_log,
    )
    if not segments:
        raise ValueError(
            "Nenhuma fala foi detectada no áudio deste vídeo (pode conter apenas música ou som ambiente)."
        )

    record["segments"] = segments
    record["orig_segments"] = segments
    studio_cfg = dict(record.get("studio") or {})
    if burn_subtitles:
        studio_cfg["subtitle_enabled"] = True
    record["studio"] = studio_cfg
    record["updated_at"] = datetime.now(timezone.utc).isoformat()
    meta_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

    if burn_subtitles:
        return reprocess_clip(
            clip_id=clip_id,
            subtitle_enabled=True,
            updated_segments=segments,
            active_profile=active_profile,
            brand_override=brand_override,
            on_log=on_log,
        )
    return record


def reprocess_clip(
    clip_id: str,
    header_text: str | None = None,
    text_align: str = "center",
    font_size: int = 56,
    card_theme: str | None = None,
    video_fit: str | None = None,
    apply_page_template: bool | None = None,
    subtitle_enabled: bool | None = None,
    updated_segments: list[dict[str, Any]] | None = None,
    trim_top_pct: float = 0.0,
    trim_bottom_pct: float = 0.0,
    trim_sides_pct: float = 0.0,
    reset_auto_crop: bool = False,
    active_profile: dict[str, Any] | None = None,
    brand_override: dict[str, Any] | None = None,
    on_log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Reprocessa rapidamente um vídeo já gerado usando base.mp4 em cache, permitindo
    alterar texto do card, tamanho/alinhamento, enquadramento, template da página, legendas e corte topo/base/laterais."""
    from backend.core.auto_crop import apply_manual_trim

    meta_path = CLIPS_DIR / f"{clip_id}.json"
    review_dir = CACHE_DIR / "review" / clip_id
    review_dir.mkdir(parents=True, exist_ok=True)
    base_video = review_dir / "base.mp4"
    rendered_mp4 = CLIPS_DIR / f"{clip_id}.mp4"

    if not meta_path.exists():
        raise FileNotFoundError(f"Corte não encontrado: {clip_id}")
    record = json.loads(meta_path.read_text(encoding="utf-8"))
    copied_from_rendered = bool(record.get("base_is_rendered"))
    if not base_video.exists():
        if rendered_mp4.exists():
            shutil.copy2(rendered_mp4, base_video)
            copied_from_rendered = True
            record["base_is_rendered"] = True
        else:
            raise FileNotFoundError("Base de revisão não encontrada em cache. Não é possível reprocessar.")

    studio_cfg = dict(record.get("studio") or {})
    if subtitle_enabled is not None:
        studio_cfg["subtitle_enabled"] = bool(subtitle_enabled)

    brand_cfg = brand_override if brand_override is not None else (record.get("brand") or {})
    segments = updated_segments if (updated_segments is not None and len(updated_segments) > 0) else (record.get("segments") or [])

    # Correção crítica: se o usuário ativou legendas num vídeo baixado SEM transcrição,
    # lê automaticamente o áudio com Whisper agora em vez de renderizar sem legendas!
    if studio_cfg.get("subtitle_enabled") and not segments:
        segments = _transcribe_video_to_segments(base_video, on_log=on_log)
        if segments:
            record["orig_segments"] = segments

    existing_tpl = record.get("page_template")
    use_tpl = bool(apply_page_template) if apply_page_template is not None else bool(existing_tpl)

    page_template: dict[str, Any] | None = None
    if use_tpl:
        prof = active_profile or (existing_tpl.get("profile") if isinstance(existing_tpl, dict) else None)
        if prof:
            resolved_fit = (
                video_fit
                if video_fit in ("fit_width", "contain", "fill")
                else (existing_tpl.get("video_fit") if isinstance(existing_tpl, dict) else "fit_width")
            )
            page_template = {
                "profile": prof,
                "header_text": (
                    header_text
                    if header_text is not None
                    else (existing_tpl.get("header_text", "") if isinstance(existing_tpl, dict) else "")
                ),
                "text_align": text_align if text_align in ("center", "left") else "center",
                "font_size": max(40, min(74, int(font_size or 56))),
                "card_theme": (
                    card_theme
                    if card_theme in ("light", "dark")
                    else (existing_tpl.get("card_theme") if isinstance(existing_tpl, dict) else None)
                ),
                "video_fit": resolved_fit or "fit_width",
            }

    base_crop = None if reset_auto_crop else record.get("base_source_crop_box", record.get("source_crop_box"))
    effective_crop = apply_manual_trim(
        base_crop,
        trim_top_pct=trim_top_pct,
        trim_bottom_pct=trim_bottom_pct,
        trim_sides_pct=trim_sides_pct,
    )

    out_video = CLIPS_DIR / f"{clip_id}.mp4"
    thumb_path = CLIPS_DIR / f"{clip_id}.jpg"

    render_studio_cfg = dict(studio_cfg)
    render_template = page_template
    render_crop = effective_crop
    if copied_from_rendered:
        render_studio_cfg["layout"] = "original"
        if apply_page_template is not True:
            render_template = None
        if not (trim_top_pct or trim_bottom_pct or trim_sides_pct):
            render_crop = None

    encoder_used = _render_from_base(
        base_video=base_video,
        out_video=out_video,
        thumb_path=thumb_path,
        segments=segments,
        studio_cfg=render_studio_cfg,
        brand_cfg=brand_cfg,
        work_dir=review_dir,
        on_log=on_log,
        page_template=render_template,
        source_crop_box=render_crop,
    )

    record["base_source_crop_box"] = base_crop
    record["source_crop_box"] = effective_crop
    record["manual_trim"] = {
        "top": float(trim_top_pct or 0.0),
        "bottom": float(trim_bottom_pct or 0.0),
        "sides": float(trim_sides_pct or 0.0),
    }
    record["segments"] = segments
    record["studio"] = studio_cfg
    record["brand"] = brand_cfg
    record["page_template"] = page_template
    record["encoder"] = encoder_used
    record["updated_at"] = datetime.now(timezone.utc).isoformat()
    meta_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return record


COLOR_PRESET_FILTERS: dict[str, str] = {
    "none": "",
    "vivid": "eq=contrast=1.12:saturation=1.28:brightness=0.02",
    "cinema": "eq=contrast=1.14:saturation=0.92:brightness=-0.02,colorbalance=rs=0.05:gs=0.01:bs=-0.06",
    "dark": "eq=contrast=1.22:saturation=0.82:brightness=-0.06",
    "bw": "hue=s=0,eq=contrast=1.15",
    "retro_vhs": "eq=contrast=1.08:saturation=0.86:brightness=0.03,colorbalance=rs=0.07:gs=0.02:bs=-0.05:rm=0.04:bm=0.03,noise=alls=10:allf=t+u",
}


def _retime_segments(
    segments: list[dict[str, Any]],
    trim_start: float,
    trim_end: float,
    speed: float,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    spd = max(0.5, min(2.0, float(speed or 1.0)))
    for seg in segments or []:
        s = float(seg.get("start", 0.0))
        e = float(seg.get("end", 0.0))
        if e <= trim_start or s >= trim_end:
            continue
        ns = max(0.0, (max(s, trim_start) - trim_start) / spd)
        ne = max(ns + 0.05, (min(e, trim_end) - trim_start) / spd)
        new_seg = dict(seg)
        new_seg["start"] = round(ns, 3)
        new_seg["end"] = round(ne, 3)
        if isinstance(seg.get("words"), list):
            new_words = []
            for w in seg["words"]:
                ws = float(w.get("start", s))
                we = float(w.get("end", e))
                if we <= trim_start or ws >= trim_end:
                    continue
                nw = dict(w)
                nw["start"] = round(max(0.0, (max(ws, trim_start) - trim_start) / spd), 3)
                nw["end"] = round(max(nw["start"] + 0.02, (min(we, trim_end) - trim_start) / spd), 3)
                new_words.append(nw)
            new_seg["words"] = new_words
        out.append(new_seg)
    return out


def strip_video_metadata(
    src_mp4: Path,
    dst_mp4: Path | None = None,
    unique_creation_time: bool = False,
) -> Path:
    """Remove TODOS os metadados (EXIF, título original, comentários, encoder, capítulos) via remux sem perda.
    Quando unique_creation_time=True, grava apenas um carimbo creation_time UTC natural com leve variação
    para que uploads de páginas diferentes nunca compartilhem estrutura temporal/hash idênticos."""
    ffmpeg = find_ffmpeg()
    target = dst_mp4 or src_mp4
    if not ffmpeg or not src_mp4.exists():
        if dst_mp4 and src_mp4 != dst_mp4 and src_mp4.exists():
            shutil.copy2(src_mp4, dst_mp4)
        return target

    in_place = target.resolve() == src_mp4.resolve()
    tmp_out = target.with_suffix(".clean.mp4") if in_place else target
    tmp_out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(src_mp4),
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
        "-c",
        "copy",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
    ]
    if unique_creation_time:
        import random as _rnd
        from datetime import datetime as _dt, timedelta as _td, timezone as _tz

        ct = (_dt.now(_tz.utc) - _td(seconds=_rnd.SystemRandom().randint(45, 720))).strftime("%Y-%m-%dT%H:%M:%S.000000Z")
        cmd.extend(["-metadata", f"creation_time={ct}"])
    cmd.extend([
        "-fflags",
        "+bitexact",
        "-movflags",
        "+faststart",
        str(tmp_out),
    ])
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode == 0 and tmp_out.exists():
        if in_place:
            shutil.move(str(tmp_out), str(target))
        return target
    if tmp_out.exists() and in_place:
        tmp_out.unlink(missing_ok=True)
    if not in_place and src_mp4.exists():
        shutil.copy2(src_mp4, target)
    return target


def studio_edit_clip(
    clip_id: str,
    trim_start: float = 0.0,
    trim_end: float | None = None,
    speed: float = 1.0,
    color_preset: str = "none",
    brightness: float = 0.0,
    contrast: float = 1.0,
    saturation: float = 1.0,
    flip_horizontal: bool = False,
    volume: float = 1.0,
    fade_in: float = 0.0,
    fade_out: float = 0.0,
    bg_music_filename: str | None = None,
    bg_music_volume: float = 0.35,
    replace_original_audio: bool = False,
    narration_text: str = "",
    narration_voice: str = "pt-BR-AntonioNeural",
    narration_rate: str = "+0%",
    narration_volume: float = 1.15,
    narration_sync_subtitles: bool = False,
    apply_page_template: bool | None = None,
    header_text: str | None = None,
    text_align: str = "center",
    font_size: int = 56,
    card_theme: str | None = None,
    video_fit: str | None = None,
    trim_top_pct: float = 0.0,
    trim_bottom_pct: float = 0.0,
    trim_sides_pct: float = 0.0,
    reset_auto_crop: bool = False,
    subtitle_enabled: bool | None = None,
    save_as_copy: bool = False,
    new_title: str | None = None,
    active_profile: dict[str, Any] | None = None,
    brand_override: dict[str, Any] | None = None,
    on_log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Editor completo e não-destrutivo do Estúdio Visual:
    corte início/fim, velocidade, filtros de cor/brilho/contraste/saturação, espelhamento,
    volume, fade-in/fade-out, template de página e opção de salvar como nova cópia."""
    from backend.core.auto_crop import apply_manual_trim

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("FFmpeg não encontrado.")

    meta_path = CLIPS_DIR / f"{clip_id}.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"Vídeo não encontrado: {clip_id}")

    record = json.loads(meta_path.read_text(encoding="utf-8"))
    src_review_dir = CACHE_DIR / "review" / clip_id
    src_review_dir.mkdir(parents=True, exist_ok=True)
    orig_base = src_review_dir / "base_orig.mp4"
    cur_base = src_review_dir / "base.mp4"
    rendered_mp4 = CLIPS_DIR / f"{clip_id}.mp4"

    # Preserva base original intacta para que edições no Estúdio sejam não-destrutivas
    copied_from_rendered = bool(record.get("base_is_rendered"))
    if orig_base.exists():
        master_source = orig_base
    elif cur_base.exists():
        shutil.copy2(cur_base, orig_base)
        master_source = orig_base
    elif rendered_mp4.exists():
        shutil.copy2(rendered_mp4, orig_base)
        master_source = orig_base
        copied_from_rendered = True
        record["base_is_rendered"] = True
    else:
        raise FileNotFoundError("Arquivo de vídeo base não encontrado.")

    src_meta = probe_video(master_source)
    total_dur = max(0.5, float(src_meta.get("duration") or record.get("duration") or 10.0))

    t_start = max(0.0, min(total_dur - 0.5, float(trim_start or 0.0)))
    t_end = total_dur if trim_end is None else max(t_start + 0.5, min(total_dur, float(trim_end)))
    cut_dur = max(0.5, t_end - t_start)
    spd = max(0.5, min(2.0, float(speed or 1.0)))
    out_dur = max(0.5, cut_dur / spd)

    # Define destino (sobrescrever ou salvar como cópia)
    if save_as_copy:
        target_id = f"{clip_id[:16]}_ed_{uuid.uuid4().hex[:4]}"
        target_review_dir = CACHE_DIR / "review" / target_id
        target_review_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(master_source, target_review_dir / "base_orig.mp4")
    else:
        target_id = clip_id
        target_review_dir = src_review_dir

    edited_base = target_review_dir / "base.mp4"

    # Monta cadeia de filtros de vídeo para o footage (aplicada antes do template/legendas)
    v_filters: list[str] = ["setpts=PTS-STARTPTS"]
    if abs(spd - 1.0) > 0.01:
        v_filters.append(f"setpts=PTS/{spd:.4f}")
    if flip_horizontal:
        v_filters.append("hflip")

    preset_vf = COLOR_PRESET_FILTERS.get((color_preset or "none").lower(), "")
    if preset_vf:
        v_filters.append(preset_vf)

    b_val = max(-0.3, min(0.3, float(brightness or 0.0)))
    c_val = max(0.6, min(1.6, float(contrast if contrast is not None else 1.0)))
    s_val = max(0.0, min(2.0, float(saturation if saturation is not None else 1.0)))
    if abs(b_val) > 0.005 or abs(c_val - 1.0) > 0.01 or abs(s_val - 1.0) > 0.01:
        v_filters.append(f"eq=brightness={b_val:.3f}:contrast={c_val:.3f}:saturation={s_val:.3f}")

    fi = max(0.0, min(6.0, float(fade_in or 0.0)))
    fo = max(0.0, min(6.0, float(fade_out or 0.0)))
    fi_eff = min(fi, out_dur * 0.45) if fi > 0.05 else 0.0
    fo_eff = min(fo, out_dur * 0.45) if fo > 0.05 else 0.0
    if fi_eff > 0.05:
        v_filters.append(f"fade=t=in:st=0:d={fi_eff:.2f}")
    if fo_eff > 0.05 and out_dur > fo_eff + 0.05:
        v_filters.append(f"fade=t=out:st={max(0.0, out_dur - fo_eff):.2f}:d={fo_eff:.2f}")

    # Prepara trilha de música livre (opcional) e narração por Voz IA (opcional)
    bg_music_path: Path | None = None
    if bg_music_filename and str(bg_music_filename).strip():
        cand = (AUDIO_TRACKS_DIR / Path(str(bg_music_filename)).name).resolve()
        if cand.exists() and cand.is_file():
            bg_music_path = cand

    narration_mp3: Path | None = None
    narration_segments: list[dict[str, Any]] | None = None
    cleaned_narration = (narration_text or "").strip()
    if cleaned_narration:
        from backend.core.tts_audio import synthesize_narration

        narration_mp3 = target_review_dir / "narration.mp3"
        _, narration_segments = synthesize_narration(
            text=cleaned_narration,
            out_mp3=narration_mp3,
            voice=narration_voice,
            rate=narration_rate,
        )

    vol = max(0.0, min(2.0, float(volume if volume is not None else 1.0)))
    bg_vol = max(0.0, min(1.5, float(bg_music_volume if bg_music_volume is not None else 0.35)))
    narr_vol = max(0.1, min(2.0, float(narration_volume if narration_volume is not None else 1.15)))

    has_orig_audio = bool(src_meta.get("has_audio", True))
    use_orig_audio = has_orig_audio and (not replace_original_audio) and (vol > 0.01)

    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{t_start:.3f}",
        "-i",
        str(master_source),
        "-t",
        f"{cut_dur:.3f}",
    ]

    # Adiciona inputs extras de áudio (música livre em loop e/ou narração IA)
    next_idx = 1
    music_idx: int | None = None
    narr_idx: int | None = None
    if bg_music_path is not None:
        cmd += ["-stream_loop", "-1", "-i", str(bg_music_path)]
        music_idx = next_idx
        next_idx += 1
    if narration_mp3 is not None:
        cmd += ["-i", str(narration_mp3)]
        narr_idx = next_idx
        next_idx += 1

    # Constrói filter_complex unificado para vídeo + mixagem limpa de áudio
    fc_parts: list[str] = [f"[0:v]{','.join(v_filters)}[v_ed]"]
    audio_mix_inputs: list[str] = []

    if use_orig_audio:
        orig_af: list[str] = ["asetpts=PTS-STARTPTS"]
        if abs(spd - 1.0) > 0.01:
            orig_af.append(f"atempo={spd:.4f}")
        if abs(vol - 1.0) > 0.01:
            orig_af.append(f"volume={vol:.2f}")
        orig_af.append(f"atrim=0:{out_dur:.3f}")
        if fi_eff > 0.05:
            orig_af.append(f"afade=t=in:st=0:d={fi_eff:.2f}:curve=qsin")
        if fo_eff > 0.05 and out_dur > fo_eff + 0.05:
            orig_af.append(f"afade=t=out:st={max(0.0, out_dur - fo_eff):.2f}:d={fo_eff:.2f}:curve=qsin")
        fc_parts.append(f"[0:a]{','.join(orig_af)}[a_orig]")
        audio_mix_inputs.append("[a_orig]")

    if music_idx is not None:
        # Se Fade In/Out estiverem ativos, acompanha exatamente a duração (padrão 3s nos últimos 3s para soar natural!)
        m_fade_in_d = min(fi_eff if fi_eff > 0.05 else 1.5, out_dur * 0.45)
        m_fade_out_d = min(fo_eff if fo_eff > 0.05 else 3.0, out_dur * 0.45)
        m_af = [
            "asetpts=PTS-STARTPTS",
            f"atrim=0:{out_dur:.3f}",
            f"volume={bg_vol:.2f}",
            f"afade=t=in:st=0:d={m_fade_in_d:.2f}:curve=qsin",
        ]
        if out_dur > m_fade_out_d + 0.05:
            m_af.append(f"afade=t=out:st={max(0.0, out_dur - m_fade_out_d):.2f}:d={m_fade_out_d:.2f}:curve=qsin")
        fc_parts.append(f"[{music_idx}:a]{','.join(m_af)}[a_bg]")
        audio_mix_inputs.append("[a_bg]")

    if narr_idx is not None:
        n_af = [
            "asetpts=PTS-STARTPTS",
            f"atrim=0:{out_dur:.3f}",
            f"volume={narr_vol:.2f}",
        ]
        fc_parts.append(f"[{narr_idx}:a]{','.join(n_af)}[a_narr]")
        audio_mix_inputs.append("[a_narr]")

    a_out_label: str | None = None
    if len(audio_mix_inputs) == 1:
        a_out_label = audio_mix_inputs[0]
    elif len(audio_mix_inputs) > 1:
        fc_parts.append(
            f"{''.join(audio_mix_inputs)}amix=inputs={len(audio_mix_inputs)}:duration=longest:dropout_transition=0:normalize=0,atrim=0:{out_dur:.3f}[a_ed]"
        )
        a_out_label = "[a_ed]"

    cmd += [
        "-filter_complex",
        ";".join(fc_parts),
        "-map",
        "[v_ed]",
        "-fps_mode",
        "cfr",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
    ]
    if a_out_label is not None:
        cmd += ["-map", a_out_label, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    else:
        cmd += ["-an"]
    cmd += ["-map_metadata", "-1", "-map_chapters", "-1", str(edited_base)]

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0 or not edited_base.exists():
        raise RuntimeError(f"Falha ao aplicar edições no Estúdio: {proc.stderr.strip()}")

    studio_cfg = dict(record.get("studio") or {})
    if narration_sync_subtitles and narration_segments:
        studio_cfg["subtitle_enabled"] = True
    elif subtitle_enabled is not None:
        studio_cfg["subtitle_enabled"] = bool(subtitle_enabled)
    brand_cfg = brand_override if brand_override is not None else (record.get("brand") or {})

    orig_segments = record.get("orig_segments", record.get("segments") or [])
    if narration_sync_subtitles and narration_segments:
        retimed_segments = narration_segments
    else:
        retimed_segments = _retime_segments(orig_segments, t_start, t_end, spd)
        # Se o usuário ativou Legendas Faladas no Estúdio para um vídeo baixado sem transcrição,
        # transcreve automaticamente o áudio do vídeo editado agora!
        if studio_cfg.get("subtitle_enabled") and not retimed_segments:
            transcribed = _transcribe_video_to_segments(edited_base, on_log=on_log)
            if transcribed:
                retimed_segments = transcribed
                if not orig_segments and t_start <= 0.05 and abs(spd - 1.0) <= 0.01:
                    orig_segments = transcribed

    existing_tpl = record.get("page_template")
    use_tpl = bool(apply_page_template) if apply_page_template is not None else bool(existing_tpl)
    page_template: dict[str, Any] | None = None
    if use_tpl:
        prof = active_profile or (existing_tpl.get("profile") if isinstance(existing_tpl, dict) else None)
        if prof:
            resolved_fit = (
                video_fit
                if video_fit in ("fit_width", "contain", "fill")
                else (existing_tpl.get("video_fit") if isinstance(existing_tpl, dict) else "fit_width")
            )
            page_template = {
                "profile": prof,
                "header_text": (
                    header_text
                    if header_text is not None
                    else (existing_tpl.get("header_text", "") if isinstance(existing_tpl, dict) else "")
                ),
                "text_align": text_align if text_align in ("center", "left") else "center",
                "font_size": max(40, min(74, int(font_size or 56))),
                "card_theme": (
                    card_theme
                    if card_theme in ("light", "dark")
                    else (existing_tpl.get("card_theme") if isinstance(existing_tpl, dict) else None)
                ),
                "video_fit": resolved_fit or "fit_width",
            }

    base_crop = None if reset_auto_crop else record.get("base_source_crop_box", record.get("source_crop_box"))
    effective_crop = apply_manual_trim(
        base_crop,
        trim_top_pct=trim_top_pct,
        trim_bottom_pct=trim_bottom_pct,
        trim_sides_pct=trim_sides_pct,
    )

    out_video = CLIPS_DIR / f"{target_id}.mp4"
    thumb_path = CLIPS_DIR / f"{target_id}.jpg"

    render_studio_cfg = dict(studio_cfg)
    render_template = page_template
    render_crop = effective_crop
    if copied_from_rendered:
        render_studio_cfg["layout"] = "original"
        if apply_page_template is not True:
            render_template = None
        if not (trim_top_pct or trim_bottom_pct or trim_sides_pct):
            render_crop = None

    encoder_used = _render_from_base(
        base_video=edited_base,
        out_video=out_video,
        thumb_path=thumb_path,
        segments=retimed_segments,
        studio_cfg=render_studio_cfg,
        brand_cfg=brand_cfg,
        work_dir=target_review_dir,
        on_log=on_log,
        page_template=render_template,
        source_crop_box=render_crop,
    )

    new_record = dict(record)
    new_record["id"] = target_id
    if new_title and new_title.strip():
        new_record["title"] = new_title.strip()
    elif save_as_copy:
        base_title = str(record.get("title") or target_id).strip()
        new_record["title"] = f"{base_title} (Editado)"
    new_record["duration"] = round(out_dur, 2)
    new_record["orig_duration"] = round(total_dur, 2)
    new_record["video_file"] = out_video.name
    new_record["thumb_file"] = thumb_path.name if thumb_path.exists() else None
    new_record["has_review_base"] = True
    new_record["orig_segments"] = orig_segments
    new_record["segments"] = retimed_segments
    new_record["base_source_crop_box"] = base_crop
    new_record["source_crop_box"] = effective_crop
    new_record["studio"] = studio_cfg
    new_record["brand"] = brand_cfg
    new_record["page_template"] = page_template
    new_record["studio_edits"] = {
        "trim_start": round(t_start, 2),
        "trim_end": round(t_end, 2),
        "speed": spd,
        "color_preset": color_preset,
        "brightness": b_val,
        "contrast": c_val,
        "saturation": s_val,
        "flip_horizontal": flip_horizontal,
        "volume": vol,
        "fade_in": fi,
        "fade_out": fo,
        "bg_music_filename": bg_music_path.name if bg_music_path else "",
        "bg_music_volume": bg_vol,
        "replace_original_audio": bool(replace_original_audio),
        "narration_text": cleaned_narration,
        "narration_voice": narration_voice,
        "narration_rate": narration_rate,
        "narration_volume": narr_vol,
        "narration_sync_subtitles": bool(narration_sync_subtitles),
        "trim_top_pct": trim_top_pct,
        "trim_bottom_pct": trim_bottom_pct,
        "trim_sides_pct": trim_sides_pct,
        "video_fit": (page_template or {}).get("video_fit", "fit_width"),
    }
    new_record["encoder"] = encoder_used
    new_record["updated_at"] = datetime.now(timezone.utc).isoformat()
    if save_as_copy:
        new_record["created_at"] = datetime.now(timezone.utc).isoformat()

    (CLIPS_DIR / f"{target_id}.json").write_text(
        json.dumps(new_record, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return new_record
