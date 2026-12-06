# Avaliação dos 5 Shorts — bateria 06/12/2026

**Data da avaliação:** 06/12/2026 · **Avaliador:** subagente (análise dos renders locais + metadados no YouTube)
**Método:** ffprobe, volumedetect, silencedetect, detecção de cenas (ffmpeg `scene>0.4`),
extração de frames (1 a cada 5 s e 1 por segundo), comparação pixel a pixel entre
frames consecutivos, leitura dos frames (contact sheets), leitura de
`blocos_timing.json`, `legendas.srt`, `materiais/suficiencia.json`,
`youtube-metadata.json`, `youtube-publicado.json`, `avaliacao_qualidade.json` e
verificação ao vivo no YouTube via `robots/auditar_videos_canais.js`
(`videos.list` — título, privacidade e tags confirmados; duração confirmada pelo
ffprobe local, pois o script de auditoria não retorna `contentDetails`).
Nada foi publicado, nenhum push foi feito, `credentials/` não foi tocado.

**Veredito em uma frase:** os 5 vídeos são o mesmo template repetido — um card
estático de "dossiê" + um card estático de "ache o erro", com narração contínua e
rápida por cima — e o próprio pipeline sabia que faltava material
(`faltou_material: true` nos 5) e publicou assim mesmo.

## 1. Tabela-resumo

| Canal | Duração | Cenas (ffmpeg scene>0,4) | Materiais distintos no vídeo final | Trecho parado (dif. <2/s) | Avatar | Gancho (3 s) | Legendas | Áudio |
|---|---|---|---|---|---|---|---|---|
| jhonatansatiro1 — LOWKnLUuwbk | 104,6 s | 10 | 2 layouts (card enigma + card dossiê c/ avatar) | **00:20–00:36** (bloco 2, card enigma) + 00:00–00:03 | Presente, **deformado** (boca) | Frase cortada no meio ("…Mistérios não") sobre card estático de enigma | Queimadas, palavra por palavra, destaque amarelo; legíveis; sincronizadas | Narração contínua, 181 ppm, zero silêncio ≥0,5 s; média −15,8 dB, pico −0,9 dB |
| jhonatan-diaadia — s0OWqTkIWlE | 99,4 s | 8 | 2 layouts (enigma + dossiê, sem avatar, sem vídeo real) | **00:21–00:35** (bloco 2) + 00:00–00:03 | Ausente (`usar_avatar: false`) | Frase cortada ("…de Vlogs") sobre card de enigma | Idem; 227 cues | Contínua, 190 ppm, zero silêncio; média −15,6 dB |
| spot-the-glitch — 7pK5TXDppMU | 110,7 s | 4 | 2 layouts (enigma + dossiê, sem avatar) | **00:27–00:46** (bloco 2) + 00:00–00:03 | Ausente (`usar_avatar: false`) | Mistura PT/EN cortada ("Imagine this Responda rápido Glitches in real agora.") | Idem; 193 cues; **narração em português num canal en-US** | Contínua, 149 ppm, zero silêncio; média −15,4 dB |
| constelacao-sistemica-terapia — QX_sJrvf3j0 | 107,7 s | 6 | 2 layouts + **5 fotos reais em rotação** no card superior | **00:25–00:44** (bloco 2) + 00:00–00:03 | Ausente (`usar_avatar: false`) | Frase cortada ("Você consegue explicar Constelação Familiar Sistêmica") | Idem; 233 cues | Contínua, 171 ppm, zero silêncio; média −15,6 dB |
| drama-shorts-play — G3XYIKqwLOo | 118,8 s | 4 | 2 layouts (enigma + dossiê, sem avatar, sem vídeo real) | **00:25–00:41** (bloco 2) + 00:00–00:03 | Ausente (`usar_avatar: false` no `canais.json`; o `youtube-metadata.json` diz `useAvatar: true` — metadado contraditório) | "Você passaria no teste de Mininovelas" sobre card de dossiê | Idem; 265 cues | Contínua, 185 ppm, zero silêncio; média −15,3 dB |

