"""Motor Híbrido de Vídeo Real IA + 3D Depth Parallax Cinematográfico para Novelas & Séries IA.

Arquitetura em Cascata (100% Grátis):
  1. Servidor GPU Próprio no Google Colab / Kaggle (1-Clique · Wan 2.2 / LTX-Video via FastAPI + Cloudflare Tunnel)
  2. Hugging Face ZeroGPU Spaces (Grátis com cota diária · Wan 2.2 / LTX-Video via gradio_client)
  3. Fallback Local Ilimitado: Motor 3D Depth Parallax + Atmosfera Cinematográfica por Gênero
     (separa primeiro plano e fundo em 3D real, move a câmera com paralaxe + partículas/raios solares/chuva/grão VHS)
"""
from __future__ import annotations

import base64
import io
import math
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Callable

import httpx
import numpy as np
from PIL import Image, ImageFilter

from backend.core.composer import OUT_H, OUT_W

PHAI_DEFAULT_BASE_URL = "https://myrikko.ai/api/v3"

# Spaces públicos oficiais com GPU ZeroGPU gratuita no Hugging Face (ordem de preferência)
DEFAULT_HF_VIDEO_SPACES: list[dict[str, str]] = [
    {"space": "Wan-AI/Wan2.2-I2V-A14B", "mode": "i2v", "label": "Wan 2.2 I2V (HF ZeroGPU)"},
    {"space": "Lightricks/LTX-Video-Distilled", "mode": "i2v", "label": "LTX-Video Distilled (HF ZeroGPU)"},
    {"space": "Lightricks/ltx-video-distilled", "mode": "t2v", "label": "LTX-Video T2V (HF ZeroGPU)"},
    {"space": "Wan-AI/Wan2.1", "mode": "t2v", "label": "Wan 2.1 (HF ZeroGPU)"},
]


def _extract_video_path_from_gradio_result(result: Any) -> str | None:
    """Extrai o caminho local ou URL de vídeo MP4 de retornos variados do gradio_client."""
    if isinstance(result, str) and result.strip():
        s = result.strip()
        if s.lower().endswith((".mp4", ".webm", ".mov")) or Path(s).exists():
            return s
        return None
    if isinstance(result, dict):
        for key in ("video", "path", "url", "value"):
            v = result.get(key)
            found = _extract_video_path_from_gradio_result(v)
            if found:
                return found
    if isinstance(result, (list, tuple)):
        for item in result:
            found = _extract_video_path_from_gradio_result(item)
            if found:
                return found
    return None


def try_colab_video_api(
    prompt: str,
    image_path: Path | None,
    colab_url: str,
    out_mp4: Path,
    duration_sec: float = 5.0,
    seed: int = 42,
) -> tuple[bool, str]:
    """Chama o servidor GPU gratuito do usuário no Google Colab / Kaggle (Wan 2.2 / LTX-Video)."""
    base = (colab_url or "").strip().rstrip("/")
    if not base or not base.startswith(("http://", "https://")):
        return False, "URL do Servidor Colab GPU não configurada."

    payload: dict[str, Any] = {
        "prompt": prompt[:750],
        "duration": max(2.0, min(8.0, float(duration_sec))),
        "seed": int(seed),
        "width": 512,
        "height": 896,
    }
    if image_path and image_path.exists():
        try:
            payload["image_base64"] = base64.b64encode(image_path.read_bytes()).decode("ascii")
        except Exception:
            pass

    try:
        r = httpx.post(
            f"{base}/generate-video",
            json=payload,
            timeout=180.0,
            follow_redirects=True,
        )
        if r.status_code == 200 and len(r.content) > 25_000:
            ct = (r.headers.get("content-type") or "").lower()
            if "video" in ct or "octet-stream" in ct or r.content[4:8] == b"ftyp":
                out_mp4.parent.mkdir(parents=True, exist_ok=True)
                out_mp4.write_bytes(r.content)
                return True, ""
            # Também aceita resposta JSON com video_base64 ou video_url
            try:
                data = r.json()
                if data.get("video_base64"):
                    raw = base64.b64decode(data["video_base64"])
                    if len(raw) > 25_000:
                        out_mp4.parent.mkdir(parents=True, exist_ok=True)
                        out_mp4.write_bytes(raw)
                        return True, ""
                if data.get("video_url"):
                    dl = httpx.get(str(data["video_url"]), timeout=60.0, follow_redirects=True)
                    if dl.status_code == 200 and len(dl.content) > 25_000:
                        out_mp4.parent.mkdir(parents=True, exist_ok=True)
                        out_mp4.write_bytes(dl.content)
                        return True, ""
            except Exception:
                pass
        return False, f"Colab GPU HTTP {r.status_code}: {(r.text or '')[:140]}"
    except Exception as exc:
        return False, f"Colab GPU indisponível ({str(exc)[:110]})"


