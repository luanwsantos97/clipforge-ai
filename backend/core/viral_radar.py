"""Motor de descoberta multi-plataforma de vídeos virais por nicho:
- Alternância real entre 9:16 (Vertical · Reels/Shorts) e 16:9 (Horizontal · Widescreen)
- 23 nichos categorizados (incluindo Religião Cristã · Fé & Bíblia) com filtro semântico rigoroso
- Ordenação determinística por Mais Vistos (Views) ou Melhor Pontuação Viral
- YouTube Shorts/Landscape, Dailymotion, Odysee, Vimeo, Bilibili, Pexels, Pixabay, Twitch, TikTok, Archive e Perfis Monitorados
"""
from __future__ import annotations

import inspect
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

NICHE_CATEGORIES: list[str] = [
    "Fé & Reflexão",
    "Estilo de Vida",
    "Conhecimento & Finanças",
    "Entretenimento",
    "Esportes & Motores",
]

NICHES: dict[str, dict[str, Any]] = {
    # ── FÉ & REFLEXÃO ──────────────────────────────────────────────────────────
    "religiao": {
        "label": "Religião Cristã · Fé & Bíblia",
        "category": "Fé & Reflexão",
        "visual_universal": False,
        "hashtags": ["palavradedeus", "pregacao", "versiculododia", "evangelho", "biblia", "feemjesus"],
        "hashtags_by_lang": {
            "pt": [
                "palavradedeus",
                "pregacao",
                "versiculododia",
                "reflexaocrista",
                "evangelho",
                "biblia",
                "louvor",
                "feemjesus",
                "oracaododia",
                "salmos",
                "deusnocontrole",
                "cristao",
                "devocional",
                "milagres",
            ],
            "en": [
                "bibleverse",
                "christianmotivation",
                "sermonclips",
                "gospel",
                "dailyprayer",
                "scripture",
                "christianity",
                "godisgood",
                "psalms",
                "worship",
                "biblestudy",
                "faithinjesus",
            ],
            "es": [
                "palabradedios",
                "predicacion",
                "versiculosbiblicos",
                "evangelio",
                "biblia",
                "oraciondeldia",
                "salmos",
                "alabanza",
                "cristiano",
                "reflexioncristiana",
            ],
        },
        "viral_queries": {
            "pt": [
                "pregacao evangelica",
                "palavra de deus",
                "pregacao forte",
                "mensagem de jesus",
                "versiculo biblico",
                "testemunho milagre",
                "louvor adoracao",
                "pastor pregacao",
            ],
            "en": [
                "christian sermon",
                "bible verse motivation",
                "jesus gospel message",
                "pastor preaching clip",
                "christian testimony",
                "worship praise jesus",
            ],
            "es": [
                "predicacion cristiana",
                "palabra de dios",
                "mensaje de jesus",
                "versiculo biblico",
                "reflexion cristiana",
                "alabanza cristiana",
            ],
        },
        "dm_queries": {
            "pt": [
                "pregação cristã mensagem de Jesus",
                "versículo bíblico reflexão palavra de Deus",
                "oração poderosa salmo do dia cristão",
                "louvor adoração evangélica gospel",
                "estudo bíblico evangelho Jesus Cristo",
                "testemunho cristão milagre fé em Deus",
            ],
            "en": [
                "christian sermon Jesus gospel message",
                "bible verse daily prayer scripture",
                "christian faith testimony miracle God",
                "worship gospel praise Jesus Christ",
                "psalms bible reflection christian",
            ],
            "es": [
                "predicación cristiana mensaje de Jesús",
                "versículo bíblico oración palabra de Dios",
                "alabanza cristiana evangelio salmos",
                "reflexión bíblica fe en Jesús",
            ],
        },
        "keywords": [
            "jesus", "cristo", "christ", "deus", "god", "dios", "biblia", "bible", "biblico",
            "evangelho", "gospel", "evangelio", "evangelico", "cristao", "crista", "christian",
            "cristiano", "oracao", "orar", "prayer", "pray", "oracion", "versiculo", "verse",
            "scripture", "salmo", "salmos", "psalm", "pregacao", "pregar", "sermon", "predicacion",
            "pastor", "pastora", "padre", "igreja", "church", "iglesia", "louvor", "adoracao", "worship",
            "praise", "alabanza", "milagre", "miracle", "milagro", "bencao", "abencoado", "blessing",
            "bendicion", "fe", "faith", "senhor", "lord", "espirito santo", "holy spirit", "devocional",
            "devotional", "palavra de deus", "word of god", "amem", "amen", "aleluia", "hallelujah",
            "cruz", "ressurreicao", "parabola", "proverbios", "genesis", "apocalipse", "mateus",
            "joao", "romanos", "corintios", "isaias", "jeremias", "davi", "moises", "abraao",
            "catolico", "catolica", "missa", "terco", "novena", "hino", "harpa crista", "testemunho",
            "batismo", "livramento", "salvacao", "crente", "altar", "culto", "billy graham", "claudio duarte",
            "hernandes dias lopes", "deive leonardo", "camila barros", "luciano subira", "rodrigo silva",
        ],
        "exclude_keywords": [
            "fortnite", "minecraft", "gta", "freefire", "roblox", "valorant", "anime", "kpop",
            "horoscopo", "tarot", "signo", "astrologia", "zodiaco", "umbanda", "candomble", "simpatia", "amarracao",
            "budismo", "islam", "islamic", "quran", "alcorao", "allah", "bacaan", "muhammad", "namaz", "ramadan",
            "subhanallah", "alhamdulillah", "mashallah", "hindu", "shiva", "krishna", "daemon", "pegadinha",
            "gameplay", "asmr slime", "hoodie", "link in profile", "link in bio", "merch", "shop now",
        ],
    },
    "motivacional": {
        "label": "Motivacional & Mindset",
        "category": "Fé & Reflexão",
        "visual_universal": False,
        "hashtags": ["motivacao", "sucesso", "disciplina", "estoicismo", "mentalidade"],
        "hashtags_by_lang": {
            "pt": ["motivacao", "disciplina", "estoicismo", "mentalidade", "sucesso", "reflexao", "foco", "desenvolvimentopessoal", "superacao", "sabedoria"],
            "en": ["motivation", "mindset", "discipline", "stoicism", "selfimprovement", "successmindset", "dailyquotes", "lifeadvice", "inspiration"],
            "es": ["motivacion", "exito", "mentalidad", "disciplina", "estoicismo", "reflexiones", "superacion", "crecimientopersonal"],
        },
        "viral_queries": {
            "pt": [
                "motivacao diaria",
                "frases estoicismo",
                "conselho de vida",
                "disciplina sucesso",
                "reflexao de vida",
                "mentalidade vencedora",
                "superacao motivacao",
                "sabedoria vida",
            ],
            "en": [
                "daily motivation speech",
                "stoic philosophy advice",
                "discipline mindset",
                "life advice motivation",
                "self improvement habits",
                "success mindset quotes",
            ],
            "es": [
                "motivacion diaria",
                "estoicismo frases",
                "consejos de vida",
                "disciplina exito",
                "reflexiones de vida",
                "mentalidad ganadora",
            ],
        },
        "dm_queries": {
            "pt": ["motivação sucesso disciplina", "estoicismo mentalidade foco", "reflexão de vida superação", "desenvolvimento pessoal hábitos"],
            "en": ["motivation mindset discipline", "stoic advice life lesson", "self improvement success habits", "daily motivation speech"],
            "es": ["motivación éxito disciplina", "estoicismo mentalidad", "reflexión de vida superación"],
        },
        "keywords": [
            "motivac", "motivat", "sucesso", "success", "exito", "disciplin", "estoic", "stoic",
            "mindset", "mentalidad", "foco", "focus", "superacao", "superacion", "habito", "habit",
            "reflexao", "reflexion", "conselho", "advice", "sabedoria", "wisdom", "evolucao",
            "desenvolvimento pessoal", "self improvement", "crescimento", "proposito", "vencer",
            "determinacao", "resiliencia", "coragem", "courage", "produtividade", "vitoria",
            "marcus aurelius", "seneca", "licao de vida", "life lesson", "frase", "quote",
            "cortella", "karnal", "ponde", "david goggins", "conquista", "sonho", "persistencia",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "receita de bolo", "tigrinho"],
    },
    "psicologia": {
        "label": "Psicologia & Relacionamentos",
        "category": "Fé & Reflexão",
        "visual_universal": False,
        "hashtags": ["psicologia", "relacionamentos", "inteligenciaemocional", "saudemental", "comportamento"],
        "hashtags_by_lang": {
            "pt": ["psicologia", "relacionamentos", "inteligenciaemocional", "saudemental", "comportamento", "linguagemcorporal", "autoestima", "terapia", "amorproprio", "ansiedade"],
            "en": ["psychologyfacts", "relationships", "emotionalintelligence", "mentalhealth", "humanbehavior", "bodylanguage", "selflove", "therapy", "attachmentstyle"],
            "es": ["psicologia", "relaciones", "inteligenciaemocional", "saludmental", "comportamiento", "autoestima", "terapia", "amorpropio"],
        },
        "viral_queries": {
            "pt": [
                "fatos psicologia",
                "linguagem corporal",
                "psicologia comportamento",
                "dicas relacionamento",
                "sinais narcisista",
                "inteligencia emocional",
                "psicologia manipulacao",
                "saude mental ansiedade",
            ],
            "en": [
                "psychology facts",
                "body language signs",
                "dark psychology tricks",
                "relationship psychology",
                "emotional intelligence",
                "human behavior facts",
            ],
            "es": [
                "datos psicologia",
                "lenguaje corporal",
                "psicologia relaciones",
                "inteligencia emocional",
                "senales narcisista",
                "comportamiento humano",
            ],
        },
        "dm_queries": {
            "pt": ["psicologia comportamento humano fatos", "relacionamento saudável inteligência emocional", "sinais linguagem corporal psicologia", "ansiedade autoestima terapia dicas"],
            "en": ["psychology facts human behavior", "relationship advice emotional intelligence", "body language signs psychology", "mental health self esteem tips"],
            "es": ["psicología comportamiento humano", "relaciones pareja inteligencia emocional", "lenguaje corporal señales", "salud mental autoestima"],
        },
        "keywords": [
            "psicolog", "psycholog", "relacionamento", "relationship", "relacion", "emocional", "emotional",
            "ansiedade", "anxiety", "ansiedad", "autoestima", "self esteem", "terapia", "therapy",
            "comportamento", "behavior", "mente", "mind", "narcisista", "narcissist", "manipulacao",
            "linguagem corporal", "body language", "amor", "casal", "couple", "pareja", "namoro",
            "casamento", "saude mental", "mental health", "trauma", "empatia", "neurociencia",
            "cerebro", "brain", "inseguranca", "ciumes", "amizade", "toxic", "toxico", "limites",
            "psiquiatra", "ana beatriz", "eslen delanogare", "inconsciente", "atracao", "sinais",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "receita", "tigrinho"],
    },

    # ── ESTILO DE VIDA ─────────────────────────────────────────────────────────
    "viagens": {
        "label": "Viagens & Paisagens Paradisíacas",
        "category": "Estilo de Vida",
        "visual_universal": True,
        "hashtags": ["paisagensparadisiacas", "lugaresincriveis", "praiasparadisiacas", "maldivas", "viagens"],
        "hashtags_by_lang": {
            "pt": [
                "paisagensparadisiacas", "lugaresincriveis", "praiasparadisiacas", "maldivas",
                "fernandodenoronha", "lencoismaranhenses", "paraisosdobrasil", "viagensincriveis",
                "suica", "cachoeiras", "destinosdossonhos", "lugaresparadisiacos",
            ],
            "en": [
                "beautifuldestinations", "maldives", "borabora", "swissalps",
                "tropicalparadise", "dreamdestinations", "crystalclearwater", "hiddenparadise",
                "earthpix", "natureparadise", "traveldestinations", "paradisebeach",
            ],
            "es": [
                "paisajesparadisiacos", "lugaresparadisiacos", "playasparadisiacas", "destinosdesueno",
                "maldivas", "viajesincreibles", "naturalezaincreible", "paraiso",
            ],
        },
        "viral_queries": {
            "pt": [
                "paisagens paradisiacas",
                "lugares mais bonitos",
                "maldivas paraiso",
                "praias paradisiacas brasil",
                "fernando de noronha",
                "suica paisagens",
                "lencois maranhenses",
                "destinos dos sonhos",
            ],
            "en": [
                "maldives overwater villa",
                "swiss alps paradise",
                "most beautiful places earth",
                "tropical paradise beach",
                "bora bora crystal water",
                "amalfi coast italy",
                "iceland waterfall nature",
                "bali paradise view",
            ],
            "es": [
                "paisajes paradisiacos",
                "playas paradisiacas",
                "lugares mas hermosos mundo",
                "maldivas paraiso",
                "suiza paisajes",
                "destinos de sueno",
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
        "keywords": [
            "viagem", "viagens", "travel", "viaje", "paisagem", "paisagens", "landscape", "paisaje",
            "paraiso", "paradisiac", "paradise", "praia", "praias", "beach", "playa", "ilha", "island",
            "isla", "maldivas", "maldives", "bora bora", "noronha", "lencois", "cachoeira", "waterfall",
            "cascada", "montanha", "mountain", "alpes", "alps", "suica", "switzerland", "bali", "caribe",
            "caribbean", "grecia", "santorini", "italia", "amalfi", "japao", "japan", "islandia", "iceland",
            "noruega", "norway", "patagonia", "destino", "destination", "turismo", "tourism", "drone",
            "aerial", "scenery", "lago", "lake", "mar", "oceano", "ocean", "agua cristalina", "turquoise",
            "crystal clear", "resort", "hotel", "villa", "overwater", "trilha", "natureza", "nature",
            "lugares", "places", "cancun", "arraial", "maragogi", "bonito", "gramado", "chapada",
            "amazonia", "pantanal", "bahia", "jalapao", "dolomites", "banff", "hawaii", "tahiti", "dubai",
        ],
        "exclude_keywords": [
            "minecraft", "gta", "roblox", "fortnite", "freefire", "gameplay", "receita", "bolo",
            "futebol", "gol", "anime", "pegadinha", "tigrinho", "billetes", "dinheiro", "redes sociais te enganaram",
            "ludmilla", "numanice", "clipe oficial", "show ao vivo", "dvd",
        ],
    },
    "receitas": {
        "label": "Receitas & Culinária",
        "category": "Estilo de Vida",
        "visual_universal": False,
        "hashtags": ["receitas", "receitasfaceis", "culinaria", "sobremesa", "airfryer", "receitarapida"],
        "hashtags_by_lang": {
            "pt": ["receitas", "receitasfaceis", "sobremesa", "airfryer", "culinaria", "receitarapida", "docefacil", "bolocaseiro", "almocorapido", "lanchedatarde", "receitafit", "gastronomia"],
            "en": ["easyrecipes", "quickrecipes", "foodshorts", "airfryerrecipes", "dessertrecipe", "cookinghacks", "5minuterecipes", "streetfood", "healthyrecipes"],
            "es": ["recetasfaciles", "cocina", "recetasrapidas", "postresfaciles", "freidoradeaire", "comidacasera", "recetassaludables", "cenasrapidas"],
        },
        "viral_queries": {
            "pt": [
                "receita facil rapida",
                "sobremesa facil",
                "receita airfryer",
                "bolo facil fofinho",
                "lanche rapido facil",
                "doce de 3 ingredientes",
                "churrasco carne dicas",
                "jantar rapido delicioso",
            ],
            "en": [
                "easy quick recipe",
                "3 ingredient dessert",
                "air fryer recipe",
                "street food cooking",
                "crispy food recipe",
                "5 minute meal hack",
            ],
            "es": [
                "receta facil rapida",
                "postre facil rapido",
                "receta freidora aire",
                "cena facil deliciosa",
                "pastel facil casero",
                "comida callejera",
            ],
        },
        "dm_queries": {
            "pt": ["receita fácil rápida", "sobremesa fácil deliciosa", "bolo caseiro receita", "lanche rápido airfryer", "jantar simples receita"],
            "en": ["easy recipe quick meal", "quick dessert recipe", "air fryer recipe", "cooking hack food", "5 minute meal"],
            "es": ["receta fácil rápida", "postre rápido casero", "receta freidora de aire", "cena rápida cocina"],
        },
        "keywords": [
            "receita", "recipe", "receta", "culinaria", "cozinha", "cooking", "cook", "cocina",
            "sobremesa", "dessert", "postre", "bolo", "cake", "torta", "doce", "sweet", "chocolate",
            "airfryer", "air fryer", "lanche", "snack", "almoco", "jantar", "dinner", "lunch", "meal",
            "comida", "food", "gastronomia", "chef", "ingrediente", "ingredient", "massa", "pasta",
            "pizza", "hamburguer", "burger", "frango", "chicken", "carne", "beef", "churrasco", "bbq",
            "pao", "bread", "queijo", "cheese", "batata", "potato", "salada", "salad", "cafe da manha",
            "breakfast", "pudim", "brigadeiro", "mousse", "macarrao", "arroz", "feijao", "lasanha",
            "tapioca", "panqueca", "pancake", "brownie", "cookie", "sorvete", "ice cream", "delicia",
            "manteiga", "leite condensado", "creme", "salgado", "pastel", "coxinha", "torta", "assado", "frito",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "futebol"],
    },
    "fitness": {
        "label": "Fitness, Treino & Saúde",
        "category": "Estilo de Vida",
        "visual_universal": False,
        "hashtags": ["treino", "academia", "musculacao", "fitness", "emagrecimento", "saude"],
        "hashtags_by_lang": {
            "pt": ["treino", "academia", "musculacao", "fitnessbr", "emagrecimento", "treinoemcasa", "hipertrofia", "calistenia", "saude", "dieta", "nutricao", "corrida"],
            "en": ["fitness", "workout", "gym", "gymmotivation", "calisthenics", "fatloss", "muscle", "health", "homeworkout", "bodybuilding"],
            "es": ["fitness", "entrenamiento", "gimnasio", "salud", "ejercicio", "calistenia", "adelgazar", "musculacion"],
        },
        "viral_queries": {
            "pt": [
                "treino academia dicas",
                "treino em casa",
                "musculacao hipertrofia",
                "como emagrecer rapido",
                "treino abdomen",
                "calistenia exercicios",
                "erros na academia",
                "dieta proteina dicas",
            ],
            "en": [
                "gym workout tips",
                "calisthenics skills",
                "home workout abs",
                "muscle building tips",
                "fat loss workout",
                "gym motivation transformation",
            ],
            "es": [
                "entrenamiento gimnasio",
                "rutina en casa",
                "ejercicios abdomen",
                "calistenia trucos",
                "errores en el gym",
                "bajar de peso rutina",
            ],
        },
        "dm_queries": {
            "pt": ["treino academia hipertrofia dicas", "exercício em casa emagrecer", "musculação treino correto", "dicas saúde nutrição fitness"],
            "en": ["gym workout tips muscle", "home workout fat loss", "calisthenics training fitness", "health nutrition tips"],
            "es": ["entrenamiento gimnasio ejercicios", "rutina en casa adelgazar", "salud nutrición fitness"],
        },
        "keywords": [
            "treino", "treinar", "workout", "entrenamiento", "academia", "gym", "gimnasio",
            "fitness", "musculacao", "muscle", "musculo", "hipertrofia", "calistenia", "calisthenics",
            "exercicio", "exercise", "ejercicio", "emagrec", "fat loss", "weight loss", "adelgazar",
            "dieta", "diet", "nutricao", "nutrition", "proteina", "protein", "creatina", "whey",
            "abdomen", "abs", "gluteo", "perna", "biceps", "peito", "costas", "agachamento", "squat",
            "flexao", "pushup", "cardio", "corrida", "running", "saude", "health", "salud", "alongamento",
            "pilates", "yoga", "crossfit", "shape", "bodybuilding", "maromba", "personal trainer", "supino",
            "renato cariani", "paulo muzy", "julio balestrin", "gordura", "barriga", "queimar calorias",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "anime"],
    },
    "beleza": {
        "label": "Beleza, Moda & Skincare",
        "category": "Estilo de Vida",
        "visual_universal": False,
        "hashtags": ["maquiagem", "skincare", "beleza", "moda", "cabelos"],
        "hashtags_by_lang": {
            "pt": ["maquiagem", "skincare", "beleza", "cabelos", "moda", "lookdodia", "makeupbr", "autocuidado", "unhas", "dicasdebeleza"],
            "en": ["makeup", "skincare", "beautytips", "fashion", "hairstyle", "grwm", "ootd", "selfcare", "nails", "glowup"],
            "es": ["maquillaje", "skincare", "belleza", "moda", "peinados", "cuidadodelapiel", "outfits", "unas"],
        },
        "viral_queries": {
            "pt": [
                "truques maquiagem",
                "dicas skincare pele",
                "penteados faceis cabelo",
                "look do dia moda",
                "maquiagem rapida facil",
                "cuidados cabelo dicas",
                "unhas decoradas ideias",
                "glow up dicas beleza",
            ],
            "en": [
                "makeup hacks tutorial",
                "skincare routine glow",
                "easy hairstyle tutorial",
                "fashion outfit ideas",
                "beauty hacks viral",
                "nail art designs",
            ],
            "es": [
                "trucos maquillaje",
                "rutina skincare piel",
                "peinados faciles",
                "outfits moda mujer",
                "consejos belleza",
                "unas decoradas",
            ],
        },
        "dm_queries": {
            "pt": ["maquiagem tutorial dicas beleza", "skincare rotina pele perfeita", "penteados cabelo dicas moda", "look do dia estilo fashion"],
            "en": ["makeup tutorial beauty hacks", "skincare routine glowing skin", "hairstyle tips fashion outfit", "grwm beauty style"],
            "es": ["maquillaje tutorial consejos belleza", "skincare rutina piel", "peinados moda estilo"],
        },
        "keywords": [
            "maquiagem", "makeup", "maquillaje", "skincare", "pele", "skin", "piel", "beleza", "beauty",
            "belleza", "moda", "fashion", "look", "outfit", "ootd", "estilo", "style", "cabelo", "hair",
            "penteado", "hairstyle", "peinado", "unha", "nails", "batom", "lipstick", "base", "blush",
            "delineado", "rimel", "perfume", "fragrance", "autocuidado", "selfcare", "grwm", "glow up",
            "hidratante", "protetor solar", "sunscreen", "serum", "estetica", "sobrancelha", "roupa", "make",
            "cacho", "liso", "cronograma capilar", "gloss", "corretivo", "sombra",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "futebol"],
    },
    "faca_voce_mesmo": {
        "label": "Casa, DIY & Hacks Práticos",
        "category": "Estilo de Vida",
        "visual_universal": True,
        "hashtags": ["dicasdecasa", "diy", "organizacao", "lifehacks", "decoracao"],
        "hashtags_by_lang": {
            "pt": ["dicasdecasa", "diy", "organizacao", "decoracao", "truques", "facavocemesmo", "limpeza", "reforma", "jardinagem", "ideiascriativas"],
            "en": ["lifehacks", "diy", "homehacks", "organization", "homedecor", "cleaninghacks", "woodworking", "craftideas", "smartgadgets"],
            "es": ["trucosdecasa", "diy", "organizacion", "decoracion", "limpieza", "ideascreativas", "manualidades"],
        },
        "viral_queries": {
            "pt": [
                "dicas de casa",
                "truques geniais casa",
                "organizacao casa dicas",
                "faca voce mesmo",
                "truques limpeza casa",
                "ideias criativas diy",
                "decoracao barata diy",
                "gambiarra genial",
            ],
            "en": [
                "genius home hacks",
                "smart life hacks",
                "diy woodworking ideas",
                "home organization hacks",
                "cleaning hacks viral",
                "cool gadgets home",
            ],
            "es": [
                "trucos de casa",
                "ideas geniales hogar",
                "organizacion hogar",
                "trucos limpieza",
                "manualidades diy",
                "decoracion facil",
            ],
        },
        "dm_queries": {
            "pt": ["dicas de casa organização limpeza", "faça você mesmo diy decoração", "truques geniais casa prática", "ideias criativas artesanato reforma"],
            "en": ["genius home life hacks", "diy home decor ideas", "organization cleaning hacks", "creative crafts woodworking"],
            "es": ["trucos de casa organización", "ideas diy decoración", "limpieza consejos hogar"],
        },
        "keywords": [
            "diy", "faca voce mesmo", "hack", "hacks", "truque", "truques", "truco", "dica de casa",
            "casa", "home", "hogar", "organizacao", "organization", "organizar", "decoracao", "decor",
            "limpeza", "cleaning", "limpiar", "reforma", "renovation", "marcenaria", "woodworking",
            "ferramenta", "tool", "artesanato", "craft", "manualidades", "jardim", "garden", "planta",
            "cozinha", "quarto", "sala", "banheiro", "ideia criativa", "genial", "reaproveitar", "gambiarra",
            "conserto", "reparo", "repair", "smart", "utilidade", "achadinhos", "gadget",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "futebol"],
    },
    "pets": {
        "label": "Pets & Animais Fofos",
        "category": "Estilo de Vida",
        "visual_universal": True,
        "hashtags": ["cachorros", "gatos", "animaisfofos", "dogshorts", "catshorts"],
        "hashtags_by_lang": {
            "pt": ["cachorros", "gatos", "animaisfofos", "animaisengracados", "cachorrocaramelo", "filhotes", "gatinhos", "doguinhos", "goldenretriever", "petsbr"],
            "en": ["funnydogs", "funnycats", "cutepets", "puppies", "kittens", "dogshorts", "catshorts", "goldenretriever", "animalsdoingthings"],
            "es": ["perrosgraciosos", "gatosgraciosos", "mascotas", "animalesgraciosos", "cachorros", "gatitos", "perritos"],
        },
        "viral_queries": {
            "pt": [
                "cachorros engracados",
                "gatos engracados",
                "cachorro caramelo",
                "filhotes fofos",
                "golden retriever fofo",
                "gatinhos engracados",
                "animais fofos",
                "caes inteligentes",
            ],
            "en": [
                "funny dogs shorts",
                "funny cats shorts",
                "cute golden retriever",
                "adorable puppies kittens",
                "smart dogs funny",
                "cats being funny",
            ],
            "es": [
                "perros graciosos",
                "gatos divertidos",
                "cachorros tiernos",
                "gatitos graciosos",
                "mascotas divertidas",
            ],
        },
        "dm_queries": {
            "pt": ["cachorros engraçados fofos", "gatos engraçados fofos", "animais fofos filhotes pets", "doguinhos gatinhos momentos"],
            "en": ["funny dogs cute puppies", "funny cats cute kittens", "adorable pets animals", "hilarious dog cat moments"],
            "es": ["perros graciosos tiernos", "gatos divertidos gatitos", "mascotas adorables animales"],
        },
        "keywords": [
            "pet", "pets", "cachorro", "cachorros", "dog", "dogs", "perro", "cao", "caes", "doguinho",
            "puppy", "puppies", "filhote", "gato", "gatos", "cat", "cats", "gatinho", "kitten", "kittens",
            "animal", "animais", "animals", "golden", "husky", "bulldog", "poodle", "shih tzu", "caramelo",
            "pitbull", "labrador", "pastor alemao", "pinscher", "salsicha", "papagaio", "calopsita",
            "hamster", "coelho", "veterinario", "adestramento", "racao", "mascotas", "fofo", "cute",
            "adorable", "patinha", "latindo", "miando", "meow", "bark",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "bts", "kpop", "novio", "picante"],
    },

    # ── CONHECIMENTO & FINANÇAS ────────────────────────────────────────────────
    "financas": {
        "label": "Finanças, Dinheiro & Investimentos",
        "category": "Conhecimento & Finanças",
        "visual_universal": False,
        "hashtags": ["financas", "investimentos", "educacaofinanceira", "dinheiro", "empreendedorismo"],
        "hashtags_by_lang": {
            "pt": ["financas", "investimentos", "educacaofinanceira", "dinheiro", "rendapassiva", "empreendedorismo", "dividendos", "economizar", "riqueza", "negocios"],
            "en": ["personalfinance", "investing", "money", "wealth", "passiveincome", "entrepreneurship", "stockmarket", "financialfreedom", "business"],
            "es": ["finanzas", "inversiones", "dinero", "educacionfinanciera", "emprendimiento", "ingresospasivos", "negocios", "ahorro"],
        },
        "viral_queries": {
            "pt": [
                "educacao financeira",
                "como investir dinheiro",
                "dicas financas",
                "como ficar rico",
                "renda passiva dividendos",
                "empreendedorismo negocios",
                "como economizar dinheiro",
                "erros financeiros",
            ],
            "en": [
                "personal finance tips",
                "investing money advice",
                "wealth building habits",
                "passive income ideas",
                "entrepreneur business tips",
                "money mistakes avoid",
            ],
            "es": [
                "educacion financiera",
                "como invertir dinero",
                "finanzas personales",
                "emprendimiento negocios",
                "como ahorrar dinero",
                "ingresos pasivos",
            ],
        },
        "dm_queries": {
            "pt": ["educação financeira investimentos dicas", "como economizar dinheiro renda extra", "dividendos bolsa valores iniciantes", "empreendedorismo negócios lucro"],
            "en": ["personal finance investing tips", "passive income wealth building", "stock market money advice", "entrepreneurship business tips"],
            "es": ["finanzas personales inversiones", "como ahorrar dinero ingresos", "emprendimiento negocios éxito"],
        },
        "keywords": [
            "financa", "finance", "dinheiro", "money", "dinero", "investimento", "invest", "inversion",
            "renda", "income", "dividendo", "dividend", "acao", "acoes", "stocks", "bolsa", "tesouro",
            "cdb", "selic", "fii", "cripto", "bitcoin", "economia", "economizar", "poupar", "saving",
            "ahorro", "rico", "riqueza", "wealth", "milionario", "millionaire", "empreendedor",
            "entrepreneur", "negocio", "business", "lucro", "profit", "vendas", "marketing", "credito",
            "cartao", "divida", "salario", "aposentadoria", "liberdade financeira", "financial", "centavo",
            "patrimonio", "juros compostos", "primo rico", "barsi", "poupanca", "imposto", "empresa",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "anime", "tigrinho", "fortune tiger", "bet365", "blaze"],
    },
    "tecnologia": {
        "label": "Tecnologia & IA",
        "category": "Conhecimento & Finanças",
        "visual_universal": False,
        "hashtags": ["tecnologia", "inteligenciaartificial", "dicasdecelular", "dicasiphone", "gadgets"],
        "hashtags_by_lang": {
            "pt": ["tecnologia", "inteligenciaartificial", "dicasdecelular", "truquesandroid", "dicasiphone", "ferramentasia", "gadgets", "setupgamer", "programacao", "inovacao"],
            "en": ["techshorts", "aitools", "techfacts", "iphonetips", "androidtips", "coolgadgets", "futuretech", "codinglife", "techhacks"],
            "es": ["tecnologia", "inteligenciaartificial", "trucoscelular", "herramientasIA", "gadgets", "trucosiphone", "androidtrucos"],
        },
        "viral_queries": {
            "pt": [
                "dicas de celular",
                "truques iphone",
                "ferramentas ia",
                "inteligencia artificial",
                "truques android",
                "dicas whatsapp",
                "gadgets incriveis",
                "sites secretos ia",
            ],
            "en": [
                "cool tech gadgets",
                "ai tools useful",
                "iphone hidden tricks",
                "android tips tricks",
                "future technology robots",
                "useful websites tech",
            ],
            "es": [
                "trucos celular",
                "trucos iphone",
                "herramientas ia",
                "inteligencia artificial",
                "gadgets increibles",
                "trucos whatsapp",
            ],
        },
        "dm_queries": {
            "pt": ["tecnologia celular dicas", "inteligência artificial ferramentas", "truques smartphone android iphone", "gadgets incríveis novidades tech"],
            "en": ["tech ai tools tips", "cool gadgets review", "smartphone tricks iphone android", "future technology innovation"],
            "es": ["tecnología inteligencia artificial", "trucos celular android iphone", "gadgets increíbles apps"],
        },
        "keywords": [
            "tecnologia", "tech", "technology", "inteligencia artificial", "artificial intelligence",
            "chatgpt", "gemini", "openai", "claude", "celular", "smartphone", "iphone", "android",
            "samsung", "apple", "xiaomi", "windows", "notebook", "laptop", "pc", "computador",
            "gadget", "gadgets", "aplicativo", "app", "apps", "software", "programacao", "coding",
            "python", "javascript", "robo", "robot", "inovacao", "hardware", "gpu", "processador",
            "whatsapp", "wifi", "bateria", "camera", "setup", "teclado", "monitor", "futuro", "site",
            "ferramenta", "tela", "carregador", "alexa", "drone", "tesla", "elon musk",
        ],
        "exclude_keywords": ["receita de bolo", "futebol gol", "novela", "tigrinho"],
    },
    "curiosidades": {
        "label": "Curiosidades & Mistérios",
        "category": "Conhecimento & Finanças",
        "visual_universal": False,
        "hashtags": ["curiosidades", "vocesabia", "fatosdesconhecidos", "misterios", "ciencia"],
        "hashtags_by_lang": {
            "pt": ["vocesabia", "fatosdesconhecidos", "curiosidades", "misterios", "ciencia", "espaco", "universo", "fatos", "segredos", "curiosidadesdomundo"],
            "en": ["didyouknow", "funfacts", "mindblowingfacts", "sciencefacts", "mysteries", "spacefacts", "interestingfacts", "unexplained", "weirdfacts"],
            "es": ["sabiasque", "datoscuriosos", "curiosidades", "misterios", "ciencia", "datossorprendentes", "espacio", "universo"],
        },
        "viral_queries": {
            "pt": [
                "voce sabia curiosidades",
                "fatos curiosos",
                "misterios do mundo",
                "curiosidades incriveis",
                "fatos desconhecidos",
                "curiosidades espaco universo",
                "curiosidades ciencia",
                "coisas que voce nao sabia",
            ],
            "en": [
                "mind blowing facts",
                "did you know facts",
                "unexplained mysteries",
                "space universe facts",
                "science experiments cool",
                "weird true facts",
            ],
            "es": [
                "sabias que datos",
                "curiosidades increibles",
                "misterios del mundo",
                "datos curiosos ciencia",
                "datos del universo",
                "cosas que no sabias",
            ],
        },
        "dm_queries": {
            "pt": ["curiosidades incríveis você sabia", "mistérios do mundo fatos reais", "ciência espaço universo curiosidades", "fatos desconhecidos impressionantes"],
            "en": ["mind blowing facts did you know", "unexplained mysteries science facts", "space universe amazing facts", "weird true facts"],
            "es": ["curiosidades sorprendentes sabías que", "misterios del mundo datos curiosos", "ciencia espacio universo"],
        },
        "keywords": [
            "curiosidade", "curious", "curioso", "voce sabia", "did you know", "sabias que",
            "fato", "fatos", "fact", "facts", "dato", "misterio", "mystery", "misterios",
            "ciencia", "science", "espaco", "space", "universo", "universe", "planeta", "nasa",
            "segredo", "secret", "incrivel", "mind blowing", "descoberta", "discovery", "experimento",
            "experiment", "fisica", "quimica", "biologia", "oceano profundo", "antartida", "piramide",
            "enigma", "explicacao", "como funciona", "how it works", "por que", "verdade", "mito",
            "nao sabia", "recorde", "bizarro", "estranho", "fenomeno", "buraco negro", "terra", "corpo humano",
            "cerebro", "japao", "coreia", "mundo",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "senorita", "novio", "gracioso", "chiste"],
    },
    "historia": {
        "label": "História & Civilizações",
        "category": "Conhecimento & Finanças",
        "visual_universal": False,
        "hashtags": ["historia", "historiaantiga", "imperioromano", "arqueologia", "historiadobrasil"],
        "hashtags_by_lang": {
            "pt": ["historia", "historiaantiga", "imperioromano", "egitoantigo", "arqueologia", "guerramundial", "historiadobrasil", "fatosdehistoria", "idademedia", "civilizacoes"],
            "en": ["history", "ancienthistory", "romanempire", "ancientegypt", "archaeology", "worldhistory", "historyfacts", "medieval", "ww2history"],
            "es": ["historia", "historiaantigua", "imperioromano", "egiptoantiguo", "arqueologia", "datosdehistoria", "civilizaciones"],
        },
        "viral_queries": {
            "pt": [
                "curiosidades historia",
                "imperio romano historia",
                "egito antigo piramides",
                "historia do brasil",
                "segunda guerra fatos",
                "idade media curiosidades",
                "descobertas arqueologia",
                "civilizacoes antigas",
            ],
            "en": [
                "ancient history facts",
                "roman empire facts",
                "ancient egypt secrets",
                "ww2 history facts",
                "medieval history crazy",
                "archaeology discoveries",
            ],
            "es": [
                "datos de historia",
                "imperio romano historia",
                "egipto antiguo misterios",
                "edad media datos",
                "arqueologia descubrimientos",
                "segunda guerra mundial",
            ],
        },
        "dm_queries": {
            "pt": ["história antiga império romano egito", "fatos históricos arqueologia descobertas", "história do Brasil curiosidades", "civilizações antigas mistérios"],
            "en": ["ancient history roman empire egypt", "archaeology discoveries history facts", "medieval history civilizations", "world history documentaries"],
            "es": ["historia antigua imperio romano egipto", "arqueología descubrimientos historia", "civilizaciones antiguas datos"],
        },
        "keywords": [
            "historia", "history", "historico", "historical", "antigo", "ancient", "roma", "romano",
            "roman", "egito", "egypt", "farao", "pharaoh", "piramide", "grecia", "greek", "esparta",
            "sparta", "viking", "medieval", "idade media", "guerra", "war", "batalha", "battle",
            "imperio", "empire", "rei", "rainha", "arqueologia", "archaeology", "civilizacao",
            "civilization", "maia", "asteca", "inca", "samurai", "napoleao", "cleopatra", "cesar",
            "seculo", "century", "dinastia", "descobrimento", "colonia", "imperador", "templo",
            "gladiador", "castelo", "soldado", "exercito", "mumia", "hitler", "stalin", "dom pedro",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "receita"],
    },
    "natureza": {
        "label": "Natureza Selvagem & Vida Animal",
        "category": "Conhecimento & Finanças",
        "visual_universal": True,
        "hashtags": ["vidaselvagem", "natureza", "wildlife", "animaisselvagens", "oceano"],
        "hashtags_by_lang": {
            "pt": ["vidaselvagem", "animaisselvagens", "natureza", "oceano", "tubarao", "leao", "floresta", "documentario", "aves", "planeta"],
            "en": ["wildlife", "wildanimals", "nature", "nationalgeographic", "oceanlife", "predators", "animalplanet", "safari", "naturelovers"],
            "es": ["vidasalvaje", "animalessalvajes", "naturaleza", "oceano", "selva", "documental", "fauna"],
        },
        "viral_queries": {
            "pt": [
                "vida selvagem animais",
                "animais selvagens predadores",
                "oceano profundo tubarao",
                "leao onca natureza",
                "baleia mar oceano",
                "cobra crocodilo natureza",
                "mundo animal incrivel",
                "aves rapina aguia",
            ],
            "en": [
                "wildlife animals amazing",
                "wild predators nature",
                "deep ocean sharks whales",
                "african safari lions",
                "rare wild animals",
                "eagle owl hunting wildlife",
            ],
            "es": [
                "vida salvaje animales",
                "depredadores naturaleza",
                "oceano tiburon ballena",
                "animales salvajes increibles",
                "selva fauna documental",
            ],
        },
        "dm_queries": {
            "pt": ["vida selvagem animais natureza 4k", "predadores natureza documentário", "vida marinha oceano tubarão baleia", "floresta amazônica fauna brasileira"],
            "en": ["wildlife nature animals 4k", "wild predators safari documentary", "ocean marine life whales sharks", "amazing wild animals earth"],
            "es": ["vida salvaje animales naturaleza 4k", "depredadores fauna documental", "vida marina océano ballenas"],
        },
        "keywords": [
            "natureza", "nature", "naturaleza", "selvagem", "wild", "wildlife", "salvaje",
            "animal", "animals", "animais", "fauna", "flora", "leao", "lion", "tigre", "tiger",
            "onca", "jaguar", "lobo", "wolf", "urso", "bear", "aguia", "eagle", "tubarao", "shark",
            "baleia", "whale", "golfinho", "dolphin", "cobra", "snake", "crocodilo", "elefante",
            "elephant", "gorila", "macaco", "floresta", "forest", "selva", "jungle", "amazonia",
            "safari", "oceano", "ocean", "marinho", "recife", "coral", "vulcao", "volcano", "predador",
            "orca", "leopardo", "guepardo", "jacare", "sucuri", "falcao", "coruja", "polvo", "arraia",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "receita"],
    },

    # ── ENTRETENIMENTO ─────────────────────────────────────────────────────────
    "memes": {
        "label": "Memes & Humor",
        "category": "Entretenimento",
        "visual_universal": False,
        "hashtags": ["memesbr", "humorbrasil", "memesbrasil", "comediabr", "engracado"],
        "hashtags_by_lang": {
            "pt": ["memesbr", "humorbrasil", "memesbrasil", "humorbr", "comediabr", "zueira", "engracado", "standupbr", "videosengracados", "pegadinha"],
            "en": ["funnyshorts", "memesdaily", "relatablememes", "comedyshorts", "trynottolaugh", "dankmemes", "prankshorts", "funnymoments"],
            "es": ["memeslatinos", "humorlatino", "comedia", "risas", "videosgraciosos", "chistes", "bromas"],
        },
        "viral_queries": {
            "pt": [
                "memes brasil",
                "videos engracados brasil",
                "humor brasil comedia",
                "tente nao rir brasil",
                "standup comedia brasil",
                "pica pau memes",
                "pegadinhas engracadas",
                "casal humor comedia",
            ],
            "en": [
                "try not to laugh",
                "funny moments shorts",
                "comedy skit hilarious",
                "relatable funny memes",
                "hilarious prank shorts",
                "standup comedy clip",
            ],
            "es": [
                "memes graciosos",
                "videos de risa",
                "comedia humor latino",
                "bromas pesadas risas",
                "standup comedia",
                "chistes cortos",
            ],
        },
        "dm_queries": {
            "pt": ["memes engraçados brasil", "vídeos engraçados humor", "pegadinha comédia curta", "standup humor brasileiro"],
            "en": ["funny memes try not to laugh", "comedy skits hilarious", "funny moments fails", "prank comedy shorts"],
            "es": ["memes graciosos videos de risa", "bromas divertidas comedia", "humor latino chistes"],
        },
        "keywords": [
            "meme", "memes", "humor", "comedia", "comedy", "engracado", "engracados", "funny",
            "hilarious", "gracioso", "risa", "risada", "laugh", "zueira", "pegadinha", "prank",
            "broma", "standup", "piada", "joke", "chiste", "fail", "fails", "trolagem", "troll",
            "comico", "parodia", "parody", "satira", "esquete", "skit", "rindo", "kkkk", "lol",
            "pica pau", "chaves", "casal", "sogra", "marido", "esposa", "tente nao rir", "zoando",
            "whindersson", "tirullipa", "afonso padilha", "thiago ventura", "bruna louise", "rodrigo marques",
        ],
        "exclude_keywords": ["pregacao", "sermon", "aula completa", "tutorial python", "tigrinho"],
    },
    "filmes": {
        "label": "Filmes & Cinema",
        "category": "Entretenimento",
        "visual_universal": False,
        "hashtags": ["filmes", "cenasdefilmes", "dicasdefilmes", "resumodefilmes", "cinema"],
        "hashtags_by_lang": {
            "pt": ["cenasdefilmes", "filmes", "dicasdefilmes", "resumodefilmes", "curiosidadesdecinema", "filmesnetflix", "filmesdeacao", "filmesdeterror", "cortesdefilmes", "cinema"],
            "en": ["moviescenes", "moviefacts", "movierecap", "filmclips", "cinema", "bestmovies", "horrormovies", "actionmovies", "hollywood"],
            "es": ["escenasdepeliculas", "peliculas", "resumendepeliculas", "datosdecine", "cine", "peliculasnetflix", "recomendacionesdecine"],
        },
        "viral_queries": {
            "pt": [
                "cenas de filmes",
                "resumo de filmes",
                "dicas de filmes",
                "curiosidades filmes",
                "filmes de acao cenas",
                "filmes de terror cenas",
                "detalhes em filmes",
                "bastidores cinema",
            ],
            "en": [
                "best movie scenes",
                "movie details you missed",
                "movie recap thriller",
                "iconic film scenes",
                "movie behind the scenes",
                "horror movie scenes",
            ],
            "es": [
                "escenas de peliculas",
                "resumen de peliculas",
                "curiosidades de cine",
                "mejores peliculas",
                "detalles en peliculas",
            ],
        },
        "dm_queries": {
            "pt": ["filmes cinema melhores cenas", "curiosidades filmes resumo", "dicas de filmes ação suspense", "bastidores cinema hollywood"],
            "en": ["best movie scenes clips", "movie facts cinema trivia", "movie recap film breakdown", "hollywood behind the scenes"],
            "es": ["mejores escenas películas cine", "curiosidades cine resumen películas", "recomendaciones películas"],
        },
        "keywords": [
            "filme", "filmes", "movie", "movies", "pelicula", "peliculas", "cinema", "cine", "film",
            "cena", "cenas", "scene", "escena", "trailer", "hollywood", "ator", "actor", "atriz",
            "diretor", "director", "oscar", "netflix", "marvel", "dc", "batman", "spiderman", "homem aranha",
            "vingadores", "coringa", "john wick", "velozes", "terror", "horror", "suspense", "acao", "action",
            "ficcao", "scifi", "resumo", "recap", "bastidores", "easter egg", "climax", "protagonista",
            "vilao", "saga", "trilogia", "harry potter", "senhor dos aneis", "star wars", "avatar", "titanic",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "receita"],
    },
    "series": {
        "label": "Séries & Doramas",
        "category": "Entretenimento",
        "visual_universal": False,
        "hashtags": ["series", "dorama", "cortesdeseries", "netflixbrasil", "kdrama"],
        "hashtags_by_lang": {
            "pt": ["cortesdeseries", "dorama", "series", "dicasdeseries", "netflixbrasil", "kdrama", "seriesnetflix", "cenasdeseries", "hbomax", "primevideo"],
            "en": ["tvshows", "seriesclips", "kdrama", "netflixseries", "tvscenes", "bestseries", "showrecap", "bingewatch"],
            "es": ["escenasdeseries", "doramas", "seriesnetflix", "series", "kdramas", "cortesdeseries", "recomendacionesdeseries"],
        },
        "viral_queries": {
            "pt": [
                "cenas de series",
                "dorama cenas romanticas",
                "cortes de series",
                "dicas de series netflix",
                "kdrama cenas",
                "breaking bad cenas",
                "peaky blinders cenas",
                "the boys cenas",
            ],
            "en": [
                "best tv show scenes",
                "kdrama romantic scenes",
                "netflix series clips",
                "breaking bad iconic scene",
                "stranger things scenes",
                "tv show moments",
            ],
            "es": [
                "escenas de series",
                "doramas escenas",
                "series netflix cortes",
                "kdrama momentos",
                "mejores series escenas",
            ],
        },
        "dm_queries": {
            "pt": ["séries netflix melhores cenas", "dorama kdrama cenas emocionantes", "dicas de séries cortes", "séries suspense drama"],
            "en": ["tv series best scenes clips", "kdrama netflix clips", "best tv show moments", "series recap breakdown"],
            "es": ["mejores series escenas netflix", "doramas kdramas escenas", "recomendaciones series"],
        },
        "keywords": [
            "serie", "series", "dorama", "doramas", "kdrama", "k-drama", "netflix", "hbo", "prime video",
            "disney+", "temporada", "season", "episodio", "episode", "capitulo", "tv show", "sitcom",
            "novela", "stranger things", "breaking bad", "game of thrones", "the boys", "bridgerton",
            "squid game", "round 6", "peaky blinders", "greys anatomy", "friends", "the office", "elenco",
            "la casa de papel", "supernatural", "sobrenatural", "the walking dead", "vikings", "euphoria",
            "wandinha", "wednesday", "suits", "house md", "dexter", "prison break",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "receita"],
    },
    "anime": {
        "label": "Anime & Edits",
        "category": "Entretenimento",
        "visual_universal": True,
        "hashtags": ["animeedit", "animebr", "animes", "jujutsukaisen", "onepiece"],
        "hashtags_by_lang": {
            "pt": ["animebr", "animesbrasil", "animeedit", "narutobr", "onepiecebr", "jujutsukaisen", "dragonballbr", "cenasdeanime", "otakubr", "manga"],
            "en": ["animeedit", "animeshorts", "anime", "amvedit", "sololeveling", "jujutsukaisen", "onepiece", "demonslayer", "animemoments"],
            "es": ["animeedit", "animeespañol", "animes", "escenasdeanime", "dragonball", "onepiecelatino", "amvanime", "otakulatino"],
        },
        "viral_queries": {
            "pt": [
                "anime edit epico",
                "cenas de anime",
                "dragon ball luta",
                "naruto edit cenas",
                "one piece edit",
                "jujutsu kaisen edit",
                "solo leveling cenas",
                "curiosidades anime",
            ],
            "en": [
                "anime edit 4k",
                "solo leveling edit",
                "jujutsu kaisen gojo",
                "one piece gear 5",
                "demon slayer fight",
                "dragon ball edit",
                "anime cold moments",
            ],
            "es": [
                "anime edit epico",
                "escenas de anime",
                "dragon ball pelea",
                "one piece momentos",
                "jujutsu kaisen edit",
            ],
        },
        "dm_queries": {
            "pt": ["anime edit cenas épicas", "curiosidades anime mangá brasil", "naruto one piece jujutsu dragon ball", "melhores lutas anime"],
            "en": ["anime edit amv epic fight", "solo leveling jujutsu kaisen one piece", "best anime moments scenes"],
            "es": ["anime español escenas épicas edit", "dragon ball one piece naruto curiosidades"],
        },
        "keywords": [
            "anime", "animes", "manga", "otaku", "amv", "naruto", "sasuke", "itachi", "madara",
            "one piece", "luffy", "zoro", "sanji", "dragon ball", "goku", "vegeta", "gohan", "frieza",
            "jujutsu", "gojo", "sukuna", "yuji", "demon slayer", "tanjiro", "nezuko", "kimetsu",
            "solo leveling", "jinwoo", "attack on titan", "shingeki", "levi", "eren", "bleach", "ichigo",
            "hunter x hunter", "gon", "killua", "chainsaw man", "my hero academia", "death note",
            "fullmetal", "berserk", "boruto", "shonen", "isekai", "cosplay", "dublado", "crunchyroll",
            "studio ghibli", "pokemon", "cavaleiros do zodiaco", "yu yu hakusho", "edit",
        ],
        "exclude_keywords": ["receita", "futebol", "pregacao"],
    },
    "nostalgia": {
        "label": "Retrô / Nostalgia 80/90/2000",
        "category": "Entretenimento",
        "visual_universal": False,
        "hashtags": ["nostalgia", "anos90", "anos2000", "anos80", "infancia90"],
        "hashtags_by_lang": {
            "pt": ["anos90", "anos2000", "nostalgiabr", "infancia90", "anos80", "velhostempos", "tuneldotempo", "nostalgia", "tvglobinho", "saudade"],
            "en": ["90snostalgia", "80snostalgia", "2000snostalgia", "90skids", "retroaesthetic", "vhsaesthetic", "childhoodmemories", "y2knostalgia"],
            "es": ["nostalgia90s", "anos90", "anos80", "anos2000", "infancia90", "recuerdos90s", "retro"],
        },
        "viral_queries": {
            "pt": [
                "nostalgia anos 90",
                "infancia anos 90 brasil",
                "anos 2000 nostalgia brasil",
                "tv globinho desenhos",
                "brinquedos anos 90",
                "comerciais antigos anos 90",
                "jogos ps2 nostalgia",
                "coisas anos 80 90",
            ],
            "en": [
                "90s kids nostalgia",
                "2000s childhood memories",
                "80s retro nostalgia",
                "90s commercials cartoons",
                "ps2 gaming nostalgia",
                "y2k throwback memories",
            ],
            "es": [
                "nostalgia anos 90",
                "infancia anos 90",
                "recuerdos anos 2000",
                "caricaturas anos 90",
                "juguetes anos 90",
            ],
        },
        "dm_queries": {
            "pt": ["nostalgia anos 90 infância Brasil", "comerciais antigos anos 80 90", "brinquedos antigos desenhos anos 90 2000", "túnel do tempo velhos tempos"],
            "en": ["90s nostalgia childhood memories", "80s retro commercials vhs", "2000s y2k nostalgia throwback", "90s kids toys cartoons"],
            "es": ["nostalgia años 90 infancia", "comerciales antiguos años 80 90", "recuerdos años 2000 retro"],
        },
        "keywords": [
            "nostalgia", "retro", "vintage", "anos 80", "anos 90", "anos 2000", "80s", "90s", "2000s",
            "y2k", "infancia", "childhood", "velhos tempos", "tunel do tempo", "throwback", "saudade",
            "vhs", "fita k7", "cassete", "locadora", "fliperama", "arcade", "super nintendo", "mega drive",
            "ps1", "ps2", "playstation 2", "tamagotchi", "tazo", "chaves", "tv globinho", "tv colosso",
            "castelo ratimbum", "orkut", "msn", "lan house", "comercial antigo", "antigamente", "classico",
            "desenho antigo", "brinquedo antigo", "pica pau", "tom e jerry", "dragon ball z", "bom dia e cia",
            "xuxa", "eliana", "cd", "dvd", "nokia", "orelhao", "ficha", "video game antigo",
        ],
        "exclude_keywords": ["fortnite", "freefire", "valorant", "snow"],
    },
    "musica": {
        "label": "Música, Shows & Acústico",
        "category": "Entretenimento",
        "visual_universal": True,
        "hashtags": ["musica", "coverbr", "vozeviolao", "cantando", "piano"],
        "hashtags_by_lang": {
            "pt": ["vozeviolao", "coverbr", "cantando", "violao", "musica", "sertanejo", "mpb", "rockbr", "piano", "acustico"],
            "en": ["singing", "streetmusician", "guitar", "piano", "acousticcover", "vocalist", "livemusic", "violin", "musicshorts"],
            "es": ["cantando", "guitarra", "coveracustico", "musica", "piano", "envivo", "concierto"],
        },
        "viral_queries": {
            "pt": [
                "cantor de rua talento",
                "voz e violao cover",
                "cantando ao vivo incrivel",
                "solo guitarra violao",
                "sertanejo acustico moda",
                "piano tocando na rua",
                "voz impressionante show",
                "rock classico ao vivo",
            ],
            "en": [
                "street musician amazing voice",
                "public piano performance",
                "incredible vocal live",
                "guitar solo viral",
                "acoustic cover goosebumps",
                "violin street performance",
            ],
            "es": [
                "cantante callejero voz",
                "cover acustico guitarra",
                "piano en la calle",
                "voz increible en vivo",
                "concierto momento epico",
            ],
        },
        "dm_queries": {
            "pt": ["voz e violão cover acústico incrível", "cantor de rua talento voz impressionante", "solo guitarra piano música ao vivo", "clássicos música brasileira show"],
            "en": ["amazing street musician singing live", "acoustic guitar piano cover live", "incredible vocal performance concert", "music talent surprise crowd"],
            "es": ["cantante callejero voz increíble", "guitarra acústica piano cover en vivo", "música concierto talento"],
        },
        "keywords": [
            "musica", "music", "song", "cancion", "cantor", "cantora", "singer", "singing", "cantando",
            "voz", "vocal", "voice", "violao", "guitar", "guitarra", "piano", "bateria", "drums",
            "violino", "violin", "saxofone", "acustico", "acoustic", "cover", "show", "concert",
            "ao vivo", "live", "banda", "band", "rock", "pop", "jazz", "blues", "mpb", "sertanejo",
            "pagode", "samba", "orquestra", "melodia", "riff", "solo", "palco", "plateia", "talento",
            "microfone", "coral", "dueto", "modao", "arranjo", "tocar", "tocando",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "receita"],
    },

    # ── ESPORTES & MOTORES ─────────────────────────────────────────────────────
    "futebol": {
        "label": "Futebol & Esportes",
        "category": "Esportes & Motores",
        "visual_universal": True,
        "hashtags": ["futebol", "gols", "dribles", "neymar", "futebolbrasileiro"],
        "hashtags_by_lang": {
            "pt": ["futebol", "futebolbrasileiro", "gols", "dribles", "neymar", "cr7", "messi", "brasileirao", "championsleague", "lances", "futsal"],
            "en": ["football", "soccer", "goals", "skills", "championsleague", "messi", "ronaldo", "nba", "basketball", "sports", "ufc"],
            "es": ["futbol", "goles", "regates", "championsleague", "messi", "cristianoronaldo", "deportes", "jugadas"],
        },
        "viral_queries": {
            "pt": [
                "dribles neymar futebol",
                "golacos futebol",
                "lances incriveis futebol",
                "futebol brasileiro gols",
                "cristiano ronaldo gols",
                "messi dribles gols",
                "futsal dribles humilhantes",
                "defesas impossiveis goleiro",
            ],
            "en": [
                "football crazy skills",
                "unbelievable goals football",
                "messi ronaldo neymar",
                "goalkeeper impossible saves",
                "nba crazy dunks",
                "ufc knockout highlights",
                "football respect moments",
            ],
            "es": [
                "goles increibles futbol",
                "regates humillantes futbol",
                "messi cristiano neymar",
                "atajadas imposibles portero",
                "jugadas epicas futbol",
            ],
        },
        "dm_queries": {
            "pt": ["futebol golaços dribles incríveis", "melhores lances futebol brasileiro champions", "futsal habilidades gols bonitos", "esportes momentos épicos"],
            "en": ["football best goals skills highlights", "soccer unbelievable moments champions", "basketball nba sports epic plays", "ufc boxing sports highlights"],
            "es": ["fútbol mejores goles regates", "jugadas increíbles fútbol champions", "deportes momentos épicos"],
        },
        "keywords": [
            "futebol", "football", "soccer", "futbol", "gol", "gols", "goal", "goals", "golaco",
            "drible", "dribles", "skills", "regate", "neymar", "messi", "ronaldo", "cr7", "mbappe",
            "vini jr", "ronaldinho", "pele", "haaland", "yamal", "champions", "brasileirao", "libertadores",
            "selecao", "flamengo", "corinthians", "palmeiras", "sao paulo", "gremio", "cruzeiro", "santos",
            "real madrid", "barcelona", "futsal", "goleiro", "goalkeeper", "defesa", "penalti", "falta",
            "estadio", "esporte", "sport", "sports", "basquete", "nba", "volei", "tenis", "ufc", "mma",
            "boxe", "atletismo", "olimpiadas", "copa", "chute", "caneta", "chapeu",
        ],
        "exclude_keywords": ["receita", "maquiagem", "skincare", "pregacao"],
    },
    "carros": {
        "label": "Carros, Motos & Superesportivos",
        "category": "Esportes & Motores",
        "visual_universal": True,
        "hashtags": ["supercarros", "carros", "motos", "drift", "porsche"],
        "hashtags_by_lang": {
            "pt": ["supercarros", "carros", "motos", "drift", "porsche", "ferrari", "carrosrebaixados", "motovlog", "f1", "tuning", "oficina"],
            "en": ["supercars", "cars", "drift", "porsche", "ferrari", "lamborghini", "jdm", "motorcycles", "f1", "carspotting", "exhaustsound"],
            "es": ["superdeportivos", "autos", "motos", "drift", "ferrari", "porsche", "coches", "tuning", "formula1"],
        },
        "viral_queries": {
            "pt": [
                "supercarros ronco motor",
                "carros esportivos acelerando",
                "drift carros insano",
                "motos esportivas acelerando",
                "porsche ferrari brasil",
                "restauracao carros antigos",
                "carros luxo supercarros",
                "formula 1 ultrapassagem",
            ],
            "en": [
                "supercars exhaust sound",
                "lamborghini ferrari porsche",
                "insane car drift",
                "superbike exhaust acceleration",
                "jdm supra gtr sound",
                "classic car restoration",
                "formula 1 overtake",
            ],
            "es": [
                "superdeportivos sonido motor",
                "autos deportivos drift",
                "motos deportivas velocidad",
                "ferrari lamborghini porsche",
                "restauracion autos",
            ],
        },
        "dm_queries": {
            "pt": ["supercarros ronco motor aceleração", "carros esportivos drift tuning", "motos esportivas alta cilindrada", "carros clássicos restauração oficina"],
            "en": ["supercars exhaust sound acceleration", "drift jdm sports cars 4k", "superbike motorcycle racing", "classic car restoration"],
            "es": ["superdeportivos sonido motor aceleración", "autos deportivos drift tuning", "motos deportivas velocidad"],
        },
        "keywords": [
            "carro", "carros", "car", "cars", "auto", "autos", "coche", "supercarro", "supercar",
            "moto", "motos", "motorcycle", "superbike", "motovlog", "ferrari", "lamborghini", "porsche",
            "bugatti", "mclaren", "bmw", "mercedes", "audi", "mustang", "camaro", "gtr", "supra",
            "skyline", "jdm", "drift", "turbo", "v8", "v10", "v12", "motor", "engine", "ronco",
            "exhaust", "aceleracao", "velocidade", "f1", "formula 1", "corrida", "racing", "pista",
            "tuning", "oficina", "mecanica", "restauracao", "ducati", "kawasaki", "yamaha", "honda",
            "harley", "rebaixado", "som automotivo", "pickup", "4x4", "offroad", "civic", "golf", "opala",
        ],
        "exclude_keywords": ["receita", "maquiagem", "pregacao", "minecraft", "roblox", "susto", "broma"],
    },
    "gaming": {
        "label": "Gaming & Clips",
        "category": "Esportes & Motores",
        "visual_universal": True,
        "hashtags": ["gamingbr", "clipsbr", "minecraftbr", "gtarp", "freefire"],
        "hashtags_by_lang": {
            "pt": ["gamingbr", "minecraftbr", "gtarp", "freefire", "valorantbr", "fortnitebr", "clipsbr", "jogos", "gamerbr", "jogadas"],
            "en": ["gamingclips", "gamingshorts", "minecraftshorts", "valorantclips", "fortniteclips", "gtaclips", "epicgaming", "proplays"],
            "es": ["clipsgaming", "gamingespañol", "minecraft", "freefirelatam", "fortnite", "videojuegos", "jugadasepicas"],
        },
        "viral_queries": {
            "pt": [
                "minecraft curiosidades",
                "gta rp momentos engracados",
                "jogadas epicas jogos",
                "free fire jogadas",
                "valorant clutch brasil",
                "gta 5 momentos insanos",
                "fortnite jogadas epicas",
                "curiosidades games",
            ],
            "en": [
                "epic gaming clips",
                "minecraft crazy moments",
                "gta 5 funny moments",
                "valorant insane clutch",
                "fortnite pro plays",
                "gaming details realistic",
                "cs2 insane ace",
            ],
            "es": [
                "jugadas epicas videojuegos",
                "minecraft curiosidades",
                "gta 5 momentos graciosos",
                "free fire jugadas",
                "fortnite mejores jugadas",
            ],
        },
        "dm_queries": {
            "pt": ["jogos gameplay melhores jogadas", "clips gamer brasil pro play", "minecraft gta rp valorant clips", "fortnite free fire highlights"],
            "en": ["epic gaming clips pro plays", "minecraft valorant fortnite highlights", "gta gaming funny moments", "fps esports clutch"],
            "es": ["videojuegos gameplay mejores jugadas", "clips gaming minecraft fortnite", "trucos videojuegos highlights"],
        },
        "keywords": [
            "game", "games", "gaming", "gamer", "gameplay", "jogo", "jogos", "videojuego", "jogada",
            "clutch", "ace", "kill", "kills", "headshot", "minecraft", "fortnite", "valorant", "cs2",
            "csgo", "gta", "gta rp", "gta 5", "gta 6", "freefire", "free fire", "roblox", "warzone",
            "cod", "fifa", "ea fc", "lol", "league of legends", "elden ring", "god of war", "zelda",
            "mario", "red dead", "cyberpunk", "playstation", "xbox", "nintendo", "steam", "esports",
            "streamer", "twitch", "speedrun", "boss", "pvp", "fps", "rpg", "pro player", "highlight",
        ],
        "exclude_keywords": ["receita", "maquiagem", "pregacao"],
    },
}


_YT_DIRECT_HEADERS_BY_LANG: dict[str, dict[str, str]] = {
    "pt": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.4",
    },
    "en": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    },
    "es": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept-Language": "es-419,es;q=0.9,en-US;q=0.4",
    },
    "all": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9,pt-BR;q=0.7",
    },
}