Detalhes técnicos comuns (ffprobe): todos **1080×1920, 30 fps, H.264 + AAC 48 kHz
estéreo**. Tamanhos: 97 / 85 / 86 / 103 / 109 MB. Nenhum tem faixa de legenda
embutida (só vídeo + áudio) — as legendas existem só como `.srt` avulso na pasta,
que o YouTube não importa sozinho.

## 2. O que os frames mostram (visto de verdade)

### 2.1 Só existem 2 layouts em 4 dos 5 vídeos

Em todos os vídeos a estrutura visual é idêntica, com apenas a cor do tema
mudando (azul, dourado, vermelho):

1. **Card "enigma" (tela cheia):** imagem estática com 3 barras verticais e o
   texto "ACHE O ERRO EM 5S" / "SPOT THE ERROR IN 5S". Aparece em **00:00–00:03**
   e de novo por **14–19 s no bloco 2** (ver §2.2).
2. **Card "dossiê":** moldura escura com um bloco de texto miúdo no topo
   (ilegível — texto corrido em fonte pequena, funciona como textura, não como
   conteúdo), palavras grandes da legenda no meio com destaque amarelo, e um
   card inferior ("CONSPIRAÇÕES", "BASTIDORES", "MININOVELAS", "PERTENCIMENTO",
   "INDEPENDENTE") com um diagrama de nós/constelação. No `jhonatansatiro1` o
   card inferior é o avatar; na constelação o card superior é uma foto.

Fora isso, **nada muda**: não há troca de cenário, B-roll, close, reação,
personagem, nem vídeo em movimento. O único "movimento" fora dos cortes é um
zoom/pan lentíssimo (Ken Burns) sobre a imagem estática — diferença média entre
frames de 1 s de apenas ~3–5 níveis de cinza fora dos cortes, contra ~40 nos
cortes. Ou seja: **é um card fixo com zoom, não um vídeo**.

### 2.2 Os trechos parados (medidos, 1 frame/s)

Diferença média entre frames consecutivos de 1 s abaixo de 2,0 (escala 0–255)
por ≥4 s seguidos — na prática, imagem congelada a menos de ruído de
compressão e do leve tremor do warp do avatar:

| Canal | Trecho quase-parado | Corresponde a |
|---|---|---|
| jhonatansatiro1 | 00:20–00:36 (16 s) | bloco 2 (19,1–35,7 s) |
| jhonatan-diaadia | 00:21–00:35 (14 s) | bloco 2 (19,5–35,0 s) |
| spot-the-glitch | 00:27–00:46 (19 s) | bloco 2 (25,9–46,0 s) |
| constelacao-sistemica-terapia | 00:25–00:44 (19 s) | bloco 2 (24,1–43,8 s) |
| drama-shorts-play | 00:25–00:41 (16 s) | bloco 2 (23,6–40,7 s) |

A coincidência é exata nos 5: **o trecho parado é o bloco 2, renderizado como
o card de enigma em tela cheia**. O código confirma a intenção:
`robots/shorts_regras.py:3951` — `# QUEBRA DE LAYOUT (Enigma/Teste Visual):
imagem estática em tela cheia (1080x1920), sem avatar + cronômetro 5s`.
Só que a "quebra" dura um bloco inteiro (16–20 s), não 5 s, e o cronômetro não
resolve nada: o card não contém erro visível para achar — são 3 barras
genéricas. O espectador fica ~15–19 s olhando para uma imagem parada enquanto
a narração fala de outra coisa.

### 2.3 Ritmo / cortes

- **Cortes reais (ffmpeg `scene>0.4`):** 10 / 8 / 4 / 6 / 4. Mas os "cortes"
  dentro do card dossiê são só o pulso do zoom e a troca da palavra em
  destaque — os **segmentos visuais de verdade são 4 por vídeo**: enigma
  (0–3 s) → dossiê → enigma (bloco 2) → dossiê até o fim. Um corte de cenário
  a cada ~27 s, num Short de ~110 s.
