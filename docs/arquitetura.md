# ARQUITETURA — Ecossistema de IA, Agentes Autônomos e Produção Audiovisual Local

Documento de arquitetura do projeto CreatorYoutube, derivado da **Missão Principal** (`docs/missao-principal.md`, autoridade máxima, 06/12/2026). Escrito em 06/12/2026. Tudo aqui é objetivo obrigatório do produto final; o que ainda não existe está marcado como tal — nada é declarado pronto sem execução e validação (filosofia da seção 19).

## 1. Visão e princípios

**Visão:** uma plataforma própria, completa, modular, escalável e automatizada — um estúdio profissional de produção audiovisual baseado em IA, que transforma qualquer ideia em produto audiovisual completo (animes 2D cinematográficos, séries episódicas, curtas, longas, documentários, reportagens animadas, vlogs, influenciadores digitais virtuais, personagens com vida narrativa contínua, Shorts/Reels/TikToks, conteúdos para YouTube/Instagram/Facebook).

**Princípios (não negociáveis):**
1. **Próprio:** arquitetura, agentes, orquestração, memória, ferramentas e interface são nossos — não é uma colagem de ferramentas.
2. **Local primeiro:** execução no computador do usuário, sem dependência obrigatória de IA externa, API paga ou nuvem. Internet só para publicação, atualização de modelos ou referências autorizadas — operações opcionais, isoladas e controladas.
3. **Determinístico onde decide:** os agentes decidem por regras, templates e bancos locais em Python. Os motores locais executam (desenhar, falar, sintetizar). **A IA dele = agentes especialistas (cérebro) + motores locais abertos (mãos), na máquina dele, sem nuvem, sem assinatura, sem chave.** Não é treinar modelo do zero — é montar o sistema com motores locais.
4. **Contratos, não acoplamento:** nenhum agente depende da implementação interna de outro. Comunicação por contratos, mensagens, eventos e interfaces padronizadas.
5. **Evidência, não declaração:** nenhum agente declara conclusão sem prova verificável (arquivo gerado, hash, teste, log). Supervisão independente audita o orquestrador.
6. **Nada vazio:** nenhum agente vazio, nenhum botão sem função, nenhuma simulação no lugar de funcionalidade real.
7. **Python nos agentes e na orquestração:** o trabalho pesado já é código nativo otimizado (FFmpeg, NumPy, PIL — C com SIMD, inclusive assembly dentro do FFmpeg). Reescrever em Assembly ou V custaria semanas, quebraria o ecossistema e ganharia quase nada, porque o tempo vai para render/encode, não para o Python. Otimização se faz com profile, eliminação de desperdício e paralelização segura — não com troca de linguagem.

## 2. Camada central

A camada central (`robots/nucleo/`, Fase 1) controla e coordena todos os componentes. Módulos:

| Módulo | Arquivo (Fase 1) | Responsabilidade |
|---|---|---|
| Sistema de agentes | `robots/nucleo/agentes.py` | Registro/descoberta de agentes, contratos, catálogo de capacidades |
| Orquestração (IA mestre) | `robots/nucleo/orquestrador.py` | Planos, distribuição de tarefas, dependências, paralelismo, reexecução, validação |
| Supervisão independente | `robots/nucleo/supervisao.py` | Audita decisões do orquestrador, exige evidências, bloqueia execuções inconsistentes |
| Gerenciador de tarefas | `robots/nucleo/tarefas.py` | Fila persistente, dependências, pausar/retomar/cancelar/reexecutar |
| Banco de dados central | `robots/nucleo/banco.py` | SQLite relacional + arquivos; personagens, universos, projetos, produção, decisões |
| Memória | `robots/nucleo/memoria.py` | Persistente, contextual e episódica; fatos estabelecidos × hipóteses × ideias × aprovados |
| Gerenciador de modelos locais | `robots/nucleo/modelos.py` | Carregar/executar/descarregar modelos; origem, licença, versão, checksum, requisitos |
| Logs e auditoria | `robots/nucleo/logs.py` | Log estruturado de cada execução, decisão e erro; trilha de auditoria |
| Recursos computacionais | `robots/nucleo/recursos.py` | Monitora CPU/GPU/RAM/VRAM/disco; adapta a carga; cache e reutilização |
| Interface | `robots/nucleo/interface.py` | CLI de comando central (ideia em linguagem natural → projeto executável); painéis depois |
| API interna | `robots/nucleo/api.py` | Interfaces padronizadas entre módulos (contratos) |
| Detecção de hardware | `robots/nucleo/hardware.py` | Detecta CPU/GPU/RAM/VRAM/disco; diz o que o hardware suporta |
| Versionamento | `robots/nucleo/versoes.py` | Versões de assets, decisões e informações; backup e recuperação |

