"""Camada híbrida de provedores de IA: Ollama (local), Gemini, OpenAI, Groq e Custom."""
from __future__ import annotations

import json
import re
import time
from typing import Any

import httpx


def _extract_json_block(text: str) -> Any:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Tenta localizar o primeiro objeto ou array JSON válido
    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = cleaned.find(open_ch)
        end = cleaned.rfind(close_ch)
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise ValueError(f"Resposta da IA não contém JSON válido: {cleaned[:240]}")


def list_ollama_models(ollama_url: str = "http://127.0.0.1:11434") -> list[str]:
    base = (ollama_url or "http://127.0.0.1:11434").rstrip("/")
    try:
        resp = httpx.get(f"{base}/api/tags", timeout=5.0)
        if resp.status_code != 200:
            return []
        data = resp.json()
        return [m["name"] for m in data.get("models", []) if m.get("name")]
    except Exception:
        return []


def _call_ollama(prompt: str, system_prompt: str, cfg: dict[str, Any], timeout: float) -> str:
    base = (cfg.get("ollama_url") or "http://127.0.0.1:11434").rstrip("/")
    model = cfg.get("ollama_model") or "llama3.1:8b"
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "options": {"temperature": 0.3},
    }
    resp = httpx.post(f"{base}/api/chat", json=payload, timeout=timeout)
    if resp.status_code >= 400:
        raise RuntimeError(f"Ollama retornou erro ({resp.status_code}): {resp.text[:300]}")
    data = resp.json()
    return data.get("message", {}).get("content", "")


def list_gemini_models(api_key: str) -> list[str]:
    key = (api_key or "").strip()
    if not key:
        return []
    try:
        resp = httpx.get(
            f"https://generativelanguage.googleapis.com/v1beta/models?key={key}",
            timeout=10.0,
        )
        if resp.status_code != 200:
            return []
        data = resp.json()
        models: list[str] = []
        for m in data.get("models", []):
            methods = m.get("supportedGenerationMethods") or []
            name = str(m.get("name", ""))
            if "generateContent" in methods and name.startswith("models/gemini"):
                models.append(name.removeprefix("models/"))
        return models
    except Exception:
        return []


def _call_gemini(prompt: str, system_prompt: str, cfg: dict[str, Any], timeout: float) -> str:
    api_key = (cfg.get("gemini_api_key") or "").strip()
    if not api_key:
        raise RuntimeError("Chave de API do Google Gemini não configurada.")
    primary = (cfg.get("gemini_model") or "gemini-3-flash-preview").strip()
    candidates = [primary]
    for fb in ("gemini-3-flash-preview", "gemini-2.5-flash-lite", "gemini-flash-latest"):
        if fb not in candidates:
            candidates.append(fb)

    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "responseMimeType": "application/json",
        },
    }

    last_err = ""
    per_try_timeout = min(float(timeout), 35.0) if len(candidates) > 1 else float(timeout)
    for idx, model in enumerate(candidates):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        try:
            resp = httpx.post(url, json=payload, timeout=per_try_timeout)
        except httpx.TimeoutException:
            last_err = f"Gemini ({model}) excedeu tempo limite ({per_try_timeout:.0f}s)."
            if idx + 1 < len(candidates):
                continue
            raise RuntimeError(last_err)
        if resp.status_code == 200:
            data = resp.json()
            candidates_out = data.get("candidates") or []
            if not candidates_out:
                raise RuntimeError("Gemini não retornou candidatos na resposta.")
            parts = candidates_out[0].get("content", {}).get("parts", [])
            return "".join(p.get("text", "") for p in parts)

        last_err = f"Gemini ({model}) retornou erro ({resp.status_code}): {resp.text[:300]}"
        # Em 503 (sobrecarga temporária), 429 (cota) ou 404 (modelo descontinuado), tenta o próximo fallback
        if resp.status_code in (404, 429, 503) and idx + 1 < len(candidates):
            time.sleep(0.5)
            continue
        raise RuntimeError(last_err)

    raise RuntimeError(last_err or "Falha ao consultar Gemini.")


def _call_openai_compat(
    prompt: str,
    system_prompt: str,
    base_url: str,
    api_key: str,
    model: str,
    timeout: float,
) -> str:
    if not api_key:
        raise RuntimeError("Chave de API não configurada para o provedor selecionado.")
    url = f"{base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
    }
    resp = httpx.post(url, headers=headers, json=payload, timeout=timeout)
    if resp.status_code >= 400:
        raise RuntimeError(f"Erro na API ({resp.status_code}): {resp.text[:300]}")
    data = resp.json()
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("API não retornou resposta válida.")
    return choices[0].get("message", {}).get("content", "")


def generate_json(
    prompt: str,
    system_prompt: str,
    ai_cfg: dict[str, Any],
    timeout: float = 120.0,
) -> Any:
    provider = (ai_cfg.get("provider") or "ollama").lower()
    if provider == "ollama":
        raw = _call_ollama(prompt, system_prompt, ai_cfg, timeout)
    elif provider == "gemini":
        raw = _call_gemini(prompt, system_prompt, ai_cfg, timeout)
    elif provider == "openai":
        raw = _call_openai_compat(
            prompt,
            system_prompt,
            "https://api.openai.com/v1",
            ai_cfg.get("openai_api_key", ""),
            ai_cfg.get("openai_model", "gpt-4o-mini"),
            timeout,
        )
    elif provider == "groq":
        raw = _call_openai_compat(
            prompt,
            system_prompt,
            "https://api.groq.com/openai/v1",
            ai_cfg.get("groq_api_key", ""),
            ai_cfg.get("groq_model", "llama-3.3-70b-versatile"),
            timeout,
        )
    elif provider == "custom":
        raw = _call_openai_compat(
            prompt,
            system_prompt,
            ai_cfg.get("custom_base_url", ""),
            ai_cfg.get("custom_api_key", ""),
            ai_cfg.get("custom_model", ""),
            timeout,
        )
    else:
        raise ValueError(f"Provedor de IA não suportado: {provider}")

    return _extract_json_block(raw)


def test_ai_connection(ai_cfg: dict[str, Any]) -> dict[str, Any]:
    provider = (ai_cfg.get("provider") or "ollama").lower()
    model_map = {
        "ollama": ai_cfg.get("ollama_model", "llama3.1:8b"),
        "gemini": ai_cfg.get("gemini_model", "gemini-3-flash-preview"),
        "openai": ai_cfg.get("openai_model", "gpt-4o-mini"),
        "groq": ai_cfg.get("groq_model", "llama-3.3-70b-versatile"),
        "custom": ai_cfg.get("custom_model", ""),
    }
    try:
        res = generate_json(
            prompt='Responda estritamente com o JSON: {"status": "ok"}',
            system_prompt="Você é um verificador de conexão. Retorne apenas JSON.",
            ai_cfg=ai_cfg,
            timeout=25.0,
        )
        ok = isinstance(res, dict) and str(res.get("status", "")).lower() == "ok"
        return {
            "ok": True,
            "provider": provider,
            "model": model_map.get(provider, ""),
            "message": "Conexão validada com sucesso!" if ok else "Conectado e respondendo JSON válido.",
        }
    except Exception as exc:
        return {
            "ok": False,
            "provider": provider,
            "model": model_map.get(provider, ""),
            "message": str(exc),
        }
