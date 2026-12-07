#!/usr/bin/env python3
"""Ciclo14 voz: timbre mais forte sem quebrar F0, a partir do ciclo13.

Achado do ciclo13->14: EQ espectral forte (teto 8-20 dB, iterativo)
sobe o timbre mas corta os graves (80-320 Hz, fundamental/harmonicos)
e o detector de F0 da regua desloca a mediana (apresentacao desvio
3,25% -> ~11%; treino 0,58% -> ~5%), quebrando a trava. Solucao:
EQ variante no tempo iterativo com bandas graves PROTEGIDAS (teto
0-3 dB em 80-320 Hz por iteracao) e teto 10-12 dB nas demais bandas
da regua, so onde os dois sao sonoros, fase do clone preservada,
nenhuma amostra do original copiada (original so guia a razao
espectral). Combinado opcionalmente com envelope por frame (ganho
RMS frame a frame limitado a +-3/6 dB, suavizado, sem amplificar
silencio do clone). RMS final = RMS original.

Trava de adocao por video: so adota candidato se o conjunto da regua
paridade_voz_frame_a_frame melhorar vs ciclo13 sem piorar o desvio
do F0 mediano >1pp; senao copia o audio do ciclo13 e registra o
descarte. Noite1/noite3: nenhum pitch forcado (decisao pendente).
Voz Miles nunca trocada; offline, sem cota.
"""
import json, shutil, sys, tempfile
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d

sys.path.insert(0, str(Path(__file__).parent))
from voz_miles_envelope import ler, escrever, SR
from voz_miles_alinhamento import normalizar_rms, BANDAS
from paridade_voz_frame_a_frame import comparar, IDS, segmentos, rms

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline"
HOP, WIN = 256, 1024


def eq_protegido(yo, yc, tetos, suav_t=3, suav_f=5):
    """Uma iteracao de EQ STFT com teto de ganho por banda (dB)."""
    f, _, zo = signal.stft(yo, SR, nperseg=WIN, noverlap=WIN - HOP,
                           boundary="zeros", padded=True)
    _, _, zc = signal.stft(yc, SR, nperseg=WIN, noverlap=WIN - HOP,
                           boundary="zeros", padded=True)
    n = min(zo.shape[1], zc.shape[1])
    zo, zc = zo[:, :n], zc[:, :n]

    def proporcoes(z):
        energia = np.abs(z) ** 2
        bandas = []
        for a, b in BANDAS:
            m = (f >= a) & (f < b)
            bandas.append(energia[m].sum(0) if m.any()
                          else np.zeros(z.shape[1]))
        bandas = uniform_filter1d(np.array(bandas), size=suav_t, axis=1,
                                  mode="nearest")
        return bandas / np.maximum(bandas.sum(0, keepdims=True), 1e-18)

    po, pc = proporcoes(zo), proporcoes(zc)
    teto = np.array(tetos, float)[:, None]
    ganho_db = np.clip(10 * np.log10(np.maximum(po, 1e-9)
                                     / np.maximum(pc, 1e-9)), -teto, teto)

    def rms_frames(y):
        return np.array([np.sqrt(np.mean(y[i:i + WIN] ** 2))
                         if i < len(y) else 0.0
                         for i in np.arange(n) * HOP])
    sonoro = (rms_frames(yo) >= 0.01) & (rms_frames(yc) >= 0.01)
    ganho_db[:, ~sonoro] = 0.0
    ganho_db = uniform_filter1d(ganho_db, size=suav_t, axis=1,
                                mode="nearest")
    ganho_bins = np.zeros_like(zc, dtype=float)
    for bi, (a, b) in enumerate(BANDAS):
        ganho_bins[(f >= a) & (f < b)] = ganho_db[bi]
    ganho_bins[f < 80] = ganho_db[0]
    ganho_bins = uniform_filter1d(ganho_bins, size=suav_f, axis=0,
                                  mode="nearest")
    _, y = signal.istft(zc * 10 ** (ganho_bins / 20), SR, nperseg=WIN,
                        noverlap=WIN - HOP, boundary=True)
    if len(y) < len(yc):
        y = np.pad(y, (0, len(yc) - len(y)))
    return y[:len(yc)]


