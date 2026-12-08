# Jhonatan Anime offline

Comando: `python3 robots/jhonatan_anime_offline.py --texto "..." --cenario orla --saida content/jhonatan-anime-offline/video.mp4`

Usa ficha e cenários aprovados, recorte/composição determinística, movimento de respiração/zoom, boca por amplitude e Piper local. Sem rede, token ou cota.

Limite real: com uma ficha estática não cria poses/ações novas nem lip-sync facial no nível da geração em nuvem. Para isso precisa de sprites/poses aprovadas ou modelo local de imagem/vídeo no notebook. Não declarar equivalência total sem aprovação visual do usuário.

## v2 multi-cena
`python3 robots/jhonatan_anime_offline_v2.py --saida content/jhonatan-anime-offline/apresentacao-30-dias-offline.mp4`
7 segmentos, Piper por segmento, legenda sincronizada, crossfade sem misturar legenda, poses inteiro/medio/close + B-roll aprovado academia/almoco/cafe/noite, boca por amplitude. Evidencia: apresentacao-30-dias-offline.mp4 720x1280 24fps ~34s.
Limite: voz Piper nao e Miles; sem pose/acao nova nem lip-sync facial real sem sprites/modelo local.

## v3 rig por partes
`python3 robots/jhonatan_anime_offline_v3.py --saida content/jhonatan-anime-offline/apresentacao-v3.mp4`
Rig deterministico da ficha aprovada: cabeca/tronco/bracos recortados com mascaras
(braco = so pixels de pele; manga redesenhada sobre a junta; inpaint onde a mao
sai de cima da calca), gestos acenar/apontar/aberto/balanco/repouso, piscar,
lip-sync por visemas pt-BR (grafema->visema, parametros interpolados, encaixe no
inicio/fim real da fala + amplitude; pausa volta ao sorriso da ficha), parallax
de cenario, camera zoom/pan, sombra de contato, legenda karaoke, B-roll aprovado.
Voz: voz_miles.py existente (fallback Piper). Frames de conferencia em
`<saida>.frames/`. Evidencia: apresentacao-v3.mp4 720x1280 24fps, 9 segmentos.
Limite: recorte animado de 1 ficha - nao inventa pose/roupa/cenario/acao nova
(andar, pegar objeto, virar), boca desenhada sobre o sorriso, mao nao muda de
forma. Nao e equivalente a geracao em nuvem.

## Voz neural Miles (XTTS) no v3
`python3 robots/jhonatan_anime_offline_v3.py --voz neural --roteiro <roteiro.json> --saida content/jhonatan-anime-offline/video.mp4`
`--voz piper` e o padrao (comportamento anterior: voz_miles.py/Piper local);
`--voz neural` sintetiza todos os segmentos em lote com o clone XTTS da
Miles (`robots/voz_miles_neural.py --lote <json>`, tambem usavel sozinho):
o modelo carrega uma vez por lote e cada texto entra em cache em
`content/voz-miles-cache/` (chave = hash de texto exato + conteudo das
referencias `content/voz-miles-dataset/wavs/` + modelo/idioma), entao
re-renderizar o mesmo roteiro nao regera audio. Se o XTTS falhar, o render
para -- nao ha fallback silencioso p/ outra voz.
Limites: XTTS roda em CPU no venv `~/workspace/.venv-clone-voz`, ~4,5 min
por frase nova de ~12 s nesta VM (carga do modelo inclusa; lote amortiza a
carga, cache zera o custo). Licenca XTTS-v2 = CPML, uso nao-comercial --
p/ monetizar, confirmar licenca comercial com a Coqui ou trocar o motor.
Identidade da voz so o usuario aprova ouvindo; nao declarar identica sem isso.
Evidencia: `recriacao-story1-neural.mp4` (Story 1, cenario cozinha -- nao ha
quarto em CENARIOS -- pose medio, gesto acenar) + roteiro
`recriacao-story1-neural.roteiro.json` ao lado. Medido em 07/12/2026:
720x1280 24fps, 10,17 s; lote XTTS 239,9 s na 1a vez e re-render com cache
em 37 s (audio reutilizado, lote 0,0 s); F0 mediano do audio gerado
109,1 Hz vs 128,2 Hz do story1.wav e 126,0 Hz da voz-aprovada.wav
(~15% mais grave nesta frase -- identidade pendente de aprovacao do usuario
ouvindo, nao declarar identica).

## Banco de poses + autoavaliacao quantitativa
`python3 robots/extrair_banco_poses.py` -> `content/jhonatan-anime-offline/banco-poses/`
(12 videos aprovados x 10 frames a 1/s = 120 frames + `indice.json` com
video/tempo/arquivo e metadados ffprobe): stories 1-6 da manha (arquivos
canonicos da memoria-jhonatan-anime), orla v6, treino opcao 2 (identificacao
inferida pela ordem json->mp4, registrada no indice), apresentacao praia mais
longa e do-zero story 1-3. Todos 10s/24fps; 720x1280 (do-zero 1080x1920).
Limite: frame de video aprovado NAO e sprite limpo - sem canal alfa, com
cenario/legenda fundidos; e referencia de pose/cenario/roupa e alvo de
comparacao, nao recorte reutilizavel direto.

`python3 robots/autoavaliar_recriacao.py ORIGINAL.mp4 RECRIADO.mp4 --saida-prefixo <prefixo>`
gera `<prefixo>.json` + `<prefixo>.md`: nota 0-100 por dimensao (duracao,
formato, visual, audio, geral) e defeitos provaveis por regra. Visual: 10
amostras em posicoes relativas iguais, SSIM global simples + intersecao de
histogramas RGB + MAE (numpy/PIL, 180x320). Audio: F0 mediano por
autocorrelacao (80-400 Hz), RMS dBFS, fracao vozeada/silencio.
Evidencia 07/12/2026: apresentacao-v3.mp4 vs apresentacao praia aprovada =
geral 53,3 (duracao 42,2 - 56,25s vs 10s; formato 100; visual 32,7 - SSIM
0,173, histograma 0,559; audio 80,4 - F0 132,2 vs 124,0 Hz, 1,11 semitons)
em `content/jhonatan-anime-offline/avaliacao-apresentacao-v3.{json,md}`;
sanidade story1 vs ele mesmo = 100 em tudo (SSIM/histograma 1,0, MAE 0) em
`avaliacao-sanidade-story1.{json,md}`.
Limite: mede semelhanca global de quadro/paleta e voz grossa; NAO valida
identidade, cabelo, roupa, lip-sync, legenda nem acao. Nota nao substitui
conferencia visual nem aprovacao do usuario.

## Ciclo recriacao Story 1 (07/12/2026)
- Cenario `quarto` (asset aprovado) adicionado ao v3.
- v1 cozinha/medio/acenar: geral 65,0 (visual 42,0; audio 64,9; F0 108,1 vs 128,0 Hz).
- v2 quarto/medio/acenar: geral 62,1 (visual 35,6). Defeito: janela do asset mostra noite, viola manha nublada do original.
- v3 quarto/close/repouso (enquadramento selfie do original): geral 63,0 (visual 37,7).
- Gargalos: pose/enquadramento/cenario e F0 do clone ~2,9 semitons abaixo. Nao identico; aprovacao do usuario pendente.

