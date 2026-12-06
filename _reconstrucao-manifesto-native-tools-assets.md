# Manifesto de reconstrução — native / tools / viralstick / web_3d_engine / assets / saida

- **Repositório:** noviso123/CreatorYoutube (privado), ref `ca098bb66ade53bc4219a836e9825a043ef3748a` (main @ ca098bb)
- **Data da reconstrução:** 2026-12-05
- **Destino local:** `~/workspace/projects/CreatorYoutube/` (mesma estrutura relativa)
- **Método:** somente `github call-read-tool --name get_file_contents` (listagem de diretório + download de arquivo). Nenhum token pedido ao usuário; nada de `credentials/` foi listado ou baixado.
- **Regra aplicada:** baixar só código-fonte/texto pequeno (< 200 KB); binários, imagens e `*/target/` só listados.

## Resumo

- **Diretórios listados:** 172 (recursivo, a partir das 8 raízes)
- **Entradas listadas:** 1646
- **Arquivos baixados:** 102 — 832.0 KB (851979 bytes)
- **Arquivos pulados (só listados):** 1380
- **Falhas finais:** 0 (nenhuma — ver § Falhas)

| Raiz | Baixados | Pulados | Observação |
|---|---|---|---|
| native_go/ | 3 | 2 | 2 .exe pulados |
| native_rs/ | 4 | 43 | target/ inteiro pulado |
| native_orchestrator/ | 3 | 192 | target/ inteiro pulado |
| tools/ | 15 | 14 | rhubarb.exe + modelos sphinx pulados; blender_mcp_addon.py > 200 KB |
| viralstick/ | 74 | 2 | kit duplicado em skills/make-2d-video/kit/ |
| web_3d_engine/ | 1 | 0 | 1 único arquivo |
| assets/ | 2 | 1084 | 1.071 PNG + 12 JPG + 1 GLB pulados |
| saida/ | 0 | 43 | só listagem, nenhum download |

## Arquivos baixados (102)

