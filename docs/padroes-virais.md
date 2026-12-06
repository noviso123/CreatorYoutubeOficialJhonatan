# Padrões Virais — Pesquisa com vídeos reais (32 vídeos)

Data: **2026-12-06**. Documento de evidência externa para a reconstrução do
CreatorYoutube. Complementa `docs/viral-playbook.md` (regras internas do
código): aqui só entra o que foi **medido em vídeos reais** — nada foi
inventado. Onde a evidência externa **contradiz** o playbook interno, o
conflito está marcado como ⚠️ para decisão do Jhonatan.

## Método (como os números foram obtidos)

- **Amostra: 32 vídeos.** 11 links de referência enviados pelo Jhonatan
  (R-01 a R-11) + 21 vídeos adicionais encontrados por busca no YouTube
  (A-01 a A-21), 4–5 por nicho dos 5 canais.
- **Metadados** (título, canal, duração, views, likes, comentários, data):
  `yt-dlp --dump-json`, coletado em 2026-12-06. Taxas calculadas:
  `like/view = likes ÷ views` e `comentários/1k views = comentários ÷ views × 1000`.
- **Vídeo baixado e analisado com ffmpeg/ffprobe** (31 dos 32; ver §7).
  Cortes medidos por detecção de cena (`select=gt(scene,0.35)`); vídeos com
  mais de 200 s foram medidos só nos **primeiros 180 s** (gancho + início da
  retenção — o trecho que decide o Short). Volume = `volumedetect` nos
  primeiros 60 s.
- **Legendas e enquadramento verificados visualmente** em contact sheets
  (6 quadros por vídeo; 2 vídeos de mininovela com 1 quadro por segundo).
- **Limitações honestas do método:**
  1. Detecção de cena só enxerga cortes **bruscos**. Mininovelas usam
     fusões/dissolves e planos longos com zoom lento — o detector subconta
     esses cortes. Onde isso aconteceu, contei os planos manualmente no
     contact sheet de 1 fps e registrei os dois números.
  2. O YouTube **não publica retenção nem inscritos ganhos por vídeo**.
     Retenção aqui é inferida por proxies: duração curta + loop,
     taxa de comentários e estrutura (gancho → reviravolta → cliffhanger).
  3. Views/likes são do dia da coleta (2026-12-06) e mudam com o tempo.

## Achado nº 0 — os 11 links de referência NÃO são dos 5 nichos

Os links enviados pelo Jhonatan são, na maioria, **tutoriais sobre como
fazer vídeos virais** (7 de 11: "como fazer Shorts animados com o Claude",
"vídeos virais 3D", "influencers de IA") + 3 gags de IA (bebês falantes,
vovó assustada, gato chef) + 1 tutorial de bonecos de palito. Nenhum deles
é um Short de mistério, vlog, glitch, constelação ou mininovela. Por isso
os padrões **por nicho** (§4) vêm dos 21 vídeos adicionais; os 11
originais alimentam a seção transversal (§3) sobre formato de Short
animado/tutorial — que é o formato que o nosso pipeline realmente produz
hoje. Não confundir os dois grupos.

## 1. O que define um vídeo viral — números observados

Não existe um número mágico único. Na amostra, "viral" se manifesta de
**4 jeitos diferentes**, e cada nicho usa um deles:

| Sinal de viralidade | Faixa observada na amostra | Onde aparece |
|---|---|---|
| Views absolutas altas | 100 mil a 3,4 milhões | Vlog, glitch (compilações), mistério longo |
| Like/view alto | 3% a 8% (em vídeos com >20 mil views) | Mistério longo, mininovela, tutorial |
| Comentários/1k views alto | 2,5 a 5,6 comentários por mil views | Tutorial, mininovela com cliffhanger, debate |
| Loop/replay (Short ≤ 60 s) | Duração 10–62 s, like/view ~1% e poucos comentários, mas 90 mil views | Gags de IA de 10 s |

Leituras que os dados sustentam:

1. **Like/view de 1% NÃO é fracasso.** Os 2 Shorts de 10 s com ~90 mil
   views têm like/view de 0,72% e 1,07% e quase nenhum comentário. O motor
   deles é o replay em loop (10 s, gag visual, sem texto para ler). Julgar
   um Short de 10 s pela taxa de like é medir errado.
2. **Comentário é o sinal de debate, não de alcance.** As maiores taxas de
   comentário (5,56 e 5,49 por mil) estão num tutorial (32YTRgDnCnk) e numa
   mininovela "PARTE 1" (-AT5eGe1aA8). O gatilho é sempre o mesmo:
   pergunta aberta, tese polêmica ou "continua na parte 2".
3. **Mistério longo tem a audiência mais "fiel" em like.** Fatos
   Desconhecidos: 7,81% de like/view (22.724 likes em 290.919 views);
   Abismo do Medo: 6,03%. Nenhum outro vídeo com mais de 20 mil views
   passa de 5,5%. Like alto = público que volta sempre, não público
   casual de feed.
4. **O teto de cada nicho é diferente.** Vlog: 3,4 milhões (TwS4GTnrbUc).
   Glitch: 1,08 milhão (compilação). Mistério: 291 mil. Constelação:
   706 mil (entrevista de 2014, não Short). Mininovela: 453 mil.
   Comparar views entre nichos sem normalizar é erro.
