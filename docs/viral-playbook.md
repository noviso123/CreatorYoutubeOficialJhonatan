# Playbook Viral — CreatorYoutube

Data: **2026-12-05**. Este documento consolida as regras de viralização que
já existem no código — não inventa nenhuma regra nova. Cada seção cita o
arquivo e a função/linha onde a regra vive, para que o playbook possa ser
auditado contra o código.

Fontes: `robots/roteiro_viral.py`, `robots/shorts_regras.py`,
`robots/novela_regras_3d.py`, `robots/otimizar_seo_local_canais.js`,
`robots/shorts_maker.py`, `robots/free_engine.py`.

## 1. Gancho nos 3 segundos

- **O gancho é a primeira frase do roteiro, sem saudação.** Os primeiros 5
  segundos são "puros": pergunta direta ou afirmação de impacto, sem
  "olá/bem-vindos" (`robots/shorts_regras.py:451-470`, função
  `roteiro_short`).
- **Meta de velocidade:** o gancho deve fechar abaixo de **2,6 s**
  ("Hook 3s = 25/25", `robots/shorts_regras.py:1361`). A prosódia ajuda:
  bloco 0 (gancho de dissonância cognitiva) roda com ataque mais ágil (+6%)
  e energia elevada (`robots/shorts_regras.py:1339-1362`).
- **Formato preferido no drama/novela: antítese provocativa em 2ª pessoa.**
  Ex.: "Para subir, primeiro precisa descer" (`robots/roteiro_viral.py`,
  `gerar_roteiro_novela_3d`; `robots/novela_regras_3d.py:454`,
  `gerar_gancho_antitese_dramatica`). Regra validável: primeira frase é o
  gancho direto (R1) e traz gatilho de 2ª pessoa ou imperativo ("você",
  "imagine", "pense", "olhe", "veja", "descubra") — R2 em
  `robots/novela_regras_3d.py:120-132`, `validar_regras_roteiro`.
- **Gancho visual junto:** no gancho (0–2,5 s) a cena 0 já abre com o melhor
  clipe real alinhado à fala, e a thumbnail curada é injetada nos frames 0, 1
  e 2 (`robots/shorts_regras.py:2247`; `robots/free_engine.py`,
  `injetar_thumbnail_nos_3_primeiros_frames`; `robots/shorts_maker.py:1306`,
  `thumbnail_frame0`).

## 2. Retenção — ritmo e curva emocional

- **Dois regimes de ritmo (decisão C1, 2026-12-06, evidência:
  `docs/padroes-virais.md`, 32 vídeos reais):**
  - **Narração/tutorial/glitch — cortes rápidos:** 17–46 cortes/min, cena de
    1,3–3,4 s (`robots/shorts_regras.py`, `_SUB_DUR_POR_RITMO`: `rapido`
    1,6 s, `dinamico` 2,65 s).
  - **Drama/vlog/entrevista — planos longos:** 2–12 cortes/min, planos de
    20–30 s com **push-in lento** (`_SUB_DUR_POR_RITMO`: `drama` 25 s,
    `vlog` 12 s, `lento` 15 s). A regra antiga de cortes a cada 1,0–1,8 s
    em drama estava ERRADA (`robots/novela_regras_3d.py`, regra 6,
    corrigida em 2026-12-06).
- **Curva emocional por bloco:** gancho → mistério/confissão → revelação →
  debate → ponte de loop. Cada bloco tem prosódia própria (ex.: gancho +3 Hz
  no dossiê gamer, segredos −2 Hz) e o último bloco é a ponte de loop
  (`robots/shorts_regras.py:1339-1365`).
- **Gesto antecipa a palavra:** o gesto dura 5–6 quadros (~160–200 ms a
  30 fps) e deve concluir de 1 a 2 quadros **antes** da palavra climática ser
  dita; nunca pode terminar depois dela (`REGRAS_ESTILO_3D`, regra 5).
- **Legendas (decisão C3):** legenda grande palavra por palavra **SÓ com
  narração**; drama/gag **sem legenda grande** (`robots/roteiro_nicho.py`,
  `MODO_LEGENDA_POR_FORMATO`: mistério/drama `nenhuma`, vlog `pequena`,
  glitch `gigante`, constelação/narração `grande`). Foto em tela cheia
  9:16 com recorte centrado no rosto/assunto + Ken Burns com pans/zooms
  diferentes por cena (item 6).
