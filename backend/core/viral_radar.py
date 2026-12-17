"""Motor de descoberta multi-plataforma de vídeos virais por nicho:
- YouTube Shorts nativo (#hashtag/shorts em paralelo + busca <4m)
- Dailymotion PT-BR (API pública oficial)
- Perfis & Canais Monitorados (TikTok @perfis, YouTube @canais/shorts, páginas públicas com proteção de cooldown)
"""
from __future__ import annotations

import json
import math
import random
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import quote_plus

import httpx

from backend.core.config import CACHE_DIR, load_settings, update_section
from backend.core.llm_providers import generate_json

NICHES: dict[str, dict[str, Any]] = {
    "viagens": {
        "label": "Viagens & Paisagens Paradisíacas",
        "hashtags": ["paisagensparadisiacas", "lugaresincriveis", "praiasparadisiacas", "paraiso", "viagens", "naturezaperfeita"],
        "hashtags_by_lang": {
            "pt": [
                "paisagensparadisiacas",
                "lugaresparadisiacos",
                "praiasparadisiacas",
                "lugaresincriveis",
                "paraisosdobrasil",
                "maldivas",
                "fernandodenoronha",
                "lencoismaranhenses",
                "naturezasurreal",
                "cachoeiras",
                "destinosdossonhos",
                "viagensincriveis",
            ],
            "en": [
                "paradiselandscape",
                "tropicalparadise",
                "beautifuldestinations",
                "dreamdestinations",
                "maldives",
                "borabora",
                "crystalclearwater",
                "hiddenparadise",
                "earthpix",
                "swissalps",
                "natureparadise",
                "aerialparadise",
            ],
            "es": [
                "paisajesparadisiacos",
                "lugaresparadisiacos",
                "playasparadisiacas",
                "destinosdesueno",
                "paraiso",
                "naturalezaincreible",
                "maldivas",
                "aguascalidas",
                "viajesincreibles",
            ],
        },
        "dm_queries": {
            "pt": [
                "paisagens paradisíacas 4k drone",
                "praias paradisíacas águas cristalinas",
                "lugares paradisíacos mais bonitos do mundo",
                "Maldivas Bora Bora paraíso drone",
                "Fernando de Noronha Lençóis Maranhenses drone",
                "cachoeiras montanhas natureza surreal 4k",
            ],
            "en": [
                "tropical paradise beach aerial 4k",
                "maldives turquoise water drone paradise",
                "most beautiful paradise landscapes earth 4k",
                "bora bora crystal clear lagoon drone",
                "swiss alps emerald lake aerial scenery",
                "hidden tropical waterfall paradise 4k",
            ],
            "es": [
                "paisajes paradisíacos 4k drone",
                "playas paradisíacas aguas cristalinas",
                "lugares más hermosos del mundo paraíso",
                "Maldivas Bora Bora paraíso aéreo",
            ],
        },
    },
    "memes": {
        "label": "Memes / Humor",
        "hashtags": ["memesbr", "humorbr", "memesbrasil", "comediabr", "zueira", "engracado"],
        "hashtags_by_lang": {
            "pt": ["memesbr", "humorbr", "memesbrasil", "comediabr", "zueira", "engracado", "standupbr", "pegadinha", "videosengracados", "rindomuito"],
            "en": ["funnyshorts", "memesdaily", "relatablememes", "comedyshorts", "trynottolaugh", "dankmemes", "prankshorts", "funnymoments", "laughoutloud"],
            "es": ["memesespañol", "humorespañol", "risas", "comedia", "chistes", "bromas", "videosgraciosos", "humorlatino", "memeslatinos"],
        },
        "dm_queries": {
            "pt": ["memes engraçados", "vídeos engraçados brasil", "pegadinha humor", "comédia curta", "zueira"],
            "en": ["funny memes", "try not to laugh", "comedy skits", "funny moments", "hilarious fails"],
            "es": ["memes graciosos", "videos de risa", "bromas divertidas", "comedia corta", "humor latino"],
        },
    },
    "receitas": {
        "label": "Receitas / Culinária",
        "hashtags": ["receitas", "receitasfaceis", "culinaria", "sobremesa", "airfryer", "receitarapida"],
        "hashtags_by_lang": {
            "pt": ["receitas", "receitasfaceis", "culinaria", "receitarapida", "sobremesa", "airfryer", "docefacil", "almocorapido", "lanchedatarde", "receitafit", "bolocaseiro", "gastronomia"],
            "en": ["easyrecipes", "quickrecipes", "foodshorts", "airfryerrecipes", "dessertrecipe", "cookinghacks", "5minuterecipes", "healthyrecipes", "streetfood", "breakfastideas"],
            "es": ["recetasfaciles", "cocina", "recetasrapidas", "postresfaciles", "freidoradeaire", "comidacasera", "recetassaludables", "cocinarapida", "cenasrapidas"],
        },
        "dm_queries": {
            "pt": ["receita fácil", "sobremesa rápida", "bolo caseiro receita", "lanche rápido", "receita airfryer", "jantar simples"],
            "en": ["easy recipe", "quick dessert", "air fryer recipe", "cooking hack", "5 minute meal"],
            "es": ["receta fácil", "postre rápido", "receta casera", "cena rápida", "cocina fácil"],
        },
    },
    "tecnologia": {
        "label": "Tecnologia & IA",
        "hashtags": ["tecnologia", "inteligenciaartificial", "dicasdecelular", "truques", "pcgamer"],
        "hashtags_by_lang": {
            "pt": ["tecnologia", "inteligenciaartificial", "dicasdecelular", "truquesandroid", "dicasiphone", "ferramentasia", "gadgets", "setupgamer", "programacao", "inovacao"],
            "en": ["techshorts", "aitools", "techfacts", "iphonetips", "androidtips", "coolgadgets", "futuretech", "codinglife", "techhacks"],
            "es": ["tecnologia", "inteligenciaartificial", "trucoscelular", "herramientasIA", "gadgets", "trucosiphone", "androidtrucos", "techshorts"],
        },
        "dm_queries": {
            "pt": ["tecnologia celular", "inteligência artificial dicas", "truques smartphone", "gadgets incríveis", "novidades tech"],
            "en": ["tech ai tips", "cool gadgets", "smartphone tricks", "future technology", "ai tools"],
            "es": ["tecnología inteligencia artificial", "trucos celular", "gadgets increíbles", "apps útiles"],
        },
    },
    "motivacional": {
        "label": "Motivacional / Mindset",
        "hashtags": ["motivacao", "sucesso", "reflexao", "disciplina", "estoicismo"],
        "hashtags_by_lang": {
            "pt": ["motivacao", "sucesso", "reflexao", "disciplina", "estoicismo", "mentalidade", "foco", "desenvolvimentopessoal", "superacao", "prosperidade"],
            "en": ["motivation", "mindset", "discipline", "stoicism", "selfimprovement", "successmindset", "dailyquotes", "grindset", "lifeadvice"],
            "es": ["motivacion", "exito", "mentalidad", "disciplina", "estoicismo", "reflexiones", "superacion", "crecimientopersonal"],
        },
        "dm_queries": {
            "pt": ["motivação sucesso", "disciplina foco", "reflexão vida", "estoicismo mindset", "superação"],
            "en": ["motivation mindset", "stoic advice", "discipline success", "self improvement", "life lesson"],
            "es": ["motivación éxito", "disciplina mentalidad", "reflexión de vida", "estoicismo"],
        },
    },
    "anime": {
        "label": "Anime / Edits",
        "hashtags": ["animebr", "animeedit", "animes", "otakubr", "amv"],
        "hashtags_by_lang": {
            "pt": ["animebr", "animesbrasil", "otakubr", "animeedit", "narutobr", "onepiecebr", "jujutsukaisen", "dragonballbr", "manga", "cenasdeanime"],
            "en": ["animeedit", "animeshorts", "anime", "amvedit", "sololeveling", "jujutsukaisen", "onepiece", "demonslayer", "animemoments"],
            "es": ["animeespañol", "animes", "animeedit", "otakulatino", "escenasdeanime", "dragonball", "onepiecelatino", "amvanime"],
        },
        "dm_queries": {
            "pt": ["anime brasil", "edit anime", "cenas épicas anime", "curiosidades anime", "otaku"],
            "en": ["anime edit", "epic anime fight", "anime moments", "top anime scenes"],
            "es": ["anime español", "escenas épicas anime", "edit anime", "curiosidades anime"],
        },
    },
    "religiao": {
        "label": "Religião / Fé",
        "hashtags": ["fe", "deus", "oracao", "versiculo", "evangelho"],
        "hashtags_by_lang": {
            "pt": ["fe", "deus", "oracao", "versiculo", "palavradedeus", "biblia", "reflexaocrista", "bomdiacomdeus", "salmos", "milagre"],
            "en": ["faith", "bibleverse", "christianmotivation", "prayer", "godisgood", "scripture", "jesus", "dailydevotional", "gospel"],
            "es": ["fe", "dios", "oracion", "biblia", "versiculos", "reflexioncristiana", "salmos", "bendiciones"],
        },
        "dm_queries": {
            "pt": ["fé oração", "mensagem de Deus", "salmo do dia", "reflexão bíblica", "palavra de fé"],
            "en": ["faith bible", "daily prayer", "christian message", "scripture reflection"],
            "es": ["fe oración", "mensaje de Dios", "reflexión bíblica", "salmos"],
        },
    },
    "filmes": {
        "label": "Filmes / Cinema",
        "hashtags": ["filmes", "cinema", "cenasdefilmes", "dicasdefilmes", "resumodefilmes"],
        "hashtags_by_lang": {
            "pt": ["filmes", "cinema", "cenasdefilmes", "dicasdefilmes", "resumodefilmes", "curiosidadesdecinema", "filmesnetflix", "filmesdeacao", "filmesdeterror", "cortesdefilmes"],
            "en": ["moviescenes", "moviefacts", "cinema", "movierecap", "filmclips", "bestmovies", "horrormovies", "actionmovies", "hollywood"],
            "es": ["peliculas", "cine", "escenasdepeliculas", "resumendepeliculas", "datosdecine", "peliculasnetflix", "recomendacionesdecine"],
        },
        "dm_queries": {
            "pt": ["filmes cinema", "curiosidades filmes", "melhores cenas cinema", "dicas de filmes", "trailers filmes"],
            "en": ["movie scenes", "film facts", "movie clips", "cinema trivia", "best movie moments"],
            "es": ["películas cine", "escenas de películas", "curiosidades cine", "recomendaciones películas"],
        },
    },
    "series": {
        "label": "Séries / Cortes",
        "hashtags": ["series", "netflixbrasil", "dorama", "cortesdeseries"],
        "hashtags_by_lang": {
            "pt": ["series", "netflixbrasil", "dorama", "cortesdeseries", "dicasdeseries", "kdrama", "seriesnetflix", "hbomax", "primevideo", "cenasdeseries"],
            "en": ["tvshows", "netflixseries", "seriesclips", "kdrama", "tvscenes", "bingewatch", "bestseries", "showrecap"],
            "es": ["seriesnetflix", "series", "doramas", "escenasdeseries", "kdramas", "recomendacionesdeseries", "cortesdeseries"],
        },
        "dm_queries": {
            "pt": ["séries", "dicas de séries", "dorama cenas", "melhores séries", "cortes séries"],
            "en": ["tv series", "netflix clips", "kdrama scenes", "best tv moments"],
            "es": ["series", "mejores series", "doramas escenas", "series netflix"],
        },
    },
    "curiosidades": {
        "label": "Curiosidades / Mistérios",
        "hashtags": ["curiosidades", "vocesabia", "fatos", "misterios", "ciencia"],
        "hashtags_by_lang": {
            "pt": ["curiosidades", "vocesabia", "fatos", "misterios", "ciencia", "historia", "fatosdesconhecidos", "espaco", "natureza", "psicologia"],
            "en": ["didyouknow", "funfacts", "mindblowingfacts", "sciencefacts", "historyfacts", "mysteries", "psychologyfacts", "spacefacts", "interesting"],
            "es": ["curiosidades", "sabiasque", "datoscuriosos", "misterios", "ciencia", "historia", "psicologia", "datossorprendentes"],
        },
        "dm_queries": {
            "pt": ["curiosidades", "mistérios do mundo", "fatos incríveis", "ciência curiosa", "história fatos"],
            "en": ["amazing facts", "world mysteries", "science facts", "psychology trivia", "history facts"],
            "es": ["curiosidades", "datos sorprendentes", "misterios del mundo", "ciencia curiosa"],
        },
    },
    "gaming": {
        "label": "Gaming / Clips",
        "hashtags": ["gamingbr", "jogos", "clipsbr", "freefire", "minecraft"],
        "hashtags_by_lang": {
            "pt": ["gamingbr", "jogos", "clipsbr", "freefire", "minecraftbr", "gtarp", "valorantbr", "fortnitebr", "gamerbr", "jogadas"],
            "en": ["gamingclips", "gamingshorts", "epicgaming", "minecraftshorts", "valorantclips", "fortniteclips", "gtaclips", "proplays"],
            "es": ["gamingespañol", "videojuegos", "clipsgaming", "minecraft", "freefirelatam", "fortnite", "jugadasepicas"],
        },
        "dm_queries": {
            "pt": ["jogos gameplay", "melhores jogadas games", "clips gamer brasil", "minecraft dicas", "gta rp"],
            "en": ["gaming clips", "epic gameplay", "pro gaming moments", "minecraft tricks", "fps highlights"],
            "es": ["videojuegos gameplay", "mejores jugadas", "clips gaming", "trucos videojuegos"],
        },
    },
    "nostalgia": {
        "label": "Retrô / Nostalgia 80/90/2000",
        "hashtags": ["nostalgia", "anos90", "anos80", "anos2000", "infancia90"],
        "hashtags_by_lang": {
            "pt": ["nostalgia", "anos90", "anos80", "anos2000", "infancia90", "velhostempos", "tuneldotempo", "nostalgiabr", "retro90s", "saudade"],
            "en": ["90snostalgia", "80snostalgia", "2000snostalgia", "retroaesthetic", "90skids", "vhsaesthetic", "childhoodmemories", "throwback90s", "y2knostalgia"],
            "es": ["nostalgia90s", "años90", "años80", "años2000", "infancia90", "recuerdos90s", "retro", "tiempospasados"],
        },
        "dm_queries": {
            "pt": ["nostalgia anos 90", "comerciais antigos anos 80 90", "infância anos 90 2000", "brinquedos antigos anos 90", "túnel do tempo brasil"],
            "en": ["90s nostalgia", "80s retro memories", "2000s childhood nostalgia", "vhs retro commercials", "90s kids memories"],
            "es": ["nostalgia años 90", "recuerdos años 80 90", "infancia años 2000", "comerciales antiguos 90s"],
        },
    },
}