## 3. Módulos e contratos de comunicação

**Contrato de agente (padrão `AgenteBase`, já existente em `robots/agentes/`):**
- Todo agente tem: `id` único, `nome`, `especialidade`, `entrada` (dict validado), `saída` (dict padronizado com `status`, `validacao`, `evidencias`), `banco` que usa, `dependencias`, `criterios_de_qualidade`, `tratamento_de_erros`, `capacidade_de_reexecucao`.
- `executar(entrada) -> dict` é a única porta de entrada. Nenhum agente importa a implementação interna de outro: importa-se o **contrato** (função pública) ou fala-se por **mensagem/evento** do orquestrador.
- **Evidência obrigatória:** toda saída `ok` carrega `evidencias` (caminhos de arquivos gerados, hashes SHA-256, números de validação). Sem evidência, o supervisor marca como não concluído.
- **Falha fechada:** insumo indisponível (voz, ID, modelo, arquivo) = `status=erro` com motivo claro. Nunca substituir por algo "parecido" em silêncio.
- **Eventos:** o orquestrador emite eventos (`tarefa.iniciada`, `tarefa.concluida`, `tarefa.falhou`, `correcao.solicitada`); agentes e supervisores reagem a eventos, não a chamadas diretas entre si.
- **Tarefas:** cada etapa é uma tarefa com dependências declaradas; o gerenciador executa em paralelo quando possível, preserva resultados válidos e reconstrói só o afetado.

**Fluxo de produção (seção 10 da Missão):** ideia → interpretação → planejamento → pesquisa → história → roteiro → personagens → memória → cenários → objetos → storyboard → planejamento de animação → imagens → animação → vozes → música → efeitos → montagem → edição → mixagem → renderização → qualidade → correções → exportação → arquivamento → publicação. Todas as etapas rastreáveis.

## 4. Catálogo de agentes

Status em 06/12/2026: **existe** (funcionando, com teste), **em criação** (frente aberta hoje), **planejado** (Fase 2–8). Nenhum agente vazio: "planejado" significa não criado, não "criado sem função".

### 4.1 Núcleo de criação e inteligência criativa (Fase 2)

| Agente | Arquivo | Status |
|---|---|---|
| Ideação | `robots/agentes/ideacao.py` | planejado |
| Brainstorming | `robots/agentes/brainstorming.py` | planejado |
| Storytelling | `robots/agentes/storytelling.py` | em criação |
| Narrativa | `robots/agentes/narrativa.py` | planejado |
| Roteiro | `robots/agentes/compat.py` + `robots/agentes/agentes/roteiro.py` (+ `bancos/fases_roteiro.py`) | **existe** — corrigido (S3): novela com diálogo, 16 falas, 172 palavras, gancho intacto, CTA PARTE 3 |
| Direção criativa | `robots/agentes/direcao_criativa.py` | planejado |
| Direção de arte | `robots/agentes/direcao_arte.py` | planejado |
| Pesquisa | `robots/agentes/pesquisa.py` | planejado |
| Continuidade narrativa | `robots/agentes/storytelling.py` (modo continuidade) | em criação |
| Crítica criativa | `robots/agentes/critica.py` | planejado |
| Adaptação | `robots/agentes/adaptacao.py` | planejado |

### 4.2 Núcleo de personagens e personalidades (Fases 2–3)

