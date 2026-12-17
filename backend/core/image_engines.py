"""Motor unificado de Geração de Imagens com IA (Nano Banana, FLUX, GPT-Image-1, Cloudflare, HuggingFace, Together, OpenRouter, fal.ai, Pollinations).

Suporta proporções exatas (4:5 Feed, 1:1 Quadrado, 9:16 Vertical/Reels), referência de personagem
no Nano Banana e enriquecimento automático de prompt fotográfico sem texto/marca d'água.
"""
from __future__ import annotations

import base64
import io
import re
import time
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

import httpx
from PIL import Image

ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "4:5": (1024, 1280),
    "1:1": (1024, 1024),
    "9:16": (768, 1344),
}


def fit_cover_aspect(img: Image.Image, aspect_ratio: str = "4:5") -> Image.Image:
    targets = {"4:5": (1080, 1350), "1:1": (1080, 1080), "9:16": (1080, 1920)}
    tw, th = targets.get(aspect_ratio, (1080, 1350))
    im = img.convert("RGB")
    sw, sh = im.size
    tr = tw / max(1, th)
    sr = sw / max(1, sh)
    if sr > tr:
        nw = int(sh * tr)
        x0 = (sw - nw) // 2
        im = im.crop((x0, 0, x0 + nw, sh))
    else:
        nh = int(sw / tr)
        y0 = (sh - nh) // 2
        im = im.crop((0, y0, sw, y0 + nh))
    return im.resize((tw, th), Image.Resampling.LANCZOS)


def enhance_editorial_prompt(prompt: str, aspect_ratio: str = "4:5", for_card: bool = False) -> str:
    """Enriquece prompts para máxima nitidez fotográfica, luz natural realista e ZERO texto/marca d'água."""
    clean = re.sub(r"\s+", " ", (prompt or "").strip())
    low = clean.lower()
    extras: list[str] = []
    if "35mm" not in low and "lens" not in low and "photorealistic" not in low:
        extras.append("photorealistic editorial photography, shot on 35mm lens, natural lighting, rich authentic textures")
    if for_card and "lower third" not in low and "bottom" not in low:
        extras.append("clean composition with slightly darker lower third space for editorial headline")
    if "no text" not in low:
        extras.append("strictly no text, no letters, no watermark, no logos")
    if not extras:
        return clean
    return f"{clean.rstrip('. ')}. {'. '.join(extras)}."


def _save_fitted_bytes(raw_bytes: bytes, out_png: Path, aspect_ratio: str) -> bool:
    if not raw_bytes or len(raw_bytes) < 4000:
        return False
    im = fit_cover_aspect(Image.open(io.BytesIO(raw_bytes)), aspect_ratio)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_png, format="PNG")
    return True


def _extract_data_url_bytes(val: str) -> bytes | None:
    if not val:
        return None
    if val.startswith("data:image/"):
        parts = val.split(",", 1)
        if len(parts) == 2:
            return base64.b64decode(parts[1])
    if val.startswith("http://") or val.startswith("https://"):
        r = httpx.get(val, timeout=30.0, follow_redirects=True)
        if r.status_code == 200 and len(r.content) > 4000:
            return r.content
    return None


# ---------------------------------------------------------------------------
# 1. Google Nano Banana (Gemini Native Image + OpenRouter pré-pago fallback!)
# ---------------------------------------------------------------------------