def try_hf_zerogpu_video(
    prompt: str,
    image_path: Path | None,
    hf_token: str,
    out_mp4: Path,
    space_override: str = "",
) -> tuple[bool, str]:
    """Tenta gerar vídeo real (Wan 2.2 / LTX-Video) usando Spaces gratuitos ZeroGPU no Hugging Face."""
    try:
        from gradio_client import Client, handle_file
    except ImportError:
        return False, "gradio_client não instalado no ambiente Python."

    spaces_to_try: list[dict[str, str]] = []
    if space_override and space_override.strip():
        spaces_to_try.append({"space": space_override.strip(), "mode": "auto", "label": space_override.strip()})
    spaces_to_try.extend(DEFAULT_HF_VIDEO_SPACES)

    last_err = "Spaces ZeroGPU ocupados ou cota diária esgotada."
    token_arg = hf_token.strip() if hf_token and hf_token.strip() else None

    for item in spaces_to_try:
        sp = item["space"]
        try:
            client = Client(sp, token=token_arg, verbose=False)
            api_info = client.view_api(return_format="dict") or {}
            named = api_info.get("named_endpoints") or {}

            # Procura o melhor endpoint de geração de vídeo no Space
            target_ep = None
            target_params: list[dict[str, Any]] = []
            for ep_name, ep_spec in named.items():
                low = ep_name.lower()
                if any(k in low for k in ("generate", "predict", "infer", "run", "video", "i2v", "t2v")):
                    target_ep = ep_name
                    target_params = ep_spec.get("parameters") or []
                    break
            if not target_ep and named:
                target_ep = next(iter(named.keys()))
                target_params = (named[target_ep] or {}).get("parameters") or []
            if not target_ep:
                continue

            kwargs: dict[str, Any] = {}
            img_bound = False
            prompt_bound = False
            for p in target_params:
                pname = str(p.get("parameter_name") or "").strip()
                comp = str(p.get("component") or "").lower()
                low_name = pname.lower()
                if not pname:
                    continue
                if ("image" in comp or "image" in low_name or "img" in low_name) and not img_bound:
                    if image_path and image_path.exists():
                        kwargs[pname] = handle_file(str(image_path))
                        img_bound = True
                    elif p.get("parameter_has_default"):
                        continue
                elif ("prompt" in low_name or "text" in low_name) and "neg" not in low_name and not prompt_bound:
                    kwargs[pname] = prompt[:500]
                    prompt_bound = True
                elif "neg" in low_name and "prompt" in low_name:
                    kwargs[pname] = "text, watermark, blurry, deformed, static image, low quality"
                elif p.get("parameter_has_default"):
                    continue

            if not prompt_bound and not img_bound:
                continue

            result = client.predict(api_name=target_ep, **kwargs)
            vid_ref = _extract_video_path_from_gradio_result(result)
            if not vid_ref:
                last_err = f"{sp}: retorno sem vídeo MP4."
                continue

            out_mp4.parent.mkdir(parents=True, exist_ok=True)
            if vid_ref.startswith(("http://", "https://")):
                dl = httpx.get(vid_ref, timeout=60.0, follow_redirects=True)
                if dl.status_code == 200 and len(dl.content) > 20_000:
                    out_mp4.write_bytes(dl.content)
                    return True, ""
            else:
                src_p = Path(vid_ref)
                if src_p.exists() and src_p.stat().st_size > 20_000:
                    shutil.copy2(src_p, out_mp4)
                    return True, ""
        except Exception as exc:
            msg = str(exc)
            if "zerogpu" in msg.lower() or "quota" in msg.lower() or "exceeded" in msg.lower():
                last_err = f"{sp}: cota diária ZeroGPU atingida (configure seu token grátis HF ou use o Colab 1-Clique)."
            else:
                last_err = f"{sp}: {msg[:110]}"
            continue

    return False, last_err