| Agente | Arquivo | Status |
|---|---|---|
| Criação de personagens / imagem | `robots/agentes/imagem.py` (+ `docs/estilo-aprovado.md`, bíblia de estilo v1.1) | **existe** — dono da bíblia, referência fixa nas 7 fichas aprovadas, comparação lado a lado, nunca se auto-aprova |
| Personalidade | `robots/agentes/personalidade.py` | em criação |
| Biografia / psicologia / evolução | `robots/agentes/bancos/central.py` (ficha persistente, 24 campos da seção 4.2) | em criação |
| Aparência / figurino / idade narrativa | `robots/agentes/imagem.py` + ficha do personagem | existe (parcial) |
| Voz e entonação | `robots/agentes/voz.py` | **existe** (ver §4.5) |
| Relações / histórico de experiências | `robots/agentes/bancos/central.py` | em criação |

### 4.3 Núcleo de imagens e ilustrações (Fase 3)

| Agente | Arquivo | Status |
|---|---|---|
| Geração de imagens | `robots/agentes/imagem.py` | **existe** (nível aprovado via nuvem hoje; offline = modelo local, ver §7) |
| Cenários / ambientes | `robots/agentes/imagem.py` (modo `AgenteCenarios`) | **existe** — 3 cenários aprovados + 3 novos avaliados (hall, sala do gerente, cobertura) |
| Objetos / props | `robots/agentes/props.py` | em criação |
| Acessórios / roupas / veículos / arquitetura / paisagens | `robots/agentes/imagem.py` (extensões) | planejado |
| Expressões / poses / storyboard / keyframes | `robots/animacao2d/` (rig v3) | existe (parcial) |
| Tratamento / correção / upscale / consistência | `robots/agentes/imagem.py` (validador) | existe (parcial) |

### 4.4 Núcleo de animação 2D (Fase 3)

Motor em `robots/animacao2d/` (render, personagens, rig v3). Agentes: direção de animação, storyboard, layout, planejamento de movimentos, poses, keyframes, inbetweens, animação de personagens/facial/corporal/cabelos/roupas/objetos/cenários, efeitos 2D, partículas, câmera, profundidade, composição, interpolação, estabilização, continuidade — **existe parcialmente** (rig v3 + render + lip-sync ligado ao render); o restante é planejado para a Fase 3. Suporte a quadro a quadro, rigs, esqueletos e interpolação — sem depender só de imagens estáticas com movimento de câmera.

### 4.5 Núcleo de áudio e música (Fase 4)

| Agente | Arquivo | Status |
|---|---|---|
| Composição musical | `robots/agentes/musica.py` (modo composição) | planejado (seleção existe; composição original é procedural do catálogo) |
| Trilha sonora | `robots/agentes/musica.py` + `robots/mega_catalogo_audiovisual.py` (52 trilhas) | **existe** — seleção por emoção, intensidade variada por trecho |
| Efeitos sonoros | `robots/agentes/musica.py` + catálogo (58 SFX, inclui balde/água) | **existe** — trava de áudio em código (ID exato ou erro; seed por ID) |
| Ambiência | `robots/mega_catalogo_audiovisual.py` (52 ambientes, descritivos) | existe (parcial — seleção, sem síntese de ambience) |
| Vozes | `robots/agentes/voz.py` + `bancos/vozes.py` | **existe** — Piper offline é o motor padrão; nuvem só com `motor="nuvem"` explícito |
| Dublagem | `robots/agentes/lipsync.py` + `bancos/visemas.py` | **existe** — fonema→visema, /m//p//b/ = boca fechada (teste 7/7 quadros) |
| Direção vocal | `robots/agentes/voz.py` (curador) | existe (parcial) |
| Foley | `robots/agentes/musica.py` (SFX por evento) | existe (parcial) |
| Mixagem | `robots/agentes/mixer.py` | em criação |
| Masterização / sincronização | `robots/agentes/mixer.py` + `robots/animacao2d/render.py` | em criação / existe (parcial) |

