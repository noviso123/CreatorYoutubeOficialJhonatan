# Vozes dos Personagens

Cada personagem tem **uma voz própria** — voz distinta, gênero certo e
idade certa — num arquivo `voz-<personagem>.mp3`. A voz é parte da
personalidade: timbre, idade e jeito de falar. A Luna fala mansa e
hesitante, a Dona Célia calma e firme, o Rafael alto e arrogante.

## Vozes aprovadas (definitivas — não trocar)

| Personagem | Voz | ID da voz | Gênero | Idade | Arquivo |
|---|---|---|---|---|---|
| Luna | Paloma | `avocado_v2:paloma` | feminino | 28 (jovem) | `voz-luna-v3.mp3` |
| Dona Célia | Myrtle | `avocado_v2:myrtle` | feminino | 65 (idosa) | `voz-dona-celia-v3.mp3` |
| Rafael | Helio | `avocado_v2:MAI_03` | masculino | 40 (maduro) | `voz-rafael-v3.mp3` |

Arquivos em `~/workspace/validacao-personagens-v4/segmentos/`.
Aprovadas pelo usuário em 06/12/2026 ("Agora melhorou a voz").

## O que NÃO fazer (lição aprendida — v1 e v2 reprovadas)

- **v1 (Kokoro): reprovada.** O Kokoro pt-BR só tem 1 voz feminina
  (`pf_dora`) e 2 masculinas (`pm_alex`, `pm_santa`). Luna e Dona
  Célia soavam iguais. Vozes Kokoro são **proibidas** como base
  (`VOZES_PROIBIDAS` no banco).
- **v2 (pitch com ffmpeg): reprovada.** Mexer em velocidade/tom
  numa única voz base **não cria voz distinta** — abaixar o tom
  masculinizou a voz feminina. Nunca mudar o gênero de uma voz
  com pitch/velocidade.
- Voz distinta exige **uma voz de verdade**, com gênero e idade
  certos. É por isso que o gerador só escolhe vozes do catálogo.

## Como gerar uma voz nova (passo a passo)

1. Defina o perfil do personagem: nome, gênero (feminino/masculino),
   idade e personalidade.
2. Rode o agente gerador (ele escolhe sozinho a primeira voz livre
   do catálogo na faixa etária certa — nunca reutiliza voz).
   O motor padrão é o Piper (offline); passe `motor="nuvem"` só
   para regenerar uma voz de demonstração existente:
   ```bash
   cd ~/workspace/projects/CreatorYoutube
   python3 -c "
   from robots.agentes.voz import gerar_voz_personagem
   print(gerar_voz_personagem(
       {'nome': 'carlos', 'genero': 'masculino', 'idade': 30,
        'personalidade': 'nervoso, funcionário do escritório'},
       'Eu filmei tudo... o gerente humilhou ela na frente de todo mundo.'))
   "
   ```
   O áudio sai como `voz-<nome>-piper.mp3` (Piper) ou
   `voz-<nome>.mp3` (nuvem) e fica registrado como
   **pendente** em `content/vozes-registro.json`, com motor e
   parâmetros exatos.
3. Valide o áudio com o validador (arquivo existe, duração > 0,
   não é silêncio, voz distinta, gênero/idade certos):
   ```bash
   python3 -c "
   from robots.agentes.voz import validar_voz
   print(validar_voz('voz-carlos.mp3', voz_id='avocado_v2:Twenty',
                     perfil={'nome': 'carlos', 'genero': 'masculino', 'idade': 30}))
   "
   ```
4. Mande o áudio para o usuário aprovar. Só depois da aprovação,
   o curador marca como aprovado:
   ```python
   from robots.agentes.voz import aprovar_voz, reprovar_voz
   aprovar_voz("carlos")            # aprova
   reprovar_voz("carlos", "motivo") # reprova e libera a voz
   ```

## Regras do banco (`robots/agentes/bancos/vozes.py`)

1. Uma voz por personagem — nunca reutilizar a voz de outro.
2. O gênero da voz tem que bater com o gênero do personagem.
3. A idade da voz tem que bater com a idade do personagem:
   jovem < 35, maduro 35–54, idoso >= 55.
4. Nunca mudar o gênero de uma voz com pitch/velocidade.
5. Voz nova nasce **pendente** e só vira **aprovada** com o aval
   do usuário. Voz reprovada nunca é reutilizada.
6. Voz pendente já é reserva: ninguém mais recebe a mesma voz
   enquanto ela aguarda aprovação.
7. **Trava de voz (06/12/2026): o gerador NUNCA substitui a
   voz.** Se a voz pedida não estiver disponível (fora do
   catálogo, modelo Piper não baixado, em uso, gênero/idade
   errados), ele **falha e avisa** — nunca troca por outra
   parecida, nunca muda de motor sozinho (Piper <-> nuvem),
   nunca regenera um personagem pendente com outra voz. Para
   trocar a voz de um pendente, é preciso reprovar antes.
   Implementada em `resolver_voz_exata()` e no gerador.
