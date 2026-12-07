# Geradores offline — auditoria completa e honesta

> **Data da auditoria:** 06/12/2026
> **Método:** leitura do código-fonte + execução local de cada motor nesta VM.
> Nada aqui é promessa: cada afirmação traz a evidência (arquivo, linha ou
> teste executado). Onde algo não foi provado, está escrito "não verificado".
>
> **Regra do projeto respeitada:** nenhuma IA local, Ollama, free Claude,
> API de LLM ou chamada a modelo de decisão. Só verificação de código e
> execução local determinística.

## Resumo em uma tabela

| Gerador | Offline? | Ilimitado? | Dependências | Limite honesto |
|---|---|---|---|---|
| Personagens/cenários — agente (`imagem.py`) | Sim (o agente) | Sim | PIL + `docs/estilo-aprovado.md` | O agente não gera pixels no nível aprovado |
| Personagens/cenários — procedural (rig v3) | Sim | Sim | PIL | Abaixo do nível aprovado (vetorial, não ilustração) |
| Personagens/cenários — nível aprovado | **Não** (hoje) | — | Ferramenta de imagem em nuvem | Só vira offline com modelo local (não instalado) |
| Voz — Kokoro-82M | Sim (testado) | Sim | venv `.venv-kokoro`, cache HF 318 MB | 1 voz feminina pt-BR (`pf_dora`); marcas pt-BR estimadas |
| Voz — Piper TTS | Sim (testado) | Sim | venv `.venv-piper`, modelos em `~/workspace/piper-voices/pt_BR` | 2 vozes femininas (1 com licença arriscada, 1 sem licença); nenhuma idosa |
| Voz — Edge-TTS | **Não** | — | Rede p/ `speech.platform.bing.com` | Trava nesta VM (SSL/proxy); funciona no notebook |
| Música/SFX procedurais | Sim (testado) | Sim | NumPy/SciPy | Sintetizado, não instrumento/gravação real |
| SFX balde/água | Sim (testado) | Sim | Catálogo (`mega_catalogo_audiovisual.py`) | São 3 SFX; água real gravada não existe no projeto |
| Animação/rig/lip-sync | Sim | Sim | PIL + FFmpeg | Lip-sync por texto: fonema repartido por peso, não medido no áudio |

---

## 1. Gerador de personagens e cenários — `robots/agentes/imagem.py`

**Arquivo:** `robots/agentes/imagem.py` (1.183 linhas).
**Veredicto: o agente é 100% offline e determinístico. A geração de pixels
no nível aprovado NÃO é offline hoje.**

### O que o agente faz (offline, sem rede, sem chave, sem LLM)

- Lê a bíblia de estilo (`docs/estilo-aprovado.md`) em tempo de execução e
  extrai o prompt bloqueado — sem a bíblia, nada é gerado (falha fechada).
- Resolve pedidos simples ("crie a advogada Sofia") contra tabelas fixas:
  **7 fichas aprovadas** (Luna, Dona Célia, Rafael, Carlos, Sofia,
  Seu Antônio, Camila), 1 personagem novo (Dona Eulália), **3 cenários
  aprovados** (escritório, sala da presidência, fachada do prédio) e
  3 cenários avaliados aguardando aprovação (hall, sala do gerente,
  cobertura da Dona Célia).
- Monta o prompt EXATO (estilo bloqueado + descrição em inglês), audita
  tokens obrigatórios (`2D semi-realistic`, `adult anime`, `cel shading`,
  `convincing human anatomy`, `7 heads tall`) e proibidos (`chibi`,
  `big head`, `3D`, `photorealistic`, …) e repara deterministicamente
  (máx. 3 tentativas — `TENTATIVAS_MAX = 3`, um limite de reparo de
  prompt, não um bloqueio de conteúdo).
- Prova de distinção: personagem novo tem que diferir de CADA um dos 7
  em pelo menos 4 de 6 dimensões (idade, gênero, cabelo, roupa,
  acessório, traço).
- Valida a imagem candidata quando ela volta (resolução mínima 768 px
  no lado menor, paleta, silhueta) e monta comparação lado a lado com a
  ficha aprovada. **Nunca se auto-aprova:** só o curador, com decisão
  explícita do usuário, marca "aprovado".
