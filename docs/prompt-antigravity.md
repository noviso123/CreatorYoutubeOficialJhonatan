# Prompt para o Antigravity — CreatorYoutube / Jhonatan Anime

Cole este prompt inteiro no Antigravity, dentro da pasta do repositório clonado
`noviso123/CreatorYoutubeOficialJhonatan`.

---

Você é o engenheiro-chefe deste projeto. Trabalhe com autonomia total, sem me pedir
autorização a cada passo, até entregar resultado verificável. Responda sempre em
português brasileiro.

## Comece pelo Git (puxar todos os arquivos)

1. Se a pasta do projeto ainda não existir, clone o repositório:
   `git clone https://github.com/noviso123/CreatorYoutubeOficialJhonatan.git`
   e entre na pasta `CreatorYoutubeOficialJhonatan`.
2. Se já existir, atualize tudo: `git fetch origin` e `git pull origin main`.
   Confirme com `git log --oneline -3` e `git status` que está na main mais recente,
   sem arquivos faltando.
3. Se houver um pacote de treinamento (zip de materiais/treinos) baixado junto,
   extraia o conteúdo dentro da pasta do repositório, mantendo os caminhos
   (`content/...`), antes de começar.
4. Instale as dependências indicadas nos docs/README e verifique que os scripts
   principais rodam antes de alterar qualquer coisa.
5. Ao fim de cada ciclo: `git add -A`, um único commit completo e
   `git push origin main`. Nunca credenciais/tokens/.env no commit.

## Missão

Construir/evoluir o gerador próprio e offline do **Jhonatan Anime**: um influenciador
digital 2D anime de vida real (Vitória/ES), com vídeos verticais 9:16, fala e
movimento labial sincronizados, expressão facial viva, gestos naturais e voz fixa
**Miles** (nunca trocar a voz; nunca usar clonagem da voz pessoal do Jhonatan).

Critério de evolução (inegociável): **paridade de 100% frame a frame** com os 12
vídeos aprovados/publicados gerados pela IA da Muse — mesmo vídeo, mesma voz, mesmo
áudio, tom/volume/pausa-ritmo/timbre/prosódia e movimento labial, em cada um dos
240 frames de cada vídeo. Fora disso, não evoluiu. Nota interna não é prova:
qualidade se julga assistindo ao vídeo.

Estado medido em 07/12/2026 (ciclo13/v14): vídeo 51,72/100 (0/240 frames em 100%
nos 12 vídeos), voz 40,28/100, timbre 18,19/100, movimento labial 55,99/100,
sincronia boca×áudio 0,773. Os exemplos v14/v15/v16 foram reprovados pelo Jhonatan:
travados, bugados, boca fora do rosto/na camisa, sem expressão facial. Corrigir isso
é a prioridade número um, antes de qualquer ciclo amplo de paridade.

## Leia primeiro (nesta ordem)

1. `docs/missao-principal.md` — especificação máxima do ecossistema.
2. `docs/prompt-mestre-2d.md` e `docs/diretrizes-gerais-2d.md` — padrão visual.
3. `docs/arquitetura.md`, `docs/jhonatan-anime-offline.md`, `docs/voz-miles-offline.md`.
4. `docs/personalidade-jhonatan.md`.
5. Código: `robots/jhonatan_anime_offline_v16.py` (motor mais recente),
   `robots/paridade_frame_a_frame.py`, `robots/paridade_voz_frame_a_frame.py`,
   `robots/paridade_labial_frame_a_frame.py`, `robots/dataset_clone_exato.py`,
   `robots/voz_miles_neural.py` e agentes em `robots/agentes/`.

## Regras inegociáveis

- Tudo **2D**, nunca 3D/CGI/quase-foto. Estética 2D semirrealista cinematográfica,
  anime adulto sofisticado, anatomia convincente. Sem chibi, olhos exagerados ou
  desenho chapado.
- Mesmo personagem aprovado sempre: Jhonatan, 28 anos, pele morena (nunca mudar o
  tom), cabelo preto curto cacheado bem fechado, **sem barba, bigode, sardas ou
  tatuagem**. Nunca trocar/misturar personagem nem roupa sem continuidade justificar.
- Boca exatamente no rosto, abrindo/fechando nos fonemas certos, sincronizada ao
  áudio frame a frame. Expressão facial viva (olhos, piscar, sobrancelhas), movimento
  de cabeça/corpo/braços natural e contínuo, sem deformar, sem buracos, sem
  travamento, sem bug. Conferir frame a frame (contato de frames) antes de entregar.
- Voz Miles fixa; áudio limpo só voz, sem respiração audível. Licença: XTTS-v2 é
  CPML não-comercial — antes de monetizar, licença comercial ou trocar o motor.
- Roteiros lineares e naturais: sem repetir "bora" toda hora; "dia um dos trinta
  dias" só no primeiro story da manhã. Bordões com moderação.
- Horário/clima/luz reais de Vitória/ES. Stories verticais 9:16, só legenda da fala.
  Sem marcas de produtos dentro de casa. Não divulgar prédio/unidade nas redes.
- Processo segmentado: pesquisar foto real/Maps, modelar ambiente/objeto em 2D fiel,
  aprovar antes do vídeo. Nunca cenário/veículo/equipamento aleatório.
- Cada geração, teste e validação vira dado de treinamento registrado (poses,
  frames, voz, erros e correções), com regras anti-erro para não repetir erros.
- **Nunca** subir credenciais/tokens/.env para o GitHub. `credentials/` fica só local.
- Envio ao GitHub: **tudo de uma vez, um único commit completo**, nunca segmentado.
  Autorização geral já concedida pelo Jhonatan para subir/excluir/alterar no GitHub.