### 4.6 Núcleo de edição e pós-produção (Fase 5)

| Agente | Arquivo | Status |
|---|---|---|
| Edição (cortes, ritmo) | `robots/agentes/edicao.py` | em criação |
| Montagem | `robots/animacao2d/render.py` | **existe** |
| Renderização / compressão / formatos | `robots/animacao2d/render.py` + FFmpeg | **existe** |
| Legendas / correção de cores / grading / versões | `robots/agentes/edicao.py` (extensões) | planejado |

### 4.7 Núcleo de qualidade (Fase 5)

Agentes independentes de validação (visual, áudio, animação, consistência de personagens/cenários, continuidade narrativa, lip-sync, sincronização, integridade de arquivos, resolução, fps, quadros corrompidos, cenas duplicadas, falhas de render, legibilidade, formato). **Existe parcialmente:** validadores em cada agente (voz, imagem, música, lip-sync) + `robots/agentes/teste_fumaca.py`; o núcleo unificado de qualidade com roteamento de correção ao agente responsável é Fase 5. Nenhum vídeo é "concluído" só porque o render terminou.

### 4.8 Núcleo de influenciadores e personagens com vida contínua (Fase 6)

Framework em `robots/agentes/influenciador/` (perfil, vida, episódio, fila, teste de fumaça) — **existe** como framework. Perfil é PLACEHOLDER ("Influenciador Exemplo", 7 decisões pendentes); o personagem **não foi criado** — a identidade é pergunta para o usuário. Memória episódica em `content/influenciador-vida.json` (nasce no primeiro registro real).

### 4.9 IA mestre / orquestradora + supervisão (Fase 1)

`robots/nucleo/orquestrador.py` (mestre) + `robots/nucleo/supervisao.py` (auditoria independente). A mestre interpreta a ideia, cria o plano, divide em tarefas, distribui, controla dependências, acompanha, corrige, reexecuta, valida, gerencia recursos, aprende com resultados e registra decisões. **Não declara conclusão sem evidência verificável.** A supervisão audita as decisões e bloqueia execuções inconsistentes. (O orquestrador atual `robots/agentes/orquestrador.py` continua; a mestre é a camada acima dele.)

## 5. Modelos locais

Intercambiáveis, com origem, licença, versão, checksum e requisitos registrados no gerenciador de modelos (`robots/nucleo/modelos.py`). **Nenhum modelo foi treinado localmente — todos foram baixados e executados.** "Treinado" só se for treinado de fato, um dia.

| Modelo | Uso | Origem / licença | Versão | Checksum | Requisitos |
|---|---|---|---|---|---|
| Piper TTS 1.9.0 (+ 7 vozes pt-BR) | Vozes offline | rhasspy/piper-voices (MIT) + comunidade (CC BY-NC-SA / CC BY-NC-ND / sem licença declarada) | 1.9.0 | registrado pelo gerenciador na instalação | CPU; 211 MB venv + 423 MB vozes |
| Kokoro-82M | TTS offline (1 voz feminina pt-BR) | Kokoro (Apache 2.0) | 82M | idem | CPU/GPU leve |
| Stable Diffusion 1.5 | Imagem local (notebook) | runwayml/stable-diffusion-v1-5 | v1.5 | ver `docs/modelo-local-imagem.md` | 4 GB VRAM mín., 16 GB RAM, ~2 GB modelo |
| SDXL | Imagem local (qualidade total) | Stability AI | base+refiner | idem | 8 GB VRAM mín. (12 GB+ com refiner) — **não roda em tempo viável no notebook dele** |
| Música/SFX procedurais | Trilhas e efeitos | código próprio (`robots/mega_catalogo_audiovisual.py`) | — | — | NumPy/SciPy, CPU |
| Modelo de linguagem local | Interpretação / ideação | **a definir** (Fase 2 — nenhum escolhido ainda; não inventar) | — | — | a medir no hardware dele |
| Visão computacional | Validação visual | **a definir** (Fase 5) | — | — | idem |

## 6. Banco de dados e memória

