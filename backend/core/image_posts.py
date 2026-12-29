"""Estúdio de Posts de Imagem Editorial — Curiosidades Reais de Lugares (Brasil & Mundo).

Busca fatos reais e verificáveis na Wikipedia/Wikimedia, gera legenda jornalística com fontes
no estilo editorial viral (ex.: @guiaminas), entrega prompts de imagem em Português-BR e Inglês,
e renderiza o card pronto (4:5, 1:1 ou 9:16) sem metadados.
"""
from __future__ import annotations

import hashlib
import io
import json
import random
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from backend.core.config import IMAGE_POSTS_DIR, ensure_dirs, load_settings
from backend.core.llm_providers import generate_json

ASPECT_SIZES: dict[str, tuple[int, int]] = {
    "4:5": (1080, 1350),   # Padrão Feed Instagram / Facebook (igual ao modelo @guiaminas)
    "1:1": (1080, 1080),   # Quadrado Feed
    "9:16": (1080, 1920),  # Stories / Status / Pinterest
}

BADGE_COLORS: list[dict[str, str]] = [
    {"id": "red", "label": "Vermelho Editorial", "hex": "#DC2626"},
    {"id": "emerald", "label": "Verde Natureza", "hex": "#059669"},
    {"id": "amber", "label": "Âmbar Dourado", "hex": "#D97706"},
    {"id": "blue", "label": "Azul Turismo", "hex": "#2563EB"},
    {"id": "violet", "label": "Roxo Cultura", "hex": "#7C3AED"},
    {"id": "dark", "label": "Preto Minimal", "hex": "#18181B"},
]

CURATED_PLACES: dict[str, list[dict[str, str]]] = {
    "BR": [
        {"place": "Monte Alegre de Minas", "region": "Triângulo Mineiro • MG", "topic": "história e produção de abacaxi"},
        {"place": "Ouro Preto", "region": "Minas Gerais • MG", "topic": "arquitetura colonial, ouro e Aleijadinho"},
        {"place": "Holambra", "region": "São Paulo • SP", "topic": "imigração holandesa e capital nacional das flores"},
        {"place": "Pomerode", "region": "Santa Catarina • SC", "topic": "cidade mais alemã do Brasil e casas enxaimel"},
        {"place": "Gramado", "region": "Serra Gaúcha • RS", "topic": "colonização europeia, chocolate e turismo"},
        {"place": "Bento Gonçalves", "region": "Serra Gaúcha • RS", "topic": "Vale dos Vinhedos e imigração italiana"},
        {"place": "Petrolina", "region": "Sertão • PE", "topic": "agricultura irrigada no São Francisco e exportação de frutas"},
        {"place": "São Thomé das Letras", "region": "Sul de Minas • MG", "topic": "casas de pedra quartzito e lendas locais"},
        {"place": "Paraty", "region": "Costa Verde • RJ", "topic": "centro histórico, maré entrando nas ruas e Caminho do Ouro"},
        {"place": "Diamantina", "region": "Vale do Jequitinhonha • MG", "topic": "história dos diamantes e patrimônio da UNESCO"},
        {"place": "Alter do Chão", "region": "Santarém • PA", "topic": "praia de água doce no Rio Tapajós"},
        {"place": "Bonito", "region": "Mato Grosso do Sul • MS", "topic": "águas cristalinas ricas em calcário e ecoturismo"},
        {"place": "Lençóis", "region": "Chapada Diamantina • BA", "topic": "ciclo do diamante e casarões tombados"},
        {"place": "Barreirinhas", "region": "Lençóis Maranhenses • MA", "topic": "dunas e lagoas sazonais de água da chuva"},
        {"place": "Pirenópolis", "region": "Goiás • GO", "topic": "pedra-sabão, cachoeiras e Cavalhadas centenárias"},
        {"place": "Tiradentes", "region": "Campo das Vertentes • MG", "topic": "Maria Fumaça histórica e gastronomia mineira"},
        {"place": "Olinda", "region": "Pernambuco • PE", "topic": "ladeiras coloniais, frevo e bonecos gigantes"},
        {"place": "Campos do Jordão", "region": "Serra da Mantiqueira • SP", "topic": "cidade mais alta do Brasil e história climática"},
        {"place": "Juazeiro do Norte", "region": "Cariri • CE", "topic": "história do Padre Cícero e maior romaria do Nordeste"},
        {"place": "Nova Veneza", "region": "Sul Catarinense • SC", "topic": "gôndola vinda da Itália e culinária vêneta"},
        {"place": "Morretes", "region": "Litoral do Paraná • PR", "topic": "trem da Serra do Mar e tradição do barreado"},
        {"place": "Prudentópolis", "region": "Paraná • PR", "topic": "maior comunidade ucraniana do Brasil e cachoeiras gigantes"},
        {"place": "Domingos Martins", "region": "Montanhas Capixabas • ES", "topic": "Pedra Azul e colonização pomerana"},
        {"place": "Capitólio", "region": "Lago de Furnas • MG", "topic": "cânions e Mar de Minas"},
    ],
    "EUROPA": [
        {"place": "Hallstatt", "region": "Áustria", "topic": "mina de sal mais antiga do mundo e vila alpina"},
        {"place": "Giethoorn", "region": "Países Baixos", "topic": "vila sem ruas onde tudo circula por canais de barco"},
        {"place": "Matera", "region": "Itália", "topic": "casas escavadas na rocha habitadas há mais de 9 mil anos"},
        {"place": "Sintra", "region": "Portugal", "topic": "palácios românticos, neblina mágica e Quinta da Regaleira"},
        {"place": "Colmar", "region": "França", "topic": "Pequena Veneza da Alsácia e arquitetura enxaimel preservada"},
        {"place": "Ronda", "region": "Espanha", "topic": "cidade construída à beira de um desfiladeiro de 120 metros"},
        {"place": "Monsanto", "region": "Portugal", "topic": "aldeia construída entre e debaixo de pedras gigantes de granito"},
        {"place": "Reine", "region": "Noruega", "topic": "vila de pescadores nas Ilhas Lofoten e sol da meia-noite"},
        {"place": "Bruges", "region": "Bélgica", "topic": "cidade medieval preservada, canais e tradição chocolateira"},
        {"place": "Alberobello", "region": "Itália", "topic": "casas trulli com telhados cônicos de pedra sem argamassa"},
    ],
    "ASIA": [
        {"place": "Shirakawa-go", "region": "Japão", "topic": "casas tradicionais gassho-zukuri feitas para suportar neve pesada"},
        {"place": "Kyoto", "region": "Japão", "topic": "antiga capital imperial com mais de 1.600 templos budistas"},
        {"place": "Petra", "region": "Jordânia", "topic": "cidade rosa esculpida em penhascos de arenito pelos nabateus"},
        {"place": "Hoi An", "region": "Vietnã", "topic": "porto histórico iluminado por milhares de lanternas de seda"},
        {"place": "Göreme", "region": "Capadócia • Turquia", "topic": "cidades subterrâneas e chaminés de fada vulcânicas"},
        {"place": "Jiufen", "region": "Taiwan", "topic": "antiga vila de mineração de ouro nas montanhas e casas de chá"},
        {"place": "Jaipur", "region": "Índia", "topic": "a Cidade Rosa pintada em 1876 em sinal de hospitalidade"},
        {"place": "Bagan", "region": "Mianmar", "topic": "planície com mais de 2.000 templos e pagodes antigos"},
    ],
    "AMERICAS": [
        {"place": "Salento", "region": "Quindío • Colômbia", "topic": "palmeiras de cera mais altas do mundo no Vale do Cocora e café"},
        {"place": "Cusco", "region": "Peru", "topic": "muros incas encaixados sem argamassa que resistem a terremotos"},
        {"place": "San Pedro de Atacama", "region": "Chile", "topic": "oásis no deserto mais árido do planeta e céu mais limpo"},
        {"place": "Oaxaca", "region": "México", "topic": "capital gastronômica dos 7 moles, mezcal e Monte Albán"},
        {"place": "Colonia del Sacramento", "region": "Uruguai", "topic": "cidade fundada por portugueses no Rio da Prata em 1680"},
        {"place": "Ushuaia", "region": "Terra do Fogo • Argentina", "topic": "a cidade do Fim do Mundo no extremo sul das Américas"},
        {"place": "Banff", "region": "Alberta • Canadá", "topic": "lagos glaciais azul-turquesa nas Montanhas Rochosas"},
    ],
    "AFRICA_OCEANIA": [
        {"place": "Chefchaouen", "region": "Marrocos", "topic": "a Pérola Azul nas Montanhas do Rif e suas paredes pintadas de azul"},
        {"place": "Coober Pedy", "region": "Austrália", "topic": "cidade subterrânea no deserto famosa pelas minas de opala"},
        {"place": "Zanzibar", "region": "Tanzânia", "topic": "Ilha das Especiarias, Stone Town e história do cravo-da-índia"},
        {"place": "Queenstown", "region": "Nova Zelândia", "topic": "origem histórica do bungee jump comercial e corrida do ouro"},
        {"place": "Bo-Kaap", "region": "Cidade do Cabo • África do Sul", "topic": "bairro histórico de casas coloridas e cultura Cape Malay"},
    ],
}

