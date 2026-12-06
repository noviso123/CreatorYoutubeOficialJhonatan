# Animação 2D — Análise quadro a quadro dos 5 Shorts de referência e desenho do motor

**Data:** 2026-12-06 · **Analista:** subagente de animação 2D · **Fase:** FASE 1 — réplica
máxima do formato (ver §10: diferenciais são FASE 2 e NÃO entram neste motor).
**Regras respeitadas:** só ferramentas gratuitas e locais; nenhuma IA/API para decisão
ou conteúdo; nada publicado; nenhum push; `credentials/` não tocado.

**Documentos que este desenho incorpora:** `docs/padroes-virais.md` (32 vídeos medidos,
padrões por nicho, regras 1–20) e `docs/avaliacao-shorts-2026-12-06.md` (os 5 Shorts
reprovados: card estático + Ken Burns, `faltou_material: true` nos 5, avatar com a boca
deformada pelo warp, gancho cortado no meio da frase). O motor aqui desenhado existe
para corrigir exatamente esses defeitos — e o §8 (checklist) é o instrumento que mede
se corrigiu.

> **Aviso de escopo honesto, antes de tudo:** os 5 vídeos de referência NÃO são 5
> formatos diferentes — são o MESMO formato (Short animado tutorial, "5 dicas", com
> personagem chibi central) em 5 canais diferentes. Um deles (`k4ruw673JhE`, Plupinho)
> nem é 2D: é **3D voxel estilo Minecraft**. E nenhum dos 5 é dos 5 nichos do projeto
> (mistério, vlog, glitch, constelação, mininovela). A réplica da Fase 1 é, portanto,
> a réplica **do formato** (estrutura, ritmo, legenda, transições, personagem central
> animado, loop), com a pele adaptada por nicho (§7). Copiar os personagens e as
> histórias deles está fora — os personagens aqui são próprios, desenhados do zero.

---

## 1. Método e cobertura — 100% dos frames, nada amostrado

**Arquivos de trabalho (fora do repositório):** `~/workspace/animacao2d_ref/`

| Vídeo | Título (canal) | Duração | Frames (30 fps) | Resolução | Codec | Views / likes |
|---|---|---|---|---|---|---|
| `OcQHzfuk4rg` | 5 dicas pra viralizar seus vídeos (VICTU) | 69,10 s | **2.073** | 360×640 | AV1 | 3.449 / 236 (6,8%) |
| `mC_ZUSO7-ok` | Como Viralizar no Shorts: 3 Erros [LOOP] (Curioso animado 3D) | 33,00 s | **990** | 360×640 | AV1 | 1.476 / 30 (2,0%) |
| `k4ruw673JhE` | Como viralizar no YouTube Shorts — 5 dicas (Aprendendo com o Plupinho) | 59,43 s | **1.783** | 360×640 | AV1 | 1.275 / 41 (3,2%) |
| `gZ5yyTHOqIs` | 5 dicas pra viralizar seus vídeos (a 4ª quase ninguém sabe) (aMaria) | 75,90 s | **2.277** | 360×640 | AV1 | 1.453 / 64 (4,4%) |
| `8t2M62uGIAM` | O YouTube DOBROU a regra para monetizar em 2027 (Stories with Théo) | 106,13 s | **3.184** | 360×640 | AV1 | 1.449 / 20 (1,4%) |
| **Total** | | **343,56 s** | **10.307** | | | |

**O que foi feito, passo a passo (reprodutível):**

1. **Download:** `yt-dlp -f "bv*[height<=720]+ba/b[height<=720]"` — 5/5 baixados, nenhum
   falhou. Venv novo `~/workspace/.venv-anim2d` (nunca o `.venv-bateria`).
2. **Extração integral:** `ffmpeg -i <id>.mp4 -q:v 4 <id>/frames/f%06d.jpg` — **todos os
   frames em fps cheio (30 fps)**, 10.307 JPGs, ~304 MB em `~/workspace/animacao2d_ref/`.
   Áudio extraído para WAV 16 kHz mono por vídeo (`<id>/audio/audio.wav`).
3. **Métricas por frame (script `analyze_full.py`, OpenCV, 100% dos frames):** diferença
   média absoluta vs. frame anterior (escala 0–255, em 180×320), brilho médio, saturação
   média, % de pixels alterados (>25), fluxo óptico de Farneback (a cada 3 frames),
   detecção de corte (diff > 25), trechos parados (diff < 2,0 por ≥ 2 s), duração de
   cada plano, perfil de movimento por segundo. Resultados em `<id>/metrics.json`.
4. **Áudio por janela de 100 ms:** envelope RMS, dBFS (média, p10, p90, máx.), fração de
   silêncio (< −50 dBFS), zero-crossing. Nada de "ouvi e achei": os números estão no JSON.
5. **Legendas:** legendas automáticas do YouTube baixadas (`--write-auto-subs`, pt) —
   63/25/53/61/91 cues — usadas SÓ para medir cobertura e palavras/minuto. **Atenção:**
   a legenda automática NÃO é a legenda queimada do vídeo (a automática acumula
   ~10 palavras/cue; a queimada mostra 2–3 palavras por vez). A legenda queimada foi
   medida visualmente nos frames.
6. **Inspeção visual:** contact sheets de **1 fps** (10 sheets, todos os segundos
   cobertos) + 5 tiras de diagnóstico em fps cheio: boca/piscar (`OcQ`, 1–4 s, 10 fps),
   transição wipe (`8t2M`, 6,7–7,7 s, **frame a frame**), multidão/câmera (`k4ru`,
   9–14 s), contador animado (`mC`, 0–4 s), gesto de apontar (`OcQ`, 4–7 s).
   Arquivos: `<id>/sheet_N.jpg`, `diag_*.jpg`.

**Limites do método (declarados):** os vídeos baixados são 360×640 (o YouTube só serviu
essa faixa sem JS runtime no yt-dlp); medidas de tamanho de fonte são, por isso,
**estimativas proporcionais** (% da altura do quadro), não pixels de 1080p. A detecção
de corte por diff superconta transições: rajadas de frames com diff alto e 0,03 s de
duração são o EFEITO de transição (wipe/flash), não cortes — por isso a tabela do §2
traz os dois números (cortes brutos do detector × segmentos visuais reais).

---

## 2. Análise por vídeo (números medidos em 100% dos frames)

### 2.1 `OcQHzfuk4rg` — VICTU, "5 dicas pra viralizar" (69,1 s · 2.073 frames)

