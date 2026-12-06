# Manifesto — Reconstrução retry 2: robots/ + tools/blender_mcp_addon.py

- **Repo:** noviso123/CreatorYoutube — branch `main` @ `ca098bb`
- **Working copy:** `~/workspace/projects/CreatorYoutube/`
- **Data/hora (UTC):** 2026-12-05, 13:10–13:18
- **Método:** somente `/opt/hatch/bin/github call-read-tool --name get_file_contents`
  (`{"owner":"noviso123","repo":"CreatorYoutube","path":"<arquivo>"}`), 1 tentativa
  por arquivo, 15 s entre chamadas. Parse de `result.content[1].resource.text`,
  salvo como texto exato. Nenhum acesso a `credentials/`, nenhum binário, nenhum
  outro arquivo editado por este worker.

## Correção do bug da tentativa anterior (detector de 429)

O detector anterior procurava a string `429` em **toda** a saída, incluindo o
conteúdo do arquivo. Desta vez o 429 só é procurado em campos de erro/status do
envelope MCP (`isError` / `content[0].text` quando `isError=true`); o conteúdo
em `resource.text` nunca é inspecionado para isso.

**Prova de que a correção era necessária:** `robots/canais.py` baixado com
`ok:true` contém a string `429` **1 vez dentro do próprio código** — foi
exatamente esse falso positivo que descartou o arquivo na tentativa anterior.
Nesta rodada ele foi salvo normalmente (156.912 bytes). `robots/free_engine.py`
(pré-existente) também contém `429`.

Detalhe adicional encontrado: o envelope real é
`{"ok": true, "result": {"content": [...]}}` — o parser inicial olhava
`content` no nível raiz e falhou uma vez (`NO_RESOURCE_TEXT`); corrigido para
`result.content` antes de qualquer salvamento. Nenhum arquivo foi salvo a
partir de parse errado.

## Resultado: 26 de 26 baixados, 0 falhas, 0 rate-limit real

Nenhum 429 real ocorreu em nenhuma das 26 chamadas. Todos os 25 arquivos de
`robots/` confirmados ausentes no disco antes do download; `tools/` não tinha
`blender_mcp_addon.py`.

| Arquivo | Bytes baixados (API) | Bytes em disco | Status |
|---|---|---|---|
| robots/canais.py | 156.912 | 156.912 | OK |
| robots/hardware_acelerador.py | 2.391 | 2.391 | OK |
| robots/hud_impacto.py | 44.879 | 44.879 | OK |
| robots/hw_accel.py | 36.472 | 36.472 | OK |
| robots/hw_otimizador.py | 4.033 | 4.033 | OK |
| robots/idioma_textos.py | 36.417 | 36.417 | OK |
| robots/importador_modelos_3d.py | 7.553 | 7.553 | OK |
| robots/integracao_canais.js | 13.419 | 13.419 | OK |
| robots/lab_7_versoes_stargate.py | 9.770 | 9.770 | OK |
| robots/materiais.py | 101.563 | **101.581** | OK — ver ressalva abaixo |
| robots/mega_catalogo_audiovisual.py | 32.126 | 32.126 | OK |
| robots/personagens_2d_pro.py | 13.357 | 13.357 | OK |
| robots/preparar_foto.py | 3.468 | 3.468 | OK |
| robots/psicologia_avancada.py | 34.794 | 34.794 | OK |
| robots/publicar_fila_pendente.js | 8.144 | 8.144 | OK |
| robots/publicar_novela.js | 7.594 | 7.594 | OK |
| robots/publicar_temporada_03.js | 6.615 | 6.615 | OK |
| robots/publicar_temporada_04.js | 6.475 | 6.475 | OK |
| robots/render_3_cenarios_3d.py | 16.387 | 16.387 | OK |
| robots/svg_renderer.py | 1.891 | 1.891 | OK |
| robots/tratativa_cinema_hdr.py | 20.796 | 20.796 | OK |
| robots/validador_animacao_3d.py | 2.098 | 2.098 | OK |
| robots/validador_pre_render.py | 15.863 | 15.863 | OK |
| robots/vetor_engine.py | 2.847 | 2.847 | OK |
| robots/vincular_serie_youtube.js | 10.822 | 10.822 | OK |
| tools/blender_mcp_addon.py | 371.894 | 371.894 | OK — **exato vs esperado (371.894)** |

Sanidade extra: `python3 -m py_compile` em todos os `.py` de `robots/` — nenhum
erro de sintaxe (incluindo `materiais.py` e `canais.py`).

## Ressalva honesta 1 — materiais.py: +18 bytes após o download

- Baixado às ~13:13:24 com **101.563 bytes** (tamanho medido do `resource.text`).
- Em disco agora: **101.581 bytes** (+18), mtime `2026-12-05 13:14:51 UTC`,
  posterior ao meu download.
- O arquivo continua sintaticamente válido, termina com `return saidas\n`,
  sem CRLF, e o hash SHA-256 atual é
  `cb8f80d88e6ac901e36b143cd559b32c5d8f14be9d9f7ba890ca6ceb737ca608`.
- Interpretação: outro processo/worker concomitante modificou o arquivo após
  o meu download (ver ressalva 2). **Não re-baixei** (regra: 1 tentativa por
  arquivo; re-baixar poderia sobrescrever a edição do outro worker).
- Recomendação ao orquestrador: conferir se os +18 bytes são intencionais;
  se for preciso o byte exato do GitHub, re-baixar `robots/materiais.py` do
  zero em momento sem concorrência.

## Ressalva honesta 2 — reorganização concorrente de robots/ durante o lote

Enquanto este lote rodava (13:11–13:18), outro processo reorganizou `robots/`:

- **12 arquivos pré-existentes foram MOVIDOS** (não apagados) para
  `robots/_arquivo/cenarios/` (4: `cenarios_completos_2d.py`,
  `gerador_500_cenarios_blender.py`, `gerador_cenarios_cinema_pro.py`,
  `mega_fabrica_cenarios_500.py`) e `robots/_arquivo/render-3d-blender/` (8:
  `blender_eevee_bridge.py`, `motor_animacao_3d_complexa.py`,
  `novela_3d_blender.py`, `orquestrador_episodio_3d.py`,
  `render_blender_ep01_animado.py`, `render_blender_teste.py`,
  `render_interacao_fisica_3d.py`, `render_video_3d_animado.py`), com 2
  READMEs novos nessas pastas.
- **`robots/agentes/` foi criado** (pacote com `base.py`, `cliente.py`,
  `config.py`, `orquestrador.py`, `texto.py` etc.) — não é obra deste worker.
- Por isso a contagem de `robots/` no topo não é 84 + 25 = 109: são agora
  **97 arquivos no topo** (84 − 12 movidos + 25 baixados) + `__pycache__`
  (criado pelo meu `py_compile` de sanidade) + `_arquivo/` + `agentes/`
  = 100 entradas no `ls`. **Nenhum arquivo foi perdido**: os 12 estão todos
  em `_arquivo/`, verificados um a um.
- A contagem inicial citada na tarefa ("85 arquivos") vs 84 contados por mim
  no início provavelmente já refletia essa reorganização em andamento.

## Falhas

Nenhuma. Nenhum arquivo ficou faltando, nenhum 429 real, nenhum erro de API.

## Arquivos de apoio (não fazem parte do repo)

- `/tmp/dl_one.py` — downloader com detecção correta de 429.
- `/tmp/retry2_batch.log` — log completo do lote (timestamps e bytes por arquivo).
