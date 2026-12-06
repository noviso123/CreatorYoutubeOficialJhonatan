# Manifesto — Retry de reconstrução: robots/ + tools/blender_mcp_addon.py

- **Repo:** noviso123/CreatorYoutube (main @ ca098bb)
- **Working copy:** `~/workspace/projects/CreatorYoutube/`
- **Rodada:** 2026-12-05, ~10:05–10:07 (America/Sao_Paulo)
- **Método:** somente `/opt/hatch/bin/github call-read-tool --name get_file_contents`
  (owner `noviso123`, repo `CreatorYoutube`), 1 tentativa por arquivo,
  pausa de 10 s entre chamadas, parse de `result.content[1].resource.text`
  e gravação do texto exato (UTF-8, sem alteração de quebras de linha).
- **Regra de parada:** em caso de HTTP 429, parar imediatamente (hard stop).

## Resultado da rodada

| | Quantidade |
|---|---|
| Baixados e conferidos em disco | **4** (3 via script + 1 via chamada-probe de formato) |
| Falha com hard stop (canais.py) | **1** — ver observação abaixo |
| Não tentados (parada interrompeu o lote) | **25** (24 robots/ + tools/blender_mcp_addon.py) |

## Baixados com bytes conferidos

| Arquivo | Bytes em disco | Linhas |
|---|---|---|
| `robots/avatar_falante.py` | 20.833 | 428 |
| `robots/bezier_draw.py` | 1.621 | 35 |
| `robots/blender_eevee_bridge.py` | 4.740 | 120 |
| `robots/campanha_maker.py` | 40.147 | 741 |

Conteúdo verificado: cabeçalhos legíveis e coerentes com o nome de cada
arquivo (ex.: `avatar_falante.py` abre com "Avatar Falante
Ultra-Humanizado (v13...)"). `avatar_falante.py` veio da chamada-probe
inicial de verificação de formato da ferramenta (mesma rodada, mesmo
método) e foi salvo a partir dessa resposta — não houve segunda tentativa.

## Falha / hard stop — robots/canais.py (PROVÁVEL FALSO POSITIVO)

- O detector de rate limit do script desta rodada procurava a string
  `429` (ou "rate limit") em **toda** a saída da ferramenta, incluindo o
  conteúdo do arquivo baixado.
- Na chamada de `robots/canais.py`, a resposta parcial registrada indica
  `ok: true` e `content[0].text = "successfully downloaded text file
  (SHA: 8f9772e7399214e078040a180c70eaa43b4827a8)"` — ou seja, a chamada
  à API **teve sucesso** e o "429" que disparou a parada provavelmente
  estava **dentro do conteúdo do próprio arquivo** (ex.: código que
  menciona HTTP 429 / rate limit).
- O conteúdo dessa resposta **não foi salvo** (o script descartou a
  chamada inteira ao detectar o padrão) e a saída completa não foi
  persistida — não é possível recuperar o texto sem uma nova chamada.
- Por respeito à regra de "máximo 1 tentativa por arquivo nesta rodada",
  `canais.py` **não** foi tentado novamente nesta rodada.
- **Recomendação para a próxima rodada:** corrigir o detector para
  verificar apenas campos de erro/status da resposta (ex.: `ok: false`,
  erro HTTP 429 no envelope), nunca o conteúdo do arquivo; e priorizar
  `robots/canais.py` — há forte indício de que ele é recuperável
  (SHA conhecido: `8f9772e7399214e078040a180c70eaa43b4827a8`).

## Não tentados nesta rodada (25)

Por causa da parada, estes arquivos **não chegaram a ser chamados**:

- robots/hardware_acelerador.py
- robots/hud_impacto.py
- robots/hw_accel.py
- robots/hw_otimizador.py
- robots/idioma_textos.py
- robots/importador_modelos_3d.py
- robots/integracao_canais.js
- robots/lab_7_versoes_stargate.py
- robots/materiais.py
- robots/mega_catalogo_audiovisual.py
- robots/personagens_2d_pro.py
- robots/preparar_foto.py
- robots/psicologia_avancada.py
- robots/publicar_fila_pendente.js
- robots/publicar_novela.js
- robots/publicar_temporada_03.js
- robots/publicar_temporada_04.js
- robots/render_3_cenarios_3d.py
- robots/svg_renderer.py
- robots/tratativa_cinema_hdr.py
- robots/validador_animacao_3d.py
- robots/validador_pre_render.py
- robots/vetor_engine.py
- robots/vincular_serie_youtube.js
- tools/blender_mcp_addon.py (371.894 bytes no repo — exceção ao limite de 200 KB, ainda pendente)

## Arquivo raiz agentes (0 bytes)

- **Existência registrada:** arquivo `agentes` existe na raiz do
  repo (main @ ca098bb), com **0 bytes**.
- Conteúdo não baixado (não há conteúdo a baixar). Arquivo **não criado**
  na working copy nesta rodada — apenas registrado aqui, conforme a
  tarefa. Para concluir a reconstrução, basta criar o arquivo vazio
  `agentes` na raiz da working copy.

## Pendências para a próxima rodada

1. `robots/canais.py` — retentar (provável falso positivo de 429; SHA `8f9772e7...`).
2. Os 24 arquivos robots/ restantes listados acima.
3. `tools/blender_mcp_addon.py` (371.894 bytes).
4. Criar o arquivo vazio `agentes` na raiz da working copy.
5. Corrigir o detector de 429 antes de retomar (ver observação acima).
