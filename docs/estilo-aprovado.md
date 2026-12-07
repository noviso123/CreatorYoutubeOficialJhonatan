# BÍBLIA DE ESTILO APROVADO — TRAVA DE ESTILO (reprodutibilidade idêntica)

- **Versão:** 1.1 — 06/12/2026
- **Status:** TRAVADO. Qualquer mudança neste documento exige aprovação
  explícita do Jhonatan e um bump de versão (1.1, 2.0, ...) com registro
  do que mudou e por quê. Nenhum agente, coordenador ou geração pode
  alterar o estilo por conta própria.
- **Dono:** o agente especialista em geração de imagem
  (`robots/agentes/imagem.py`) — ele LÊ este documento em tempo de
  execução e usa SEMPRE esta definição, sem variação entre gerações.
- **Fontes consolidadas:** `docs/diretrizes-gerais-2d.md` (§2, §3, §7, §22)
  e `docs/prompt-mestre-2d.md` (§1, §3, §10). Este documento não cria
  um estilo novo: ele consolida os dois num único documento de
  referência e trava os números. Em caso de conflito, vale ESTE
  documento.
- **Referência visual fixa:** as 7 fichas aprovadas (§3). O texto
  descreve; a ficha decide. Na dúvida entre uma frase deste documento
  e uma ficha, vale a ficha.

## 1. Definição EXATA do estilo aprovado

**2D semi-realista cinematográfico, anime adulto sofisticado.**

É desenho 2D, quadro a quadro / rigging 2D, com acabamento de
ilustração digital profissional: traços limpos e bem definidos, cor
sólida com sombreamento cel (luz e sombra em camadas duras, nunca
gradiente), anatomia humana convincente, personagens distintos e
realistas, cenários com profundidade, iluminação e sombras
consistentes. Nada de 3D, nada de foto, nada de imagem coletada de
fora: todo o conteúdo é criação própria do sistema.

### 1.1 Proporções (alvo — o que a ficha mostra)

| Medida | Alvo aprovado | Como conferir |
|---|---|---|
| Altura total | **~7 cabeças** (adulto: 6,5–7,5). Cabeça = do topo do cabelo ao queixo | régua na ficha: altura da figura ÷ altura da cabeça |
| Cabeça | Proporcional ao corpo, nunca desproporcional. Rosto com queixo e mandíbula definidos por personagem (pontudo, quadrado ou intermediário) | comparação lado a lado (§4) |
| Olhos | Amendoados, de adulto: cada olho com largura ≈ 1/5 da largura do rosto; distância entre os olhos ≈ largura de um olho; altura menor que a largura; íris proporcional com brilho e sombra de pálpebra | comparação lado a lado (§4) |
| Ombros | Largura ≈ 2 cabeças; ombros levemente inclinados, nunca horizontais retos como tábua | comparação lado a lado (§4) |
| Tronco | Cintura marcada: largura da cintura ≈ 0,78–0,84 da largura dos ombros; quadril ≈ largura dos ombros (homem) ou levemente mais largo (mulher). O tronco VESTE o corpo: nunca retângulo | comparação lado a lado (§4) |
| Pernas | Comprimento ≈ metade da altura total; coxa com volume (bojo), joelho articulado, panturrilha com volume, tornozelo com sombra de oclusão; sapato próprio por personagem | comparação lado a lado (§4) |
| Braços | Ombro arredondado (deltóide), cotovelo articulado, antebraço com volume; mão com palma + 4 dedos + polegar, capaz de segurar objetos (estado "segurando") | comparação lado a lado (§4) |
| Pescoço | Esguio mas sustenta a cabeça: largura ≈ 1/3 da largura da cabeça; nunca palito fino nem comprido demais ("girafa") | comparação lado a lado (§4) |
| Mãos | Dedos com juntas e unhas, nunca palitos separados ("ancinho"); mão segurando envolve a alça/cabo com os dedos por cima do objeto | comparação lado a lado (§4) |
| Cabelo | Volume em camadas: massa de trás + franja/mechas separadas com contorno próprio, brilho e sombra entre mechas; nunca placa única chapada nem retângulo | comparação lado a lado (§4) |