def try_openrouter_nano_banana(
    prompt: str,
    openrouter_key: str,
    out_png: Path,
    aspect_ratio: str = "4:5",
    pro_tier: bool = False,
) -> tuple[bool, str]:
    """Gera imagem via OpenRouter usando Google Nano Banana (crédito pré-pago c/ teto fixo — zero risco de surpresa!)."""
    if not openrouter_key:
        return False, "OpenRouter: chave não configurada"
    models = (
        ["google/gemini-3-pro-image-preview", "google/gemini-2.5-flash-image-preview"]
        if pro_tier
        else ["google/gemini-2.5-flash-image-preview", "google/gemini-3-pro-image-preview"]
    )
    last_err = "OpenRouter Nano Banana sem resposta"
    for model_id in models:
        try:
            r = httpx.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {openrouter_key.strip()}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "http://localhost:8000",
                    "X-Title": "ClipForge AI",
                },
                json={
                    "model": model_id,
                    "messages": [{"role": "user", "content": prompt[:950]}],
                    "modalities": ["image", "text"],
                    "image_config": {"aspect_ratio": aspect_ratio},
                },
                timeout=75.0,
            )
            if r.status_code == 200:
                msg = (((r.json().get("choices") or [{}])[0]).get("message")) or {}
                # Formato OpenRouter images[]
                for img_item in msg.get("images") or []:
                    url_str = ""
                    if isinstance(img_item, dict):
                        url_str = str((img_item.get("image_url") or {}).get("url") or img_item.get("url") or "")
                    elif isinstance(img_item, str):
                        url_str = img_item
                    raw = _extract_data_url_bytes(url_str)
                    if raw and _save_fitted_bytes(raw, out_png, aspect_ratio):
                        return True, ""
                # Formato multipart content[]
                content = msg.get("content")
                if isinstance(content, list):
                    for part in content:
                        if isinstance(part, dict):
                            u = str((part.get("image_url") or {}).get("url") or "")
                            raw = _extract_data_url_bytes(u)
                            if raw and _save_fitted_bytes(raw, out_png, aspect_ratio):
                                return True, ""
                last_err = f"OpenRouter ({model_id}) não retornou imagem"
            else:
                last_err = f"OpenRouter HTTP {r.status_code}: {(r.text or '')[:140]}"
        except Exception as exc:
            last_err = f"OpenRouter erro: {str(exc)[:100]}"
    return False, last_err


def try_nano_banana(
    prompt: str,
    gemini_key: str,
    out_png: Path,
    aspect_ratio: str = "4:5",
    pro_tier: bool = False,
    ref_image_png: Path | None = None,
    openrouter_key: str = "",
) -> tuple[bool, str]:
    """Google Nano Banana (Flash Image / Pro Image) via Gemini API direta ou OpenRouter pré-pago."""
    # Se o usuário tiver OpenRouter pré-pago configurado e NÃO quiser billing no Google Cloud, tenta OpenRouter se Gemini falhar (ou direto se sem gemini_key)
    if gemini_key:
        parts: list[dict[str, Any]] = []
        if ref_image_png and ref_image_png.exists():
            try:
                b64_ref = base64.b64encode(ref_image_png.read_bytes()).decode("ascii")
                parts.append({"inlineData": {"mimeType": "image/png", "data": b64_ref}})
                parts.append(
                    {
                        "text": (
                            "Keep the exact same main character appearance and visual style from the reference image, "
                            f"but depict this COMPLETELY NEW camera angle and scene action: {prompt[:750]}"
                        )
                    }
                )
            except Exception:
                parts = [{"text": prompt[:850]}]
        else:
            parts = [{"text": prompt[:850]}]

        model_order = (
            ("gemini-3-pro-image", "gemini-3-pro-image-preview", "gemini-3.1-flash-image", "gemini-2.5-flash-image")
            if pro_tier
            else ("gemini-3.1-flash-image", "gemini-2.5-flash-image", "gemini-3-pro-image")
        )
        last_err = "Nano Banana sem resposta"
        hit_quota = False
        for model_name in model_order:
            try:
                r = httpx.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent",
                    params={"key": gemini_key.strip()},
                    json={
                        "contents": [{"parts": parts}],
                        "generationConfig": {
                            "responseModalities": ["IMAGE"],
                            "imageConfig": {"aspectRatio": aspect_ratio},
                        },
                    },
                    timeout=65.0,
                )
                if r.status_code == 200:
                    cands = r.json().get("candidates") or []
                    for pt in ((cands[0].get("content") or {}).get("parts") or []) if cands else []:
                        b64_img = (pt.get("inlineData") or {}).get("data")
                        if b64_img and _save_fitted_bytes(base64.b64decode(b64_img), out_png, aspect_ratio):
                            return True, ""
                    last_err = f"{model_name} não retornou imagem"
                elif r.status_code == 429:
                    hit_quota = True
                    last_err = (
                        "Nano Banana via Gemini API retornou 429 (cota gratuita de imagem = 0 no AI Studio; "
                        "o plano Google AI Pro web é separado). Dica: use OpenRouter pré-pago (sem cartão aberto) "
                        "ou clique em 'Puxar Última Foto de Downloads' do seu Gemini PRO!"
                    )
                    break
                else:
                    last_err = f"{model_name} HTTP {r.status_code}"
            except Exception as exc:
                last_err = str(exc)[:100]

        if openrouter_key:
            ok_or, err_or = try_openrouter_nano_banana(prompt, openrouter_key, out_png, aspect_ratio=aspect_ratio, pro_tier=pro_tier)
            if ok_or:
                return True, ""
            if hit_quota:
                return False, f"{last_err} | OpenRouter: {err_or}"
        return False, last_err

    if openrouter_key:
        return try_openrouter_nano_banana(prompt, openrouter_key, out_png, aspect_ratio=aspect_ratio, pro_tier=pro_tier)

    return False, "Nano Banana: configure sua Gemini API Key ou OpenRouter pré-pago em Configurações → IA"