**Estrutura (segmentos visuais reais, medidos):** gancho 0–3,7 s (card "1 MI DE
VISUALIZAÇÕES" + personagem) → dica 1 (3,7–9,8 s, cronômetro 2 s) → rua/loja
(9,8–15,0 s, "oi, meu nome é…" / bolo "CONFUSÃO!") → cozinha xadrez (15,0–20,6 s,
"PLOFT!") → dica 2 (20,6–26,6 s, celular) → dica 3 (26,6–32,0 s, "LEGENDA!") →
rua/loja (32,0–38,9 s, "TEM LEGENDA / NÃO ENTENDE") → close triste (38,9–46,2 s,
"A DICA / NINGUÉM USA") → dica 4 loop (46,2–53,7 s, seta circular "FINAL EMENDAR")
→ dica 5 gráfico de retenção (53,7–60,7 s) → CTA comentários (60,7–65,7 s) →
**loop: volta ao card "1 MI" (65,7–69,1 s, idêntico ao frame 0)**.

**Estilo:** 2D flat vetorial, personagem **chibi** (cabeça enorme, ~35% da altura do
corpo, olhos grandes com brilho, cabelo castanho espetado, moletom amarelo, calça azul,
tênis vermelho). Traço preto grosso, cores chapadas, sem gradiente no personagem.
Fundo: amarelo radial sunburst (raios) nas dicas; cenários planos (rua com lojas
"SORVETE / PASTEL", cozinha com piso xadrez vermelho-branco, ônibus) nas cenas.

**Rig / movimento (verificado frame a frame, tira 1–4 s a 10 fps):**
- Personagem **não anda** — fica centrado, ~55% da altura do quadro, sobre uma elipse
  de chão (sombra de contato).
- **Braços gesticulam:** apontar (braço estendido, 3,2 s), braços para cima (celebração,
  1,0 s), segurar celular (20–26 s), mão na cabeça (pensar). Braço = segmento rotacionado
  no ombro; 2 poses de braço por gesto, interpoladas em ~0,3 s.
- **Cabeça:** balanço (bob) contínuo de ±3–4 px sincronizado à fala + inclinação
  (tilt) de ±8° nas ênfases. Nunca sai do lugar.
- **Boca:** 2 estados — aberta em "o" pequeno (fala) e sorriso fechado. **Não é
  lip-sync por fonema:** a boca abre/fecha no ritmo do envelope da fala (ver §5.6).
  Confirmado na tira: boca aberta em 1,0–1,5 s, fechada em 1,6 s, aberta de novo em 1,8 s.
- **Olhos:** piscam — olhos fechados visíveis em ~2,0–2,2 s (1 piscar a cada ~2–3 s).
  Expressão muda por bloco: surpreso (olhos arregalados + boca "o", gancho), triste
  (olhos caídos + boca reta, 38,9–46,2 s), feliz (olhos fechados em arco + sorriso,
  23–24 s "MAS QUASE").
- **Entrada/saída de cena:** personagem entra com **pop + squash** (escala 0,8→1,05
  com overshoot, ~0,25 s) e sai por wipe/corte; nunca caminha para fora do quadro.
- **Objetos animados:** cronômetro (ponteiro gira 2 s), gráfico de retenção (linha
  vermelha DESENHA na tela, 53,7–60,7 s), seta de loop (gira), "MENTIRA" (selo que
  cai de cima com bounce).

**Cortes e ritmo (medido):** 27 cortes detectados (23,4/min brutos) — mas 3 são
rajadas de transição; **segmentos reais: 28, plano médio 2,47 s, plano máx. 6,17 s,
plano mín. real ~0,6 s**. Nenhum trecho parado ≥ 2 s (diff < 2,0): **zero**. Perfil de
movimento por segundo: diff médio **3,75** (baseline 2–4 o tempo todo = personagem
sempre se mexendo), picos 6–7 nas trocas de gesto. Fluxo óptico médio **0,61 px/frame**.

**Legenda queimada:** 2–3 palavras por vez, base do quadro (~78–85% da altura),
fonte extra-bold branca com contorno preto grosso, **palavra-chave em amarelo** com
contorno preto ("VAI TER", "VISUALIZAÇÕES", "MENTIRA"). Altura estimada ~7% do quadro.
Palavras entram com slide de baixo + leve motion blur (visível nos frames 2,8–2,9 s).
Pílula numerada no topo a cada dica: "❶ PRIMEIROS SEGUNDOS", "❷ CORTA TODO SILÊNCIO"
(fundo amarelo, texto preto, ~4% da altura). Textos grandes de impacto no meio do
quadro ("MENTIRA", "CONFUSÃO!", "PLOFT!", "CORTA!") em vermelho/amarelo com contorno.

**Câmera:** sem pan; **push-in lento** dentro do plano (zoom ~1,0→1,05) + **pop de
escala** nos cards (o card "1 MI" escala com motion blur em 2,8–2,9 s). Sem tremor.

**Fundos:** sólidos por bloco (amarelo sunburst nas dicas; azul/cinza na rua; xadrez
na cozinha). **Troca de cor de fundo a cada bloco** — a interrupção de padrão é a
própria troca de cenário/cor, não um efeito.

**Áudio (medido, janelas de 100 ms):** média **−19,8 dBFS**, p10/p90 dentro de
−26/−14 dBFS, **0,0% de silêncio** (nenhuma janela < −50 dBFS). Narração contínua +
trilha por baixo o tempo todo. RMS por segundo oscila 0,07–0,21 (respiração da fala,
sem buracos). Legendas automáticas: 63 cues, 664 palavras, cobertura 1,03 (cobre
100% da duração, 1ª cue em 0,0 s).

### 2.2 `mC_ZUSO7-ok` — Curioso animado 3D, "3 Erros / LOOP" (33,0 s · 990 frames)

**Estrutura:** gancho 0–4,2 s (cards VS: "1,1 MI VIRALIZOU 🚀 vs 312 FLOPOU" + contador
animado) → elevador/cadeado (4,2–17,9 s, "ANDAR 1 / ERRO 1", "ANDAR 2 / ERRO 2") →
"ERRO 3 ???" (17,9–24,8 s, "3" gigante vermelho) → **segredo do LOOP (24,8–33,0 s,
diagrama circular COMEÇO→FIM, confete, "COMENTE 'LOOP'")**.

**Estilo:** 2,5D — personagem chibi pequeno (camisa verde, ~15% da altura do quadro,
no rodapé) + **telas de celular gigantes** como cenário (elevador, cadeado, "ERRO 3",
gráfico de barras). Fundo roxo/laranja em gradiente com partículas. Não é 2D puro nem
3D puro: é composição em camadas com profundidade (parallax leve).

**Rig / movimento:**
- Personagem do rodapé: **pula** (jump com squash, 0,2 s), braços para cima, balanço
  contínuo. Boca e olhos: mesmo sistema 2-estados do §2.1 (confirmado nos frames 0–4 s).
- **Contador animado (medido na tira 0–4 s, 5 fps): 1,1 → 2,4 MI em 2,4 s**
  (~0,13 MI a cada 0,2 s, ease-out no fim, trava em 2,4 MI). O número é o protagonista
  do gancho — não o personagem.
- Elevador: portas abrem, cadeado aparece, "ANDAR 1/2/3" troca com pop. "3" gigante
  pisca em vermelho. Diagrama de loop: seta circular desenha + confete cai (partículas,
  ~24,8–33,0 s).
- Personagem **não anda**; entra/sai por corte.

**Cortes e ritmo:** 9 cortes detectados (16,4/min brutos) — **planos reais: 5
(4,2 / 13,6 / 1,6 / 5,3 / 8,1 s), plano médio real 6,4 s, plano máx. 13,6 s** (o elevador segura 13,6 s com animação
interna — o plano longo funciona porque o CONTEÚDO dentro dele se move). Nenhum
trecho parado ≥ 2 s. Diff médio **2,90**, fluxo óptico **0,54 px/frame** (o menor
junto com `gZ5` — planos longos, movimento concentrado no centro).

**Legenda queimada:** 2–3 palavras por vez no rodapé, branca com contorno preto,
palavra-chave em **amarelo** ("começar", "imagem", "segundos"). Pílula no topo:
"ANDAR 1 / ERRO 1: COMEÇAR COM 'OI'" e "FICA ATÉ O FIM / UM DETALHE SECRETO".
Título gigante no topo: "POR QUE UM VIRALIZA E O OUTRO MORRE?" (verde + vermelho).

**Câmera:** praticamente fixa; zoom lento de ~1,0→1,03 nos planos longos. Sem pan.

**Fundos:** gradiente roxo→laranja (gancho/loop) vs. roxo escuro (elevador) — troca de
paleta por seção, não por bloco.

**Áudio:** média **−23,5 dBFS** (o mais baixo dos 5 — narração mais contida), 0,0% de
silêncio. 25 cues automáticas, 233 palavras. "[risadas]" aparece como cue em 5,2–5,8 s
— há risada na trilha, ou seja, SFX de reação faz parte do formato.

### 2.3 `k4ruw673JhE` — Aprendendo com o Plupinho, "5 dicas" (59,4 s · 1.783 frames)

**⚠️ Este vídeo NÃO é 2D — é 3D voxel estilo Minecraft.** Entra na análise porque o
usuário o mandou como referência de nível, mas a réplica 2D dele é uma ADAPTAÇÃO
(o formato, não o render): um apresentador + um celular gigante + uma multidão,
num mundo de blocos. O motor 2D reproduz a encenação; o voxel 3D é outro motor
(ver §5.7 e §9).

**Estrutura:** gancho 0–13,6 s (apresentador + celular gigante com sol pixelado,
multidão chegando) → dica 1 "2 SEGUNDOS" (13,6–29,1 s, tela azul com "H" amarelo) →
dica 2 "ATÉ O FIM" (29,1–34,6 s, barra de progresso vermelho/verde) → dica 3 "LOOP"
(34,6–40,4 s) → dica 4 "ORIGINAL" (40,4–44,0 s) → dica 5 "CONSTÂNCIA" (44,0–55,7 s,
gráfico de barras colorido) → CTA "COMENTE 'VIRAL'" (55,7–59,4 s, multidão).

**Estilo:** voxel 3D: blocos de terra/grama, céu laranja de pôr-do-sol, personagens
de blocos (cabeça quadrada, olhos pixelados), celular gigante como peça de cenário,
partículas vermelhas flutuando, árvores de blocos. Fonte pixelada nas legendas.

**Rig / movimento (tira 9–14 s, 6 fps):**
- **Câmera em órbita lenta contínua** ao redor do celular: o celular desliza no
  quadro, a árvore entra pela direita em ~10 s, o chão muda de ângulo — parallax
  3D real. É o vídeo com **maior fluxo óptico: 0,81 px/frame** e diff médio 3,16.
- Apresentador: gesticula (braço levanta em 11–13 s), cabeça vira, **não anda**.
- Multidão: ~15 bonequinhos de bloco no chão; **balançam e se deslocam em pequenos
  passos** (caminhada voxel: pernas alternam em blocos, deslocamento lento). É o
  único vídeo com deslocamento real de personagens — e são figurantes, não o herói.
- Objetos: barra de progresso enche (29–34 s), barras do gráfico crescem (44–55 s),
  "X" vermelho gigante aparece sobre o personagem (44 s, "PROIBIDO").

**Cortes e ritmo:** 32 cortes detectados (32,3/min brutos) — mas 20 são rajadas de
**flash branco** nas transições (clusters em 14,2–14,5 s, 29,1–29,3 s, 34,6–34,7 s,
55,7–55,9 s, cada um ~0,3 s). **Planos reais: 6, plano médio ~9,9 s, plano máx.
21,0 s** — os planos mais longos dos 5, sustentados pela câmera em movimento.
Trechos "parados" (diff < 2,0): 0,2–2,3 s, 4,1–6,9 s, 22,9–25,7 s — são os 2–3 s
iniciais de cada plano, antes da câmera acelerar (não é imagem congelada: é rampa
de movimento). Diff médio 3,16.

**Legenda queimada:** fonte **pixelada**, branca com contorno preto, 2–3 palavras por
vez no rodapé; palavra-chave em amarelo ("Mágica", "Algoritmo", "Visualizado").
Pílula no topo: "DICA 1 / 2 SEGUNDOS", "DICA 5 / CONSTÂNCIA", "PROIBIDO".

**Áudio:** média **−22,1 dBFS**, **5,6% de silêncio** (o único com pausas reais —
janelas < −50 dBFS nos respiros entre dicas). 53 cues, 511 palavras.

### 2.4 `gZ5yyTHOqIs` — aMaria, "5 dicas" (75,9 s · 2.277 frames)

**Estrutura:** gancho 0–5,1 s ("PARE! POSTAR VÍDEO" + personagem) → "5 DICAS PRA
VIRALIZAR" (5,1–7,5 s) → dica 1 "OS 2 PRIMEIROS SEGUNDOS" (7,5–19,7 s, celular com
timer 0:01→0:02, seta "ARRASTA PRA") → "OI, GENTE…" riscado com X vermelho
(15–19 s) → dica 2 "LEGENDA NA TELA" (19,7–29,3 s, celular + "ÔNIBUS / FILA / CAMA")
→ dica 3 "CORTA TODO SILÊNCIO" (29,3–38,9 s, **forma de onda** animada) → dica 4
"FINAL QUE EMENDA" (38,9–49,7 s, seta circular COMEÇO→FIM) → dica 5 "GRÁFICO DE
RETENÇÃO" (49,7–58,3 s, gráfico que desenha + círculo no ponto de queda) →
"2 VISUALIZAÇÕES" (58,3–65,8 s, "NÃO APAGA!") → CTA "QUAL DICA VOCÊ VAI TESTAR?"
(65,8–75,9 s, 5 bolinhas numeradas + "INSCREVA-SE").

