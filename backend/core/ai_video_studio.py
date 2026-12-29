"""Estúdio de Criação de Vídeos com IA em Série (Novelas, Histórias por Capítulos, Prompts que Convertem).
Gera roteiro multi-capítulos com Bíblia Visual de personagens, imagens/cenas 9:16, animação Ken Burns,
narração neural gratuita com legendas sincronizadas palavra por palavra e salva direto na Biblioteca."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import random
import re
import shutil
import subprocess
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

import httpx
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from backend.core.composer import OUT_H, OUT_W, _escape_ffmpeg_path, strip_video_metadata
from backend.core.config import (
    AI_SERIES_DIR,
    AUDIO_TRACKS_DIR,
    CACHE_DIR,
    CLIPS_DIR,
    ensure_dirs,
    find_ffmpeg,
    find_ffprobe,
    load_settings,
)
from backend.core.encoders import render_with_fallback
from backend.core.llm_providers import generate_json
from backend.core.subtitles import generate_ass
from backend.core.tts_audio import synthesize_narration


def _probe_audio_duration(audio_path: Path, fallback: float = 3.5) -> float:
    ffprobe = find_ffprobe()
    if not ffprobe or not audio_path.exists():
        return fallback
    proc = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    try:
        val = float((proc.stdout or "").strip())
        return max(0.8, val) if val > 0 else fallback
    except Exception:
        return fallback


def _probe_has_audio(media_path: Path) -> bool:
    """Verifica se um arquivo MP4/MOV/WEBM possui faixa de áudio real (ex.: fala lip-sync do Google Flow / Veo 3)."""
    ffprobe = find_ffprobe()
    if not ffprobe or not media_path.exists():
        return False
    proc = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=codec_type",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return "audio" in (proc.stdout or "").lower()

SERIES_GENRES: list[dict[str, str]] = [
    {
        "id": "novela",
        "label": "Novela / Drama Emocional",
        "desc": "Traição, segredo de família, reviravolta justa e ganchos viciantes",
        "sample": "Uma faxineira humilde descobre que o CEO que a humilhou na frente de todos é o pai que a abandonou há 20 anos.",
    },
    {
        "id": "nostalgia_retro",
        "label": "Retrô / Vintage & Nostalgia (Anos 50 a 2000)",
        "desc": "Estilo vintage clássico e nostalgia brasileira: costumes, tecnologias, aparelhos, hábitos, roupas, músicas, carros e tudo que marcou época",
        "sample": "Sexta-feira à noite nos anos 90: ir à locadora escolher fitas VHS, rebobinar antes de devolver e assistir na TV de tubo com a família.",
    },
    {
        "id": "suspense",
        "label": "Suspense / Mistério / Terror",
        "desc": "Tensão crescente, pistas ocultas e plot twist no último segundo",
        "sample": "Um motorista de aplicativo aceita uma corrida às 3h da manhã e percebe que o endereço de destino é a própria casa dele.",
    },
    {
        "id": "fe",
        "label": "Fé / Milagre / Superação",
        "desc": "Histórias emocionantes de fé, esperança e virada inesperada",
        "sample": "Um pai desempregado decide dividir seu último pão com um desconhecido na chuva — na manhã seguinte sua vida muda para sempre.",
    },
    {
        "id": "motivacional",
        "label": "Motivacional / Virada de Vida",
        "desc": "Da rejeição ao sucesso, lições marcantes que geram compartilhamento",
        "sample": "Todos riram quando ele começou a vender marmitas numa bicicleta velha. Em 3 capítulos, veja o que aconteceu.",
    },
    {
        "id": "curiosidades",
        "label": "Curiosidades / Mistérios Reais",
        "desc": "Fatos históricos e enigmas divididos em episódios de alta retenção",
        "sample": "Os 3 segredos mais bizarros escondidos nas profundezas do oceano que a ciência só descobriu recentemente.",
    },
    {
        "id": "receitas",
        "label": "Receita / História que Converte",
        "desc": "Gancho forte + narrativa envolvente + CTA para salvar e seguir",
        "sample": "A receita secreta da vó que salvou a padaria da família da falência — dividida em segredos rápidos.",
    },
    {
        "id": "anime",
        "label": "Anime / Fantasia Épica",
        "desc": "Protagonista subestimado, despertar de poder e batalhas em arcos",
        "sample": "O aprendiz sem magia expulso da guilda desperta uma relíquia proibida capaz de reescrever o tempo.",
    },
    {
        "id": "viagens",
        "label": "Viagens & Paisagens Paradisíacas",
        "desc": "Praias turquesa, ilhas tropicais, montanhas surreais e destinos dos sonhos com alta retenção e compartilhamento",
        "sample": "Os 4 paraísos escondidos na Terra com águas tão cristalinas que parecem irreais — qual deles você escolheria para acordar amanhã?",
    },
    {
        "id": "humor_cartoon",
        "label": "Humor Caloteiro / Memes Cartoon BR (0% Copyright)",
        "desc": "Mini-episódios curtos (20s–30s) 100% originais com personagem cartoon malandro próprio, ironia e piadas do dia a dia brasileiro — passa limpo na Meta!",
        "sample": "Zé Bico, um passarinho cartoon malandro e folgado, tenta convencer o cobrador que o salário ainda não caiu — enquanto compra um açaí gigante parcelado em 12x.",
    },
    {
        "id": "custom",
        "label": "Prompt Livre / Personalizado",
        "desc": "Você descreve exatamente o estilo, formato e objetivo de conversão",
        "sample": "",
    },
]

VISUAL_STYLES: list[dict[str, str]] = [
    {
        "id": "cinematic",
        "label": "Cinematográfico Realista",
        "prompt_suffix": "cinematic film still, photorealistic, dramatic lighting, shallow depth of field, 8k, vertical 9:16 composition, no text, no watermark",
        "palette": ("#0f172a", "#1e293b", "#f59e0b"),
    },
    {
        "id": "dark_suspense",
        "label": "Dark / Suspense Noir",
        "prompt_suffix": "dark moody thriller cinematography, neon shadows, rain reflections, dramatic contrast, vertical 9:16, no text, no watermark",
        "palette": ("#09090b", "#18181b", "#ef4444"),
    },
    {
        "id": "anime",
        "label": "Anime Cinematográfico",
        "prompt_suffix": "high budget anime movie still, Makoto Shinkai dramatic lighting, vivid colors, expressive characters, vertical 9:16, no text",
        "palette": ("#1e1b4b", "#312e81", "#ec4899"),
    },
    {
        "id": "pixar_3d",
        "label": "3D Estilizado / Animação",
        "prompt_suffix": "3D animated film render, expressive character design, warm volumetric lighting, rich textures, vertical 9:16, no text",
        "palette": ("#172554", "#1d4ed8", "#38bdf8"),
    },
    {
        "id": "painting",
        "label": "Pintura Dramática / Épica",
        "prompt_suffix": "epic dramatic oil painting illustration, golden hour light rays, rich atmospheric storytelling, vertical 9:16, no text",
        "palette": ("#1c1917", "#44403c", "#fbbf24"),
    },
    {
        "id": "retro_vlog_golden",
        "label": "Vlog Retrô Realista BR (Golden Hour · Estilo Veo 3)",
        "prompt_suffix": "hyper-realistic vertical 9:16 live-action Brazilian footage, warm late-afternoon golden-hour natural sunlight, authentic everyday Brazilian street and home textures, natural skin tones, shallow depth of field, handheld documentary realism, no subtitles, no text, no watermark",
        "palette": ("#271912", "#6b3e26", "#f59e0b"),
    },
    {
        "id": "vintage_50s_70s",
        "label": "Vintage Clássico 35mm (Anos 50, 60 & 70)",
        "prompt_suffix": "authentic 1950s 1960s 1970s vintage Kodachrome 35mm film photography aesthetic, warm nostalgic sepia and amber sunlight, classic mid-century Brazilian home and street details, gentle analog film grain, vertical 9:16, no text, no watermark",
        "palette": ("#291d14", "#5c3d28", "#f59e0b"),
    },
    {
        "id": "kodak_80s",
        "label": "Álbum de Fotos Kodak (Anos 80)",
        "prompt_suffix": "authentic 1980s Kodak 35mm family photo album aesthetic, warm golden afternoon sunlight, slightly faded pastel analog colors, authentic 1980s Brazilian household and fashion details, vertical 9:16, no text, no watermark",
        "palette": ("#2b1820", "#6b2d43", "#fb923c"),
    },
    {
        "id": "vhs_90s",
        "label": "VHS / TV de Tubo (Anos 80 & 90)",
        "prompt_suffix": "authentic 1980s and 1990s nostalgic VHS camcorder footage aesthetic, warm analog 35mm film grain, cozy vintage living room tungsten glow, retro CRT television atmosphere, nostalgic childhood memories, vertical 9:16, no text, no watermark",
        "palette": ("#1f1226", "#3b1d45", "#fb923c"),
    },
    {
        "id": "retro_2000s",
        "label": "Nostalgia Anos 2000 (Y2K / Lan House)",
        "prompt_suffix": "nostalgic early 2000s Y2K candid photograph aesthetic, warm compact digital camera flash, retro cyber cafe and 2000s bedroom decor, nostalgic warm amber and cyan tones, vertical 9:16, no text, no watermark",
        "palette": ("#0f172a", "#1e3a5f", "#f472b6"),
    },
    {
        "id": "paradise_4k",
        "label": "Paisagens Paradisíacas 4K Drone",
        "prompt_suffix": "breathtaking aerial drone photography of a tropical paradise landscape, crystal clear turquoise water, golden hour sunlight, ultra realistic 8k National Geographic travel photography, vivid natural colors, vertical 9:16 composition, no text, no watermark",
        "palette": ("#064e3b", "#0284c7", "#38bdf8"),
    },
    {
        "id": "cartoon_retro_br",
        "label": "Cartoon Clássico Retrô 2D (Original · 0% Copyright)",
        "prompt_suffix": "classic 1950s hand-drawn slapstick 2D cartoon animation frame, expressive mischievous original tropical bird mascot character with cheeky grin and bright feathers, bold clean ink outlines, vibrant retro technicolor cel shading, hilarious exaggerated comedy reaction, vertical 9:16 composition, no text, no watermark, original character design",
        "palette": ("#450a0a", "#b91c1c", "#facc15"),
    },
]

CTA_MODES: list[dict[str, str]] = [
    {"id": "follow_next", "label": "Gancho de Série (Siga para a Parte X!)"},
    {"id": "comment_debate", "label": "Pergunta para Comentários (O que você faria?)"},
    {"id": "link_bio", "label": "Conversão Comercial (Link na Bio / Comente EU QUERO)"},
    {"id": "none", "label": "Sem CTA explícito"},
]

READY_PROMPTS: list[dict[str, Any]] = [
    {
        "id": "novela_faxineira_ceo",
        "genre": "novela",
        "title": "A Faxineira e o CEO (Reviravolta de Família)",
        "chapters": 5,
        "visual_style": "cinematic",
        "cta_mode": "follow_next",
        "premise": "Uma faxineira humilde que trabalha à noite num prédio de luxo é humilhada na frente de todos pelo CEO milionário, sem que ele saiba que ela é a filha que ele abandonou há 20 anos e que carrega a única prova no cordão no pescoço.",
    },
    {
        "id": "novela_bilionario_disfarcado",
        "genre": "novela",
        "title": "O Bilionário Disfarçado de Entregador",
        "chapters": 4,
        "visual_style": "cinematic",
        "cta_mode": "follow_next",
        "premise": "Para descobrir quem realmente merece herdar sua rede de restaurantes, um bilionário se disfarça de entregador humilde e só uma garçonete o trata com dignidade — até o dia da reunião decisiva.",
    },
    {
        "id": "novela_testamento",
        "genre": "novela",
        "title": "O Segredo do Testamento da Avó",
        "chapters": 4,
        "visual_style": "cinematic",
        "cta_mode": "comment_debate",
        "premise": "Os parentes ricos brigam pela mansão no dia da leitura do testamento, mas ficam em choque quando o advogado revela que a avó deixou tudo para a vizinha que cuidou dela em silêncio por 8 anos.",
    },
    {
        "id": "retro_antes_hoje_tecnologia",
        "genre": "nostalgia_retro",
        "retro_category": "antes_hoje",
        "decade": "90s",
        "script_format": "antes_hoje_host",
        "target_duration": 55,
        "title": "🎬 Antes × Hoje (Vlog Apresentador): Orelhão × iPhone, 4shared × Spotify, Locadora × Netflix e Ruas Vazias",
        "chapters": 1,
        "visual_style": "retro_vlog_golden",
        "cta_mode": "none",
        "premise": "Vídeo viral estilo Vlog Nostálgico Antes × Hoje com o mesmo jovem apresentador brasileiro em cena falando direto pra câmera sob luz dourada de fim de tarde: abre no contraste do orelhão azul com o iPhone na mão e alterna cortes rápidos de 4 segundos entre 4shared × Spotify, locadora de DVD × Netflix, amigos rindo na calçada × cada um no celular, álbum físico de fotos com a avó × galeria infinita, mesa de família reunida × mesa silenciosa nas telas, encerrando na rua de paralelepípedo cheia de crianças brincando × rua vazia hoje.",
    },
    {
        "id": "retro_antes_hoje_infancia_rua",
        "genre": "nostalgia_retro",
        "retro_category": "antes_hoje",
        "decade": "90s",
        "script_format": "antes_hoje_host",
        "target_duration": 55,
        "title": "🎬 Antes × Hoje (Vlog Apresentador): Infância na Rua, Lan House, Fita K7 e Tarde Sem Celular",
        "chapters": 1,
        "visual_style": "retro_vlog_golden",
        "cta_mode": "none",
        "premise": "Vlog Nostálgico Antes × Hoje com jovem apresentador brasileiro em cena: contrasta em cortes secos de 4 segundos a infância de rua nos anos 90/2000 com o mundo de hoje — tocar campainha pra chamar o amigo × mandar mensagem no WhatsApp, jogar na lan house lado a lado × jogar online sozinho no quarto, assoprar fita de videogame × baixar jogo em segundos, esperar a mãe chamar no portão × notificação na tela, soltar pipa e jogar golzinho na rua × quartos fechados e ruas vazias.",
    },
    {
        "id": "retro_antes_hoje_escola_amigos",
        "genre": "nostalgia_retro",
        "retro_category": "antes_hoje",
        "decade": "2000s",
        "script_format": "antes_hoje_host",
        "target_duration": 55,
        "title": "🎬 Antes × Hoje (Vlog Apresentador): Escola no Brasil — Mimeógrafo, Bilhetinho de Papel e Recreio Real",
        "chapters": 1,
        "visual_style": "retro_vlog_golden",
        "cta_mode": "none",
        "premise": "Vlog Nostálgico Antes × Hoje com jovem apresentador brasileiro em cena: contrasta em cenas curtas de 4 segundos a época da escola no Brasil — pesquisar trabalho na enciclopédia Barsa × perguntar pra IA em 2 segundos, passar bilhetinho dobrado na aula × conversar por grupo no celular, cheiro de álcool da prova no mimeógrafo × prova digital, caderno encapado com papel contact e figurinha × tablet, recreio correndo no pátio × alunos sentados olhando pra tela.",
    },
    {
        "id": "retro_antes_hoje_familia_domingo",
        "genre": "nostalgia_retro",
        "retro_category": "antes_hoje",
        "decade": "80s",
        "script_format": "antes_hoje_host",
        "target_duration": 55,
        "title": "🎬 Antes × Hoje (Vlog Apresentador): Domingo em Família — Cadeira na Calçada, TV de Tubo e Visita Sem Avisar",
        "chapters": 1,
        "visual_style": "retro_vlog_golden",
        "cta_mode": "none",
        "premise": "Vlog Nostálgico Antes × Hoje com jovem apresentador brasileiro em cena: contrasta em cortes secos de 4 segundos os domingos de família no Brasil — visitar os avós de surpresa com bolo na mão × mandar só um bom dia no grupo, toda a família na frente de uma única TV de tubo × cada um no seu quarto com uma tela, cadeiras de fio na calçada conversando com vizinhos × portões fechados, câmera de filme 36 poses revelada na loja × mil fotos esquecidas na nuvem.",
    },
    {
        "id": "retro_brincadeiras_90",
        "genre": "nostalgia_retro",
        "retro_category": "habitos",
        "decade": "90s",
        "title": "Infância no Brasil nos Anos 90: Brincadeiras de Rua, Tazos e Tarde Sem Celular",
        "chapters": 4,
        "visual_style": "vhs_90s",
        "cta_mode": "comment_debate",
        "premise": "Série nostálgica 100% brasileira sobre a rotina real das crianças nos anos 90: brincar de taco, queimada, bolinha de gude e carrinho de rolimã na rua até escurecer, colecionar tazos do salgadinho, soltar pipa e só entrar em casa quando a mãe chamava no portão.",
    },
    {
        "id": "retro_casa_tv_novela_80_90",
        "genre": "nostalgia_retro",
        "retro_category": "costumes",
        "decade": "80s",
        "title": "A Vida em Casa no Brasil (Anos 80 e 90): TV de Tubo, Bombril na Antena e Novela das 8",
        "chapters": 4,
        "visual_style": "kodak_80s",
        "cta_mode": "comment_debate",
        "premise": "Memórias reais das casas brasileiras nos anos 80 e 90: colocar bombril na antena da TV de tubo, a família inteira reunida no sofá na hora da novela das 8, rebobinar fita cassete com caneta Bic, encerar o chão de taco com enceradeira barulhenta e colocar capa de crochê no botijão de gás.",
    },
    {
        "id": "retro_tecnologia_br_2000",
        "genre": "nostalgia_retro",
        "retro_category": "tecnologias",
        "decade": "2000s",
        "title": "Anos 2000 no Brasil: Internet Discada da Meia-Noite, Lan House, MSN e Orkut",
        "chapters": 4,
        "visual_style": "retro_2000s",
        "cta_mode": "comment_debate",
        "premise": "A adolescência brasileira nos anos 2000: esperar dar meia-noite para conectar a internet discada pagando só 1 pulso, ouvir o barulho do modem 56k, pagar R$ 2 por hora na lan house jogando Counter-Strike, mandar 'chamar atenção' no MSN, escrever depoimentos no Orkut e jogar cobrinha no celular tijolão.",
    },
    {
        "id": "retro_escola_roupas_80_90",
        "genre": "nostalgia_retro",
        "retro_category": "roupas",
        "decade": "80s",
        "title": "Escola, Roupas e Calçados dos Anos 80 e 90 (Kichute, Conga, Pochete e Mimeógrafo)",
        "chapters": 4,
        "visual_style": "kodak_80s",
        "cta_mode": "comment_debate",
        "premise": "Detalhes inesquecíveis do dia a dia brasileiro nos anos 80 e 90: ir para a escola de Kichute, Conga, Bamba ou Melissa com cheiro de chiclete, sentir o cheiro de álcool da prova no mimeógrafo, usar pochete, calça jeans cintura alta, ombreiras e encapar caderno com papel contact.",
    },
    {
        "id": "vintage_domingo_casa_avo_60_70",
        "genre": "nostalgia_retro",
        "retro_category": "costumes",
        "decade": "vintage_50_70",
        "title": "Domingo na Casa da Avó (Anos 60 e 70): Rádio AM, Filtro de Barro e Café no Pano",
        "chapters": 4,
        "visual_style": "vintage_50s_70s",
        "cta_mode": "comment_debate",
        "premise": "Uma viagem vintage aos domingos de família nos anos 60 e 70 no Brasil: acordar com o cheiro de café coado no coador de pano, água fresca no filtro de barro com copo de alumínio, toalha de renda na mesa, rádio AM valvulado narrando futebol e a família inteira almoçando sem nenhuma tela por perto.",
    },
    {
        "id": "vintage_cadeira_calcada_vizinhos",
        "genre": "nostalgia_retro",
        "retro_category": "costumes",
        "decade": "vintage_50_70",
        "title": "O Costume Esquecido de Sentar na Calçada à Tardinha e Visitar Sem Avisar",
        "chapters": 3,
        "visual_style": "vintage_50s_70s",
        "cta_mode": "comment_debate",
        "premise": "Como eram os hábitos de vizinhança nos anos 60, 70 e 80: colocar cadeiras de fio na calçada no fim da tarde, conversar de portão em portão, fazer visita surpresa com bolo recém-saído do forno e pedir uma xícara de açúcar emprestada sem mandar mensagem antes.",
    },
    {
        "id": "vintage_vendinha_caderneta_fiado",
        "genre": "nostalgia_retro",
        "retro_category": "costumes",
        "decade": "vintage_50_70",
        "title": "A Vendinha do Bairro (Anos 60 e 70): Caderneta do Fiado, Leite em Garrafa e Pão no Papel",
        "chapters": 3,
        "visual_style": "vintage_50s_70s",
        "cta_mode": "comment_debate",
        "premise": "O encanto das antigas mercearias e armazéns de secos e molhados: o leiteiro deixando garrafa de vidro na porta de manhã, comprar arroz pesado na balança de pratos, pão quente embrulhado em papel pardo e o dono anotando tudo na caderneta do fiado baseada apenas na palavra.",
    },
    {
        "id": "vintage_telefone_disco_orelhao",
        "genre": "nostalgia_retro",
        "retro_category": "tecnologias",
        "decade": "80s",
        "title": "Telefone de Disco, Orelhão de Ficha e Lista Amarela: Como a Gente Se Comunicava!",
        "chapters": 4,
        "visual_style": "kodak_80s",
        "cta_mode": "comment_debate",
        "premise": "Antes do smartphone, falar com alguém era toda uma aventura: girar o disco pesado do telefone fixo, decorar 15 números de cabeça, procurar endereços na lista telefônica gigante, fazer fila no orelhão da esquina segurando fichas de metal e ouvir a ficha cair no meio da conversa.",
    },
    {
        "id": "retro_camera_filme_36_poses",
        "genre": "nostalgia_retro",
        "retro_category": "tecnologias",
        "decade": "90s",
        "title": "Câmera de Filme 36 Poses: Quando Cada Foto Era um Tesouro (e Revelar Era Surpresa!)",
        "chapters": 3,
        "visual_style": "vhs_90s",
        "cta_mode": "comment_debate",
        "premise": "A ansiedade gostosa da fotografia analógica nos anos 80 e 90: economizar cada clique do rolo Kodak de 24 ou 36 poses, não abrir a tampa pra não queimar o filme, levar pra revelar na loja e descobrir dias depois que metade saiu de olho fechado ou com o dedo na lente.",
    },
    {
        "id": "vintage_aparelhos_sumiram_casa",
        "genre": "nostalgia_retro",
        "retro_category": "tecnologias",
        "decade": "vintage_50_70",
        "title": "Aparelhos Antigos Que Todo Mundo Tinha em Casa — e Hoje Parecem de Outro Planeta",
        "chapters": 4,
        "visual_style": "vintage_50s_70s",
        "cta_mode": "comment_debate",
        "premise": "Um passeio fascinante pelos aparelhos clássicos que faziam parte de toda casa entre os anos 50 e 80: máquina de escrever Olivetti com fita de tinta, ferro de passar pesado, despertador mecânico de sino duplo, TV preto e branco com estabilizador de voltagem e rádio de pilha na cozinha.",
    },
    {
        "id": "retro_locadora_vhs_videocassete",
        "genre": "nostalgia_retro",
        "retro_category": "tecnologias",
        "decade": "90s",
        "title": "O Ritual Sagrado da Locadora de VHS na Sexta à Noite (Anos 90)",
        "chapters": 3,
        "visual_style": "vhs_90s",
        "cta_mode": "comment_debate",
        "premise": "O cheiro inconfundível das locadoras de vídeo nos anos 90: passar uma hora escolhendo fitas pela capa nas prateleiras de lançamento, levar a promoção do fim de semana, ajustar o tracking no videocassete e não esquecer de rebobinar a fita antes de devolver na segunda-feira.",
    },
    {
        "id": "vintage_moda_elegante_50_60_70",
        "genre": "nostalgia_retro",
        "retro_category": "roupas",
        "decade": "vintage_50_70",
        "title": "Moda Vintage dos Anos 50, 60 e 70: Elegância nas Ruas, Vestido Rodado e Boca de Sino",
        "chapters": 4,
        "visual_style": "vintage_50s_70s",
        "cta_mode": "comment_debate",
        "premise": "Como as pessoas se vestiam com capricho nas décadas de 50, 60 e 70: homens de terno de linho, chapéu e brilhantina até para ir ao centro, mulheres de vestido rodado, saia godê, lenço no pescoço e óculos gatinho — até a explosão hippie das calças boca de sino e camisas floridas nos anos 70.",
    },
    {
        "id": "retro_moda_y2k_anos_2000",
        "genre": "nostalgia_retro",
        "retro_category": "roupas",
        "decade": "2000s",
        "title": "Moda e Cabelos dos Anos 2000: O Estilo Que Todo Jovem Usava e Hoje Dá Saudade!",
        "chapters": 3,
        "visual_style": "retro_2000s",
        "cta_mode": "comment_debate",
        "premise": "O guarda-roupa inesquecível dos anos 2000 no Brasil: calça jeans cintura baixa, regata sobreposta, tênis largo de skate, pulseira de silicone colorida, colar de bolinha, cabelo espetado com muito gel e mechas loiras — a moda que dominava a escola e o shopping.",
    },
    {
        "id": "vintage_vitrola_discos_vinil",
        "genre": "nostalgia_retro",
        "retro_category": "musicas",
        "decade": "vintage_50_70",
        "title": "A Magia da Vitrola e dos Discos de Vinil (Anos 60 e 70): Quando Ouvir Música Era um Ritual",
        "chapters": 3,
        "visual_style": "vintage_50s_70s",
        "cta_mode": "comment_debate",
        "premise": "O prazer quase terapêutico de ouvir música no vinil nos anos 60 e 70: tirar o LP da capa com arte gigante, limpar a poeira com flanela, pousar a agulha na vitrola, ouvir aquele chiadinho quente e escutar o Lado A e o Lado B inteiros sem pular nenhuma faixa.",
    },
    {
        "id": "retro_fita_k7_radio_walkman",
        "genre": "nostalgia_retro",
        "retro_category": "musicas",
        "decade": "80s",
        "title": "Gravar Música do Rádio em Fita K7, Walkman e Caneta Bic (Anos 80 e 90)",
        "chapters": 4,
        "visual_style": "kodak_80s",
        "cta_mode": "comment_debate",
        "premise": "A arte de montar uma playlist antes do streaming: ficar colado no rádio esperando sua música tocar com o dedo pronto no botão REC, passar raiva quando o locutor falava em cima da introdução, rebobinar a fita K7 com caneta Bic e andar de ônibus com Walkman e pilhas quase acabando.",
    },
    {
        "id": "retro_discman_cd_kazaa_2000",
        "genre": "nostalgia_retro",
        "retro_category": "musicas",
        "decade": "2000s",
        "title": "Era do Discman, CD Gravado no Nero e Baixar MP3 no Kazaa / eMule (Anos 2000)",
        "chapters": 3,
        "visual_style": "retro_2000s",
        "cta_mode": "comment_debate",
        "premise": "Ouvir música nos anos 2000 era pura emoção: levar 3 horas pra baixar uma música em MP3 no Kazaa ou eMule torcendo pra não ser vírus, gravar CD-R no Nero escrevendo o nome com caneta de CD, andar com Discman que pulava a faixa a cada buraco na rua e lotar o MP3 player de 128MB.",
    },
    {
        "id": "retro_bailinhos_garagem_70_80",
        "genre": "nostalgia_retro",
        "retro_category": "musicas",
        "decade": "80s",
        "title": "Bailinhos de Garagem, Som 3-em-1 e Discotecas (Anos 70 e 80): Como Eram as Festas!",
        "chapters": 3,
        "visual_style": "kodak_80s",
        "cta_mode": "comment_debate",
        "premise": "Como a juventude se divertia nas festas de garagem dos anos 70 e 80: som 3-em-1 Gradiente com caixas de madeira enormes, luz negra e lâmpada colorida girando, hora das músicas lentas para dançar de rosto colado e ponche na jarra sem ninguém filmando no celular.",
    },
    {
        "id": "retro_viagem_carro_sem_gps",
        "genre": "nostalgia_retro",
        "retro_category": "habitos",
        "decade": "80s",
        "title": "Viajar de Carro Sem GPS e Sem Ar-Condicionado (Anos 70, 80 e 90)",
        "chapters": 4,
        "visual_style": "kodak_80s",
        "cta_mode": "comment_debate",
        "premise": "A aventura épica das viagens em família de carro nos anos 70, 80 e 90: bagagem amarrada no bagageiro do teto, mapa rodoviário gigante de papel aberto no banco do carona, vidro na manivela, farofa com frango assado na parada do posto e crianças brincando de contar placas de carros na estrada.",
    },
    {
        "id": "retro_colecoes_febres_escola",
        "genre": "nostalgia_retro",
        "retro_category": "habitos",
        "decade": "90s",
        "title": "Febres Que Paravam a Escola: Papel de Carta Perfumado, Tamagotchi, Álbum e Questionário",
        "chapters": 3,
        "visual_style": "vhs_90s",
        "cta_mode": "comment_debate",
        "premise": "As manias que todo mundo levava escondido na mochila nos anos 80 e 90: trocar papel de carta perfumado no recreio, cuidar do bichinho virtual Tamagotchi pra não morrer na aula, bater bafo com figurinhas e responder segredos no caderno de perguntas da turma.",
    },
    {
        "id": "vintage_carros_lendarios_brasil",
        "genre": "nostalgia_retro",
        "retro_category": "carros_ruas",
        "decade": "vintage_50_70",
        "title": "Carros Clássicos Que Marcaram Gerações no Brasil: Fusca, Kombi, Opala, Brasília e Chevette",
        "chapters": 4,
        "visual_style": "vintage_50s_70s",
        "cta_mode": "comment_debate",
        "premise": "Homenagem aos carros clássicos que cruzavam as ruas brasileiras dos anos 60 aos 90: o ronco inconfundível do Fusca, a Kombi levando a família inteira pra praia, o luxo do Opala 6 cilindros, o Chevette, a Brasília e o toca-fitas com frente destacável no painel.",
    },
    {
        "id": "retro_cinema_rua_fliperama_banca",
        "genre": "nostalgia_retro",
        "retro_category": "carros_ruas",
        "decade": "80s",
        "title": "Cinema de Rua, Fliperama de Ficha e Banca de Jornal: Os Pontos de Encontro Antigos",
        "chapters": 3,
        "visual_style": "kodak_80s",
        "cta_mode": "comment_debate",
        "premise": "Os lugares que eram o coração do bairro nos anos 70, 80 e 90: fila dobrando o quarteirão no cinema de rua de uma sala gigante, gastar o troco do pão nas máquinas de fliperama do boteco jogando Street Fighter e passar na banca de jornal para comprar gibis e revistas de pôster.",
    },
    {
        "id": "retro_doces_guloseimas_infancia",
        "genre": "nostalgia_retro",
        "retro_category": "comidas",
        "decade": "90s",
        "title": "Doces e Sabores da Infância Antiga: Bala Soft, Ploc, Guarda-Chuvinha, Ki-Suco e Tubaína",
        "chapters": 4,
        "visual_style": "vhs_90s",
        "cta_mode": "comment_debate",
        "premise": "Os sabores que transportam a gente direto no tempo: comprar geladinho no portão da vizinha, guardar moedas pra chiclete Ploc e Ping Pong com figurinha, bala Soft, guarda-chuvinha de chocolate, Ki-Suco que pintava a língua e levar casco de vidro retornável pra trocar por tubaína gelada.",
    },
    {
        "id": "vintage_cozinha_antiga_lenha",
        "genre": "nostalgia_retro",
        "retro_category": "comidas",
        "decade": "vintage_50_70",
        "title": "A Cozinha Vintage de Antigamente: Fogão a Lenha, Geladeira Redonda e Bolo às 16h",
        "chapters": 3,
        "visual_style": "vintage_50s_70s",
        "cta_mode": "comment_debate",
        "premise": "O aconchego das cozinhas vintage dos anos 50, 60 e 70: geladeira arredondada colorida com puxador metálico, fogão a lenha ou a gás esmaltado, panela de ferro, batedeira manual de manivela, leite fervido na leiteira e o cheiro de bolo de fubá invadindo a casa inteira às quatro da tarde.",
    },
    {
        "id": "retro_sabado_manha_tv_tubo",
        "genre": "nostalgia_retro",
        "retro_category": "tv_cultura",
        "decade": "90s",
        "title": "Sábado de Manhã na Frente da TV de Tubo: Desenhos Clássicos e Zero Internet",
        "chapters": 3,
        "visual_style": "vhs_90s",
        "cta_mode": "comment_debate",
        "premise": "A felicidade pura de um sábado de manhã nos anos 80 e 90: acordar cedo de pijama sem despertador, preparar um copo de leite com achocolatado, sentar no tapete bem perto da TV de tubo pra ver desenhos clássicos e torcer pra mãe não mandar arrumar o quarto antes do filme acabar.",
    },
    {
        "id": "retro_pais_parava_novela_80",
        "genre": "nostalgia_retro",
        "retro_category": "tv_cultura",
        "decade": "80s",
        "title": "Quando o Brasil Inteiro Parava na Hora da Novela e da Sessão da Tarde (Anos 80 e 90)",
        "chapters": 3,
        "visual_style": "kodak_80s",
        "cta_mode": "comment_debate",
        "premise": "Antes do streaming sob demanda, assistir TV era um evento coletivo: conferir a programação no jornal impresso, correr pra casa antes da vinheta da novela das 8, não ter spoilers na internet e passar o dia inteiro comentando o capítulo com os vizinhos e na escola.",
    },
    {
        "id": "suspense_corrida_3am",
        "genre": "suspense",
        "title": "A Corrida das 3h da Manhã",
        "chapters": 4,
        "visual_style": "dark_suspense",
        "cta_mode": "follow_next",
        "premise": "Um motorista de aplicativo aceita uma última corrida às 3h da manhã sob chuva forte. O passageiro não diz uma palavra — até o motorista olhar o GPS e ver que o destino final é exatamente a própria casa dele.",
    },
    {
        "id": "suspense_quarto_hotel",
        "genre": "suspense",
        "title": "A Carta Escondida no Quarto 404",
        "chapters": 4,
        "visual_style": "dark_suspense",
        "cta_mode": "follow_next",
        "premise": "Uma hóspede encontra um bilhete atrás do espelho do quarto de hotel escrito com a própria caligrafia dela, datado de dois dias no futuro, avisando para não abrir a porta quando baterem às 22h.",
    },
    {
        "id": "fe_ultimo_pao",
        "genre": "fe",
        "title": "O Último Pão Dividido na Chuva",
        "chapters": 3,
        "visual_style": "painting",
        "cta_mode": "comment_debate",
        "premise": "Um pai desempregado com os últimos reais no bolso decide dividir seu único pão com um senhor solitário num ponto de ônibus chuvoso — e na manhã seguinte recebe uma ligação que muda o destino da sua família.",
    },
    {
        "id": "motivacional_bicicleta",
        "genre": "motivacional",
        "title": "Todos Riram da Bicicleta Velha",
        "chapters": 4,
        "visual_style": "cinematic",
        "cta_mode": "comment_debate",
        "premise": "Sem dinheiro e desacreditado por todos, um jovem começa a vender marmitas caseiras numa bicicleta enferrujada às 5h da manhã. Em 4 capítulos, cada obstáculo vira um degrau para construir seu próprio império.",
    },
    {
        "id": "anime_reliquia",
        "genre": "anime",
        "title": "O Aprendiz Sem Magia e a Relíquia Proibida",
        "chapters": 5,
        "visual_style": "anime",
        "cta_mode": "follow_next",
        "premise": "Expulso da academia por nascer sem mana, um jovem aprendiz encontra uma relíquia selada nas ruínas antigas capaz de congelar o tempo por 5 segundos — e volta ao torneio para enfrentar quem o traiu.",
    },
    {
        "id": "receita_padaria_vo",
        "genre": "receitas",
        "title": "A Receita Secreta que Salvou a Padaria",
        "chapters": 3,
        "visual_style": "cinematic",
        "cta_mode": "link_bio",
        "premise": "A história real-estilo novela da receita de bolo caseiro da avó que lotou uma pequena padaria de bairro prestes a fechar — revelando os 3 segredos simples em 3 capítulos rápidos.",
    },
    {
        "id": "viagens_paraisos_brasil",
        "genre": "viagens",
        "title": "Paraísos do Brasil Que Parecem Outro Planeta",
        "chapters": 4,
        "visual_style": "paradise_4k",
        "cta_mode": "comment_debate",
        "premise": "Uma jornada cinematográfica pelos lugares mais paradisíacos do Brasil — Lençóis Maranhenses com lagoas turquesas, piscinas naturais de Fernando de Noronha, cachoeiras esmeralda da Chapada dos Veadeiros e praias cristalinas de Arraial do Cabo — fechando cada episódio perguntando com quem o seguidor iria.",
    },
    {
        "id": "viagens_destinos_sonhos_mundo",
        "genre": "viagens",
        "title": "Lugares Paradisíacos da Terra Que Você Precisa Ver",
        "chapters": 4,
        "visual_style": "paradise_4k",
        "cta_mode": "comment_debate",
        "premise": "Mini-série visual explorando os cenários mais paradisíacos do planeta: bangalôs sobre águas cristalinas nas Maldivas, lagoas de Bora Bora, vales esmeralda nos Alpes Suíços e praias secretas da Grécia, com narração envolvente que faz o público salvar e marcar quem levaria nessa viagem.",
    },
    {
        "id": "viagens_novela_mochilao_virada",
        "genre": "viagens",
        "title": "Largue Tudo e Foi Conhecer o Mundo com Uma Mochila (Diário em Capítulos)",
        "chapters": 4,
        "visual_style": "paradise_4k",
        "cta_mode": "follow_next",
        "premise": "Depois de perder o emprego que sugava sua alma, uma jovem decide vender tudo e embarcar numa viagem solo por quatro paraísos inesperados — da Costa Amalfitana na Itália às ilhas secretas da Tailândia — descobrindo que o maior destino era reencontrar a si mesma.",
    },
    {
        "id": "viagens_ilhas_secretas_mundo",
        "genre": "viagens",
        "title": "Ilhas Secretas e Vilarejos Mágicos Que Quase Ninguém Conhece",
        "chapters": 4,
        "visual_style": "paradise_4k",
        "cta_mode": "comment_debate",
        "premise": "Uma expedição fascinante revelando vilarejos escondidos entre montanhas e ilhas isoladas de águas azul-turquesa: Hallstatt na Áustria, Ilhas Faroé no Atlântico Norte, Socotra no Oceano Índico e vilas de pedra na Grécia — cada capítulo termina com um destino mais surreal que o anterior.",
    },
    {
        "id": "viagens_carta_misteriosa_europa",
        "genre": "viagens",
        "title": "A Herança das 4 Passagens (Novela de Viagem pelo Mundo)",
        "chapters": 4,
        "visual_style": "cinematic",
        "cta_mode": "follow_next",
        "premise": "Antes de partir, um avô viajante deixa para o neto apenas quatro envelopes lacrados com passagens só de ida — para Lisboa, Santorini, Kyoto e Patagônia — e a promessa de que em cada destino existe uma pista que vai mudar sua história para sempre.",
    },
    {
        "id": "viagens_estradas_mais_bonitas",
        "genre": "viagens",
        "title": "As Estradas e Trens Mais Espetaculares do Planeta",
        "chapters": 3,
        "visual_style": "paradise_4k",
        "cta_mode": "comment_debate",
        "premise": "Embarque nos trajetos de trem e estradas panorâmicas mais impressionantes do mundo: o trem vermelho cruzando viadutos nevados nos Alpes Suíços, a estrada costeira da Noruega sobre o mar e as falésias douradas da Rota Vicentina — cenários que parecem filme.",
    },
    {
        "id": "humor_boletos_salario",
        "genre": "humor_cartoon",
        "title": "Dia 5: O Salário Caiu às 08h e Sumiu às 08h12 😂",
        "chapters": 3,
        "visual_style": "cartoon_retro_br",
        "cta_mode": "comment_debate",
        "premise": "Mini-série cômica 100% original com Zé Bico, um passarinho cartoon malandro e cara-de-pau: ele acorda se sentindo milionário no dia do pagamento, faz planos de riqueza e em 12 minutos os boletos, o Pix do cartão e o lanche parcelado deixam a conta dele zerada de novo. Tom super informal brasileiro, sarcástico e rápido!",
    },
    {
        "id": "humor_amigo_caloteiro",
        "genre": "humor_cartoon",
        "title": "O Amigo Que Te Deve R$ 50 Há 3 Anos e Postou Foto na Praia 💀",
        "chapters": 3,
        "visual_style": "cartoon_retro_br",
        "cta_mode": "comment_debate",
        "premise": "Comédia curta 100% original com Zé Bico dando desculpas cada vez mais absurdas pra não pagar os R$ 50 que pegou emprestado do amigo — diz que tá quebrado, que o banco travou, mas 10 minutos depois aparece nos Stories comendo picanha e tomando drink caro. Humor ácido brasileiro de alta retenção!",
    },
    {
        "id": "humor_chefe_segunda",
        "genre": "humor_cartoon",
        "title": "Segunda-Feira às 08h: A Arte de Fingir Que Tá Trabalhando 😂",
        "chapters": 3,
        "visual_style": "cartoon_retro_br",
        "cta_mode": "comment_debate",
        "premise": "Zé Bico ensina técnicas absurdas de sobrevivência na segunda-feira: andar rápido no escritório segurando uma folha em branco com cara de preocupado, abrir 14 planilhas aleatórias quando o chefe passa e contar os minutos pro horário de almoço desde as 8h05. Tom irônico e super informal BR!",
    },
    {
        "id": "humor_churrasco_penetra",
        "genre": "humor_cartoon",
        "title": "Manual do Penetra de Churrasco: Chega Sem Nada e Sai de Marmita 🔥",
        "chapters": 3,
        "visual_style": "cartoon_retro_br",
        "cta_mode": "comment_debate",
        "premise": "Comédia curta com Zé Bico chegando no churrasco de domingo sem levar nem um pacote de gelo, criticando o ponto da carne do churrasqueiro, comendo primeiro que todo mundo e ainda pedindo um potinho de sorvete vazio pra levar o resto da picanha pra casa.",
    },
    {
        "id": "humor_zap_cobranca",
        "genre": "humor_cartoon",
        "title": "Técnicas Ninjas Pra Fugir de Cobrança no Zap 👀",
        "chapters": 3,
        "visual_style": "cartoon_retro_br",
        "cta_mode": "comment_debate",
        "premise": "Zé Bico recebe um 'oi, tudo bem?' suspeito de alguém pra quem ele tá devendo e ativa o protocolo de emergência: desliga confirmação de leitura, lê a mensagem pela barra de notificação e finge que o celular caiu na piscina.",
    },
    {
        "id": "humor_dieta_segunda",
        "genre": "humor_cartoon",
        "title": "A Dieta Que Começa Toda Segunda e Morre Terça no Almoço 😭",
        "chapters": 3,
        "visual_style": "cartoon_retro_br",
        "cta_mode": "comment_debate",
        "premise": "Zé Bico compra marmita fit, promete virar atleta na segunda de manhã, mas na terça às 12h o cheiro de pastel com caldo de cana faz ele inventar que 'um dia do lixo na terça acelera o metabolismo'. Humor rápido brasileiro!",
    },
    {
        "id": "humor_pix_depois",
        "genre": "humor_cartoon",
        "title": "'Pode Deixar Que Depois Eu Te Faço o Pix' (A Maior Mentira do BR) 😂",
        "chapters": 3,
        "visual_style": "cartoon_retro_br",
        "cta_mode": "comment_debate",
        "premise": "Episódios curtos e hilários de Zé Bico usando a frase mágica 'depois eu te faço o Pix' na hora de dividir o Uber, o rodízio e o lanche — até o dia em que o amigo cobra ele na frente da crush no meio do rolê.",
    },
    {
        "id": "humor_academia_plano_anual",
        "genre": "humor_cartoon",
        "title": "Pagou o Plano Anual da Academia e Foi Só 2 Dias 💀",
        "chapters": 3,
        "visual_style": "cartoon_retro_br",
        "cta_mode": "comment_debate",
        "premise": "Zé Bico fecha o plano anual da academia empolgado, tira 47 fotos no espelho no primeiro dia, fica 5 dias andando travado de dor muscular e passa os próximos 11 meses pagando a mensalidade só pra manter o músculo do arrependimento.",
    },
]

RETRO_CATEGORIES: list[dict[str, str]] = [
    {"id": "all", "label": "Tudo Retrô & Vintage"},
    {"id": "antes_hoje", "label": "Antes × Hoje (Apresentador em Cena · Viral)"},
    {"id": "costumes", "label": "Costumes & Vida em Casa"},
    {"id": "tecnologias", "label": "Tecnologias & Aparelhos"},
    {"id": "habitos", "label": "Hábitos, Escola & Rua"},
    {"id": "roupas", "label": "Roupas, Moda & Cabelos"},
    {"id": "musicas", "label": "Músicas, Vinil, K7 & Rádio"},
    {"id": "carros_ruas", "label": "Carros Clássicos & Ruas"},
    {"id": "comidas", "label": "Doces, Comidas & Cozinha"},
    {"id": "tv_cultura", "label": "TV, Novelas & Desenhos"},
]

RETRO_DECADES: list[dict[str, str]] = [
    {"id": "all", "label": "Todas as Épocas (Anos 50 a 2000)", "visual_style": "vhs_90s"},
    {"id": "vintage_50_70", "label": "Vintage Clássico (Anos 50, 60 & 70)", "visual_style": "vintage_50s_70s"},
    {"id": "80s", "label": "Anos 80", "visual_style": "kodak_80s"},
    {"id": "90s", "label": "Anos 90", "visual_style": "vhs_90s"},
    {"id": "2000s", "label": "Anos 2000 (Y2K)", "visual_style": "retro_2000s"},
]

RETRO_RANDOM_SEEDS: dict[str, list[str]] = {
    "costumes": [
        "filtro de barro com copo de alumínio",
        "cadeira de fio na calçada no fim da tarde",
        "caderneta do fiado na mercearia da esquina",
        "capa de crochê no botijão de gás e no liquidificador",
        "visita surpresa de parentes no domingo sem avisar",
        "enceradeira barulhenta no chão de taco encerado",
        "leiteiro entregando garrafa de vidro no portão",
        "escrever cartas à mão e colocar no correio com selo",
    ],
    "tecnologias": [
        "telefone de disco com fio espiralado",
        "orelhão de ficha metálica e cartão telefônico colecionável",
        "máquina de escrever Olivetti com fita de tinta",
        "câmera de filme 36 poses e revelação em loja Kodak",
        "videocassete VHS e fita rebobinada no dedo",
        "internet discada depois da meia-noite com modem 56k",
        "celular tijolão com antena e jogo da cobrinha",
        "televisor de tubo com botão de girar canal e bombril na antena",
        "rádio valvulado de madeira e toca-fitas portátil",
    ],
    "habitos": [
        "prova cheirando a álcool saída do mimeógrafo",
        "brincar de taco, queimada e bolinha de gude até escurecer",
        "viajar de carro com mapa de papel aberto no painel sem GPS",
        "trocar papel de carta perfumado no recreio da escola",
        "colecionar tazos do salgadinho e figurinhas de álbum",
        "ficar na fila do banco ou lotérica sem celular pra distrair",
        "procurar trabalho escolar na enciclopédia Barsa da biblioteca",
    ],
    "roupas": [
        "tênis Kichute, Conga, Bamba e Melissa com cheiro de chiclete",
        "vestido rodado, saia godê e lenço vintage dos anos 50 e 60",
        "calça boca de sino, camisa florida e óculos grandes dos anos 70",
        "jaqueta jeans oversized, ombreiras, polaina e pochete dos anos 80",
        "camiseta larga, jardineira jeans e boné pra trás dos anos 90",
        "calça cintura baixa, colar de bolinha e cabelo com gel espetado dos anos 2000",
    ],
    "musicas": [
        "vitrola tocando disco de vinil LP com chiadinho da agulha",
        "gravar música do rádio em fita K7 com o dedo no botão REC",
        "rebobinar fita cassete com caneta Bic e ouvir no Walkman",
        "som 3-em-1 Gradiente com caixas de madeira nos bailinhos de garagem",
        "Discman que pulava a faixa e CD-R gravado no Nero",
        "baixar MP3 no Kazaa, eMule ou Ares durante a madrugada",
    ],
    "carros_ruas": [
        "Fusca, Kombi, Opala, Brasília e Chevette rodando nas avenidas",
        "cinema de rua com bilheteria de vidro e fila na calçada",
        "fliperama de ficha no boteco jogando Street Fighter e Pac-Man",
        "banca de jornal cheia de gibis, fotonovelas e revistas de pôster",
        "sorveteria de bairro com casquinha e carrinho de pipoca na praça",
    ],
    "comidas": [
        "fogão a lenha, panela de ferro e bolo de fubá às quatro da tarde",
        "geladinho (sacolé), bala Soft e chiclete Ploc com figurinha",
        "guarda-chuvinha de chocolate, Ki-Suco e tubaína em garrafa retornável",
        "geladeira vintage arredondada colorida e batedeira de manivela",
        "café torrado na hora passado no coador de pano",
    ],
    "tv_cultura": [
        "sábado de manhã assistindo desenhos na TV de tubo com achocolatado",
        "país inteiro parando na frente da TV na hora da novela das 8",
        "programas de auditório de domingo e comerciais inesquecíveis",
        "alugar filme na locadora sexta à noite pela capa da fita VHS",
        "assoprar cartucho de videogame Atari, Super Nintendo ou Mega Drive",
    ],
    "antes_hoje": [
        "orelhão azul de rua × smartphone na mão",
        "baixar MP3 no 4shared no PC de tubo × ouvir qualquer música em um toque no Spotify",
        "escolher filme na locadora de DVD × escolher com um clique na Netflix",
        "amigos reunidos rindo na calçada × cada um calado na tela do celular",
        "álbum físico de fotos no sofá com a avó × milhares de fotos esquecidas na galeria",
        "mesa de almoço cheia de conversa em família × todo mundo olhando pro celular",
        "rua de paralelepípedo cheia de crianças brincando × rua silenciosa e vazia hoje",
    ],
}


def pick_random_retro_prompt(
    category: str = "all",
    decade: str = "all",
    exclude_ids: list[str] | None = None,
    use_ai: bool = False,
    ai_cfg: dict[str, Any] | None = None,
    llm_fn=None,
) -> dict[str, Any]:
    """Sorteia um prompt Retrô/Vintage pronto (sem repetir) OU cria uma premissa inédita aleatória
    combinando décadas, costumes, tecnologias, roupas, músicas, aparelhos e hábitos reais da época."""
    cat = (category or "all").strip().lower()
    dec = (decade or "all").strip().lower()
    excl = {str(x).strip() for x in (exclude_ids or []) if x}

    dec_meta = next((d for d in RETRO_DECADES if d["id"] == dec), RETRO_DECADES[0])
    retro_pool = [p for p in READY_PROMPTS if p.get("genre") == "nostalgia_retro"]

    filtered = [
        p
        for p in retro_pool
        if (cat == "all" or p.get("retro_category") == cat)
        and (dec == "all" or p.get("decade") == dec)
    ]
    if not filtered:
        filtered = [p for p in retro_pool if cat == "all" or p.get("retro_category") == cat] or retro_pool

    fresh = [p for p in filtered if p["id"] not in excl]

    # Se use_ai=True (ou se todos os prontos daquele filtro já foram sorteados), inventa uma combinação inédita!
    if use_ai or not fresh:
        chosen_cat = (
            cat
            if cat in RETRO_RANDOM_SEEDS
            else random.choice(list(RETRO_RANDOM_SEEDS.keys()))
        )
        chosen_dec = (
            dec
            if dec in ("vintage_50_70", "80s", "90s", "2000s")
            else random.choice(["vintage_50_70", "80s", "90s", "2000s"])
        )
        chosen_dec_meta = next((d for d in RETRO_DECADES if d["id"] == chosen_dec), RETRO_DECADES[0])
        cat_label = next((c["label"] for c in RETRO_CATEGORIES if c["id"] == chosen_cat), "Retrô & Vintage")
        seeds = list(RETRO_RANDOM_SEEDS.get(chosen_cat) or [])
        other_seeds = [s for k, vals in RETRO_RANDOM_SEEDS.items() if k != chosen_cat for s in vals]
        picked_elements = random.sample(seeds, min(3, len(seeds)))
        if other_seeds:
            picked_elements.append(random.choice(other_seeds))

        is_antes_hoje = chosen_cat == "antes_hoje"
        call_llm = llm_fn or (generate_json if (use_ai and ai_cfg) else None)
        if call_llm is not None:
            system = (
                "Você é um roteirista especialista em nostalgia brasileira e cultura vintage (anos 50, 60, 70, 80, 90 e 2000). "
                "Crie UMA ideia original, super nostálgica, rica em detalhes visuais autênticos (objetos, roupas, sons, hábitos e aparelhos reais da época) "
                "que faça o público comentar 'EU VIVI ISSO!' ou 'MEUS AVÓS TINHAM ISSO!'. "
                'Responda EXCLUSIVAMENTE em JSON válido: {"title": "Título chamativo curto", "premise": "Premissa detalhada em 2-3 frases em PT-BR", "chapters": 3}'
            )
            user = (
                f"Época: {chosen_dec_meta['label']}\n"
                f"Tema principal: {cat_label}\n"
                f"Elementos icônicos para incluir naturalmente: {', '.join(picked_elements)}\n"
                + (
                    "Formato: Vlog Nostálgico 'Antes × Hoje' de 1 vídeo (~55s) com jovem apresentador brasileiro em cena contrastando passado × presente em cortes secos de 4s:"
                    if is_antes_hoje
                    else "Gere uma premissa envolvente em estilo mini-série/documentário nostálgico:"
                )
            )
            try:
                res = call_llm(user, system, ai_cfg or {})
                if isinstance(res, dict) and str(res.get("premise") or "").strip():
                    return {
                        "id": f"retro_ai_{uuid.uuid4().hex[:6]}",
                        "genre": "nostalgia_retro",
                        "retro_category": chosen_cat,
                        "decade": chosen_dec,
                        "script_format": "antes_hoje_host" if is_antes_hoje else "standard",
                        "target_duration": 55 if is_antes_hoje else 45,
                        "title": str(res.get("title") or f"Memórias {chosen_dec_meta['label']}: {cat_label}").strip(),
                        "premise": str(res["premise"]).strip(),
                        "chapters": 1 if is_antes_hoje else max(1, min(6, int(res.get("chapters") or 3))),
                        "visual_style": "retro_vlog_golden" if is_antes_hoje else chosen_dec_meta["visual_style"],
                        "cta_mode": "none" if is_antes_hoje else "comment_debate",
                        "source": "ai_random",
                    }
            except Exception:
                pass

        # Fallback combinatório instantâneo (nunca falha e sempre cria variações inéditas!)
        elem_txt = ", ".join(picked_elements[:-1]) + f" e {picked_elements[-1]}" if len(picked_elements) > 1 else picked_elements[0]
        return {
            "id": f"retro_mix_{uuid.uuid4().hex[:6]}",
            "genre": "nostalgia_retro",
            "retro_category": chosen_cat,
            "decade": chosen_dec,
            "script_format": "antes_hoje_host" if is_antes_hoje else "standard",
            "target_duration": 55 if is_antes_hoje else 45,
            "title": (
                f"🎬 Antes × Hoje ({chosen_dec_meta['label']}): Só Quem Viveu Vai Sentir Isso!"
                if is_antes_hoje
                else f"{cat_label} ({chosen_dec_meta['label']}): Só Quem Viveu Vai Lembrar!"
            ),
            "premise": (
                f"Vlog Nostálgico Antes × Hoje com o mesmo jovem apresentador brasileiro em cena sob luz dourada de fim de tarde, contrastando em cortes rápidos de 4 segundos: {elem_txt}."
                if is_antes_hoje
                else f"Viagem nostálgica autêntica por {chosen_dec_meta['label']} no Brasil focada em {cat_label.lower()}: relembrando em detalhes reais como era conviver com {elem_txt} — hábitos, sons, visuais e histórias que hoje parecem de outro mundo."
            ),
            "chapters": 1 if is_antes_hoje else random.choice([3, 4]),
            "visual_style": "retro_vlog_golden" if is_antes_hoje else chosen_dec_meta["visual_style"],
            "cta_mode": "none" if is_antes_hoje else "comment_debate",
            "source": "combinatorial_random",
        }

    picked = dict(random.choice(fresh))
    picked["source"] = "curated_random"
    if dec != "all" and not picked.get("visual_style"):
        picked["visual_style"] = dec_meta["visual_style"]
    return picked


def _style_info(style_id: str) -> dict[str, str]:
    return next((s for s in VISUAL_STYLES if s["id"] == style_id), VISUAL_STYLES[0])


def _genre_info(genre_id: str) -> dict[str, str]:
    return next((g for g in SERIES_GENRES if g["id"] == genre_id), SERIES_GENRES[0])


# ---------------------------------------------------------------------------
# Persistência de Projetos de Série
# ---------------------------------------------------------------------------

def list_series_projects() -> list[dict[str, Any]]:
    ensure_dirs()
    out: list[dict[str, Any]] = []
    for f in sorted(AI_SERIES_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            out.append(data)
        except Exception:
            continue
    return out


def load_series_project(series_id: str) -> dict[str, Any]:
    p = AI_SERIES_DIR / f"{series_id}.json"
    if not p.exists():
        raise FileNotFoundError(f"Série não encontrada: {series_id}")
    return json.loads(p.read_text(encoding="utf-8"))


def save_series_project(series: dict[str, Any]) -> dict[str, Any]:
    ensure_dirs()
    sid = str(series.get("id") or f"ser_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:5]}")
    series["id"] = sid
    series["updated_at"] = datetime.now(timezone.utc).isoformat()
    if not series.get("created_at"):
        series["created_at"] = series["updated_at"]
    (AI_SERIES_DIR / f"{sid}.json").write_text(
        json.dumps(series, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return series


def delete_series_project(series_id: str) -> bool:
    p = AI_SERIES_DIR / f"{series_id}.json"
    assets_dir = AI_SERIES_DIR / series_id
    removed = False
    if p.exists():
        p.unlink(missing_ok=True)
        removed = True
    if assets_dir.exists():
        shutil.rmtree(assets_dir, ignore_errors=True)
    return removed


# ---------------------------------------------------------------------------
# Roteirista IA de Séries / Novelas que Convertem
# ---------------------------------------------------------------------------

def suggest_series_ideas(
    genre: str,
    language: str,
    ai_cfg: dict[str, Any],
    llm_fn=None,
) -> list[str]:
    g = _genre_info(genre)
    lang_label = {"pt": "Português do Brasil", "en": "English", "es": "Español"}.get(language, "Português do Brasil")
    system = (
        "Você é um roteirista viral de mini-novelas e séries curtas para TikTok, Reels e Shorts. "
        f"Crie 4 premissas ALTAMENTE viciantes e emocionantes em {lang_label} que prendam nos 3 primeiros segundos "
        "e rendam de 3 a 6 capítulos com gancho forte. "
        'Responda EXCLUSIVAMENTE em JSON: {"ideas": ["ideia 1", "ideia 2", "ideia 3", "ideia 4"]}'
    )
    user = f"Gênero: {g['label']} ({g['desc']}). Gere 4 ideias originais com alto potencial de retenção e comentários."
    call_llm = llm_fn or generate_json
    try:
        res = call_llm(user, system, ai_cfg)
        ideas = res.get("ideas") if isinstance(res, dict) else []
        cleaned = [str(x).strip() for x in (ideas or []) if str(x).strip()][:4]
        if cleaned:
            return cleaned
    except Exception:
        pass
    if genre == "nostalgia_retro":
        return [
            "Sexta-feira à noite nos anos 90: o ritual mágico de escolher filmes na locadora de VHS com a família.",
            "Sábado de manhã em 1998: desenhos na TV de tubo, leite com achocolatado e zero celular por perto.",
            "A era de ouro das lan houses nos anos 2000: R$ 2 por hora, MSN, Counter-Strike e os melhores amigos.",
            "5 coisas que toda criança dos anos 80 e 90 fazia depois da escola — e que hoje quase ninguém acredita.",
        ]
    return [
        g["sample"] or "Um segredo guardado por 15 anos vem à tona no dia do casamento e muda tudo.",
        "Ele foi humilhado no primeiro dia de trabalho — ninguém sabia que ele era o novo dono da empresa.",
        "Uma carta encontrada dentro de um móvel antigo revela um mistério que envolve toda a família.",
        "Ela tinha apenas R$ 50 no bolso e uma ideia simples — veja a virada em 3 capítulos.",
    ]


DEFAULT_BR_HOST_BIBLE = (
    "Lucas, a charismatic 19-year-old Brazilian young man with warm olive-brown skin, "
    "natural dark curly hair, friendly expressive eyes, wearing a fitted plain black cotton t-shirt "
    "and a thin silver chain necklace. Candid everyday Brazilian style, warm late-afternoon golden-hour natural sunlight."
)


def _build_host_anchor_prompt(character_bible: str, language: str = "pt") -> str:
    """Prompt dedicado (Passo 0) para gerar a Foto-Âncora do apresentador e fixar no Google Flow → Ingredients."""
    bible = re.sub(r"\s+", " ", (character_bible or "").strip()) or DEFAULT_BR_HOST_BIBLE
    return (
        f"Medium chest-up candid portrait photo of {bible}. "
        "Standing outdoors on a quiet sunlit Brazilian neighborhood street at late-afternoon golden hour, "
        "looking naturally into the camera with a gentle nostalgic half-smile, "
        "authentic real skin texture, warm soft sunlight rim on hair and shoulders, "
        "soft blurred background, shot on 35mm lens, vertical 9:16 portrait photography, "
        "ultra-realistic, strictly no text, no watermark."
    )


def _build_veo_flow_scene_prompt(
    image_prompt: str,
    narration: str,
    character_bible: str,
    shot_role: str = "host",
    era: str = "",
    language: str = "pt",
) -> str:
    """Monta prompt pronto para Google Flow / Veo 3 COM fala nativa lip-sync em Português do Brasil (estilo vlog viral)."""
    vis = re.sub(r"\s+", " ", (image_prompt or "").strip()).rstrip(".")
    narr = re.sub(r"\s+", " ", (narration or "").strip()).replace('"', "'")
    bible = re.sub(r"\s+", " ", (character_bible or "").strip()) or DEFAULT_BR_HOST_BIBLE
    short_bible = bible if len(bible) <= 220 else bible[:220].rsplit(" ", 1)[0].rstrip(",.;:")

    lang_spoken = {
        "pt": "authentic Brazilian Portuguese",
        "en": "natural conversational American English",
        "es": "authentic Latin American Spanish",
    }.get(language, "authentic Brazilian Portuguese")

    era_light = (
        "Warm late-afternoon golden-hour Brazilian natural daylight, slightly nostalgic analog color warmth, subtle handheld camera movement"
        if era in ("antes", "hook", "")
        else "Natural late-afternoon indoor/outdoor modern Brazilian lighting, crisp candid smartphone/mirrorless realism, subtle handheld movement"
    )

    if shot_role == "broll":
        speech_block = (
            f'Off-screen warm nostalgic young Brazilian male voiceover speaking naturally in {lang_spoken} (clear voice, emotional conversational pacing): "{narr}".'
            if narr
            else "Natural subtle Brazilian ambient audio, no music."
        )
        return (
            f"Vertical 9:16 hyper-realistic live-action video in Brazil (4-second shot). {vis}. "
            f"{speech_block} {era_light}, authentic everyday textures, subtle ambient room/street sound, "
            "strictly no on-screen subtitles, no text overlays, no watermarks."
        )

    speech_block = (
        f'The presenter looks directly into the camera with natural micro-expressions and speaks warmly in {lang_spoken} (accurate natural lip-sync, conversational nostalgic tone, clear crisp voice): "{narr}".'
        if narr
        else "The presenter looks warmly at the camera with a gentle nostalgic expression."
    )
    return (
        f"Vertical 9:16 hyper-realistic live-action video in Brazil (4-second shot). "
        f"Keep the EXACT same presenter from the reference image ({short_bible}). "
        f"{vis}. {speech_block} {era_light}, shallow depth of field, authentic everyday Brazilian environment, "
        "subtle natural ambient sound, strictly no on-screen subtitles, no text overlays, no watermarks."
    )


def _fallback_antes_hoje_script(
    premise: str,
    num_chapters: int,
    scenes_per_chapter: int,
    language: str,
    visual_style: str,
) -> dict[str, Any]:
    """Roteiro determinístico de alta qualidade no formato viral 'Antes × Hoje (Apresentador em Cena · cortes de 4s)'."""
    bible = DEFAULT_BR_HOST_BIBLE
    low_p = (premise or "").lower()

    if any(k in low_p for k in ("escola", "mimeógrafo", "recreio", "caderno", "barsa")):
        base_scenes = [
            ("hook", "host", "Bizarro pensar que eu vivi na mesma época do mimeógrafo cheirando a álcool e da inteligência artificial.", "Lucas standing in a sunlit Brazilian school hallway holding a vintage blue-ink mimeograph exam sheet in one hand and a modern smartphone in the other, medium shot"),
            ("antes", "host", "Antes, pra fazer um trabalho escolar a gente passava a tarde folheando a enciclopédia Barsa.", "Lucas sitting at a wooden library table surrounded by thick vintage Brazilian Barsa encyclopedia volumes, flipping pages thoughtfully, warm sunlit window"),
            ("hoje", "broll", "Hoje, qualquer resposta aparece pronta na tela em menos de dois segundos.", "Close-up of hands typing on a modern smartphone screen showing instant search answers on a quiet bedroom desk, soft daylight"),
            ("antes", "host", "A gente dobrava bilhetinho de papel no fundo da sala torcendo pro professor não ver.", "Lucas smiling nostalgically inside a classic Brazilian wooden-desk classroom holding a neatly folded lined notebook paper note, late afternoon sunbeams"),
            ("hoje", "broll", "Hoje, todo mundo conversa no grupo da turma sem nem levantar a cabeça.", "Teenagers sitting in a modern classroom glancing down quietly at glowing smartphones under their desks, candid realism"),
            ("antes", "host", "Antes, a prova chegava quentinha da sala dos professores com aquele cheiro inesquecível de álcool.", "Lucas holding a purple-ink mimeographed worksheet near his face smiling warmly in a classic Brazilian classroom"),
            ("hoje", "broll", "Hoje, até o boletim e as tarefas vivem presos dentro de um aplicativo.", "Over-the-shoulder shot of a student scrolling through a clean school portal on a tablet in a modern room"),
            ("antes", "host", "No recreio, o pátio inteiro corria, gritava e disputava golzinho até tocar o sinal.", "Lucas standing at the edge of a sunny Brazilian school courtyard while kids joyfully run and play soccer in soft-focus background"),
            ("hoje", "broll", "Hoje, metade do pátio passa o intervalo inteiro sentada olhando pro celular.", "Students sitting side by side along a school courtyard bench silently looking down at their smartphones, warm natural afternoon light"),
            ("antes", "host", "Antes, a gente encapava cada caderno com papel contact e guardava figurinha na contracapa.", "Lucas at a cozy Brazilian wooden table smoothing clear plastic cover onto a vintage spiral notebook next to colorful stickers"),
            ("hoje", "broll", "Hoje, tudo cabe numa pasta digital que quase ninguém volta pra reler.", "Close-up of fingers swiping folders on a sleek laptop screen in a minimalist modern desk setup"),
            ("antes", "host", "A escola era barulhenta, imperfeita, mas cheia de histórias que ficaram pra sempre.", "Lucas walking slowly down an empty golden-hour Brazilian school corridor looking back warmly at the camera"),
            ("hoje", "broll", "Hoje, ficou tudo mais fácil — mas a saudade daquela época não cabe em nenhuma tela.", "Quiet sunlit Brazilian school courtyard at golden hour with an empty soccer ball resting near the goal post, poetic still shot"),
        ]
        title = "Antes × Hoje: A Escola no Brasil Que Nunca Mais Volta"
    elif any(k in low_p for k in ("domingo", "família", "avó", "calçada", "visita")):
        base_scenes = [
            ("hook", "host", "Bizarro pensar que eu vivi na época em que domingo era visita sem avisar — e hoje é só uma mensagem.", "Lucas standing by an old Brazilian iron porch gate at golden hour holding a warm homemade cake in one hand and looking at a smartphone in the other"),
            ("antes", "host", "Antes, a família inteira se espremia no sofá na frente de uma única TV de tubo.", "Lucas sitting on a cozy floral-fabric sofa in a classic 1990s Brazilian living room with a glowing CRT television on a wooden rack, warm tungsten and sunset light"),
            ("hoje", "broll", "Hoje, cada um assiste alguma coisa diferente trancado no próprio quarto.", "Quiet hallway of a modern Brazilian home showing closed bedroom doors with faint blue screen light underneath, late evening"),
            ("antes", "host", "A gente chegava na casa da vó sem avisar, só pelo cheiro de café passado na hora.", "Lucas standing warmly in a nostalgic Brazilian kitchen with a clay water filter, enamel coffee pot and warm afternoon sun streaming through lace curtains"),
            ("hoje", "broll", "Hoje, a gente manda um bom dia rápido no grupo e promete passar lá semana que vem.", "Close-up of hands sending a quick message on a smartphone while sitting alone on a modern couch"),
            ("antes", "host", "No fim da tarde, todo mundo colocava cadeira de fio na calçada pra conversar com os vizinhos.", "Lucas sitting on a classic Brazilian spaghetti-cord lawn chair on a sunlit neighborhood sidewalk with smiling neighbors chatting in soft background"),
            ("hoje", "broll", "Hoje, os portões ficam fechados e quase ninguém sabe o nome de quem mora ao lado.", "Quiet modern Brazilian residential street at sunset with tall closed metal gates and empty sidewalks, golden hour"),
            ("antes", "host", "Antes, a gente tirava trinta e seis fotos no filme e esperava dias pra revelar cada sorriso.", "Lucas holding a vintage 1990s point-and-shoot film camera beside a wooden table with printed glossy family photos"),
            ("hoje", "broll", "Hoje, temos milhares de fotos no celular, mas quase nunca sentamos pra ver.", "Close-up of hands rapidly scrolling through an endless photo gallery on a smartphone"),
            ("antes", "host", "A mesa de domingo juntava três gerações rindo alto até escurecer.", "Lucas sitting at a warm Brazilian Sunday lunch table full of homemade dishes surrounded by smiling family members in soft focus"),
            ("hoje", "broll", "Hoje, dividimos a mesma mesa, mas cada um olha pra uma tela diferente.", "Modern dining table where family members sit together silently looking down at their smartphones"),
            ("antes", "host", "A gente tinha bem menos conforto, mas tinha presença de verdade.", "Lucas standing on a warm sunlit Brazilian veranda looking thoughtfully at the camera at golden hour"),
            ("hoje", "broll", "Hoje, o silêncio tomou conta dos domingos que antes enchiam a casa de vida.", "Empty sunlit Brazilian porch with two vintage woven lawn chairs bathed in late-afternoon golden sun, peaceful nostalgic closing shot"),
        ]
        title = "Antes × Hoje: O Domingo em Família no Brasil"
    else:
        # Clássico viral idêntico ao ritmo do vídeo de referência (13 cenas × ~4s = ~52s)
        base_scenes = [
            ("hook", "host", "Bizarro pensar que eu vivi na mesma época do orelhão de rua e do iPhone.", "Lucas standing on a sunlit Brazilian neighborhood sidewalk right next to a classic blue Brazilian public payphone (orelhão), holding a modern smartphone in his hand while glancing warmly at the camera, medium vertical shot"),
            ("antes", "host", "A gente passava horas baixando nossas músicas favoritas no computador antigo.", "Lucas sitting in a nostalgic early-2000s Brazilian bedroom beside a beige CRT desktop computer monitor, stacks of burned CD-Rs and a silver boombox on a wooden desk, warm late afternoon window sunlight"),
            ("hoje", "broll", "E hoje temos milhares de músicas ao alcance de um toque no celular.", "Close-up of young hands holding a modern smartphone outdoors at golden hour tapping a music streaming playlist, soft warm bokeh"),
            ("antes", "host", "Vivemos a época de escolher filmes pela capa nas locadoras de DVD.", "Lucas standing inside a cozy classic Brazilian neighborhood DVD rental store aisle lined with colorful movie shelves, holding a plastic DVD case in his hands, warm nostalgic lighting"),
            ("hoje", "broll", "E hoje escolhemos o que assistir com um clique sentados no sofá.", "Over-the-shoulder shot in a cozy modern living room with a hand pressing a remote control toward a glowing streaming menu on a flat-screen TV"),
            ("antes", "host", "Antes, a gente se reunia na calçada pra conversar e dar risadas até escurecer.", "Lucas sitting on a Brazilian neighborhood street curb laughing warmly with three Brazilian friends and a worn leather soccer ball beside them, warm golden sunset light"),
            ("hoje", "broll", "Hoje estamos juntos no mesmo lugar, mas cada um perdido na tela do celular.", "Four young friends sitting together on a curb at dusk, all silently looking down at their glowing smartphones instead of talking"),
            ("antes", "host", "Antes, tínhamos poucas fotografias — mas cada uma guardava uma lembrança inteira.", "Lucas sitting on a classic Brazilian floral-patterned sofa next to his smiling grandmother flipping through an open physical photo album, vintage CRT TV softly visible in the cozy living room"),
            ("hoje", "broll", "Hoje, temos milhares de fotos no bolso, mas tão pouco tempo pra recordar.", "Close-up of hands quickly scrolling through an infinite grid of photos on a smartphone screen in soft warm light"),
            ("antes", "host", "Vivemos uma época em que a mesa do jantar reunia a família de verdade.", "Warm candid view of a Brazilian family gathered around a wooden dinner table passing homemade food, laughing and talking together in warm evening light"),
            ("hoje", "broll", "Hoje, dividimos a mesma mesa, mas já não compartilhamos os mesmos momentos.", "Modern family seated around the same dinner table, each person quietly absorbed in their own smartphone screen"),
            ("antes", "host", "Antes, as ruas eram cheias de crianças, brincadeiras e risadas no fim da tarde.", "Lucas standing on a sunlit Brazilian cobblestone street smiling warmly while neighborhood children play marbles, kick a soccer ball and fly a kite in the golden-hour background"),
            ("hoje", "broll", "Hoje, o silêncio tomou conta das ruas que guardam a nossa infância.", "Quiet empty sunlit Brazilian cobblestone street at golden hour with a single bicycle parked under a leafy tree, long warm sunset shadows, poetic closing shot"),
        ]
        title = "Antes × Hoje: Eu Vivi do Orelhão ao iPhone"

    chosen_scenes = base_scenes[: max(5, min(len(base_scenes), scenes_per_chapter))]
    motions = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
    scenes_out: list[dict[str, Any]] = []
    for idx, (era, role, narr, img_p) in enumerate(chosen_scenes, start=1):
        scenes_out.append(
            {
                "scene_number": idx,
                "era": era,
                "shot_role": role,
                "narration": narr,
                "image_prompt": f"{img_p}, {_style_info(visual_style)['prompt_suffix']}",
                "veo_flow_prompt": _build_veo_flow_scene_prompt(img_p, narr, bible, shot_role=role, era=era, language=language),
                "motion": motions[(idx - 1) % len(motions)],
            }
        )

    chapters: list[dict[str, Any]] = []
    for ch in range(1, num_chapters + 1):
        ch_scenes = [dict(s) for s in scenes_out]
        chapters.append(
            {
                "chapter_number": ch,
                "title": title if num_chapters == 1 else f"Parte {ch} — {title}",
                "hook": ch_scenes[0]["narration"],
                "cliffhanger": ch_scenes[-1]["narration"],
                "caption": (
                    f"{ch_scenes[0]['narration']}\n\n"
                    "Qual dessas lembranças bateu mais forte em você? Conta aqui nos comentários 👇\n\n"
                    "#nostalgia #anos90 #anos2000 #infancia #antesehoje #brasil"
                ),
                "scenes": ch_scenes,
                "rendered_clip_id": None,
            }
        )

    return {
        "series_title": title,
        "character_bible": bible,
        "host_anchor_prompt": _build_host_anchor_prompt(bible, language),
        "script_format": "antes_hoje_host",
        "chapters": chapters,
    }


def _fallback_single_shot_script(
    premise: str,
    genre: str,
    target_duration: int,
    language: str,
    visual_style: str,
    cta_mode: str,
) -> dict[str, Any]:
    """Roteiro determinístico para 1 vídeo único contínuo (1 única cena sem particionar)."""
    style = _style_info(visual_style)
    clean_p = re.sub(r"\s+", " ", (premise or "").strip())
    short_title = clean_p[:58].strip() or "Vídeo Único IA"
    if language == "en":
        cta = "What do you think? Comment below!" if cta_mode == "comment_debate" else ""
        narr = f"{clean_p[:180].rstrip('.')}." + (f" {cta}" if cta else "")
    elif language == "es":
        cta = "¿Qué opinas? ¡Comenta abajo!" if cta_mode == "comment_debate" else ""
        narr = f"{clean_p[:180].rstrip('.')}." + (f" {cta}" if cta else "")
    else:
        cta = "E você, o que acha disso? Conta nos comentários!" if cta_mode == "comment_debate" else ""
        narr = f"{clean_p[:180].rstrip('.')}." + (f" {cta}" if cta else "")

    bible = (
        DEFAULT_BR_HOST_BIBLE
        if genre == "nostalgia_retro"
        else f"Consistent cinematic visual world matching: {clean_p[:140]}"
    )
    img_p = f"Single continuous vertical 9:16 scene capturing: {clean_p[:160]}, {style['prompt_suffix']}"
    veo_p = _build_veo_flow_scene_prompt(
        image_prompt=img_p,
        narration=narr,
        character_bible=bible,
        shot_role="host" if genre == "nostalgia_retro" else "broll",
        era="hook",
        language=language,
    )
    return {
        "series_title": short_title,
        "character_bible": bible,
        "script_format": "single_shot",
        "chapters": [
            {
                "chapter_number": 1,
                "title": short_title,
                "hook": narr[:90],
                "cliffhanger": narr[-90:],
                "caption": f"{narr}\n\n#reels #shorts #viral",
                "scenes": [
                    {
                        "scene_number": 1,
                        "narration": narr,
                        "image_prompt": img_p,
                        "veo_flow_prompt": veo_p,
                        "motion": "zoom_in",
                    }
                ],
                "rendered_clip_id": None,
            }
        ],
    }


def _fallback_series_script(
    premise: str,
    genre: str,
    num_chapters: int,
    scenes_per_chapter: int,
    language: str,
    visual_style: str,
    cta_mode: str,
) -> dict[str, Any]:
    style = _style_info(visual_style)
    chapters: list[dict[str, Any]] = []
    for ch in range(1, num_chapters + 1):
        is_last = ch == num_chapters
        if language == "en":
            hook = f"Part {ch}: You won't believe what happens next in this story!"
            cliff = "Follow now so you don't miss the next chapter!" if not is_last else "What would you do? Comment below!"
        elif language == "es":
            hook = f"Parte {ch}: ¡No vas a creer lo que acaba de pasar en esta historia!"
            cliff = "¡Sigue la página para no perderte la siguiente parte!" if not is_last else "¿Qué harías tú? ¡Comenta abajo!"
        else:
            hook = f"Parte {ch}: Ninguém esperava o que ia acontecer nesse momento..."
            cliff = (
                f"Continua na Parte {ch + 1}! Já segue a página para não perder o próximo capítulo!"
                if not is_last
                else "E você, o que faria no lugar? Conta aqui nos comentários!"
            )

        scenes: list[dict[str, Any]] = []
        motions = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
        for sc in range(1, scenes_per_chapter + 1):
            if sc == 1:
                narr = f"{hook} {premise[:120]}"
            elif sc == scenes_per_chapter:
                narr = cliff if cta_mode != "none" else "E foi nesse instante que tudo mudou para sempre."
            else:
                narr = (
                    f"No capítulo {ch}, cena {sc}, a tensão aumenta quando uma nova revelação muda o rumo de toda a história."
                )
            scenes.append(
                {
                    "scene_number": sc,
                    "narration": narr,
                    "image_prompt": f"Dramatic vertical scene {sc} of chapter {ch}: {premise[:110]}, {style['prompt_suffix']}",
                    "motion": motions[(sc - 1) % len(motions)],
                }
            )
        chapters.append(
            {
                "chapter_number": ch,
                "title": f"Parte {ch} — {premise[:46].strip()}",
                "hook": hook,
                "cliffhanger": cliff,
                "caption": f"Parte {ch}/{num_chapters} — {premise[:100]}\n\n{cliff}\n\n#historia #novela #parte{ch} #viral",
                "scenes": scenes,
                "rendered_clip_id": None,
            }
        )
    return {
        "series_title": premise[:60].strip() or "Minha Série IA",
        "character_bible": f"Consistent main characters matching the story: {premise[:140]}",
        "chapters": chapters,
    }


def generate_series_script(
    premise: str,
    genre: str = "novela",
    num_chapters: int = 3,
    target_duration: int = 45,
    language: str = "pt",
    visual_style: str = "cinematic",
    cta_mode: str = "follow_next",
    extra_instructions: str = "",
    script_format: str = "standard",
    scenes_per_chapter: int | None = None,
    ai_cfg: dict[str, Any] | None = None,
    llm_fn=None,
) -> dict[str, Any]:
    """Gera roteiro completo multi-capítulos (ou 1 vídeo único contínuo em 1 cena) pronto para virar MP4 9:16."""
    req_fmt = str(script_format or "standard").strip().lower()
    if req_fmt == "standard" and visual_style == "retro_vlog_golden" and genre == "nostalgia_retro" and scenes_per_chapter != 1:
        req_fmt = "antes_hoje_host"
    is_single_shot = req_fmt == "single_shot" or scenes_per_chapter == 1
    is_antes_hoje = (not is_single_shot) and req_fmt == "antes_hoje_host"

    num_ch = 1 if req_fmt == "single_shot" else max(1, min(10, int(num_chapters or 3)))
    if is_single_shot:
        scenes_per_ch = 1
    elif scenes_per_chapter is not None:
        scenes_per_ch = max(1, min(15, int(scenes_per_chapter)))
    elif is_antes_hoje:
        scenes_per_ch = 9 if target_duration <= 40 else (11 if target_duration <= 50 else 13)
    else:
        scenes_per_ch = 4 if target_duration <= 35 else (5 if target_duration <= 50 else 6)
    g = _genre_info(genre)
    st = _style_info(visual_style)
    lang_map = {"pt": "Português do Brasil (natural, envolvente, ritmo de Reels/TikTok)", "en": "English (US, punchy Reels/Shorts pacing)", "es": "Español latino (ritmo ágil de Reels/TikTok)"}
    cta_map = {
        "follow_next": "Cada capítulo (exceto o último) DEVE terminar em um gancho forte (cliffhanger) pedindo para seguir a página para ver a próxima parte!",
        "comment_debate": "Termine cada capítulo com uma pergunta polêmica/emocional que faça as pessoas comentarem sua opinião!",
        "link_bio": "Inclua no final uma chamada de conversão sutil e natural convidando para conferir o link na bio ou comentar 'EU QUERO'!",
        "none": "Encerre de forma cinematográfica sem CTA explícito.",
    }

    if is_single_shot:
        approx_words = max(12, min(110, int(round(target_duration * 2.2))))
        min_w = max(8, int(approx_words * 0.72))
        max_w = max(min_w + 6, int(approx_words * 1.15))
        system_prompt = (
            "Você é um roteirista e diretor especialista em VÍDEOS ÚNICOS VIRAIS 9:16 (plano-sequência contínuo, 1 única cena sem cortes) "
            "para Reels, TikTok, Shorts e geração direta no Google Veo 3 / Flow / Kling / Wan 2.2.\n"
            "REGRAS OBRIGATÓRIAS:\n"
            f"1. Escreva TODA a narração/fala, título e legenda em: {lang_map.get(language, lang_map['pt'])}.\n"
            f"2. Gere EXATAMENTE {num_ch} vídeo(s) e EXATAMENTE 1 ÚNICA CENA (`scenes` com apenas 1 item!) — NÃO divida em várias cenas!\n"
            f"3. A fala/narração única deve ter entre {min_w} e {max_w} palavras (ideal para ~{target_duration}s contínuos), abrindo com gancho imediato nos primeiros 2 segundos.\n"
            f"4. Estratégia de fechamento: {cta_map.get(cta_mode, cta_map['none'])}\n"
            "5. Crie um único `image_prompt` rico em INGLÊS descrevendo o enquadramento contínuo, sujeito, ação, iluminação e cenário autêntico, "
            f"no estilo: {st['prompt_suffix']}. PROIBIDO texto/legendas na imagem!\n"
            "6. Responda EXCLUSIVAMENTE em JSON válido no formato:\n"
            '{\n'
            '  "series_title": "Título curto e forte do vídeo",\n'
            '  "character_bible": "Visual description in English of the main subject and setting",\n'
            '  "chapters": [\n'
            '    {\n'
            '      "chapter_number": 1,\n'
            '      "title": "Título do vídeo",\n'
            '      "hook": "Primeira frase de impacto",\n'
            '      "cliffhanger": "Frase final",\n'
            '      "caption": "Legenda pronta para postar com hashtags",\n'
            '      "scenes": [\n'
            '        {"scene_number": 1, "narration": "Texto completo único do vídeo", "image_prompt": "Detailed single continuous vertical 9:16 scene in English without text", "motion": "zoom_in"}\n'
            '      ]\n'
            '    }\n'
            '  ]\n'
            '}'
        )
    elif is_antes_hoje:
        pairs_cnt = (scenes_per_ch - 1) // 2
        system_prompt = (
            "Você é um roteirista e diretor de cinema viral especialista no formato RETRÔ 'ANTES × HOJE (APRESENTADOR EM CENA)' para Reels/TikTok/Shorts feitos no Google Veo 3 / Flow.\n"
            "ESTRUTURA EXATA (como os maiores virais de nostalgia brasileira):\n"
            f"1. Escreva TODA a narração, título e legenda em {lang_map.get(language, lang_map['pt'])} — tom íntimo, nostálgico, natural e humano (como um jovem conversando com um amigo, ZERO tom de locutor comercial).\n"
            f"2. Gere EXATAMENTE {num_ch} capítulo(s) com EXATAMENTE {scenes_per_ch} cenas ultracurtas de ~4 segundos cada:\n"
            "   - CENA 1 (`era: \"hook\"`, `shot_role: \"host\"`): Gancho forte de abertura apresentando o choque de gerações (ex.: 'Bizarro pensar que eu vivi na mesma época do ... e do ...').\n"
            f"   - CENAS 2 a {scenes_per_ch}: EXATAMENTE {pairs_cnt} pares alternando diretamente `era: \"antes\"` → `era: \"hoje\"`! Cada par contrasta uma memória REAL e icônica do Brasil (anos 80/90/2000) com o hábito moderno de hoje.\n"
            "   - A ÚLTIMA cena (`hoje`) deve encerrar com uma frase poética e arrepiante que dê nó na garganta (sem pedir like/inscrição na fala!).\n"
            "3. REGRA DE OURO DE RITMO (VEO 3 LIP-SYNC): Cada cena deve ter APENAS 1 frase curta de 10 a 16 palavras (fala confortável em 3.5s–4.5s para caber inteira dentro de 1 clipe Veo 3!).\n"
            "4. Defina na `character_bible` (EM INGLÊS) um ÚNICO jovem apresentador brasileiro fixo (idade ~19-22, aparência natural, roupa simples constante como camiseta preta e correntinha fina) que aparece fisicamente DENTRO dos cenários nostálgicos falando direto pra câmera (`shot_role: \"host\"`), alternando com cenas B-roll/close-up (`shot_role: \"broll\"`) principalmente nos contrastes modernos (`hoje`) e no plano final poético.\n"
            f"5. Todos os `image_prompt` devem ser em INGLÊS, descrevendo cenários 100% BRASILEIROS reais (rua de paralelepípedo, orelhão azul, calçada, sala de casa brasileira com sofá floral e TV de tubo, locadora de bairro, PC bege CRT), no estilo: {st['prompt_suffix']}. PROIBIDO texto legível na tela ou legendas!\n"
            "6. Responda EXCLUSIVAMENTE em JSON válido no formato:\n"
            '{\n'
            '  "series_title": "Título curto e emocional",\n'
            '  "character_bible": "Exact fixed visual description in English of the single Brazilian young presenter (age, skin, hair, outfit)",\n'
            '  "chapters": [\n'
            '    {\n'
            '      "chapter_number": 1,\n'
            '      "title": "Título curto impactante",\n'
            '      "hook": "Frase da Cena 1",\n'
            '      "cliffhanger": "Frase poética final",\n'
            '      "caption": "Legenda nostálgica com pergunta para comentários e hashtags",\n'
            '      "scenes": [\n'
            '        {"scene_number": 1, "era": "hook", "shot_role": "host", "narration": "1 frase curta (10-16 palavras)", "image_prompt": "Detailed live-action Brazilian vertical scene in English without text", "motion": "zoom_in"}\n'
            '      ]\n'
            '    }\n'
            '  ]\n'
            '}'
        )
    else:
        retro_br_rules = ""
        if genre == "nostalgia_retro":
            retro_br_rules = (
                "\nREGRAS ESPECÍFICAS PARA NOSTALGIA RETRÔ 100% BRASILEIRA (ANOS 80, 90 E 2000):\n"
                "- PROIBIDO inventar ficção científica, portais mágicos ou cenários americanos! Foque 100% em MEMÓRIAS REAIS E COTIDIANAS DO BRASIL nos anos 80, 90 e 2000.\n"
                "- Inclua detalhes reais que geram avalanche de comentários nostálgicos no Brasil: brincadeiras de rua (taco/bets, queimada, bolinha de gude, pião, pipa, carrinho de rolimã, esconde-esconde, tazos), "
                "tecnologias da época no Brasil (TV de tubo com bombril na antena, fita VHS da locadora, caneta Bic rebobinando fita K7, assoprar cartucho de videogame, orelhão de ficha/cartão, internet discada depois da meia-noite, lan house, MSN, Orkut, celular tijolão), "
                "roupas e estilo brasileiro (Kichute, Conga, All Star, chinelo Rider, sandália Melissa, jaqueta jeans, pochete, calça larga), "
                "e cultura/casa brasileira (família reunida na novela das 8, desenhos de sábado de manhã, prova com cheiro de álcool do mimeógrafo, geladinho/chup-chup, pão na chapa, vizinhos sentados na calçada).\n"
                "- Nos 'image_prompt' em inglês, descreva explicitamente cenários brasileiros autênticos ('authentic 1990s Brazilian neighborhood street / Brazilian living room with ceramic tiled floor, CRT television, vintage VHS tapes, warm nostalgic analog photography, Brazilian family/kids').\n"
            )

        system_prompt = (
            "Você é um roteirista profissional especialista em MINI-NOVELAS e SÉRIES VIRAIS 9:16 (TikTok, Instagram Reels, Facebook Reels, YouTube Shorts) "
            "que geram retenção máxima, seguidores e conversão.\n"
            "REGRAS OBRIGATÓRIAS:\n"
            f"1. Escreva TODA a narração, títulos, hooks e legendas em: {lang_map.get(language, lang_map['pt'])}.\n"
            f"2. Gere EXATAMENTE {num_ch} capítulo(s) conectados em sequência contínua (Parte 1, Parte 2...).\n"
            f"3. Cada capítulo deve ter EXATAMENTE {scenes_per_ch} cenas curtas e dinâmicas (1 a 2 frases impactantes de narração por cena, ~14 a 24 palavras por cena).\n"
            "4. A Cena 1 de cada capítulo SEMPRE abre com um gancho chocante/curioso nos 3 primeiros segundos.\n"
            f"5. Estratégia de conversão/fechamento: {cta_map.get(cta_mode, cta_map['follow_next'])}\n"
            "6. Crie uma 'character_bible' em INGLÊS descrevendo aparência fixa dos personagens (idade, cabelo, roupa, ambiente) e REPITA essa descrição dentro de cada 'image_prompt' (em INGLÊS) para manter consistência visual!\n"
            f"7. Todos os 'image_prompt' devem ser em INGLÊS, sem texto na imagem, no estilo: {st['prompt_suffix']}.\n"
            f"{retro_br_rules}"
            "8. Responda EXCLUSIVAMENTE em JSON válido no formato:\n"
            '{\n'
            '  "series_title": "Título chamativo da série",\n'
            '  "character_bible": "Visual description in English of protagonists and key locations",\n'
            '  "chapters": [\n'
            '    {\n'
            '      "chapter_number": 1,\n'
            '      "title": "Parte 1 — Título curto impactante",\n'
            '      "hook": "Frase gancho de abertura",\n'
            '      "cliffhanger": "Frase final de conversão",\n'
            '      "caption": "Legenda pronta para postar com CTA e hashtags",\n'
            '      "scenes": [\n'
            '        {"scene_number": 1, "narration": "Texto falado desta cena", "image_prompt": "Detailed visual prompt in English", "motion": "zoom_in"}\n'
            '      ]\n'
            '    }\n'
            '  ]\n'
            '}'
        )
    user_prompt = (
        f"Gênero: {g['label']} ({g['desc']})\n"
        f"Premissa / Ideia da Série: {premise.strip()}\n"
        f"Capítulos: {num_ch} | Cenas por capítulo: {scenes_per_ch} | Duração alvo: ~{target_duration}s por capítulo\n"
        f"Instruções extras do criador: {(extra_instructions or 'Nenhuma').strip()}"
    )

    call_llm = llm_fn or generate_json
    parsed: dict[str, Any] | None = None
    try:
        res = call_llm(user_prompt, system_prompt, ai_cfg or load_settings()["ai"])
        if isinstance(res, dict) and isinstance(res.get("chapters"), list) and res["chapters"]:
            parsed = res
    except Exception:
        parsed = None

    if not parsed:
        if is_single_shot:
            parsed = _fallback_single_shot_script(premise, genre, target_duration, language, visual_style, cta_mode)
        elif is_antes_hoje:
            parsed = _fallback_antes_hoje_script(premise, num_ch, scenes_per_ch, language, visual_style)
        else:
            parsed = _fallback_series_script(premise, genre, num_ch, scenes_per_ch, language, visual_style, cta_mode)

    char_bible = str(parsed.get("character_bible") or (DEFAULT_BR_HOST_BIBLE if is_antes_hoje else "")).strip()
    host_anchor_prompt = str(parsed.get("host_anchor_prompt") or "").strip()
    if is_antes_hoje and not host_anchor_prompt:
        host_anchor_prompt = _build_host_anchor_prompt(char_bible, language)

    # Normaliza campos e garante estrutura limpa
    motions = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
    clean_chapters: list[dict[str, Any]] = []
    raw_chapters = (parsed.get("chapters") or [])[:num_ch] if is_single_shot else (parsed.get("chapters") or [])
    for idx, ch in enumerate(raw_chapters, start=1):
        raw_scenes = ch.get("scenes") or []
        clean_scenes: list[dict[str, Any]] = []
        if is_single_shot and raw_scenes:
            # Garante 100% que Vídeo Único tenha EXATAMENTE 1 cena contínua mesmo se o LLM devolveu múltiplas!
            joined_narr = " ".join(str(s.get("narration") or "").strip() for s in raw_scenes if str(s.get("narration") or "").strip()).strip()
            first_sc = raw_scenes[0]
            img_p = str(first_sc.get("image_prompt") or f"Single continuous vertical scene: {joined_narr[:140]}").strip()
            mot = str(first_sc.get("motion") or "zoom_in").lower()
            if mot not in ("zoom_in", "zoom_out", "pan_left", "pan_right"):
                mot = "zoom_in"
            veo_p = str(first_sc.get("veo_flow_prompt") or "").strip() or _build_veo_flow_scene_prompt(
                img_p,
                joined_narr,
                char_bible,
                shot_role="host" if genre == "nostalgia_retro" else "broll",
                era="hook",
                language=language,
            )
            if joined_narr:
                clean_scenes.append(
                    {
                        "scene_number": 1,
                        "narration": joined_narr,
                        "image_prompt": img_p,
                        "veo_flow_prompt": veo_p,
                        "motion": mot,
                    }
                )
        else:
            for s_idx, sc in enumerate(raw_scenes, start=1):
                narr = str(sc.get("narration") or "").strip()
                if not narr:
                    continue
                mot = str(sc.get("motion") or motions[(s_idx - 1) % len(motions)]).lower()
                if mot not in ("zoom_in", "zoom_out", "pan_left", "pan_right"):
                    mot = motions[(s_idx - 1) % len(motions)]
                img_p = str(sc.get("image_prompt") or f"Cinematic dramatic scene: {narr}").strip()

                sc_obj: dict[str, Any] = {
                    "scene_number": s_idx,
                    "narration": narr,
                    "image_prompt": img_p,
                    "motion": mot,
                }
                if is_antes_hoje:
                    era = str(sc.get("era") or ("hook" if s_idx == 1 else ("antes" if s_idx % 2 == 0 else "hoje"))).lower()
                    if era not in ("hook", "antes", "hoje"):
                        era = "hook" if s_idx == 1 else ("antes" if s_idx % 2 == 0 else "hoje")
                    shot_role = str(sc.get("shot_role") or ("host" if era in ("hook", "antes") else "broll")).lower()
                    if shot_role not in ("host", "broll"):
                        shot_role = "host" if era in ("hook", "antes") else "broll"
                    veo_p = str(sc.get("veo_flow_prompt") or "").strip() or _build_veo_flow_scene_prompt(
                        img_p, narr, char_bible, shot_role=shot_role, era=era, language=language
                    )
                    sc_obj["era"] = era
                    sc_obj["shot_role"] = shot_role
                    sc_obj["veo_flow_prompt"] = veo_p
                clean_scenes.append(sc_obj)
        if not clean_scenes:
            continue
        clean_chapters.append(
            {
                "chapter_number": int(ch.get("chapter_number") or idx),
                "title": str(ch.get("title") or (str(parsed.get("series_title") or "Vídeo Único") if is_single_shot else f"Parte {idx}")).strip(),
                "hook": str(ch.get("hook") or clean_scenes[0]["narration"][:90]).strip(),
                "cliffhanger": str(ch.get("cliffhanger") or clean_scenes[-1]["narration"][:90]).strip(),
                "caption": str(ch.get("caption") or f"Parte {idx} — {ch.get('title', '')}").strip(),
                "scenes": clean_scenes,
                "rendered_clip_id": None,
            }
        )

    eff_script_format = "single_shot" if is_single_shot else ("antes_hoje_host" if is_antes_hoje else "standard")
    series_obj = {
        "id": f"ser_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:5]}",
        "series_title": str(parsed.get("series_title") or premise[:60]).strip(),
        "premise": premise.strip(),
        "genre": genre,
        "language": language,
        "visual_style": visual_style,
        "cta_mode": cta_mode,
        "target_duration": target_duration,
        "script_format": eff_script_format,
        "character_bible": char_bible,
        "host_anchor_prompt": host_anchor_prompt,
        "chapters": clean_chapters,
    }
    return save_series_project(series_obj)


# ---------------------------------------------------------------------------
# Geração de Cenas Visuais 9:16 (FLUX / OpenAI / Gemini / Pexels / Cinematográfico)
# ---------------------------------------------------------------------------

def _fit_cover_916(img: Image.Image) -> Image.Image:
    """Redimensiona e recorta perfeitamente para 1080x1920 (9:16)."""
    im = img.convert("RGB")
    src_w, src_h = im.size
    target_ratio = OUT_W / OUT_H
    src_ratio = src_w / max(1, src_h)
    if src_ratio > target_ratio:
        new_w = int(src_h * target_ratio)
        x0 = (src_w - new_w) // 2
        im = im.crop((x0, 0, x0 + new_w, src_h))
    else:
        new_h = int(src_w / target_ratio)
        y0 = (src_h - new_h) // 2
        im = im.crop((0, y0, src_w, y0 + new_h))
    return im.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def _render_cinematic_card_image(
    out_png: Path,
    visual_style: str,
    chapter_title: str,
    scene_num: int,
    seed_text: str,
) -> Path:
    """Gera fundo cinematográfico 1080x1920 estilizado (instantâneo/offline) com iluminação atmosférica."""
    st = _style_info(visual_style)
    c1_hex, c2_hex, acc_hex = st["palette"]

    def hex_rgb(h: str) -> tuple[int, int, int]:
        h = h.lstrip("#")
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)

    c1, c2, acc = hex_rgb(c1_hex), hex_rgb(c2_hex), hex_rgb(acc_hex)
    img = Image.new("RGB", (OUT_W, OUT_H), c1)
    draw = ImageDraw.Draw(img)

    # Gradiente vertical rico
    for y in range(0, OUT_H, 4):
        t = y / OUT_H
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        draw.rectangle([0, y, OUT_W, y + 4], fill=(r, g, b))

    # Luzes bokeh / foco cinematográfico determinístico por cena
    h_val = int(hashlib.sha256(f"{seed_text}_{scene_num}".encode()).hexdigest()[:8], 16)
    glow = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx = 220 + (h_val % 640)
    cy = 420 + ((h_val >> 5) % 800)
    gd.ellipse([cx - 420, cy - 420, cx + 420, cy + 420], fill=(acc[0], acc[1], acc[2], 95))
    cx2 = 160 + ((h_val >> 9) % 720)
    cy2 = 900 + ((h_val >> 13) % 700)
    gd.ellipse([cx2 - 320, cy2 - 320, cx2 + 320, cy2 + 320], fill=(acc[0], acc[1], acc[2], 55))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=110))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")

    # Vinheta dramática nas bordas
    vig = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.rectangle([0, 0, OUT_W, 240], fill=(0, 0, 0, 120))
    vd.rectangle([0, OUT_H - 420, OUT_W, OUT_H], fill=(0, 0, 0, 165))
    vig = vig.filter(ImageFilter.GaussianBlur(radius=60))
    img = Image.alpha_composite(img.convert("RGBA"), vig).convert("RGB")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")
    return out_png


def _build_scene_prompt(
    scene_prompt: str,
    character_bible: str,
    visual_style: str,
    scene_num: int,
) -> str:
    """Monta prompt equilibrado colocando AÇÃO/CENÁRIO DA CENA PRIMEIRO para nunca ser truncado pela character_bible!"""
    st = _style_info(visual_style)
    sc_txt = re.sub(r"\s+", " ", (scene_prompt or "").strip())[:240]
    bible_txt = re.sub(r"\s+", " ", (character_bible or "").strip())
    # Pega apenas o núcleo essencial da bíblia (até 115 chars) para manter consistência sem engolir o prompt da cena
    if len(bible_txt) > 115:
        bible_txt = bible_txt[:115].rsplit(" ", 1)[0].rstrip(",.;:")
    style_txt = st["prompt_suffix"][:95]
    parts = [sc_txt]
    if bible_txt:
        parts.append(f"Character/setting continuity: {bible_txt}")
    if style_txt:
        parts.append(style_txt)
    parts.append("vertical 9:16 composition, no text, no captions, no watermark")
    return ". ".join(p.strip(". ") for p in parts if p.strip())


def _extract_keywords_en(prompt: str, max_words: int = 3) -> str:
    stop = {
        "cinematic", "vertical", "lighting", "photorealistic", "dramatic", "watermark",
        "composition", "shallow", "depth", "field", "captions", "character", "setting",
        "continuity", "nostalgic", "authentic", "vintage", "warm", "film", "grain",
        "scene", "shot", "with", "from", "that", "this", "their", "into", "over",
        "style", "moody", "high", "contrast", "ultra", "detailed", "text", "aspect",
    }
    words = [w for w in re.findall(r"[a-zA-Z]{4,}", prompt) if w.lower() not in stop]
    seen: list[str] = []
    for w in words:
        lw = w.lower()
        if lw not in seen:
            seen.append(lw)
        if len(seen) >= max_words:
            break
    return " ".join(seen) or "nostalgic street family"


def _try_pollinations_scene(
    prompt: str,
    seed: int,
    out_png: Path,
    api_key: str = "",
    on_wait: Callable[[int], None] | None = None,
) -> tuple[bool, str]:
    """Pollinations FLUX/Turbo com suporte a API key opcional e respeito automático ao 402 FREE_LIMIT."""
    url = f"https://image.pollinations.ai/prompt/{quote(prompt[:460])}"
    headers = {"Authorization": f"Bearer {api_key.strip()}"} if api_key.strip() else {}
    last_err = "Pollinations sem resposta"
    for attempt, model_name in enumerate(("flux", "turbo", "flux")):
        params = {
            "width": 768,
            "height": 1344,
            "model": model_name,
            "nologo": "true",
            "seed": str(seed + attempt * 31),
        }
        try:
            r = httpx.get(url, params=params, headers=headers, timeout=60.0, follow_redirects=True)
            ct = r.headers.get("content-type", "")
            if r.status_code == 200 and ct.startswith("image/") and len(r.content) > 8000:
                im = _fit_cover_916(Image.open(io.BytesIO(r.content)))
                out_png.parent.mkdir(parents=True, exist_ok=True)
                im.save(out_png, format="PNG")
                return True, ""
            body_txt = (r.text or "")[:240]
            last_err = f"HTTP {r.status_code}"
            if r.status_code == 402:
                # Limite grátis anônimo: "Free limit reached: 1 image every 45 seconds per IP. Retry after Xs"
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


def _try_hf_flux_scene(prompt: str, hf_key: str, out_png: Path) -> tuple[bool, str]:
    """Gera imagem 9:16 via HuggingFace Inference API (FLUX.1-schnell — token grátis, sem marca d'água!)."""
    if not hf_key:
        return False, "HuggingFace: configure um token grátis em Configurações → IA"
    try:
        r = httpx.post(
            "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell",
            headers={"Authorization": f"Bearer {hf_key.strip()}", "Content-Type": "application/json"},
            json={"inputs": prompt[:600], "parameters": {"width": 768, "height": 1344}},
            timeout=65.0,
        )
        ct = r.headers.get("content-type", "")
        if r.status_code == 200 and ct.startswith("image/") and len(r.content) > 8000:
            im = _fit_cover_916(Image.open(io.BytesIO(r.content)))
            out_png.parent.mkdir(parents=True, exist_ok=True)
            im.save(out_png, format="PNG")
            return True, ""
        return False, f"HuggingFace HTTP {r.status_code}: {(r.text or '')[:120]}"
    except Exception as exc:
        return False, f"HuggingFace erro: {str(exc)[:100]}"


def _try_gemini_image_scene(
    prompt: str,
    gemini_key: str,
    out_png: Path,
    ref_image_png: Path | None = None,
) -> tuple[bool, str]:
    """Gera cena 9:16 nativa via Google Gemini Image (Nano Banana), passando Cena 1 como referência de personagem."""
    if not gemini_key:
        return False, "Gemini Image: falta Gemini API Key em Configurações"
    parts: list[dict[str, Any]] = []
    if ref_image_png and ref_image_png.exists():
        try:
            b64_ref = base64.b64encode(ref_image_png.read_bytes()).decode("ascii")
            parts.append({"inlineData": {"mimeType": "image/png", "data": b64_ref}})
            parts.append(
                {
                    "text": (
                        "Keep the exact same main character appearance and visual style from the reference image, "
                        f"but depict this COMPLETELY NEW camera angle and scene action: {prompt[:650]}"
                    )
                }
            )
        except Exception:
            parts = [{"text": prompt[:700]}]
    else:
        parts = [{"text": prompt[:700]}]

    last_err = "Gemini Image sem resposta"
    for model_name in ("gemini-2.5-flash-image", "gemini-3.1-flash-image"):
        try:
            r = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent",
                params={"key": gemini_key.strip()},
                json={
                    "contents": [{"parts": parts}],
                    "generationConfig": {
                        "responseModalities": ["IMAGE"],
                        "imageConfig": {"aspectRatio": "9:16"},
                    },
                },
                timeout=55.0,
            )
            if r.status_code == 200:
                cands = r.json().get("candidates") or []
                for pt in ((cands[0].get("content") or {}).get("parts") or []) if cands else []:
                    inline = pt.get("inlineData") or {}
                    b64_img = inline.get("data")
                    if b64_img:
                        im = _fit_cover_916(Image.open(io.BytesIO(base64.b64decode(b64_img))))
                        out_png.parent.mkdir(parents=True, exist_ok=True)
                        im.save(out_png, format="PNG")
                        return True, ""
                last_err = f"{model_name} não retornou imagem"
            elif r.status_code == 429:
                return False, "Gemini Image (429): cota gratuita de imagem esgotada nesta chave — ative billing no AI Studio ou use outro motor"
            else:
                last_err = f"{model_name} HTTP {r.status_code}"
        except Exception as exc:
            last_err = str(exc)[:100]
    return False, last_err