_YT_LOCALE_PARAMS: dict[str, tuple[str, str]] = {
    "pt": ("BR", "pt"),
    "en": ("US", "en"),
    "es": ("MX", "es"),
    "all": ("US", "en"),
}

_SPAM_TRANSLIT_TERMS = (
    "allah tala", "ke madad", "bacaan", "subhanallah", "alhamdulillah", "mashallah",
    "namaz", "ramadan", "yaar ", " bhai ", "kya hai", "nahi hai",
)

_REPOST_BLOCKED_TERMS = (
    "tigrinho", "fortune tiger", "bet365", "blaze apostas", "ganhe pix", "link na bio",
    "link in bio", "cupom de desconto", "renda extra garantida", "chama no zap",
    "ao vivo agora", "transmissao ao vivo", "live stream",
)

_REPOST_LONG_ONLY_TERMS = (
    "official music video", "clipe oficial", "videoclipe oficial", "filme completo",
    "episodio completo", "dvd completo", "aula completa", "podcast completo",
    "full movie", "full episode",
)

_PT_HINT_WORDS = {
    "voce", "nao", "sao", "esta", "estao", "tambem", "entao", "pra", "pro", "isso",
    "esse", "essa", "aqui", "hoje", "muito", "mais", "como", "fazer", "seu", "sua",
    "meu", "minha", "nosso", "nossa", "brasil", "brasileiro", "brasileira", "deus",
    "jesus", "receita", "futebol", "carro", "carros", "casa", "gato", "gatos",
    "cachorro", "cachorros", "vida", "mundo", "dia", "tudo", "todo", "toda", "quando",
    "porque", "por", "para", "com", "sem", "ate", "olha", "veja", "melhor", "melhores",
    "incrivel", "incriveis", "facil", "rapido", "rapida", "anos", "filmes", "series",
    "treino", "dicas", "segredo", "segredos", "fatos", "curiosidades", "historia",
    "dinheiro", "investir", "pregacao", "biblia", "oracao", "palavra", "louvor",
    "praia", "praias", "paisagem", "paisagens", "viagem", "viagens", "engracado",
    "engracados", "comedia", "humor", "meme", "memes", "drible", "dribles", "golaco",
    "cabelo", "maquiagem", "pele", "celular", "truques", "coisas", "nunca", "sempre",
    "ele", "ela", "eles", "elas", "quem", "qual", "onde", "delicia", "bolo", "sobremesa",
}