- **Avatar:** estático, sem warp de boca (o warp deformava a boca — dentes
  esticados + faixa vermelha), com leve respiro/zoom; maior, fora da área
  coberta pelos botões do YouTube (`robots/avatar_falante.py`,
  `gerar_avatar(warp=False)` por padrão; warp só com
  `VIDEO_MAKER_AVATAR_WARP=1`).
- **Duração (decisão C2 — fim da faixa única 75–120 s):** faixa POR FORMATO
  (`robots/shorts_regras.py`, `FAIXAS_DURACAO_FORMATO`): narração/tutorial
  47–62 s; drama 48–62 s; mistério 60–120 s; vlog 60–120 s; glitch 47–62 s;
  constelação 47–62 s. Longos sempre **1860–2760 s** (31–46 min; meta
  1920 s) — `robots/free_engine.py:70-71`.
- **Dados concretos viram objetos:** todo número ou dado concreto aparece
  como objeto tridimensional na cena (placar, contrato, contador digital,
  moeda gigante) — `REGRAS_ESTILO_3D`, regra 3. Rosto: expressão rápida,
  sincronizada por piscada, com troca no frame do piscar (regra 4).
- **Nenhum trecho parado > 3 s** (exceto planos longos de drama/vlog, que
  têm push-in): o Short reprovado de 2026-12-06 tinha trechos parados de
  14–19 s no bloco do enigma.

## 3. Loop — o vídeo recomeça sem o espectador perceber

- O **último bloco é uma ponte de loop infinito**: tom suspenso ascendente e
  aceleração leve (+3%) para emendar no Bloco 1
  (`robots/shorts_regras.py:1355`). Na síntese de voz, o último bloco usa
  vírgula em vez de ponto final para manter a voz suspensa
  (`robots/shorts_regras.py:1592`).
- Na prática: o Short termina numa frase inacabada/pergunta que o gancho
  inicial responde — quem assiste em loop não percebe o corte.

## 4. CTA — uma palavra só, só no final

- **CTA de palavra única no final** ("Comenta X"), sem nenhuma interrupção
  de "se inscreve" no meio do vídeo (`robots/roteiro_viral.py`,
  `gerar_roteiro_novela_3d`; `robots/novela_regras_3d.py:576`,
  `gerar_cta_palavra_unica`).
- Palavras-âncora por tema (exemplos do código): `MÃE`, `HERANÇA`, `SEGREDO`,
  `ACORDO`; padrão: `SIM`.
- Nos Shorts informativos, o CTA é escolhido por semente do tema entre 4
  variantes (`robots/shorts_regras.py:411-418`, `CTAS`) — sempre no bloco
  final, do tipo "Você já sabia disso? Comenta aqui e segue o canal pra
  mais."

## 5. Títulos e thumbnails

- **Título do Short: até 50 caracteres, sem hashtags, 1 palavra em caixa
  alta** (`robots/novela_regras_3d.py:550`,
  `formatar_titulo_viral_shorts_50chars`). A palavra de destaque é a palavra
  mais forte do título (≥ 4 letras).
- **Título específico, tirado do fato principal** — nunca repetir o mesmo
  molde (`robots/shorts_regras.py:8`). No drama: formato de
  curiosidade/revelação final (`gerar_titulo_curiosidade_revelacao_final`,
  `robots/novela_regras_3d.py:654`).
- **Thumbnail:** curadoria inteligente + injeção nos 3 primeiros frames
  (ver §1). A thumbnail do Short falante é gerada **antes** da renderização
  e embutida no 1º frame (`robots/shorts_maker.py:1306-1350`,
  `thumbnail_frame0`).

## 6. SEO — descrição, tags e idioma

- **Tags:** base do canal (`seo_padrao_videos.tags_fixas_sempre` e
  `tags_base_shorts` em `content/canais.json`) + tags do tema, sanitizadas:
  cada tag ≤ 60 caracteres, no máximo 28 tags, teto de ~460 caracteres
  (`robots/otimizar_seo_local_canais.js`, `sanitizarTags`).
- **Idioma:** `defaultLanguage` e `defaultAudioLanguage` sempre alinhados ao
  idioma do canal (`robots/otimizar_seo_local_canais.js`).
- **Localização:** o vídeo carrega a localização geográfica oficial do país
  do canal (`recordingDetails`, latitude/longitude de `content/canais.json`).
- **Hashtags na descrição:** `#Shorts` + tag do tema + `#ShortsBrasil` +
  `#VocêSabia` / `#Curiosidades` / `#FatosCuriosos` (PT) e equivalentes no
  idioma do vídeo fora do PT (`robots/shorts_regras.py:875-900`).
