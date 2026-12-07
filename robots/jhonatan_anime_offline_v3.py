#!/usr/bin/env python3
"""Jhonatan Anime offline v3: rig 2D por partes a partir da ficha aprovada.

Melhorias sobre a v2 (tudo deterministico, sem rede/cota/API):
- Rig por partes: cabeca, tronco/pernas (base) e bracos esquerdo/direito sao
  recortados da ficha aprovada com mascaras poligonais suaves (feather) e
  rotacionados em torno de pivos anatomicos (pescoco/ombros). A base tem as
  partes apagadas, entao nao ha braco/cabeca duplicados quando o gesto move.
- Gestos: acenar (braco erguido + oscilacao), apontar, aberto (dois bracos),
  balanco (bracos alternados + balanco do tronco), repouso (micro-movimento).
  Envelope suave de entrada/saida por segmento.
- Rosto: piscar periodico (palpebras cor de pele amostrada da ficha),
  sobrancelha erguida em enfase e expressoes (animado/serio) via boca/cabeca.
- Lip-sync por visemas: grafemas pt-BR -> visemas (A/E/I/O/U/M/F/S/L/R),
  parametros continuos (largura/abertura/arredondamento/dentes) interpolados
  entre fonemas, linha do tempo encaixada no inicio/fim real da fala no audio
  e modulada pela amplitude (pausa volta ao sorriso original da ficha).
- Cenarios aprovados com parallax (fundo desloca contra a camera), camera
  com zoom/pan suave por segmento, sombra de contato, crossfade entre cenas.
- Legenda karaoke: palavra atual destacada, sincronizada com a fala.
- B-roll aprovado (academia/almoco/cafe/noite) com Ken Burns + pan.
- Voz: --voz piper (padrao, voz_miles.py existente com fallback Piper local)
  ou --voz neural (clone XTTS da Miles via voz_miles_neural.py --lote:
  modelo carrega uma vez p/ todos os segmentos, cache por hash em
  content/voz-miles-cache/; licenca XTTS CPML nao-comercial). Sem fallback
  silencioso: se o neural falhar, o render para em vez de trocar a voz.

Limite honesto: continua sendo recorte animado de 1 ficha - nao inventa pose,
roupa, cenario nem acao nova (andar, pegar objeto, virar de costas) e a boca
e desenhada sobre o sorriso da ficha. Nao e equivalente a geracao em nuvem.
"""
import argparse, json, math, random, subprocess, sys, textwrap, unicodedata, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline import recortar, cover, fonte, FICHA, CENARIOS, WS
from jhonatan_anime_offline_v2 import FOTOS, falar

W, H, FPS = 720, 1280, 24
CENARIOS_V3 = dict(CENARIOS)
CENARIOS_V3["wellness_fachada"] = (
    WS / "jhonatan-anime-perfis/referencias-orla-wellness/"
         "media-generation-wellness-orla-2d-fiel-0-dc7c8d9d-4c9e-4ed9-8999-7033f21e0f83.webp")
CENARIOS_V3["quarto"] = (
    WS / "jhonatan-anime-perfis/referencias-atlantica-ville/"
         "media-generation-quarto-kitnet-fiel-video-2d-az-0-615cbaac-f730-4fab-be6b-301ba8fb89e6.webp")
# Derivado do quarto aprovado: so os vidros da janela alta viram ceu nublado
# claro de manha (resto intacto). Gerado localmente, sem rede/cota.
CENARIOS_V3["quarto_manha"] = (
    Path(__file__).resolve().parents[1]
    / "content/jhonatan-anime-offline/assets/quarto-manha.webp")

# --- Calibracao da ficha aprovada (fracoes do sprite recortado 578x1894) ---
OLHOS = [(0.430, 0.073), (0.575, 0.073)]
BOCA = (0.505, 0.109)
PIVO_CABECA = (0.500, 0.145)
PIVO_OMBRO = {"esq": (0.125, 0.300), "dir": (0.875, 0.300)}
POLI_CABECA = [(0.50, -0.01), (0.64, 0.01), (0.685, 0.06), (0.675, 0.10),
               (0.62, 0.140), (0.55, 0.168), (0.45, 0.168), (0.38, 0.140),
               (0.325, 0.10), (0.315, 0.06), (0.36, 0.01)]
POLI_BRACO = {
    "esq": [(-0.01, 0.285), (0.175, 0.285), (0.175, 0.34), (0.165, 0.44),
            (0.210, 0.50), (0.210, 0.585), (-0.01, 0.585)],
    "dir": [(1.01, 0.285), (0.825, 0.285), (0.825, 0.34), (0.835, 0.44),
            (0.790, 0.50), (0.790, 0.585), (1.01, 0.585)],
}


def _mascara(tamanho, poli):
    m = Image.new("L", tamanho, 0)
    ImageDraw.Draw(m).polygon([(x * tamanho[0], y * tamanho[1]) for x, y in poli], fill=255)
    return m.filter(ImageFilter.GaussianBlur(3))


