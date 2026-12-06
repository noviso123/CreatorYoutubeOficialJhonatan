#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Motor de animação 2D — FASE 1 (réplica exata do formato animado).

Implementa o contrato definido em `robots/animacao_2d.py` e detalhado em
docs/animacao-2d-plumbing.md:

- `renderizar_cena_animada(plano_cena, pasta_saida, fps=30, resolucao=(1080, 1920))`
- `renderizar_short_animado(plano_completo, audio_mp3, srt, saida_mp4, fps=30)`
- `listar_personagens(canal_id)` / `listar_acoes_suportadas()`

Render em Python (PIL/OpenCV/FFmpeg), determinístico, sem IA/API: o plano
já vem pronto e o motor só executa (rig por partes, keyframes, ciclos,
lip-sync por envelope RMS, wipe vermelho, widgets, balão/legenda).

fps=30 (não 24): o padrão de formato do Short exige fps >= 29 para
resolução/duração; 24 fps ficaria abaixo do padrão.
"""
from __future__ import annotations

from pathlib import Path

from robots.animacao2d import render as _RENDER

try:
    from robots import animacao_2d as _A2D
except Exception:  # pragma: no cover - import direto sem pacote
    _A2D = None  # type: ignore


def renderizar_cena_animada(plano_cena: dict, pasta_saida: str | Path,
                            fps: int = 30,
                            resolucao: tuple[int, int] = (1080, 1920)) -> Path:
    """Renderiza UMA cena do plano. Devolve o MP4 da cena (H.264, sem áudio)."""
    return _RENDER.renderizar_cena_animada(plano_cena, pasta_saida, fps=fps, resolucao=resolucao)


def renderizar_short_animado(plano_completo: dict, audio_mp3: str | Path, srt: str | Path,
                             saida_mp4: str | Path, fps: int = 30) -> Path:
    """Monta o Short animado completo: cenas + narração + SRT (mov_text).

    Saída no mesmo contrato de `renderizar_short`: 1080x1920, H.264 High,
    BT.709, 48 kHz AAC estéreo, faststart, duração do plano (±0,5 s).
    """
    return _RENDER.renderizar_short_animado(plano_completo, audio_mp3, srt, saida_mp4, fps=fps)


def listar_personagens(canal_id: str) -> list[dict]:
    """Elenco próprio do canal (delega ao plumbing)."""
    if _A2D is not None:
        return _A2D.listar_personagens(canal_id)
    return []


def listar_acoes_suportadas() -> list[str]:
    """Vocabulário fechado de ações (delega ao plumbing)."""
    if _A2D is not None:
        return _A2D.listar_acoes_suportadas()
    return []
