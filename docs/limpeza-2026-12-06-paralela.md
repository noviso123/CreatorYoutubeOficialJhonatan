# Limpeza paralela — CreatorYoutube (06/12/2026 ~13:47–13:55)

Limpeza feita em paralelo ao piloto v4, por ordem do usuário ("limpar, excluir e remover todo o lixo, item a item"). Só na cópia local — **nenhum push ao GitHub** (o push único é do pai, depois do v4). Nada foi apagado por palpite: cada item tem evidência de não-uso (grafo de imports AST, require(), subprocess, referências em docs/código, git log, mtime). Item sem prova clara foi MANTIDO e listado em "Questionáveis".

Protegidos e não tocados: `credentials/`, `.git/`, `robots/animacao2d/personagens.py`, `robots/animacao2d/cenarios.py`, `robots/animacao2d/render.py`, `docs/prompt-mestre-2d.md`, `docs/diretrizes-gerais-2d.md`, `piloto_drama_2026-12-06/correcao_v3/` e `correcao_v4/`.

## Antes / depois (medido com `du -sh`)

| Medida | Antes | Depois |
|---|---|---|
| Cópia total `projects/CreatorYoutube/` | 1,2 GB | **13 MB** |
| `videos/` | 932 MB | 176 KB (só `provas_sociais/`) |
| `node_modules/` | 257 MB | 0 (apagado, reinstalável) |
| `content/` | 14 MB | ~1 MB |
| `robots/` | 9,5 MB | ~9,4 MB |
| `assets/` | 3,9 MB | ~620 KB |
| `web_3d_engine/` | 1,5 MB | 0 |
| `saida/` | 20 KB | 20 KB (já estava vazia de duplicados) |
| Piloto `piloto_drama_2026-12-06/` | 199 MB | 199 MB (não tocado, fora do repo) |

**Total liberado: ~1.212 MB (~1,18 GB).** Desse total, só ~5,5 MB era versionado (vai para o GitHub no próximo push); o resto (~1.207 MB) era gitignorado e só ocupava disco. O conteúdo versionado da cópia soma ~10,8 MB (`git ls-files`) — o repo já era leve; o ganho foi de disco e de superfície morta.

## Lote A — gerados e caches (gitignore, ~1.207 MB)

| Item | Tamanho | Motivo | Evidência |
|---|---|---|---|
| `videos/` (inteiro, exceto `provas_sociais/`) | 932 MB | 5 `shorts.mp4` da bateria reprovada (461 MB), 411 MB de WAVs, 23 MB de MP3 de voz, 34 MB `avatar_falando.mp4` | Bateria já publicada no YouTube como não listada; tudo gerado e recriável pelo pipeline; nenhum arquivo é insumo do v4 (o áudio do v4 vive em `correcao_v3/v4`, protegido). Checado antes: `grep -r "videos/" robots/` — só referências de saída (o próprio `limpar_publicados.py` limpa `videos/` de publicados) e docstrings; nenhum script lê `videos/` como insumo |
| `node_modules/` | 257 MB | Dependências JS | `package.json` existe e lista só 2 dependências (`express`, `googleapis`); `package-lock.json` existe. Volta com `npm install` / `npm ci` |
| `__pycache__/` + `*.pyc` (8 dirs, 116 arquivos) | 4,8 MB | Cache de bytecode | Regenerado a cada execução; gitignore. Obs.: as rodadas de teste recriam o cache (~5 MB) — apagado de novo ao fim |
| `content/output-drama-shorts-play.mp4` | 13 MB | Render órfão 1080x1920, 53,47 s, 06/12 12:59 | Zero referências em código/docs; forma par com o metadado da geração anterior (`youtube-metadata-drama-shorts-play.json`, também apagado); o piloto vigente é o v3 (`aEVevtr-lqM`), preservado no YouTube |

## Lote B — versionados mortos (~5,5 MB, 84 arquivos rastreados apagados)

### Docs datados / duplicados / caminho abandonado (~62 KB)

| Item | Tamanho | Motivo | Evidência |
|---|---|---|---|
| `docs/auditoria-2026-12-05.md` | 24.689 B | Snapshot datado de 05/12, parte desatualizada (novela 3D como frente, aprendizado "não implementado") | 0 referências fora dele; preservado no histórico do git (`9603d83`) |
| `docs/refatoracao-2026-12-05.md` | 2.963 B | Resumo da remoção de API/IA | Redundante com `docs/agentes-sem-api.md` (canônico, mantido); 0 refs |
| `docs/limpeza-2026-12-05.md` | 14.300 B | Registro da limpeza de 05/12 | Já factualmente errado (§121 lista como "mantidos" arquivos que o `a27fdd7` depois apagou); 0 refs; `git show a27fdd7` preserva a lista |
| `docs/consolidacao-3d.md` | 11.784 B | Elege Three.js + Playwright como render 3D canônico | Direção atual descarta 3D por completo; só citado em `docs/auditoria-2026-12-05.md` (também apagado) |
| `docs/MAPA_ARQUITETURAL_ORQUESTRADOR_MULTI_AGENTES.md` | 8.609 B | Mapa "The Office"/Mobius | Duplicata de `docs/auditorias/MAPA_ORQUESTRACAO_MULTI_AGENTES_CREATOR_YOUTUBE.md` (13.545 B, mais completo, mantido) |