- **Fonte citada:** descrição traz fonte (ex.: Wikipédia CC BY-SA) e créditos
  de imagem (`robots/shorts_regras.py:870-875`).
- **Imagens seguras:** Wikimedia primeiro; agências, sites oficiais e redes
  sociais bloqueados como fonte (`robots/shorts_regras.py:9`).

## 7. Cadência e anti-repetição

- **Histórico único, nunca repetir tema:** o histórico lê os 2 formatos
  antigos e aplica **bloqueio de 60 dias** por tema
  (`robots/shorts_regras.py:7,69`, seção "HISTÓRICO ÚNICO").
- **Zero repetição de clipe:** cada clipe de B-roll toca **no máximo 1 vez**
  por Short (`robots/shorts_regras.py:2364`); no máximo 1 prova social
  (print X/Reddit) por Short (`robots/shorts_regras.py:2377-2378`).
- **Roteiro manual é sagrado:** texto manual nunca é reescrito
  (`robots/shorts_regras.py:4`; regra R05 do memorando).
- **Séries contínuas:** episódios encadeados (`Ep. 1 → Ep. 2 → ...`) com
  persistência em `content/series_continuidade/` e elenco multi-voz mantendo
  `pt-BR-AntonioNeural` como voz padrão (item 20 do memorando).

## 8. Checks mínimos para o validador pré-render — IMPLEMENTADO (2026-12-05)

> ✅ **Implementado em 5 de dezembro de 2026:** `robots/validador_pre_render.py`
> (baixado da `main`, onde já existia) ganhou a função `_checks_playbook_minimos`,
> chamada dentro de `validar_material_pre_render` (seção 2.5) e com o resultado
> detalhado em `checks_playbook` no retorno.
>
> ⚠️ **Mudança em 6 de dezembro de 2026 (ordem do usuário):** o sistema de
> avaliação foi removido — sem nota, sem gate, sem bloqueio. Os checks abaixo
> continuam como regras de CONSTRUÇÃO (auto-correção quando segura) e
> DIAGNÓSTICO em log: nada aqui reprova o render nem a publicação.
> A pontuação de duração da seção 3 segue alinhada às faixas abaixo
> (o formato enigma mantém o ideal antigo de 16–24s).

| # | Check (diagnóstico antes do render) | Fonte da regra |
|---|---|---|
| 1 | Gancho presente: 1ª frase é pergunta/afirmação de impacto, sem saudação; gancho fecha em ≤ 2,6 s | `shorts_regras.py:451-470,1361` |
| 2 | Roteiro passa em `validar_regras_roteiro` (R1 gancho, R2 2ª pessoa, R3 ação visual por frase) | `novela_regras_3d.py:120` |
| 3 | Título formatado por `formatar_titulo_viral_shorts_50chars`: ≤ 50 chars, sem hashtag, 1 palavra em caixa alta | `novela_regras_3d.py:550` |
| 4 | CTA final é de palavra única (`gerar_cta_palavra_unica`) e não há CTA no meio do roteiro | `novela_regras_3d.py:576` |
| 5 | Duração dentro da faixa POR FORMATO (decisão C2): narração/tutorial 47–62 s; drama 48–62 s; mistério/vlog 60–120 s; longo 1860–2760 s | `shorts_regras.py:FAIXAS_DURACAO_FORMATO` |
| 6 | Tema não repetido nos últimos 60 dias (histórico único) | `shorts_regras.py:69` |
| 7 | `thumbnail_frame0` presente (thumbnail gerada antes do render) | `shorts_maker.py:1306` |
| 8 | Nenhum clipe/B-roll repetido no mesmo vídeo; no máximo 1 print estratégico | `shorts_regras.py:2364,2377` |
| 9 | Tags dentro do teto (≤ 28 tags, ≤ 60 chars cada, ≤ ~460 chars totais) e idioma alinhado | `otimizar_seo_local_canais.js` |
| 10 | Último bloco é ponte de loop (frase suspensa, sem ponto final) | `shorts_regras.py:1355,1592` |
| 11 | Variedade visual mínima: ≥ 4 materiais distintos e ≥ cenas necessárias; Short de card único é sinalizado (diagnóstico, sem bloqueio) | `avaliacao-shorts-2026-12-06.md` |
| 12 | Nenhum trecho parado > 3 s (drama/vlog: teto 30 s por material, com push-in) | `padroes-virais.md` regra 7 |
| 13 | Enigma ≤ 5 s (`ENIGMA_MAX_S = 5.0`) e com erro real; enigma é 1 batida, nunca o vídeo inteiro | `shorts_regras.py:ENIGMA_MAX_S` |
| 14 | Gancho completo: frase inteira, nunca cortado no meio (sem terminar em preposição/stopword) | `shorts_regras.py:gancho_frase_completa` |
| 15 | Interatividade: roteiro contém o gatilho de debate/cliffhanger do formato (aviso — o CTA é injetado antes do render) | `roteiro_nicho.py:INTERACAO_POR_FORMATO` |