**Estilo:** 2D flat vetorial, personagem chibi feminina (cabelo cacheado em dois
coques, vestido vermelho, laço rosa, olhos enormes com cílios). Fundos em gradiente
vivo que **mudam de cor por dica**: rosa (gancho) → azul (dica 1) → rosa (dica 2) →
azul (dica 2) → laranja (dica 3) → roxo (dica 4) → azul/verde (dica 5) → amarelo
(CTA). É o vídeo em que a troca de cor por bloco é mais explícita.

**Rig / movimento:**
- Personagem centrada, ~50% da altura do quadro, sobre piso de madeira (dicas 1–2)
  ou elipse de chão. **Não anda.** Gestos: apontar, mãos na cintura, braços abertos
  ("BOOM!", 19 s), cabeça inclinada. Boca 2-estados + piscar (mesmo sistema).
  Expressões: surpresa (gancho, olhos arregalados), brava (dica 3, sobrancelha
  franzida), triste (dica 5, "PERDEU A").
- Objetos animados: timer do celular **0:01 → 0:02** (conta em tempo real, 7,5–14,6 s),
  forma de onda (barras pulsam e são cortadas pela tesoura, 29–38 s), seta de loop
  (desenha em círculo, 42–48 s), gráfico de retenção (linha desenha + círculo amarelo
  marca a queda, 50–58 s).

**Cortes e ritmo:** 14 cortes (11,1/min brutos) — **planos reais: 15, plano médio
5,06 s, plano máx. 11,2 s**. Nenhum trecho parado ≥ 2 s. Diff médio **2,35** (o
menor dos 5) e fluxo óptico **0,30 px/frame** (o menor): planos longos com o
personagem quase parado no centro — o movimento está nos OBJETOS (timer, onda,
gráfico) e na troca de cor de fundo, não no corpo. Lição: **o formato não exige
muito movimento corporal — exige que ALGO se mova a cada segundo.**

**Legenda queimada:** 2–3 palavras por vez no rodapé, branca com contorno preto,
palavra-chave em **vermelho/rosa** ("POSTAR VÍDEO", "ASSISTE!", "CORTA TODO").
Pílula no topo direito, sempre presente: "❶ OS 2 PRIMEIROS SEGUNDOS" etc. (círculo
numerado + texto, fundo branco, ~5% da altura).

**Câmera:** fixa; push-in quase imperceptível (~1,0→1,02). Sem pan, sem tremor.

**Áudio:** média **−20,3 dBFS**, 0,8% de silêncio. 61 cues, 631 palavras.

### 2.5 `8t2M62uGIAM` — Stories with Théo, "YouTube DOBROU a regra" (106,1 s · 3.184 frames)

**Estrutura (blocos de ~8 s, os mais regulares dos 5):** gancho 0–7,1 s (play do
YouTube gigante + cadeado + **chuva de dinheiro** — notas verdes caindo) →
"OLÁ, EU SOU O THÉO" (7,1–15,3 s) → "O QUE MUDA / QUEM É AFETADO / O QUE FAZER"
(15,3–23,3 s, 3 pílulas) → "HOJE, PRA MONETIZAR: 1.000 inscritos / 4.000 HORAS"
(23,3–31,4 s) → "A PARTIR DE FEV 2027: 01" (31,4–39,3 s, calendário + barras) →
"10 MI → 20 MI" (39,3–48,3 s) → "BASTA UMA DAS DUAS: 8.000 H / 20 MI" (48,3–56,8 s)
→ "MAS CALMA: escudo verde ✓" (56,8–67,9 s) → "NOVOS TERMOS / GANHOS PAUSADOS 31 JAN
2027" (67,9–81,6 s) → "A PEGADINHA DOS SHORTS" (81,6–89,4 s, barra que enche e
**vira vermelha**) → "NÍVEL DE ENTRADA: 500 INSCRITOS" (89,4–98,5 s, checklist) →
"A DICA DO THÉO" (98,5–106,1 s) → CTA "SEGUE O THÉO / COMENTA AÍ" (100–106 s, chuva
de dinheiro de novo — **o fim ecoa o começo**).

**Estilo:** 2D flat vetorial, fundo **claro** (branco/rosa/azul pastel com bolhas —
o único dos 5 com fundo claro; brilho médio **214,1**, saturação **42,1**, os extremos
opostos de `mC` que tem brilho 104 e saturação 165). Personagem chibi pequeno
(moletom verde, óculos, ~18% da altura do quadro, no rodapé). Ícones grandes:
play do YouTube, cadeado, escudo verde, calendário, barras de progresso.

**Rig / movimento:**
- Personagem no rodapé: balanço + boca 2-estados + piscar; expressões mudam por
  bloco (surpreso em "SÃO VINTE", 31 s; sério em "PAUSADOS"; sorrindo no CTA).
  **Não anda, não gesticula muito** — é o personagem mais contido dos 5.
- **Chuva de dinheiro:** notas verdes caem em loop no gancho e no CTA (partículas,
  ~0–7 s e ~100–106 s).
- Objetos animados: barras de progresso enchem (verde→vermelho na pegadinha),
  números contam, checklist marca ✓ um a um, calendário vira a página.

**Cortes e ritmo:** 80 cortes detectados (**45,2/min brutos — o maior**) — mas a
quase totalidade são rajadas de **WIPE VERMELHO** nas transições. Verificado frame a
frame (tira 6,7–7,7 s): uma **barra vertical vermelha varre o quadro da esquerda
para a direita em ~0,4 s (~12 frames)**, com ghosting RGB-split no quadro entrante.
Clusters de wipe em: 7,1 · 15,3 · 23,3 · 31,4 · 39,3 · 48,3 · 56,8 · 67,9 · 81,6 ·
89,4 · 98,5 s — **intervalo quase metronômico de ~8 s**. **Planos reais: 12, plano
médio ~8,8 s, plano máx. 13,4 s.** Nenhum trecho parado ≥ 2 s. Diff médio **3,84**
(o maior) e fluxo óptico **1,16 px/frame** (o maior — wipe + chuva de dinheiro +
barras). Lição: o "ritmo rápido" deste vídeo não é corte — é **transição marcada a
cada 8 s + movimento interno constante**.

**Legenda queimada:** as **maiores dos 5** — 1–2 palavras GIGANTES por vez no rodapé
(~10% da altura do quadro), branca com contorno preto grosso, palavra-chave em
**vermelho** ("A REGRA", "MONETIZADO", "SÃO VINTE", "PAUSADOS"). Fita (ticker) no
topo com texto pequeno corrido ("FONTE: YOUTUBE / O YOUTUBE DOBROU A REGRA…").
Cards de dados no meio do quadro (pílulas numeradas, "1.000 INSCRITOS ✓").

**Câmera:** fixa. Zero pan/zoom perceptível — o movimento vem do wipe, das partículas
e dos objetos. É a prova de que o formato funciona sem câmera em movimento, desde
que haja transição + objeto animado por bloco.

**Áudio:** média **−21,4 dBFS**, 0,0% de silêncio. 91 cues automáticas, 851 palavras
(o maior volume de texto — 106 s de narração densa).

---

## 3. Parâmetros do formato — a receita da réplica (síntese transversal)

Estes são os parâmetros que a Fase 1 tem que reproduzir. Todos medidos; nenhum
inventado. Onde há variação entre os 5, a faixa está registrada.

### 3.1 Estrutura (idêntica nos 5)

| Elemento | Medido | Regra da réplica |
|---|---|---|
| Gancho (frame 0) | Conflito/pergunta/objeto gigante já no quadro 1; 1ª cue de legenda em 0,0–0,3 s; sem saudação, sem tela de título vazia | Bloco 0 = frase completa de conflito (nunca cortada no meio — defeito do Short reprovado, §3 da avaliação) |
| Blocos numerados | 3–5 blocos ("DICA 1–5", "ERRO 1–3", "ANDAR 1–3") com pílula numerada persistente no topo | 1 bloco = 1 ideia = 1 cenário/cor; pílula sempre visível durante o bloco |
| Duração por bloco | 5–14 s (OcQ 2,5–6 s por segmento; gZ5 8–11 s; 8t2M ~8 s; mC até 13,6 s) | Bloco de 5–12 s; nunca um bloco parado de 16–20 s (o defeito do bloco 2 do Short reprovado) |
| Duração total | 33–106 s; o formato "5 dicas" fica em 59–76 s | Short animado tutorial: **47–62 s** (regra 16 de `padroes-virais.md`); 106 s só com blocos de 8 s metronômicos (Théo) |
| Objeto/dado gigante | Em 5/5: cronômetro, contador, gráfico, barra, calendário, "X" vermelho | Todo bloco tem 1 objeto animado que carrega o dado (número conta, barra enche, linha desenha) |
| Final / loop | 4/5 terminam com loop explícito ou eco do começo (OcQ volta ao card "1 MI"; mC "LOOP"; gZ5 seta COMEÇO→FIM; k4ru "LOOP") | Todo Short termina com diagrama de loop OU CTA que remete ao início; a última imagem deve emendar na primeira |
| CTA | Sempre no fim, 1 pergunta de 1 palavra ("COMENTE 'LOOP'", "QUAL DICA VOCÊ VAI TESTAR?", "SEGUE O THÉO") | CTA só no final, pergunta respondível com 1 palavra (regra 7 de `padroes-virais.md`) |

