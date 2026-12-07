# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story6-anime2d-1-0-5c0d2649-e756-4a03-9819-c2c1ef4c7133.mp4`
- Recriado: `content/jhonatan-anime-offline/ciclo4/recriacao-story6-v5.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 85.6 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 34.1 |
| Audio (F0/RMS/voz) | 74.0 |
| Movimento (diff. entre amostras) | 37.6 |
| Geral (formula antiga) | 61.0 |
| **Geral estrito (visual+movimento)** | **48.1** |

## Medidas

- Duracao: 10.0s vs 7.333s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.2371, histograma 0.498, MAE 68.9
- Audio original: F0 130.1 Hz, RMS -20.8 dBFS, vozeado 0.3333
- Audio recriado: F0 123.1 Hz, RMS -18.73 dBFS, vozeado 0.5

## Defeitos provaveis

- Duracao divergente: original 10.0s vs recriado 7.333s (razao 0.73) - ritmo/roteiro nao correspondem; amostras relativas nao alinham a mesma acao.
- SSIM medio baixo (0.237): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.498): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Pior amostra #0 (posicao 5%, SSIM 0.115): conferir esse trecho quadro a quadro primeiro.
- Movimento muito menor que o original (diff media 5.8 vs 23.4): animacao quase estatica, sem acao/pose do aprovado.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
