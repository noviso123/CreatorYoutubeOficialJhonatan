# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-apresentacao-praia-2d-mais-lon-0-4fbec1ca-2947-4925-ac5e-0bb038ce294b.mp4`
- Recriado: `content/jhonatan-anime-offline/ciclo2/recriacao-apresentacao-neural-v2.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 96.3 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 42.3 |
| Audio (F0/RMS/voz) | 44.1 |
| Movimento (diff. entre amostras) | 54.2 |
| Geral (formula antiga) | 59.3 |
| **Geral estrito (visual+movimento)** | **51.0** |

## Medidas

- Duracao: 10.0s vs 10.792s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.2998, histograma 0.6089, MAE 64.73
- Audio original: F0 124.0 Hz, RMS -14.31 dBFS, vozeado 0.7981
- Audio recriado: F0 137.9 Hz, RMS -18.71 dBFS, vozeado 0.4102

## Defeitos provaveis

- SSIM medio baixo (0.300): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.609): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Pior amostra #1 (posicao 15%, SSIM 0.223): conferir esse trecho quadro a quadro primeiro.
- Fracao de fala vozeada muito diferente (0.80 vs 0.41): pausas/ritmo da fala divergem.
- Movimento muito menor que o original (diff media 9.7 vs 23.2): animacao quase estatica, sem acao/pose do aprovado.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
