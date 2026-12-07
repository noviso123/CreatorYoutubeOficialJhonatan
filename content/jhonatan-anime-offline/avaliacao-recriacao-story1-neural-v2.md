# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-video1-opcao2-melhorada-1-0-7629ec42-043a-4562-b469-257003fd7645.mp4`
- Recriado: `content/jhonatan-anime-offline/recriacao-story1-neural-v2.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 99.2 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 35.6 |
| Audio (F0/RMS/voz) | 64.9 |
| **Geral** | **62.1** |

## Medidas

- Duracao: 10.0s vs 10.167s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.1892, histograma 0.6054, MAE 73.85
- Audio original: F0 128.0 Hz, RMS -17.09 dBFS, vozeado 0.5449
- Audio recriado: F0 108.1 Hz, RMS -18.35 dBFS, vozeado 0.4462

## Defeitos provaveis

- SSIM medio baixo (0.189): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.605): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Pior amostra #4 (posicao 45%, SSIM 0.122): conferir esse trecho quadro a quadro primeiro.
- F0 mediano difere 2.9 semitons (128.0 Hz vs 108.1 Hz): voz provavelmente diferente da Miles aprovada.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