def _try_openai_scene(prompt: str, api_key: str, out_png: Path) -> tuple[bool, str]:
    if not api_key:
        return False, "OpenAI DALL-E 3: configure sua OpenAI API Key em Configurações → IA"
    try:
        r = httpx.post(
            "https://api.openai.com/v1/images/generations",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": "dall-e-3", "prompt": prompt[:900], "size": "1024x1792", "response_format": "b64_json", "n": 1},
            timeout=60.0,
        )
        if r.status_code == 200:
            b64 = ((r.json().get("data") or [{}])[0]).get("b64_json")
            if b64:
                im = _fit_cover_916(Image.open(io.BytesIO(base64.b64decode(b64))))
                out_png.parent.mkdir(parents=True, exist_ok=True)
                im.save(out_png, format="PNG")
                return True, ""
        return False, f"OpenAI HTTP {r.status_code}: {(r.text or '')[:120]}"
    except Exception as exc:
        return False, f"OpenAI erro: {str(exc)[:100]}"


def _try_pexels_scene(prompt: str, pexels_key: str, scene_idx: int, out_png: Path, used_ids: set[str] | None = None) -> tuple[bool, str]:
    if not pexels_key:
        return False, "Pexels: configure sua chave gratuita em Configurações → Fontes do Radar"
    q = _extract_keywords_en(prompt, max_words=3)
    try:
        r = httpx.get(
            "https://api.pexels.com/v1/search",
            params={"query": q, "orientation": "portrait", "per_page": 12, "page": 1},
            headers={"Authorization": pexels_key},
            timeout=12.0,
        )
        if r.status_code == 200:
            photos = r.json().get("photos") or []
            for p in photos:
                pid = f"pxp_{p.get('id')}"
                if used_ids is not None and pid in used_ids:
                    continue
                img_url = (p.get("src") or {}).get("large2x") or (p.get("src") or {}).get("portrait")
                if img_url:
                    ir = httpx.get(img_url, timeout=15.0, follow_redirects=True)
                    if ir.status_code == 200 and len(ir.content) > 5000:
                        im = _fit_cover_916(Image.open(io.BytesIO(ir.content)))
                        out_png.parent.mkdir(parents=True, exist_ok=True)
                        im.save(out_png, format="PNG")
                        if used_ids is not None:
                            used_ids.add(pid)
                        return True, ""
        return False, f"Pexels Fotos sem resultado para '{q}'"
    except Exception as exc:
        return False, f"Pexels Fotos erro: {str(exc)[:100]}"