### 3.2 Personagem (o que os 5 têm em comum)

- **1 herói chibi por vídeo**, corpo inteiro, centrado, 15–55% da altura do quadro,
  sobre elipse/sombra de chão. Nunca mais de 1 personagem em foco por vez (figurantes
  só como multidão em `k4ru`).
- **Cabeça grande** (~30–35% da altura do corpo), olhos grandes com brilho branco,
  traço preto grosso, cores chapadas, **1 cor assinatura** por personagem (moletom
  amarelo / camisa verde / vestido vermelho / moletom verde).
- **Não anda.** Fica parado e gesticula: apontar, braços para cima, segurar objeto,
  mão na cabeça. Deslocamento = 0 nos 5 vídeos (exceto figurantes de `k4ru`).
- **Rosto = o instrumento de atuação:** boca 2-estados + piscar a cada 2–4 s +
  sobrancelha/olhos para 4–5 expressões (neutro, surpreso, feliz, triste, bravo).
  Troca de expressão **no beat da frase**, nunca aleatória.
- **Entrada:** pop com squash + overshoot (~0,25 s). **Saída:** corte ou wipe — nunca
  caminhada para fora.

### 3.3 Legenda queimada (o motor de retenção do formato)

| Parâmetro | Medido | Réplica |
|---|---|---|
| Palavras por vez | 2–3 (OcQ, mC, k4ru, gZ5); 1–2 gigantes (8t2M) | 2–3 palavras; 1 palavra gigante só para o dado-chave |
| Posição | Rodapé, ~78–88% da altura | y ≈ 0,79–0,85 × H (fora da área de UI do app) |
| Fonte | Extra-bold, ALL CAPS, branca, contorno preto grosso | Negrito extra, caixa alta, contorno ≥ 6 px a 1080p |
| Destaque | Palavra-chave em amarelo (OcQ, mC, k4ru), vermelho/rosa (gZ5, 8t2M) | 1 palavra de impacto por frase em cor de destaque do canal |
| Altura | ~7% do quadro (OcQ/gZ5); ~10% (8t2M) | 7–10% de H |
| Entrada | Slide de baixo + motion blur (~0,15 s) | Slide + ease-out, sem fade lento |
| Sincronia | Palavra aparece no instante em que é dita (timing por palavra, não por frase) | Usar os timings de palavra do Kokoro (`robots/kokoro_tts.py`, `build_word_timings`) |
| Cobertura | 100% da duração, 1ª cue em 0,0–0,3 s | Legenda do 1º ao último frame |

### 3.4 Ritmo, transições e câmera (medido — atenção ao que o detector esconde)

- **Cortes brutos do detector (diff > 25):** 23,4 / 16,4 / 32,3 / 11,1 / 45,2 por min.
  **Mas** 60–80% desses "cortes" são rajadas de transição (0,03 s). **Segmentos
  visuais reais:** plano médio 2,5 s (OcQ) · 3,3 s (mC) · ~9,9 s (k4ru) · 5,1 s (gZ5) ·
  8,8 s (8t2M). **Conclusão medida:** o formato tem DOIS regimes — plano curto com
  troca de cenário (OcQ) e plano longo com movimento interno + transição marcada
  (Théo, Plupinho, aMaria). O que os dois têm em comum: **nenhum segundo parado.**
- **Movimento de fundo (diff médio por segundo, 100% dos segundos medidos):** baseline
  2–4 o tempo todo em todos os vídeos; **zero trechos parados ≥ 2 s** (exceto as rampas
  de 2–3 s no início dos planos de `k4ru`). Fluxo óptico médio: 0,30–1,16 px/frame.
  **Regra da réplica: diff médio por segundo ≥ 1,5 em 100% dos segundos; nenhum
  segundo com diff < 1,0 fora de transições.**
- **Transições (verificadas frame a frame):** `8t2M` = wipe de barra vermelha (~0,4 s,
  a cada ~8 s, metronômico); `k4ru` = flash branco (~0,3 s); `OcQ` = pop de escala
  com motion blur; `mC`/`gZ5` = corte seco + pop do objeto. **Corte seco é a
  maioria (≥ 70%); wipe/flash marcam virada de seção.**
- **Câmera:** push-in lento (1,0→1,05) em OcQ/mC/gZ5; órbita lenta em `k4ru` (3D);
  **fixa** em `8t2M`. Nunca zoom rápido, nunca tremor, nunca pan brusco.

### 3.5 Fundos e cenários

- **1 cor/paleta por bloco**, trocada a cada bloco (amarelo sunburst, azul, rosa,
  roxo, laranja, verde, branco pastel). Brilho médio varia 104–214 e saturação 42–165
  entre vídeos — ou seja, **a paleta é livre, desde que troque por bloco**.
- Cenários = formas planas (rua, loja, cozinha xadrez, ônibus, céu) com 2–3 camadas
  (fundo + meio + chão). Sem foto, sem textura realista. Objetos de cenário:
  celular gigante, cronômetro, gráfico, calendário, barra de progresso, seta de loop,
  "X" vermelho, cadeado, escudo, confete/notas caindo.
- **Parallax:** só em `k4ru` (3D real) e levemente em `mC` (camadas). Em 2D puro, o
  parallax é opcional — o push-in + troca de cor já cumprem a função.

### 3.6 Áudio (medido)

- Narração contínua, **0,0–5,6% de silêncio** (só `k4ru` respira entre dicas);
  média −19,8 a −23,5 dBFS; RMS por segundo 0,03–0,23 sem buracos. Trilha por baixo
  o tempo todo (nenhum vídeo fica mudo > 2 s — regra 5 de `padroes-virais.md`).
- SFX de reação existem (`mC`: "[risadas]" em 5,2 s). SFX de pop/wipe acompanham
  as transições (inferido pelo ritmo; não medido por faixa separada — o áudio
  baixado é o mix final).

---

## 4. Técnicas reproduzíveis (ferramenta exata + custo)

Tudo com ferramentas gratuitas e locais, determinístico, sem IA/API. Custo em linhas
de Python (PIL/OpenCV/NumPy/FFmpeg) para o motor do §6 — estimativa de implementação,
não de execução.

| # | Técnica (o que a referência faz) | Ferramenta exata | Custo |
|---|---|---|---|
| T1 | Personagem por partes (cabeça, tronco, braços, pernas) com pivôs, desenhado 1× e reutilizado | PIL `ImageDraw` vetorial → PNG com alfa por parte; `Image.rotate(resample=BICUBIC, center=pivô)` + `paste` | ~250 linhas o desenhador de partes + ~80 linhas o compositor de pose |
| T2 | Poses por keyframes + interpolação (braço aponta em 0,3 s, ease-out) | JSON de keyframes + interpolação linear/suave em NumPy; `posesAt(t, [[t, pose], …])` | ~120 linhas |
| T3 | Ciclos prontos (respirar/bob, piscar, falar, apontar, celebrar, pensar) | Funções senoidais determinísticas com `seed` por personagem (nunca `random` sem seed) | ~150 linhas (6 ciclos) |
| T4 | Boca 2-estados por envelope de áudio (abre/fecha no RMS) | `wave` + NumPy: RMS por 50 ms do WAV do Kokoro; limiar → boca aberta/meio/fechada | ~60 linhas |
| T5 | Piscar programado (a cada 2,5–4 s, com seed por personagem) | `t % período > período − 0,12` → olhos fechados por 4 frames | ~20 linhas |
| T6 | Expressões a partir de olhos/boca/sobrancelha (5 expressões, §6.5) | Troca de parte: olho (aberto/fechado/arco), boca (sorriso/"o"/reta), sobrancelha (3 ângulos) | ~100 linhas (assets) + ~40 (lógica) |
| T7 | Legenda palavra por palavra com destaque | Timings de palavra do Kokoro + PIL `ImageFont` + contorno (desenhar texto 8× deslocado) | ~150 linhas |
| T8 | Pílula numerada + cards de dados (contador, barra, gráfico, calendário) | PIL vetorial (retângulo arredondado, texto, arco) + animação por keyframe do valor | ~200 linhas (biblioteca de 6 widgets) |
| T9 | Transições: corte, wipe de barra colorida (~0,4 s), flash branco (~0,3 s), pop com overshoot | Composição por frame: wipe = retângulo que varre em x; flash = véu branco com alfa; pop = escala `easeOutBack` | ~120 linhas |
| T10 | Câmera: push-in lento, pan, órbita 2D (parallax por camadas) | Crop/zoom afim por frame sobre o quadro composto; camadas com velocidades diferentes | ~80 linhas |
| T11 | Partículas (confete, notas caindo, poeira) | Partículas com posição = f(t, seed) determinística; PIL elipse/retângulo rotacionado | ~70 linhas |
| T12 | Objetos animados por keyframe (timer conta, barra enche, linha desenha, seta gira) | Mesmo motor de keyframes do T2 aplicado a parâmetros do widget (valor, ângulo, progresso) | incluído em T2+T8 |
| T13 | Montagem final + mix de áudio | FFmpeg: `libx264`, 1080×1920, 30 fps, AAC; narração Kokoro + trilha (gerada localmente, `viralstick/audio/music.py`) normalizada a −14 LUFS | ~60 linhas de orquestração |
| T14 | Medição do gap (checklist §8) | OpenCV: mesmo `analyze_full.py` (diff/segundo, cortes, brilho) + comparação com as metas | ~100 linhas (reuso do script desta análise) |

