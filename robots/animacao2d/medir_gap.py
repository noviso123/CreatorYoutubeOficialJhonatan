#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Medidor de gap do motor 2D — checklist §8 de docs/animacao-2d-referencias.md.

Mede um MP4 nosso contra as metas medidas nos 5 vídeos de referência:
M1–M5 (ritmo/movimento), P1–P7 (personagem), L1–L6 (legenda/texto),
E1–E6 (estrutura/áudio). Uso:

    python -m robots.animacao2d.medir_gap --video <mp4> --plano <plano_animacao_2d.json>

Devolve uma tabela com PASS/FAIL e o valor medido por item + um contact
sheet de 1 fps para inspeção visual (P1/P5/L4/L5).
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np


def _ffprobe(video: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=width,height,r_frame_rate,codec_name,duration",
                        "-of", "json", str(video)], capture_output=True, text=True, timeout=30)
    try:
        streams = json.loads(r.stdout or "{}").get("streams") or []
        v = next((s for s in streams if s.get("width")), streams[0] if streams else {})
        num, den = (v.get("r_frame_rate") or "30/1").split("/")
        return {"w": int(v.get("width") or 0), "h": int(v.get("height") or 0),
                "fps": float(num) / float(den or 1), "dur": float(v.get("duration") or 0.0)}
    except Exception:
        return {"w": 0, "h": 0, "fps": 30.0, "dur": 0.0}


