# Animação 2D — plumbing da camada visual (FASE 1: réplica exata)

> **Estratégia em duas fases (usuário, 06/12/2026). FASE 1 (agora):** replicar o
> formato dos 5 Shorts animados de referência com a MÁXIMA precisão possível —
> determinístico, em escala, sem atalhos. O encaixe aqui mira a RÉPLICA EXATA do
> formato, não uma versão "parecida" ou "melhorada".
> **FASE 2 (só DEPOIS da precisão máxima):** diferenciais e melhorias próprios.
> Não inverter a ordem. Diferenciais identificados vão para a seção
> "FASE 2 — NÃO FAZER AGORA" no fim deste documento, sem implementar.

## Referências do formato (alvo da réplica)

5 Shorts de referência enviados pelo usuário (análise frame a frame em curso
por agente dedicado — as técnicas + o desenho do motor vêm dessa análise):

- https://www.youtube.com/shorts/OcQHzfuk4rg
- https://www.youtube.com/shorts/mC_ZUSO7-ok
- https://www.youtube.com/shorts/k4ruw673JhE
- https://www.youtube.com/shorts/gZ5yyTHOqIs
- https://www.youtube.com/shorts/8t2M62uGIAM

Regras de fidelidade: personagens PRÓPRIOS e histórias nossas — nunca copiar os
personagens e histórias deles. O que se replica é o FORMATO (estrutura,
ritmo, gramática visual, nível de animação), não o conteúdo.

Evidência interna: `docs/padroes-virais.md` (32 vídeos reais, 20 regras) e
`docs/avaliacao-shorts-2026-12-06.md` (o que estava errado nos 5 Shorts).

## O que existe hoje (plumbing implementado)

| Peça | Arquivo | Estado |
|---|---|---|
| Elenco por canal (papéis) | `robots/animacao_2d.py`, `ELENCO_POR_CANAL` | Pronto — papéis por canal; desenhos visuais são PLACEHOLDERS (`elenco_status: placeholder_aguardando_analise_frames`), a substituir pelo desenho exato da análise de frames |
| Planejador de cenas | `robots/animacao_2d.py`, `planejar_cenas_animadas(blocos, tempos, formato, canal_id, termo)` | Pronto — determinístico, gera `plano_animacao_2d.json` em TODA rodada, nos 5 canais |
| Validador do plano | `robots/animacao_2d.py`, `validar_plano(plano)` | Pronto |
| Interface do motor | `robots/animacao_2d.py`, `renderizar_cena_animada` / `renderizar_short_animado` | Contrato definido — levanta `NotImplementedError` até o motor existir |
| Encaixe no pipeline | `robots/shorts_maker.py` (plano após o TTS; seam antes do render e no re-render de cura) + `robots/shorts_regras.py`, `renderizar_short` (delega ao motor quando `plano_animacao_2d.motor_disponivel`) | Pronto — com o motor ausente, o render segue o caminho legado e registra isso no log |
| Interatividade por nicho | `robots/roteiro_nicho.py`, `INTERACAO_POR_FORMATO` + check 15 do validador | Pronto |

## Contrato do plano (`plano_animacao_2d.json`)

Gerado em toda rodada em `<tópico>/plano_animacao_2d.json`, a partir dos blocos
do roteiro + tempos REAIS da narração (não estimados):