| Arquivo | Tamanho no repo |
|---|---|
| `assets/banco_cenarios_500_hd/catalogo_500_cenarios.json` | 159755 B |
| `assets/banco_cenarios_hd/banco_cenarios_metadata.json` | 6134 B |
| `native_go/go.mod` | 29 B |
| `native_go/launcher.go` | 1024 B |
| `native_go/main.go` | 4917 B |
| `native_orchestrator/Cargo.lock` | 2677 B |
| `native_orchestrator/Cargo.toml` | 168 B |
| `native_orchestrator/src/main.rs` | 11871 B |
| `native_rs/.cargo/config.toml` | 48 B |
| `native_rs/Cargo.lock` | 161 B |
| `native_rs/Cargo.toml` | 334 B |
| `native_rs/src/lib.rs` | 41898 B |
| `tools/rhubarb/CHANGELOG.md` | 13000 B |
| `tools/rhubarb/LICENSE.md` | 27808 B |
| `tools/rhubarb/README.adoc` | 23164 B |
| `tools/rhubarb/extras/AdobeAfterEffects/README.adoc` | 4463 B |
| `tools/rhubarb/extras/AdobeAfterEffects/Rhubarb Lip Sync.jsx` | 35084 B |
| `tools/rhubarb/extras/EsotericSoftwareSpine/README.adoc` | 5128 B |
| `tools/rhubarb/extras/MagixVegas/Debug Rhubarb.cs` | 10225 B |
| `tools/rhubarb/extras/MagixVegas/Debug Rhubarb.cs.config` | 132 B |
| `tools/rhubarb/extras/MagixVegas/Import Rhubarb.cs` | 7264 B |
| `tools/rhubarb/extras/MagixVegas/Import Rhubarb.cs.config` | 132 B |
| `tools/rhubarb/extras/MagixVegas/README.adoc` | 1823 B |
| `tools/rhubarb/res/sphinx/acoustic-model/README` | 1617 B |
| `tools/rhubarb/res/sphinx/acoustic-model/feat.params` | 129 B |
| `tools/rhubarb/res/sphinx/acoustic-model/noisedict` | 113 B |
| `tools/rhubarb/tests/resources/README.adoc` | 344 B |
| `viralstick/.claude-plugin/plugin.json` | 469 B |
| `viralstick/README.md` | 2392 B |
| `viralstick/audio/dsp.py` | 6328 B |
| `viralstick/audio/mix.py` | 6550 B |
| `viralstick/audio/music.py` | 11613 B |
| `viralstick/audio/sfx.py` | 14871 B |
| `viralstick/engine/core.js` | 10172 B |
| `viralstick/engine/fx2d.js` | 16539 B |
| `viralstick/engine/player.js` | 10514 B |
| `viralstick/engine/rig2d.js` | 29070 B |
| `viralstick/engine/styles.js` | 5813 B |
| `viralstick/engine/three-kit.js` | 16307 B |
| `viralstick/engine/ui2d.js` | 13273 B |
| `viralstick/examples/reaction-time/config.json` | 404 B |
| `viralstick/examples/reaction-time/scenes/cast.js` | 509 B |
| `viralstick/examples/reaction-time/scenes/sets/cafe.js` | 4610 B |
| `viralstick/examples/reaction-time/scenes/sets/lab.js` | 2883 B |
| `viralstick/examples/reaction-time/scenes/shots/01_cafe.js` | 10438 B |
| `viralstick/examples/reaction-time/scenes/shots/02_orbit3d.js` | 2710 B |
| `viralstick/examples/reaction-time/scenes/shots/03_explain.js` | 7295 B |
| `viralstick/examples/reaction-time/story/bible.md` | 1106 B |
| `viralstick/examples/reaction-time/story/shots.json` | 3936 B |
| `viralstick/package.json` | 410 B |
| `viralstick/player.html` | 422 B |
| `viralstick/render.mjs` | 10183 B |
| `viralstick/renderizar_cena_3d.mjs` | 8032 B |
| `viralstick/skills/make-2d-video/SKILL.md` | 9147 B |
| `viralstick/skills/make-2d-video/kit/audio/dsp.py` | 6328 B |
| `viralstick/skills/make-2d-video/kit/audio/mix.py` | 6550 B |
| `viralstick/skills/make-2d-video/kit/audio/music.py` | 11613 B |
| `viralstick/skills/make-2d-video/kit/audio/sfx.py` | 14871 B |
| `viralstick/skills/make-2d-video/kit/engine/core.js` | 10172 B |
| `viralstick/skills/make-2d-video/kit/engine/fx2d.js` | 16539 B |
| `viralstick/skills/make-2d-video/kit/engine/player.js` | 10514 B |
| `viralstick/skills/make-2d-video/kit/engine/rig2d.js` | 29070 B |
| `viralstick/skills/make-2d-video/kit/engine/styles.js` | 5813 B |
| `viralstick/skills/make-2d-video/kit/engine/three-kit.js` | 16307 B |
| `viralstick/skills/make-2d-video/kit/engine/ui2d.js` | 13273 B |
| `viralstick/skills/make-2d-video/kit/examples/reaction-time/config.json` | 404 B |
| `viralstick/skills/make-2d-video/kit/examples/reaction-time/scenes/cast.js` | 509 B |
| `viralstick/skills/make-2d-video/kit/examples/reaction-time/scenes/sets/cafe.js` | 4610 B |
| `viralstick/skills/make-2d-video/kit/examples/reaction-time/scenes/sets/lab.js` | 2883 B |
| `viralstick/skills/make-2d-video/kit/examples/reaction-time/scenes/shots/01_cafe.js` | 10438 B |
| `viralstick/skills/make-2d-video/kit/examples/reaction-time/scenes/shots/02_orbit3d.js` | 2710 B |
| `viralstick/skills/make-2d-video/kit/examples/reaction-time/scenes/shots/03_explain.js` | 7295 B |
| `viralstick/skills/make-2d-video/kit/examples/reaction-time/story/bible.md` | 1106 B |
| `viralstick/skills/make-2d-video/kit/examples/reaction-time/story/shots.json` | 3936 B |
| `viralstick/skills/make-2d-video/kit/package.json` | 410 B |
| `viralstick/skills/make-2d-video/kit/player.html` | 422 B |
| `viralstick/skills/make-2d-video/kit/render.mjs` | 10183 B |
| `viralstick/skills/make-2d-video/kit/tools/beats.py` | 4075 B |
| `viralstick/skills/make-2d-video/kit/tools/common.py` | 2647 B |
| `viralstick/skills/make-2d-video/kit/tools/doctor.py` | 3192 B |
| `viralstick/skills/make-2d-video/kit/tools/new_project.py` | 2127 B |
| `viralstick/skills/make-2d-video/kit/tools/parse_script.py` | 5025 B |
| `viralstick/skills/make-2d-video/kit/tools/transcribe.py` | 4205 B |
| `viralstick/skills/make-2d-video/kit/tools/verify_kit.py` | 2517 B |
| `viralstick/skills/make-2d-video/references/engine-api.md` | 6278 B |
| `viralstick/skills/make-2d-video/references/install.md` | 3666 B |
| `viralstick/skills/make-2d-video/references/render-qc.md` | 3940 B |
| `viralstick/skills/make-2d-video/references/sound-design.md` | 2254 B |
| `viralstick/skills/make-2d-video/references/story-breakdown.md` | 2135 B |
| `viralstick/skills/make-2d-video/references/style-bible.md` | 13056 B |
| `viralstick/skills/new-video/SKILL.md` | 3647 B |
| `viralstick/skills/render-video/SKILL.md` | 3222 B |
| `viralstick/skills/video-sound/SKILL.md` | 2921 B |
| `viralstick/skills/video-styles/SKILL.md` | 3088 B |
| `viralstick/tools/beats.py` | 4075 B |
| `viralstick/tools/common.py` | 2647 B |
| `viralstick/tools/doctor.py` | 3192 B |
| `viralstick/tools/new_project.py` | 2127 B |
| `viralstick/tools/parse_script.py` | 5025 B |
| `viralstick/tools/transcribe.py` | 4205 B |
| `viralstick/tools/verify_kit.py` | 2517 B |
| `web_3d_engine/cena_3d_threejs.html` | 8802 B |