def _try_pexels_video_scene(
    prompt: str,
    pexels_key: str,
    scene_idx: int,
    out_mp4: Path,
    used_ids: set[str] | None = None,
) -> tuple[bool, str]:
    """Baixa um VÍDEO REAL EM MOVIMENTO (MP4 9:16) do Pexels combinando com a cena!"""
    if not pexels_key:
        return False, "Pexels Vídeos: configure sua chave gratuita em Configurações → Fontes do Radar"
    q = _extract_keywords_en(prompt, max_words=3)
    try:
        r = httpx.get(
            "https://api.pexels.com/videos/search",
            params={"query": q, "orientation": "portrait", "per_page": 12, "page": 1},
            headers={"Authorization": pexels_key},
            timeout=15.0,
        )
        if r.status_code != 200:
            return False, f"Pexels Vídeos HTTP {r.status_code}"
        videos = r.json().get("videos") or []
        for v in videos:
            vid_key = f"pxv_{v.get('id')}"
            if used_ids is not None and vid_key in used_ids:
                continue
            files = sorted(
                [f for f in (v.get("video_files") or []) if str(f.get("file_type") or "").startswith("video/mp4") and f.get("link")],
                key=lambda f: abs(int(f.get("width") or 0) - 1080),
            )
            if not files:
                continue
            dl = httpx.get(files[0]["link"], timeout=35.0, follow_redirects=True)
            if dl.status_code == 200 and len(dl.content) > 40000:
                out_mp4.parent.mkdir(parents=True, exist_ok=True)
                out_mp4.write_bytes(dl.content)
                if used_ids is not None:
                    used_ids.add(vid_key)
                return True, ""
        return False, f"Pexels Vídeos sem clipe para '{q}'"
    except Exception as exc:
        return False, f"Pexels Vídeos erro: {str(exc)[:100]}"