- Única chamada de rede no arquivo: o cliente do ComfyUI local
  (`http://127.0.0.1:8188`, só stdlib `urllib`, sem chave) — ver §1.3.

### Os três caminhos (o próprio arquivo declara isso no cabeçalho)

| Caminho | Offline? | Nível aprovado? | Status |
|---|---|---|---|
| **A — procedural** (`robots/animacao2d/personagens.py`, rig v3) | Sim | **Não** | Disponível; desenho vetorial com sombra cel, útil como fallback, pose e teste de composição |
| **B — modelo local** (ComfyUI em localhost) | Sim | Sim | **Não instalado** — `modelo_local_disponivel()` retorna `False`; `chamar_modelo_local()` devolve `{"ok": False}` e o fluxo segue com o pacote |
| **C — nuvem** (ferramenta de imagem em nuvem) | **Não** | Sim | **É assim que as 7 fichas foram geradas hoje** |

> Offline + sem IA + nível aprovado, os três juntos, **não existem ao
> mesmo tempo** neste projeto. É preciso escolher dois. A decisão é do
> usuário (o arquivo diz isso literalmente).

### Modelo local (caminho B) — o que falta

- Guia completo: `docs/modelo-local-imagem.md`.
- Recomendado: **Stable Diffusion 1.5** (~2 GB) via ComfyUI portátil.
- Notebook do usuário (Intel i5-1135G7 + Iris Xe, sem GPU dedicada):
  SD 1.5 levaria minutos por imagem (20 passos); **SDXL exige GPU
  dedicada com 8 GB de VRAM no mínimo e não é viável**; FLUX/SD 3.5
  pedem 12–24 GB de VRAM.
- Alternativa de rascunho citada no guia: modelos destilados de 1 passo
  (SDXS / SD Turbo / LCM), segundos até em CPU — para rascunho, não
  para a imagem final.
- Requisitos: ~30 GB livres em disco; API local
  `POST http://127.0.0.1:8188/prompt` (já implementada em `imagem.py`,
  função `chamar_modelo_local`, timeout de 600 s).

---

## 2. Vozes — Kokoro-82M (`robots/kokoro_tts.py`)

**Arquivo:** `robots/kokoro_tts.py` (263 linhas).
**Veredicto: 100% offline, testado nesta VM em 06/12/2026.**

### Teste executado (evidência)

```bash
HF_HUB_OFFLINE=1 ~/.venv-kokoro/bin/python -c "
from robots.kokoro_tts import sintetizar_kokoro
sintetizar_kokoro('Olá, eu sou a Luna. Bora limpar esse escritório.',
                  'pt-BR-FranciscaNeural', '/tmp/teste-kokoro-pf_dora.mp3')"
# OK kokoro pf_dora, marcas: 9 — mp3 de 24.188 bytes gerado
```

- Modelo em cache: `~/.cache/huggingface/hub/models--hexgrad--Kokoro-82M`
  (**318 MB**). Com `HF_HUB_OFFLINE=1` não há nenhuma tentativa de rede.
- Stack: `kokoro 0.9.4`, `torch 2.15.0+cpu`, `misaki 0.9.4`,
  `espeakng-loader 0.2.4` — **o binário `espeak-ng` do sistema NÃO está
  instalado nesta VM e não faz falta**: o `espeakng-loader` embute os
  dados de fonemização. O comentário do `kokoro_tts.py` que pede
  `sudo apt-get install espeak-ng` está desatualizado.
- Saída: mono 24 kHz, MP3 via FFmpeg; devolve marcas de palavra
  `[{"text", "start", "duration"}]`.
- O Kokoro é só sintetizador: recebe o texto já gerado pelos agentes
  determinísticos e devolve áudio. Não decide conteúdo, não chama API.

### Vozes pt-BR reais (Kokoro v1.0)

| Voz | Gênero | Uso no projeto |
|---|---|---|
| `pf_dora` | Feminina — **a única** | Todas as vozes femininas do Edge-TTS mapeiam para ela (Francisca, Thalita, Brenda, Giovanna, Leila, Manuela, Leticia) |
| `pm_alex` | Masculina | Antonio, Humberto, Donato |
| `pm_santa` | Masculina | Fabio, Julio, Nicolau |

O mapa completo Edge-TTS → Kokoro está em `_MAPA_VOZ_KOKORO`
(`kokoro_tts.py`, linhas 39–92), incluindo en-US, es e fr.