## Pulados — por motivo

- 1073× — binario/imagem (.png) - nao baixar
- 83× — extensao nao-codigo (sem ext) - apenas listar
- 43× — native_rs/target/ - build artifacts, nao baixar
- 43× — saida/ - apenas listar, sem download
- 27× — build artifacts em */target/ - nao baixar
- 24× — extensao nao-codigo (.timestamp) - apenas listar
- 19× — extensao nao-codigo (.d) - apenas listar
- 12× — binario/imagem (.jpg) - nao baixar
- 11× — binario/imagem (.exe) - nao baixar
- 9× — binario/imagem (.pdb) - nao baixar
- 3× — extensao nao-codigo ou grande
- 2× — extensao nao-codigo (.rlib) - apenas listar
- 2× — extensao nao-codigo (.rmeta) - apenas listar
- 2× — grande (23675972 bytes >= 200KB)
- 2× — binario/imagem (.bin) - nao baixar
- 1× — grande (3276888 bytes >= 200KB)
- 1× — extensao nao-codigo (.tag) - apenas listar
- 1× — grande (1596630 bytes >= 200KB)
- 1× — grande (1533585 bytes >= 200KB)
- 1× — grande (1302404 bytes >= 200KB)
- 1× — grande (349407 bytes >= 200KB)
- 1× — grande (556190 bytes >= 200KB)
- 1× — grande (275424 bytes >= 200KB)
- 1× — grande (1002928 bytes >= 200KB)
- 1× — grande (976148 bytes >= 200KB)
- 1× — grande (5550386 bytes >= 200KB)
- 1× — grande (5467866 bytes >= 200KB)
- 1× — binario/imagem (.dll) - nao baixar
- 1× — extensao nao-codigo (.exp) - apenas listar
- 1× — binario/imagem (.lib) - nao baixar
- 1× — grande (2101184 bytes >= 200KB)
- 1× — grande (1729803 bytes >= 200KB)
- 1× — grande (6870254 bytes >= 200KB)
- 1× — grande (2294719 bytes >= 200KB)
- 1× — grande (513558 bytes >= 200KB)
- 1× — grande (490807 bytes >= 200KB)
- 1× — grande (371894 bytes >= 200KB)
- 1× — grande (6992233 bytes >= 200KB)
- 1× — grande (657728 bytes >= 200KB)
- 1× — grande (3272051 bytes >= 200KB)