8. **Regenerar idêntico:** cada voz tem os parâmetros exatos
   registrados em `PARAMETROS_VOZES` (motor, ID da voz, idioma,
   configurações de síntese, arquivo, fala de teste). Regenerar
   usa sempre esses parâmetros — nunca outros.
9. **Voz nova = identidade nova (06/12/2026):** os geradores
   trabalham a partir do pedido (nome, gênero, idade,
   personalidade) e o banco **proíbe reutilizar voz e exige
   identidade distinta** — nada de variação das mesmas vozes.
   Voz nova é uma voz de verdade do catálogo (outro locutor,
   outro modelo), com outro ID. Prova no teste de aceitação:
   o Ricardo (Faber, Piper) tem ID diferente de todas as 7
   existentes e das equivalentes Piper mapeadas.

## Catálogo de candidatas — nuvem (demonstração)

| Faixa | Femininas | Masculinas |
|---|---|---|
| Jovem (< 35) | Paloma, Lily, Vanessa | Twenty, Casper |
| Maduro (35–54) | Aria, Marisol | Helio, Chip |
| Idoso (>= 55) | Myrtle | Hubert, Briggs |

A escolha é determinística: a primeira voz livre da faixa, em
ordem de catálogo, **no motor pedido**. O mesmo perfil sempre
ganha a mesma voz, enquanto ela estiver livre. O catálogo Piper
(offline) está na seção "Ferramenta de voz" acima — ele é o
padrão; o catálogo da nuvem só é usado com `motor="nuvem"`.

## Arquitetura

| Arquivo | Papel |
|---|---|
| `robots/agentes/bancos/vozes.py` | Banco: aprovadas, catálogo, regras, escolha e registro |
| `robots/agentes/voz.py` | `AgenteGeradorVoz`, `AgenteCuradorVoz`, `AgenteValidadorVoz` |
| `robots/agentes/teste_vozes.py` | Teste de aceitação (regras + voz do Carlos) |
| `content/vozes-registro.json` | Registro de vozes novas (pendente/aprovado/reprovado) |

Os agentes seguem o padrão da camada (`AgenteBase`: `executar`,
autovalidação item a item, reparo por regra fixa) e **não** entram
no `REGISTRO_AGENTES` do orquestrador — o diagnóstico espera 8
agentes; os de voz são chamados diretamente.

## Ferramenta de voz

**Motor padrão: Piper TTS (offline).** Venv próprio
`~/workspace/.venv-piper` (`piper-tts 1.9.0`, ONNX, CPU, sem
chave, sem limite), vozes em `~/workspace/piper-voices/pt_BR`
(7 vozes, ~440 MB). Depois do download, a síntese é 100%
offline. O CLI em nuvem `/opt/hatch/bin/tts` continua
existindo **só como demonstração** e só é usado com
`motor="nuvem"` explícito — nunca como fallback do Piper.

Amostras Piper geradas em 06/12/2026 (mesmas falas de teste
das v3, parâmetros `length_scale=1.0, noise_scale=0.667,
noise_w=0.8`, mp3 `libmp3lame -q:a 2`):

| Personagem | Voz Piper | ID Piper | Arquivo | Duração | F0 |
|---|---|---|---|---|---|
| Luna | Sage | `piper:pt_BR-sage-medium` | `voz-luna-piper.mp3` | 3,92 s | 245 Hz |
| Dona Célia | Dii | `piper:pt_BR-dii-medium` | `voz-dona-celia-piper.mp3` | 4,10 s | 208 Hz |
| Rafael | Jeff | `piper:pt_BR-jeff-medium` | `voz-rafael-piper.mp3` | 4,05 s | 152 Hz |
| Carlos | Cadu | `piper:pt_BR-cadu-medium` | `voz-carlos-piper.mp3` | 3,75 s | 133 Hz |
| Ricardo (prova) | Faber | `piper:pt_BR-faber-medium` | `voz-ricardo-piper.mp3` | 5,43 s | 149 Hz |

As amostras Piper **não estão aprovadas** — as vozes aprovadas
continuam sendo as v3 da nuvem (Paloma, Myrtle, Helio). O
arquivo Piper tem o sufixo `-piper` justamente para nunca
sobrescrever a amostra nuvem do mesmo personagem.

### Catálogo Piper pt-BR (verificado 06/12/2026)

Vozes oficiais (rhasspy/piper-voices, MIT): **cadu, edresson,
faber, jeff — todas masculinas**. Não existe voz feminina
oficial pt-BR no Piper. Gênero medido por F0 mediana na mesma
frase de teste (referências v3: Luna 175 Hz, Dona Célia 181 Hz,
Rafael 128 Hz, Carlos 103 Hz):