def montar_rig(roupa=None):
    """Recorta cabeca/bracos da ficha; base fica sem essas partes.

    Braco = so pixels de pele dentro do poligono (nao leva calca/camisa junto);
    manga fica na base e e redesenhada sobre a junta do ombro. O buraco que a
    mao deixa sobre a calca e preenchido estendendo a cor da linha (inpaint).
    """
    sprite = recortar(FICHA)
    arr = np.asarray(sprite).astype(np.float32)
    arr[:, :, 3] = np.clip((arr[:, :, 3] - 45) * 1.5, 0, 255)  # tira franja clara
    pele_px = ((arr[:, :, 0] - arr[:, :, 2] > 22) & (arr[:, :, 0] > 55)).astype(np.float32)
    partes, apagar, apagar_braco = {}, np.ones(sprite.size[::-1], np.float32), \
        np.ones(sprite.size[::-1], np.float32)
    for nome, poli in [("cabeca", POLI_CABECA), ("esq", POLI_BRACO["esq"]),
                       ("dir", POLI_BRACO["dir"])]:
        m = np.clip((np.asarray(_mascara(sprite.size, poli)).astype(np.float32)
                     / 255.0 - 0.30) / 0.70, 0, 1)
        m_apagar = m
        if nome in ("esq", "dir"):
            m = m * pele_px
            # base apaga tambem o contorno escuro do braco (dilatacao da mascara)
            m_apagar = np.asarray(Image.fromarray((m * 255).astype(np.uint8))
                                  .filter(ImageFilter.MaxFilter(11)),
                                  dtype=np.float32) / 255.0
            apagar_braco *= (1.0 - m_apagar)
        elif nome == "cabeca":
            # base mantem o pescoco: peca da cabeca sobrepoe, sem buraco ao girar
            yy = np.linspace(0, 1, sprite.height)[:, None]
            m_apagar = m * np.clip((0.140 - yy) / 0.02, 0, 1)
        peca = arr.copy()
        peca[:, :, 3] = arr[:, :, 3] * m
        partes[nome] = Image.fromarray(peca.astype(np.uint8), "RGBA")
        apagar *= (1.0 - m_apagar)
    base = arr.copy()
    base[:, :, 3] = arr[:, :, 3] * apagar
    opaco = base[:, :, 3] > 200
    buraco = (arr[:, :, 3] > 200) & ~opaco & (apagar_braco < 0.5)
    h = base.shape[0]
    for y in range(int(h * 0.24), int(h * 0.62)):
        xs = np.where(opaco[y])[0]
        if len(xs) < 2:
            continue
        alvo = np.where(buraco[y])[0]
        if not len(alvo):
            continue
        esq = xs[np.clip(np.searchsorted(xs, alvo) - 1, 0, len(xs) - 1)]
        dir_ = xs[np.clip(np.searchsorted(xs, alvo), 0, len(xs) - 1)]
        lim = 52 if y > h * 0.47 else 28
        ok = (alvo - esq <= lim) & (dir_ - alvo <= lim) & (esq < alvo) & (dir_ > alvo)
        alvo = alvo[ok]
        if len(alvo):
            perto = xs[np.argmin(np.abs(alvo[:, None] - xs[None, :]), axis=1)]
            base[y, alvo, :3] = base[y, perto, :3]
            base[y, alvo, 3] = 255
    partes["base"] = Image.fromarray(base.astype(np.uint8), "RGBA")
    # mangas: recorte da base redesenhado sobre a junta ombro/braco
    for nome, poli in [("manga_esq", [(-0.01, 0.16), (0.21, 0.16), (0.21, 0.33),
                                      (-0.01, 0.33)]),
                       ("manga_dir", [(0.79, 0.16), (1.01, 0.16), (1.01, 0.33),
                                      (0.79, 0.33)])]:
        m = np.clip((np.asarray(_mascara(sprite.size, poli)).astype(np.float32)
                     / 255.0 - 0.30) / 0.70, 0, 1)
        peca = base.copy()
        peca[:, :, 3] = base[:, :, 3] * m
        partes[nome] = Image.fromarray(peca.astype(np.uint8), "RGBA")
    if roupa == "regata_preta":
        # Roupa da apresentacao aprovada: regata machao preta (sem marca).
        # Recolore o azul-marinho da ficha p/ preto, apaga mangas/ombros da
        # camisa (bracos de pele continuam) e abre a gola com pele.
        for nome in ("base", "manga_esq", "manga_dir"):
            a = np.asarray(partes[nome]).astype(np.float32)
            azul = (a[:, :, 2] > a[:, :, 0] + 18) & (a[:, :, 2] > 35)
            yy = np.linspace(0, 1, a.shape[0])[:, None]
            azul &= (yy > 0.14) & (yy < 0.58)
            lum = (0.35 * a[:, :, 0] + 0.45 * a[:, :, 1] + 0.20 * a[:, :, 2])
            a[azul, 0] = lum[azul] * 0.55 + 8
            a[azul, 1] = lum[azul] * 0.55 + 8
            a[azul, 2] = lum[azul] * 0.60 + 10
            if nome == "base":
                h, w = a.shape[:2]
                ombro = np.zeros((h, w), bool)
                ombro[int(h*0.155):int(h*0.345), :int(w*0.205)] = True
                ombro[int(h*0.155):int(h*0.345), int(w*0.795):] = True
                a[ombro, 3] = 0
                # gola cavada: elipse de pele no alto do peito
                Y, X = np.mgrid[0:h, 0:w]
                gola = (((X - w*0.50) / (w*0.145))**2 +
                        ((Y - h*0.175) / (h*0.045))**2 < 1) & (a[:, :, 3] > 0)
                pele_rgb = np.array([176, 118, 84], np.float32)
                a[gola, :3] = pele_rgb
            else:
                a[:, :, 3] = 0  # sem manga na regata
            partes[nome] = Image.fromarray(a.astype(np.uint8), "RGBA")
    px = sprite.getpixel((int(sprite.width * 0.50), int(sprite.height * 0.125)))
    partes["pele"] = px[:3]
    return partes