## Ciclo massivo 2 (07/12/2026)
- Janela manha: assets/quarto-manha.webp (vidro luminancia 55->203, resto intacto), cenario quarto_manha.
- Pose selfie (altura 2,30H) + legenda faixa translucida + fundo_x/y/zoom por segmento no v3.
- F0 clone: +2,9 semitons rubberband formant preserved padrao em voz_miles_neural.py (cache 2 camadas); 108,1->127,5 Hz, duracao identica.
- Sprites alfa: sprites-alfa/ (inteiro/base/cabeca/bracos/mangas RGBA + indice.json).
- Recriacoes autoavaliadas (visual/audio/geral): story1-v4 neural 53,4/81,1/74,1 (antes 37,7/64,9/63,0); story2 45,2/64,1/62,6; story3 44,0/61,0/62,2; story4 40,1/88,4/66,1; story5 56,4/69,8/69,8; story6 54,8/60,4/65,6; apresentacao 36,1/62,6/55,8 (antes v3 32,7/80,4/53,3, roteiros diferentes). Stories 2-6/apresentacao com voz Piper neste ciclo (neural = XTTS ~4min/frase nova); duracoes 6,3-7,3s vs 10s originais.
- Ainda nao identico: sem pose/acao nova (cozinhar/comer/sentar areia), roupa apresentacao difere (ficha azul vs regata), lip-sync desenhado. Aprovacao do usuario pendente.

## Ciclo massivo 3 (07/12/2026) - stories 2-6 + apresentacao neural 10s
- Voz neural XTTS em lote p/ stories 2-6 e apresentacao (cache; lote 1023s
  na 1a vez). Correcao de F0 virou ADAPTATIVA por frase (mede o bruto e
  corrige p/ ~128 Hz, quantizada 0,5 semitom): a fixa +2,9 estourou
  (F0 152-165 Hz); adaptativa entregou 125,7-131,9 Hz nas 6 frases.
- Render v3: duracao_alvo por segmento (stories 10,0s; story3 10,6s e
  apresentacao 10,8s pela fala), legenda "original" (rodape pequeno c/
  sombra, sem faixa), desloc_x/escala por segmento, fundo sem a borda do
  asset, boca menor c/ labios, gestos cozinhar/segurar, props 2D da acao
  (panela/vapor, bule despejando, frigideira c/ ovos, prato+caneca,
  halter, areia), roupa regata_preta (recolore azul->preto, apaga mangas/
  ombros, gola cavada) p/ apresentacao, cache de rotacao quantizada
  (render ~40s/video c/ voz em cache).
- Autoavaliador: metrica de movimento (diff media entre amostras) e
  geral_estrito (visual 45% + movimento 25% + audio 20% + duracao 10%;
  formato fora p/ nao inflar).
- Notas ciclo2 (visual/audio/movimento/geral_estrito): story2
  45,7/86,5/39,3/57,7; story3 49,4/80,9/49,3/60,5; story4
  41,7/66,1/52,4/55,1; story5 54,3/87,7/38,9/61,7; story6
  52,4/87,8/55,7/65,1; apresentacao 42,3/44,1/54,2/51,0. Antes (Piper,
  6,3-7,3s, geral antiga): 62,6/62,2/66,1/69,8/65,6/55,8.
- Evidencia em content/jhonatan-anime-offline/ciclo2/ (videos, avaliacoes,
  contato-ciclo2.jpg, roteiros). Ainda NAO identico: personagem frontal de
  1 ficha (original e 3/4 executando a acao), props desenhados simples,
  lip-sync desenhado, movimento 39-56/100. Aprovacao do usuario pendente.

## v4 rigido anti-deformacao (ciclo3, 07/12/2026)
`robots/jhonatan_anime_offline_v4.py`: personagem em peca unica rigida
(sem girar braco/cabeca/base, sem warp, sem props, sem recolorir roupa),
boca nitida supersample 4x sobre pele clonada (sem blur do v3), lip-sync
visema+amplitude com fechamento em pausa/MBP, piscar clonado, vida por
balanco/respiracao do corpo inteiro + camera/parallax. Evidencia em
`content/jhonatan-anime-offline/ciclo3/` (story6 7,4s, apresentacao
10,8s, contato, avaliacoes). Prova: boca aberta altera 0,278% dos
pixels do sprite, so na bbox da boca. Limite: frontal limpo; pose 3/4
real exige sprites aprovadas novas ou modelo local. Nada de 3D.

## v5 poses 3/4 keyframes (ciclo4, 07/12/2026)
`robots/jhonatan_anime_offline_v5.py`: 4 sprites 3/4 geradas por imagem
(autorizado) da ficha aprovada em `content/jhonatan-anime-offline/poses-3-4/`
(falando/gesticulando, caminhando regata, sentado regata, cozinhando),
recorte por fundo branco conectado a borda, personagem INTEIRO sem cortar
membro/warp. Rig por keyframes de pose (crossfade ease 0,45s), balanco/
respiracao/micro-bob na enfase, aproximacao a camera opcional. Boca de
perfil pequena: labio inferior desce <=0,35% da altura, interior fino,
sem elipse/dentes desenhados; pausa = boca original. Piscar linha fina.
Evidencia ciclo4/: story6-v5 7,4s (falando, quarto_manha, aproximando) e
apresentacao-v5 10,8s (sentado->caminhando, orla), contato, zoom-boca.
Autoavaliacao estrito: story6 48,1 (visual 34,1/movimento 37,6/audio 74,0;
v4 52,4) e apresentacao 48,1 (30,5/63,9/44,1; v4 46,1). Sem deformacao
nos frames, mas movimento/enquadramento ainda longe do original selfie/
acao continua; poses geradas tem sardas/barba rala nao existentes na ficha
(desvio a corrigir/aprovar). Proximo: poses sem sardas/barba, mais
keyframes por acao (andar/cozinhar/comer), enquadramento selfie 3/4.

## CRITERIO CLONE EXATO + dataset frame a frame (07/12/2026 ~14:23)
Ordem do Jhonatan: so conta evolucao com clone exato de cada video
aprovado/publicado gerado pela IA da Muse -- mesma voz/audio/detalhes,
paridade 100% em CADA frame (200-300 frames/video), em TODOS os videos.
Fora disso, nao evoluiu; nota agregada que esconda distancia e inadequada.
- Inventario confirmado no disco: 12 videos (noite1-3 do-zero 1080x1920,
  story1-6 manha, orla v6, treino opcao 2, apresentacao; demais 720x1280),
  todos 240 frames/24fps/10s = 2.880 frames.
- `robots/dataset_clone_exato.py` extrai TODOS os frames + audio.wav +
  manifesto.json por video (tempo, RMS/pico do audio no intervalo do
  frame, movimento vs anterior, cor media, transcricao) em
  `content/jhonatan-anime-offline/dataset-clone-exato/` (358 MB,
  inventario.json). Extrair frame e alvo/dataset, NAO e gerar: reencodar
  esses frames seria copia, nao sistema nem evolucao.
- `robots/paridade_frame_a_frame.py`: paridade por frame correspondente
  (0,5 SSIM + 0,3 histograma + 0,2 MAE, 180x320; 100 so identico),
  media/minima/mediana, frames >=99,9/95/90, piores frames, audio
  (duracao/F0/RMS/correlacao de envelope por frame). Sanidade original
  vs ele mesmo: 100,0 media/minima, 240/240 frames em 100.