def _encode_first_frame_data_uri(image_path: Path, max_side: int = 1280) -> str:
    """Converte imagem local em JPEG otimizado (data:image/jpeg;base64,...) compatível com Phai-M1 first_frame."""
    im = Image.open(image_path).convert("RGB")
    w, h = im.size
    if max(w, h) > max_side:
        scale = max_side / float(max(w, h))
        im = im.resize((max(64, int(round(w * scale))), max(64, int(round(h * scale)))), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=90, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def build_phai_m1_prompt(
    scene_prompt: str,
    narration: str = "",
    character_bible: str = "",
    visual_style: str = "cinematic",
    include_dialogue: bool = False,
    language: str = "pt",
) -> str:
    """Formata prompt seguindo o guia oficial da Phai-M1 (LTX-2.5):
    começa pela ação/enquadramento, evita frases negativas ('no text/no subtitles') e descreve áudio natural."""
    raw = re.sub(r"\s+", " ", (scene_prompt or "").strip())
    # Remove negativas que a doc oficial do Phai-M1 pede explicitamente para omitir
    raw = re.sub(
        r",?\s*\b(?:strictly\s+)?no\s+(?:on-screen\s+)?(?:text|subtitles|captions|watermark|watermarks|dialogue|background music|overlays)\b\.?",
        "",
        raw,
        flags=re.IGNORECASE,
    )
    raw = re.sub(r"\s*,\s*,+", ", ", raw).strip(" ,.")

    bible = re.sub(r"\s+", " ", (character_bible or "").strip())
    if len(bible) > 160:
        bible = bible[:160].rsplit(" ", 1)[0].rstrip(",.;:")

    parts: list[str] = []
    if raw:
        parts.append(raw)
    if bible and bible.lower() not in raw.lower():
        parts.append(f"Main subject and setting: {bible}")

    if visual_style == "retro_vlog_golden":
        parts.append("Shot on handheld camera in warm late-afternoon golden-hour natural sunlight with shallow depth of field and lifelike skin textures")
    elif visual_style == "vhs_90s":
        parts.append("Warm 1990s analog film lighting, gentle nostalgic color warmth, authentic everyday details")
    elif visual_style == "anime":
        parts.append("Expressive cinematic 2D anime animation with vivid lighting and smooth motion")
    elif visual_style == "pixar_3d":
        parts.append("Expressive stylized 3D CG animation with warm volumetric lighting and rich textures")
    elif visual_style == "paradise_4k":
        parts.append("Smooth aerial cinematic camera glide over crystal-clear turquoise water in golden sunlight")

    narr_clean = re.sub(r"\s+", " ", (narration or "").strip()).replace('"', "'")
    lang_spoken = {
        "pt": "natural Brazilian Portuguese",
        "en": "natural American English",
        "es": "natural Latin American Spanish",
    }.get(language, "natural Brazilian Portuguese")

    if include_dialogue and narr_clean:
        parts.append(f'Clear synchronized speech in {lang_spoken}: "{narr_clean}", with subtle realistic ambient sound matching the environment')
    else:
        parts.append("Smooth continuous cinematic motion with natural realistic ambient stereo sound matching the scene")

    return ". ".join(p.strip(". ") for p in parts if p.strip()) + "."


def _extract_phai_video_url(data: dict[str, Any], base_url: str) -> str:
    """Extrai a URL do MP4 final da resposta do task da Phai-M1 (MyRikko / console Ark)."""
    if not isinstance(data, dict):
        return ""
    cands = [
        (data.get("content") or {}).get("video_url") if isinstance(data.get("content"), dict) else None,
        data.get("video_url"),
        data.get("url"),
        data.get("archive_url"),
        (data.get("output") or {}).get("video_url") if isinstance(data.get("output"), dict) else None,
        (data.get("result") or {}).get("video_url") if isinstance(data.get("result"), dict) else None,
    ]
    for raw in cands:
        if isinstance(raw, str) and raw.strip():
            u = raw.strip()
            if u.startswith(("http://", "https://")):
                return u
            if u.startswith("/"):
                m = re.match(r"^(https?://[^/]+)", base_url.strip())
                if m:
                    return f"{m.group(1)}{u}"
    return ""


def try_phai_m1_video_api(
    prompt: str,
    api_key: str,
    out_mp4: Path,
    duration_sec: int = 5,
    resolution: str = "720p",
    ratio: str = "9:16",
    seed: int | None = None,
    first_frame_path: Path | None = None,
    base_url: str = PHAI_DEFAULT_BASE_URL,
    on_status: Callable[[str], None] | None = None,
    poll_interval_sec: float = 3.0,
    max_wait_sec: int = 300,
) -> tuple[bool, str]:
    """Gera vídeo real (5–20s, 9:16) com ÁUDIO NATIVO sincronizado via API oficial Phai-M1 (4Paradigm / MyRikko)."""
    key = (api_key or "").strip()
    if not key:
        return (
            False,
            "Chave API Phai-M1 (MyRikko) não configurada. Pegue sua chave grátis em https://myrikko.ai/models/phanthy/phai-m1 e salve em Configurações → IA!",
        )

    base = (base_url or PHAI_DEFAULT_BASE_URL).strip().rstrip("/")
    if not base.startswith(("http://", "https://")):
        base = PHAI_DEFAULT_BASE_URL
    tasks_url = base if base.endswith("/contents/generations/tasks") else f"{base}/contents/generations/tasks"

    res_val = resolution if resolution in ("480p", "720p", "1080p") else "720p"
    ratio_val = ratio if ratio in ("9:16", "16:9", "1:1", "3:4", "4:3") else "9:16"
    dur_val = max(5, min(20, int(round(float(duration_sec or 5)))))

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}" if not key.lower().startswith("bearer ") else key,
    }

    content: list[dict[str, Any]] = [{"type": "text", "text": str(prompt or "A cinematic scene")[:1800]}]
    has_first_frame = False
    if first_frame_path and first_frame_path.exists():
        try:
            data_uri = _encode_first_frame_data_uri(first_frame_path)
            content.append({"type": "image_url", "role": "first_frame", "image_url": {"url": data_uri}})
            has_first_frame = True
        except Exception:
            has_first_frame = False

    payload: dict[str, Any] = {
        "model": "phai-m1",
        "content": content,
        "resolution": res_val,
        "ratio": ratio_val,
        "duration": dur_val,
    }
    if seed is not None:
        payload["seed"] = int(seed)

    try:
        if on_status:
            on_status(f"Phai-M1: enviando tarefa ({dur_val}s · {res_val} {ratio_val})...")
        r = httpx.post(tasks_url, headers=headers, json=payload, timeout=45.0, follow_redirects=True)
        # Se a API rejeitar data URI no first_frame com 400, tenta automaticamente em Text-to-Video puro!
        if r.status_code == 400 and has_first_frame:
            payload_t2v = dict(payload)
            payload_t2v["content"] = [content[0]]
            r = httpx.post(tasks_url, headers=headers, json=payload_t2v, timeout=45.0, follow_redirects=True)

        if r.status_code in (401, 403):
            return False, "Phai-M1 (401/403): chave API inválida ou expirada. Verifique em Configurações → IA (https://myrikko.ai/models/phanthy/phai-m1)."
        if r.status_code >= 400:
            return False, f"Phai-M1 HTTP {r.status_code}: {(r.text or '')[:180]}"

        created = r.json() if r.content else {}
        task_id = str(created.get("id") or created.get("task_id") or "").strip()
        if not task_id:
            # Alguns proxies retornam o vídeo pronto diretamente
            direct_url = _extract_phai_video_url(created, base)
            if not direct_url:
                return False, f"Phai-M1 não retornou task id: {str(created)[:150]}"
            video_url = direct_url
        else:
            video_url = ""
            started = time.monotonic()
            stage_labels = {
                "waiting": "na fila (aguardando GPU)",
                "stage_1": "gerando movimento e cena (etapa 1/2)",
                "stage_2": "refinando detalhes e áudio (etapa 2/2)",
                "decode": "finalizando MP4 + áudio",
            }
            while (time.monotonic() - started) < max(10, int(max_wait_sec)):
                time.sleep(max(0.05, float(poll_interval_sec)))
                pr = httpx.get(f"{tasks_url}/{task_id}", headers={"Authorization": headers["Authorization"]}, timeout=30.0, follow_redirects=True)
                if pr.status_code in (502, 503, 504):
                    continue
                if pr.status_code >= 400:
                    return False, f"Phai-M1 status HTTP {pr.status_code}: {(pr.text or '')[:150]}"
                job = pr.json() if pr.content else {}
                st = str(job.get("status") or "").lower()
                if st in ("succeeded", "completed", "done"):
                    video_url = _extract_phai_video_url(job, base)
                    if not video_url:
                        return False, "Phai-M1 concluiu a tarefa, mas não retornou video_url."
                    break
                if st in ("failed", "error", "cancelled", "canceled"):
                    err_obj = job.get("error")
                    err_msg = err_obj.get("message") if isinstance(err_obj, dict) else str(err_obj or "falha desconhecida")
                    return False, f"Phai-M1 falhou: {str(err_msg)[:160]}"
                if on_status:
                    stage = str((job.get("metadata") or {}).get("stage") or "").lower()
                    lbl = stage_labels.get(stage) or (st or "processando")
                    elapsed = int(time.monotonic() - started)
                    on_status(f"Phai-M1 ({elapsed}s): {lbl}...")

            if not video_url:
                return False, f"Phai-M1 expirou após {int(max_wait_sec)}s aguardando geração."

        # Download do MP4 final (com retry para 502/503 transitórios)
        if on_status:
            on_status("Phai-M1: baixando vídeo MP4 + áudio nativo...")
        last_dl_err = ""
        for attempt in range(3):
            if attempt:
                time.sleep(1.5 * attempt)
            dl = httpx.get(video_url, timeout=90.0, follow_redirects=True)
            if dl.status_code == 200 and len(dl.content) > 10_000:
                out_mp4.parent.mkdir(parents=True, exist_ok=True)
                out_mp4.write_bytes(dl.content)
                return True, ""
            last_dl_err = f"HTTP {dl.status_code} ({len(dl.content)} bytes)"
            if dl.status_code not in (502, 503, 504):
                break
        return False, f"Phai-M1 gerou o vídeo mas o download falhou ({last_dl_err})."
    except Exception as exc:
        return False, f"Phai-M1 erro de conexão: {str(exc)[:140]}"