REGION_GROUPS: list[dict[str, Any]] = [
    {"id": "BR", "label": "🇧🇷 Brasil (Somente PT-BR)", "country_scope": "BR"},
    {"id": "EUROPA", "label": "🇪🇺 Europa (PT-BR ou Inglês)", "country_scope": "WORLD"},
    {"id": "ASIA", "label": "🌏 Ásia (PT-BR ou Inglês)", "country_scope": "WORLD"},
    {"id": "AMERICAS", "label": "🌎 Américas (PT-BR ou Inglês)", "country_scope": "WORLD"},
    {"id": "AFRICA_OCEANIA", "label": "🌍 África & Oceania (PT-BR ou Inglês)", "country_scope": "WORLD"},
]


def _parse_iso_utc(dt_str: str | None) -> datetime | None:
    if not dt_str:
        return None
    try:
        cleaned = str(dt_str).strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.astimezone()
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _check_meta_photo_published(remote_id: str, profile_id: str | None) -> bool | None:
    """Consulta opcional na Meta Graph API se uma foto agendada já está publicada (is_published=true)."""
    if not remote_id:
        return None
    try:
        from backend.core.publisher import GRAPH_VERSION, _find_profile, _pub_get, _publish_proxy_context, _resolve_facebook_page_token

        profile = _find_profile(profile_id)
        if not profile:
            return None
        fb_id = str(profile.get("fb_page_id") or "").strip()
        raw_tok = str(profile.get("fb_access_token") or profile.get("meta_access_token") or "").strip()
        if not fb_id or not raw_tok:
            return None
        with _publish_proxy_context(profile):
            page_tok, _ = _resolve_facebook_page_token(fb_id, raw_tok)
            r = _pub_get(
                f"https://graph.facebook.com/{GRAPH_VERSION}/{remote_id}",
                params={"fields": "is_published,scheduled_publish_time", "access_token": page_tok},
                timeout=10.0,
            )
        if r.status_code == 200:
            data = r.json()
            if "is_published" in data:
                return bool(data["is_published"])
            # Se a Meta não retorna mais scheduled_publish_time num post já existente, já foi publicado
            if data.get("id") and not data.get("scheduled_publish_time"):
                return True
    except Exception:
        pass
    return None


def sync_due_scheduled_image_posts(verify_meta_api: bool = False) -> int:
    """Promove automaticamente para 'published=True' os posts de imagem agendados na Meta
    cujo horário já passou (ou que já constam como is_published=true na Meta Graph API)."""
    ensure_dirs()
    now = datetime.now(timezone.utc)
    promoted = 0
    for fp in IMAGE_POSTS_DIR.glob("*.json"):
        try:
            rec = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not rec.get("scheduled_meta") or rec.get("published"):
            continue

        sched_dt = _parse_iso_utc(rec.get("scheduled_for"))
        should_promote = False

        if verify_meta_api and rec.get("meta_remote_id"):
            meta_pub = _check_meta_photo_published(str(rec.get("meta_remote_id")), rec.get("meta_profile_id"))
            if meta_pub is True:
                should_promote = True
            elif meta_pub is False:
                # Meta confirmou explicitamente que ainda não foi publicado
                continue

        if not should_promote and sched_dt is not None and sched_dt <= now:
            should_promote = True

        if should_promote:
            rec["published"] = True
            rec["scheduled_meta"] = False
            rec["published_at"] = (sched_dt or now).isoformat()
            rec["updated_at"] = now.isoformat()
            plats = set(rec.get("published_platforms") or [])
            plats.add("facebook")
            rec["published_platforms"] = sorted(plats)
            fp.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
            promoted += 1
    return promoted


