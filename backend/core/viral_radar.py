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
        "hashtags": ["jesus", "biblia", "evangelho", "oracao", "versiculo", "palavradedeus"],
        "hashtags_by_lang": {
            "pt": [
                "palavradedeus",
                "versiculododia",
                "oracaododia",
                "pregacao",
                "reflexaocrista",
                "evangelho",
                "biblia",
                "salmos",
                "louvor",
                "cristao",
                "feemjesus",
                "devocional",
                "milagres",
                "jesus",
            ],
            "en": [
                "jesus",
                "bibleverse",
                "christianmotivation",
                "gospel",
                "dailyprayer",
                "scripture",
                "christianity",
                "godisgood",
                "psalms",
                "worship",
                "biblestudy",
                "sermonclips",
                "faithinjesus",
            ],
            "es": [
                "jesus",
                "biblia",
                "evangelio",
                "palabradedios",
                "oraciondeldia",
                "versiculosbiblicos",
                "predicacion",
                "salmos",
                "alabanza",
                "cristiano",
                "reflexioncristiana",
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
            "pastor", "padre", "igreja", "church", "iglesia", "louvor", "adoracao", "worship",
            "praise", "alabanza", "milagre", "miracle", "milagro", "bencao", "abencoado", "blessing",
            "bendicion", "fe", "faith", "senhor", "lord", "espirito santo", "holy spirit", "devocional",
            "devotional", "palavra de deus", "word of god", "amem", "amen", "aleluia", "hallelujah",
            "cruz", "ressurreicao", "parabola", "proverbios", "genesis", "apocalipse", "mateus",
            "joao", "romanos", "corintios", "isaias", "jeremias", "davi", "moises", "abraao",
            "catolico", "catolica", "missa", "terco", "novena", "hino", "harpa crista", "testemunho",
        ],
        "exclude_keywords": [
            "fortnite", "minecraft", "gta", "freefire", "roblox", "valorant", "anime",
            "horoscopo", "tarot", "signo", "astrologia", "zodiaco", "umbanda", "candomble",
            "budismo", "islam", "quran", "alcorao", "hindu", "pegadinha", "gameplay", "asmr slime",
            "hoodie", "link in profile", "link in bio", "merch", "shop now",
        ],
    },
    "motivacional": {
        "label": "Motivacional & Mindset",
        "category": "Fé & Reflexão",
        "hashtags": ["motivacao", "sucesso", "disciplina", "estoicismo", "mentalidade"],
        "hashtags_by_lang": {
            "pt": ["motivacao", "sucesso", "reflexao", "disciplina", "estoicismo", "mentalidade", "foco", "desenvolvimentopessoal", "superacao", "prosperidade"],
            "en": ["motivation", "mindset", "discipline", "stoicism", "selfimprovement", "successmindset", "dailyquotes", "grindset", "lifeadvice"],
            "es": ["motivacion", "exito", "mentalidad", "disciplina", "estoicismo", "reflexiones", "superacion", "crecimientopersonal"],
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
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "receita de bolo"],
    },
    "psicologia": {
        "label": "Psicologia & Relacionamentos",
        "category": "Fé & Reflexão",
        "hashtags": ["psicologia", "relacionamentos", "inteligenciaemocional", "saudemental", "comportamento"],
        "hashtags_by_lang": {
            "pt": ["psicologia", "relacionamentos", "inteligenciaemocional", "saudemental", "comportamento", "terapia", "autoestima", "linguagemcorporal", "amorproprio", "ansiedade"],
            "en": ["psychologyfacts", "relationships", "emotionalintelligence", "mentalhealth", "humanbehavior", "bodylanguage", "selflove", "therapy", "attachmentstyle"],
            "es": ["psicologia", "relaciones", "inteligenciaemocional", "saludmental", "comportamiento", "autoestima", "terapia", "amorpropio"],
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
            "casamento", "saude mental", "mental health", "trauma", "empatia", "empatia", "neurociencia",
            "cerebro", "brain", "inseguranca", "ciumes", "amizade", "toxic", "toxico", "limites",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "receita"],
    },

    # ── ESTILO DE VIDA ─────────────────────────────────────────────────────────
    "viagens": {
        "label": "Viagens & Paisagens Paradisíacas",
        "category": "Estilo de Vida",
        "hashtags": ["paisagensparadisiacas", "lugaresincriveis", "praiasparadisiacas", "paraiso", "viagens"],
        "hashtags_by_lang": {
            "pt": [
                "paisagensparadisiacas", "lugaresparadisiacos", "praiasparadisiacas", "lugaresincriveis",
                "paraisosdobrasil", "maldivas", "fernandodenoronha", "lencoismaranhenses",
                "naturezasurreal", "cachoeiras", "destinosdossonhos", "viagensincriveis",
            ],
            "en": [
                "paradiselandscape", "tropicalparadise", "beautifuldestinations", "dreamdestinations",
                "maldives", "borabora", "crystalclearwater", "hiddenparadise",
                "earthpix", "swissalps", "natureparadise", "aerialparadise",
            ],
            "es": [
                "paisajesparadisiacos", "lugaresparadisiacos", "playasparadisiacas", "destinosdesueno",
                "paraiso", "naturalezaincreible", "maldivas", "viajesincreibles",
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
            "caribbean", "grecia", "santorini", "italia", "amalfi", "japao", "islandia", "iceland",
            "noruega", "norway", "patagonia", "destino", "destination", "turismo", "tourism", "drone",
            "aerial", "scenery", "lago", "lake", "mar", "oceano", "ocean", "agua cristalina", "turquoise",
            "crystal clear", "resort", "hotel", "trilha", "natureza", "nature", "lugares", "places",
            "cancun", "arraial", "maragogi", "bonito", "gramado", "chapada", "amazonia", "pantanal",
        ],
        "exclude_keywords": [
            "minecraft", "gta", "roblox", "fortnite", "freefire", "gameplay", "receita", "bolo",
            "futebol", "gol", "anime", "pegadinha",
        ],
    },
    "receitas": {
        "label": "Receitas & Culinária",
        "category": "Estilo de Vida",
        "hashtags": ["receitas", "receitasfaceis", "culinaria", "sobremesa", "airfryer", "receitarapida"],
        "hashtags_by_lang": {
            "pt": ["receitas", "receitasfaceis", "culinaria", "receitarapida", "sobremesa", "airfryer", "docefacil", "almocorapido", "lanchedatarde", "receitafit", "bolocaseiro", "gastronomia"],
            "en": ["easyrecipes", "quickrecipes", "foodshorts", "airfryerrecipes", "dessertrecipe", "cookinghacks", "5minuterecipes", "healthyrecipes", "streetfood", "breakfastideas"],
            "es": ["recetasfaciles", "cocina", "recetasrapidas", "postresfaciles", "freidoradeaire", "comidacasera", "recetassaludables", "cocinarapida", "cenasrapidas"],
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
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "futebol"],
    },
    "fitness": {
        "label": "Fitness, Treino & Saúde",
        "category": "Estilo de Vida",
        "hashtags": ["fitness", "treino", "academia", "saude", "emagrecimento", "musculacao"],
        "hashtags_by_lang": {
            "pt": ["treino", "academia", "musculacao", "fitnessbr", "emagrecimento", "saude", "treinoemcasa", "hipertrofia", "calistenia", "dieta", "nutricao", "corrida"],
            "en": ["fitness", "workout", "gym", "gymmotivation", "calisthenics", "fatloss", "muscle", "health", "homeworkout", "bodybuilding", "nutrition"],
            "es": ["fitness", "entrenamiento", "gimnasio", "salud", "ejercicio", "calistenia", "adelgazar", "musculacion", "nutricion"],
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
            "pilates", "yoga", "crossfit", "shape", "bodybuilding", "maromba", "personal trainer",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "anime"],
    },
    "beleza": {
        "label": "Beleza, Moda & Skincare",
        "category": "Estilo de Vida",
        "hashtags": ["beleza", "maquiagem", "skincare", "moda", "cabelo"],
        "hashtags_by_lang": {
            "pt": ["maquiagem", "skincare", "beleza", "cabelos", "moda", "lookdodia", "makeupbr", "autocuidado", "unhas", "dicasdebeleza"],
            "en": ["makeup", "skincare", "beautytips", "fashion", "hairstyle", "grwm", "ootd", "selfcare", "nails", "glowup"],
            "es": ["maquillaje", "skincare", "belleza", "moda", "peinados", "cuidadodelapiel", "outfits", "uñas"],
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
            "hidratante", "protetor solar", "sunscreen", "serum", "estetica", "sobrancelha", "roupa",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "futebol"],
    },
    "faca_voce_mesmo": {
        "label": "Casa, DIY & Hacks Práticos",
        "category": "Estilo de Vida",
        "hashtags": ["diy", "dicasdecasa", "organizacao", "lifehacks", "decoracao"],
        "hashtags_by_lang": {
            "pt": ["dicasdecasa", "diy", "organizacao", "decoracao", "truques", "facavocemesmo", "limpeza", "reforma", "jardinagem", "ideiascriativas"],
            "en": ["lifehacks", "diy", "homehacks", "organization", "homedecor", "cleaninghacks", "woodworking", "craftideas", "smartgadgets"],
            "es": ["trucosdecasa", "diy", "organizacion", "decoracion", "limpieza", "ideascreativas", "manualidades"],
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
            "cozinha organizada", "quarto", "sala", "banheiro", "ideia criativa", "genial", "reaproveitar",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "futebol"],
    },
    "pets": {
        "label": "Pets & Animais Fofos",
        "category": "Estilo de Vida",
        "hashtags": ["pets", "cachorros", "gatos", "animaisfofos", "dogshorts"],
        "hashtags_by_lang": {
            "pt": ["cachorros", "gatos", "petsbr", "animaisfofos", "animaisengracados", "filhotes", "gatinhos", "doguinhos", "petlover", "goldenretriever"],
            "en": ["cutepets", "funnydogs", "funnycats", "puppies", "kittens", "dogshorts", "catshorts", "animalsdoingthings", "petlovers", "goldenretriever"],
            "es": ["perros", "gatos", "mascotas", "animalesgraciosos", "cachorros", "gatitos", "perritos"],
        },
        "dm_queries": {
            "pt": ["cachorros engraçados fofos", "gatos engraçados fofos", "animais fofos filhotes pets", "doguinhos gatinhos momentos"],
            "en": ["funny dogs cute puppies", "funny cats cute kittens", "adorable pets animals", "hilarious dog cat moments"],
            "es": ["perros graciosos tiernos", "gatos divertidos gatitos", "mascotas adorables animales"],
        },
        "keywords": [
            "pet", "pets", "cachorro", "dog", "dogs", "perro", "cao", "doguinho", "puppy", "puppies",
            "filhote", "gato", "gatos", "cat", "cats", "gatinho", "kitten", "kittens", "animal",
            "animais", "animals", "golden", "husky", "bulldog", "poodle", "shih tzu", "caramelo",
            "pitbull", "labrador", "pastor alemao", "papagaio", "calopsita", "hamster", "coelho",
            "veterinario", "adestramento", "racao", "mascotas", "fofo", "cute", "adorable",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay"],
    },

    # ── CONHECIMENTO & FINANÇAS ────────────────────────────────────────────────
    "financas": {
        "label": "Finanças, Dinheiro & Investimentos",
        "category": "Conhecimento & Finanças",
        "hashtags": ["financas", "investimentos", "dinheiro", "educacaofinanceira", "empreendedorismo"],
        "hashtags_by_lang": {
            "pt": ["financas", "investimentos", "dinheiro", "educacaofinanceira", "rendapassiva", "empreendedorismo", "dividendos", "economizar", "riqueza", "negocios"],
            "en": ["personalfinance", "investing", "money", "wealth", "passiveincome", "entrepreneurship", "stockmarket", "financialfreedom", "business", "sidehustle"],
            "es": ["finanzas", "inversiones", "dinero", "educacionfinanciera", "emprendimiento", "ingresospasivos", "negocios", "ahorro"],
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
            "cartao", "divida", "salario", "aposentadoria", "liberdade financeira", "financial",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "gta", "freefire", "gameplay", "anime"],
    },
    "tecnologia": {
        "label": "Tecnologia & IA",
        "category": "Conhecimento & Finanças",
        "hashtags": ["tecnologia", "inteligenciaartificial", "dicasdecelular", "truques", "gadgets"],
        "hashtags_by_lang": {
            "pt": ["tecnologia", "inteligenciaartificial", "dicasdecelular", "truquesandroid", "dicasiphone", "ferramentasia", "gadgets", "setupgamer", "programacao", "inovacao"],
            "en": ["techshorts", "aitools", "techfacts", "iphonetips", "androidtips", "coolgadgets", "futuretech", "codinglife", "techhacks"],
            "es": ["tecnologia", "inteligenciaartificial", "trucoscelular", "herramientasIA", "gadgets", "trucosiphone", "androidtrucos", "techshorts"],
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
        ],
        "exclude_keywords": ["receita de bolo", "futebol gol", "novela"],
    },
    "curiosidades": {
        "label": "Curiosidades & Mistérios",
        "category": "Conhecimento & Finanças",
        "hashtags": ["curiosidades", "vocesabia", "fatos", "misterios", "ciencia"],
        "hashtags_by_lang": {
            "pt": ["curiosidades", "vocesabia", "fatos", "misterios", "ciencia", "fatosdesconhecidos", "espaco", "universo", "incrivel", "segredos"],
            "en": ["didyouknow", "funfacts", "mindblowingfacts", "sciencefacts", "mysteries", "spacefacts", "interestingfacts", "unexplained", "weirdfacts"],
            "es": ["curiosidades", "sabiasque", "datoscuriosos", "misterios", "ciencia", "datossorprendentes", "espacio", "universo"],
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
            "enigmas", "explicacao", "como funciona", "how it works", "por que", "verdade", "mito",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay"],
    },
    "historia": {
        "label": "História & Civilizações",
        "category": "Conhecimento & Finanças",
        "hashtags": ["historia", "historiaantiga", "civilizacoes", "arqueologia", "imperioromano"],
        "hashtags_by_lang": {
            "pt": ["historia", "historiaantiga", "imperioromano", "egitoantigo", "arqueologia", "guerramundial", "historiadobrasil", "fatosdehistoria", "idademedia", "civilizacoes"],
            "en": ["history", "ancienthistory", "romanempire", "ancientegypt", "archaeology", "worldhistory", "historyfacts", "medieval", "ww2history"],
            "es": ["historia", "historiaantigua", "imperioromano", "egiptoantiguo", "arqueologia", "datosdehistoria", "civilizaciones"],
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
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "receita"],
    },
    "natureza": {
        "label": "Natureza Selvagem & Vida Animal",
        "category": "Conhecimento & Finanças",
        "hashtags": ["natureza", "vidaselvagem", "wildlife", "animais", "planeta"],
        "hashtags_by_lang": {
            "pt": ["vidaselvagem", "natureza", "animaisselvagens", "documentario", "oceano", "floresta", "leao", "tubarao", "aves", "planeta"],
            "en": ["wildlife", "nature", "wildanimals", "nationalgeographic", "oceanlife", "predators", "animalplanet", "earth", "naturelovers", "safari"],
            "es": ["vidasalvaje", "naturaleza", "animalessalvajes", "oceano", "selva", "documental", "fauna"],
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
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "receita"],
    },

    # ── ENTRETENIMENTO ─────────────────────────────────────────────────────────
    "memes": {
        "label": "Memes & Humor",
        "category": "Entretenimento",
        "hashtags": ["memesbr", "humorbr", "memesbrasil", "comediabr", "engracado"],
        "hashtags_by_lang": {
            "pt": ["memesbr", "humorbr", "memesbrasil", "comediabr", "zueira", "engracado", "standupbr", "pegadinha", "videosengracados", "rindomuito"],
            "en": ["funnyshorts", "memesdaily", "relatablememes", "comedyshorts", "trynottolaugh", "dankmemes", "prankshorts", "funnymoments", "laughoutloud"],
            "es": ["memesespañol", "humorespañol", "risas", "comedia", "chistes", "bromas", "videosgraciosos", "humorlatino", "memeslatinos"],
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
        ],
        "exclude_keywords": ["pregacao", "sermon", "aula completa", "tutorial python"],
    },
    "filmes": {
        "label": "Filmes & Cinema",
        "category": "Entretenimento",
        "hashtags": ["filmes", "cinema", "cenasdefilmes", "dicasdefilmes", "resumodefilmes"],
        "hashtags_by_lang": {
            "pt": ["filmes", "cinema", "cenasdefilmes", "dicasdefilmes", "resumodefilmes", "curiosidadesdecinema", "filmesnetflix", "filmesdeacao", "filmesdeterror", "cortesdefilmes"],
            "en": ["moviescenes", "moviefacts", "cinema", "movierecap", "filmclips", "bestmovies", "horrormovies", "actionmovies", "hollywood"],
            "es": ["peliculas", "cine", "escenasdepeliculas", "resumendepeliculas", "datosdecine", "peliculasnetflix", "recomendacionesdecine"],
        },
        "dm_queries": {
            "pt": ["filmes cinema melhores cenas", "curiosidades filmes resumo", "dicas de filmes ação suspense", "bastidores cinema hollywood"],
            "en": ["best movie scenes clips", "movie facts cinema trivia", "movie recap film breakdown", "hollywood behind the scenes"],
            "es": ["mejores escenas películas cine", "curiosidades cine resumen películas", "recomendaciones películas"],
        },
        "keywords": [
            "filme", "filmes", "movie", "movies", "pelicula", "peliculas", "cinema", "cine", "film",
            "cena", "cenas", "scene", "escena", "trailer", "hollywood", "ator", "actor", "atriz",
            "diretor", "director", "oscar", "netflix", "marvel", "dc", "batman", "spiderman", "terror",
            "horror", "suspense", "acao", "action", "ficcao", "scifi", "resumo", "recap", "bastidores",
            "easter egg", "climax", "protagonista", "vilao", "saga", "trilogia",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "receita"],
    },
    "series": {
        "label": "Séries & Doramas",
        "category": "Entretenimento",
        "hashtags": ["series", "netflixbrasil", "dorama", "cortesdeseries", "kdrama"],
        "hashtags_by_lang": {
            "pt": ["series", "netflixbrasil", "dorama", "cortesdeseries", "dicasdeseries", "kdrama", "seriesnetflix", "hbomax", "primevideo", "cenasdeseries"],
            "en": ["tvshows", "netflixseries", "seriesclips", "kdrama", "tvscenes", "bingewatch", "bestseries", "showrecap"],
            "es": ["seriesnetflix", "series", "doramas", "escenasdeseries", "kdramas", "recomendacionesdeseries", "cortesdeseries"],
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
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "receita"],
    },
    "anime": {
        "label": "Anime & Edits",
        "category": "Entretenimento",
        "hashtags": ["animebr", "animeedit", "animes", "otakubr", "amv"],
        "hashtags_by_lang": {
            "pt": ["animebr", "animesbrasil", "otakubr", "animeedit", "narutobr", "onepiecebr", "jujutsukaisen", "dragonballbr", "manga", "cenasdeanime"],
            "en": ["animeedit", "animeshorts", "anime", "amvedit", "sololeveling", "jujutsukaisen", "onepiece", "demonslayer", "animemoments"],
            "es": ["animeespañol", "animes", "animeedit", "otakulatino", "escenasdeanime", "dragonball", "onepiecelatino", "amvanime"],
        },
        "dm_queries": {
            "pt": ["anime edit cenas épicas", "curiosidades anime mangá brasil", "naruto one piece jujutsu dragon ball", "melhores lutas anime"],
            "en": ["anime edit amv epic fight", "solo leveling jujutsu kaisen one piece", "best anime moments scenes"],
            "es": ["anime español escenas épicas edit", "dragon ball one piece naruto curiosidades"],
        },
        "keywords": [
            "anime", "animes", "manga", "otaku", "amv", "naruto", "sasuke", "one piece", "luffy", "zoro",
            "dragon ball", "goku", "vegeta", "jujutsu", "gojo", "sukuna", "demon slayer", "tanjiro",
            "kimetsu", "solo leveling", "jinwoo", "attack on titan", "shingeki", "bleach", "ichigo",
            "hunter x hunter", "chainsaw man", "my hero academia", "death note", "fullmetal", "berserk",
            "boruto", "shonen", "isekai", "waifu", "cosplay", "dublado", "crunchyroll", "studio ghibli",
        ],
        "exclude_keywords": ["receita", "futebol", "pregacao"],
    },
    "nostalgia": {
        "label": "Retrô / Nostalgia 80/90/2000",
        "category": "Entretenimento",
        "hashtags": ["nostalgia", "anos90", "anos80", "anos2000", "infancia90"],
        "hashtags_by_lang": {
            "pt": ["nostalgia", "anos90", "anos80", "anos2000", "infancia90", "velhostempos", "tuneldotempo", "nostalgiabr", "retro90s", "saudade"],
            "en": ["90snostalgia", "80snostalgia", "2000snostalgia", "retroaesthetic", "90skids", "vhsaesthetic", "childhoodmemories", "throwback90s", "y2knostalgia"],
            "es": ["nostalgia90s", "años90", "años80", "años2000", "infancia90", "recuerdos90s", "retro", "tiempospasados"],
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
        ],
        "exclude_keywords": ["fortnite", "freefire", "valorant"],
    },
    "musica": {
        "label": "Música, Shows & Acústico",
        "category": "Entretenimento",
        "hashtags": ["musica", "cover", "violao", "show", "cantando"],
        "hashtags_by_lang": {
            "pt": ["musica", "coverbr", "violao", "cantando", "vozeviolao", "sertanejo", "mpb", "rockbr", "piano", "acustico"],
            "en": ["musicshorts", "singing", "guitar", "piano", "acousticcover", "livemusic", "vocalist", "streetmusician", "violin"],
            "es": ["musica", "cantando", "guitarra", "coveracustico", "piano", "envivo", "concierto"],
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
            "pagode", "samba", "orquestra", "melodia", "riff", "solo", "palco", "plateia",
        ],
        "exclude_keywords": ["fortnite", "minecraft", "roblox", "freefire", "gameplay", "receita"],
    },

    # ── ESPORTES & MOTORES ─────────────────────────────────────────────────────
    "futebol": {
        "label": "Futebol & Esportes",
        "category": "Esportes & Motores",
        "hashtags": ["futebol", "gols", "dribles", "neymar", "esportes"],
        "hashtags_by_lang": {
            "pt": ["futebol", "futebolbrasileiro", "gols", "dribles", "brasileirao", "championsleague", "neymar", "cr7", "messi", "lances", "futsal"],
            "en": ["football", "soccer", "goals", "skills", "championsleague", "messi", "ronaldo", "nba", "basketball", "sports", "ufc"],
            "es": ["futbol", "goles", "regates", "championsleague", "messi", "cristianoronaldo", "deportes", "jugadas"],
        },
        "dm_queries": {
            "pt": ["futebol golaços dribles incríveis", "melhores lances futebol brasileiro champions", "futsal habilidades gols bonitos", "esportes momentos épicos"],
            "en": ["football best goals skills highlights", "soccer unbelievable moments champions", "basketball nba sports epic plays", "ufc boxing sports highlights"],
            "es": ["fútbol mejores goles regates", "jugadas increíbles fútbol champions", "deportes momentos épicos"],
        },
        "keywords": [
            "futebol", "football", "soccer", "futbol", "gol", "gols", "goal", "goals", "golaco",
            "drible", "dribles", "skills", "regate", "neymar", "messi", "ronaldo", "cr7", "mbappe",
            "vini jr", "ronaldinho", "pele", "champions", "brasileirao", "libertadores", "selecao",
            "flamengo", "corinthians", "palmeiras", "sao paulo", "gremio", "cruzeiro", "santos",
            "futsal", "goleiro", "goalkeeper", "penalti", "falta", "estadio", "esporte", "sport",
            "sports", "basquete", "nba", "volei", "tenis", "ufc", "mma", "boxe", "atletismo", "olimpiadas",
        ],
        "exclude_keywords": ["receita", "maquiagem", "skincare", "pregacao"],
    },
    "carros": {
        "label": "Carros, Motos & Superesportivos",
        "category": "Esportes & Motores",
        "hashtags": ["carros", "supercarros", "motos", "automobilismo", "drift"],
        "hashtags_by_lang": {
            "pt": ["carros", "supercarros", "motos", "drift", "carrosrebaixados", "motovlog", "porsche", "ferrari", "f1", "tuning", "oficina"],
            "en": ["supercars", "cars", "motorcycles", "drift", "porsche", "ferrari", "lamborghini", "jdm", "f1", "carspotting", "exhaustsound"],
            "es": ["autos", "superdeportivos", "motos", "drift", "coches", "ferrari", "porsche", "tuning", "formula1"],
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
            "harley", "rebaixado", "som automotivo", "pickup", "4x4", "offroad",
        ],
        "exclude_keywords": ["receita", "maquiagem", "pregacao", "minecraft", "roblox"],
    },
    "gaming": {
        "label": "Gaming & Clips",
        "category": "Esportes & Motores",
        "hashtags": ["gamingbr", "jogos", "clipsbr", "freefire", "minecraft"],
        "hashtags_by_lang": {
            "pt": ["gamingbr", "jogos", "clipsbr", "freefire", "minecraftbr", "gtarp", "valorantbr", "fortnitebr", "gamerbr", "jogadas"],
            "en": ["gamingclips", "gamingshorts", "epicgaming", "minecraftshorts", "valorantclips", "fortniteclips", "gtaclips", "proplays"],
            "es": ["gamingespañol", "videojuegos", "clipsgaming", "minecraft", "freefirelatam", "fortnite", "jugadasepicas"],
        },
        "dm_queries": {
            "pt": ["jogos gameplay melhores jogadas", "clips gamer brasil pro play", "minecraft gta rp valorant clips", "fortnite free fire highlights"],
            "en": ["epic gaming clips pro plays", "minecraft valorant fortnite highlights", "gta gaming funny moments", "fps esports clutch"],
            "es": ["videojuegos gameplay mejores jugadas", "clips gaming minecraft fortnite", "trucos videojuegos highlights"],
        },
        "keywords": [
            "game", "games", "gaming", "gamer", "gameplay", "jogo", "jogos", "videojuego", "jogada",
            "clutch", "ace", "kill", "kills", "headshot", "minecraft", "fortnite", "valorant", "cs2",
            "csgo", "gta", "gta rp", "freefire", "free fire", "roblox", "warzone", "cod", "fifa",
            "ea fc", "lol", "league of legends", "elden ring", "god of war", "zelda", "mario",
            "playstation", "xbox", "nintendo", "steam", "esports", "streamer", "twitch", "speedrun",
            "boss", "pvp", "fps", "rpg", "pro player", "highlight",
        ],
        "exclude_keywords": ["receita", "maquiagem", "pregacao"],
    },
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
    """Retorna pontuação semântica (-100 se bloqueado por exclude_keywords, ou 0..100)."""
    title = str(item.get("title") or "")
    channel = str(item.get("channel") or "")
    norm_title = _normalize_text(title)
    norm_chan = _normalize_text(channel)
    norm_all = f"{norm_title} {norm_chan}".strip()
    title_tokens = set(norm_title.split())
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

    matched_title = 0
    matched_chan = 0
    seen_kw: set[str] = set()
    for kw in pos_terms:
        k_norm = _normalize_text(kw).strip()
        if not k_norm or k_norm in seen_kw:
            continue
        seen_kw.add(k_norm)
        if _keyword_in_text(k_norm, norm_title, title_tokens):
            matched_title += 1
        elif _keyword_in_text(k_norm, norm_chan, chan_tokens):
            matched_chan += 1

    if matched_title > 0:
        score += min(70, 35 + (matched_title - 1) * 15)
    if matched_chan > 0:
        score += min(30, 20 + (matched_chan - 1) * 8)

    return min(100, score)


def _infer_orientation(item: dict[str, Any]) -> str:
    """Infere orientação '9:16' ou '16:9' a partir de dimensões, URL, tags e plataforma."""
    title = str(item.get("title") or "").lower()
    url = str(item.get("url") or "").lower()
    plat = str(item.get("platform") or "").lower()

    # Títulos explicitamente marcados como #shorts / #shortsfeed / #reels são verticais 9:16 em qualquer plataforma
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
            merged.extend((by_lang.get(k) or [])[:2])
        return merged or niche_info["hashtags"]
    return by_lang.get(lang) or niche_info["hashtags"]


def _title_matches_language(title: str, language: str) -> bool:
    """Filtro suave de idioma para rejeitar scripts não-latinos (ex.: tailandês/árabe/cirílico/chinês) quando buscando PT/EN/ES."""
    if not title or language == "all":
        return True
    non_latin = sum(1 for ch in title if ord(ch) > 0x024F and not (0x2000 <= ord(ch) <= 0x1FFFF))
    if non_latin >= 3:
        return False
    return True


def _slugify_hashtag(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", (text or "").strip().lower())
    ascii_only = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", ascii_only)


def compute_viral_score(views: int, duration: float | None, is_short_feed: bool = False) -> int:
    """Pontuação 0..99 combinando alcance real (views) e formato ideal."""
    v = max(0, int(views or 0))
    view_pts = min(75.0, math.log10(v + 10) * 11.4) if v > 0 else 22.0
    if is_short_feed and not duration:
        dur_pts = 23.0
    else:
        dur = float(duration or 0.0)
        if 8.0 <= dur <= 75.0:
            dur_pts = 24.0
        elif 5.0 <= dur <= 120.0:
            dur_pts = 17.0
        elif 120.0 < dur <= 360.0:
            dur_pts = 13.0
        elif dur > 0:
            dur_pts = 9.0
        else:
            dur_pts = 14.0
    return max(10, min(99, int(round(view_pts + dur_pts))))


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

        # Detecta orientação real do item do YouTube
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
                "thumbnail": thumb,
                "viral_score": compute_viral_score(views, dur, is_short_feed=(orient == "9:16")),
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
    orientation: str = "9:16",
    sort_by: str = "views",
) -> list[dict[str, Any]]:
    """Busca em paralelo no YouTube suportando 9:16 (Shorts verticais), 16:9 (Horizontal) ou Todos,
    incluindo ordenação nativa por contagem de visualizações (sp=CAM...) para trazer os mais vistos primeiro."""
    niche_info = NICHES.get(niche, NICHES["memes"])
    lang_tags = list(_niche_hashtags(niche_info, language))
    dm_map = niche_info.get("dm_queries") or {}
    lang_key = (language or "pt").lower()
    lang_queries = list(dm_map.get(lang_key) or dm_map.get("pt") or [niche])

    rot_offset = ((max(1, int(page)) - 1) * 3) % max(1, len(lang_tags))
    rotated_tags = lang_tags[rot_offset:] + lang_tags[:rot_offset]
    chosen_tags = rotated_tags[:3]
    if len(rotated_tags) > 3:
        chosen_tags.append(rotated_tags[3])

    sub_q1 = lang_queries[(max(1, int(page)) - 1) % len(lang_queries)]
    sub_q2 = lang_queries[max(1, int(page)) % len(lang_queries)]

    # Códigos SP oficiais do YouTube (codificação simples %3D, nunca dupla %253D):
    # Sort=Views + Video + Short(<4m) = CAMSBBABGAE%3D
    # Sort=Relevance + Video + Short(<4m) = EgQQARgB
    # Sort=Views + Video = CAMSAhAB
    sp_views_short = "CAMSBBABGAE%3D"
    sp_rel_short = "EgQQARgB"
    sp_views_video = "CAMSAhAB"

    yt_short_sp_by_period = {
        "day": "EgQIAhAB",         # Hoje + curto (<4min)
        "week": "EgQIAxAB",        # Esta semana + curto (<4min)
        "month": "EgQIBBAB",       # Este mês + curto (<4min)
        "trending": sp_views_short,
    }
    yt_wide_sp_by_period = {
        "day": "EgIIAg%3D%3D",     # Hoje
        "week": "EgIIAw%3D%3D",    # Esta semana
        "month": "EgIIBA%3D%3D",   # Este mês
        "trending": sp_views_video,
    }

    sp_short = yt_short_sp_by_period.get(period, "EgQIAxAB")
    sp_wide = yt_wide_sp_by_period.get(period, "EgIIAw%3D%3D")
    orient = (orientation or "9:16").strip()
    custom = (query or "").strip()

    # Cada tarefa: (url, fetch_limit, is_short_feed, forced_orientation)
    tasks: list[tuple[str, int, bool, str | None]] = []
    pool_per_task = max(24, min(45, math.ceil(limit * 0.75)))

    if orient == "16:9":
        # Modo Horizontal 16:9: vídeos widescreen ordenados por Mais Vistos (sp=CAMSAhAB) + período
        if custom:
            q_main = quote_plus(f"{custom} -shorts")
            tasks.append((f"https://www.youtube.com/results?search_query={q_main}&sp={sp_views_video}", pool_per_task, False, "16:9"))
            tasks.append((f"https://www.youtube.com/results?search_query={q_main}&sp={sp_wide}", pool_per_task, False, "16:9"))
            q_alt = quote_plus(f"{custom} {sub_q1} -shorts")
            tasks.append((f"https://www.youtube.com/results?search_query={q_alt}&sp={sp_views_short}", 22, False, "16:9"))
        else:
            q1 = quote_plus(f"{sub_q1} -shorts")
            q2 = quote_plus(f"{sub_q2} -shorts")
            tasks.append((f"https://www.youtube.com/results?search_query={q1}&sp={sp_views_video}", pool_per_task, False, "16:9"))
            tasks.append((f"https://www.youtube.com/results?search_query={q1}&sp={sp_views_short}", pool_per_task, False, "16:9"))
            tasks.append((f"https://www.youtube.com/results?search_query={q2}&sp={sp_views_video}", pool_per_task, False, "16:9"))
            tasks.append((f"https://www.youtube.com/results?search_query={q2}&sp={sp_wide}", 24, False, "16:9"))
    elif orient == "9:16":
        # Modo Vertical 9:16 (Reels/Shorts): combina buscas de Curtos ordenadas por MAIS VISTOS (com views reais!) + feeds nativos #hashtag/shorts
        if custom:
            slug = _slugify_hashtag(custom.replace("shorts", ""))
            if slug:
                tasks.append((f"https://www.youtube.com/hashtag/{slug}/shorts", max(24, limit), True, "9:16"))
            q_enc = quote_plus(f"{custom} #shorts")
            tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&sp={sp_views_short}", pool_per_task, False, None))
            tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&sp={sp_rel_short}", pool_per_task, False, None))
            tasks.append((f"https://www.youtube.com/results?search_query={q_enc}&sp={sp_short}", 22, False, None))
        else:
            # 2 feeds nativos de hashtag no idioma escolhido + 3 buscas com views reais ordenadas por Mais Vistos / Relevância!
            for tag in chosen_tags[:2]:
                tasks.append((f"https://www.youtube.com/hashtag/{tag}/shorts", max(18, math.ceil(limit * 0.45)), True, "9:16"))
            tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(sub_q1 + ' #shorts')}&sp={sp_views_short}", pool_per_task, False, None))
            tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(sub_q2 + ' #shorts')}&sp={sp_views_short}", pool_per_task, False, None))
            tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(sub_q1 + ' shorts')}&sp={sp_rel_short}", 24, False, None))
    else:
        # Modo Todos (9:16 + 16:9 misturados, ambos com views reais)
        if custom:
            slug = _slugify_hashtag(custom.replace("shorts", ""))
            if slug:
                tasks.append((f"https://www.youtube.com/hashtag/{slug}/shorts", 20, True, "9:16"))
            tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(custom + ' #shorts')}&sp={sp_views_short}", 24, False, None))
            tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(custom + ' -shorts')}&sp={sp_views_video}", 24, False, "16:9"))
        else:
            for tag in chosen_tags[:2]:
                tasks.append((f"https://www.youtube.com/hashtag/{tag}/shorts", 18, True, "9:16"))
            tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(sub_q1 + ' #shorts')}&sp={sp_views_short}", 24, False, None))
            tasks.append((f"https://www.youtube.com/results?search_query={quote_plus(sub_q1 + ' -shorts')}&sp={sp_views_video}", 24, False, "16:9"))

    all_items: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=min(5, len(tasks))) as ex:
        futures = [ex.submit(_fetch_yt_playlist_flat, u, lim, is_sh, f_or) for u, lim, is_sh, f_or in tasks]
        for fut in futures:
            all_items.extend(fut.result())

    seen: dict[str, dict[str, Any]] = {}
    for item in all_items:
        dur = item.get("duration")
        if max_duration > 0 and dur and float(dur) > max_duration:
            continue
        if not _title_matches_language(item.get("title", ""), language):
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

        item["language"] = language
        if item["id"] not in seen or item["views"] > seen[item["id"]]["views"]:
            seen[item["id"]] = item

    if sort_by == "views":
        ranked = sorted(seen.values(), key=lambda r: (r["views"], r["viral_score"]), reverse=True)
    else:
        ranked = sorted(seen.values(), key=lambda r: (r["viral_score"], r["views"]), reverse=True)
    return ranked[: max(limit * 2, 80)]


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
    return search_youtube_shorts(niche, **kwargs)


