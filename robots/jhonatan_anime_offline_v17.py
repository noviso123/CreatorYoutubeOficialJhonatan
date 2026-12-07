#!/usr/bin/env python3
"""v17 rig facial/corporal por deformacao suave (ciclo16).

Feedback Jhonatan 07/12/2026 ~18h34 sobre v16: tudo bugado, fala/
movimento labial/movimento do rosto ruins, sem expressao facial.
Diagnostico: v16 era UMA pose estatica com boca desenhada e balanco
de 7px; alem disso o audio story6 acaba aos 7,5s (2,5s de silencio
estatico). Sprite/painel rigido nao alcanca expressao: abordagem
mudada para rig por campo de deslocamento suave sobre o sprite
aprovado (selfie_braco_gesto):
- cabeca: inclinacao (roll), aceno (nod) e giro sutil (yaw) em torno
  do pescoco, mascara suave que desvanece nos ombros (sem corte);
- sobrancelhas sobem com a enfase da fala (warp local);
- palpebras: piscar com compressao do olho + palpebra cor de pele;
- bochechas sobem com o sorriso; mandibula desce com a abertura;
- braco do gesto em camada separada girando no cotovelo;
- boca redesenhada por visema do alinhamento fonema a fonema,
  abertura direto do envelope (sem suavizacao que atrasa), fechada
  em pausa/M/B/P, dentes/lingua conforme abertura.
Tudo 2D, mesmo personagem, sem warp destrutivo (amplitudes pequenas).
Limite honesto: continua sendo um sprite deformado -- nao e animacao
articulada de verdade nem 100%/frame.
"""
import argparse, json, math, shutil, subprocess, sys
from pathlib import Path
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
# ancoras medidas no sprite (fracao)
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
    im = Image.fromarray(arr, "RGBA")
    im.putalpha(im.split()[3].filter(ImageFilter.GaussianBlur(0.9)))
    return im


def separar_braco(sprite):
    """Braco do gesto (antebraco+mao) em camada; base sem ele."""
    w, h = sprite.size
    mascara = Image.new("L", (w, h), 0)
    poli = [(0.665, 0.690), (0.765, 0.660), (0.815, 0.565), (0.855, 0.455),
            (0.960, 0.450), (1.000, 0.515), (0.978, 0.660), (0.878, 0.720),
            (0.785, 0.793), (0.725, 0.806), (0.672, 0.753)]
    ImageDraw.Draw(mascara).polygon([(x * w, y * h) for x, y in poli], fill=255)
    mascara = mascara.filter(ImageFilter.GaussianBlur(2.0))
    m = np.asarray(mascara).astype(np.float32) / 255.0
    arr = np.asarray(sprite).astype(np.float32)
    braco = arr.copy(); braco[:, :, 3] *= m
    base = arr.copy(); base[:, :, 3] *= (1.0 - m)
    return (Image.fromarray(base.astype(np.uint8), "RGBA"),
            Image.fromarray(braco.astype(np.uint8), "RGBA"))


