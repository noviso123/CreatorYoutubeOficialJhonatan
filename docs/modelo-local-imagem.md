# Guia do modelo local de imagem — notebook do usuário (Windows)

**Para executar HOJE. Sem nuvem, sem assinatura, sem chave.**
Versão 1.0 — 06/12/2026 — frente PERSONAGENS OFFLINE.

> **Veredito em 1 parágrafo:** o notebook (Intel i5-1135G7 + Iris Xe,
> sem GPU dedicada) **não roda Stable Diffusion XL em tempo viável**.
> O que roda nele é o **Stable Diffusion 1.5** — devagar (minutos por
> imagem, em 512×512) — e, para rascunhos rápidos, os modelos
> destilados de 1 passo (segundos por imagem, qualidade menor). Este
> guia instala o SD 1.5 com o ComfyUI e deixa a primeira imagem no
> estilo aprovado saindo hoje. O nível das fichas atuais (1024 px,
> geradas na nuvem) **não** é reproduzido 1:1 pelo SD 1.5 — a seção 6
> diz o que esperar de verdade e o que fazer para chegar perto.

## 1. O modelo recomendado (UM) — e por quê

**Recomendado: Stable Diffusion 1.5** (`runwayml/stable-diffusion-v1-5`,
arquivo `v1-5-pruned-emaonly.safetensors`, ~2 GB), rodando no
**ComfyUI portátil** (variante Intel) no Windows.

Por quê ele, e não o SDXL:

| | SD 1.5 (recomendado) | SDXL 1.0 | Destilado 1 passo (SDXS / SD Turbo / LCM) |
|---|---|---|---|
| Download do modelo | ~2 GB | ~6,9 GB (base) + ~6,1 GB (refiner, opcional) | ~2 GB |
| VRAM mínima | 4 GB (Stability AI / comunidade) | 8 GB (Stability AI: "should work effectively on consumer GPUs with 8GB VRAM") | 0 GB dedicada (roda em CPU/RAM) |
| RAM do sistema | 16 GB recomendados | 16 GB | 4–6 GB (SDXS-512) |
| Resolução nativa | 512×512 | 1024×1024 | 512×512 |
| Tempo por imagem **neste notebook** | minutos (estimativa 2–5 min, 20 passos — ver §6) | 10–30+ min estimados ou falta de memória — **não recomendado** | segundos (rascunho) |
| Qualidade | boa; abaixo das fichas em nuvem | melhor, mas fora do alcance deste notebook | rascunho (1 passo só) |

Justificativa: o SD 1.5 é o único modelo completo (20 passos, prompt
negativo, img2img) que cabe na memória compartilhada da Iris Xe e tem
o maior ecossistema de tutoriais e workflows. O SDXL é o modelo certo
para o nível aprovado — mas ele exige GPU dedicada com 8 GB de VRAM
no mínimo (12 GB+ recomendados com o refiner). **Alternativa real se
o SD 1.5 for lento demais para o seu ritmo:** os modelos destilados
de 1 passo — `SDXS-512-0.9`, `SD Turbo` ou `LCM Dreamshaper v7` —
geram 512×512 em segundos até em CPU (o projeto FastSD CPU mede
0,8 s numa imagem 512×512 com OpenVINO num i7-12700; no i5-1135G7,
espere alguns segundos a ~1 min). Use-os para **rascunho e teste de
composição**; a imagem final continua no SD 1.5 de 20 passos.

**O que NÃO fazer:** não instale FLUX, SD 3.5 ou SDXL neste notebook
— todos pedem 12–24 GB de VRAM e vão falhar ou levar dezenas de
minutos por imagem. Não é falta de configuração: é hardware.

## 2. Requisitos (o que verificar antes de baixar)

- **Notebook:** Intel i5-1135G7 + Iris Xe (iGPU, sem GPU dedicada).
  A Iris Xe **não tem unidades XMX** (só as Arc têm) — por isso ela é
  bem mais lenta que uma Arc A770, que faz SD 1.5 512×512 em 4–8 s
  via OpenVINO. A estimativa de minutos por imagem neste notebook é
  uma estimativa honesta, não uma medição: o teste de fumaça do §5
  vai medir de verdade.
