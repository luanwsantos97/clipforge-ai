"""Combo de Viralização: revisão ortográfica IA, Kit de Publicação, legendas virais multi-idioma e template visual de página."""
from __future__ import annotations

import base64
import difflib
import io
import random
import re
import subprocess
import textwrap
import time
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

import httpx
from PIL import Image, ImageDraw, ImageFont

from backend.core.config import BRAND_DIR, DEFAULT_BASE_FOREIGN_CAPTION, DEFAULT_THEMES_PT
from backend.core.emoji_text import (
    draw_text_with_emoji,
    measure_text_with_emoji,
    wrap_text_with_emoji,
)
from backend.core.llm_providers import generate_json

OUT_W = 1080
OUT_H = 1920

# Mapa PT-BR -> equivalente japonês para adaptar termos sutis dentro do corpo mantendo PT-BR dentro de 『...』
THEME_PT_TO_JA: dict[str, str] = {
    "ARROGÂNCIA": "傲慢",
    "OBSESSÃO": "執着",
    "TRAIÇÃO": "裏切り",
    "SILÊNCIO": "沈黙",
    "AMBIÇÃO": "野望",
    "VINGANÇA": "復讐",
    "SOLIDÃO": "孤独",
    "ILUSÃO": "幻想",
    "DESTINO": "運命",
    "ORGULHO": "誇り",
    "DOMÍNIO": "支配",
    "CAOS": "混沌",
    "DESPERTAR": "覚醒",
    "INVEJA": "嫉妬",
    "GANÂNCIA": "強欲",
    "VAIDADE": "虚栄",
    "TENTAÇÃO": "誘惑",
    "MISTÉRIO": "謎",
    "PODER": "力",
    "FÚRIA": "憤怒",
    "SOMBRA": "影",
    "ECLIPSE": "蝕",
    "REBELIÃO": "反逆",
    "REVELAÇÃO": "真実",
    "JULGAMENTO": "審判",
    "PROIBIDO": "禁忌",
    "ABISMO": "深淵",
    "ILUMINADO": "光",
    "PARADOXO": "逆説",
    "IMPÉRIO": "覇権",
}

_EMOJI_SETS = [
    "😈👑",
    "🔥⚡",
    "👁️🖤",
    "⚔️🌑",
    "🎭✨",
    "💀🔥",
    "🌌👑",
    "⚡🩸",
]

# Substituições sutis em japonês para garantir variação controlada (~15%-30%) preservando estrutura da base
_SUBTLE_JA_SWAPS: list[tuple[str, list[str]]] = [
    ("最新の新情報がついに", ["最新情報が今ついに", "待望の新情報がついに", "注目の最新情報がついに"]),
    ("公開 ⚡", ["解禁 ⚡", "初公開 🔥", "公開 ✨"]),
    ("新ビジュアルもあわせてお披露目！！", ["特別ビジュアルも同時にお披露目！！", "新ビジュアルもついに公開！！", "最新ビジュアルもあわせて初公開！！"]),
    ("懐かしの笑いと新たな展開が再び幕を開ける📺", ["懐かしの名場面と新展開が再び幕を開ける📺", "あの頃の笑いと新たな物語が今始まる📺", "伝説の笑いと新たな展開がいよいよ開幕📺"]),
    ("あの頃の伝説が帰ってくる、その全貌とは…！？", ["あの伝説が再び蘇る、その全貌とは…！？", "記憶に残る伝説が帰ってくる、驚きの全貌とは…！？", "時代を超えた伝説が復活、その秘密とは…！？"]),
    ("今後明らかになっていく番組の展開にも注目👀✨", ["これから明かされる番組の新展開にも注目👀✨", "今後さらに広がる番組の展開から目が離せない👀✨", "続々と発表される番組の最新展開にも注目👀✨"]),
    ("驚きの真実", ["衝撃の真実", "隠された真実", "驚愕の真実"]),
    ("ついに解禁!!", ["今ついに解禁!!", "ついに公開!!", "ついに明らかに!!"]),
    ("世界を公開！", ["リアルを公開！", "世界を大公開！", "裏側を公開！"]),
    ("さらに、圧倒的な", ["さらに、強烈な", "そして、圧倒的な", "しかも、揺るがない"]),
    ("危険な心理に加え、", ["危うい心理に加え、", "鋭い心理に加え、", "複雑な心理に加え、"]),
    ("誰も予想できなかった", ["誰も想像できなかった", "予想を超える", "誰も気づかなかった"]),
    ("衝撃の結末も明らかになりました!!", ["驚きの結末も明らかになりました!!", "衝撃の展開も判明しました!!", "予想外の結末が明かされます!!"]),
    ("◆注目の", ["◆見逃せない", "◆注目の", "◆衝撃の"]),
    ("ポイント：", ["ポイント：", "見どころ：", "ハイライト："]),
]


def pick_random_theme(
    recent_themes: list[str] | None = None,
    custom_pool: list[str] | None = None,
) -> tuple[str, str]:
    pool_pt = [str(t).strip().upper() for t in (custom_pool or DEFAULT_THEMES_PT) if str(t).strip()]
    if not pool_pt:
        pool_pt = list(DEFAULT_THEMES_PT)
    recent = {str(t).strip().upper() for t in (recent_themes or [])[-20:]}
    candidates = [t for t in pool_pt if t not in recent] or pool_pt
    chosen_pt = random.choice(candidates)
    chosen_ja = THEME_PT_TO_JA.get(chosen_pt, "真実")
    return chosen_pt, chosen_ja


def compute_caption_similarity(base_caption: str, generated_caption: str) -> int:
    """Mede a similaridade real (%) entre a legenda base e a gerada (normalizando o conteúdo dentro de 『...』)."""
    norm_base = re.sub(r"『[^』]*』", "『TEMA』", (base_caption or "").strip())
    norm_gen = re.sub(r"『[^』]*』", "『TEMA』", (generated_caption or "").strip())
    if not norm_base or not norm_gen:
        return 0
    ratio = difflib.SequenceMatcher(None, norm_base, norm_gen).ratio()
    return int(round(ratio * 100))


def proofread_segments_with_ai(
    segments: list[dict[str, Any]],
    ai_cfg: dict[str, Any],
    on_log: Callable[[str], None] | None = None,
    llm_fn: Callable[[str, str, dict[str, Any]], Any] | None = None,
) -> list[dict[str, Any]]:
    """Corrige ortografia, acentuação e pontuação das legendas preservando os timestamps do Whisper."""
    if not segments:
        return segments

    compact = [{"id": s.get("id", i + 1), "text": s.get("text", "")} for i, s in enumerate(segments)]
    system_prompt = (
        "Você é um revisor ortográfico de legendas de vídeo. "
        "Corrija apenas erros de ortografia, acentuação, nomes próprios óbvios e pontuação. "
        "NÃO altere o sentido, NÃO resuma, NÃO junte nem divida frases, e mantenha o número de palavras o mais próximo possível. "
        'Responda EXCLUSIVAMENTE em JSON: {"segments": [{"id": 1, "text": "texto corrigido"}]}'
    )
    user_prompt = f"Revise a ortografia mantendo os mesmos IDs:\n{compact}"

    call_llm = llm_fn or generate_json
    try:
        if on_log:
            on_log("Revisando ortografia das legendas com IA (preservando sincronia do Whisper)...")
        res = call_llm(user_prompt, system_prompt, ai_cfg, timeout=12.0) if call_llm is generate_json else call_llm(user_prompt, system_prompt, ai_cfg)
        items = res.get("segments", []) if isinstance(res, dict) else []
        by_id = {int(it["id"]): str(it["text"]).strip() for it in items if isinstance(it, dict) and "id" in it and it.get("text")}
    except Exception as exc:
        if on_log:
            on_log(f"Aviso na revisão ortográfica IA (mantendo texto original): {exc}")
        return segments

    updated: list[dict[str, Any]] = []
    for idx, seg in enumerate(segments):
        seg_id = int(seg.get("id", idx + 1))
        new_text = by_id.get(seg_id)
        if not new_text or new_text == seg.get("text"):
            updated.append(seg)
            continue

        orig_words = seg.get("words") or []
        new_tokens = new_text.split()
        # Se a contagem de palavras for idêntica, atualiza apenas o texto de cada palavra mantendo 100% dos timestamps acústicos!
        if orig_words and len(new_tokens) == len(orig_words):
            new_words = [{**w, "word": tok} for w, tok in zip(orig_words, new_tokens)]
            updated.append({**seg, "text": new_text, "words": new_words})
        else:
            # Se mudou a contagem de palavras, remove words para que generate_ass re-estime proporcionalmente dentro do start/end exato do segmento
            updated.append({**seg, "text": new_text, "words": []})

    return updated