- Paridade das recriacoes existentes (media/minima; frames em 100):
  story1-v4 56,6/49,0 0/240; story2-ciclo2 50,8/34,1 0/240;
  story3 54,1/48,0 0/240; story4 47,6/37,6 0/240; story5 57,9/46,8
  0/240; story6-ciclo2 56,7/41,0 0/240; story6-v5 42,1/30,2 0/240;
  apresentacao-ciclo2 48,0/42,0 0/240; apresentacao-v5 38,0/34,5 0/240.
  Conclusao pelo criterio: NAO evoluiu; longe (media ~38-58/100).
- Poses v6 limpas: 4 folhas geradas por imagem da ficha com pele limpa
  (a ficha tem sardas no nariz -- origem das sardas nas poses v5; pedir
  "sem sardas/barba" explicitamente), 16 sprites alfa em
  `poses-v6/sprites/` (selfie falando x4, caminhando x4, cozinhando/
  comendo x4, sentado/treino x4; regata preta sem marca). Fatiamento por
  faixas brancas reais (quadrante exato cortava cabecas do treino).
- Motor v6 (`robots/jhonatan_anime_offline_v6.py`, sprites inteiras, sem
  warp/corte, boca frontal pequena, duracao_alvo 10s): story6-v6
  50,0/34,0 0/240; apresentacao-v6 39,7/36,2 0/240. Lado a lado em
  ciclo5/lado-a-lado-*.jpg revelou erro de enquadramento: story6 original
  comeca corpo inteiro no quarto e aproxima p/ selfie; apresentacao
  original e selfie sentado fechado na praia o tempo todo (regata GYM,
  legenda em caixinha branca por frase). v6b corrigindo enquadramento:
  story6 46,0/35,8 (piorou -- fundo nao casa), apresentacao 40,4/34,5.
  Regra anti-erro nova: analisar trajetoria de enquadramento/camera do
  dataset frame a frame ANTES de renderizar; pose certa com
  enquadramento errado continua longe.
- Proximo salto concreto: rotular o dataset por video (enquadramento,
  pose, cenario, legenda por frame) e gerar sprites/cenarios fiéis a
  cada plano aprovado; sem isso, sprite generica nao chega a 100%.
  Alternativa real p/ identidade frame a frame: modelo local de
  imagem/video no notebook dele treinado/condicionado neste dataset.

## Ciclo6: rotulos + v7 plano a plano + envelope de voz (07/12/2026)
- `robots/rotular_dataset_clone_exato.py`: 12 videos x 240 = 2.880 frames
  rotulados por plano/segmento (enquadramento, pose, cenario, roupa,
  legenda estilo/texto, camera, luz) + audio/movimento/cor medidos por
  frame em `dataset-clone-exato/<video>/rotulos.json`; resumo em
  `rotulos-resumo.{json,md}`, folha de contato `contato-originais.jpg`.
  Achados: noite1/story1/story5/story6 comecam abertos e fecham em selfie
  (push-in); treino tem cortes ~frames 130/173; apresentacao e selfie
  sentado na areia o tempo todo; orla/treino regata AZUL-marinho (nao
  preta); legenda faixa so stories manha, rodape noite/orla/treino,
  caixinha branca apresentacao.
- Assets novos 2D gerados (imagem autorizada, sem personagem):
  `assets-ciclo6/` orla-noite-ponte e praia-areia-dia. Regata preta das
  sprites recolorida p/ azul-marinho no motor (faixa do tronco, sem tocar
  pele/cabelo) p/ orla/treino.
- Motor v7 (`robots/jhonatan_anime_offline_v7.py`): keyframes de
  enquadramento por plano (altura/topo/x/fundo interpolados), legenda por
  estilo do aprovado com frases por tempo, audio externo casado em
  envelope. Travas: sprite inteira, sem warp/corte de membro, 2D.
- Paridade v7 (media/minima, frames em 100; antes = melhor ciclo anterior):
  story1 47,1/43,4 0/240 (antes 56,6); story2 50,8/37,6 0/240 (50,8);
  story3 45,2/40,9 0/240 (54,1); story4 43,9/33,3 0/240 (47,6);
  story5 52,3/42,3 0/240 (57,9); story6 51,1/33,9 -> v7b 51,8/42,9 0/240
  (antes 46,0); apresentacao 44,4/40,8 -> v7b 44,6/41,4 0/240 (antes 40,4).
  Ou seja: plano a plano ajudou story6/apresentacao, PIOROU story1/3/4/5
  vs rig frontal da ficha -- sprite frontal centrada nao casa com o 3/4
  inclinado do original, pose segurando_prato errada no inicio, crossfade
  longo gera fantasma (reduzido p/ 0,2s). Pelo criterio 100%/frame em
  todos: NAO evoluiu; 0/240 em todas as recriacoes.
- Regras anti-erro novas: nao usar sprite com objeto (prato) onde o
  original esta de maos livres; crossfade entre poses muito diferentes
  = sobreposicao/fantasma, manter curto ou trocar pose parecida; fundo
  certo com personagem frontal centrado continua longe do 3/4 original.
- Proximo salto real: sprites 3/4 inclinadas por plano (selfie com braco
  estendido, sentado joelhos dobrados, perfil cozinhando) geradas da
  ficha limpa, ou modelo local imagem/video no notebook dele condicionado
  neste dataset rotulado. Sprite generica frontal nao chega a 100%.

## Ciclo7: poses 3/4 v8 + 12 videos medidos (07/12/2026)
- Poses v8: 16 sprites 3/4 inclinadas da ficha limpa em
  `content/jhonatan-anime-offline/poses-v8/` (selfie braco estendido
  repouso/gesto/acena/aponta, corpo inteiro, costas, perfil
  cozinhando/despejando, sentado cama prato+caneca, sentado areia
  joelhos, caminhando 3/4/perfil regata, regata acena, rosca/polia/
  supino perfil) + indice.json boca/olho/escala. Desvios: aponta e so
  polegar; sentado_cama sem pes; sentado_areia mais frontal; perfil
  cozinhando segura panela no ar.
- Motor v8 (`robots/jhonatan_anime_offline_v8.py`): sprites v8 por
  indice (fallback v6), crossfade 0,12s ou corte seco por chave,
  faixa legenda fonte 30 em 0,66H, giro leve corpo inteiro opcional.
  Roteiros dos 12 em `ciclo7/roteiros/`, render+paridade em
  `robots/ciclo7_render_paridade.py`, evidencias em `ciclo7/`
  (recriacao-<id>-v8.mp4, paridade-<id>.json,
  resumo-paridade-v8.json, lado-a-lado-v8.jpg).
- Paridade v8 media/minima, frames em 100 (antes v7): noite1
  43,2/35,9 0/240 (1a medicao); noite2 41,2/32,6 0/240; noite3
  44,6/38,0 0/240; story1 53,4/47,5 0/240 (47,1, melhorou; melhor
  anterior 56,6); story2 48,7/36,8 0/240 (50,8, piorou); story3
  46,9/44,9 0/240 (45,2); story4 44,4/36,3 0/240 (43,9); story5
  52,4/46,0 0/240 (52,3); story6 52,0/39,9 0/240 (51,8); orla
  37,9/25,7 0/240 (1a); treino 45,1/37,6 0/240 (1a); apresentacao
  35,2/31,2 0/240 (44,6, piorou muito c/ sentado_areia_joelhos;
  v8b c/ sentado_repouso v6 = 44,6/41,4, recriacao-apresentacao-v8b.mp4).
  Pelo criterio 100%/frame em todos: NAO evoluiu; 0/240 nos 12.
