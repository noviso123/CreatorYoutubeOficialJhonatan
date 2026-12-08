#!/usr/bin/env python3
"""Paridade frame a frame (criterio 100% por frame, sem nota que esconda).

Compara recriacao contra original frame correspondente (mesmo indice;
se duracoes diferem, reamostra a recriacao p/ o nº de frames do original
e registra a diferenca de duracao como defeito). Paridade por frame =
0,5*SSIM + 0,3*histograma + 0,2*(1-MAE/255), em 180x320. 100 so com
frame identico. Reporta media, minima, % frames >=99,9 / >=95 / >=90,
piores frames e audio (duracao, F0, RMS, correlacao de envelope por frame).

Portável Windows/Linux: usa tempfile.TemporaryDirectory e aceita tanto
arquivos .mp4 quanto pastas do dataset-clone-exato (<id>/frames + audio.wav).
Se um caminho .mp4 não existir localmente (ex.: caminho antigo do Linux
em inventario.json), resolve automaticamente para a pasta correspondente em
content/jhonatan-anime-offline/dataset-clone-exato/<id>/.
"""
import argparse
import json
import subprocess
import tempfile
import wave
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT / "content/jhonatan-anime-offline/dataset-clone-exato"
_INV_CACHE = None


def _resolver_origem(p):
    """Retorna Path existente (arquivo de vídeo ou pasta do dataset)."""
    path = Path(p)
    if path.exists():
        return path
    # Tenta resolver por ID direto em dataset-clone-exato/<id>
    cand_dir = DATASET_DIR / path.stem
    if (cand_dir / "frames").is_dir():
        return cand_dir
    # Tenta casar pelo video_original registrado no inventario.json
    global _INV_CACHE
    inv_path = DATASET_DIR / "inventario.json"
    if _INV_CACHE is None and inv_path.exists():
        _INV_CACHE = json.loads(inv_path.read_text(encoding="utf-8")).get("videos", [])
    if _INV_CACHE:
        p_str = str(p).replace("\\", "/")
        for item in _INV_CACHE:
            vo = str(item.get("video_original", "")).replace("\\", "/")
            if vo == p_str or Path(vo).name == path.name or item.get("id") == str(p):
                ds = DATASET_DIR / item["id"]
                if (ds / "frames").is_dir():
                    return ds
    return path


def frames_video(p, n_alvo=None):
    """Decodifica via ffmpeg rawvideo 180x320 rgb24 (arquivo ou pasta dataset)."""
    src = _resolver_origem(p)
    if src.is_dir():
        frames_dir = src / "frames"
        padrao = str(frames_dir / "frame_%04d.jpg")
        arqs = sorted(frames_dir.glob("frame_*.jpg"))
        n = len(arqs)
        if not n:
            raise FileNotFoundError(f"Sem frames em {frames_dir}")
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-framerate", "24", "-i", padrao,
             "-vf", "scale=180:320", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True,
        )
        tam = 180 * 320 * 3
        dados = proc.stdout[:len(proc.stdout) // tam * tam]
        arr = np.frombuffer(dados, dtype=np.uint8).reshape(-1, 320, 180, 3)
        dur = round(n / 24.0, 3)
        if n_alvo and len(arr) != n_alvo:
            idx = np.linspace(0, len(arr) - 1, n_alvo).round().astype(int)
            arr = arr[idx]
        return arr, {"frames": int(len(arr)), "frames_originais": n, "duracao_s": dur}

    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=nb_frames,duration,r_frame_rate",
         "-of", "json", str(src)],
        capture_output=True, text=True, check=True,
    )
    s = json.loads(r.stdout)["streams"][0]
    n = int(s.get("nb_frames") or 0)
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(src), "-vf", "scale=180:320",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True,
    )
    tam = 180 * 320 * 3
    dados = proc.stdout[:len(proc.stdout) // tam * tam]
    arr = np.frombuffer(dados, dtype=np.uint8).reshape(-1, 320, 180, 3)
    if n_alvo and len(arr) != n_alvo:
        idx = np.linspace(0, len(arr) - 1, n_alvo).round().astype(int)
        arr = arr[idx]
    return arr, {
        "frames": int(len(arr)),
        "frames_originais": n,
        "duracao_s": round(float(s["duration"]), 3),
    }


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
    src = _resolver_origem(p)
    wav_direto = (src / "audio.wav") if src.is_dir() else (src if src.suffix.lower() == ".wav" else None)
    if wav_direto and wav_direto.exists():
        with wave.open(str(wav_direto)) as w:
            sr, n = w.getframerate(), w.getnframes()
            y = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float) / 32768
    else:
        with tempfile.TemporaryDirectory(prefix="paridade-aud-") as td:
            tmp = Path(td) / f"paridade-{src.stem}.wav"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn",
                 "-ac", "1", "-ar", "22050", "-c:a", "pcm_s16le", str(tmp)],
                check=True,
            )
            with wave.open(str(tmp)) as w:
                sr, n = w.getframerate(), w.getnframes()
                y = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float) / 32768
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


def comparar_arrays(orig, recr):
    """Calcula a paridade visual por frame diretamente de arrays (N, 320, 180, 3)."""
    paridades = []
    for a, b in zip(orig, recr):
        mae = float(np.mean(np.abs(a.astype(float) - b.astype(float))))
        p = 100 * (
            0.5 * max(0.0, ssim(a.mean(2), b.mean(2)))
            + 0.3 * float(np.minimum(hist(a), hist(b)).sum())
            + 0.2 * (1 - mae / 255)
        )
        paridades.append(round(p, 2))
    return np.array(paridades)


def comparar(original, recriado):
    orig, info_o = frames_video(original)
    recr, info_r = frames_video(recriado, n_alvo=len(orig))
    par = comparar_arrays(orig, recr)
    paridades = [float(x) for x in par]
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
    ap.add_argument("original")
    ap.add_argument("recriado")
    ap.add_argument("--saida")
    a = ap.parse_args()
    res = comparar(a.original, a.recriado)
    if a.saida:
        Path(a.saida).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "paridade_por_frame"}, ensure_ascii=False, indent=1))
