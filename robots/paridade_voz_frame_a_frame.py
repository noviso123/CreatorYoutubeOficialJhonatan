#!/usr/bin/env python3
"""Paridade de VOZ frame a frame (criterio Jhonatan 07/12/2026 ~16:09).

Tudo da voz 100% em cada frame (240/vídeo) contra o original:
tom/F0, volume/RMS, envelope/pausas/ritmo, timbre espectral e
prosódia (contorno de F0 relativo). 100 só com frame idêntico na
dimensão; sanidade original vs ele mesmo = 100 em tudo. Média perto
não é identidade: reporta média/mínima e frames em 100 (>=99,9) por
dimensão e no conjunto (todas as dimensões >=99,9 no mesmo frame).

Escalas (transparentes, sem inflar):
- tom: 100 - 25*|semitons entre F0s| (4 semitons = 0); silêncio nos
  dois = 100; um sonoro e outro silêncio = 0.
- volume: 100*min(RMS)/max(RMS) do frame.
- envelope/pausa: RMS normalizado pela mediana sonora de cada áudio,
  100*min/max do normalizado (forma/pausa, independente de volume).
- timbre: 100 - 20*distância RMS em dB entre 8 bandas espectrais
  (5 dB = 0); silêncio nos dois = 100.
- prosódia: 100 - 25*|diferença do desvio de F0 vs mediana própria,
  em semitons|; silêncio nos dois = 100.
"""
import argparse, json, math, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline"
IDS = ["noite1", "noite2", "noite3", "story1", "story2", "story3",
       "story4", "story5", "story6", "orla", "treino", "apresentacao"]
N_FRAMES = 240
LIMIAR_SILENCIO = 0.01


def ler_wav(p):
    with wave.open(str(p)) as w:
        sr, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
        y = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float) / 32768
    if ch > 1:
        y = y.reshape(-1, ch).mean(1)
    return y, sr


def segmentos(y, n=N_FRAMES):
    return [y[int(i * len(y) / n):int((i + 1) * len(y) / n)]
            for i in range(n)]


def rms(seg):
    return float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0