- Regras anti-erro novas: sprite selfie torso e larga -- altura_frac
  ~0,85-1,05, nao 1,2+ (zoom estoura); sprite sentado joelhos frontal
  nao substitui selfie sentado fechado do original; fundo aprovado
  generico (orla/praia) e o maior gargalo de paridade, nao so a pose.
- Proximo salto real: cenarios fiéis por plano (orla tracking, praia
  areia c/ pessoas, cozinha bancada 1o plano, feira noite) + sprites
  selfie sentado inclinado, ou modelo local imagem/video no notebook
  dele condicionado no dataset rotulado. Sprite generica nao chega a 100%.

## Ciclo8: cenarios por plano + poses v9 + v9 (07/12/2026)
- Cenarios fiéis por plano gerados (imagem autorizada, sem personagem
  principal) em `assets-ciclo8/paineis/`: orla_tracking (calcadao
  mosaico/quiosque/coqueiros/pessoas), areia_pessoas (areia 1o plano,
  guarda-sois/pessoas fundo), orla_noite_feira, orla_noite_ponte (grade
  vermelha/reflexo), cozinha_bancada_ovos e cozinha_bancada_cafe
  (granito 1o plano, escorredor vermelho), academia_ciclo8,
  quarto_ciclo8. Desvios: quarto_ciclo8 tem janela vertical alta (viola
  janelinha do quarto aprovado -- NAO usado; story1/5/6 seguem
  quarto_manha aprovado); academia_ciclo8 cinza piorou o treino
  (45,11->40,0) vs interior Wellness azul aprovado -- revertido p/
  wellness, treino fechou 46,75.
- Poses v9 (`poses-v9/sprites/`, ficha limpa sem sardas/barba):
  selfie_sentado_gym inclinado, sentado_chao_gym pes visiveis,
  aponta_indicador (dedo indicador, corrige polegar v8),
  perfil_cozinhando_v9 (frigideira apoiada no cooktop, corrige panela
  no ar), perfil_despejando_v9 apoiado, caminhando_perfil_v9 regata
  azul, selfie_regata_azul_acena. sentado_cama_prato_v9 NAO usado:
  cama branca/fundo opaco nao recorta (story5 segue sprite v8).
  Fatiamento/alfa em `robots/ciclo8_preparar_assets.py`; limiar de
  fundo branco precisou baixar (min>222, sat<26) -- com 240 sobravam
  manchas brancas opacas atras da cabeca (noite3 caiu p/ 42,86 antes
  da correcao, 48,44 depois). Regra anti-erro: conferir sprite sobre
  fundo escuro antes de renderizar.
- Motor v9 (`robots/jhonatan_anime_offline_v9.py`): cenarios ciclo8 +
  sprites v9 (fallback v8/v6), resto igual v8 (sprite inteira, sem
  warp/corte, 2D). Roteiros `ciclo8/roteiros/`, render+paridade
  `robots/ciclo8_render_paridade.py`, evidencias `ciclo8/`
  (recriacao-<id>-v9.mp4, resumo-paridade-v9.json, lado-a-lado-v9.jpg).
- Paridade v9 media/minima, frames em 100 (antes v8; apresentacao
  antes = v8b 44,55): noite1 43,80/36,07 0/240 (43,21); noite2
  43,84/36,08 0/240 (41,22); noite3 48,44/39,32 0/240 (44,60);
  story1 53,36/47,53 0/240 (53,37); story2 49,27/39,98 0/240
  (48,69); story3 53,79/49,76 0/240 (46,90); story4 50,08/43,83
  0/240 (44,37); story5 52,35/46,02 0/240 (52,36); story6
  52,02/39,90 0/240 (52,02); orla 39,47/28,74 0/240 (37,89);
  treino 46,75/38,69 0/240 (45,11); apresentacao 43,63/40,11 0/240
  (44,55 v8b; 35,19 v8 sentado_joelhos). Cenario por plano ajudou
  cozinha/noite/orla/treino; apresentacao segue abaixo do v8b mesmo
  com selfie sentado inclinado (fundo areia/ceu nao casa pessoas
  proximas do original). Pelo criterio 100%/frame em todos: NAO
  evoluiu; 0/240 nos 12, media 39,5-53,8.
- Proximo salto real: fundo com pessoas proximas/desfocadas p/
  apresentacao, orla tracking com parallax de quiosque/pessoas (pior
  minima 28,74 no fim), quarto/cozinha nos enquadramentos selfie
  originais, ou modelo local imagem/video no notebook dele
  condicionado no dataset rotulado. Sprite+cenario generico nao
  chega a 100%.

## Ciclo9: parallax apresentacao/orla + timbre voz + v10 (07/12/2026)
- Paineis novos 2D gerados (imagem autorizada, sem personagem principal)
  em `assets-ciclo9/paineis/`: areia_proximas (areia 1o plano, pessoas
  proximas desfocadas, guarda-sois, coqueiros/mar) e orla_parallax
  (mosaico, quiosque c/ cocos a direita, pessoas desfocadas, coqueiros,
  ciclovia/mar). Motor v10 (`robots/jhonatan_anime_offline_v10.py`):
  faixa inferior de parallax do mesmo painel ampliada/deslocada mais
  rapido (parallax_frac/zoom/vel/y por chave, gradiente alfa), resto
  igual v9 (sprite inteira, sem warp/corte, 2D, boca visema+amplitude).
  Roteiros `ciclo9/roteiros/`, render+paridade
  `robots/ciclo9_render_paridade.py`, evidencias `ciclo9/`
  (recriacao-<id>-v10.mp4, resumo-paridade-v10.json, lado-a-lado-v10.jpg).
- Apresentacao: painel pessoas proximas + parallax areia/guarda-sois.
  Variantes medidas: 1a 43,04/39,64; sprite menor+fundo baixo 41,46;
  alturas v9 sem parallax 42,16; adotada intermediaria 43,51/39,04 --
  ainda ABAIXO do v9 43,63 e do v8b 44,55, sem esconder. Pessoas ficam
  atras da sprite grande e ceu/coqueiros dominam o fundo.
- Orla: tracking c/ parallax quiosque/pessoas/coqueiros, fundo_x
  0,12->0,90 e parallax_frac 0,30->0,10 (quiosque sai no fim):
  39,47/28,74 -> 40,29/30,00. Variante fundo_x invertido no fim piorou
  (40,02/26,91), descartada. Pior minima segue no fim (frames 233-235).
- Quarto/cozinha selfie: reduzir sprite/zoom (story1/2/4/5/6) PIOROU
  (story1 53,36->51,67; story2 49,27->47,59; story6 52,02->49,57);
  revertido p/ enquadramento v9 respeitando quarto aprovado
  (janelinha alta estreita, cama azul, sem janela atras da cama) e
  cozinha aprovada (cooktop eletrico, escorredor vermelho, sem marcas),
  mantido audio ciclo9. Regra anti-erro: sprite selfie menor nao casa
  com o close original; nao repetir sem medir variante isolada.
- Paridade v10 media/minima, frames em 100 (antes v9): noite1
  43,80/36,05 0/240 (43,80); noite2 43,83/36,09 0/240 (43,84); noite3
  48,44/39,32 0/240 (48,44); story1 53,37/47,53 0/240 (53,36); story2
  49,27/39,98 0/240 (49,27); story3 53,78/49,77 0/240 (53,79); story4
  50,07/43,83 0/240 (50,08); story5 52,35/45,99 0/240 (52,35); story6
  52,02/39,91 0/240 (52,02); orla 40,29/30,00 0/240 (39,47); treino
  46,74/38,70 0/240 (46,75); apresentacao 43,51/39,04 0/240 (43,63;
  v8b 44,55). Pelo criterio 100%/frame em todos: NAO evoluiu; 0/240
  nos 12, media 40,3-53,8.
