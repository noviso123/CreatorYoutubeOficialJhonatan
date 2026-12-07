# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story3-opcao1-melhorada-1-0-266c94f7-93ba-4f7b-906b-45c98eb901d0.mp4`
- Recriado: `content/jhonatan-anime-offline/ciclo2/recriacao-story3-neural-v2.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 97.2 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 49.4 |
| Audio (F0/RMS/voz) | 80.9 |
| Movimento (diff. entre amostras) | 49.3 |
| Geral (formula antiga) | 71.9 |
| **Geral estrito (visual+movimento)** | **60.5** |

## Medidas

- Duracao: 10.0s vs 10.583s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.4459, histograma 0.5668, MAE 60.25
- Audio original: F0 125.0 Hz, RMS -20.68 dBFS, vozeado 0.5064
- Audio recriado: F0 129.0 Hz, RMS -18.89 dBFS, vozeado 0.3769

## Defeitos provaveis

- SSIM medio baixo (0.446): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.567): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Movimento muito menor que o original (diff media 9.9 vs 27.3): animacao quase estatica, sem acao/pose do aprovado.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