### Content pequeno (~17 KB)

| Item | Tamanho | Motivo | Evidência |
|---|---|---|---|
| `content/MANUAL_DEFINITIVO_PRODUCAO_V4.md` | 3.619 B | Manual V4 contradiz a direção atual | "Avatar 3D", "Quality Gate 25/25" e "Régua ≥ 95.0" (gate removido 06/12), durações 18–23 s; `content/canais.json:187` aponta para o manual V3 (já apagado), nem para este; 0 refs |
| `content/README.md` | 61 B | Stub genérico da era do video-maker original | Só diz "Folder for downloaded or generated content"; 0 refs |
| `content/analise-metricas.json` | 12.563 B | Snapshot de 05/12 (117 publicações) | Só o gerador escreve (`robots/analise_metricas.py:428,432`); nenhum código lê; regenerável a qualquer momento; insumos já atualizados depois (06/12) |
| `content/youtube-metadata-drama-shorts-play.json` | 526 B | Metadado da geração anterior | Suplantado por `content/youtube-metadata.json` (v3, `aEVevtr-lqM`); 0 refs |
| `content/native-orchestrator-ultima.json` | 504 B | Log de execução antiga, tema de IA/LLMs | `executado_em` é o literal `"timestamp_1795638322"` (placeholder); não existe mais `native_orchestrator/`; nenhum código lê |

### Nativos mortos (binários inexistentes, só fallback roda)

| Item | Tamanho | Motivo | Evidência |
|---|---|---|---|
| `native_rs/` (Cargo.toml, Cargo.lock, src/lib.rs, .cargo/config.toml) | 56 KB | Acelerador Rust SIMD nunca compilado neste disco | Nenhum binário (sem `target/`, sem `.so`/`.dll`); `robots/native_rs.py` (shim, mantido) diz que sem a DLL segue pelo fallback sem erro; o motor 2D atual não importa `native_rs` |
| `native_go/` (go.mod, main.go, launcher.go) | 16 KB | Checagem de cota em Go, binário inexistente | `youtube_fast.exe` não existe; `robots/agendador_grade_completa.py:490` já faz fallback para `node robots/checar_cota_canal.js`; `launcher.go` é Windows-only |

### 3D / projeto estranho

| Item | Tamanho | Motivo | Evidência |
|---|---|---|---|
| `web_3d_engine/` (cena_3d_threejs.html + vendor/ three.js 0.169.0) | 1,5 MB | Engine 3D Three.js | Referenciado só por `robots/render_threejs_mp4.py` (apagado junto) e `docs/consolidacao-3d.md` (apagado junto); `three`/`playwright` nem estão instalados |
| `viralstick/` (45 arquivos) | 348 KB | Kit externo ViralStick (boneco de palito) copiado para dentro | README diz que é kit externo embutido; só referência fora dele: `robots/render_3d_bridge.py:14` (apagado junto); `docs/animacao-2d-referencias.md:448-499` já o rejeitou (boneco de palito, render 2–5 fps); motor 2D atual não usa nada dele |
| `assets/modelos_3d/personagens/protagonista.glb` | 3,2 MB | Modelo 3D | Único carregador era `web_3d_engine/cena_3d_threejs.html` (apagado junto) |
| `assets/banco_cenarios_500_hd/catalogo_500_cenarios.json` | 160 KB | Catálogo morto | 0 refs em código; os 510 PNGs que lista não existem |
| `assets/banco_cenarios_hd/banco_cenarios_metadata.json` | 8 KB | Catálogo morto | 0 refs; os 21 PNGs listados não existem |

### Código 3D morto em `robots/` (~36 KB)