def list_image_posts() -> list[dict[str, Any]]:
    ensure_dirs()
    sync_due_scheduled_image_posts(verify_meta_api=False)
    out: list[dict[str, Any]] = []
    for p in sorted(IMAGE_POSTS_DIR.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True):
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
            pid = rec.get("id") or p.stem
            card_path = IMAGE_POSTS_DIR / f"{pid}_card.jpg"
            rec["has_card"] = card_path.exists()
            rec["card_url"] = f"/api/image-posts/{pid}/card" if card_path.exists() else None
            out.append(rec)
        except Exception:
            continue
    return out


def load_image_post(post_id: str) -> dict[str, Any]:
    ensure_dirs()
    sync_due_scheduled_image_posts(verify_meta_api=False)
    fp = IMAGE_POSTS_DIR / f"{post_id}.json"
    if not fp.exists():
        raise FileNotFoundError(f"Post de imagem não encontrado: {post_id}")
    rec = json.loads(fp.read_text(encoding="utf-8"))
    card_path = IMAGE_POSTS_DIR / f"{post_id}_card.jpg"
    rec["has_card"] = card_path.exists()
    rec["card_url"] = f"/api/image-posts/{post_id}/card" if card_path.exists() else None
    return rec


def save_image_post(post: dict[str, Any]) -> dict[str, Any]:
    ensure_dirs()
    post["updated_at"] = datetime.now(timezone.utc).isoformat()
    if "created_at" not in post:
        post["created_at"] = post["updated_at"]
    pid = post["id"]
    (IMAGE_POSTS_DIR / f"{pid}.json").write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
    card_path = IMAGE_POSTS_DIR / f"{pid}_card.jpg"
    post["has_card"] = card_path.exists()
    post["card_url"] = f"/api/image-posts/{pid}/card" if card_path.exists() else None
    return post


def delete_image_post(post_id: str) -> bool:
    ensure_dirs()
    fp = IMAGE_POSTS_DIR / f"{post_id}.json"
    existed = fp.exists()
    for suf in (".json", "_raw.png", "_card.jpg"):
        (IMAGE_POSTS_DIR / f"{post_id}{suf}").unlink(missing_ok=True)
    return existed


# ---------------------------------------------------------------------------
# Pesquisa de Fatos Reais e Verificáveis (Wikipedia / Wikimedia API)
# ---------------------------------------------------------------------------

def _query_wikipedia_lang(query: str, lang: str = "pt") -> dict[str, Any] | None:
    headers = {"User-Agent": "ClipForgeAI/2.0 (https://github.com/clipforge-ai; contact@clipforge.local) python-httpx/0.28"}
    api_url = f"https://{lang}.wikipedia.org/w/api.php"

    def _fetch_by_title(title_str: str) -> dict[str, Any] | None:
        pr = httpx.get(
            api_url,
            params={
                "action": "query",
                "titles": title_str,
                "prop": "extracts|pageimages|info",
                "explaintext": "1",
                "exchars": "4200",
                "pithumbsize": "1400",
                "inprop": "url",
                "redirects": "1",
                "format": "json",
            },
            headers=headers,
            timeout=14.0,
        )
        if pr.status_code != 200:
            return None
        pages = ((pr.json().get("query") or {}).get("pages")) or {}
        page = next(iter(pages.values()), None)
        if not isinstance(page, dict) or "missing" in page:
            return None
        extract = str(page.get("extract") or "").strip()
        if len(extract) < 80:
            return None
        thumb = ((page.get("thumbnail") or {}).get("source")) or ""
        fullurl = str(page.get("fullurl") or f"https://{lang}.wikipedia.org/wiki/{title_str.replace(' ', '_')}")
        return {
            "title": str(page.get("title") or title_str),
            "lang": lang,
            "extract": extract,
            "url": fullurl,
            "photo_url": thumb,
            "source_label": f"Wikipédia ({lang.upper()}) — {page.get('title') or title_str}",
        }

    try:
        # 1. Tentativa direta pelo título exato (muito mais rápida e não sofre cirrussearch-too-busy!)
        direct = _fetch_by_title(query.strip())
        if direct:
            return direct

        # 2. Fallback via OpenSearch (rápido e confiável)
        osr = httpx.get(
            api_url,
            params={"action": "opensearch", "search": query.strip(), "limit": 3, "format": "json"},
            headers=headers,
            timeout=10.0,
        )
        if osr.status_code == 200:
            arr = osr.json()
            titles = arr[1] if isinstance(arr, list) and len(arr) > 1 else []
            for cand_title in titles:
                res = _fetch_by_title(str(cand_title).strip())
                if res:
                    return res

        # 3. Último recurso via full-text search
        sr = httpx.get(
            api_url,
            params={"action": "query", "list": "search", "srsearch": query, "srlimit": 3, "format": "json"},
            headers=headers,
            timeout=12.0,
        )
        if sr.status_code == 200:
            hits = ((sr.json().get("query") or {}).get("search")) or []
            if hits:
                title = str(hits[0].get("title") or "").strip()
                if title:
                    return _fetch_by_title(title)
    except Exception:
        return None
    return None


def fetch_verified_place_facts(
    place_name: str,
    region_hint: str = "",
    topic_hint: str = "",
    country_scope: str = "BR",
    language: str = "pt",
) -> dict[str, Any]:
    """Busca fatos reais verificados na Wikipedia (PT e/ou EN) para embasar a descrição sem inventar dados."""
    primary_lang = "pt" if (country_scope == "BR" or language == "pt") else "en"
    secondary_lang = "en" if primary_lang == "pt" else "pt"

    q_main = f"{place_name} {region_hint}".strip()
    data = _query_wikipedia_lang(q_main, lang=primary_lang)
    if not data and region_hint:
        data = _query_wikipedia_lang(place_name, lang=primary_lang)
    if not data:
        data = _query_wikipedia_lang(q_main, lang=secondary_lang) or _query_wikipedia_lang(place_name, lang=secondary_lang)

    if data:
        # Tenta complementar foto real do outro idioma se o primeiro não tiver thumbnail
        if not data.get("photo_url"):
            other = _query_wikipedia_lang(place_name, lang=secondary_lang)
            if other and other.get("photo_url"):
                data["photo_url"] = other["photo_url"]
        return data

    return {
        "title": place_name,
        "lang": primary_lang,
        "extract": "",
        "url": "",
        "photo_url": "",
        "source_label": f"Registros históricos e geográficos de {place_name}",
    }