### Limites honestos do Kokoro

1. **Uma única voz feminina pt-BR.** Luna, Dona Célia, Sofia e Camila
   falariam todas com a mesma voz (`pf_dora`) se o Kokoro fosse o único
   motor. Vozes femininas distintas só existem no Edge-TTS (nuvem).
2. **Marcas de palavra em pt-BR são estimadas, não medidas.** O pipeline
   do Kokoro não devolve timestamps em português; o `kokoro_tts.py`
   distribui as palavras proporcionalmente ao tamanho dentro de cada
   trecho. O lip-sync ancora na palavra, não no fonema exato (ver §6).
3. **Sem controle de pitch** (o parâmetro é aceito e ignorado) e sem
   variação de locutor além das 3 vozes.

---

## 3. Vozes — Piper TTS (motor padrão do agente de voz)

**Arquivos:** `robots/agentes/voz.py` (motor padrão: Piper) e
`robots/agentes/bancos/vozes.py` (catálogo com F0 medido por voz).
**Veredicto: instalado, offline e testado — com uma correção importante
à premissa desta auditoria.**

### Correção: o Piper ESTÁ instalado

A tarefa dizia "`which piper` vazio". Isso é verdade no PATH do sistema,
mas **o Piper está instalado no venv próprio** e é o motor padrão
declarado do agente de voz:

- Binário: `~/workspace/.venv-piper/bin/piper` — **piper 1.9.0**
  (também `piper-tts` no mesmo venv).
- Modelos: `~/workspace/piper-voices/pt_BR/` — **7 vozes com `.onnx` +
  `.onnx.json`**, todas presentes em disco.
- O agente (`voz.py`, linhas 123–129) aponta para esse venv por padrão
  (`PIPER_CLI`, `PIPER_VOICES_DIR`); a nuvem (`/opt/hatch/bin/tts`) só
  é usada quando o pedido pede `motor="nuvem"` explicitamente.
- **Trava de voz** (ordem do usuário, 06/12/2026): se a voz pedida não
  estiver disponível, o gerador **FALHA e avisa** — nunca substitui por
  outra parecida, nunca muda de motor sozinho. Regeneração usa sempre os
  parâmetros exatos de `PARAMETROS_VOZES`.

### Testes executados (evidência, 06/12/2026)

```bash
~/workspace/.venv-piper/bin/piper --model ~/workspace/piper-voices/pt_BR/sage-medium/pt_BR-sage-medium.onnx \
  --output_file /tmp/teste-piper-sage.wav <<< "Olá, eu sou a Luna..."
# WAV gerado, duração 3,01 s

~/workspace/.venv-piper/bin/piper --model ~/workspace/piper-voices/pt_BR/dii-medium/pt_BR-dii-medium.onnx \
  --output_file /tmp/teste-piper-dii.wav <<< "Bom dia, Rafael..."
# WAV gerado, duração 4,21 s
```

As duas vozes femininas sintetizam. Não foi preciso instalar nada.

### Vozes pt-BR instaladas (gênero medido por F0, mesma frase de teste)

| Voz | ID | Gênero (F0) | Fonte / licença |
|---|---|---|---|
| Cadu | `pt_BR-cadu-medium` | Masculina (131 Hz) | rhasspy/piper-voices (oficial), MIT |
| Faber | `pt_BR-faber-medium` | Masculina (154 Hz) | rhasspy/piper-voices (oficial), MIT |
| Jeff | `pt_BR-jeff-medium` | Masculina (143 Hz) | rhasspy/piper-voices (oficial), MIT |
| Edresson | `pt_BR-edresson-low` | Masculina (152 Hz) | rhasspy/piper-voices (oficial), MIT — 16 kHz, fala devagar |
| Miro | `pt_BR-miro-high` | Masculina (115 Hz) | Comunidade, CC BY-NC-SA 4.0 — fontes dizem "feminina", F0 medida é masculina |
| **Dii** | `pt_BR-dii-medium` | **Feminina (208 Hz, confirmada pelo autor)** | Phoonnx, **CC BY-NC-ND 4.0** |
| **Sage** | `pt_BR-sage-medium` | **Feminina provável (245 Hz)** | srxz, **licença NÃO declarada** |