_ES_ONLY_WORDS = {
    "los", "las", "del", "pero", "muy", "esto", "mira", "increible", "gracioso",
    "graciosos", "chiste", "chistes", "broma", "bromas", "despues", "tambien",
    "donde", "contigo", "novio", "novia", "senorita", "pelicula", "peliculas",
    "coche", "coches", "perro", "perros", "dinero", "comida", "receta", "recetas",
    "futbol", "preguntas", "mejores", "hacia", "quien", "porque", "sabias", "datos",
    "mundo", "nunca", "siempre", "tienes", "puedes", "hacer", "todo", "esto",
}

_ES_STRONG_WORDS = {
    "los", "las", "pero", "muy", "esto", "mira", "gracioso", "graciosos", "chiste",
    "chistes", "broma", "bromas", "despues", "contigo", "novio", "novia", "senorita",
    "pelicula", "peliculas", "coche", "coches", "perro", "perros", "receta", "recetas",
    "futbol", "mejores", "quien", "sabias", "datos", "tienes", "puedes", "hacer",
    "hermoso", "hermosos", "divertido", "esposa", "chica", "chico", "paso", "quedo",
    "una", "hasta", "empezo", "pensaba", "estafa", "vuestra", "conoc", "tambien",
}

_EN_STOPWORDS = {
    "the", "this", "that", "with", "from", "your", "you", "how", "why", "when",
    "what", "would", "could", "should", "never", "always", "best", "watch", "wait",
    "until", "they", "their", "our", "his", "her", "here", "there", "into", "about",
    "before", "after", "every", "just", "only", "when", "were", "have", "been",
    "will", "didn", "don", "can", "won", "isn", "aren", "these", "those", "trying",
    "caught", "wrong", "move", "fatal", "remember", "still", "whole", "avoid",
}


