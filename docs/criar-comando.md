# Comando único: `criar.py`

Ponto de entrada único para criar sob demanda (a partir da raiz do repo):

```bash
python3 robots/criar.py personagem --nome Sofia
python3 robots/criar.py personagem --nome Marina --descricao "Brazilian woman, 45, ..." --genero feminino --idade 45
python3 robots/criar.py personagem --nome estacionamento --tipo cenario
python3 robots/criar.py voz --personagem Sofia --texto "Olá, eu sou a Sofia."
python3 robots/criar.py trilha --estilo drama --duracao 15
python3 robots/criar.py sfx --tipo porta_batendo_violenta
python3 robots/criar.py sfx --tipo "porta bate"
```

## O que cada subcomando faz

| Subcomando | Chama | Saída |
|---|---|---|
| `personagem` | `AgenteImagem` / `AgenteCenarios` (`robots/agentes/imagem.py`) | `~/workspace/validacao-personagens-v4/geracao-imagem/` (fallback PNG ou pacote JSON); registro em `content/registro-imagem.json` |
| `voz` | `AgenteGeradorVoz` (`robots/agentes/voz.py`), motor Piper offline | `~/workspace/validacao-personagens-v4/segmentos/voz-<nome>-piper.mp3`, registrada como **pendente** |
| `trilha` | `AgenteMusica` (`robots/agentes/musica.py`) + catálogo procedural (`robots/mega_catalogo_audiovisual.py`) | `~/workspace/validacao-personagens-v4/audio/<trilha_id>.wav` |
| `sfx` | catálogo procedural (ID exato ou nome do evento) | `~/workspace/validacao-personagens-v4/audio/<sfx_id>.wav` |

Nada aqui reimplementa geração: cada subcomando só repassa os argumentos ao
agente/módulo existente. Determinístico, sem API/LLM, sem rede, sem IA local.

## Regras e limites honestos

- **Personagem novo** exige especificação completa (`--descricao`, `--genero`,
  `--idade`); o agente nunca inventa traço, cor ou roupa. Personagem
  conhecido (`Sofia`, `Luna`...) só precisa de `--nome`.
- **Imagem: o nível aprovado NÃO é gerado por este comando.** O que sai é o
  pacote (prompt bloqueado auditado, pronto para a ferramenta de imagem em
  nuvem ou modelo local — ver `docs/modelo-local-imagem.md`) + um fallback
  procedural (desenho vetorial, abaixo do nível aprovado). Personagem novo
  sem entrada no rig (`robots/animacao2d/personagens.py`, `ELENCO_VISUAL`)
  não tem nem fallback: o comando salva só o pacote JSON e avisa.
- **Voz:** vale a trava de voz — voz indisponível ou personagem com voz
  pendente/aprovada falha com erro, sem substituir. As vozes Piper livres
  são poucas (em 06/12/2026, só `Edresson` estava livre; `Sage`, `Dii`,
  `Cadu`, `Jeff`, `Faber` e `Miro` já estão em uso). A voz gerada fica
  **pendente de aprovação** — ouvir e aprovar/reprovar antes de usar.
- **Trilha/SFX:** emoção, ID ou evento desconhecido falha com erro e lista
  as opções válidas; nunca substitui por som parecido. Emoções válidas:
  `tensao, triste, triunfo, esperanca, drama, misterio, acao, calma,
  maravilha, diversao`.
- Saída `0` = criado (ou pacote pronto, com o aviso impresso);
  saída `2` = erro de uso ou recusa do agente, com o motivo impresso.

## Testes (06/12/2026, nesta VM)

| Subcomando | Resultado |
|---|---|
| `personagem --nome Marina ...` (nova) | Pacote JSON `marina_pacote.json` (3,6 KB), auditoria do prompt ok. **Sem imagem**: Marina não está no `ELENCO_VISUAL`, então não há fallback; nível aprovado exige nuvem/modelo local. |
| `personagem --nome Sofia` (sanidade extra) | Fallback `sofia_fallback.png` (10,9 KB), pacote pronto, registro `fa020d8094fb`. |
| `voz --personagem "Teste Criar" ... --genero masculino --idade 70` | `voz-teste-criar-piper.mp3` (29,4 KB; 4,66 s), voz Edresson (Piper offline). As tentativas feminina/30 e masculina/30 falharam antes, como manda a trava: Sage e Cadu já estão em uso. Registro de teste reprovado após o teste para liberar a voz. |
| `trilha --estilo drama --duracao 15` | `trilha_49_confronto_na_sala_de_estar.wav` (2,52 MB; 15,0 s), 78 bpm. |
| `sfx --tipo porta_batendo` | `porta_batendo_violenta.wav` (103,4 KB; 0,6 s). |