Referência de F0 (vozes aprovadas da nuvem, medidas): Luna 175 Hz,
Dona Célia 181 Hz, Rafael 128 Hz, Carlos 103 Hz.

### Limites honestos do Piper

1. **As 4 vozes oficiais pt-BR são TODAS masculinas.** Não existe voz
   feminina oficial pt-BR no Piper (rhasspy/piper-voices).
2. **Só 2 vozes femininas no total, e as duas têm problema de licença:**
   Dii é **NC-ND (uso comercial/monetizado é arriscado)**; Sage não tem
   licença declarada e o gênero não é confirmado pelo autor.
3. **Nenhuma voz feminina idosa pt-BR no Piper** — a Dona Célia não tem
   equivalente offline. Sofia e Camila ficam sem voz feminina livre
   distinta (só Dii e Sage para 4 personagens femininas).
4. Consequência prática: as vozes femininas aprovadas (Paloma e Myrtle,
   nuvem) continuam sendo a referência; as amostras Piper
   (`voz-<nome>-piper.mp3`) **não estão aprovadas**.

---

## 4. Vozes — Edge-TTS (nuvem, só no notebook)

**Veredicto: NÃO funciona nesta VM — confirmado por teste ao vivo em
06/12/2026.**

```bash
~/.venv-kokoro/bin/python -m edge_tts --voice pt-BR-FranciscaNeural \
  --text "teste" --write-media /tmp/teste-edge.mp3
# aiohttp.client_exceptions.ClientConnectorSSLError:
#   Cannot connect to host speech.platform.bing.com:443
#   ssl: [SSL: WRONG_VERSION_NUMBER] wrong version number
# Arquivo criado com 0 bytes.
```

- Causa: o proxy desta VM bloqueia o TLS para
  `speech.platform.bing.com:443` (erro `WRONG_VERSION_NUMBER`).
- É o motor que tem as vozes femininas pt-BR distintas do projeto
  (Francisca, Thalita, Brenda, Giovanna, Leila, Manuela, Leticia) e as
  vozes aprovadas dos personagens — **só roda no notebook do Jhonatan**.
- O `kokoro_tts.py` deixa claro: o Edge-TTS **não foi removido**; ele
  continua existindo para o notebook, onde a rede funciona. O padrão
  nesta VM é o Kokoro (`VIDEO_MAKER_TTS=kokoro`).

---

## 5. Música e SFX — `robots/mega_catalogo_audiovisual.py`

**Arquivo:** `robots/mega_catalogo_audiovisual.py` (612 linhas).
**Veredicto: 100% offline, 100% procedural, ilimitado — verificado por
regeneração.**

- **52 trilhas musicais** (`CATALOGO_TRILHAS_52`) + **58 SFX**
  (`CATALOGO_SFX_55` — nome mantido por compatibilidade; são 55
  originais + 3 de balde/água).
- Tudo sintetizado com NumPy/SciPy/Wave: osciladores, envelopes,
  ruído filtrado. **Nenhum sample, nenhum download, nenhum copyright,
  nenhum limite de uso.**
- **Determinístico:** o RNG é semeado pelo CRC32 do ID — mesmo ID +
  mesma duração = mesmo áudio (hash idêntico). ID desconhecido **falha
  com `ValueError`** (trava de áudio: nenhuma substituição por SFX
  "parecido").
- Níveis fixos: SFX normalizado para pico 0.95; trilhas para pico 0.82
  (alvo aproximado de −14 LUFS).
- O agente de música (`robots/agentes/musica.py`) escolhe trilha/SFX
  por emoção da cena e registra os IDs exatos; regeneração usa os
  mesmos IDs.
- **Limite honesto:** é música/SFX **sintetizado**, não instrumento real
  nem gravação real. Soa procedural — adequado para Shorts, mas não é
  trilha de estúdio nem efeito gravado em foley.

---

## 6. SFX de balde e água — já existem e são reais

**Veredicto: os arquivos já existiam, já estavam no catálogo e são SFX
procedurais de verdade. Nada precisou ser criado.**

### Evidência