| Item | Tamanho | Motivo | Evidência |
|---|---|---|---|
| `robots/gerar_catalogo_completo_3d_realista.py` | 11 KB | Dicionário de prompts 3D p/ API Cloudflare/FLUX já removida | `in-degree` 0 em AST; `__main__` só imprime "GERAÇÃO DESATIVADA". **Correção de registro:** no arquivo atual NÃO há token/credencial — o grep só encontra menções históricas à remoção de 05/12. O token já tinha saído em 05/12; apagar o arquivo remove só os prompts. (O token segue no histórico antigo do git, como antes.) |
| `robots/gerar_episodio_piloto_threejs.py` | 4,3 KB | Piloto 3D antigo | `in-degree` 0; `BASE_DIR` fixo Windows inexistente; só citado em `testar_regras.py` (ajustado, ver abaixo) e `docs/consolidacao-3d.md` |
| `robots/render_threejs_mp4.py` | 5,7 KB | Serve a cena 3D via HTTP local | Importado só pelos dois arquivos acima (mortos) |
| `robots/insert_3d.py` | 5,5 KB | Insert 3D com GLB | Só importado por `testar_regras.py` (ajustado, ver abaixo); usa o GLB apagado |
| `robots/validador_animacao_3d.py` | 2 KB | Validador 3D | Importado só por `gerar_episodio_piloto_threejs.py` |
| `robots/lipsync_audio_3d.py` | 4,2 KB | Lip-sync 3D (Shape Keys/Blender) | Importado só pelos dois arquivos mortos acima |
| `robots/render_3d_bridge.py` | 1,8 KB | Ponte Node/Three.js | Importado por `gerador_cenarios_master.py:144` e `novela_2d.py:774`, **ambos dentro de `try/except Exception: pass`** com fallback 2D canônico em seguida — apagar só faz o `try` falhar e cair no fallback |

### Fachadas sem consumidor em `robots/animacao2d/` (~1,4 KB)

| Item | Tamanho | Motivo | Evidência |
|---|---|---|---|
| `robots/animacao2d/acoes.py` | 709 B | Fachada que reexporta `bancos/` | Zero referências no corpus; `render.py` importa `bancos` direto |
| `robots/animacao2d/eventos.py` | 753 B | Fachada que reexporta `bancos/` | Zero referências; idem |

### Ajuste no teste (não é exclusão de lixo, é coerência)

`testar_regras.py` cobria o código 3D morto: a lista de sintaxe incluía `robots/insert_3d.py` e `robots/gerar_episodio_piloto_threejs.py`, e `test_insert_3d_limites` importava `robots.insert_3d`. Seguindo o precedente já usado no próprio arquivo ("REMOVIDO em 2026-12-06: robots/avaliador_shorts.py"), removi os dois caminhos da lista e apaguei o teste `test_insert_3d_limites` com comentário de remoção. Total de testes: 28 → 27.

## Testes após as exclusões

| Teste | Resultado |
|---|---|
| `py_compile` em todos os `.py` restantes | **108/108 OK, 0 falhas** |
| `node --check` em todos os `.js` restantes | **14/14 OK, 0 falhas** |
| `testar_regras.py` (com `~/workspace/.venv-kokoro/bin/python`, que tem cv2 + requests + imageio_ffmpeg) | **27/27 OK** |
| `testar_idioma.py` | **2/2 OK** |

Ressalva ambiental (não causada pela limpeza): com o Python do sistema, 3 testes dão `ModuleNotFoundError: No module named 'cv2'` (`validador_pre_render.py` importa cv2); com `~/.venv-anim2d`, 2 erros por falta de `requests` e `imageio_ffmpeg`. Os 3 erros somem no venv-kokoro. Nenhum erro menciona arquivo apagado. Nada precisou ser restaurado com `git checkout`.

## Mantidos — questionáveis / pendentes (não apagados)