def pick_random_place(region_id: str = "BR", exclude_places: list[str] | None = None) -> dict[str, str]:
    pool = CURATED_PLACES.get(region_id.upper()) or CURATED_PLACES["BR"]
    excl = {p.strip().lower() for p in (exclude_places or []) if p}
    fresh = [item for item in pool if item["place"].lower() not in excl]
    return random.choice(fresh or pool)


# ---------------------------------------------------------------------------
# Geração do Conteúdo Editorial Verdadeiro + Prompts PT-BR & EN
# ---------------------------------------------------------------------------

def generate_place_curiosity_content(
    place_name: str,
    region_hint: str = "",
    topic_hint: str = "",
    country_scope: str = "BR",
    language: str = "pt",
    page_handle: str = "@suapagina",
    is_ai_image: bool = True,
    ai_cfg: dict[str, Any] | None = None,
    llm_fn=None,
    facts_fn=None,
) -> dict[str, Any]:
    """Gera curiosidade verdadeira com fontes reais + headline de card + prompts em PT-BR e Inglês."""
    # Regra estrita pedida pelo usuário: lugares no Brasil SEMPRE apenas em Português-BR!
    eff_lang = "pt" if (country_scope or "BR").upper() == "BR" else ("en" if (language or "pt").lower() == "en" else "pt")
    fetch_facts = facts_fn or fetch_verified_place_facts
    facts = fetch_facts(
        place_name=place_name,
        region_hint=region_hint,
        topic_hint=topic_hint,
        country_scope=country_scope,
        language=eff_lang,
    )

    verified_extract = str(facts.get("extract") or "").strip()
    verified_url = str(facts.get("url") or "").strip()
    verified_source = str(facts.get("source_label") or "").strip()

    if eff_lang == "pt":
        lang_instruction = (
            "ESCREVA TODO O TÍTULO, SELÃO DE LOCALIZAÇÃO E DESCRIÇÃO EXCLUSIVAMENTE EM PORTUGUÊS DO BRASIL (pt-BR), "
            "no estilo jornalístico-cultural envolvente de páginas virais de curiosidades regionais (como @guiaminas)."
        )
        img_credit = (
            "Imagem ilustrativa gerada por inteligência artificial."
            if is_ai_image
            else "Foto ilustrativa: Wikimedia Commons / acervo público."
        )
        structure_example = (
            "ESTRUTURA OBRIGATÓRIA DA DESCRIÇÃO (caption):\n"
            "1. Pergunta gancho surpreendente ('Você sabia que...?' com um fato real marcante).\n"
            "2. Parágrafos curtos e envolventes contando a história VERDADEIRA (datas reais, personagens, economia, geografia ou tradição cultural presentes nos fatos verificados).\n"
            "3. Parágrafo de fechamento emocionante + pergunta para gerar comentários ('E você, já conhecia essa história? Já visitou...?').\n"
            "4. Linha com a localização (ex.: 'Monte Alegre de Minas – Triângulo Mineiro – MG').\n"
            "5. Linha 'Fontes: ...' citando APENAS fontes verdadeiras (inclua a Wikipédia/IBGE/UNESCO/prefeitura conforme aplicável aos fatos reais).\n"
            f"6. Linha final de crédito: '{img_credit}'\n"
            "7. Hashtags locais e regionais relevantes.\n"
        )
    else:
        lang_instruction = (
            "WRITE THE HEADLINE, LOCATION BADGE AND FULL DESCRIPTION EXCLUSIVELY IN NATURAL, ENGAGING ENGLISH (US/International), "
            "in the viral cultural storytelling style of travel & geography pages."
        )
        img_credit = (
            "Illustrative image generated with artificial intelligence."
            if is_ai_image
            else "Photo credit: Wikimedia Commons / public archive."
        )
        structure_example = (
            "MANDATORY DESCRIPTION (caption) STRUCTURE:\n"
            "1. Surprising curiosity hook question ('Did you know that...?' with a verified real fact).\n"
            "2. Short, engaging paragraphs telling the TRUE history/curiosity (real dates, numbers, geography, culture strictly matching the verified facts).\n"
            "3. Warm closing line + engagement question ('Did you already know this story? Would you visit...?').\n"
            "4. Location line (e.g., 'Hallstatt – Upper Austria – Austria').\n"
            "5. 'Sources: ...' line listing ONLY real verifiable sources (e.g., Wikipedia, UNESCO, official tourism/municipal records).\n"
            f"6. Credit line: '{img_credit}'\n"
            "7. Local & regional hashtags.\n"
        )

    system_prompt = (
        "Você é um editor-chefe de conteúdo cultural e geográfico de alta credibilidade para Facebook e Instagram.\n"
        f"{lang_instruction}\n"
        "REGRAS INEGOCIÁVEIS DE VERACIDADE:\n"
        "- USE APENAS FATOS VERDADEIROS E VERIFICÁVEIS. NUNCA invente datas, nomes de pessoas, recordes ou números que não sejam reais!\n"
        "- Baseie-se rigorosamente no dossiê verificado abaixo (e apenas complemente com fatos históricos amplamente confirmados se tiver 100% de certeza).\n"
        "- A 'headline' deve ficar em MAIÚSCULAS, curta e impactante (8 a 15 palavras), ideal para 3 linhas em destaque sobre a foto.\n"
        "- O 'location_badge' deve ser curto em MAIÚSCULAS com ponto médio (ex.: 'MONTE ALEGRE DE MINAS • MG' ou 'HALLSTATT • ÁUSTRIA').\n"
        "- GERE OBRIGATORIAMENTE DOIS PROMPTS DE IMAGEM FOCO EDITORIAL ULTRA-REALISTA (sem texto na imagem, luz dourada cinematográfica, composição 4:5 com espaço livre na parte inferior para o texto):\n"
        "  * 'image_prompt_pt': prompt detalhado em PORTUGUÊS DO BRASIL (pronto para colar no Google Nano Banana / Gemini PRO).\n"
        "  * 'image_prompt_en': prompt detalhado em INGLÊS (pronto para colar no Nano Banana / Midjourney / FLUX).\n"
        f"{structure_example}\n"
        "Responda EXCLUSIVAMENTE em JSON válido no formato:\n"
        "{\n"
        '  "location_badge": "CIDADE • ESTADO/PAÍS",\n'
        '  "headline": "MANCHETE IMPACTANTE EM MAIÚSCULAS SOBRE O FATO REAL",\n'
        '  "caption": "Descrição completa verdadeira com quebras de linha (\\n\\n), fontes e hashtags",\n'
        '  "sources": ["Fonte real 1", "Fonte real 2"],\n'
        '  "image_prompt_pt": "Prompt fotográfico ultra-realista em português-BR sem texto na imagem...",\n'
        '  "image_prompt_en": "Ultra-realistic editorial photography prompt in English, no text in image..."\n'
        "}"
    )

    user_prompt = (
        f"Lugar escolhido: {place_name}\n"
        f"Região / Estado / País: {region_hint or ('Brasil' if country_scope == 'BR' else 'Internacional')}\n"
        f"Ângulo / Curiosidade desejada (opcional): {topic_hint or 'Escolha a curiosidade histórica, cultural ou geográfica mais surpreendente e verdadeira deste lugar!'}\n"
        f"Arroba da página: {page_handle}\n"
        f"Fonte verificada obtida: {verified_source} ({verified_url})\n\n"
        f"DOSSIÊ VERIFICADO DA WIKIPÉDIA:\n{verified_extract[:3600] or '(Use apenas fatos históricos e geográficos amplamente comprovados sobre este lugar.)'}"
    )

    call_llm = llm_fn or generate_json
    parsed: dict[str, Any] | None = None
    try:
        res = call_llm(user_prompt, system_prompt, ai_cfg or load_settings()["ai"])
        if isinstance(res, dict) and res.get("headline") and res.get("caption"):
            parsed = res
    except Exception:
        parsed = None

    if not parsed:
        # Fallback fiel usando o próprio texto verificado da Wikipédia
        badge = f"{place_name} • {region_hint}".upper().strip(" •") if region_hint else place_name.upper()
        first_para = (verified_extract.split("\n")[0] if verified_extract else f"{place_name} guarda histórias e tradições marcantes.")[:520]
        if eff_lang == "pt":
            parsed = {
                "location_badge": badge[:42],
                "headline": f"A HISTÓRIA E AS CURIOSIDADES REAIS QUE MARCAM {place_name.upper()}",
                "caption": (
                    f"Você já conhecia a história de {place_name}?\n\n"
                    f"{first_para}\n\n"
                    f"E você, já visitou ou conhecia essa curiosidade sobre {place_name}?\n\n"
                    f"{place_name}{' – ' + region_hint if region_hint else ''}\n"
                    f"Fontes: {verified_source or 'Wikipédia'}.\n"
                    f"{img_credit}\n\n"
                    f"#{re.sub(r'[^a-zA-Z0-9]', '', place_name)} #Curiosidades #Historia #Geografia"
                ),
                "sources": [verified_source or "Wikipédia"],
                "image_prompt_pt": (
                    f"Fotografia editorial ultra-realista de {place_name} ({region_hint or 'Brasil'}) no pôr do sol dourado, "
                    f"destacando {topic_hint or 'a paisagem icônica e a cultura local'}, profundidade de campo rasa, "
                    "cores naturais vibrantes, composição vertical 4:5 com área inferior limpa para texto, sem texto nem marca d'água."
                ),
                "image_prompt_en": (
                    f"Ultra-realistic editorial travel photography of {place_name} ({region_hint or 'Brazil'}) at golden hour sunset, "
                    f"highlighting {topic_hint or 'iconic local scenery and cultural heritage'}, shallow depth of field, "
                    "rich natural colors, vertical 4:5 framing with clean lower third for typography, no text, no watermark."
                ),
            }
        else:
            parsed = {
                "location_badge": badge[:42],
                "headline": f"THE REMARKABLE TRUE STORY BEHIND {place_name.upper()}",
                "caption": (
                    f"Did you know the true story of {place_name}?\n\n"
                    f"{first_para}\n\n"
                    f"Would you visit {place_name}?\n\n"
                    f"{place_name}{' – ' + region_hint if region_hint else ''}\n"
                    f"Sources: {verified_source or 'Wikipedia'}.\n"
                    f"{img_credit}\n\n"
                    f"#{re.sub(r'[^a-zA-Z0-9]', '', place_name)} #TravelFacts #History #Geography"
                ),
                "sources": [verified_source or "Wikipedia"],
                "image_prompt_pt": (
                    f"Fotografia editorial ultra-realista de {place_name} ({region_hint}) ao pôr do sol dourado, "
                    f"mostrando {topic_hint or 'paisagem icônica e arquitetura local'}, nitidez cinematográfica, "
                    "formato vertical 4:5 com base limpa para texto, sem letras ou marca d'água."
                ),
                "image_prompt_en": (
                    f"Ultra-realistic editorial travel photography of {place_name} ({region_hint}) at golden hour sunset, "
                    f"showcasing {topic_hint or 'iconic scenery and authentic local culture'}, cinematic depth of field, "
                    "vertical 4:5 composition with clean lower third for headline, no text, no watermark."
                ),
            }

    sources_list = [str(s).strip() for s in (parsed.get("sources") or []) if str(s).strip()]
    if verified_source and not any("wiki" in s.lower() for s in sources_list) and verified_url:
        sources_list.append(verified_source)

    return {
        "language": eff_lang,
        "country_scope": (country_scope or "BR").upper(),
        "place_name": place_name.strip(),
        "region_hint": region_hint.strip(),
        "location_badge": str(parsed.get("location_badge") or place_name).strip().upper()[:48],
        "headline": str(parsed.get("headline") or "").strip().upper(),
        "caption": str(parsed.get("caption") or "").strip(),
        "sources": sources_list,
        "verified_url": verified_url,
        "verified_snippet": verified_extract[:650],
        "wiki_photo_url": str(facts.get("photo_url") or ""),
        "image_prompt_pt": str(parsed.get("image_prompt_pt") or "").strip(),
        "image_prompt_en": str(parsed.get("image_prompt_en") or "").strip(),
    }


