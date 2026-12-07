#!/usr/bin/env python3
"""Aproxima timbre do clone Miles do original sem mudar F0/RMS/envelope.

Casamento espectral suave: mede energia media por banda (log) do original
aprovado e do clone ja casado em envelope/F0/RMS (ciclo8), aplica EQ de
fase zero (FFT, ganho por banda limitado e interpolado, forca parcial)
sobre o clone e renormaliza o RMS ao original. Nao copia audio, nao muda
pitch/duracao/pausas; noite1/noite3 (F0 original 188/182 Hz) recebem o
mesmo EQ suave, sem degradar timbre p/ casar F0. Identidade so o Jhonatan
aprova ouvindo. Licenca XTTS CPML nao-comercial continua valendo.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from voz_miles_envelope import ler, escrever, SR
from paridade_frame_a_frame import audio_info, f0_mediano

BANDAS = [(80, 200), (200, 400), (400, 800), (800, 1600),
          (1600, 3200), (3200, 6400), (6400, 10000)]


def espectro_bandas(y):
    """Energia relativa por banda + centroide, so em trechos vozeados."""
    jan = 2048
    mags = []
    for i in range(0, max(1, len(y) - jan), jan // 2):
        seg = y[i:i + jan]
        if np.sqrt(np.mean(seg ** 2)) > 0.02:
            mags.append(np.abs(np.fft.rfft(seg * np.hanning(jan))))
    if not mags:
        mags = [np.abs(np.fft.rfft(y[:jan] * np.hanning(min(jan, len(y)))))]
    mag = np.mean(mags, axis=0)
    freqs = np.fft.rfftfreq(jan, 1 / SR)
    energia = []
    for a, b in BANDAS:
        m = (freqs >= a) & (freqs < b)
        energia.append(float(np.mean(mag[m] ** 2)) if m.any() else 1e-12)
    energia = np.array(energia)
    energia /= energia.sum()
    centroide = float((freqs * mag).sum() / max(mag.sum(), 1e-12))
    return energia, centroide


def aplicar_eq(y, ganhos_db):
    """EQ fase zero: ganho suave interpolado em log-freq, forca parcial."""
    n = len(y)
    spec = np.fft.rfft(y)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    centros = np.array([np.sqrt(a * b) for a, b in BANDAS])
    ganho = np.interp(np.log(np.maximum(freqs, 20)),
                      np.log(centros), ganhos_db,
                      left=ganhos_db[0], right=ganhos_db[-1])
    ganho[freqs < 60] = 0.0
    return np.fft.irfft(spec * 10 ** (ganho / 20), n)


def timbre(original, clone, saida, forca=0.55, teto_db=5.0):
    yo, yc = ler(original), ler(clone)
    eo, co = espectro_bandas(yo)
    ec, cc = espectro_bandas(yc)
    razao_db = 10 * np.log10(np.maximum(eo, 1e-9) / np.maximum(ec, 1e-9))
    ganhos = np.clip(razao_db * forca, -teto_db, teto_db)
    y = aplicar_eq(yc, ganhos)
    rms_alvo = float(np.sqrt(np.mean(yo ** 2)))
    rms_y = float(np.sqrt(np.mean(y ** 2))) or 1e-9
    y = y * (rms_alvo / rms_y)
    pico = float(np.max(np.abs(y))) or 1e-9
    if pico > 0.98:
        y = 0.98 * np.tanh(y / 0.98)
        rms_y = float(np.sqrt(np.mean(y ** 2))) or 1e-9
        y = np.clip(y * min(rms_alvo / rms_y, 1.1), -0.98, 0.98)
    escrever(saida, y)
    e2, c2 = espectro_bandas(ler(saida))
    dist = lambda e: round(float(np.sqrt(np.mean(
        (10 * np.log10(np.maximum(e, 1e-9) /
                        np.maximum(eo, 1e-9))) ** 2))), 3)
    _, _, envo = audio_info(original, 240)
    _, _, env_antes = audio_info(clone, 240)
    _, _, env_depois = audio_info(saida, 240)
    corr = lambda a, b: round(float(np.corrcoef(a, b)[0, 1]), 3) \
        if a.std() > 0 and b.std() > 0 else None
    yf = ler(saida)
    met = {
        "bandas_hz": BANDAS,
        "ganhos_db": [round(float(g), 2) for g in ganhos],
        "distancia_espectral_db_antes": dist(ec),
        "distancia_espectral_db_depois": dist(e2),
        "centroide_original_hz": round(co),
        "centroide_antes_hz": round(cc),
        "centroide_depois_hz": round(c2),
        "f0_original_hz": f0_mediano(yo, SR),
        "f0_antes_hz": f0_mediano(yc, SR),
        "f0_depois_hz": f0_mediano(yf, SR),
        "rms_original": round(rms_alvo, 4),
        "rms_depois": round(float(np.sqrt(np.mean(yf ** 2))), 4),
        "correlacao_envelope_antes": corr(envo, env_antes),
        "correlacao_envelope_depois": corr(envo, env_depois),
        "forca": forca, "teto_db": teto_db,
        "limite": "EQ espectral nao e identidade; timbre/prosodia "
                  "internos seguem longe, aprovacao ouvindo",
    }
    Path(str(saida) + ".json").write_text(
        json.dumps(met, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(met, ensure_ascii=False))
    return met


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("original"); ap.add_argument("clone")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--forca", type=float, default=0.55)
    a = ap.parse_args()
    timbre(a.original, a.clone, a.saida, a.forca)
