# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story4-opcao3-dois-ovos-queijo-0-34ddc63c-f86e-42d3-b51a-22fd13fcd6f1.mp4`
- Recriado: `content/jhonatan-anime-offline/ciclo2/recriacao-story4-neural-v2.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 100.0 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 41.7 |
| Audio (F0/RMS/voz) | 66.1 |
| Movimento (diff. entre amostras) | 52.4 |
| Geral (formula antiga) | 65.3 |
| **Geral estrito (visual+movimento)** | **55.1** |

## Medidas

- Duracao: 10.0s vs 10.0s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.3473, histograma 0.5217, MAE 65.08
- Audio original: F0 134.5 Hz, RMS -18.14 dBFS, vozeado 0.5224
- Audio recriado: F0 131.1 Hz, RMS -23.11 dBFS, vozeado 0.3173

## Defeitos provaveis

- SSIM medio baixo (0.347): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.522): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Pior amostra #0 (posicao 5%, SSIM 0.215): conferir esse trecho quadro a quadro primeiro.
- Movimento muito menor que o original (diff media 9.3 vs 23.3): animacao quase estatica, sem acao/pose do aprovado.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