```json
{
  "versao_plano": "animacao-2d-v1",
  "canal_id": "drama-shorts-play",
  "formato": "drama",
  "termo": "O gerente humilha a faxineira...",
  "duracao_total_s": 54.5,
  "n_cenas": 7,
  "motor": "robots.motor_animacao_2d",
  "motor_disponivel": false,
  "elenco_status": "placeholder_aguardando_analise_frames",
  "caminho_visual": "legado_ken_burns_cards",
  "elenco": [{"id": "protagonista", "papel": "protagonista", "...": "..."}],
  "camera_regime": {"tipo": "push_in_lento", "duracao_plano_s": 25.0, "cortes_por_min": 2.5},
  "legenda_modo": "nenhuma",
  "cenas": [
    {
      "indice": 0, "bloco_idx": 0, "subcena": 0,
      "texto": "Imagine o gerente humilhando a faxineira diante de todos.",
      "inicio_s": 0.0, "fim_s": 3.4, "duracao_s": 3.4,
      "cenario": "escritorio_corporativo",
      "personagens": [
        {"id": "antagonista", "papel": "antagonista", "posicao": [300, 1100],
         "escala": 1.0, "expressao": "raiva", "acao": "apontar", "em_destaque": true},
        {"id": "protagonista", "papel": "protagonista", "posicao": [700, 1100],
         "escala": 0.9, "expressao": "vergonha", "acao": "olhar", "em_destaque": false}
      ],
      "camera": {"tipo": "push_in_lento", "duracao_plano_s": 25.0, "cortes_por_min": 2.5},
      "transicao": "deslize_suave",
      "legenda_modo": "nenhuma",
      "marcacao_visual": null,
      "interacao": {"tipo": "cliffhanger_torcida", "gatilho": "parte 2",
                    "texto": "Quer a PARTE 2? Comenta PARTE 2.", "momento": "climax"}
    }
  ]
}
```

Regras do plano (validadas por `validar_plano`): cena com 0,5–32 s; toda cena
tem ≥ 1 personagem com ação do vocabulário fechado; expressões do conjunto
fixo (`neutro, raiva, vergonha, choro, surpresa, medo, triunfo, alegria,
calmo, duvida`); posições em coordenadas 0–1000 no quadro 1080x1920.

## Elenco por canal (papéis — o desenho exato vem da análise de frames)

| Canal | Formato | Papéis |
|---|---|---|
| jhonatansatiro1 | Mistério | Detetive (protagonista), Testemunha (coadjuvante) |
| jhonatan-diaadia | Vlog | Vlogueiro (protagonista) — 1 manhã em 6–8 takes |
| spot-the-glitch | Glitch | Observador (protagonista), Anomalia (fenômeno) |
| constelacao-sistemica-terapia | Constelação | Terapeuta (protagonista), Cliente (coadjuvante) |
| drama-shorts-play | Mininovela | Protagonista, Antagonista |

## Contrato do motor (`robots/motor_animacao_2d.py`, A CONSTRUIR)

O motor é o ÚNICO componente que falta para a réplica. Ele deve implementar:

1. **`renderizar_cena_animada(plano_cena: dict, pasta_saida: Path, fps: int = 24,
   resolucao: tuple[int, int] = (1080, 1920)) -> Path`**
   Renderiza UMA cena do plano. Devolve o MP4 da cena (H.264, `resolucao`,
   `fps`, sem áudio) ou a sequência de PNGs + manifesto JSON (mesma pasta,
   `cena_<indice>_frame_%04d.png` + `cena_<indice>_manifesto.json`).
   Entrada: 1 dicionário de cena do plano (ver exemplo acima).
2. **`renderizar_short_animado(plano_completo: dict, audio_mp3: Path, srt: Path,
   saida_mp4: Path, fps: int = 24) -> Path`**
   Monta o Short completo: concatena as cenas, muxa o áudio da narração e a
   legenda SRT como faixa `mov_text`. Saída no MESMO contrato de
   `renderizar_short`: 1080x1920, H.264 High, BT.709, 48 kHz AAC estéreo,
   faststart (moov no início), `duracao_total_s` do plano (±0,5 s).
3. **`listar_personagens(canal_id: str) -> list[dict]`** e
   **`listar_acoes_suportadas() -> list[str]`** (opcional — o plumbing já
   fornece estas listas a partir dos bancos locais; o motor pode delegar).