def envelope_frame(yo, yc, teto_db, suav):
    """Ganho por frame (240) p/ casar RMS, limitado e suavizado;
    nao amplifica frame silencioso do clone (nao inventa fala)."""
    ro = np.array([rms(s) for s in segmentos(yo)])
    rc = np.array([rms(s) for s in segmentos(yc)])
    g = np.clip(ro / np.maximum(rc, 1e-4),
                10 ** (-teto_db / 20), 10 ** (teto_db / 20))
    g = np.where(rc < 0.01, 1.0, g)
    k = np.ones(suav) / suav
    g = np.convolve(np.pad(g, suav // 2, mode="edge"), k,
                    mode="valid")[:240]
    centros = (np.arange(240) + 0.5) * len(yc) / 240
    return yc * np.interp(np.arange(len(yc)), centros, g)


def iterar(yo, yc, n, tetos, **kw):
    y = yc
    for _ in range(n):
        y = eq_protegido(yo, y, tetos, **kw)
    return y


def candidatos(yo, yc):
    p15 = [1.5, 1.5] + [10] * 6
    p3 = [3, 3] + [12] * 6
    p0 = [0, 0] + [12] * 6
    base_p15_i3 = iterar(yo, yc, 3, p15)
    base_p3_i2 = iterar(yo, yc, 2, p3)
    base_p0_i2 = iterar(yo, yc, 2, p0)
    bruto = [
        ("eq_prot3_12_i1", iterar(yo, yc, 1, p3)),
        ("eq_prot3_12_i2", base_p3_i2),
        ("eq_prot15_10_i3", base_p15_i3),
        ("eq_prot15_10_i4", iterar(yo, yc, 4, p15)),
        ("eq_prot0_12_i2", base_p0_i2),
        ("eq_prot15_10_i3_env3s5", envelope_frame(yo, base_p15_i3, 3, 5)),
        ("eq_prot15_10_i3_env6s3", envelope_frame(yo, base_p15_i3, 6, 3)),
        ("eq_prot3_12_i2_env3s5", envelope_frame(yo, base_p3_i2, 3, 5)),
        ("eq_prot0_12_i2_env3s5", envelope_frame(yo, base_p0_i2, 3, 5)),
        ("eq_prot0_12_i2_env6s3", envelope_frame(yo, base_p0_i2, 6, 3)),
        ("env4s5", envelope_frame(yo, yc, 4, 5)),
        ("eq_suav9_15_12_i1", iterar(yo, yc, 1, [12] * 8,
                                     suav_t=9, suav_f=15)),
    ]
    return [(nome, normalizar_rms(y, yo)) for nome, y in bruto]


def desvio_f0_pct(met):
    if not met["f0_mediano_original_hz"] or not met["f0_mediano_recriado_hz"]:
        return None
    return round(abs(met["f0_mediano_recriado_hz"]
                     / met["f0_mediano_original_hz"] - 1) * 100, 2)


def resumo_met(met):
    return {"conjunto": met["conjunto_media_das_dimensoes"],
            "conjunto_minima": met["conjunto_minima"],
            "timbre": met["dimensoes"]["timbre_espectral"]["media"],
            "frames_100": met["frames_100_todas_dimensoes"],
            "dimensoes": {k: v["media"] for k, v in met["dimensoes"].items()},
            "f0_mediano_original_hz": met["f0_mediano_original_hz"],
            "f0_mediano_recriado_hz": met["f0_mediano_recriado_hz"],
            "desvio_f0_pct": desvio_f0_pct(met),
            "rms_original": met["rms_original"],
            "rms_recriado": met["rms_recriado"]}


def processar(vid, destino):
    original = BASE / f"dataset-clone-exato/{vid}/audio.wav"
    clone13 = BASE / f"ciclo13/voz/{vid}-envelope.wav"
    yo, yc = ler(original), ler(clone13)
    antes = comparar(str(original), str(clone13))
    dev_antes = desvio_f0_pct(antes)
    regs = []
    with tempfile.TemporaryDirectory() as td:
        for nome, y in candidatos(yo, yc):
            tmp = Path(td) / f"{vid}-{nome}.wav"
            escrever(tmp, y)
            met = comparar(str(original), str(tmp))
            dev = desvio_f0_pct(met)
            piora = (dev - dev_antes) if None not in (dev, dev_antes) else 99
            regs.append({
                "candidato": nome, "_y": y, **resumo_met(met),
                "pico": round(float(np.max(np.abs(y))), 3),
                "piora_desvio_f0_pp": round(piora, 2),
                "passa_trava": bool(
                    met["conjunto_media_das_dimensoes"]
                    > antes["conjunto_media_das_dimensoes"] + 0.01
                    and piora <= 1.0)})
    validos = [c for c in regs if c["passa_trava"]]
    escolhido = max(validos, key=lambda c: c["conjunto"]) if validos else None
    destino.mkdir(parents=True, exist_ok=True)
    saida = destino / f"{vid}-envelope.wav"
    if escolhido:
        escrever(saida, escolhido["_y"])
    else:
        shutil.copyfile(clone13, saida)  # mantem ciclo13
    depois = comparar(str(original), str(saida))
    for c in regs:
        del c["_y"]
    reg = {"adotado": bool(escolhido),
           "candidato_escolhido": escolhido["candidato"] if escolhido else None,
           "antes_ciclo13": resumo_met(antes),
           "depois_ciclo14": resumo_met(depois),
           "candidatos": regs,
           "descartados": [c for c in regs
                           if not escolhido or c is not escolhido]}
    print(vid, "antes", reg["antes_ciclo13"]["conjunto"],
          "timbre", reg["antes_ciclo13"]["timbre"],
          "-> depois", reg["depois_ciclo14"]["conjunto"],
          "timbre", reg["depois_ciclo14"]["timbre"],
          "frames100", reg["antes_ciclo13"]["frames_100"], "->",
          reg["depois_ciclo14"]["frames_100"],
          "desvioF0", reg["antes_ciclo13"]["desvio_f0_pct"], "->",
          reg["depois_ciclo14"]["desvio_f0_pct"],
          "adotado", reg["adotado"], reg["candidato_escolhido"],
          flush=True)
    return reg


def main():
    destino = BASE / "ciclo14/voz"
    videos = {vid: processar(vid, destino) for vid in IDS}
    media = lambda chave, campo: round(float(np.mean(
        [v[chave][campo] for v in videos.values()])), 2)
    resumo = {
        "ciclo": "ciclo14", "origem": "ciclo13",
        "metodo": "EQ espectral variante no tempo iterativo (STFT "
                  "1024/hop256, 8 bandas da regua, so trechos sonoros "
                  "nos dois, fase do clone) com bandas graves "
                  "80-320Hz protegidas (teto 0/1,5/3dB por iteracao; "
                  "10-12dB nas demais) -- EQ forte sem protecao "
                  "deslocava a mediana de F0 detectada e quebrava a "
                  "trava; candidatos com envelope por frame "
                  "(+-3/6dB suavizado, sem amplificar silencio do "
                  "clone) e EQ suavizado; RMS final = original; "
                  "nenhuma amostra do original copiada",
        "trava_adocao": "so adota se conjunto de voz por frame melhorar "
                        "vs ciclo13 sem piorar desvio do F0 mediano "
                        ">1pp; senao copia ciclo13 e registra descarte",
        "conjunto_medio_antes": media("antes_ciclo13", "conjunto"),
        "conjunto_medio_depois": media("depois_ciclo14", "conjunto"),
        "timbre_medio_antes": media("antes_ciclo13", "timbre"),
        "timbre_medio_depois": media("depois_ciclo14", "timbre"),
        "frames_100_total_antes": sum(v["antes_ciclo13"]["frames_100"]
                                      for v in videos.values()),
        "frames_100_total_depois": sum(v["depois_ciclo14"]["frames_100"]
                                       for v in videos.values()),
        "adotados": [v for v, r in videos.items() if r["adotado"]],
        "descartados_mantem_ciclo13": [v for v, r in videos.items()
                                       if not r["adotado"]],
        "videos": videos,
        "limites": "nao e identidade nem evolucao no criterio 100% "
                   "frame a frame; frames em que so o original e "
                   "sonoro (musica/fundo continuo em apresentacao/"
                   "orla/treino) seguem zerando timbre/tom e nao sao "
                   "preenchidos sem copiar o original; frames100 "
                   "seguem quase so silencio; noite1/noite3 sem pitch "
                   "forcado, decisao pendente; aprovacao ouvindo "
                   "(EQ iterativo pode gerar artefato); licenca XTTS "
                   "CPML nao-comercial"}
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "resumo-timbre.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print("conjunto medio", resumo["conjunto_medio_antes"], "->",
          resumo["conjunto_medio_depois"], "| timbre medio",
          resumo["timbre_medio_antes"], "->", resumo["timbre_medio_depois"],
          "| frames100", resumo["frames_100_total_antes"], "->",
          resumo["frames_100_total_depois"], "| adotados",
          resumo["adotados"], "| mantem ciclo13",
          resumo["descartados_mantem_ciclo13"])


if __name__ == "__main__":
    main()