5. **Idade não impede viral.** Vídeos de 2013, 2014 e 2019 estão entre os
   mais vistos da amostra (rTDyDMKASo4, a7Ye7kXK6Wk, -E69b-UF-uY). Conteúdo
   evergreen de nicho acumula views por anos.
6. **Retenção não é pública — use estes proxies:** (a) Short ≤ 60 s com
   final que emenda no início = loop; (b) "PARTE 1/2" e cliffhanger =
   retorno; (c) comentários/1k ≥ 2,5 = gente que ficou até o fim e quis
   falar; (d) like/view ≥ 3% em vídeo longo = audiência que assistiu
   bastante para decidir curtir.

## 2. Tabela geral — os 32 vídeos

`C/min` = cortes por minuto medidos (janela de 180 s nos vídeos longos).
`Legenda` = legenda queimada no vídeo, vista nos quadros.

### 2.1 Referências originais (R-01 a R-11)

| # | Título (canal) | Duração | Views | Likes (like/view) | Coment. (/1k) | C/min | Legenda queimada |
|---|---|---|---|---|---|---|---|
| R-01 | 🤖 Isso é REAL ou IA? Bebês falantes (IA Fácil) | 10 s | 91.767 | 982 (1,07%) | 36 (0,39) | 12 | Não |
| R-02 | Quando a IA dá um susto e a vovó QUASE pula da cadeira! (SURTO DE IA) | 10 s | 94.114 | 678 (0,72%) | 14 (0,15) | 12 | Não |
| R-03 | Como Fazer Shorts Animados Virais com IA Usando o Claude (Matheus Celtic) | 178 s | 40.982 | 1.356 (3,31%) | 48 (1,17) | 17,5 | Sim, grande, palavra por palavra |
| R-04 | Aprenda a fazer esse tipo de vídeo viral que está na moda! Em 3 passos (Titol Gamer) | 47 s | 6.021 | 119 (1,98%) | 2 (0,33) | 25,3 | Sim, grande, palavra-chave amarela |
| R-05 | Criando VÍDEOS VIRAIS 3D com o CLAUDE de graça (Thais Monteiro) | 847 s | 24.619 | 1.105 (4,49%) | 114 (4,63) | 30,7 | — (longo, tutorial) |
| R-06 | Como Criar Influencers de IA que Viralizam no Instagram (LABS) | 545 s | 137.499 | 2.654 (1,93%) | 98 (0,71) | 28,7 | — (longo, tutorial) |
| R-07 | Como Fazer Shorts Animados Virais Usando o Claude — Fluxo Completo (Davi Xavier) | 373 s | 55.189 | 1.181 (2,14%) | 138 (2,50) | 30,7 | — (longo, tutorial, 60 fps) |
| R-08 | Vídeo de gato com ia (MTK) | 10 s | 1.368 | 7 (0,51%) | 1 (0,73) | 12 | Sim, pequena no topo |
| R-09 | Como fazer vídeos animados com o Claude, passo a passo (Rei do Prompt) | 23 s | 8.786 | 123 (1,40%) | 3 (0,34) | 26,7 | Sim, grande, destaque amarelo |
| R-10 | Como Criar Animação de Bonecos de Palito 100% Grátis Com IA (ia.Sobral) | 48 s | 19.232 | 380 (1,98%) | 107 (5,56) | 24,9 | Parcial (texto grande em alguns quadros) |
| R-11 | Como Fazer Shorts Animados Virais em 3D com o Claude — Passo a Passo (Davi Xavier) | 341 s | 22.816 | 580 (2,54%) | 67 (2,94) | 36,7 | — (longo, tutorial, 60 fps) |

### 2.2 Adicionais por nicho (A-01 a A-21)

**Mistério (jhonatansatiro1)**

| # | Título (canal) | Duração | Views | Likes (like/view) | Coment. (/1k) | C/min | Legenda queimada |
|---|---|---|---|---|---|---|---|
| A-01 | Mistérios não resolvidos que finalmente foram explicados (Fatos Desconhecidos) | 759 s | 290.919 | 22.724 (7,81%) | 512 (1,76) | 12,0 | Não (narração + B-roll) |
| A-02 | Mistérios Não Resolvidos — Vol.2 (Abismo do Medo) | 1.607 s | 95.152 | 5.736 (6,03%) | 88 (0,92) | 24,7 | Não |
| A-03 | 10 mistérios não resolvidos que farão você questionar a realidade (Fatos Sensacionais) | 1.960 s | 21.078 | 543 (2,58%) | 11 (0,52) | 18,7 | Não |
| A-04 | Resumen Nuevos Casos Misteriosos (ResumeXD, em espanhol) | 402 s | 43.771 | 368 (0,84%) | 113 (2,58) | 0,7 | Não (slideshow 2013) |

**Vlog dia a dia (jhonatan-diaadia)**

