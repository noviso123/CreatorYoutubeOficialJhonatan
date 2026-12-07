# Validação Segmentada — CreatorYoutube

**Data:** 06/12/2026 · **Coordenador:** validação segmentada (S1–S7)
**Decisão do usuário (06/12/2026 ~14:20):** antes de gerar o vídeo, validar segmento por segmento — personagem, cenário, roteiro, vozes, animação, lip-sync, montagem — garantindo que todos os agentes fazem o que é esperado. Só depois de tudo validado o vídeo completo é gerado e as evoluções continuam. O sistema tem que funcionar como a IA própria dele: gera imagem, cenário, personagem, tudo que precisa.

**Regra da validação:** nenhum vídeo completo do piloto foi gerado nem publicado nesta validação. Cada segmento tem veredito próprio com evidência. Segmento reprovado não deixa o próximo avançar (S7 só roda com S1–S6 aprovados).

**Assets de referência (aprovados pelo usuário antes da validação):** fichas de Luna, Dona Célia e Rafael e os 3 cenários (escritório, sala da presidência, fachada do prédio), em `~/workspace/validacao-personagens-v4/`. Artefatos desta validação em `~/workspace/validacao-personagens-v4/segmentos/`.

## Resumo dos vereditos

| Segmento | Veredito | Evidência principal |
|---|---|---|
| S1 Gerador de personagens | ✅ APROVADO | Carlos gerado, corpo inteiro, anatomia correta, identidade distinta |
| S2 Gerador de cenários | ✅ APROVADO | Sala de reunião vazia, detalhada, mesmo estilo dos aprovados |
| S3 Gerador de roteiro | ✅ APROVADO (revalidação 06/12/2026) | Novela com diálogo: gancho com tema intacto, 16 falas (Luna 8, Rafael 6, Dona Célia 2), 171 palavras (~53 s), CTA "Comenta PARTE 3", 2 rodadas idênticas |
| S4 Vozes | ✅ APROVADO (com ressalva) | 3 áudios Kokoro reais medidos, gêneros certos; Luna e Célia dividem o timbre `pf_dora` |
| S5 Animação/rig | ✅ APROVADO (revalidação 06/12/2026 ~19:30) | Motor Python (rig v3): anda, agacha, pega o balde caído de lado com as duas mãos, levanta e olha para a câmera — estilo ilustrado da ficha, sem alucinações |
| S6 Lip-sync | ✅ APROVADO (revalidação 06/12/2026 ~19:30) | Fonema→visema real: /m/ e /p/ com a boca fechada (quadros exatos), vogais abertas, rosto de frente — 26 fonemas, validação 6/6 |
| S7 Montagem | ⏳ LIBERADO (não executado) | S1–S6 já aprovados; a montagem está liberada para rodar |

**Resultado geral: 6 aprovados, 1 pendente (S7). S1–S6 aprovados — a montagem (S7) está liberada para rodar.**

---

## S1 — Gerador de personagens: ✅ APROVADO