- **Relacional:** SQLite em `robots/nucleo/banco.py` (projetos, séries, temporadas, episódios, personagens, universos, tarefas, decisões, publicações, logs).
- **Arquivos:** assets com id, metadados, versão, origem, projeto e histórico (`content/`, `workspace/validacao-personagens-v4/`, `saida/`).
- **Memória persistente:** fatos estabelecidos, aprovados e histórico de decisões.
- **Memória contextual:** o que o agente precisa saber para a tarefa atual (recuperação antes de executar).
- **Memória episódica:** o que cada personagem/influenciador viveu, episódio a episódio (alimenta continuidade).
- **Distinção obrigatória:** fatos estabelecidos × hipóteses × ideias × informações temporárias × aprovadas. Versionamento, backup e recuperação em `robots/nucleo/versoes.py`.
- **Ficha do personagem (24 campos, seção 4.2):** identidade, nome, idade narrativa, aparência, anatomia, cabelos, olhos, roupas, personalidade, comportamento, história, família, amigos, relacionamentos, preferências, objetivos, medos, experiências, conhecimentos, acontecimentos, estado emocional, situação atual, localização na história, histórico de publicações.

## 7. Hardware e compatibilidade

**O hardware do notebook do usuário AINDA NÃO FOI INFORMADO — nenhuma especificação foi inventada neste documento.** O script `robots/nucleo/hardware.py` (Fase 1) detecta CPU/GPU/RAM/VRAM/disco e registra o que o hardware suporta; o gerenciador de modelos só oferece modelos compatíveis com o detectado. O que falta saber (para o usuário informar ou o script detectar): modelo da CPU, GPU e VRAM, RAM, espaço livre em disco, sistema operacional.

Estimativas conhecidas (a medir no hardware dele): SD 1.5 em notebook com Iris Xe — minutos por imagem (2–5 min, 512×768, 20 passos); SDXL 1024 — 10–30+ min ou falta de memória (não recomendado); Piper/Kokoro — CPU, leve; render FFmpeg — CPU, depende da duração/resolução.

## 8. Riscos, limitações e gargalos (honestidade — para ele decidir)

1. **A tensão central — não existe "offline + sem IA local + nível aprovado" ao mesmo tempo.**
   - (A) Offline + sem IA local = desenho procedural (nível do v4, **não aprovado**).
   - (B) Offline + nível aprovado = modelo local de imagem no notebook dele (SD 1.5, guia em `docs/modelo-local-imagem.md`; SDXL precisa de GPU dedicada).
   - (C) Nível aprovado + sem modelo local = geração em nuvem (como hoje).
   O mesmo vale para vozes: Piper local (resolve homens; femininas incompletas — sem voz feminina idosa pt-BR; Dii tem licença CC BY-NC-ND, risco comercial) × Kokoro (1 voz feminina só) × nuvem (vozes aprovadas). **A decisão é dele; não prometer as três coisas juntas.**
2. **Vozes femininas offline incompletas:** Sofia e Camila não têm voz Piper livre; Dona Célia (Dii) soa adulta, não idosa.
3. **Música procedural:** sintetizada, não instrumentos reais — o envelope de intensidade melhora a dinâmica, não o timbre. O nível final depende da aprovação dele ao ouvir.
4. **Lip-sync:** a âncora é a palavra, não o fonema medido (marcas do Kokoro são estimadas); precisão de fonema medida exige alinhador forçado (Rhubarb, já existe em `robots/rhubarb_lipsync.py`).
5. **Roteiro:** um só arquétipo de novela (humilhação → revelação → demissão); outros dramas exigem novas variantes.
6. **Concorrência no repo:** vários workers editam os mesmos arquivos (`bancos/__init__.py`, `fases_roteiro.py`) — houve janelas de import quebrado, corrigidas na hora. O push único (regra dele) e o versionamento mitigam.
7. **Publicação:** fila ordena e controla aprovação; upload real continua manual/externo até a Fase 7 ligar as integrações oficiais (sempre como não listado/rascunho primeiro).
8. **Gargalos medidos:** a otimização (frente aberta) mede onde vai o tempo (render/encode dominam, não o Python) — números no relatório da frente.

