# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story5-opcao2-comendo-na-cama-0-e6318e55-3b70-4dc3-a9e7-02490b608243.mp4`
- Recriado: `content/jhonatan-anime-offline/ciclo2/recriacao-story5-neural-v2.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 100.0 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 54.3 |
| Audio (F0/RMS/voz) | 87.7 |
| Movimento (diff. entre amostras) | 38.9 |
| Geral (formula antiga) | 76.4 |
| **Geral estrito (visual+movimento)** | **61.7** |

## Medidas

- Duracao: 10.0s vs 10.0s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.4656, histograma 0.6597, MAE 54.98
- Audio original: F0 121.2 Hz, RMS -18.85 dBFS, vozeado 0.4551
- Audio recriado: F0 127.0 Hz, RMS -20.21 dBFS, vozeado 0.4391

## Defeitos provaveis

- SSIM medio baixo (0.466): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.660): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Movimento muito menor que o original (diff media 6.9 vs 26.5): animacao quase estatica, sem acao/pose do aprovado.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