Implementado em `robots/validador_pre_render.py` (`_checks_playbook_minimos`),
na assinatura já usada por `shorts_maker.py`
(`validar_material_pre_render(termo, blocos, pasta_trabalho, midias,
auto_corrigir=True)` → `{"erros", "avisos", "correcoes", "checks_playbook"}`).
Decisões de implementação (2026-12-05): gancho >2,6s e duração fora da faixa
são avisos (a regra de 2,6s é inviável com temas longos e a faixa de duração
conflitava com o ideal antigo de 16–24s do formato enigma); saudação no
gancho, R2/R3, CTA no meio, tema repetido, thumbnail ausente, clipe repetido
e >1 print são sinalizados como erro (diagnóstico em log, sem bloqueio);
título, tags, B-roll duplicado e ponte de loop têm auto-correção quando
`auto_corrigir=True`.

## 9. Auditoria frente D — 2026-12-05 (crescimento, viralização, calendário)

Medido com código real, não com o que o prompt promete:

- **Duração (bug aberto, causa fora desta frente):** `gerar_roteiro_short`
  (`robots/roteiro.py`) pede 8–10 blocos / 199–318 palavras, mas o agente
  determinístico devolve 4 blocos fixos (~68–76 palavras, ~21–23 s) porque o
  gerador por perfil ignora o texto do prompt
  (`robots/agentes/compat.py`, `_gerar_roteiro_short`). O motor autônomo
  local também devolve só 5 blocos (~65 palavras, ~20 s). Só
  `roteiro_short` (`robots/shorts_regras.py`, com fatos-fonte) cumpre a
  faixa: 249–259 palavras, ~77–80 s medidos. `gerar_roteiro_short` agora
  expõe `palavras_totais`, `duracao_estimada_s` e `abaixo_da_faixa_playbook`
  e imprime aviso alto; não virou erro para não parar toda a produção de
  Shorts — a correção de fundo é expandir os bancos de agentes (outra frente).
  O longo já falha alto no mesmo caso (`gerar_roteiro_longo`: 135 palavras
  vs mínimo ~4929, `RuntimeError`).
- **Título de Short ≤ 50 (corrigido):** `titulo_short` aceitava até 75 e o
  molde genérico "O que é X? Explicado em menos de 1 minuto" estourava o
  limite em 5 de 8 temas testados; agora prefere candidatos ≤ 50 e corta na
  fronteira de frase/palavra, sem emoji. `_montar_seo_final` (Short) e a
  publicação da grade também cortam em 50 e não acrescentam mais `#shorts`
  ao título. Títulos longos seguem ≤ 100.
- **Variação (corrigido):** ganchos de `roteiro_short` eram 1 molde por
  categoria (8/8 temas iguais); agora são 4–5 moldes por categoria, por
  semente (8/8 distintos nos testes). `CTAS` foi de 4 para 10 variantes
  (sempre no bloco final). `gerar_roteiro_viral` tinha 1 gancho e 1 título
  para todos os temas, com "de o ..." e "SEGREDO de SEGREDO"; agora tem 4
  moldes de cada, por semente, e o CTA usa 17 palavras-âncora (antes 4).
- **Loop vs "SEM LOOP" (RESOLVIDO em 2026-12-05, decisão do Jhonatan):** o Short
  USA ponte de loop — `roteiro.py` (:108, :124, :693) atualizado para "COM PONTE
  DE LOOP" e o final do roteiro termina suspenso (vírgula), conforme §3/§10.
- **Horários (DECISÃO 2026-12-05, LIGADO em 2026-12-05):** a fonte dos horários
  é o Analytics via aprendizado — `robots/aprendizado_roteiro.py` gera
  `horarios_sugeridos` por canal em `content/aprendizado-canais.json` (a partir
  do campo `horarios` de `content/canais.json`, formato string `"09:00,18:00"`)
  e o agendador (`robots/agendador_grade_completa.py`, `horarios_canal()`) lê o
  aprendizado quando houver, com a tabela fixa abaixo como fallback. Nenhum valor
  da tabela foi mudado. A tabela é fixa e diferenciada por nicho/ritmo; os dias
  também vêm do aprendizado (`melhores_dias_semana`, dado real do Analytics).
