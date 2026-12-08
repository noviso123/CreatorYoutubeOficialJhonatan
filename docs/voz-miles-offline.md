# Voz Miles offline

Comandos (sem rede/cota/credenciais):
- Extrair dataset: `~/workspace/.venv-kokoro/bin/python robots/voz_miles.py --extrair --perfil`
- Sintetizar: `~/workspace/.venv-kokoro/bin/python robots/voz_miles.py --texto "..." --saida saida.wav`
- O gerador `robots/jhonatan_anime_offline_v2.py` ja usa essa voz (fallback Piper).

Dataset em `content/voz-miles-dataset/`: 14 audios extraidos so dos videos/vozes
aprovados (stories 1-6, orla, treino, apresentacao, 3 da noite, voz aprovada e
teste de aprovacao), 133,9s, wavs 22050Hz mono normalizados, `metadata.csv` com
roteiros e `referencia-miles.wav` (118s) pronta para clonagem neural futura.

Perfil medido da Miles: F0 mediana 134,8Hz (p25 119, p75 176,8), centroide
1578Hz, ritmo 10,46 chars/s. Sintese atual: Piper faber local + pitch/tempo/EQ
casados a esse perfil. Teste com frase nova: F0 mediana 134,6Hz, centroide
1407Hz, 7,68s (`teste-clone-miles.wav`).

Limite honesto: NAO e clonagem neural identica. Nesta VM nao ha modelo de
clonagem (XTTS foi apagado a pedido do usuario e a pasta do modelo esta vazia)
e baixar modelo exige rede, proibida nesta tarefa. Para identidade neural e
preciso rodar XTTS/F5 (ou treinar) com `referencia-miles.wav` no notebook ou
autorizar baixar o modelo. Aprovacao final da voz e ouvindo, pelo usuario.

## Paridade de audio por frame (07/12/2026, criterio clone exato)
Medido por robots/paridade_frame_a_frame.py contra os originais:
F0 do clone perto (story6 125,6 vs 125,3 Hz; story2 128,6 vs 128,9),
mas apresentacao 132,0 vs 123,2 Hz e RMS 0,117 vs 0,193 (original bem
mais alto); correlacao de envelope por frame ~0 ou negativa nas
recriacoes (story6 -0,16; apresentacao 0,01) = pausas/ritmo do clone
nao casam com o original, mesmo com F0 certo. Timbre/prosodia seguem
longe; identidade so o Jhonatan aprova ouvindo. Amostra com ganho
+4,4 dB p/ casar RMS da apresentacao:
content/voz-miles-dataset/amostra-apresentacao-ganho.wav (ganho nao
corrige timbre/ritmo). Licenca XTTS-v2 CPML nao-comercial: monetizar
exige licenca comercial ou trocar motor.

