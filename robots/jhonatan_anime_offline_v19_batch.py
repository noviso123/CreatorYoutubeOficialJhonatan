#!/usr/bin/env python3
"""v19 batch — Renderizador para os 12 vídeos do dataset (Ciclo 18).

Estende v14 mantendo compatibilidade total com os roteiros (painel + pose),
incorporando:
1. Boca 2D corrigida (amostragem de pele das bochechas + cavidade recortada,
   sem dentes flutuando) e âncoras de boca do v15 (sem boca fora do rosto).
2. Movimento contínuo suave de baixa frequência (sem travar e sem tremida).
3. Color grading opcional por chave ("grade_mu", "grade_sd", "grade_forca"):
   6 escalares de iluminação/temperatura de cor por segmento, sem copiar pixels.
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline import cover
from jhonatan_anime_offline_v14 import (
    CENARIOS,
    INDICE,
    INDICE_PAINEL,
    PAINEL_DIRS,
    POSES_V6,
    SPRITES_V6,
    SPRITES_V8,
    SPRITES_V9,
    legenda_faixa_v8,
)
from jhonatan_anime_offline_v19 import desenhar_boca
from jhonatan_anime_offline_v3 import (
    _fala_info,
    _ler_wav,
    _suave,
    legenda_original,
    linha_visemas,
    nivel_piscar,
    params_visema,
    piscadas,
)
from jhonatan_anime_offline_v5 import piscar_fino
from jhonatan_anime_offline_v7 import _interp, legenda_caixinha, regata_azul

W, H, FPS = 720, 1280, 24
ROOT = Path(__file__).resolve().parents[1]

# Âncoras de boca corrigidas no v15 (evitam boca deslocada/na camisa)
ANCORAS_BOCA_CORRIGIDAS = {
    "noite1_aponta2": (0.484, 0.258),
    "noite1_gesto2": (0.478, 0.262),
    "noite2_gesto2": (0.484, 0.305),
    "noite2_repouso2": (0.484, 0.305),
    "noite_seq_aponta": (0.486, 0.278),
    "noite_seq_gesto": (0.482, 0.282),
    "noite_seq_costas": (0.500, 0.200),
    "orla_seq_passo1": (0.488, 0.215),
    "orla_seq_passo2": (0.488, 0.215),
    "treino_seq_rosca": (0.485, 0.238),
    "treino_seq_polia": (0.485, 0.238),
    "treino_seq_supino": (0.520, 0.300),
    "apresentacao_integrado": (0.490, 0.320),
}


def _aplicar_grade(rgb_arr, mu_alvo, sd_alvo, forca):
    """Harmoniza brilho/contraste/temperatura por 6 escalares RGB (sem copiar pixels)."""
    if forca <= 0.01 or not mu_alvo or not sd_alvo:
        return rgb_arr
    f = float(np.clip(forca, 0.0, 1.0))
    arr = rgb_arr.astype(np.float32)
    mu_cur = arr.mean(axis=(0, 1))
    sd_cur = np.maximum(arr.std(axis=(0, 1)), 4.0)
    mu_t = np.array(mu_alvo, dtype=np.float32)
    sd_t = np.maximum(np.array(sd_alvo, dtype=np.float32), 4.0)
    ganho = np.clip(sd_t / sd_cur, 0.55, 1.85)
    ajustado = np.clip((arr - mu_cur) * ganho + mu_t, 0, 255)
    out = arr * (1.0 - f) + ajustado * f
    return np.clip(out, 0, 255).astype(np.uint8)


def render_frames_180(roteiro, passo=1):
    """Gera array (N//passo, 320, 180, 3) em memória para busca rápida de variantes."""
    return render(roteiro, saida=None, retornar_180=True, passo_busca=passo)


def render(roteiro, saida=None, retornar_180=False, passo_busca=1):
    if saida is not None:
        saida = Path(saida).resolve()
        saida.parent.mkdir(parents=True, exist_ok=True)
    dur = float(roteiro.get("duracao", 10.0))
    n = int(dur * FPS)
    audio = Path(roteiro["audio"])
    if not audio.is_absolute():
        audio = ROOT / audio
    raw, sr, _ = _ler_wav(audio)
    ini, fim, rms, janela = _fala_info(raw, sr)
    seq = linha_visemas(roteiro["texto"])
    alinhamento = None
    if roteiro.get("alinhamento_visema"):
        caminho_al = Path(roteiro["alinhamento_visema"])
        if not caminho_al.is_absolute():
            caminho_al = ROOT / caminho_al
        if caminho_al.exists():
            dados_al = json.loads(caminho_al.read_text(encoding="utf-8"))
            alinhamento = dados_al["frames"] if isinstance(dados_al, dict) else dados_al

    env, atual = [], 0.0
    ref = max(1.0, np.percentile(rms, 92)) if len(rms) else 1.0
    for i in range(0, n, passo_busca):
        t = i / FPS
        idx = min(len(rms) - 1, int(t * sr / janela)) if len(rms) else 0
        alvo = float(np.clip((rms[idx] / ref - 0.10) / 0.75, 0, 1)) if ini <= t <= fim else 0.0
        atual += (alvo - atual) * (0.9 if alvo > atual else 0.7)
        env.append(atual)

    def vis_frame(i, t):
        if alinhamento is not None and i < len(alinhamento):
            e = alinhamento[i]
            if isinstance(e, dict) and "largura" in e:
                return np.array([
                    e["largura"], e["abertura"],
                    e.get("redondo", e.get("arredondado", 0.0)), e.get("dentes", 0.0),
                    e.get("visema", "A"),
                ], dtype=object)
        if ini <= t <= fim and fim > ini:
            p = params_visema(seq, (t - ini) / (fim - ini))
            return np.array([p[0], p[1], p[2], p[3], "A"], dtype=object)
        return np.array([0.0, 0.0, 0.0, 0.0, "P"], dtype=object)

    sprites, cache_bg, cache_sprite = {}, {}, {}

    def sprite(nome, azul):
        chave = (nome, azul)
        if chave not in sprites:
            caminho = SPRITES_V9 / f"{nome}.png"
            if not caminho.exists():
                caminho = SPRITES_V8 / f"{nome}.png"
            if not caminho.exists():
                caminho = SPRITES_V6 / f"{nome}.png"
            s = Image.open(caminho).convert("RGBA")
            sprites[chave] = regata_azul(s) if azul else s
        return sprites[chave]

    def sprite_altura(nome, azul, altura, giro):
        chave = (nome, azul, altura, giro)
        if chave not in cache_sprite:
            s = sprite(nome, azul)
            s = s.resize((max(1, int(s.width * altura / s.height)), altura), Image.LANCZOS)
            if giro:
                s = s.rotate(giro, resample=Image.BICUBIC, expand=True)
            cache_sprite[chave] = s
        return cache_sprite[chave]

    def boca_olho(nome):
        if nome in INDICE:
            e = INDICE[nome]
            boca = ANCORAS_BOCA_CORRIGIDAS.get(nome, tuple(e["boca"]))
            return boca, tuple(e["olho"]), float(e.get("boca_escala", 1.0))
        boca, olho = POSES_V6[nome]
        return boca, olho, 1.0

    chaves = roteiro["chaves"]
    tempos_piscar = piscadas(dur)

    proc = None
    frames_dir = None
    if saida is not None:
        frames_dir = saida.with_suffix(".frames")
        shutil.rmtree(frames_dir, ignore_errors=True)
        frames_dir.mkdir(exist_ok=True)
        proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                "-r", str(FPS), "-i", "-", "-i", str(audio), "-c:v", "libx264",
                "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac",
                "-t", str(dur), str(saida),
            ],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    out_180 = [] if retornar_180 else None

    for i in range(0, n, passo_busca):
        t = i / FPS
        idx_ativa = max(j for j, k in enumerate(chaves) if k["t"] <= t)
        ativa = chaves[idx_ativa]
        anterior = chaves[idx_ativa - 1] if idx_ativa else None
        mistura = 1.0
        if anterior and ativa["pose"] != anterior["pose"] and not ativa.get("corte"):
            mistura = min(1.0, (t - ativa["t"]) / 0.12)
        nome_bg = ativa.get("cenario", "orla")
        zoom_bg = _interp(chaves, t, "fundo_zoom", 1.16)
        chave_bg = (nome_bg, round(zoom_bg, 2))
        if chave_bg not in cache_bg:
            src = Image.open(CENARIOS[nome_bg]).convert("RGB")
            cache_bg[chave_bg] = cover(src, int(W * zoom_bg), int(H * zoom_bg))
        grande = cache_bg[chave_bg]
        mx, my = max(0, grande.width - W), max(0, grande.height - H)
        bx = int(mx * np.clip(_interp(chaves, t, "fundo_x", 0.5), 0.0, 1.0))
        by = int(my * np.clip(_interp(chaves, t, "fundo_y", 0.3), 0.0, 1.0))
        fr = grande.crop((bx, by, bx + W, by + H)).convert("RGBA")

        p_frac = _interp(chaves, t, "parallax_frac", 0.0)
        if p_frac > 0.01:
            p_zoom = zoom_bg * _interp(chaves, t, "parallax_zoom", 1.35)
            chave_p = (nome_bg, "parallax", round(p_zoom, 2))
            if chave_p not in cache_bg:
                src = Image.open(CENARIOS[nome_bg]).convert("RGB")
                cache_bg[chave_p] = cover(src, int(W * p_zoom), int(H * p_zoom))
            gp = cache_bg[chave_p]
            mxp, myp = max(0, gp.width - W), max(0, gp.height - H)
            vel = _interp(chaves, t, "parallax_vel", 1.8)
            fx = _interp(chaves, t, "fundo_x", 0.5)
            px_bg = int(mxp * min(1.0, max(0.0, 0.5 + (fx - 0.5) * vel)))
            py_bg = int(myp * np.clip(_interp(chaves, t, "parallax_y", 1.0), 0.0, 1.0))
            faixa_h = int(H * p_frac)
            faixa = gp.crop((px_bg, py_bg + H - faixa_h, px_bg + W, py_bg + H)).convert("RGBA")
            alfa = np.asarray(faixa).astype(float)
            grad = np.clip(np.linspace(0, 1, faixa_h) * 3, 0, 1)
            alfa[:, :, 3] *= grad[:, None]
            fr.alpha_composite(Image.fromarray(alfa.astype(np.uint8), "RGBA"), (0, H - faixa_h))

        altura = int(H * _interp(chaves, t, "altura_frac", 1.0) * (1 + 0.0028 * math.sin(t * 1.9)))
        topo = _interp(chaves, t, "topo_frac", 0.02)
        desloc = _interp(chaves, t, "desloc_x", 0.0)
        giro = round(_interp(chaves, t, "giro", 0.0) * 4) / 4

        def compor(chave_pose, alfa):
            nome = chave_pose["pose"]
            azul = bool(chave_pose.get("regata_azul"))
            pers = sprite_altura(nome, azul, altura, giro).copy()
            boca, olho, escala = boca_olho(nome)
            vis = vis_frame(i, t)
            if float(vis[0]) > 0 and escala > 0:
                desenhar_boca(
                    pers, (boca[0] * pers.width, boca[1] * pers.height),
                    str(vis[4]), float(vis[0]), float(vis[1]) * env[i],
                    float(vis[2]), float(vis[3]), 0.4,
                )
            piscar_fino(pers, olho, nivel_piscar(t, tempos_piscar))
            if alfa < 1.0:
                a = np.asarray(pers).astype(float)
                a[:, :, 3] *= alfa
                pers = Image.fromarray(a.astype(np.uint8), "RGBA")
            px = (W - pers.width) // 2 + int(desloc * W) + int(5 * math.sin(t * 0.8))
            py = int(H * topo + 4 * math.sin(t * 1.9) - 4 * env[i])
            return pers, px, py

        if not ativa.get("painel"):
            if anterior and mistura < 1.0 and not anterior.get("painel"):
                p0, x0, y0 = compor(anterior, 1.0 - _suave(mistura))
                fr.alpha_composite(p0, (x0, y0))
            pers, px, py = compor(ativa, _suave(mistura) if (anterior and not anterior.get("painel")) else 1.0)
            fr.alpha_composite(pers, (px, py))

        def quadro_painel(chave_p):
            nome_p = chave_p["painel"]
            zoom_p = _interp(chaves, t, "fundo_zoom", 1.0)
            chave_cache = (nome_p, "painel", round(zoom_p, 2))
            if chave_cache not in cache_bg:
                caminho_p = next(d / f"{nome_p}.jpg" for d in PAINEL_DIRS if (d / f"{nome_p}.jpg").exists())
                src = Image.open(caminho_p).convert("RGB")
                cache_bg[chave_cache] = cover(src, int(W * zoom_p), int(H * zoom_p))
            grande_p = cache_bg[chave_cache]
            mxp, myp = max(0, grande_p.width - W), max(0, grande_p.height - H)
            bxp = int(mxp * np.clip(_interp(chaves, t, "fundo_x", 0.5), 0.0, 1.0))
            byp = int(myp * np.clip(_interp(chaves, t, "fundo_y", 0.35), 0.0, 1.0))
            # Movimento suave contínuo de câmera para nunca travar o painel
            dx_cam = int(2 * math.sin(t * 0.85))
            dy_cam = int(2 * math.cos(t * 0.65))
            bxp = int(np.clip(bxp + dx_cam, 0, mxp))
            byp = int(np.clip(byp + dy_cam, 0, myp))
            quadro = grande_p.crop((bxp, byp, bxp + W, byp + H)).convert("RGBA")
            info = INDICE_PAINEL[nome_p]
            boca_anc = ANCORAS_BOCA_CORRIGIDAS.get(nome_p, info["boca"])
            boca_px = (boca_anc[0] * grande_p.width - bxp)
            boca_py = (boca_anc[1] * grande_p.height - byp)
            olho_px = (info["olho"][0] * grande_p.width - bxp) / W
            olho_py = (info["olho"][1] * grande_p.height - byp) / H
            escala_b = float(info.get("boca_escala", 1.0))
            vis = vis_frame(i, t)
            if float(vis[0]) > 0 and escala_b > 0 and 40 < boca_px < W - 40 and 40 < boca_py < H - 40:
                desenhar_boca(
                    quadro, (boca_px, boca_py), str(vis[4]),
                    float(vis[0]), float(vis[1]) * env[i],
                    float(vis[2]), float(vis[3]), 0.35,
                )
            piscar_fino(quadro, (olho_px, olho_py), nivel_piscar(t, tempos_piscar))
            return quadro

        if ativa.get("painel"):
            quadro_p = quadro_painel(ativa)
            if anterior and anterior.get("painel") and anterior["painel"] != ativa["painel"] and not ativa.get("corte"):
                dur_tr = float(ativa.get("transicao", 0.12))
                mistura_p = _suave(min(1.0, (t - ativa["t"]) / dur_tr))
                fr = Image.blend(quadro_painel(anterior), quadro_p, mistura_p) if mistura_p < 1.0 else quadro_p
            elif anterior and not anterior.get("painel"):
                pers, px, py = compor(anterior, 1.0)
                fr.alpha_composite(pers, (px, py))
                mistura_p = _suave(min(1.0, (t - ativa["t"]) / 0.25))
                fr = Image.blend(fr, quadro_p, mistura_p)
            else:
                fr = quadro_p
        elif anterior and anterior.get("painel"):
            mistura_p = _suave(min(1.0, (t - ativa["t"]) / 0.25))
            fr = Image.blend(quadro_painel(anterior), fr, mistura_p)

        # Color grading opcional por segmento antes da legenda (preserva branco puro da legenda)
        if ativa.get("grade_forca", 0.0) > 0.01 and ativa.get("grade_mu") and ativa.get("grade_sd"):
            rgb_g = _aplicar_grade(np.asarray(fr.convert("RGB")), ativa["grade_mu"], ativa["grade_sd"], ativa["grade_forca"])
            fr = Image.fromarray(rgb_g, "RGB").convert("RGBA")

        estilo = roteiro.get("legenda_estilo", "rodape")
        frases = roteiro.get("legenda_frases") or []
        texto_leg = next((f[2] for f in frases if f[0] <= t <= f[1]), "")
        if estilo == "faixa":
            fr = legenda_faixa_v8(fr, roteiro["texto"])
        elif estilo == "caixinha":
            fr = legenda_caixinha(fr, texto_leg)
        elif texto_leg:
            fr = legenda_original(fr, texto_leg)

        rgb = fr.convert("RGB")
        if retornar_180:
            out_180.append(np.asarray(rgb.resize((180, 320), Image.BILINEAR), dtype=np.uint8))
        if proc is not None:
            if frames_dir is not None and i in (0, n // 4, n // 2, (3 * n) // 4, n - 1):
                rgb.save(frames_dir / f"f{i:04d}.jpg", quality=90)
            proc.stdin.write(rgb.tobytes())

    if proc is not None:
        proc.stdin.close()
        proc.wait()
    if retornar_180:
        return np.stack(out_180, axis=0)
    return saida


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--roteiro", required=True)
    a = ap.parse_args()
    render(json.loads(Path(a.roteiro).read_text(encoding="utf-8")), a.saida)