def try_free_cloud_video_cascade(
    prompt: str,
    image_path: Path | None,
    ai_cfg: dict[str, Any],
    out_mp4: Path,
    duration_sec: float = 5.0,
    seed: int = 42,
    colab_only: bool = False,
) -> tuple[bool, str, str]:
    """Cascata gratuita de Vídeo Real IA: Colab GPU Próprio -> Phai-M1 (MyRikko API Grátis) -> Hugging Face ZeroGPU (Wan 2.2 / LTX)."""
    colab_url = str(ai_cfg.get("colab_video_url") or "").strip()
    phai_key = str(ai_cfg.get("phai_api_key") or "").strip()
    phai_base = str(ai_cfg.get("phai_base_url") or PHAI_DEFAULT_BASE_URL).strip()
    phai_res = str(ai_cfg.get("phai_resolution") or "720p").strip()
    hf_token = str(ai_cfg.get("hf_api_key") or "").strip()
    hf_space = str(ai_cfg.get("hf_video_space") or "").strip()

    errors: list[str] = []
    if colab_url:
        ok, err = try_colab_video_api(
            prompt=prompt,
            image_path=image_path,
            colab_url=colab_url,
            out_mp4=out_mp4,
            duration_sec=duration_sec,
            seed=seed,
        )
        if ok:
            return True, "colab_wan_ltx", ""
        errors.append(err)
    elif colab_only:
        return (
            False,
            "",
            "Cole a URL do seu Notebook Colab GPU em Configurações → IA (ou baixe o notebook 1-clique lá).",
        )

    if not colab_only and phai_key:
        ok, err = try_phai_m1_video_api(
            prompt=build_phai_m1_prompt(prompt),
            api_key=phai_key,
            out_mp4=out_mp4,
            duration_sec=max(5, min(20, int(round(duration_sec or 5)))),
            resolution=phai_res,
            ratio="9:16",
            seed=seed,
            first_frame_path=image_path,
            base_url=phai_base,
        )
        if ok:
            return True, "phai_m1", ""
        errors.append(err)

    if not colab_only:
        ok, err = try_hf_zerogpu_video(
            prompt=prompt,
            image_path=image_path,
            hf_token=hf_token,
            out_mp4=out_mp4,
            space_override=hf_space,
        )
        if ok:
            return True, "hf_zerogpu_video", ""
        errors.append(err)

    return False, "", " | ".join(e for e in errors if e)