**Gap conhecido e registrado (não é o padrão):** o motor procedural
offline (`robots/animacao2d/personagens.py`, rig v3) mede hoje
**6,35–6,6 cabeças** (`resumo_identidade()`), abaixo do alvo de 7, e
ainda lê como vetor chapado em corpo inteiro. O rig v3 NÃO é o
padrão aprovado — é o fallback offline (§6). Medir a ficha
diretamente é impreciso por causa do cabelo longo (o cabelo abaixo do
queixo confunde a régua); nas fichas de cabelo curto (Rafael, Carlos)
a medida dá ~6–6,6 cabeças. O padrão visual é o da ficha, não o
número.

### 1.2 Rosto

- Olhos com íris, pupila, anel escuro, metade inferior mais clara,
  sombra cel no topo (pálpebra), brilho principal + reflexo
  secundário, cílio superior grosso com flick no canto externo,
  dobra da pálpebra, linha inferior fina.
- Sobrancelha como FORMA afunilada preenchida (larga na base interna,
  ponta fina no lado externo), nunca um traço fino.
- Nariz com volume: traço + sombra cel sob a ponta + narinas
  marcadas. Nunca um risquinho solto.
- Boca com LÁBIOS: linha do lábio superior, sombra do lábio inferior,
  cantos marcados; boca aberta com interior escuro + língua + sombra
  interna no topo. Nunca elipse chapada.
- Orelhas com interior (arco + sombra cel). Blush SUTIL, nunca dois
  círculos rosa fortes.
- Expressões completas (§4 das diretrizes): felicidade, tristeza,
  raiva, medo, surpresa, vergonha, dúvida, ansiedade, frustração,
  alívio — com microexpressões (olhar, sobrancelha, boca). Nunca a
  mesma cara estática a cena inteira.

### 1.3 Roupa e corpo

- A roupa VESTE o corpo: dobras como FORMAS de sombra (faixas
  afuniladas), não só linhas finas; costura (pesponto) visível;
  gola/lapela com sombra de oclusão por baixo; botões com brilho e
  sombra; bolso com sombra interna.
- Sombra cel SÓLIDA e larga (~40% do lado oposto à luz) + faixa de
  luz sólida no lado da luz. Luz sempre do **alto-esquerda**.
- Cada personagem tem roupa, cores, cabelo, rosto, corpo e acessórios
  PRÓPRIOS. Nenhum personagem é o mesmo molde com outra cor.

### 1.4 Paleta e iluminação (fixas por personagem)

| Personagem | Pele | Cabelo | Roupa | Calça | Assinatura |
|---|---|---|---|---|---|
| Luna | `#F2C9A0` | `#5A3A22` (longo) | `#3A6EA5` uniforme azul | `#2C4A6B` | `#3A6EA5` |
| Luna (presidência) | `#F2C9A0` | `#5A3A22` (longo) | `#1F2A44` terno | `#1F2A44` | `#1F2A44` |
| Rafael | `#E8B88A` | `#1F1A16` (curto) | `#7A1F2B` terno vinho | `#3A3A3A` | `#7A1F2B` |
| Dona Célia | `#EFC39A` | `#9A9A9A` (coque) | `#2E7D4F` tailleur verde | `#2E7D4F` | `#2E7D4F` |
| Carlos | `#E8B88A` | `#1F1A16` (curto) | `#A8C4DE` camisa azul-clara | `#3A3A3A` | `#A8C4DE` |
| Sofia | `#F2C9A0` | `#4A2F1A` (preso) | `#2E2E33` terno cinza-escuro | `#2E2E33` | `#2E2E33` |
| Seu Antônio | `#D8A67C` | `#9A9A9A` (curto) | `#7A7A7A` uniforme cinza | `#6E6E6E` | `#7A7A7A` |
| Camila | `#F2C9A0` | `#D8B56B` (longo loiro) | `#1F2A44` blazer azul-marinho | `#1F2A44` | `#1F2A44` |

- Traço (lineart): preto quente `(30, 20, 16)`, consistente em todo
  o desenho. Nunca contorno grosseiro e excessivamente grosso.
- Pele com variação sutil de tonalidade (meio-tom quente na bochecha,
  sombra sob o queixo): nunca uma cor só chapada.
- Iluminação: luz do alto-esquerda em TUDO (rosto, roupa, membros,
  cabelo, cenário). Sombra sempre no lado oposto. Contraluz e luz de
  recorte quando a cena pede drama.

## 2. PROIBIDO (lista fechada — qualquer item reprova a geração)