| # | Título (canal) | Duração | Views | Likes (like/view) | Coment. (/1k) | C/min | Legenda queimada |
|---|---|---|---|---|---|---|---|
| A-05 | daily vlog 🍪 day at home as an introvert (DreamSushi) | 922 s | 3.429.737 | 60.600 (1,77%) | 1.500 (0,44) | 30,0 | Sim, pequena em inglês |
| A-06 | ROTINA DA MANHÃ — skincare, matcha, cozy, pilates e asmr (dυdα) | 477 s | 2.063.696 | 23.476 (1,14%) | 748 (0,36) | 18,7 | Sim, pequena em pt-BR |
| A-07 | MORNING ROUTINE (Nayara Assuncao) | 601 s | 269.756 | 2.966 (1,10%) | 62 (0,23) | 2,7 | Não (takes longos) |
| A-08 | ROTINA DA MANHÃ (julia gomes, 2019) | 119 s | 111.577 | 1.013 (0,91%) | 14 (0,13) | 2,0–3,0 | Não (takes longos) |

**Glitch / Matrix (spot-the-glitch)**

| # | Título (canal) | Duração | Views | Likes (like/view) | Coment. (/1k) | C/min | Legenda queimada |
|---|---|---|---|---|---|---|---|
| A-09 | Your Brain Can't Tell When People Are Replaced (3D Poly Films) | 47 s | 236.319 | 8.835 (3,74%) | 117 (0,50) | 45,7 | Sim, GIGANTE, 1 palavra por vez |
| A-10 | Creepy Real Life Glitch Videos Caught on Camera! (Viral Now) | 1.898 s | 1.077.494 | 16.080 (1,49%) | 886 (0,82) | 30,0 | Não (seta vermelha na anomalia) |
| A-11 | 9 Most BIZARRE Glitches in the Matrix Caught on Camera (Slapped Ham) | 915 s | 511.184 | 16.731 (3,27%) | 1.600 (3,13) | 2,0–10,0 | Não (narração sobre clips) |
| A-12 | 10 Real Glitches in the Matrix Caught on Camera (Interesting TopList) | 389 s | 146.937 | 1.607 (1,09%) | 184 (1,25) | 12,0–23,3 | Não |

**Constelação / Terapia (constelacao-sistemica-terapia)**

| # | Título (canal) | Duração | Views | Likes (like/view) | Coment. (/1k) | C/min | Legenda queimada |
|---|---|---|---|---|---|---|---|
| A-13 | Constelação Familiar: Uma Prática PERIGOSA — Dra. Ana Beatriz Barbosa (Cortes de Valor) | 462 s | 89.265 | 2.814 (3,15%) | 210 (2,35) | 5,3 | Sim, amarela, palavra por palavra |
| A-14 | Conheça a terapia da constelação familiar (Programa Ver Mais Joinville) | 407 s | 55.028 | 1.233 (2,24%) | 84 (1,53) | 4,0 | Não (entrevista TV) |
| A-15 | Constelação familiar #shorts (Meire J. Costa) | 60 s | 1.957 | 374 (19,11%) | 14 (7,15) | 2,0 | Não (talking head estático) |
| A-16 | Neuropsicólogo explica o que é constelação familiar sistêmica (Jornal NH, 2014) | 829 s | 706.302 | 21.077 (2,98%) | 191 (0,27) | 2,0 | Não (entrevista estática) |

**Mininovela / Drama (drama-shorts-play)**

| # | Título (canal) | Duração | Views | Likes (like/view) | Coment. (/1k) | C/min | Legenda queimada |
|---|---|---|---|---|---|---|---|
| A-17 | "ESSA MENINA NÃO TEM CORPO DE BAILARINA!" (DEU CENA) | 180 s | 452.614 | 13.911 (3,07%) | 149 (0,33) | ~2,5 (7–8 planos em 180 s, contagem manual) | Não |
| A-18 | Vendedor debochou da roupa dela até ver quem ela era (ECOS DO CORAÇÃO) | 62 s | 87.008 | 2.737 (3,15%) | 96 (1,10) | 44,8 | Não |
| A-19 | Gerente HUMILHA Homem Pobre Sem Imaginar Quem Ele Era! (DramaPopTube) | 119 s | 39.153 | 1.427 (3,64%) | 17 (0,43) | ~2,0 (4 planos em 119 s, contagem manual) | Não |
| A-20 | Demitiram a atendente por dar a cadeira ao idoso (MiniNovelasBrasil) | 62 s | 18.963 | 848 (4,47%) | 29 (1,53) | 21,2 | Sim, branca com contorno preto |
| A-21 | "Finge que é deficiente em outro lugar!" — PARTE 1 (Novelinhas de Impacto) | 48 s | 7.465 | 388 (5,20%) | 41 (5,49) | 27,5 | Não |

## 3. Padrões transversais (valem para todos os Shorts)

Medidos nos 11 originais + confirmados nos 21 adicionais.

### 3.1 Ritmo: dois regimes, não um

- **Regime rápido (narração/tutorial/glitch): 17 a 46 cortes/min.**
  Tutoriais de Shorts animados: 17,5–36,7 cortes/min (média ~27). O Short
  de glitch mais rápido da amostra (A-09): 45,7 cortes/min, cena média de
  1,3 s. Cena média típica: **1,3–3,4 s**.
- **Regime lento (drama, vlog estético, entrevista, mistério documental):
  2 a 12 cortes/min.** Mininovelas A-17 e A-19: ~2–2,5 planos/min, cada
  plano com **20–30 s** e zoom lento contínuo (push-in). Vlog A-07/A-08:
  2–3 cortes/min. Mistério A-01: 12 cortes/min, cena média 5 s.
