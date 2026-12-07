#!/usr/bin/env python3
"""Ciclo13 voz/labial: alinhamento fonema a fonema (DTW) + timbre por frame.

1) DTW entre clone ciclo12 e original aprovado (MFCC simples numpy:
   banco mel 24 bandas 80-8000 Hz, DCT, 13 coef. normalizados + log-RMS;
   janela 1024, hop 256, banda Sakoe-Chiba +-0,4 s, penalidade 0,6 p/ passo
   nao-diagonal + 0,01/frame de desvio da diagonal (clone ja vem
   casado em rajadas do ciclo8; DTW solto deslocava ~300 ms medios e
   arriscava artefato -- regularizado desloca dezenas de ms)). Warp temporal do clone p/ a linha do tempo do original
   por WSOLA (graos do proprio clone, busca por correlacao; NENHUMA
   amostra do original e copiada -- o original so guia o alinhamento).
2) EQ espectral variante no tempo (STFT 1024/hop256, suavizacao
   temporal 3 frames): razao suavizada
   das proporcoes de energia nas 8 bandas da regua de voz, ganho por
   banda limitado (candidatos forca/teto 0,5/6dB, 0,75/7dB, 1,0/8dB, alem
   de warp sem EQ), so onde os dois sao sonoros; fase do clone preservada,
   sem mudar pitch/pausas; RMS final = RMS original.
Trava de adocao por video: so adota candidato se o conjunto da regua
paridade_voz_frame_a_frame melhorar vs ciclo12 sem piorar o desvio do
F0 mediano >1pp; senao mantem o audio do ciclo12 e registra o descarte.
Tambem gera alinhamento visema por frame (240): linha_visemas do texto
mapeada do tempo do clone p/ o tempo do original pelo caminho DTW.
Noite1/noite3 (F0 original 188/182 Hz): nada aqui forca pitch/timbre p/
casar esse F0; decisao do Jhonatan segue pendente. Licenca XTTS CPML
nao-comercial continua valendo. Nunca voz pessoal dele; offline, sem cota.
"""
import argparse, json, shutil, sys, tempfile
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d

sys.path.insert(0, str(Path(__file__).parent))
from voz_miles_envelope import ler, escrever, SR
from paridade_voz_frame_a_frame import comparar, IDS
from jhonatan_anime_offline_v3 import linha_visemas, VISEMAS, _fala_info

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline"
HOP, WIN = 256, 1024
BANDA_DTW = int(0.4 * SR / HOP)           # +-0,4 s
BANDAS = [(80, 160), (160, 320), (320, 640), (640, 1280), (1280, 2560),
          (2560, 5120), (5120, 8000), (8000, 11025)]  # as 8 da regua
CANDIDATOS = [(0.0, 0.0), (0.5, 6.0), (0.75, 7.0), (1.0, 8.0)]


# ---------------- features / DTW ----------------
def _mel_filtros(n_mel=24, fmin=80.0, fmax=8000.0):
    mel = lambda f: 2595 * np.log10(1 + f / 700)
    inv = lambda m: 700 * (10 ** (m / 2595) - 1)
    pontos = inv(np.linspace(mel(fmin), mel(fmax), n_mel + 2))
    freqs = np.fft.rfftfreq(WIN, 1 / SR)
    fb = np.zeros((n_mel, len(freqs)))
    for i in range(n_mel):
        a, b, c = pontos[i], pontos[i + 1], pontos[i + 2]
        fb[i] = np.clip(np.minimum((freqs - a) / max(b - a, 1e-9),
                                   (c - freqs) / max(c - b, 1e-9)), 0, None)
    return fb


_FB = _mel_filtros()