1. **Chibi** — cabeça grande desproporcional, corpo pequeno, traços infantis.
2. **Cabeça desproporcional** — fora da faixa 6,5–7,5 cabeças de altura.
3. **Olhos exagerados** — olhos redondos e grandes demais, olho de boneca, boca de boneca.
4. **Corpo simplificado / chapado** — formas de uma cor só sem sombra cel, sem volume, sem dobra.
5. **Torso em caixa** — tronco retangular, ombros retos horizontais, sem cintura.
6. **Perna palito** — perna tubo reto sem bojo de coxa/panturrilha, sem joelho.
7. **Braço tubo** — braço reto sem cotovelo, sem ombro arredondado, sem volume.
8. **Mão sem dedos / ancinho** — mão como elipse, bola ou palitos separados; dedos sem junta.
9. **Pescoço girafa / palito** — pescoço fino e comprido demais.
10. **Cabelo placa / capacete** — massa única chapada, retângulo atrás da cabeça, sem mechas.
11. **Mesmo molde com outra cor** — dois personagens com o mesmo rosto/corpo e só a cor trocada.
12. **Estética infantil ou cartunizada** — traço grosso, cores chapadas, aparência de boneco genérico.
13. **3D, foto, imagem coletada** — tudo é 2D desenhado, criação própria do sistema.

## 3. Fichas aprovadas — referência FIXA

Todo personagem novo tem que ser comparado **lado a lado** com estas
fichas antes de ir para aprovação (§4). As fichas são a verdade
visual; nenhum prompt, nenhuma descrição e nenhum desenho procedural
as substitui.

| Personagem | Papel | Ficha aprovada (arquivo) | Voz aprovada* |
|---|---|---|---|
| Luna | Protagonista (drama) | `~/workspace/validacao-personagens-v4/media-generation-luna-personagem-prova-0-b8bcd5e0-3e29-4f79-aff9-34886df5862f.webp` | Paloma — `voz-luna-v3.mp3` |
| Dona Célia | Defensora (drama) | `~/workspace/validacao-personagens-v4/media-generation-dona-celia-personagem-prova-0-eb555560-1077-4ee1-a0eb-7912ad8ec777.webp` | Myrtle — `voz-dona-celia-v3.mp3` |
| Rafael | Antagonista (drama) | `~/workspace/validacao-personagens-v4/media-generation-rafael-personagem-prova-0-3b9a5916-c6f4-47b5-a9d5-e17e06598ca4.webp` | Helio — `voz-rafael-v3.mp3` |
| Carlos | Funcionário (drama) | `~/workspace/validacao-personagens-v4/segmentos/media-generation-s1-funcionario-carlos-prova-0-599fa982-f1ab-4d71-a136-86f19c40ab47.webp` | Twenty — `voz-carlos.mp3` (pendente de aprovação do usuário) |
| Sofia | Advogada, 35 anos (drama) | `~/workspace/validacao-personagens-v4/media-generation-sofia-personagem-prova-0-9cb7944b-a5c7-407e-9437-e2194b72d171.webp` | Aria — `voz-sofia.mp3` (pendente de aprovação) |
| Seu Antônio | Zelador, 60 anos (drama) | `~/workspace/validacao-personagens-v4/media-generation-seu-antonio-personagem-prova-0-64145076-fbc4-4300-b8f4-55e8b44b5e9c.webp` | Hubert — `voz-seu-antonio.mp3` (pendente de aprovação) |
| Camila | Recepcionista, 25 anos (drama) | `~/workspace/validacao-personagens-v4/media-generation-camila-personagem-prova-0-c62fde6f-8619-40b3-a215-1661d536aa15.webp` | Lily — `voz-camila.mp3` (pendente de aprovação) |

\* A voz é outra frente (agentes de voz); está aqui só como
referência de identidade. A voz aprovada NUNCA é substituída por
outra sem aprovação do usuário.

Traços distintivos (resumo — o detalhe é a ficha):

- **Luna:** cabelo longo castanho com mechas laterais até o peito;
  uniforme azul de faxineira + avental branco com laço; sapatilha
  branca com lacinho azul; olhos castanhos com cílios longos. Na
  presidência: terno azul-marinho + colar de pérolas + grampo dourado.
- **Rafael:** cabelo curto preto penteado para o lado, risca lateral;
  terno vinho + gravata escura + relógio dourado; sapato social de
  bico fino; olhos estreitos e duros, maxilar marcado.