def _try_pixabay_video_scene(
    prompt: str,
    pixabay_key: str,
    scene_idx: int,
    out_mp4: Path,
    used_ids: set[str] | None = None,
) -> tuple[bool, str]:
    """Baixa um VÍDEO REAL EM MOVIMENTO (MP4) do Pixabay combinando com a cena!"""
    if not pixabay_key:
        return False, "Pixabay Vídeos: configure sua chave gratuita em Configurações → Fontes do Radar"
    q = _extract_keywords_en(prompt, max_words=3)
    try:
        r = httpx.get(
            "https://pixabay.com/api/videos/",
            params={"key": pixabay_key, "q": q, "per_page": 12, "safesearch": "true"},
            timeout=15.0,
        )
        if r.status_code != 200:
            return False, f"Pixabay Vídeos HTTP {r.status_code}"
        hits = r.json().get("hits") or []
        for h in hits:
            vid_key = f"pbv_{h.get('id')}"
            if used_ids is not None and vid_key in used_ids:
                continue
            vids = h.get("videos") or {}
            chosen = vids.get("medium") or vids.get("large") or vids.get("small") or {}
            vurl = chosen.get("url")
            if not vurl:
                continue
            dl = httpx.get(vurl, timeout=35.0, follow_redirects=True)
            if dl.status_code == 200 and len(dl.content) > 40000:
                out_mp4.parent.mkdir(parents=True, exist_ok=True)
                out_mp4.write_bytes(dl.content)
                if used_ids is not None:
                    used_ids.add(vid_key)
                return True, ""
        return False, f"Pixabay Vídeos sem clipe para '{q}'"
    except Exception as exc:
        return False, f"Pixabay Vídeos erro: {str(exc)[:100]}"