- **Grade (bug corrigido):** reconstruir a grade com outro `--inicio`
  duplicava temas e derrubava o slot pré-agendado 2026-11-27T18:15 (código
  morto). A grade agora preserva o intervalo gravado e os pré-agendados
  fora da tabela entram como slots. Dry-run testado: 26 slots, 9 agendados,
  17 pendentes, 0 temas duplicados; longos: 7 slots, 1 agendado, 6 pendentes.

## 10. Reconstrução viral — 2026-12-06 (critérios por nicho, travas e decisões C1–C3)

Evidência: `docs/avaliacao-shorts-2026-12-06.md` (5 Shorts reprovados pelo
Jhonatan: mesmo template, sem material visual, avatar deformado, ganchos e
títulos cortados no meio, spot em português) e `docs/padroes-virais.md`
(32 vídeos reais, 20 regras numeradas). Implementação em
`robots/roteiro_nicho.py` (estruturas por formato), `robots/shorts_maker.py`
e `robots/validador_pre_render.py` (checks 11–14).

### Decisões (não reabrir)

- **C1 — drama usa planos longos:** mininovela viral = planos de 20–30 s com
  push-in lento (~2–3 planos/min). Corte rápido só para narração/tutorial.
- **C2 — faixa de duração por formato** (fim da faixa única 75–120 s): ver §2.
- **C3 — legenda grande só com narração:** drama/gag sem legenda grande.

### Estrutura por nicho (o roteiro muda por canal)

| Canal / formato | Estrutura |
|---|---|
| Mistério (`jhonatansatiro1`) | 1 caso concreto; pergunta → 3 pistas com B-roll de documento legível ≥ 2 s → resolução parcial + pergunta aberta; sem legenda queimada |
| Vlog (`jhonatan-diaadia`) | 1 manhã em 6–8 takes, sem talking head, legenda pequena, música lo-fi, CTA de série |
| Glitch (`spot-the-glitch`) | 1 glitch em 3 batidas com seta/círculo vermelho, legenda gigante ou nenhuma, título EN "Caught on Camera"; tradução obrigatória para en-US antes do TTS — se restar português, a rodada falha |
| Constelação (`constelacao-sistemica-terapia`) | 1 tese forte em 2ª pessoa + 1 exemplo concreto + pergunta SIM/NÃO, legenda amarela |
| Drama (`drama-shorts-play`) | 3 atos 48–62 s, humilhação → escalada → reviravolta, planos longos com push-in, close no rosto, corte no clímax com "PARTE 2", sem legenda queimada; o tema é uma HISTÓRIA, nunca a descrição do formato |

### Travas REMOVIDAS em 2026-12-06 (ordem do usuário — nada trava a geração)

- **Trava de material** (`shorts_maker.py`, antigo `sys.exit(6)`) e
  **Quality gate** (antigo `sys.exit(7)`, nota mínima 95) foram REMOVIDOS.
  Falta de material agora é só uma linha de aviso em log — o pipeline segue
  e renderiza/publica mesmo assim. O avaliador (`robots/avaliador_shorts.py`)
  foi apagado. A qualidade vem do padrão de formato aplicado na construção
  (§8 acima), não de um avaliador. Material continua sendo medido em
  **distintos**, não em total com reuso — repetir 1 foto 27 vezes é card único.
- **Coleta:** fundos procedurais variados por bloco (`robots/materiais.py`,
  `gerar_fundos_procedurais`), Ken Burns com pans/zooms diferentes,
  B-roll local e 1 insert 3D curto (3–6 s) onde fizer sentido
  (`robots/insert_3d.py`).

### Metas de medição por nicho (regra 18)

Medir cada canal contra a meta do próprio nicho — cada nicho tem um teto
diferente (`robots/roteiro_nicho.py`, `METAS_POR_NICHO`; semeadas em
`content/aprendizado-canais.json` como `metas_nicho` e fundidas por
`robots/aprendizado_roteiro.py`):