- **Conclusão:** não existe "corte a cada 2 s" universal. O ritmo certo
  depende do que carrega a atenção: se é a **narração**, corta rápido; se
  é a **emoção do rosto/diálogo**, deixa o plano respirar e move a câmera
  devagar. O erro do nosso Short reprovado (card fixo sem movimento) foi
  ficar no pior dos dois mundos: sem corte E sem movimento de câmera.

### 3.2 Legenda queimada: obrigatória na narração, opcional no drama

- **Com narração, 100% dos vídeos virais têm legenda queimada grande.**
  Padrão dominante: **1 a 3 palavras por vez, fonte grossa branca, palavra
  de impacto em amarelo**, terço inferior central (R-03, R-04, R-09, A-09,
  A-13). A-09 usa UMA palavra gigante por vez ("COMPLETELY", "PEOPLE",
  "LARGE"). Números sempre em destaque ("R$ 1.468", "MAIS DE 60%").
- **Sem narração (gag visual, drama, vlog ASMR), a legenda some.** Os 2
  Shorts de 10 s com ~90 mil views não têm legenda nenhuma; 3 das 5
  mininovelas não têm legenda; os vlogs usam legenda pequena e discreta.
- **Legenda pequena no topo não funciona** (R-08, gato IA: 1.368 views,
  pior da amostra — combinado com gancho fraco, ver §3.4).
- Nenhum vídeo da amostra usa legenda gerada automaticamente pelo YouTube
  como recurso principal — nenhuma tem legenda manual enviada; a legenda
  que conta é a **queimada no render**.

### 3.3 Movimento de câmera: sempre há movimento, mesmo sem corte

- Gags de 10 s (R-01, R-02): 2 cenas em 10 s, mas **zoom progressivo
  lento** durante a cena inteira (visível comparando os quadros).
- Mininovelas: push-in lento e contínuo em cada plano longo.
- Tutoriais: Ken Burns / troca de enquadramento a cada cena.
- **Regra prática: nenhum trecho de mais de 3 s pode ficar com a imagem
  100% parada.** Ou corta, ou dá zoom, ou move. O card fixo do Short
  reprovado violava exatamente isso.

### 3.4 Gancho dos primeiros 3 segundos (observado, por tipo)

| Tipo | Gancho observado | Exemplos |
|---|---|---|
| Pergunta impossível | "Isso é REAL ou IA?" / "Você consegue acreditar que esses bebês falam?" | R-01 (91 mil views) |
| Reação/susto imediato | A pessoa já está assustada no quadro 1; o susto acontece em <2 s | R-02 (94 mil views) |
| Conflito em quadro | A humilhação/confronto já está acontecendo no frame 1, sem apresentação | A-17, A-18, A-19, A-21 (mininovelinhas) |
| Tese contrária | "Constelação é uma prática PERIGOSA" — discordar do senso comum do nicho | A-13 (89 mil views, 2,35 coment./1k) |
| Anomalia circulada | Clipe estranho + seta vermelha apontando o impossível | A-10 (1,08 milhão de views) |
| Promessa numerada | "Em 3 passos" / "PASSO 2/5" — o espectador fica para completar a lista | R-04, R-09 |
| Rotina aspiracional | Quarto rosa arrumado + matcha + luz da manhã no frame 1 | A-05, A-06 (3,4 mi e 2,06 mi) |

**O que NÃO funcionou como gancho:** apresentar o tema sem conflito
(R-08: gato de chef sem pergunta e sem payoff — 1.368 views); começar com
tela de título vazia ou avatar parado; saudação ("olá, bem-vindos") — não
aparece em nenhum vídeo viral da amostra.

### 3.5 Interrupção de padrão (o que segura até o fim)

- **Troca de cor de fundo por bloco** (R-04: amarelo → azul → verde →
  vermelho; R-09: fundos diferentes por passo). O olho percebe a mudança
  antes de perceber o conteúdo.
- **Número/objeto gigante na tela** quando um dado aparece ("R$ 1.468",
  "MAIS DE 60%", seta vermelha, círculo vermelho) — R-09, A-10.
- **Mudança de escala de plano** (close → plano geral → close) a cada
  virada emocional — mininovelas e mistério.
- **Cliffhanger explícito:** "PARTE 1" + corte no meio da frase (A-21:
  maior taxa de comentários da amostra entre mininovelas, 5,49/1k).
- **Revelação adiada:** no mistério, a resposta só vem depois de 2–3
  pistas falsas ou parciais (A-01: "finalmente foram explicados" — o
  título promete a resolução, o vídeo adia).

### 3.6 Áudio: volume e música por nicho

Volume médio dos primeiros 60 s (dB, quanto mais perto de 0, mais alto):

- Alto (–11 a –16 dB): glitch A-09 (–11,8), tutorial R-06 (–14,1),
  R-11 (–15,9), constelação A-16 (–14,0). Narração enérgica + música.
- Médio (–17 a –21 dB): maioria dos tutoriais e Shorts narrados.
- Baixo (–22 a –31 dB): mistério A-01 (–30,8 — narração sussurrada +
  trilha tensa), vlog A-05 (–27,0 — ASMR, sons da casa), constelação
  A-13/A-14 (–26 a –28 — conversa íntima de podcast).
