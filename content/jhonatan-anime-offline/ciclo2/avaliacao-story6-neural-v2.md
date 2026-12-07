# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story6-anime2d-1-0-5c0d2649-e756-4a03-9819-c2c1ef4c7133.mp4`
- Recriado: `content/jhonatan-anime-offline/ciclo2/recriacao-story6-neural-v2.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 100.0 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 52.4 |
| Audio (F0/RMS/voz) | 87.8 |
| Movimento (diff. entre amostras) | 55.7 |
| Geral (formula antiga) | 75.5 |
| **Geral estrito (visual+movimento)** | **65.1** |

## Medidas

- Duracao: 10.0s vs 10.0s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.4834, histograma 0.5839, MAE 50.56
- Audio original: F0 130.1 Hz, RMS -20.8 dBFS, vozeado 0.3333
- Audio recriado: F0 123.1 Hz, RMS -20.11 dBFS, vozeado 0.3622

## Defeitos provaveis

- SSIM medio baixo (0.483): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.584): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Movimento muito menor que o original (diff media 10.2 vs 23.4): animacao quase estatica, sem acao/pose do aprovado.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