- **RAM:** 16 GB recomendados (8 GB é o mínimo tolerável; com 8 GB,
  feche o navegador e outros programas antes de gerar). Verifique em
  Configurações → Sistema → Sobre.
- **Disco:** **30 GB livres** no mínimo (ComfyUI ~0,5 GB + modelo
  ~2 GB + caches do OpenVINO + imagens geradas). SSD, de preferência.
- **Sistema:** Windows 10 ou 11, 64 bits.
- **Internet:** só para baixar (ComfyUI + modelo). Depois disso,
  tudo é offline: nenhuma imagem sai do notebook.

## 3. Passo a passo — do zero até a primeira imagem

### Passo 0 — Prepare a pasta (2 min)

Crie a pasta `C:\ComfyUI` (caminho curto, na raiz do disco — caminhos
longos com acentos ou espaços quebram o download e o carregamento
de modelos no Windows).

### Passo 1 — Baixe o ComfyUI portátil (~480 MB)

1. Abra a página de **Releases do ComfyUI no GitHub**
   (projeto `comfyanonymous/ComfyUI` — procure por "Releases").
2. Baixe o pacote **portátil para Windows** (`.zip`, cerca de 480 MB).
   Se houver variantes por GPU, escolha a **variante Intel**; se não
   houver, baixe a padrão (ela cai para CPU quando não há NVIDIA).
3. Extraia o `.zip` em `C:\ComfyUI` (botão direito → Extrair tudo).
   Não precisa instalar Python: o portátil já traz o runtime.

### Passo 2 — Baixe o modelo SD 1.5 (~2 GB)

1. Abra o Hugging Face e procure o modelo
   **`runwayml/stable-diffusion-v1-5`**.
2. Na aba **Files**, baixe o arquivo
   **`v1-5-pruned-emaonly.safetensors`** (~2 GB).
3. Copie o arquivo para `C:\ComfyUI\models\checkpoints\`.

> Se o download falhar no meio, recomece — o arquivo tem que ter
> ~2 GB inteiros, senão o ComfyUI não o lista.

### Passo 3 — Inicie o ComfyUI

1. Em `C:\ComfyUI`, execute **`ComfyUI.exe`** (ou `run_cpu.bat` se o
   `.exe` não abrir).
2. Aguarde o terminal abrir e mostrar `To see the GUI go to:
   http://127.0.0.1:8188` (a primeira abertura demora — ele compila
   o modelo na primeira geração, 5–12 min, uma só vez).
3. Abra o navegador em **http://127.0.0.1:8188**.

### Passo 4 — Monte o workflow (1ª vez, 10 min)

Use o workflow padrão do ComfyUI (ele já vem carregado) e ajuste:

| Nó | Ajuste |
|---|---|
| Load Checkpoint | escolha `v1-5-pruned-emaonly.safetensors` |
| CLIP Text Encode (positivo) | cole o **prompt bloqueado** da bíblia (`docs/estilo-aprovado.md`, bloco `prompt-bloqueado`) + a descrição do personagem (o agente gera esse pacote — ver §7) |
| CLIP Text Encode (negativo) | cole a seção **NEGATIVE** da bíblia, verbatim |
| Empty Latent Image | **512 × 768** (retrato, folha de personagem) ou 512×512 |
| KSampler | sampler **Euler a**, **20 passos**, **CFG 7**, **seed fixa** (ex.: 42 — anote a seed: é ela que permite regenerar idêntico) |
| VAE Decode + Save Image | padrão |

