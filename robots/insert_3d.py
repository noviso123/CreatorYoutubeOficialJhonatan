#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Insert 3D curto (3–6 s) para Shorts — Three.js + Playwright + áudio Kokoro.

Uso pelo pipeline: 1 insert por Short, onde fizer sentido narrativo
(drama: a cena da novela; mistério: o gancho no escritório 3D). NUNCA um
Short inteiro em 3D.

CUSTO MEDIDO (2026-12-06): ~7,1 s por frame a 24 fps/1080x1920 nesta VM.
Um insert de 5 s = 120 frames ≈ 14 min de render. Acima de 6 s o custo
explode (6 s ≈ 17 min; 60 s ≈ 3 h) — por isso o teto é 6 s.

REGRAS:
- Áudio SEMPRE Kokoro (sintetizador local; edge-tts está bloqueado nesta VM
  pelo proxy de egresso). O Kokoro é só voz — não decide conteúdo.
- Frames SEMPRE em disco home (nunca /tmp: o tmpfs de 512 MB já lotou).
- Legendas ASS junto com o insert (gerar_legenda_ass_shorts).
- O GLB da protagonista já existe em assets/modelos_3d/personagens/protagonista.glb.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    from robots.kokoro_tts import sintetizar_kokoro
    from robots.lipsync_audio_3d import extrair_envelope_lipsync, gerar_legenda_ass_shorts, obter_duracao_audio
    from robots.render_threejs_mp4 import exportar_threejs_para_mp4
except ImportError:  # execução como script solto dentro de robots/
    sys.path.insert(0, str(ROOT_DIR / "robots"))
    from kokoro_tts import sintetizar_kokoro  # type: ignore
    from lipsync_audio_3d import extrair_envelope_lipsync, gerar_legenda_ass_shorts, obter_duracao_audio  # type: ignore
    from render_threejs_mp4 import exportar_threejs_para_mp4  # type: ignore

INSERT_MIN_S = 3.0
INSERT_MAX_S = 6.0
CUSTO_SEGUNDOS_POR_FRAME = 7.1
FPS_INSERT = 24


def custo_estimado_min(duracao_s: float, fps: int = FPS_INSERT) -> float:
    """Minutos estimados de render para um insert desta duração."""
    return duracao_s * fps * CUSTO_SEGUNDOS_POR_FRAME / 60.0


def gerar_insert_3d(
    texto: str,
    out_mp4: str | Path,
    titulo: str = "",
    voz_edge: str = "pt-BR-AntonioNeural",
    duracao_s: float = 5.0,
    fps: int = FPS_INSERT,
    pasta_trabalho: str | Path | None = None,
) -> dict:
    """Gera um insert 3D curto (3–6 s) com narração Kokoro + legendas ASS.

    Retorna {"mp4": str, "duracao_s": float, "ass": str, "audio": str}.
    Levanta ValueError se a duração sair de [3, 6] s, e RuntimeError se o
    áudio Kokoro ficar fora da janela (nunca estica/silencia para caber).
    """
    duracao_s = float(duracao_s)
    if not (INSERT_MIN_S <= duracao_s <= INSERT_MAX_S):
        raise ValueError(
            f"Insert 3D deve ter {INSERT_MIN_S:.0f}–{INSERT_MAX_S:.0f} s (pedido: {duracao_s:.1f} s). "
            f"Custo medido: ~{CUSTO_SEGUNDOS_POR_FRAME} s/frame — Short inteiro em 3D é inviável."
        )
    out_mp4 = Path(out_mp4)
    pasta = Path(pasta_trabalho) if pasta_trabalho else out_mp4.parent
    pasta.mkdir(parents=True, exist_ok=True)

    # 1. Áudio Kokoro (local, sem API). Sem edge-tts: bloqueado nesta VM.
    audio_mp3 = pasta / "insert_3d_narracao.mp3"
    sintetizar_kokoro(texto, voz_edge, str(audio_mp3), rate="+5%", pitch="+0Hz")
    dur_audio = obter_duracao_audio(str(audio_mp3))
    if dur_audio > duracao_s + 0.5 or dur_audio < duracao_s - 1.5:
        raise RuntimeError(
            f"Áudio Kokoro do insert com {dur_audio:.1f} s para insert de {duracao_s:.1f} s "
            "(fora da janela ±; encurte o texto do insert)."
        )

    # 2. Envelope de lip-sync + legendas ASS.
    envelope = extrair_envelope_lipsync(str(audio_mp3), fps=fps)
    ass_path = pasta / "insert_3d_legendas.ass"
    gerar_legenda_ass_shorts(
        [{"inicio": 0.0, "fim": min(dur_audio, duracao_s), "texto": texto}],
        str(ass_path),
    )

    # 3. Render Three.js (frames em disco home, nunca /tmp).
    print(
        f"> [insert-3d] Renderizando {duracao_s:.0f} s a {fps} fps "
        f"(~{custo_estimado_min(duracao_s, fps):.0f} min estimados)...",
        flush=True,
    )
    exportar_threejs_para_mp4(
        out_mp4=str(out_mp4),
        envelope_lipsync=envelope,
        audio_path=str(audio_mp3),
        ass_path=str(ass_path),
        titulo=titulo or "INSERT 3D",
        duracao_seg=duracao_s,
        fps=fps,
    )
    return {
        "mp4": str(out_mp4),
        "duracao_s": round(duracao_s, 1),
        "duracao_audio_s": round(dur_audio, 1),
        "ass": str(ass_path),
        "audio": str(audio_mp3),
        "custo_estimado_min": round(custo_estimado_min(duracao_s, fps), 1),
    }


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="Gera 1 insert 3D curto (3–6 s) para um Short.")
    ap.add_argument("--texto", required=True, help="Fala do insert (curta: ~12–18 palavras)")
    ap.add_argument("--out", required=True, help="MP4 de saída (ex.: content/insert_3d_drama.mp4)")
    ap.add_argument("--titulo", default="", help="Título exibido no insert")
    ap.add_argument("--voz", default="pt-BR-AntonioNeural")
    ap.add_argument("--duracao", type=float, default=5.0, help="Duração em segundos (3–6)")
    ap.add_argument("--pasta", default="", help="Pasta de trabalho (áudio/ASS; padrão: pasta do MP4)")
    args = ap.parse_args()
    res = gerar_insert_3d(
        args.texto, args.out, titulo=args.titulo, voz_edge=args.voz,
        duracao_s=args.duracao, pasta_trabalho=args.pasta or None,
    )
    print(f"INSERT_3D_PRONTO: {res['mp4']} ({res['duracao_s']}s, áudio {res['duracao_audio_s']}s)")


if __name__ == "__main__":
    main()