class Rig:
    """Campo de deslocamento suave pre-computado (mascaras/grades)."""

    def __init__(self, sprite):
        self.w, self.h = sprite.size
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.xx, self.yy = xx, yy
        # mascara da cabeca: 1 no rosto/cabelo, desvanece ate os ombros
        yf = yy / self.h
        self.m_cabeca = np.clip((0.50 - yf) / 0.14, 0, 1)
        self.m_cabeca = self.m_cabeca ** 1.5
        # gaussianas locais
        def gauss(cx, cy, sx, sy):
            return np.exp(-(((xx - cx * self.w) / (sx * self.w)) ** 2
                            + ((yy - cy * self.h) / (sy * self.h)) ** 2))
        self.g_sobrancelha = sum(gauss(cx, cy, 0.055, 0.030)
                                 for cx, cy in SOBRANCELHAS)
        self.g_bochecha = gauss(0.425, 0.295, 0.055, 0.040) \
            + gauss(0.545, 0.295, 0.055, 0.040)
        self.g_mandibula = gauss(BOCA[0], 0.375, 0.085, 0.055)
        self.g_olhos = [gauss(cx, cy, 0.042, 0.026) for cx, cy in OLHOS]
        # premultiplicado p/ warp sem halo
        arr = np.asarray(sprite).astype(np.float32) / 255.0
        self.premult = arr.copy()
        self.premult[:, :, :3] *= arr[:, :, 3:4]

    def deformar(self, ang_graus, dx_cab, dy_cab, sobrancelha, sorriso,
                 mandibula, piscar):
        """Retorna sprite deformado + transformacao das ancoras do rosto."""
        w, h = self.w, self.h
        px, py = PIVO_PESCOCO[0] * w, PIVO_PESCOCO[1] * h
        a = math.radians(ang_graus)
        ca, sa = math.cos(a), math.sin(a)
        # deslocamento da cabeca (rotacao+translacao) ponderado
        rx = (self.xx - px) * ca - (self.yy - py) * sa + px + dx_cab
        ry = (self.xx - px) * sa + (self.yy - py) * ca + py + dy_cab
        disp_x = (rx - self.xx) * self.m_cabeca
        disp_y = (ry - self.yy) * self.m_cabeca
        # expressao local
        disp_y = disp_y - sobrancelha * 10.0 * self.g_sobrancelha
        disp_y = disp_y - sorriso * 6.0 * self.g_bochecha
        disp_y = disp_y + mandibula * 6.0 * self.g_mandibula
        if piscar > 0.02:
            for (cx, cy), g in zip(OLHOS, self.g_olhos):
                disp_y = disp_y + (cy * h - self.yy) * piscar * 0.80 * g
        # mapeamento inverso aproximado: fonte = saida - deslocamento
        src_x = self.xx - disp_x
        src_y = self.yy - disp_y
        canais = []
        for c in range(4):
            canais.append(ndimage.map_coordinates(
                self.premult[:, :, c], [src_y, src_x], order=1,
                mode="constant", cval=0.0))
        out = np.stack(canais, axis=2)
        alfa = np.clip(out[:, :, 3:4], 0, 1)
        rgb = np.where(alfa > 0.004, out[:, :, :3] / np.maximum(alfa, 0.004), 0)
        img = Image.fromarray(
            (np.clip(np.dstack([rgb, alfa]), 0, 1) * 255).astype(np.uint8),
            "RGBA")

        def ancora(p):
            x, y = p[0] * w, p[1] * h
            return ((x - px) * ca - (y - py) * sa + px + dx_cab,
                    (x - px) * sa + (y - py) * ca + py + dy_cab)
        return img, ancora


def desenhar_boca(img, centro, visema, largura_v, abertura, redondo,
                  dentes_v, sorriso):
    """Boca por visema no rosto; fechada em pausa/M/B/P."""
    cx, cy = centro
    h = img.height
    meia = img.width * 0.046 * (0.52 if redondo else max(0.70, largura_v))
    meia *= 1.0 + 0.10 * sorriso
    # apaga sorriso original clonando pele acima (mascara suave)
    pw, ph = int(meia * 2.5), int(h * 0.066)
    x0, y0 = int(cx - pw / 2), int(cy - ph / 2)
    fonte_pele = Image.new("RGBA", (pw, ph), (206, 146, 103, 255))
    mascara = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mascara).ellipse(
        [pw * 0.06, ph * 0.06, pw * 0.94, ph * 0.94], fill=255)
    mascara = mascara.filter(ImageFilter.GaussianBlur(ph * 0.20))
    img.paste(fonte_pele, (x0, y0), mascara)
    d = ImageDraw.Draw(img, "RGBA")
    canto_y = cy - h * 0.006 * sorriso
    if abertura < 0.07 or visema in ("P", "M", "B"):
        # labios fechados, leve curva de sorriso
        d.arc([cx - meia, canto_y - h * 0.012, cx + meia,
               canto_y + h * 0.016], 12, 168, fill=(124, 64, 54, 255),
              width=max(2, int(h * 0.0038)))
        return
    alto = h * (0.012 + 0.034 * abertura)
    # cavidade
    d.pieslice([cx - meia, cy - alto * 0.62, cx + meia, cy + alto * 1.30],
               0, 180, fill=(92, 40, 36, 245))
    if abertura > 0.42:  # lingua
        d.pieslice([cx - meia * 0.55, cy + alto * 0.35, cx + meia * 0.55,
                    cy + alto * 1.28], 0, 180, fill=(176, 96, 92, 235))
    if dentes_v > 0.15 and abertura > 0.18:  # dentes superiores
        d.pieslice([cx - meia * 0.82, cy - alto * 0.62, cx + meia * 0.82,
                    cy + alto * 0.02], 0, 180, fill=(250, 248, 243, 245))
    # labio inferior
    d.arc([cx - meia * 0.96, cy + alto * 0.45, cx + meia * 0.96,
           cy + alto * 1.55], 15, 165, fill=(152, 86, 68, 255),
          width=max(2, int(h * 0.0032)))