Depois de montar, salve o workflow em dois formatos (menu do
ComfyUI): **Save** (`.json`, para abrir na interface) e
**Export (API Format)** (`workflow_api.json`, para o agente — ver §7).
Guarde o `workflow_api.json` em
`C:\Users\<seu-usuario>\Documents\CreatorYoutube\content\` (ou onde
o agente indicar).

### Passo 5 — Gere a primeira imagem (teste de fumaça)

1. Clique em **Queue Prompt**.
2. **Meça o tempo** da primeira imagem e anote aqui:
   `SD 1.5, 512×768, 20 passos, Euler a: ____ min ____ s`
   (essa medição é o número real que falta para a decisão — nenhum
   número deste guia substitui a medição no seu notebook).
3. A imagem sai em `C:\ComfyUI\output\`. Compare lado a lado com a
   ficha aprovada do mesmo personagem (a regra da bíblia, §4).

### Passo 6 — Mantenha a identidade (o truque que importa)

O SD 1.5 sozinho **não** vai desenhar a Luna igual à ficha da nuvem.
Para manter o personagem reconhecível:

1. Use **img2img**: carregue a ficha aprovada como imagem de
   entrada, com **denoise 0,5–0,7** (0,5 = mais fiel à ficha;
   0,7 = mais liberdade para mudar pose/roupa).
2. Use **sempre o mesmo prompt bloqueado** da bíblia (o agente gera
   o pacote exato — nunca reescreva o estilo à mão).
3. Use **sempre a mesma seed** por personagem quando quiser
   reproduzir; mude a seed quando quiser variação.
4. Para subir a resolução, gere em 512×768 e faça **upscale** depois
   (o ComfyUI tem nó de upscale; ou use o upscale do próprio
   projeto). Não gere direto em 1024×1024 no SD 1.5 — ele foi
   treinado para 512 e deforma em resolução alta.

## 4. Como o agente especialista de imagem chama o modelo local

O ComfyUI expõe uma **API local** (sem nuvem, sem chave, sem
assinatura — tudo em `localhost`):

- `POST http://127.0.0.1:8188/prompt` — envia o workflow
  (`workflow_api.json`) com o prompt bloqueado + seed; devolve um
  `prompt_id`.
- `GET http://127.0.0.1:8188/history/<prompt_id>` — resultado
  (arquivo gerado).
- `GET http://127.0.0.1:8188/view?filename=...` — baixa a imagem.
- `ws://127.0.0.1:8188/ws` — progresso (opcional).

O agente (`robots/agentes/imagem.py`, função
`chamar_modelo_local()`) faz exatamente isso, só com a biblioteca
padrão do Python (`urllib`, sem dependência nova):

```python
import json, urllib.request

COMFYUI_URL = "http://127.0.0.1:8188"

def enviar_para_comfyui(workflow_api: dict) -> str:
    """Envia o workflow ao ComfyUI local. Devolve o prompt_id."""
    req = urllib.request.Request(
        COMFYUI_URL + "/prompt",
        data=json.dumps({"prompt": workflow_api}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())["prompt_id"]
```

Contrato do agente com o modelo local:

1. O agente monta o **pacote** (prompt bloqueado + descrição +
   seed) exatamente como hoje — nada muda no pacote.
2. Se `usar_modelo_local=True` e o ComfyUI responder em
   `127.0.0.1:8188`, o agente envia o workflow e aguarda a imagem;
   a imagem volta para o validador (`AgenteValidadorImagem`) e para
   a comparação lado a lado, como qualquer candidata.
3. Se o ComfyUI **não** responder (não instalado, desligado, erro),
   o agente registra `modelo_local_indisponivel` e segue com o
   pacote (nunca trava o fluxo, nunca inventa imagem).
4. O agente **nunca** liga o ComfyUI sozinho nem instala nada: quem
   instala e liga é você, seguindo este guia. O agente só consome a
   API local quando ela já está no ar.

## 5. Custos

- **R$ 0** de software: ComfyUI é aberto, SD 1.5 é aberto
  (licença CreativeML Open RAIL-M), sem assinatura e sem cobrança
  por imagem.
- O custo é **tempo de geração** (minutos por imagem neste notebook)
  + eletricidade. Não há custo por imagem, limite de uso ou fila.
