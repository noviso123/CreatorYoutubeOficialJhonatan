#!/usr/bin/env python3
"""Prosodia interna do clone Miles: contorno de F0 por janela.

Mede F0 mediano em janelas de 0,4s vozeadas do original aprovado e do
clone ja casado em envelope/F0 medio/RMS/timbre (ciclo9), e aplica
pitch shift suave por janela (ffmpeg rubberband formant preserved,
duracao intacta, teto +-2 semitons, forca parcial) p/ aproximar a
curva de entonacao sem mudar pausas/envelope/RMS. Nao copia audio.
Noite1/noite3 (F0 original 188/182 Hz, decisao do Jhonatan pendente)
recebem o mesmo teto suave, sem degradar timbre. So adota se a
correlacao do contorno melhorar sem piorar F0 mediano/envelope/RMS;
senao mantem o clone anterior e registra o descarte. Identidade so o
Jhonatan aprova ouvindo. Licenca XTTS CPML nao-comercial continua.
"""
import argparse, json, math, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from voz_miles_envelope import ler, escrever, SR
from paridade_frame_a_frame import audio_info, f0_mediano

JANELA = int(SR * 0.4)


def f0_janela(seg):
    jan, passo = int(SR * 0.04), int(SR * 0.02)
    f0s = []
    for ini in range(0, max(0, len(seg) - jan), passo):
        s = seg[ini:ini + jan]
        if np.sqrt(np.mean(s ** 2)) < 0.02:
            continue
        s = s - s.mean()
        corr = np.correlate(s, s, mode="full")[jan - 1:]
        if corr[0] <= 0:
            continue
        corr = corr / corr[0]
        lo, hi = int(SR / 400), int(SR / 60)
        pico = lo + int(np.argmax(corr[lo:hi]))
        if corr[pico] > 0.35:
            f0s.append(SR / pico)
    return float(np.median(f0s)) if len(f0s) >= 3 else None


def contorno(y):
    return [f0_janela(y[i:i + JANELA])
            for i in range(0, len(y) - JANELA // 2, JANELA)]


def pitch_shift(seg, semitons):
    if abs(semitons) < 0.05:
        return seg
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "a.wav", Path(tmp) / "b.wav"
        escrever(a, seg)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a),
                        "-af", f"rubberband=pitch={2 ** (semitons / 12):.4f}"
                               ":formant=preserved", str(b)], check=True)
        y = ler(b)
    if len(y) < len(seg):
        y = np.pad(y, (0, len(seg) - len(y)))
    return y[:len(seg)]


def corr_contorno(co, cc):
    pares = [(a, b) for a, b in zip(co, cc) if a and b]
    if len(pares) < 4:
        return None, len(pares)
    a = np.log([p[0] for p in pares]); b = np.log([p[1] for p in pares])
    if a.std() == 0 or b.std() == 0:
        return None, len(pares)
    return round(float(np.corrcoef(a, b)[0, 1]), 3), len(pares)


def prosodia(original, clone, saida, forca=0.6, teto=2.0, recentrar=False):
    yo, yc = ler(original), ler(clone)
    co, cc = contorno(yo), contorno(yc)
    corr_antes, n_pares = corr_contorno(co, cc)
    # semitons por janela (suavizado com vizinhas, teto, forca parcial)
    semis = []
    for a, b in zip(co, cc):
        if a and b:
            semis.append(float(np.clip(12 * math.log2(a / b) * forca,
                                       -teto, teto)))
        else:
            semis.append(0.0)
    semis = [float(np.mean(semis[max(0, i - 1):i + 2]))
             for i in range(len(semis))]
    y = np.zeros_like(yc)
    fade = int(SR * 0.03)
    for i, st in enumerate(semis):
        ini, fim = i * JANELA, min(len(yc), (i + 1) * JANELA)
        if ini >= len(yc):
            break
        seg = pitch_shift(yc[ini:fim].copy(), st)
        if i and fade:
            rampa = np.linspace(0, 1, min(fade, len(seg)))
            seg[:len(rampa)] = seg[:len(rampa)] * rampa + \
                yc[ini:ini + len(rampa)] * (1 - rampa)
        y[ini:fim] = seg
    if len(semis) * JANELA < len(yc):
        y[len(semis) * JANELA:] = yc[len(semis) * JANELA:]
    if recentrar:
        # ciclo11: contorno por janela desloca a mediana; recentra o F0
        # mediano no original com shift global suave (teto 1,5 semitom)
        f0o_tmp, f0y_tmp = f0_mediano(yo, SR), f0_mediano(y, SR)
        if f0o_tmp and f0y_tmp:
            st = float(np.clip(12 * math.log2(f0o_tmp / f0y_tmp), -1.5, 1.5))
            y = pitch_shift(y, st)
    rms_alvo = float(np.sqrt(np.mean(yo ** 2)))
    rms_y = float(np.sqrt(np.mean(y ** 2))) or 1e-9
    y = np.clip(y * (rms_alvo / rms_y), -0.98, 0.98)
    escrever(saida, y)
    yf = ler(saida)
    corr_depois, _ = corr_contorno(co, contorno(yf))
    _, _, envo = audio_info(original, 240)
    _, _, env_antes = audio_info(clone, 240)
    _, _, env_depois = audio_info(saida, 240)
    corr_env = lambda a, b: round(float(np.corrcoef(a, b)[0, 1]), 3) \
        if a.std() > 0 and b.std() > 0 else None
    f0o, f0a, f0d = f0_mediano(yo, SR), f0_mediano(yc, SR), f0_mediano(yf, SR)
    desvio = lambda f: round(abs(f - f0o) / f0o * 100, 2) if f and f0o else None
    adotado = bool(corr_antes is not None and corr_depois is not None
                   and corr_depois > corr_antes
                   and (desvio(f0d) if desvio(f0d) is not None else 99)
                   <= (desvio(f0a) if desvio(f0a) is not None else 0) + 1.0
                   and (corr_env(envo, env_depois) or 0)
                   >= (corr_env(envo, env_antes) or 0) - 0.02)
    if not adotado:
        escrever(saida, yc)  # mantem clone anterior, registra descarte
        yf = ler(saida)
    met = {
        "janelas_s": 0.4, "pares_contorno": n_pares,
        "correlacao_contorno_antes": corr_antes,
        "correlacao_contorno_depois": corr_depois,
        "semitons_por_janela": [round(s, 2) for s in semis],
        "f0_original_hz": f0o, "f0_antes_hz": f0a, "f0_depois_hz": f0d,
        "desvio_f0_antes_pct": desvio(f0a),
        "desvio_f0_depois_pct": desvio(f0d),
        "rms_original": round(rms_alvo, 4),
        "rms_depois": round(float(np.sqrt(np.mean(yf ** 2))), 4),
        "correlacao_envelope_antes": corr_env(envo, env_antes),
        "correlacao_envelope_depois": corr_env(envo, env_depois),
        "forca": forca, "teto_semitons": teto, "recentrar_f0": recentrar, "adotado": adotado,
        "limite": "contorno F0 aproximado nao e identidade; timbre/"
                  "prosodia internos seguem longe, aprovacao ouvindo",
    }
    Path(str(saida) + ".json").write_text(
        json.dumps(met, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(met, ensure_ascii=False))
    return met


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("original"); ap.add_argument("clone")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--forca", type=float, default=0.6)
    ap.add_argument("--teto", type=float, default=2.0)
    ap.add_argument("--recentrar", action="store_true")
    a = ap.parse_args()
    prosodia(a.original, a.clone, a.saida, a.forca, a.teto, a.recentrar)