class Parte:
    """Peca do rig em tamanho de exibicao, rotacionavel em torno do pivo.
    A peca e recortada no seu bbox alfa (cabeca/braco sao pequenos); girar
    a tela cheia do sprite custava ~5s/frame."""

    def __init__(self, img, pivo_frac, altura):
        escala = altura / img.height
        self.larg = int(img.width * escala)
        self.alt = altura
        cheia = img.resize((self.larg, altura), Image.LANCZOS)
        bbox = cheia.getchannel("A").getbbox() or (0, 0, self.larg, altura)
        self.offset = (bbox[0], bbox[1])
        self.img = cheia.crop(bbox)
        self.pivo = (pivo_frac[0] * self.larg - bbox[0],
                     pivo_frac[1] * altura - bbox[1])
        self.raio = int(max(
            math.hypot(self.pivo[0] - x, self.pivo[1] - y)
            for x in (0, self.img.width) for y in (0, self.img.height))) + 4
        self.tela = Image.new("RGBA", (self.raio * 2, self.raio * 2), (0, 0, 0, 0))
        self.tela.alpha_composite(self.img, (int(self.raio - self.pivo[0]),
                                             int(self.raio - self.pivo[1])))

    def desenhar(self, destino, pos, angulo_graus, antes=None):
        if antes is None:
            # cache de rotacao quantizada (0,5 grau): base/bracos repetem
            # angulos ao longo do gesto; girar tela cheia por frame custava
            # segundos/frame no pose selfie.
            chave = round(angulo_graus * 2) / 2
            cache = self.__dict__.setdefault("_rot_cache", {})
            if chave not in cache:
                if len(cache) > 64: cache.clear()
                if abs(chave) <= 3.0:
                    img = self.img.rotate(chave, resample=Image.BILINEAR,
                                          center=self.pivo) if abs(chave) > 0.05 \
                        else self.img
                    cache[chave] = (img, self.offset)
                else:
                    tela = self.tela.rotate(chave, resample=Image.BILINEAR,
                                            center=(self.raio, self.raio))
                    cache[chave] = (tela, (self.offset[0] + self.pivo[0] - self.raio,
                                           self.offset[1] + self.pivo[1] - self.raio))
            img, off = cache[chave]
            destino.alpha_composite(img, (int(pos[0] + off[0]),
                                          int(pos[1] + off[1])))
            return
        if antes is None and abs(angulo_graus) <= 3.0:
            img = self.img.rotate(angulo_graus, resample=Image.BILINEAR,
                                  center=self.pivo) if abs(angulo_graus) > 0.05 \
                else self.img
            destino.alpha_composite(img, (int(pos[0] + self.offset[0]),
                                          int(pos[1] + self.offset[1])))
            return
        tela = self.tela.copy() if antes else self.tela
        if antes:
            # ox,oy = origem do sprite inteiro dentro da tela (coords da ficha)
            antes(tela, self.raio - self.pivo[0] - self.offset[0],
                  self.raio - self.pivo[1] - self.offset[1])
        if abs(angulo_graus) > 0.05:
            tela = tela.rotate(angulo_graus, resample=Image.BILINEAR,
                               center=(self.raio, self.raio))
        destino.alpha_composite(
            tela, (int(pos[0] + self.offset[0] + self.pivo[0] - self.raio),
                   int(pos[1] + self.offset[1] + self.pivo[1] - self.raio)))


# ---------------- visemas pt-BR ----------------
# parametros: (largura, abertura, arredondado, dentes)
VISEMAS = {
    "A": (1.00, 1.00, 0.0, 0.35), "E": (1.18, 0.48, 0.0, 0.9),
    "I": (1.22, 0.30, 0.0, 0.9), "O": (0.58, 0.85, 1.0, 0.2),
    "U": (0.42, 0.58, 1.0, 0.0), "M": (0.92, 0.03, 0.0, 0.0),
    "F": (1.02, 0.20, 0.0, 1.0), "S": (1.12, 0.24, 0.0, 1.0),
    "L": (0.86, 0.42, 0.0, 0.3), "R": (0.82, 0.36, 0.2, 0.2),
    "P": (0.0, 0.0, 0.0, 0.0),  # pausa -> sorriso original
}
_MAPA = {}
for letras, v in [("aáàâã", "A"), ("eéê", "E"), ("iíy", "I"), ("oóôõ", "O"),
                  ("uúü", "U"), ("bmp", "M"), ("fv", "F"), ("szxç", "S"),
                  ("lhntd", "L"), ("r", "R"), ("cgqkj", "R")]:
    for c in letras:
        _MAPA[c] = v


def linha_visemas(texto):
    """[(visema, peso_duracao)] a partir dos grafemas do texto."""
    t = texto.lower()
    seq, i = [], 0
    while i < len(t):
        par = t[i:i + 2]
        if par in ("ch", "lh", "nh"):
            seq.append(("S" if par == "ch" else "L", 0.8)); i += 2; continue
        if par in ("qu", "gu"):
            seq.append(("R", 0.7)); i += 2; continue
        c = t[i]; i += 1
        if c in _MAPA:
            seq.append((_MAPA[c], 1.5 if _MAPA[c] in "AEIOU" else 0.75))
        elif c in " ,;":
            seq.append(("P", 0.55))
        elif c in ".!?":
            seq.append(("P", 1.3))
    return seq or [("P", 1.0)]


def params_visema(seq, frac):
    """Interpola parametros do visema na posicao frac (0..1) da fala."""
    total = sum(p for _, p in seq)
    alvo, acc = frac * total, 0.0
    for idx, (v, peso) in enumerate(seq):
        if acc + peso >= alvo or idx == len(seq) - 1:
            local = (alvo - acc) / peso if peso else 0.0
            atual = np.array(VISEMAS[v], float)
            if local > 0.65 and idx + 1 < len(seq):  # coarticulacao
                prox = np.array(VISEMAS[seq[idx + 1][0]], float)
                atual = atual + (prox - atual) * ((local - 0.65) / 0.35) * 0.8
            return atual
        acc += peso
    return np.zeros(4)