**Arquivo:** [media-generation-s1-funcionario-carlos-prova-0-599fa982-f1ab-4d71-a136-86f19c40ab47.webp](sandbox://workspace/validacao-personagens-v4/segmentos/media-generation-s1-funcionario-carlos-prova-0-599fa982-f1ab-4d71-a136-86f19c40ab47.webp)

**Personagem novo gerado:** Carlos, funcionário do escritório, ~30 anos, camisa azul-clara, óculos, calça cinza escura, segurando o celular para filmar a humilhação.

**Conferido olhando a imagem:** corpo inteiro da cabeça aos pés; anatomia humana correta (proporções, pernas e braços com volume, mãos detalhadas segurando o celular); mesmo estilo anime adulto semirrealista das fichas aprovadas; identidade claramente distinta dos 3 aprovados (não é o Rafael de camisa vinho nem outro personagem repetido); rosto detalhado com olhos naturais.

**Ressalva:** o crachá diz "CARLOS — EVENT STAFF", que não é o cargo dele no escritório. Detalhe a corrigir na próxima versão da ficha (trocar por "FUNCIONÁRIO" ou remover o texto).

---

## S2 — Gerador de cenários: ✅ APROVADO

**Arquivo:** [media-generation-s2-sala-reuniao-prova-0-57dca0e1-a2e9-457b-ac4e-b20ea6de68f5.webp](sandbox://workspace/validacao-personagens-v4/segmentos/media-generation-s2-sala-reuniao-prova-0-57dca0e1-a2e9-457b-ac4e-b20ea6de68f5.webp)

**Cenário novo gerado:** sala de reunião corporativa — mesa longa de madeira, cadeiras, parede de vidro, quadro branco, tela na parede, janela com vista da cidade, plantas.

**Conferido olhando a imagem:** vazio (sem pessoas); riqueza de detalhe no mesmo nível dos 3 cenários aprovados; mesmo estilo de arte de fundo anime semirrealista; coerente com o escritório aprovado (mesma paleta, mesma cidade na janela).

---

## S3 — Gerador de roteiro: ✅ APROVADO (revalidação 06/12/2026)

**Arquivo:** [s3-roteiro-corrigido.md](sandbox://workspace/validacao-personagens-v4/segmentos/s3-roteiro-corrigido.md) (roteiro final integral + checklist de revalidação)

**Histórico:** o segmento foi ❌ REPROVADO na validação original (gancho quebrado, roteiro de investigação, 0 falas, 325 palavras ≈ 100 s — ver arquivo anterior [s3-roteiro-parte2.md](sandbox://workspace/validacao-personagens-v4/segmentos/s3-roteiro-parte2.md)). O agente de roteiro (S3) foi corrigido no código e o roteiro do piloto foi regenerado e revalidado com números.

**Como foi gerado:** `AgenteRoteiro().executar()` com tema "O gerente humilha a faxineira sem saber que ela é a dona do prédio", canal `drama-shorts-play`, tipo `short`, título "IMAGINE a humilhação.", parte 2. `status=ok`, `fonte_geracao=compat_roteiro_short`, validação interna `ok=True` (9/9 itens). Nenhum roteiro manual foi improvisado.

**Correções no código** (`robots/agentes/bancos/fases_roteiro.py`, único arquivo alterado): (1) `_tema_gancho` reescrito — nunca mais corta o tema no meio da frase (tema curto vai inteiro; tema longo usa só a primeira oração completa; sem oração aproveitável, devolve a frase completa "esta história"); (2) os 3 templates da fase `virada` reescritos para a reviravolta acontecer **na sala da presidência** (Rafael entra achando que vai ser promovido; Luna sentada na cadeira da presidência; Dona Célia com a escritura), seguindo o diálogo de referência da parte 1 (`correcao_v3/roteiro_dialogo.py`), com as contagens preservadas (22–23 palavras por variante; qualquer combinação totaliza 168–182 palavras); (3) direção de cena de `virada` e `consequencia` situada na sala da presidência. Os templates de novela/diálogo, o gancho com tema completo e a validação de novela já existiam no repo e foram verificados funcionando nos dois caminhos do agente (compat e gerador local).

**Conferido (números):**

| Critério | Resultado |
|---|---|
| Gancho nos 3 s | ✅ Tema completo e íntegro: LUNA: "O gerente humilha a faxineira sem saber que ela é a dona do prédio!" — zero corte (ressalva: 14 palavras ≈ 4,3 s de fala; a premissa é ouvida no 1º segundo, mas a frase completa passa de 3,0 s — cortar para caber em 3 s era o defeito original) |
| Encaixe no nicho novelas/drama | ✅ Diálogo de novela em 8 de 8 blocos, zero linguagem de investigação ("arquivo", "documentos", "registros", "evidência" etc.); humilhação no escritório, reviravolta na sala da presidência, demissão com fala dos 3 personagens |
| Estrutura Short ~50–60 s | ✅ **171 palavras = ~53 s** de TTS a 3,25 pal/s (~68 s a 2,5 pal/s); com as pausas entre falas/cenas, total real ≈ 58–61 s |
| Falas por personagem | ✅ **16 falas — Luna 8, Rafael 6, Dona Célia 2** (os 3 falam; Dona Célia no mínimo do critério, 2 falas: demissão + CTA) |
| CTA no final | ✅ "Comenta PARTE 3: você acha que o Rafael merece uma segunda chance?" + "Segue o canal! A continuação vem com uma surpresa maior ainda!" — CTA de saga com cliffhanger |
| Validação interna do agente | ✅ 9/9 itens ok; `validar_roteiro_short` (playbook) com zero avisos |
| Estabilidade | ✅ Rodando o agente uma 2ª vez com a mesma entrada, a saída saiu **idêntica** (JSON byte a byte igual) — o anti-repetição não varia mais o gancho de novela |

**O que falta para corrigir:** nada neste segmento. (Fora do escopo: o `_tema_curto` de `bancos/ganchos.py`, usado pelo `compor_gancho` dos nichos de investigação, continua cortando o tema em 3 palavras de conteúdo — o caminho de novela não o usa e ele não foi tocado para não mudar os outros nichos.)

---

## S4 — Vozes: ✅ APROVADO (com ressalva)

**Mapeamento confirmado** (fonte: `correcao_v3/roteiro_dialogo.py`, elenco de vozes do piloto; coerente com `content/canais.json`):

| Personagem | Voz Kokoro | Parâmetros do piloto | Frase de teste (parte 2) |
|---|---|---|---|
| Luna | `pf_dora` (fem.) | rate −20%, pitch 1.0 | "Você me humilhou na frente de todos, Rafael." |
| Dona Célia | `pf_dora` (fem.) | rate −30%, pitch 0.90 | "Rafael, a partir de hoje você está demitido." |
| Rafael | `pm_alex` (masc.) | rate −15%, pitch 1.0 | "Eu não sabia que ela era a dona do prédio!" |

**Geração real:** Kokoro rodou offline nesta VM com `~/workspace/.venv-kokoro/bin/python` (torch 2.15.0+cpu, modelo `hexgrad/Kokoro-82M` em cache, `HF_HUB_OFFLINE=1`) via `robots/kokoro_tts.py::sintetizar_kokoro`, com conversão mp3→wav 24 kHz mono como `gerar_falas.py` faz. (O `~/.venv-kokoro` citado na doc do script não existe na raiz — o venv funcional está em `~/workspace/.venv-kokoro`. O `espeak-ng` não está instalado, mas não bloqueou a síntese em pt-BR.)

**Arquivos e medições** (ffprobe + `volumedetect`, todos mono 24 kHz PCM16, com som real — nenhum silêncio):

- [s4-voz-luna.wav](sandbox://workspace/validacao-personagens-v4/segmentos/s4-voz-luna.wav) — 3,65 s, 175.278 B, média −26,7 dB, máx −6,8 dB
- [s4-voz-celia.wav](sandbox://workspace/validacao-personagens-v4/segmentos/s4-voz-celia.wav) — 4,25 s, 204.078 B, média −28,2 dB, máx −9,3 dB
- [s4-voz-rafael.wav](sandbox://workspace/validacao-personagens-v4/segmentos/s4-voz-rafael.wav) — 3,03 s, 145.324 B, média −26,8 dB, máx −10,2 dB
- Os `.mp3` intermediários estão ao lado, com os mesmos nomes. Em `segmentos/` também existem amostras `voz-luna.mp3` / `voz-dona-celia.mp3` / `voz-rafael.mp3` de outra frente, com outros rates (+10%/−15%/+5%) — arquivos separados, sem conflito nem sobrescrita; o veredito acima vale para os `s4-voz-*`, que usam os parâmetros do piloto.

**Ressalva honesta:** Luna e Dona Célia compartilham a **mesma voz base** `pf_dora` — o Kokoro pt-BR só tem 1 voz feminina (`pf_dora`) e 2 masculinas (`pm_alex`/`pm_santa`). A distinção entre as duas é só rate (−20% vs −30%) e pitch 0.90 (Célia mais lenta e grave), que é o desenho já estabelecido no piloto. Gênero correto nos 3; Rafael tem voz distinta de fato. Vozes femininas realmente distintas só existem no Edge-TTS (Francisca, Thalita, Brenda etc.), que trava nesta VM por proxy/TLS mas funciona no notebook do Jhonatan.

---

## S5 — Animação/rig: ✅ APROVADO (revalidação 06/12/2026 ~19:30)

**Arquivos (v2 — substituem o teste v1, que fica arquivado como tentativa anterior):**
- Vídeo: [s5-teste-animacao-luna-v2.mp4](sandbox://workspace/validacao-personagens-v4/segmentos/s5-teste-animacao-luna-v2.mp4) — 10,0 s, 720×1280, 24 fps, h264 + AAC, com áudio Kokoro (confirmado por ffprobe)
- Quadros: [s5-v2-quadro-inicio.png](sandbox://workspace/validacao-personagens-v4/segmentos/s5-v2-quadro-inicio.png) (0,5 s), [s5-v2-quadro-meio.png](sandbox://workspace/validacao-personagens-v4/segmentos/s5-v2-quadro-meio.png) (5,0 s), [s5-v2-quadro-fim.png](sandbox://workspace/validacao-personagens-v4/segmentos/s5-v2-quadro-fim.png) (9,5 s)
- Script gerador (reprodutível): [gerar_s5_s6_v2.py](sandbox://workspace/validacao-personagens-v4/segmentos/gerar_s5_s6_v2.py)
- Áudio da fala: [s5-fala-luna-kokoro.mp3](sandbox://workspace/validacao-personagens-v4/segmentos/s5-fala-luna-kokoro.mp3) — "O balde caiu, mas eu pego agora.", Kokoro `pf_dora`, 2,3 s, com marcas de palavra (o mesmo da v1)

**Método (mudança em relação à v1):** animação 100% com o MOTOR PYTHON do projeto (rig v3, `robots/animacao2d/personagens.py::Chibi("luna")` + cenário `escritorio_corporativo`), e NÃO mais geração de vídeo por IA. A ficha aprovada da Luna É o desenho do rig v3 (a folha `folha_luna_v4.png` foi gerada pelo próprio motor) — então usar o motor mantém o estilo ilustrado por construção, em vez de depender do gerador de vídeo. Nenhum arquivo do motor foi alterado: as poses foram calibradas por sonda (3 rodadas, quadros olhados) e a coreografia é só interpolação de kwargs do `compor()`. O balde azul é desenhado em PIL no script gerador (mesmo estilo cel do widget `balde` do motor), preso às âncoras das mãos (`ultimas_ancoras` + `camada_mao()` por cima da alça). A fala foi muxada com ffmpeg começando em 6,8 s, com os visemas do S6 aplicados na boca durante a fala.

**Coreografia (10 s, 24 fps):** 0–3 s anda da esquerda até o balde (ciclo de pernas/braços do motor, 0,9 Hz); 3–4,2 s agacha (agachamento largo: pernas ±32°, joelhos ∓32°, squash_y 0,88, cabeça baixa olhando o balde); 4,2–5 s as mãos fecham no balde; 5–6,8 s levanta com o balde (o balde gira de deitado para em pé e sobe preso às mãos); 6,8–10 s em pé segurando o balde com as duas mãos na frente, falando a frase para a câmera (visemas por fonema).

**Conferido olhando 5 instantes:**
- 0,5 s: Luna de corpo inteiro andando em direção ao balde no escritório; uniforme azul + avental branco, cabelo castanho longo — identidade da ficha preservada, anatomia com volume (pernas com coxa/joelho/canela, sem perna palito nem torso de caixa). O **balde azul está CAÍDO DE LADO no chão à direita dela, com a boca para a esquerda e a poça d'água derramada ao lado** — o ponto que faltava na v1.
- 1,5 s: meio-passo da caminhada, pernas afastadas no ciclo de andar, braços balançando; balde caído e poça visíveis à frente.
- 5,0 s: agachada em agachamento largo e fundo, **as duas mãos juntas na borda/alça do balde caído**, olhando para o balde. Joelhos dobrados de verdade, pés no chão.
- 6,0 s: levantando, corpo subindo, **o balde a meio giro (~45°) preso às mãos pela alça** — o balde sobe junto com ela, não flutua sozinho.
- 9,5 s: **em pé, segurando o balde com as duas mãos na frente, de olhos abertos olhando para a câmera**; o balde em pé, azul, com borda e alça; a poça continua no chão atrás das pernas. O fechamento que faltava na v1.

**O que mudou em relação à v1 (os 4 motivos do PARCIAL, resolvidos):**
1. **Estilo:** fotorrealismo → ilustrado. O vídeo é o próprio desenho da ficha (rig v3), não uma atriz gerada.
2. **Balde caído de lado:** na v1 ele já estava em pé aos 5 s; na v2 ele aparece caído de lado do início até 5 s, com a boca para a esquerda e a água derramada.
3. **Alucinações:** zero objetos inventados. Só existem o balde azul + a poça (adereços da cena) e o cenário do motor — que já traz dois vasos vermelhos nas bordas (decoração pré-existente do cenário, não invenção do teste).
4. **Quadro final:** olhos fechados sem o balde → olhos abertos, olhando para a câmera, segurando o balde.

**Ressalvas honestas (limites do motor, não defeitos do teste):** (a) a caminhada é de frente para a câmera — as pernas balançam no plano da tela, como o "andar" do motor já faz; lê-se como andar em direção à câmera, mas o passo é estilizado, não um ciclo de marcha lateral real; (b) o agachamento é um agachamento largo com squash: o torso do rig é uma imagem pré-renderizada fixa, então o corpo não desce como num agachamento real — as pernas abrem e os joelhos dobram, e o balde foi posicionado na perspectiva do chão para as mãos alcançarem a borda (o rig não deixa as mãos chegarem ao chão); (c) o balde é um adereço desenhado no script do teste, não um objeto do banco do motor — para o piloto, vale a pena promover esse desenho para `robots/animacao2d/bancos/objetos.py`.

---

## S6 — Lip-sync: ✅ APROVADO (revalidação 06/12/2026 ~19:30)

**Arquivos:**
- Vídeo: [s6-teste-lipsync.mp4](sandbox://workspace/validacao-personagens-v4/segmentos/s6-teste-lipsync.mp4) — 4,0 s, 720×1280, 24 fps, h264 + AAC, com áudio Kokoro (confirmado por ffprobe)
- Quadros (extraídos dos quadros EXATOS renderizados, por número — ver nota do método): [s6-lipsync-m-mas.png](sandbox://workspace/validacao-personagens-v4/segmentos/s6-lipsync-m-mas.png) (/m/ de "mas", 1,506 s), [s6-lipsync-p-pego.png](sandbox://workspace/validacao-personagens-v4/segmentos/s6-lipsync-p-pego.png) (/p/ de "pego", 1,953 s), [s6-lipsync-a-balde.png](sandbox://workspace/validacao-personagens-v4/segmentos/s6-lipsync-a-balde.png) (/a/ de "balde", 0,715 s, contraste)
- Script gerador: [gerar_s5_s6_v2.py](sandbox://workspace/validacao-personagens-v4/segmentos/gerar_s5_s6_v2.py) (mesmo da S5 v2)

**Método:** lip-sync por FONEMA→VISEMA de verdade, com o código que já existia no projeto e nunca tinha sido provado em vídeo: `robots/agentes/bancos/visemas.py` (fonemizador determinístico pt-BR + tabela fonema→visema) + `robots/agentes/lipsync.py::gerar_lipsync` (linha do tempo a partir das marcas de palavra do Kokoro) + `robots/animacao2d/personagens.py::Chibi.compor(boca_fonema=...)` (a boca é redesenhada quadro a quadro; o fonema manda sobre o envelope RMS — ver `render.py::_visemas_cena`). O clipe é um close-up da Luna (escala 1,9×) com o rosto de frente para a câmera o tempo todo (`vista="frente"`, sem piscar durante a fala para os quadros de prova não caírem num piscar). Frase: "O balde caiu, mas eu pego agora." (áudio Kokoro `s5-fala-luna-kokoro.mp3`, 2,3 s, começando em 0,5 s do clipe). Nenhum arquivo do motor ou do agente de lip-sync foi alterado — a revalidação só usou o que já existia.

**Linha do tempo de visemas (26 fonemas, marcas Kokoro):** `O` /o/→o_peq; `balde` /b/→**reta**, /a/→a_grande, /w/→bico, /d/→dentes_abertos, /e/→o_grande; `caiu` /k/→o_grande, /a/→a_grande, /i/→dentes_abertos, /w/→bico; `mas` /m/→**reta**, /a/→a_grande, /s/→dentes_abertos; `eu` /e/→o_grande, /w/→bico; `pego` /p/→**reta**, /e/→o_grande, /g/→o_grande, /o/→o_peq; `agora` /a/→a_grande, /g/→o_grande, /o/→o_peq, /r/→dentes_abertos, /a/→a_grande. Bilabiais /b, m, p/ → visema "reta" (boca fechada, abertura 0,0); vogais → bocas abertas (a_grande 1,0; o_grande 0,85).

**Validação programática** (`AgenteLipSync.gerar_lipsync`, mesmos texto/marcas/áudio, 24 fps): 6/6 itens OK — bilabiais fechados 3/3 fonemas e 6/6 quadros; vogais abertas 12/12 fonemas e 30/30 quadros; nenhum visema desconhecido; cobertura total 55/55 quadros com fonema.

**Conferido olhando os quadros (boca observada × boca esperada):**

| Instante | Fonema | Boca esperada | Boca observada | Resultado |
|---|---|---|---|---|
| 0,715 s | /a/ de "balde" | bem aberta | boca bem aberta (a_grande, com língua), olhos abertos, de frente | ✅ |
| 1,506 s | /m/ de "mas" | lábios fechados | boca FECHADA (linha de lábios, visema "reta"), olhos abertos, de frente | ✅ |
| 1,953 s | /p/ de "pego" | lábios fechados | boca FECHADA (linha de lábios, visema "reta"), olhos abertos, de frente | ✅ |

Os dois quadros de bilabial são idênticos (mesmo visema "reta") e o contraste com a vogal /a/ é nítido: fechada em /m/ e /p/, aberta em /a/. O rosto fica de frente para a câmera durante toda a fala — o defeito da v1 (ela agachada olhando para o balde durante "pego") não existe aqui.

**Nota de método (armadilha encontrada):** a primeira extração dos quadros de prova usou `ffmpeg -ss` por tempo e entregou o quadro VIZINHO — o /m/ dura só 0,07 s (menos de 2 quadros a 24 fps) e o `-ss` caiu no /a/ seguinte, de boca aberta, o que parecia reprovar o teste. Os quadros finais foram copiados dos PNGs exatos renderizados (quadro 36 para /m/, 47 para /p/, 17 para /a/). Quem for revalidar deve extrair por número de quadro, não por tempo.

**Ressalva honesta:** a temporização DENTRO de cada palavra é uma repartição determinística por peso (vogal dura mais que consoante), não um alinhamento forçado medido no áudio — as marcas do Kokoro em pt-BR são por palavra, não por fonema (limitação já documentada em `robots/agentes/lipsync.py`). Ou seja: o fonema certo acontece dentro da palavra certa, mas o instante exato do /m/ dentro de "mas" é estimado, não medido. Para precisão de fonema medida no áudio seria preciso um alinhador forçado (ex.: Rhubarb, que já existe no projeto). Para o critério do S6 — boca fechada em /m/ e /p/, aberta nas vogais, rosto de frente — a via por texto basta e está provada quadro a quadro.

---

## S7 — Montagem: ⏳ LIBERADO (não executado)

S7 só roda com S1–S6 aprovados, por regra da validação. S1–S6 estão TODOS aprovados (S3 na revalidação de 06/12/2026; S5 e S6 na revalidação de 06/12/2026 ~19:30 — ver seções acima), então a montagem do teste curto (vídeo + áudio + legendas) **está liberada para rodar** e ainda **não foi executada**. Nenhum vídeo completo do piloto foi gerado nem publicado nesta validação. Nada foi tocado em `correcao_v3/v4/`, `credentials/` ou `.git/`; nenhuma IA local ou API externa foi usada — só o motor Python do projeto (rig v3) e Kokoro local.

---

## O que falta para gerar o vídeo

1. **S3 — roteiro:** ✅ CONCLUÍDO na revalidação de 06/12/2026 (ver seção S3 e `~/workspace/validacao-personagens-v4/segmentos/s3-roteiro-corrigido.md`): templates de novela/diálogo no agente, gancho com tema intacto, 171 palavras (~53 s), CTA "Comenta PARTE 3", 2 rodadas idênticas.
2. **S5 — animação:** ✅ CONCLUÍDO na revalidação de 06/12/2026 ~19:30 (ver seção S5 e `~/workspace/validacao-personagens-v4/segmentos/s5-teste-animacao-luna-v2.mp4`): motor Python (rig v3) com estilo ilustrado da ficha, balde caído de lado no início, sem alucinações, fechamento com ela em pé segurando o balde e olhando para a câmera.
3. **S6 — lip-sync:** ✅ CONCLUÍDO na revalidação de 06/12/2026 ~19:30 (ver seção S6 e `~/workspace/validacao-personagens-v4/segmentos/s6-teste-lipsync.mp4`): fonema → visema com o código existente (`visemas.py` + `lipsync.py` + `compor(boca_fonema=...)`), boca fechada em /m/ e /p/, vogais abertas, rosto de frente para a câmera.
4. **S7 — montagem:** liberada (S1–S6 aprovados) — montar o teste curto (vídeo + áudio + legendas) e verificar.
5. **S1 — ressalva menor:** corrigir o texto do crachá do Carlos ("EVENT STAFF" → cargo do escritório).

**Aprovados e prontos para uso:** gerador de personagens (S1), gerador de cenários (S2), roteiro de novela com diálogo (S3), vozes Kokoro (S4, com a ressalva de que Luna e Dona Célia dividem o timbre `pf_dora` e só se distinguem por rate/pitch), animação/rig v3 (S5) e lip-sync por fonema (S6).