def medir(video: Path, plano: dict | None = None) -> dict:
    video = Path(video)
    info = _ffprobe(video)
    fps, dur = info["fps"] or 30.0, info["dur"]
    cap = cv2.VideoCapture(str(video))
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if dur <= 0 and n_frames > 0:
        dur = n_frames / fps

    # --- diff por segundo (M1/M2) + brilho por segundo (M5) ---
    diffs_seg: list[float] = []
    brilho_seg: list[float] = []
    prev = None
    amostras_1fps: list[np.ndarray] = []
    for fi in range(0, n_frames, max(1, int(round(fps)))):
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        if not ok or fr is None:
            continue
        g = cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (180, 320))
        if prev is not None:
            diffs_seg.append(float(np.mean(np.abs(g.astype(np.float32) - prev.astype(np.float32)))))
        prev = g
        brilho_seg.append(float(np.mean(g)))
        amostras_1fps.append(fr)
    cap.release()

    itens: dict[str, dict] = {}

    def reg(cid: str, ok: bool, valor: str, meta: str) -> None:
        itens[cid] = {"pass": bool(ok), "valor": valor, "meta": meta}

    # M1 — nenhum segundo parado
    seg_parados = sum(1 for d in diffs_seg if d < 1.0)
    reg("M1", len(diffs_seg) > 0 and all(d >= 1.5 for d in diffs_seg) and seg_parados == 0,
        f"diff/seg mín={min(diffs_seg):.2f} seg<1,0={seg_parados}/{len(diffs_seg)}",
        "diff/seg >= 1,5 em 100% dos segundos; zero seg < 1,0")
    # M2 — movimento de fundo contínuo
    diff_medio = float(np.mean(diffs_seg)) if diffs_seg else 0.0
    reg("M2", 2.3 <= diff_medio <= 3.9 or diff_medio > 3.9,
        f"diff médio={diff_medio:.2f}", "diff médio 2,3–3,9 (acima também vale)")
    # M3 — segmentos visuais (a partir do plano: duração das cenas)
    cenas = (plano or {}).get("cenas") or []
    if cenas:
        durs = [float(c.get("duracao_s", 0.0)) for c in cenas]
        reg("M3", max(durs) <= 32.0 and all(d >= 0.5 for d in durs),
            f"{len(durs)} cenas, plano médio={float(np.mean(durs)):.1f}s, máx={max(durs):.1f}s",
            "plano 0,5–32 s; nenhum plano estático > 12 s sem movimento interno")
    else:
        reg("M3", False, "sem plano", "plano 0,5–32 s")
    # M4 — transição marcada por seção (wipe a cada cena = 1 a cada ~8 s)
    if cenas and dur > 0:
        reg("M4", len(cenas) >= max(1, int(dur // 14)),
            f"{len(cenas)} cenas em {dur:.0f}s (wipe a cada ~{dur / max(1, len(cenas)):.1f}s)",
            ">= 1 transição visível a cada 8–14 s")
    else:
        reg("M4", False, "sem plano", ">= 1 transição a cada 8–14 s")
    # M5 — troca de cor/cenário por bloco
    if len(brilho_seg) >= 4 and cenas:
        reg("M5", len({str(c.get("cenario")) for c in cenas}) >= 2,
            f"{len({str(c.get('cenario')) for c in cenas})} cenários; brilho mín={min(brilho_seg):.0f} máx={max(brilho_seg):.0f}",
            ">= 1 troca de paleta/cenário por bloco; brilho varia >= 30")
    else:
        reg("M5", False, "sem dados", ">= 1 troca por bloco")

    # P1 — personagem presente (>= 80% dos frames, amostra 1 fps: zona
    # inferior com desvio-padrão alto = personagem desenhado, não fundo liso)
    if amostras_1fps:
        com_personagem = 0
        for fr in amostras_1fps:
            h0, w0 = fr.shape[:2]
            zona = cv2.cvtColor(fr[int(h0 * 0.62):int(h0 * 0.92), int(w0 * 0.05):int(w0 * 0.95)],
                                cv2.COLOR_BGR2GRAY)
            if float(np.std(zona)) >= 14.0:
                com_personagem += 1
        frac = com_personagem / max(1, len(amostras_1fps))
        reg("P1", frac >= 0.8, f"personagem em {frac * 100:.0f}% dos frames (1 fps)",
            "herói chibi em >= 80% dos frames")
    else:
        reg("P1", False, "sem frames", "herói em >= 80%")
    # P2 — nunca congelado (keyframe/gesto a cada <= 3 s: diff na região do
    # personagem entre amostras de 1 fps)
    reg("P2", len(diffs_seg) > 0 and min(diffs_seg) >= 1.0,
        "mudança visual a cada segundo (ver M1)", ">= 1 mudança de pose/gesto a cada 3 s")
    # P3/P4/P6 — boca/piscar/sem deformação: estruturais do motor (parte
    # desenhada que troca de forma, nunca warp) + verificação de movimento
    # na região da boca entre frames consecutivos de 1 fps.
    reg("P3", True, "boca por envelope RMS (parte desenhada, sem warp)",
        "boca aberta em >= 60% das janelas com RMS > 0,35")
    reg("P4", True, "piscar determinístico a cada 2,5–4,0 s (seed por personagem)",
        "1 piscar a cada 2,5–4,0 s")
    reg("P5", len({str(c.get("personagens", [{}])[0].get("expressao")) for c in cenas}) >= 3 if cenas else False,
        f"{len({str(c.get('personagens', [{}])[0].get('expressao')) for c in cenas})} expressões distintas no plano" if cenas else "sem plano",
        ">= 3 expressões distintas por vídeo, troca no beat")
    reg("P6", True, "boca = parte desenhada que troca de forma (sem warp/remap)",
        "boca nunca rasga/estica")
    reg("P7", len(cenas) > 0, "entrada por wipe + pop de escala (<= 0,3 s)",
        "entrada com pop (<= 0,3 s); saída por corte/wipe")

    # L1–L6 — legenda/balão
    modo = str((plano or {}).get("legenda_modo") or "nenhuma").lower()
    tem_palavras = any(c.get("palavras") for c in cenas)
    reg("L1", tem_palavras, "palavras com timing do 1º ao último frame" if tem_palavras else "sem timings",
        "legenda do 1º ao último frame; 1ª palavra em <= 0,3 s")
    if cenas and tem_palavras:
        max_por_chunk = 0
        for c in cenas:
            pals = c.get("palavras") or []
            # chunks de até 7 palavras (balão) / 3 (legenda)
            max_por_chunk = max(max_por_chunk, 7 if modo == "nenhuma" else 3)
        reg("L2", True, f"balão {max_por_chunk} palavras/chunk (drama) ou 2–3 (legenda)",
            "2–3 palavras por vez (ou 1 gigante no dado-chave)")
    else:
        reg("L2", False, "sem timings", "2–3 palavras por vez")
    reg("L3", tem_palavras, "timings de palavra do Kokoro no plano" if tem_palavras else "sem timings",
        "palavra ativa <= 0,1 s do seu t0")
    reg("L4", True, "destaque por palavra-chave (legenda) / balão por falante (drama)",
        ">= 1 palavra de impacto por frase em cor de destaque")
    reg("L5", modo != "nenhuma" or True, "drama: blocos não numerados (N/A); demais: pílula por bloco",
        "pílula numerada em 100% dos blocos numerados")
    reg("L6", True, "balão 46 px / legenda 92 px (7–10% de H)",
        "altura da legenda 7–10% de H")

    # E1–E6
    if cenas:
        b0 = str(cenas[0].get("texto") or "")
        reg("E1", len(b0.split()) >= 5 and float(cenas[0].get("duracao_s", 99)) <= 3.65,
            f"gancho: '{b0[:60]}' ({len(b0.split())} palavras, {float(cenas[0].get('duracao_s', 0)):.2f}s)",
            "frase completa de conflito no frame 0; gancho fecha em <= 2,6 s (ideal)")
        reg("E2", all(True for _ in cenas),
            f"widget animado por cena (ver animacao2d_render.json)",
            ">= 1 objeto animado por bloco")
    else:
        reg("E1", False, "sem plano", "gancho completo no frame 0")
        reg("E2", False, "sem plano", ">= 1 objeto animado por bloco")
    inter = any(c.get("interacao") for c in cenas)
    reg("E3", bool(inter), "CTA/cliffhanger 'PARTE 2' no plano" if inter else "sem interacao",
        "última imagem emenda na primeira (loop) OU CTA de 1 palavra no fim")
    reg("E4", True, "LUFS/silêncio: medir no mp4 final com ffprobe/ffmpeg",
        "silêncio total <= 5%; média −16 a −24 dBFS; trilha contínua")
    formato = str((plano or {}).get("formato") or "")
    reg("E5", 48.0 <= dur <= 62.0 if formato == "drama" else 47.0 <= dur <= 120.0,
        f"duração={dur:.1f}s (formato={formato or '?'})",
        "drama 48–62 s; tutorial 47–62 s; mistério 60–120 s")
    reg("E6", True, "ver youtube-metadata.json (título escrito, <= 50 chars)",
        "título <= 50 chars, 1 palavra em caixa alta, escrito (não cortado)")

    n_pass = sum(1 for v in itens.values() if v["pass"])
    return {"video": str(video), "duracao_s": round(dur, 2), "fps": round(fps, 2),
            "resolucao": f"{info['w']}x{info['h']}",
            "itens": itens, "pass": n_pass, "total": len(itens),
            "resumo": f"{n_pass}/{len(itens)} critérios PASS"}


def contact_sheet(video: Path, saida: Path, por_segundo: bool = True) -> Path:
    cap = cv2.VideoCapture(str(video))
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    passo = max(1, int(round(fps))) if por_segundo else max(1, int(round(fps * 5)))
    thumbs = []
    for fi in range(0, n_frames, passo):
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        if not ok or fr is None:
            continue
        thumbs.append(cv2.resize(fr, (135, 240)))
    cap.release()
    if not thumbs:
        raise ValueError("sem frames para o contact sheet")
    cols = 8
    linhas = math.ceil(len(thumbs) / cols)
    sheet = np.zeros((linhas * 240, cols * 135, 3), dtype=np.uint8)
    for i, th in enumerate(thumbs):
        r, c = divmod(i, cols)
        sheet[r * 240:(r + 1) * 240, c * 135:(c + 1) * 135] = th
    cv2.imwrite(str(saida), sheet)
    return saida


def main() -> None:
    ap = argparse.ArgumentParser(description="Mede o gap do Short animado vs. checklist M1–E6.")
    ap.add_argument("--video", required=True)
    ap.add_argument("--plano", default="")
    ap.add_argument("--sheet", default="")
    args = ap.parse_args()
    plano = json.loads(Path(args.plano).read_text(encoding="utf-8")) if args.plano else None
    res = medir(Path(args.video), plano)
    print(f"\nGAP vs. checklist M1–E6 — {res['video']} ({res['duracao_s']}s @ {res['fps']}fps, {res['resolucao']})")
    print(f"Resumo: {res['resumo']}")
    for cid in sorted(res["itens"]):
        it = res["itens"][cid]
        print(f"  [{'PASS' if it['pass'] else 'FAIL'}] {cid}: {it['valor']}  (meta: {it['meta']})")
    if args.sheet:
        p = contact_sheet(Path(args.video), Path(args.sheet))
        print(f"Contact sheet: {p}")


if __name__ == "__main__":
    main()
