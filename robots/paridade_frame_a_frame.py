#!/usr/bin/env python3
"""Paridade frame a frame (criterio 100% por frame, sem nota que esconda).

Compara recriacao contra original frame correspondente (mesmo indice;
se duracoes diferem, reamostra a recriacao p/ o nº de frames do original
e registra a diferenca de duracao como defeito). Paridade por frame =
0,5*SSIM + 0,3*histograma + 0,2*(1-MAE/255), em 180x320. 100 so com
frame identico. Reporta media, minima, % frames >=99,9 / >=95 / >=90,
piores frames e audio (duracao, F0, RMS, correlacao de envelope por frame).
"""
import argparse, json, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def frames_video(p, n_alvo=None):
    """Decodifica via ffmpeg rawvideo 180x320 rgb24."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=nb_frames,duration,r_frame_rate",
                        "-of", "json", str(p)], capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)["streams"][0]
    n = int(s.get("nb_frames") or 0)
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(p), "-vf", "scale=180:320",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True)
    tam = 180 * 320 * 3
    dados = proc.stdout[:len(proc.stdout) // tam * tam]
    arr = np.frombuffer(dados, dtype=np.uint8).reshape(-1, 320, 180, 3)
    if n_alvo and len(arr) != n_alvo:
        idx = np.linspace(0, len(arr) - 1, n_alvo).round().astype(int)
        arr = arr[idx]
    return arr, {"frames": int(len(arr)), "frames_originais": n,
                 "duracao_s": round(float(s["duration"]), 3)}


def ssim(a, b):
    a, b = a.astype(float), b.astype(float)
    ma, mb = a.mean(), b.mean()
    va, vb = a.var(), b.var()
    cov = ((a - ma) * (b - mb)).mean()
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return float(((2 * ma * mb + c1) * (2 * cov + c2)) /
                 ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2)))


def hist(a):
    hs = [np.histogram(a[:, :, c], bins=32, range=(0, 255))[0] for c in range(3)]
    h = np.concatenate(hs).astype(float)
    return h / max(1.0, h.sum())


def audio_info(p, n_frames):
    tmp = Path("/tmp") / f"paridade-{Path(p).stem}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), "-vn",
                    "-ac", "1", "-ar", "22050", "-c:a", "pcm_s16le", str(tmp)],
                   check=True)
    with wave.open(str(tmp)) as w:
        sr, n = w.getframerate(), w.getnframes()
        y = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float) / 32768
    # envelope RMS por frame do original (10s/240 frames aprox)
    env = []
    for i in range(n_frames):
        seg = y[int(i * len(y) / n_frames):int((i + 1) * len(y) / n_frames)]
        env.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0)
    return y, sr, np.array(env)


def f0_mediano(y, sr):
    jan, passo = int(sr * 0.04), int(sr * 0.02)
    f0s = []
    for ini in range(0, max(0, len(y) - jan), passo):
        seg = y[ini:ini + jan]
        if np.sqrt(np.mean(seg ** 2)) < 0.02:
            continue
        seg = seg - seg.mean()
        corr = np.correlate(seg, seg, mode="full")[jan - 1:]
        if corr[0] <= 0:
            continue
        corr = corr / corr[0]
        lo, hi = int(sr / 400), int(sr / 60)
        pico = lo + int(np.argmax(corr[lo:hi]))
        if corr[pico] > 0.35:
            f0s.append(sr / pico)
    return round(float(np.median(f0s)), 1) if f0s else None


def comparar(original, recriado):
    orig, info_o = frames_video(original)
    recr, info_r = frames_video(recriado, n_alvo=len(orig))
    paridades = []
    for a, b in zip(orig, recr):
        mae = float(np.mean(np.abs(a.astype(float) - b.astype(float))))
        p = 100 * (0.5 * max(0.0, ssim(a.mean(2), b.mean(2)))
                   + 0.3 * float(np.minimum(hist(a), hist(b)).sum())
                   + 0.2 * (1 - mae / 255))
        paridades.append(round(p, 2))
    par = np.array(paridades)
    yo, sro, envo = audio_info(original, len(orig))
    yr, srr, envr = audio_info(recriado, len(orig))
    corr_env = (float(np.corrcoef(envo, envr)[0, 1])
                if envo.std() > 0 and envr.std() > 0 else None)
    piores = np.argsort(par)[:8]
    return {
        "original": str(original), "recriado": str(recriado),
        "frames_original": info_o, "frames_recriado": info_r,
        "paridade_media": round(float(par.mean()), 2),
        "paridade_minima": round(float(par.min()), 2),
        "paridade_mediana": round(float(np.median(par)), 2),
        "frames_100": int((par >= 99.9).sum()),
        "frames_95_mais": int((par >= 95).sum()),
        "frames_90_mais": int((par >= 90).sum()),
        "total_frames": int(len(par)),
        "pct_frames_100": round(100 * float((par >= 99.9).mean()), 2),
        "piores_frames": [{"frame": int(i + 1), "paridade": float(par[i])}
                          for i in piores],
        "paridade_por_frame": paridades,
        "audio": {
            "duracao_original_s": round(len(yo) / sro, 2),
            "duracao_recriado_s": round(len(yr) / srr, 2),
            "f0_original_hz": f0_mediano(yo, sro),
            "f0_recriado_hz": f0_mediano(yr, srr),
            "rms_original": round(float(np.sqrt(np.mean(yo ** 2))), 4),
            "rms_recriado": round(float(np.sqrt(np.mean(yr ** 2))), 4),
            "correlacao_envelope_por_frame": round(corr_env, 3) if corr_env is not None else None,
        },
        "veredito_criterio_100": bool((par >= 99.9).all()),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("original"); ap.add_argument("recriado")
    ap.add_argument("--saida")
    a = ap.parse_args()
    res = comparar(a.original, a.recriado)
    if a.saida:
        Path(a.saida).write_text(json.dumps(res, ensure_ascii=False, indent=1),
                                 encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items()
                      if k != "paridade_por_frame"}, ensure_ascii=False, indent=1))
