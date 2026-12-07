#!/usr/bin/env python3
"""Autoavaliacao quantitativa: video recriado (offline) vs original aprovado.

Uso:
  python3 robots/autoavaliar_recriacao.py ORIGINAL.mp4 RECRIADO.mp4 \
      [--amostras 10] [--saida-prefixo content/jhonatan-anime-offline/avaliacao-x]

Gera <prefixo>.json e <prefixo>.md com nota 0-100 por dimensao
(duracao, formato, visual, audio, geral) e defeitos provaveis por regra.

Metodo (so numpy/PIL/ffmpeg locais, sem baixar pacotes, sem rede):
- duracao/resolucao/fps via ffprobe;
- frames amostrados em posicoes relativas iguais ((i+0.5)/N da duracao de
  cada video), reduzidos a 180x320: SSIM global simples (cinza), intersecao
  de histogramas RGB e MAE;
- audio decodificado 16 kHz mono: duracao, RMS dBFS, fracao de silencio e
  F0 mediano por autocorrelacao (80-400 Hz) em janelas de 64 ms.

Limite honesto: isto mede semelhanca global de quadro/paleta e voz grossa
(F0/RMS). NAO valida identidade do personagem, cabelo, roupa, lip-sync,
legenda nem acao - isso continua sendo conferencia visual quadro a quadro.
Nota alta nao e aprovacao; nota baixa aponta onde olhar primeiro.
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image

LARG, ALT = 180, 320


def probe(caminho):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(caminho)],
        capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    fps = 0.0
    if v.get("avg_frame_rate") and "/" in str(v["avg_frame_rate"]):
        num, den = v["avg_frame_rate"].split("/")
        fps = float(num) / float(den) if float(den) else 0.0
    return {
        "arquivo": str(caminho),
        "duracao_s": round(float(d["format"].get("duration", 0)), 3),
        "largura": v.get("width"), "altura": v.get("height"),
        "fps": round(fps, 3), "codec_video": v.get("codec_name"),
        "codec_audio": a.get("codec_name") if a else None,
        "sample_rate": int(a["sample_rate"]) if a and a.get("sample_rate") else None,
        "canais": a.get("channels") if a else None,
    }


def extrair_frame(video, tempo, destino):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", f"{tempo:.3f}", "-i", str(video),
         "-frames:v", "1", "-q:v", "3", str(destino)],
        check=True, capture_output=True)
    return destino.exists() and destino.stat().st_size > 0


def carregar_rgb(caminho):
    with Image.open(caminho) as im:
        return np.asarray(
            im.convert("RGB").resize((LARG, ALT), Image.BILINEAR),
            dtype=np.float64)


def ssim_global(a, b):
    """SSIM de janela unica sobre luminancia (aproximacao simples)."""
    ga = a @ [0.299, 0.587, 0.114]
    gb = b @ [0.299, 0.587, 0.114]
    ma, mb = ga.mean(), gb.mean()
    va, vb = ga.var(), gb.var()
    cov = ((ga - ma) * (gb - mb)).mean()
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return float(((2 * ma * mb + c1) * (2 * cov + c2)) /
                 ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2)))


def hist_intersecao(a, b, bins=32):
    total = 0.0
    for canal in range(3):
        ha, _ = np.histogram(a[:, :, canal], bins=bins, range=(0, 255))
        hb, _ = np.histogram(b[:, :, canal], bins=bins, range=(0, 255))
        ha = ha / max(ha.sum(), 1)
        hb = hb / max(hb.sum(), 1)
        total += np.minimum(ha, hb).sum()
    return float(total / 3)


def analisar_audio(video, tmp):
    wav = Path(tmp) / "audio.wav"
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vn",
         "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", str(wav)],
        capture_output=True)
    if r.returncode != 0 or not wav.exists():
        return None
    with wave.open(str(wav)) as w:
        n, sr = w.getnframes(), w.getframerate()
        x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64)
    if len(x) == 0:
        return None
    x /= 32768.0
    rms = float(np.sqrt(np.mean(x ** 2)))
    # F0 por autocorrelacao: janela 1024 (64 ms), salto 512, 80-400 Hz.
    f0s, janelas = [], 0
    for ini in range(0, max(len(x) - 1024, 0), 512):
        seg = x[ini:ini + 1024]
        janelas += 1
        if np.sqrt(np.mean(seg ** 2)) < 0.02:      # silencio/pausa
            continue
        seg = (seg - seg.mean()) * np.hanning(1024)
        corr = np.correlate(seg, seg, mode="full")[1023:]
        if corr[0] <= 0:
            continue
        lo, hi = int(sr / 400), int(sr / 80)
        pico = lo + int(np.argmax(corr[lo:hi]))
        if corr[pico] / corr[0] > 0.3:
            f0s.append(sr / pico)
    f0 = np.array(f0s) if f0s else np.array([])
    return {
        "duracao_s": round(len(x) / sr, 3),
        "rms_dbfs": round(20 * math.log10(rms), 2) if rms > 0 else None,
        "fracao_silencio": round(float(np.mean(np.abs(x) < 0.01)), 4),
        "f0_mediano_hz": round(float(np.median(f0)), 1) if len(f0) else None,
        "f0_p25_hz": round(float(np.percentile(f0, 25)), 1) if len(f0) else None,
        "f0_p75_hz": round(float(np.percentile(f0, 75)), 1) if len(f0) else None,
        "fracao_janelas_vozeadas": round(len(f0s) / janelas, 4) if janelas else 0.0,
    }


def clamp(v):
    return round(max(0.0, min(100.0, v)), 1)


def avaliar(original, recriado, amostras):
    po, pr = probe(original), probe(recriado)
    pares = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(amostras):
            frac = (i + 0.5) / amostras
            to, tr = frac * po["duracao_s"], frac * pr["duracao_s"]
            fo, fr = Path(tmp) / f"o{i}.jpg", Path(tmp) / f"r{i}.jpg"
            if not (extrair_frame(original, to, fo)
                    and extrair_frame(recriado, tr, fr)):
                continue
            a, b = carregar_rgb(fo), carregar_rgb(fr)
            pares.append({
                "amostra": i, "posicao_relativa": round(frac, 3),
                "tempo_original_s": round(to, 2),
                "tempo_recriado_s": round(tr, 2),
                "ssim": round(ssim_global(a, b), 4),
                "histograma": round(hist_intersecao(a, b), 4),
                "mae": round(float(np.abs(a - b).mean()), 2),
            })
        audio_o = analisar_audio(original, tmp)
        audio_r = analisar_audio(recriado, tmp)
        # movimento: diferenca media entre amostras consecutivas (quadro a
        # quadro amostrado) - original animado mexe muito; recorte quase
        # estatico mexe pouco. Mede quantidade, nao qualidade da acao.
        def _mov(video, dur):
            frames = []
            for i in range(amostras):
                f = Path(tmp) / f"mov{abs(hash(str(video)))%9999}_{i}.jpg"
                if extrair_frame(video, (i + 0.5) / amostras * dur, f):
                    frames.append(carregar_rgb(f))
            if len(frames) < 2: return 0.0
            return float(np.mean([np.abs(frames[i+1]-frames[i]).mean()
                                  for i in range(len(frames)-1)]))
        mov_o = _mov(original, po["duracao_s"])
        mov_r = _mov(recriado, pr["duracao_s"])

    ssim_m = float(np.mean([p["ssim"] for p in pares])) if pares else 0.0
    hist_m = float(np.mean([p["histograma"] for p in pares])) if pares else 0.0
    mae_m = float(np.mean([p["mae"] for p in pares])) if pares else 255.0

    razao_dur = (min(po["duracao_s"], pr["duracao_s"]) /
                 max(po["duracao_s"], pr["duracao_s"], 1e-9))
    nota_duracao = clamp(100 * razao_dur ** 0.5)
    nota_formato = clamp(
        50 * (po["largura"] == pr["largura"] and po["altura"] == pr["altura"])
        + 50 * (min(po["fps"], pr["fps"]) / max(po["fps"], pr["fps"], 1e-9)))
    nota_visual = clamp(60 * max(ssim_m, 0) + 40 * hist_m)

    defeitos = []
    if razao_dur < 0.9:
        defeitos.append(
            f"Duracao divergente: original {po['duracao_s']}s vs recriado "
            f"{pr['duracao_s']}s (razao {razao_dur:.2f}) - ritmo/roteiro nao "
            "correspondem; amostras relativas nao alinham a mesma acao.")
    if (po["largura"], po["altura"]) != (pr["largura"], pr["altura"]):
        defeitos.append(
            f"Resolucao diferente: {po['largura']}x{po['altura']} vs "
            f"{pr['largura']}x{pr['altura']}.")
    if abs(po["fps"] - pr["fps"]) > 0.5:
        defeitos.append(f"FPS diferente: {po['fps']} vs {pr['fps']}.")
    if ssim_m < 0.5:
        defeitos.append(
            f"SSIM medio baixo ({ssim_m:.3f}): cenario, enquadramento ou "
            "pose provavelmente diferentes do original aprovado.")
    if hist_m < 0.7:
        defeitos.append(
            f"Histograma medio baixo ({hist_m:.3f}): paleta divergente - "
            "suspeitar cenario, iluminacao ou cor de roupa diferentes.")
    if pares and min(p["ssim"] for p in pares) < 0.3:
        pior = min(pares, key=lambda p: p["ssim"])
        defeitos.append(
            f"Pior amostra #{pior['amostra']} (posicao "
            f"{pior['posicao_relativa']:.0%}, SSIM {pior['ssim']:.3f}): "
            "conferir esse trecho quadro a quadro primeiro.")

    nota_audio, audio_cmp = None, {}
    if audio_o and audio_r:
        audio_cmp = {"original": audio_o, "recriado": audio_r}
        partes = []
        if audio_o["f0_mediano_hz"] and audio_r["f0_mediano_hz"]:
            semitons = abs(12 * math.log2(
                audio_r["f0_mediano_hz"] / audio_o["f0_mediano_hz"]))
            audio_cmp["diferenca_f0_semitons"] = round(semitons, 2)
            partes.append(clamp(100 - 25 * semitons))
            if semitons > 2:
                defeitos.append(
                    f"F0 mediano difere {semitons:.1f} semitons "
                    f"({audio_o['f0_mediano_hz']} Hz vs "
                    f"{audio_r['f0_mediano_hz']} Hz): voz provavelmente "
                    "diferente da Miles aprovada.")
        if audio_o["rms_dbfs"] is not None and audio_r["rms_dbfs"] is not None:
            dif_rms = abs(audio_r["rms_dbfs"] - audio_o["rms_dbfs"])
            audio_cmp["diferenca_rms_db"] = round(dif_rms, 2)
            partes.append(clamp(100 - 10 * dif_rms))
            if dif_rms > 6:
                defeitos.append(
                    f"Volume RMS difere {dif_rms:.1f} dB "
                    f"({audio_o['rms_dbfs']} vs {audio_r['rms_dbfs']} dBFS).")
        dif_voz = abs(audio_r["fracao_janelas_vozeadas"]
                      - audio_o["fracao_janelas_vozeadas"])
        partes.append(clamp(100 - 200 * dif_voz))
        if dif_voz > 0.25:
            defeitos.append(
                "Fracao de fala vozeada muito diferente "
                f"({audio_o['fracao_janelas_vozeadas']:.2f} vs "
                f"{audio_r['fracao_janelas_vozeadas']:.2f}): pausas/ritmo "
                "da fala divergem.")
        nota_audio = clamp(float(np.mean(partes))) if partes else None
    else:
        defeitos.append("Audio ausente ou ilegivel em um dos videos.")

    razao_mov = (min(mov_o, mov_r) / max(mov_o, mov_r, 1e-9)) if mov_o else 0.0
    nota_movimento = clamp(100 * razao_mov ** 0.7)
    if razao_mov < 0.55:
        defeitos.append(
            f"Movimento muito menor que o original (diff media {mov_r:.1f} vs "
            f"{mov_o:.1f}): animacao quase estatica, sem acao/pose do aprovado.")
    pesos = {"duracao": 0.2, "formato": 0.1, "visual": 0.45, "audio": 0.25}
    notas = {"duracao": nota_duracao, "formato": nota_formato,
             "visual": nota_visual, "audio": nota_audio}
    validas = {k: v for k, v in notas.items() if v is not None}
    geral = clamp(sum(validas[k] * pesos[k] for k in validas) /
                  sum(pesos[k] for k in validas))
    notas["geral"] = geral
    notas["movimento"] = nota_movimento
    # Geral estrito: formato nao infla; visual+movimento mandam. E a nota
    # p/ comparar com o nivel aprovado (usuario: nota antiga nao
    # correspondia a evolucao efetiva).
    pesos_e = {"visual": 0.45, "movimento": 0.25, "audio": 0.20, "duracao": 0.10}
    notas_e = dict(notas); notas_e["movimento"] = nota_movimento
    validas_e = {k: v for k, v in notas_e.items() if k in pesos_e and v is not None}
    notas["geral_estrito"] = clamp(
        sum(validas_e[k] * pesos_e[k] for k in validas_e) /
        sum(pesos_e[k] for k in validas_e))
    if not defeitos:
        defeitos.append("Nenhum defeito provavel pelas regras quantitativas "
                        "(conferencia visual continua obrigatoria).")

    return {
        "original": po, "recriado": pr,
        "amostras": pares,
        "movimento": {"diff_media_original": round(mov_o, 2),
                      "diff_media_recriado": round(mov_r, 2)},
        "visual_medio": {"ssim": round(ssim_m, 4),
                         "histograma": round(hist_m, 4),
                         "mae": round(mae_m, 2)},
        "audio": audio_cmp,
        "notas_0_100": notas,
        "defeitos_provaveis": defeitos,
        "limite": "Semelhanca global de quadro/paleta + F0/RMS. Nao valida "
                  "identidade, cabelo, roupa, lip-sync, legenda ou acao.",
    }


def relatorio_md(r):
    po, pr, n = r["original"], r["recriado"], r["notas_0_100"]
    linhas = [
        "# Autoavaliacao de recriacao - Jhonatan Anime offline", "",
        f"- Original: `{po['arquivo']}`",
        f"- Recriado: `{pr['arquivo']}`", "",
        "## Notas (0-100)", "",
        "| Dimensao | Nota |", "|---|---|",
        f"| Duracao | {n['duracao']} |",
        f"| Formato (resolucao/fps) | {n['formato']} |",
        f"| Visual (SSIM/histograma) | {n['visual']} |",
        f"| Audio (F0/RMS/voz) | {n['audio']} |",
        f"| Movimento (diff. entre amostras) | {n.get('movimento')} |",
        f"| Geral (formula antiga) | {n['geral']} |",
        f"| **Geral estrito (visual+movimento)** | **{n.get('geral_estrito')}** |", "",
        "## Medidas", "",
        f"- Duracao: {po['duracao_s']}s vs {pr['duracao_s']}s",
        f"- Resolucao/fps: {po['largura']}x{po['altura']}@{po['fps']} vs "
        f"{pr['largura']}x{pr['altura']}@{pr['fps']}",
        f"- Visual medio: SSIM {r['visual_medio']['ssim']}, histograma "
        f"{r['visual_medio']['histograma']}, MAE {r['visual_medio']['mae']}",
    ]
    a = r.get("audio") or {}
    if a:
        linhas.append(
            f"- Audio original: F0 {a['original']['f0_mediano_hz']} Hz, RMS "
            f"{a['original']['rms_dbfs']} dBFS, vozeado "
            f"{a['original']['fracao_janelas_vozeadas']}")
        linhas.append(
            f"- Audio recriado: F0 {a['recriado']['f0_mediano_hz']} Hz, RMS "
            f"{a['recriado']['rms_dbfs']} dBFS, vozeado "
            f"{a['recriado']['fracao_janelas_vozeadas']}")
    linhas += ["", "## Defeitos provaveis", ""]
    linhas += [f"- {d}" for d in r["defeitos_provaveis"]]
    linhas += ["", f"> Limite: {r['limite']}", ""]
    return "\n".join(linhas)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("original")
    ap.add_argument("recriado")
    ap.add_argument("--amostras", type=int, default=10)
    ap.add_argument("--saida-prefixo", default=None,
                    help="padrao: avaliacao-<nome do recriado> no diretorio atual")
    args = ap.parse_args()
    for caminho in (args.original, args.recriado):
        if not Path(caminho).exists():
            print(f"ERRO: nao existe: {caminho}", file=sys.stderr)
            return 2
    prefixo = Path(args.saida_prefixo or
                   f"avaliacao-{Path(args.recriado).stem}")
    prefixo.parent.mkdir(parents=True, exist_ok=True)
    r = avaliar(args.original, args.recriado, max(args.amostras, 1))
    Path(f"{prefixo}.json").write_text(
        json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    Path(f"{prefixo}.md").write_text(relatorio_md(r), encoding="utf-8")
    print(json.dumps(r["notas_0_100"], ensure_ascii=False))
    print(f"visual_medio={r['visual_medio']}")
    for d in r["defeitos_provaveis"]:
        print(f"- {d}")
    print(f"Relatorios: {prefixo}.json / {prefixo}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