| Nicho | like/view mínimo | comentários/1k mínimo |
|---|---|---|
| Mistério | 3,0% | 0,5 |
| Mininovela (drama) | 3,0% | 1,0 |
| Tutorial/narração | 2,0% | 2,0 |
| Vlog | 1,0% | — (não cobrar comentário) |
| Glitch | 1,5% | 0,5 |
| Constelação | 2,0% | 2,0 |

### Narração, legendas e metadados

- Narração: pausa de 0,5 s entre blocos, ritmo alvo ~150–160 ppm (não 190),
  volume normalizado −16 LUFS (±2 dB).
- Legendas: faixa `mov_text` embutida no MP4 além da queimada
  (`shorts_regras.py`, `embutir_legenda_mov_text`); texto do "documento" no
  card dossiê com fonte legível (≥ 24 px) ou removido.
- Metadados: descrição sem frases duplicadas; saída por canal
  (`content/output-<canal>.mp4`, `content/youtube-metadata-<canal>.json`) —
  o ponteiro compartilhado `content/output.mp4` foi removido.
- Título: sempre escrito para o vídeo (≤ 50 chars, frase completa, verbo de
  conflito ou número) — nunca o tema cortado no meio
  (`titulo_escrito_para_video`); gancho idem (`gancho_frase_completa`).

## 11. Animação 2D total — alvo atual (FASE 1: réplica exata, 2026-12-06)

**Pivô do usuário (06/12/2026):** o formato a seguir em TODOS os 5 canais é o
Short 2D TOTALMENTE ANIMADO — personagens se movendo e agindo frame a frame,
não cards estáticos com zoom. Mesmo formato animado em todos os canais,
adaptado a cada nicho, tema e características. Referências (análise frame a
frame em curso por agente dedicado):
OcQHzfuk4rg, mC_ZUSO7-ok, k4ruw673JhE, gZ5yyTHOqIs, 8t2M62uGIAM
(youtube.com/shorts/...). Personagens PRÓPRIOS e histórias nossas — nunca
copiar os personagens e histórias deles; replica-se o FORMATO.

**Estratégia em duas fases:** FASE 1 (agora) = replicar o formato com a
MÁXIMA precisão possível, determinístico, em escala, sem atalhos — sem
versão "parecida" ou "melhorada". FASE 2 (só depois da precisão máxima) =
diferenciais próprios (ver `docs/animacao-2d-plumbing.md`, seção
"FASE 2 — NÃO FAZER AGORA"). Não inverter a ordem.

**O que já existe (plumbing, `robots/animacao_2d.py`):** elenco por canal
(papéis; desenhos visuais são placeholders a substituir pelo desenho exato da
análise de frames), planejador de cenas (`planejar_cenas_animadas` — gera
`plano_animacao_2d.json` em TODA rodada, nos 5 canais, a partir dos blocos +
tempos reais da narração), validador do plano, interface do motor
(`robots/motor_animacao_2d.py`, a construir) e encaixe no pipeline
(`shorts_maker.py` + `renderizar_short` delegam ao motor quando ele existir;
sem motor, o render segue o caminho legado e registra isso no log).

**Elenco e gramática por canal (mesmo formato, adaptado ao nicho):**

| Canal | Papéis | Gramática da cena |
|---|---|---|
| jhonatansatiro1 (Mistério) | Detetive, Testemunha | 1 caso, 3 pistas com documento legível ≥ 2 s, pergunta aberta; câmera em cortes 2,65 s |
| jhonatan-diaadia (Vlog) | Vlogueiro | 1 manhã em 6–8 takes, câmera estática de tripé 12 s, legenda pequena |
| spot-the-glitch (Glitch) | Observador, Anomalia | 1 glitch em 3 batidas, seta/círculo vermelho, cortes rápidos 1,6 s, EN |
| constelacao-sistemica-terapia (Constelação) | Terapeuta, Cliente | 1 tese em 2ª pessoa + exemplo + SIM/NÃO, push-in suave 15 s, legenda amarela |
| drama-shorts-play (Mininovela) | Protagonista, Antagonista | 3 atos, planos longos 25 s com push-in lento, corte no clímax "PARTE 2" |

**Avaliação honesta do caminho atual (Ken Burns + cards):** replica tudo que
é formato/ritmo/texto (gancho, título, faixas, ritmos, legendas, narração,
tradução — implementado e testado). NÃO replica: personagens que se
movem e agem; ação contínua com mudança de pose; continuidade visual entre
cenas; marcação visual animada; ritmo por movimento interno. Esse gap só o
motor fecha — ver `docs/animacao-2d-plumbing.md` (contrato do motor +
checklist para a precisão máxima).