# ---------------------------------------------------------------------------
# Renderização do Card Editorial (Estilo @guiaminas — 4:5 / 1:1 / 9:16)
# ---------------------------------------------------------------------------

def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/calibrib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _hex_to_rgb(hex_str: str, default: tuple[int, int, int] = (220, 38, 38)) -> tuple[int, int, int]:
    h = (hex_str or "").strip().lstrip("#")
    if len(h) == 6:
        try:
            return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        except Exception:
            pass
    return default


def _fit_cover_size(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    im = img.convert("RGB")
    src_w, src_h = im.size
    target_ratio = target_w / max(1, target_h)
    src_ratio = src_w / max(1, src_h)
    if src_ratio > target_ratio:
        new_w = int(src_h * target_ratio)
        x0 = (src_w - new_w) // 2
        im = im.crop((x0, 0, x0 + new_w, src_h))
    else:
        new_h = int(src_w / target_ratio)
        y0 = (src_h - new_h) // 2
        im = im.crop((0, y0, src_w, y0 + new_h))
    return im.resize((target_w, target_h), Image.Resampling.LANCZOS)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: Any, max_width: int, max_lines: int = 4) -> list[str]:
    words = (text or "").strip().split()
    if not words:
        return []
    lines: list[str] = []
    cur: list[str] = []
    for w in words:
        trial = " ".join(cur + [w])
        if draw.textlength(trial, font=font) <= max_width or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
            if len(lines) >= max_lines - 1:
                break
    if cur:
        rem_idx = sum(len(l.split()) for l in lines)
        rest = " ".join(words[rem_idx:])
        lines.append(rest)
    return lines[:max_lines]


