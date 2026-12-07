# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-apresentacao-praia-2d-mais-lon-0-4fbec1ca-2947-4925-ac5e-0bb038ce294b.mp4`
- Recriado: `content/jhonatan-anime-offline/recriacao-apresentacao-ciclo.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 69.6 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 36.1 |
| Audio (F0/RMS/voz) | 62.6 |
| **Geral** | **55.8** |

## Medidas

- Duracao: 10.0s vs 20.667s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.2573, histograma 0.5172, MAE 72.16
- Audio original: F0 124.0 Hz, RMS -14.31 dBFS, vozeado 0.7981
- Audio recriado: F0 134.5 Hz, RMS -20.73 dBFS, vozeado 0.7345

## Defeitos provaveis

- Duracao divergente: original 10.0s vs recriado 20.667s (razao 0.48) - ritmo/roteiro nao correspondem; amostras relativas nao alinham a mesma acao.
- SSIM medio baixo (0.257): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.517): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Pior amostra #0 (posicao 5%, SSIM 0.122): conferir esse trecho quadro a quadro primeiro.
- Volume RMS difere 6.4 dB (-14.31 vs -20.73 dBFS).

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