def desenhar_palpebras(img, centros, piscar):
    if piscar < 0.05:
        return
    d = ImageDraw.Draw(img, "RGBA")
    pele = (198, 138, 96)
    for cx, cy in centros:
        rx, ry = img.width * 0.034, img.height * 0.020 * piscar
        d.ellipse([cx - rx, cy - ry * 1.35, cx + rx, cy + ry * 0.55],
                  fill=pele + (int(245 * piscar),))
        d.arc([cx - rx * 0.92, cy - img.height * 0.004, cx + rx * 0.92,
               cy + img.height * 0.007], 18, 162,
              fill=(66, 40, 30, int(230 * piscar)),
              width=max(2, int(img.height * 0.003)))


def legenda(frame, texto, frac):
    palavras = texto.split()
    f = fonte(33)
    d = ImageDraw.Draw(frame, "RGBA")
    linhas, atual = [], []
    for p in palavras:
        if d.textlength(" ".join(atual + [p]), font=f) > W - 90 and atual:
            linhas.append(atual); atual = [p]
        else:
            atual.append(p)
    if atual:
        linhas.append(atual)
    ativa = min(len(palavras) - 1, int(frac * len(palavras)))
    th = len(linhas) * 43
    y0 = H - th - 42
    d.rounded_rectangle([26, y0 - 13, W - 26, y0 + th + 11], 18,
                        fill=(0, 0, 0, 155))
    idx = 0
    for li, linha in enumerate(linhas):
        larguras = [d.textlength(p + " ", font=f) for p in linha]
        x = (W - sum(larguras)) / 2
        for p, lp in zip(linha, larguras):
            cor = (255, 214, 64, 255) if idx == ativa else (255, 255, 255, 255)
            d.text((x, y0 + li * 43), p, font=f, fill=cor)
            x += lp
            idx += 1
    return frame