def _normalize_text(text: str) -> str:
    """Normaliza texto para lowercase sem acentos e sem pontuação ruidosa."""
    nfkd = unicodedata.normalize("NFKD", (text or "").strip().lower())
    ascii_only = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9\s]", " ", ascii_only)


def _keyword_in_text(kw: str, norm_text: str, tokens: set[str]) -> bool:
    """Verifica presença precisa de palavra-chave ou frase sem falsos positivos em palavras curtas."""
    k = _normalize_text(kw).strip()
    if not k:
        return False
    if " " in k:
        return f" {k} " in f" {norm_text} "
    if len(k) <= 3:
        return k in tokens
    if k in tokens:
        return True
    # Permite correspondência de prefixo/radical para termos >= 4 chars (ex.: 'motivac', 'receita' -> 'receitas')
    return any(t.startswith(k) for t in tokens)


def _score_niche_relevance(
    item: dict[str, Any],
    niche_info: dict[str, Any],
    custom_query: str = "",
) -> int:
    """Retorna pontuação semântica (-100 se bloqueado por exclude_keywords, ou 0..100).
    Anti-spam de hashtags: analisa o título limpo (sem #tags) com peso principal para bloquear
    vídeos aleatórios que apenas colam #curiosidades ou #pets no fim do título.
    """
    title = str(item.get("title") or "")
    channel = str(item.get("channel") or "")
    clean_title_raw = re.sub(r"#\S+", " ", title)
    hash_tags_raw = " ".join(re.findall(r"#([^\s#]+)", title))

    norm_title = _normalize_text(title)
    norm_clean = _normalize_text(clean_title_raw)
    norm_tags = _normalize_text(hash_tags_raw)
    norm_chan = _normalize_text(channel)
    norm_all = f"{norm_title} {norm_chan}".strip()

    title_tokens = set(norm_title.split())
    clean_tokens = set(norm_clean.split())
    tag_tokens = set(norm_tags.split())
    chan_tokens = set(norm_chan.split())
    all_tokens = title_tokens | chan_tokens

    # 1. Bloqueio explícito de conteúdo fora do nicho (exclude_keywords)
    for bad in niche_info.get("exclude_keywords") or []:
        if _keyword_in_text(bad, norm_title, title_tokens):
            return -100

    score = 0

    # 2. Se o usuário digitou busca personalizada, valoriza muito termos da busca
    q_norm = _normalize_text(custom_query)
    q_words = [w for w in q_norm.split() if len(w) >= 3 and w not in ("shorts", "video", "videos", "reels", "viral")]
    if q_words:
        q_hits = sum(1 for w in q_words if _keyword_in_text(w, norm_all, all_tokens))
        if q_hits > 0:
            score += min(65, 35 + q_hits * 18)

    # 3. Termos positivos oficiais do nicho + hashtags
    pos_terms: list[str] = list(niche_info.get("keywords") or [])
    pos_terms.extend(niche_info.get("hashtags") or [])
    for lang_tags in (niche_info.get("hashtags_by_lang") or {}).values():
        pos_terms.extend(lang_tags or [])

    matched_clean = 0
    matched_chan = 0
    matched_tag_tokens: set[str] = set()
    seen_kw: set[str] = set()
    for kw in pos_terms:
        k_norm = _normalize_text(kw).strip()
        if not k_norm or k_norm in seen_kw:
            continue
        seen_kw.add(k_norm)
        if _keyword_in_text(k_norm, norm_clean, clean_tokens):
            matched_clean += 1
        elif _keyword_in_text(k_norm, norm_chan, chan_tokens):
            matched_chan += 1
        elif tag_tokens and _keyword_in_text(k_norm, norm_tags, tag_tokens):
            # Conta tokens ÚNICOS de hashtag (evita que #curiosidades conte 2x por 'curiosidade'+'curiosidades'!)
            for tok in tag_tokens:
                if tok == k_norm or (len(k_norm) >= 4 and tok.startswith(k_norm)):
                    matched_tag_tokens.add(tok)

    matched_tags_only = len(matched_tag_tokens)
    if matched_clean > 0:
        score += min(70, 35 + (matched_clean - 1) * 15)
    if matched_chan > 0:
        score += min(30, 20 + (matched_chan - 1) * 8)
    if matched_tags_only > 0 and matched_clean == 0 and matched_chan == 0:
        # 1 hashtag isolada pode ser spam (#curiosidades em vídeo aleatório) -> fica abaixo de 20!
        # 2+ hashtags DISTINTAS do nicho (ex.: #jesus #palavradedeus #louvor) passam com segurança!
        if matched_tags_only >= 3:
            score += 32
        elif matched_tags_only == 2:
            score += 22
        else:
            score += 10
    elif matched_tags_only > 0:
        score += min(12, matched_tags_only * 5)

    return min(100, score)