- **Blocos de roteiro:** 7–8 blocos de **16–23 s cada** (ex.: bloco 1 do
  misterios vai de 3,09 a 19,09 s). Cada bloco = um layout estático. Não há
  variação de ritmo, clímax visual, nem virada — a retenção depende só da voz.

### 2.4 O avatar (só existe no jhonatansatiro1)

**Onde ele está:** `usar_avatar: true` só no `jhonatansatiro1`
(`content/canais.json`); os outros 4 canais têm `false`. O arquivo
`videos/jhonatansatiro1/.../avatar_falando.mp4` (900×900, 104,6 s) existe só
para esse canal. Nos outros 4 não há avatar em nenhum frame (o drama tem
`useAvatar: true` no `youtube-metadata.json`, mas isso contradiz o
`canais.json` e não se confirma no vídeo).

**O que está deformado — observado nos frames:**

- **A boca não abre: ela rasga.** O warp de lip-sync (`robots/avatar_falante.py`)
  desloca a mandíbula para baixo e estica a boca horizontalmente. No frame de
  boca mais aberta (10,9 s do `avatar_falando.mp4`): os dentes aparecem
  esticados numa faixa horizontal, com uma **faixa vermelha chapada** (interior
  da boca) abaixo deles, e o lábio inferior puxado — parece um sorriso
  congelado com um corte na boca. Na foto original
  (`assets/jhonatan-avatar-preparado.png`, 900×900) a boca é um sorriso natural
  de lábios fechados com os dentes levemente visíveis, sem faixa vermelha.
  No frame de boca "fechada" a boca nunca fecha de verdade: fica uma fenda
  fina com os dentes aparecendo por trás.
- **O resto do rosto não se mexe.** Em 13 frames amostrados a cada 8 s do
  `avatar_falando.mp4`, olhos, sobrancelhas, cabeça e ombros são idênticos —
  nenhum piscar visível, nenhum movimento de cabeça, nenhuma mudança de
  expressão. Só a boca se deforma. Diferença máxima medida na região da boca
  entre frames: 11,2 níveis de cinza (movimento localizado); no resto do
  rosto, ~0.
- **No vídeo final** o avatar aparece num retângulo arredondado de ~400 px na
  parte inferior do card dossiê, com a tarja "JHONATAN SATIRO / MISTÉRIOS NÃO
  RESOLVIDOS E CON…" (texto cortado). A proporção do rosto em si não está
  esticada (o recorte é quadrado e o resize é uniforme) — **a deformação é a
  da boca no warp, não um stretch de escala**.

**Causa no código:** `robots/avatar_falante.py:166–369` — anatomia com
coordenadas fixas para o asset 900×900 (boca: centro x=452, costura y≈460,
abertura de até `11.5 * scale` px para baixo, `robots/avatar_falante.py:303`),
aplicada por `cv2.remap` sobre a foto inteira. O warp empurra a região da
boca para baixo sem remodelar dentes/lábios: o dente vira faixa esticada e o
interior da boca vira faixa vermelha. Agravante: `_avatar_busto_quadros`
(`robots/shorts_regras.py:2196`) procura a máscara de recorte de busto em
`assets/jhonatan-busto-recortado.png` — **esse arquivo não existe** — e cai no
fallback de retângulo arredondado, então o avatar vai inteiro (foto + fundo
azul) para dentro do card, sem recorte de busto. E o caminho 3D não existe:
`assets/avatar_3d/` e `avatar_3d_prototipo/poses` não existem, logo
`avatar_3d_disponivel()` é falso e o render usa o warp 2D.

## 3. Gancho, roteiro e retenção

**O gancho (primeiros 3 s) é uma frase cortada no meio, sobre um card que não
tem nada a ver com ela.** Em todos os vídeos, os 3 primeiros segundos mostram
o card estático "ache o erro" enquanto a voz fala o bloco 0:

| Canal | Bloco 0 (0–~3 s), texto literal |
|---|---|
| jhonatansatiro1 | "Você precisa ouvir isso O alerta sobre Mistérios não" |
| jhonatan-diaadia | "Você precisa ouvir isso Já ouviu falar de Vlogs" |
| spot-the-glitch | "Imagine this Responda rápido Glitches in real agora." |
| constelacao-sistemica-terapia | "Você consegue explicar Constelação Familiar Sistêmica" |
| drama-shorts-play | "Você passaria no teste de Mininovelas" |