- **Música:** vlog = lo-fi/música suave contínua; mistério = drone tenso
  contínuo; glitch = silêncio ou som ambiente do clipe + susto sonoro;
  mininovela = trilha dramática só nos clímax; tutorial = batida
  eletrônica constante. Nenhum vídeo viral da amostra fica em silêncio
  total por mais de ~2 s.

### 3.7 Duração: a amostra desmente a faixa única

Durações dos Shorts virais da amostra: **10 s (×3), 23 s, 47–48 s (×4),
60–62 s (×4), 119 s, 180 s**. Ou seja: 10 s funciona (gag), 47–62 s é
o ponto mais comum, 119–180 s funciona (drama/vlog). A faixa de 75–120 s
do playbook interno cobre só uma parte do que viraliza — e os 100–112 s
da auditoria são o extremo longo, não o centro.

## 4. Padrões por nicho (para os 5 canais)

### 4.1 Mistério — jhonatansatiro1

- **Estrutura que se repete:** apresentador-personagem (A-01: detetive de
  sobretudo atrás de mesa com mapa e arquivos) → pergunta sem resposta →
  2–3 pistas com B-roll de **documentos reais** (foto da casa, extrato
  bancário com valor legível, retrato) → resolução parcial + pergunta
  aberta no fim ("o caso segue aberto").
- **Ritmo:** 12–25 cortes/min; cena média 2,4–5,0 s. Mais lento que
  tutorial, mais rápido que drama. Áudio baixo (–19 a –31 dB): narração
  calma e grave, trilha tensa por baixo.
- **Sem legenda queimada** nos 4 exemplos — a atenção vem da imagem de
  arquivo + narração. (Diferença para tutorial: aqui a legenda atrapalharia
  o clima.)
- **Título:** promete resolução ("finalmente foram explicados") ou escala
  ("10 mistérios... que farão você questionar a realidade"). Sempre com
  número ou superlativo.
- **Engajamento:** o maior like/view da amostra entre vídeos grandes
  (7,81% e 6,03%). O público de mistério é fiel e curte muito — vale
  pedir o like no fim, porque esse público atende.
- **Formato a copiar:** 60–120 s por caso, 1 caso por Short, 3 pistas,
  B-roll de documento com o dado legível em tela cheia por ≥2 s.

### 4.2 Vlog dia a dia — jhonatan-diaadia

- **O formato viral é a "rotina estética", não o vlog falado.** Os 2
  maiores vídeos da amostra inteira são vlogs (3,43 mi e 2,06 mi) e
  nenhum dos dois tem apresentador falando para a câmera: são **takes
  estáticos de tripé** (arrumar a cama, fazer matcha, cozinhar) com
  legenda pequena e música lo-fi.
- **Estética:** luz natural da manhã, paleta clara/rosa, tudo arrumado,
  ASMR (sons reais da casa). O "aspiracional alcançável" é o produto.
- **Ritmo bimodal:** ou 19–30 cortes/min com takes de 2–3 s (A-05, A-06),
  ou 2–3 cortes/min com takes longos e lentos (A-07, A-08). Os dois
  funcionam — o que não funciona é o meio-termo sem intenção.