- **Upgrade opcional** (só se quiser o SDXL no nível aprovado):
  uma GPU dedicada NVIDIA com 8 GB de VRAM no mínimo (12 GB+
  recomendados) — num desktop novo, ou eGPU via Thunderbolt (o
  i5-1135G7 tem Thunderbolt 4). Sem preço aqui porque preço de
  hardware muda toda semana — pesquise na hora de decidir.

## 6. O que esperar de verdade (honestidade)

| Pergunta | Resposta honesta |
|---|---|
| O SD 1.5 no notebook desenha igual às fichas da nuvem? | **Não, 1:1 não.** As fichas são 1024 px, geradas na nuvem, com mais detalhe. O SD 1.5 em 512×768 chega perto no estilo (mesmo prompt bloqueado), mas com menos detalhe de rosto/cabelo/roupa. O img2img a partir da ficha (§3, passo 6) é o que mantém o personagem reconhecível. |
| Quantas imagens por dia? | A 2–5 min por imagem, ~12–30 imagens por hora de geração contínua. Para um piloto (1 ficha por personagem), é viável; para bateria em massa, é lento — aí o caminho é a GPU dedicada ou a nuvem. |
| O estilo fica travado? | Sim — o estilo vem do **prompt bloqueado da bíblia**, não do modelo. O mesmo pacote gera o mesmo estilo no SD 1.5, no SDXL e na nuvem. O que muda é o nível de detalhe. |
| E se o SD 1.5 for lento demais? | Use os destilados de 1 passo para rascunho (§1) e gere a final no SD 1.5. Ou decida pelo upgrade de GPU (§5). |
| Preciso de internet para gerar? | Não. Só para baixar. Depois, tudo offline. |

## 7. Checklist de hoje (para marcar)

- [ ] Passo 0: pasta `C:\ComfyUI` criada; RAM e disco verificados.
- [ ] Passo 1: ComfyUI portátil baixado e extraído.
- [ ] Passo 2: `v1-5-pruned-emaonly.safetensors` em `models\checkpoints\`.
- [ ] Passo 3: ComfyUI aberto em `http://127.0.0.1:8188`.
- [ ] Passo 4: workflow montado com o prompt bloqueado da bíblia;
      `workflow_api.json` exportado.
- [ ] Passo 5: primeira imagem gerada; **tempo medido e anotado**:
      `SD 1.5, 512×768, 20 passos: ____ min ____ s`.
- [ ] Passo 6: img2img a partir de uma ficha aprovada testado
      (denoise 0,5–0,7).
- [ ] O tempo medido foi enviado ao agente para atualizar a avaliação
      (o número estimado deste guia vira número medido).

## 8. Fontes (números deste guia)

- Stability AI (anúncio do SDXL 1.0): SDXL "should work effectively
  on consumer GPUs with 8GB VRAM"; arquivos base 6,94 GB e refiner
  6,08 GB.
- ComfyUI (README): API `POST /prompt`, WebSocket de progresso,
  `/history`, `/view`; portable ~480 MB; CPU 10–30× mais lento que
  GPU; qualquer GPU com 6 GB de VRAM roda SD 1.5 e a maioria dos
  workflows SDXL.
- Intel / comunidade OpenVINO: Arc A770 faz SD 1.5 512×512 em 4–8 s
  (20 passos, Euler A); Core Ultra com Arc faz SDXL 1024×1024 em
  ~14,8 s (INT8). A Iris Xe do i5-1135G7 não tem XMX — por isso a
  estimativa deste guia é de minutos, não segundos.
- FastSD CPU / SDXS: 1 passo 512×512 em 0,82 s num i7-12700 com
  OpenVINO; SD 1.5 em CPU com 20 passos leva "vários minutos por
  quadro" (fonte: guia SDXS/SD Turbo/OpenVINO).
- SD 1.5: VRAM mínima prática 4 GB; SDXL: 8 GB mínimo, 12 GB+
  recomendado (16 GB com refiner).