def _try_openverse_scene(
    prompt: str,
    scene_idx: int,
    out_png: Path,
    used_ids: set[str] | None = None,
) -> tuple[bool, str]:
    """Busca foto real Creative Commons no Openverse (100% grátis, sem chave) como fallback visual real."""
    q = _extract_keywords_en(prompt, max_words=3)
    try:
        r = httpx.get(
            "https://api.openverse.org/v1/images/",
            params={"q": q, "page_size": 15, "mature": "false"},
            headers={"User-Agent": "ClipForgeAI/1.0"},
            timeout=12.0,
        )
        if r.status_code != 200:
            return False, f"Openverse HTTP {r.status_code}"
        results = r.json().get("results") or []
        for item in results:
            oid = str(item.get("id") or "")
            if used_ids is not None and oid in used_ids:
                continue
            img_url = str(item.get("url") or "")
            if not img_url or img_url.lower().endswith(".svg"):
                continue
            try:
                ir = httpx.get(img_url, timeout=12.0, follow_redirects=True, headers={"User-Agent": "ClipForgeAI/1.0"})
                if ir.status_code == 200 and len(ir.content) > 8000:
                    im = _fit_cover_916(Image.open(io.BytesIO(ir.content)))
                    out_png.parent.mkdir(parents=True, exist_ok=True)
                    im.save(out_png, format="PNG")
                    if used_ids is not None and oid:
                        used_ids.add(oid)
                    return True, ""
            except Exception:
                continue
        return False, f"Openverse sem foto para '{q}'"
    except Exception as exc:
        return False, f"Openverse erro: {str(exc)[:100]}"