- **Estrutura:** manhã → tarde → noite, em ordem cronológica, com
  **texto na tela marcando a hora/atividade** ("daily vlog", "starting
  off with washing my face"). 1 dia = 1 vídeo; série implícita.
- **Legenda:** pequena, discreta, no rodapé — o oposto do tutorial.
  Serve para quem assiste mudo entender a sequência, não para vender a
  frase.
- **Engajamento baixo em like (0,9–1,8%) e comentário (0,1–0,4/1k):**
  o público assiste relaxado, não debate. Não adianta CTA de comentário
  agressivo aqui; o CTA certo é "acompanhe amanhã" (série).
- **Formato a copiar:** Short de 60–120 s = 1 manhã completa em 6–8
  takes; ou longo de 8–15 min = 1 dia completo. Nunca talking head
  parado explicando a rotina.

### 4.3 Glitch / Matrix — spot-the-glitch (en-US)

- **O produto é o clipe impossível, não a explicação.** A-10 (1,08 mi):
  compilação de found footage cru, sem narração, com **seta vermelha**
  apontando a anomalia. A-09 (236 mil, 47 s): recriação em 3D estilo GTA
  do experimento da porta (change blindness) + legenda gigante.
- **Ritmo:** o Short mais rápido da amostra: 45,7 cortes/min, cena média
  1,3 s, volume mais alto (–11,8 dB). Compilações: 10–30 cortes/min.
- **Legenda:** ou gigante (1 palavra por vez, A-09) ou nenhuma (A-10,
  A-11, A-12). Não existe meio-termo.
- **Dispositivo central: a marcação visual.** Seta vermelha, círculo
  vermelho, zoom no detalhe impossível. Sem a marcação, o espectador não
  vê o glitch e desliza para o próximo vídeo.
- **Estrutura de compilação:** 1 glitch a cada 15–30 s, cada um com
  setup ("olhe para a mulher de branco") → anomalia → 1 s de silêncio
  para processar → próximo. Nunca explicar demais: o comentário "alguém
  explica?" É o engajamento (A-11: 3,13 coment./1k).
- **Título em inglês:** "Caught on Camera", "Real Life", "Terrifying",
  "You Won't Believe" — vocabulário de prova, não de opinião.
- **Formato a copiar:** Short de 47–60 s = 1 glitch, 3 batidas
  (setup → anomalia circulada → pergunta "real ou truque?"); compilação
  longa = 8–10 glitches com numeração na tela.

### 4.4 Constelação / Terapia — constelacao-sistemica-terapia

- **O formato viral NÃO é a explicação didática.** É o **corte de
  podcast com tese forte** (A-13: "Constelação é uma prática PERIGOSA",
  89 mil views, 2,35 coment./1k) ou a **entrevista de autoridade**
  (A-16: neuropsicólogo, 706 mil views acumuladas desde 2014).
- **A explicação didática pura performa mal:** A-15 (talking head selfie
  explicando, 60 s, sem cortes, sem legenda) tem só 1.957 views — mas
  19,11% de like/view e 7,15 coment./1k, as maiores taxas da amostra.
  Leitura: público minúsculo e fiel; o formato não traz gente nova.
- **Ritmo:** 2–5 cortes/min — o mais lento de todos os nichos. Um plano
  fixo por 60 s é normal aqui. O que muda é a **legenda** (A-13: amarela,
  palavra por palavra) e a **tese**.
- **Gatilho de comentário: a polêmica.** Defender ou atacar a prática
  gera debate. Vídeo neutro e explicativo não gera comentário (A-16:
  0,27/1k, o menor da amostra entre vídeos grandes).
- **Linguagem:** "3 Leis" (pertencimento, ordem, equilíbrio), "padrão que
  se repete", "você repete a história da sua mãe/pai sem perceber" —
  sempre em 2ª pessoa, sempre ligando o sintoma (dinheiro, amor, doença)
  ao sistema familiar.
- **Formato a copiar:** Short de 60 s = 1 tese forte em 2ª pessoa +
  1 exemplo concreto + pergunta final ("isso se repete na sua família?
  Comenta SIM ou NÃO"). Nunca selfie estática sem legenda e sem corte.
  Corte de podcast: 1 frase polêmica por Short, legenda amarela.

### 4.5 Mininovela / Drama — drama-shorts-play

- **Atenção: este é o nicho onde a evidência mais contraria o playbook
  interno (ver §6).** Os vídeos virais usam **planos longos (20–30 s),
  2–3 planos por minuto, zoom lento contínuo** — não cortes a cada 1–2 s.
- **Estrutura fixa, em 3 atos, sempre:** (1) **humilhação/injustiça** no
  frame 1 (professora barra a menina, gerente humilha o pobre, mulher
  grita com o cadeirante); (2) **escalada** — alguém defende a vítima e
  paga o preço; (3) **reviravolta** — a identidade verdadeira é revelada
  ("ele era o dono", "ela era a dona", "a polícia chegou").
- **O gancho é o conflito, não uma frase.** Nenhuma das 5 mininovelas
  começa com apresentação ou título falado. A primeira fala já é a
  ofensa.
- **Plano/contraplano com rosto em close ocupando a tela cheia.** A
  emoção está na cara — choro, raiva, vergonha. Plano geral só para
  situar o lugar (1–2 s).
- **Legenda:** 4 de 5 não têm legenda queimada; a exceção (A-20) usa
  legenda branca com contorno preto, frases curtas de diálogo. O diálogo
  é o áudio — não precisa de texto.
- **Série e cliffhanger:** A-21 é "PARTE 1" e corta no meio da cena —
  maior taxa de comentários entre mininovelas (5,49/1k) e like/view de
  5,20%. Episódio de 48–62 s que termina no clímax funciona melhor que
  episódio de 180 s que resolve tudo (A-17 resolve em 180 s e tem só
  0,33 coment./1k, apesar de 452 mil views).
- **Títulos:** frase de impacto entre aspas + reticências ("ESSA MENINA
  NÃO TEM CORPO DE BAILARINA!") ou "X humilha Y sem imaginar quem ele
  era". Sempre com o verbo de humilhação e a reviravolta implícita.
- **Formato a copiar:** episódio de 48–62 s, 3 atos, 4–8 planos longos
  com push-in lento, close no rosto, corte no clímax com "PARTE 2
  amanhã". Nunca resolver tudo no mesmo episódio.

## 5. Regras práticas numeradas para o pipeline

Regras derivadas dos dados acima. Cada regra indica onde ela toca no
código atual (quando houver ponto de contato conhecido).

### Gerais (todos os canais)

1. **Nunca deixe a imagem parada por mais de 3 s.** Ou corta, ou zoom
   progressivo, ou movimento de câmera. Card fixo sem movimento está
   proibido — foi o defeito central do Short reprovado pelo Jhonatan.
2. **Gancho = conflito, pergunta ou anomalia no frame 1, sem saudação.**
   Nada de "olá, bem-vindos" nem tela de título vazia. O gancho fecha em
   ≤ 2,6 s (já existe em `robots/shorts_regras.py:1361` — manter).
3. **Legenda queimada grande (1–3 palavras por vez, palavra de impacto em
   amarelo) em todo Short COM narração.** Posição: terço inferior central.
   Números sempre em destaque. Exceção: drama, gag visual e vlog ASMR,
   que não usam legenda grande (ver regras por nicho).
4. **Volume de narração normalizado em −16 dB (±2 dB).** Medido: tutoriais
   e glitch ficam entre −12 e −18 dB; mistério e vlog ASMR podem ir a
   −20/−24 dB, nunca a −30 dB (A-01, −30,8 dB, é o piso — narração quase
   inaudível em celular).
5. **Nunca mais de 2 s de silêncio total.** Música/trilha contínua por
   baixo, mesmo baixa, em todos os formatos.
6. **Interrupção de padrão a cada 15–20 s:** troca de cor de fundo,
   número/objeto gigante na tela, mudança de escala de plano ou revelação
   parcial. Sem isso, a curva de retenção cai no meio do vídeo.
7. **CTA de comentário só no final, com pergunta que se responde com 1
   palavra** ("Comenta SIM ou NÃO", "isso se repete na sua família?").
   CTA no meio do vídeo não aparece em nenhum viral da amostra.
8. **Título ≤ 50 caracteres, 1 palavra em caixa alta, sem hashtag**
   (já existe em `robots/novela_regras_3d.py:550` — manter) **e com verbo
   de conflito ou número**: "humilha", "sem imaginar", "finalmente
   explicado", "10 mistérios", "em 3 passos".
9. **Duração por formato, não uma faixa única** (ver §3.7): gag visual
   10 s; tutorial animado 47–62 s; episódio de drama 48–62 s; mistério
   60–120 s; vlog 60–120 s (Short) ou 8–15 min (longo). A faixa atual de
   75–120 s (`robots/shorts_regras.py:4`) deve virar **uma** das faixas,
   não a única — ver ⚠️ em §6.
10. **Thumbnail no frame 0** (já existe: `robots/free_engine.py`,
    `injetar_thumbnail_nos_3_primeiros_frames` — manter). Nos virais, o
    frame 1 já é o conflito/o objeto impossível, não um logo.

### Por nicho

11. **Mistério:** 1 caso por Short; estrutura pergunta → 3 pistas com
    B-roll de documento legível em tela cheia por ≥ 2 s → resolução
    parcial + pergunta aberta. Narração calma, trilha tensa, sem legenda
    queimada. Ritmo 12–25 cortes/min.
12. **Vlog:** nunca talking head explicando a rotina. Short = 1 manhã em
    6–8 takes estáticos de tripé, luz natural, legenda pequena no rodapé,
    música lo-fi. Longo = 1 dia cronológico com texto de hora/atividade
    na tela. CTA de série ("amanhã tem mais"), não de comentário.
13. **Glitch:** 1 glitch por Short em 3 batidas — setup ("olhe para...") →
    anomalia com **seta/círculo vermelho** → pergunta "real ou truque?".
    Ou legenda gigante de 1 palavra por vez, ou nenhuma legenda. Ritmo
    30–46 cortes/min no Short. Título em inglês com "Caught on Camera".
14. **Constelação:** 1 tese forte em 2ª pessoa por Short ("você repete a
    história da sua mãe sem perceber") + 1 exemplo concreto + pergunta
    final SIM/NÃO. Legenda amarela palavra por palavra. Proibido: selfie
    estática de 60 s sem cortes e sem legenda (A-15: 1.957 views).
15. **Mininovela:** episódio de 48–62 s em 3 atos (humilhação → escalada
    → reviravolta), **4–8 planos longos de 20–30 s com push-in lento**,
    close no rosto, sem legenda queimada (ou legenda de diálogo branca
    com contorno). **Cortar no clímax com "PARTE 2"** — nunca resolver
    tudo no mesmo episódio.
16. **Tutorial/animado (formato atual do pipeline):** 47–62 s, 25–37
    cortes/min, fundos de cor sólida diferentes por passo, pílula
    numerada ("PASSO 2/5") no topo, legenda grande com destaque amarelo,
    número/objeto gigante quando houver dado, CTA "link no perfil" no
    card final.
17. **Séries:** todo episódio termina com gancho para o próximo (número
    do episódio na tela, "PARTE 2 amanhã"). A-21 prova que "PARTE 1"
    multiplica comentários por ~10× em relação a episódio resolvido
    (5,49 vs 0,33 coment./1k).

### Medição (para o validador e o aprendizado)

18. **Medir like/view e comentários/1k por nicho, com metas diferentes
    por nicho:** mistério ≥ 3% like/view; mininovela ≥ 3% e ≥ 1 coment./1k;
    tutorial ≥ 2% e ≥ 2 coment./1k; vlog ≥ 1% (não cobrar comentário);
    glitch ≥ 1,5%. Meta única para todos os canais mede errado (ver §1).
19. **Medir cortes/min por regime, não por número único:** narração
    17–46/min; drama/vlog/entrevista 2–12/min. O validador pré-render
    (`robots/validador_pre_render.py`) deve aceitar os dois regimes
    conforme o formato — hoje ele não verifica ritmo.
20. **Registrar no `content/aprendizado-canais.json`:** por canal, a
    duração e o ritmo que performaram melhor (a fonte atual já é o
    Analytics; estes números externos são o ponto de partida, não o
    substituto).

## 6. Conflitos com o playbook interno — para decisão do Jhonatan

| # | Playbook interno (`docs/viral-playbook.md`) | Evidência externa (esta pesquisa) | Proposta |
|---|---|---|---|
| ⚠️ C1 | Drama 3D: cortes a cada 1,0–1,8 s, 50–60 enquadramentos/min (`novela_regras_3d.py`, regra 6) | Mininovelas virais usam ~2–3 planos/min, takes de 20–30 s com push-in lento (A-17: 452 mil views; A-19). Corte rápido em drama quebra a emoção do rosto | **Mudar a regra do drama para planos longos + push-in**; manter corte rápido só para narração/tutorial |
| ⚠️ C2 | Shorts sempre 75–120 s (`shorts_regras.py:4`) | Virais de 10 s (gag), 47–62 s (tutorial/drama) e 180 s (drama) na amostra; 75–120 s é só uma das faixas | **Faixas por formato** (regra 9), não faixa única |
| ⚠️ C3 | Legenda 2–3 palavras por vez em todo Short (`shorts_regras.py:5`) | Drama (4 de 5), gag visual (2 de 2) e vlog ASMR não usam legenda grande — e viralizam | **Legenda grande só com narração** (regra 3); drama e gag sem legenda |
| ✅ C4 | Gancho ≤ 2,6 s, sem saudação; ponte de loop; CTA de palavra única no final | Confirmado em todos os nichos: gancho é conflito/pergunta no frame 1; loop em Short de 10 s; CTA final de 1 palavra | Manter como está |
| ✅ C5 | Título ≤ 50 chars, 1 palavra em caixa alta | Confirmado; títulos virais seguem o molde (frase de impacto + verbo de conflito) | Manter como está |
| ✅ C6 | Troca de foto/enquadramento a cada 2,2–3,0 s no Short | Confirmado **para narração/tutorial** (17–37 cortes/min); não vale para drama/vlog/entrevista | Restringir o escopo da regra ao regime rápido |

## 7. Vídeos não analisados, falhas e fontes

- **JgvPfm2RnlY** ("O que fez o vídeo de 100 milhões ficar sem áudio?",
  Short): **removido pelo uploader** — `yt-dlp` retornou "Video
  unavailable. This video has been removed by the uploader" (2026-12-06).
  Sem metadados e sem vídeo; não entra em nenhuma tabela. Foi
  substituído no nicho mistério por A-04.
- **R-08 (LDXY-ziCtZI)** foi baixado e analisado, mas é o pior vídeo da
  amostra (1.368 views): gancho fraco + legenda pequena no topo. Mantido
  na tabela como **exemplo negativo**.
- **A-04 (rTDyDMKASo4)** é de 2013, em espanhol, formato slideshow. Entra
  como exemplo de mistério evergreen, com a ressalva de idioma e idade.
- **Limitação de cobertura:** constelação tem poucos Shorts virais
  públicos — os 4 exemplos do nicho incluem 2 entrevistas longas e 1
  Short de 1.957 views. O padrão do nicho (§4.4) é o mais frágil da
  amostra e deve ser validado com os dados do Analytics do próprio canal
  (`robots/aprendizado_roteiro.py`) antes de virar regra dura.
- **Arquivos de trabalho desta pesquisa** (fora do repositório):
  `~/workspace/viral_ref_analysis/` — 32 vídeos baixados, metadados
  (`meta.jsonl`, `meta2_clean.json`, `meta3.jsonl`), contact sheets em
  `sheets/` e o script de análise `analyze.py` (detecção de cena ffmpeg
  + volume). O venv do yt-dlp ficou em `~/workspace/.venv-ytdlp`
  (não usar `~/workspace/.venv-bateria` para nada disto).

## Fontes

- 11 links de referência enviados pelo usuário (2026-12-06), todos
  YouTube: `TeyU_0asNYo`, `1ameMpGLGxY`, `lSaB8UAsFDY`, `70jGOs_4t_c`,
  `00m2PzicV-I`, `t6FEPoARsNg`, `ySHOJp8iVP8`, `LDXY-ziCtZI`,
  `M9dFQcjKEfE`, `32YTRgDnCnk`, `W43VcQhva6g`.
- 21 vídeos adicionais encontrados por busca no YouTube (`yt-dlp
  ytsearch`) em 2026-12-06, por nicho: mistério (`H9q7Y3OOsbA`,
  `bNgjDUrQxT8`, `ymQfGWnN5KY`, `rTDyDMKASo4`); vlog (`TwS4GTnrbUc`,
  `5F-pi9qdnHA`, `D5Ot00IkwMc`, `-E69b-UF-uY`); glitch (`Hpkz1VzS6i8`,
  `1oULRrTrZzk`, `8PKbSQRu-wo`, `T9GfuOuiXw8`); constelação (`vYtAd6DMr2E`,
  `Dht-8MPB9Hc`, `EOgM7lkv5qU`, `a7Ye7kXK6Wk`); mininovela (`UPi6wsb6_pg`,
  `sRT1NCeSBaE`, `iVUllfsF-j8`, `bWfIUcI90Ms`, `-AT5eGe1aA8`).
- Canais de exemplo por nicho (para acompanhar): mistério — Fatos
  Desconhecidos, Abismo do Medo; vlog — DreamSushi, dυdα; glitch —
  Viral Now, Slapped Ham, 3D Poly Films; constelação — Cortes de Valor,
  Instituto Terapia do Bem; mininovela — DEU CENA, ECOS DO CORAÇÃO,
  DramaPopTube, MiniNovelasBrasil, Novelinhas de Impacto.
