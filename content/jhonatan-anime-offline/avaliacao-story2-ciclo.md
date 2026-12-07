# Autoavaliacao de recriacao - Jhonatan Anime offline

- Original: `/home/hatch/workspace/jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story2-opcao1-esquentando-agua-0-82945cc4-73c9-4ac8-a1ff-96874c0dcb0a.mp4`
- Recriado: `content/jhonatan-anime-offline/recriacao-story2-ciclo.mp4`

## Notas (0-100)

| Dimensao | Nota |
|---|---|
| Duracao | 81.4 |
| Formato (resolucao/fps) | 100.0 |
| Visual (SSIM/histograma) | 45.2 |
| Audio (F0/RMS/voz) | 64.1 |
| **Geral** | **62.6** |

## Medidas

- Duracao: 10.0s vs 6.625s
- Resolucao/fps: 720x1280@24.0 vs 720x1280@24.0
- Visual medio: SSIM 0.3963, histograma 0.5344, MAE 66.88
- Audio original: F0 126.0 Hz, RMS -21.99 dBFS, vozeado 0.4071
- Audio recriado: F0 126.0 Hz, RMS -17.03 dBFS, vozeado 0.6976

## Defeitos provaveis

- Duracao divergente: original 10.0s vs recriado 6.625s (razao 0.66) - ritmo/roteiro nao correspondem; amostras relativas nao alinham a mesma acao.
- SSIM medio baixo (0.396): cenario, enquadramento ou pose provavelmente diferentes do original aprovado.
- Histograma medio baixo (0.534): paleta divergente - suspeitar cenario, iluminacao ou cor de roupa diferentes.
- Pior amostra #0 (posicao 5%, SSIM 0.173): conferir esse trecho quadro a quadro primeiro.
- Fracao de fala vozeada muito diferente (0.41 vs 0.70): pausas/ritmo da fala divergem.

> Limite: Semelhanca global de quadro/paleta + F0/RMS. Nao valida identidade, cabelo, roupa, lip-sync, legenda ou acao.
