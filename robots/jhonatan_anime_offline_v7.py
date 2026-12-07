#!/usr/bin/env python3
"""v7 plano a plano (criterio clone exato, dataset rotulado).

Diferencas p/ v6: keyframes de enquadramento por plano (altura/topo/x do
personagem, fundo_x/y/zoom interpolados = trajetoria de camera do
original), legenda no estilo de cada aprovado (faixa translucida stories
manha / rodape pequeno noite-orla-treino / caixinha branca apresentacao,
com frases por tempo), audio externo ja casado em envelope/pausas/RMS
(robots/voz_miles_envelope.py) e recolorir regata preta -> azul-marinho
(orla/treino originais) sem tocar pele/cabelo. Travas mantidas: sprite
inteira, sem warp/escala nao-uniforme/corte de membro, tudo 2D, boca
frontal pequena por visema+amplitude, pausa = boca original.
"""
import argparse, json, math, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline import cover, fonte
from jhonatan_anime_offline_v3 import (CENARIOS_V3, linha_visemas,
    params_visema, _fala_info, _ler_wav, legenda_original, piscadas,
    nivel_piscar, _suave)
from jhonatan_anime_offline_v5 import piscar_fino
from jhonatan_anime_offline_v6 import POSES, SPRITES, boca_frontal

W, H, FPS = 720, 1280, 24
ROOT = Path(__file__).resolve().parents[1]
CENARIOS = dict(CENARIOS_V3)
CENARIOS["orla_noite"] = ROOT / ("content/jhonatan-anime-offline/assets-ciclo6/"
    "media-generation-cenario-orla-noite-ponte-0-dca5b239-476e-4086-80a1-928f4be70bfa.webp")
CENARIOS["praia_areia"] = ROOT / ("content/jhonatan-anime-offline/assets-ciclo6/"
    "media-generation-cenario-praia-areia-dia-0-aeb5ae48-426f-4f2c-a4f0-3a813762e67a.webp")


def regata_azul(sprite):
    """Regata preta -> azul-marinho na faixa do tronco (nao pele/cabelo)."""
    a = np.asarray(sprite).astype(float)
    y0, y1 = int(a.shape[0] * 0.14), int(a.shape[0] * 0.58)
    faixa = a[y0:y1]
    valor = faixa[:, :, :3].max(2)
    mascara = (faixa[:, :, 3] > 128) & (valor < 85)
    escala = 0.45 + (valor / 85.0) * 0.75
    for c, base in enumerate((16, 36, 86)):
        faixa[:, :, c] = np.where(mascara, base * escala, faixa[:, :, c])
    a[y0:y1] = faixa
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def legenda_faixa(frame, texto):
    f = fonte(34); d = ImageDraw.Draw(frame, "RGBA")
    linhas, atual = [], []
    for palavra in texto.split():
        teste = " ".join(atual + [palavra])
        if d.textlength(teste, font=f) > W - 110 and atual:
            linhas.append(" ".join(atual)); atual = [palavra]
        else:
            atual.append(palavra)
    if atual:
        linhas.append(" ".join(atual))
    th = len(linhas) * 44; y0 = int(H * 0.635)
    d.rectangle([0, y0, W, y0 + th + 30], fill=(0, 0, 0, 145))
    for li, linha in enumerate(linhas):
        tw = d.textlength(linha, font=f)
        d.text(((W - tw) / 2, y0 + 15 + li * 44), linha, font=f,
               fill=(255, 255, 255, 255))
    return frame


def legenda_caixinha(frame, texto):
    if not texto:
        return frame
    f = fonte(30); d = ImageDraw.Draw(frame, "RGBA")
    tw = d.textlength(texto, font=f)
    x0, y0 = (W - tw) / 2 - 16, H - 92
    d.rounded_rectangle([x0, y0, x0 + tw + 32, y0 + 52], 10,
                        fill=(255, 255, 255, 235))
    d.text(((W - tw) / 2, y0 + 9), texto, font=f, fill=(20, 20, 20, 255))
    return frame


def _interp(chaves, t, campo, padrao):
    pts = [(k["t"], float(k.get(campo, padrao))) for k in chaves]
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * _suave((t - t0) / max(t1 - t0, 1e-9))
    return pts[-1][1]