def _try_fal_scene(prompt: str, fal_key: str, seed: int, out_png: Path) -> tuple[bool, str]:
    """Gera imagem vertical 9:16 via fal.ai (FLUX Dev / alta consistência)."""
    if not fal_key:
        return False, "fal.ai: configure sua fal.ai API Key em Configurações → IA"
    try:
        r = httpx.post(
            "https://fal.run/fal-ai/flux/dev",
            headers={"Authorization": f"Key {fal_key}", "Content-Type": "application/json"},
            json={
                "prompt": prompt[:950],
                "image_size": "portrait_16_9",
                "seed": seed,
                "num_inference_steps": 24,
                "num_images": 1,
            },
            timeout=60.0,
        )
        if r.status_code == 200:
            imgs = r.json().get("images") or []
            img_url = imgs[0].get("url") if imgs else ""
            if img_url:
                ir = httpx.get(img_url, timeout=20.0, follow_redirects=True)
                if ir.status_code == 200 and len(ir.content) > 5000:
                    im = _fit_cover_916(Image.open(io.BytesIO(ir.content)))
                    out_png.parent.mkdir(parents=True, exist_ok=True)
                    im.save(out_png, format="PNG")
                    return True, ""
        return False, f"fal.ai FLUX HTTP {r.status_code}: {(r.text or '')[:120]}"
    except Exception as exc:
        return False, f"fal.ai FLUX erro: {str(exc)[:100]}"


def _try_fal_video_scene(prompt: str, fal_key: str, seed: int, out_mp4: Path) -> tuple[bool, str]:
    """Gera VÍDEO REAL 9:16 animado com IA via fal.ai LTX-Video!"""
    if not fal_key:
        return False, "fal.ai Vídeo IA: configure sua fal.ai API Key em Configurações → IA"
    try:
        r = httpx.post(
            "https://fal.run/fal-ai/ltx-video",
            headers={"Authorization": f"Key {fal_key}", "Content-Type": "application/json"},
            json={
                "prompt": prompt[:750],
                "seed": seed,
                "num_inference_steps": 28,
            },
            timeout=120.0,
        )
        if r.status_code == 200:
            vid_url = ((r.json().get("video") or {}).get("url")) or ""
            if vid_url:
                dl = httpx.get(vid_url, timeout=45.0, follow_redirects=True)
                if dl.status_code == 200 and len(dl.content) > 25000:
                    out_mp4.parent.mkdir(parents=True, exist_ok=True)
                    out_mp4.write_bytes(dl.content)
                    return True, ""
        return False, f"fal.ai Vídeo HTTP {r.status_code}: {(r.text or '')[:120]}"
    except Exception as exc:
        return False, f"fal.ai Vídeo erro: {str(exc)[:100]}"


def _try_google_veo_video(prompt: str, gemini_key: str, out_mp4: Path) -> tuple[bool, str]:
    """Gera vídeo real 9:16 via Google Veo (mesmo motor do Google Flow) usando a Gemini API Key."""
    if not gemini_key:
        return False, "Google Veo: configure sua Gemini API Key em Configurações → IA"
    try:
        r = httpx.post(
            "https://generativelanguage.googleapis.com/v1beta/models/veo-2.0-generate-001:predictLongRunning",
            params={"key": gemini_key},
            json={
                "instances": [{"prompt": prompt[:900]}],
                "parameters": {"aspectRatio": "9:16", "personGeneration": "allow_adult"},
            },
            timeout=30.0,
        )
        if r.status_code >= 400:
            if r.status_code in (403, 404, 429):
                return False, f"Google Veo ({r.status_code}): requer faturamento/acesso Veo ativo na chave Gemini (ou use Prompts Flow + Subir MP4)"
            return False, f"Google Veo HTTP {r.status_code}: {(r.text or '')[:120]}"
        op_name = r.json().get("name")
        if not op_name:
            return False, "Google Veo não retornou operação"
        for _ in range(36):
            time.sleep(5)
            poll = httpx.get(
                f"https://generativelanguage.googleapis.com/v1beta/{op_name}",
                params={"key": gemini_key},
                timeout=20.0,
            )
            if poll.status_code != 200:
                continue
            pdata = poll.json()
            if pdata.get("done"):
                samples = (
                    ((pdata.get("response") or {}).get("generateVideoResponse") or {}).get("generatedSamples")
                    or []
                )
                uri = ((samples[0].get("video") or {}).get("uri")) if samples else ""
                if uri:
                    dl = httpx.get(uri, params={"key": gemini_key}, timeout=60.0, follow_redirects=True)
                    if dl.status_code == 200 and len(dl.content) > 10000:
                        out_mp4.parent.mkdir(parents=True, exist_ok=True)
                        out_mp4.write_bytes(dl.content)
                        return True, ""
                return False, "Google Veo concluiu sem vídeo gerado"
        return False, "Google Veo expirou o tempo de espera"
    except Exception as exc:
        return False, f"Google Veo erro: {str(exc)[:100]}"


def _fit_uploaded_video_scene(
    src_mp4: Path,
    duration_sec: float,
    out_mp4: Path,
    ffmpeg: str,
    visual_style: str = "cinematic",
    loop_to_fit: bool = True,
) -> None:
    """Adapta um clipe MP4 (Google Flow / Veo / fal.ai / Pexels / Pixabay) para 1080x1920 30fps na duração exata."""
    dur = max(1.0, float(duration_sec))
    style_extra = ",eq=contrast=1.06:saturation=1.12,noise=alls=6:allf=t+u" if visual_style == "vhs_90s" else ""
    vf = (
        f"scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase,"
        f"crop={OUT_W}:{OUT_H},setsar=1,fps=30{style_extra}"
    )
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    if loop_to_fit:
        cmd.extend(["-stream_loop", "-1"])
    cmd.extend(
        [
            "-i", str(src_mp4),
            "-t", f"{dur:.3f}",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-an",
            str(out_mp4),
        ]
    )
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0 or not out_mp4.exists():
        raise RuntimeError(f"Falha ao adaptar clipe de vídeo da cena: {proc.stderr.strip()}")


def _generate_scene_visual(
    prompt: str,
    character_bible: str,
    visual_style: str,
    image_engine: str,
    out_png: Path,
    chapter_title: str,
    scene_num: int,
    chapter_num: int,
    settings: dict[str, Any],
    series_seed: int | None = None,
    ref_image_png: Path | None = None,
    used_stock_ids: set[str] | None = None,
    skip_providers: set[str] | None = None,
    warnings_out: list[str] | None = None,
    on_wait: Callable[[int, str], None] | None = None,
) -> tuple[Path, str]:
    """Gera uma imagem 9:16 ÚNICA para a cena usando o motor solicitado, registrando avisos honestos se cair no fallback."""
    full_prompt = _build_scene_prompt(prompt, character_bible, visual_style, scene_num)
    base_seed = int(series_seed) if series_seed is not None else int(hashlib.sha256(f"{character_bible[:80]}".encode()).hexdigest()[:7], 16)
    # Seed ÚNICA por capítulo e cena — evita 100% que a CDN devolva a mesma imagem em cenas diferentes!
    scene_seed = (base_seed + int(chapter_num) * 1009 + int(scene_num) * 97) % 9_999_999

    eng = (image_engine or "auto").lower()
    ai_cfg = settings.get("ai") or {}
    radar_cfg = settings.get("radar") or {}
    gemini_key = str(ai_cfg.get("gemini_api_key") or "").strip()
    openrouter_key = str(ai_cfg.get("openrouter_api_key") or "").strip()
    cf_acc = str(ai_cfg.get("cf_account_id") or "").strip()
    cf_tok = str(ai_cfg.get("cf_api_token") or "").strip()
    together_key = str(ai_cfg.get("together_api_key") or "").strip()
    openai_key = str(ai_cfg.get("openai_api_key") or "").strip()
    fal_key = str(ai_cfg.get("fal_api_key") or "").strip()
    hf_key = str(ai_cfg.get("hf_api_key") or "").strip()
    pol_key = str(ai_cfg.get("pollinations_api_key") or "").strip()
    pexels_key = str(radar_cfg.get("pexels_api_key") or "").strip()

    from backend.core.image_engines import (
        try_cloudflare_flux,
        try_fal_image,
        try_huggingface_flux,
        try_nano_banana,
        try_openai_image,
        try_openrouter_nano_banana,
        try_together_flux,
    )

    skip = skip_providers if skip_providers is not None else set()

    def _warn(msg: str) -> None:
        if warnings_out is not None and msg and msg not in warnings_out:
            warnings_out.append(msg)

    if eng == "cinematic_card":
        return _render_cinematic_card_image(out_png, visual_style, chapter_title, scene_num, f"{chapter_num}_{scene_num}_{prompt}"), "cinematic_card"

    # Modo estrito: se o usuário escolheu explicitamente um motor específico,
    # NÃO cai silenciosamente no Pollinations lento (40s/cena) — falha rápido com mensagem clara e honesta!
    if eng == "gemini_image":
        if "gemini_image" not in skip:
            ok, err = _try_gemini_image_scene(full_prompt, gemini_key, out_png, ref_image_png=ref_image_png)
            if ok:
                return out_png, "nano_banana"
            if openrouter_key:
                ok_or, err_or = try_openrouter_nano_banana(full_prompt, openrouter_key, out_png, aspect_ratio="9:16", pro_tier=False)
                if ok_or:
                    return out_png, "nano_banana_or"
                err = f"{err} | {err_or}"
            _warn(err)
            skip.add("gemini_image")
        raise RuntimeError(
            "Google Gemini Image (Nano Banana via API) bloqueado (429 — cota gratuita zerada). "
            "O plano Google AI Pro (site/Flow) é separado da Gemini API paga do Google Cloud. "
            "Dica sem cobrança surpresa: use OpenRouter pré-pago em Configurações → IA, ou Cloudflare/HuggingFace FLUX grátis, "
            "ou use a Ponte 'Puxar da Pasta Downloads' com seu Google Flow / Nano Banana PRO!"
        )

    if eng == "gemini_pro_image":
        ok, err = try_nano_banana(full_prompt, gemini_key, out_png, aspect_ratio="9:16", pro_tier=True, ref_image_png=ref_image_png, openrouter_key=openrouter_key)
        if ok:
            return out_png, "nano_banana_pro"
        raise RuntimeError(err)

    if eng == "fal_nano_banana":
        ok, err = try_fal_image(full_prompt, fal_key, scene_seed, out_png, aspect_ratio="9:16", use_nano_banana=True)
        if ok:
            return out_png, "fal_nano_banana"
        raise RuntimeError(err)

    if eng == "cf_flux":
        ok, err = try_cloudflare_flux(full_prompt, cf_acc, cf_tok, out_png, aspect_ratio="9:16")
        if ok:
            return out_png, "cf_flux"
        raise RuntimeError(err)

    if eng == "together_flux":
        ok, err = try_together_flux(full_prompt, together_key, out_png, aspect_ratio="9:16")
        if ok:
            return out_png, "together_flux"
        raise RuntimeError(err)

    if eng == "fal_flux":
        ok, err = _try_fal_scene(full_prompt, fal_key, scene_seed, out_png)
        if ok:
            return out_png, "fal_flux"
        raise RuntimeError(err)

    if eng == "hf_flux":
        ok, err = try_huggingface_flux(full_prompt, hf_key, out_png, aspect_ratio="9:16")
        if ok:
            return out_png, "hf_flux"
        raise RuntimeError(err)

    if eng == "openai":
        ok, err = try_openai_image(full_prompt, openai_key, out_png, aspect_ratio="9:16")
        if ok:
            return out_png, "openai_gpt_image"
        raise RuntimeError(err)

    if eng == "pexels":
        ok, err = _try_pexels_scene(full_prompt, pexels_key, scene_num, out_png, used_ids=used_stock_ids)
        if ok:
            return out_png, "pexels"
        raise RuntimeError(err)

    if eng == "openverse":
        ok, err = _try_openverse_scene(full_prompt, scene_num, out_png, used_ids=used_stock_ids)
        if ok:
            return out_png, "openverse"
        _warn(err)

    if eng == "flow_local":
        raise RuntimeError(
            f"Cena {scene_num} ainda não tem vídeo MP4 ou imagem importada do Google Flow / Nano Banana PRO. "
            "Use 'Subir Lote (Cenas 1..N)' ou 'Puxar da Pasta Downloads' no capítulo antes de renderizar neste modo!"
        )

    # Modo Auto: tenta provedores rápidos configurados antes de cair no Pollinations grátis
    if eng == "auto":
        if cf_acc and cf_tok and "cf_flux" not in skip:
            ok, err = try_cloudflare_flux(full_prompt, cf_acc, cf_tok, out_png, aspect_ratio="9:16")
            if ok:
                return out_png, "cf_flux"
            _warn(err)
            skip.add("cf_flux")
        if hf_key and "hf_flux" not in skip:
            ok, err = try_huggingface_flux(full_prompt, hf_key, out_png, aspect_ratio="9:16")
            if ok:
                return out_png, "hf_flux"
            _warn(err)
            skip.add("hf_flux")
        if together_key and "together_flux" not in skip:
            ok, err = try_together_flux(full_prompt, together_key, out_png, aspect_ratio="9:16")
            if ok:
                return out_png, "together_flux"
            _warn(err)
            skip.add("together_flux")
        if openrouter_key and "openrouter_nb" not in skip:
            ok, err = try_openrouter_nano_banana(full_prompt, openrouter_key, out_png, aspect_ratio="9:16")
            if ok:
                return out_png, "nano_banana_or"
            skip.add("openrouter_nb")
        if fal_key and "fal_flux" not in skip:
            ok, err = _try_fal_scene(full_prompt, fal_key, scene_seed, out_png)
            if ok:
                return out_png, "fal_flux"
            _warn(err)
            skip.add("fal_flux")
        if gemini_key and "gemini_image" not in skip:
            ok, err = _try_gemini_image_scene(full_prompt, gemini_key, out_png, ref_image_png=ref_image_png)
            if ok:
                return out_png, "nano_banana"
            if "429" in err:
                skip.add("gemini_image")
        if openai_key and "openai" not in skip:
            ok, err = try_openai_image(full_prompt, openai_key, out_png, aspect_ratio="9:16")
            if ok:
                return out_png, "openai_gpt_image"
            skip.add("openai")

    # Pollinations FLUX (grátis!) — só roda quando escolhido explicitamente ('flux') ou no modo 'auto'
    if eng in ("auto", "flux") and "pollinations" not in skip:
        ok, err = _try_pollinations_scene(
            full_prompt,
            scene_seed,
            out_png,
            api_key=pol_key,
            on_wait=(lambda s: on_wait(s, "Pollinations FLUX")) if on_wait else None,
        )
        if ok:
            return out_png, "flux"
        _warn(f"Pollinations FLUX: {err}")

    # Fallback de fotos reais Creative Commons (Openverse — 100% grátis, sem chave, instantâneo)
    if pexels_key:
        ok, _ = _try_pexels_scene(full_prompt, pexels_key, scene_num, out_png, used_ids=used_stock_ids)
        if ok:
            return out_png, "pexels"
    ok, _ = _try_openverse_scene(full_prompt, scene_num, out_png, used_ids=used_stock_ids)
    if ok:
        return out_png, "openverse"

    # Último recurso offline (com iluminação distinta por cena)
    return _render_cinematic_card_image(out_png, visual_style, chapter_title, scene_num, f"{chapter_num}_{scene_num}_{prompt}"), "cinematic_card"


# ---------------------------------------------------------------------------
# Renderização Real 9:16 com Efeito Ken Burns Suave 2x + Transições xfade
# ---------------------------------------------------------------------------