def features(y):
    """MFCC(13) normalizado + log-RMS por frame (hop 256); silencio -> 0."""
    n = max(1, (len(y) - WIN) // HOP + 1)
    idx = np.arange(WIN)[None, :] + HOP * np.arange(n)[:, None]
    quadros = y[np.minimum(idx, len(y) - 1)] * np.hanning(WIN)
    esp = np.abs(np.fft.rfft(quadros, axis=1)) ** 2
    mel_e = np.maximum(esp @ _FB.T, 1e-12)
    log_mel = np.log(mel_e)
    k = np.arange(13)[:, None]
    dct = np.cos(np.pi * k * (np.arange(24)[None, :] + 0.5) / 24)
    mfcc = log_mel @ dct.T
    rms = np.sqrt(np.mean(quadros ** 2, axis=1))
    sonoro = rms >= 0.01
    if sonoro.sum() > 10:
        mu, sd = mfcc[sonoro].mean(0), mfcc[sonoro].std(0) + 1e-9
    else:
        mu, sd = mfcc.mean(0), mfcc.std(0) + 1e-9
    mfcc = (mfcc - mu) / sd
    mfcc[~sonoro] = 0.0
    log_rms = np.clip(np.log10(rms + 1e-6), -3, 0)[:, None] * 1.5
    return np.hstack([mfcc, log_rms]), rms


def dtw(f_orig, f_clone):
    """Caminho DTW (orig_idx, clone_idx); banda +-BANDA_DTW, penalidade
    0,6 p/ passo horizontal/vertical + 0,01 por frame de desvio da
    diagonal (evita esticar/comprimir extremo e deriva em pausa)."""
    n, m = len(f_orig), len(f_clone)
    INF = 1e18
    custo = np.full((n, m), INF)
    volta = np.full((n, m), -1, dtype=np.int8)  # 0 diag, 1 orig, 2 clone
    for i in range(n):
        j0, j1 = max(0, i - BANDA_DTW), min(m, i + BANDA_DTW + 1)
        dif = f_clone[j0:j1] - f_orig[i]
        dist = np.sqrt(np.sum(dif ** 2, axis=1)) \
            + 0.01 * np.abs(np.arange(j0, j1) - i)
        for jj in range(j0, j1):
            d = dist[jj - j0]
            if i == 0 and jj == 0:
                custo[i, jj] = d
                continue
            opcoes = []
            if i > 0 and jj > 0:
                opcoes.append((custo[i - 1, jj - 1], 0))
            if i > 0:
                opcoes.append((custo[i - 1, jj] + 0.6, 1))
            if jj > 0:
                opcoes.append((custo[i, jj - 1] + 0.6, 2))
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
        else:  # fora da banda: volta diagonal forcada
            i, j = max(0, i - 1), max(0, j - 1)
    caminho.reverse()
    return caminho, float(custo[n - 1, m - 1] / len(caminho))


def mapa_amostras(caminho, n_orig, n_clone):
    """orig_amostra -> clone_amostra (mediana por frame orig, suavizado,
    monotono, ancorado nas pontas)."""
    por_orig = {}
    for i, j in caminho:
        por_orig.setdefault(i, []).append(j)
    xs = np.array(sorted(por_orig), float)
    ys = np.array([np.median(por_orig[int(x)]) for x in xs], float)
    grade = np.arange(int(xs[-1]) + 1)
    mapa_f = np.interp(grade, xs, ys)
    mapa_f = uniform_filter1d(mapa_f, size=9, mode="nearest")
    mapa_f = np.maximum.accumulate(mapa_f)
    amostras = np.arange(n_orig)
    mapa = np.interp(amostras / HOP, grade, mapa_f) * HOP
    mapa = np.maximum.accumulate(np.clip(mapa, 0, n_clone - 1))
    mapa[0], mapa[-1] = 0.0, float(n_clone - 1)
    return np.maximum.accumulate(mapa)


# ---------------- WSOLA ----------------
def wsola(y_clone, mapa, n_orig):
    """Graos de 1024/hop256 do clone reposicionados pelo mapa; busca
    +-192 amostras (passo 2 + refino) maximizando correlacao com a
    continuacao ja sintetizada. Sem amostras do original."""
    grao, hop, busca = 1024, 256, 192
    janela = np.hanning(grao)
    pad = grao + busca + 8
    fonte = np.concatenate([np.zeros(pad), y_clone, np.zeros(pad)])
    saida = np.zeros(n_orig + grao)
    peso = np.zeros(n_orig + grao)
    sobre = grao - hop
    for pos in range(0, n_orig, hop):
        esperado = int(mapa[min(pos, n_orig - 1)]) + pad
        inicio = esperado
        if pos > 0:
            modelo = saida[pos:pos + sobre]
            if np.sqrt(np.mean(modelo ** 2)) > 1e-4:
                cand = np.arange(esperado - busca, esperado + busca + 1, 2)
                trechos = np.lib.stride_tricks.sliding_window_view(
                    fonte, sobre)[cand]
                normas = np.sqrt(np.sum(trechos ** 2, axis=1)) + 1e-12
                escores = trechos @ modelo / normas
                inicio = int(cand[int(np.argmax(escores))])
                cand2 = np.arange(inicio - 2, inicio + 3)
                trechos2 = np.lib.stride_tricks.sliding_window_view(
                    fonte, sobre)[cand2]
                normas2 = np.sqrt(np.sum(trechos2 ** 2, axis=1)) + 1e-12
                inicio = int(cand2[int(np.argmax(trechos2 @ modelo / normas2))])
        trecho = fonte[inicio:inicio + grao]
        saida[pos:pos + grao] += trecho * janela
        peso[pos:pos + grao] += janela
    saida = saida[:n_orig] / np.maximum(peso[:n_orig], 1e-9)
    return saida


# ---------------- EQ variante no tempo ----------------
def eq_temporal(y_orig, y_clone, forca, teto_db):
    """STFT 1024/hop256; ganho por banda (bins da banda, suavizado em
    frequencia 5 bins e no tempo 3 frames), fase do clone preservada."""
    if forca == 0:
        return y_clone.copy()
    nperseg = 1024
    f, _, zo = signal.stft(y_orig, SR, nperseg=nperseg,
                           noverlap=nperseg - HOP, boundary="zeros",
                           padded=True)
    _, _, zc = signal.stft(y_clone, SR, nperseg=nperseg,
                           noverlap=nperseg - HOP, boundary="zeros",
                           padded=True)
    n = min(zo.shape[1], zc.shape[1])
    zo, zc = zo[:, :n], zc[:, :n]

    def proporcoes(z):
        energia = np.abs(z) ** 2
        bandas = []
        for a, b in BANDAS:
            m = (f >= a) & (f < b)
            bandas.append(energia[m].sum(0) if m.any()
                          else np.zeros(z.shape[1]))
        bandas = uniform_filter1d(np.array(bandas), size=3, axis=1,
                                  mode="nearest")
        return bandas / np.maximum(bandas.sum(0, keepdims=True), 1e-18)

    po, pc = proporcoes(zo), proporcoes(zc)
    ganho_db = np.clip(forca * 10 * np.log10(
        np.maximum(po, 1e-9) / np.maximum(pc, 1e-9)), -teto_db, teto_db)
    # so onde os dois sao sonoros (nao amplifica ruido de pausa)
    def rms_frames(y):
        return np.array([np.sqrt(np.mean(y[i:i + nperseg] ** 2))
                         if i < len(y) else 0.0
                         for i in np.arange(n) * HOP])
    sonoro = (rms_frames(y_orig) >= 0.01) & (rms_frames(y_clone) >= 0.01)
    ganho_db[:, ~sonoro] = 0.0
    ganho_db = uniform_filter1d(ganho_db, size=3, axis=1, mode="nearest")
    ganho_bins = np.zeros_like(zc, dtype=float)
    for bi, (a, b) in enumerate(BANDAS):
        ganho_bins[(f >= a) & (f < b)] = ganho_db[bi]
    ganho_bins[f < 80] = ganho_db[0]
    ganho_bins = uniform_filter1d(ganho_bins, size=5, axis=0, mode="nearest")
    _, y = signal.istft(zc * 10 ** (ganho_bins / 20), SR, nperseg=nperseg,
                        noverlap=nperseg - HOP, boundary=True)
    if len(y) < len(y_clone):
        y = np.pad(y, (0, len(y_clone) - len(y)))
    return y[:len(y_clone)]


def normalizar_rms(y, y_orig):
    alvo = float(np.sqrt(np.mean(y_orig ** 2)))
    atual = float(np.sqrt(np.mean(y ** 2))) or 1e-9
    y = y * (alvo / atual)
    if np.max(np.abs(y)) > 0.98:
        y = 0.98 * np.tanh(y / 0.98)
        atual = float(np.sqrt(np.mean(y ** 2))) or 1e-9
        y = np.clip(y * min(alvo / atual, 1.1), -0.98, 0.98)
    return y


# ---------------- visemas pelo DTW ----------------
def alinhamento_visemas(texto, y_clone, mapa, y_final, adotado):
    """Segmentos de visema: tempo no clone (pesos da linha, dentro do
    intervalo de fala do clone) -> tempo no original via mapa inverso."""
    ini_c, fim_c, _, _ = _fala_info(y_clone * 32768, SR)
    seq = linha_visemas(texto)
    total = sum(p for _, p in seq)
    # inverso: amostra do clone -> amostra do original
    inv = lambda s: float(np.interp(s, mapa, np.arange(len(mapa)))) / SR
    segmentos, acc = [], 0.0
    for vis, peso in seq:
        t0_c = ini_c + (fim_c - ini_c) * acc / total
        acc += peso
        t1_c = ini_c + (fim_c - ini_c) * acc / total
        segmentos.append({
            "visema": vis,
            "t_clone_inicio_s": round(t0_c, 3), "t_clone_fim_s": round(t1_c, 3),
            "t_original_inicio_s": round(inv(t0_c * SR), 3),
            "t_original_fim_s": round(inv(t1_c * SR), 3)})
    dur = len(y_final) / SR
    rms_frame = np.array([np.sqrt(np.mean(
        y_final[int(i * len(y_final) / 240):int((i + 1) * len(y_final) / 240)] ** 2))
        for i in range(240)])
    ref = max(1e-9, np.percentile(rms_frame, 92))
    frames = []
    for i in range(240):
        t = (i + 0.5) * dur / 240
        seg = next((s for s in segmentos
                    if s["t_original_inicio_s"] <= t < s["t_original_fim_s"]),
                   None)
        vis = seg["visema"] if seg else "P"
        larg, aber, red, dent = VISEMAS[vis]
        env = float(np.clip((rms_frame[i] / ref - 0.10) / 0.75, 0, 1))
        frames.append({
            "frame": i, "t_s": round(t, 3), "visema": vis,
            "largura": larg, "abertura": aber, "arredondado": red,
            "dentes": dent, "envelope_audio": round(env, 3),
            "abertura_efetiva": round(aber * env, 3),
            "t_clone_correspondente_s": round(
                float(mapa[min(len(mapa) - 1, int(t * SR))]) / SR, 3)})
    return {"texto": texto, "fps": 24, "total_frames": 240,
            "audio_adotado_ciclo13": adotado,
            "metodo": "linha_visemas(texto) no tempo do clone -> tempo do "
                      "original pelo caminho DTW (mapa inverso)",
            "fala_clone_s": [round(ini_c, 3), round(fim_c, 3)],
            "segmentos": segmentos, "frames": frames}


def desvio_f0_pct(met):
    if not met["f0_mediano_original_hz"] or not met["f0_mediano_recriado_hz"]:
        return None
    return round(abs(met["f0_mediano_recriado_hz"]
                     / met["f0_mediano_original_hz"] - 1) * 100, 2)


def resumo_met(met):
    return {"conjunto": met["conjunto_media_das_dimensoes"],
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
    clone12 = BASE / f"ciclo12/voz/{vid}-envelope.wav"
    texto = json.loads((BASE / f"ciclo12/roteiros/{vid}.json")
                       .read_text(encoding="utf-8"))["texto"]
    yo, yc = ler(original), ler(clone12)
    antes = comparar(str(original), str(clone12))
    fo, _ = features(yo)
    fc, _ = features(yc)
    caminho, custo_medio = dtw(fo, fc)
    mapa = mapa_amostras(caminho, len(yo), len(yc))
    desloc_ms = np.abs(mapa - np.arange(len(yo))) / SR * 1000
    y_warp = wsola(yc, mapa, len(yo))

    candidatos = []
    with tempfile.TemporaryDirectory() as td:
        for forca, teto in CANDIDATOS:
            y = normalizar_rms(eq_temporal(yo, y_warp, forca, teto), yo)
            tmp = Path(td) / f"{vid}-{forca}.wav"
            escrever(tmp, y)
            met = comparar(str(original), str(tmp))
            dev_a, dev_d = desvio_f0_pct(antes), desvio_f0_pct(met)
            piora_f0 = (dev_d - dev_a) if None not in (dev_a, dev_d) else 99
            candidatos.append({
                "forca_eq": forca, "teto_db": teto, "_y": y,
                **resumo_met(met), "piora_desvio_f0_pp": round(piora_f0, 2),
                "passa_trava": bool(
                    met["conjunto_media_das_dimensoes"]
                    > antes["conjunto_media_das_dimensoes"] + 0.01
                    and piora_f0 <= 1.0)})
    validos = [c for c in candidatos if c["passa_trava"]]
    escolhido = max(validos, key=lambda c: c["conjunto"]) if validos else None
    destino.mkdir(parents=True, exist_ok=True)
    saida = destino / f"{vid}-envelope.wav"
    if escolhido:
        escrever(saida, escolhido["_y"])
    else:
        shutil.copyfile(clone12, saida)  # mantem ciclo12
    depois = comparar(str(original), str(saida))
    alinh = alinhamento_visemas(texto, yc, mapa, ler(saida),
                                bool(escolhido))
    alinh["dtw"] = {"custo_medio": round(custo_medio, 3),
                    "deslocamento_medio_ms": round(float(desloc_ms.mean()), 1),
                    "deslocamento_max_ms": round(float(desloc_ms.max()), 1),
                    "passos_caminho": len(caminho)}
    (destino / f"alinhamento-{vid}.json").write_text(
        json.dumps(alinh, ensure_ascii=False, indent=1), encoding="utf-8")
    for c in candidatos:
        del c["_y"]
    reg = {"adotado": bool(escolhido),
           "candidato_escolhido": ({"forca_eq": escolhido["forca_eq"],
                                    "teto_db": escolhido["teto_db"]}
                                   if escolhido else None),
           "antes_ciclo12": resumo_met(antes),
           "depois_ciclo13": resumo_met(depois),
           "candidatos": candidatos,
           "descartados": [c for c in candidatos
                           if not escolhido or c is not escolhido],
           "dtw": alinh["dtw"]}
    print(vid, "antes", reg["antes_ciclo12"]["conjunto"],
          "timbre", reg["antes_ciclo12"]["timbre"],
          "-> depois", reg["depois_ciclo13"]["conjunto"],
          "timbre", reg["depois_ciclo13"]["timbre"],
          "frames100", reg["antes_ciclo12"]["frames_100"], "->",
          reg["depois_ciclo13"]["frames_100"],
          "adotado", reg["adotado"], reg["candidato_escolhido"],
          "desloc_ms", reg["dtw"]["deslocamento_medio_ms"],
          reg["dtw"]["deslocamento_max_ms"], flush=True)
    return reg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", help="lista separada por virgula (padrao: 12)")
    a = ap.parse_args()
    ids = a.ids.split(",") if a.ids else IDS
    destino = BASE / "ciclo13/voz"
    videos = {vid: processar(vid, destino) for vid in ids}
    resumo = {
        "ciclo": "ciclo13", "origem": "ciclo12",
        "metodo": "DTW MFCC (banda +-0,4s, penalidade passo 0,6 + desvio diagonal 0,01/frame) clone->original + warp WSOLA "
                  "(graos do clone, sem copiar amostras do original) + EQ "
                  "espectral variante no tempo STFT (8 bandas da regua, "
                  "razao suavizada limitada, so trechos sonoros nos dois) "
                  "+ RMS final = original; candidatos forca/teto "
                  "0/0, 0,5/6dB, 0,75/7dB, 1,0/8dB",
        "trava_adocao": "so adota se conjunto de voz por frame melhorar "
                        "vs ciclo12 sem piorar desvio do F0 mediano >1pp; "
                        "senao mantem ciclo12 e registra descarte",
        "conjunto_medio_antes": round(float(np.mean(
            [v["antes_ciclo12"]["conjunto"] for v in videos.values()])), 2),
        "conjunto_medio_depois": round(float(np.mean(
            [v["depois_ciclo13"]["conjunto"] for v in videos.values()])), 2),
        "adotados": [v for v, r in videos.items() if r["adotado"]],
        "descartados_mantem_ciclo12": [v for v, r in videos.items()
                                       if not r["adotado"]],
        "videos": videos,
        "limites": "alinhamento/EQ aproximam ritmo e timbre por frame, nao "
                   "sao identidade; frames em 100 seguem quase so silencio; "
                   "noite1/noite3 F0 original 188/182 Hz, decisao do "
                   "Jhonatan pendente, sem degradar timbre p/ casar; "
                   "aprovacao ouvindo; licenca XTTS CPML nao-comercial"}
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "resumo-alinhamento-timbre.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print("conjunto medio", resumo["conjunto_medio_antes"], "->",
          resumo["conjunto_medio_depois"], "| adotados",
          resumo["adotados"], "| mantem ciclo12",
          resumo["descartados_mantem_ciclo12"])


if __name__ == "__main__":
    main()
