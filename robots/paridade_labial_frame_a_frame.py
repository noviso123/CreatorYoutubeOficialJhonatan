#!/usr/bin/env python3
"""Paridade de MOVIMENTO LABIAL frame a frame (adendo Jhonatan 07/12/2026).

Principalmente: audio E movimento labial 100% em cada frame (240/video)
contra o original -- abertura, largura e visema da boca por frame e
sincronia com o audio. 100 so com frame identico na dimensao; sanidade
original vs ele mesmo = 100. Media perto nao e identidade.

Regua: parametros labiais que o motor desenha (abertura = visema x
envelope do audio; largura/visema do texto) calculados com o audio
ORIGINAL (alvo) vs com o audio do clone (recriado), mesmo texto.
Scores 100*min/max (abertura/largura), visema igual=100 senao 0,
conjunto = media das tres; frames em 100 = todas >=99,9. Sincronia =
correlacao abertura x RMS por frame. Proxy de pixel de boca foi
testado e DESCARTADO: largura saturava (cabelo/olhos/objetos vermelhos
na regiao) e inflava o conjunto p/ 72-97 sem medir a boca.
Limite honesto: parametro labial nao e landmark da boca no frame
original; mede se o movimento desenhado casa com a fala original.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline_v3 import linha_visemas, params_visema, \
    _fala_info, _ler_wav

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline"
IDS = ["noite1", "noite2", "noite3", "story1", "story2", "story3",
       "story4", "story5", "story6", "orla", "treino", "apresentacao"]
N, FPS = 240, 24
# suavizacao do envelope da boca no motor v13 (ataque, release)
ATAQUE, RELEASE = 0.9, 0.7


def parametros(texto, audio, ataque=ATAQUE, release=RELEASE):
    raw, sr, _ = _ler_wav(audio)
    ini, fim, rms, janela = _fala_info(raw, sr)
    seq = linha_visemas(texto)
    ref = max(1.0, np.percentile(rms, 92)) if len(rms) else 1.0
    env, atual, out = [], 0.0, []
    for i in range(N):
        t = i / FPS
        idx = min(len(rms) - 1, int(t * sr / janela)) if len(rms) else 0
        alvo = float(np.clip((rms[idx] / ref - 0.10) / 0.75, 0, 1)) \
            if ini <= t <= fim else 0.0
        atual += (alvo - atual) * (ataque if alvo > atual else release)
        env.append(atual)
        if ini <= t <= fim and fim > ini:
            vis = params_visema(seq, (t - ini) / (fim - ini))
        else:
            vis = np.zeros(4)
        largura_v, abertura_v, redondo = float(vis[0]), float(vis[1]), vis[2]
        abertura = abertura_v * atual
        largura = (0.45 if redondo else max(0.6, largura_v)) \
            if largura_v > 0 else 0.0
        visema = "fechado" if abertura < 0.05 else \
            ("redondo" if redondo else "aberto")
        out.append({"abertura": abertura, "largura": largura,
                    "visema": visema})
    return out, np.array(env)


def razao100(a, b):
    if a < 1e-9 and b < 1e-9:
        return 100.0
    return 100.0 * min(a, b) / max(a, b, 1e-9)


def comparar(texto, audio_o, audio_r, ataque=ATAQUE, release=RELEASE):
    po, envo = parametros(texto, audio_o, ataque, release)
    pr, envr = parametros(texto, audio_r, ataque, release)
    dims = {"abertura": [], "largura": [], "visema": []}
    for a, b in zip(po, pr):
        dims["abertura"].append(razao100(a["abertura"], b["abertura"]))
        dims["largura"].append(razao100(a["largura"], b["largura"]))
        dims["visema"].append(100.0 if a["visema"] == b["visema"] else 0.0)
    arr = {k: np.array(v) for k, v in dims.items()}
    conjunto = np.mean(np.stack(list(arr.values())), axis=0)
    todos100 = np.all(np.stack(list(arr.values())) >= 99.9, axis=0)

    def sinc(params, env):
        ab = np.array([p["abertura"] for p in params])
        if ab.std() == 0 or env.std() == 0:
            return None
        return round(float(np.corrcoef(ab, env)[0, 1]), 3)

    return {
        "total_frames": N,
        "dimensoes": {k: {"media": round(float(a.mean()), 2),
                          "minima": round(float(a.min()), 2),
                          "frames_100": int((a >= 99.9).sum())}
                      for k, a in arr.items()},
        "conjunto_media": round(float(conjunto.mean()), 2),
        "conjunto_minima": round(float(conjunto.min()), 2),
        "frames_100_todas_dimensoes": int(todos100.sum()),
        "sincronia_abertura_audio_original": sinc(po, envo),
        "sincronia_abertura_audio_recriado": sinc(pr, envr),
        "veredito_labial_100_todos_frames": bool(todos100.all()),
        "por_frame": {k: [round(float(x), 2) for x in v]
                      for k, v in dims.items()},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ciclo", default="ciclo12")
    a = ap.parse_args()
    roteiros = {vid: json.loads(
        (BASE / f"{a.ciclo}/roteiros/{vid}.json").read_text(encoding="utf-8"))
        for vid in IDS}
    san = comparar(roteiros["story1"]["texto"],
                   BASE / "dataset-clone-exato/story1/audio.wav",
                   BASE / "dataset-clone-exato/story1/audio.wav")
    print("sanidade labial story1 original vs ele mesmo:",
          san["conjunto_media"], san["frames_100_todas_dimensoes"],
          "/", N, flush=True)
    resultado = {
        "criterio": "movimento labial 100% em cada frame, todos os 12 "
                    "videos (adendo Jhonatan 07/12/2026)",
        "suavizacao_boca_motor": {"ataque": ATAQUE, "release": RELEASE},
        "sanidade_original_vs_ele_mesmo": {
            "conjunto_media": san["conjunto_media"],
            "frames_100_todas_dimensoes":
                san["frames_100_todas_dimensoes"]},
        "videos": {}}
    for vid in IDS:
        r = comparar(roteiros[vid]["texto"],
                     BASE / f"dataset-clone-exato/{vid}/audio.wav",
                     BASE / f"{a.ciclo}/voz/{vid}-envelope.wav")
        resultado["videos"][vid] = r
        d = r["dimensoes"]
        print(vid, "labial conjunto", r["conjunto_media"],
              "min", r["conjunto_minima"],
              "frames100", r["frames_100_todas_dimensoes"],
              "| abertura", d["abertura"]["media"],
              d["abertura"]["frames_100"],
              "largura", d["largura"]["media"], d["largura"]["frames_100"],
              "visema", d["visema"]["media"], d["visema"]["frames_100"],
              "| sinc orig/recriado",
              r["sincronia_abertura_audio_original"],
              r["sincronia_abertura_audio_recriado"], flush=True)
    saida = BASE / f"{a.ciclo}/paridade-labial-frame-a-frame.json"
    saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=1),
                     encoding="utf-8")
    print("saida", saida)


if __name__ == "__main__":
    main()
