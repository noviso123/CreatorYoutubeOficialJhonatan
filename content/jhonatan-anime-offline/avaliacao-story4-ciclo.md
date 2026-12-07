# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story4-opcao3-dois-ovos-queijo-0-34ddc63c-f86e-42d3-b51a-22fd13fcd6f1.mp4`
- Recriado: `content/jhonatan-anime-offline/recriacao-story4-ciclo.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 79.8 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 40.1 |
| Audio (F0/RMS/voz) | 88.4 |
| **Geral** | **66.1** |

## Medidas

- Duracao: 10.0s vs 6.375s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.3255, histograma 0.513, MAE 69.31
- Audio original: F0 134.5 Hz, RMS -18.14 dBFS, vozeado 0.5224
- Audio recriado: F0 135.0 Hz, RMS -17.37 dBFS, vozeado 0.6497

## Defeitos provaveis

- Duracao divergente: original 10.0s vs recriado 6.375s (razao 0.64) - ritmo/roteiro nao correspondem; amostras relativas nao alinham a mesma acao.
- SSIM medio baixo (0.326): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.513): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Pior amostra #0 (posicao 5%, SSIM 0.162): conferir esse trecho quadro a quadro primeiro.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