- Proximo salto real: sprite/fundo integrados por plano (pessoas
  atras dos ombros na apresentacao sem sprite tapar), fim da orla sem
  quiosque no quadro, ou modelo local imagem/video no notebook dele
  condicionado no dataset rotulado. Sprite+cenario generico nao
  chega a 100%.

## Ciclo10: paineis integrados por plano + v11 (07/12/2026)
- Paineis integrados gerados (imagem autorizada, personagem limpo sem
  sardas/barba/bigode/tatuagem, sem texto, 2D) em
  `assets-ciclo10/paineis-integrados/`: apresentacao_integrado (selfie
  sentado areia, pessoas desfocadas atras dos ombros, ceu/coqueiros
  proporcionais), orla_integrado (calcadao mosaico sem quiosque),
  noite_ponte_integrado (grade vermelha/ponte) e folha 3 planos fatiada
  cozinha/quarto/treino_integrado; boca/olho por grounding em
  `indice.json`, preparo em `robots/ciclo10_preparar_assets.py`,
  contato em `assets-ciclo10/contato-paineis-integrados.jpg`.
- Motor v11 (`robots/jhonatan_anime_offline_v11.py`): chave "painel"
  = personagem ja integrado no cenario/escala do plano, zoom/pan suaves
  do painel inteiro, boca visema+amplitude no indice do painel,
  crossfade 0,25s painel<->sprite; sem painel = v10. Roteiros
  `ciclo10/roteiros/`, render+paridade `robots/ciclo10_render_paridade.py`,
  evidencias `ciclo10/` (recriacao-<id>-v11.mp4,
  resumo-paridade-v11.json, lado-a-lado-v11.jpg).
- Painel adotado so onde mediu melhor: apresentacao 43,51->50,50/41,79
  (maior ganho do ciclo; regata preta sem logo vs GYM do original),
  story6 52,02->54,88/39,91, noite1 43,80->46,19/40,14. Painel
  DESCARTADO onde piorou (registrado, revertido p/ sprite v10 + audio
  ciclo10): noite3 45,99, story1 53,19, story2 47,56, story4 46,55,
  story5 49,87, treino 42,15, orla 40,14/28,51 (variante zoom menor
  39,62; painel sem quiosque nao superou sprite+parallax 40,29/30,00,
  fim da orla segue pior minima). Noite2/story3 sem painel, iguais.
- Paridade v11 final media/minima, frames em 100 (antes v10): noite1
  46,19/40,14 0/240; noite2 43,83/36,09 0/240; noite3 48,44/39,32
  0/240; story1 53,37/47,53 0/240; story2 49,27/39,98 0/240; story3
  53,79/49,80 0/240; story4 50,07/43,83 0/240; story5 52,35/45,99
  0/240; story6 54,88/39,91 0/240; orla 40,29/30,00 0/240; treino
  46,74/38,70 0/240; apresentacao 50,50/41,79 0/240. Pelo criterio
  100%/frame em todos: NAO evoluiu; 0/240 nos 12, media 40,3-54,9.
- Regras anti-erro novas: painel integrado so vale medido por plano
  (ganhou apresentacao/story6/noite1, perdeu cozinha/treino/orla/
  noite3/story5); painel estatico com zoom nao substitui acao do plano
  (cozinhar/comer/treinar/andando); conferir boca do painel no contato
  antes de adotar.
- Proximo salto real: paineis integrados em sequencia por acao (varios
  keyframes integrados do mesmo plano, ex. orla andando sem quiosque,
  cozinha executando), ou modelo local imagem/video no notebook dele
  condicionado no dataset rotulado. Painel unico nao chega a 100%.

## Ciclo11: paineis em sequencia por acao + v12 (07/12/2026)
- 4 folhas geradas (imagem autorizada, personagem limpo sem
  sardas/barba, 2D, sem texto) fatiadas em 16 paineis integrados em
  `assets-ciclo11/paineis-sequencia/` (apresentacao gesto/aponta, orla
  passo1/passo2 sem quiosque, cozinha panela/despejando/ovos/selfie,
  treino selfie/rosca/polia/supino, noite gesto/feira/aponta/costas);
  boca por grounding, preparo `robots/ciclo11_preparar_assets.py`,
  contato `assets-ciclo11/contato-paineis-sequencia.jpg`. Desvio:
  garrafa d'agua com rotulo minusculo no painel treino selfie.
- Motor v12 (`robots/jhonatan_anime_offline_v12.py`): varios keyframes
  integrados do mesmo plano, transicao painel->painel curta 0,12s
  (chave "transicao") ou corte seco ("corte") anti-fantasma, boca
  visema+amplitude por painel (costas boca_escala 0). Roteiros
  `ciclo11/roteiros/`, render+paridade `robots/ciclo11_render_paridade.py`,
  evidencias `ciclo11/` (recriacao-<id>-v12.mp4,
  resumo-paridade-v12.json, lado-a-lado-v12.jpg).
- Sequencia adotada so onde mediu melhor: noite3 48,44->52,01/43,46
  (aponta->gesto->costas), story2 49,27->51,93/37,86 (panela->selfie
  cozinha), story4 50,07->51,71/45,28 (sprite ovos + painel selfie;
  painel ovos integral mediu 47,50, descartado), orla 40,29->41,28/
  30,62 (passo1/passo2 alternados sem quiosque; fim segue pior
  minima), noite1 46,19->46,46/39,85, treino 46,74->46,83/36,44
  (cortes selfie/rosca/polia/supino). DESCARTADO/revertido p/ v11
  (registrado): apresentacao sequencia gesto/aponta 48,31 e variante
  aponta-final 49,54 vs integrado unico 50,50; story3 painel
  despejando 49,01 e variante zoom 45,51 vs sprite 53,79; noite2
  painel feira 43,43/zoom 43,48 vs sprite 43,83. Story1/5/6 iguais.
- Paridade v12 final media/minima, frames em 100: noite1 46,46/39,85
  0/240; noite2 43,83/36,09 0/240; noite3 52,01/43,46 0/240; story1
  53,37/47,53 0/240; story2 51,93/37,86 0/240; story3 53,79/49,80
  0/240; story4 51,71/45,28 0/240; story5 52,35/45,99 0/240; story6
  54,88/39,91 0/240; orla 41,28/30,62 0/240; treino 46,83/36,44
  0/240; apresentacao 50,50/41,79 0/240. Media dos 12: 49,14->49,91.
  Pelo criterio 100%/frame em todos: NAO evoluiu; 0/240 nos 12,
  media 41,3-54,9.
- Regras anti-erro novas: sequencia de paineis so vale medida por
  plano (ganhou noite3/cozinha story2-4/orla, perdeu apresentacao/
  story3/noite2); painel de acao com janela clara dominante
  (despejando) nao casa com bancada em 1o plano do original; gesto
  novo nao substitui painel integrado ja medido melhor.
- Proximo salto real: keyframes integrados intermediarios mais
  proximos do plano original (mesma luz/fundo entre keyframes),
  fim da orla, quarto/story5-6 em sequencia, ou modelo local
  imagem/video no notebook dele condicionado no dataset rotulado.
  Painel em sequencia nao chega a 100%.