# ---------------------------------------------------------------------------
# Motor Local Ilimitado: 3D Depth Parallax + Atmosfera Cinematográfica
# ---------------------------------------------------------------------------

def _estimate_scene_depth_map(rgb_small: np.ndarray) -> np.ndarray:
    """Estima mapa de profundidade suave [0.0 = fundo distante, 1.0 = primeiro plano próximo]
    combinando perspectiva vertical, nitidez/foco local e peso central do sujeito."""
    h, w, _ = rgb_small.shape
    gray = (0.299 * rgb_small[:, :, 0] + 0.587 * rgb_small[:, :, 1] + 0.114 * rgb_small[:, :, 2]) / 255.0

    # 1. Gradiente vertical de perspectiva (céu/topo = fundo, base/chão = mais próximo)
    y_norm = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    persp = np.repeat(y_norm ** 1.15, w, axis=1)

    # 2. Mapa de foco/nitidez local (objetos em foco têm mais energia de borda que bokeh de fundo)
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    edge = np.clip((gx + gy) * 4.5, 0.0, 1.0)
    edge_img = Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=14))
    focus_map = np.asarray(edge_img, dtype=np.float32) / 255.0

    # 3. Prior de sujeito no centro-inferior (típico de retratos/personagens 9:16)
    xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    ys = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    center_blob = np.exp(-((xs / 0.68) ** 2 + ((ys - 0.12) / 0.72) ** 2)).astype(np.float32)

    depth = 0.48 * persp + 0.30 * focus_map + 0.22 * center_blob
    # Suavização pesada evita qualquer distorção/rasgo nas bordas durante o deslocamento 3D
    d_min, d_max = float(depth.min()), float(depth.max())
    if d_max - d_min > 1e-5:
        depth = (depth - d_min) / (d_max - d_min)
    depth_img = Image.fromarray((depth * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=18))
    return (np.asarray(depth_img, dtype=np.float32) / 255.0).clip(0.0, 1.0)