**Total estimado do motor (Fase 1): ~1.500–1.800 linhas de Python + assets vetoriais
de personagens/cenários.** Nenhuma técnica exige GPU, rede ou modelo.

---

## 5. Avaliação do kit viralstick (`viralstick/skills/make-2d-video/`)

Lidos: `SKILL.md`, `references/engine-api.md`, `references/style-bible.md`,
`references/story-breakdown.md`, `references/render-qc.md`, `references/install.md`.
Verificado em disco: `viralstick/render.mjs`, `viralstick/engine/` (8 arquivos,
898 linhas), `viralstick/tools/` (doctor, verify_kit, new_project, beats, transcribe),
`viralstick/audio/`, `viralstick/examples/reaction-time/` (9+2+6 shots de exemplo).
Node v24.22.1 disponível. A duplicata `kit/` citada na auditoria **não existe mais**
neste caminho (limpeza já feita).

### 5.1 O que o kit JÁ oferece (e serve)

- **Rig 2D pronto (`engine/rig2d.js`, 281 linhas):** `drawFigure` com 11 pontos
  (cabeça, ombros, quadril, cotovelos, mãos, joelhos, pés), **30+ poses nomeadas**
  (`stand, talk, point, pointUp, wave, cheer, think, shrug, sad, sit, kneel, kick,
  jump, fall…`), `posesAt` (keyframes), `blendPose`, `breathe` (respiração),
  `walkPose(phase, {run})`, `bigFace` (close gigante), `face` com 18 expressões,
  `blink`, `talk` por `talkAmount`, rim light, props (celular, bola, papel, xícara).
  **Isto é 70% do rig que o §6 precisa — já existe.**
- **Motor de cena (`engine/core.js`):** `key()` (keyframes), `ease` (linear/in/out/
  inOut/sine/outBack/outElastic), `layer()` (parallax por profundidade), `blurLayer`,
  `shake`, `noise`, `rng(seed)` determinístico, `wordTime()` (tempo por palavra),
  câmera por shot, grade de cor/vinheta/grão automática.
- **Efeitos (`engine/fx2d.js`) e UI (`engine/ui2d.js`):** poeira, chuva, neve, estrelas,
  névoa, raios de sol, `titleCard, bigLine, badge, readout, dataCard, compareBars,
  meter, blueprint, bubble, endScreen, captions`.
- **3D (`engine/three-kit.js`):** `figure3D`, `orbit`, `dolly`, cenários low-poly —
  o caminho para reproduzir o `k4ru` (voxel) sem sair do kit.
- **Pipeline completo:** `tools/new_project.py` → `transcribe.py` (Whisper local) →
  `beats.py` → `story/shots.json` (o "roteiro vira cenas" já existe como formato) →
  `render.mjs` (captura frame a frame em Chromium headless) → `audio/mix.py`
  (música gerada + SFX + −14 LUFS) → MP4. QC com contact sheets (`--sheet`).
- **Modelo de dados certo:** `shots.json` com `id, start, end, line, scene, set, in
  (transição), sfx, amb, params` — é exatamente o formato que o §6.7 precisa.

### 5.2 O que FALTA para os personagens animados das referências

| Falta | Por quê | Custo |
|---|---|---|
| Personagem **chibi colorido** (cabeça grande, olhos com brilho, roupa chapada) | O kit só tem **boneco de palito preto** (`drawFigure`: cabeça círculo r=26, membros linha, sem cor no corpo). O estilo das referências é o oposto: colorido, cabeça enorme, rosto detalhado | Novo `drawChibi()` ou `rig2d_chibi.js`: ~400–600 linhas |
| Estilo claro/solar (fundos amarelo/ rosa/azul, sunburst) | O style-bible do kit é **noir cinematográfico** (fundo escuro, rim light, vinheta, grão). As referências são claras, chapadas, sem vinheta | Novo `style` em `engine/styles.js` + sets claros: ~200 linhas |
| Legenda palavra por palavra com destaque + slide | `ui2d.captions` existe, mas o kit foi feito para narração com legenda opcional; não há o motor de **palavra ativa em amarelo + entrada com slide** como nas referências | ~150 linhas em `ui2d.js` |
| Wipe de barra colorida | `core.js` tem `cut/fade/dip/flash/whip/zoom`, mas **não wipe com barra** (a transição assinatura do Théo) | ~40 linhas |
| Widgets animados do formato (contador, timer, gráfico que desenha, seta de loop, barra que enche/vira vermelha, chuva de dinheiro/confete) | `dataCard/compareBars/meter` cobrem parte; faltam contador animado, timer, loop, chuva de partículas | ~250 linhas |
| Multidão / figurantes | O kit tem `crowd` (fx2d) e `crowd3D`, mas não figurantes 2D que balançam/caminham | ~80 linhas |
| Render rápido para escala | `render.mjs` captura **frame a frame no Chromium** — o próprio SKILL avisa "rendering is slow". Para geração massiva, é o gargalo (ver §9) | Ver §6.8 (motor Python) |

### 5.3 Veredito: base ou do zero?

**Base — com uma troca de motor de render na Fase 1.** Decisão fundamentada:

1. **Adotar o kit como referência de arquitetura e como protótipo visual:** o modelo
   de dados (`shots.json`), o vocabulário de poses/keyframes/expressões, o pipeline
   (projeto → beats → shots → render → mix → QC) e o `three-kit` (para o voxel do
   `k4ru`) são bons e já existem. Reescrevê-los do zero seria desperdício.
2. **NÃO adotar o `render.mjs`/Chromium como motor de produção massiva:** captura
   frame a frame no navegador é lenta demais para "gerar massivamente" (ordem de
   2–5 fps de render → 6–15 min por Short de 60 s, antes do encode). O motor de
   produção da Fase 1 é **Python (PIL/OpenCV/FFmpeg)**, reimplementando a mesma API
   de rig/poses/keyframes do kit — porque o pipeline do projeto já é Python
   (`robots/`), porque é determinístico e rápido em CPU, e porque os personagens
   são partes vetoriais (o PIL faz rotação/escala/translação com alfa nativamente).
3. **O kit JS fica como:** (a) referência viva do rig; (b) ferramenta de QC visual
   (contact sheets); (c) caminho 3D (voxel) quando um canal pedir — não na Fase 1.
4. **Não copiar o estilo do kit:** boneco de palito preto + noir NÃO é o formato
   das referências. O estilo Fase 1 é chibi colorido + fundo claro/solar, desenhado
   do zero (§6.1). Usar o boneco de palito seria "fazer diferente" — proibido na
   Fase 1.

---

## 6. Desenho do motor mínimo — `robots/animacao2d/` (Fase 1)

### 6.1 Personagens próprios (1 por canal — réplica do FORMATO, não cópia)

Todos chibi 2D vetorial, cabeça ~32% da altura do corpo, olhos grandes com brilho,
traço preto 3–4 px (a 1080p), 1 cor assinatura, desenhados por código (PIL) em
`assets/personagens/<canal>/partes/*.png` (nunca foto, nunca asset dos canais de
referência). Cada personagem tem: cabeça, cabelo, tronco, braço-F, braço-T, perna-F,
perna-T, olho-E, olho-D, boca (3 formas), sobrancelha-E/D, acessório.

| Canal | Personagem (próprio) | Visual | Cor assinatura | Expressão-base |
|---|---|---|---|---|
| **jhonatansatiro1** — Mistérios, pt-BR | **Detetive Satiro** | Sobretudo bege, fedora marrom, lupa na mão, cabelo castanho curto, bigode fino | Âmbar `#E8A33D` sobre azul-noite `#1B2A4A` | Sério / curioso (sobrancelha levantada) |
| **jhonatan-diaadia** — Vlog dia a dia, pt-BR | **Jhona** | Moletom coral, calça jeans, tênis branco, cabelo castanho preso, xícara de matcha na mão | Coral `#FF7A6B` sobre creme `#FFF3E0` | Sorriso aberto / relaxado |
| **spot-the-glitch** — Glitches, en-US | **Glitch** | Moletom cinza com listra verde-limão, cabelo preto espetado, olho com glitch (RGB split no acessório, não no rosto) | Verde-limão `#A6FF00` sobre preto/roxo `#14101F` | Surpreso / desconfiado |
| **constelacao-sistemica-terapia** — Constelação, pt-BR | **Terapeuta Lia** | Vestido lilás longo, cabelo longo castanho, colar circular, mãos abertas em gesto de acolhimento | Lilás `#9B7EDE` sobre terroso `#F5EDE3` | Calma / acolhedora (olhos em arco suave) |
| **drama-shorts-play** — Mininovelas, pt-BR | **Elenco de 3:** **Luna** (heroína, vestido azul), **Rafael** (vilão, terno vinho, gravata), **Dona Célia** (defensora, tailleur verde) | 3 personagens com a mesma base chibi, cores distintas; cenas de 2 em plano/contraplano | Azul `#3A6EA5` / vinho `#7A1F2B` / verde `#2E7D4F` sobre tons quentes de interior | Raiva / choro / vergonha (o nicho vive de close no rosto) |

### 6.2 Rig — estrutura (a mesma para os 5; muda o asset)

```
personagem (origem = centro dos pés, y = chão)
├── cabeca (pivô: pescoço; r ≈ 32% da altura total)
│   ├── cabelo, olho_E, olho_D, sobrancelha_E, sobrancelha_D, boca (3 formas), acessório
├── tronco (pivô: quadril)
├── braco_F (pivô: ombro_F) → mão_F
├── braco_T (pivô: ombro_T) → mão_T
├── perna_F (pivô: quadril_F) → pé_F
└── perna_T (pivô: quadril_T) → pé_T
```

