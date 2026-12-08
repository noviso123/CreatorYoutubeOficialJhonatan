#!/usr/bin/env python3
"""v19 — Correção definitiva do básico visual (Ciclo 18).

Correções sobre v17/v18:
1. Remoção limpa da boca original: amostra a cor da pele nas bochechas
   (fora da sombra do nariz e dos vincos), com máscara restrita e borda suave.
2. Geometria exata da boca 2D anime semirrealista (supersampling 4x):
   cavidade e dentes/língua recortados pela máscara da cavidade (impossível
   dentes flutuarem acima do lábio superior), lábio superior/inferior nítidos,
   fechada em pausa e M/B/P com sombra sutil de lábio inferior.
3. Enquadramento ancorado na borda inferior (sem tronco cortado flutuando)
   e sem cortar a mão do gesto.
4. Piscar natural com pálpebra na cor exata da pele + linha de cílios,
   sobrancelhas vivas com a ênfase e legenda rodapé limpa por frase.
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline import fonte
from jhonatan_anime_offline_v3 import _ler_wav

W, H, FPS = 720, 1280, 24
ROOT = Path(__file__).resolve().parents[1]
SPRITE = ROOT / "content/jhonatan-anime-offline/poses-v8/sprites/selfie_braco_gesto.png"
FUNDO = ROOT / "content/jhonatan-anime-offline/assets-ciclo8/paineis/orla_noite_feira.jpg"

BOCA = (0.484, 0.329)
OLHOS = [(0.428, 0.207), (0.538, 0.207)]
SOBRANCELHAS = [(0.428, 0.172), (0.538, 0.172)]
PIVO_PESCOCO = (0.475, 0.415)
COTOVELO = (0.725, 0.780)


def sprite_limpo():
    im = Image.open(SPRITE).convert("RGBA")
    arr = np.asarray(im).astype(np.uint8)
    alfa = arr[:, :, 3]
    solido = ndimage.binary_fill_holes(alfa > 0)
    buraco = solido & (alfa == 0)
    if buraco.any():
        _, idx = ndimage.distance_transform_edt(alfa == 0, return_indices=True)
        arr[buraco] = arr[idx[0][buraco], idx[1][buraco]]
        arr[buraco, 3] = 255

    # Suavização leve na região do nariz/bochechas para remover sardas preservando traços
    h, w = arr.shape[:2]
    bgr = cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR)
    suave_bgr = cv2.bilateralFilter(bgr, d=7, sigmaColor=28, sigmaSpace=28)
    suave_rgb = cv2.cvtColor(suave_bgr, cv2.COLOR_BGR2RGB)
    m_pele = np.zeros((h, w), dtype=np.float32)
    cv2.ellipse(
        m_pele,
        (int(w * 0.485), int(h * 0.270)),
        (int(w * 0.085), int(h * 0.042)),
        0, 0, 360, 1.0, -1,
    )
    m_pele = cv2.GaussianBlur(m_pele, (15, 15), 0)[:, :, None]
    arr[:, :, :3] = np.clip(
        arr[:, :, :3] * (1.0 - m_pele * 0.65) + suave_rgb * (m_pele * 0.65),
        0, 255,
    ).astype(np.uint8)

    im = Image.fromarray(arr, "RGBA")
    im.putalpha(im.split()[3].filter(ImageFilter.GaussianBlur(0.8)))
    return im


def separar_braco(sprite):
    w, h = sprite.size
    mascara = Image.new("L", (w, h), 0)
    poli = [
        (0.665, 0.690), (0.765, 0.660), (0.815, 0.565), (0.855, 0.455),
        (0.960, 0.450), (1.000, 0.515), (0.978, 0.660), (0.878, 0.720),
        (0.785, 0.793), (0.725, 0.806), (0.672, 0.753),
    ]
    ImageDraw.Draw(mascara).polygon([(x * w, y * h) for x, y in poli], fill=255)
    mascara = mascara.filter(ImageFilter.GaussianBlur(2.5))
    m = np.asarray(mascara).astype(np.float32) / 255.0
    arr = np.asarray(sprite).astype(np.float32)
    braco = arr.copy()
    braco[:, :, 3] *= m
    base = arr.copy()
    base[:, :, 3] *= (1.0 - m)
    return (
        Image.fromarray(base.astype(np.uint8), "RGBA"),
        Image.fromarray(braco.astype(np.uint8), "RGBA"),
    )


class Rig:
    def __init__(self, sprite):
        self.w, self.h = sprite.size
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.xx, self.yy = xx, yy
        yf = yy / self.h
        self.m_cabeca = np.clip((0.50 - yf) / 0.14, 0, 1) ** 1.5

        def gauss(cx, cy, sx, sy):
            return np.exp(-(((xx - cx * self.w) / (sx * self.w)) ** 2
                            + ((yy - cy * self.h) / (sy * self.h)) ** 2))

        self.g_sobrancelha = sum(gauss(cx, cy, 0.055, 0.030) for cx, cy in SOBRANCELHAS)
        self.g_bochecha = gauss(0.425, 0.295, 0.055, 0.040) + gauss(0.545, 0.295, 0.055, 0.040)
        self.g_mandibula = gauss(BOCA[0], 0.375, 0.085, 0.055)
        self.g_olhos = [gauss(cx, cy, 0.042, 0.026) for cx, cy in OLHOS]
        arr = np.asarray(sprite).astype(np.float32) / 255.0
        self.premult = arr.copy()
        self.premult[:, :, :3] *= arr[:, :, 3:4]

    def deformar(self, ang_graus, dx_cab, dy_cab, sobrancelha, sorriso, mandibula, piscar):
        w, h = self.w, self.h
        px, py = PIVO_PESCOCO[0] * w, PIVO_PESCOCO[1] * h
        a = math.radians(ang_graus)
        ca, sa = math.cos(a), math.sin(a)
        rx = (self.xx - px) * ca - (self.yy - py) * sa + px + dx_cab
        ry = (self.xx - px) * sa + (self.yy - py) * ca + py + dy_cab
        disp_x = (rx - self.xx) * self.m_cabeca
        disp_y = (ry - self.yy) * self.m_cabeca
        disp_y = disp_y - sobrancelha * 11.0 * self.g_sobrancelha
        disp_y = disp_y - sorriso * 6.0 * self.g_bochecha
        disp_y = disp_y + mandibula * 7.0 * self.g_mandibula
        if piscar > 0.02:
            for (_, cy), g in zip(OLHOS, self.g_olhos):
                disp_y = disp_y + (cy * h - self.yy) * piscar * 0.45 * g
        src_x = self.xx - disp_x
        src_y = self.yy - disp_y
        canais = [
            ndimage.map_coordinates(self.premult[:, :, c], [src_y, src_x], order=1, mode="constant", cval=0.0)
            for c in range(4)
        ]
        out = np.stack(canais, axis=2)
        alfa = np.clip(out[:, :, 3:4], 0, 1)
        rgb = np.where(alfa > 0.004, out[:, :, :3] / np.maximum(alfa, 0.004), 0)
        img = Image.fromarray((np.clip(np.dstack([rgb, alfa]), 0, 1) * 255).astype(np.uint8), "RGBA")

        def ancora(p):
            x, y = p[0] * w, p[1] * h
            return (
                (x - px) * ca - (y - py) * sa + px + dx_cab,
                (x - px) * sa + (y - py) * ca + py + dy_cab,
            )

        return img, ancora


def _amostrar_pele_bochecha(img, cx, cy):
    """Amostra o tom exato de pele das bochechas (fora da sombra do nariz)."""
    arr = np.asarray(img)
    h, w = arr.shape[:2]
    pontos = [
        (int(cx - w * 0.074), int(cy - h * 0.048)),
        (int(cx + w * 0.076), int(cy - h * 0.048)),
    ]
    amostras = []
    for px, py in pontos:
        y0, y1 = max(0, py - 4), min(h, py + 5)
        x0, x1 = max(0, px - 4), min(w, px + 5)
        patch = arr[y0:y1, x0:x1]
        if patch.size:
            valid = patch[patch[:, :, 3] > 200][:, :3]
            if len(valid):
                amostras.append(valid)
    if amostras:
        return np.median(np.vstack(amostras), axis=0).astype(np.float32)
    return np.array([193.0, 132.0, 94.0], dtype=np.float32)


def _apagar_boca_original(img, cx, cy, cor_pele):
    """Apaga o sorriso estático do sprite usando a cor limpa das bochechas."""
    arr = np.asarray(img).copy()
    h, w = arr.shape[:2]
    pw, ph = int(w * 0.125), int(h * 0.068)
    x0 = max(0, int(cx - pw / 2))
    y0 = max(0, int(cy - ph * 0.42))
    x1 = min(w, x0 + pw)
    y1 = min(h, y0 + ph)
    roi = arr[y0:y1, x0:x1]
    if roi.size == 0:
        return
    rh, rw = roi.shape[:2]
    mask = np.zeros((rh, rw), dtype=np.float32)
    cv2.ellipse(mask, (rw // 2, int(rh * 0.48)), (int(rw * 0.44), int(rh * 0.44)), 0, 0, 360, 1.0, -1)
    m_suave = cv2.GaussianBlur(mask, (9, 9), 0)[:, :, None]
    roi_rgb = roi[:, :, :3].astype(np.float32)
    roi[:, :, :3] = np.clip(roi_rgb * (1.0 - m_suave) + cor_pele[None, None, :] * m_suave, 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(roi, "RGBA"), (x0, y0))


def desenhar_boca(img, centro, visema, largura_v, abertura, redondo, dentes_v, sorriso):
    """Desenha boca 2D anime semirrealista com recorte exato na cavidade (sem vazamento)."""
    cx, cy = centro
    h, w = img.height, img.width
    cor_pele = _amostrar_pele_bochecha(img, cx, cy)
    _apagar_boca_original(img, cx, cy, cor_pele)

    meia = w * 0.043 * (0.52 if redondo else max(0.72, largura_v))
    meia *= 1.0 + 0.07 * sorriso

    S = 4
    cw, ch = max(16, int(w * 0.14 * S)), max(16, int(h * 0.08 * S))
    tela = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    mx, my = cw / 2.0, ch * 0.42
    m_s = meia * S

    if abertura < 0.07 or visema in ("P", "M", "B"):
        d = ImageDraw.Draw(tela, "RGBA")
        canto = h * 0.003 * sorriso * S
        # Linha natural de boca fechada com leve curva
        d.arc(
            [mx - m_s, my - h * 0.007 * S - canto, mx + m_s, my + h * 0.011 * S - canto],
            12, 168,
            fill=(96, 44, 36, 248),
            width=max(2, int(h * 0.0028 * S)),
        )
        # Sombra sutil sob o lábio inferior
        d.arc(
            [mx - m_s * 0.45, my + h * 0.004 * S, mx + m_s * 0.45, my + h * 0.014 * S],
            25, 155,
            fill=(145, 86, 62, 150),
            width=max(1, int(h * 0.0020 * S)),
        )
    else:
        # y_top = borda reta superior da cavidade (onde começa o lábio superior)
        alto = h * (0.009 + 0.028 * abertura) * S
        y_top = my - alto * 0.28
        cav_box = [mx - m_s, y_top - alto, mx + m_s, y_top + alto]

        # Máscara exata da cavidade bucal (impede dentes/língua de vazar acima de y_top)
        cav_mask = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(cav_mask).chord(cav_box, 0, 180, fill=255)

        camada_cav = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        dc = ImageDraw.Draw(camada_cav, "RGBA")
        # Fundo da cavidade
        dc.rectangle([0, 0, cw, ch], fill=(72, 26, 26, 255))
        # Dentes superiores apenas em vogais abertas (não em O/U arredondado)
        if not redondo and dentes_v > 0.12 and abertura > 0.20:
            dent_h = alto * 0.30
            dc.rectangle([mx - m_s, y_top, mx + m_s, y_top + dent_h], fill=(242, 238, 232, 255))
            dc.line([(mx - m_s, y_top + dent_h), (mx + m_s, y_top + dent_h)], fill=(196, 175, 168, 200), width=2)
        # Língua sutil no fundo interno
        if abertura > 0.38:
            dc.ellipse(
                [mx - m_s * 0.62, y_top + alto * 0.46, mx + m_s * 0.62, y_top + alto * 1.18],
                fill=(166, 84, 80, 255),
            )
        tela.paste(camada_cav, (0, 0), cav_mask)

        d = ImageDraw.Draw(tela, "RGBA")
        # Contorno nítido do lábio superior (acompanha y_top sem subir demais)
        d.line(
            [(mx - m_s * 1.04, y_top + 1), (mx, y_top - 1), (mx + m_s * 1.04, y_top + 1)],
            fill=(92, 42, 34, 250),
            width=max(2, int(h * 0.0028 * S)),
        )
        # Contorno do lábio inferior
        d.arc(cav_box, 10, 170, fill=(116, 56, 44, 245), width=max(2, int(h * 0.0024 * S)))
        # Sombra suave abaixo do lábio inferior
        d.arc(
            [mx - m_s * 0.48, y_top + alto * 0.72, mx + m_s * 0.48, y_top + alto * 1.32],
            25, 155,
            fill=(145, 86, 62, 145),
            width=max(1, int(h * 0.0020 * S)),
        )

    tela_rs = tela.resize((cw // S, ch // S), Image.LANCZOS)
    img.alpha_composite(tela_rs, (int(cx - tela_rs.width / 2), int(cy - tela_rs.height * 0.42)))


def desenhar_palpebras(img, centros, piscar):
    if piscar < 0.08:
        return
    h, w = img.height, img.width
    arr = np.asarray(img)
    cx0, cy0 = centros[0]
    # Amostra cor limpa logo abaixo da pálpebra/bochecha superior (sem sobrancelha)
    py = min(h - 1, int(cy0 + h * 0.032))
    px = max(0, int(cx0))
    patch = arr[max(0, py - 3):min(h, py + 4), max(0, px - 5):min(w, px + 6)]
    if patch.size and (patch[:, :, 3] > 200).any():
        pele_arr = np.median(patch[patch[:, :, 3] > 200][:, :3], axis=0).astype(np.uint8)
        pele = (int(pele_arr[0]), int(pele_arr[1]), int(pele_arr[2]))
    else:
        pele = (193, 132, 94)

    # Máscara alfa separada (RGB da camada é 100% pele, sem mistura com preto!)
    mask = Image.new("L", (w, h), 0)
    dm = ImageDraw.Draw(mask)
    fech = min(1.0, piscar * 1.15)
    for cx, cy in centros:
        rx = w * 0.037
        top_y = cy - h * 0.015
        bot_y = top_y + h * 0.031 * fech
        dm.rounded_rectangle([cx - rx, top_y, cx + rx, bot_y], radius=int(rx * 0.35), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.8))
    camada = Image.new("RGBA", (w, h), pele + (255,))
    camada.putalpha(mask)
    img.alpha_composite(camada, (0, 0))

    d = ImageDraw.Draw(img, "RGBA")
    for cx, cy in centros:
        rx = w * 0.035
        linha_y = cy - h * 0.013 + h * 0.025 * fech
        d.arc(
            [cx - rx * 0.92, linha_y - h * 0.007, cx + rx * 0.92, linha_y + h * 0.006],
            12, 168,
            fill=(38, 22, 16, int(245 * min(1.0, piscar * 1.35))),
            width=max(2, int(h * 0.0038)),
        )


def _fonte_legenda(tam):
    from PIL import ImageFont
    for cand in (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if Path(cand).exists():
            return ImageFont.truetype(cand, tam)
    return fonte(tam)


def legenda_rodape(frame, texto):
    """Legenda limpa no rodapé (texto branco com contorno escuro, padrão noite2)."""
    if not texto.strip():
        return frame
    f = _fonte_legenda(40)
    d = ImageDraw.Draw(frame, "RGBA")
    linhas, atual = [], []
    for p in texto.split():
        teste = " ".join(atual + [p])
        if d.textlength(teste, font=f) > W - 80 and atual:
            linhas.append(" ".join(atual))
            atual = [p]
        else:
            atual.append(p)
    if atual:
        linhas.append(" ".join(atual))
    th = len(linhas) * 48
    y0 = H - th - 96
    for li, linha in enumerate(linhas):
        tw = d.textlength(linha, font=f)
        x = (W - tw) / 2
        y = y0 + li * 48
        for ox in (-2, 0, 2):
            for oy in (-2, 0, 2):
                if ox or oy:
                    d.text((x + ox, y + oy), linha, font=f, fill=(0, 0, 0, 235))
        d.text((x, y), linha, font=f, fill=(255, 255, 255, 255))
    return frame


def suave(v, janela=5):
    k = np.ones(janela) / janela
    return np.convolve(np.pad(v, janela // 2, mode="edge"), k, mode="valid")[:len(v)]


def render(roteiro, saida):
    saida = Path(saida).resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)
    dur = float(roteiro.get("duracao", 10.0))
    n = int(dur * FPS)
    audio = ROOT / roteiro["audio"]
    al = json.loads((ROOT / roteiro["alinhamento_visema"]).read_text(encoding="utf-8"))["frames"]
    abertura = np.array([f["abertura_efetiva"] for f in al[:n]], float)
    envelope = np.array([f["envelope_audio"] for f in al[:n]], float)
    enfase = suave(envelope, 7)
    enfase = enfase / max(0.2, np.percentile(enfase, 95))
    raw, sr, _ = _ler_wav(audio)
    rms = np.array([
        np.sqrt(np.mean(raw[int(i * sr / FPS):int((i + 1) * sr / FPS)] ** 2))
        if int((i + 1) * sr / FPS) <= len(raw) else 0.0
        for i in range(n)
    ])
    ativos = np.where(rms > 0.02)[0]
    ini, fim = (ativos[0] / FPS, ativos[-1] / FPS) if len(ativos) else (0, dur)

    sprite = sprite_limpo()
    base, braco = separar_braco(sprite)
    rig = Rig(base)
    bg_src = Image.open(FUNDO).convert("RGB")
    alvo_w = int(bg_src.height * W / H)
    x0 = max(0, int(bg_src.width * 0.52) - alvo_w // 2)
    bg = bg_src.crop((x0, 0, x0 + alvo_w, bg_src.height)).resize((W + 40, H + 40), Image.LANCZOS).convert("RGBA")

    # Piscada em t=1.50s (frame 36, capturado em i%12==0) e mais 3 piscadas naturais
    piscar_em = [1.45, 3.85, 6.45, 8.75]
    frases = roteiro.get("legenda_frases") or []

    frames_dir = saida.with_suffix(".frames")
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir()
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
            "-r", str(FPS), "-i", "-", "-i", str(audio),
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-t", str(dur), str(saida),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    serie = {"angulo": [], "sobrancelha": [], "abertura": []}
    anterior = None
    diffs = []
    for i in range(n):
        t = i / FPS
        f = al[min(i, len(al) - 1)]
        ab = float(abertura[i]) if i < len(abertura) else 0.0
        enf = float(np.clip(enfase[i], 0, 1)) if i < len(enfase) else 0.0
        falando = ini <= t <= fim
        sobrancelha = 0.25 + 0.75 * enf if falando else 0.35
        sorriso = float(np.clip(0.42 + 0.38 * enf + 0.45 * max(0.0, (t - fim) / max(0.4, dur - fim)), 0, 1))
        piscar = max([math.sin((t - tp) / 0.18 * math.pi) if 0 <= t - tp < 0.18 else 0.0 for tp in piscar_em])
        angulo = -1.6 * math.sin(t * 0.85) + 1.1 * math.sin(t * 0.37 + 1.2) + (1.3 * enf if falando else 0.0)
        dx_cab = 4.5 * math.sin(t * 0.62 + 0.5) + 2.5 * enf
        dy_cab = 3.2 * math.sin(t * 1.35) + 3.5 * enf

        pers, ancora = rig.deformar(angulo, dx_cab, dy_cab, sobrancelha, sorriso, mandibula=ab, piscar=piscar)
        ang_braco = -4.0 * math.sin(t * 1.15) - 4.5 * enf
        braco_rot = braco.rotate(
            ang_braco, resample=Image.BICUBIC,
            center=(COTOVELO[0] * braco.width, COTOVELO[1] * braco.height),
        )
        pers.alpha_composite(braco_rot, (0, 0))
        desenhar_boca(pers, ancora(BOCA), f["visema"], float(f["largura"]), ab, float(f["arredondado"]), float(f["dentes"]), sorriso)
        desenhar_palpebras(pers, [ancora(o) for o in OLHOS], piscar)

        serie["angulo"].append(round(angulo, 2))
        serie["sobrancelha"].append(round(sobrancelha, 2))
        serie["abertura"].append(round(ab, 3))

        p = t / dur
        ease = p * p * (3 - 2 * p)
        # Ancorado na borda inferior sem cortar a mão na borda direita
        altura = int(995 * (1.0 + 0.030 * ease))
        pers_big = pers.resize((int(pers.width * altura / pers.height), altura), Image.LANCZOS)
        bx = 20 + int(6 * math.sin(t * 0.5))
        fr = bg.crop((bx, 20, bx + W, 20 + H))
        px = int((W - pers_big.width) / 2 - 64 + 4 * math.sin(t * 0.9))
        py = H - pers_big.height + 12 + int(3 * math.sin(t * 1.6))
        fr.alpha_composite(pers_big, (px, py))

        texto_leg = next((seg[2] for seg in frases if seg[0] <= t <= seg[1]), "")
        fr = legenda_rodape(fr, texto_leg)

        rgb = fr.convert("RGB")
        if anterior is not None:
            diffs.append(float(np.abs(np.asarray(rgb, float) - anterior).mean()))
        anterior = np.asarray(rgb, float)
        if i % 12 == 0 or i == n - 1:
            rgb.save(frames_dir / f"f{i:04d}.jpg", quality=90)
        proc.stdin.write(rgb.tobytes())
    proc.stdin.close()
    proc.wait()

    melhor = max(range(-6, 7), key=lambda lag: np.corrcoef(
        abertura[max(0, lag):n + min(0, lag)],
        rms[max(0, -lag):n + min(0, -lag)],
    )[0, 1])
    corr = float(np.corrcoef(abertura, rms)[0, 1])
    metricas = {
        "saida": str(saida),
        "duracao_s": dur,
        "frames": n,
        "motor": "v19-boca-recortada-enquadramento-ancorado-ciclo18",
        "audio": str(audio),
        "fala_ativa_s": [round(ini, 2), round(fim, 2)],
        "sincronia": {"corr_abertura_rms": round(corr, 3), "melhor_lag_frames": int(melhor)},
        "movimento": {
            "diff_media_entre_frames": round(float(np.mean(diffs)), 3),
            "diff_max": round(float(np.max(diffs)), 3),
            "angulo_cabeca_graus": [min(serie["angulo"]), max(serie["angulo"])],
            "sobrancelha_0_1": [min(serie["sobrancelha"]), max(serie["sobrancelha"])],
            "piscadas": len(piscar_em),
        },
    }
    saida.with_suffix(".metricas.json").write_text(json.dumps(metricas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(metricas, ensure_ascii=False))
    return saida


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--roteiro", required=True)
    a = ap.parse_args()
    render(json.loads(Path(a.roteiro).read_text(encoding="utf-8")), a.saida)
