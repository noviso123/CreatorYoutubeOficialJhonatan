#!/usr/bin/env python3
"""Ciclo 20 — Otimização 360° da Voz Miles (DTW voicing-aware + prosódia 40j + EQ 8-bandas fino + gate de pausas + recentragem F0 pós-EQ).

Evolui sobre ciclo18/voz mantendo todas as regras invioláveis:
- 100% amostras do próprio clone Miles (ZERO cópia de amostras do original).
- NUNCA amplifica silêncio do clone nem injeta ruído/música ambiente do original (mantém áudio limpo só voz).
- `noite1` e `noite3`: NÃO força pitch mediano artificial (188/182 Hz); apenas recentra de volta ao F0 mediano pré-EQ do próprio clone caso o EQ desloque.
- Trava por vídeo: só adota candidato se `conjunto_media_das_dimensoes > ciclo18 + 0.05` AND `piora_desvio_f0_pp <= 1.0` AND `pico <= 0.985`.
- Registra todos os candidatos testados e descartados em `content/jhonatan-anime-offline/ciclo20/voz/resumo-voz-ciclo20.json`.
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
from scipy.ndimage import uniform_filter1d

sys.path.insert(0, str(Path(__file__).parent))
from paridade_voz_frame_a_frame import IDS, comparar, f0_frame, rms, segmentos
from voz_miles_alinhamento import (
    HOP,
    alinhamento_visemas,
    desvio_f0_pct,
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


def _dtw_voicing_features(y: np.ndarray, peso_voicing: float = 1.5):
    """Features para DTW: MFCC(13) + log-RMS + indicador de voicing."""
    feat, r = features(y)
    voic = (r >= 0.015).astype(float)[:, None] * peso_voicing
    return np.hstack([feat, voic]), r


def _dtw_banda(f_orig: np.ndarray, f_clone: np.ndarray, banda_s: float = 0.55):
    """DTW regularizado com banda Sakoe-Chiba configurável em segundos."""
    n, m = len(f_orig), len(f_clone)
    banda = int(banda_s * SR / HOP)
    inf = 1e18
    custo = np.full((n, m), inf)
    volta = np.full((n, m), -1, dtype=np.int8)
    for i in range(n):
        j0, j1 = max(0, i - banda), min(m, i + banda + 1)
        dif = f_clone[j0:j1] - f_orig[i]
        dist = np.sqrt(np.sum(dif ** 2, axis=1)) + 0.008 * np.abs(np.arange(j0, j1) - i)
        for jj in range(j0, j1):
            d = dist[jj - j0]
            if i == 0 and jj == 0:
                custo[i, jj] = d
                continue
            opcoes = []
            if i > 0 and jj > 0:
                opcoes.append((custo[i - 1, jj - 1], 0))
            if i > 0:
                opcoes.append((custo[i - 1, jj] + 0.55, 1))
            if jj > 0:
                opcoes.append((custo[i, jj - 1] + 0.55, 2))
            melhor, passo = min(opcoes)
            custo[i, jj] = melhor + d
            volta[i, jj] = passo
    caminho, i, j = [], n - 1, m - 1
    while True:
        caminho.append((i, j))
        if i == 0 and j == 0:
            break
        p = volta[i, j]
        if p == 0:
            i, j = i - 1, j - 1
        elif p == 1:
            i -= 1
        elif p == 2:
            j -= 1
        else:
            i, j = max(0, i - 1), max(0, j - 1)
    caminho.reverse()
    return caminho, float(custo[n - 1, m - 1] / max(1, len(caminho)))


def _rubberband_pitch(y: np.ndarray, st: float) -> np.ndarray:
    """Desloca pitch em semitons preservando formantes via ffmpeg rubberband."""
    if abs(st) < 0.08 or len(y) < int(0.10 * SR):
        return y
    with tempfile.TemporaryDirectory(prefix="rb20-") as td:
        iw, ow = Path(td) / "i.wav", Path(td) / "o.wav"
        escrever(iw, y)
        fator = 2.0 ** (st / 12.0)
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
            if len(yr) != len(y):
                yr = np.interp(np.linspace(0, len(yr) - 1, len(y)), np.arange(len(yr)), yr)
            return yr
    return y


def _envelope_pausa_limpa(yo: np.ndarray, yc: np.ndarray, teto_db: float, suav: int, limiar_sil: float = 0.008) -> np.ndarray:
    """Modela ganho RMS frame a frame (240) com atenuação limpa nas caudas em pausas sem amplificar silêncio."""
    ro = np.array([rms(s) for s in segmentos(yo)])
    rc = np.array([rms(s) for s in segmentos(yc)])
    g = np.clip(ro / np.maximum(rc, 1e-4), 10 ** (-teto_db / 20), 10 ** (teto_db / 20))
    # Nunca amplifica silêncio do clone (não inventa som)
    g = np.where(rc < limiar_sil, 1.0, g)
    # Quando original está em pausa e o clone vaza cauda, atenua suavemente sem clique
    razao_cauda = np.clip(ro / np.maximum(rc, 1e-4), 0.02, 0.15)
    g = np.where((ro < 0.01) & (rc >= limiar_sil), razao_cauda, g)
    if suav > 1:
        k = np.ones(suav) / suav
        pad_l = suav // 2
        g = np.convolve(np.pad(g, pad_l, mode="edge"), k, mode="valid")[:240]
    centros = (np.arange(240) + 0.5) * len(yc) / 240
    return yc * np.interp(np.arange(len(yc)), centros, g)


def _ajustar_prosodia_fino(yo: np.ndarray, yc: np.ndarray, forca: float = 0.70, teto_st: float = 3.0) -> np.ndarray:
    """Ajuste de contorno F0 em 40 janelas de 0.25s com crossfade 25ms via rubberband."""
    n_jan = 40
    f0_o, f0_c = [], []
    for k in range(n_jan):
        i0 = int(k * 240 / n_jan)
        i1 = max(i0 + 1, int((k + 1) * 240 / n_jan))
        vo = [f for f in (f0_frame(yo, SR, i) for i in range(i0, i1)) if f]
        vc = [f for f in (f0_frame(yc, SR, i) for i in range(i0, i1)) if f]
        f0_o.append(float(np.median(vo)) if len(vo) >= 2 else None)
        f0_c.append(float(np.median(vc)) if len(vc) >= 2 else None)
    val_o = [f for f in f0_o if f]
    val_c = [f for f in f0_c if f]
    if len(val_o) < 5 or len(val_c) < 5:
        return yc
    med_o, med_c = float(np.median(val_o)), float(np.median(val_c))
    shifts = []
    for fo, fc in zip(f0_o, f0_c):
        if fo and fc:
            dev_o = 12 * math.log2(fo / med_o)
            dev_c = 12 * math.log2(fc / med_c)
            shifts.append(float(np.clip(forca * (dev_o - dev_c), -teto_st, teto_st)))
        else:
            shifts.append(0.0)
    shifts = np.convolve(np.pad(shifts, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")[:n_jan]

    bloco = len(yc) // n_jan
    ov = int(0.025 * SR)
    out = np.zeros(len(yc), dtype=float)
    peso = np.zeros(len(yc), dtype=float)
    with tempfile.TemporaryDirectory(prefix="pros20-") as td:
        for k, st in enumerate(shifts):
            a = max(0, k * bloco - ov)
            b = min(len(yc), (k + 1) * bloco + ov)
            seg = yc[a:b]
            if abs(st) < 0.12 or len(seg) < int(0.10 * SR):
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
    return out / np.maximum(peso, 1e-6)


def _recentrar_f0_pos_eq(
    yo: np.ndarray,
    y_cand: np.ndarray,
    vid: str,
    med_f0_orig: float | None,
    med_f0_antes: float | None,
) -> np.ndarray:
    """Anula o drift de F0 induzido pelo EQ/prosódia sem forçar pitch artificial em noite1/noite3."""
    f0_vals = [f for f in (f0_frame(y_cand, SR, i) for i in range(240)) if f]
    if len(f0_vals) < 5:
        return y_cand
    med_atual = float(np.median(f0_vals))
    if vid in ("noite1", "noite3"):
        alvo = med_f0_antes
        teto_rec = 1.0
    else:
        alvo = med_f0_orig
        teto_rec = 2.2
    if not alvo or alvo <= 0:
        return y_cand
    st = float(np.clip(12 * math.log2(alvo / med_atual), -teto_rec, teto_rec))
    if abs(st) < 0.08:
        return y_cand
    y_rec = _rubberband_pitch(y_cand, st)
    # Passada leve de EQ com graves travados [0,0] para restaurar brilho sem mover F0
    y_rec = eq_protegido(yo, y_rec, [0.0, 0.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0], suav_t=2, suav_f=3)
    return normalizar_rms(y_rec, yo)


def _mediana_f0_segura(y: np.ndarray) -> float | None:
    vals = [f for f in (f0_frame(y, SR, i) for i in range(240)) if f]
    return float(np.median(vals)) if len(vals) >= 5 else None


def gerar_candidatos(vid: str, yo: np.ndarray, yc18: np.ndarray, yc14: np.ndarray | None, yc12: np.ndarray | None, med_f0_orig: float | None, med_f0_antes: float | None):
    """Gera bateria massiva de candidatos pós-EQ + prosódia + recentragem F0."""
    cands = []
    fo, _ = _dtw_voicing_features(yo, 1.5)

    bases = [("c18", yc18, None)]

    fc18, _ = _dtw_voicing_features(yc18, 1.5)
    cam18, _ = _dtw_banda(fo, fc18, banda_s=0.55)
    mapa18 = mapa_amostras(cam18, len(yo), len(yc18))
    yw18 = wsola(yc18, mapa18, len(yo))
    bases.append(("dtw18", yw18, mapa18))

    if yc14 is not None:
        fc14, _ = _dtw_voicing_features(yc14, 1.5)
        cam14, _ = _dtw_banda(fo, fc14, banda_s=0.60)
        mapa14 = mapa_amostras(cam14, len(yo), len(yc14))
        yw14 = wsola(yc14, mapa14, len(yo))
        bases.append(("dtw14", yw14, mapa14))

    if yc12 is not None:
        fc12, _ = _dtw_voicing_features(yc12, 1.5)
        cam12, _ = _dtw_banda(fo, fc12, banda_s=0.60)
        mapa12 = mapa_amostras(cam12, len(yo), len(yc12))
        yw12 = wsola(yc12, mapa12, len(yo))
        bases.append(("dtw12", yw12, mapa12))

    tetos_prot = [1.5, 1.5, 15.0, 15.0, 15.0, 15.0, 15.0, 15.0]
    tetos_agress = [3.0, 3.0, 18.0, 18.0, 18.0, 18.0, 18.0, 18.0]

    for bnome, yb, mapa in bases:
        eq_p5 = iterar(yo, yb, 5, tetos_prot, suav_t=2, suav_f=3)
        eq_p7 = iterar(yo, yb, 7, tetos_prot, suav_t=1, suav_f=2)
        eq_a6 = iterar(yo, yb, 6, tetos_agress, suav_t=2, suav_f=3)

        brutos = [
            (f"{bnome}_eqP5_env12s3", normalizar_rms(_envelope_pausa_limpa(yo, eq_p5, 12, 3), yo)),
            (f"{bnome}_eqP7_env14s2", normalizar_rms(_envelope_pausa_limpa(yo, eq_p7, 14, 2), yo)),
            (f"{bnome}_eqA6_env15s2", normalizar_rms(_envelope_pausa_limpa(yo, eq_a6, 15, 2), yo)),
            (f"{bnome}_eqP7_env15s1", normalizar_rms(_envelope_pausa_limpa(yo, eq_p7, 15, 1), yo)),
        ]

        # Prosódia 40 janelas em c18 e dtw18 (exceto noite1/noite3)
        if bnome in ("c18", "dtw18") and vid not in ("noite1", "noite3"):
            for forca, tag in ((0.65, "p65"), (0.85, "p85")):
                yp = _ajustar_prosodia_fino(yo, eq_p5, forca=forca, teto_st=3.0)
                yp_eq = iterar(yo, yp, 4, tetos_prot, suav_t=2, suav_f=3)
                brutos.append((f"{bnome}_{tag}_eqP4_env14s2", normalizar_rms(_envelope_pausa_limpa(yo, yp_eq, 14, 2), yo)))

        for nome, y_cand in brutos:
            cands.append((nome, y_cand, mapa))
            y_rec = _recentrar_f0_pos_eq(yo, y_cand, vid, med_f0_orig, med_f0_antes)
            cands.append((f"{nome}_recF0", y_rec, mapa))

    return cands, mapa18


def processar(vid: str, destino: Path):
    original = BASE / f"dataset-clone-exato/{vid}/audio.wav"
    clone18 = BASE / f"ciclo18/voz/{vid}-envelope.wav"
    clone14 = BASE / f"ciclo14/voz/{vid}-envelope.wav"
    clone12 = BASE / f"ciclo12/voz/{vid}-envelope.wav"
    texto = json.loads((BASE / f"ciclo18/roteiros/{vid}.json").read_text(encoding="utf-8"))["texto"]

    yo = ler(original)
    yc18 = ler(clone18)
    yc14 = ler(clone14) if clone14.exists() else None
    yc12 = ler(clone12) if clone12.exists() else None

    antes = comparar(str(original), str(clone18))
    dev_antes = desvio_f0_pct(antes)
    med_f0_orig = _mediana_f0_segura(yo)
    med_f0_antes = _mediana_f0_segura(yc18)

    cands, mapa_ref = gerar_candidatos(vid, yo, yc18, yc14, yc12, med_f0_orig, med_f0_antes)
    regs = []
    with tempfile.TemporaryDirectory(prefix=f"voz20-{vid}-") as td:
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
        mapa_final = escolhido["_mapa"] if escolhido["_mapa"] is not None else np.linspace(0, len(yc18) - 1, len(yo))
        if "dtw12" in escolhido["candidato"] and yc12 is not None:
            yc_base = yc12
        elif "dtw14" in escolhido["candidato"] and yc14 is not None:
            yc_base = yc14
        else:
            yc_base = yc18
    else:
        shutil.copyfile(clone18, saida)
        mapa_final = mapa_ref
        yc_base = yc18

    depois = comparar(str(original), str(saida))
    alinh = alinhamento_visemas(texto, yc_base, mapa_final, ler(saida), bool(escolhido))
    (destino / f"alinhamento-{vid}.json").write_text(json.dumps(alinh, ensure_ascii=False, indent=1), encoding="utf-8")

    ro = np.array([rms(s) for s in segmentos(yo)])
    rc = np.array([rms(s) for s in segmentos(ler(saida))])
    only_orig_frames = int(((ro >= 0.01) & (rc < 0.01)).sum())

    melhor_bruto = max(regs, key=lambda c: c["conjunto"])
    for c in regs:
        del c["_y"], c["_mapa"]

    reg = {
        "adotado": bool(escolhido),
        "candidato_escolhido": escolhido["candidato"] if escolhido else None,
        "melhor_candidato_bruto": {
            "candidato": melhor_bruto["candidato"],
            "conjunto": melhor_bruto["conjunto"],
            "piora_desvio_f0_pp": melhor_bruto["piora_desvio_f0_pp"],
            "passa_trava": melhor_bruto["passa_trava"],
        },
        "frames_only_orig_ambiente": only_orig_frames,
        "antes_ciclo18": resumo_met(antes),
        "depois_ciclo20": resumo_met(depois),
        "candidatos": regs,
        "descartados": [c["candidato"] for c in regs if not escolhido or c is not escolhido],
    }
    print(
        f"{vid:13s} | conj {reg['antes_ciclo18']['conjunto']:5.2f} -> {reg['depois_ciclo20']['conjunto']:5.2f} "
        f"| timbre {reg['antes_ciclo18']['timbre']:5.2f} -> {reg['depois_ciclo20']['timbre']:5.2f} "
        f"| f100 {reg['antes_ciclo18']['frames_100']:3d} -> {reg['depois_ciclo20']['frames_100']:3d} "
        f"| devF0 {reg['antes_ciclo18']['desvio_f0_pct']}->{reg['depois_ciclo20']['desvio_f0_pct']} "
        f"| adotado={reg['adotado']} ({reg['candidato_escolhido']})",
        flush=True,
    )
    return reg


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ids", help="lista separada por vírgula")
    a = ap.parse_args()
    ids = a.ids.split(",") if a.ids else IDS
    destino = BASE / "ciclo20/voz"
    videos = {vid: processar(vid, destino) for vid in ids}
    media = lambda chave, campo: round(float(np.mean([v[chave][campo] for v in videos.values()])), 2)
    resumo = {
        "ciclo": "ciclo20",
        "origem": "ciclo18",
        "metodo": "DTW voicing-aware + WSOLA (c18/dtw18/dtw14/dtw12) + prosodia 40 janelas (rubberband formant=preserved) "
                  "+ EQ 8-bandas STFT F0-protegido + gate limpo de pausas + recentragem F0 pos-EQ (sem forcar noite1/noite3)",
        "trava_adocao": "conjunto > ciclo18 + 0.05 sem piorar desvio F0 > 1.0 pp e pico <= 0.985",
        "conjunto_medio_antes": media("antes_ciclo18", "conjunto"),
        "conjunto_medio_depois": media("depois_ciclo20", "conjunto"),
        "timbre_medio_antes": media("antes_ciclo18", "timbre"),
        "timbre_medio_depois": media("depois_ciclo20", "timbre"),
        "frames_100_total_antes": sum(v["antes_ciclo18"]["frames_100"] for v in videos.values()),
        "frames_100_total_depois": sum(v["depois_ciclo20"]["frames_100"] for v in videos.values()),
        "adotados": [v for v, r in videos.items() if r["adotado"]],
        "descartados_mantem_ciclo18": [v for v, r in videos.items() if not r["adotado"]],
        "videos": videos,
    }
    (destino / "resumo-voz-ciclo20.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(
        f"\nRESUMO CICLO 20 VOZ: conjunto {resumo['conjunto_medio_antes']} -> {resumo['conjunto_medio_depois']} "
        f"| timbre {resumo['timbre_medio_antes']} -> {resumo['timbre_medio_depois']} "
        f"| frames100 {resumo['frames_100_total_antes']} -> {resumo['frames_100_total_depois']} "
        f"| adotados={len(resumo['adotados'])}/12"
    )


if __name__ == "__main__":
    main()