- **Pivôs em JSON** por personagem (`assets/personagens/<canal>/rig.json`): cada parte
  tem `{arquivo, pivô:[x,y], z}`. Rotação sempre ao redor do pivô; escala sempre ao
  redor do pivô.
- **Altura de referência:** personagem em pé = 1.000 unidades de rig; em 1080×1920,
  herói central = 950–1.050 px de altura (50–55% do quadro, como nas referências);
  personagem pequeno de rodapé (Théo/Curioso) = 320–360 px (17–19%).
- **Sombra de contato:** elipse sob os pés, alfa 25%, escala com o pulo (squash).
- **Ordem de desenho:** perna_T, braço_T, tronco, perna_F, braço_F, cabeça (cabeça
  por último para o tilt não cobrir o tronco).

### 6.3 Keyframes — formato dos dados

Um vídeo = `cena.json` (por Short), gerado deterministicamente a partir dos blocos
do roteiro (§6.7). Formato (JSON, versionado):

```json
{
  "versao": 1, "canal": "jhonatansatiro1", "duracao_s": 60.0, "fps": 30,
  "resolucao": [1080, 1920], "estilo": "misterio",
  "planos": [
    {
      "id": "p01", "inicio_s": 0.0, "fim_s": 3.7, "cenario": "escritorio_noite",
      "transicao_in": {"tipo": "corte"},
      "camera": {"tipo": "push_in", "de": 1.0, "para": 1.05},
      "personagens": [
        {"quem": "detetive", "x": 540, "y_chao": 1500, "escala": 1.0, "facing": 1,
         "keyframes": [
           {"t": 0.0, "pose": "surpreso", "braco_F": -20, "braco_T": 10, "cabeca_tilt": 0},
           {"t": 0.6, "pose": "apontar", "braco_F": -75, "braco_T": 10, "cabeca_tilt": -6},
           {"t": 3.2, "pose": "apontar", "braco_F": -75, "braco_T": 10, "cabeca_tilt": -6}
         ],
         "fala": {"inicio_s": 0.0, "fim_s": 3.7, "palavras": [{"texto": "Você", "t0": 0.0, "t1": 0.35}]}
        }
      ],
      "objetos": [{"tipo": "contador", "valor_de": 0, "valor_para": 1000000, "x": 540, "y": 300, "t0": 0.2, "t1": 2.5}],
      "legenda": {"palavras": [{"texto": "Você", "t0": 0.0, "t1": 0.35, "destaque": false}]},
      "pilula": {"texto": "O CASO", "numero": null}
    }
  ]
}
```

- **Interpolação:** linear entre keyframes + `ease` por segmento (`in_out` padrão,
  `out_back` para pops). Ângulos em graus, tempos em segundos (não frames — o JSON
  é independente de fps).
- **Poses nomeadas** = keyframes pré-preenchidos (`stand, apontar, celebrar, pensar,
  segurar, triste, bravo, surpreso, feliz` — ver §6.4). O gerador de cena só escolhe
  pose + tempos; o motor interpola.

### 6.4 Ciclos prontos (todos determinísticos, com seed por personagem)

| Ciclo | Como funciona | Parâmetros |
|---|---|---|
| `parado_respirar` | Tronco escala y 1,00↔1,015 em seno; cabeça bob ±3 px; braços balançam ±2° | período 2,4 s; amplitude por personagem |
| `falar` | Boca 2-estados pelo envelope (§6.6) + cabeça bob ±4 px + braço_F gesticula em arco de ±15° a cada frase | ligado ao RMS da narração |
| `apontar` | Braço_F −75° em 0,3 s (ease-out), segura, volta em 0,4 s; cabeça tilt −6° para o alvo | duração do gesto = duração da frase |
| `celebrar` | Braços para cima (+140°/−140°) com pulo (y −40 px, squash na aterrissagem) | 0,5 s subida, 0,2 s no ar |
| `pensar` | Mão_F na cabeça, cabeça tilt +10°, olhos para cima, 1 piscar longo | até a próxima fala |
| `reagir_susto` | Escala 1,0→1,08 em 0,12 s + olhos arregalados + boca "o" + tremor de ±2 px por 0,3 s | no beat da revelação |
| `andar` (figurantes + vlog) | Pernas alternam ±25°, braços contrabalançam ±15°, bob vertical 6 px; fase = t × 2π × 0,9; x move a 160 un/s | só para deslocamento real (multidão, entrada de cena no drama) |
| `piscar` | Olhos fechados por 0,12 s a cada 2,5–4,0 s (período com seed por personagem) | automático, sempre ativo |

### 6.5 Expressões (construídas de olhos + boca + sobrancelha)

| Expressão | Olhos | Boca | Sobrancelha | Quando (por nicho) |
|---|---|---|---|---|
| neutro | abertos, brilho | sorriso pequeno | reta | base, escuta |
| feliz | arco (fechados ^ ^) | sorriso aberto | levantada | celebração, CTA, vlog |
| surpreso | arregalados (+20%) | "o" pequeno | levantadas | gancho, revelação, glitch |
| triste | caídos (pálpebra 50%) | reta / leve "⌒" invertido | internas levantadas | derrota, drama, constelação |
| bravo | semicerrados | reta firme / dentes | franzidas (V) | vilão do drama, "PARE!" |
| medo | arregalados + brilho pequeno | "o" grande | levantadas + juntas | mistério (pista assustadora), glitch |
| acolhedor | arco suave | sorriso calmo | suaves | constelação (Lia) |

Troca de expressão **no beat da palavra** (keyframe no `t` da palavra-chave), nunca
no meio de uma frase sem motivo. Duração mínima de uma expressão: 0,8 s.

### 6.6 Lip-sync a partir do Kokoro (a narração já existe)

- **Fonte:** `robots/kokoro_tts.py::sintetizar_kokoro` já devolve **marcas de palavra**
  (`build_word_timings`) e o WAV. Não criar nada novo para timing de palavra.
- **Envelope:** RMS por janela de 50 ms do WAV (NumPy, `wave`), normalizado por
  frase. Boca: RMS < 0,15 → fechada; 0,15–0,35 → meio; > 0,35 → aberta. Troca
  limitada a 1 estado por 80 ms (evita tremor). **Isto NÃO é fonema — é envelope —
  e é exatamente o que as referências fazem** (boca 2-estados, §2.1). Não prometer
  visemas: eles não existem nas referências.
- **Regra de ouro (do style-bible do kit, confirmada nas referências):** só o
  personagem que FALA mexe a boca. Narrador em off = personagem com boca em
  `falar` pelo envelope; diálogo do drama = cada personagem fala na sua vez, o
  outro fica em `neutro` + piscar.
- **O defeito a NÃO repetir:** o warp de `robots/avatar_falante.py` (remap que
  rasga a boca). Aqui a boca é uma **parte desenhada que troca de forma** — nunca
  deformação de foto. `avatar_falante.py` não é usado por este motor.

### 6.7 Cenários/fundos por nicho (formas planas, 2–3 camadas, parallax opcional)

| Canal | Cenários (3 por canal, reutilizáveis) | Paleta | Objetos de cenário |
|---|---|---|---|
| Mistérios | escritório à noite (mapa + arquivos), arquivo/pasta de documentos, rua noturna com poste | Azul-noite + âmbar | documento legível em tela cheia ≥ 2 s, lupa, pasta, mapa com alfinete |
| Vlog | quarto de manhã (cama + janela), cozinha (matcha), rua/parque | Creme + coral + verde claro | relógio/hora na tela ("07:00"), xícara, cama, planta |
| Glitch | rua com câmera de segurança, quarto com TV estática, espelho | Preto/roxo + verde-limão | **seta/círculo vermelho** na anomalia, TV com estática, glitch RGB no quadro |
| Constelação | círculo de representantes (bonecos em círculo), sala de terapia, árvore genealógica | Terroso + lilás | círculo com bonecos, linhas ligando representantes, "3 LEIS" em cards |
| Drama | sala de estar, escritório, escola de balé | Tons quentes de interior + vinho | porta, mesa, espelho; close no rosto (bigFace) nos clímax |

### 6.8 Mapeamento bloco do roteiro → cena animada

O pipeline já produz blocos tipados (`robots/shorts_regras.py`: `gancho, definicao,
agora, fato, cta`). O gerador de cena (`robots/animacao2d/gerar_cena.py`) mapeia:

| Tipo de bloco | Plano | Personagem | Câmera | Legenda | Objeto |
|---|---|---|---|---|---|
| `gancho` (0–3,7 s) | Cenário do nicho, personagem central grande | `surpreso` → `apontar` | push-in 1,0→1,06 | 2–3 palavras, destaque na palavra de conflito | dado gigante (número/objeto do gancho) |
| `definicao` | Mesmo cenário, plano médio | `falar` + gesto de apresentar (mão aberta) | push-in lento | palavra por palavra | card de definição / documento |
| `fato` (pista/dica) | **Troca de cor de fundo** + pílula numerada no topo | `falar` + `apontar` para o objeto | corte seco ou wipe na entrada | palavra por palavra | widget do fato (contador/barra/gráfico/timer) |
| `agora` (por que importa) | Close no rosto (`bigFace`) | expressão do nicho (medo/surpreso/bravo) | push-in mais forte (1,0→1,10) | palavra-chave gigante | número gigante |
| `cta` | Volta ao cenário do gancho (eco do início) | `celebrar` ou `acolhedor` | fixo | pergunta de 1 palavra | botão "COMENTE X" / "SEGUE" |
| Diálogo (drama, blocos `fato` com falas) | Plano/contraplano, 2 personagens | quem fala: `falar`; quem ouve: `neutro` | push-in lento (plano longo 20–30 s, regra do drama) | **sem legenda queimada** — balão de fala | — |