def _infer_orientation(item: dict[str, Any]) -> str:
    """Infere orientação '9:16' ou '16:9' a partir de dimensões, URL, tags e plataforma."""
    title = str(item.get("title") or "").lower()
    url = str(item.get("url") or "").lower()
    plat = str(item.get("platform") or "").lower()

    if "/shorts/" in url or plat == "tiktok" or any(
        tag in title for tag in ("#shorts", "#shortsfeed", "#short ", "#reels", "#tiktok")
    ):
        return "9:16"

    explicit = str(item.get("orientation") or "").strip()
    if explicit in ("9:16", "16:9"):
        return explicit

    w = int(item.get("width") or 0)
    h = int(item.get("height") or 0)
    if w > 0 and h > 0:
        return "9:16" if h > w else "16:9"

    if plat == "youtube":
        if " shorts" in title:
            return "9:16"
        if "/watch?v=" in url:
            return "16:9"
        return "9:16"
    if plat in ("instagram", "facebook") and ("/reel/" in url or "/reels/" in url):
        return "9:16"
    if plat in ("dailymotion", "vimeo", "odysee", "bilibili", "archive", "twitch"):
        return "16:9"
    return "9:16"


def _niche_hashtags(niche_info: dict[str, Any], language: str) -> list[str]:
    by_lang = niche_info.get("hashtags_by_lang") or {}
    lang = (language or "pt").lower()
    if lang == "all":
        merged = []
        for k in ("pt", "en", "es"):
            merged.extend((by_lang.get(k) or [])[:3])
        return merged or niche_info["hashtags"]
    return by_lang.get(lang) or niche_info["hashtags"]


def _niche_viral_queries(niche_info: dict[str, Any], language: str) -> list[str]:
    vq = niche_info.get("viral_queries") or {}
    dm = niche_info.get("dm_queries") or {}
    lang = (language or "pt").lower()
    if lang == "all":
        merged: list[str] = []
        for k in ("en", "pt", "es"):
            merged.extend((vq.get(k) or dm.get(k) or [])[:3])
        return merged or list(niche_info.get("hashtags") or ["viral"])
    return list(vq.get(lang) or dm.get(lang) or vq.get("pt") or dm.get("pt") or niche_info.get("hashtags") or ["viral"])


def _title_matches_language(title: str, language: str, allow_global_visual: bool = False) -> bool:
    """Filtro inteligente de idioma que remove scripts não-latinos, spam transliterado e idiomas errados,
    liberando títulos visuais em EN quando allow_global_visual=True em nichos visuais."""
    if not title or language == "all":
        return True
    lang = (language or "pt").lower()

    # 1. Rejeita scripts não-latinos (árabe, cirílico, devanágari, chinês, japonês, coreano, tailandês)
    #    Mantém pontuação/símbolos (0x2000..0x2BFF), seletores (0xFE00..0xFEFF) e emojis (0x1F000..0x1FFFF)
    non_latin = sum(
        1
        for ch in title
        if ord(ch) > 0x024F
        and not (
            0x2000 <= ord(ch) <= 0x2BFF
            or 0xFE00 <= ord(ch) <= 0xFEFF
            or 0x1F000 <= ord(ch) <= 0x1FFFF
        )
    )
    if non_latin >= 2:
        return False

    low = title.lower()
    norm = _normalize_text(re.sub(r"#\S+", " ", title))
    tokens = set(norm.split())

    # 2. Rejeita spam transliterado (Hindi/Urdu/Indonésio disfarçado com tags em PT/EN)
    padded = f" {norm} "
    if any(bad in padded for bad in _SPAM_TRANSLIT_TERMS):
        return False

    has_pt_chars = any(ch in low for ch in ("ã", "õ", "ç", "ê", "ô", "à"))
    has_es_chars = any(ch in low for ch in ("¡", "¿", "ñ"))

    if lang == "pt":
        pt_hits = len(tokens & _PT_HINT_WORDS)
        es_hits = len(tokens & _ES_STRONG_WORDS)
        en_hits = len(tokens & _EN_STOPWORDS)

        # Rejeita espanhol evidente quando não há marcas de português
        if has_es_chars and not has_pt_chars and pt_hits == 0:
            return False
        if es_hits >= 2 and not has_pt_chars and pt_hits == 0:
            return False

        # Rejeita inglês puro em nichos falados (quando não liberado para visuais globais)
        if not allow_global_visual:
            if en_hits >= 2 and not has_pt_chars and pt_hits == 0:
                return False
        return True

    if lang == "en":
        if has_pt_chars or has_es_chars:
            return False
        pt_hits = len(tokens & {"voce", "nao", "sao", "tambem", "entao", "brasil", "incrivel"})
        es_hits = len(tokens & {"pero", "muy", "gracioso", "chistes", "peliculas", "recetas"})
        if pt_hits >= 2 or es_hits >= 2:
            return False
        return True

    if lang == "es":
        if has_pt_chars:
            return False
        pt_hits = len(tokens & {"voce", "nao", "sao", "entao", "brasil", "brasileiro"})
        if pt_hits >= 2:
            return False
        return True

    return True


def _is_repost_friendly(
    item: dict[str, Any],
    orientation: str = "9:16",
    max_duration: int = 90,
    custom_query: str = "",
) -> bool:
    """Filtra conteúdos impróprios para repost viral (lives, spam/apostas, clipes <4s, filmes/clipes oficiais)."""
    if item.get("is_live"):
        return False
    dur = item.get("duration")
    if dur is not None and float(dur) < 4.0:
        return False

    title = str(item.get("title") or "")
    channel = str(item.get("channel") or "")
    norm = _normalize_text(f"{title} {channel}")

    for bad in _REPOST_BLOCKED_TERMS:
        if bad in norm:
            return False

    # Bloqueia filmes completos / videoclipes oficiais VEVO apenas em modo repost curto sem busca explícita
    has_custom = bool((custom_query or "").strip())
    if not has_custom and (orientation == "9:16" or (max_duration > 0 and max_duration <= 180)):
        if "vevo" in norm or " - topic" in channel.lower():
            return False
        for long_bad in _REPOST_LONG_ONLY_TERMS:
            if long_bad in norm:
                return False

    return True