| ID do catálogo | Arquivo | Duração (catálogo) | Duração (arquivo) |
|---|---|---|---|
| `balde_caindo` | `~/workspace/validacao-personagens-v4/segmentos/audio-sfx-balde_caindo.mp3` (+ `.wav`) | 1,8 s | 1,8 s |
| `agua_espalhando` | `~/workspace/validacao-personagens-v4/segmentos/audio-sfx-agua_espalhando.mp3` (+ `.wav`) | 2,5 s | 2,5 s |
| `balde_agua_impacto` | `~/workspace/validacao-personagens-v4/segmentos/audio-sfx-balde_agua_impacto.mp3` (+ `.wav`) | 2,2 s | 2,2 s |

Registrados em `mega_catalogo_audiovisual.py`, linhas 113–116, com os
sintetizadores `_sintetizar_balde_caindo` (metal/plástico quicando),
`_sintetizar_agua_espalhando` (ruído filtrado + pingos aleatórios de
700–2400 Hz) e `_sintetizar_balde_agua_impacto` (impacto grave + splash).

### Teste de determinismo executado (06/12/2026)

Regenerei os 3 SFX com `gerar_onda_sfx_procedural(nome)` e comparei
amostra a amostra com os `.wav` existentes (44.100 Hz; o arquivo é
estéreo, comparei o canal esquerdo):

| SFX | Amostras | Idêntico ao catálogo? | Diferença máx. |
|---|---|---|---|
| `agua_espalhando` | 110.250 | **Sim** | 3,05e-05 (quantização int16) |
| `balde_agua_impacto` | 97.020 | **Sim** | 3,05e-05 |
| `balde_caindo` | 79.380 | **Sim** | 3,05e-05 |

Conteúdo verificado: RMS 0,072–0,105, pico 0,95 (normalização do
catálogo), sem silêncio total — são sons com energia real, não arquivos
vazios. Por isso **não foi criada nenhuma função nova nem nenhum
arquivo novo**: `gerar_onda_sfx_procedural` já existe e já gerou esses
arquivos. Criar outro seria duplicar o catálogo.

---

## 7. Animação, rig e lip-sync

**Arquivos:** `robots/animacao2d/personagens.py` (4.094 linhas),
`robots/animacao2d/cenarios.py` (3.206 linhas),
`robots/animacao2d/render.py` (904 linhas),
`robots/agentes/lipsync.py` (352 linhas),
`robots/agentes/bancos/visemas.py` (456 linhas).
**Veredicto: 100% determinístico e local (PIL + FFmpeg).**

### Rig e cenários

- **Rig v3 (anime):** personagens de corpo inteiro com proporções
  humanas corretas (~7 cabeças), pernas reais, mãos com dedos
  articulados em 3 estados (aberta, fechada, segurando), boca
  articulada por partes (nunca warp), expressões por olhos/sobrancelha/
  boca, sombreamento cel. Determinístico: nada de random sem seed;
  piscar com seed por personagem; inclinação de cabeça sem limite
  artificial. O rig v1 (chibi, 4 personagens dos outros canais) é
  mantido intacto e não deve ser mexido.
- **Cenários anime v3:** função do instante `t` — céu, sol, chuva,
  plantas e luz se movem; camadas estáticas pré-renderizadas 1x,
  só o móvel é desenhado por frame. Paleta estável por cenário (regra
  D16: a parede não muda de cor sozinha entre cenas).
- **Render:** compositor frame a frame em PIL + encode FFmpeg —
  1080×1920, H.264 High, BT.709, 48 kHz AAC estéreo, faststart, áudio
  normalizado a −14 LUFS com true peak ≤ −1 dBTP, estéreo real por Haas
  (12 ms). Balão de fala por chunk (drama) ou legenda queimada de 2–3
  palavras (demais modos).

### Lip-sync (`robots/agentes/lipsync.py`)

- 100% determinístico, Python puro: banco local grafema → fonema →
  visema (`bancos/visemas.py`) + marcas de tempo das palavras.
- Regra central garantida por tabela: `/p/`, `/b/`, `/m/` = boca
  FECHADA ("reta", abertura 0.0); vogais abertas = boca aberta.
  Validação quadro a quadro (bilabiais fechados, vogais abertas,
  sem visema desconhecido, cobertura total).
- Fontes de tempo, em ordem: (1) marcas de palavra do Kokoro;
  (2) duração do áudio (ffprobe); (3) duração estimada
  (0,08 s por caractere).
