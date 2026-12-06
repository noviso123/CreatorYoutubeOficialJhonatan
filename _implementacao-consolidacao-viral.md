# Implementação — consolidação 3D + docs + CI + viral

Data: **2026-12-05** (trabalho executado ~13:10–13:15 UTC; estado do disco ao
fim: `robots/` com 91 arquivos). Base: `_validacao-inventario-erros.md`
(2026-12-05, ~13:07 UTC). Detalhes completos das decisões em
`docs/consolidacao-3d.md` e `docs/viral-playbook.md`.

> Alvo móvel: durante a execução, o worker de retentativa recuperou vários
> arquivos com HTTP 429 (`canais.py`, `hw_accel.py`, `hud_impacto.py`,
> `hardware_acelerador.py`, `idioma_textos.py`, `materiais.py`,
> `psicologia_avancada.py`, `personagens_2d_pro.py`, `preparar_foto.py`,
> `integracao_canais.js`, `publicar_fila_pendente.js`, `hw_otimizador.py`,
> `importador_modelos_3d.py`, `lab_7_versoes_stargate.py`,
> `mega_catalogo_audiovisual.py`). Números e pendências abaixo valem para o
> estado das 13:15 UTC de 2026-12-05.

## 1. Consolidação 3D — decisões

| Decisão | Escolhido (mantido em `robots/`) | Arquivado em `robots/_arquivo/` |
|---|---|---|
| Caminho de render 3D | **Three.js + Playwright** (`render_threejs_mp4.py`, `gerar_episodio_piloto_threejs.py`, `render_3d_bridge.py`) — único caminho com piloto completo, sem Blender instalado, e usado pelo motor central `novela_2d.py:776` | `render-3d-blender/` (8 arquivos: `novela_3d_blender.py`, `blender_eevee_bridge.py`, `render_blender_teste.py`, `render_blender_ep01_animado.py`, `render_interacao_fisica_3d.py`, `render_video_3d_animado.py`, `orquestrador_episodio_3d.py`, `motor_animacao_3d_complexa.py`) |
| Catálogo de cenários | **`gerador_cenarios_master.py`** (`obter_cenario_completo`) — único importado por entry point (`novela_2d.py:1488`) | `cenarios/` (4 arquivos: `gerador_500_cenarios_blender.py`, `mega_fabrica_cenarios_500.py`, `gerador_cenarios_cinema_pro.py`, `cenarios_completos_2d.py`) |
| Motor de ações 3D | **`motor_acoes_humanas_3d.py`** (12 ações) | `motor_animacao_3d_complexa.py` (6 ações, sobreposto) — em `render-3d-blender/` |
| Motor de novela 2D | **Nenhum arquivamento.** `fabrica_novela_2d.py` é biblioteca do motor central: `novela_2d.py:62` importa 14 nomes dela em top-level sem guarda. Arquivar quebraria `novela_2d.py`. | — |

- Mantidos como bibliotecas (não concorrentes): `robots/cenarios_3d.py`
  (dependência do mestre e fallback de `novela_2d.py:828`) e
  `robots/renderizador_2d_canonico.py`.
- Nada foi apagado; cada diretório de arquivo tem README com a decisão e o
  procedimento de reativação.
- Ajuste mínimo de import: só a docstring de `gerador_cenarios_master.py:8`,
  que citava `cenarios_completos_2d.py` (agora arquivado).

## 2. Docs — arquivos editados

- `README.md` — reescrito: removido "renderização 4K" (pipeline é 1080p:
  1920×1080 longos, 1080×1920 Shorts); estrutura corrigida (`youtube_fast.exe`
  ausente — só fontes Go; `hw_accel.py` recuperado); comando de execução
  mantido com nota de pré-requisitos; seção de validação sem os testes
  inexistentes.
- `CLAUDE.md` — removidos do checklist `node --check robots/text.js`,
  `python test_pipeline_completo.py`, `python testar_validacao_campanha.py`
  (nota de remoção registrada); hashes SHA-256 recalculados em 2026-12-05
  (6 divergem do registro de 30/11; `integracao_canais.js` recuperado e
  confere: `7b1e41d90d40`); carimbo "✅ PASSOU (Íntegro e Validado
  Localmente)" removido → status "⚠️ INCOMPLETO" com o motivo; linha de
  registro 2026-12-05 adicionada.
- `MEMORANDO_PROJETO_IA.md` — mesmos acertos de hashes/status; itens 18–19
  e mapa corrigidos (`robots/text.js` → `robots/roteiro.py`); passo 4 do
  protocolo sem os dois testes inexistentes; R07 corrigido (`f < 3` não
  existe em `shorts_maker.py` — o mecanismo é `thumbnail_frame0`, linhas
  1306–1350).
- `docs/security.md`, `docs/technical-debt.md`, `docs/pipeline.md` — aviso no
  topo: descrevem o video-maker JS original, NÃO o pipeline Python atual.
- Criados: `docs/consolidacao-3d.md` (registro de todas as decisões) e
  `docs/viral-playbook.md` (ver §4).

## 3. CI + `.gitignore` + `package.json`

- Criado `.github/workflows/ci.yml` — `py_compile` em `robots/` (inclui
  `_arquivo/`), `node --check` nos 6 JS principais, `python testar_regras.py`
  (Python 3.12, Node 24). YAML validado.