def _slugify_hashtag(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", (text or "").strip().lower())
    ascii_only = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", ascii_only)


def _parse_yt_views_text(txt: str) -> int:
    """Converte textos de visualizações do YouTube em PT/EN/ES para inteiro exato.
    Ex.: '962 mil visualizações' -> 962000; '2,6 milhões' -> 2600000; '1.5M views' -> 1500000.
    """
    s = (txt or "").lower().replace("\xa0", " ").strip()
    if not s:
        return 0
    m = re.search(
        r"(\d+(?:[.,]\d+)*)\s*(bilh[oõ]es|bilh[aã]o|billions?|milh[oõ]es|milh[aã]o|millones?|mill[oó]n|millions?|mil|mi|bi|m|k|b)?\s*(?:de\s+)?(?:visualiza|view|vista)",
        s,
    )
    if not m:
        m = re.search(
            r"(\d+(?:[.,]\d+)*)\s*(bilh[oõ]es|bilh[aã]o|billions?|milh[oõ]es|milh[aã]o|millones?|mill[oó]n|millions?|mil|mi|bi|m|k|b)\b",
            s,
        )
    if not m:
        return 0
    num_s = m.group(1)
    unit = (m.group(2) or "").strip()
    if unit:
        num_s = num_s.replace(",", ".")
        if num_s.count(".") > 1:
            num_s = num_s.replace(".", "")
        try:
            val = float(num_s)
        except ValueError:
            return 0
        # IMPORTANTE: 'mil' (1.000) deve ser checado ANTES de startswith('mi') (1.000.000)!
        if unit in ("mil", "k"):
            return int(round(val * 1_000))
        if unit.startswith(("bilh", "bill", "bi")) or unit == "b":
            return int(round(val * 1_000_000_000))
        if unit.startswith(("milh", "mill", "mi")) or unit == "m":
            return int(round(val * 1_000_000))
    digits = re.sub(r"[^0-9]", "", num_s)
    return int(digits) if digits else 0


def _parse_yt_duration_text(txt: str) -> int | None:
    s = (txt or "").strip()
    if not s or ":" not in s:
        return None
    parts = s.split(":")
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return None
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    if len(nums) == 3:
        return nums[0] * 3600 + nums[1] * 60 + nums[2]
    return None


def _parse_yt_age_days(txt: str) -> float | None:
    s = (txt or "").lower().replace("\xa0", " ")
    if not s:
        return None
    patterns = (
        (r"(\d+)\s*(?:minuto|minute|min)", 1.0 / 1440.0),
        (r"(\d+)\s*(?:hora|hour|hr)", 1.0 / 24.0),
        (r"(\d+)\s*(?:dia|day|d[ií]a)", 1.0),
        (r"(\d+)\s*(?:semana|week)", 7.0),
        (r"(\d+)\s*(?:m[eê]s|meses|month)", 30.0),
        (r"(\d+)\s*(?:ano|year|a[ñn]o)", 365.0),
    )
    for pat, mult in patterns:
        m = re.search(pat, s)
        if m:
            return max(0.05, int(m.group(1)) * mult)
    return None


def compute_viral_tier(views: int) -> str:
    v = max(0, int(views or 0))
    if v >= 1_000_000:
        return "mega"
    if v >= 100_000:
        return "viral"
    if v >= 50_000:
        return "hot"
    if v >= 10_000:
        return "rising"
    return "low"


def compute_viral_score(
    views: int,
    duration: float | None,
    is_short_feed: bool = False,
    age_days: float | None = None,
) -> int:
    """Pontuação real 10..99 calibrada para virais de repost:
    - 0 views -> ~22 (nunca inflado)
    - 10k views -> ~57 | 50k -> ~70 | 100k -> ~77 | 500k -> ~87 | 1M+ -> 91..99
    - Bônus de velocidade viral (views/dia) para vídeos que explodiram recentemente.
    """
    v = max(0, int(views or 0))
    if v <= 0:
        view_pts = 10.0
    else:
        # Escala log10 realista: 100 -> 22, 1k -> 34, 10k -> 46, 50k -> 54, 100k -> 58, 1M -> 70, 10M -> 78
        view_pts = min(78.0, max(10.0, (math.log10(v) - 0.15) * 11.8))

    if is_short_feed and not duration:
        dur_pts = 16.0
    else:
        dur = float(duration or 0.0)
        if 8.0 <= dur <= 62.0:
            dur_pts = 17.0
        elif 62.0 < dur <= 95.0:
            dur_pts = 14.0
        elif 5.0 <= dur < 8.0 or 95.0 < dur <= 180.0:
            dur_pts = 10.0
        elif 180.0 < dur <= 420.0:
            dur_pts = 7.0
        elif dur > 0:
            dur_pts = 4.0
        else:
            dur_pts = 11.0

    vel_pts = 0.0
    if age_days is not None and age_days > 0 and v >= 10_000:
        vpd = v / max(1.0, float(age_days))
        if vpd >= 200_000:
            vel_pts = 6.0
        elif vpd >= 50_000:
            vel_pts = 4.5
        elif vpd >= 15_000:
            vel_pts = 3.0
        elif vpd >= 5_000:
            vel_pts = 1.5

    return max(10, min(99, int(round(view_pts + dur_pts + vel_pts))))


def _fetch_yt_direct_html(
    url: str,
    language: str = "pt",
    want_shorts: bool = True,
    want_videos: bool = True,
    forced_orientation: str | None = None,
) -> list[dict[str, Any]]:
    """Extrai Shorts reais (shortsLockupViewModel com milhões de views!) e vídeos (videoRenderer)
    diretamente do ytInitialData do YouTube (~0.35s por consulta, 6x mais rápido e completo que yt-dlp flat)."""
    headers = _YT_DIRECT_HEADERS_BY_LANG.get((language or "pt").lower(), _YT_DIRECT_HEADERS_BY_LANG["pt"])
    try:
        resp = httpx.get(url, headers=headers, timeout=10.0, follow_redirects=True)
        if resp.status_code != 200:
            return []
        m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});\s*</script>", resp.text, re.S)
        if not m:
            return []
        data = json.loads(m.group(1))
    except Exception:
        return []

    raw_shorts: list[dict[str, Any]] = []
    raw_videos: list[dict[str, Any]] = []

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            if "shortsLockupViewModel" in node:
                if want_shorts and isinstance(node["shortsLockupViewModel"], dict):
                    raw_shorts.append(node["shortsLockupViewModel"])
                return
            if "reelItemRenderer" in node:
                if want_shorts and isinstance(node["reelItemRenderer"], dict):
                    raw_shorts.append(node["reelItemRenderer"])
                return
            if "videoRenderer" in node:
                if want_videos and isinstance(node["videoRenderer"], dict):
                    raw_videos.append(node["videoRenderer"])
                return
            for val in node.values():
                if isinstance(val, (dict, list)):
                    _walk(val)
        elif isinstance(node, list):
            for el in node:
                if isinstance(el, (dict, list)):
                    _walk(el)

    _walk(data)

    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for sh in raw_shorts:
        vid_id = (
            sh.get("videoId")
            or (((sh.get("onTap") or {}).get("innertubeCommand") or {}).get("reelWatchEndpoint") or {}).get("videoId")
            or ""
        )
        vid_id = str(vid_id).strip()
        if not vid_id or vid_id in seen_ids:
            continue
        seen_ids.add(vid_id)

        meta = sh.get("overlayMetadata") or {}
        title = (
            ((meta.get("primaryText") or {}).get("content"))
            or ((sh.get("headline") or {}).get("simpleText"))
            or ""
        ).strip()
        sec_txt = (
            ((meta.get("secondaryText") or {}).get("content"))
            or ((sh.get("viewCountText") or {}).get("simpleText"))
            or ""
        ).strip()
        acc_txt = str(sh.get("accessibilityText") or "").strip()

        if not title and acc_txt:
            # Remove sufixo ", 2,5 milhões de visualizações, há 2 meses - ver o Shorts" / ", 145 million views - play Short"
            title = re.sub(
                r",\s*\d[\d.,]*\s*(?:bilh[oõ]es|bilh[aã]o|billions?|milh[oõ]es|milh[aã]o|millones?|mill[oó]n|millions?|mil|mi|bi|m|k|b)?\s*(?:de\s+)?(?:visualiza\S*|views?|vistas?).*$",
                "",
                acc_txt,
                flags=re.I,
            ).strip()
        if not title:
            title = f"YouTube Short #{vid_id[:6]}"

        views = _parse_yt_views_text(sec_txt) or _parse_yt_views_text(acc_txt)
        age_days = _parse_yt_age_days(acc_txt)
        thumbs = (
            (((sh.get("thumbnailViewModel") or {}).get("thumbnailViewModel") or {}).get("image") or {}).get("sources")
            or ((sh.get("thumbnail") or {}).get("sources"))
            or ((((sh.get("onTap") or {}).get("innertubeCommand") or {}).get("reelWatchEndpoint") or {}).get("thumbnail") or {}).get("thumbnails")
            or []
        )
        thumb = thumbs[-1].get("url") if thumbs else f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg"
        orient = forced_orientation if forced_orientation in ("9:16", "16:9") else "9:16"
        vpd = int(round(views / max(1.0, age_days))) if (age_days is not None and views > 0) else None

        out.append(
            {
                "id": f"yt_{vid_id}",
                "platform": "youtube",
                "orientation": orient,
                "title": title,
                "url": f"https://www.youtube.com/shorts/{vid_id}",
                "channel": "YouTube Shorts",
                "duration": None,
                "views": views,
                "age_days": round(age_days, 1) if age_days is not None else None,
                "views_per_day": vpd,
                "viral_tier": compute_viral_tier(views),
                "thumbnail": thumb,
                "viral_score": compute_viral_score(views, None, is_short_feed=True, age_days=age_days),
                "is_live": False,
            }
        )

    for vr in raw_videos:
        vid_id = str(vr.get("videoId") or "").strip()
        if not vid_id or vid_id in seen_ids:
            continue
        seen_ids.add(vid_id)

        title = "".join(r.get("text", "") for r in ((vr.get("title") or {}).get("runs") or [])).strip()
        if not title:
            title = str((vr.get("title") or {}).get("simpleText") or f"Vídeo YouTube #{vid_id[:6]}").strip()

        vtxt = (
            ((vr.get("viewCountText") or {}).get("simpleText"))
            or ((vr.get("shortViewCountText") or {}).get("simpleText"))
            or "".join(r.get("text", "") for r in ((vr.get("viewCountText") or {}).get("runs") or []))
            or ""
        )
        views = _parse_yt_views_text(vtxt)
        ltxt = ((vr.get("lengthText") or {}).get("simpleText")) or ""
        dur = _parse_yt_duration_text(ltxt)
        ptxt = ((vr.get("publishedTimeText") or {}).get("simpleText")) or ""
        age_days = _parse_yt_age_days(ptxt)

        badges = vr.get("badges") or []
        is_live = dur is None and any(
            "LIVE" in str(b).upper() or "AO VIVO" in str(b).upper()
            for b in badges
        )
        if "assistindo" in vtxt.lower() or "watching" in vtxt.lower():
            is_live = True

        channel = "".join(r.get("text", "") for r in ((vr.get("ownerText") or {}).get("runs") or [])).strip()
        if not channel:
            channel = "".join(r.get("text", "") for r in ((vr.get("longBylineText") or {}).get("runs") or [])).strip() or "YouTube"

        nav_url = str((((vr.get("navigationEndpoint") or {}).get("commandMetadata") or {}).get("webCommandMetadata") or {}).get("url") or "")
        is_short_url = "/shorts/" in nav_url.lower()
        thumbs = ((vr.get("thumbnail") or {}).get("thumbnails")) or []
        thumb = thumbs[-1].get("url") if thumbs else f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg"

        if forced_orientation in ("9:16", "16:9"):
            orient = forced_orientation
        elif is_short_url or any(t in title.lower() for t in ("#shorts", "#short", "#reels")):
            orient = "9:16"
        else:
            orient = "16:9"

        full_url = f"https://www.youtube.com/shorts/{vid_id}" if (is_short_url or orient == "9:16") else f"https://www.youtube.com/watch?v={vid_id}"
        vpd = int(round(views / max(1.0, age_days))) if (age_days is not None and views > 0) else None

        out.append(
            {
                "id": f"yt_{vid_id}",
                "platform": "youtube",
                "orientation": orient,
                "title": title,
                "url": full_url,
                "channel": channel,
                "duration": dur,
                "views": views,
                "age_days": round(age_days, 1) if age_days is not None else None,
                "views_per_day": vpd,
                "viral_tier": compute_viral_tier(views),
                "thumbnail": thumb,
                "viral_score": compute_viral_score(views, dur, is_short_feed=(orient == "9:16"), age_days=age_days),
                "is_live": is_live,
            }
        )

    return out


def _fetch_yt_playlist_flat(
    url: str,
    limit: int,
    is_short_feed: bool = True,
    forced_orientation: str | None = None,
) -> list[dict[str, Any]]:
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
        raw_url = str(e.get("url") or "")
        if not raw_url.startswith("http"):
            raw_url = (
                f"https://www.youtube.com/shorts/{vid_id}"
                if is_short_feed
                else f"https://www.youtube.com/watch?v={vid_id}"
            )
        dur = e.get("duration")
        views = int(e.get("view_count") or 0)
        thumbs = e.get("thumbnails") or []
        thumb = thumbs[-1].get("url") if thumbs else f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg"
        title = str(e.get("title") or "").strip() or f"Vídeo Viral #{vid_id[:6]}"

        if forced_orientation in ("9:16", "16:9"):
            orient = forced_orientation
        elif is_short_feed or "/shorts/" in raw_url.lower():
            orient = "9:16"
        elif any(t in title.lower() for t in ("#shorts", "#short", "#reels")):
            orient = "9:16"
        else:
            orient = "16:9"

        out.append(
            {
                "id": f"yt_{vid_id}",
                "platform": "youtube",
                "orientation": orient,
                "title": title,
                "url": raw_url,
                "channel": str(e.get("channel") or e.get("uploader") or ("YouTube Shorts" if orient == "9:16" else "YouTube")),
                "duration": int(dur) if dur else None,
                "views": views,
                "viral_tier": compute_viral_tier(views),
                "thumbnail": thumb,
                "viral_score": compute_viral_score(views, dur, is_short_feed=(orient == "9:16")),
                "is_live": bool(e.get("live_status") in ("is_live", "is_upcoming")),
            }
        )
    return out