def _select_atmosphere_mode(visual_style: str, genre: str) -> str:
    st = (visual_style or "").lower()
    gn = (genre or "").lower()
    if gn == "viagens" or st in ("paradise_4k", "retro_vlog_golden"):
        return "sunbeams"
    if gn == "nostalgia_retro" or st in ("vhs_90s", "kodak_80s", "vintage_50s_70s", "retro_2000s"):
        return "retro_film"
    if gn == "suspense" or st == "dark_suspense":
        return "rain_noir"
    return "cinema_embers"


def _apply_atmosphere_overlay(
    frame: np.ndarray,
    t_norm: float,
    atmo_mode: str,
    particles: dict[str, np.ndarray],
    vignette: np.ndarray,
    rng: np.random.Generator,
) -> np.ndarray:
    """Aplica iluminação volumétrica, partículas e textura cinematográfica por gênero."""
    h, w, _ = frame.shape
    out = frame.astype(np.float32)

    if atmo_mode == "sunbeams":
        # Raios solares dourados suaves + partículas de poeira luminosa flutuando
        yy = particles["yy"]
        xx = particles["xx"]
        beam = np.clip(1.0 - np.abs((xx * 0.75 + yy * 0.45) - (0.35 + 0.16 * math.sin(t_norm * math.pi))), 0.0, 1.0) ** 3
        glow = beam * (0.14 + 0.05 * math.sin(t_norm * math.tau))
        out[:, :, 0] += glow * 255.0 * 0.95
        out[:, :, 1] += glow * 255.0 * 0.80
        out[:, :, 2] += glow * 255.0 * 0.45
        for px, py, vx, vy, rad, alpha in particles["specs"]:
            cx = int(((px + vx * t_norm) % 1.0) * (w - 1))
            cy = int(((py + vy * t_norm) % 1.0) * (h - 1))
            r = int(rad)
            y0, y1 = max(0, cy - r), min(h, cy + r + 1)
            x0, x1 = max(0, cx - r), min(w, cx + r + 1)
            out[y0:y1, x0:x1, 0] += alpha * 255.0
            out[y0:y1, x0:x1, 1] += alpha * 235.0
            out[y0:y1, x0:x1, 2] += alpha * 175.0

    elif atmo_mode == "retro_film":
        # Grão analógico quente + micro-oscilação de projetor 35mm + vinheta quente
        flicker = 1.0 + 0.025 * math.sin(t_norm * 24.0)
        out *= flicker
        grain = rng.normal(0.0, 6.5, size=(h, w, 1)).astype(np.float32)
        out += grain
        out[:, :, 0] *= 1.04
        out[:, :, 2] *= 0.94
        out *= vignette

    elif atmo_mode == "rain_noir":
        # Chuva diagonal fina + tom azulado sombrio + vinheta dramática
        out[:, :, 0] *= 0.90
        out[:, :, 1] *= 0.95
        out[:, :, 2] *= 1.07
        for px, py, vx, vy, length, alpha in particles["specs"]:
            cx = int(((px + vx * t_norm * 3.8) % 1.0) * (w - 1))
            cy = int(((py + vy * t_norm * 4.5) % 1.0) * (h - 1))
            L = int(length)
            for k in range(L):
                yy_k = cy + k
                xx_k = cx - (k // 3)
                if 0 <= yy_k < h and 0 <= xx_k < w:
                    out[yy_k, xx_k, :] += alpha * 175.0
        out *= vignette

    else:  # cinema_embers (novela / fé / motivacional / drama)
        for px, py, vx, vy, rad, alpha in particles["specs"]:
            cx = int(((px + vx * t_norm + 0.015 * math.sin(t_norm * 6.0 + py * 10.0)) % 1.0) * (w - 1))
            cy = int(((py - vy * t_norm) % 1.0) * (h - 1))
            r = int(rad)
            y0, y1 = max(0, cy - r), min(h, cy + r + 1)
            x0, x1 = max(0, cx - r), min(w, cx + r + 1)
            out[y0:y1, x0:x1, 0] += alpha * 255.0
            out[y0:y1, x0:x1, 1] += alpha * 210.0
            out[y0:y1, x0:x1, 2] += alpha * 130.0
        out *= vignette

    return np.clip(out, 0, 255).astype(np.uint8)


def render_3d_parallax_clip(
    image_png: Path,
    duration_sec: float,
    motion: str,
    out_mp4: Path,
    ffmpeg: str,
    visual_style: str = "cinematic",
    genre: str = "novela",
    seed: int = 42,
    badge_overlay_png: Path | None = None,
) -> None:
    """Renderiza cena 9:16 com movimento real de câmera em Paralaxe 3D (Depth Map) + atmosfera cinematográfica.
    Usa processamento vetorizado em 540x960 + upscale Lanczos no FFmpeg para 1080x1920 30fps (rápido e nítido!)."""
    dur = max(1.2, float(duration_sec))
    work_w, work_h = 540, 960
    fps = 24
    total_frames = max(28, int(round(dur * fps)))

    im = Image.open(image_png).convert("RGB")
    # Cover-crop exato 9:16
    iw, ih = im.size
    target_ratio = work_w / work_h
    cur_ratio = iw / max(1, ih)
    if cur_ratio > target_ratio:
        nw = int(ih * target_ratio)
        left = (iw - nw) // 2
        im = im.crop((left, 0, left + nw, ih))
    else:
        nh = int(iw / target_ratio)
        top = (ih - nh) // 2
        im = im.crop((0, top, iw, top + nh))
    im_small = im.resize((work_w, work_h), Image.Resampling.LANCZOS)
    src = np.asarray(im_small, dtype=np.uint8)

    depth = _estimate_scene_depth_map(src)
    atmo_mode = _select_atmosphere_mode(visual_style, genre)
    rng = np.random.default_rng(abs(int(seed)) % (2**31 - 1))

    # Pré-computa grade base, vinheta e partículas uma única vez por cena
    base_y, base_x = np.meshgrid(
        np.arange(work_h, dtype=np.float32),
        np.arange(work_w, dtype=np.float32),
        indexing="ij",
    )
    yn = (base_y / (work_h - 1)) * 2.0 - 1.0
    xn = (base_x / (work_w - 1)) * 2.0 - 1.0
    vignette = (1.0 - 0.24 * np.clip(xn * xn * 0.55 + yn * yn * 0.45, 0.0, 1.35))[:, :, None].astype(np.float32)

    n_part = 55 if atmo_mode == "rain_noir" else 28
    specs = []
    for _ in range(n_part):
        px = float(rng.uniform(0.0, 1.0))
        py = float(rng.uniform(0.0, 1.0))
        if atmo_mode == "rain_noir":
            specs.append((px, py, -0.06, 0.35, float(rng.integers(10, 22)), float(rng.uniform(0.22, 0.42))))
        else:
            specs.append((px, py, float(rng.uniform(-0.04, 0.04)), float(rng.uniform(0.05, 0.14)), float(rng.integers(1, 3)), float(rng.uniform(0.14, 0.34))))

    particles = {
        "specs": specs,
        "xx": (base_x / work_w).astype(np.float32),
        "yy": (base_y / work_h).astype(np.float32),
    }

    # Intensidade real de paralaxe 3D (foreground desloca muito mais que background)
    max_shift_x = work_w * 0.042
    max_shift_y = work_h * 0.022
    # Overscan (margem de segurança de 8%) para nunca aparecer borda preta durante o deslocamento 3D
    cx_f = work_w * 0.5
    cy_f = work_h * 0.5

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    if badge_overlay_png and badge_overlay_png.exists():
        cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{work_w}x{work_h}",
            "-r", str(fps),
            "-i", "-",
            "-i", str(badge_overlay_png),
            "-filter_complex", f"[0:v]scale={OUT_W}:{OUT_H}:flags=lanczos,fps=30,setsar=1[bg];[bg][1:v]overlay=0:0",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-an",
            str(out_mp4),
        ]
    else:
        cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{work_w}x{work_h}",
            "-r", str(fps),
            "-i", "-",
            "-vf", f"scale={OUT_W}:{OUT_H}:flags=lanczos,fps=30,setsar=1",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-an",
            str(out_mp4),
        ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for i in range(total_frames):
            t = i / max(1, total_frames - 1)
            # Curva suave (ease-in-out)
            ease = 0.5 - 0.5 * math.cos(math.pi * t)
            sway = math.sin(t * math.pi)

            if motion == "zoom_out":
                zoom = 1.15 - 0.09 * ease
                dx_cam = (ease - 0.5) * max_shift_x * 0.6
                dy_cam = (0.5 - ease) * max_shift_y
            elif motion == "pan_left":
                zoom = 1.11 + 0.03 * sway
                dx_cam = (0.5 - ease) * max_shift_x * 1.45
                dy_cam = math.sin(t * math.pi) * max_shift_y * 0.4
            elif motion == "pan_right":
                zoom = 1.11 + 0.03 * sway
                dx_cam = (ease - 0.5) * max_shift_x * 1.45
                dy_cam = -math.sin(t * math.pi) * max_shift_y * 0.4
            else:  # zoom_in (3D Dolly Push-In com paralaxe profunda!)
                zoom = 1.07 + 0.11 * ease
                dx_cam = sway * max_shift_x * 0.55
                dy_cam = -ease * max_shift_y * 0.85

            # Zoom por camada de profundidade: primeiro plano aproxima mais rápido que o fundo (efeito 3D real!)
            layer_zoom = zoom + (depth - 0.45) * (0.065 * ease if motion != "zoom_out" else 0.065 * (1.0 - ease))
            parallax_factor = 0.25 + 1.35 * depth

            map_x = (base_x - cx_f) / layer_zoom + cx_f - dx_cam * parallax_factor
            map_y = (base_y - cy_f) / layer_zoom + cy_f - dy_cam * parallax_factor

            xi = np.clip(np.rint(map_x).astype(np.int32), 0, work_w - 1)
            yi = np.clip(np.rint(map_y).astype(np.int32), 0, work_h - 1)
            warped = src[yi, xi]

            frame_out = _apply_atmosphere_overlay(warped, t, atmo_mode, particles, vignette, rng)
            proc.stdin.write(frame_out.tobytes())

        proc.stdin.close()
        stderr_data = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        ret = proc.wait(timeout=120)
        if ret != 0 or not out_mp4.exists():
            raise RuntimeError(f"Falha ao renderizar cena 3D Parallax: {stderr_data.strip()}")
    finally:
        if proc.poll() is None:
            proc.kill()