| Item | Tamanho | Motivo de manter |
|---|---|---|
| `MEMORANDO_PROJETO_IA.md` (raiz) | 13.570 B | Único doc com escrita por código vivo (`robots/auditoria_ia.py` atualiza a seção de auditoria nele); apagar quebra o script. Conteúdo desatualizado (cita 3D, Quality Gate, caminhos Windows) — precisa ser **reescrito/atualizado**, não apagado |
| `content/novela_playlists.json` | 359 B | Único registro local dos IDs das 7 playlists da novela no YouTube (dado externo, não regenerável); a novela continua viva no código. Manter até os IDs estarem em lugar canônico (`content/canais.json` ou `playlists-cache.json`) |
| `robots/novela_regras_3d.py` | 32 KB | 7 importadores vivos (`orquestrador.py`, `app_gui.py`, `gerar_tudo_1_clique.py`, `roteiro_viral.py`, `validador_pre_render.py`, `testar_regras.py`); helpers vivos (título ≤50 chars, CTA, gancho). Exige extrair os helpers para um módulo 2D antes de apagar o resto |
| `robots/avatar_3d.py` | 96 KB | 4 importadores lazy guardados por `avatar_3d_disponivel()`, que é sempre `False` (os diretórios de pose não existem) — nunca executa, mas apagar exige limpar os 4 ramos lazy nos importadores |
| `robots/cenarios_3d.py` | 23 KB | Chamador vivo (`novela_2d.py:826-829`, 3º fallback de `make_bg()` em `try/except`); é desenho em perspectiva via PIL, não Three.js. Decidir junto com o destino de `novela_2d.py` |
| `robots/gerador_cenarios_master.py` | 8,8 KB | Importado só por `novela_2d.py:1486`; vivo só enquanto a novela legada viver |
| `robots/avatar_falante.py` | 25 KB | Pipeline legado ainda o chama (`shorts_maker.py`, `shorts_regras.py`); superseded pelo rig `animacao2d/`. Só apaga quando o legado for aposentado |
| `robots/otimizar_seo_local_canais.js` | 6,9 KB | CLI manual (`node ... <canal>`), nenhum chamador em código; confirmar com o Jhonatan se ainda roda à mão |
| `robots/auditoria_ia.py` | 5,6 KB | CLI manual que alimenta o memorando; nome "IA" é legado (só calcula SHA-256). Decidir junto com o memorando. Obs.: `ARQUIVOS_MONITORADOS` lista `robots/auto_diario.py`, que **não existe** |
| `robots/native_rs.py` (wrapper) | 23 KB | Shim de fallback inofensivo; removê-lo exigiria tocar os 6 importadores |
| `robots/animacao2d/medir_gap.py` | 11 KB | Ferramenta dev de medição do motor 2D atual; manter por enquanto |
| `robots/animacao2d/testar_cenarios.py` | 8,4 KB | CLI dev de teste do motor atual; manter ou apagar com aval do time do v4 |
| `tools/rhubarb/` | 176 KB | Só fontes/docs (`rhubarb.exe` 2,7 MB não existe mais); único importador do wrapper é `fabrica_novela_2d.py` — checar uso antes de decidir |
| `assets/jhonatan-avatar-preparado.png` | 620 KB | **Vivo e 2D** — foto de perfil usada por `robots/canais.py` e pelo avatar 2D (`avatar_falante`) |
| `videos/*/provas_sociais/*.png` (4 PNGs) | 176 KB | Referência de prova social do piloto v1; preservados na restauração do `videos/` |
| `piloto_motor/` **ou** `publicacao/` (pastas do piloto v1) | ~40 MB cada | Quase o mesmo piloto: 15 arquivos byte-idênticos + fotos com nomes diferentes e conteúdo igual; os `shorts.mp4` de 13 MB diferem (renders distintos). Manter as duas até o v4 ser aprovado; apagar uma libera ~40 MB |
| `piloto_drama_2026-12-06/correcao_v2/` (resto, fora os mixes) | ~44 MB | `shorts.mp4` 10 MB (v2 apagado do YouTube), `mix_bruto.wav` 10 MB, etc. Os mixes finais (`mix_final.wav`, `mix_voz.wav`) são insumo do v4 — manter até o v4 ser concluído/publicado |
| `piloto_drama_2026-12-06/saida/` (fotos coletadas) | 3,3 MB | 13 JPGs externos + `shorts-voice.mp3`; direção atual é 100% criação própria, sem coleta — legado do formato antigo; pequeno, único registro visual da coleta original |
| Cluster legado (`free_engine.py`, `shorts_maker.py`, `novela_2d.py`, `canais.py`, `materiais.py`, `midia_segura.py`, `roteiro*.py`, `renderizador_2d_canonico.py`, etc.) | — | Não é código morto pelo grafo — é um pipeline inteiro interligado e alcançável pela GUI/agendador. Apagá-lo é aposentar o pipeline legado (decisão de produto), não limpeza. A direção "só 2D, sem coleta externa" conflita com ele (Ken Burns + coleta), mas isso é decisão separada |

## Achados fora do escopo (para o pai)

- `content/youtube-metadata.json` (v3 vigente) aponta `videoFile` para `content/output.mp4`, que **não existe** no disco — vale verificar onde está o render local do piloto v3 publicado.
- `docs/diretrizes-gerais-2d.md` continua **não rastreado** no git (`??`) — precisa entrar no próximo push único, ou se perde.
- `robots/animacao2d/personagens.py` continua modificado (trabalho do v4 em andamento) — não tocado por esta limpeza.
- `robots/_arquivo/` está vazio (só os diretórios vazios `cenarios/` e `render-3d-blender/`) — nada a apagar ali.
- `saida/` do repo tem só 20 KB — os PNGs de render duplicados citados no histórico já não existem nesta cópia.