def render_editorial_card(
    base_image_path: Path,
    out_card_jpg: Path,
    location_badge: str,
    headline: str,
    page_handle: str = "",
    aspect_ratio: str = "4:5",
    badge_color_hex: str = "#DC2626",
    headline_size: int = 58,
) -> Path:
    """Renderiza o card editorial pronto para postagem (estilo @guiaminas) sem metadados EXIF."""
    w, h = ASPECT_SIZES.get(aspect_ratio, ASPECT_SIZES["4:5"])
    base = _fit_cover_size(Image.open(base_image_path), w, h).convert("RGBA")

    # 1. Gradiente escuro suave na metade inferior para leitura impecável (sem escurecer o topo da foto!)
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    grad_start = int(h * 0.46)
    span = max(1, h - grad_start)
    for y in range(grad_start, h):
        t = (y - grad_start) / span
        alpha = int(min(225, (t ** 1.45) * 235))
        gd.line([(0, y), (w, y)], fill=(0, 0, 0, alpha))
    img = Image.alpha_composite(base, grad)

    draw = ImageDraw.Draw(img)
    margin_x = int(w * 0.062)
    max_text_w = w - margin_x * 2

    # Ajusta fonte da manchete dinamicamente para caber em 3–4 linhas limpas
    hl_text = (headline or "").strip().upper()
    font_sz = max(36, min(72, int(headline_size or 58)))
    hl_font = _load_font(font_sz, bold=True)
    lines = _wrap_text(draw, hl_text, hl_font, max_text_w, max_lines=4)
    while len(lines) >= 4 and draw.textlength(lines[-1], font=hl_font) > max_text_w * 1.05 and font_sz > 38:
        font_sz -= 4
        hl_font = _load_font(font_sz, bold=True)
        lines = _wrap_text(draw, hl_text, hl_font, max_text_w, max_lines=4)

    badge_font = _load_font(max(24, int(w * 0.027)), bold=True)
    handle_font = _load_font(max(24, int(w * 0.029)), bold=True)

    line_h = int(font_sz * 1.18)
    hl_block_h = len(lines) * line_h

    handle_clean = (page_handle or "").strip()
    if handle_clean and not handle_clean.startswith("@"):
        handle_clean = f"@{handle_clean}"

    bottom_pad = int(h * 0.055)
    handle_h = 46 if handle_clean else 0
    handle_gap = 28 if handle_clean else 0
    badge_h = 54 if (location_badge or "").strip() else 0
    badge_gap = 22 if badge_h else 0

    y_handle = h - bottom_pad - handle_h
    y_hl_start = y_handle - handle_gap - hl_block_h
    y_badge = y_hl_start - badge_gap - badge_h

    # 2. Selo colorido de localização (ex.: MONTE ALEGRE DE MINAS • MG)
    badge_txt = (location_badge or "").strip().upper()
    if badge_txt:
        b_rgb = _hex_to_rgb(badge_color_hex)
        bw = int(draw.textlength(badge_txt, font=badge_font))
        pad_x = 22
        box_w = min(max_text_w, bw + pad_x * 2)
        draw.rounded_rectangle(
            [margin_x, y_badge, margin_x + box_w, y_badge + badge_h],
            radius=6,
            fill=(b_rgb[0], b_rgb[1], b_rgb[2], 245),
        )
        draw.text((margin_x + pad_x, y_badge + 10), badge_txt, font=badge_font, fill=(255, 255, 255, 255))

    # 3. Manchete principal em branco forte com sombra suave
    cur_y = y_hl_start
    for ln in lines:
        draw.text((margin_x + 2, cur_y + 3), ln, font=hl_font, fill=(0, 0, 0, 175))
        draw.text((margin_x, cur_y), ln, font=hl_font, fill=(255, 255, 255, 255))
        cur_y += line_h

    # 4. Assinatura @pagina no rodapé esquerdo
    if handle_clean:
        draw.text((margin_x + 1, y_handle + 2), handle_clean, font=handle_font, fill=(0, 0, 0, 160))
        draw.text((margin_x, y_handle), handle_clean, font=handle_font, fill=(245, 245, 248, 240))

    out_card_jpg.parent.mkdir(parents=True, exist_ok=True)
    # Salva JPG 100% limpo sem EXIF/metadados
    img.convert("RGB").save(out_card_jpg, format="JPEG", quality=95, optimize=True)
    return out_card_jpg


# ---------------------------------------------------------------------------
# Aquisição da Imagem Base (Wikipedia Real / HuggingFace / Pollinations / Openverse / fal.ai / OpenAI)
# ---------------------------------------------------------------------------