- `.gitignore` — adicionados `saida/`, `content/*.json` com exceção
  `!content/canais.json`, `*.exe`, `*.dll`, `native_rs/target/`,
  `native_orchestrator/target/`. Verificado com `git check-ignore` em repo de
  teste: `content/canais.json` NÃO é ignorado; `content/fila-revisao.json`,
  `saida/`, `native_rs/target/`, `native_orchestrator/target/`, `*.exe`,
  `*.dll` são ignorados.
- `package.json` — limpo da herança `filipedeschamps/video-maker`: `name`
  `video-maker` → `creator-youtube`; removidos `main: index.js` e
  `start: node .` (arquivo inexistente); `repository`/`bugs`/`homepage` →
  `github.com/noviso123/CreatorYoutube`; descrição atualizada; removidas as
  deps mortas `readline-sync` e `sbd` (zero `require()` em toda a árvore);
  mantidas `express` (usado em `robots/youtube.js:1` e
  `conectar_youtube.js:11`) e `googleapis` (usado em `robots/youtube.js:861`,
  `auditar_videos_canais.js`, `checar_cota_canal.js`,
  `otimizar_seo_local_canais.js`); scripts mantidos: `connect` e `publish`
  (apontam para arquivos existentes).

## 4. Viral

- Criado `docs/viral-playbook.md` — gancho nos 3 s (meta ≤ 2,6 s, antítese em
  2ª pessoa), retenção (cortes 2,2–3,0 s / 1,0–1,8 s no drama, legendas 2–3
  palavras, durações 75–120 s e 1860–2760 s), loops (ponte de loop infinito,
  frase suspensa), CTA de palavra única só no final, títulos ≤ 50 chars com 1
  palavra em caixa alta + thumbnails nos 3 primeiros frames, SEO (tags ≤ 28 /
  ≤ 60 chars, idioma alinhado, localização, hashtags), cadência e
  anti-repetição (bloqueio de 60 dias por tema, clipe no máximo 1 vez). Tudo
  com referência a arquivo/linha (`roteiro_viral.py`, `shorts_regras.py`,
  `novela_regras_3d.py`, `otimizar_seo_local_canais.js`).
- **Checks no validador pré-render: NÃO implementados — pendente.**
  `robots/validador_pre_render.py` continua ausente no disco (HTTP 429).
  O playbook (§8) traz a especificação dos 10 checks mínimos a implementar
  nele quando for rebaixado, na assinatura já usada por
  `robots/shorts_maker.py:1355-1357`. Não foi criado validador do zero.

## 5. Validação (2026-12-05, ~13:15 UTC)

| Verificação | Resultado |
|---|---|
| `python3 -m py_compile robots/*.py robots/_arquivo/*/*.py` | **OK** (todos, incluindo movidos e canônicos) |
| `node --check` (youtube.js, otimizar_seo_local_canais.js, auditar_videos_canais.js, checar_cota_canal.js, integracao_canais.js, conectar_youtube.js, publicar_ultimo_video.js) | **OK** |
| `python3 testar_regras.py` | **9/9 OK** (estava 8/9 no início do dia; `mega_catalogo_audiovisual.py` recuperado às 13:13) |
| `python3 testar_idioma.py` | **2/2 OK** (estava 1/2; `idioma_textos.py` recuperado) |
| `py_compile` nos 11 arquivos recuperados durante o dia | **OK** |
| `grep` por imports dos 12 arquivos arquivados em `robots/*.py` ativos | **Nenhum importador** (só a docstring corrigida do mestre) |
| `.github/workflows/ci.yml` | YAML válido |
| `.gitignore` (repo de teste) | Negação de `content/canais.json` funciona |

## 6. Pendências (não resolvidas nesta tarefa)

1. `robots/validador_pre_render.py` — ainda ausente (HTTP 429). Sem ele, os
   checks virais do playbook (§8) não podem ser implementados e a barreira de
   validação em `shorts_maker.py:1355` segue com fallback silencioso.
2. `robots/validador_animacao_3d.py` — ainda ausente (HTTP 429).
   `gerar_episodio_piloto_threejs.py` (piloto do caminho canônico) falha no
   import até o rebaixamento.
3. Ainda ausentes (HTTP 429): `robots/tratativa_cinema_hdr.py`,
   `robots/vetor_engine.py` (quebra `rig_personagens_2d.py:13`),
   `robots/publicar_novela.js`, `robots/publicar_temporada_03.js`,
   `robots/publicar_temporada_04.js`, `robots/vincular_serie_youtube.js`,
   `robots/render_3_cenarios_3d.py`, `robots/svg_renderer.py`.
4. **Segurança (sem reproduzir valores):**
   `robots/gerar_catalogo_completo_3d_realista.py` contém uma credencial de
   API embutida no código — migrar para variável de ambiente/`credentials/`
   antes de qualquer uso.
5. Divergência doc × configuração (fora do escopo, registrada no inventário
   §6.5 e não alterada aqui): `MEMORANDO_PROJETO_IA.md` R02/R03 falam de
   canal genérico `jhonatan-satiro` e credencial por canal em
   `credentials/channels/<id>/`, mas `content/canais.json` não tem canal
   `jhonatan-satiro`, todos os 5 canais têm `nichado: true` e todos usam o
   mesmo `credentials/google-youtube.json`. Decisão do Jhonatan pendente.
6. `robots/agentes/` (substituição da IA local) e `robots/agentes/` não
   foram tocados — outro worker cuida disso, conforme a tarefa.
