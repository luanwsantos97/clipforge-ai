# ClipForge AI Studio v2.0

**Estúdio local-first 100% gratuito e privado** para criar, adaptar, legendar, editar e publicar/agendar vídeos verticais `9:16` e cards editoriais `4:5` no **Instagram Reels, Facebook Page, TikTok e YouTube Shorts** — rodando diretamente no seu computador com GPU (NVIDIA / AMD / Intel) ou CPU.

---

## Instalação Rápida em 1 Clique (Windows 10 / 11)

Não precisa saber programação! Basta baixar o instalador oficial na aba [**Releases**](https://github.com/luanwsantos97/clipforge-ai/releases/latest):

1. Baixe **`ClipForge_Instalador.exe`**.
2. Dê dois cliques no executável e aperte **Enter** para confirmar a pasta de instalação (`%USERPROFILE%\ClipForge-AI`).
3. O instalador baixa e configura automaticamente:
   - **Python 3.12** (ambiente virtual isolado `.venv312`)
   - **FFmpeg** (renderização, recorte inteligente e legendas)
   - **Interface Web pré-compilada** + todas as dependências (`FastAPI`, `Whisper`, `yt-dlp`, `Voz IA`, `Pillow`, `NumPy`)
   - **Atalho `ClipForge AI`** na sua Área de Trabalho!
4. Ao terminar, o navegador abre automaticamente em **`http://127.0.0.1:8000`**.

---

## O que o ClipForge AI Studio faz

### 4 Fábricas de Conteúdo Integradas
1. **Cortes de Vídeos Longos** — Cole um link (YouTube/Twitch/etc.) ou envie um MP4 longo. A IA transcreve com Whisper, encontra os trechos com maior potencial viral, recorta em `9:16` e sincroniza legendas dinâmicas palavra por palavra.
2. **Radar Viral & Vídeos Prontos** — Descubra vídeos virais por nicho (incluindo **Viagens & Paisagens Paradisíacas**, Receitas, Memes, Nostalgia, Curiosidades e **Modo Seguro Sem Copyright**), remova bordas/@antigos automaticamente, aplique o **Card 9:16 Ampliado (☀️ Fundo Branco / 🌙 Fundo Preto)** com vídeo de ponta a ponta (`1080px`) e gere **textos apelativos automáticos com IA** para engajamento.
3. **Novelas & Séries com IA** — Crie mini-novelas e séries em capítulos (`Parte 1, 2, 3...`) 100% originais com **Voz IA neural grátis**, trilha musical procedural livre de copyright, animações Ken Burns + `xfade`, captura automática do ChatGPT / Gemini PRO / Google Flow e um **Gerador Aleatório Retrô & Vintage (Anos 50 a 2000)** cobrindo costumes, tecnologias, aparelhos, hábitos, roupas, músicas, carros e comidas.
4. **Posts de Imagem (Mundo & Brasil)** — Atlas completo com **195 países + todos os 27 estados do Brasil** (Brasil sempre em PT-BR), pesquisa real com fontes na Wikipédia, prompts duplos (PT-BR e EN), captura automática do ChatGPT/Gemini PRO e cards `4:5` prontos para publicar/agendar.

### Pós-Produção, Marca & Publicação Multi-Rede
- **Biblioteca & Estúdio Visual**: organize por categoria, filtre *Não Publicados*, selecione em massa para agendar ou apagar, edite cor/texto do card, corte trechos, aplique filtros, narração Voz IA e **leia o áudio/gere legendas com Whisper até depois de baixar o vídeo**!
- **Capa Padrão Travável do Instagram Reels**: suba foto ou gere com IA uma capa `1080×1920`, trave com `🔒` para sair sempre igual em todos os Reels da página (enviada via `cover_url` oficial da Meta com fallback automático).
- **Música Opcional por Vídeo**: na hora de publicar, marque apenas nos vídeos desejados para embutir MP3 próprio ou trilha livre do nicho + nome da faixa (`audio_name`) no Instagram.
- **Agendamento na Nuvem Meta + Remoção Automática de Metadados**: vídeos e fotos saem sem metadados EXIF, agendamentos do Facebook Page rodam 100% na nuvem da Meta (pode fechar o PC) e mudam automaticamente para `Publicado` ao vencer o horário.
- **100% Local & Privado**: todas as suas chaves de API, tokens Meta, roteiros e vídeos ficam salvos apenas na pasta `data/` da sua máquina (nunca enviados a terceiros).

---

## Instalação Manual (Desenvolvedores)

```powershell
git clone https://github.com/luanwsantos97/clipforge-ai.git
cd clipforge-ai

# 1. Backend Python 3.12
py -3.12 -m venv .venv312
.\.venv312\Scripts\pip install -r requirements.txt

# 2. Frontend React + Vite
cd frontend
npm install
npm run build
cd ..

# 3. Iniciar localmente (http://127.0.0.1:8000)
.\Iniciar_ClipForge.bat
```

### Rodar Testes Automatizados
```powershell
.\.venv312\Scripts\python.exe -m pytest tests/ -k "not generate_page_logo" -v
```

---

## Segurança & Privacidade
- A pasta `data/` (incluindo `data/settings.json` com chaves de IA e tokens sociais) é ignorada pelo `.gitignore` e **nunca** vai para o repositório.
- O código-fonte do instalador Windows é 100% aberto e auditável em [`installer/ClipForgeInstaller.cs`](installer/ClipForgeInstaller.cs).