- **Limite honesto:** as marcas do Kokoro em pt-BR são estimadas
  (ver §2), então o alinhamento fonema-a-fonema dentro da palavra é
  uma **repartição por peso** (vogal dura mais), não uma medição
  acústica. Para precisão de fonema medida no áudio seria preciso um
  alinhador forçado — o **Rhubarb Lip Sync** já existe no projeto
  (`robots/rhubarb_lipsync.py`, usado pela novela 2D), mas o
  **binário não está instalado** nesta VM (`tools/rhubarb/` tem só o
  código-fonte e o script `baixar_rhubarb.py`). O agente por texto
  funciona sempre, offline, sem binário externo.

---

## 8. Remoção de limites — confirmado

| Onde havia limite | Status em 06/12/2026 | Evidência |
|---|---|---|
| **Avaliador / gates de nota** (o 97/OURO que aprovou vídeo ruim) | **Removido** | Commit `9603d83` ("avaliador removido"); nenhum módulo de avaliador existe em `robots/`; nenhum score/gate bloqueia o caminho do render — só restam comentários históricos em `render.py` ("o avaliador marcava…") |
| Caps de qualidade como bloqueio | Removido | A qualidade agora se julga assistindo ao vídeo; o formato é regra de construção, não bloqueio |
| Inclinação de cabeça no rig | Sem limite artificial | `personagens.py`: "Inclinação de cabeça sem limite artificial" |
| Tentativas de reparo de prompt | Limite técnico de 3 tentativas (`TENTATIVAS_MAX = 3`) | `imagem.py` — é retry de reparo determinístico, não gate de conteúdo |
| Legenda: máx. 3–7 palavras por chunk | Regra de formato, não cap | `render.py`, `_chunks()` — legenda queimada de 2–3 palavras por decisão de estilo |

---

## 9. O que ainda depende de nuvem / notebook

| Dependência | Onde | Por quê | Alternativa offline |
|---|---|---|---|
| **Geração de imagem no nível aprovado** | Ferramenta de imagem em nuvem | As 7 fichas foram geradas assim; o procedural não chega ao nível | Modelo local SD 1.5 via ComfyUI (não instalado; notebook sem GPU dedicada — minutos por imagem) |
| **Edge-TTS** (vozes femininas pt-BR distintas: Francisca, Thalita, Brenda, Giovanna, Leila, Manuela, Leticia) | `speech.platform.bing.com:443` | Trava nesta VM (SSL bloqueado no proxy — erro confirmado ao vivo) | Kokoro (`pf_dora`, 1 voz feminina) ou Piper (Dii/Sage, com ressalvas de licença) |
| **Vozes femininas aprovadas** (Paloma, Myrtle — nuvem) | CLI `/opt/hatch/bin/tts` | São a referência aprovada pelo usuário | Amostras Piper não aprovadas (`voz-luna-piper.mp3`, `voz-dona-celia-piper.mp3`) |
| **Rhubarb Lip Sync** (alinhamento de fonema medido no áudio) | Binário externo | Código existe, binário não baixado | Lip-sync por texto (sempre disponível, menos preciso dentro da palavra) |

**Nada mais depende de nuvem.** Kokoro, Piper, música/SFX, rig,
cenários, render e lip-sync por texto rodam 100% offline nesta VM,
sem chave e sem limite de uso.

---

## 10. Correções a premissas anteriores (registrado para não repetir)

1. **Piper:** a premissa "`which piper` vazio = Piper não instalado"
   estava errada. O Piper está no venv `~/workspace/.venv-piper`
   (piper 1.9.0) com 7 vozes pt-BR em disco, e é o motor padrão do
   agente de voz. O que falta não é o Piper — são vozes femininas
   pt-BR livres e com licença limpa.
2. **SFX de balde/água:** a premissa "verificar e, se não for real,
   criar" já estava resolvida antes desta auditoria: os 3 SFX existem
   no catálogo, os arquivos existem e são bit a bit o que o catálogo
   gera. Nenhuma função nova foi criada.
3. **espeak-ng:** o `kokoro_tts.py` pede `sudo apt-get install espeak-ng`,
   mas o sistema não o tem e o Kokoro funciona mesmo assim
   (`espeakng-loader 0.2.4` embute os dados). A instrução de instalação
   no cabeçalho do arquivo está desatualizada.