- **Dona Célia:** cabelo grisalho em coque alto com grampo de pérola;
  tailleur verde + colar e brincos de pérola; saia + sapato de salto
  baixo verde; olhos redondos avelã com pés-de-galinha.
- **Carlos:** cabelo curto escuro, óculos de armação fina; camisa
  social azul-clara + crachá "CARLOS / EVENT STAFF" no cordão; calça
  cinza-escura; sapato marrom.
- **Sofia:** cabelo castanho preso/coque baixo; terno cinza-escuro +
  camisa branca; olhos castanhos; postura ereta de advogada.
- **Seu Antônio:** cabelo grisalho curto; uniforme cinza de trabalho
  com suspensórios + molho de chaves na cintura; calça cargo cinza;
  botas pretas de trabalho.
- **Camila:** cabelo loiro longo ondulado; blazer azul-marinho +
  camisa branca + calça azul-marinho; sorriso leve, sardas sutis.

## 4. REGRA DA COMPARAÇÃO LADO A LADO (obrigatória)

Nenhum personagem novo — e nenhuma regeneração de personagem
aprovado — vai para aprovação do usuário sem antes passar pela
comparação lado a lado com as fichas do §3. A regra é executada pelo
agente de imagem (`robots/agentes/imagem.py`, função
`montar_comparacao()`), que gera a imagem lado a lado (ficha
aprovada | candidato) e registra o checklist abaixo.

Checklist da comparação (todos os itens têm que estar OK; um NÃO
reprova e manda ajustar/regenerar):

1. [ ] Mesmo estilo geral (2D semi-realista, anime adulto) — não é chibi, não é 3D, não é foto.
2. [ ] Proporções: cabeça, olhos, tronco, pernas dentro do §1.1.
3. [ ] Rosto próprio: formato, olhos, nariz, boca e sobrancelha do personagem, não o molde de outro.
4. [ ] Cabelo próprio: corte, cor e volume da ficha.
5. [ ] Roupa própria: modelo, cores e acessórios da ficha.
6. [ ] Paleta: cores da tabela §1.4 (pele, cabelo, roupa, assinatura).
7. [ ] Luz do alto-esquerda + sombra cel sólida em rosto, roupa e membros.
8. [ ] Nenhum item da lista de PROIBIDO (§2).
9. [ ] Consistência com a ficha: o candidato é reconhecível como o MESMO personagem da ficha.

A comparação automática (prompt, arquivo, paleta, silhueta) NÃO
substitui o olho humano: o veredito final é sempre do usuário, com
a imagem lado a lado na frente dele. O agente NUNCA se
auto-aprova como "idêntico".

## 5. REGRA DO GERADOR — sempre a mesma definição

1. O gerador de personagens usa SEMPRE esta definição — o prompt
   bloqueado abaixo, as fichas do §3 e as cores do §1.4. Sem variação
   de estilo entre gerações: o mesmo personagem, pedido duas vezes,
   tem que sair com o mesmo estilo, as mesmas cores e as mesmas
   proporções.
2. A definição vive AQUI, não na cabeça do agente nem em outro
   arquivo: o agente lê `docs/estilo-aprovado.md` em tempo de
   execução e extrai o bloco `prompt-bloqueado`. Se o arquivo
   sumir ou o bloco não existir, o agente FALHA (status `erro`) e
   não gera com um estilo adivinhado.
3. Todo pedido novo usa o prompt bloqueado + a descrição do
   personagem (§3). O agente NUNCA inventa traço, cor ou roupa:
   personagem desconhecido sem especificação completa → erro com a
   lista do que falta.
4. Os insumos exatos de cada geração (versão desta bíblia, prompt
   usado, personagem, parâmetros, arquivos de referência) são
   registrados para regeneração idêntica
   (`content/registro-imagem.json` — local, fora do Git — e a
   especificação versionada em `robots/agentes/imagem.py`).

### 5.1 Personagens novos — TOTALMENTE DIFERENTES (regra da distinção)

O gerador trabalha a partir do PEDIDO (nome, gênero, idade,
personalidade, aparência) — e a identidade tem que ser DISTINTA.
Nada de variação dos mesmos personagens: um personagem novo NUNCA
pode ser um dos 7 existentes com a cor trocada, o cabelo trocado ou
a idade ajustada. A distinção é verificada pelo agente
(`robots/agentes/imagem.py`, `validar_distincao()`) ANTES de gerar:
o candidato tem que diferir de CADA um dos 7 em pelo menos 4 destas
6 dimensões — **faixa etária, gênero, cabelo (cor + estilo), roupa
(modelo + cor), acessório marcante, traço distintivo**. Se diferir
em menos de 4 dimensões de QUALQUER um dos 7, o pedido é recusado
com a lista do que colide, e o agente pede (ou propõe) um perfil
mais distinto. A prova de distinção é o teste de aceitação: 1
personagem novo gerado e comparado lado a lado com as 7 fichas (§7).