def f0_frame(y, sr, i, n=N_FRAMES):
    """F0 por autocorrelação em janela de 80ms centrada no frame."""
    centro = int((i + 0.5) * len(y) / n)
    jan = int(sr * 0.08)
    seg = y[max(0, centro - jan // 2):centro + jan // 2]
    if len(seg) < jan // 2 or rms(seg) < 0.02:
        return None
    seg = seg - seg.mean()
    corr = np.correlate(seg, seg, mode="full")[len(seg) - 1:]
    if corr[0] <= 0:
        return None
    corr = corr / corr[0]
    lo, hi = int(sr / 400), int(sr / 60)
    pico = lo + int(np.argmax(corr[lo:hi]))
    return sr / pico if corr[pico] > 0.35 else None


def bandas(seg, sr):
    if len(seg) < 64:
        return np.zeros(8)
    esp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    freqs = np.fft.rfftfreq(len(seg), 1 / sr)
    bordas = [80, 160, 320, 640, 1280, 2560, 5120, 8000, 11025]
    out = []
    for a, b in zip(bordas[:-1], bordas[1:]):
        m = (freqs >= a) & (freqs < b)
        out.append(float(esp[m].sum()) if m.any() else 0.0)
    out = np.array(out)
    total = out.sum()
    return out / total if total > 0 else out


def comparar(original, recriado):
    yo, sro = ler_wav(original)
    yr, srr = ler_wav(recriado)
    segs_o, segs_r = segmentos(yo), segmentos(yr)
    rms_o = np.array([rms(s) for s in segs_o])
    rms_r = np.array([rms(s) for s in segs_r])
    f0_o = [f0_frame(yo, sro, i) for i in range(N_FRAMES)]
    f0_r = [f0_frame(yr, srr, i) for i in range(N_FRAMES)]
    med_rms_o = np.median(rms_o[rms_o >= LIMIAR_SILENCIO]) \
        if (rms_o >= LIMIAR_SILENCIO).any() else 1.0
    med_rms_r = np.median(rms_r[rms_r >= LIMIAR_SILENCIO]) \
        if (rms_r >= LIMIAR_SILENCIO).any() else 1.0
    med_f0_o = np.median([f for f in f0_o if f]) if any(f0_o) else None
    med_f0_r = np.median([f for f in f0_r if f]) if any(f0_r) else None

    dims = {k: [] for k in
            ("tom_f0", "volume_rms", "envelope_pausa_ritmo",
             "timbre_espectral", "prosodia_contorno")}
    for i in range(N_FRAMES):
        sil_o, sil_r = rms_o[i] < LIMIAR_SILENCIO, rms_r[i] < LIMIAR_SILENCIO
        # volume
        dims["volume_rms"].append(
            100.0 if sil_o and sil_r else
            100.0 * min(rms_o[i], rms_r[i]) / max(rms_o[i], rms_r[i], 1e-9))
        # envelope/pausa (forma normalizada)
        no, nr = rms_o[i] / med_rms_o, rms_r[i] / med_rms_r
        dims["envelope_pausa_ritmo"].append(
            100.0 if sil_o and sil_r else
            100.0 * min(no, nr) / max(no, nr, 1e-9))
        # tom e prosódia
        if sil_o and sil_r:
            dims["tom_f0"].append(100.0)
            dims["prosodia_contorno"].append(100.0)
        elif not f0_o[i] and not f0_r[i]:
            # sem pitch detectavel nos dois (consoante/silencio): igual
            dims["tom_f0"].append(100.0)
            dims["prosodia_contorno"].append(100.0)
        elif f0_o[i] and f0_r[i]:
            st = abs(12 * math.log2(f0_o[i] / f0_r[i]))
            dims["tom_f0"].append(max(0.0, 100.0 - 25.0 * st))
            dev_o = 12 * math.log2(f0_o[i] / med_f0_o)
            dev_r = 12 * math.log2(f0_r[i] / med_f0_r)
            dims["prosodia_contorno"].append(
                max(0.0, 100.0 - 25.0 * abs(dev_o - dev_r)))
        else:
            dims["tom_f0"].append(0.0)
            dims["prosodia_contorno"].append(0.0)
        # timbre
        if sil_o and sil_r:
            dims["timbre_espectral"].append(100.0)
        elif sil_o or sil_r:
            dims["timbre_espectral"].append(0.0)
        else:
            bo = 10 * np.log10(bandas(segs_o[i], sro) + 1e-9)
            br = 10 * np.log10(bandas(segs_r[i], srr) + 1e-9)
            dist = float(np.sqrt(np.mean((bo - br) ** 2)))
            dims["timbre_espectral"].append(max(0.0, 100.0 - 20.0 * dist))

    arr = {k: np.array(v) for k, v in dims.items()}
    conjunto = np.mean(np.stack(list(arr.values())), axis=0)
    todos100 = np.all(np.stack(list(arr.values())) >= 99.9, axis=0)
    resumo = {}
    for k, a in arr.items():
        resumo[k] = {"media": round(float(a.mean()), 2),
                     "minima": round(float(a.min()), 2),
                     "frames_100": int((a >= 99.9).sum())}
    return {
        "total_frames": N_FRAMES,
        "dimensoes": resumo,
        "conjunto_media_das_dimensoes": round(float(conjunto.mean()), 2),
        "conjunto_minima": round(float(conjunto.min()), 2),
        "frames_100_todas_dimensoes": int(todos100.sum()),
        "f0_mediano_original_hz": round(float(med_f0_o), 1) if med_f0_o else None,
        "f0_mediano_recriado_hz": round(float(med_f0_r), 1) if med_f0_r else None,
        "rms_original": round(float(np.sqrt(np.mean(yo ** 2))), 4),
        "rms_recriado": round(float(np.sqrt(np.mean(yr ** 2))), 4),
        "veredito_voz_100_todos_frames": bool(todos100.all()),
        "por_frame": {k: [round(float(x), 2) for x in v]
                      for k, v in dims.items()},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ciclo", default="ciclo12")
    ap.add_argument("--saida")
    a = ap.parse_args()
    inv = {v["id"]: v for v in json.loads(
        (BASE / "dataset-clone-exato/inventario.json")
        .read_text(encoding="utf-8"))["videos"]}
    # sanidade: original vs ele mesmo
    orig0 = inv["story1"].get(
        "audio_original",
        str(BASE / "dataset-clone-exato/story1/audio.wav"))
    san = comparar(orig0, orig0)
    print("sanidade story1 original vs ele mesmo:",
          san["conjunto_media_das_dimensoes"],
          san["frames_100_todas_dimensoes"], "/", N_FRAMES, flush=True)
    resultado = {"criterio": "voz 100% em cada frame, todas dimensoes, "
                             "todos os 12 videos (Jhonatan 07/12/2026)",
                 "sanidade_original_vs_ele_mesmo": {
                     "conjunto_media": san["conjunto_media_das_dimensoes"],
                     "frames_100_todas_dimensoes":
                         san["frames_100_todas_dimensoes"]},
                 "videos": {}}
    for vid in IDS:
        original = inv[vid].get(
            "audio_original",
            str(BASE / f"dataset-clone-exato/{vid}/audio.wav"))
        clone = BASE / f"{a.ciclo}/voz/{vid}-envelope.wav"
        r = comparar(original, str(clone))
        resultado["videos"][vid] = r
        d = r["dimensoes"]
        print(vid, "conjunto", r["conjunto_media_das_dimensoes"],
              "min", r["conjunto_minima"],
              "frames100", r["frames_100_todas_dimensoes"],
              "| tom", d["tom_f0"]["media"], d["tom_f0"]["frames_100"],
              "vol", d["volume_rms"]["media"], d["volume_rms"]["frames_100"],
              "env", d["envelope_pausa_ritmo"]["media"],
              d["envelope_pausa_ritmo"]["frames_100"],
              "timbre", d["timbre_espectral"]["media"],
              d["timbre_espectral"]["frames_100"],
              "prosodia", d["prosodia_contorno"]["media"],
              d["prosodia_contorno"]["frames_100"], flush=True)
    saida = Path(a.saida) if a.saida else \
        BASE / f"{a.ciclo}/voz/paridade-voz-frame-a-frame.json"
    saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=1),
                     encoding="utf-8")
    print("saida", saida)


if __name__ == "__main__":
    main()
