#!/usr/bin/env python3
"""Ciclo 18 — Otimização 360° da Voz Miles (DTW voicing-aware + prosódia + timbre STFT + envelope).

Evolui sobre ciclo14/voz mantendo todas as regras invioláveis:
- 100% amostras do próprio clone Miles (ZERO cópia de amostras do original).
- Não injeta ruído/música em silêncios do clone (mantém áudio limpo só voz).
- Não força pitch global artificial na mediana de noite1/noite3.
- Trava por vídeo: só adota candidato se `conjunto_media_das_dimensoes`
  subir vs ciclo14 sem piorar o desvio de F0 mediano em > 1.0 pp e com pico <= 0.98.
- Registra todos os candidatos testados e descartados em
  `content/jhonatan-anime-offline/ciclo18/voz/resumo-voz-ciclo18.json`.
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline_v3 import VISEMAS, _fala_info, linha_visemas
from paridade_voz_frame_a_frame import IDS, comparar, f0_frame, rms, segmentos
from voz_miles_alinhamento import (
    BANDAS,
    HOP,
    WIN,
    alinhamento_visemas,
    desvio_f0_pct,
    dtw,
    features,
    mapa_amostras,
    normalizar_rms,
    resumo_met,
    wsola,
)
from voz_miles_ciclo14_timbre import eq_protegido, iterar
from voz_miles_envelope import SR, escrever, ler

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline"


def _dtw_voicing_features(y):
    """Features para DTW: MFCC(13) + log-RMS + indicador de voicing."""
    feat, r = features(y)
    voic = (r >= 0.015).astype(float)[:, None] * 1.2
    return np.hstack([feat, voic]), r


def _envelope_fino(yo, yc, teto_db, suav, limiar_sil=0.008):
    """Modela ganho RMS frame a frame (240) limitado a +-teto_db sem amplificar silêncio."""
    ro = np.array([rms(s) for s in segmentos(yo)])
    rc = np.array([rms(s) for s in segmentos(yc)])
    g = np.clip(ro / np.maximum(rc, 1e-4), 10 ** (-teto_db / 20), 10 ** (teto_db / 20))
    # Silêncio no original -> atenua suavemente; silêncio no clone -> não amplifica
    g = np.where(rc < limiar_sil, 1.0, g)
    g = np.where((ro < 0.01) & (rc >= limiar_sil), 0.15, g)
    if suav > 1:
        k = np.ones(suav) / suav
        g = np.convolve(np.pad(g, suav // 2, mode="edge"), k, mode="valid")[:240]
    centros = (np.arange(240) + 0.5) * len(yc) / 240
    return yc * np.interp(np.arange(len(yc)), centros, g)


def _ajustar_prosodia_rb(yo, yc, forca=0.5, teto_st=2.0, recentrar=True):
    """Ajuste suave de contorno de F0 por segmentos (via ffmpeg rubberband) com recentragem."""
    n_jan = 25  # 25 janelas de 0.4s em 10s
    f0_o, f0_c = [], []
    for k in range(n_jan):
        i0 = int(k * 240 / n_jan)
        i1 = int((k + 1) * 240 / n_jan)
        vo = [f for f in (f0_frame(yo, SR, i) for i in range(i0, i1)) if f]
        vc = [f for f in (f0_frame(yc, SR, i) for i in range(i0, i1)) if f]
        f0_o.append(float(np.median(vo)) if len(vo) >= 2 else None)
        f0_c.append(float(np.median(vc)) if len(vc) >= 2 else None)
    val_o = [f for f in f0_o if f]
    val_c = [f for f in f0_c if f]
    if len(val_o) < 4 or len(val_c) < 4:
        return yc
    med_o, med_c = float(np.median(val_o)), float(np.median(val_c))
    shifts = []
    for fo, fc in zip(f0_o, f0_c):
        if fo and fc:
            dev_o = 12 * math.log2(fo / med_o)
            dev_c = 12 * math.log2(fc / med_c)
            st = np.clip(forca * (dev_o - dev_c), -teto_st, teto_st)
            shifts.append(float(st))
        else:
            shifts.append(0.0)
    # Suaviza shifts e processa em blocos com crossfade de 30ms
    shifts = np.convolve(np.pad(shifts, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")[:n_jan]
    bloco = len(yc) // n_jan
    ov = int(0.03 * SR)
    out = np.zeros(len(yc), dtype=float)
    peso = np.zeros(len(yc), dtype=float)
    with tempfile.TemporaryDirectory(prefix="pros18-") as td:
        for k, st in enumerate(shifts):
            a = max(0, k * bloco - ov)
            b = min(len(yc), (k + 1) * bloco + ov)
            seg = yc[a:b]
            if abs(st) < 0.12 or len(seg) < int(0.12 * SR):
                proc = seg
            else:
                in_w = Path(td) / f"in_{k}.wav"
                out_w = Path(td) / f"out_{k}.wav"
                escrever(in_w, seg)
                fator = 2.0 ** (st / 12.0)
                r = subprocess.run(
                    [
                        "ffmpeg", "-v", "error", "-y", "-i", str(in_w),
                        "-af", f"rubberband=pitch={fator:.6f}:tempo=1:formant=preserved:pitchq=quality",
                        "-c:a", "pcm_s16le", str(out_w),
                    ],
                    capture_output=True,
                )
                if r.returncode == 0 and out_w.exists():
                    proc = ler(out_w)
                    if len(proc) != len(seg):
                        proc = np.interp(np.linspace(0, len(proc) - 1, len(seg)), np.arange(len(proc)), proc)
                else:
                    proc = seg
            win = np.hanning(len(proc))
            if k == 0:
                win[:ov] = 1.0
            if k == n_jan - 1:
                win[-ov:] = 1.0
            out[a:b] += proc * win
            peso[a:b] += win
    y_out = out / np.maximum(peso, 1e-6)
    if recentrar:
        f0_after = [f for f in (f0_frame(y_out, SR, i) for i in range(240)) if f]
        if len(f0_after) >= 5:
            med_a = float(np.median(f0_after))
            # Não força noite1/noite3 além de +-1.5st
            st_rec = float(np.clip(12 * math.log2(med_c / med_a), -1.5, 1.5))
            if abs(st_rec) >= 0.12:
                with tempfile.TemporaryDirectory(prefix="rec18-") as td:
                    iw, ow = Path(td) / "i.wav", Path(td) / "o.wav"
                    escrever(iw, y_out)
                    fator = 2.0 ** (st_rec / 12.0)
                    r = subprocess.run(
                        [
                            "ffmpeg", "-v", "error", "-y", "-i", str(iw),
                            "-af", f"rubberband=pitch={fator:.6f}:tempo=1:formant=preserved:pitchq=quality",
                            "-c:a", "pcm_s16le", str(ow),
                        ],
                        capture_output=True,
                    )
                    if r.returncode == 0 and ow.exists():
                        yr = ler(ow)
                        y_out = yr[:len(y_out)] if len(yr) >= len(y_out) else np.pad(yr, (0, len(y_out) - len(yr)))
    return y_out


def gerar_candidatos(vid, yo, yc14, yc12):
    """Gera bateria de candidatos para um vídeo."""
    cands = []
    # Base 1: direto do ciclo14 (mantém alinhamento atual sem artefato WSOLA)
    bases = [("c14", yc14, None)]

    # Base 2: DTW voicing-aware + WSOLA a partir do ciclo14 (alinhamento fino)
    fo, _ = _dtw_voicing_features(yo)
    fc14, _ = _dtw_voicing_features(yc14)
    cam14, _ = dtw(fo, fc14)
    mapa14 = mapa_amostras(cam14, len(yo), len(yc14))
    yw14 = wsola(yc14, mapa14, len(yo))
    bases.append(("dtw14", yw14, mapa14))

    # Base 3: DTW voicing-aware a partir do ciclo12 (quando o ciclo13 não adotou ou deslocou)
    if yc12 is not None:
        fc12, _ = _dtw_voicing_features(yc12)
        cam12, _ = dtw(fo, fc12)
        mapa12 = mapa_amostras(cam12, len(yo), len(yc12))
        yw12 = wsola(yc12, mapa12, len(yo))
        bases.append(("dtw12", yw12, mapa12))

    # Para cada base, combina grades de EQ F0-protegido + envelope fino
    tetos_a = [2.5, 2.5, 13.0, 13.0, 13.0, 13.0, 13.0, 13.0]
    tetos_b = [3.5, 3.5, 15.0, 15.0, 15.0, 15.0, 15.0, 15.0]
    tetos_c = [1.5, 1.5, 14.0, 14.0, 14.0, 14.0, 14.0, 14.0]

    for bnome, yb, mapa in bases:
        eq_a3 = iterar(yo, yb, 3, tetos_a, suav_t=3, suav_f=5)
        eq_b4 = iterar(yo, yb, 4, tetos_b, suav_t=3, suav_f=5)
        eq_c5 = iterar(yo, yb, 5, tetos_c, suav_t=3, suav_f=5)

        cands.append((f"{bnome}_eqA3_env9s3", normalizar_rms(_envelope_fino(yo, eq_a3, 9, 3), yo), mapa))
        cands.append((f"{bnome}_eqB4_env9s3", normalizar_rms(_envelope_fino(yo, eq_b4, 9, 3), yo), mapa))
        cands.append((f"{bnome}_eqB4_env12s3", normalizar_rms(_envelope_fino(yo, eq_b4, 12, 3), yo), mapa))
        cands.append((f"{bnome}_eqC5_env12s2", normalizar_rms(_envelope_fino(yo, eq_c5, 12, 2), yo), mapa))
        cands.append((f"{bnome}_eqB4_sem_env", normalizar_rms(eq_b4, yo), mapa))

        # Prosódia fina sobre o melhor EQ da base c14 e dtw14 (exceto noite1/noite3 onde pitch original é 188/182)
        if bnome in ("c14", "dtw14") and vid not in ("noite1", "noite3"):
            yp = _ajustar_prosodia_rb(yo, eq_a3, forca=0.55, teto_st=2.0, recentrar=True)
            yp_eq = iterar(yo, yp, 2, tetos_c, suav_t=3, suav_f=5)
            cands.append((f"{bnome}_pros55_eqA3_env9s3", normalizar_rms(_envelope_fino(yo, yp_eq, 9, 3), yo), mapa))

    return cands, mapa14


def processar(vid, destino):
    original = BASE / f"dataset-clone-exato/{vid}/audio.wav"
    clone14 = BASE / f"ciclo14/voz/{vid}-envelope.wav"
    clone12 = BASE / f"ciclo12/voz/{vid}-envelope.wav"
    texto = json.loads((BASE / f"ciclo13/roteiros/{vid}.json").read_text(encoding="utf-8"))["texto"]

    yo, yc14 = ler(original), ler(clone14)
    yc12 = ler(clone12) if clone12.exists() else None
    antes = comparar(str(original), str(clone14))
    dev_antes = desvio_f0_pct(antes)

    cands, mapa_ref = gerar_candidatos(vid, yo, yc14, yc12)
    regs = []
    with tempfile.TemporaryDirectory(prefix=f"voz18-{vid}-") as td:
        for nome, y, mapa in cands:
            tmp = Path(td) / f"{vid}-{nome}.wav"
            escrever(tmp, y)
            met = comparar(str(original), str(tmp))
            dev = desvio_f0_pct(met)
            piora = (dev - dev_antes) if None not in (dev, dev_antes) else 99.0
            pico = float(np.max(np.abs(y)))
            passa = bool(
                met["conjunto_media_das_dimensoes"] > antes["conjunto_media_das_dimensoes"] + 0.05
                and piora <= 1.0
                and pico <= 0.985
            )
            regs.append({
                "candidato": nome,
                "_y": y,
                "_mapa": mapa,
                **resumo_met(met),
                "pico": round(pico, 3),
                "piora_desvio_f0_pp": round(piora, 2),
                "passa_trava": passa,
            })

    validos = [c for c in regs if c["passa_trava"]]
    escolhido = max(validos, key=lambda c: c["conjunto"]) if validos else None

    destino.mkdir(parents=True, exist_ok=True)
    saida = destino / f"{vid}-envelope.wav"
    if escolhido:
        escrever(saida, escolhido["_y"])
        mapa_final = escolhido["_mapa"] if escolhido["_mapa"] is not None else np.linspace(0, len(yc14) - 1, len(yo))
        yc_base = yc14 if not escolhido["candidato"].startswith("dtw12") else yc12
    else:
        shutil.copyfile(clone14, saida)
        mapa_final = mapa_ref
        yc_base = yc14

    depois = comparar(str(original), str(saida))
    # Atualiza alinhamento de visemas para ciclo18
    alinh = alinhamento_visemas(texto, yc_base, mapa_final, ler(saida), bool(escolhido))
    (destino / f"alinhamento-{vid}.json").write_text(json.dumps(alinh, ensure_ascii=False, indent=1), encoding="utf-8")

    # Contabiliza frames onde só o original tem som (música/ambiente do original)
    ro = np.array([rms(s) for s in segmentos(yo)])
    rc = np.array([rms(s) for s in segmentos(ler(saida))])
    only_orig_frames = int(((ro >= 0.01) & (rc < 0.01)).sum())

    for c in regs:
        del c["_y"], c["_mapa"]

    reg = {
        "adotado": bool(escolhido),
        "candidato_escolhido": escolhido["candidato"] if escolhido else None,
        "frames_only_orig_ambiente": only_orig_frames,
        "antes_ciclo14": resumo_met(antes),
        "depois_ciclo18": resumo_met(depois),
        "candidatos": regs,
        "descartados": [c["candidato"] for c in regs if not escolhido or c is not escolhido],
    }
    print(
        f"{vid:13s} | conj {reg['antes_ciclo14']['conjunto']:5.2f} -> {reg['depois_ciclo18']['conjunto']:5.2f} "
        f"| timbre {reg['antes_ciclo14']['timbre']:5.2f} -> {reg['depois_ciclo18']['timbre']:5.2f} "
        f"| f100 {reg['antes_ciclo14']['frames_100']:3d} -> {reg['depois_ciclo18']['frames_100']:3d} "
        f"| devF0 {reg['antes_ciclo14']['desvio_f0_pct']}->{reg['depois_ciclo18']['desvio_f0_pct']} "
        f"| adotado={reg['adotado']} ({reg['candidato_escolhido']})",
        flush=True,
    )
    return reg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", help="lista separada por virgula")
    a = ap.parse_args()
    ids = a.ids.split(",") if a.ids else IDS
    destino = BASE / "ciclo18/voz"
    videos = {vid: processar(vid, destino) for vid in ids}
    media = lambda chave, campo: round(float(np.mean([v[chave][campo] for v in videos.values()])), 2)
    resumo = {
        "ciclo": "ciclo18",
        "origem": "ciclo14",
        "metodo": "DTW voicing-aware (MFCC+logRMS+voicing) + WSOLA + contorno prosodico F0 (rubberband formant=preserved, "
                  "recentrado) + EQ espectral STFT F0-protegido (3-5 iterações) + envelope RMS fino sem amplificar silêncio",
        "trava_adocao": "conjunto > ciclo14 + 0.05 sem piorar desvio F0 > 1.0 pp e pico <= 0.985",
        "conjunto_medio_antes": media("antes_ciclo14", "conjunto"),
        "conjunto_medio_depois": media("depois_ciclo18", "conjunto"),
        "timbre_medio_antes": media("antes_ciclo14", "timbre"),
        "timbre_medio_depois": media("depois_ciclo18", "timbre"),
        "frames_100_total_antes": sum(v["antes_ciclo14"]["frames_100"] for v in videos.values()),
        "frames_100_total_depois": sum(v["depois_ciclo18"]["frames_100"] for v in videos.values()),
        "adotados": [v for v, r in videos.items() if r["adotado"]],
        "descartados_mantem_ciclo14": [v for v, r in videos.items() if not r["adotado"]],
        "videos": videos,
    }
    (destino / "resumo-voz-ciclo18.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(
        f"\nRESUMO CICLO 18 VOZ: conjunto {resumo['conjunto_medio_antes']} -> {resumo['conjunto_medio_depois']} "
        f"| timbre {resumo['timbre_medio_antes']} -> {resumo['timbre_medio_depois']} "
        f"| frames100 {resumo['frames_100_total_antes']} -> {resumo['frames_100_total_depois']} "
        f"| adotados={len(resumo['adotados'])}/12"
    )


if __name__ == "__main__":
    main()