def search_viral_videos(
    niche: str = "memes",
    query: str = "",
    source: str = "all",
    limit: int = 40,
    max_duration: int = 90,
    period: str = "week",
    language: str = "pt",
    respect_cooldown: bool = True,
    safe_copyright_only: bool = False,
    page: int = 1,
    exclude_ids: list[str] | None = None,
    orientation: str = "9:16",
    sort_by: str = "views",
    strict_niche: bool = True,
) -> dict[str, Any]:
    """Busca consolidada no Radar Viral com:
    - Alternância 9:16 (Vertical Reels/Shorts) vs 16:9 (Horizontal) vs Todos
    - Filtro semântico preciso por nicho (remove vídeos fora do assunto)
    - Ordenação por Mais Vistos Primeiro ('views'), Melhor Nota ('viral_score') ou Balanceado ('balanced')
    """
    niche_info = NICHES.get(niche, NICHES["memes"])
    lang_tags = _niche_hashtags(niche_info, language)
    effective_query = (query or "").strip() or f"#{lang_tags[0]}"
    orient = orientation if orientation in ("9:16", "16:9", "all") else "9:16"
    sort_mode = sort_by if sort_by in ("views", "viral_score", "balanced") else "views"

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
            # Em 9:16 ou fonte única, busca pool maior do YouTube para ter mais vídeos de altíssimas views após filtro preciso
            yt_lim = max(limit, 50) if (source == "youtube" or orient == "9:16") else max(28, int(limit * 0.65))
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
                        ),
                        [],
                    ),
                )
            )

        # Fontes majoritariamente horizontais (16:9): inclui em 'all' apenas quando orient != '9:16' (ou se usuário escolheu explicitamente a fonte)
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

        # Bilibili só entra em 'all' se idioma global OU nicho anime/gaming (evita poluição chinesa em nichos PT-BR!)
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

    # 1. Deduplicação + exclusão de já publicados + inferência de orientação e relevância semântica
    dedup: dict[str, dict[str, Any]] = {}
    for it in items:
        norm_u = str(it.get("url") or "").strip().rstrip("/").lower()
        if not norm_u or norm_u in published_urls:
            continue
        item_copy = dict(it)
        item_copy["orientation"] = _infer_orientation(item_copy)
        rel = _score_niche_relevance(item_copy, niche_info, custom_query=query)
        item_copy["relevance_score"] = rel
        item_copy["niche_match"] = rel >= 20
        prev = dedup.get(item_copy["url"])
        if prev is None or int(item_copy.get("views") or 0) > int(prev.get("views") or 0):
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

    # 3. Filtro semântico rigoroso de nicho (remove vídeos fora do assunto!)
    non_blocked = [c for c in candidates if c["relevance_score"] >= 0]
    on_topic = [c for c in non_blocked if c["relevance_score"] >= 20]

    filtered_out_count = max(0, total_before_filter - len(on_topic))
    if strict_niche:
        if len(on_topic) >= min(5, limit):
            working = on_topic
        elif on_topic:
            # Poucos itens exatos: prioriza os exatos no topo e completa suavemente se necessário
            working = on_topic + [c for c in non_blocked if c not in on_topic][: max(0, min(6, limit) - len(on_topic))]
        else:
            working = non_blocked
    else:
        working = non_blocked

    # 4. Separa inéditos vs vistos em rodadas anteriores
    fresh: list[dict[str, Any]] = []
    seen_before: list[dict[str, Any]] = []
    for it in working:
        if it["id"] in excl or it["url"] in excl:
            seen_before.append(it)
        else:
            fresh.append(it)

    # 5. Ordenação determinística sem ruído aleatório: Mais Vistos Primeiro ou Melhor Nota!
    def _rank_key(r: dict[str, Any]) -> tuple:
        views = int(r.get("views") or 0)
        vscore = int(r.get("viral_score") or 0)
        rel = int(r.get("relevance_score") or 0)
        is_match = 1 if r.get("niche_match") else 0
        if sort_mode == "views":
            return (is_match, views, vscore, rel)
        if sort_mode == "viral_score":
            return (is_match, vscore, views, rel)
        # balanced: combina nota viral + precisão do nicho + views
        combo = int(round(vscore * 0.65 + rel * 0.35))
        return (is_match, combo, views)

    fresh.sort(key=_rank_key, reverse=True)
    seen_before.sort(key=_rank_key, reverse=True)

    combined = fresh + seen_before if len(fresh) < max(6, limit // 2) else fresh
    final_items = combined[:limit]

    return {
        "niche": niche,
        "language": language,
        "orientation": orient,
        "sort_by": sort_mode,
        "strict_niche": strict_niche,
        "query": effective_query,
        "page": page,
        "filtered_out_count": filtered_out_count,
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