def _niche_hashtags(niche_info: dict[str, Any], language: str) -> list[str]:
    by_lang = niche_info.get("hashtags_by_lang") or {}
    lang = (language or "pt").lower()
    if lang == "all":
        merged = []
        for k in ("pt", "en", "es"):
            merged.extend((by_lang.get(k) or [])[:1])
        return merged or niche_info["hashtags"]
    return by_lang.get(lang) or niche_info["hashtags"]


def _title_matches_language(title: str, language: str) -> bool:
    """Filtro suave de idioma para rejeitar scripts não-latinos (ex.: tailandês/árabe/cirílico) quando buscando PT/EN/ES."""
    if not title or language == "all":
        return True
    # Rejeita títulos com caracteres não-latinos dominantes (ex.: tailandês, hindi, cirílico, árabe)
    non_latin = sum(1 for ch in title if ord(ch) > 0x024F and not (0x2000 <= ord(ch) <= 0x1FFFF))
    if non_latin >= 3:
        return False
    return True


def _slugify_hashtag(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", (text or "").strip().lower())
    ascii_only = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", ascii_only)


def compute_viral_score(views: int, duration: float | None, is_short_feed: bool = False) -> int:
    """Pontuação 0..99 combinando alcance (views) e formato curto ideal."""
    v = max(0, int(views or 0))
    view_pts = min(74.0, math.log10(v + 10) * 11.2) if v > 0 else 28.0
    if is_short_feed and not duration:
        dur_pts = 24.0
    else:
        dur = float(duration or 0.0)
        if 8.0 <= dur <= 75.0:
            dur_pts = 25.0
        elif 5.0 <= dur <= 120.0:
            dur_pts = 17.0
        elif dur > 0:
            dur_pts = 9.0
        else:
            dur_pts = 14.0
    return max(10, min(99, int(round(view_pts + dur_pts))))


def _fetch_yt_playlist_flat(url: str, limit: int, is_short_feed: bool = True) -> list[dict[str, Any]]:
    import yt_dlp

    opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
        "playlistend": limit,
    }
    out: list[dict[str, Any]] = []
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
            entries = (info or {}).get("entries") or []
    except Exception:
        return []

    for e in entries:
        if not e or not e.get("id"):
            continue
        vid_id = str(e["id"])
        raw_url = e.get("url") or f"https://www.youtube.com/shorts/{vid_id}"
        if not str(raw_url).startswith("http"):
            raw_url = (
                f"https://www.youtube.com/shorts/{vid_id}"
                if is_short_feed
                else f"https://www.youtube.com/watch?v={vid_id}"
            )
        dur = e.get("duration")
        views = int(e.get("view_count") or 0)
        thumbs = e.get("thumbnails") or []
        thumb = thumbs[-1].get("url") if thumbs else f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg"
        title = str(e.get("title") or "").strip() or f"Short Viral #{vid_id[:6]}"
        out.append(
            {
                "id": f"yt_{vid_id}",
                "platform": "youtube",
                "title": title,
                "url": raw_url,
                "channel": str(e.get("channel") or e.get("uploader") or "YouTube Shorts"),
                "duration": int(dur) if dur else None,
                "views": views,
                "thumbnail": thumb,
                "viral_score": compute_viral_score(views, dur, is_short_feed=is_short_feed),
            }
        )
    return out