## 9. Cronograma — 8 fases (seção 20 da Missão)

| Fase | Escopo | Status em 06/12/2026 |
|---|---|---|
| **1 — Fundação** | Estrutura, arquitetura (este documento), banco de dados, sistema de agentes, orquestrador, interface, tarefas, logs, modelos locais | **em execução hoje** |
| **2 — Produção criativa** | Ideação, storytelling, roteiros, personagens, personalidades, memória, universos | parcial: roteiro corrigido, storytelling/personalidade em criação; ideação/narrativa/direção planejadas |
| **3 — Produção visual** | Imagens, cenários, objetos, identidade visual, storyboards, animação 2D, composição | parcial: imagem/cenários existem; animação 2D parcial (rig v3); resto planejado |
| **4 — Produção sonora** | Vozes, dublagem, música, trilha, efeitos, ambiência, mixagem | parcial: vozes (Piper), música/SFX, lip-sync existem; mixagem em criação; composição/masterização planejadas |
| **5 — Pós-produção** | Edição, montagem, sincronização, renderização, qualidade | parcial: montagem/render existem; edição em criação; núcleo de qualidade unificado planejado |
| **6 — Personagens persistentes** | Influenciadores, rotina narrativa, memória episódica, continuidade, redes sociais, publicações recorrentes | framework existe (perfil placeholder); personagem não criado |
| **7 — Automação e distribuição** | Canais, calendários, publicação, agendamento, análises, relatórios | fila existe (framework); upload real planejado |
| **8 — Otimização e expansão** | Desempenho, novos agentes, novos modelos, distribuído, treinamento/ajustes locais, novas capacidades | otimização medida hoje; resto planejado |

**Prazo honesto:** o ecossistema completo é trabalho em fases — não cabe num único dia. O que cabe em HOJE (06/12/2026): arquitetura completa (este documento) + cronograma + FASE 1 (fundação) + o progresso dos agentes já em curso (Fases 2–4). O restante segue nas próximas fases, sem pular nenhuma.

## 10. O que foi entregue hoje (06/12/2026) e o que fica para as próximas fases

**Entregue hoje (com prova nos relatórios das frentes):** arquitetura completa (este documento); roteiro corrigido (S3: 16 falas, 172 palavras, CTA PARTE 3); vozes offline (Piper 1.9.0, 7 vozes pt-BR, motor padrão dos agentes de voz; amostras Luna/Dona Célia/Rafael/Carlos + Ricardo, distinta); imagem (bíblia de estilo v1.1, agente especialista, prova de distinção Dona Eulália 4–6/6, guia do modelo local SD 1.5); cenários (agente próprio, 3 novos ambientes avaliados no nível dos aprovados); áudio (3 SFX de balde/água, trava de áudio em código, agente de música por emoção, intensidade variada); lip-sync por fonema (7/7 quadros bilabiais fechados); elenco restante (props, storytelling, edição, mixer, personalidade, banco central, IA mestre), framework do influenciador e instalação offline — frentes em curso no fechamento deste documento.

**Fica para as próximas fases:** identidade do influenciador (pergunta para ele); decisão A/B/C (imagem e vozes); ouvir e aprovar as amostras Piper e os 3 novos ambientes (decidir "M. SILVA"); fiação música→montagem; núcleo de qualidade unificado; upload real (Fase 7); modelo de linguagem local (Fase 2); interface gráfica completa (Fase 1 entrega o CLI; painéis são evolução); processamento distribuído (Fase 8).

**A própria IA dele, em uma frase:** agentes especialistas (o cérebro — decidem por regras, templates e bancos) + motores locais abertos (as mãos — Piper, música/SFX procedurais, modelo local de imagem) rodando na máquina dele, sem nuvem, sem assinatura, sem chave — e a plataforma não depende desta conversa, do ChatGPT ou de qualquer serviço externo de IA para continuar funcionando.