def _animate_scene_ken_burns(
    image_png: Path,
    duration_sec: float,
    motion: str,
    out_mp4: Path,
    ffmpeg: str,
    visual_style: str = "cinematic",
) -> None:
    """Transforma imagem 1080x1920 em vídeo 30fps com movimento cinematográfico fluido (supersampled, sem -loop 1!)."""
    dur = max(1.2, float(duration_sec))
    fps = 30
    frames = max(36, int(round(dur * fps)))

    # Supersampling (1620x2880) elimina travadinhas de arredondamento de pixel no zoompan e dá fluidez real de câmera!
    if motion == "zoom_out":
        zp = (
            f"zoompan=z='max(1.0,1.24-0.24*on/{frames})':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)+(ih*0.03)*(1-on/{frames})':"
            f"d={frames}:s={OUT_W}x{OUT_H}:fps={fps}"
        )
    elif motion == "pan_left":
        zp = (
            f"zoompan=z='1.22':"
            f"x='(iw-iw/zoom)*(1-on/{frames})':"
            f"y='ih/2-(ih/zoom/2)+(ih*0.04)*(on/{frames}-0.5)':"
            f"d={frames}:s={OUT_W}x{OUT_H}:fps={fps}"
        )
    elif motion == "pan_right":
        zp = (
            f"zoompan=z='1.22':"
            f"x='(iw-iw/zoom)*(on/{frames})':"
            f"y='ih/2-(ih/zoom/2)-(ih*0.04)*(on/{frames}-0.5)':"
            f"d={frames}:s={OUT_W}x{OUT_H}:fps={fps}"
        )
    else:  # zoom_in (padrão cinematográfico forte e visível)
        zp = (
            f"zoompan=z='min(1.24,1.0+0.24*on/{frames})':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)-(ih*0.03)*(on/{frames})':"
            f"d={frames}:s={OUT_W}x{OUT_H}:fps={fps}"
        )

    style_extra = ",eq=contrast=1.06:saturation=1.12,noise=alls=7:allf=t+u" if visual_style == "vhs_90s" else ""
    vf = f"scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,setsar=1,{zp}{style_extra}"
    proc = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(image_png),
            "-vf",
            vf,
            "-t",
            f"{dur:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(out_mp4),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0 or not out_mp4.exists():
        raise RuntimeError(f"Falha ao animar cena: {proc.stderr.strip()}")


def _join_scenes_with_xfade(
    scene_videos: list[Path],
    scene_audio_durs: list[float],
    xfade_dur: float,
    out_mp4: Path,
    ffmpeg: str,
) -> None:
    """Une todas as cenas com transições cinematográficas suaves (xfade) preservando sincronização exata do áudio."""
    if len(scene_videos) <= 1:
        shutil.copy2(scene_videos[0], out_mp4)
        return

    transitions = ["dissolve", "smoothleft", "fade", "smoothright", "wipeleft"]
    inputs: list[str] = []
    for p in scene_videos:
        inputs.extend(["-i", str(p)])

    filter_parts: list[str] = []
    prev_label = "[0:v]"
    offset = 0.0
    for i in range(1, len(scene_videos)):
        offset += scene_audio_durs[i - 1]
        trans = transitions[(i - 1) % len(transitions)]
        out_label = f"[vxf{i}]" if i < len(scene_videos) - 1 else "[vout]"
        filter_parts.append(
            f"{prev_label}[{i}:v]xfade=transition={trans}:duration={xfade_dur:.3f}:offset={max(0.1, offset):.3f}{out_label}"
        )
        prev_label = out_label

    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-r", "30", "-an",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0 or not out_mp4.exists():
        # Fallback seguro via concat se algum clipe tiver parâmetro inesperado
        v_list = out_mp4.parent / "v_concat_fallback.txt"
        v_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in scene_videos), encoding="utf-8")
        subprocess.run(
            [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(v_list), "-c", "copy", str(out_mp4)],
            check=True,
            capture_output=True,
        )


def _join_scenes_hard_cut(
    scene_videos: list[Path],
    out_mp4: Path,
    ffmpeg: str,
) -> None:
    """Une todas as cenas com cortes secos cinematográficos instantâneos (estilo Vlog / Veo 3, sem crossfade no rosto!)."""
    if len(scene_videos) <= 1:
        shutil.copy2(scene_videos[0], out_mp4)
        return
    v_list = out_mp4.parent / "v_hard_cut_concat.txt"
    v_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in scene_videos), encoding="utf-8")
    proc = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(v_list),
            "-c", "copy", "-an",
            str(out_mp4),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0 or not out_mp4.exists():
        subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", str(v_list),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                "-pix_fmt", "yuv420p", "-r", "30", "-an",
                str(out_mp4),
            ],
            check=True,
            capture_output=True,
        )


def _render_transparent_chapter_badge(badge_text: str, out_png: Path) -> Path:
    """Cria overlay RGBA transparente 1080x1920 contendo apenas o selo 'PARTE X' fixo e nítido."""
    overlay = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 40)
    except Exception:
        font = ImageFont.load_default()
    txt = badge_text.upper().strip()
    tw = draw.textlength(txt, font=font)
    pad_x, pad_y = 34, 16
    box_w = int(tw + pad_x * 2)
    box_h = 68
    x0 = (OUT_W - box_w) // 2
    y0 = 110
    draw.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=34, fill=(11, 11, 13, 195), outline=(255, 90, 54, 235), width=3)
    draw.text((x0 + pad_x, y0 + pad_y - 2), txt, font=font, fill=(255, 255, 255, 255))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    overlay.save(out_png, format="PNG")
    return out_png


def _overlay_chapter_badge(image_png: Path, badge_text: str, out_png: Path) -> Path:
    """Desenha selo discreto e elegante (ex.: 'PARTE 1') no topo da imagem sem atrapalhar a cena."""
    im = Image.open(image_png).convert("RGBA")
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 40)
    except Exception:
        font = ImageFont.load_default()
    txt = badge_text.upper().strip()
    tw = draw.textlength(txt, font=font)
    pad_x, pad_y = 34, 16
    box_w = int(tw + pad_x * 2)
    box_h = 68
    x0 = (OUT_W - box_w) // 2
    y0 = 110
    draw.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=34, fill=(11, 11, 13, 190), outline=(255, 90, 54, 225), width=3)
    draw.text((x0 + pad_x, y0 + pad_y - 2), txt, font=font, fill=(255, 255, 255, 255))
    merged = Image.alpha_composite(im, overlay).convert("RGB")
    merged.save(out_png, format="PNG")
    return out_png


def _build_even_word_segments(text: str, start_sec: float, duration_sec: float, seg_id: int) -> list[dict[str, Any]]:
    """Cria segmentos de legenda aproximados sincronizados à duração real de um clipe com fala nativa (Veo 3)."""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return []
    words = [w for w in cleaned.split(" ") if w]
    if not words:
        return []
    pad_start = min(0.12, duration_sec * 0.06)
    usable = max(0.3, duration_sec - pad_start * 2)
    step = usable / len(words)
    word_items = []
    for i, w in enumerate(words):
        ws = round(start_sec + pad_start + i * step, 3)
        we = round(start_sec + pad_start + (i + 1) * step, 3)
        word_items.append({"word": w, "start": ws, "end": we})
    return [
        {
            "id": seg_id,
            "start": word_items[0]["start"],
            "end": word_items[-1]["end"],
            "text": cleaned,
            "words": word_items,
        }
    ]


