# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-apresentacao-praia-2d-mais-lon-0-4fbec1ca-2947-4925-ac5e-0bb038ce294b.mp4`
- Recriado: `content/jhonatan-anime-offline/apresentacao-v3.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 42.2 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 32.7 |
| Audio (F0/RMS/voz) | 80.4 |
| **Geral** | **53.3** |

## Medidas

- Duracao: 10.0s vs 56.25s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.1727, histograma 0.5588, MAE 73.9
- Audio original: F0 124.0 Hz, RMS -14.31 dBFS, vozeado 0.7981
- Audio recriado: F0 132.2 Hz, RMS -16.31 dBFS, vozeado 0.7432

## Defeitos provaveis

- Duracao divergente: original 10.0s vs recriado 56.25s (razao 0.18) - ritmo/roteiro nao correspondem; amostras relativas nao alinham a mesma acao.
- SSIM medio baixo (0.173): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.559): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Pior amostra #3 (posicao 35%, SSIM 0.085): conferir esse trecho quadro a quadro primeiro.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