4. **Vocabulário fechado de ações** (o motor só precisa destas):
   `andar, correr, sentar, levantar, pegar, olhar, falar, gritar, chorar,
   abrir, fechar, girar, pular, cair, filmar, tremer, desaparecer, reagir,
   apontar`.
5. **Regras de fidelidade (FASE 1):** personagens próprios; rigs 2D
   reutilizáveis por canal (mesmo personagem em todos os vídeos do canal);
   expressões do conjunto fixo; câmera conforme `camera_regime` do plano;
   marcações visuais (`seta_circulo_vermelho` no glitch,
   `documento_legivel_tela_cheia ≥ 2 s` no mistério); interatividade na cena
   indicada pelo plano; nada de IA/API na decisão de conteúdo — o plano já
   vem pronto e determinístico, o motor só executa.

## O que o caminho atual (Ken Burns + cards) replica — e o que NÃO replica

Honesto, medido na avaliação de 06/12/2026:

**Replica (e continua valendo):** gancho em 3 s com frase completa; títulos
≤ 50 chars escritos para o vídeo; faixas de duração por formato; dois regimes
de ritmo (cortes rápidos vs. planos longos); legenda por nicho; narração com
pausas e ritmo 150–160 ppm; volume −16 LUFS; faixa mov_text; metadados por
canal; tradução obrigatória do spot;
roteiro por nicho com interatividade. Tudo isso é formato/ritmo/texto — e
está implementado e testado.

**NÃO replica (gap que só o motor fecha):**
- Personagens que se MOVEM e AGEM (andam, apontam, reagem, choram): hoje há
  no máximo um avatar estático com respiro/zoom — a boca não se move (de
  propósito, o warp deformava) e nada mais se move além do Ken Burns.
- Cenas com ação contínua: hoje cada cena é UMA imagem com pan/zoom; não há
  mudança de pose, gesto antecipando a palavra, nem interação entre
  personagens no mesmo quadro.
- Continuidade visual entre cenas: hoje cada bloco troca de foto; não há o
  mesmo personagem/cenário persistindo com movimento.
- Marcação visual animada (seta/círculo que surge no glitch): hoje é estática.
- Ritmo visual por movimento interno (e não só por troca de foto): a antiga
  métrica `dopamina_ritmo_visual` do avaliador (removido em 2026-12-06)
  media materiais distintos/min — com o motor, o ritmo passa a ser medido
  por movimento real por segundo (a definir pelo agente de análise).

## O que falta para a precisão máxima (checklist)

- [ ] Análise frame a frame dos 5 vídeos entregue (agente dedicado).
- [ ] Desenhos exatos de personagens/cenários/câmera substituindo os
      placeholders de `ELENCO_POR_CANAL` (sem inventar variações).
- [ ] `robots/motor_animacao_2d.py` implementando o contrato acima.
- [ ] Piloto ponta a ponta (Fase 4, sem publicar): 1 Short por canal com
      `caminho_visual: animacao_2d`, no padrão de formato (sem trecho
      parado > 3 s, sem warp de boca, com interatividade).
- [ ] Medida de movimento real no vídeo (não só troca de foto) — a definir
      pelo agente de análise (o avaliador foi removido em 2026-12-06).

## FASE 2 — NÃO FAZER AGORA (diferenciais estacionados, sem implementar)

Registrados aqui para não se perderem — e para NÃO serem feitos antes da
réplica atingir a precisão máxima:

- **Inserts 3D curtos (3–6 s) dentro do Short 2D** (ex.: a revelação da
  novela em 3D): o caminho 3D já existe (`robots/insert_3d.py`, custo
  ~7 s/frame) e foi despriorizado nesta rodada por decisão do usuário.
- **Ramificação interativa** (o espectador escolhe o desfecho nos comentários
  e o próximo episódio segue a escolha majoritária).
- **Enigmas com dificuldade adaptativa** (o erro a achar muda conforme o
  desempenho anterior do canal).
- **Variações de estilo visual por temporada** (mesmo formato, nova paleta
  por arco narrativo).