def generate_publish_kit(
    transcript_text: str,
    clip_title: str,
    ai_cfg: dict[str, Any],
    language: str = "pt",
    on_log: Callable[[str], None] | None = None,
    llm_fn: Callable[[str, str, dict[str, Any]], Any] | None = None,
) -> dict[str, Any]:
    """Gera 3 títulos virais, descrição com CTA e hashtags no idioma configurado da página (pt, en, es)."""
    lang_map = {
        "pt": "português do Brasil (pt-BR)",
        "en": "English (US/Global)",
        "es": "Español",
    }
    lang_label = lang_map.get((language or "pt").lower(), lang_map["pt"])
    system_prompt = (
        "Você é um estrategista de conteúdo viral para Reels, TikTok e YouTube Shorts. "
        f"Com base na transcrição/título de um vídeo curto, gere um Kit de Publicação em {lang_label}. "
        'Responda EXCLUSIVAMENTE em JSON no formato: '
        '{"titles": ["Título 1", "Título 2", "Título 3"], '
        '"caption": "Legenda curta com gancho e CTA para comentários", '
        '"hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"]}'
    )
    user_prompt = f"Idioma obrigatório: {lang_label}\nTítulo base: {clip_title}\nConteúdo/Transcrição:\n{transcript_text[:2000]}"

    call_llm = llm_fn or generate_json
    try:
        if on_log:
            on_log(f"Gerando Kit de Publicação ({language.upper()}) com IA...")
        res = call_llm(user_prompt, system_prompt, ai_cfg, timeout=12.0) if call_llm is generate_json else call_llm(user_prompt, system_prompt, ai_cfg)
        if isinstance(res, dict):
            titles = [str(t).strip() for t in (res.get("titles") or []) if str(t).strip()][:3]
            caption = str(res.get("caption") or "").strip()
            hashtags = [str(h).strip() for h in (res.get("hashtags") or []) if str(h).strip()][:10]
            if titles or caption:
                return {"titles": titles or [clip_title], "caption": caption, "hashtags": hashtags, "language": language}
    except Exception as exc:
        if on_log:
            on_log(f"Aviso ao gerar Kit de Publicação: {exc}")

    default_cta = {
        "en": f"{clip_title} — What do you think? Comment below!",
        "es": f"{clip_title} — ¿Qué opinas? ¡Comenta abajo!",
    }.get(language, f"{clip_title} — O que você achou disso? Comenta aqui!")
    return {
        "titles": [clip_title],
        "caption": default_cta,
        "hashtags": ["#reels", "#shorts", "#tiktok", "#viral"],
        "language": language,
    }


def _subtle_variation_from_base(
    base_text: str,
    theme_pt: str,
    theme_ja: str,
    target_similarity: int,
) -> str:
    """Aplica variação controlada diretamente sobre a legenda base preservando estrutura e quebras de linha."""
    out = re.sub(r"『[^』]*』", f"『{theme_pt}』", base_text)
    if theme_ja and theme_ja != "傲慢":
        out = out.replace("傲慢さ", theme_ja).replace("傲慢", theme_ja)

    # Troca os emojis principais por um par diferente mas igualmente expressivo
    alt_emojis = [e for e in _EMOJI_SETS if e not in out]
    if "😈👑" in out and alt_emojis:
        out = out.replace("😈👑", random.choice(alt_emojis), 1)

    # Quantas trocas sutis fazer com base na similaridade desejada (ex.: 85% -> ~2 trocas; 65% -> ~5 trocas)
    desired_swaps = max(2, min(len(_SUBTLE_JA_SWAPS), round((100 - target_similarity) / 7)))
    swaps = list(_SUBTLE_JA_SWAPS)
    random.shuffle(swaps)
    applied = 0
    for src, options in swaps:
        if src in out and applied < desired_swaps:
            choice = random.choice(options)
            if choice != src:
                out = out.replace(src, choice, 1)
                applied += 1
    return out


def generate_viral_foreign_caption(
    ai_cfg: dict[str, Any],
    language: str = "ja",
    custom_theme: str = "",
    recent_themes: list[str] | None = None,
    similarity_percent: int = 75,
    base_caption: str = "",
    themes_pt: list[str] | None = None,
    llm_fn: Callable[[str, str, dict[str, Any]], Any] | None = None,
) -> dict[str, Any]:
    """Gera descrição viral fiel à legenda base (quebras de linha, ritmo, estrutura), colocando o TEMA em PT-BR
    dentro de 『...』 e mantendo a similaridade próxima de `similarity_percent`% (nunca idêntica, nunca distante demais)."""
    similarity = max(50, min(95, int(similarity_percent or 75)))
    if custom_theme.strip():
        theme_pt = custom_theme.strip().upper()
        theme_ja = THEME_PT_TO_JA.get(theme_pt, "真実")
    else:
        theme_pt, theme_ja = pick_random_theme(recent_themes, custom_pool=themes_pt)

    lang_labels = {
        "ja": "Japonês (mantendo #TV番組 e o estilo da legenda base)",
        "ko": "Coreano (adaptando a estrutura da legenda base com #TV프로그램)",
        "es": "Espanhol (adaptando a estrutura da legenda base com #TVShow)",
        "en": "Inglês (adaptando a estrutura da legenda base com #TVShow)",
    }
    lang_desc = lang_labels.get(language, lang_labels["ja"])
    reference_text = (base_caption or "").strip() or DEFAULT_BASE_FOREIGN_CAPTION
    variation_pct = 100 - similarity

    system_prompt = (
        "Você faz EDICÃO CIRÚRGICA E SUTIL de uma legenda base para redes sociais.\n"
        "REGRAS ESTRITAS:\n"
        f"1. MANTENHA aproximadamente {similarity}% da legenda base (mude APENAS cerca de {variation_pct}% do texto usando sinônimos discretos e pequenos ajustes de frase).\n"
        "2. NÃO reescreva do zero! Preserve exatamente a estrutura, ordem das frases, quebras de linha (\\n), hashtag inicial (#TV番組 ou a hashtag exata da legenda base), emojis, pontuação (！！, …！？, ◆公式) e fechamento.\n"
        f"3. Dentro de 『...』, coloque OBRIGATORIAMENTE o tema em PORTUGUÊS (PT-BR) exatamente assim: 『{theme_pt}』.\n"
        f"4. Adapte sutilmente expressões do corpo para combinar com o novo tema ({theme_ja}) mantendo a cadência quase idêntica — mas NUNCA devolva o texto 100% igual à base.\n"
        '5. Responda EXCLUSIVAMENTE em JSON: {"theme": "TEMA_PT", "caption": "texto final preservando \\n"}'
    )
    user_prompt = (
        f"Idioma do corpo: {lang_desc}\n"
        f"Tema obrigatório em PT-BR dentro de 『...』: {theme_pt} (conceito equivalente em japonês: {theme_ja})\n"
        f"Meta de fidelidade: ~{similarity}% igual à legenda base (variação sutil de ~{variation_pct}%).\n\n"
        f"LEGENDA BASE:\n{reference_text}"
    )

    call_llm = llm_fn or generate_json
    best_caption: str | None = None
    best_sim = 0

    try:
        res = call_llm(user_prompt, system_prompt, ai_cfg, timeout=12.0) if call_llm is generate_json else call_llm(user_prompt, system_prompt, ai_cfg)
        if isinstance(res, dict) and str(res.get("caption", "")).strip():
            cand = str(res["caption"]).strip()
            # Garante que 『TEMA_PT』 esteja exatamente em PT-BR
            if f"『{theme_pt}』" not in cand:
                cand = re.sub(r"『[^』]*』", f"『{theme_pt}』", cand, count=1)
            sim = compute_caption_similarity(reference_text, cand)
            # Para japonês, valida se não fugiu demais nem ficou 100% igual
            if language != "ja" or (max(45, similarity - 22) <= sim <= 96):
                best_caption = cand
                best_sim = sim
            elif sim > 96:
                # Ficou idêntica demais: aplica 2 ajustes sutis sobre o resultado
                best_caption = _subtle_variation_from_base(cand, theme_pt, theme_ja, similarity)
                best_sim = compute_caption_similarity(reference_text, best_caption)
    except Exception:
        pass

    if not best_caption:
        best_caption = _subtle_variation_from_base(reference_text, theme_pt, theme_ja, similarity)
        best_sim = compute_caption_similarity(reference_text, best_caption)

    return {
        "theme": theme_pt,
        "language": language,
        "similarity": similarity,
        "actual_similarity": best_sim,
        "caption": best_caption,
    }