Todos os ganchos terminam no meio de uma palavra ou frase ("Mistérios não",
"de Vlogs", "Glitches in real agora."). Isso é a auto-cura do quality gate:
`robots/shorts_maker.py` (cura 1 do gate) corta o bloco 0 para no máximo 9
palavras e remove stopwords do fim — e o resultado vai ao ar assim. O
avaliador interno marcou `tem_bom_texto: false` nos 5 vídeos e mesmo assim não
houve falha crítica (ver §6).

**O roteiro é um template genérico com o tema colado dentro.** Cada bloco
repete o tema literalmente ("Antes de qualquer conclusão sobre Mistérios não
resolvidos e conspirações reais da história e do governo, vale entender o
cenário…", "O ponto de partida é um arquivo sobre Vlogs do dia a dia, rotina
e bastidores que quase ninguém leu até o fim…", "A primeira pista sobre
Mistérios… está nos documentos. Um registro esquecido mostra…"). Não há caso,
nome, data, fato ou cena concretos — só "arquivos", "documentos", "registros"
e "a versão oficial" em abstrato. O último bloco é CTA de comentário/inscrição
em todos ("Qual evidência te convenceu mais? Escreve nos comentários…").

**Retenção:** não há estrutura de retenção além da voz. Sem mudança visual por
~27 s seguidos, sem revelação, sem pergunta respondida na tela, sem variação
de ritmo. O bloco 2 (enigma parado, 16–19 s) é o ponto de maior risco de
abandono: é o momento em que imagem e áudio mais divergem (a voz fala do
"caso" e a tela mostra 3 barras paradas).

## 4. Legendas

- **Existem e estão queimadas no vídeo**, estilo palavra por palavra com a
  palavra atual em destaque amarelo (2–4 palavras por vez, fonte grande,
  legível). Cues: 231 / 227 / 193 / 233 / 265. Cobrem 100% da duração (última
  cue termina em 1:44,56 / 1:50,64 / 1:58,80 = fim do vídeo) e são derivadas
  dos timings do TTS (`montar_legendas`), então estão sincronizadas com a
  narração por construção.
- **Problema 1:** o texto do "documento" no topo do card dossiê é pequeno
  demais para ler num celular — é enchimento visual, não informação.
- **Problema 2:** as legendas do spot estão em português misturado com
  inglês ("LIFE AND MATRIX", "O FIM.", "EM NENHUM RESUMO", "SO YOU DON'T"),
  porque a narração também está (ver §5).
- **Problema 3:** o `.srt` é só um arquivo avulso na pasta do vídeo; o MP4 não
  tem faixa de legenda embutida e nada indica que o `.srt` tenha sido enviado
  ao YouTube — no YouTube as legendas do espectador serão as automáticas.

## 5. Áudio / narração

- **Nível OK:** média −15,3 a −15,8 dB, pico −0,8 a −1,0 dB; LUFS −14,2 a −14,6
  (do `avaliacao_qualidade.json`). Sem distorção, sem chiado aparente.
- **Narração ocupa 100% do vídeo, sem pausa:** `silencedetect` (−50 dB,
  mín. 0,5 s) não encontrou **nenhum** silêncio nos 5 vídeos; o último bloco
  termina exatamente no fim do vídeo (ex.: 104,56 s num vídeo de 104,6 s).
  É uma parede de fala contínua de 100–119 s.
- **Rápida:** 181 / 190 / 149 / 171 / 185 palavras por minuto. A 190 ppm
  (diaadia) a narração soa apressada; não há respiro nem pausa dramática.
- **Spot em português:** o canal é en-US (`voz: en-US-ChristopherNeural` no
  `canais.json`), mas o roteiro e a narração são em português com fragmentos
  em inglês. O `.srt` do spot contém 30 palavras portuguesas distintas
  (arquivo, ponto, partida, ninguém, leu, quem, sobre, primeiro, sinal,
  segunda, evidência, veio, outro, quase, percebeu, finalmente, próximo,
  documento, surpreendeu, dúvida, mesma, história, lugar, detalhes, provar,
  vista, contraponto, responda, rápido…). O título e a descrição no YouTube
  estão em inglês — o vídeo que o espectador recebe é outro idioma. Causa
  provável: os blocos não foram traduzidos (em `robots/shorts_maker.py:589`
  existe `_traduzir_blocos_short` — evidentemente não aplicada aqui) e o TTS
  leu o texto em português.
- **Duração fora da faixa do próprio pipeline:** `suficiencia.json` define
  `faixa_short_s: [35, 60]` e marca `faixa_ok: false` nos 5 (99–119 s). O
  YouTube aceita Shorts de até 3 min, mas o playbook interno do projeto diz
  35–60 s — e o vídeo passou assim mesmo.

## 6. Por canal: combina com o nicho?

| Canal | O que o espectador esperaria | O que recebeu | O que faltou |
|---|---|---|---|
| jhonatansatiro1 (Mistérios) | Um caso concreto: nome, data, documento, imagem do lugar, reconstituição | Template genérico de "arquivo secreto" + avatar de boca deformada + card de enigma com 3 barras | Qualquer evidência visual do caso; o único clipe coletado ("The Stone of the Druids aka Cochno Stone, Scotland", `clipes_meta.json`, `bloco_idx: -1`) não tem relação com o tema e não aparece como cena no vídeo |
| jhonatan-diaadia (Vlog dia a dia) | Vida real: rotina, rosto, lugares, bastidores, câmera na mão | O mesmo template de mistério/arquivo secreto, sem avatar, sem nenhuma imagem de rotina — o roteiro fala de "arquivos" e "documentos" | Tudo que faz um vlog ser vlog: pessoa, ambiente, ação |
| spot-the-glitch (Glitches, en-US) | Glitches visuais: vídeo de câmera, erro de matrix, reação, susto | Card de dossiê estático em português, sem nenhum glitch na tela, sem avatar | O próprio tema: não há uma única imagem de glitch; e o idioma está errado |
| constelacao-sistemica-terapia | Constelação familiar: pessoas, sistema familiar, terapeuta, Bert Hellinger, as 3 leis explicadas com exemplo | Template de mistério ("O caso parecia encerrado. Mas quando pesquisadores reviraram os arquivos…") + 5 fotos genéricas de banco de imagem (praia, mercado, rua) em rotação | Qualquer imagem de constelação/terapia/família; um exemplo concreto de cada lei |
| drama-shorts-play (Mininovelas) | Uma cena de novela: personagens, diálogo, conflito, cliffhanger | Um ensaio genérico **sobre** mininovelas ("Tudo começa com Mininovelas em episódios curtos de até 60 segundos…"), sem personagens, sem cena, sem diálogo | A novela em si — o tema era a descrição do formato, não uma história, e o roteiro seguiu a descrição ao pé da letra |

Padrão: **o tema virou o roteiro, e o roteiro virou o vídeo** — sem tradução do
tema para cenas, personagens ou imagens. O nicho só aparece na cor do template
e no nome do card inferior.

## 7. Metadados no YouTube (confirmado ao vivo em 06/12/2026)

Verificado com `robots/auditar_videos_canais.js` (search + `videos.list` por
canal; os 5 estavam entre os mais recentes):

| Vídeo | Título no YouTube | Privacidade | Canal |
|---|---|---|---|
| LOWKnLUuwbk | "Mistérios não resolvidos e conspirações reais da" | unlisted | @jhonatansatiro1 |
| s0OWqTkIWlE | "Vlogs do dia a dia, rotina e bastidores" | unlisted | @jhonatan.diaadia |
| 7pK5TXDppMU | "Glitches in real life and matrix anomalies caught" | unlisted | @SpotTheGlitch |
| QX_sJrvf3j0 | "Constelação Familiar Sistêmica: as 3 Leis do Amor" | unlisted | @constelacaosistemicaeterapia |
| G3XYIKqwLOo | "Mininovelas em episódios curtos de até 60" | unlisted | @dramashortsplay |

- **Títulos cortados no meio da frase no ar:** "…reais **da**" e "…até **60**"
  (sem "segundos"). A causa é `_cortar_titulo_50` (`robots/shorts_regras.py:783`,
  "≤ 50 chars, corta na fronteira de palavra"): o título é o tema inteiro
  cortado em 50 caracteres, não um título escrito para o vídeo. Os outros 3
  títulos são o tema completo (≤50 chars) — também não são títulos, são
  descrições de pauta.
- **Descrição do drama duplicada:** o `youtube-metadata.json` do drama repete
  2 vezes o bloco de inscrição + aviso de IA.
- **Arquivo de staging compartilhado:** `content/output.mp4` é byte a byte
  idêntico ao `shorts.mp4` do drama (md5 `aa6cb24376c0f5442a21e5ad0ffc553f`) —
  é o mesmo arquivo de saída reutilizado; o `youtube-metadata.json` do
  `jhonatansatiro1` aponta `videoFile` para `content/output.mp4`, que hoje
  contém o vídeo do drama (ponteiro obsoleto).
- **Durações publicadas** (ffprobe local; o script de auditoria não retorna
  duração): 104,6 / 99,4 / 110,7 / 107,7 / 118,8 s — compatíveis com os
  105/100/111/108/119 s informados na bateria.

## 8. A auto-avaliação do pipeline vs. a realidade

O pipeline avaliou 4 dos 5 vídeos (`avaliacao_qualidade.json`) e deu
**75,5 / 75,5 / 78,5 / 81,5 — "MEDIANO", zero falhas críticas**. Detalhes:

- `9_avatar_proporcao: 100` em todos — o avaliador mede desvio-padrão de
  pixels na zona do avatar (`robots/avaliador_shorts.py:268–321`), não
  deformação da boca; por isso o avatar deformado "passa".
- `2_dopamina_ritmo_visual: 64,5–86` — nota alta para um vídeo com 4
  segmentos visuais em 110 s.
- `tem_bom_texto: false` nos 4 (o próprio avaliador reprova o gancho) e
  `hook_3s: 19–25/25`, mas nada disso é falha crítica.
- **O `jhonatansatiro1` não tem `avaliacao_qualidade.json`** — o quality gate
  não deixou registro para o vídeo com o avatar deformado (a exceção do gate
  é engolida em `robots/shorts_maker.py`).
- A nota mínima do gate é **95**, as notas ficaram em 75–81, e os vídeos
  foram publicados mesmo assim: o gate tenta uma "auto-cura" e segue em
  frente; **não há bloqueio de publicação por nota baixa**.

## 9. Causas-raiz prováveis (por etapa do pipeline)

1. **Falta de material, aceita e ignorada.** `materiais/suficiencia.json` em
   todos os vídeos: 25–30 cenas necessárias vs. **1–5 mídias disponíveis**
   (folga de −20 a −29), `faltou_material: true`. O render não bloqueia: com
   1–2 mídias ele preenche ~110 s com os cartões gerados por PIL (dossiê +
   enigma). É daqui que sai o "card único". Quem coleta: `robots/materiais.py`
   + `robots/diretor_visual.py` (`plano_visual.json` pede 27–30 cenas e recebe
   1–5). O validador pré-render (`robots/shorts_maker.py`, "Material 100%
   aprovado") aprovou mesmo assim.
2. **O card de enigma virou um bloco inteiro.** A "quebra de layout" foi
   desenhada para 5 s (`robots/shorts_regras.py:3951`), mas é aplicada ao
   bloco 2 inteiro (16–20 s). Resultado: o trecho parado de 00:20–00:46.
3. **Gancho cortado pela auto-cura.** O quality gate corta o bloco 0 para ≤9
   palavras quando o hook passa de 2,75 s (`robots/shorts_maker.py`, cura 1) —
   e o texto cortado no meio da frase é o que vai ao ar. Some-se a isso o
   título cortado em 50 chars (`_cortar_titulo_50`, `robots/shorts_regras.py:783`).
4. **Avatar: warp 2D com anatomia fixa.** `robots/avatar_falante.py:166–369`
   (boca em x=452, y≈460–510; abertura de até 11,5 px) deforma a boca; a
   máscara de busto não existe (`assets/jhonatan-busto-recortado.png`
   ausente); o caminho 3D não existe (sem `assets/avatar_3d/` nem poses).
   Só 1 dos 5 canais usa avatar — os outros 4 são faceless por configuração
   (`usar_avatar: false`), o que agrava a falta de rosto/pessoa nos vídeos.
5. **Roteiro = template + tema colado.** Os blocos repetem o tema literal e
   falam de "arquivos/documentos" em abstrato; não há etapa que transforme o
   tema em cenas, fatos ou personagens — e o tema do drama era a descrição
   do formato ("mininovelas em episódios curtos…"), então o roteiro discorre
   sobre o formato em vez de contar uma história.
6. **Idioma do spot não aplicado.** Roteiro em português num canal en-US; a
   tradução de blocos (`_traduzir_blocos_short`, `robots/shorts_maker.py:589`)
   não foi aplicada (ou falhou silenciosamente) e o TTS leu PT.
7. **Quality gate não bloqueia.** Notas 75–81 contra mínimo 95, `tem_bom_texto:
   false`, `faltou_material: true`, `faixa_ok: false` — nenhum desses sinais
   impede a publicação. O gate mede proxies (desvio-padrão de pixels, nº de
   palavras do bloco 1) e não o que o espectador vê (material distinto,
   movimento real, boca deformada).

## 10. O que precisaria mudar (para a reconstrução)

- **Travar o render quando `faltou_material: true`** (ou quando
  `midias_disponiveis < cenas_necessarias / 2`): sem material não há vídeo.
- **Enigma de no máximo 5 s** (o que o código já diz) e com um erro real
  para achar; nunca um bloco inteiro parado.
- **Trocar o avatar 2D por outro apresentador** (ou desligar o warp de boca):
  o remap atual deforma a boca em todo frame de fala; medir deformação
  comparando boca aberta vs. foto original, não desvio-padrão de pixels.
- **Título e gancho escritos, não cortados:** título feito para o vídeo
  (sem cortar o tema em 50 chars) e bloco 0 escrito como frase completa.
- **Roteiro por nicho:** cada canal precisa de uma estrutura própria
  (mistério = caso concreto; vlog = rotina real; glitch = clipe de glitch;
  constelação = exemplo de cada lei; drama = cena com diálogo) — hoje é um
  único template com o tema colado.
- **Tradução obrigatória para o spot** (blocos + SRT + título) antes do TTS.
- **Quality gate com bloqueio real:** nota < 95, `tem_bom_texto: false`,
  `faixa_ok: false` ou `faltou_material: true` = não publica.

## Anexo — evidências e arquivos

- Frames analisados: `/tmp/avaliacao/frames/<canal>/` (1 a cada 5 s),
  `/tmp/avaliacao/fps1/<canal>/` (1 por segundo),
  `/tmp/avaliacao/contato-<canal>.jpg` (contact sheets),
  `/tmp/avaliacao/contato-avatar-falando.jpg` (avatar a cada 8 s),
  `/tmp/avaliacao/boca-aberta.png` / `boca-fechada.png` /
  `boca-original.png` (zoom da boca, 10 s do `avatar_falando.mp4`).
- Scripts de análise: `/tmp/avaliacao/analise_frames.py`,
  `/tmp/avaliacao/analise_fps1.py`, `/tmp/avaliacao/analise_lenta.py`.
- Pastas dos vídeos: `videos/<canal>/<tema>/shorts/parte_1/` (com
  `shorts.mp4`, `blocos_timing.json`, `legendas.srt`,
  `materiais/suficiencia.json`, `youtube-metadata.json`,
  `youtube-publicado.json`, `avaliacao_qualidade.json` — ausente no
  `jhonatansatiro1`).