## Ciclo12: keyframes intermediarios + voz/labial 100% por frame (07/12/2026)
- 4 folhas geradas (imagem autorizada, personagem limpo sem
  sardas/barba, 2D, sem texto) fatiadas em 16 paineis intermediarios
  mesma luz/fundo em `assets-ciclo12/paineis-intermediarios/` (quarto
  story5/6, orla fim + apresentacao, story3 + noite2, story1 + noite1);
  preparo `robots/ciclo12_preparar_assets.py`, contato
  `assets-ciclo12/contato-paineis-intermediarios.jpg`. Desvio: folha
  story1 janela maior que a janelinha aprovada.
- Motor v13 (`robots/jhonatan_anime_offline_v13.py`): paineis ciclo12
  + boca mais responsiva (ataque/release do envelope 0,5/0,22 ->
  0,9/0,7; sincronia abertura x audio media 0,732 -> 0,776, sem
  deformar). Roteiros `ciclo12/roteiros/`, render+paridade
  `robots/ciclo12_render_paridade.py`, evidencias `ciclo12/`.
- Sequencia adotada so onde mediu melhor: noite2 43,83->46,55/41,58
  (feira gesto->repouso mesma luz/fundo), story1 53,37->56,08/46,58
  (corpo->acena quarto). DESCARTADO integral e variante parcial
  (registrado): story5 49,71/51,31, story6 52,90/53,89, orla fim
  39,16/40,40 (fim segue pior minima 30,62), apresentacao
  46,32/49,65, story3 49,85/53,21, noite1 45,96/46,07 -- revertidos
  p/ v12. Paridade v13 final media/minima, frames em 100: noite1
  46,46/39,85 0/240; noite2 46,55/41,58 0/240; noite3 52,01/43,46
  0/240; story1 56,08/46,58 0/240; story2 51,94/37,86 0/240; story3
  53,78/49,80 0/240; story4 51,71/45,29 0/240; story5 52,36/45,99
  0/240; story6 54,89/39,90 0/240; orla 41,28/30,62 0/240; treino
  46,83/36,43 0/240; apresentacao 50,50/41,79 0/240. Media dos 12:
  49,91 -> 50,37. Pelo criterio 100%/frame em todos: NAO evoluiu.
- Movimento labial 100% por frame (adendo Jhonatan): regua
  `robots/paridade_labial_frame_a_frame.py` (abertura/largura/visema
  do motor com audio original vs clone, 240 frames; sanidade original
  vs ele mesmo 100, 240/240; proxy de pixel descartado por saturar).
  Conjunto labial medio 42,2-76,5 (media 55,65), minima 0, frames em
  100 em todas dimensoes 6-76/240 por video. Longe de 100.
  Evidencia `ciclo12/paridade-labial-frame-a-frame.json`.
- Regras anti-erro novas: keyframe intermediario mesma luz/fundo so
  vale medido (ganhou noite2/story1, perdeu quarto story5/6, orla
  fim, apresentacao, story3, noite1); boca responsiva nao substitui
  visema certo no frame certo.
- Proximo salto real: alinhamento fonema a fonema do clone ao audio
  original (visema no frame certo), fim da orla, ou modelo local
  imagem/video no notebook dele condicionado no dataset rotulado.

## Ciclo13: alinhamento fonema/visema + variantes visuais + v14 (07/12/2026)
- Visual: 241 variantes com assets existentes medidas por frame
  (`ciclo13/variantes-visuais.json`); adotadas so media E minima nao
  piores vs v13: orla 41,28->50,33/33,43 (zoom painel +0,42, fundo_x
  0,385, fundo_y 0, passo1 no fim; fim 200-240 media 34,49->38,09),
  apresentacao 50,50->52,24/41,79, story3 53,78->54,62/49,94,
  story5 52,36->54,68/49,02, story6 54,89->56,10/39,99, noite1
  46,46->47,52/42,65. Paineis ciclo12 em retry seguiram perdendo
  (orla_fim, apres_gesto/aponta, noite1_gesto/aponta, story5_gesto),
  descartados com numeros no JSON. Motor v14
  (`robots/jhonatan_anime_offline_v14.py`) = v13 + alinhamento_visema
  por frame do DTW; render+paridade `robots/ciclo13_render_paridade.py`,
  evidencias `ciclo13/` (recriacao-<id>-v14.mp4,
  resumo-paridade-v14.json, lado-a-lado-v14.jpg). Paridade v14
  media/minima frames100: noite1 47,52/42,65 0/240; noite2
  46,55/41,57 0/240; noite3 52,01/43,46 0/240; story1 56,07/46,58
  0/240; story2 51,98/37,86 0/240; story3 54,62/49,94 0/240; story4
  51,70/45,23 0/240; story5 54,68/49,02 0/240; story6 56,10/39,99
  0/240; orla 50,33/33,43 0/240; treino 46,83/36,42 0/240;
  apresentacao 52,24/41,79 0/240. Media dos 12: 50,37->51,72.
  Pelo criterio 100%/frame em todos: NAO evoluiu.
- Labial: regua uniforme ciclo13 conjunto medio 55,65->55,99,
  sincronia recriado 0,773 (`ciclo13/paridade-labial-frame-a-frame.json`).
  Regua alinhada (`robots/paridade_labial_alinhado.py`,
  `ciclo13/paridade-labial-alinhado.json`): visema/largura 100 por
  construcao (mesma linha DTW alvo/motor, registrado, nao inflar),
  abertura media 69,18, conjunto 89,73 -- abertura segue longe e
  frames100 sao em grande parte pausa/fechado coincidente.
- Regras anti-erro novas: zoom/pan fino de painel existente pode
  ganhar mais que painel novo (orla +9,05 sem imagem nova); variante
  so adota com media E minima nao piores; visema alinhado nao e
  landmark da boca original.
- Proximo salto real: keyframes onde media ainda baixa (treino,
  noite2, orla fim), abertura labial pelo envelope original, timbre
  por frame mais forte sem artefato, ou modelo local imagem/video no
  notebook dele condicionado no dataset rotulado.

## Ciclo14 correcao urgente: travado/boca na camisa (07/12/2026 ~17h30)
- ERRO reprovado pelo Jhonatan assistindo orla/story6 v14: "tudo
  travado, nao acontece nada, boca falando na camisa, horrivel".
  Causas: paineis estaticos por segundos (so zoom lento, bob 4px;
  story6 v14 diff medio entre frames 1,29, mediana 0,025, 150/239
  frames quase estaticos) e ancoras de boca erradas em sprites/paineis
  (ex. selfie_sentado_gym na orelha/pescoco, orla_seq baixa, story6_corpo/
  orla_fim/story1_corpo2 nos olhos, perfil fora do rosto).
- REGRA ANTI-ERRO: nota de paridade NAO e qualidade percebida; ganho de
  nota com visual travado nao e evolucao. Boca exatamente no rosto em
  todo sprite/painel (conferir contato com marcadores antes de render;
  costas escala 0), movimento natural continuo (corpo/cabeca/bracos,
  nada estatico por segundos), conferir frames antes de entregar.
- Motor v15 (`robots/jhonatan_anime_offline_v15.py`): ancoras corrigidas
  (contatos `ciclo14/contato-ancoras-boca-{paineis,sprites}.jpg`) +
  bob/sway/pan/zoom continuos corpo/painel inteiro sem deformar.
  Exemplo story6 `ciclo14/exemplo-story6-corrigido-v15.mp4` (720x1280,
  24fps, 10s): diff medio entre frames 1,29->3,94, mediana
  0,025->3,69, frames quase estaticos 150->15/239; boca no rosto nos
  frames conferidos. Aguardando aprovacao do Jhonatan antes de retomar
  ciclo amplo de paridade. Pelo criterio 100%/frame: NAO evoluiu.