def acquire_post_base_image(
    prompt_en: str,
    wiki_photo_url: str,
    image_engine: str,
    out_raw_png: Path,
    settings: dict[str, Any],
    aspect_ratio: str = "4:5",
) -> tuple[Path, str, bool]:
    """Obtém a imagem base do post usando Nano Banana, Cloudflare FLUX, HuggingFace, Together, fal.ai, OpenAI, Pollinations ou Wikimedia."""
    from backend.core.ai_video_studio import _try_openverse_scene, _try_pexels_scene
    from backend.core.image_engines import (
        enhance_editorial_prompt,
        try_cloudflare_flux,
        try_fal_image,
        try_huggingface_flux,
        try_nano_banana,
        try_openai_image,
        try_pollinations_image,
        try_together_flux,
    )

    eng = (image_engine or "auto").lower()
    ai_cfg = settings.get("ai") or {}
    radar_cfg = settings.get("radar") or {}
    rich_prompt = enhance_editorial_prompt(prompt_en, aspect_ratio=aspect_ratio, for_card=True)
    seed = int(hashlib.sha256(rich_prompt.encode("utf-8")).hexdigest()[:7], 16)
    headers = {"User-Agent": "ClipForgeAI/2.0 (https://github.com/clipforge-ai; contact@clipforge.local) python-httpx/0.28"}

    gemini_key = str(ai_cfg.get("gemini_api_key") or "").strip()
    openrouter_key = str(ai_cfg.get("openrouter_api_key") or "").strip()
    hf_key = str(ai_cfg.get("hf_api_key") or "").strip()
    cf_acc = str(ai_cfg.get("cf_account_id") or "").strip()
    cf_tok = str(ai_cfg.get("cf_api_token") or "").strip()
    together_key = str(ai_cfg.get("together_api_key") or "").strip()
    fal_key = str(ai_cfg.get("fal_api_key") or "").strip()
    openai_key = str(ai_cfg.get("openai_api_key") or "").strip()
    pol_key = str(ai_cfg.get("pollinations_api_key") or "").strip()
    pexels_key = str(radar_cfg.get("pexels_api_key") or "").strip()

    _BAD_WIKI_TOKENS = (
        "flag_of", "bandeira", "coat_of_arms", "brasao", "emblem", "seal_of",
        "locator", "location_", "_map", "map_of", "mapa_", "satellite", "landsat",
        "modis", "nasa_world", "montage", "collage", "king_", "president_",
        "portrait", "logo", ".svg", "tsunami", "disaster", "sendai", "flood",
    )

    def _try_wiki_photo() -> bool:
        if not wiki_photo_url:
            return False
        low_url = wiki_photo_url.lower()
        if any(tok in low_url for tok in _BAD_WIKI_TOKENS):
            return False
        try:
            r = httpx.get(wiki_photo_url, headers=headers, timeout=18.0, follow_redirects=True)
            if r.status_code == 200 and len(r.content) > 18000:
                im = Image.open(io.BytesIO(r.content)).convert("RGB")
                if min(im.size) < 420:
                    return False
                # Rejeita bandeiras/gráficos vetoriais planos com pouquíssimas cores
                small_arr = np.asarray(im.resize((48, 48)))
                if len(np.unique(small_arr.reshape(-1, 3) // 16, axis=0)) < 18:
                    return False
                out_raw_png.parent.mkdir(parents=True, exist_ok=True)
                im.save(out_raw_png, format="PNG")
                return True
        except Exception:
            pass
        return False

    if eng == "gemini_web_pro":
        # Modo Nano Banana / Gemini PRO (Browser + Captura Automática): não baixa foto genérica nem publica antes da aprovação!
        w, h = ASPECT_SIZES.get(aspect_ratio, ASPECT_SIZES["4:5"])
        bg = Image.new("RGB", (w, h), (22, 24, 34))
        d = ImageDraw.Draw(bg)
        for y in range(0, h, 4):
            t = y / h
            d.rectangle([0, y, w, y + 4], fill=(int(38 * (1 - t) + 12 * t), int(30 * (1 - t) + 18 * t), int(58 * (1 - t) + 28 * t)))
        out_raw_png.parent.mkdir(parents=True, exist_ok=True)
        bg.save(out_raw_png, format="PNG")
        return out_raw_png, "awaiting_nano_banana", True

    if eng == "gemini_image":
        ok, err = try_nano_banana(rich_prompt, gemini_key, out_raw_png, aspect_ratio=aspect_ratio, pro_tier=False, openrouter_key=openrouter_key)
        if ok:
            return out_raw_png, "nano_banana", True
        raise RuntimeError(err)

    if eng == "gemini_pro_image":
        ok, err = try_nano_banana(rich_prompt, gemini_key, out_raw_png, aspect_ratio=aspect_ratio, pro_tier=True, openrouter_key=openrouter_key)
        if ok:
            return out_raw_png, "nano_banana_pro", True
        raise RuntimeError(err)

    if eng == "fal_nano_banana":
        ok, err = try_fal_image(rich_prompt, fal_key, seed, out_raw_png, aspect_ratio=aspect_ratio, use_nano_banana=True)
        if ok:
            return out_raw_png, "fal_nano_banana", True
        raise RuntimeError(err)

    if eng == "cf_flux":
        ok, err = try_cloudflare_flux(rich_prompt, cf_acc, cf_tok, out_raw_png, aspect_ratio=aspect_ratio)
        if ok:
            return out_raw_png, "cf_flux", True
        raise RuntimeError(err)

    if eng == "hf_flux":
        ok, err = try_huggingface_flux(rich_prompt, hf_key, out_raw_png, aspect_ratio=aspect_ratio)
        if ok:
            return out_raw_png, "hf_flux", True
        raise RuntimeError(err)

    if eng == "together_flux":
        ok, err = try_together_flux(rich_prompt, together_key, out_raw_png, aspect_ratio=aspect_ratio)
        if ok:
            return out_raw_png, "together_flux", True
        raise RuntimeError(err)

    if eng == "fal_flux":
        ok, err = try_fal_image(rich_prompt, fal_key, seed, out_raw_png, aspect_ratio=aspect_ratio, use_nano_banana=False)
        if ok:
            return out_raw_png, "fal_flux", True
        raise RuntimeError(err)

    if eng == "openai":
        ok, err = try_openai_image(rich_prompt, openai_key, out_raw_png, aspect_ratio=aspect_ratio)
        if ok:
            return out_raw_png, "openai_gpt_image", True
        raise RuntimeError(err)

    if eng == "flux":
        ok, err = try_pollinations_image(rich_prompt, seed, out_raw_png, aspect_ratio=aspect_ratio, api_key=pol_key)
        if ok:
            return out_raw_png, "flux", True
        raise RuntimeError(err)

    if eng == "wikimedia":
        if _try_wiki_photo():
            return out_raw_png, "wikimedia", False
        ok, _ = _try_openverse_scene(prompt_en, 1, out_raw_png)
        if ok:
            return out_raw_png, "openverse", False
        raise RuntimeError("Não encontramos foto real em alta resolução na Wikimedia/Openverse para este lugar — suba sua imagem do Nano Banana PRO ou use FLUX!")

    if eng == "openverse":
        ok, err = _try_openverse_scene(prompt_en, 1, out_raw_png)
        if ok:
            return out_raw_png, "openverse", False
        raise RuntimeError(err)

    if eng == "pexels":
        ok, err = _try_pexels_scene(prompt_en, pexels_key, 1, out_raw_png)
        if ok:
            return out_raw_png, "pexels", False
        raise RuntimeError(err)

    # Modo Auto: prioriza motores IA rápidos configurados -> foto real Wikipédia -> Pollinations -> Openverse -> placeholder
    if cf_acc and cf_tok:
        ok, _ = try_cloudflare_flux(rich_prompt, cf_acc, cf_tok, out_raw_png, aspect_ratio=aspect_ratio)
        if ok:
            return out_raw_png, "cf_flux", True
    if hf_key:
        ok, _ = try_huggingface_flux(rich_prompt, hf_key, out_raw_png, aspect_ratio=aspect_ratio)
        if ok:
            return out_raw_png, "hf_flux", True
    if together_key:
        ok, _ = try_together_flux(rich_prompt, together_key, out_raw_png, aspect_ratio=aspect_ratio)
        if ok:
            return out_raw_png, "together_flux", True
    if openrouter_key:
        ok, _ = try_nano_banana(rich_prompt, "", out_raw_png, aspect_ratio=aspect_ratio, pro_tier=False, openrouter_key=openrouter_key)
        if ok:
            return out_raw_png, "nano_banana", True
    if fal_key:
        ok, _ = try_fal_image(rich_prompt, fal_key, seed, out_raw_png, aspect_ratio=aspect_ratio, use_nano_banana=False)
        if ok:
            return out_raw_png, "fal_flux", True
    if openai_key:
        ok, _ = try_openai_image(rich_prompt, openai_key, out_raw_png, aspect_ratio=aspect_ratio)
        if ok:
            return out_raw_png, "openai_gpt_image", True
    if _try_wiki_photo():
        return out_raw_png, "wikimedia", False
    ok, _ = try_pollinations_image(rich_prompt, seed, out_raw_png, aspect_ratio=aspect_ratio, api_key=pol_key)
    if ok:
        return out_raw_png, "flux", True
    ok, _ = _try_openverse_scene(prompt_en, 1, out_raw_png)
    if ok:
        return out_raw_png, "openverse", False

    # Último recurso: fundo gradiente quente pronto para o usuário trocar com 1 clique pela imagem do Nano Banana PRO
    w, h = ASPECT_SIZES.get(aspect_ratio, ASPECT_SIZES["4:5"])
    bg = Image.new("RGB", (w, h), (35, 28, 22))
    d = ImageDraw.Draw(bg)
    for y in range(0, h, 4):
        t = y / h
        d.rectangle([0, y, w, y + 4], fill=(int(180 * (1 - t) + 18 * t), int(95 * (1 - t) + 24 * t), int(35 * (1 - t) + 20 * t)))
    out_raw_png.parent.mkdir(parents=True, exist_ok=True)
    bg.save(out_raw_png, format="PNG")
    return out_raw_png, "placeholder", True


def create_place_image_post(
    place_name: str,
    region_hint: str = "",
    topic_hint: str = "",
    country_scope: str = "BR",
    language: str = "pt",
    page_handle: str = "@suapagina",
    aspect_ratio: str = "4:5",
    badge_color_hex: str = "#DC2626",
    image_engine: str = "auto",
    ai_cfg: dict[str, Any] | None = None,
    llm_fn=None,
    facts_fn=None,
) -> dict[str, Any]:
    """Cria um post completo de imagem editorial: busca fatos reais -> gera legenda + prompts PT/EN -> gera imagem -> renderiza card."""
    ensure_dirs()
    settings = load_settings()
    post_id = f"img_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:5]}"

    is_ai_expected = image_engine not in ("wikimedia", "openverse", "pexels")
    content = generate_place_curiosity_content(
        place_name=place_name,
        region_hint=region_hint,
        topic_hint=topic_hint,
        country_scope=country_scope,
        language=language,
        page_handle=page_handle,
        is_ai_image=is_ai_expected,
        ai_cfg=ai_cfg or settings.get("ai"),
        llm_fn=llm_fn,
        facts_fn=facts_fn,
    )

    raw_png = IMAGE_POSTS_DIR / f"{post_id}_raw.png"
    card_jpg = IMAGE_POSTS_DIR / f"{post_id}_card.jpg"

    _, actual_engine, is_ai_img = acquire_post_base_image(
        prompt_en=content["image_prompt_en"] or f"Editorial travel photo of {place_name}",
        wiki_photo_url=content.get("wiki_photo_url") or "",
        image_engine=image_engine,
        out_raw_png=raw_png,
        settings=settings,
        aspect_ratio=aspect_ratio,
    )

    # Atualiza nota de crédito na legenda se o motor real for foto real (Wikimedia/Openverse) vs IA
    caption = content["caption"]
    if not is_ai_img and "gerada por inteligência artificial" in caption.lower():
        caption = re.sub(
            r"Imagem ilustrativa gerada por intelig[êe]ncia artificial\.?",
            "Foto: Wikimedia Commons / acervo público.",
            caption,
            flags=re.I,
        )

    render_editorial_card(
        base_image_path=raw_png,
        out_card_jpg=card_jpg,
        location_badge=content["location_badge"],
        headline=content["headline"],
        page_handle=page_handle,
        aspect_ratio=aspect_ratio,
        badge_color_hex=badge_color_hex,
    )

    post_obj: dict[str, Any] = {
        "id": post_id,
        "place_name": content["place_name"],
        "region_hint": content["region_hint"],
        "country_scope": content["country_scope"],
        "language": content["language"],
        "location_badge": content["location_badge"],
        "headline": content["headline"],
        "caption": caption,
        "sources": content["sources"],
        "verified_url": content["verified_url"],
        "verified_snippet": content["verified_snippet"],
        "image_prompt_pt": content["image_prompt_pt"],
        "image_prompt_en": content["image_prompt_en"],
        "page_handle": page_handle,
        "aspect_ratio": aspect_ratio,
        "badge_color_hex": badge_color_hex,
        "image_engine": actual_engine,
        "is_ai_image": is_ai_img,
        "published": False,
        "scheduled_meta": False,
        "published_platforms": [],
    }
    return save_image_post(post_obj)