def render_series_chapter(
    series: dict[str, Any],
    chapter_number: int,
    voice: str = "pt-BR-AntonioNeural",
    rate: str = "+5%",
    image_engine: str = "auto",
    bg_music_filename: str | None = None,
    bg_music_volume: float = 0.22,
    burn_subtitles: bool = True,
    show_chapter_badge: bool = True,
    force_regenerate_images: bool = False,
    use_clip_audio: bool = False,
    transition_mode: str = "xfade",
    on_progress: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    """Renderiza 1 capítulo completo da série em MP4 1080x1920 30fps e salva na Biblioteca."""
    ensure_dirs()
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("FFmpeg não encontrado.")

    settings = load_settings()
    chapters = series.get("chapters") or []
    chapter = next((c for c in chapters if int(c.get("chapter_number", 0)) == int(chapter_number)), None)
    if not chapter:
        raise FileNotFoundError(f"Capítulo {chapter_number} não encontrado na série.")

    scenes = chapter.get("scenes") or []
    if not scenes:
        raise ValueError(f"Capítulo {chapter_number} não possui cenas para renderizar.")

    series_id = series["id"]
    assets_dir = AI_SERIES_DIR / series_id / f"ch_{chapter_number}"
    assets_dir.mkdir(parents=True, exist_ok=True)

    clip_id = f"ai_{series_id[-8:]}_p{chapter_number}_{uuid.uuid4().hex[:4]}"
    review_dir = CACHE_DIR / "review" / clip_id
    review_dir.mkdir(parents=True, exist_ok=True)

    scene_videos: list[Path] = []
    scene_audios: list[Path] = []
    scene_audio_durs: list[float] = []
    all_segments: list[dict[str, Any]] = []
    cum_offset = 0.0
    seg_counter = 1
    used_engines: set[str] = set()
    engine_warnings: list[str] = []
    used_stock_ids: set[str] = set()
    skip_providers: set[str] = set()
    seen_md5s: set[str] = set()
    first_scene_ref_png: Path | None = None

    total_sc = len(scenes)
    eff_transition = "hard_cut" if str(transition_mode or "").strip().lower() == "hard_cut" else "xfade"
    xfade_dur = 0.0 if eff_transition == "hard_cut" else (0.45 if total_sc > 1 else 0.0)
    visual_style = str(series.get("visual_style") or "cinematic")
    req_eng = (image_engine or "auto").lower()
    ai_cfg = settings.get("ai") or {}
    radar_cfg = settings.get("radar") or {}
    series_seed = int(hashlib.sha256(str(series.get("character_bible") or series_id).encode()).hexdigest()[:7], 16)
    native_audio_used_any = False

    for idx, sc in enumerate(scenes, start=1):
        pct_base = (idx - 1) / max(1, total_sc) * 75.0
        custom_vid_name = sc.get("custom_video_file")
        custom_vid_path = (assets_dir / Path(str(custom_vid_name)).name) if custom_vid_name else None
        has_custom_vid = bool(custom_vid_path and custom_vid_path.exists())

        sc_mp4 = assets_dir / f"sc_{idx}.mp4"
        raw_png = assets_dir / f"sc_{idx}_raw.png"
        meta_path = assets_dir / f"sc_{idx}_meta.json"
        sc_prompt_raw = str(sc.get("image_prompt") or sc.get("narration") or "")
        full_scene_prompt = _build_scene_prompt(sc_prompt_raw, str(series.get("character_bible") or ""), visual_style, idx)
        prompt_hash = hashlib.sha256(f"{req_eng}|{visual_style}|{full_scene_prompt}".encode("utf-8")).hexdigest()[:12]

        cached_meta: dict[str, Any] = {}
        if meta_path.exists():
            try:
                cached_meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except Exception:
                cached_meta = {}

        # Se o motor escolhido for Phai-M1 com preservação de áudio nativo (sem upload manual prévio),
        # gera o vídeo MP4 + áudio sincronizado ANTES do TTS para preservar a voz/SFX nativos da Phai-M1!
        phai_pregen_vid: Path | None = None
        if req_eng == "phai_m1" and use_clip_audio and not has_custom_vid:
            from backend.core.ai_video_motion import PHAI_DEFAULT_BASE_URL, build_phai_m1_prompt, try_phai_m1_video_api

            vid_raw = assets_dir / f"sc_{idx}_vid.mp4"
            can_reuse_phai = (
                not force_regenerate_images
                and vid_raw.exists()
                and cached_meta.get("is_video") is True
                and cached_meta.get("requested_engine") == req_eng
                and cached_meta.get("prompt_hash") == prompt_hash
            )
            if can_reuse_phai:
                phai_pregen_vid = vid_raw
            else:
                scene_seed = (series_seed + int(chapter_number) * 1009 + idx * 97) % 9_999_999
                narr_txt = str(sc.get("narration") or "")
                words_cnt = len([w for w in narr_txt.split() if w.strip()])
                if total_sc == 1:
                    phai_dur = max(5, min(20, int(series.get("target_duration") or max(5, round(words_cnt / 2.1) + 1))))
                else:
                    phai_dur = max(5, min(15, int(round(words_cnt / 2.2) + 1)))
                phai_prompt = build_phai_m1_prompt(
                    scene_prompt=sc_prompt_raw,
                    narration=narr_txt,
                    character_bible=str(series.get("character_bible") or ""),
                    visual_style=visual_style,
                    include_dialogue=bool(narr_txt.strip()),
                    language=str(series.get("language") or "pt"),
                )
                ok_ph, err_ph = try_phai_m1_video_api(
                    prompt=phai_prompt,
                    api_key=str(ai_cfg.get("phai_api_key") or ""),
                    out_mp4=vid_raw,
                    duration_sec=phai_dur,
                    resolution=str(ai_cfg.get("phai_resolution") or "720p"),
                    ratio="9:16",
                    seed=scene_seed,
                    first_frame_path=raw_png if (sc.get("custom_image_imported") and raw_png.exists()) else None,
                    base_url=str(ai_cfg.get("phai_base_url") or PHAI_DEFAULT_BASE_URL),
                    on_status=(lambda st_msg, _pb=pct_base, _i=idx: on_progress(_pb + 25.0 / total_sc, f"Cap. {chapter_number} · Cena {_i}/{total_sc}: {st_msg}")) if on_progress else None,
                )
                if not ok_ph or not vid_raw.exists():
                    raise RuntimeError(err_ph)
                meta_path.write_text(
                    json.dumps({"requested_engine": req_eng, "actual_engine": "phai_m1_audio", "prompt_hash": prompt_hash, "is_video": True}),
                    encoding="utf-8",
                )
                phai_pregen_vid = vid_raw

        native_src_vid = custom_vid_path if has_custom_vid else phai_pregen_vid
        keep_native_audio = bool(use_clip_audio and native_src_vid and native_src_vid.exists() and _probe_has_audio(native_src_vid))

        sc_wav = assets_dir / f"sc_{idx}_voice.wav"
        if keep_native_audio:
            native_audio_used_any = True
            if on_progress:
                lbl_nat = "Phai-M1 (áudio nativo)" if phai_pregen_vid is not None else "clipe Flow/Veo 3"
                on_progress(pct_base + 4.0, f"Cap. {chapter_number} · Cena {idx}/{total_sc}: preservando áudio original ({lbl_nat})...")
            native_dur = max(1.0, _probe_audio_duration(native_src_vid, fallback=5.0))
            if xfade_dur > 0.0 and idx < total_sc and native_dur > (xfade_dur + 1.0):
                scene_dur = round(native_dur - xfade_dur, 3)
                scene_vid_dur = round(native_dur, 3)
            else:
                scene_dur = round(native_dur, 3)
                scene_vid_dur = round(native_dur, 3)
            subprocess.run(
                [
                    ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(native_src_vid),
                    "-vn",
                    "-af", f"aresample=48000,apad,atrim=0:{scene_dur:.3f}",
                    "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
                    str(sc_wav),
                ],
                check=True,
                capture_output=True,
            )
            scene_audios.append(sc_wav)
            scene_audio_durs.append(scene_dur)
            for seg in _build_even_word_segments(str(sc.get("narration") or ""), cum_offset, scene_dur, seg_counter):
                all_segments.append(seg)
                seg_counter += 1
        else:
            if on_progress:
                on_progress(pct_base + 4.0, f"Cap. {chapter_number} · Cena {idx}/{total_sc}: gerando narração Voz IA...")

            # 1. Narração neural + timestamps palavra por palavra
            sc_mp3 = assets_dir / f"sc_{idx}_voice.mp3"
            _, sc_segs = synthesize_narration(
                text=str(sc.get("narration") or ""),
                out_mp3=sc_mp3,
                voice=voice,
                rate=rate,
            )
            aud_dur = max(1.5, _probe_audio_duration(sc_mp3, fallback=3.5))
            scene_dur = round(aud_dur + 0.35, 3)
            scene_vid_dur = round(scene_dur + (xfade_dur if idx < total_sc else 0.0), 3)

            # Pad silencioso curto (0.35s) no fim da fala para respiração natural entre cenas
            subprocess.run(
                [
                    ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(sc_mp3),
                    "-af", f"apad=pad_dur=0.35,atrim=0:{scene_dur:.3f}",
                    "-ar", "48000", "-ac", "2",
                    str(sc_wav),
                ],
                check=True,
                capture_output=True,
            )
            scene_audios.append(sc_wav)
            scene_audio_durs.append(scene_dur)

            for seg in sc_segs:
                shifted_words = [
                    {
                        "word": w["word"],
                        "start": round(float(w["start"]) + cum_offset, 3),
                        "end": round(float(w["end"]) + cum_offset, 3),
                    }
                    for w in (seg.get("words") or [])
                ]
                all_segments.append(
                    {
                        "id": seg_counter,
                        "start": round(float(seg["start"]) + cum_offset, 3),
                        "end": round(float(seg["end"]) + cum_offset, 3),
                        "text": seg["text"],
                        "words": shifted_words,
                    }
                )
                seg_counter += 1

        # 2. Visual 9:16 ÚNICO da cena (com cache inteligente por motor+prompt e proteção anti-duplicata!)
        video_clip_src: Path | None = None
        eng_used = ""

        if custom_vid_path and custom_vid_path.exists():
            if on_progress:
                on_progress(pct_base + 45.0 / total_sc, f"Cap. {chapter_number} · Cena {idx}/{total_sc}: usando clipe Flow/MP4 enviado...")
            video_clip_src = custom_vid_path
            eng_used = "flow_upload"
        elif phai_pregen_vid is not None and phai_pregen_vid.exists():
            video_clip_src = phai_pregen_vid
            eng_used = "phai_m1_audio" if keep_native_audio else "phai_m1"
        elif sc.get("custom_image_imported") and raw_png.exists() and req_eng != "phai_m1_i2v":
            if on_progress:
                on_progress(pct_base + 45.0 / total_sc, f"Cap. {chapter_number} · Cena {idx}/{total_sc}: usando imagem importada (Nano Banana / Flow PRO)...")
            eng_used = "pro_image_upload"
        elif req_eng in ("phai_m1", "veo", "fal_video", "pexels_video", "pixabay_video") or (
            req_eng == "auto" and not ai_cfg.get("fal_api_key") and not ai_cfg.get("hf_api_key") and (radar_cfg.get("pexels_api_key") or radar_cfg.get("pixabay_api_key"))
        ):
            # Motores de VÍDEO REAL EM MOVIMENTO (MP4)
            vid_raw = assets_dir / f"sc_{idx}_vid.mp4"
            can_reuse_vid = (
                not force_regenerate_images
                and vid_raw.exists()
                and cached_meta.get("is_video") is True
                and cached_meta.get("requested_engine") == req_eng
                and cached_meta.get("prompt_hash") == prompt_hash
            )
            if can_reuse_vid:
                video_clip_src = vid_raw
                eng_used = str(cached_meta.get("actual_engine") or req_eng)
            else:
                scene_seed = (series_seed + int(chapter_number) * 1009 + idx * 97) % 9_999_999
                if req_eng == "phai_m1":
                    from backend.core.ai_video_motion import PHAI_DEFAULT_BASE_URL, build_phai_m1_prompt, try_phai_m1_video_api

                    phai_prompt = build_phai_m1_prompt(
                        scene_prompt=sc_prompt_raw,
                        narration=str(sc.get("narration") or ""),
                        character_bible=str(series.get("character_bible") or ""),
                        visual_style=visual_style,
                        include_dialogue=False,
                        language=str(series.get("language") or "pt"),
                    )
                    ok, err = try_phai_m1_video_api(
                        prompt=phai_prompt,
                        api_key=str(ai_cfg.get("phai_api_key") or ""),
                        out_mp4=vid_raw,
                        duration_sec=max(5, min(20, int(round(scene_vid_dur)))),
                        resolution=str(ai_cfg.get("phai_resolution") or "720p"),
                        ratio="9:16",
                        seed=scene_seed,
                        first_frame_path=raw_png if (sc.get("custom_image_imported") and raw_png.exists()) else None,
                        base_url=str(ai_cfg.get("phai_base_url") or PHAI_DEFAULT_BASE_URL),
                        on_status=(lambda st_msg, _pb=pct_base, _i=idx: on_progress(_pb + 25.0 / total_sc, f"Cap. {chapter_number} · Cena {_i}/{total_sc}: {st_msg}")) if on_progress else None,
                    )
                    if ok:
                        video_clip_src = vid_raw
                        eng_used = "phai_m1"
                    else:
                        raise RuntimeError(err)
                elif req_eng == "veo":
                    if on_progress:
                        on_progress(pct_base + 25.0 / total_sc, f"Cap. {chapter_number} · Cena {idx}/{total_sc}: gerando vídeo real no Google Veo 2...")
                    ok, err = _try_google_veo_video(full_scene_prompt, str(ai_cfg.get("gemini_api_key") or ""), vid_raw)
                    if ok:
                        video_clip_src = vid_raw
                        eng_used = "google_veo"
                    else:
                        raise RuntimeError(
                            f"{err}. Sem ativar cobrança no Google Cloud, gere os clipes no seu Google Flow PRO e clique em 'Puxar da Pasta Downloads' ou 'Subir Lote' no capítulo!"
                        )
                elif req_eng == "fal_video":
                    if on_progress:
                        on_progress(pct_base + 25.0 / total_sc, f"Cap. {chapter_number} · Cena {idx}/{total_sc}: gerando vídeo IA na fal.ai (LTX-Video)...")
                    ok, err = _try_fal_video_scene(full_scene_prompt, str(ai_cfg.get("fal_api_key") or ""), scene_seed, vid_raw)
                    if ok:
                        video_clip_src = vid_raw
                        eng_used = "fal_video"
                    else:
                        raise RuntimeError(err)
                elif req_eng == "pexels_video" or (req_eng == "auto" and radar_cfg.get("pexels_api_key")):
                    if on_progress:
                        on_progress(pct_base + 25.0 / total_sc, f"Cap. {chapter_number} · Cena {idx}/{total_sc}: baixando vídeo 9:16 real do Pexels...")
                    ok, err = _try_pexels_video_scene(full_scene_prompt, str(radar_cfg.get("pexels_api_key") or ""), idx, vid_raw, used_ids=used_stock_ids)
                    if ok:
                        video_clip_src = vid_raw
                        eng_used = "pexels_video"
                    elif req_eng == "pexels_video":
                        raise RuntimeError(err)
                elif req_eng == "pixabay_video" or (req_eng == "auto" and radar_cfg.get("pixabay_api_key")):
                    if on_progress:
                        on_progress(pct_base + 25.0 / total_sc, f"Cap. {chapter_number} · Cena {idx}/{total_sc}: baixando vídeo real do Pixabay...")
                    ok, err = _try_pixabay_video_scene(full_scene_prompt, str(radar_cfg.get("pixabay_api_key") or ""), idx, vid_raw, used_ids=used_stock_ids)
                    if ok:
                        video_clip_src = vid_raw
                        eng_used = "pixabay_video"
                    elif req_eng == "pixabay_video":
                        raise RuntimeError(err)

                if video_clip_src is not None:
                    meta_path.write_text(
                        json.dumps({"requested_engine": req_eng, "actual_engine": eng_used, "prompt_hash": prompt_hash, "is_video": True}),
                        encoding="utf-8",
                    )

        if video_clip_src is not None:
            _fit_uploaded_video_scene(
                video_clip_src,
                scene_vid_dur,
                sc_mp4,
                ffmpeg,
                visual_style=visual_style,
                loop_to_fit=not keep_native_audio,
            )
            # Gera thumbnail PNG da cena de vídeo para o preview na interface
            subprocess.run(
                [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", "0.4", "-i", str(sc_mp4), "-frames:v", "1", str(raw_png)],
                capture_output=True,
            )
            if keep_native_audio and eng_used == "flow_upload":
                eng_used = "flow_lipsync"
            used_engines.add(eng_used)
            sc["visual_engine"] = eng_used
            sc["has_preview"] = raw_png.exists()
        else:
            # Motores de IMAGEM IA / Cascata Wan 2.2-LTX + Phai-M1 Image-to-Video + Motor 3D Parallax Local
            img_eng_for_frame = "auto" if req_eng in ("wan_free_cascade", "colab_gpu", "parallax_3d", "phai_m1_i2v") else req_eng
            can_reuse_img = (
                ((eng_used == "pro_image_upload" or sc.get("custom_image_imported")) and raw_png.exists())
                or (
                    not force_regenerate_images
                    and raw_png.exists()
                    and cached_meta.get("is_video") is not True
                    and cached_meta.get("requested_engine") == req_eng
                    and cached_meta.get("prompt_hash") == prompt_hash
                    and (cached_meta.get("actual_engine") != "cinematic_card" or req_eng == "cinematic_card")
                    and (cached_meta.get("md5") or "") not in seen_md5s
                )
            )
            if can_reuse_img:
                eng_used = eng_used or str(cached_meta.get("actual_engine") or "cache")
            else:
                if on_progress:
                    on_progress(pct_base + 22.0 / total_sc, f"Cap. {chapter_number} · Cena {idx}/{total_sc}: gerando quadro-chave 9:16 ({img_eng_for_frame})...")

                def _on_rate_wait(wait_s: int, provider_lbl: str, _pb=pct_base, _idx=idx) -> None:
                    if on_progress:
                        on_progress(
                            _pb + 28.0 / total_sc,
                            f"Cap. {chapter_number} · Cena {_idx}/{total_sc}: {provider_lbl} pediu {wait_s}s (plano grátis) — aguardando para gerar cena única...",
                        )

                _, eng_used = _generate_scene_visual(
                    prompt=sc_prompt_raw,
                    character_bible=str(series.get("character_bible") or ""),
                    visual_style=visual_style,
                    image_engine=img_eng_for_frame,
                    out_png=raw_png,
                    chapter_title=str(chapter.get("title") or f"Parte {chapter_number}"),
                    scene_num=idx,
                    chapter_num=chapter_number,
                    settings=settings,
                    series_seed=series_seed,
                    ref_image_png=first_scene_ref_png,
                    used_stock_ids=used_stock_ids,
                    skip_providers=skip_providers,
                    warnings_out=engine_warnings,
                    on_wait=_on_rate_wait,
                )

                # Proteção anti-duplicata: garante que 2 cenas NUNCA tenham a mesma imagem!
                img_md5 = hashlib.md5(raw_png.read_bytes()).hexdigest() if raw_png.exists() else ""
                if img_md5 and img_md5 in seen_md5s and eng_used != "cinematic_card":
                    _, eng_used = _generate_scene_visual(
                        prompt=f"{sc_prompt_raw}, completely different camera angle, wide shot, action moment {idx}",
                        character_bible=str(series.get("character_bible") or ""),
                        visual_style=visual_style,
                        image_engine=img_eng_for_frame,
                        out_png=raw_png,
                        chapter_title=str(chapter.get("title") or f"Parte {chapter_number}"),
                        scene_num=idx + 17,
                        chapter_num=chapter_number,
                        settings=settings,
                        series_seed=series_seed + 4242,
                        ref_image_png=first_scene_ref_png,
                        used_stock_ids=used_stock_ids,
                        skip_providers=skip_providers,
                        warnings_out=engine_warnings,
                        on_wait=_on_rate_wait,
                    )
                    img_md5 = hashlib.md5(raw_png.read_bytes()).hexdigest() if raw_png.exists() else ""

                meta_path.write_text(
                    json.dumps(
                        {
                            "requested_engine": req_eng,
                            "actual_engine": eng_used,
                            "prompt_hash": prompt_hash,
                            "md5": img_md5,
                            "is_video": False,
                        }
                    ),
                    encoding="utf-8",
                )

            cur_md5 = hashlib.md5(raw_png.read_bytes()).hexdigest() if raw_png.exists() else ""
            if cur_md5:
                seen_md5s.add(cur_md5)
            if idx == 1 and raw_png.exists() and eng_used not in ("cinematic_card",):
                first_scene_ref_png = raw_png

            # Phai-M1 Image-to-Video (usa o quadro-chave gerado ou foto importada como first_frame)
            cloud_video_done = False
            if req_eng == "phai_m1_i2v" and raw_png.exists():
                from backend.core.ai_video_motion import PHAI_DEFAULT_BASE_URL, build_phai_m1_prompt, try_phai_m1_video_api

                vid_raw = assets_dir / f"sc_{idx}_phai_i2v.mp4"
                scene_seed = (series_seed + int(chapter_number) * 1009 + idx * 97) % 9_999_999
                phai_prompt = build_phai_m1_prompt(
                    scene_prompt=sc_prompt_raw,
                    narration=str(sc.get("narration") or ""),
                    character_bible=str(series.get("character_bible") or ""),
                    visual_style=visual_style,
                    include_dialogue=False,
                    language=str(series.get("language") or "pt"),
                )
                ok_ph, err_ph = try_phai_m1_video_api(
                    prompt=phai_prompt,
                    api_key=str(ai_cfg.get("phai_api_key") or ""),
                    out_mp4=vid_raw,
                    duration_sec=max(5, min(20, int(round(scene_vid_dur)))),
                    resolution=str(ai_cfg.get("phai_resolution") or "720p"),
                    ratio="9:16",
                    seed=scene_seed,
                    first_frame_path=raw_png,
                    base_url=str(ai_cfg.get("phai_base_url") or PHAI_DEFAULT_BASE_URL),
                    on_status=(lambda st_msg, _pb=pct_base, _i=idx: on_progress(_pb + 42.0 / total_sc, f"Cap. {chapter_number} · Cena {_i}/{total_sc}: {st_msg}")) if on_progress else None,
                )
                if ok_ph and vid_raw.exists():
                    _fit_uploaded_video_scene(vid_raw, scene_vid_dur, sc_mp4, ffmpeg, visual_style=visual_style)
                    eng_used = "phai_m1_i2v"
                    cloud_video_done = True
                else:
                    raise RuntimeError(err_ph)

            # Cascata Gratuita de Vídeo Real IA (Colab GPU -> Phai-M1 -> Hugging Face ZeroGPU Wan 2.2 / LTX-Video)
            if not cloud_video_done and req_eng in ("wan_free_cascade", "colab_gpu") and "cloud_video" not in skip_providers and raw_png.exists():
                from backend.core.ai_video_motion import try_free_cloud_video_cascade

                vid_raw = assets_dir / f"sc_{idx}_cloud_vid.mp4"
                scene_seed = (series_seed + int(chapter_number) * 1009 + idx * 97) % 9_999_999
                if on_progress:
                    on_progress(
                        pct_base + 42.0 / total_sc,
                        f"Cap. {chapter_number} · Cena {idx}/{total_sc}: animando vídeo real IA (Wan 2.2 / LTX Grátis)...",
                    )
                ok_cv, actual_cv, err_cv = try_free_cloud_video_cascade(
                    prompt=full_scene_prompt,
                    image_path=raw_png,
                    ai_cfg=ai_cfg,
                    out_mp4=vid_raw,
                    duration_sec=min(5.0, scene_vid_dur),
                    seed=scene_seed,
                    colab_only=(req_eng == "colab_gpu"),
                )
                if ok_cv and vid_raw.exists():
                    _fit_uploaded_video_scene(vid_raw, scene_vid_dur, sc_mp4, ffmpeg, visual_style=visual_style)
                    eng_used = actual_cv
                    cloud_video_done = True
                else:
                    skip_providers.add("cloud_video")
                    warn_msg = (
                        f"Vídeo Real Nuvem indisponível ({err_cv[:120]}) — usando Motor 3D Parallax + Atmosfera local (ilimitado)!"
                    )
                    if warn_msg not in engine_warnings:
                        engine_warnings.append(warn_msg)

            if not cloud_video_done:
                # 3. Motor Local 3D Depth Parallax + Atmosfera Cinematográfica por Gênero (ilimitado e rápido!)
                from backend.core.ai_video_motion import render_3d_parallax_clip

                badge_png: Path | None = None
                if show_chapter_badge:
                    badge_lbl = f"PARTE {chapter_number}" if series.get("language", "pt") != "en" else f"PART {chapter_number}"
                    badge_png = _render_transparent_chapter_badge(badge_lbl, assets_dir / f"ch_{chapter_number}_badge.png")

                if on_progress:
                    on_progress(
                        pct_base + 55.0 / total_sc,
                        f"Cap. {chapter_number} · Cena {idx}/{total_sc}: renderizando câmera 3D Parallax + atmosfera ({sc.get('motion') or 'zoom_in'})...",
                    )
                try:
                    render_3d_parallax_clip(
                        image_png=raw_png,
                        duration_sec=scene_vid_dur,
                        motion=str(sc.get("motion") or "zoom_in"),
                        out_mp4=sc_mp4,
                        ffmpeg=ffmpeg,
                        visual_style=visual_style,
                        genre=str(series.get("genre") or "novela"),
                        seed=(series_seed + int(chapter_number) * 101 + idx * 31),
                        badge_overlay_png=badge_png,
                    )
                    if not eng_used.endswith("+3d"):
                        eng_used = f"{eng_used}+3d"
                except Exception:
                    frame_for_vid = raw_png
                    if show_chapter_badge:
                        badged = assets_dir / f"sc_{idx}_badged.png"
                        badge_lbl = f"PARTE {chapter_number}" if series.get("language", "pt") != "en" else f"PART {chapter_number}"
                        frame_for_vid = _overlay_chapter_badge(raw_png, badge_lbl, badged)
                    _animate_scene_ken_burns(
                        image_png=frame_for_vid,
                        duration_sec=scene_vid_dur,
                        motion=str(sc.get("motion") or "zoom_in"),
                        out_mp4=sc_mp4,
                        ffmpeg=ffmpeg,
                        visual_style=visual_style,
                    )

            used_engines.add(eng_used)
            sc["visual_engine"] = eng_used
            sc["has_preview"] = raw_png.exists()
        scene_videos.append(sc_mp4)
        cum_offset += scene_dur

    # 4. Une todas as cenas (cortes secos estilo Vlog/Veo 3 OU xfade suave) + áudio sincronizado -> base.mp4
    if on_progress:
        on_progress(
            80.0,
            f"Cap. {chapter_number}: unindo {total_sc} cenas ({'cortes secos' if eff_transition == 'hard_cut' else 'transições suaves'}), trilha e legendas...",
        )

    a_list = assets_dir / "a_concat.txt"
    a_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in scene_audios), encoding="utf-8")

    concat_v = assets_dir / "concat_v.mp4"
    concat_a = assets_dir / "concat_a.wav"
    if eff_transition == "hard_cut" or xfade_dur <= 0.0:
        _join_scenes_hard_cut(scene_videos, concat_v, ffmpeg)
    else:
        _join_scenes_with_xfade(scene_videos, scene_audio_durs, xfade_dur, concat_v, ffmpeg)
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(a_list), "-c:a", "pcm_s16le", str(concat_a)],
        check=True,
        capture_output=True,
    )

    # Mixa música de fundo (automática por nicho ou MP3 escolhido) + narração -> base.mp4
    base_video = review_dir / "base.mp4"
    bg_path: Path | None = None
    if bg_music_filename == "__auto_theme__":
        from backend.core.synth_music import generate_theme_music

        auto_wav = assets_dir / "auto_theme_bgm.wav"
        bg_path = generate_theme_music(
            genre=str(series.get("genre") or "novela"),
            duration_sec=cum_offset,
            out_wav=auto_wav,
        )
    elif bg_music_filename and str(bg_music_filename).strip():
        cand = (AUDIO_TRACKS_DIR / Path(str(bg_music_filename)).name).resolve()
        if cand.exists() and cand.is_file():
            bg_path = cand

    if bg_path is not None:
        m_vol = max(0.05, min(1.0, float(bg_music_volume or 0.22)))
        if native_audio_used_any:
            m_vol = min(m_vol, 0.16)
        narr_gain = 1.05 if native_audio_used_any else 1.15
        fade_out_st = max(0.2, cum_offset - 1.2)
        mix_cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(concat_v),
            "-i", str(concat_a),
            "-stream_loop", "-1", "-i", str(bg_path),
            "-filter_complex",
            f"[1:a]volume={narr_gain:.2f}[v_narr];[2:a]atrim=0:{cum_offset:.3f},volume={m_vol:.2f},afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_st:.2f}:d=1.1[v_bgm];[v_narr][v_bgm]amix=inputs=2:duration=first:normalize=0[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-map_metadata", "-1", "-map_chapters", "-1",
            str(base_video),
        ]
    else:
        mix_cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(concat_v),
            "-i", str(concat_a),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-map_metadata", "-1", "-map_chapters", "-1",
            str(base_video),
        ]
    subprocess.run(mix_cmd, check=True, capture_output=True)

    # 5. Render final (queima legendas sincronizadas se ativo + strip de metadados + thumbnail)
    studio_cfg = dict(settings.get("studio") or {})
    studio_cfg["subtitle_enabled"] = bool(burn_subtitles)
    studio_cfg["subtitle_position"] = studio_cfg.get("subtitle_position") or "center"

    out_video = CLIPS_DIR / f"{clip_id}.mp4"
    thumb_path = CLIPS_DIR / f"{clip_id}.jpg"
    encoder_used = "copy"

    if burn_subtitles and all_segments:
        ass_path = review_dir / "subtitles.ass"
        ass_text = generate_ass(
            all_segments,
            style=str(studio_cfg.get("subtitle_style", "highlight")),
            font_size=int(studio_cfg.get("subtitle_font_size", 18)),
            primary_hex=str(studio_cfg.get("subtitle_color", "#FFFFFF")),
            highlight_hex=str(studio_cfg.get("highlight_color", "#FACC15")),
            position=str(studio_cfg.get("subtitle_position", "center")),
        )
        ass_path.write_text(ass_text, encoding="utf-8")
        escaped = _escape_ffmpeg_path(ass_path)

        def build_cmd(codec_args: list[str]) -> list[str]:
            return [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(base_video),
                "-vf", f"ass='{escaped}'",
                *codec_args,
                "-pix_fmt", "yuv420p",
                "-c:a", "copy",
                "-map_metadata", "-1", "-map_chapters", "-1",
                "-movflags", "+faststart",
                str(out_video),
            ]

        enc, proc = render_with_fallback(
            build_cmd=build_cmd,
            run_cmd=lambda c: subprocess.run(c, capture_output=True, text=True, encoding="utf-8", errors="replace"),
        )
        if not enc or not out_video.exists():
            raise RuntimeError(f"Falha ao queimar legendas do capítulo: {proc.stderr if proc else ''}")
        encoder_used = enc
    else:
        strip_video_metadata(base_video, out_video)

    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "0.6", "-i", str(out_video),
            "-frames:v", "1", "-q:v", "3",
            str(thumb_path),
        ],
        capture_output=True,
    )

    is_single_video = len(chapters) == 1 and (
        series.get("script_format") == "single_shot" or len(scenes) == 1
    )
    clip_title = (
        str(chapter.get("title") or series.get("series_title") or "Vídeo IA").strip()
        if is_single_video
        else f"{series.get('series_title', 'Série IA')} — {chapter.get('title', f'Parte {chapter_number}')}"
    )
    clip_record: dict[str, Any] = {
        "id": clip_id,
        "title": clip_title,
        "hook": chapter.get("hook", ""),
        "reason": (
            f"Vídeo Único IA ({_genre_info(series.get('genre', 'novela'))['label']}) · Visual: {', '.join(sorted(used_engines))}"
            if is_single_video
            else f"Série IA ({_genre_info(series.get('genre', 'novela'))['label']}) · Capítulo {chapter_number} · Visual: {', '.join(sorted(used_engines))}"
        ),
        "key_quote": chapter.get("cliffhanger", ""),
        "score": 96,
        "mode": "ai_series",
        "series_id": series_id,
        "chapter_number": chapter_number,
        "used_engines": sorted(used_engines),
        "engine_warnings": engine_warnings,
        "start": 0.0,
        "end": round(cum_offset, 2),
        "duration": round(cum_offset, 2),
        "orig_duration": round(cum_offset, 2),
        "encoder": encoder_used,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "video_file": out_video.name,
        "thumb_file": thumb_path.name if thumb_path.exists() else None,
        "has_review_base": True,
        "segments": all_segments,
        "studio": studio_cfg,
        "brand": {"enabled": False},
        "page_template": None,
        "publish_kit": {
            "titles": [
                str(chapter.get("title") or f"Parte {chapter_number}"),
                f"{series.get('series_title', '')} — Parte {chapter_number}",
            ],
            "caption": str(chapter.get("caption") or chapter.get("title") or ""),
            "hashtags": [f"#parte{chapter_number}", "#historia", "#novela", "#viral"],
        },
        "viral_caption": None,
    }
    (CLIPS_DIR / f"{clip_id}.json").write_text(json.dumps(clip_record, ensure_ascii=False, indent=2), encoding="utf-8")

    # Salva vínculo do clipe renderizado dentro do projeto da série
    chapter["rendered_clip_id"] = clip_id
    chapter["rendered_at"] = datetime.now(timezone.utc).isoformat()
    chapter["used_engines"] = sorted(used_engines)
    chapter["engine_warnings"] = engine_warnings
    save_series_project(series)

    if on_progress:
        on_progress(100.0, f"Capítulo {chapter_number} pronto e salvo na Biblioteca!")
    return clip_record


# ---------------------------------------------------------------------------
# Gerenciador Assíncrono de Renderização em Série (com barra de progresso real)
# ---------------------------------------------------------------------------

class SeriesRenderManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._state: dict[str, Any] = {
            "running": False,
            "series_id": None,
            "percent": 0,
            "message": "Pronto para criar sua série com IA.",
            "current_chapter": None,
            "total_chapters": 0,
            "rendered_clip_ids": [],
            "used_engines": [],
            "warnings": [],
            "error": None,
        }

    def status(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._state)

    def _update(self, **kwargs: Any) -> None:
        with self._lock:
            self._state.update(kwargs)

    def start_render(
        self,
        series_id: str,
        chapter_numbers: list[int],
        voice: str = "pt-BR-AntonioNeural",
        rate: str = "+5%",
        image_engine: str = "auto",
        bg_music_filename: str | None = None,
        bg_music_volume: float = 0.22,
        burn_subtitles: bool = True,
        show_chapter_badge: bool = True,
        force_regenerate_images: bool = False,
        use_clip_audio: bool = False,
        transition_mode: str = "xfade",
    ) -> dict[str, Any]:
        with self._lock:
            if self._state["running"]:
                raise RuntimeError("Já existe uma renderização de série IA em andamento.")
            self._state = {
                "running": True,
                "series_id": series_id,
                "percent": 2,
                "message": f"Iniciando renderização de {len(chapter_numbers)} capítulo(s)...",
                "current_chapter": chapter_numbers[0] if chapter_numbers else None,
                "total_chapters": len(chapter_numbers),
                "rendered_clip_ids": [],
                "used_engines": [],
                "warnings": [],
                "error": None,
            }

        def worker() -> None:
            rendered_ids: list[str] = []
            all_engines: set[str] = set()
            all_warnings: list[str] = []
            try:
                total = max(1, len(chapter_numbers))
                for idx, ch_num in enumerate(chapter_numbers):
                    series_obj = load_series_project(series_id)

                    def on_ch_prog(ch_pct: float, msg: str, _i: int = idx, _t: int = total) -> None:
                        overall = int(min(99, ((_i + (ch_pct / 100.0)) / _t) * 100))
                        self._update(percent=max(2, overall), message=msg, current_chapter=ch_num)

                    rec = render_series_chapter(
                        series=series_obj,
                        chapter_number=ch_num,
                        voice=voice,
                        rate=rate,
                        image_engine=image_engine,
                        bg_music_filename=bg_music_filename,
                        bg_music_volume=bg_music_volume,
                        burn_subtitles=burn_subtitles,
                        show_chapter_badge=show_chapter_badge,
                        force_regenerate_images=force_regenerate_images,
                        use_clip_audio=use_clip_audio,
                        transition_mode=transition_mode,
                        on_progress=on_ch_prog,
                    )
                    rendered_ids.append(rec["id"])
                    all_engines.update(rec.get("used_engines") or [])
                    for w in rec.get("engine_warnings") or []:
                        if w not in all_warnings:
                            all_warnings.append(w)
                    self._update(
                        rendered_clip_ids=list(rendered_ids),
                        used_engines=sorted(all_engines),
                        warnings=list(all_warnings),
                    )

                eng_str = ", ".join(sorted(all_engines)) if all_engines else image_engine
                self._update(
                    running=False,
                    percent=100,
                    used_engines=sorted(all_engines),
                    warnings=list(all_warnings),
                    message=f"Concluído! {len(rendered_ids)} capítulo(s) salvo(s) na Biblioteca (Motor visual: {eng_str}).",
                )
            except Exception as exc:
                self._update(
                    running=False,
                    error=str(exc),
                    message=f"Erro ao renderizar série: {exc}",
                )

        threading.Thread(target=worker, daemon=True, name="ClipForgeAISeriesRender").start()
        return self.status()


series_render_manager = SeriesRenderManager()