## Ciclo15 correcao: buracos/travado/bugado + sincronia boca (07/12/2026 ~18h27-18h30)
- ERRO reprovado pelo Jhonatan no exemplo v15: "cheio de buraco,
  todo travado, bugado"; sincronizacao audio x boca nao funciona e e
  pre-requisito para evoluir. Causas achadas nos frames: troca
  corpo->selfie->painel com crossfade fantasma e salto de escala;
  painel com rosto gigante e faixa preta de legenda cortando o corpo
  no meio; tremida de alta frequencia (senos 5-9 Hz, diff maximo
  20,42 entre frames); ancora da boca do selfie_braco_gesto fora do
  centro (0,44/0,305; centro real medido em zoom 0,484/0,329); alfa
  duro serrilhado; sprite ja vem com sorriso aberto, entao sem
  redesenhar o estado fechado a boca fica aberta na pausa/fonema
  fechado -- sincronia visual nao existe; envelope suavizado atrasa.
- REGRA ANTI-ERRO: um plano limpo por exemplo, sem crossfade
  fantasma/salto de escala; legenda nunca cortando o corpo; movimento
  suave de baixa frequencia (tremida nao e movimento natural); boca
  redesenhada em todos os estados durante a fala (fechada na pausa),
  abertura direto da abertura_efetiva do alinhamento por frame, sem
  suavizacao extra; conferir contato de frames e medir sincronia
  (lag/corr) antes de entregar.
- Motor v16 (`robots/jhonatan_anime_offline_v16.py`): plano unico,
  uma pose, cabeca e mao do gesto inteiras no quadro, push-in lento
  + balanco suave subpixel, alfa com buracos internos preenchidos e
  borda suavizada, boca no centro medido abrindo/fechando por frame,
  legenda so da fala embaixo. Exemplo
  `ciclo15/exemplo-story6-corrigido-v16.mp4` (720x1280, 24fps, 10s,
  voz Miles do ciclo13): contato `ciclo15/contato-frames-v16.jpg`
  conferido, sem buracos/cortes; sincronia medida
  (`ciclo15/sincronia-boca.json`): lag 0 frame, abertura_efetiva x
  RMS do audio corr 0,776, boca visual x abertura corr 0,775, boca
  visual x RMS corr 0,504; diff medio entre frames 0,568 (max 1,26,
  sem tremida). Honesto: ainda e uma pose so com gesto estatico --
  longe de animacao natural e de 100%/frame. NAO evoluiu pelo
  criterio; aguardando aprovacao do Jhonatan.

## Ciclo16 correcao: expressao facial/movimento (07/12/2026 ~18h34)
- ERRO reprovado pelo Jhonatan no exemplo v16: "tudo bugado, fala/
  movimento labial/movimento do rosto ruins, sem expressao facial".
  Diagnostico: v16 era uma pose estatica com boca desenhada; audio
  story6 acabava aos 7,5s (2,5s de silencio estatico). Sprite/painel
  rigido nao alcanca expressao.
- REGRA ANTI-ERRO: exemplo precisa de expressao viva (olhos/piscar/
  sobrancelhas), movimento de cabeca e gesto; conferir contato de
  frames e zoom do rosto antes de entregar; nao declarar corrigido
  sem prova visual.
- Motor v17 (`robots/jhonatan_anime_offline_v17.py`): rig por campo
  de deslocamento suave sobre o sprite aprovado -- cabeca inclina/
  acena/gira em torno do pescoco (mascara suave, sem corte),
  sobrancelhas sobem com a enfase, piscar com palpebra, bochechas
  com o sorriso, mandibula com a abertura, braco do gesto em camada
  girando no cotovelo, boca por visema do alinhamento fonema a
  fonema (fechada em pausa/M/B/P). Exemplo noite2 (fala ativa
  0,54-9,67s) `ciclo16/exemplo-noite2-v17.mp4` (720x1280, 24fps,
  10s): sincronia abertura x RMS corr 0,675, lag 0 frame; angulo da
  cabeca -2,57 a +2,69 graus; diff medio entre frames 1,355 (max
  3,895); contatos `ciclo16/contato-frames-v17.jpg` e
  `contato-rosto-v17.jpg` conferidos. Honesto: ainda e sprite
  deformado com boca desenhada -- longe de animacao natural e de
  100%/frame. NAO evoluiu pelo criterio; aguardando o Jhonatan.

## Ciclo17/18: v18-v19 + portabilidade Windows + labial (07/12/2026)
- Portabilidade: `robots/paridade_frame_a_frame.py` atualizado p/ Windows/Linux
  (`tempfile.TemporaryDirectory`, leitura direta de `dataset-clone-exato/<id>/frames/`
  e `audio.wav` quando caminhos Linux do `inventario.json` nao existem localmente).
  Sanidade `story1` vs ele mesmo = `100.0` (`240/240`); replica `v14` `56.26` vs `56.07`
  (`0.19` de diferenca). `robots/nucleo/hardware.py` detecta RAM no Windows (`15.75 GB`)
  e `robots/nucleo/teste_fase1.py` fecha o SQLite antes de limpar o temp dir.
- Rhubarb Lip Sync v1.14.0 instalado/verificado em `tools/rhubarb/rhubarb.exe`.
- `v18`/`v19` (`robots/jhonatan_anime_offline_v18.py`, `robots/jhonatan_anime_offline_v19.py`):
  correcao da remocao da boca por amostragem das bochechas, cavidade recortada em
  supersampling 4x sem dentes flutuando, palpebra com mascara alfa separada e
  enquadramento ancorado.
- Paridade labial Ciclo 18 (`robots/paridade_labial_frame_a_frame.py --ciclo ciclo18`):
  media do conjunto nos 12 videos subiu `55.99 -> 57.08`, sincronia media `0.773 -> 0.781`
  (noite1 `75.58`, noite2 `61.80`, noite3 `63.40`, story1 `56.97`, story2 `43.59`,
  story3 `58.05`, story4 `54.01`, story5 `64.59`, story6 `65.97`, orla `45.65`,
  treino `50.41`, apresentacao `44.90`).
