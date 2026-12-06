# Manifesto — Reconstrução robots/ (faixa N–Z)

Repo: noviso123/CreatorYoutube — ref main @ ca098bb (commit ca098bb66ade53bc4219a836e9825a043ef3748a)
Data da execução: 2026-12-05 (horário local -03)
Destino local: ~/workspace/projects/CreatorYoutube/robots/
Método: somente `/opt/hatch/bin/github call-read-tool --name get_file_contents` (1 tentativa por arquivo, sem token do usuário, sem acesso a credentials/). Conteúdo salvo a partir de `result.content[1].resource.text`.

## Resumo

- Total em robots/ (listagem via path="robots"): 111 itens
- Faixa N–Z (nome começando com letra n–z, ordem alfabética): 49 arquivos
- Baixados com sucesso: 35 arquivos, 1132765 bytes no total
- Falhas: 14 arquivos
- Pulados (binário/imagem): 0 nesta faixa — não há .exe/.dll nem imagens entre N–Z (os binários do repo, coletor_midia.exe e creator_native_rs.dll, estão na faixa C, fora do meu escopo)
- Verificação: todos os arquivos baixados têm o tamanho em bytes exatamente igual ao `size` informado pelo GitHub (nenhum truncado, inclusive os grandes: shorts_regras.py 246.471, studio_layouts.py 114.781, novela_2d.py 105.353, youtube.js 103.707, shorts_maker.py 101.308).

## Baixados (35)

| Arquivo | Bytes |
|---|---:|
| native_rs.py | 23241 |
| novela_2d.py | 105353 |
| novela_3d_blender.py | 14924 |
| novela_regras_3d.py | 31274 |
| orquestrador_agentes.py | 2597 |
| orquestrador_episodio_3d.py | 8178 |
| otimizar_seo_local_canais.js | 5837 |
| pasta_video.py | 13850 |
| py.js | 685 |
| radar_temas.py | 14285 |
| render_3d_bridge.py | 1909 |
| render_blender_ep01_animado.py | 11408 |
| render_blender_teste.py | 6028 |
| render_interacao_fisica_3d.py | 8596 |
| render_threejs_mp4.py | 3057 |
| render_video_3d_animado.py | 8203 |
| renderizador_2d_canonico.py | 52888 |
| renderizador_filme_16x9.py | 17503 |
| rhubarb_lipsync.py | 5535 |
| rig_personagens_2d.py | 20337 |
| rodada_campanhas_canais.py | 12028 |
| rodada_longos_canais.py | 14593 |
| rodada_shorts_canais.py | 13320 |
| roteiro.py | 59913 |
| roteiro_t02_canonico.py | 3577 |
| roteiro_viral.py | 3736 |
| roteiros_temporada_02_completa.py | 17774 |
| roteiros_temporada_03_completa.py | 29845 |
| roteiros_temporada_04_completa.py | 27703 |
| roteiros_temporadas_1_2.py | 24304 |
| shorts_maker.py | 101308 |
| shorts_regras.py | 246471 |
| state.js | 4017 |
| studio_layouts.py | 114781 |
| youtube.js | 103707 |

## Falhas (14) — NÃO baixar novamente sem aguardar / nova tentativa futura

Motivo de todas: `MCP request failed with HTTP 429: too many requests` (limite de taxa do provedor GitHub/MCP durante a sequência de downloads). Tentativa única feita conforme a regra da tarefa; nenhuma foi repetida e nenhum conteúdo foi inventado. Os arquivos NÃO existem no destino local.

| Arquivo | Bytes esperados (GitHub) | Erro |
|---|---:|---|
| personagens_2d_pro.py | 13357 | HTTP 429 too many requests |
| preparar_foto.py | 3468 | HTTP 429 too many requests |
| psicologia_avancada.py | 34794 | HTTP 429 too many requests |
| publicar_fila_pendente.js | 8144 | HTTP 429 too many requests |
| publicar_novela.js | 7594 | HTTP 429 too many requests |
| publicar_temporada_03.js | 6615 | HTTP 429 too many requests |
| publicar_temporada_04.js | 6475 | HTTP 429 too many requests |
| render_3_cenarios_3d.py | 16387 | HTTP 429 too many requests |
| svg_renderer.py | 1891 | HTTP 429 too many requests |
| tratativa_cinema_hdr.py | 20796 | HTTP 429 too many requests |
| validador_animacao_3d.py | 2098 | HTTP 429 too many requests |
| validador_pre_render.py | 15863 | HTTP 429 too many requests |
| vetor_engine.py | 2847 | HTTP 429 too many requests |
| vincular_serie_youtube.js | 10822 | HTTP 429 too many requests |

## Pulados

- Nenhum arquivo da faixa N–Z foi pulado por tipo (binário/imagem/credencial). Nada de `credentials/` foi acessado.

## Observações

- A listagem completa de robots/ tem 111 itens; a faixa N–Z corresponde a 49 arquivos (esta lista).
- Outros workers estavam baixando outras faixas no mesmo diretório `robots/` ao mesmo tempo — os arquivos de outras faixas presentes no disco NÃO fazem parte desta entrega.
- Para completar a reconstrução desta faixa, basta repetir o download dos 14 arquivos da seção Falhas em outro momento (quando o rate limit tiver expirado), com o mesmo comando.