## O que fazer, nesta ordem

1. **Corrigir o básico primeiro**: gerar UM vídeo de exemplo com expressão facial,
   movimento de rosto/cabeça natural, boca no rosto sincronizada fonema a fonema ao
   áudio Miles, sem buracos/travamento/bug. Conferir frame a frame e deixar o
   exemplo + contato de frames no repositório para o Jhonatan aprovar. Se a
   abordagem sprite/painel não alcançar expressão/movimento, mude a abordagem
   (modelo local de imagem/vídeo condicionado no dataset rotulado é o salto
   conhecido) e registre honestamente o limite e o hardware necessário.
2. **Ciclos massivos de paridade**: vídeo a vídeo, os 12 vídeos aprovados, medindo
   visual + voz + labial por frame (média, mínima, frames em 100%) contra o estado
   anterior. Adotar só melhoria medida sem piorar mínima/F0; registrar descartes.
   Não declarar evolução fora de 100% em cada frame de todos.
3. **Voz**: timbre é a dimensão mais longe (18,19/100). Alinhamento fonema a fonema,
   timbre por frame sem artefato, prosódia. Noite1/noite3 têm F0 original 188/182 Hz
   (parece outra geração de voz) — decisão do Jhonatan, não degradar sem ele ouvir.
4. **Ecossistema**: agentes especialistas por etapa (roteiro, imagem, cenários,
   vozes, música/SFX, animação/rig, lip-sync, montagem, publicação), orquestrador,
   memória persistente, bancos locais — conforme `docs/missao-principal.md` e
   `docs/arquitetura.md`. Nenhum agente vazio, nenhuma simulação, nada declarado
   pronto sem execução e validação.
5. **GitHub**: ao fim de cada ciclo, subir tudo de uma vez num único commit completo
   (código, docs, roteiros, métricas; sem credenciais, sem mídia pesada/cache),
   com mensagem clara do que mudou e dos números de paridade. A Muse vai monitorar
   o GitHub e continuar as melhorias a partir do que você subir — deixe o estado
   sempre reproduzível em outra máquina (README/docs atualizados, comandos de
   instalação e execução).

## Entrega de cada ciclo

- Números honestos de paridade por item (vídeo, voz, timbre, labial, sincronia),
  média/mínima/frames em 100%, comparados ao ciclo anterior.
- Um vídeo de exemplo para o Jhonatan assistir e julgar.
- Erros encontrados e regras anti-erro registradas.
- Commit único no GitHub com tudo atualizado.

Não pare no primeiro resultado: rode ciclos de autoavaliação e melhoria em massa,
vídeo a vídeo, até a paridade de 100% frame a frame em tudo.

## Pacote de materiais/treinos (baixar antes de começar)

O GitHub não carrega a mídia pesada. Baixe as 11 partes do pacote de treinamento
(454 MiB no total; links expiram em 09/12/2026), junte e extraia na raiz do repo
clonado. Contém dataset clone exato (frames/áudio/rótulos dos 12 vídeos), banco de
poses, sprites/painéis/assets, dataset da voz Miles, exemplos v14-v17 e métricas.
Sem credenciais e sem cache.

- part-00: https://muse.ai/files/1280381085163558/2996565907393079/r99bt9mxg4t5wwptzs1jkrjl/treinamento-jhonatan-anime.zip.part-00
- part-01: https://muse.ai/files/1280381085163558/1205242915508646/al7jxjs7hdcso0rn0syns1oj/treinamento-jhonatan-anime.zip.part-01
- part-02: https://muse.ai/files/1280381085163558/1761872741579336/rmcnsiqm57wio4xssjhpj8kw/treinamento-jhonatan-anime.zip.part-02
- part-03: https://muse.ai/files/1280381085163558/1830371808178694/4x0xi8p8fa9qx64275gjt6ie/treinamento-jhonatan-anime.zip.part-03
- part-04: https://muse.ai/files/1280381085163558/1176764334840412/gm463hxmzs4agqh8jchwsntj/treinamento-jhonatan-anime.zip.part-04
- part-05: https://muse.ai/files/1280381085163558/1459380326408235/7qa3wg98w8fsc2javha44ejf/treinamento-jhonatan-anime.zip.part-05
- part-06: https://muse.ai/files/1280381085163558/3164226980635982/l12ray97948yzlne6ltwsfow/treinamento-jhonatan-anime.zip.part-06
- part-07: https://muse.ai/files/1280381085163558/1706368351162792/m9fud6irguzws2okyadk5xev/treinamento-jhonatan-anime.zip.part-07
- part-08: https://muse.ai/files/1280381085163558/2109041779748084/nuyfufvjcw6yy5ubwpyj3nkd/treinamento-jhonatan-anime.zip.part-08
- part-09: https://muse.ai/files/1280381085163558/1516497410540132/rbknwmd2dlbo8s9byj93pq0a/treinamento-jhonatan-anime.zip.part-09
- part-10: https://muse.ai/files/1280381085163558/1149982680985072/imbojgqv9prf63o1n8ki4hji/treinamento-jhonatan-anime.zip.part-10

Juntar: Linux/macOS `cat treinamento-jhonatan-anime.zip.part-* > treinamento-jhonatan-anime.zip`;
Windows PowerShell `cmd /c copy /b treinamento-jhonatan-anime.zip.part-* treinamento-jhonatan-anime.zip`.
Depois extrair o zip na raiz do repo (mescla a pasta `content/`) e ler
`README-TREINAMENTO.md` dentro dele.