# ---------------------------------------------------------------------------
# 2. Cloudflare Workers AI FLUX.1-schnell (10.000 neurons/dia GRÁTIS sem cartão!)
# ---------------------------------------------------------------------------

def try_cloudflare_flux(
    prompt: str,
    account_id: str,
    api_token: str,
    out_png: Path,
    aspect_ratio: str = "4:5",
) -> tuple[bool, str]:
    """Gera imagem FLUX.1-schnell na Cloudflare Workers AI (cota diária gratuita generosa, ~3s, sem marca d'água!)."""
    if not account_id or not api_token:
        return False, "Cloudflare FLUX: informe Account ID + API Token grátis em Configurações → IA"
    w, h = ASPECT_DIMENSIONS.get(aspect_ratio, (1024, 1280))
    # Cloudflare FLUX aceita até 1024 em cada eixo em múltiplos de 64
    cf_w = min(1024, (w // 64) * 64)
    cf_h = min(1024, (h // 64) * 64)
    if aspect_ratio == "4:5":
        cf_w, cf_h = 768, 960
    elif aspect_ratio == "9:16":
        cf_w, cf_h = 576, 1024
    try:
        r = httpx.post(
            f"https://api.cloudflare.com/client/v4/accounts/{account_id.strip()}/ai/run/@cf/black-forest-labs/flux-1-schnell",
            headers={"Authorization": f"Bearer {api_token.strip()}", "Content-Type": "application/json"},
            json={"prompt": prompt[:900], "steps": 6, "width": cf_w, "height": cf_h},
            timeout=50.0,
        )
        if r.status_code == 200:
            ct = r.headers.get("content-type", "")
            if ct.startswith("image/") and _save_fitted_bytes(r.content, out_png, aspect_ratio):
                return True, ""
            data = r.json()
            b64_img = ((data.get("result") or {}).get("image")) or ""
            if b64_img and _save_fitted_bytes(base64.b64decode(b64_img), out_png, aspect_ratio):
                return True, ""
        return False, f"Cloudflare FLUX HTTP {r.status_code}: {(r.text or '')[:140]}"
    except Exception as exc:
        return False, f"Cloudflare FLUX erro: {str(exc)[:100]}"


# ---------------------------------------------------------------------------
# 3. HuggingFace Multi-Model (FLUX.1-schnell -> FLUX.1-dev -> SDXL · Token GRÁTIS!)
# ---------------------------------------------------------------------------

def try_huggingface_flux(
    prompt: str,
    hf_key: str,
    out_png: Path,
    aspect_ratio: str = "4:5",
) -> tuple[bool, str]:
    """Gera imagem de alta qualidade via HuggingFace Router (token grátis, sem cartão, ~3s, sem marca d'água!)."""
    if not hf_key:
        return False, "HuggingFace: crie um token grátis em huggingface.co/settings/tokens e cole em Configurações → IA"
    w, h = ASPECT_DIMENSIONS.get(aspect_ratio, (1024, 1280))
    models = (
        "black-forest-labs/FLUX.1-schnell",
        "black-forest-labs/FLUX.1-dev",
        "stabilityai/stable-diffusion-xl-base-1.0",
    )
    last_err = "HuggingFace sem resposta"
    for model_id in models:
        try:
            r = httpx.post(
                f"https://router.huggingface.co/hf-inference/models/{model_id}",
                headers={"Authorization": f"Bearer {hf_key.strip()}", "Content-Type": "application/json"},
                json={"inputs": prompt[:700], "parameters": {"width": w, "height": h}},
                timeout=70.0,
            )
            ct = r.headers.get("content-type", "")
            if r.status_code == 200 and ct.startswith("image/") and _save_fitted_bytes(r.content, out_png, aspect_ratio):
                return True, ""
            last_err = f"HuggingFace ({model_id}) HTTP {r.status_code}: {(r.text or '')[:120]}"
        except Exception as exc:
            last_err = f"HuggingFace erro: {str(exc)[:100]}"
    return False, last_err


# ---------------------------------------------------------------------------
# 4. Together AI FLUX.1-schnell (Ultra-rápido ~2s, alta qualidade, sem marca!)
# ---------------------------------------------------------------------------

def try_together_flux(
    prompt: str,
    together_key: str,
    out_png: Path,
    aspect_ratio: str = "4:5",
) -> tuple[bool, str]:
    if not together_key:
        return False, "Together AI: configure sua Together API Key em Configurações → IA"
    w, h = ASPECT_DIMENSIONS.get(aspect_ratio, (1024, 1280))
    for model_id in ("black-forest-labs/FLUX.1-schnell-Free", "black-forest-labs/FLUX.1-schnell"):
        try:
            r = httpx.post(
                "https://api.together.xyz/v1/images/generations",
                headers={"Authorization": f"Bearer {together_key.strip()}", "Content-Type": "application/json"},
                json={
                    "model": model_id,
                    "prompt": prompt[:950],
                    "width": w,
                    "height": h,
                    "steps": 4,
                    "n": 1,
                    "response_format": "b64_json",
                },
                timeout=55.0,
            )
            if r.status_code == 200:
                item = (r.json().get("data") or [{}])[0]
                b64 = item.get("b64_json")
                if b64 and _save_fitted_bytes(base64.b64decode(b64), out_png, aspect_ratio):
                    return True, ""
                u = item.get("url")
                if u:
                    raw = _extract_data_url_bytes(u)
                    if raw and _save_fitted_bytes(raw, out_png, aspect_ratio):
                        return True, ""
            last_err = f"Together HTTP {r.status_code}: {(r.text or '')[:120]}"
        except Exception as exc:
            last_err = f"Together erro: {str(exc)[:100]}"
    return False, last_err


# ---------------------------------------------------------------------------
# 5. fal.ai (Nano Banana pré-pago + FLUX Pro 1.1 / FLUX Dev)
# ---------------------------------------------------------------------------

def try_fal_image(
    prompt: str,
    fal_key: str,
    seed: int,
    out_png: Path,
    aspect_ratio: str = "4:5",
    use_nano_banana: bool = False,
) -> tuple[bool, str]:
    if not fal_key:
        return False, "fal.ai: configure sua fal.ai API Key em Configurações → IA"
    if use_nano_banana:
        endpoint = "https://fal.run/fal-ai/nano-banana"
        payload: dict[str, Any] = {"prompt": prompt[:950], "aspect_ratio": aspect_ratio, "num_images": 1}
    else:
        endpoint = "https://fal.run/fal-ai/flux/dev"
        size_map = {"4:5": "portrait_4_3", "1:1": "square_hd", "9:16": "portrait_16_9"}
        payload = {
            "prompt": prompt[:950],
            "image_size": size_map.get(aspect_ratio, "portrait_4_3"),
            "seed": seed,
            "num_inference_steps": 24,
            "num_images": 1,
        }
    try:
        r = httpx.post(
            endpoint,
            headers={"Authorization": f"Key {fal_key.strip()}", "Content-Type": "application/json"},
            json=payload,
            timeout=70.0,
        )
        if r.status_code == 200:
            imgs = r.json().get("images") or []
            img_url = imgs[0].get("url") if imgs else ""
            raw = _extract_data_url_bytes(img_url)
            if raw and _save_fitted_bytes(raw, out_png, aspect_ratio):
                return True, ""
        return False, f"fal.ai HTTP {r.status_code}: {(r.text or '')[:140]}"
    except Exception as exc:
        return False, f"fal.ai erro: {str(exc)[:100]}"


# ---------------------------------------------------------------------------
# 6. OpenAI GPT-Image-1 (com fallback DALL-E 3)
# ---------------------------------------------------------------------------

def try_openai_image(
    prompt: str,
    api_key: str,
    out_png: Path,
    aspect_ratio: str = "4:5",
) -> tuple[bool, str]:
    if not api_key:
        return False, "OpenAI: configure sua OpenAI API Key em Configurações → IA"
    size_gpt = "1024x1024" if aspect_ratio == "1:1" else "1024x1536"
    size_d3 = "1024x1024" if aspect_ratio == "1:1" else "1024x1792"
    attempts = [
        {"model": "gpt-image-1", "prompt": prompt[:950], "size": size_gpt, "n": 1},
        {"model": "dall-e-3", "prompt": prompt[:900], "size": size_d3, "response_format": "b64_json", "n": 1},
    ]
    last_err = "OpenAI sem resposta"
    for payload in attempts:
        try:
            r = httpx.post(
                "https://api.openai.com/v1/images/generations",
                headers={"Authorization": f"Bearer {api_key.strip()}", "Content-Type": "application/json"},
                json=payload,
                timeout=75.0,
            )
            if r.status_code == 200:
                item = (r.json().get("data") or [{}])[0]
                b64 = item.get("b64_json")
                if b64 and _save_fitted_bytes(base64.b64decode(b64), out_png, aspect_ratio):
                    return True, ""
                u = item.get("url")
                raw = _extract_data_url_bytes(u or "")
                if raw and _save_fitted_bytes(raw, out_png, aspect_ratio):
                    return True, ""
            last_err = f"OpenAI ({payload['model']}) HTTP {r.status_code}: {(r.text or '')[:120]}"
        except Exception as exc:
            last_err = f"OpenAI erro: {str(exc)[:100]}"
    return False, last_err


# ---------------------------------------------------------------------------
# 7. Pollinations FLUX / Turbo (Grátis sem chave, proporção exata!)
# ---------------------------------------------------------------------------

def try_pollinations_image(
    prompt: str,
    seed: int,
    out_png: Path,
    aspect_ratio: str = "4:5",
    api_key: str = "",
    on_wait: Callable[[int], None] | None = None,
) -> tuple[bool, str]:
    w, h = ASPECT_DIMENSIONS.get(aspect_ratio, (1024, 1280))
    url = f"https://image.pollinations.ai/prompt/{quote(prompt[:460])}"
    headers = {"Authorization": f"Bearer {api_key.strip()}"} if api_key.strip() else {}
    last_err = "Pollinations sem resposta"
    for attempt, model_name in enumerate(("flux", "turbo", "flux")):
        params = {
            "width": str(w),
            "height": str(h),
            "model": model_name,
            "nologo": "true",
            "seed": str(seed + attempt * 31),
        }
        try:
            r = httpx.get(url, params=params, headers=headers, timeout=60.0, follow_redirects=True)
            ct = r.headers.get("content-type", "")
            if r.status_code == 200 and ct.startswith("image/") and _save_fitted_bytes(r.content, out_png, aspect_ratio):
                return True, ""
            body_txt = (r.text or "")[:240]
            last_err = f"HTTP {r.status_code}"
            if r.status_code == 402:
                m = re.search(r"retry after\s+(\d+)\s*s", body_txt, re.I)
                wait_s = min(50, max(6, int(m.group(1)) + 2)) if m else 36
                last_err = f"Limite grátis Pollinations (aguardando {wait_s}s)"
                if attempt < 2:
                    if on_wait:
                        on_wait(wait_s)
                    time.sleep(wait_s)
                    continue
            elif r.status_code in (429, 502, 503, 504):
                wait_s = 10 if r.status_code == 503 else 6
                last_err = f"Pollinations ocupado ({r.status_code})"
                if attempt < 2:
                    if on_wait:
                        on_wait(wait_s)
                    time.sleep(wait_s)
                    continue
            else:
                break
        except Exception as exc:
            last_err = str(exc)[:100]
            time.sleep(3.0)
    return False, last_err