def search_youtube_shorts(
    niche: str,
    query: str = "",
    limit: int = 40,
    max_duration: int = 90,
    language: str = "pt",
    period: str = "month",
    page: int = 1,
    orientation: str = "9:16",
    sort_by: str = "views",
    include_global_visual: bool = True,
) -> list[dict[str, Any]]:
    """Motor YouTube Viral de Alta Potência:
    - Extração paralela direta de ytInitialData (Shorts reais 1080x1920 com contagem exata de 100k-100M+ views!)
    - Combina busca pura de Shorts (sp=EgIYAQ%3D%3D), feeds de hashtags virais e busca por views (16:9)
    - Em nichos visuais (viagens, carros, pets, natureza, futebol, anime, diy), opcionalmente injeta mega virais globais
    - Fallback automático para yt-dlp caso alguma consulta retorne vazia.
    """
    niche_info = NICHES.get(niche, NICHES["memes"])
    lang_key = (language or "pt").lower()
    gl, hl = _YT_LOCALE_PARAMS.get(lang_key, ("BR", "pt"))
    allow_global_vis = bool(include_global_visual and niche_info.get("visual_universal") and lang_key == "pt")

    lang_tags = list(_niche_hashtags(niche_info, lang_key))
    viral_qs = list(_niche_viral_queries(niche_info, lang_key))

    p_idx = max(1, int(page))
    tag_offset = ((p_idx - 1) * 3) % max(1, len(lang_tags))
    rot_tags = lang_tags[tag_offset:] + lang_tags[:tag_offset]

    q_offset = ((p_idx - 1) * 2) % max(1, len(viral_qs))
    rot_qs = viral_qs[q_offset:] + viral_qs[:q_offset]

    # Modificadores de variação nas páginas seguintes (página 2+) para ampliar descoberta
    page_mods_pt = ["", "viral", "melhores", "incrivel", "top", "shorts"]
    page_mods_en = ["", "viral", "best", "insane", "top", "shorts"]
    page_mods_es = ["", "viral", "mejores", "increible", "top", "shorts"]
    mods = page_mods_en if lang_key in ("en", "all") else (page_mods_es if lang_key == "es" else page_mods_pt)
    mod = mods[(p_idx - 1) // max(1, len(viral_qs) // 2) % len(mods)]

    def _q_with_mod(base_q: str) -> str:
        return f"{base_q} {mod}".strip() if mod and mod not in base_q.lower() else base_q

    vq1 = _q_with_mod(rot_qs[0])
    vq2 = _q_with_mod(rot_qs[1 % len(rot_qs)])
    vq3 = _q_with_mod(rot_qs[2 % len(rot_qs)])

    # Códigos SP oficiais do YouTube verificados ao vivo:
    # EgIYAQ%3D%3D      = Filtro puro de Shorts (retorna 25+ shortsLockupViewModel reais com milhões de views!)
    # CAMSAhAB          = Sort=Views + Video (All-Time mega virais 16:9)
    # CAMSBAgFEAE%3D    = Sort=Views + Video + Este Ano
    # CAMSBAgEEAE%3D    = Sort=Views + Video + Este Mês
    # CAMSBAgDEAE%3D    = Sort=Views + Video + Esta Semana
    # CAMSBBABGAE%3D    = Sort=Views + Video + Curto (<4m)
    sp_shorts_only = "EgIYAQ%3D%3D"
    sp_views_all = "CAMSAhAB"
    sp_views_year = "CAMSBAgFEAE%3D"
    sp_views_month = "CAMSBAgEEAE%3D"
    sp_views_week = "CAMSBAgDEAE%3D"
    sp_views_short = "CAMSBBABGAE%3D"

    period_wide_sp = {
        "day": "CAMSBAgCEAE%3D",
        "week": sp_views_week,
        "month": sp_views_month,
        "year": sp_views_year,
        "trending": sp_views_all,
    }.get(period, sp_views_year)

    orient = (orientation or "9:16").strip()
    custom = (query or "").strip()

    # Cada tarefa direta: (url, lang_hdr, want_shorts, want_videos, forced_orientation)
    direct_tasks: list[tuple[str, str, bool, bool, str | None]] = []

    if orient == "16:9":
        if custom:
            q_enc = quote_plus(f"{custom} -shorts")
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&gl={gl}&hl={hl}&sp={period_wide_sp}", lang_key, False, True, "16:9"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&gl={gl}&hl={hl}&sp={sp_views_all}", lang_key, False, True, "16:9"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&gl={gl}&hl={hl}&sp={sp_views_short}", lang_key, False, True, "16:9"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(custom)}&gl={gl}&hl={hl}", lang_key, False, True, "16:9"))
        else:
            q1 = quote_plus(f"{vq1} -shorts")
            q2 = quote_plus(f"{vq2} -shorts")
            q3 = quote_plus(f"{vq3} -shorts")
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q1}&gl={gl}&hl={hl}&sp={period_wide_sp}", lang_key, False, True, "16:9"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q1}&gl={gl}&hl={hl}&sp={sp_views_short}", lang_key, False, True, "16:9"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q2}&gl={gl}&hl={hl}&sp={sp_views_all}", lang_key, False, True, "16:9"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q2}&gl={gl}&hl={hl}&sp={sp_views_short}", lang_key, False, True, "16:9"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q3}&gl={gl}&hl={hl}&sp={sp_views_year}", lang_key, False, True, "16:9"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q3}&gl={gl}&hl={hl}", lang_key, False, True, "16:9"))
            if allow_global_vis:
                en_qs = _niche_viral_queries(niche_info, "en")
                eq = quote_plus(f"{en_qs[(p_idx - 1) % len(en_qs)]} 4k -shorts")
                direct_tasks.append((f"https://www.youtube.com/results?search_query={eq}&gl=US&hl=en&sp={sp_views_short}", "en", False, True, "16:9"))
                direct_tasks.append((f"https://www.youtube.com/results?search_query={eq}&gl=US&hl=en&sp={sp_views_year}", "en", False, True, "16:9"))
    elif orient == "9:16":
        if custom:
            q_enc = quote_plus(custom)
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&gl={gl}&hl={hl}&sp={sp_shorts_only}", lang_key, True, False, "9:16"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&gl={gl}&hl={hl}", lang_key, True, True, None))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(custom + ' #shorts')}&gl={gl}&hl={hl}&sp={sp_views_short}", lang_key, True, True, None))
            slug = _slugify_hashtag(custom.replace("shorts", ""))
            if slug and len(slug) >= 3:
                direct_tasks.append((f"https://www.youtube.com/hashtag/{slug}/shorts?gl={gl}&hl={hl}", lang_key, True, False, "9:16"))
        else:
            # 3 buscas puras de Shorts (sp=EgIYAQ%3D%3D) + 1 busca principal + 3 feeds de hashtag Shorts com views reais!
            direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(vq1)}&gl={gl}&hl={hl}&sp={sp_shorts_only}", lang_key, True, False, "9:16"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(vq2)}&gl={gl}&hl={hl}&sp={sp_shorts_only}", lang_key, True, False, "9:16"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(vq3)}&gl={gl}&hl={hl}&sp={sp_shorts_only}", lang_key, True, False, "9:16"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(vq1)}&gl={gl}&hl={hl}", lang_key, True, True, None))
            for tag in rot_tags[:2]:
                direct_tasks.append((f"https://www.youtube.com/hashtag/{tag}/shorts?gl={gl}&hl={hl}", lang_key, True, False, "9:16"))
            if allow_global_vis:
                en_qs = _niche_viral_queries(niche_info, "en")
                en_tags = _niche_hashtags(niche_info, "en")
                eq1 = en_qs[(p_idx - 1) % len(en_qs)]
                et1 = en_tags[(p_idx - 1) % len(en_tags)]
                direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(eq1)}&gl=US&hl=en&sp={sp_shorts_only}", "en", True, False, "9:16"))
                direct_tasks.append((f"https://www.youtube.com/hashtag/{et1}/shorts?gl=US&hl=en", "en", True, False, "9:16"))
            elif len(rot_tags) > 2:
                direct_tasks.append((f"https://www.youtube.com/hashtag/{rot_tags[2]}/shorts?gl={gl}&hl={hl}", lang_key, True, False, "9:16"))
    else:
        # Modo Todos (9:16 + 16:9 combinados com views reais)
        if custom:
            q_enc = quote_plus(custom)
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&gl={gl}&hl={hl}&sp={sp_shorts_only}", lang_key, True, False, "9:16"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&gl={gl}&hl={hl}&sp={sp_views_all}", lang_key, False, True, "16:9"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&gl={gl}&hl={hl}", lang_key, True, True, None))
        else:
            direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(vq1)}&gl={gl}&hl={hl}&sp={sp_shorts_only}", lang_key, True, False, "9:16"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(vq2)}&gl={gl}&hl={hl}&sp={sp_shorts_only}", lang_key, True, False, "9:16"))
            for tag in rot_tags[:2]:
                direct_tasks.append((f"https://www.youtube.com/hashtag/{tag}/shorts?gl={gl}&hl={hl}", lang_key, True, False, "9:16"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(vq1 + ' -shorts')}&gl={gl}&hl={hl}&sp={period_wide_sp}", lang_key, False, True, "16:9"))
            direct_tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(vq2 + ' -shorts')}&gl={gl}&hl={hl}&sp={sp_views_all}", lang_key, False, True, "16:9"))

    all_items: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=min(8, max(1, len(direct_tasks)))) as ex:
        futs = [
            ex.submit(_fetch_yt_direct_html, u, lh, ws, wv, fo)
            for u, lh, ws, wv, fo in direct_tasks
        ]
        for fut in futs:
            try:
                all_items.extend(fut.result() or [])
            except Exception:
                pass

    # Fallback para yt-dlp somente se a extração direta retornar pouquíssimos resultados
    if len(all_items) < 6:
        fb_q = quote_plus(f"{custom or vq1} #shorts" if orient == "9:16" else f"{custom or vq1} -shorts")
        fb_sp = sp_views_short if orient == "9:16" else sp_views_all
        all_items.extend(
            _fetch_yt_playlist_flat(
                f"https://www.youtube.com/results?search_query={fb_q}&sp={fb_sp}",
                max(25, limit),
                is_short_feed=(orient == "9:16"),
                forced_orientation="16:9" if orient == "16:9" else None,
            )
        )

    # Mapeamento suave de período por idade do vídeo
    period_max_days = {
        "day": 14.0,
        "week": 45.0,
        "month": 180.0,
        "year": 420.0,
        "trending": None,
    }.get(period)

    seen: dict[str, dict[str, Any]] = {}
    for item in all_items:
        dur = item.get("duration")
        if max_duration > 0 and dur is not None and float(dur) > max_duration:
            continue
        if not _title_matches_language(item.get("title", ""), lang_key, allow_global_visual=allow_global_vis):
            continue

        item_url = str(item.get("url") or "").lower()
        item_title = str(item.get("title") or "").lower()
        if orient == "9:16":
            is_vert = (
                item.get("orientation") == "9:16"
                or "/shorts/" in item_url
                or any(t in item_title for t in ("#shorts", "#short", "#reels", "#tiktok"))
                or (dur is not None and 4 <= float(dur) <= 62)
            )
            if not is_vert:
                continue
            item["orientation"] = "9:16"
        elif orient == "16:9":
            if "/shorts/" in item_url or any(t in item_title for t in ("#shorts", "#shortsfeed", "#short ", "#reels")):
                continue
            item["orientation"] = "16:9"

        age = item.get("age_days")
        item["period_match"] = True if (period_max_days is None or age is None or float(age) <= period_max_days) else False
        item["language"] = lang_key
        prev = seen.get(item["id"])
        if prev is None or int(item.get("views") or 0) > int(prev.get("views") or 0):
            seen[item["id"]] = item

    candidates = list(seen.values())
    # Se o usuário pediu período curto (day/week) e há itens suficientes dentro da janela, prioriza os recentes!
    if period in ("day", "week"):
        recent = [c for c in candidates if c.get("period_match")]
        if len(recent) >= max(12, limit // 2):
            candidates = recent

    if sort_by == "views":
        ranked = sorted(candidates, key=lambda r: (int(r.get("views") or 0), int(r.get("viral_score") or 0)), reverse=True)
    elif sort_by == "velocity":
        ranked = sorted(
            candidates,
            key=lambda r: (int(r.get("views_per_day") or 0), int(r.get("views") or 0), int(r.get("viral_score") or 0)),
            reverse=True,
        )
    else:
        ranked = sorted(candidates, key=lambda r: (int(r.get("viral_score") or 0), int(r.get("views") or 0)), reverse=True)
    return ranked[: max(limit * 3, 140)]


def search_dailymotion_videos(
    niche: str,
    query: str = "",
    limit: int = 16,
    max_duration: int = 90,
    period: str = "week",
    language: str = "pt",
    page: int = 1,
) -> list[dict[str, Any]]:
    """Busca vídeos na API pública oficial do Dailymotion com detecção de orientação (aspect_ratio)."""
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
        "trending": "visited",
    }
    sort = sort_map.get(period, "visited-week")
    shorter_min = max(1, math.ceil(max_duration / 60)) if max_duration > 0 else 15

    params: dict[str, Any] = {
        "search": q,
        "shorter_than": shorter_min,
        "fields": "id,title,url,duration,views_total,thumbnail_360_url,owner.screenname,aspect_ratio",
        "limit": min(35, max(16, limit)),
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
        ar = float(v.get("aspect_ratio") or 1.77)
        orient = "9:16" if ar < 0.85 else "16:9"
        out.append(
            {
                "id": f"dm_{v['id']}",
                "platform": "dailymotion",
                "orientation": orient,
                "language": lang,
                "title": str(v.get("title") or "Vídeo Dailymotion").strip(),
                "url": str(v.get("url") or f"https://www.dailymotion.com/video/{v['id']}"),
                "channel": str(v.get("owner.screenname") or f"Dailymotion {lang.upper()}"),
                "duration": dur,
                "views": views,
                "thumbnail": str(v.get("thumbnail_360_url") or ""),
                "viral_score": compute_viral_score(views, dur, is_short_feed=(orient == "9:16")),
            }
        )
    out.sort(key=lambda r: (r["views"], r["viral_score"]), reverse=True)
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
        w = int(vid_info.get("width") or 0)
        h = int(vid_info.get("height") or 0)
        orient = "9:16" if (w > 0 and h > w) else "16:9"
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
                "orientation": orient,
                "language": language,
                "title": title,
                "url": vid_url,
                "channel": str(chan),
                "duration": dur,
                "views": views,
                "thumbnail": thumb,
                "viral_score": compute_viral_score(views, dur, is_short_feed=(orient == "9:16")),
            }
        )
    out.sort(key=lambda r: (r["views"], r["viral_score"]), reverse=True)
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
    "viagens": ["travel", "staffpicks", "documentary"],
    "natureza": ["documentary", "travel", "staffpicks"],
    "musica": ["musicvideos", "staffpicks"],
    "futebol": ["sports", "staffpicks"],
    "carros": ["sports", "staffpicks"],
    "beleza": ["fashion", "staffpicks"],
    "historia": ["documentary", "staffpicks"],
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
    chans = VIMEO_CHANNELS_BY_NICHE.get(niche, ["staffpicks", "documentary"])
    p_idx = max(1, int(page))
    channel = chans[(p_idx - 1) % len(chans)]
    v_page = min(3, 1 + ((p_idx - 1) // len(chans)))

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
        cap_dur = max(max_duration, 180) if max_duration > 0 else 0
        if cap_dur > 0 and dur > cap_dur:
            continue
        title = str(v.get("title") or "Vídeo Vimeo").strip()
        desc = str(v.get("description") or "").lower()
        if q_low and q_low not in title.lower() and q_low not in desc:
            continue
        views = int(v.get("stats_number_of_plays") or 0)
        w = int(v.get("width") or 0)
        h = int(v.get("height") or 0)
        orient = "9:16" if (w > 0 and h > w) else "16:9"
        out.append(
            {
                "id": f"vm_{v.get('id')}",
                "platform": "vimeo",
                "orientation": orient,
                "language": language,
                "title": title,
                "url": str(v.get("url") or f"https://vimeo.com/{v.get('id')}"),
                "channel": str(v.get("user_name") or f"Vimeo {channel}"),
                "duration": dur,
                "views": views,
                "thumbnail": str(v.get("thumbnail_large") or v.get("thumbnail_medium") or ""),
                "viral_score": compute_viral_score(views, dur, is_short_feed=(orient == "9:16")),
            }
        )
    out.sort(key=lambda r: (r["views"], r["viral_score"]), reverse=True)
    return out[:limit]


BILIBILI_RID_BY_NICHE: dict[str, int] = {
    "memes": 138,
    "receitas": 211,
    "tecnologia": 188,
    "motivacional": 36,
    "anime": 1,
    "religiao": 36,
    "filmes": 181,
    "series": 181,
    "curiosidades": 36,
    "gaming": 4,
    "musica": 3,
    "futebol": 234,
    "carros": 223,
    "pets": 217,
    "beleza": 155,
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
        cap_dur = max(max_duration, 180) if max_duration > 0 else 0
        if cap_dur > 0 and dur > cap_dur:
            continue
        stat = v.get("stat") or {}
        views = int(stat.get("view") or 0)
        pic = str(v.get("pic") or "").replace("http://", "https://")
        owner = (v.get("owner") or {}).get("name") or "Bilibili"
        dim = v.get("dimension") or {}
        w = int(dim.get("width") or 0)
        h = int(dim.get("height") or 0)
        orient = "9:16" if (w > 0 and h > w) else "16:9"
        out.append(
            {
                "id": f"bi_{bvid}",
                "platform": "bilibili",
                "orientation": orient,
                "language": "all",
                "title": str(v.get("title") or bvid).strip(),
                "url": f"https://www.bilibili.com/video/{bvid}",
                "channel": str(owner),
                "duration": dur,
                "views": views,
                "thumbnail": pic,
                "viral_score": compute_viral_score(views, dur, is_short_feed=(orient == "9:16")),
            }
        )
    out.sort(key=lambda r: (r["views"], r["viral_score"]), reverse=True)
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
    """Busca vídeos verticais 9:16 no TikTok por #hashtag com proteção de cooldown e cache local."""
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
                for ci in cached_items:
                    ci.setdefault("orientation", "9:16")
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
                    "orientation": "9:16",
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
        items.sort(key=lambda r: (r["views"], r["viral_score"]), reverse=True)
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
    orientation: str = "9:16",
) -> list[dict[str, Any]]:
    """Busca vídeos limpos (9:16 portrait ou 16:9 landscape, sem marca d'água) na API oficial do Pexels."""
    key = (api_key or "").strip()
    if not key:
        return []
    q = _niche_query_for_page(niche, "en" if (niche == "viagens" and not (query or "").strip()) else language, query, page)
    params: dict[str, Any] = {"query": q, "per_page": min(30, max(10, limit)), "page": max(1, int(page))}
    if orientation == "9:16":
        params["orientation"] = "portrait"
    elif orientation == "16:9":
        params["orientation"] = "landscape"

    r = httpx.get(
        "https://api.pexels.com/videos/search",
        params=params,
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
        bw = int(best.get("width") or v.get("width") or 0)
        bh = int(best.get("height") or v.get("height") or 0)
        if bw > 0 and bh > 0:
            orient = "9:16" if bh > bw else "16:9"
        else:
            orient = "16:9" if orientation == "16:9" else "9:16"
        user = (v.get("user") or {}).get("name") or "Pexels"
        out.append(
            {
                "id": f"px_{v['id']}",
                "platform": "pexels",
                "orientation": orient,
                "language": language,
                "license": "royalty_free",
                "license_label": "Livre Pexels",
                "title": f"{q.title()} — Vídeo {orient} por {user}",
                "url": str(best["link"]),
                "channel": f"Pexels · {user}",
                "duration": dur,
                "views": 15000,
                "thumbnail": str(v.get("image") or ""),
                "viral_score": compute_viral_score(15000, dur, is_short_feed=(orient == "9:16")),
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
        w = int(chosen.get("width") or 0)
        h = int(chosen.get("height") or 0)
        orient = "9:16" if (w > 0 and h > w) else "16:9"
        out.append(
            {
                "id": f"pb_{v['id']}",
                "platform": "pixabay",
                "orientation": orient,
                "language": language,
                "license": "royalty_free",
                "license_label": "Livre Pixabay",
                "title": tags[:80] or f"Pixabay #{v['id']}",
                "url": link,
                "channel": f"Pixabay · {v.get('user', 'Creator')}",
                "duration": dur,
                "views": views,
                "thumbnail": thumb,
                "viral_score": compute_viral_score(views, dur, is_short_feed=(orient == "9:16")),
            }
        )
    out.sort(key=lambda r: (r["views"], r["viral_score"]), reverse=True)
    return out[:limit]


TWITCH_GAMES_BY_NICHE: dict[str, list[str]] = {
    "gaming": ["509658", "33214", "516575", "27471", "32982"],
    "memes": ["509658", "32982"],
    "receitas": ["509667", "509658"],
    "tecnologia": ["1469308723", "509658"],
    "anime": ["509658", "513181"],
    "futebol": ["518203", "1869092879", "509658"],
    "musica": ["26936", "509658"],
    "carros": ["518204", "509658"],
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
                "orientation": "16:9",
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
    out.sort(key=lambda r: (r["views"], r["viral_score"]), reverse=True)
    return out[:limit]


def search_youtube_creative_commons(
    niche: str,
    query: str = "",
    limit: int = 24,
    max_duration: int = 90,
    language: str = "pt",
    page: int = 1,
    orientation: str = "9:16",
) -> list[dict[str, Any]]:
    """Busca no YouTube usando o filtro oficial de licença Creative Commons (CC BY)."""
    q_base = _niche_query_for_page(niche, language, query, page)
    if orientation == "16:9":
        tasks = [
            (f"https://www.youtube.com/results?search_query={quote_plus(q_base + ' -shorts')}&sp=EgIwAQ%3D%3D", max(24, limit), False, "16:9"),
        ]
    elif orientation == "9:16":
        tasks = [
            (f"https://www.youtube.com/results?search_query={quote_plus(q_base + ' #shorts')}&sp=EgQQASgB", max(24, limit), False, None),
            (f"https://www.youtube.com/results?search_query={quote_plus(q_base + ' shorts')}&sp=EgIwAQ%3D%3D", max(20, limit), False, None),
        ]
    else:
        tasks = [
            (f"https://www.youtube.com/results?search_query={quote_plus(q_base + ' #shorts')}&sp=EgQQASgB", max(20, limit), False, None),
            (f"https://www.youtube.com/results?search_query={quote_plus(q_base)}&sp=EgIwAQ%3D%3D", max(18, limit), False, None),
        ]

    all_items: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=len(tasks)) as ex:
        futs = [ex.submit(_fetch_yt_playlist_flat, u, lim, is_sh, f_or) for u, lim, is_sh, f_or in tasks]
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

    ranked = sorted(seen.values(), key=lambda r: (r["views"], r["viral_score"]), reverse=True)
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
                "orientation": "16:9",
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
    out.sort(key=lambda r: (r["views"], r["viral_score"]), reverse=True)
    return out[:limit]


def fetch_monitored_profiles(
    niche: str | None = None,
    limit_per_profile: int = 12,
    max_duration: int = 90,
    respect_cooldown: bool = True,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Busca vídeos de perfis/canais monitorados respeitando o cooldown em minutos."""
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
                orient = "9:16" if (platform in ("tiktok", "instagram", "facebook") or "/shorts/" in vid_url.lower()) else "16:9"
                items.append(
                    {
                        "id": f"mon_{platform}_{e.get('id') or abs(hash(vid_url))}",
                        "platform": platform,
                        "orientation": orient,
                        "title": str(e.get("title") or src.get("name") or f"Vídeo {platform.upper()}").strip(),
                        "url": vid_url,
                        "channel": str(src.get("name") or e.get("uploader") or platform.upper()),
                        "duration": int(dur) if dur else None,
                        "views": views,
                        "thumbnail": thumb,
                        "viral_score": compute_viral_score(views, dur, is_short_feed=(orient == "9:16")),
                    }
                )
        except Exception as exc:
            warnings.append(f"{src.get('name', url)} ({platform}): {str(exc)[:120]}")

    if changed:
        update_section("radar", {"monitored_sources": sources})

    items.sort(key=lambda r: (r["views"], r["viral_score"]), reverse=True)
    return items, warnings


def _call_youtube_search(
    niche: str,
    query: str,
    limit: int,
    max_duration: int,
    language: str,
    period: str,
    page: int,
    orientation: str,
    sort_by: str,
    include_global_visual: bool = True,
) -> list[dict[str, Any]]:
    """Chama search_youtube_shorts preservando compatibilidade com mocks/testes antigos."""
    sig = inspect.signature(search_youtube_shorts)
    kwargs: dict[str, Any] = {
        "query": query,
        "limit": limit,
        "max_duration": max_duration,
        "language": language,
        "period": period,
        "page": page,
    }
    if "orientation" in sig.parameters:
        kwargs["orientation"] = orientation
    if "sort_by" in sig.parameters:
        kwargs["sort_by"] = sort_by
    if "include_global_visual" in sig.parameters:
        kwargs["include_global_visual"] = include_global_visual
    return search_youtube_shorts(niche, **kwargs)


def search_viral_videos(
    niche: str = "memes",
    query: str = "",
    source: str = "all",
    limit: int = 40,
    max_duration: int = 90,
    period: str = "month",
    language: str = "pt",
    respect_cooldown: bool = True,
    safe_copyright_only: bool = False,
    page: int = 1,
    exclude_ids: list[str] | None = None,
    orientation: str = "9:16",
    sort_by: str = "views",
    strict_niche: bool = True,
    min_views: int = 0,
    repost_mode: bool = True,
    include_global_visual: bool = True,
) -> dict[str, Any]:
    """Busca consolidada no Radar Viral Pro:
    - Extração direta de Shorts reais 1080x1920 (100k–100M+ views) + vídeos 16:9 mais vistos
    - Piso configurável de visualizações (min_views) com fallback inteligente e transparente
    - Modo Repost Viral (remove lives, apostas/spam e videoclipes oficiais; prioriza clipes prontos)
    - Filtro semântico anti-spam de hashtags em todas as 23 categorias
    - Ordenação determinística por Mais Vistos ('views'), Velocidade Viral ('velocity'), Melhor Nota ('viral_score') ou Balanceado ('balanced')
    """
    niche_info = NICHES.get(niche, NICHES["memes"])
    lang_tags = _niche_hashtags(niche_info, language)
    effective_query = (query or "").strip() or f"#{lang_tags[0]}"
    orient = orientation if orientation in ("9:16", "16:9", "all") else "9:16"
    sort_mode = sort_by if sort_by in ("views", "viral_score", "balanced", "velocity") else "views"
    min_views_req = max(0, int(min_views or 0))
    allow_global_vis = bool(include_global_visual and niche_info.get("visual_universal") and (language or "pt").lower() == "pt")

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
        if source in ("all", "youtube"):
            jobs.append(
                (
                    "YouTube Creative Commons",
                    lambda: (
                        search_youtube_creative_commons(
                            niche,
                            query=query,
                            limit=max(28, int(limit * 0.7)),
                            max_duration=max_duration,
                            language=language,
                            page=page,
                            orientation=orient,
                        ),
                        [],
                    ),
                )
            )
        if source == "archive" or (source == "all" and orient != "9:16"):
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
                            niche,
                            query=query,
                            limit=max(14, int(limit * 0.4)),
                            max_duration=max_duration,
                            language=language,
                            page=page,
                            api_key=pexels_key,
                            orientation=orient,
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
                            niche, query=query, limit=max(14, int(limit * 0.4)), max_duration=max_duration, language=language, page=page, api_key=pixabay_key
                        ),
                        [],
                    ),
                )
            )
        if not pexels_key and not pixabay_key:
            warnings.append(
                "Dica Modo Seguro: adicione chaves gratuitas do Pexels e/ou Pixabay em Configurações → Fontes do Radar para desbloquear milhares de vídeos 9:16 e 16:9 100% livres!"
            )
    else:
        if source in ("youtube", "all"):
            yt_lim = max(limit, 60) if (source == "youtube" or orient == "9:16") else max(35, int(limit * 0.75))
            jobs.append(
                (
                    "YouTube",
                    lambda: (
                        _call_youtube_search(
                            niche,
                            query=query,
                            limit=yt_lim,
                            max_duration=max_duration,
                            language=language,
                            period=period,
                            page=page,
                            orientation=orient,
                            sort_by=sort_mode,
                            include_global_visual=include_global_visual,
                        ),
                        [],
                    ),
                )
            )

        if source == "dailymotion" or (source == "all" and orient != "9:16"):
            dm_lim = limit if source == "dailymotion" else max(12, int(limit * 0.3))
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

        if source == "odysee" or (source == "all" and orient == "16:9"):
            od_lim = limit if source == "odysee" else max(8, int(limit * 0.18))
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

        if source == "vimeo" or (source == "all" and orient == "16:9"):
            vm_lim = limit if source == "vimeo" else max(8, int(limit * 0.15))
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

        if source == "bilibili" or (
            source == "all" and orient != "9:16" and (language == "all" or niche in ("anime", "gaming"))
        ):
            bi_lim = limit if source == "bilibili" else max(6, int(limit * 0.15))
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
            px_lim = limit if source == "pexels" else max(8, int(limit * 0.2))
            jobs.append(
                (
                    "Pexels",
                    lambda: (
                        search_pexels_videos(
                            niche,
                            query=query,
                            limit=px_lim,
                            max_duration=max_duration,
                            language=language,
                            page=page,
                            api_key=pexels_key,
                            orientation=orient,
                        ),
                        [],
                    ),
                )
            )

        if (source == "pixabay" or (source == "all" and pixabay_key)) and pixabay_key:
            pb_lim = limit if source == "pixabay" else max(8, int(limit * 0.2))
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

        if (source == "twitch" or (source == "all" and orient != "9:16" and twitch_id and twitch_sec)) and twitch_id and twitch_sec:
            tw_lim = limit if source == "twitch" else max(8, int(limit * 0.2))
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

    # 1. Deduplicação + exclusão de já publicados + inferência de orientação, relevância e selo viral
    dedup: dict[str, dict[str, Any]] = {}
    for it in items:
        norm_u = str(it.get("url") or "").strip().rstrip("/").lower()
        if not norm_u or norm_u in published_urls:
            continue
        item_copy = dict(it)
        views_i = int(item_copy.get("views") or 0)
        item_copy["views"] = views_i
        item_copy["orientation"] = _infer_orientation(item_copy)
        item_copy.setdefault("viral_tier", compute_viral_tier(views_i))
        rel = _score_niche_relevance(item_copy, niche_info, custom_query=query)
        item_copy["relevance_score"] = rel
        item_copy["niche_match"] = rel >= 20
        prev = dedup.get(item_copy["url"])
        if prev is None or views_i > int(prev.get("views") or 0):
            dedup[item_copy["url"]] = item_copy

    candidates = list(dedup.values())
    total_before_filter = len(candidates)

    # 2. Filtro de orientação (9:16 vs 16:9)
    if orient in ("9:16", "16:9"):
        orient_matched = [c for c in candidates if c["orientation"] == orient]
        if orient_matched:
            candidates = orient_matched
        elif candidates and source not in ("all", "youtube"):
            warnings.append(
                f"A plataforma '{source}' retornou vídeos em formato diferente de {orient}. Troque o formato para '16:9' ou 'Todos' para vê-los."
            )
            candidates = []

    # 2.5 Filtro de Modo Repost Viral (remove lives, apostas/spam e videoclipes oficiais quando ativo)
    if repost_mode and not safe_copyright_only:
        repost_clean = [c for c in candidates if _is_repost_friendly(c, orientation=orient, max_duration=max_duration, custom_query=query)]
        if repost_clean:
            candidates = repost_clean

    # 2.6 Filtro suave de idioma para fontes externas (Dailymotion/Odysee/etc.)
    if language != "all" and not safe_copyright_only:
        lang_clean = [
            c for c in candidates
            if _title_matches_language(str(c.get("title") or ""), language, allow_global_visual=allow_global_vis)
        ]
        if len(lang_clean) >= min(5, len(candidates)):
            candidates = lang_clean

    # 3. Filtro semântico rigoroso de nicho (remove vídeos fora do assunto!)
    non_blocked = [c for c in candidates if c["relevance_score"] >= 0]
    on_topic = [c for c in non_blocked if c["relevance_score"] >= 20]

    filtered_out_count = max(0, total_before_filter - len(on_topic))
    if strict_niche:
        if len(on_topic) >= min(5, limit):
            working = on_topic
        elif on_topic:
            working = on_topic + [c for c in non_blocked if c not in on_topic][: max(0, min(6, limit) - len(on_topic))]
        else:
            working = non_blocked
    else:
        working = non_blocked

    # 3.5 Piso de Visualizações (min_views) com fallback inteligente e corte de ruído <1k quando há virais fartos
    min_views_relaxed = False
    if min_views_req > 0 and not safe_copyright_only:
        above_floor = [c for c in working if int(c.get("views") or 0) >= min_views_req]
        if len(above_floor) >= min(5, limit):
            working = above_floor
        elif above_floor:
            min_views_relaxed = True
            rest = sorted(
                [c for c in working if c not in above_floor],
                key=lambda r: (int(r.get("views") or 0), int(r.get("viral_score") or 0)),
                reverse=True,
            )
            working = above_floor + rest[: max(0, min(12, limit) - len(above_floor))]
            floor_lbl = f"{min_views_req // 1_000_000}M+" if min_views_req >= 1_000_000 else f"{min_views_req // 1_000}k+"
            warnings.append(
                f"Apenas {len(above_floor)} vídeo(s) atingiram {floor_lbl} views com esse filtro — completando com os próximos mais vistos do nicho."
            )
        else:
            min_views_relaxed = True
            floor_lbl = f"{min_views_req // 1_000_000}M+" if min_views_req >= 1_000_000 else f"{min_views_req // 1_000}k+"
            warnings.append(
                f"Nenhum vídeo atingiu {floor_lbl} views nesta combinação — exibindo os mais vistos disponíveis."
            )
    elif not safe_copyright_only:
        # Mesmo sem piso explícito, elimina ruído de baixíssimas views (<1k) se houver vídeos fortes suficientes
        strong = [c for c in working if int(c.get("views") or 0) >= 10_000]
        if len(strong) >= limit:
            working = strong

    # 4. Separa inéditos vs vistos em rodadas anteriores
    fresh: list[dict[str, Any]] = []
    seen_before: list[dict[str, Any]] = []
    for it in working:
        if it["id"] in excl or it["url"] in excl:
            seen_before.append(it)
        else:
            fresh.append(it)

    # 5. Ordenação determinística: Mais Vistos Primeiro, Velocidade Viral, Melhor Nota ou Balanceado!
    def _rank_key(r: dict[str, Any]) -> tuple:
        views = int(r.get("views") or 0)
        vscore = int(r.get("viral_score") or 0)
        rel = int(r.get("relevance_score") or 0)
        vpd = int(r.get("views_per_day") or 0)
        is_match = 1 if r.get("niche_match") else 0
        if sort_mode == "views":
            return (is_match, views, vscore, rel)
        if sort_mode == "velocity":
            return (is_match, vpd if vpd > 0 else int(views / 30), views, vscore)
        if sort_mode == "viral_score":
            return (is_match, vscore, views, rel)
        combo = int(round(vscore * 0.65 + rel * 0.35))
        return (is_match, combo, views)

    fresh.sort(key=_rank_key, reverse=True)
    seen_before.sort(key=_rank_key, reverse=True)

    combined = fresh + seen_before if len(fresh) < max(6, limit // 2) else fresh
    final_items = combined[:limit]

    final_views = sorted(int(x.get("views") or 0) for x in final_items)
    median_views = final_views[len(final_views) // 2] if final_views else 0
    stats = {
        "total_scanned": total_before_filter,
        "top_views": final_views[-1] if final_views else 0,
        "median_views": median_views,
        "mega_1m_count": sum(1 for v in final_views if v >= 1_000_000),
        "viral_100k_count": sum(1 for v in final_views if v >= 100_000),
        "hot_50k_count": sum(1 for v in final_views if v >= 50_000),
        "min_views_applied": min_views_req,
        "min_views_relaxed": min_views_relaxed,
    }

    return {
        "niche": niche,
        "language": language,
        "orientation": orient,
        "sort_by": sort_mode,
        "strict_niche": strict_niche,
        "min_views": min_views_req,
        "repost_mode": repost_mode,
        "include_global_visual": include_global_visual,
        "query": effective_query,
        "page": page,
        "filtered_out_count": filtered_out_count,
        "fresh_count": len([x for x in final_items if x["id"] not in excl and x["url"] not in excl]),
        "count": len(final_items),
        "stats": stats,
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
        "Você é especialista em tendências de vídeos virais (Reels, TikTok, Shorts e YouTube). "
        f"Gere 5 termos de busca curtos, específicos e de alta retenção em {target_lang} para descobrir vídeos virais "
        "EXCLUSIVAMENTE do nicho solicitado. "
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