### Itens notáveis pulados

- **Binários Go:** `native_go/youtube_fast.exe` (6.873.088 B ≈ 6,8 MB), `native_go/CreatorLauncher.exe` (1.829.888 B), `tools/rhubarb/rhubarb.exe` (2.703.360 B)
- **`native_rs/target/` inteiro:** 43 entradas listadas, nenhuma baixada (incl. `.rustc_info.json`, `CACHEDIR.TAG`, `debug/`, `release/`)
- **`native_orchestrator/target/` inteiro:** 192 entradas listadas, nenhuma baixada — inclui `.rlib`/`.rmeta` de build (ex.: `libserde_core-*.rlib` 5,5 MB, `libsyn-*.rlib` 6,9 MB) e fingerprints `.json`.
  - Correção aplicada: 27 arquivos `.json`/`.rs` de fingerprint de `native_orchestrator/target/` chegaram a ser baixados na 1ª passada e foram **removidos do disco** e reclassificados como pulados, por serem artefatos de build.
- **Código acima do limite de 200 KB (não baixado por regra):** `tools/blender_mcp_addon.py` (371.894 B) — único arquivo de código-fonte pulado por tamanho. Se o orquestrador quiser, pode baixar com exceção à regra.
- **Modelos de voz Rhubarb (sphinx):** `tools/rhubarb/res/sphinx/acoustic-model/means` e `variances` (23.675.972 B cada), `mdef` (6.992.233 B), `en-us.lm.bin` (27.114.385 B), `cmudict-en-us.dict` (3.272.051 B), `en-us-phone.lm.bin` (857.195 B), `mixture_weights` (657.728 B). Arquivos de texto pequenos do mesmo diretório (`README`, `feat.params`, `noisedict`) foram baixados; `feature_transform` e `transition_matrices` são binários (confirmado pelo GitHub) e ficaram só listados.
- **`tools/rhubarb/extras/EsotericSoftwareSpine/rhubarb-for-spine-1.14.0.jar`** (17.940.018 B) — binário, só listado.
- **assets/:** 1.071 PNG + 12 JPG + `assets/modelos_3d/personagens/protagonista.glb` (3.276.888 B) — só listados. Baixados só os 2 JSON de catálogo/metadata.
- **`saida/`:** 43 arquivos, nenhum baixado (só listagem, conforme a tarefa) — ver lista completa abaixo.

## Listagem completa de `saida/` (só listada, nada baixado)