def suave(v, janela=5):
    k = np.ones(janela) / janela
    return np.convolve(np.pad(v, janela // 2, mode="edge"), k, mode="valid")[:len(v)]


def render(roteiro, saida):
    saida = Path(saida).resolve(); saida.parent.mkdir(parents=True, exist_ok=True)
    dur = float(roteiro.get("duracao", 10.0)); n = int(dur * FPS)
    audio = ROOT / roteiro["audio"]
    al = json.loads((ROOT / roteiro["alinhamento_visema"]).read_text(
        encoding="utf-8"))["frames"]
    abertura = np.array([f["abertura_efetiva"] for f in al[:n]], float)
    envelope = np.array([f["envelope_audio"] for f in al[:n]], float)
    # enfase: envelope suavizado (expressao, nao boca -- boca sem atraso)
    enfase = suave(envelope, 7)
    enfase = enfase / max(0.2, np.percentile(enfase, 95))
    raw, sr, _ = _ler_wav(audio)
    rms = np.array([np.sqrt(np.mean(
        raw[int(i * sr / FPS):int((i + 1) * sr / FPS)] ** 2))
        if int((i + 1) * sr / FPS) <= len(raw) else 0.0 for i in range(n)])
    ativos = np.where(rms > 0.02)[0]
    ini, fim = (ativos[0] / FPS, ativos[-1] / FPS) if len(ativos) else (0, dur)

    sprite = sprite_limpo()
    base, braco = separar_braco(sprite)
    rig = Rig(base)
    bg_src = Image.open(FUNDO).convert("RGB")
    alvo_w = int(bg_src.height * W / H)
    x0 = max(0, int(bg_src.width * 0.52) - alvo_w // 2)
    bg = bg_src.crop((x0, 0, x0 + alvo_w, bg_src.height)) \
        .resize((W + 40, H + 40), Image.LANCZOS).convert("RGBA")

    piscar_em = [1.15, 3.65, 6.05, 8.55]
    frames_dir = saida.with_suffix(".frames")
    shutil.rmtree(frames_dir, ignore_errors=True); frames_dir.mkdir()
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
         f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(audio),
         "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-t", str(dur), str(saida)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)
    serie = {"angulo": [], "sobrancelha": [], "abertura": []}
    anterior = None; diffs = []
    for i in range(n):
        t = i / FPS
        f = al[min(i, len(al) - 1)]
        ab = float(abertura[i]) if i < len(abertura) else 0.0
        enf = float(np.clip(enfase[i], 0, 1)) if i < len(enfase) else 0.0
        falando = ini <= t <= fim
        # expressao viva: sobrancelha com enfase, sorriso cresce no fim
        sobrancelha = 0.25 + 0.75 * enf if falando else 0.35
        sorriso = float(np.clip(0.45 + 0.4 * enf
                                + 0.5 * max(0.0, (t - fim) / max(0.4, dur - fim)),
                                0, 1))
        piscar = max([math.sin((t - tp) / 0.18 * math.pi)
                      if 0 <= t - tp < 0.18 else 0.0 for tp in piscar_em])
        # cabeca: inclinacao por frase + aceno nos acentos + giro sutil
        angulo = (-1.6 * math.sin(t * 0.85) + 1.1 * math.sin(t * 0.37 + 1.2)
                  + (1.3 * enf if falando else 0.0))
        dx_cab = 5.0 * math.sin(t * 0.62 + 0.5) + 3.0 * enf
        dy_cab = 3.5 * math.sin(t * 1.35) + 4.0 * enf  # aceno nos acentos
        pers, ancora = rig.deformar(
            angulo, dx_cab, dy_cab, sobrancelha, sorriso,
            mandibula=ab, piscar=piscar)
        # braco do gesto girando no cotovelo com a enfase
        ang_braco = -4.5 * math.sin(t * 1.15) - 5.0 * enf
        braco_rot = braco.rotate(
            ang_braco, resample=Image.BICUBIC,
            center=(COTOVELO[0] * braco.width, COTOVELO[1] * braco.height))
        pers.alpha_composite(braco_rot, (0, 0))
        desenhar_boca(pers, ancora(BOCA), f["visema"], float(f["largura"]),
                      ab, float(f["arredondado"]), float(f["dentes"]), sorriso)
        desenhar_palpebras(pers, [ancora(o) for o in OLHOS], piscar)
        serie["angulo"].append(round(angulo, 2))
        serie["sobrancelha"].append(round(sobrancelha, 2))
        serie["abertura"].append(round(ab, 3))
        # compoe: push-in lento + balanco do corpo + parallax do fundo
        p = t / dur; ease = p * p * (3 - 2 * p)
        altura = int(885 * (1.0 + 0.045 * ease))
        pers_big = pers.resize(
            (int(pers.width * altura / pers.height), altura), Image.LANCZOS)
        bx = 20 + int(6 * math.sin(t * 0.5))
        fr = bg.crop((bx, 20, bx + W, 20 + H))
        px = int((W - pers_big.width) / 2 - 58 + 6 * math.sin(t * 0.9))
        py = int(150 - 30 * ease + 4 * math.sin(t * 1.6))
        fr.alpha_composite(pers_big, (px, py))
        frac = float(np.clip((t - ini) / max(0.1, fim - ini), 0, 1))
        fr = legenda(fr, roteiro["texto"], frac)
        rgb = fr.convert("RGB")
        if anterior is not None:
            diffs.append(float(np.abs(
                np.asarray(rgb, float) - anterior).mean()))
        anterior = np.asarray(rgb, float)
        if i % 12 == 0 or i == n - 1:
            rgb.save(frames_dir / f"f{i:04d}.jpg", quality=90)
        proc.stdin.write(rgb.tobytes())
    proc.stdin.close(); proc.wait()

    # sincronia: abertura visual x RMS do audio, melhor lag
    melhor = max(range(-6, 7), key=lambda lag: np.corrcoef(
        abertura[max(0, lag):n + min(0, lag)],
        rms[max(0, -lag):n + min(0, -lag)])[0, 1])
    corr = float(np.corrcoef(abertura, rms)[0, 1])
    metricas = {
        "saida": str(saida), "duracao_s": dur, "frames": n,
        "motor": "v17-rig-facial-deformacao-suave-ciclo16",
        "audio": str(audio), "fala_ativa_s": [round(ini, 2), round(fim, 2)],
        "sincronia": {"corr_abertura_rms": round(corr, 3),
                      "melhor_lag_frames": int(melhor)},
        "movimento": {"diff_media_entre_frames": round(float(np.mean(diffs)), 3),
                      "diff_max": round(float(np.max(diffs)), 3),
                      "angulo_cabeca_graus": [min(serie["angulo"]),
                                              max(serie["angulo"])],
                      "sobrancelha_0_1": [min(serie["sobrancelha"]),
                                          max(serie["sobrancelha"])],
                      "piscadas": len(piscar_em)},
    }
    saida.with_suffix(".metricas.json").write_text(
        json.dumps(metricas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(metricas, ensure_ascii=False))
    return saida


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--roteiro", required=True)
    a = ap.parse_args()
    render(json.loads(Path(a.roteiro).read_text(encoding="utf-8")), a.saida)
