# Fase 1 — Auditoria da IA local e da reconstrução (rascunho local, 2026-12-05)

Cópia local: `~/workspace/projects/CreatorYoutube/` — reconstrução a partir de
`noviso123/CreatorYoutube`, ref `ca098bb` (main). Nada foi enviado ao GitHub e
nada em `credentials/` foi acessado. Credentials NÃO removidas, por ordem do Jhonatan.

## 1. Reconstrução incompleta — rate limit do GitHub (HTTP 429)

- `robots/`: 111 arquivos no repo; **80 baixados, 29 faltando** (15 na faixa A–M + 14 na faixa N–Z), todos por HTTP 429, 1 tentativa cada, sem repetição.
- Faltando (A–M): `avatar_falante.py`, `bezier_draw.py`, `blender_eevee_bridge.py`, `campanha_maker.py`, `canais.py` (156.912 bytes — núcleo de canais), `hardware_acelerador.py`, `hud_impacto.py`, `hw_accel.py`, `hw_otimizador.py`, `idioma_textos.py`, `importador_modelos_3d.py`, `integracao_canais.js`, `lab_7_versoes_stargate.py`, `materiais.py` (101.563 bytes), `mega_catalogo_audiovisual.py`.
- Faltando (N–Z): `personagens_2d_pro.py`, `preparar_foto.py`, `psicologia_avancada.py`, `publicar_fila_pendente.js`, `publicar_novela.js`, `publicar_temporada_03.js`, `publicar_temporada_04.js`, `render_3_cenarios_3d.py`, `svg_renderer.py`, `tratativa_cinema_hdr.py`, `validador_animacao_3d.py`, `validador_pre_render.py` (validador pré-render — crítico), `vetor_engine.py`, `vincular_serie_youtube.js`.
- Binários pulados por regra (não baixados): `coletor_midia.exe`, `creator_native_rs.dll`.
- Consequência: a validação item a item NÃO pode ser concluída sem esses 29 arquivos — em especial sem `canais.py`, `materiais.py` e `validador_pre_render.py`. Próximo passo: repetir só o download desses 29 depois que o rate limit expirar.

## 2. IA local — o ponto central é um só módulo

- IA local aparece em apenas **2 arquivos**: `robots/agentes/` e `robots/app_gui.py` (17 ocorrências no total).
- `robots/agentes/` é o hub: chama IA local em `http://127.0.0.1:11434/api/chat` (modelo padrão `qwen2.5:3b-gpu`, controlado por `USE_OLLAMA_LOCAL` / `OLLAMA_LOCAL_URL`) e tem fallback para o servidor agentes remotos local na porta `127.0.0.1:8082`.
- Referências a `agentes` aparecem em 10 arquivos; imports diretos confirmados em `app_gui.py`, `radar_temas.py`, `diretor_visual.py`, `roteiro.py` e `free_engine.py` (este último só usa `normalizar_texto_fala`). Também citam: `avaliador_shorts.py`, `shorts_maker.py`, `shorts_regras.py`, `studio_layouts.py`, `youtube.js`.
- Ou seja: trocar a IA local por agentes/orquestradores passa, na prática, por substituir **um** módulo (`agentes`) por uma camada de agentes — os chamadores acima passam a usar a nova camada sem reescrever cada pipeline.

## 3. Orquestrador atual é só um esboço

- `robots/orquestrador_agentes.py` (2.597 bytes) lista 8 agentes e devolve um dicionário de plano; `diagnosticar_harmonia_sistema()` devolve `"100% harmonizado"` sem checar nada de verdade. Não executa agentes nem chama nenhum modelo. É o ponto de partida, não a solução.

## Próximos passos (nesta ordem)

1. Rebaixar os 29 arquivos faltantes após o rate limit.
2. Substituir `agentes` por uma camada de agentes/orquestrador (sem IA local, sem IA local, sem agentes remotos), mantendo a mesma interface usada pelos chamadores.
3. Só então validar item a item e corrigir erros, com os arquivos completos.
