# Manifesto de reconstrução — robots/ (A–M)

Repo: `noviso123/CreatorYoutube` — branch/ref `ca098bb` (main @ ca098bb66ade53bc4219a836e9825a043ef3748a).
Data da execução: 2026-12-05. Método: `github call-read-tool --name get_file_contents` por arquivo; conteúdo salvo exato (texto) em `~/workspace/projects/CreatorYoutube/robots/`.

## Resumo

- Total de entradas em `robots/` no repo: **111 arquivos** (sem subdiretórios).
- Faixa A–M (primeira letra a–m): **62 arquivos**.
- **Baixados com sucesso: 45 arquivos, 1586751 bytes** (tamanho salvo = tamanho informado pelo GitHub em todos os casos).
- **Falhas: 15 arquivos** (ver abaixo).
- **Pulados (binários): 2 arquivos** (ver abaixo).

## Baixados (45)

| Arquivo | Bytes |
|---|---:|
| `agendador_grade_completa.py` | 30334 |
| `agendador_longos_grade.py` | 17402 |
| `app_gui.py` | 211050 |
| `aprendizado_roteiro.py` | 1032 |
| `audio_sfx_procedural.py` | 2979 |
| `auditar_videos_canais.js` | 2680 |
| `auditoria_ia.py` | 5727 |
| `auto_diario.py` | 1214 |
| `avaliador_shorts.py` | 35429 |
| `avatar_3d.py` | 98118 |
| `catalogo_master_midias.py` | 73264 |
| `cenarios_3d.py` | 23537 |
| `cenarios_completos_2d.py` | 8740 |
| `checar_cota_canal.js` | 2356 |
| `corpo_inteiro_2d.py` | 10014 |
| `criar_atalhos.ps1` | 1169 |
| `desempenho_canais.py` | 1322 |
| `diretor_visual.py` | 16540 |
| `elenco_modular_2d.py` | 31823 |
| `engajamento.py` | 44791 |
| `fabrica_novela_2d.py` | 34705 |
| `fabrica_series_auto.py` | 7943 |
| `agentes` | 24110 |
| `free_engine.py` | 518811 |
| `gerador_500_cenarios_blender.py` | 14438 |
| `gerador_cenarios_cinema_pro.py` | 9671 |
| `gerador_cenarios_master.py` | 8991 |
| `gerador_enigma_visual.py` | 51309 |
| `gerar_catalogo_completo_3d_realista.py` | 13875 |
| `gerar_episodio_piloto_threejs.py` | 3413 |
| `gerar_filme_completo_16x9.py` | 15730 |
| `gerar_temporada_03_lote.py` | 18126 |
| `gerar_temporada_04_lote.py` | 17175 |
| `gerar_temporada_completa_10_eps.py` | 14541 |
| `gerar_tudo_1_clique.py` | 6120 |
| `gerar_video.py` | 7938 |
| `gerar_video_3d_ultra_realista.py` | 5802 |
| `limpar_publicados.py` | 24685 |
| `lipsync_audio_3d.py` | 4342 |
| `mega_fabrica_cenarios_500.py` | 12544 |
| `midia_segura.py` | 100157 |
| `motion_editorial.py` | 26170 |
| `motor_acoes_humanas_3d.py` | 8787 |
| `motor_animacao_3d_complexa.py` | 5497 |
| `motor_autonomo_roteiro.py` | 12350 |

## Falhas (15) — HTTP 429 (rate limit do GitHub)

Todas as 15 falhas retornaram `MCP request failed with HTTP 429: too many requests` do conector GitHub. Cada arquivo foi tentado 1x, conforme a regra da tarefa. **Não houve nova tentativa após o 429** (hard stop de rate limit). Os arquivos abaixo **não estão no disco local** e precisam de uma nova rodada de download (em outra tentativa/sessão, após o rate limit expirar).

| Arquivo | Bytes esperados | Erro |
|---|---:|---|
| `avatar_falante.py` | 20833 | HTTP 429 — too many requests |
| `bezier_draw.py` | 1621 | HTTP 429 — too many requests |
| `blender_eevee_bridge.py` | 4740 | HTTP 429 — too many requests |
| `campanha_maker.py` | 40147 | HTTP 429 — too many requests |
| `canais.py` | 156912 | HTTP 429 — too many requests |
| `hardware_acelerador.py` | 2391 | HTTP 429 — too many requests |
| `hud_impacto.py` | 44879 | HTTP 429 — too many requests |
| `hw_accel.py` | 36472 | HTTP 429 — too many requests |
| `hw_otimizador.py` | 4033 | HTTP 429 — too many requests |
| `idioma_textos.py` | 36417 | HTTP 429 — too many requests |
| `importador_modelos_3d.py` | 7553 | HTTP 429 — too many requests |
| `integracao_canais.js` | 13419 | HTTP 429 — too many requests |
| `lab_7_versoes_stargate.py` | 9770 | HTTP 429 — too many requests |
| `materiais.py` | 101563 | HTTP 429 — too many requests |
| `mega_catalogo_audiovisual.py` | 32126 | HTTP 429 — too many requests |

## Pulados — binários (2)

| Arquivo | Bytes | Motivo |
|---|---:|---|
| `coletor_midia.exe` | 6880768 | binário — não baixado por regra (sem .exe/.dll/imagens) |
| `creator_native_rs.dll` | 186880 | binário — não baixado por regra (sem .exe/.dll/imagens) |

## Fora de escopo (N–Z)

49 arquivos de `robots/` começando com N–Z não fazem parte desta faixa (outro worker). Observação: arquivos N–Z já estavam presentes no diretório local no momento da verificação — foram escritos por outro processo, não por este worker.

## Observações

- Nenhum arquivo de `credentials/` foi acessado ou baixado.
- Nenhum valor de credencial foi reproduzido, copiado ou incluído neste manifesto ou em qualquer arquivo.
- Arquivos grandes da faixa foram baixados integralmente em uma única chamada, incluindo `free_engine.py` (518.811 bytes), `app_gui.py` (211.050 bytes) e `canais.py` — este último falhou por 429, não por tamanho. `canais.py` (156.912 bytes) está entre as falhas a retentar.
- Tamanhos salvos conferidos byte a byte contra o `size` informado pela API do GitHub; nenhum arquivo apresentou divergência de tamanho.
- Verificação final: os 45 arquivos OK existem no disco em `~/workspace/projects/CreatorYoutube/robots/` com os tamanhos registrados.