PAGE_THEME_STYLES: dict[str, str] = {
    "memes": "dark viral meme shitpost aesthetic, mysterious glowing eyes anime silhouette with cool energy aura, moody neon purple and blue rim lighting, black background",
    "gaming": "esports gaming mascot emblem, cyber neon energy aura, fierce dark silhouette, vibrant violet and cyan glow on deep black background",
    "anime": "dark dramatic anime protagonist silhouette with glowing eyes, cinematic rim lighting, subtle cosmic particles on black background",
    "podcast": "modern minimalist neon studio microphone icon with sound waves, dark matte background, violet and gold accents",
    "motivacional": "stoic dark luxury minimalist emblem, glowing golden crown or lion silhouette on pure black background, dramatic lighting",
    "religiao": "sacred minimalist Christian faith emblem, radiant golden cross and peaceful light rays rising over deep royal navy and warm gold dark background, clean reverent modern logo",
    "curiosidades": "mysterious glowing cosmic eye or neon brain lightning symbol, deep dark space background, crisp modern viral page icon",
    "noticias": "bold modern breaking news badge emblem, sharp geometric globe/bolt mark, dark background with red and white high-contrast lighting",
    "nostalgia": "retro 80s and 90s synthwave nostalgia emblem, glowing vintage CRT television or classic VHS cassette tape with sunset neon pink orange and cyan grid aura on deep dark purple-black background",
    "viagens": "luxury tropical paradise travel emblem, glowing turquoise ocean wave with golden sunset horizon and minimalist palm silhouette, vibrant cyan teal and warm gold light on deep oceanic dark background",
    "geral": "sleek modern dark viral social media brand icon, abstract neon lightning silhouette, crisp high-contrast emblem on black background",
}


def _find_headless_browser() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    return None


def _render_svg_to_png(svg_markup: str, out_path: Path) -> bool:
    """Renderiza uma ilustração SVG rica em PNG 512x512 nítido usando Edge/Chrome headless."""
    browser = _find_headless_browser()
    if not browser:
        return False
    html_file = out_path.with_suffix(".html")
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<style>*{margin:0;padding:0;box-sizing:border-box;}html,body{width:512px;height:512px;overflow:hidden;background:#050508;}"
        "svg{width:512px;height:512px;display:block;}</style></head><body>"
        f"{svg_markup}</body></html>"
    )
    html_file.write_text(html, encoding="utf-8")
    try:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--window-size=512,512",
            f"--screenshot={out_path.resolve()}",
            html_file.resolve().as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, timeout=20)
        if proc.returncode == 0 and out_path.exists() and out_path.stat().st_size > 1000:
            im = Image.open(out_path).convert("RGBA").resize((512, 512), Image.LANCZOS)
            im.save(out_path, format="PNG")
            return True
    except Exception:
        pass
    finally:
        html_file.unlink(missing_ok=True)
    return False


def _generate_svg_logo_with_llm(
    page_name: str,
    page_theme: str,
    style_desc: str,
    custom_style: str,
    ai_cfg: dict[str, Any],
    out_path: Path,
) -> bool:
    """Pede ao modelo de texto (Gemini 3 Flash / OpenAI / Groq) um emblema vetorial SVG detalhado e concreto (sem iniciais genéricas)."""
    extra = f" Extra user visual request: {custom_style}." if custom_style.strip() else ""
    system_prompt = (
        "You are an elite esports/social-media brand illustrator creating a bold, concrete, recognizable SVG avatar logo (viewBox='0 0 512 512').\n"
        "STRICT RULES:\n"
        "1. NEVER draw plain letters/initials as the main logo! Draw a CONCRETE VISUAL ICON/MASCOT/EMBLEM matching the theme "
        "(e.g., mysterious anime hooded silhouette with glowing eyes, golden crowned lion, flaming chef emblem, cyber neon helmet, glowing cinema reel, cosmic eye, etc.).\n"
        "2. Use rich SVG <defs> radial/linear gradients, glow filters (feGaussianBlur), layered shapes, rim highlights, and dark atmospheric background.\n"
        "3. Center the artwork inside a circular safe zone (radius 220 around 256,256) so it looks iconic as an Instagram/TikTok avatar.\n"
        '4. Reply ONLY with valid JSON: {"svg": "<svg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 512 512\'>...</svg>"}'
    )
    user_prompt = (
        f"Page Name: {page_name}\n"
        f"Theme: {page_theme}\n"
        f"Visual Direction: {style_desc}.{extra}\n"
        "Design an unforgettable, concrete illustrated emblem logo in SVG."
    )
    try:
        res = generate_json(user_prompt, system_prompt, ai_cfg, timeout=45.0)
        svg = str(res.get("svg") or "").strip() if isinstance(res, dict) else ""
        if "<svg" in svg and "</svg>" in svg:
            start = svg.find("<svg")
            end = svg.rfind("</svg>") + 6
            return _render_svg_to_png(svg[start:end], out_path)
    except Exception:
        pass
    return False