| Arquivo | Tamanho |
|---|---|
| `saida/audio_cache_novelas/words_1dc8070f9870.json` | 583 B |
| `saida/audio_cache_novelas/words_d0aa1ee4434b.json` | 644 B |
| `saida/cache_3d_cenarios/bg_3d_escritorio.png` | 112546 B |
| `saida/cache_3d_cenarios/bg_3d_predio.png` | 115288 B |
| `saida/cache_3d_cenarios/bg_3d_sala.png` | 112546 B |
| `saida/cena_completa_3d_beatriz.png` | 171755 B |
| `saida/cenario_3d_galpao.png` | 115288 B |
| `saida/cenario_3d_hospital.png` | 115288 B |
| `saida/cenario_3d_predio.png` | 115288 B |
| `saida/cenario_3d_quarto.png` | 115288 B |
| `saida/cenario_3d_sala.png` | 112546 B |
| `saida/cenarios_completos_hd/_temp_3d_predio.png` | 115288 B |
| `saida/cenarios_completos_hd/_temp_3d_sala.png` | 112546 B |
| `saida/cenarios_completos_hd/cenario_acidente_estrada.png` | 185404 B |
| `saida/cenarios_completos_hd/cenario_bar_noturno.png` | 316023 B |
| `saida/cenarios_completos_hd/cenario_bunker_yakuza.png` | 183103 B |
| `saida/cenarios_completos_hd/cenario_centro_cirurgico.png` | 194706 B |
| `saida/cenarios_completos_hd/cenario_cobertura_luxo.png` | 244830 B |
| `saida/cenarios_completos_hd/cenario_cofre_banco.png` | 131635 B |
| `saida/cenarios_completos_hd/cenario_diretoria_holding.png` | 185991 B |
| `saida/cenarios_completos_hd/cenario_elevador_luxo.png` | 472780 B |
| `saida/cenarios_completos_hd/cenario_escritorio_executivo.png` | 541254 B |
| `saida/cenarios_completos_hd/cenario_hospital_quarto.png` | 326070 B |
| `saida/cenarios_completos_hd/cenario_interior_carro.png` | 229279 B |
| `saida/cenarios_completos_hd/cenario_jato_luxo.png` | 162402 B |
| `saida/cenarios_completos_hd/cenario_mansao_luxo.png` | 219781 B |
| `saida/cenarios_completos_hd/cenario_palacete_paris.png` | 492444 B |
| `saida/cenarios_completos_hd/cenario_predio_urbano.png` | 264150 B |
| `saida/cenarios_completos_hd/cenario_presidio_seguranca.png` | 1031271 B |
| `saida/cenarios_completos_hd/cenario_provador_boutique.png` | 311323 B |
| `saida/cenarios_completos_hd/cenario_quarto_luxo.png` | 376144 B |
| `saida/cenarios_completos_hd/cenario_sala_reuniao.png` | 433567 B |
| `saida/cenarios_completos_hd/cenario_shinkansen.png` | 104009 B |
| `saida/cenarios_completos_hd/cenario_toquio_neon.png` | 223627 B |
| `saida/frame_inspecao_3d.png` | 373170 B |
| `saida/producao_1_clique/pacote_completo_a_falsa_herdeira.json` | 19396 B |
| `saida/producao_1_clique/pacote_completo_drama_shorts_play.json` | 13967 B |
| `saida/producao_1_clique/pacote_completo_o_golpe_da_herança.json` | 13939 B |
| `saida/producao_1_clique/pacote_completo_o_segredo_da_herança.json` | 17650 B |
| `saida/producao_1_clique/pacote_completo_o_segredo_do_testamento.json` | 14283 B |
| `saida/producao_1_clique/pacote_completo_o_segredo_revelado.json` | 19413 B |
| `saida/producao_1_clique/pacote_completo_o_testamento_do_milionário.json` | 19452 B |
| `saida/teste_bridge_3d.png` | 112546 B |

## Falhas

Nenhuma falha final. Duas listagens falharam transitoriamente com HTTP 429 (rate limit do GitHub MCP) na 1ª passada — `native_rs/.cargo` e `tools/rhubarb/extras` — e foram **recuperadas com retry**: `.cargo/config.toml` (48 B) e `tools/rhubarb/extras/AdobeAfterEffects/Rhubarb Lip Sync.jsx` (35.084 B) + `.cs`/`.adoc` de MagixVegas foram baixados depois.

## Verificação

- Todos os 102 arquivos do estado estão presentes no disco (conferência arquivo a arquivo; 0 faltantes).
- Spot-check de conteúdo: `native_rs/src/lib.rs` abre com o cabeçalho do micro-módulo v3.0.0 (Pool Persistente + SIMD); `viralstick/render.mjs` abre com o comentário do renderizador determinístico — conteúdos íntegros, texto exato do repo.
- Nenhum arquivo de `credentials/` foi tocado; nenhuma credencial aparece neste manifesto.
- Arquivos de outros workers (ex.: `robots/`, `content/`, `docs/`) já existiam no mesmo destino e **não** fazem parte deste manifesto.

## Pendências / decisões para o orquestrador

1. `tools/blender_mcp_addon.py` (372 KB) é o único código-fonte não baixado — decidir se baixa com exceção ao limite de 200 KB.
2. Binários `.exe` (`youtube_fast.exe`, `CreatorLauncher.exe`, `rhubarb.exe`), modelos sphinx, `protagonista.glb` e as imagens de `assets/`/`saida/` precisarão de outra via de recuperação (ex.: clone com token) se forem necessários localmente — fora do escopo desta tarefa.