| Voz | Gênero | Faixa | F0 | Qualidade | Licença | Fonte |
|---|---|---|---|---|---|---|
| Sage | feminina (provável) | jovem | 245 Hz | medium | não declarada | srxz/sage-voice-pt-br |
| Dii | feminina (confirmada) | madura | 208 Hz | medium | CC BY-NC-ND 4.0 | Phoonnx/pipertts_pt-BR_dii |
| Cadu | masculina | jovem | 131 Hz | medium | MIT | rhasspy (oficial) |
| Jeff | masculina | madura | 143 Hz | medium | MIT | rhasspy (oficial) |
| Faber | masculina | madura | 154 Hz | medium | MIT | rhasspy (oficial) |
| Miro | masculina | idosa | 115 Hz | high | CC BY-NC-SA 4.0 | TarcisoAmorim/piper-pt_BR-miro-high |
| Edresson | masculina | idosa | 152 Hz | low | MIT | rhasspy (oficial) |

**Gaps honestos do Piper:** nenhuma voz feminina idosa (a Dona
Célia não tem equivalente offline — a sugestão "feminina bem
idosa e rouca" é impossível no Piper); só 2 vozes femininas no
total (Sofia e Camila ficam sem voz feminina livre); Dii é
NC-ND (uso comercial/monetizado é arriscado); Sage não tem
licença declarada e o gênero não é confirmado pelo autor; Miro
é masculina apesar de algumas fontes dizerem "feminina" (F0
115 Hz); Edresson é low (16 kHz) e fala devagar.

As vozes de demonstração da nuvem podem ter sotaque — as vozes
nativas de produção (Edge-TTS: Francisca, Thalita, Brenda,
Giovanna, Leila, Manuela, Leticia) só rodam no notebook do
Jhonatan, porque o Edge-TTS não funciona nesta VM (SSL bloqueado
no proxy).

### Parâmetros exatos para regeneração idêntica

`PARAMETROS_VOZES` em `robots/agentes/bancos/vozes.py` registra,
por personagem: motor, ID da voz, idioma `pt_BR`, configurações
de síntese, arquivo e fala de teste — nuvem e equivalente Piper.

| Personagem | Motor aprovado/pendente | Voz (ID) | Arquivo | Status | Equivalente Piper |
|---|---|---|---|---|---|
| Luna | nuvem | Paloma (`avocado_v2:paloma`) | `voz-luna-v3.mp3` | aprovado | Sage (`voz-luna-piper.mp3`) |
| Dona Célia | nuvem | Myrtle (`avocado_v2:myrtle`) | `voz-dona-celia-v3.mp3` | aprovado | Dii (`voz-dona-celia-piper.mp3`) |
| Rafael | nuvem | Helio (`avocado_v2:MAI_03`) | `voz-rafael-v3.mp3` | aprovado | Jeff (`voz-rafael-piper.mp3`) |
| Carlos | nuvem | Twenty (`avocado_v2:Twenty`) | `voz-carlos.mp3` | pendente | Cadu (`voz-carlos-piper.mp3`) |
| Sofia | nuvem | Aria (`avocado_v2:MAI_01`) | `voz-sofia.mp3` | pendente | sem voz livre |
| Seu Antônio | nuvem | Hubert (`avocado_v2:hubert`) | `voz-seu-antonio.mp3` | pendente | Miro (mapeado, amostra não gerada) |
| Camila | nuvem | Lily (`avocado_v2:Lily`) | `voz-camila.mp3` | pendente | sem voz livre |
| Ricardo | **piper** | Faber (`piper:pt_BR-faber-medium`) | `voz-ricardo-piper.mp3` | pendente | — (é a voz Piper) |

**Determinismo (medido 06/12/2026):** com os parâmetros
padrão do Piper (`noise_scale=0.667, noise_w=0.8`) a síntese
NÃO é byte-idêntica entre execuções (o VITS usa ruído
aleatório: mesma frase/voz, 5,26 s vs 5,28 s, md5 diferentes,
mesmo timbre). Com `noise_scale=0, noise_w=0`, duas execuções
saem byte-idênticas (md5 iguais) — porém com prosódia mais
reta. "Idêntico" aqui = mesma voz, mesmo modelo e mesmos
parâmetros (mesma identidade); byte-idêntico exige ruído zero.
A nuvem também varia entre execuções (Carlos: 4,88 s → 4,68 s).
O arquivo aprovado (o mp3) é a referência; a regeneração
reproduz a voz, não os bytes — salvo com ruído zero.

## Teste de aceitação

```bash
python3 -m robots.agentes.teste_vozes
```

Prova as regras do banco (voz em uso recusada, gênero/idade que
não batem recusados, `pf_dora` proibida), a **trava de voz**
(voz inexistente falha sem substituição, trocar de motor falha,
pendente com outra voz falha, feminina idosa e homem jovem no
Piper falham por falta de voz livre), a **regeneração
idêntica** do Carlos (Twenty, nuvem, mesmo arquivo) e a **voz
nova totalmente diferente**: o Ricardo (48 anos, gerente) ganha
a Faber (Piper, `voz-ricardo-piper.mp3`, 5,43 s, F0 ~150 Hz) —
ID diferente de todas as 7 existentes e das equivalentes Piper
mapeadas, outro locutor, outro timbre — veredito **APROVADO**
pelo validador. A voz do Ricardo está **pendente de aprovação
do usuário**, como a do Carlos.