def desenhar_rosto(tela, ox, oy, parte, pele, vis, intensidade, piscar, sobrancelha):
    """Boca por visema + piscar, nas coords da peca cabeca.
    (Sobrancelha redesenhada foi testada e removida: virava deformacao.)"""
    larg, alt = parte.larg, parte.alt
    if piscar > 0.03:  # palpebra fina cor de pele + linha dos cilios embaixo
        for ex, ey in OLHOS:
            cx, cy = ox + ex * larg, oy + ey * alt
            rx, ry = larg * 0.030, alt * 0.0048 * piscar
            ImageDraw.Draw(tela, "RGBA").ellipse(
                [cx - rx, cy - ry * 1.5, cx + rx, cy + ry],
                fill=pele + (int(255 * piscar),))
        d = ImageDraw.Draw(tela, "RGBA")
        for ex, ey in OLHOS:
            cx, cy = ox + ex * larg, oy + ey * alt
            rx = larg * 0.028
            d.arc([cx - rx, cy - alt * 0.003, cx + rx, cy + alt * 0.004],
                  20, 160, fill=(70, 42, 30, int(200 * piscar)),
                  width=max(2, larg // 170))
    largura, abertura, redondo, dentes = vis
    if intensidade < 0.06 or largura <= 0:
        return  # pausa: sorriso original da ficha
    cx, cy = ox + BOCA[0] * larg, oy + BOCA[1] * alt
    rw, rh = int(larg * 0.13), int(alt * 0.02)
    rem = Image.new("RGBA", (rw * 2, rh * 2), (0, 0, 0, 0))
    ImageDraw.Draw(rem).ellipse(
        [rw - larg * 0.105, rh - alt * 0.012, rw + larg * 0.105, rh + alt * 0.012],
        fill=pele + (int(255 * intensidade),))
    tela.alpha_composite(rem.filter(ImageFilter.GaussianBlur(max(3, larg // 70))),
                         (int(cx - rw), int(cy - rh)))
    d = ImageDraw.Draw(tela, "RGBA")
    rx = larg * 0.044 * largura
    ry = alt * (0.0009 + 0.0048 * abertura)
    if abertura < 0.09:  # M/B/P: labios pressionados
        d.line([cx - rx, cy, cx + rx, cy], fill=(122, 64, 54, 255),
               width=max(2, larg // 140))
        return
    d.ellipse([cx - rx*1.12, cy - ry*1.25, cx + rx*1.12, cy + ry*1.35],
              fill=(146, 82, 70, 255))  # labios
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(110, 52, 50, 255))
    if dentes > 0.15:
        th = ry * (0.28 + 0.35 * dentes)
        d.ellipse([cx - rx * 0.78, cy - ry - th * 0.4, cx + rx * 0.78, cy - ry + th],
                  fill=(243, 240, 232, 255))
    if abertura > 0.6 and not redondo:
        d.ellipse([cx - rx * 0.5, cy + ry * 0.35, cx + rx * 0.5, cy + ry * 1.0],
                  fill=(160, 78, 78, 255))
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 0, 360,
          fill=(132, 68, 56, 255), width=max(2, larg // 170))


# ---------------- gestos / movimento ----------------
def _suave(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def gesto(gesto_nome, t, dur):
    """(angulo_esq, angulo_dir, inclinacao_cabeca, balanco_tronco) em graus.
    Angulo positivo = braco gira p/ fora e p/ cima (sentido anti-horario na
    tela p/ o braco direito; espelhado p/ o esquerdo na composicao)."""
    env = _suave(t / 0.45) * _suave((dur - t) / 0.45)
    if gesto_nome == "acenar":
        return (6 * math.sin(t * 2.0) * env,
                (150 + 13 * math.sin(t * 7.5)) * env,
                3.0 * math.sin(t * 2.4) * env, 1.0 * math.sin(t * 2.4))
    if gesto_nome == "apontar":
        return (8 * math.sin(t * 1.8) * env,
                (64 + 4 * math.sin(t * 3.2)) * env,
                2.5 * math.sin(t * 2.0) * env, 0.6 * math.sin(t * 2.0))
    if gesto_nome == "aberto":
        return ((38 + 5 * math.sin(t * 2.6)) * env,
                (38 + 5 * math.sin(t * 2.6 + 0.6)) * env,
                3.0 * math.sin(t * 2.2) * env, 0.8 * math.sin(t * 2.2))
    if gesto_nome == "balanco":
        s = math.sin(t * 3.4)
        return (14 * s * env, -14 * s * env,
                2.2 * math.sin(t * 3.4 + 0.5) * env, 1.6 * s)
    if gesto_nome == "cozinhar":
        return (10 * math.sin(t * 2.2) * env,
                (34 + 9 * math.sin(t * 3.6)) * env,
                4.0 * math.sin(t * 1.8) * env, 0.7 * math.sin(t * 1.8))
    if gesto_nome == "segurar":
        return ((26 + 3 * math.sin(t * 2.0)) * env,
                (26 + 3 * math.sin(t * 2.0 + 0.5)) * env,
                2.5 * math.sin(t * 1.6) * env, 0.5 * math.sin(t * 1.6))
    return (5 * math.sin(t * 1.7), 5 * math.sin(t * 1.7 + 1.2),
            2.0 * math.sin(t * 1.5), 0.5 * math.sin(t * 1.5))  # repouso


def piscadas(dur_total, semente=7):
    rng, tempos, t = random.Random(semente), [], 0.9
    while t < dur_total:
        tempos.append(t)
        t += rng.uniform(2.3, 4.3)
    return tempos


def nivel_piscar(t_global, tempos):
    for tp in tempos:
        dt = t_global - tp
        if 0 <= dt < 0.16:
            return math.sin(dt / 0.16 * math.pi)
    return 0.0


# ---------------- legenda karaoke ----------------
def legenda_karaoke(frame, texto, frac_fala):
    palavras = texto.split()
    f = fonte(39)
    d = ImageDraw.Draw(frame, "RGBA")
    linhas, atual = [], []
    for p in palavras:
        teste = " ".join(atual + [p])
        if d.textlength(teste, font=f) > W - 110 and atual:
            linhas.append(atual); atual = [p]
        else:
            atual.append(p)
    if atual:
        linhas.append(atual)
    pesos = [len(p) + 1 for p in palavras]
    alvo, acc, ativa = frac_fala * sum(pesos), 0, len(palavras) - 1
    for i, peso in enumerate(pesos):
        if acc + peso >= alvo:
            ativa = i; break
        acc += peso
    alt_linha, th = 50, len(linhas) * 50
    d.rounded_rectangle([28, H - th - 64, W - 28, H - 30], 20, fill=(0, 0, 0, 175))
    idx = 0
    for li, linha in enumerate(linhas):
        larguras = [d.textlength(p + " ", font=f) for p in linha]
        x = (W - sum(larguras)) / 2
        for p, lp in zip(linha, larguras):
            cor = (255, 214, 64, 255) if idx == ativa else (255, 255, 255, 255)
            d.text((x, H - th - 48 + li * alt_linha), p, font=f, fill=cor)
            x += lp; idx += 1
    return frame

def legenda_faixa(frame, texto):
    """Legenda igual aos stories aprovados: faixa translucida largura total
    sobre o tronco (~62% da altura), texto branco sem karaoke."""
    f = fonte(40); d = ImageDraw.Draw(frame, "RGBA")
    linhas, atual = [], []
    for p in texto.split():
        teste = " ".join(atual + [p])
        if d.textlength(teste, font=f) > W - 90 and atual:
            linhas.append(" ".join(atual)); atual = [p]
        else: atual.append(p)
    if atual: linhas.append(" ".join(atual))
    th = len(linhas) * 52; y0 = int(H * 0.62)
    d.rectangle([0, y0, W, y0 + th + 36], fill=(0, 0, 0, 150))
    for li, linha in enumerate(linhas):
        tw = d.textlength(linha, font=f)
        d.text(((W - tw) / 2, y0 + 18 + li * 52), linha, font=f, fill=(255,255,255,255))
    return frame


def legenda_original(frame, texto):
    """Legenda como nos aprovados: texto branco pequeno no rodape, sombra,
    sem faixa. Quebra em ate 3 linhas centralizadas."""
    f = fonte(33); d = ImageDraw.Draw(frame, "RGBA")
    linhas, atual = [], []
    for palavra in texto.split():
        teste = " ".join(atual + [palavra])
        if d.textlength(teste, font=f) > W - 120 and atual:
            linhas.append(" ".join(atual)); atual = [palavra]
        else: atual.append(palavra)
    if atual: linhas.append(" ".join(atual))
    linhas = linhas[-3:]
    y = H - 42 - len(linhas) * 42
    for linha in linhas:
        tw = d.textlength(linha, font=f); x = (W - tw) / 2
        for dx, dy in ((2,2),(-2,2),(2,-2),(-2,-2),(0,3)):
            d.text((x+dx, y+dy), linha, font=f, fill=(0,0,0,220))
        d.text((x, y), linha, font=f, fill=(255,255,255,255)); y += 42
    return frame


def _prop_canvas():
    return Image.new("RGBA", (W*2, H*2), (0,0,0,0))


def desenhar_acao(frame, acao, t):
    """Props 2D da acao no primeiro plano (desenhados 2x, contorno escuro).
    Nao substitui pose real; da a leitura da acao que faltava (panela, bule
    despejando, frigideira c/ ovos, prato+caneca, halter, areia)."""
    if not acao: return frame
    chave = (acao, int(t * 3) % 6)
    cache = desenhar_acao.__dict__.setdefault("_cache", {})
    if chave in cache:
        frame.alpha_composite(cache[chave]); return frame
    c = _prop_canvas(); d = ImageDraw.Draw(c, "RGBA")
    def E(box, **kw): d.ellipse([v*2 for v in box], **kw)
    def R(box, **kw): d.rounded_rectangle([v*2 for v in box], radius=18, **kw)
    def L(pts, fill, width=5): d.line([(x*2,y*2) for x,y in pts], fill=fill, width=width*2, joint="curve")
    cont = (45,32,28,255)
    vapor = lambda x,y,ph: [L([(x+14*math.sin(t*3+ph+k), y-k*26),
        (x+18*math.sin(t*3+ph+k+1.2), y-k*26-24)], (255,255,255,110), 4)
        for k in range(3)]
    if acao == "esquentar":  # panela no fogao, vapor
        R([40,1010,330,1050], fill=(60,60,66,255), outline=cont, width=6)
        E([70,1022,300,1062], fill=(25,25,30,255))
        R([95,905,285,1025], fill=(150,155,162,255), outline=cont, width=6)
        E([95,880,285,930], fill=(185,190,198,255), outline=cont, width=6)
        L([(285,950),(345,930)], cont, 9); vapor(190,875,0)
    elif acao == "passar_cafe":  # bule vermelho despejando na garrafa
        incl = 8*math.sin(t*1.6)
        d.polygon([(x*2,y*2) for x,y in [(85,915+incl),(105,790+incl),
            (150,755+incl),(215,760+incl),(245,800+incl),(235,915+incl)]],
            fill=(178,38,34,255), outline=cont, width=6)
        E([120,735+incl,220,775+incl], fill=(150,30,28,255), outline=cont, width=5)
        E([155,718+incl,185,742+incl], fill=(40,32,30,255))
        d.arc([90,1420+incl*2,300,1660+incl*2], 90, 270, fill=cont, width=16)
        d.polygon([(x*2,y*2) for x,y in [(235,795+incl),(335,858+incl),
            (322,878+incl),(228,835+incl)]], fill=(165,34,30,255), outline=cont, width=5)
        L([(125,800+incl),(118,895+incl)], (225,110,100,170), 10)
        L([(330,860+incl),(330,985)], (120,72,40,200), 5)
        R([270,985,400,1140], fill=(35,35,40,255), outline=cont, width=6)
        L([(292,1005),(292,1120)], (110,115,125,180), 8)
        R([295,955,375,995], fill=(90,60,40,255), outline=cont, width=5)
        vapor(335,950,2)
    elif acao == "fritar":  # frigideira com dois ovos
        E([30,980,430,1130], fill=(38,38,44,255), outline=cont, width=6)
        E([55,995,405,1115], fill=(70,64,60,255))
        for cx,cy in [(165,1045),(285,1065)]:
            E([cx-72,cy-38,cx+72,cy+38], fill=(248,246,238,255))
            E([cx-27,cy-24,cx+27,cy+24], fill=(246,176,32,255), outline=(200,130,20,255), width=4)
        L([(420,1050),(560,1010)], cont, 16); vapor(220,975,4)
    elif acao == "comer":  # prato com ovos + caneca vermelha
        E([60,1020,430,1160], fill=(245,243,238,255), outline=cont, width=6)
        E([110,1045,380,1140], fill=(252,250,244,255))
        for cx,cy in [(195,1090),(300,1100)]:
            E([cx-58,cy-30,cx+58,cy+30], fill=(250,248,240,255))
            E([cx-22,cy-20,cx+22,cy+20], fill=(246,176,32,255))
        R([470,965,600,1115], fill=(192,40,36,255), outline=cont, width=6)
        d.arc([1180,1980,1330,2180], -70, 70, fill=cont, width=14)
        vapor(535,955,1)
    elif acao == "academia":  # halter no canto
        y = 1060 + int(10*math.sin(t*3.0))
        L([(90,y),(300,y)], (70,70,78,255), 14)
        for x in (70,105,260,295): R([x,y-62,x+34,y+62], fill=(30,30,36,255), outline=cont, width=5)
    elif acao == "praia_sentado":  # areia em primeiro plano (sentado)
        pts = [(0,H)] + [(x, 1120+int(16*math.sin(x/140.0))) for x in range(0,W+1,60)] + [(W,H)]
        d.polygon([(x*2,y*2) for x,y in pts], fill=(232,205,155,255))
        for k in range(40):
            x=(k*173)%W; y=1150+(k*61)%110
            E([x,y,x+7,y+4], fill=(205,175,125,160))
    prop = c.resize((W,H), Image.LANCZOS)
    cache[chave] = prop
    frame.alpha_composite(prop)
    return frame


# ---------------- render ----------------
def _fala_info(raw, sr):
    """Inicio/fim reais da fala + envelope de amplitude por frame."""
    janela = max(1, sr // 50)
    n = len(raw) // janela
    rms = np.sqrt((raw[:n * janela].reshape(n, janela) ** 2).mean(1)) if n else np.zeros(1)
    limiar = max(250.0, rms.max() * 0.10) if len(rms) else 250.0
    ativos = np.where(rms > limiar)[0]
    if len(ativos):
        inicio, fim = ativos[0] * janela / sr, (ativos[-1] + 1) * janela / sr
    else:
        inicio, fim = 0.0, len(raw) / sr
    return inicio, fim, rms, janela


def _ler_wav(wav):
    with wave.open(str(wav)) as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()),
                            dtype=np.int16).astype(float)
        sr = wf.getframerate()
    return raw, sr, len(raw) / sr


def _falar_neural_lote(segmentos, audios, saida):
    """Clone Miles XTTS em lote (modelo 1x, cache por hash). Sem fallback:
    erro aqui para o render, p/ nunca entregar outra voz rotulada neural."""
    lote = saida.with_suffix(".lote-voz.json")
    lote.write_text(json.dumps(
        [{"texto": seg["texto"], "saida": str(wav)}
         for seg, wav in zip(segmentos, audios)], ensure_ascii=False),
        encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).parent / "voz_miles_neural.py"),
         "--lote", str(lote)], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError("voz neural (XTTS) falhou, sem fallback p/ Piper: "
                           + (proc.stderr or proc.stdout)[-2000:])
    print(proc.stdout.strip())


def render(segmentos, saida, salvar_frames=True, voz="piper"):
    if voz not in ("piper", "neural"):
        raise ValueError(f"voz invalida: {voz!r} (use piper ou neural)")
    saida = Path(saida).resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)
    rigs = {}
    cache_bg, cache_pecas = {}, {}

    audios = [saida.with_suffix(f".seg{i}.wav") for i in range(len(segmentos))]
    if voz == "neural":
        _falar_neural_lote(segmentos, audios, saida)
        falas = [_ler_wav(wav) for wav in audios]
        if len({sr for _, sr, _ in falas}) > 1:
            raise RuntimeError("segmentos neurais com sample rates diferentes")
    else:
        falas = [falar(seg["texto"], wav)
                 for seg, wav in zip(segmentos, audios)]
    infos = [(raw, sr, max(dur + 0.35, float(seg.get("duracao_alvo", 0))),
              _fala_info(raw, sr), linha_visemas(seg["texto"]))
             for seg, (raw, sr, dur) in zip(segmentos, falas)]
    total = sum(d for _, _, d, _, _ in infos)
    # silencio de 0.35s entre segmentos (mesma pausa somada na duracao visual;
    # sem ele o -shortest cortava o fim do ultimo segmento)
    with wave.open(str(audios[0])) as wf:
        sr0, canais = wf.getframerate(), wf.getnchannels()
    lista = saida.with_suffix(".txt"); linhas = []
    for i, (a, (_, _, dur_visual, _, _), (_, _, dur_audio)) in enumerate(
            zip(audios, infos, falas)):
        pausa = max(0.05, dur_visual - dur_audio)
        silencio = saida.with_suffix(f".silencio{i}.wav")
        with wave.open(str(silencio), "wb") as wf:
            wf.setnchannels(canais); wf.setsampwidth(2); wf.setframerate(sr0)
            wf.writeframes(b"\x00\x00" * canais * int(sr0 * pausa))
        linhas.append(f"file '{a.name}'\nfile '{silencio.name}'\n")
    lista.write_text("".join(linhas))
    wav_final = saida.with_suffix(".wav")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-c:a", "pcm_s16le", str(wav_final)],
                   check=True, capture_output=True, cwd=saida.parent)

    def pecas(altura, roupa=None):
        chave = (altura, roupa)
        if chave not in cache_pecas:
            if roupa not in rigs: rigs[roupa] = montar_rig(roupa)
            rig = rigs[roupa]
            cache_pecas[chave] = {
                "base": Parte(rig["base"], (0.5, 0.5), altura),
                "cabeca": Parte(rig["cabeca"], PIVO_CABECA, altura),
                "esq": Parte(rig["esq"], PIVO_OMBRO["esq"], altura),
                "dir": Parte(rig["dir"], PIVO_OMBRO["dir"], altura),
                "manga_esq": Parte(rig["manga_esq"], PIVO_OMBRO["esq"], altura),
                "manga_dir": Parte(rig["manga_dir"], PIVO_OMBRO["dir"], altura),
                "pele": rig["pele"],
            }
        return cache_pecas[chave]

    def fundo(nome, t, dur, pan_dir, seg=None):
        seg = seg or {}
        zoom = float(seg.get("fundo_zoom", 1.22)); chave = (nome, zoom)
        if chave not in cache_bg:
            src = Image.open(CENARIOS_V3[nome]).convert("RGB")
            mx, my = int(src.width * 0.035), int(src.height * 0.035)
            src = src.crop((mx, my, src.width - mx, src.height - my))
            cache_bg[chave] = cover(src, int(W * zoom), int(H * zoom))
        grande = cache_bg[chave]
        prog = _suave(t / dur)
        mx, my = grande.width - W, grande.height - H
        fx = float(seg.get("fundo_x", 0.5 + pan_dir * 0.32 * (prog - 0.5) * 2))
        fy = float(seg.get("fundo_y", 0.42 + 0.10 * (prog - 0.5)))
        x = int(mx * min(1.0, max(0.0, fx))); y = int(my * min(1.0, max(0.0, fy)))
        return grande.crop((x, y, x + W, y + H)).convert("RGBA")

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(wav_final), "-c:v", "libx264",
         "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-shortest", str(saida)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tempos_piscar = piscadas(total)
    frames_dir = saida.with_suffix(".frames")
    if salvar_frames:
        frames_dir.mkdir(exist_ok=True)
    anterior, fade = None, int(FPS * 0.4)
    t_global = 0.0
    for si, seg in enumerate(segmentos):
        raw, sr, dur, (ini, fim, rms, janela), seq = infos[si]
        n = int(dur * FPS)
        pose = seg.get("pose", "medio")
        pan_dir = 1 if si % 2 == 0 else -1
        for i in range(n):
            t = i / FPS
            if pose in FOTOS:  # B-roll aprovado, Ken Burns + pan (parallax leve)
                if pose not in cache_bg:
                    cache_bg[pose] = cover(Image.open(FOTOS[pose]).convert("RGB"),
                                           int(W * 1.18), int(H * 1.18))
                grande = cache_bg[pose]
                prog = _suave(t / dur)
                mx, my = grande.width - W, grande.height - H
                x = int(mx * (0.5 + pan_dir * 0.30 * (prog - 0.5) * 2))
                y = int(my * (0.5 - 0.18 * (prog - 0.5)))
                fr = grande.crop((x, y, x + W, y + H)).convert("RGBA")
            else:
                fr = fundo(seg.get("cenario", "orla"), t, dur, pan_dir, seg)
                altura = int(H * {"inteiro": 0.90, "medio": 1.12,
                                  "close": 1.45, "selfie": 2.30}.get(pose, 1.12)
                             * float(seg.get("escala", 1.0)))
                pc = pecas(altura, seg.get("roupa"))
                ang_esq, ang_dir, incl_cab, balanco = gesto(
                    seg.get("gesto", "repouso"), t, dur)
                # respiracao + balanco + contra-parallax do personagem
                bob = int(5 * math.sin(t * 2.2))
                px = (W - pc["base"].larg) // 2 + int(10 * math.sin(t * 0.9)) \
                    + int(-pan_dir * 14 * (_suave(t / dur) - 0.5)) \
                    + int(float(seg.get("desloc_x", 0)) * W)
                py = (H - altura - 6 if pose == "inteiro" else 8 if pose == "medio"
                      else int(H * 0.055) if pose == "selfie" else -10) + bob \
                    + int(float(seg.get("desloc_y", 0)) * H)
                # sombra de contato
                if pc["base"].larg not in cache_bg:
                    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    ImageDraw.Draw(sombra).ellipse(
                        [W // 2 - pc["base"].larg // 3, H - 150,
                         W // 2 + pc["base"].larg // 3, H - 96], fill=(0, 0, 0, 90))
                    cache_bg[pc["base"].larg] = sombra.filter(
                        ImageFilter.GaussianBlur(18))
                fr.alpha_composite(cache_bg[pc["base"].larg])
                # tronco com leve inclinacao (balanco) em torno da cintura
                pc["base"].desenhar(fr, (px, py), balanco)
                pc["esq"].desenhar(fr, (px, py), -ang_esq)   # espelho do esquerdo
                pc["dir"].desenhar(fr, (px, py), ang_dir)
                pc["manga_esq"].desenhar(fr, (px, py), balanco)
                pc["manga_dir"].desenhar(fr, (px, py), balanco)
                # rosto: visema modulado pela amplitude real do audio
                idx_rms = min(len(rms) - 1, int(t * sr / janela)) if len(rms) else 0
                amp = float(rms[idx_rms] / 6500.0) if len(rms) else 0.0
                if ini <= t <= fim and fim > ini:
                    frac = (t - ini) / (fim - ini)
                    vis = params_visema(seq, frac)
                    intensidade = min(1.0, max(0.0, (amp - 0.05) * 2.6))
                    if vis[0] == 0:  # pausa dentro da fala
                        intensidade = 0.0
                else:
                    frac, vis, intensidade = (0.0 if t < ini else 1.0), np.zeros(4), 0.0
                piscar = nivel_piscar(t_global + t, tempos_piscar)
                enfase = 1.0 if seg.get("expressao") == "animado" else 0.0
                pc["cabeca"].desenhar(
                    fr, (px, py), incl_cab + balanco * 0.6,
                    antes=lambda tela, ox, oy: desenhar_rosto(
                        tela, ox, oy, pc["cabeca"], pc["pele"], vis,
                        intensidade, piscar, enfase * _suave(t / 0.5)))
                # camera: zoom suave de aproximacao/afastamento alternado
                zoom = 1.0 + 0.055 * (_suave(t / dur) if si % 2 == 0
                                      else 1 - _suave(t / dur))
                cw, ch = int(W / zoom), int(H / zoom)
                fr = fr.crop(((W - cw) // 2, int((H - ch) * 0.32),
                              (W - cw) // 2 + cw, int((H - ch) * 0.32) + ch)) \
                       .resize((W, H), Image.LANCZOS)
            fr = desenhar_acao(fr, seg.get("acao"), t)
            if anterior is not None and i < fade:
                fr = Image.blend(anterior, fr, (i + 1) / fade)
            visual = fr.copy()
            frac_leg = min(1.0, max(0.0, (t - ini) / max(0.1, fim - ini)))
            fr = (legenda_faixa(fr, seg["texto"]) if seg.get("legenda") == "faixa"
                  else legenda_original(fr, seg["texto"])
                  if seg.get("legenda") == "original"
                  else legenda_karaoke(fr, seg["texto"], frac_leg))
            if salvar_frames and i in (n // 3, (2 * n) // 3):
                fr.convert("RGB").save(frames_dir / f"seg{si}-{i}.jpg", quality=88)
            proc.stdin.write(fr.convert("RGB").tobytes())
            if i == n - 1:
                anterior = visual
        t_global += dur
    proc.stdin.close()
    proc.wait()
    print(json.dumps({"saida": str(saida), "duracao_s": round(total, 1),
                      "segmentos": len(segmentos), "voz": voz},
                     ensure_ascii=False))
    return saida


APRESENTACAO = [
    {"texto": "Fala, galera! Eu sou o Jhonatan, sou CLT e vivo na correria de "
              "Transcol, trabalho e trânsito.",
     "cenario": "orla", "pose": "medio", "gesto": "acenar", "expressao": "animado"},
    {"texto": "Tirei trinta dias de férias e vou ficar cem por cento focado nas "
              "redes sociais pra mudar minha vida.",
     "cenario": "orla", "pose": "inteiro", "gesto": "balanco"},
    {"texto": "Treino feito, café tomado, e o dia um já começou de verdade, bora!",
     "pose": "academia"},
    {"texto": "É aqui que eu treino, na orla de Camburi, sem desculpa e sem "
              "vida perfeita.",
     "cenario": "wellness_fachada", "pose": "medio", "gesto": "apontar"},
    {"texto": "Almoço de hoje foi estrogonofe, simples, do meu jeito.",
     "pose": "almoco"},
    {"texto": "Em casa é assim, kitnet simples, mas o sonho é grande, top demais.",
     "cenario": "cozinha", "pose": "medio", "gesto": "aberto",
     "expressao": "animado"},
    {"texto": "Meu sonho é, no fim das férias, conseguir pedir conta e não "
              "voltar pra CLT.",
     "cenario": "orla", "pose": "close", "gesto": "balanco"},
    {"texto": "Tô começando de baixo, mostrando meu dia a dia real, e quero "
              "crescer junto com vocês.",
     "pose": "cafe"},
    {"texto": "Me segue, se inscreve e bora viver esses trinta dias comigo. Lá ele!",
     "cenario": "orla", "pose": "medio", "gesto": "acenar", "expressao": "animado"},
]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--roteiro", help="JSON com segmentos (texto/cenario/pose/gesto)")
    ap.add_argument("--voz", choices=("piper", "neural"), default="piper",
                    help="piper=padrao atual (voz_miles/Piper); "
                         "neural=clone Miles XTTS em lote com cache")
    a = ap.parse_args()
    segs = json.loads(Path(a.roteiro).read_text()) if a.roteiro else APRESENTACAO
    render(segs, a.saida, voz=a.voz)
