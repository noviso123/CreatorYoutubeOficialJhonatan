# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story6-anime2d-1-0-5c0d2649-e756-4a03-9819-c2c1ef4c7133.mp4`
- Recriado: `content/jhonatan-anime-offline/recriacao-story6-ciclo.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 79.3 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 54.8 |
| Audio (F0/RMS/voz) | 60.4 |
| **Geral** | **65.6** |

## Medidas

- Duracao: 10.0s vs 6.292s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.5015, histograma 0.6174, MAE 51.98
- Audio original: F0 130.1 Hz, RMS -20.8 dBFS, vozeado 0.3333
- Audio recriado: F0 131.7 Hz, RMS -16.81 dBFS, vozeado 0.701

## Defeitos provaveis

- Duracao divergente: original 10.0s vs recriado 6.292s (razao 0.63) - ritmo/roteiro nao correspondem; amostras relativas nao alinham a mesma acao.
- Histograma medio baixo (0.617): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Fracao de fala vozeada muito diferente (0.33 vs 0.70): pausas/ritmo da fala divergem.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
