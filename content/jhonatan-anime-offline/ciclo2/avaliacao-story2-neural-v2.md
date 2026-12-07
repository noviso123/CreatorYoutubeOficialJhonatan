# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story2-opcao1-esquentando-agua-0-82945cc4-73c9-4ac8-a1ff-96874c0dcb0a.mp4`
- Recriado: `content/jhonatan-anime-offline/ciclo2/recriacao-story2-neural-v2.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 100.0 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 45.7 |
| Audio (F0/RMS/voz) | 86.5 |
| Movimento (diff. entre amostras) | 39.3 |
| Geral (formula antiga) | 72.2 |
| **Geral estrito (visual+movimento)** | **57.7** |

## Medidas

- Duracao: 10.0s vs 10.0s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.3876, histograma 0.5621, MAE 64.16
- Audio original: F0 126.0 Hz, RMS -21.99 dBFS, vozeado 0.4071
- Audio recriado: F0 128.0 Hz, RMS -19.27 dBFS, vozeado 0.4391

## Defeitos provaveis

- SSIM medio baixo (0.388): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.562): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Pior amostra #0 (posicao 5%, SSIM 0.103): conferir esse trecho quadro a quadro primeiro.
- Movimento muito menor que o original (diff media 9.4 vs 35.5): animacao quase estatica, sem acao/pose do aprovado.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