- **Decisao do Jhonatan (07/12/2026 ~20:21)**: encerrar abordagem de recorte/composicao
  de sprite pronto + boca desenhada por `PIL.ImageDraw` ("Hoje ele recorta e compoe
  sprite pronto; o certo e gerar quadro a quadro").

## Ciclo19: Motor Neural Local Quadro a Quadro v20 (07/12/2026)
- **REGRA ANTI-ERRO PERMANENTE**: proibido recortar/colar sprite pronto ou desenhar
  boca/palpebra geometrica com `PIL.ImageDraw`. Imagens e videos devem ser gerados
  integralmente quadro a quadro via modelos neurais locais.
- **Setup reproduzivel (`robots/instalar_motor_neural_local.py`)**:
  - `OpenVINO GenAI` 2026.5.0 (`CPU` + `GPU` Intel Iris Xe detectados) +
    `OpenVINO/LCM_Dreamshaper_v7-int8-ov` em `models/lcm-dreamshaper-v7-int8-ov/`.
  - `FasterLivePortrait ONNX` (`warmshao/FasterLivePortrait`, `liveportrait_onnx/*.onnx`)
    em `models/liveportrait-onnx/`, rodando `warping_spade.onnx` nativamente em
    `onnxruntime` CPU sem precisar de `nvinfer.dll`.
  - Pesos em `models/` gitignorados; manifesto SHA-256 em `models/manifesto-modelos.json`
    e registro em `robots/nucleo/modelos.py`.
- **Gerador 2D integral (`robots/gerador_neural_2d_local.py`)**:
  - `Text2Image` (`62.01s`, GPU Intel Iris Xe, 6 passos, `512x768 -> 720x1280`):
    `ciclo19/cena-integral-noite2-v20.png`.
  - `Image2Image` (`41.65s`, GPU Intel Iris Xe, 6 passos, `strength=0.35`):
    `ciclo19/cena-i2i-noite2-v20.png` (zero recorte/borda branca; requer base sem
    sardas/barba porque LCM nao usa `negative_prompt`).
- **Motor neural de video v20 (`robots/jhonatan_anime_offline_v20_neural.py`)**:
  - Cena 2D integral limpa de sardas/barba rala -> `appearance_feature_extractor.onnx`
    + `motion_extractor.onnx` -> animacao neural de cabeca (pitch/yaw/roll), piscar
    (`stitching_eye.onnx`) e boca sincronizada ao audio Miles (`stitching_lip.onnx`)
    sintetizada por `warping_spade.onnx` (`512x512`) com fluxo optico denso `DIS`
    entre keyframes neurais e recomposicao sem costura + legenda rodape limpa.
  - **Evidencia `noite2`**: `ciclo19/exemplo-noite2-v20-neural.mp4` (`720x1280`, 24fps,
    10.0s, 240 frames, 64 keyframes neurais, `1303.58s` total em CPU), contatos
    `ciclo19/contato-frames-v20.jpg` e `ciclo19/contato-rosto-v20.jpg` conferidos
    visualmente (boca e palpebras 100% neurais, zero recorte, zero boca desenhada).
  - **Paridade `noite2` (regua oficial `paridade_frame_a_frame.py`)**:
    - `v14` (ciclo13): media `46.55`, minima `41.57`, corr envelope `0.647`.
    - `v20` neural (ciclo19): media **`49.26`** (+2.71), minima **`45.78`** (+4.21),
      corr envelope **`0.776`** (+0.129), F0 `159.8` vs `160.9 Hz`, sincronia boca x audio
      `0.695` (`lag = 0` frames).
- **Limite honesto de hardware (`i5-1135G7 + Iris Xe + 15.75 GB RAM`)**:
  - `warping_spade.onnx` em CPU leva `~6-14s` por keyframe (`~21.7 min` para 1 video de
    10s com 64 keyframes neurais). Para rodar 240/240 frames neurais diretos nos 12 videos
    em tempo de producao e treinar/ajustar LoRA/modelo de video condicionado no
    `dataset-clone-exato` buscando **100% frame a frame**, e necessaria **GPU dedicada
    com >= 8-16 GB VRAM**. Pelo criterio 100%/frame em todos os 12 videos: NAO atingido
    ainda (`0/240` frames em 100%); base neural v20 pronta e reproduzivel.
- **Comandos de reproducao em outra maquina**:
  1. `python -m pip install -r requirements.txt` + `python -m pip install openvino openvino-genai openvino-tokenizers huggingface_hub`
  2. `python tools/rhubarb/baixar_rhubarb.py`
  3. `python robots/instalar_motor_neural_local.py`
  4. `python robots/gerador_neural_2d_local.py --saida content/jhonatan-anime-offline/ciclo19/cena-integral-noite2-v20.png`
  5. `python robots/jhonatan_anime_offline_v20_neural.py --roteiro content/jhonatan-anime-offline/ciclo18/roteiros/noite2.json --saida content/jhonatan-anime-offline/ciclo19/exemplo-noite2-v20-neural.mp4`

## Ciclo20 (parte 1): voz/labial 12/12 + Rhubarb completo + dicionário neural 2D + motor v21 (07/12/2026)
- **Benchmark GPU DirectML (`onnxruntime-directml 1.24.4` na Intel Iris Xe)**:
  - Testado `DmlExecutionProvider` em `warping_spade.onnx`: falhou na inicialização de operadores 3D/GridSample (`MLOperatorAuthorImpl.cpp` erro `0x80004005`) após `74.64s`, caindo em fallback para CPU (`19.35 s/frame` vs `~6-14s` no `onnxruntime 1.32.0`). Revertido para `onnxruntime==1.32.0` (`CPUExecutionProvider`).
- **Correção reproduzível do Rhubarb Lip Sync v1.14.0 no Windows**:
  - `tools/rhubarb/baixar_rhubarb.py`: agora também extrai a pasta `res/` (modelos acústicos/dicionário PocketSphinx exigidos pelo `-r phonetic`; arquivos pesados ignorados no `.gitignore`).
  - `robots/rhubarb_lipsync.py`: passa `-o <arquivo_temp.json>` ao `rhubarb.exe` (no v1.14.0 no Windows, `--quiet` suprimia a saída JSON no `stdout`).
- **Voz & Labial Ciclo 20 (`robots/voz_miles_ciclo20_360.py`)**:
  - **12/12 vídeos adotados**: voz **`46.14 -> 50.74`** (timbre **`35.30 -> 48.09`**, frames100 **`340 -> 369/2880`**); labial **`57.08 -> 59.89`** (frames100 **`469 -> 494/2880`**, sinc **`0.781`**); Rhubarb fonético medido nos 12 (`34.48%` exato / `58.68%` aberto-fechado / `0.292` corr). Ver detalhes em `docs/voz-miles-offline.md`.
- **Dicionário Neural de Visemas & Calibração 2D (`robots/treinar_dicionario_visemas_neural.py`)**:
  - Decodificador SCRFD real em `retinaface_det_static.onnx`: **`143/144`** (`99.3%`) detecções corretas nos 12 vídeos.
  - Extraídos vetores 3D de expressão/pose via `motion_extractor.onnx` agrupados por fonema Rhubarb (`A..H, X`) nos 12 vídeos aprovados (ZERO pixels copiados) -> `ciclo20/dicionario-visemas-neural.json`, descobrindo automaticamente `kps_boca = [0, 4, 5, 15, 17, 19, 20]`.
  - **REGRA ANTI-ERRO (calibração `ciclo20/calibracao-stitching-lip-2d.jpg`)**: no `stitching_lip.onnx`, valores negativos no 2º eixo (`d1 < 0`) borram/apagam o traço dos lábios. Manter `d1 = 0` para abertura nítida vertical (`d0 = -0.78` a `+0.78`) e `d1` positivo moderado (`+0.55..+0.62`) para vogais arredondadas `E`/`F` ("O"/"U").
- **Motor Neural `v21` (`robots/jhonatan_anime_offline_v21_neural.py`)**:
  - Corrige degrau `ab < 0.07` e pulo de sílabas do `v20` usando Rhubarb fonético direto no áudio final + envelope RMS contínuo (ataque `0.88`, release `0.68`, fechado nítido em `A/X`), articulação 2D `stitching_lip` + `delta_exp` dos 12 vídeos, limpeza de buço via kps5 SCRFD, recorte automático de moldura fina de painéis, múltiplas cenas com crossfade suave, keyframes neurais adaptativos (centros de visemas + fechamentos `A/X` + picos + piscadas) e medição de sincronia visual real nos pixels da boca (`corr_visual_boca_audio`).
  - Renderização de validação `noite2` e benchmark multi-vídeo seguem em execução após este push.