### Prompt bloqueado (única definição de estilo — lido pelo agente)

```prompt-bloqueado
STYLE (always use verbatim, never paraphrase, never omit):
2D semi-realistic cinematic animation, sophisticated adult anime,
professional digital illustration, clean refined lineart, solid cel
shading with hard light and shadow layers (never gradients), light
from the upper left, convincing human anatomy, adult proportions
(about 7 heads tall), almond-shaped adult eyes with iris, pupil,
eyelash flick and eyelid shadow, tapered filled eyebrows, nose with
volume and nostrils, lips with upper-lip line and lower-lip shadow,
layered hair with separate strands, highlights and shadows between
strands, clothes that fit the body with fold shapes, stitching and
occlusion shadows, hands with palm, four fingers and thumb able to
hold objects, detailed shoes, full body, front view, standing,
neutral background, character design sheet.
NEGATIVE (always use verbatim):
chibi, big head, disproportionate head, exaggerated large eyes, doll
face, simplified body, flat colors, boxy torso, stick legs, tube
arms, no fingers, giraffe neck, flat hair slab, same template
different color, childish, cartoonish, 3D, photorealistic, photo,
watermark, text, logo.
```

## 6. O que o fallback offline consegue e o que NÃO consegue

Honestidade obrigatória — o motor procedural offline
(`robots/animacao2d/personagens.py`) NÃO chega ao nível das fichas
aprovadas:

- **Consegue (offline, ilimitado, determinístico):** compor os 11
  personagens do elenco (7 aprovados + 4 novos em fallback v1) em
  qualquer pose, expressão, vista e ação; rig com pivôs, mãos que
  seguram objetos, lip-sync por fonema, dano progressivo, squash
  and stretch; render rápido sem rede, sem chave e sem custo.
- **NÃO consegue:** o nível visual das fichas — o desenho procedural
  é vetor chapado com sombra cel, não ilustração semi-realista; o
  rosto, o cabelo e a roupa têm detalhe limitado; a proporção medida
  é 6,35–6,6 cabeças (abaixo do alvo de 7); os 4 personagens novos
  (Carlos, Sofia, Seu Antônio, Camila) só existem em fallback v1
  chibi até ganharem rig v3 próprio.
- **Para o nível aprovado ser offline de verdade** falta um modelo
  local de imagem no notebook do usuário (ver avaliação completa no
  relatório da frente PERSONAGENS OFFLINE / `docs/geradores-offline.md`
  do coordenador): o notebook atual (Intel i5-1135G7 + Iris Xe, sem
  GPU dedicada) NÃO roda Stable Diffusion / SDXL em tempo viável —
  seria preciso uma máquina com GPU dedicada (NVIDIA, 8 GB de VRAM
  no mínimo) ou aceitar geração por CPU em dezenas de minutos por
  imagem. Sem isso, o nível aprovado continua dependendo da
  ferramenta de imagem em nuvem.

## 7. Personagens gerados pelo agente (NÃO aprovados)

Personagens criados pelo agente de imagem a partir de um pedido.
NÃO estão na tabela do §3 e NÃO são referência para ninguém até
serem aprovados pelo usuário (ficha em nuvem + aprovação). Quando
aprovados, sobem para o §3 com bump de versão desta bíblia.

| Personagem | Perfil | Status |
|---|---|---|
| Dona Eulália | ~72 anos, feminina, moradora do prédio; cabelo branco curto; óculos de armação fina; vestido floral rosa; pele clara; postura ereta e gentil | Prova de distinção (06/12/2026): pacote gerado + render procedural + comparação lado a lado com as 7 fichas. Ficha em nuvem PENDENTE; aprovação do usuário PENDENTE |

## 8. Cenários e ambientes — estilo travado + avaliação