def _generate_themed_emblem_svg(page_theme: str) -> str:
    """Emblema vetorial visual concreto por tema (usado apenas se todas as APIs estiverem offline)."""
    palettes = {
        "memes": ("#7c3aed", "#38bdf8", "#070712"),
        "anime": ("#ec4899", "#8b5cf6", "#090414"),
        "gaming": ("#06b6d4", "#a855f7", "#050b14"),
        "motivacional": ("#f59e0b", "#fef08a", "#0c0904"),
        "religiao": ("#eab308", "#fde68a", "#0a0e1a"),
        "podcast": ("#8b5cf6", "#f43f5e", "#0b0612"),
        "curiosidades": ("#10b981", "#38bdf8", "#041010"),
        "noticias": ("#ef4444", "#f97316", "#120505"),
        "nostalgia": ("#f472b6", "#fb923c", "#12061c"),
        "viagens": ("#06b6d4", "#38bdf8", "#041621"),
        "geral": ("#8b5cf6", "#ec4899", "#09090b"),
    }
    c1, c2, bg = palettes.get(page_theme, palettes["geral"])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <defs>
    <radialGradient id="aura" cx="50%" cy="48%" r="52%">
      <stop offset="0%" stop-color="{c1}" stop-opacity="0.55"/>
      <stop offset="65%" stop-color="{c2}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="{bg}" stop-opacity="1"/>
    </radialGradient>
    <linearGradient id="crest" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="8" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <rect width="512" height="512" fill="{bg}"/>
  <circle cx="256" cy="256" r="245" fill="url(#aura)"/>
  <circle cx="256" cy="256" r="224" fill="none" stroke="url(#crest)" stroke-width="6" opacity="0.7"/>
  <!-- Silhueta encapuzada estilizada com olhos brilhantes e coroa de energia -->
  <path d="M126 420 C140 310 175 265 256 265 C337 265 372 310 386 420 Z" fill="#09090f" stroke="url(#crest)" stroke-width="5"/>
  <path d="M156 290 C152 175 190 112 256 105 C322 112 360 175 356 290 C325 320 290 335 256 335 C222 335 187 320 156 290 Z" fill="#05050a" stroke="url(#crest)" stroke-width="6"/>
  <path d="M188 158 L215 110 L256 135 L297 110 L324 158" fill="none" stroke="url(#crest)" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" filter="url(#glow)"/>
  <path d="M196 228 Q220 212 240 232 Q218 244 196 228 Z" fill="#ffffff" filter="url(#glow)"/>
  <path d="M316 228 Q292 212 272 232 Q294 244 316 228 Z" fill="#ffffff" filter="url(#glow)"/>
  <circle cx="150" cy="170" r="4" fill="{c2}" filter="url(#glow)"/>
  <circle cx="364" cy="184" r="5" fill="{c1}" filter="url(#glow)"/>
  <circle cx="340" cy="128" r="3" fill="#ffffff" opacity="0.8"/>
</svg>"""


def _generate_fallback_logo_png(page_name: str, out_path: Path, page_theme: str = "memes") -> None:
    """Fallback visual ilustrado concreto (renderizado via SVG -> Edge PNG, ou emblema geométrico Pillow)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if _render_svg_to_png(_generate_themed_emblem_svg(page_theme), out_path):
        return
    size = 512
    img = Image.new("RGBA", (size, size), "#09090b")
    draw = ImageDraw.Draw(img)
    draw.ellipse((24, 24, size - 24, size - 24), fill="#12101f", outline="#8b5cf6", width=12)
    draw.polygon([(256, 96), (376, 256), (256, 416), (136, 256)], fill="#1e1b4b", outline="#38bdf8", width=6)
    draw.ellipse((212, 212, 300, 300), fill="#f8fafc")
    img.save(out_path, format="PNG")


def _try_nanobanana(prompt: str, api_key: str, out_path: Path) -> tuple[str | None, str | None]:
    if not api_key:
        return None, "Chave de API do Google Gemini não configurada em Configurações → IA."
    models = ("gemini-3.1-flash-image", "gemini-2.5-flash-image", "gemini-3-pro-image", "gemini-3.1-flash-lite-image")
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
    }
    last_err = "Nano Banana indisponível."
    for model in models:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            resp = httpx.post(url, json=payload, timeout=45.0)
            if resp.status_code != 200:
                if resp.status_code == 429:
                    last_err = (
                        f"Nano Banana ({model}) retornou cota excedida (429). "
                        "Os modelos de imagem do Gemini exigem faturamento ativo no Google AI Studio — "
                        "ou troque o motor para FLUX AI / Ilustração Vetorial IA."
                    )
                else:
                    last_err = f"Nano Banana ({model}) erro {resp.status_code}: {resp.text[:160]}"
                continue
            data = resp.json()
            for cand in data.get("candidates") or []:
                for part in cand.get("content", {}).get("parts") or []:
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        raw_bytes = base64.b64decode(inline["data"])
                        im = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
                        side = min(im.width, im.height)
                        left = (im.width - side) // 2
                        top = (im.height - side) // 2
                        im = im.crop((left, top, left + side, top + side)).resize((512, 512), Image.LANCZOS)
                        im.save(out_path, format="PNG")
                        return f"Nano Banana ({model})", None
        except Exception as exc:
            last_err = str(exc)
            continue
    return None, last_err


def _try_openai_image(prompt: str, openai_key: str, out_path: Path) -> tuple[str | None, str | None]:
    if not openai_key:
        return None, "Chave OpenAI não configurada em Configurações → IA."
    try:
        resp = httpx.post(
            "https://api.openai.com/v1/images/generations",
            headers={"Authorization": f"Bearer {openai_key}"},
            json={"model": "dall-e-3", "prompt": prompt, "size": "1024x1024", "response_format": "b64_json"},
            timeout=60.0,
        )
        if resp.status_code == 200:
            b64 = resp.json()["data"][0]["b64_json"]
            im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA").resize((512, 512), Image.LANCZOS)
            im.save(out_path, format="PNG")
            return "OpenAI DALL-E 3", None
        return None, f"OpenAI erro {resp.status_code}: {resp.text[:160]}"
    except Exception as exc:
        return None, str(exc)


def _try_flux_pollinations(prompt: str, out_path: Path) -> tuple[str | None, str | None]:
    try:
        seed = random.randint(1, 999999)
        encoded = quote(prompt[:420])
        poll_url = f"https://image.pollinations.ai/prompt/{encoded}?width=512&height=512&nologo=true&seed={seed}"
        resp = httpx.get(poll_url, timeout=45.0, follow_redirects=True)
        ct = (resp.headers.get("content-type") or "").lower()
        if resp.status_code == 200 and ct.startswith("image/") and len(resp.content) > 4000:
            im = Image.open(io.BytesIO(resp.content)).convert("RGBA").resize((512, 512), Image.LANCZOS)
            im.save(out_path, format="PNG")
            return "FLUX AI (Pollinations)", None
        return None, f"FLUX AI (Pollinations) indisponível agora (limite de 1 imagem a cada 45s no plano gratuito): {resp.text[:140]}"
    except Exception as exc:
        return None, str(exc)


def generate_page_logo(
    profile_id: str,
    page_name: str,
    page_theme: str,
    custom_style: str,
    ai_cfg: dict[str, Any],
    logo_provider: str = "auto",
) -> dict[str, Any]:
    """Gera logo visual concreta (512x512 PNG) usando o motor escolhido pelo usuário:
    auto | nanobanana | flux | gemini_svg | ollama_svg | openai
    """
    safe_id = "".join(c for c in (profile_id or "page") if c.isalnum() or c in ("-", "_"))[:32]
    filename = f"profile_{safe_id}_{int(time.time())}.png"
    out_path = BRAND_DIR / filename
    BRAND_DIR.mkdir(parents=True, exist_ok=True)

    api_key = (ai_cfg.get("gemini_api_key") or "").strip()
    openai_key = (ai_cfg.get("openai_api_key") or "").strip()
    style_desc = PAGE_THEME_STYLES.get(page_theme, PAGE_THEME_STYLES["geral"])
    extra = f" Extra visual details: {custom_style.strip()}." if (custom_style or "").strip() else ""
    provider = (logo_provider or "auto").lower().strip()

    prompt = (
        f"Create a striking square social media profile avatar artwork for a page named '{page_name}' "
        f"with theme '{page_theme}'. Visual direction: {style_desc}.{extra} "
        "Concrete iconic mascot or visual emblem, NO letters or initials, centered composition for circular avatar crop, "
        "dramatic neon rim lighting, pure black background, ultra sharp, no text, no watermark."
    )

    def _ok(source_name: str) -> dict[str, Any]:
        return {
            "ok": True,
            "source": source_name,
            "avatar_filename": filename,
            "avatar_url": f"/api/viral/avatar/{filename}",
        }

    # Modo explícito escolhido pelo usuário
    if provider == "nanobanana":
        src, err = _try_nanobanana(prompt, api_key, out_path)
        if src:
            return _ok(src)
        return {"ok": False, "error": err or "Falha no Nano Banana."}

    if provider == "openai":
        src, err = _try_openai_image(prompt, openai_key, out_path)
        if src:
            return _ok(src)
        return {"ok": False, "error": err or "Falha no OpenAI DALL-E 3."}

    if provider == "flux":
        src, err = _try_flux_pollinations(prompt, out_path)
        if src:
            return _ok(src)
        return {"ok": False, "error": err or "Falha no FLUX AI."}

    if provider == "gemini_svg":
        gem_cfg = {**ai_cfg, "provider": "gemini"}
        if _generate_svg_logo_with_llm(page_name, page_theme, style_desc, custom_style, gem_cfg, out_path):
            return _ok("Gemini 3 Flash (Ilustração SVG)")
        return {"ok": False, "error": "Não foi possível gerar a ilustração SVG via Gemini. Verifique sua chave em Configurações."}

    if provider == "ollama_svg":
        oll_cfg = {**ai_cfg, "provider": "ollama"}
        if _generate_svg_logo_with_llm(page_name, page_theme, style_desc, custom_style, oll_cfg, out_path):
            return _ok(f"Ollama Local ({oll_cfg.get('ollama_model', 'local')})")
        return {"ok": False, "error": "Ollama local offline ou modelo não retornou SVG válido. Verifique se o Ollama está rodando."}

    # Modo automático (tenta em cascata do melhor disponível até emblema temático)
    if api_key:
        src, _ = _try_nanobanana(prompt, api_key, out_path)
        if src:
            return _ok(src)
    if openai_key:
        src, _ = _try_openai_image(prompt, openai_key, out_path)
        if src:
            return _ok(src)
    src, _ = _try_flux_pollinations(prompt, out_path)
    if src:
        return _ok(src)
    if _generate_svg_logo_with_llm(page_name, page_theme, style_desc, custom_style, ai_cfg, out_path):
        return _ok("Ilustração Vetorial IA (SVG)")

    _generate_fallback_logo_png(page_name, out_path, page_theme=page_theme)
    return _ok("Emblema Temático Local")


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/calibrib.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/calibri.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _wrap_text_by_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    lines: list[str] = []
    for raw_para in (text or "").splitlines():
        para = raw_para.strip()
        if not para:
            lines.append("")
            continue
        words = para.split()
        cur = ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if draw.textlength(trial, font=font) <= max_width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines


def _hex_luminance(hex_color: str) -> float:
    h = (hex_color or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return 0.0
    try:
        r = int(h[0:2], 16) / 255.0
        g = int(h[2:4], 16) / 255.0
        b = int(h[4:6], 16) / 255.0
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    except Exception:
        return 0.0


def render_page_template_canvas(
    profile: dict[str, Any],
    header_text: str,
    out_png: Path,
    video_aspect: float | None = None,
    text_align: str = "center",
    font_size: int = 56,
    card_theme: str | None = None,
    video_fit: str | None = None,
) -> dict[str, Any]:
    """Gera o canvas 1080x1920 estilo Card Viral de Página com:
    - Tema Fundo Branco + Escrita Preta ('light') ou Fundo Preto + Escrita Branca ('dark')
    - Vídeo GRANDE de ponta a ponta (1080px de largura) com preenchimento maximizado
    - Enquadramento inteligente ('fit_width' padrão = 0% corte lateral; 'contain' = 0% corte nos 4 lados; 'fill' = zoom)
    - Cabeçalho compacto e chamativo no topo para maximizar retenção e engajamento.
    """
    theme = (card_theme or profile.get("card_theme") or "").strip().lower()
    if theme == "light":
        bg_hex = "#FFFFFF"
        text_hex = "#111827"
    elif theme == "dark":
        bg_hex = "#0A0A0D"
        text_hex = "#FFFFFF"
    else:
        bg_hex = profile.get("bg_color") or "#000000"
        text_hex = profile.get("text_color") or ("#111827" if _hex_luminance(bg_hex) > 0.55 else "#FFFFFF")

    fit_mode = (video_fit or profile.get("video_fit") or "fit_width").strip().lower()
    if fit_mode not in ("fit_width", "contain", "fill"):
        fit_mode = "fit_width"

    is_light = _hex_luminance(bg_hex) > 0.55
    handle_hex = "#52525B" if is_light else "#A1A1AA"
    avatar_placeholder = "#E4E4E7" if is_light else "#27272A"
    avatar_ring = "#D4D4D8" if is_light else "#27272A"
    divider_hex = "#E4E4E7" if is_light else "#1F1F23"

    img = Image.new("RGBA", (OUT_W, OUT_H), bg_hex)
    draw = ImageDraw.Draw(img)

    name = str(profile.get("name") or "Sua Página").strip()
    handle = str(profile.get("handle") or "@suapagina").strip()
    if handle and not handle.startswith("@"):
        handle = f"@{handle}"
    verified = bool(profile.get("verified", True))

    avatar_size = 104
    font_name = _load_font(42, bold=True)
    font_handle = _load_font(28, bold=False)

    body_size = max(40, min(72, int(font_size or 56)))
    font_body = _load_font(body_size, bold=True)
    line_step = int(body_size * 1.22)
    max_text_w = OUT_W - 96  # 984px de largura útil (texto limpo em menos linhas = mais palco pro vídeo)

    if isinstance(header_text, dict):
        header_text = str(header_text.get("headline") or header_text.get("text") or "")
    cleaned_body = str(header_text or "").strip()
    body_lines = wrap_text_with_emoji(draw, cleaned_body, font_body, max_text_w)[:4] if cleaned_body else []
    body_height = sum((int(line_step * 0.52) if ln == "" else line_step) for ln in body_lines) if body_lines else 0

    gap_after_profile = 22 if body_lines else 18
    gap_after_text = 22 if body_lines else 0
    header_block_h = avatar_size + gap_after_profile + body_height + gap_after_text

    # Vídeo GRANDE full-bleed (1080px de largura) com margens otimizadas para máximo preenchimento!
    video_w = OUT_W  # 1080px ponta a ponta
    aspect = float(video_aspect) if (video_aspect and video_aspect > 0.2) else (16.0 / 9.0)

    safe_top = 72
    safe_bottom = 1876
    max_avail_vid_h = max(960, safe_bottom - (safe_top + header_block_h))
    natural_h = int(round(OUT_W / aspect))

    if fit_mode == "fill":
        # Modo Zoom Preencher: amplia o vídeo para preencher altura grande mesmo se for horizontal
        if aspect <= 1.15:
            desired_vid_h = min(max_avail_vid_h, 1460)
        else:
            desired_vid_h = min(max_avail_vid_h, 1200)
    else:
        # Modos 'fit_width' (padrão) e 'contain':
        # Ajusta a altura do palco exatamente à proporção natural do vídeo em 1080px de largura,
        # eliminando 100% o corte lateral de textos/legendas embutidos e maximizando o preenchimento!
        desired_vid_h = min(max_avail_vid_h, max(540, natural_h))

    video_w = (video_w // 2) * 2
    video_h = (max(480, int(desired_vid_h)) // 2) * 2
    video_x = 0

    total_block_h = header_block_h + video_h
    safe_h = safe_bottom - safe_top
    # Mantém o conjunto bem enquadrado na área segura do Reels (evitando sobrepor ícones no rodapé)
    slack = max(0, safe_h - total_block_h)
    start_y = safe_top + int(slack * 0.32)

    # 1. Cabeçalho do perfil (suporta emojis coloridos também no nome da página!)
    name_w = measure_text_with_emoji(draw, name, font_name)
    handle_w = draw.textlength(handle, font=font_handle)
    badge_extra = 44 if verified else 0
    header_content_w = avatar_size + 24 + max(name_w + badge_extra, handle_w)

    if text_align == "center":
        avatar_x = max(54, int((OUT_W - header_content_w) // 2))
    else:
        avatar_x = 54
    avatar_y = int(start_y)

    avatar_file = profile.get("avatar_filename")
    avatar_path = (BRAND_DIR / avatar_file) if avatar_file else None
    if avatar_path and avatar_path.exists():
        try:
            av = Image.open(avatar_path).convert("RGBA")
            side = min(av.width, av.height)
            left = (av.width - side) // 2
            top = (av.height - side) // 2
            av = av.crop((left, top, left + side, top + side)).resize((avatar_size, avatar_size), Image.LANCZOS)
            mask = Image.new("L", (avatar_size, avatar_size), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, avatar_size, avatar_size), fill=255)
            img.paste(av, (avatar_x, avatar_y), mask)
            draw.ellipse(
                (avatar_x, avatar_y, avatar_x + avatar_size, avatar_y + avatar_size),
                outline=avatar_ring,
                width=3,
            )
        except Exception:
            draw.ellipse((avatar_x, avatar_y, avatar_x + avatar_size, avatar_y + avatar_size), fill=avatar_placeholder)
    else:
        draw.ellipse((avatar_x, avatar_y, avatar_x + avatar_size, avatar_y + avatar_size), fill=avatar_placeholder)

    text_x = avatar_x + avatar_size + 22
    name_y = avatar_y + 10
    drawn_name_w = draw_text_with_emoji(img, draw, (text_x, name_y), name, font_name, text_hex)

    if verified:
        bx = int(text_x + drawn_name_w) + 12
        by = name_y + 8
        r = 15
        draw.ellipse((bx, by, bx + r * 2, by + r * 2), fill="#1D9BF0")
        draw.line([(bx + 8, by + 16), (bx + 13, by + 21), (bx + 23, by + 10)], fill="#FFFFFF", width=4)

    draw.text((text_x, name_y + 50), handle, font=font_handle, fill=handle_hex)

    # 2. Texto apelativo do Card (com emojis coloridos reais, alto contraste e ótima legibilidade!)
    cursor_y = avatar_y + avatar_size + gap_after_profile
    for line in body_lines:
        if line == "":
            cursor_y += int(line_step * 0.52)
            continue
        if text_align == "center":
            lw = measure_text_with_emoji(draw, line, font_body)
            lx = int((OUT_W - lw) // 2)
        else:
            lx = 54
        draw_text_with_emoji(img, draw, (lx, cursor_y), line, font_body, text_hex)
        cursor_y += line_step

    video_y = int(cursor_y + gap_after_text)
    if video_y + video_h > OUT_H - 48:
        video_h = max(480, ((OUT_H - 48 - video_y) // 2) * 2)

    # Linha divisória sutil entre o cabeçalho e o palco do vídeo (acabamento editorial)
    draw.rectangle((0, max(0, video_y - 2), OUT_W, video_y), fill=divider_hex)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")
    return {
        "x": video_x,
        "y": video_y,
        "w": video_w,
        "h": video_h,
        "bg_hex": bg_hex,
        "video_fit": fit_mode,
        "video_aspect": round(aspect, 4),
    }


# ---------------------------------------------------------------------------
# Gerador de Textos Apelativos / Alto Engajamento para o Topo do Card 9:16
# ---------------------------------------------------------------------------

VIRAL_HEADLINE_BANK: dict[str, list[str]] = {
    "memes": [
        "mano eu to passano mal kkkkk 😂😂😂",
        "o final me quebro mt vei 😭😭😭",
        "eu num tenho maturidade pra isso nao 💀😂",
        "quem riu ja tem vaga garantida la embaixo 🤡🔥",
        "ta explicado pq eu n cresço na vida kkkk 😂",
        "vei olha a cara dele no final kkkkk 🤣👀",
        "mds q vergonha alheia do krl 😭💀",
        "isso me representa 100% nao da kkk 😂🔥",
        "eu tentano ser normal na segunda feira 🤡😂",
        "q q acabo de acontecer aqui mano?? 😳😂",
        "marca o amigo q faria issu sem pensar 😂👇",
        "num guento mais rir disso vei kkkk 😭🤣",
        "a calma do brasileiro tem q ser estudada 😂🇧🇷",
        "se vc n rir no final vc morreu por dentro 💀😂",
        "confia q vai dar bom sim kkkkk 🤡🔥",
        "eu fingino q ta tudo bem 😭😂",
        "o cara simplesmente ligou o fodase kkkkk 😂🔥",
        "na minha cabeça ia dar mt certo 🤡💀",
    ],
    "viagens": [
        "eu acordano ai amanha nem volto mais 😍🌊",
        "mano isso nem parece real vei 😱🏝️",
        "com quem vc ia pra ca sem pensar?? 👀✈️",
        "olha essa agua ta maluco 😍🔥",
        "meu deus me leva pra esse lugar logo 😭🌴",
        "larga tudo e vem ver issu aq 😍🌊",
        "vc teria coragem de pula nessa agua?? 😳💧",
        "nota de 0 a 10 pra esse paraiso ai 👇✨",
        "a ultima pessoa q te mando msg te deve essa viagem 😂✈️",
        "imagina acorda com essa vista... slc 😍🌅",
    ],
    "receitas": [
        "fiz issu em casa e acabo em 5 min 🤤🔥",
        "olha o ponto disso mano da agua na boca 😭🍰",
        "salva logo antes q vc esqueça dessa receita 👀👇",
        "marca quem vai faze isso pra vc hj 🤤😂",
        "pq eu n aprendi esse truque antes vei?? 🤯🍳",
        "isso aqui fica bom demais ta doido 🤤🔥",
        "nem sobro farelo aqui em casa kkkk 😋🔥",
    ],
    "curiosidades": [
        "99% das pessoas n sabiam disso vei 🤯👀",
        "olha o final pq eu fiquei em choque 😱🔥",
        "parece mentira mas eh real mano 😳👇",
        "q bruxaria eh essa aqui vei?? 🤯😂",
        "vc percebeu o detalhe no final?? 👀😱",
        "como q eu vivi ate hj sem saber disso 🤯",
    ],
    "nostalgia": [
        "so quem viveu sabe a saudade q da 😭📼",
        "epoca boa q nois era feliz e n sabia ❤️🥹",
        "se vc lembra disso ja ta ficano veio kkk 😂📺",
        "quem ai ja fez issu na infancia?? 👇🥹",
        "volta logo anos 90 pelo amor de deus 😭✨",
    ],
    "motivacional": [
        "escuta issu ate o final pq eh vdd demais 🔥💯",
        "o dia q vc entender isso tua vida muda 👊✨",
        "pouca gente aguenta ouvir essa vdd ai 👀🔥",
        "guarda isso pq um dia vc vai precisa 💭❤️",
    ],
    "religiao": [
        "nao pula esse video nao, recebe essa paz 🙏✨",
        "se chego em vc n foi por acaso... amem 🙏❤️",
        "uma palavra curta q muda seu dia hj 🙌✨",
        "quem cre digita AMEM aqui embaixo 🙏🔥",
    ],
    "tecnologia": [
        "esse truque escondido salva mt tempo 🤯📱",
        "a tecnologia passo dos limites vei 😱🔥",
        "salva antes q vc esqueça dessa dica 👀💡",
    ],
    "filmes": [
        "essa cena arrepia ate hj... sabe o filme?? 🎬🔥",
        "pouca gente reparo nesse detalhe genial 👀🎥",
        "quem ja assistiu da nota de 0 a 10 ai 👇🍿",
    ],
    "series": [
        "essa cena deixo todo mundo sem palavras 😱📺",
        "quem lembra dessa serie ai?? mt boa 🔥👇",
    ],
    "anime": [
        "essa cena arrepia dms... qual sua nota?? 🔥⚡",
        "quando o protagonista finalmente se irrita 💀🔥",
    ],
    "gaming": [
        "q jogada absurda foi essa mano?? 🤯🎮",
        "nunca mais ele acerta outra dessa kkkkk 😂🔥",
    ],
    "futebol": [
        "q lance absurdo foi esse mano?? 😱⚽🔥",
        "o cara humilho sem do nenhuma kkkkk 😂⚽",
        "nunca mais ele faz um gol desse na vida 🤯🔥",
        "olha a reacao da torcida no final kkkk 😂🏟️",
    ],
    "geral": [
        "mano espera o final pq n da kkkkk 😂🔥",
        "olha issu aqui vei eu to sem acreditar 😳👀",
        "q q acabo de acontecer no final?? 😱👇",
        "marca alguem q precisa ver issu hj 😂🔥",
        "eu n tava preparado pro final nao 😭💀",
        "nota de 0 a 10 pra isso aqui mano 👇🔥",
        "vei nao eh possivel um negocio desse 😂🤡",
        "to rindo mas com respeito kkkkk 😭😂",
    ],
}


def _clean_card_headline(text: str) -> str:
    """Limpa aspas extras mantendo emojis coloridos e deixando o texto curto e direto pro Card."""
    s = re.sub(r"\s+", " ", str(text or "")).strip().strip('"').strip("'").strip()
    if len(s) > 78:
        s = s[:75].rsplit(" ", 1)[0].rstrip(",;:-") + "..."
    return s


def generate_viral_card_headline(
    source_title: str = "",
    niche: str = "geral",
    transcript_hint: str = "",
    ai_cfg: dict[str, Any] | None = None,
    language: str = "pt",
    exclude_recent: list[str] | None = None,
    llm_fn: Callable[[str, str, dict[str, Any]], dict[str, Any] | None] | None = None,
) -> dict[str, Any]:
    """Gera texto CURTO, BEM INFORMAL (estilo meme/página real de internet brasileira, com gírias,
    abreviações, pequenos erros propositais e emojis coloridos) para o topo do Card 9:16."""
    norm_niche = (niche or "geral").strip().lower()
    if norm_niche in ("nostalgia_retro", "retro"):
        norm_niche = "nostalgia"
    elif norm_niche in ("humor", "comedia", "comédia", "meme", "zoeira"):
        norm_niche = "memes"
    elif norm_niche in ("esportes", "futebol", "sports"):
        norm_niche = "futebol"
    if norm_niche not in VIRAL_HEADLINE_BANK:
        norm_niche = "geral"

    recent_set = {x.strip().lower() for x in (exclude_recent or []) if x and x.strip()}
    ai_dict = ai_cfg or {}
    call_llm = llm_fn or ((lambda p, sp, cfg: generate_json(p, sp, cfg, timeout=15.0)) if ai_dict else None)

    niche_hint_map = {
        "viagens": "paisagens surreais, vontade absurda de ir, marcar quem levaria, tom bem espontâneo",
        "receitas": "dar água na boca, pedir pra salvar, marcar quem vai fazer",
        "memes": "humor caótico de internet BR, zoeira real, identificação imediata, gírias e risada",
        "curiosidades": "choque genuíno, curiosidade curta, olhar até o final",
        "nostalgia": "saudade forte dos anos 80/90/2000 no Brasil, tom íntimo e popular",
        "motivacional": "papo reto, tapa na cara do bem, reflexão curta e forte",
        "religiao": "fé simples e próxima do coração, acolhedor, sem formalidade robótica",
        "tecnologia": "dica absurda, cara de choque, salvar antes de esquecer",
        "futebol": "zoeira de arquibancada, lance absurdo, reação exagerada",
        "geral": "reação espontânea, humor ou choque rápido, bait leve que gera comentários",
    }
    niche_focus = niche_hint_map.get(norm_niche, niche_hint_map["geral"])

    lang_label = {
        "pt": "Português do Brasil SUPER informal de internet/meme",
        "en": "Super casual viral internet slang English",
        "es": "Español súper informal viral de internet",
    }.get((language or "pt").lower(), "Português do Brasil SUPER informal de internet/meme")

    variants: list[str] = []
    used_source = "curated_bank"

    if call_llm is not None:
        system_prompt = (
            f"Você escreve legendas curtas pro topo de vídeos virais no Reels/TikTok ({lang_label}), "
            "como uma página popular brasileira de verdade (tipo Pica Pau Sincero, páginas de humor/cortes). "
            "REGRAS OBRIGATÓRIAS:\n"
            "1. BEM CURTO: de 4 a 10 palavras (máximo 55 caracteres — leitura instantânea!).\n"
            "2. ZERO FORMALIDADE: PROIBIDO soar como redator corporativo ou padrão ('Impossível assistir isso apenas uma vez', 'Você não vai acreditar').\n"
            "3. ESCREVA COMO PESSOA REAL NA INTERNET: use gírias, abreviações naturais ('vc', 'pq', 'ta', 'mt', 'nao', 'eh', 'nois', 'mano', 'vei', 'kkkk', 'mds', 'n da', 'slc') "
            "e PODE colocar pequenos erros ortográficos propositais sutis ('issu', 'passano', 'faze', 'quebro', 'acabo', 'num guento') porque isso parece 100% humano e faz a galera comentar!\n"
            "4. USE 1 a 3 EMOJIS EXPRESSIVOS combinando com o clima (😂😂😂, 😭😭, 💀, 🤡, 🔥, 👀, 😱, 🤣, 🤤, 🙏).\n"
            "5. Varie bem o estilo entre as 3 opções. Exemplos do tom certo: "
            "'mano eu to passano mal kkkkk 😂😂😂', 'o final me quebro mt vei 😭💀', 'eu num tenho maturidade pra isso nao 🤡😂'.\n"
            '6. Responda EXCLUSIVAMENTE em JSON válido: {"headlines": ["frase 1", "frase 2", "frase 3"]}.'
        )
        avoid_txt = ""
        if recent_set:
            sample_avoid = list(recent_set)[:6]
            avoid_txt = f"\nEvite repetir estas frases já usadas: {sample_avoid}"
        user_prompt = (
            f"Nicho: {norm_niche} ({niche_focus})\n"
            f"Título/Contexto do vídeo: {(source_title or 'Vídeo viral do nicho')[:180]}\n"
            f"Trecho/detalhes extras: {(transcript_hint or '')[:260]}{avoid_txt}\n\n"
            "Crie 3 frases BEM CURTAS, bem informais (com gírias/erros propositais leves) e com emojis para o topo do card:"
        )
        try:
            res = call_llm(user_prompt, system_prompt, ai_dict)
            raw_list = []
            if isinstance(res, dict):
                raw_list = res.get("headlines") or ([res.get("headline")] if res.get("headline") else [])
            for h in raw_list:
                cleaned = _clean_card_headline(str(h))
                if len(cleaned) >= 8 and cleaned.lower() not in recent_set:
                    variants.append(cleaned)
            if variants:
                used_source = "ai"
        except Exception:
            pass

    if not variants:
        pool = list(VIRAL_HEADLINE_BANK.get(norm_niche) or VIRAL_HEADLINE_BANK["geral"])
        fresh = [h for h in pool if h.lower() not in recent_set] or pool
        random.shuffle(fresh)
        variants = fresh[:3]

    return {
        "headline": variants[0],
        "variants": variants[:3],
        "niche": norm_niche,
        "source": used_source,
    }


# ---------------------------------------------------------------------------
# Capa Padrão de Reels do Instagram (9:16 — 1080x1920) + Geração IA
# ---------------------------------------------------------------------------

def normalize_reel_cover_image(image_bytes: bytes, out_path: Path) -> Path:
    """Converte qualquer imagem enviada (PNG/JPG/WebP) para capa 9:16 1080x1920 nítida (center crop)."""
    im = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    target_ratio = OUT_W / OUT_H  # 0.5625
    src_ratio = im.width / max(1, im.height)
    if src_ratio > target_ratio:
        new_w = max(1, int(round(im.height * target_ratio)))
        left = max(0, (im.width - new_w) // 2)
        im = im.crop((left, 0, left + new_w, im.height))
    else:
        new_h = max(1, int(round(im.width / target_ratio)))
        top = max(0, (im.height - new_h) // 2)
        im = im.crop((0, top, im.width, top + new_h))
    im = im.resize((OUT_W, OUT_H), Image.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, format="JPEG", quality=93, optimize=True)
    return out_path


def _apply_reel_cover_text_overlay(image_path: Path, overlay_text: str, page_handle: str = "") -> None:
    """Desenha título chamativo centralizado na zona segura do Grid do Instagram (1:1 / 3:4 central)."""
    text = _clean_card_headline(overlay_text)
    if not text:
        return
    im = Image.open(image_path).convert("RGBA")
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    # Faixa sutil escura no centro (zona visível no Grid do perfil do Instagram)
    band_top, band_bot = 620, 1300
    for y in range(band_top, band_bot, 4):
        dist = abs((y - 960) / 340.0)
        alpha = int(max(0.0, (1.0 - dist * dist) * 165))
        odraw.rectangle((0, y, OUT_W, y + 4), fill=(0, 0, 0, alpha))

    im = Image.alpha_composite(im, overlay)
    draw = ImageDraw.Draw(im)

    font_title = _load_font(78, bold=True)
    lines = wrap_text_with_emoji(draw, text.upper(), font_title, OUT_W - 140)[:4]
    step = 94
    total_h = len(lines) * step
    cur_y = int((OUT_H - total_h) // 2) - 18

    for ln in lines:
        lw = measure_text_with_emoji(draw, ln, font_title)
        lx = int((OUT_W - lw) // 2)
        draw_text_with_emoji(im, draw, (lx, cur_y), ln, font_title, (255, 255, 255, 255))
        cur_y += step

    if (page_handle or "").strip():
        h_txt = page_handle.strip()
        if not h_txt.startswith("@"):
            h_txt = f"@{h_txt}"
        font_h = _load_font(40, bold=True)
        hw = draw.textlength(h_txt, font=font_h)
        hx = int((OUT_W - hw) // 2)
        hy = cur_y + 24
        draw.rounded_rectangle((hx - 24, hy - 10, hx + hw + 24, hy + 52), radius=26, fill=(0, 0, 0, 175))
        draw.text((hx, hy), h_txt, font=font_h, fill=(255, 255, 255, 245))

    im.convert("RGB").save(image_path, format="JPEG", quality=93, optimize=True)


def _render_fallback_reel_cover(out_path: Path, page_name: str, page_theme: str) -> None:
    """Gera capa 9:16 1080x1920 editorial estilizada localmente quando todas as IAs externas estão offline."""
    palettes = {
        "viagens": ((6, 78, 99), (14, 165, 233), (250, 204, 21)),
        "memes": ((30, 18, 66), (124, 58, 237), (56, 189, 248)),
        "nostalgia": ((59, 13, 66), (236, 72, 153), (251, 146, 60)),
        "motivacional": ((24, 20, 12), (180, 83, 9), (253, 224, 71)),
        "religiao": ((15, 23, 42), (161, 98, 7), (254, 240, 138)),
        "curiosidades": ((6, 44, 48), (16, 185, 129), (56, 189, 248)),
        "geral": ((17, 24, 39), (109, 40, 217), (236, 72, 153)),
    }
    c1, c2, acc = palettes.get((page_theme or "geral").lower(), palettes["geral"])
    im = Image.new("RGB", (OUT_W, OUT_H), c1)
    draw = ImageDraw.Draw(im)
    for y in range(0, OUT_H, 6):
        t = y / OUT_H
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        draw.rectangle((0, y, OUT_W, y + 6), fill=(r, g, b))
    # Moldura elegante central (guia do grid)
    draw.rounded_rectangle((84, 440, OUT_W - 84, OUT_H - 440), radius=48, outline=acc, width=6)
    font_big = _load_font(76, bold=True)
    title_lines = _wrap_text_by_width(draw, (page_name or "SUA PÁGINA").upper(), font_big, OUT_W - 220)[:3]
    y_pos = 840
    for ln in title_lines:
        lw = draw.textlength(ln, font=font_big)
        draw.text((int((OUT_W - lw) // 2), y_pos), ln, font=font_big, fill=(255, 255, 255))
        y_pos += 92
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, format="JPEG", quality=93, optimize=True)


def generate_ig_reel_cover(
    profile_id: str,
    page_name: str,
    page_theme: str,
    custom_style: str = "",
    overlay_text: str = "",
    page_handle: str = "",
    ai_cfg: dict[str, Any] | None = None,
    provider: str = "auto",
) -> dict[str, Any]:
    """Gera capa vertical 9:16 (1080x1920) para Reels do Instagram usando motores IA configurados."""
    from backend.core.image_engines import (
        try_cloudflare_flux,
        try_fal_ai_image,
        try_huggingface_flux,
        try_nano_banana_image,
        try_openai_image,
        try_openrouter_image,
        try_pollinations_image,
        try_together_flux,
    )

    safe_id = "".join(c for c in (profile_id or "page") if c.isalnum() or c in ("-", "_"))[:32]
    filename = f"ig_cover_{safe_id}_{int(time.time())}.jpg"
    out_path = BRAND_DIR / filename
    tmp_png = BRAND_DIR / f"_tmp_{filename}.png"
    BRAND_DIR.mkdir(parents=True, exist_ok=True)

    ai_dict = ai_cfg or {}
    style_desc = PAGE_THEME_STYLES.get(page_theme, PAGE_THEME_STYLES["geral"])
    extra = f" Extra details: {custom_style.strip()}." if (custom_style or "").strip() else ""
    prompt = (
        f"Eye-catching vertical 9:16 Instagram Reels cover background art for a page named '{page_name}' "
        f"(niche: {page_theme}). Visual style: {style_desc}.{extra} "
        "Keep the central 1:1 area visually striking and well balanced for Instagram profile grid preview, "
        "ultra high quality photography or cinematic editorial illustration, vibrant contrast, NO text, NO letters, NO watermark."
    )

    eng = (provider or "auto").strip().lower()
    seed = random.randint(1, 999999)
    source_name = ""

    def _attempt(name: str, fn) -> bool:
        nonlocal source_name
        try:
            ok, _ = fn()
            if ok and tmp_png.exists() and tmp_png.stat().st_size > 2000:
                source_name = name
                return True
        except Exception:
            pass
        return False

    gem_key = (ai_dict.get("gemini_api_key") or "").strip()
    or_key = (ai_dict.get("openrouter_api_key") or "").strip()
    cf_acc = (ai_dict.get("cf_account_id") or ai_dict.get("cloudflare_account_id") or "").strip()
    cf_tok = (ai_dict.get("cf_api_token") or ai_dict.get("cloudflare_api_token") or "").strip()
    hf_tok = (ai_dict.get("hf_api_key") or ai_dict.get("huggingface_api_token") or "").strip()
    tg_key = (ai_dict.get("together_api_key") or "").strip()
    fal_key = (ai_dict.get("fal_api_key") or "").strip()
    oai_key = (ai_dict.get("openai_api_key") or "").strip()
    pol_key = (ai_dict.get("pollinations_api_key") or "").strip()

    try:
        if eng in ("auto", "nanobanana", "gemini_image") and gem_key:
            _attempt("Nano Banana (Gemini Image)", lambda: try_nano_banana_image(prompt, gem_key, tmp_png, aspect_ratio="9:16"))
        if not source_name and eng in ("auto", "openrouter") and or_key:
            _attempt("OpenRouter Image", lambda: try_openrouter_image(prompt, or_key, tmp_png, aspect_ratio="9:16"))
        if not source_name and eng in ("auto", "cloudflare_flux") and cf_acc and cf_tok:
            _attempt("Cloudflare FLUX", lambda: try_cloudflare_flux(prompt, cf_acc, cf_tok, tmp_png, aspect_ratio="9:16"))
        if not source_name and eng in ("auto", "huggingface_flux") and hf_tok:
            _attempt("HuggingFace FLUX", lambda: try_huggingface_flux(prompt, hf_tok, tmp_png, aspect_ratio="9:16"))
        if not source_name and eng in ("auto", "together_flux") and tg_key:
            _attempt("Together FLUX", lambda: try_together_flux(prompt, tg_key, tmp_png, aspect_ratio="9:16"))
        if not source_name and eng in ("auto", "fal_ai") and fal_key:
            _attempt("fal.ai Image", lambda: try_fal_ai_image(prompt, fal_key, tmp_png, aspect_ratio="9:16"))
        if not source_name and eng in ("auto", "openai") and oai_key:
            _attempt("OpenAI GPT-Image", lambda: try_openai_image(prompt, oai_key, tmp_png, aspect_ratio="9:16"))
        if not source_name and eng in ("auto", "flux"):
            _attempt("FLUX AI (Pollinations)", lambda: try_pollinations_image(prompt, seed, tmp_png, aspect_ratio="9:16", api_key=pol_key))

        if source_name and tmp_png.exists():
            normalize_reel_cover_image(tmp_png.read_bytes(), out_path)
        else:
            _render_fallback_reel_cover(out_path, page_name=page_name, page_theme=page_theme)
            source_name = "Capa Editorial Local"

        if (overlay_text or "").strip():
            _apply_reel_cover_text_overlay(out_path, overlay_text=overlay_text, page_handle=page_handle)
    finally:
        tmp_png.unlink(missing_ok=True)

    return {
        "ok": True,
        "source": source_name,
        "cover_filename": filename,
        "cover_url": f"/api/viral/ig-cover/{filename}",
    }