def search_youtube_shorts(
    niche: str,
    query: str = "",
    limit: int = 40,
    max_duration: int = 90,
    language: str = "pt",
    period: str = "week",
    page: int = 1,
) -> list[dict[str, Any]]:
    """Busca em paralelo em múltiplos feeds nativos de YouTube Shorts (#hashtag/shorts) + busca curta
    com rotação real de sub-hashtags e filtro de período para variar os vídeos a cada busca."""
    niche_info = NICHES.get(niche, NICHES["memes"])
    lang_tags = list(_niche_hashtags(niche_info, language))
    dm_map = niche_info.get("dm_queries") or {}
    lang_key = (language or "pt").lower()
    lang_queries = list(dm_map.get(lang_key) or dm_map.get("pt") or [niche])

    # Rotaciona o subconjunto de hashtags conforme a página/rodada (+ embaralhamento leve)
    rot_offset = ((max(1, int(page)) - 1) * 3) % max(1, len(lang_tags))
    rotated_tags = lang_tags[rot_offset:] + lang_tags[:rot_offset]
    chosen_tags = rotated_tags[:3]
    if len(rotated_tags) > 3:
        chosen_tags.append(random.choice(rotated_tags[3:]))

    # Filtros YouTube de busca curta (<4 min) combinados com período (dia/semana/mês)
    yt_sp_by_period = {
        "day": "EgQIAhAB",      # Hoje + vídeo curto
        "week": "EgQIAxAB",     # Esta semana + vídeo curto
        "month": "EgQIBBAB",    # Este mês + vídeo curto
        "trending": "EgIYAQ%253D%253D",  # Curto (<4min) relevância/alta
    }
    sp_code = yt_sp_by_period.get(period, "EgQIAxAB")
    if page % 2 == 0:
        sp_code = "EgIYAQ%253D%253D"

    tasks: list[tuple[str, int, bool]] = []
    custom = (query or "").strip()
    if custom:
        slug = _slugify_hashtag(custom.replace("shorts", ""))
        if slug:
            tasks.append((f"https://www.youtube.com/hashtag/{slug}/shorts", max(28, limit), True))
        q_enc = quote_plus(f"{custom} shorts")
        tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&sp={sp_code}", 28, False))
        # Segunda variação da busca com um sub-termo do nicho
        q_var = quote_plus(f"{custom} {chosen_tags[0]}")
        tasks.append((f"https://www.youtube.com/results?search_query={q_var}&sp=EgIYAQ%253D%253D", 22, False))
    else:
        per_tag = max(16, math.ceil(limit / 3) + 6)
        for tag in chosen_tags[:3]:
            tasks.append((f"https://www.youtube.com/hashtag/{tag}/shorts", per_tag, True))
        # Também roda 1 busca dinâmica com sub-tema rotativo do nicho para trazer vídeos novos fora do topo fixo!
        sub_q = lang_queries[(max(1, int(page)) - 1) % len(lang_queries)]
        q_enc = quote_plus(f"{sub_q} #shorts")
        tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&sp={sp_code}", 24, False))

    all_items: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=min(4, len(tasks))) as ex:
        futures = [ex.submit(_fetch_yt_playlist_flat, u, lim, is_sh) for u, lim, is_sh in tasks]
        for fut in futures:
            all_items.extend(fut.result())

    seen: dict[str, dict[str, Any]] = {}
    for item in all_items:
        dur = item.get("duration")
        if max_duration > 0 and dur and float(dur) > max_duration:
            continue
        if not _title_matches_language(item.get("title", ""), language):
            continue
        item["language"] = language
        if item["id"] not in seen or item["views"] > seen[item["id"]]["views"]:
            seen[item["id"]] = item

    ranked = sorted(seen.values(), key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return ranked[: max(limit, 50)]


def search_dailymotion_videos(
    niche: str,
    query: str = "",
    limit: int = 16,
    max_duration: int = 90,
    period: str = "week",
    language: str = "pt",
    page: int = 1,
) -> list[dict[str, Any]]:
    """Busca vídeos curtos na API pública oficial do Dailymotion com rotação de termos e paginação real."""
    niche_info = NICHES.get(niche, NICHES["memes"])
    dm_map = niche_info.get("dm_queries") or niche_info.get("dm_query") or {}
    lang = (language or "pt").lower()
    raw_q = dm_map.get(lang, dm_map.get("en", niche)) if isinstance(dm_map, dict) else str(dm_map)
    query_list = raw_q if isinstance(raw_q, list) and raw_q else [str(raw_q)]

    p_idx = max(1, int(page))
    q = (query or "").strip() or query_list[(p_idx - 1) % len(query_list)]
    dm_page = 1 + ((p_idx - 1) // len(query_list)) if not (query or "").strip() else p_idx
    dm_page = min(dm_page, 8)

    sort_map = {
        "day": "visited-today",
        "week": "visited-week",
        "month": "visited-month",
        "trending": "trending",
    }
    sort = sort_map.get(period, "visited-week")
    if p_idx > 1 and p_idx % 2 == 0:
        sort = "recent" if period in ("day", "week") else "trending"
    shorter_min = max(1, math.ceil(max_duration / 60)) if max_duration > 0 else 5

    params: dict[str, Any] = {
        "search": q,
        "shorter_than": shorter_min,
        "fields": "id,title,url,duration,views_total,thumbnail_360_url,owner.screenname",
        "limit": min(30, max(12, limit)),
        "page": dm_page,
        "sort": sort,
    }
    if lang in ("pt", "en", "es"):
        params["languages"] = lang

    resp = httpx.get("https://api.dailymotion.com/videos", params=params, timeout=12.0)
    if resp.status_code != 200:
        return []

    out: list[dict[str, Any]] = []
    for v in resp.json().get("list") or []:
        dur = int(v.get("duration") or 0)
        if dur <= 3:
            continue
        if max_duration > 0 and dur > max_duration:
            continue
        views = int(v.get("views_total") or 0)
        out.append(
            {
                "id": f"dm_{v['id']}",
                "platform": "dailymotion",
                "language": lang,
                "title": str(v.get("title") or "Vídeo Dailymotion").strip(),
                "url": str(v.get("url") or f"https://www.dailymotion.com/video/{v['id']}"),
                "channel": str(v.get("owner.screenname") or f"Dailymotion {lang.upper()}"),
                "duration": dur,
                "views": views,
                "thumbnail": str(v.get("thumbnail_360_url") or ""),
                "viral_score": compute_viral_score(views, dur),
            }
        )
    out.sort(key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return out[:limit]



def detect_platform(url: str) -> str:
    low = (url or "").lower()
    if "tiktok.com" in low:
        return "tiktok"
    if "instagram.com" in low:
        return "instagram"
    if "facebook.com" in low or "fb.watch" in low:
        return "facebook"
    if "dailymotion.com" in low:
        return "dailymotion"
    if "odysee.com" in low:
        return "odysee"
    if "vimeo.com" in low:
        return "vimeo"
    if "bilibili.com" in low:
        return "bilibili"
    if "twitch.tv" in low:
        return "twitch"
    if "pexels.com" in low:
        return "pexels"
    if "pixabay.com" in low:
        return "pixabay"
    return "youtube"


def _niche_query_for_page(niche: str, language: str, query: str, page: int) -> str:
    if (query or "").strip():
        return query.strip()
    niche_info = NICHES.get(niche, NICHES["memes"])
    dm_map = niche_info.get("dm_queries") or {}
    lang = (language or "pt").lower()
    raw = dm_map.get(lang) or dm_map.get("en") or dm_map.get("pt") or [niche]
    qlist = raw if isinstance(raw, list) and raw else [str(raw)]
    return qlist[(max(1, int(page)) - 1) % len(qlist)]


def search_odysee_videos(
    niche: str,
    query: str = "",
    limit: int = 12,
    max_duration: int = 90,
    language: str = "pt",
    page: int = 1,
) -> list[dict[str, Any]]:
    """Busca vídeos abertos na API pública do Odysee (Lighthouse + claim_search JSON-RPC), sem chave."""
    q = _niche_query_for_page(niche, "en" if (niche == "viagens" and not (query or "").strip()) else language, query, page)
    size = min(30, max(12, limit * 2))
    offset = (max(1, int(page)) - 1) * 10
    hdr = {"User-Agent": "ClipForgeStudio/2.0 (+local)"}

    r = httpx.get(
        "https://lighthouse.odysee.tv/search",
        params={"s": q, "size": size, "from": offset, "mediaType": "video", "nsfw": "false"},
        headers=hdr,
        timeout=10.0,
    )
    if r.status_code != 200:
        return []
    raw_hits = r.json() if isinstance(r.json(), list) else []
    claim_ids = [str(x["claimId"]) for x in raw_hits if isinstance(x, dict) and x.get("claimId")]
    if not claim_ids:
        return []

    r2 = httpx.post(
        "https://api.na-backend.odysee.com/api/v1/proxy",
        json={"method": "claim_search", "params": {"claim_ids": claim_ids[:25]}},
        headers=hdr,
        timeout=10.0,
    )
    if r2.status_code != 200:
        return []
    claims = ((r2.json().get("result") or {}).get("items")) or []
    out: list[dict[str, Any]] = []
    for c in claims:
        val = c.get("value") or {}
        vid_info = val.get("video") or {}
        dur = vid_info.get("duration")
        if dur is not None:
            dur = int(dur)
            if dur <= 3:
                continue
            if max_duration > 0 and dur > max_duration:
                continue
        title = str(val.get("title") or c.get("name") or "Vídeo Odysee").strip()
        if not _title_matches_language(title, language):
            continue
        thumb = str(((val.get("thumbnail") or {}).get("url")) or "")
        canon = str(c.get("canonical_url") or "")
        if canon.startswith("lbry://"):
            url_path = canon[len("lbry://") :].replace("#", ":")
            vid_url = f"https://odysee.com/{url_path}"
        else:
            vid_url = f"https://odysee.com/{c.get('name', 'video')}:{c.get('claim_id', '')}"
        chan = ((c.get("signing_channel") or {}).get("name")) or "Odysee"
        views = int(float(c.get("meta", {}).get("effective_amount") or 0) * 100) + 1500
        out.append(
            {
                "id": f"od_{c.get('claim_id', '')[:12]}",
                "platform": "odysee",
                "language": language,
                "title": title,
                "url": vid_url,
                "channel": str(chan),
                "duration": dur,
                "views": views,
                "thumbnail": thumb,
                "viral_score": compute_viral_score(views, dur),
            }
        )
    out.sort(key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return out[:limit]



VIMEO_CHANNELS_BY_NICHE: dict[str, list[str]] = {
    "memes": ["comedy", "staffpicks", "shortoftheweek"],
    "receitas": ["food", "staffpicks", "documentary"],
    "tecnologia": ["staffpicks", "documentary", "animation"],
    "motivacional": ["documentary", "staffpicks", "shortoftheweek"],
    "anime": ["animation", "musicvideos", "staffpicks"],
    "religiao": ["documentary", "staffpicks"],
    "filmes": ["shortoftheweek", "staffpicks", "documentary"],
    "series": ["shortoftheweek", "comedy", "staffpicks"],
    "curiosidades": ["documentary", "staffpicks", "animation"],
    "gaming": ["animation", "staffpicks", "comedy"],
}


def search_vimeo_videos(
    niche: str,
    query: str = "",
    limit: int = 10,
    max_duration: int = 90,
    language: str = "pt",
    page: int = 1,
) -> list[dict[str, Any]]:
    """Busca vídeos públicos de alta qualidade nos canais do Vimeo (API v2 pública, sem chave)."""
    chans = VIMEO_CHANNELS_BY_NICHE.get(niche, ["staffpicks", "comedy"])
    p_idx = max(1, int(page))
    channel = chans[(p_idx - 1) % len(chans)]
    v_page = 1 + ((p_idx - 1) // len(chans))
    v_page = min(v_page, 3)

    hdr = {"User-Agent": "ClipForgeStudio/2.0 (+local)"}
    r = httpx.get(
        f"https://vimeo.com/api/v2/channel/{channel}/videos.json",
        params={"page": v_page},
        headers=hdr,
        timeout=10.0,
    )
    if r.status_code != 200:
        return []
    data = r.json() if isinstance(r.json(), list) else []
    q_low = (query or "").strip().lower()
    out: list[dict[str, Any]] = []
    for v in data:
        dur = int(v.get("duration") or 0)
        if dur <= 3:
            continue
        # Vimeo tem muitos curtas de 1-3 min; se max_duration <= 90, relaxa até 180s para não voltar vazio
        cap_dur = max(max_duration, 180) if max_duration > 0 else 0
        if cap_dur > 0 and dur > cap_dur:
            continue
        title = str(v.get("title") or "Vídeo Vimeo").strip()
        desc = str(v.get("description") or "").lower()
        if q_low and q_low not in title.lower() and q_low not in desc:
            continue
        views = int(v.get("stats_number_of_plays") or 0)
        out.append(
            {
                "id": f"vm_{v.get('id')}",
                "platform": "vimeo",
                "language": language,
                "title": title,
                "url": str(v.get("url") or f"https://vimeo.com/{v.get('id')}"),
                "channel": str(v.get("user_name") or f"Vimeo {channel}"),
                "duration": dur,
                "views": views,
                "thumbnail": str(v.get("thumbnail_large") or v.get("thumbnail_medium") or ""),
                "viral_score": compute_viral_score(views, dur),
            }
        )
    out.sort(key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return out[:limit]



BILIBILI_RID_BY_NICHE: dict[str, int] = {
    "memes": 138,         # Funny / Humor
    "receitas": 211,      # Food / Culinária
    "tecnologia": 188,    # Tech
    "motivacional": 36,   # Knowledge
    "anime": 1,           # Douga / Anime
    "religiao": 36,       # Knowledge / Culture
    "filmes": 181,        # Cinephile / Movies
    "series": 181,        # Movies & Series
    "curiosidades": 36,   # Knowledge / Science
    "gaming": 4,          # Games
}


def search_bilibili_videos(
    niche: str,
    query: str = "",
    limit: int = 12,
    max_duration: int = 90,
    language: str = "pt",
    page: int = 1,
) -> list[dict[str, Any]]:
    """Busca vídeos virais na API pública do Bilibili (ranking por categoria + populares), sem chave."""
    rid = BILIBILI_RID_BY_NICHE.get(niche, 0)
    hdr = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
        "Referer": "https://www.bilibili.com/",
    }
    raw_list: list[dict[str, Any]] = []
    if page == 1 and rid > 0:
        r = httpx.get(
            "https://api.bilibili.com/x/web-interface/ranking/v2",
            params={"rid": rid, "type": "all"},
            headers=hdr,
            timeout=10.0,
        )
        if r.status_code == 200 and r.json().get("code") == 0:
            raw_list = ((r.json().get("data") or {}).get("list")) or []

    if not raw_list or page > 1:
        r2 = httpx.get(
            "https://api.bilibili.com/x/web-interface/popular",
            params={"pn": min(10, max(1, int(page))), "ps": 30},
            headers=hdr,
            timeout=10.0,
        )
        if r2.status_code == 200 and r2.json().get("code") == 0:
            raw_list.extend(((r2.json().get("data") or {}).get("list")) or [])

    out: list[dict[str, Any]] = []
    seen_bv: set[str] = set()
    for v in raw_list:
        bvid = str(v.get("bvid") or "").strip()
        if not bvid or bvid in seen_bv:
            continue
        seen_bv.add(bvid)
        dur = int(v.get("duration") or 0)
        if dur <= 3:
            continue
        # Bilibili tem muitos vídeos visuais entre 30s e 3 min
        cap_dur = max(max_duration, 180) if max_duration > 0 else 0
        if cap_dur > 0 and dur > cap_dur:
            continue
        stat = v.get("stat") or {}
        views = int(stat.get("view") or 0)
        pic = str(v.get("pic") or "").replace("http://", "https://")
        owner = (v.get("owner") or {}).get("name") or "Bilibili"
        out.append(
            {
                "id": f"bi_{bvid}",
                "platform": "bilibili",
                "language": "all",
                "title": str(v.get("title") or bvid).strip(),
                "url": f"https://www.bilibili.com/video/{bvid}",
                "channel": str(owner),
                "duration": dur,
                "views": views,
                "thumbnail": pic,
                "viral_score": compute_viral_score(views, dur),
            }
        )
    out.sort(key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return out[:limit]



def search_tiktok_hashtags(
    niche: str,
    query: str = "",
    limit: int = 16,
    max_duration: int = 90,
    language: str = "pt",
    page: int = 1,
    respect_cooldown: bool = True,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Busca vídeos no TikTok por #hashtag com proteção de cooldown por hashtag e cache local."""
    import yt_dlp

    settings = load_settings()
    radar_cfg = settings.get("radar") or {}
    cooldown_min = max(5, int(radar_cfg.get("tiktok_cooldown_minutes") or 15))
    last_checked: dict[str, str] = dict(radar_cfg.get("tiktok_tag_last_checked") or {})

    niche_info = NICHES.get(niche, NICHES["memes"])
    lang_tags = _niche_hashtags(niche_info, language)
    tag = _slugify_hashtag(query) if (query or "").strip() else lang_tags[(max(1, int(page)) - 1) % len(lang_tags)]
    if not tag:
        tag = "viral"

    cache_file = CACHE_DIR / "radar_tiktok_cache.json"
    cache_data: dict[str, Any] = {}
    if cache_file.exists():
        try:
            cache_data = json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            cache_data = {}

    now = datetime.now(timezone.utc)
    warnings: list[str] = []
    prev_iso = last_checked.get(tag)
    if respect_cooldown and prev_iso:
        try:
            prev_dt = datetime.fromisoformat(prev_iso.replace("Z", "+00:00"))
            elapsed = (now - prev_dt).total_seconds() / 60.0
            if elapsed < cooldown_min:
                rem = max(1, int(round(cooldown_min - elapsed)))
                cached_items = cache_data.get(tag) or []
                warnings.append(
                    f"Cooldown TikTok ativo para #{tag} (aguarde ~{rem} min para nova consulta direta — exibindo {len(cached_items)} em cache)."
                )
                return cached_items[:limit], warnings
        except Exception:
            pass

    url = f"https://www.tiktok.com/tag/{tag}"
    opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
        "playlistend": max(15, limit),
    }
    items: list[dict[str, Any]] = []
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
            entries = (info or {}).get("entries") or []
        last_checked[tag] = now.isoformat()
        update_section("radar", {"tiktok_tag_last_checked": last_checked})

        for e in entries:
            if not e or not (e.get("url") or e.get("id")):
                continue
            dur = e.get("duration")
            if max_duration > 0 and dur and float(dur) > max_duration:
                continue
            vid_url = str(e.get("url") or "")
            if not vid_url.startswith("http"):
                continue
            views = int(e.get("view_count") or 0)
            thumbs = e.get("thumbnails") or []
            thumb = thumbs[-1].get("url") if thumbs else ""
            items.append(
                {
                    "id": f"tt_{e.get('id') or abs(hash(vid_url))}",
                    "platform": "tiktok",
                    "language": language,
                    "title": str(e.get("title") or f"TikTok #{tag}").strip(),
                    "url": vid_url,
                    "channel": str(e.get("uploader") or e.get("channel") or f"#{tag}"),
                    "duration": int(dur) if dur else None,
                    "views": views,
                    "thumbnail": thumb,
                    "viral_score": compute_viral_score(views, dur, is_short_feed=True),
                }
            )
        items.sort(key=lambda r: (r["viral_score"], r["views"]), reverse=True)
        cache_data[tag] = items
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(cache_data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        warnings.append(
            f"TikTok #{tag}: o TikTok limitou a leitura automática ({str(exc)[:110]}). Dica: adicione @perfis específicos em Perfis Monitorados ou cole links em Importar Links."
        )
        cached_items = cache_data.get(tag) or []
        if cached_items:
            return cached_items[:limit], warnings

    return items[:limit], warnings


def search_pexels_videos(
    niche: str,
    query: str = "",
    limit: int = 12,
    max_duration: int = 90,
    language: str = "pt",
    page: int = 1,
    api_key: str = "",
) -> list[dict[str, Any]]:
    """Busca vídeos verticais 9:16 limpos (sem marca d'água) na API oficial do Pexels."""
    key = (api_key or "").strip()
    if not key:
        return []
    q = _niche_query_for_page(niche, "en" if (niche == "viagens" and not (query or "").strip()) else language, query, page)
    r = httpx.get(
        "https://api.pexels.com/videos/search",
        params={"query": q, "orientation": "portrait", "per_page": min(30, max(10, limit)), "page": max(1, int(page))},
        headers={"Authorization": key},
        timeout=12.0,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Pexels HTTP {r.status_code}: {r.text[:140]}")
    out: list[dict[str, Any]] = []
    for v in r.json().get("videos") or []:
        dur = int(v.get("duration") or 0)
        if dur <= 2 or (max_duration > 0 and dur > max_duration):
            continue
        files = v.get("video_files") or []
        mp4s = [f for f in files if f.get("file_type") == "video/mp4" and f.get("link")]
        mp4s.sort(key=lambda f: int(f.get("height") or 0), reverse=True)
        best = next((f for f in mp4s if int(f.get("height") or 0) <= 1920), mp4s[0] if mp4s else None)
        if not best:
            continue
        user = (v.get("user") or {}).get("name") or "Pexels"
        out.append(
            {
                "id": f"px_{v['id']}",
                "platform": "pexels",
                "language": language,
                "license": "royalty_free",
                "license_label": "Livre Pexels",
                "title": f"{q.title()} — Vídeo 9:16 por {user}",
                "url": str(best["link"]),
                "channel": f"Pexels · {user}",
                "duration": dur,
                "views": 15000,
                "thumbnail": str(v.get("image") or ""),
                "viral_score": compute_viral_score(15000, dur, is_short_feed=True),
            }
        )
    return out[:limit]


def search_pixabay_videos(
    niche: str,
    query: str = "",
    limit: int = 12,
    max_duration: int = 90,
    language: str = "pt",
    page: int = 1,
    api_key: str = "",
) -> list[dict[str, Any]]:
    """Busca vídeos HD limpos e livres de direitos autorais na API oficial do Pixabay."""
    key = (api_key or "").strip()
    if not key:
        return []
    q = _niche_query_for_page(niche, "en" if (niche == "viagens" and not (query or "").strip()) else language, query, page)
    lang_code = language if language in ("pt", "en", "es") else "en"
    r = httpx.get(
        "https://pixabay.com/api/videos/",
        params={"key": key, "q": q, "lang": lang_code, "per_page": min(30, max(10, limit)), "page": max(1, int(page))},
        timeout=12.0,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Pixabay HTTP {r.status_code}: {r.text[:140]}")
    out: list[dict[str, Any]] = []
    for v in r.json().get("hits") or []:
        dur = int(v.get("duration") or 0)
        if dur <= 2 or (max_duration > 0 and dur > max_duration):
            continue
        vids = v.get("videos") or {}
        chosen = vids.get("large") or vids.get("medium") or vids.get("small") or {}
        link = str(chosen.get("url") or "")
        if not link:
            continue
        views = int(v.get("views") or 0)
        tags = str(v.get("tags") or q).strip()
        thumb = str(chosen.get("thumbnail") or "")
        out.append(
            {
                "id": f"pb_{v['id']}",
                "platform": "pixabay",
                "language": language,
                "license": "royalty_free",
                "license_label": "Livre Pixabay",
                "title": tags[:80] or f"Pixabay #{v['id']}",
                "url": link,
                "channel": f"Pixabay · {v.get('user', 'Creator')}",
                "duration": dur,
                "views": views,
                "thumbnail": thumb,
                "viral_score": compute_viral_score(views, dur),
            }
        )
    out.sort(key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return out[:limit]



TWITCH_GAMES_BY_NICHE: dict[str, list[str]] = {
    "gaming": ["509658", "33214", "516575", "27471", "32982"],  # Just Chatting, Fortnite, Valorant, Minecraft, GTA V
    "memes": ["509658", "32982"],                               # Just Chatting, GTA V
    "receitas": ["509667", "509658"],                           # Food & Drink, Just Chatting
    "tecnologia": ["1469308723", "509658"],                     # Software & Game Dev
    "anime": ["509658", "513181"],                              # Just Chatting, Genshin
}


def search_twitch_clips(
    niche: str,
    query: str = "",
    limit: int = 16,
    max_duration: int = 90,
    period: str = "week",
    language: str = "pt",
    page: int = 1,
    client_id: str = "",
    client_secret: str = "",
) -> list[dict[str, Any]]:
    """Busca clips virais oficiais via Twitch Helix API (requer Client ID + Client Secret gratuitos)."""
    cid = (client_id or "").strip()
    csec = (client_secret or "").strip()
    if not cid or not csec:
        return []
    tok_r = httpx.post(
        "https://id.twitch.tv/oauth2/token",
        data={"client_id": cid, "client_secret": csec, "grant_type": "client_credentials"},
        timeout=10.0,
    )
    if tok_r.status_code != 200:
        raise RuntimeError(f"Twitch OAuth falhou ({tok_r.status_code}): {tok_r.text[:140]}")
    access_token = str(tok_r.json().get("access_token") or "")
    if not access_token:
        return []

    games = TWITCH_GAMES_BY_NICHE.get(niche, ["509658", "32982"])
    game_id = games[(max(1, int(page)) - 1) % len(games)]
    days = {"day": 1, "week": 7, "month": 30, "trending": 3}.get(period, 7)
    started_at = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")

    r = httpx.get(
        "https://api.twitch.tv/helix/clips",
        params={"game_id": game_id, "first": min(40, max(16, limit * 2)), "started_at": started_at},
        headers={"Client-ID": cid, "Authorization": f"Bearer {access_token}"},
        timeout=12.0,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Twitch Clips HTTP {r.status_code}: {r.text[:140]}")

    out: list[dict[str, Any]] = []
    q_low = (query or "").strip().lower()
    for c in r.json().get("data") or []:
        lang = str(c.get("language") or "").lower()
        if language in ("pt", "en", "es") and lang and lang != language:
            continue
        dur = int(round(float(c.get("duration") or 0)))
        if dur <= 3 or (max_duration > 0 and dur > max_duration):
            continue
        title = str(c.get("title") or "Twitch Clip").strip()
        if q_low and q_low not in title.lower():
            continue
        views = int(c.get("view_count") or 0)
        out.append(
            {
                "id": f"tw_{c['id']}",
                "platform": "twitch",
                "language": lang or language,
                "title": title,
                "url": str(c.get("url") or f"https://clips.twitch.tv/{c['id']}"),
                "channel": str(c.get("broadcaster_name") or "Twitch"),
                "duration": dur,
                "views": views,
                "thumbnail": str(c.get("thumbnail_url") or ""),
                "viral_score": compute_viral_score(views, dur, is_short_feed=True),
            }
        )
    out.sort(key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return out[:limit]


def search_youtube_creative_commons(
    niche: str,
    query: str = "",
    limit: int = 24,
    max_duration: int = 90,
    language: str = "pt",
    page: int = 1,
) -> list[dict[str, Any]]:
    """Busca no YouTube usando o filtro oficial de licença Creative Commons (CC BY) + vídeos curtos."""
    q_base = _niche_query_for_page(niche, language, query, page)
    # EgQQASgB = Curto (<4min) + Creative Commons | EgIwAQ%253D%253D = Creative Commons geral
    tasks = [
        (f"https://www.youtube.com/results?search_query={quote_plus(q_base + ' shorts')}&sp=EgQQASgB", max(20, limit), False),
        (f"https://www.youtube.com/results?search_query={quote_plus(q_base)}&sp=EgIwAQ%253D%253D", max(18, limit), False),
    ]
    all_items: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = [ex.submit(_fetch_yt_playlist_flat, u, lim, is_sh) for u, lim, is_sh in tasks]
        for f in futs:
            all_items.extend(f.result())

    seen: dict[str, dict[str, Any]] = {}
    for item in all_items:
        dur = item.get("duration")
        if max_duration > 0 and dur and float(dur) > max(max_duration, 180):
            continue
        if not _title_matches_language(item.get("title", ""), language):
            continue
        item["language"] = language
        item["license"] = "cc_by"
        item["license_label"] = "Livre CC"
        if item["id"] not in seen or item["views"] > seen[item["id"]]["views"]:
            seen[item["id"]] = item

    ranked = sorted(seen.values(), key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return ranked[:limit]


def search_archive_videos(
    niche: str,
    query: str = "",
    limit: int = 12,
    language: str = "pt",
    page: int = 1,
) -> list[dict[str, Any]]:
    """Busca vídeos em Domínio Público / Creative Commons no Internet Archive (sem chave)."""
    q = _niche_query_for_page(niche, "en" if (niche == "viagens" and not (query or "").strip()) else language, query, page)
    safe_q = re.sub(r'["()]+', " ", q).strip()
    search_expr = f"mediatype:movies AND ({safe_q})"
    r = httpx.get(
        "https://archive.org/advancedsearch.php",
        params={
            "q": search_expr,
            "fl[]": ["identifier", "title", "downloads", "creator"],
            "sort[]": "downloads desc",
            "rows": min(25, max(10, limit)),
            "page": max(1, int(page)),
            "output": "json",
        },
        headers={"User-Agent": "ClipForgeStudio/2.0 (+local)"},
        timeout=12.0,
    )
    if r.status_code != 200:
        return []
    docs = ((r.json().get("response") or {}).get("docs")) or []
    out: list[dict[str, Any]] = []
    for d in docs:
        ident = str(d.get("identifier") or "").strip()
        if not ident:
            continue
        views = int(d.get("downloads") or 0)
        creator = d.get("creator")
        if isinstance(creator, list):
            creator = creator[0] if creator else "Archive.org"
        out.append(
            {
                "id": f"ar_{ident[:18]}",
                "platform": "archive",
                "language": language,
                "license": "public_domain",
                "license_label": "Domínio Público",
                "title": str(d.get("title") or ident).strip()[:100],
                "url": f"https://archive.org/details/{ident}",
                "channel": str(creator or "Internet Archive"),
                "duration": None,
                "views": views,
                "thumbnail": f"https://archive.org/services/img/{ident}",
                "viral_score": compute_viral_score(views, 45),
            }
        )
    out.sort(key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return out[:limit]


def fetch_monitored_profiles(
    niche: str | None = None,
    limit_per_profile: int = 12,
    max_duration: int = 90,
    respect_cooldown: bool = True,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Busca vídeos de perfis/canais monitorados (TikTok @perfis, YouTube @canais/shorts, páginas públicas)
    respeitando o cooldown configurado em minutos para evitar excesso de requisições."""
    import yt_dlp

    settings = load_settings()
    sources = list(settings.get("radar", {}).get("monitored_sources") or [])
    if not sources:
        return [], []

    now = datetime.now(timezone.utc)
    items: list[dict[str, Any]] = []
    warnings: list[str] = []
    changed = False

    for src in sources:
        if niche and src.get("niche") and src.get("niche") != "all" and src.get("niche") != niche:
            continue
        url = str(src.get("url") or "").strip()
        if not url:
            continue
        platform = src.get("platform") or detect_platform(url)
        cooldown_min = int(src.get("cooldown_minutes") or (15 if platform in ("instagram", "facebook", "tiktok") else 5))

        last_iso = src.get("last_checked_at")
        if respect_cooldown and last_iso:
            try:
                last_dt = datetime.fromisoformat(last_iso.replace("Z", "+00:00"))
                elapsed_min = (now - last_dt).total_seconds() / 60.0
                if elapsed_min < cooldown_min:
                    remaining = max(1, int(round(cooldown_min - elapsed_min)))
                    warnings.append(
                        f"Cooldown ativo para {src.get('name', url)} ({platform.upper()}): aguarde ~{remaining} min para evitar bloqueio."
                    )
                    continue
            except Exception:
                pass

        opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": "in_playlist",
            "skip_download": True,
            "playlistend": limit_per_profile,
        }
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
                entries = (info or {}).get("entries") or []
            src["last_checked_at"] = now.isoformat()
            changed = True

            for e in entries:
                if not e or not (e.get("url") or e.get("id")):
                    continue
                dur = e.get("duration")
                if max_duration > 0 and dur and float(dur) > max_duration:
                    continue
                vid_url = str(e.get("url") or "")
                if not vid_url.startswith("http"):
                    if platform == "youtube":
                        vid_url = f"https://www.youtube.com/shorts/{e['id']}"
                    else:
                        continue
                views = int(e.get("view_count") or 0)
                thumbs = e.get("thumbnails") or []
                thumb = thumbs[-1].get("url") if thumbs else ""
                if not thumb and platform == "youtube" and e.get("id"):
                    thumb = f"https://i.ytimg.com/vi/{e['id']}/hqdefault.jpg"
                items.append(
                    {
                        "id": f"mon_{platform}_{e.get('id') or abs(hash(vid_url))}",
                        "platform": platform,
                        "title": str(e.get("title") or src.get("name") or f"Vídeo {platform.upper()}").strip(),
                        "url": vid_url,
                        "channel": str(src.get("name") or e.get("uploader") or platform.upper()),
                        "duration": int(dur) if dur else None,
                        "views": views,
                        "thumbnail": thumb,
                        "viral_score": compute_viral_score(views, dur, is_short_feed=(platform in ("tiktok", "instagram", "facebook"))),
                    }
                )
        except Exception as exc:
            warnings.append(f"{src.get('name', url)} ({platform}): {str(exc)[:120]}")

    if changed:
        update_section("radar", {"monitored_sources": sources})

    items.sort(key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return items, warnings


def search_viral_videos(
    niche: str = "memes",
    query: str = "",
    source: str = "all",  # all | youtube | dailymotion | odysee | vimeo | bilibili | archive | tiktok | pexels | pixabay | twitch | monitored
    limit: int = 40,
    max_duration: int = 90,
    period: str = "week",
    language: str = "pt",
    respect_cooldown: bool = True,
    safe_copyright_only: bool = False,
    page: int = 1,
    exclude_ids: list[str] | None = None,
) -> dict[str, Any]:
    niche_info = NICHES.get(niche, NICHES["memes"])
    lang_tags = _niche_hashtags(niche_info, language)
    effective_query = (query or "").strip() or f"#{lang_tags[0]}"
    radar_cfg = load_settings().get("radar") or {}
    pexels_key = str(radar_cfg.get("pexels_api_key") or "").strip()
    pixabay_key = str(radar_cfg.get("pixabay_api_key") or "").strip()
    twitch_id = str(radar_cfg.get("twitch_client_id") or "").strip()
    twitch_sec = str(radar_cfg.get("twitch_client_secret") or "").strip()

    items: list[dict[str, Any]] = []
    warnings: list[str] = []
    excl = set(exclude_ids or [])

    if source == "pexels" and not pexels_key:
        warnings.append("Pexels não configurado: cole sua chave gratuita em Configurações → Fontes do Radar.")
    if source == "pixabay" and not pixabay_key:
        warnings.append("Pixabay não configurado: cole sua chave gratuita em Configurações → Fontes do Radar.")
    if source == "twitch" and (not twitch_id or not twitch_sec):
        warnings.append("Twitch não configurada: cole Client ID e Client Secret gratuitos em Configurações → Fontes do Radar.")

    jobs: list[tuple[str, Any]] = []

    if safe_copyright_only:
        # Modo Seguro (Sem Copyright): YouTube Creative Commons + Pexels + Pixabay + Internet Archive
        if source in ("all", "youtube"):
            jobs.append(
                (
                    "YouTube Creative Commons",
                    lambda: (
                        search_youtube_creative_commons(
                            niche, query=query, limit=max(20, int(limit * 0.55)), max_duration=max_duration, language=language, page=page
                        ),
                        [],
                    ),
                )
            )
        if source in ("all", "archive"):
            jobs.append(
                (
                    "Internet Archive",
                    lambda: (
                        search_archive_videos(niche, query=query, limit=max(10, int(limit * 0.25)), language=language, page=page),
                        [],
                    ),
                )
            )
        if source in ("all", "pexels") and pexels_key:
            jobs.append(
                (
                    "Pexels",
                    lambda: (
                        search_pexels_videos(
                            niche, query=query, limit=max(12, int(limit * 0.35)), max_duration=max_duration, language=language, page=page, api_key=pexels_key
                        ),
                        [],
                    ),
                )
            )
        if source in ("all", "pixabay") and pixabay_key:
            jobs.append(
                (
                    "Pixabay",
                    lambda: (
                        search_pixabay_videos(
                            niche, query=query, limit=max(12, int(limit * 0.35)), max_duration=max_duration, language=language, page=page, api_key=pixabay_key
                        ),
                        [],
                    ),
                )
            )
        if not pexels_key and not pixabay_key:
            warnings.append(
                "Dica Modo Seguro: adicione chaves gratuitas do Pexels e/ou Pixabay em Configurações → Fontes do Radar para desbloquear milhares de vídeos 9:16 100% livres de direitos autorais!"
            )
    else:
        if source in ("youtube", "all"):
            yt_lim = limit if source == "youtube" else max(18, int(limit * 0.45))
            jobs.append(
                (
                    "YouTube Shorts",
                    lambda: (
                        search_youtube_shorts(
                            niche, query=query, limit=yt_lim, max_duration=max_duration, language=language, period=period, page=page
                        ),
                        [],
                    ),
                )
            )

        if source in ("dailymotion", "all"):
            dm_lim = limit if source == "dailymotion" else max(8, int(limit * 0.18))
            jobs.append(
                (
                    "Dailymotion",
                    lambda: (
                        search_dailymotion_videos(
                            niche, query=query, limit=dm_lim, max_duration=max_duration, period=period, language=language, page=page
                        ),
                        [],
                    ),
                )
            )

        if source in ("odysee", "all"):
            od_lim = limit if source == "odysee" else max(8, int(limit * 0.15))
            jobs.append(
                (
                    "Odysee",
                    lambda: (
                        search_odysee_videos(
                            niche, query=query, limit=od_lim, max_duration=max_duration, language=language, page=page
                        ),
                        [],
                    ),
                )
            )

        if source in ("vimeo", "all"):
            vm_lim = limit if source == "vimeo" else max(6, int(limit * 0.12))
            jobs.append(
                (
                    "Vimeo",
                    lambda: (
                        search_vimeo_videos(
                            niche, query=query, limit=vm_lim, max_duration=max_duration, language=language, page=page
                        ),
                        [],
                    ),
                )
            )

        if source in ("bilibili", "all"):
            bi_lim = limit if source == "bilibili" else max(6, int(limit * 0.12))
            jobs.append(
                (
                    "Bilibili",
                    lambda: (
                        search_bilibili_videos(
                            niche, query=query, limit=bi_lim, max_duration=max_duration, language=language, page=page
                        ),
                        [],
                    ),
                )
            )

        if source == "archive":
            jobs.append(
                (
                    "Internet Archive",
                    lambda: (search_archive_videos(niche, query=query, limit=limit, language=language, page=page), []),
                )
            )

        if source == "tiktok":
            jobs.append(
                (
                    "TikTok #hashtags",
                    lambda: search_tiktok_hashtags(
                        niche,
                        query=query,
                        limit=limit,
                        max_duration=max_duration,
                        language=language,
                        page=page,
                        respect_cooldown=respect_cooldown,
                    ),
                )
            )

        if (source == "pexels" or (source == "all" and pexels_key)) and pexels_key:
            px_lim = limit if source == "pexels" else max(6, int(limit * 0.15))
            jobs.append(
                (
                    "Pexels",
                    lambda: (
                        search_pexels_videos(
                            niche, query=query, limit=px_lim, max_duration=max_duration, language=language, page=page, api_key=pexels_key
                        ),
                        [],
                    ),
                )
            )

        if (source == "pixabay" or (source == "all" and pixabay_key)) and pixabay_key:
            pb_lim = limit if source == "pixabay" else max(6, int(limit * 0.15))
            jobs.append(
                (
                    "Pixabay",
                    lambda: (
                        search_pixabay_videos(
                            niche, query=query, limit=pb_lim, max_duration=max_duration, language=language, page=page, api_key=pixabay_key
                        ),
                        [],
                    ),
                )
            )

        if (source == "twitch" or (source == "all" and twitch_id and twitch_sec)) and twitch_id and twitch_sec:
            tw_lim = limit if source == "twitch" else max(6, int(limit * 0.15))
            jobs.append(
                (
                    "Twitch Clips",
                    lambda: (
                        search_twitch_clips(
                            niche,
                            query=query,
                            limit=tw_lim,
                            max_duration=max_duration,
                            period=period,
                            language=language,
                            page=page,
                            client_id=twitch_id,
                            client_secret=twitch_sec,
                        ),
                        [],
                    ),
                )
            )

        if source in ("monitored", "all"):
            jobs.append(
                (
                    "Perfis Monitorados",
                    lambda: fetch_monitored_profiles(
                        niche=None if source == "monitored" else niche,
                        limit_per_profile=12,
                        max_duration=max_duration,
                        respect_cooldown=respect_cooldown,
                    ),
                )
            )

    if jobs:
        with ThreadPoolExecutor(max_workers=min(6, len(jobs))) as ex:
            future_map = {ex.submit(fn): label for label, fn in jobs}
            for fut, label in future_map.items():
                try:
                    found, warns = fut.result()
                    items.extend(found or [])
                    warnings.extend(warns or [])
                except Exception as exc:
                    warnings.append(f"{label}: {str(exc)[:140]}")

    from backend.core.publisher import get_published_source_urls

    published_urls = get_published_source_urls()

    dedup: dict[str, dict[str, Any]] = {}
    for it in items:
        norm_u = str(it.get("url") or "").strip().rstrip("/").lower()
        if norm_u and norm_u in published_urls:
            continue  # Não traz de volta vídeos que JÁ foram efetivamente publicados
        dedup[it["url"]] = it

    # Prioriza fortemente vídeos INÉDITOS (não presentes em exclude_ids) e intercala plataformas
    fresh: list[dict[str, Any]] = []
    seen_before: list[dict[str, Any]] = []
    for it in dedup.values():
        if it["id"] in excl or it["url"] in excl:
            seen_before.append(it)
        else:
            fresh.append(it)

    rng = random.Random()
    if source == "all" and len(fresh) > 4:
        # Intercala round-robin por plataforma para não ficarem todos do mesmo site agrupados no topo
        buckets: dict[str, list[dict[str, Any]]] = {}
        for it in fresh:
            buckets.setdefault(it.get("platform", "other"), []).append(it)
        for lst in buckets.values():
            lst.sort(key=lambda r: (r["viral_score"] + rng.uniform(-6.0, 6.0), r["views"]), reverse=True)
        plat_keys = list(buckets.keys())
        rng.shuffle(plat_keys)
        interleaved: list[dict[str, Any]] = []
        while any(buckets.values()):
            for pk in plat_keys:
                if buckets[pk]:
                    interleaved.append(buckets[pk].pop(0))
        fresh = interleaved
    else:
        fresh.sort(key=lambda r: (r["viral_score"] + rng.uniform(-6.0, 6.0), r["views"]), reverse=True)

    seen_before.sort(key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    combined = fresh + seen_before if len(fresh) < max(8, limit // 2) else fresh
    final_items = combined[:limit]

    return {
        "niche": niche,
        "language": language,
        "query": effective_query,
        "page": page,
        "fresh_count": len([x for x in final_items if x["id"] not in excl and x["url"] not in excl]),
        "count": len(final_items),
        "items": final_items,
        "warnings": warnings,
    }


def suggest_niche_queries_ai(
    niche: str,
    ai_cfg: dict[str, Any],
    language: str = "pt",
    llm_fn=None,
) -> list[str]:
    niche_info = NICHES.get(niche, NICHES["memes"])
    label = niche_info["label"]
    lang_names = {
        "pt": "português do Brasil",
        "en": "English (US/Global)",
        "es": "Español",
        "all": "English or Portuguese",
    }
    target_lang = lang_names.get((language or "pt").lower(), "português do Brasil")
    system_prompt = (
        "Você é especialista em tendências de vídeos curtos virais (Reels, TikTok, Shorts). "
        f"Gere 5 termos de busca curtos e eficientes em {target_lang} para descobrir vídeos virais "
        "do nicho solicitado. "
        'Responda EXCLUSIVAMENTE em JSON: {"queries": ["termo 1", "termo 2", ...]}'
    )
    user_prompt = f"Nicho selecionado: {label} ({niche}) | Idioma obrigatório dos termos: {target_lang}"
    call_llm = llm_fn or generate_json
    try:
        res = call_llm(user_prompt, system_prompt, ai_cfg)
        qs = res.get("queries", []) if isinstance(res, dict) else []
        cleaned = [str(q).strip() for q in qs if str(q).strip()][:5]
        if cleaned:
            return cleaned
    except Exception:
        pass
    return [f"#{t}" for t in _niche_hashtags(niche_info, language)]