## Envelope/pausas/RMS casados por frame (07/12/2026, ciclo6)
`robots/voz_miles_envelope.py`: detecta rajadas de fala no original e no
clone Miles (cache XTTS), reposiciona cada rajada do clone no inicio da
rajada original correspondente, ajusta tempo (rubberband 0,75-1,33, sem
mudar pitch) e ganho p/ RMS da rajada; pausas originais = silencio.
Correlacao de envelope por frame (240) antes -> casado: story1 -0,09 ->
0,26; story2 -0,15 -> 0,10; story3 0,24 -> 0,34; story4 -0,13 -> 0,43;
story5 -0,16 -> 0,51; story6 0,13 -> 0,74; apresentacao 0,05 -> 0,24.
RMS casado perto do original (story6 0,090 vs 0,091; apresentacao 0,159
vs 0,193). F0 casado sobe um pouco (story6 130,9 vs 125,3 Hz;
apresentacao 139,6 vs 123,2) e timbre/prosodia interna seguem longe:
envelope casado nao e identidade. Audios em
content/jhonatan-anime-offline/ciclo6/voz/*-envelope.wav (+ .json).
Licenca XTTS CPML nao-comercial continua valendo.

## Ciclo7: 12 audios envelope + F0 corrigido (07/12/2026)
Sintetizados/cacheados noite1-3/orla/treino (XTTS clone Miles; noite2
1a sintese loop 23,1s descartada e refeita). `voz_miles_envelope.py`
agora corrige pitch pos-envelope (rubberband formant preserved, a
partir do casado original) se F0 desviar >2% do original.
Audios em `content/jhonatan-anime-offline/ciclo7/voz/<id>-envelope.wav`
(+ .json metricas), duracao final = original 10,03s nos 12.
Desvio F0 final <=1,78% nos 12 (antes ate +14% apresentacao, -32%
noite1). Correlacao envelope final: noite1 0,71; noite2 0,40; noite3
0,52; story1 0,28; story2 0,11; story3 0,31; story4 0,43; story5
0,50; story6 0,74; orla 0,19; treino 0,29; apresentacao 0,21.
Limites: noite1/noite3 originais F0 188/182 Hz (outra geracao de voz);
casar exigiu +6,8/+6,3 semitons e timbre degrada -- decisao do
Jhonatan ouvindo (F0 casado vs timbre natural ~128 Hz). RMS final
abaixo do original nos 12 (apresentacao 0,134 vs 0,193). Timbre/
prosodia interna longe; nao declarar identica. Licenca XTTS CPML
nao-comercial continua valendo.

## Ciclo8: modelagem de envelope + RMS final (07/12/2026)
`voz_miles_envelope.py --modelar-envelope`: apos casar rajadas e
corrigir F0, modela o ganho por frame (1/24s) p/ o envelope do
original (razao suavizada limitada 0,4-2,5, silencio onde o original
cala) e normaliza o RMS final ao RMS original (limitador suave tanh
so se pico >0,98). Nao muda pitch nem copia audio; risco de
bombeamento contido pelo teto. Audios em
`content/jhonatan-anime-offline/ciclo8/voz/<id>-envelope.wav`.
Resultado nos 12: RMS final = original (ex. apresentacao 0,1929 vs
0,193; antes 0,134), correlacao de envelope subiu em todos
(story2 0,11->0,35; orla 0,19->0,42; apresentacao 0,21->0,37;
story1 0,28->0,60; noite3 0,52->0,71; story6 0,74->0,78), desvio F0
<=1,78% sem subir F0. Noite1/noite3 seguem F0 188/182 Hz do original
(decisao do Jhonatan pendente). Timbre/prosodia interna longe; nao
declarar identica. Licenca XTTS CPML nao-comercial continua valendo.

## Ciclo9: casamento espectral de timbre (07/12/2026)
`robots/voz_miles_timbre.py`: EQ fase zero por banda (80-10000 Hz,
ganho limitado +-5 dB, forca parcial) casando energia espectral media
do clone ciclo8 (envelope/F0/RMS ja casados) a do original aprovado,
RMS renormalizado ao original. Nao copia audio, nao muda
pitch/duracao/pausas. Audios em `ciclo9/voz/<id>-envelope.wav`,
resumo em `ciclo9/voz/resumo-timbre.json`.
Distancia espectral (dB RMS entre bandas) antes->depois: noite1
2,01->1,31; noite2 2,23->1,33; noite3 1,84->1,33; story1 1,34->0,60;
story2 3,27->2,80 (forca 0,2); story3 3,56->1,91; story4 0,45->0,32;
story5 1,75->0,85; story6 1,15->0,91 (forca 0,3); orla 2,17->1,12;
treino 2,30->2,03 (forca 0,2). Apresentacao: EQ DESCARTADO (qualquer
forca piorava F0 medido 123,9->137,0 Hz e envelope), mantido ciclo8.
Forca reduzida onde EQ forte piorava F0 medido/envelope (story2/6,
treino). RMS final = original (apresentacao 0,1903 vs 0,193, ciclo8).
Noite1/noite3 seguem F0 original 188/182 Hz, decisao do Jhonatan
pendente, sem degradar timbre. Timbre/prosodia internos seguem longe;
EQ espectral nao e identidade, aprovacao ouvindo. Licenca XTTS CPML
nao-comercial continua valendo.

## Ciclo10: prosodia interna por contorno de F0 (07/12/2026)
`robots/voz_miles_prosodia.py`: F0 mediano em janelas de 0,4s do
original e do clone ciclo9 (envelope/F0 medio/RMS/timbre ja casados),
pitch shift suave por janela (rubberband formant preserved, duracao
intacta, teto +-2 semitons, forca 0,6; 0,3 onde a forte piorava),
RMS renormalizado ao original. Nao copia audio, nao muda pausas.
Trava de adocao: so mantem se correlacao do contorno (log F0) subir
sem piorar desvio de F0 mediano >1pp nem envelope >0,02; senao mantem
clone anterior e registra descarte. Bug corrigido no caminho: desvio
0,0% era tratado como ausente e rejeitava noite1.
Audios em `ciclo10/voz/<id>-envelope.wav`, resumo em
`ciclo10/voz/resumo-prosodia.json`. Adotado em 6/12: noite1 contorno
0,454->0,609; noite2 0,478->0,553; story1 -0,163->-0,053; story2
0,055->0,124 (forca 0,3); story3 -0,314->-0,140; story5
0,265->0,356. Descartado em 6/12 por piorar F0 mediano/envelope
(noite3, story4, story6, orla, treino, apresentacao -- apresentacao
contorno subiria -0,066->0,163 mas F0 mediano 123,9->130,9 Hz).
Noite1/noite3 seguem F0 original 188/182 Hz, decisao do Jhonatan
pendente, sem degradar timbre. Timbre/prosodia internos seguem longe;
contorno aproximado nao e identidade, aprovacao ouvindo. Licenca XTTS
CPML nao-comercial continua valendo.

## Ciclo11: prosodia restantes c/ recentragem de F0 (07/12/2026)
`robots/ciclo11_voz_prosodia.py` + `--recentrar` em
`voz_miles_prosodia.py` (shift global suave teto 1,5 semitom p/ F0
mediano voltar ao original apos o contorno por janela). Restantes do
ciclo10 tentados c/ forca 0,3/0,45, teto 1,2, a partir do ciclo9;
trava igual (contorno sobe sem piorar desvio F0 >1pp/envelope >0,02).
Adotado em 2/6: noite3 forca 0,45 contorno 0,574->0,698, desvio F0
0,88%->0,0%; treino forca 0,3 contorno -0,178->-0,160, desvio
0,65%->0,29%. DESCARTADO em 4/6 (mantido ciclo10, registrado em
`ciclo11/voz/resumo-prosodia.json`): story4 contorno caiu
0,202->0,079/0,128 (recentragem corrigiria F0 4,18%->0,3%, mas
contorno piora); story6 desvio F0 piorou 0,56%->1,68/2,08%; orla
contorno caiu 0,058->0,039/0,043; apresentacao desvio F0 piorou
0,57%->4,06/5,28%. Audios finais em `ciclo11/voz/<id>-envelope.wav`
(6 adotados ciclo10 copiados). Noite1/noite3 seguem F0 original
188/182 Hz, decisao do Jhonatan pendente. Timbre/prosodia internos
seguem longe; contorno aproximado nao e identidade, aprovacao
ouvindo. Licenca XTTS CPML nao-comercial continua valendo.

## Ciclo12: paridade de voz 100% por frame + labial (07/12/2026)
Criterio do Jhonatan (~16:09): tudo da voz 100% frame a frame --
tom, volume, pausa/ritmo, timbre, prosodia -- e principalmente audio
E movimento labial 100% em cada frame dos 12 aprovados/publicados.
Regua `robots/paridade_voz_frame_a_frame.py`: 240 frames/video, F0/
tom, RMS/volume, envelope/pausa normalizado, timbre (8 bandas
espectrais) e prosodia (contorno F0 relativo); 100 so identico,
sanidade original vs ele mesmo 100 (240/240). Evidencia
`ciclo12/voz/paridade-voz-frame-a-frame.json`.
Resultado conjunto medio/minima, frames em 100 em todas dimensoes:
noite1 35,94/0 0/240; noite2 33,69/0 11/240; noite3 38,90/1,57
14/240; story1 38,63/0 21/240; story2 39,23/0 49/240; story3
42,82/0 47/240; story4 31,43/0 5/240; story5 37,93/0 25/240;
story6 70,44/0 130/240 (muitos frames de silencio); orla 27,50/0
3/240; treino 26,85/0 7/240; apresentacao 23,04/0 1/240. Media do
conjunto 37,20. Timbre por frame e a dimensao mais longe (medias
0,59-20,63, exceto story6 56,75); frames em 100 sao quase so
silencio coincidente. Longe de 100: NAO evoluiu pelo criterio.
Prosodia restantes (story4/story6/orla/apresentacao) tentados forca
0,15/0,22 teto 0,8 + recentragem (`robots/ciclo12_voz_prosodia.py`):
nenhum adotado (contorno caiu ou desvio F0 piorou; apresentacao
0,57%->5,93/3,49%), mantido ciclo11, registrado em
`ciclo12/voz/resumo-prosodia.json`. Noite1/noite3 F0 188/182 Hz
decisao do Jhonatan pendente, sem degradar timbre. Labial: ver
docs/jhonatan-anime-offline.md ciclo12 (conjunto 42,2-76,5).
Licenca XTTS CPML nao-comercial continua valendo.

## Ciclo13: DTW fonema a fonema + timbre por frame (07/12/2026)
`robots/voz_miles_alinhamento.py`: DTW MFCC clone ciclo12 x original
(banda +-0,4s, regularizado; deslocamento medio 12-66ms), warp WSOLA
do proprio clone (nenhuma amostra do original), EQ espectral variante
no tempo por frame (8 bandas da regua, ganho limitado, fase do clone,
RMS final = original), trava de adocao (conjunto sobe sem piorar
desvio F0 mediano >1pp). Visemas do texto mapeados pelo DTW p/
`ciclo13/voz/alinhamento-<id>.json` (240 frames). Audios
`ciclo13/voz/<id>-envelope.wav`, resumo
`ciclo13/voz/resumo-alinhamento-timbre.json`, regua
`ciclo13/voz/paridade-voz-frame-a-frame.json`.
Resultado conjunto/timbre medios dos 12: 37,20->40,28 e
11,51->18,19; frames100 total 313->317/2880 (quase so silencio).
Adotado 10/12 (EQ 1,0/8dB venceu); DESCARTADO story5 (conjunto
subiria a 42,25 mas desvio F0 0,81%->4,79-6,33%) e apresentacao
(24,02 mas desvio F0 piora 1,05pp), mantido ciclo12. Melhores:
story6 70,44->77,41, story3 42,82->49,81, story1 38,63->43,33.
Piores: apresentacao 23,04, orla 29,40, treino 29,53. Timbre segue
dimensao mais longe fora do story6; EQ/WSOLA forte pode ter artefato
que so a escuta revela. Noite1/noite3 F0 188/182 Hz decisao do
Jhonatan pendente, sem degradar timbre. Labial ver
docs/jhonatan-anime-offline.md ciclo13. Licenca XTTS CPML
nao-comercial continua valendo. Pelo criterio 100%/frame: NAO evoluiu.

## Ciclo14: EQ espectral protegido nos graves (07/12/2026)
`robots/voz_miles_ciclo14_timbre.py`: EQ STFT iterativo com bandas graves
(80-320 Hz) protegidas (teto 0-3 dB) e demais bandas 10-12 dB + envelope
por frame limitado.
- Resultado `paridade_voz_frame_a_frame.py --ciclo ciclo14`:
  conjunto medio **`40.28 -> 43.93`** (+3.65), timbre medio **`18.19 -> 30.55`**
  (+12.36), frames em 100% **`317 -> 324 / 2880`**, **12/12 adotados**.

## Ciclo18: DTW voicing-aware + prosodia + timbre STFT + envelope fino (07/12/2026)
`robots/voz_miles_ciclo18_360.py`: testa bases `ciclo14`, `dtw14` e `dtw12`
com features voicing-aware (MFCC + log-RMS + voicing), ajuste de contorno
F0 (`rubberband formant=preserved` com recentragem, exceto `noite1`/`noite3`),
EQ STFT F0-protegido (3-5 iteracoes) e envelope fino (`+-9/12 dB`) sem
amplificar silencio. Trava: exige ganho > +0.05 sem piorar desvio F0 > 1.0 pp.
- Resultado `paridade_voz_frame_a_frame.py --ciclo ciclo18`:
  - Conjunto medio: **`43.93 -> 46.14`** (+2.21 vs ciclo14; +5.86 vs ciclo13)
  - Timbre medio: **`30.55 -> 35.30`** (+4.75 vs ciclo14; +17.11 vs ciclo13)
  - Frames em 100% (todas dimensoes): **`324 -> 340 / 2880`**
  - Adotados **10/12** (`story2` e `apresentacao` mantidos do ciclo14 por trava).
  - Melhores: `story6` `81.05` (timbre `79.42`, `134/240` em 100%), `story3` `56.33`,
    `story1` `50.44`, `noite3` `47.64`, `noite2` `45.88`.
  - Piores: `apresentacao` `28.59`, `treino` `35.38`, `orla` `38.72` (originais tem
    musica/ambiente continuo onde o clone fica em silencio limpo: `99-135` frames
    `only_orig` sem copiar audio/ruido do original).
  - Audios e alinhamentos em `content/jhonatan-anime-offline/ciclo18/voz/`, resumo
    completo em `resumo-voz-ciclo18.json`. Licenca XTTS CPML nao-comercial continua
    valendo; pelo criterio 100%/frame: NAO atingido ainda.

## Ciclo20: recentragem F0 pós-EQ + prosódia 40 janelas + gate de pausas + Rhubarb fonético (07/12/2026)
- `robots/voz_miles_ciclo20_360.py`:
  - Corrige o gargalo do Ciclo 18 onde candidatos fortes (`story2`, `apresentacao`, `story3`, `story5`, `noite2`) eram bloqueados pela trava de F0 por causa do deslocamento espectral pós-EQ.
  - Aplica bases múltiplas (`c18`, `dtw18`, `dtw14`, `dtw12`) com DTW voicing-aware (`MFCC + log-RMS + voicing*1.5`), contorno F0 em 40 janelas (`ffmpeg rubberband formant=preserved`, exceto `noite1`/`noite3`), EQ STFT 8-bandas F0-protegido (5-7 iterações), gate limpo em caudas de pausa (sem amplificar silêncio nem injetar ruído/música do original) e **recentragem final de F0 pós-EQ** (`noite1`/`noite3` só voltam ao F0 mediano pré-EQ do próprio clone, sem forçar 188/182 Hz).
- **Resultado oficial `paridade_voz_frame_a_frame.py --ciclo ciclo20`**:
  - Sanidade `story1` original vs ele mesmo: **`100.0`** (`240/240`).
  - Conjunto médio (12 vídeos): **`46.14 -> 50.74`** (+4.60 vs Ciclo 18; +10.46 vs Ciclo 13 `40.28`).
  - Timbre espectral médio: **`35.30 -> 48.09`** (+12.79 vs Ciclo 18; +29.90 vs Ciclo 13 `18.19`).
  - Frames em 100% (todas as 5 dimensões no mesmo frame): **`340 -> 369 / 2880`**.
  - **Adotados: 12/12 vídeos** (`story6` atingiu **`83.53`** conj / **`86.22`** timbre / **`135/240`** em 100%; `story3` `59.58`; `story1` `55.28`; `noite2` `51.73`; `noite3` `51.73`; `story5` `48.69`; `story2` `48.26`; `noite1` `46.63`; `orla` `43.05`; `story4` `42.44`; `treino` `40.07`; `apresentacao` `37.90`).
- **Paridade labial `paridade_labial_frame_a_frame.py --ciclo ciclo20`**:
  - Sanidade `story1`: **`100.0`** (`240/240`).
  - Conjunto médio (12 vídeos): **`57.08 -> 59.89`** (+2.81 vs Ciclo 18; +3.90 vs Ciclo 13 `55.99`).
  - Frames em 100%: **`469 -> 494 / 2880`** | Sincronia abertura x áudio recriado: **`0.779 -> 0.781`**.
- **Avaliação fonética real Rhubarb (`-r phonetic`, 24 fps, `ciclo20/voz/paridade-rhubarb-ciclo20.json`)**:
  - Média dos 12 vídeos (original vs clone): acerto exato por visema **`34.48%`** (`noite3` `57.50%`, `story6` `50.42%`), acerto aberto/fechado **`58.68%`** (`noite3` `76.25%`, `story1` `68.33%`), correlação de abertura Rhubarb **`0.292`** (`noite3` `0.611`, `story3` `0.480`, `story6` `0.452`). Nos vídeos com música/ruído alto no original (`orla`, `treino`, `apresentacao`), o Rhubarb do original reage ao fundo musical enquanto o clone permanece voz limpa.
- Resumo completo e descartes registrados em `content/jhonatan-anime-offline/ciclo20/voz/resumo-voz-ciclo20.json`. Licença XTTS CPML não-comercial continua valendo; critério 100%/frame ainda não atingido.