def render(roteiro, saida):
    saida = Path(saida).resolve(); saida.parent.mkdir(parents=True, exist_ok=True)
    dur = float(roteiro.get("duracao", 10.0)); n = int(dur * FPS)
    audio = Path(roteiro["audio"])
    if not audio.is_absolute():
        audio = ROOT / audio
    raw, sr, _ = _ler_wav(audio)
    ini, fim, rms, janela = _fala_info(raw, sr)
    seq = linha_visemas(roteiro["texto"])
    env, atual = [], 0.0
    ref = max(1.0, np.percentile(rms, 92)) if len(rms) else 1.0
    for i in range(n):
        t = i / FPS
        idx = min(len(rms) - 1, int(t * sr / janela)) if len(rms) else 0
        alvo = float(np.clip((rms[idx] / ref - 0.10) / 0.75, 0, 1)) \
            if ini <= t <= fim else 0.0
        atual += (alvo - atual) * (0.5 if alvo > atual else 0.22)
        env.append(atual)
    sprites, cache_bg, cache_sprite = {}, {}, {}

    def sprite(nome, azul):
        chave = (nome, azul)
        if chave not in sprites:
            s = Image.open(SPRITES / f"{nome}.png").convert("RGBA")
            sprites[chave] = regata_azul(s) if azul else s
        return sprites[chave]

    def sprite_altura(nome, azul, altura):
        chave = (nome, azul, altura)
        if chave not in cache_sprite:
            s = sprite(nome, azul)
            cache_sprite[chave] = s.resize(
                (max(1, int(s.width * altura / s.height)), altura), Image.LANCZOS)
        return cache_sprite[chave]

    chaves = roteiro["chaves"]
    tempos_piscar = piscadas(dur)
    frames_dir = saida.with_suffix(".frames")
    shutil.rmtree(frames_dir, ignore_errors=True); frames_dir.mkdir(exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(audio), "-c:v", "libx264",
         "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-t", str(dur), str(saida)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for i in range(n):
        t = i / FPS
        ativa = [k for k in chaves if k["t"] <= t][-1]
        anterior = chaves[chaves.index(ativa) - 1] if chaves.index(ativa) else None
        mistura = 1.0
        if anterior and ativa["pose"] != anterior["pose"]:
            mistura = min(1.0, (t - ativa["t"]) / 0.2)
        nome_bg = ativa.get("cenario", "orla")
        zoom_bg = _interp(chaves, t, "fundo_zoom", 1.16)
        chave_bg = (nome_bg, round(zoom_bg, 2))
        if chave_bg not in cache_bg:
            src = Image.open(CENARIOS[nome_bg]).convert("RGB")
            cache_bg[chave_bg] = cover(src, int(W * zoom_bg), int(H * zoom_bg))
        grande = cache_bg[chave_bg]
        mx, my = max(0, grande.width - W), max(0, grande.height - H)
        bx = int(mx * _interp(chaves, t, "fundo_x", 0.5))
        by = int(my * _interp(chaves, t, "fundo_y", 0.3))
        fr = grande.crop((bx, by, bx + W, by + H)).convert("RGBA")
        altura = int(H * _interp(chaves, t, "altura_frac", 1.0)
                     * (1 + 0.0028 * math.sin(t * 1.9)))
        topo = _interp(chaves, t, "topo_frac", 0.02)
        desloc = _interp(chaves, t, "desloc_x", 0.0)

        def compor(chave_pose, alfa):
            nome = chave_pose["pose"]; azul = bool(chave_pose.get("regata_azul"))
            pers = sprite_altura(nome, azul, altura).copy()
            if ini <= t <= fim and fim > ini:
                vis = params_visema(seq, (t - ini) / (fim - ini))
                if vis[0] > 0:
                    boca_frontal(pers, POSES[nome][0], vis, env[i])
            piscar_fino(pers, POSES[nome][1], nivel_piscar(t, tempos_piscar))
            if alfa < 1.0:
                a = np.asarray(pers).astype(float); a[:, :, 3] *= alfa
                pers = Image.fromarray(a.astype(np.uint8), "RGBA")
            px = (W - pers.width) // 2 + int(desloc * W) + int(5 * math.sin(t * 0.8))
            py = int(H * topo + 4 * math.sin(t * 1.9) - 5 * env[i])
            return pers, px, py

        if anterior and mistura < 1.0:
            p0, x0, y0 = compor(anterior, 1.0 - _suave(mistura))
            fr.alpha_composite(p0, (x0, y0))
        pers, px, py = compor(ativa, _suave(mistura) if anterior else 1.0)
        fr.alpha_composite(pers, (px, py))
        estilo = roteiro.get("legenda_estilo", "rodape")
        frases = roteiro.get("legenda_frases") or []
        texto_leg = next((f[2] for f in frases if f[0] <= t <= f[1]), "")
        if estilo == "faixa":
            fr = legenda_faixa(fr, roteiro["texto"])
        elif estilo == "caixinha":
            fr = legenda_caixinha(fr, texto_leg)
        elif texto_leg:
            fr = legenda_original(fr, texto_leg)
        if i in (0, n // 4, n // 2, (3 * n) // 4, n - 1):
            fr.convert("RGB").save(frames_dir / f"f{i:04d}.jpg", quality=90)
        proc.stdin.write(fr.convert("RGB").tobytes())
    proc.stdin.close(); proc.wait()
    resultado = {"saida": str(saida), "duracao_s": dur, "frames": n,
                 "motor": "v7-plano-a-plano", "audio": str(audio)}
    saida.with_suffix(".metricas.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resultado, ensure_ascii=False))
    return saida


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--roteiro", required=True)
    a = ap.parse_args()
    render(json.loads(Path(a.roteiro).read_text(encoding="utf-8")), a.saida)