**Regra de ritmo do gerador:** nenhum plano sem movimento interno por mais de 3 s —
se o plano passa de 3 s sem troca de pose/objeto/câmera, o gerador insere
automaticamente um gesto, um pop de objeto ou um push-in. É a trava que impede o
defeito do Short reprovado (bloco 2 parado por 16–19 s).

### 6.9 Layout de arquivos e funções

```
robots/animacao2d/
├── __init__.py
├── rig.py            # Rig: carrega rig.json, resolve pivôs, interpola keyframes (~200 linhas)
├── partes.py         # Desenha as partes vetoriais (PIL) → PNG com alfa, 1× por personagem (~300 linhas)
├── ciclos.py         # Ciclos prontos: respirar, falar, apontar, celebrar, pensar, susto, andar, piscar (~150 linhas)
├── expressoes.py     # 7 expressões a partir de olhos/boca/sobrancelha (~140 linhas)
├── lipsync.py        # Envelope RMS do WAV Kokoro → estados de boca (~60 linhas)
├── legendas.py       # Legenda palavra por palavra + destaque + slide (~150 linhas)
├── widgets.py        # Contador, timer, barra, gráfico, calendário, seta loop, pílula, chuva de partículas (~250 linhas)
├── transicoes.py     # Corte, wipe de barra, flash, pop/outBack, dip (~120 linhas)
├── camera.py         # Push-in, pan, parallax por camadas (~80 linhas)
├── cenarios.py       # 15 cenários (3 por nicho) em formas planas (~300 linhas)
├── gerar_cena.py     # Blocos do roteiro → cena.json (mapeamento §6.8) (~250 linhas)
├── render.py         # cena.json + WAV → frames PIL/OpenCV → FFmpeg MP4 1080×1920 30fps (~250 linhas)
└── medir_gap.py      # Checklist §8: mede um MP4 nosso contra as metas (~120 linhas)

assets/personagens/<canal>/rig.json        # pivôs, cores, escala, seed de piscar
assets/personagens/<canal>/partes/*.png    # geradas por partes.py (cache; não versionar à mão)
content/animacao2d/estilos.json            # paleta por canal, cor de destaque da legenda, cor do wipe
```

### 6.10 Ordem de implementação (Fase 1 — sem pular etapas)

1. **Partes + rig + 1 personagem** (Detetive Satiro): desenhar, posar, exportar 1
   frame. Critério de saída: o frame parece um chibi das referências, não um palito.
2. **Ciclos + expressões + lipsync:** 5 s de personagem falando (boca por envelope,
   piscar, 2 expressões). Critério: tira de 10 fps indistinguível em estrutura da
   tira `diag_ocq_boca.jpg`.
3. **Legenda palavra por palavra + pílula:** 1 bloco completo com narração Kokoro.
4. **Widgets (contador, barra, gráfico, timer, loop) + transições (wipe, flash, pop).**
5. **Cenários (3 por nicho) + câmera (push-in/parallax).**
6. **gerar_cena.py (blocos → cena.json) + render.py ponta a ponta:** 1 Short de 60 s
   no mistério. Medir com `medir_gap.py` (§8).
7. **Replicar nos outros 4 canais** (personagem + paleta + cenários + widgets do
   nicho). Cada canal = 1 personagem + 3 cenários + ajustes de legenda.
8. **Escala:** cache de partes, render em paralelo por plano, fila de geração
   massiva (ver §9). Só então medir o gap final e declarar a réplica.

---

## 7. Adaptação por canal — o mesmo formato, 5 peles (Fase 1)

O esqueleto é idêntico nos 5 (gancho 0–3 s, blocos numerados, personagem central,
legenda palavra por palavra, objeto animado por bloco, transição marcada, loop/CTA).
O que muda por canal — com a justificativa medida em `padroes-virais.md`:

| Canal | Duração | Ritmo | Legenda | Estrutura do Short | Gancho típico |
|---|---|---|---|---|---|
| **jhonatansatiro1** (Mistérios) | 60–120 s | 12–25 cortes/min; plano 2,4–5 s | Grande, palavra por palavra (formato réplica); números em destaque | 1 caso: pergunta → 3 pistas (documento legível ≥ 2 s) → resolução parcial + pergunta aberta | "O caso parecia encerrado. Mas…" + documento na tela |
| **jhonatan-diaadia** (Vlog) | 60–120 s (Short) | 6–8 takes; plano 5–10 s | **Menor, no rodapé** (o vlog viral usa legenda discreta — A-05/A-06) | 1 manhã: 6–8 takes cronológicos com hora na tela ("07:00"), música lo-fi, CTA de série ("amanhã tem mais") | Quarto arrumado + luz da manhã no frame 1 |
| **spot-the-glitch** (Glitches, en-US) | 47–60 s | 30–46 cortes/min; plano 1,3 s | **Gigante, 1 palavra por vez** (A-09) OU nenhuma (A-10) — nunca meio-termo | 1 glitch: setup ("look at…") → anomalia com **seta/círculo vermelho** → "real ou truque?" | Anomalia circulada no frame 1 |
| **constelacao-sistemica-terapia** (Constelação) | 60 s | 2–5 cortes/min (o mais lento); plano longo + legenda | **Amarela, palavra por palavra** (A-13) | 1 tese forte em 2ª pessoa + 1 exemplo concreto + pergunta SIM/NÃO | Tese contrária ("Você repete a história da sua mãe sem perceber") |
| **drama-shorts-play** (Mininovelas) | 48–62 s | **2–3 planos/min, takes de 20–30 s com push-in lento** (⚠️ C1: o playbook interno dizia 50–60 cortes/min — a evidência diz o oposto) | **Sem legenda queimada** (diálogo em balão); ou legenda de diálogo branca com contorno | 3 atos: humilhação → escalada → reviravolta; **cortar no clímax, "PARTE 2"** (A-21: 5,49 coment./1k) | Conflito já acontecendo no frame 1, sem apresentação |

**Tensões resolvidas (registradas, não escondidas):**
- **Mistério sem legenda?** Os 4 exemplos de mistério em `padroes-virais.md` são
  documentários longos sem legenda — formato diferente do Short animado. Na réplica
  do formato (Short animado tutorial), a legenda grande fica. Se o Analytics do
  canal mostrar que a legenda atrapalha o clima, vira ajuste de Fase 2.
- **Drama com corte rápido?** Não. O conflito C1 de `padroes-virais.md` §6 está
  resolvido aqui a favor da evidência: drama = plano longo + push-in + close no
  rosto. O motor suporta os dois regimes (§6.8); o gerador escolhe por nicho.
- **Vlog sem talking head?** Correto: o vlog viral não tem apresentador falando
  para a câmera. A personagem Jhona **age** (arruma a cama, faz matcha) em takes
  com texto de hora/atividade — não explica a rotina parada.

**Títulos (regra 8 de `padroes-virais.md`, mantida):** ≤ 50 caracteres, 1 palavra em
caixa alta, verbo de conflito ou número; **escritos para o vídeo, nunca cortados**
(o defeito dos títulos "…reais da" / "…até 60" da avaliação §7).

---

## 8. CHECKLIST DE PRECISÃO MÁXIMA — critérios mensuráveis da réplica

Um vídeo nosso só é "réplica no nível máximo" quando passa em TODOS os itens.
Medição: `robots/animacao2d/medir_gap.py` (reuso de `analyze_full.py`) + inspeção
visual de 1 contact sheet por vídeo. Metas = valores medidos nos 5 vídeos (§2).

### 8.1 Ritmo e movimento (medido por frame, 100% dos frames)

| # | Critério | Meta (medido nas referências) | Como medir | Gap hoje (Short reprovado) |
|---|---|---|---|---|
| M1 | Nenhum segundo parado | diff médio/segundo ≥ 1,5 em **100%** dos segundos; zero segundos com diff < 1,0 fora de transições | diff frame a frame (OpenCV) | **FALHA:** trecho parado 14–19 s no bloco 2 (diff < 2,0) |
| M2 | Movimento de fundo contínuo | diff médio global 2,3–3,9; fluxo óptico 0,30–1,16 px/frame | idem | FALHA: diff ~3–5 só no zoom; ~0 fora dele |
| M3 | Segmentos visuais | Plano médio 2,5–9,9 s conforme o nicho; plano máx. ≤ 21 s; **nenhum plano estático > 12 s sem movimento interno** | detecção de corte + duração de plano | FALHA: 4 segmentos em ~110 s (plano de ~27 s) |
| M4 | Transição marcada por seção | ≥ 1 transição visível (wipe/flash/pop) a cada 8–14 s | picos de diff + inspeção | FALHA: só o pulso do zoom |
| M5 | Troca de cor/cenário por bloco | ≥ 1 troca de paleta ou cenário por bloco; brilho médio varia ≥ 30 entre blocos | brilho/saturação por plano | FALHA: 2 layouts no vídeo inteiro |

### 8.2 Personagem (medido por inspeção + frames)