Os ambientes seguem o MESMO estilo do §1 (2D semi-realista
cinematográfico, anime adulto, luz quente, perspectiva correta,
profundidade em camadas, detalhes de objetos e texturas) e a mesma
regra de comparação lado a lado (§4) — o candidato é comparado com
os cenários aprovados antes de ir para aprovação. O agente de
cenários (`robots/agentes/imagem.py`, modo `cenario` / classe
`AgenteCenarios`) é o dono desta seção. O prompt bloqueado de
cenário é o do §5 com o trecho de personagem trocado por: ambiente
vazio, sem pessoas, arquitetura e objetos detalhados, perspectiva
correta, profundidade em camadas, luz quente consistente com a hora
do dia, 16:9, sem texto legível (placas e letreiros sempre em
português e conferidos — texto em inglês ou embaralhado reprova).

### 8.1 Cenários aprovados (referência fixa)

| Cenário | Arquivo |
|---|---|
| Escritório (open office) | `~/workspace/validacao-personagens-v4/media-generation-cenario-escritorio-prova-0-2efe4f2d-5906-4f7c-b78c-e51be56c1a44.webp` |
| Sala da presidência | `~/workspace/validacao-personagens-v4/media-generation-cenario-sala-presidencia-prova-0-97f8b2b1-5b1f-4af3-b875-d671067d6b45.webp` |
| Fachada do prédio ("EDIFÍCIO CORPORATIVO TORRE ALPHA", Av. Paulista) | `~/workspace/validacao-personagens-v4/media-generation-cenario-fachada-predio-prova-0-ccfbf55e-ed43-446c-a9a4-db882905880d.webp` |

### 8.2 Cenários novos avaliados (06/12/2026 — aguardando aprovação do usuário)

Os 3 ambientes foram encontrados em
`~/workspace/validacao-personagens-v4/` e avaliados lado a lado com
os 3 aprovados. Veredito: **no mesmo estilo e no mesmo nível dos
aprovados** (mesma linguagem visual: madeira, mármore, plantas, luz
quente, cidade ao fundo, perspectiva correta). Ressalvas registradas
— nenhuma delas reprova, mas precisam de decisão do usuário:

| Cenário | Arquivo | Avaliação |
|---|---|---|
| Hall de entrada ("TORRE ALPHA") | `media-generation-cenario-hall-entrada-0-d6665598-c0e2-4bf7-a4a0-6ccd350920a7.webp` | Mesmo estilo; nome "TORRE ALPHA" consistente com a fachada aprovada. Ressalvas: placa "EXIT" em inglês (o escritório aprovado tem o mesmo artefato); reflexo no piso de mármore espelha o letreiro ao contrário (texto invertido visível no chão). |
| Sala do gerente ("GERENTE — M. SILVA") | `media-generation-cenario-sala-gerente-0-b326ad02-82ed-4d14-b742-ac908314c154.webp` | Mesmo estilo; mesma linguagem da sala da presidência (estante, janela, pôr do sol) — continuidade forte. **Pendência de continuidade:** a placa diz "M. SILVA" — o gerente da história é o Rafael, e nenhum sobrenome "Silva" foi estabelecido. Confirmar se o gerente se chama Rafael M. Silva ou se é outro gerente. Ressalvas menores: diplomas com texto embaralhado; óculos sobre a mesa (o Rafael não usa óculos — o Carlos usa). |
| Cobertura da Dona Célia | `media-generation-cenario-cobertura-0-6a498473-2263-42c4-bbb7-bc1630b30b9d.webp` | Mesmo estilo; sem ressalvas relevantes. Continuidade boa: pérolas e óculos de leitura sobre a mesa de centro (pérolas = Célia), quadros florais, lustre e pôr do sol no mesmo idioma visual da presidência. |

## 9. Histórico de versões

- **1.0 — 06/12/2026:** criação. Consolida `docs/diretrizes-gerais-2d.md`
  e `docs/prompt-mestre-2d.md`; trava proporções, paleta, proibições,
  as 7 fichas aprovadas, a regra de comparação lado a lado e o prompt
  bloqueado. Criado pela frente PERSONAGENS OFFLINE do endurecimento
  dos geradores.
- **1.1 — 06/12/2026:** regra da distinção (§5.1 — personagem novo
  tem que diferir em ≥4 de 6 dimensões de cada um dos 7); §7 com a
  Dona Eulália (prova de distinção, não aprovada); §8 com o estilo
  travado dos cenários, os 3 aprovados e a avaliação dos 3 novos
  (hall, sala do gerente, cobertura).