| # | Critério | Meta | Como medir |
|---|---|---|---|
| P1 | Personagem próprio presente | Herói chibi em ≥ 80% dos frames; 1 cor assinatura fixa o vídeo todo | contagem de frames com o personagem (amostra 1 fps) |
| P2 | Nunca congelado | ≥ 1 mudança de pose/gesto/expressão a cada 3 s | keyframes no `cena.json` + diff na região do personagem |
| P3 | Boca acompanha a fala | Boca aberta em ≥ 60% das janelas de 100 ms com RMS > 0,35; fechada em ≥ 80% das janelas com RMS < 0,15 | envelope RMS × estado da boca (tira de 10 fps) |
| P4 | Piscar | 1 piscar a cada 2,5–4,0 s | olhos fechados em ~4 frames por piscar |
| P5 | Expressão no beat | Troca de expressão ≤ 0,2 s após a palavra-chave; ≥ 3 expressões distintas por vídeo | `cena.json` × legenda |
| P6 | Sem deformação | Boca nunca rasga/estica; rosto idêntico ao asset fora da boca/olhos | comparação visual boca aberta × asset original |
| P7 | Entrada/saída | Entrada com pop (≤ 0,3 s); saída por corte/wipe — nunca caminhada para fora sem motivo | inspeção dos 15 primeiros e últimos frames do plano |

### 8.3 Legenda e texto (medido)

| # | Critério | Meta | Como medir |
|---|---|---|---|
| L1 | Cobertura | Legenda do 1º ao último frame; 1ª palavra em ≤ 0,3 s | cues × duração |
| L2 | Palavras por vez | 2–3 (ou 1 gigante no dado-chave); nunca frase inteira parada | contagem por cue |
| L3 | Sincronia | Palavra ativa aparece ≤ 0,1 s do seu `t0` no timing do Kokoro | `legenda.json` × `build_word_timings` |
| L4 | Destaque | ≥ 1 palavra de impacto por frase em cor de destaque | inspeção 1 fps |
| L5 | Pílula numerada | Presente em 100% dos blocos numerados, legível a 360×640 | inspeção 1 fps |
| L6 | Tamanho | Altura da legenda 7–10% de H; legível num celular (teste a 360 px de largura) | medição em pixels / H |

### 8.4 Estrutura e áudio (medido)

| # | Critério | Meta | Como medir |
|---|---|---|---|
| E1 | Gancho | Frase completa de conflito no frame 0; gancho fecha em ≤ 2,6 s | texto do bloco 0 + 1ª cue |
| E2 | Objeto por bloco | ≥ 1 objeto animado (contador/barra/gráfico/timer) por bloco | `cena.json` |
| E3 | Loop/CTA | Última imagem emenda na primeira (loop) OU CTA de 1 palavra no fim | inspeção frame 0 × frame final |
| E4 | Áudio | Silêncio total ≤ 5% da duração; média −16 a −24 dBFS; trilha contínua | RMS por 100 ms |
| E5 | Duração por formato | Tutorial 47–62 s; mistério 60–120 s; drama 48–62 s; glitch 47–60 s | ffprobe |
| E6 | Título | ≤ 50 chars, 1 palavra em caixa alta, escrito (não cortado) | texto do título |

### 8.5 Como medir o gap (procedimento)

1. Renderizar o Short candidato.
2. Rodar `medir_gap.py --video <mp4> --cena <cena.json> --ref <id>`: devolve uma
   tabela M1–M5, P1–P7, L1–L6, E1–E6 com PASS/FAIL e o valor medido.
3. Gerar o contact sheet de 1 fps e inspecionar P1/P5/L4/L5 visualmente.
4. **A réplica só é declarada no nível máximo quando todos os itens mensuráveis
   (M1–M5, L1–L3, E1, E4–E6) passam e nenhum item visual falha.** Um item visual
   que falha volta para a fila com o nome do plano e do segundo exato.

---

## 9. Veredito honesto — o que o motor atual alcança e o que falta

### 9.1 O que existe hoje (não recomeçar do zero)

- Kokoro TTS com **timings de palavra** (`robots/kokoro_tts.py`) — a base do
  lip-sync por envelope e da legenda palavra por palavra. **Pronto.**
- Blocos tipados do roteiro (`gancho, definicao, agora, fato, cta`) e travas de
  idioma — a base do mapeamento bloco → cena. **Pronto.**
- Legenda queimada com destaque (`montar_legendas`, `_imagem_legenda`) — existe,
  mas renderiza sobre **card estático**; precisa virar o motor L1–L6 do §8.3.
- Kit viralstick: rig, poses, keyframes, `shots.json`, `three-kit`, mix de áudio.
  **Pronto como referência/arquitetura.**
- Node v24, FFmpeg, OpenCV, PIL: toolchain completa instalada nesta VM.

### 9.2 O que NÃO existe (o gap real — tudo a construir, §6.10)

- Nenhum personagem por partes, nenhum rig, nenhuma pose, nenhuma expressão.
- Nenhum keyframe de cena, nenhum gerador bloco → cena.
- Nenhum lip-sync por envelope (o que existe é o warp que **deforma** a boca).
- Nenhuma transição além de corte/Ken Burns; nenhum wipe, flash, pop.
- Nenhum widget animado (contador, timer, gráfico, barra, loop).
- Nenhum cenário por nicho; nenhum push-in/parallax além de Ken Burns.
- Nenhum medidor de gap (o quality gate atual mede proxies e **não bloqueia** —
  notas 75–81 publicadas com mínimo 95; ver avaliação §8).
- **O motor atual NÃO alcança o nível das referências.** Afirmar o contrário seria
  repetir o erro da bateria: publicar sabendo que falta material. O desenho acima
  é o que falta construir — estimado em ~1.500–1.800 linhas + assets.

### 9.3 Viabilidade nesta VM (CPU, sem GPU, sem rede de modelos)

| Item | Viável? | Por quê |
|---|---|---|
| Render 2D PIL/OpenCV 1080×1920 @ 30 fps | **Sim** | Composição por partes com afim: ~15 partes × 1–3 ms ≈ 20–45 ms/frame → Short de 60 s (1.800 frames) em **1–3 min** por vídeo, 1 núcleo. Paralelizar por plano reduz linearmente. |
| Geração massiva (1 Short por canal por dia) | **Sim** | 5 vídeos/dia ≈ 5–15 min de render total; o gargalo é o TTS Kokoro (CPU, ~1–2 min por narração), não o desenho. Fila + cache de partes resolve. |
| Render via Chromium (`render.mjs`) em massa | **Não recomendado** | Captura frame a frame no navegador: ~2–5 fps → 6–15 min por Short + instabilidade. Usar só para protótipo/QC. |
| 3D voxel estilo Plupinho (`k4ru`) | **Parcialmente** | O `three-kit` do viralstick renderiza low-poly 3D no Chromium — funciona, mas é o caminho mais lento e o mais distante do 2D. **Fora da Fase 1:** a réplica 2D do formato de `k4ru` (apresentador + celular gigante + multidão em 2D) entrega o mesmo formato sem o voxel. Voxel 3D real fica para a Fase 2, se o Analytics pedir. |
| Lip-sync por fonema/visema | **Não necessário** | As referências usam boca 2-estados por envelope. Visema seria "fazer diferente" — e mais caro — sem ganho medido. |
| Áudio/música | **Sim** | Kokoro local + música gerada local (`viralstick/audio/music.py`) + mix a −14 LUFS, tudo offline. |

---

## 10. FASE 2 — NÃO FAZER AGORA (diferenciais listados, fora do motor da Fase 1)

Estes itens foram identificados durante a análise, mas **não entram no motor da
Fase 1**. A ordem é: primeiro a réplica no nível máximo (§8 com tudo PASS), depois
os diferenciais. Não inverter.

1. **Voxel 3D real** (reproduzir o `k4ru` em 3D, não em 2D adaptado) via
   `three-kit` — custo alto, render lento, sem evidência de que o público dos 5
   nichos prefira voxel a chibi 2D.
2. **Interatividade real** (enquetes na tela, "escolha o final", episódios com
   votação nos comentários): depende de dados do Analytics e de decisão editorial —
   não é formato, é produto.
3. **Variações criativas de formato** (personagem que caminha pelo cenário, cenas
   com 2 heróis conversando fora do drama, câmera com tremor cinematográfico):
   tudo que é "diferente das referências" espera a réplica estar pronta.
4. **Legenda adaptativa por Analytics** (tirar a legenda grande do mistério se os
   dados mostrarem que atrapalha o clima): decisão com dados, não com gosto.
5. **Novos personagens por temporada** (troca de roupa/cabelo por arco): só depois
   que o elenco base estiver consolidado e reconhecível.
6. **Render 3D realista / novela 3D** (o caminho `robots/gerar_catalogo_completo_3d_realista.py`,
   hoje desativado): fora do escopo 2D; não reativar sem decisão separada.

---

## Anexo — arquivos e evidências desta análise

- Vídeos, frames (10.307), áudio, métricas JSON, contact sheets, tiras de
  diagnóstico, script de análise: `~/workspace/animacao2d_ref/` —
  `<id>.mp4`, `<id>/frames/f%06d.jpg`, `<id>/audio/audio.wav`,
  `<id>/metrics.json`, `<id>/sheet_N.jpg`, `diag_*.jpg`, `analyze_full.py`.
  Venv: `~/workspace/.venv-anim2d` (yt-dlp, opencv, pillow).
- Metadados (título, canal, views, likes): coletados com `yt-dlp --dump-json`
  em 2026-12-06 (valores mudam com o tempo).
- Documentos incorporados: `docs/padroes-virais.md`, `docs/avaliacao-shorts-2026-12-06.md`.
- Kit avaliado: `viralstick/skills/make-2d-video/` (`SKILL.md`,
  `references/{engine-api,style-bible,story-breakdown,render-qc,install}.md`) e
  `viralstick/engine/*.js`, `viralstick/tools/*`, `viralstick/examples/reaction-time/`.
- Pipeline atual consultado: `robots/kokoro_tts.py` (timings de palavra),
  `robots/shorts_regras.py` (blocos tipados, legendas), `content/canais.json`
  (5 canais, idiomas, vozes), `robots/avatar_falante.py` (warp a NÃO reutilizar).
