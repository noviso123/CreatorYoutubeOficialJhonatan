#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Personagens chibi 2D do motor de animação (FASE 1 — réplica do formato).

Desenho 100% vetorial por código (PIL), sem foto, sem asset externo e sem
cópia dos personagens dos vídeos de referência: herói chibi de cabeça grande
(~32% da altura do corpo), olhos grandes com brilho, traço preto grosso,
cores chapadas, 1 cor assinatura por personagem (docs/animacao-2d-referencias.md
§6.1–§6.2).

Dois caminhos de desenho convivem aqui:

* v1 — os 4 personagens dos outros canais (detetive, jhona, glitch, lia).
  NÃO mexer: o desenho deles é o que já foi validado.
* v2 — o trio do drama (luna, rafael, dona_celia). Cada um é uma pessoa
  diferente de verdade: rosto próprio (formato, olhos, nariz, boca,
  sobrancelhas), cabelo próprio (corte, cor, volume), corpo próprio
  (altura, largura, postura) e roupa própria (modelo que veste o corpo,
  com dobra, volume e sombreamento cel). Silhueta reconhecível sem cor.

Rig v2 por partes com pivôs: pescoço, ombro/cotovelo, quadril/joelho.
A boca NUNCA é deformada por warp: ela é uma parte desenhada que troca de
forma (sorriso / "o" pequeno / "o" grande / reta / choro / dentes) guiada
pelo envelope da fala. Olhos, sobrancelha e boca compõem as expressões.

MÃOS (v2): mão desenhada com dedos, em 3 estados — "aberta", "fechada" e
"segurando" (dedos envolvendo alça/cabo). compor() expõe a posição da palma
em ``chibi.ultimas_ancoras`` (``{"mao_f": (x, y, ang), ...}``, coordenadas da
imagem devolvida) para o render prender o objeto na mão; ``camada_mao()``
devolve a camada dos dedos para colar POR CIMA do objeto segurado.
``pose_para(objeto)`` devolve os kwargs de compor() para segurar balde,
caneta, documento, celular ou cadeira.

Squash-and-stretch: compor(squash_x=, squash_y=) escala o corpo ao redor
dos pés (âncora preservada). Inclinação de cabeça sem limite artificial.

Determinístico: nada de random sem seed; o piscar usa seed por personagem.
"""
from __future__ import annotations

import hashlib
import math
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Elenco — 1 personagem próprio por canal + elenco de 3 do drama (§6.1).
# ---------------------------------------------------------------------------
ELENCO_VISUAL: dict[str, dict] = {
    # --- drama-shorts-play (Mininovelas) — rig v2: cada um é único ---
    "luna": {
        "canal": "drama-shorts-play", "nome": "Luna", "rig_v2": True,
        "pele": "#F2C9A0", "cabelo": "#5A3A22", "cabelo_estilo": "longo",
        "roupa": "#3A6EA5", "roupa_tipo": "uniforme", "calca": "#2C4A6B",
        "acessorio": "avental", "cor_assinatura": "#3A6EA5",
        "variantes": {"presidencia": {"roupa": "#1F2A44", "roupa_tipo": "terno", "acessorio": "colar"}},
    },
    "rafael": {
        "canal": "drama-shorts-play", "nome": "Rafael", "rig_v2": True,
        "pele": "#E8B88A", "cabelo": "#1F1A16", "cabelo_estilo": "curto",
        "roupa": "#7A1F2B", "roupa_tipo": "terno", "calca": "#3A3A3A",
        "acessorio": "gravata", "cor_assinatura": "#7A1F2B",
    },
    "dona_celia": {
        "canal": "drama-shorts-play", "nome": "Dona Célia", "rig_v2": True,
        "pele": "#EFC39A", "cabelo": "#9A9A9A", "cabelo_estilo": "coque",
        "roupa": "#2E7D4F", "roupa_tipo": "tailleur", "calca": "#2E7D4F",
        "acessorio": "colar", "cor_assinatura": "#2E7D4F",
    },
    # --- jhonatansatiro1 (Mistérios) — rig v1, NÃO alterar ---
    "detetive": {
        "canal": "jhonatansatiro1", "nome": "Detetive Satiro",
        "pele": "#E8B88A", "cabelo": "#4A2F1A", "cabelo_estilo": "fedora",
        "roupa": "#C9A86A", "roupa_tipo": "sobretudo", "calca": "#3A3A3A",
        "acessorio": "lupa", "cor_assinatura": "#E8A33D",
    },
    # --- jhonatan-diaadia (Vlog) — rig v1, NÃO alterar ---
    "jhona": {
        "canal": "jhonatan-diaadia", "nome": "Jhona",
        "pele": "#F2C9A0", "cabelo": "#4A2F1A", "cabelo_estilo": "preso",
        "roupa": "#FF7A6B", "roupa_tipo": "moletom", "calca": "#5A7A9A",
        "acessorio": "xicara", "cor_assinatura": "#FF7A6B",
    },
    # --- spot-the-glitch (Glitches, en-US) — rig v1, NÃO alterar ---
    "glitch": {
        "canal": "spot-the-glitch", "nome": "Glitch",
        "pele": "#EFC9A0", "cabelo": "#14141A", "cabelo_estilo": "espetado",
        "roupa": "#5A5A5A", "roupa_tipo": "moletom", "calca": "#2A2A2A",
        "acessorio": "listra", "cor_assinatura": "#A6FF00",
    },
    # --- constelacao-sistemica-terapia (Constelação) — rig v1, NÃO alterar ---
    "lia": {
        "canal": "constelacao-sistemica-terapia", "nome": "Terapeuta Lia",
        "pele": "#F2C9A0", "cabelo": "#4A2F1A", "cabelo_estilo": "longo",
        "roupa": "#9B7EDE", "roupa_tipo": "vestido", "calca": "#9B7EDE",
        "acessorio": "colar", "cor_assinatura": "#9B7EDE",
    },
}

# Papel do plano -> personagem visual (drama usa protagonista/antagonista;
# os demais canais usam o protagonista do canal).
PAPEL_PARA_PERSONAGEM: dict[str, dict[str, str]] = {
    "drama-shorts-play": {"protagonista": "luna", "antagonista": "rafael", "defensora": "dona_celia"},
    "jhonatansatiro1": {"protagonista": "detetive", "coadjuvante": "detetive"},
    "jhonatan-diaadia": {"protagonista": "jhona"},
    "spot-the-glitch": {"protagonista": "glitch", "fenomeno": "glitch"},
    "constelacao-sistemica-terapia": {"protagonista": "lia", "coadjuvante": "lia"},
}

TRAÇO = (30, 20, 16, 255)  # traço preto grosso do estilo chibi
BRANCO = (255, 255, 255, 255)


def _seed_personagem(personagem_id: str) -> float:
    """Seed determinística por personagem (0..1) — piscar, micro-variações."""
    h = hashlib.md5(personagem_id.encode("utf-8")).hexdigest()
    return (int(h[:8], 16) % 1000) / 1000.0


def _hx(cor: str) -> tuple[int, int, int, int]:
    c = cor.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), 255)


def _escurecer(cor: tuple[int, int, int, int], f: float) -> tuple[int, int, int, int]:
    return (max(0, int(cor[0] * f)), max(0, int(cor[1] * f)), max(0, int(cor[2] * f)), 255)


def _clarear(cor: tuple[int, int, int, int], f: float) -> tuple[int, int, int, int]:
    """Clareia em direção ao branco: f=1.0 mantém, f=1.3 clareia 30%."""
    t = max(0.0, min(1.0, f - 1.0))
    return (min(255, int(cor[0] + (255 - cor[0]) * t)),
            min(255, int(cor[1] + (255 - cor[1]) * t)),
            min(255, int(cor[2] + (255 - cor[2]) * t)), 255)


# ---------------------------------------------------------------------------
# Partes da face v1 (pré-renderizadas 1x por variante) — NÃO alterar.
# ---------------------------------------------------------------------------
def _olhos(variante: str) -> Image.Image:
    """Faixa com os 2 olhos (220x70). Variantes: aberto, fechado, arco,
    caido, arregalado."""
    img = Image.new("RGBA", (220, 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for cx in (55, 165):
        if variante == "fechado":
            d.arc([cx - 26, 22, cx + 26, 58], 10, 170, fill=TRAÇO, width=7)
        elif variante == "arco":  # feliz: ^ ^
            d.arc([cx - 26, 18, cx + 26, 62], 180, 360, fill=TRAÇO, width=7)
        elif variante == "caido":  # triste: pálpebra 50%
            d.ellipse([cx - 26, 12, cx + 26, 60], fill=(255, 255, 255, 255), outline=TRAÇO, width=5)
            d.ellipse([cx - 18, 22, cx + 18, 48], fill=(40, 30, 20, 255))
            d.rectangle([cx - 26, 12, cx + 26, 30], fill=_hx("#F2C9A0"))
            d.arc([cx - 26, 12, cx + 26, 60], 180, 360, fill=TRAÇO, width=5)
        else:
            ry = 30 if variante == "arregalado" else 24
            rx = 26 if variante == "arregalado" else 24
            d.ellipse([cx - rx, 35 - ry, cx + rx, 35 + ry], fill=(255, 255, 255, 255), outline=TRAÇO, width=5)
            d.ellipse([cx - 13, 35 - 14, cx + 13, 35 + 14], fill=(40, 30, 20, 255))
            d.ellipse([cx - 5, 35 - 18, cx + 7, 35 - 6], fill=BRANCO)
    return img


def _sobrancelhas(variante: str) -> Image.Image:
    """Faixa com as 2 sobrancelhas (220x36). Variantes: reta, levantada, franzida."""
    img = Image.new("RGBA", (220, 36), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for cx, esp in ((55, 1), (165, -1)):
        if variante == "levantada":
            d.line([(cx - 26, 26), (cx + 26, 10)], fill=TRAÇO, width=7)
        elif variante == "franzida":
            d.line([(cx - 26 * esp, 8), (cx + 26 * esp, 26)], fill=TRAÇO, width=7)
        else:
            d.line([(cx - 26, 18), (cx + 26, 18)], fill=TRAÇO, width=7)
    return img


def _boca(variante: str) -> Image.Image:
    """Boca (120x80). Variantes: sorriso, o_peq, o_grande, reta, choro, neutra."""
    img = Image.new("RGBA", (120, 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if variante == "sorriso":
        d.arc([15, 8, 105, 72], 0, 180, fill=TRAÇO, width=7)
        d.line([(15, 38), (105, 38)], fill=TRAÇO, width=5)
    elif variante == "o_peq":
        d.ellipse([42, 18, 78, 58], fill=(90, 20, 20, 255), outline=TRAÇO, width=5)
    elif variante == "o_grande":
        d.ellipse([30, 8, 90, 70], fill=(90, 20, 20, 255), outline=TRAÇO, width=6)
    elif variante == "choro":
        d.arc([15, 22, 105, 78], 180, 360, fill=TRAÇO, width=7)
    elif variante == "reta":
        d.line([(30, 40), (90, 40)], fill=TRAÇO, width=7)
    else:  # neutra: sorriso pequeno
        d.arc([30, 14, 90, 62], 0, 180, fill=TRAÇO, width=6)
    return img


# Expressão -> (olhos, boca, sobrancelha) — §6.5 do desenho (v1).
EXPRESSOES: dict[str, tuple[str, str, str]] = {
    "neutro": ("aberto", "neutra", "reta"),
    "feliz": ("arco", "sorriso", "levantada"),
    "alegria": ("arco", "sorriso", "levantada"),
    "surpreso": ("arregalado", "o_peq", "levantada"),
    "surpresa": ("arregalado", "o_peq", "levantada"),
    "triste": ("caido", "choro", "levantada"),
    "choro": ("caido", "choro", "levantada"),
    "bravo": ("aberto", "reta", "franzida"),
    "raiva": ("aberto", "reta", "franzida"),
    "medo": ("arregalado", "o_grande", "levantada"),
    "triunfo": ("arco", "sorriso", "levantada"),
    "calmo": ("arco", "neutra", "reta"),
    "duvida": ("aberto", "neutra", "levantada"),
    "vergonha": ("caido", "neutra", "levantada"),
}

# Boca por estado de fala (envelope RMS): 0 fechada, 1 meio, 2 aberta.
BOCA_FALA = ("neutra", "o_peq", "o_grande")

# ---------------------------------------------------------------------------
# Utilidades de desenho v2
# ---------------------------------------------------------------------------
def _elipse_rot(d: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float,
                ang_graus: float, fill=None, outline=None, width: int = 1) -> None:
    """Elipse rotacionada (ângulo em graus, sentido horário na tela)."""
    a = math.radians(ang_graus)
    pts = []
    for i in range(28):
        t = 2.0 * math.pi * i / 28.0
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(a) - y * math.sin(a),
                    cy + x * math.sin(a) + y * math.cos(a)))
    if fill is not None:
        d.polygon(pts, fill=fill)
    if outline is not None:
        d.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


def _linha_redonda(d: ImageDraw.ImageDraw, p0, p1, fill, width: int) -> None:
    """Linha com pontas redondas (círculos nas extremidades)."""
    d.line([p0, p1], fill=fill, width=width)
    r = width / 2.0
    for p in (p0, p1):
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)


def _sombra(img: Image.Image, poligono, cor=(20, 10, 10), alfa: int = 70) -> None:
    """Sombreamento cel: polígono translúcido sobre a imagem."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon(poligono, fill=cor + (alfa,))
    img.paste(Image.alpha_composite(img, ov), (0, 0))


def _luz(img: Image.Image, poligono, alfa: int = 60) -> None:
    """Luz cel: polígono branco translúcido sobre a imagem."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon(poligono, fill=(255, 255, 255, alfa))
    img.paste(Image.alpha_composite(img, ov), (0, 0))


# ---------------------------------------------------------------------------
# Rosto v2 — cada personagem tem o DESENHO do traço diferente, não só a cor.
# ---------------------------------------------------------------------------
# Olho por estilo: (rx, ry, raio da íris, cor da íris, cílios?, rugas?)
OLHOS_ESTILO: dict[str, dict] = {
    # Luna: olhos redondos e grandes, cílios longos, íris castanha.
    "luna": {"rx": 40, "ry": 46, "iris": 20, "cor_iris": (74, 47, 26, 255),
             "cilios": True, "rugas": False, "linha": 6},
    # Rafael: olhos estreitos e duros, pálpebra grossa, íris quase preta.
    "rafael": {"rx": 37, "ry": 25, "iris": 14, "cor_iris": (28, 20, 16, 255),
               "cilios": False, "rugas": False, "linha": 8},
    # Dona Célia: olhos menores e redondos, pés-de-galinha, íris avelã.
    "dona_celia": {"rx": 31, "ry": 33, "iris": 15, "cor_iris": (96, 70, 46, 255),
                   "cilios": False, "rugas": True, "linha": 5},
}

# Boca por estilo: escala do desenho (Luna tem boca mais cheia).
BOCA_ESCALA = {"luna": 1.18, "rafael": 0.95, "dona_celia": 0.88}


def _olhos2(estilo: str, variante: str) -> Image.Image:
    """Olhos v2 (320x130, centros em x=80 e x=240, y=65).

    Variantes: aberto, fechado, arco, caido, arregalado, bravo."""
    p = OLHOS_ESTILO[estilo]
    img = Image.new("RGBA", (320, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    esc = 1.18 if variante == "arregalado" else 1.0
    rx, ry = p["rx"] * esc, p["ry"] * esc
    for cx in (80, 240):
        if variante == "fechado":
            d.arc([cx - p["rx"], 55, cx + p["rx"], 95], 10, 170, fill=TRAÇO, width=p["linha"])
            if p["cilios"]:
                for dx in (-18, 0, 18):
                    d.line([(cx + dx, 88), (cx + dx * 1.3, 100)], fill=TRAÇO, width=4)
            continue
        if variante == "arco":  # feliz: ^ ^
            d.arc([cx - p["rx"], 30, cx + p["rx"], 105], 180, 360, fill=TRAÇO, width=p["linha"] + 1)
            if p["cilios"]:
                for dx in (-20, 0, 20):
                    d.line([(cx + dx, 62), (cx + dx * 1.2, 50)], fill=TRAÇO, width=4)
            continue
        # branco do olho
        d.ellipse([cx - rx, 65 - ry, cx + rx, 65 + ry], fill=BRANCO, outline=TRAÇO, width=p["linha"])
        # íris + pupila + brilhos (menor quando arregalado = susto)
        ri = p["iris"] * (0.8 if variante == "arregalado" else 1.0)
        d.ellipse([cx - ri, 65 - ri, cx + ri, 65 + ri], fill=p["cor_iris"])
        d.ellipse([cx - ri * 0.55, 65 - ri * 0.55, cx + ri * 0.55, 65 + ri * 0.55],
                  fill=(15, 10, 8, 255))
        d.ellipse([cx - ri * 0.55, 65 - ri - 2, cx - ri * 0.05, 65 - ri * 0.45], fill=BRANCO)
        d.ellipse([cx + ri * 0.35, 65 + ri * 0.35, cx + ri * 0.6, 65 + ri * 0.6], fill=BRANCO)
        if variante == "caido":  # pálpebra cobre metade de cima
            d.pieslice([cx - rx, 65 - ry, cx + rx, 65 + ry], 180, 360,
                       fill=_hx("#EFC39A") if estilo != "luna" else _hx("#F2C9A0"))
            d.arc([cx - rx, 65 - ry, cx + rx, 65 + ry], 180, 360, fill=TRAÇO, width=p["linha"])
            d.line([(cx - rx, 65), (cx + rx, 65)], fill=TRAÇO, width=4)
        elif variante == "bravo":  # pálpebra inclinada cobre o topo
            d.polygon([(cx - rx - 4, 65 - ry), (cx + rx + 4, 65 - ry - 6),
                       (cx + rx + 4, 65 - ry + 16), (cx - rx - 4, 65 - ry + 26)],
                      fill=_hx("#EFC39A") if estilo != "luna" else _hx("#F2C9A0"))
            d.line([(cx - rx, 65 - ry + 24), (cx + rx, 65 - ry + 12)], fill=TRAÇO, width=p["linha"])
        # pálpebra superior grossa (o traço do olhar)
        d.arc([cx - rx, 65 - ry, cx + rx, 65 + ry], 200, 340, fill=TRAÇO, width=p["linha"])
        if p["cilios"] and variante not in ("caido", "bravo"):
            for dx, dy in ((-rx + 4, -18), (-rx + 16, -26), (rx - 4, -18)):
                d.line([(cx + dx, 65 + dy), (cx + dx * 1.25, 65 + dy - 12)], fill=TRAÇO, width=4)
        if p["rugas"]:
            d.arc([cx - rx - 14, 45, cx - rx + 14, 85], 300, 60, fill=TRAÇO, width=3)
            d.arc([cx + rx - 14, 45, cx + rx + 14, 85], 120, 240, fill=TRAÇO, width=3)
    return img


def _sobr2(estilo: str, variante: str) -> Image.Image:
    """Sobrancelhas v2 (320x60, centros em x=80 e x=240, y=30).

    Luna: fina e arqueada. Rafael: grossa e reta, quase junta. Célia: fina,
    curta e grisalha. Variantes: normal, levantada, franzida."""
    img = Image.new("RGBA", (320, 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if estilo == "luna":
        larg, comp, cor, esp = 6, 34, TRAÇO, 1
    elif estilo == "rafael":
        larg, comp, cor, esp = 11, 38, (35, 25, 20, 255), 1
    else:
        larg, comp, cor, esp = 5, 28, (110, 110, 110, 255), 1
    for cx, lado in ((80, 1), (240, -1)):
        if variante == "franzida":
            # V para dentro: ponta interna desce
            d.line([(cx - comp * lado, 12), (cx + comp * lado, 34)], fill=cor, width=larg)
        elif variante == "levantada":
            d.arc([cx - comp, 2, cx + comp, 44], 200, 340, fill=cor, width=larg)
        else:
            if estilo == "luna":
                d.arc([cx - comp, 8, cx + comp, 46], 195, 345, fill=cor, width=larg)
            elif estilo == "rafael":
                d.line([(cx - comp, 26), (cx + comp, 20)], fill=cor, width=larg)
            else:
                d.line([(cx - comp, 24), (cx + comp, 18)], fill=cor, width=larg)
    return img


def _boca2(estilo: str, variante: str) -> Image.Image:
    """Boca v2 (180x120, centro em 90,55). GRANDE e legível: na tela o
    personagem tem ~400 px de altura e a boca precisa ler de longe.

    Variantes: neutra, sorriso, sorriso_aberto, o_peq, o_grande, reta,
    choro, dentes."""
    s = BOCA_ESCALA[estilo]
    img = Image.new("RGBA", (180, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = 90, 55
    larg = int(52 * s)
    if variante == "sorriso":
        d.arc([cx - larg, cy - 30, cx + larg, cy + 42], 0, 180, fill=TRAÇO, width=8)
        d.line([(cx - larg, cy + 6), (cx + larg, cy + 6)], fill=TRAÇO, width=5)
        if estilo == "luna":  # lábio inferior
            d.arc([cx - larg + 12, cy + 12, cx + larg - 12, cy + 44], 0, 180,
                  fill=(200, 110, 110, 255), width=5)
    elif variante == "sorriso_aberto":  # sorriso com dentes e língua
        d.pieslice([cx - larg, cy - 34, cx + larg, cy + 52], 0, 180,
                   fill=(120, 25, 25, 255), outline=TRAÇO, width=6)
        d.pieslice([cx - larg + 4, cy - 30, cx + larg - 4, cy + 6], 0, 180,
                   fill=BRANCO, outline=TRAÇO, width=4)
        d.ellipse([cx - larg // 2, cy + 14, cx + larg // 2, cy + 46],
                  fill=(230, 110, 110, 255))
    elif variante == "o_peq":
        d.ellipse([cx - 20 * s, cy - 26 * s, cx + 20 * s, cy + 26 * s],
                  fill=(110, 22, 22, 255), outline=TRAÇO, width=6)
        d.ellipse([cx - 12 * s, cy + 6, cx + 12 * s, cy + 24 * s],
                  fill=(230, 110, 110, 255))
    elif variante == "o_grande":
        d.ellipse([cx - 34 * s, cy - 40 * s, cx + 34 * s, cy + 40 * s],
                  fill=(110, 22, 22, 255), outline=TRAÇO, width=7)
        d.ellipse([cx - 20 * s, cy + 8, cx + 20 * s, cy + 36 * s],
                  fill=(230, 110, 110, 255))
    elif variante == "reta":
        d.line([(cx - larg + 8, cy), (cx + larg - 8, cy)], fill=TRAÇO, width=8)
    elif variante == "choro":
        d.arc([cx - larg, cy - 6, cx + larg, cy + 62], 180, 360, fill=TRAÇO, width=8)
    elif variante == "dentes":  # careta de raiva: dentes cerrados
        d.rounded_rectangle([cx - larg, cy - 22, cx + larg, cy + 22], radius=10,
                            fill=BRANCO, outline=TRAÇO, width=6)
        for x in (cx - larg // 2, cx, cx + larg // 2):
            d.line([(x, cy - 22), (x, cy + 22)], fill=TRAÇO, width=4)
    else:  # neutra: sorrisinho pequeno
        d.arc([cx - larg + 14, cy - 22, cx + larg - 14, cy + 38], 0, 180, fill=TRAÇO, width=7)
    return img


def _nariz2(d: ImageDraw.ImageDraw, estilo: str, cx: float = 200.0, cy: float = 250.0) -> None:
    """Nariz desenhado direto na cabeça — diferente por personagem."""
    if estilo == "luna":  # narizinho em curva
        d.arc([cx - 8, cy - 6, cx + 10, cy + 14], 300, 60, fill=TRAÇO, width=5)
    elif estilo == "rafael":  # nariz grande e reto
        d.line([(cx + 4, cy - 18), (cx + 2, cy + 12)], fill=TRAÇO, width=6)
        d.arc([cx - 10, cy + 2, cx + 14, cy + 22], 0, 180, fill=TRAÇO, width=6)
    else:  # dona_celia: nariz redondo
        d.ellipse([cx - 9, cy - 4, cx + 9, cy + 12], outline=TRAÇO, width=5)


# Expressão v2 -> (olhos, boca, sobrancelha). Os nomes são os mesmos do v1,
# mas o desenho de cada traço é o do estilo do personagem.
EXPRESSOES_V2: dict[str, tuple[str, str, str]] = {
    "neutro": ("aberto", "neutra", "normal"),
    "feliz": ("arco", "sorriso_aberto", "levantada"),
    "alegria": ("arco", "sorriso_aberto", "levantada"),
    "surpreso": ("arregalado", "o_peq", "levantada"),
    "surpresa": ("arregalado", "o_peq", "levantada"),
    "triste": ("caido", "choro", "levantada"),
    "choro": ("fechado", "choro", "levantada"),
    "bravo": ("bravo", "dentes", "franzida"),
    "raiva": ("bravo", "dentes", "franzida"),
    "medo": ("arregalado", "o_grande", "levantada"),
    "triunfo": ("arco", "sorriso_aberto", "levantada"),
    "calmo": ("arco", "neutra", "normal"),
    "duvida": ("aberto", "neutra", "levantada"),
    "vergonha": ("caido", "neutra", "levantada"),
}

# Boca por estado de fala v2 (envelope RMS): 0 fechada, 1 meio, 2 aberta.
# Bem distintos entre si: fechada = sorriso pequeno, meio = "o" pequeno,
# aberta = "o" grande com língua.
BOCA_FALA_V2 = ("neutra", "o_peq", "o_grande")

# ---------------------------------------------------------------------------
# Layout v2 — corpo próprio por personagem (números medidos no canvas).
# Luna é a mais baixa e esguia; Rafael é o mais alto e largo; Dona Célia
# fica no meio, mais arredondada. O desenho inteiro nasce destes números.
# ---------------------------------------------------------------------------
LAYOUT_V2: dict[str, dict] = {
    "luna": {
        "larg": 1200, "alt": 940, "cabeca_xy": (425, 0), "cabeca_tam": 350, "cabeca_dy": 20,
        "torso_xy": (460, 320), "torso_tam": (280, 380),
        "ombro_f": (748, 368), "ombro_t": (452, 368),
        "quadril_f": (645, 688), "quadril_t": (555, 688),
        "braco_sup": 145, "braco_ant": 135,
        "perna_coxa": 132, "perna_canela": 118,
        "antebraco": "manga", "perna_cor": "calca", "sapato": "sapatilha",
    },
    "rafael": {
        "larg": 1200, "alt": 1060, "cabeca_xy": (410, 0), "cabeca_tam": 380, "cabeca_dy": 40,
        "torso_xy": (440, 360), "torso_tam": (320, 420),
        "ombro_f": (764, 415), "ombro_t": (436, 415),
        "quadril_f": (658, 742), "quadril_t": (542, 742),
        "braco_sup": 155, "braco_ant": 145,
        "perna_coxa": 152, "perna_canela": 158,
        "antebraco": "manga", "perna_cor": "calca", "sapato": "bico",
        "relogio": True,
    },
    "dona_celia": {
        "larg": 1200, "alt": 990, "cabeca_xy": (420, 0), "cabeca_tam": 360, "cabeca_dy": 40,
        "torso_xy": (445, 340), "torso_tam": (310, 400),
        "ombro_f": (758, 388), "ombro_t": (442, 388),
        "quadril_f": (648, 702), "quadril_t": (552, 702),
        "braco_sup": 145, "braco_ant": 130,
        "perna_coxa": 140, "perna_canela": 140,
        "antebraco": "pele", "perna_cor": "pele", "sapato": "salto",
        "pulseira": True, "saia": True,
    },
}


# ---------------------------------------------------------------------------
# Cabeça v2 — rosto, cabelo, nariz, blush e pescoço por personagem.
# Canvas 400x400; rosto centrado em (200, 195); pescoço em y ~345.
# ---------------------------------------------------------------------------
def _cabeca_base_v2(estilo: str, pele, cabelo, variante_roupa: str = "") -> Image.Image:
    img = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if estilo == "luna":
        _cabelo_luna(d, cabelo, variante_roupa)
    elif estilo == "rafael":
        _cabelo_rafael(d, cabelo)
    else:
        _cabelo_celia(d, cabelo)
    # --- orelhas ---
    for x0 in (36, 326):
        d.ellipse([x0, 178, x0 + 26, 226], fill=pele, outline=TRAÇO, width=5)
    # --- rosto (formato próprio) ---
    if estilo == "luna":
        d.ellipse([50, 35, 350, 355], fill=pele, outline=TRAÇO, width=6)
        # queixo levemente mais estreito: sombra suave embaixo
        _sombra(img, [(120, 330), (280, 330), (260, 352), (140, 352)], alfa=28)
    elif estilo == "rafael":
        d.rounded_rectangle([42, 40, 358, 352], radius=95, fill=pele, outline=TRAÇO, width=6)
        # maxilar marcado: sombra nos cantos da mandíbula
        _sombra(img, [(60, 250), (110, 250), (95, 345), (55, 345)], alfa=40)
        _sombra(img, [(290, 250), (340, 250), (345, 345), (305, 345)], alfa=40)
    else:
        d.ellipse([40, 40, 360, 350], fill=pele, outline=TRAÇO, width=6)
        # papada leve: arco sob o queixo
        d.arc([105, 300, 295, 372], 0, 180, fill=_escurecer(pele, 0.82), width=5)
    d = ImageDraw.Draw(img)
    # --- franja / cabelo da frente ---
    if estilo == "luna":
        _franja_luna(d, cabelo)
    elif estilo == "rafael":
        _franja_rafael(d, cabelo)
    else:
        _franja_celia(d, cabelo)
    # --- nariz, blush, marcas do rosto ---
    _nariz2(d, estilo, 200.0, 232.0)
    if estilo == "luna":
        d.ellipse([60, 264, 102, 286], fill=(255, 110, 110, 80))
        d.ellipse([298, 264, 340, 286], fill=(255, 110, 110, 80))
    elif estilo == "rafael":
        d.ellipse([66, 268, 100, 288], fill=(255, 120, 120, 60))
        d.ellipse([300, 268, 334, 288], fill=(255, 120, 120, 60))
    else:
        d.ellipse([62, 258, 106, 284], fill=(255, 120, 120, 100))
        d.ellipse([294, 258, 338, 284], fill=(255, 120, 120, 100))
        # linhas de expressão: testa e cantos da boca
        d.arc([150, 108, 250, 150], 180, 360, fill=_escurecer(pele, 0.8), width=3)
        d.arc([150, 122, 250, 164], 180, 360, fill=_escurecer(pele, 0.8), width=3)
        # brincos de pérola
        d.ellipse([42, 228, 58, 244], fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)
        d.ellipse([342, 228, 358, 244], fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)
    # --- pescoço + sombra do queixo ---
    d.rectangle([176, 330, 224, 400], fill=pele)
    d.line([(176, 330), (176, 400)], fill=TRAÇO, width=5)
    d.line([(224, 330), (224, 400)], fill=TRAÇO, width=5)
    _sombra(img, [(176, 330), (224, 330), (224, 352), (176, 352)], alfa=55)
    return img


def _cabelo_luna(d: ImageDraw.ImageDraw, cabelo, variante_roupa: str = "") -> None:
    """Cabelo longo castanho, com volume, ondas e mechas — cai até os
    ombros, emoldura o rosto. Na presidência, preso com grampo dourado."""
    claro = _clarear(cabelo, 1.25)
    escuro = _escurecer(cabelo, 0.7)
    # massa de trás (larga, até os ombros, borda ondulada)
    d.rounded_rectangle([8, 30, 392, 395], radius=130, fill=cabelo)
    for cx, cy, r in ((45, 380, 42), (120, 392, 46), (200, 395, 46), (280, 392, 46), (355, 380, 42)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=cabelo)
    # mechas claras e escuras na massa
    for x0, y0, x1, y1 in ((60, 90, 48, 330), (120, 70, 108, 360), (330, 80, 344, 340),
                           (290, 70, 300, 350)):
        d.line([(x0, y0), (x1, y1)], fill=claro, width=7)
    d.line([(180, 60), (168, 380)], fill=escuro, width=6)
    d.line([(230, 60), (242, 380)], fill=escuro, width=6)
    if variante_roupa == "presidencia":
        # grampo dourado prendendo a lateral
        d.ellipse([318, 130, 338, 150], fill=_hx("#D8A93B"), outline=TRAÇO, width=3)


def _franja_luna(d: ImageDraw.ImageDraw, cabelo) -> None:
    """Franja com 3 mechas curvas + mechas laterais que emolduram o rosto."""
    claro = _clarear(cabelo, 1.25)
    d.pieslice([30, 18, 370, 260], 180, 360, fill=cabelo)
    # mechas da franja (pontas curvas)
    for x0, y0, x1, y1 in ((90, 120, 120, 185), (170, 105, 200, 190), (250, 105, 280, 185),
                           (310, 120, 330, 170)):
        d.polygon([(x0, y0), (x1, y1), (x1 + 26, y1 - 8), (x0 + 26, y0)], fill=cabelo)
    # mechas laterais longas (na frente das orelhas)
    d.polygon([(38, 150), (72, 150), (58, 335), (30, 335)], fill=cabelo)
    d.polygon([(362, 150), (328, 150), (342, 335), (370, 335)], fill=cabelo)
    d.line([(52, 170), (46, 320)], fill=claro, width=5)
    d.line([(348, 170), (354, 320)], fill=claro, width=5)
    d.line([(200, 40), (200, 95)], fill=claro, width=5)


def _cabelo_rafael(d: ImageDraw.ImageDraw, cabelo) -> None:
    """Cabelo curto preto, penteado para o lado com gel, repartido —
    volume só no topo, nuca curta."""
    claro = _clarear(cabelo, 1.6)
    d.pieslice([30, 20, 370, 250], 180, 360, fill=cabelo)
    d.rounded_rectangle([30, 110, 370, 190], radius=18, fill=cabelo)
    # costeletas curtas
    d.rectangle([42, 170, 58, 235], fill=cabelo)
    d.rectangle([342, 170, 358, 235], fill=cabelo)


def _franja_rafael(d: ImageDraw.ImageDraw, cabelo) -> None:
    """Franja repartida para a direita, linha do cabelo curva (não reta),
    com 3 fios marcados e brilho."""
    claro = _clarear(cabelo, 1.6)
    d.pieslice([30, 20, 370, 250], 180, 360, fill=cabelo)
    # risca lateral: mecha varrida para a direita, ponta curva
    d.polygon([(200, 30), (345, 55), (330, 120), (250, 90), (205, 60)], fill=cabelo)
    for x0, y0, x1, y1 in ((120, 70, 150, 130), (200, 55, 225, 130), (280, 70, 300, 130)):
        d.line([(x0, y0), (x1, y1)], fill=claro, width=6)
    d.line([(150, 45), (320, 60)], fill=claro, width=5)


def _cabelo_celia(d: ImageDraw.ImageDraw, cabelo) -> None:
    """Cabelo grisalho puxado para trás, coque alto com redemoinho,
    grampo de pérola e fios soltos nas têmporas."""
    claro = _clarear(cabelo, 1.3)
    escuro = _escurecer(cabelo, 0.75)
    # coque no topo: bola redonda e cheia, com faixa prendendo
    d.ellipse([152, 2, 248, 98], fill=cabelo, outline=TRAÇO, width=5)
    d.arc([168, 18, 232, 82], 200, 80, fill=escuro, width=6)
    d.arc([182, 30, 218, 66], 200, 80, fill=escuro, width=5)
    d.arc([152, 78, 248, 108], 0, 180, fill=escuro, width=6)  # faixa do coque
    # grampo de pérola no coque
    d.ellipse([196, 30, 214, 48], fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)
    # massa puxada (fina, rente à cabeça)
    d.pieslice([35, 30, 365, 230], 180, 360, fill=cabelo)
    d.line([(80, 60), (150, 45)], fill=claro, width=5)
    d.line([(320, 60), (250, 45)], fill=claro, width=5)


def _franja_celia(d: ImageDraw.ImageDraw, cabelo) -> None:
    """Franja rala grisalha + fios soltos nas têmporas."""
    d.pieslice([55, 35, 345, 180], 180, 360, fill=cabelo)
    d.line([(70, 150), (62, 215)], fill=cabelo, width=6)
    d.line([(330, 150), (338, 215)], fill=cabelo, width=6)
    d.line([(140, 55), (170, 95)], fill=_clarear(cabelo, 1.3), width=5)
    d.line([(260, 55), (230, 95)], fill=_clarear(cabelo, 1.3), width=5)


# ---------------------------------------------------------------------------
# Torso v2 — a roupa VESTE o corpo: cintura marcada, lapela, gola, botões,
# bolso, dobra e sombra cel. Cada personagem tem o seu modelo.
# ---------------------------------------------------------------------------
def _torso_v2(estilo: str, roupa, roupa_tipo: str, acessorio: str,
              tam: tuple[int, int]) -> tuple[Image.Image, Image.Image | None]:
    """Devolve (tronco, saia_ou_None). A saia é separada para ser colada
    DEPOIS das pernas (cobre a coxa)."""
    w, h = tam
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if estilo == "luna" and roupa_tipo == "uniforme":
        _torso_luna_uniforme(d, img, roupa, w, h)
    elif estilo == "luna":
        _torso_luna_presidencia(d, img, roupa, w, h)
    elif estilo == "rafael":
        _torso_rafael(d, img, roupa, w, h)
    else:
        _torso_celia(d, img, roupa, w, h)
    saia = None
    if estilo == "dona_celia":
        saia = Image.new("RGBA", (w, 160), (0, 0, 0, 0))
        sd = ImageDraw.Draw(saia)
        verde = roupa
        esc = _escurecer(verde, 0.72)
        sd.polygon([(62, 0), (w - 62, 0), (w - 18, 158), (18, 158)],
                   fill=verde, outline=TRAÇO, width=6)
        for x0, x1 in ((95, 80), (155, 150), (205, 225)):
            sd.line([(x0, 8), (x1, 150)], fill=esc, width=5)
        sd.line([(18, 158), (w - 18, 158)], fill=TRAÇO, width=6)
        _sombra(saia, [(w - 90, 0), (w - 18, 0), (w - 18, 158), (w - 120, 158)], alfa=60)
    return img, saia


def _base_blusa(d, img, roupa, w, h, cintura: float = 0.88) -> None:
    """Corpo da blusa/jaqueta com cintura marcada (lados curvados)."""
    ombro_y, quad_y = 6, h - 8
    cx = w // 2
    meia_top = w // 2 - 14
    meia_cint = int(w * cintura // 2)
    pts = [(cx - meia_top, ombro_y), (cx + meia_top, ombro_y),
           (cx + meia_top + 8, 90), (cx + meia_cint + 10, quad_y - 60),
           (cx + meia_cint, quad_y), (cx - meia_cint, quad_y),
           (cx - meia_cint - 10, quad_y - 60), (cx - meia_top - 8, 90)]
    d.polygon(pts, fill=roupa, outline=TRAÇO, width=6)
    # sombra cel no lado direito + luz no esquerdo
    _sombra(img, [(cx + meia_cint - 30, 60), (cx + meia_top + 8, 90),
                  (cx + meia_cint + 10, quad_y - 60), (cx + meia_cint, quad_y),
                  (cx + meia_cint - 45, quad_y)], alfa=55)
    _luz(img, [(cx - meia_top - 8, 90), (cx - meia_top + 18, 60),
               (cx - meia_top + 30, quad_y - 40), (cx - meia_cint - 10, quad_y - 60)],
         alfa=45)


def _dobras(d, cor, linhas) -> None:
    for pts in linhas:
        d.line(pts, fill=cor, width=5, joint="curve")


def _torso_luna_uniforme(d, img, roupa, w, h) -> None:
    """Blusa azul de faxineira + avental branco (alças, babador, bolso, laço)."""
    _base_blusa(d, img, roupa, w, h, cintura=0.86)
    esc = _escurecer(roupa, 0.68)
    _dobras(d, esc, [[(95, 150), (105, 250), (98, 330)], [(205, 150), (195, 250), (202, 330)]])
    # gola branca
    d.polygon([(140, 22), (110, 70), (140, 95), (170, 70)], fill=BRANCO, outline=TRAÇO, width=4)
    d.polygon([(140, 22), (170, 70), (140, 95), (110, 70)], fill=BRANCO, outline=TRAÇO, width=4)
    # avental branco: alças + babador + saia do avental + bolso + laço
    d.line([(105, 30), (120, 110)], fill=_hx("#F2F2F2"), width=14)
    d.line([(175, 30), (160, 110)], fill=_hx("#F2F2F2"), width=14)
    d.polygon([(105, 105), (175, 105), (195, 200), (85, 200)], fill=_hx("#F2F2F2"),
              outline=TRAÇO, width=5)
    d.polygon([(85, 200), (195, 200), (205, h - 8), (75, h - 8)], fill=_hx("#F2F2F2"),
              outline=TRAÇO, width=5)
    d.rectangle([148, 250, 192, 305], fill=_hx("#E8E8E8"), outline=TRAÇO, width=4)
    d.line([(75, 200), (205, 200)], fill=TRAÇO, width=4)
    # laço da cintura (lateral direita)
    d.polygon([(205, 195), (232, 180), (232, 210)], fill=_hx("#F2F2F2"), outline=TRAÇO, width=4)
    d.polygon([(205, 195), (232, 205), (232, 232)], fill=_hx("#F2F2F2"), outline=TRAÇO, width=4)
    # botões da blusa (visíveis nas laterais do avental)
    for y in (140, 240, 320):
        d.ellipse([62, y, 74, y + 12], fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)


def _torso_luna_presidencia(d, img, roupa, w, h) -> None:
    """Blazer azul-marinho de presidente: lapelas, blusa branca, botão
    dourado, bolso e colar de pérolas."""
    _base_blusa(d, img, roupa, w, h, cintura=0.84)
    esc = _escurecer(roupa, 0.6)
    _dobras(d, esc, [[(100, 160), (110, 260)], [(200, 160), (190, 260)]])
    # blusa branca em V
    d.polygon([(140, 22), (112, 80), (140, 150), (168, 80)], fill=BRANCO, outline=TRAÇO, width=4)
    # lapelas do blazer
    d.polygon([(140, 22), (104, 78), (138, 150), (140, 110)], fill=esc, outline=TRAÇO, width=4)
    d.polygon([(140, 22), (176, 78), (142, 150), (140, 110)], fill=esc, outline=TRAÇO, width=4)
    # botão dourado + bolso
    d.ellipse([132, 218, 148, 234], fill=_hx("#D8A93B"), outline=TRAÇO, width=3)
    d.rectangle([178, 282, 232, 302], fill=esc, outline=TRAÇO, width=4)
    # colar de pérolas
    for i, x in enumerate((104, 122, 140, 158, 176)):
        d.ellipse([x - 8, 34 + abs(i - 2) * 9, x + 8, 50 + abs(i - 2) * 9],
                  fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)


def _torso_rafael(d, img, roupa, w, h) -> None:
    """Terno vinho largo, ombros retos: lapelas, camisa branca, gravata
    escura, lenço no bolso, 2 botões e cinto."""
    cx = w // 2
    _base_blusa(d, img, roupa, w, h, cintura=0.88)
    esc = _escurecer(roupa, 0.62)
    _dobras(d, esc, [[(cx - 50, 170), (cx - 42, 300)], [(cx + 50, 170), (cx + 42, 300)]])
    # camisa branca em V largo + gravata
    d.polygon([(cx, 25), (cx - 42, 85), (cx, 165), (cx + 42, 85)], fill=BRANCO, outline=TRAÇO, width=4)
    d.polygon([(cx, 78), (cx - 18, 105), (cx, 120), (cx + 18, 105)], fill=_hx("#1F1A16"),
              outline=TRAÇO, width=3)
    d.polygon([(cx, 112), (cx - 14, 150), (cx, 290), (cx + 14, 150)], fill=_hx("#1F1A16"),
              outline=TRAÇO, width=3)
    # lapelas do terno
    d.polygon([(cx, 25), (cx - 42, 85), (cx - 8, 165), (cx, 120)], fill=esc, outline=TRAÇO, width=4)
    d.polygon([(cx, 25), (cx + 42, 85), (cx + 8, 165), (cx, 120)], fill=esc, outline=TRAÇO, width=4)
    # lenço no bolso + botões + cinto
    d.polygon([(cx + 68, 118), (cx + 92, 118), (cx + 82, 142), (cx + 70, 142)], fill=BRANCO, outline=TRAÇO, width=3)
    for y in (300, 340):
        d.ellipse([cx - 8, y, cx + 8, y + 16], fill=_hx("#2A2A2A"), outline=TRAÇO, width=3)
    d.rectangle([40, h - 42, w - 40, h - 18], fill=_hx("#2A2A2A"), outline=TRAÇO, width=4)
    d.rectangle([cx - 12, h - 42, cx + 12, h - 18], fill=_hx("#D8A93B"), outline=TRAÇO, width=3)


def _torso_celia(d, img, roupa, w, h) -> None:
    """Tailleur verde: jaqueta de gola redonda, blusa branca, botões de
    pérola, broche de flor e colar."""
    _base_blusa(d, img, roupa, w, h, cintura=0.9)
    esc = _escurecer(roupa, 0.68)
    _dobras(d, esc, [[(105, 160), (112, 280)], [(215, 160), (208, 280)]])
    # gola redonda branca
    d.polygon([(155, 22), (128, 66), (155, 92), (182, 66)], fill=BRANCO, outline=TRAÇO, width=4)
    # botões de pérola
    for y in (130, 190, 250):
        d.ellipse([147, y, 163, y + 16], fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)
    # broche de flor
    for ang in range(0, 360, 72):
        a = math.radians(ang)
        px, py = 218 + 10 * math.cos(a), 118 + 10 * math.sin(a)
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)
    d.ellipse([212, 112, 224, 124], fill=_hx("#D8A93B"), outline=TRAÇO, width=3)
    # colar de pérolas
    for i, x in enumerate((118, 136, 155, 174, 192)):
        d.ellipse([x - 8, 30 + abs(i - 2) * 9, x + 8, 46 + abs(i - 2) * 9],
                  fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)

# ---------------------------------------------------------------------------
# Braços, pernas e MÃOS v2 — com cotovelo, joelho e dedos de verdade.
# Ângulo em graus a partir da vertical para baixo; + = para frente.
# ---------------------------------------------------------------------------
def _dir(ang_graus: float) -> tuple[float, float]:
    a = math.radians(ang_graus)
    return (math.sin(a), math.cos(a))


def _avancar(p, u, dist: float):
    return (p[0] + u[0] * dist, p[1] + u[1] * dist)


def _desenhar_mao(d: ImageDraw.ImageDraw, punho, u, estado: str, pele,
                  lado: int = 1, traco_larg: int = 5) -> tuple[float, float]:
    """Desenha a mão na ponta do antebraço.

    punho: ponto do punho; u: direção do antebraço (unitária); lado: +1
    polegar para a esquerda da direção, -1 para a direita.
    Estados: "aberta" (palma + 4 dedos + polegar), "fechada" (punho com
    juntas) e "segurando" (dedos envolvendo a alça/cabo + fenda do cabo).
    Devolve o centro da palma (âncora do objeto segurado)."""
    v = (u[1], -u[0])  # perpendicular à direção do antebraço
    cx, cy = _avancar(punho, u, 20)
    if estado == "aberta":
        _elipse_rot(d, cx, cy, 24, 28, math.degrees(math.atan2(u[0], u[1])),
                    fill=pele, outline=TRAÇO, width=traco_larg)
        # 4 dedos (linhas grossas com ponta redonda, leque)
        for off, comp in ((-18, 24), (-6, 30), (6, 28), (18, 22)):
            base = (cx + u[0] * 22 + v[0] * off, cy + u[1] * 22 + v[1] * off)
            ponta = (base[0] + u[0] * comp + v[0] * off * 0.18,
                     base[1] + u[1] * comp + v[1] * off * 0.18)
            _linha_redonda(d, base, ponta, TRAÇO, 17)
            _linha_redonda(d, base, ponta, pele, 13)
        # polegar (lado interno)
        base_p = (cx - v[0] * 22 * lado, cy - v[1] * 22 * lado)
        ponta_p = (base_p[0] + u[0] * 20 - v[0] * 10 * lado,
                   base_p[1] + u[1] * 20 - v[1] * 10 * lado)
        _linha_redonda(d, base_p, ponta_p, TRAÇO, 16)
        _linha_redonda(d, base_p, ponta_p, pele, 12)
    elif estado == "segurando":
        _elipse_rot(d, cx, cy, 25, 27, math.degrees(math.atan2(u[0], u[1])),
                    fill=pele, outline=TRAÇO, width=traco_larg)
        # dedos enrolados: 3 linhas curvas na frente do punho
        for k, off_u in enumerate((6, 14, 22)):
            p0 = (cx + u[0] * off_u - v[0] * 18, cy + u[1] * off_u - v[1] * 18)
            p1 = (cx + u[0] * (off_u + 4) + v[0] * 18, cy + u[1] * (off_u + 4) + v[1] * 18)
            d.line([p0, p1], fill=TRAÇO, width=4)
        # fenda por onde passa a alça/cabo
        _elipse_rot(d, cx + u[0] * 10, cy + u[1] * 10, 8, 12,
                    math.degrees(math.atan2(u[0], u[1])), fill=(45, 28, 20, 255))
        # polegar por cima, fechando o punho
        base_p = (cx - v[0] * 20 * lado, cy - v[1] * 20 * lado)
        ponta_p = (base_p[0] + u[0] * 16 + v[0] * 14 * lado,
                   base_p[1] + u[1] * 16 + v[1] * 14 * lado)
        _linha_redonda(d, base_p, ponta_p, TRAÇO, 15)
        _linha_redonda(d, base_p, ponta_p, pele, 11)
    else:  # fechada: punho com juntas marcadas
        _elipse_rot(d, cx, cy, 26, 28, math.degrees(math.atan2(u[0], u[1])),
                    fill=pele, outline=TRAÇO, width=traco_larg)
        for off_u in (8, 16, 24):
            p0 = (cx + u[0] * off_u - v[0] * 14, cy + u[1] * off_u - v[1] * 14)
            p1 = (cx + u[0] * off_u + v[0] * 14, cy + u[1] * off_u + v[1] * 14)
            d.line([p0, p1], fill=_escurecer(pele, 0.75), width=4)
        base_p = (cx - v[0] * 20 * lado, cy - v[1] * 20 * lado)
        ponta_p = (base_p[0] + u[0] * 14 + v[0] * 12 * lado,
                   base_p[1] + u[1] * 14 + v[1] * 12 * lado)
        _linha_redonda(d, base_p, ponta_p, TRAÇO, 14)
        _linha_redonda(d, base_p, ponta_p, pele, 10)
    return (cx, cy)


def _ferimento_braco(d: ImageDraw.ImageDraw, punho, u, dano: int) -> None:
    """Hematomas no antebraço (roxo) que acompanham o nível de dano."""
    if dano <= 0:
        return
    roxo = (96, 60, 120, 255)
    meio = _avancar(punho, u, -70)
    _elipse_rot(d, meio[0], meio[1], 26, 16, math.degrees(math.atan2(u[0], u[1])),
                fill=roxo)
    if dano >= 2:
        meio2 = _avancar(punho, u, -110)
        _elipse_rot(d, meio2[0], meio2[1], 18, 12,
                    math.degrees(math.atan2(u[0], u[1])), fill=roxo)


# Poses de segurar: kwargs de compor() por objeto. A âncora da mão
# (ultimas_ancoras) é o ponto onde o objeto se prende.
POSE_SEGURAR: dict[str, dict] = {
    "balde": {"braco_f": 15.0, "cotovelo_f": 8.0, "mao_f": "segurando"},
    "caneta": {"braco_f": 55.0, "cotovelo_f": 75.0, "mao_f": "segurando"},
    "documento": {"braco_f": 70.0, "cotovelo_f": 40.0, "mao_f": "segurando"},
    "celular": {"braco_f": 80.0, "cotovelo_f": 55.0, "mao_f": "segurando"},
    "cadeira": {"braco_f": 35.0, "cotovelo_f": 25.0, "mao_f": "segurando"},
}


# ---------------------------------------------------------------------------
# Dano progressivo (0–3) — hematomas, inchaço, cortes e sangue.
# ---------------------------------------------------------------------------
def _ferimento_rosto(d: ImageDraw.ImageDraw, dano: int) -> None:
    """Ferimentos no rosto, canvas da cabeça 400x400 (olhos em x=120/280,
    y~210; nariz em (200, 232); boca em (200, ~305))."""
    roxo = (96, 60, 120, 255)
    sangue = (138, 22, 22, 255)
    if dano >= 1:
        # hematoma na bochecha esquerda
        _elipse_rot(d, 92, 282, 30, 18, -15, fill=roxo)
        _elipse_rot(d, 92, 282, 18, 10, -15, fill=(120, 80, 140, 255))
    if dano >= 2:
        # olho roxo direito (anel + pálpebra inchada)
        _elipse_rot(d, 280, 210, 52, 56, 0, outline=roxo, width=12)
        d.arc([228, 158, 332, 262], 180, 360, fill=roxo, width=10)
        # nariz sangrando
        d.ellipse([192, 258, 208, 278], fill=sangue)
        d.line([(200, 274), (200, 296)], fill=sangue, width=7)
        d.ellipse([194, 292, 206, 304], fill=sangue)
        # corte na sobrancelha esquerda
        d.line([(92, 128), (126, 140)], fill=sangue, width=6)
        d.ellipse([120, 138, 130, 150], fill=sangue)
    if dano >= 3:
        # olho roxo esquerdo também + inchaço da bochecha
        _elipse_rot(d, 120, 210, 52, 56, 0, outline=roxo, width=12)
        _elipse_rot(d, 92, 282, 36, 24, -15, fill=(240, 200, 160, 255),
                    outline=_escurecer((240, 200, 160, 255), 0.8), width=4)
        # corte no lábio + testa
        d.line([(138, 296), (162, 308)], fill=sangue, width=6)
        d.ellipse([158, 304, 170, 316], fill=sangue)
        d.line([(168, 88), (202, 104)], fill=sangue, width=6)
        d.ellipse([196, 100, 208, 114], fill=sangue)


# Expressão de dor (entra no mapa v2 abaixo, em EXPRESSOES_V2_DOR).
EXPRESSOES_V2["dor"] = ("caido", "choro", "franzida")


# ---------------------------------------------------------------------------
# Poses de luta — kwargs de compor() (braço/perna/cabeça/inclinação/dano).
# A inclinação gira o corpo inteiro ao redor dos pés: esquiva inclina,
# queda/nocaute deitam o corpo no chão.
# ---------------------------------------------------------------------------
POSE_LUTA: dict[str, dict] = {
    "guarda": {"expressao": "bravo", "braco_f": 45.0, "cotovelo_f": 95.0,
               "braco_t": 35.0, "cotovelo_t": 100.0, "mao_f": "fechada",
               "mao_t": "fechada", "perna_f": 12.0, "perna_t": -10.0,
               "cabeca_tilt": 4.0, "squash_y": 0.97},
    "soco": {"expressao": "bravo", "braco_f": 95.0, "cotovelo_f": 5.0,
             "braco_t": 20.0, "cotovelo_t": 80.0, "mao_f": "fechada",
             "perna_f": 15.0, "perna_t": -12.0, "cabeca_tilt": -6.0,
             "inclinacao": 8.0},
    "chute": {"expressao": "bravo", "braco_f": 60.0, "cotovelo_f": 30.0,
              "braco_t": -40.0, "cotovelo_t": 20.0, "mao_f": "fechada",
              "perna_f": 80.0, "joelho_f": 10.0, "perna_t": -8.0,
              "cabeca_tilt": -4.0, "inclinacao": -8.0},
    "joelhada": {"expressao": "bravo", "braco_f": 30.0, "cotovelo_f": 90.0,
                 "braco_t": 10.0, "cotovelo_t": 90.0, "mao_f": "fechada",
                 "perna_f": 55.0, "joelho_f": 110.0, "perna_t": -6.0,
                 "cabeca_tilt": 6.0, "inclinacao": 6.0},
    "cotovelada": {"expressao": "bravo", "braco_f": 70.0, "cotovelo_f": 120.0,
                   "braco_t": -30.0, "cotovelo_t": 40.0, "mao_f": "fechada",
                   "perna_f": 10.0, "perna_t": -8.0, "cabeca_tilt": -8.0,
                   "inclinacao": 10.0},
    "queda": {"expressao": "dor", "braco_f": 120.0, "cotovelo_f": 20.0,
              "braco_t": 100.0, "cotovelo_t": 30.0, "mao_f": "aberta",
              "perna_f": 20.0, "perna_t": 10.0, "cabeca_tilt": 15.0,
              "inclinacao": 78.0, "squash_y": 0.85},
    "agarrao": {"expressao": "bravo", "braco_f": 60.0, "cotovelo_f": 100.0,
                "braco_t": 55.0, "cotovelo_t": 95.0, "mao_f": "aberta",
                "mao_t": "aberta", "perna_f": 8.0, "perna_t": -8.0,
                "cabeca_tilt": 8.0, "inclinacao": 5.0},
    "finalizacao": {"expressao": "bravo", "braco_f": 90.0, "cotovelo_f": 60.0,
                    "braco_t": 40.0, "cotovelo_t": 100.0, "mao_f": "segurando",
                    "perna_f": 30.0, "joelho_f": 40.0, "perna_t": -10.0,
                    "cabeca_tilt": -6.0, "inclinacao": 35.0},
    "defesa": {"expressao": "medo", "braco_f": 70.0, "cotovelo_f": 110.0,
               "braco_t": 60.0, "cotovelo_t": 110.0, "mao_f": "fechada",
               "mao_t": "fechada", "perna_f": 8.0, "perna_t": -12.0,
               "cabeca_tilt": 6.0, "squash_y": 0.96},
    "esquiva": {"expressao": "surpreso", "braco_f": 20.0, "cotovelo_f": 40.0,
                "braco_t": 15.0, "cotovelo_t": 40.0, "mao_f": "aberta",
                "perna_f": 18.0, "perna_t": -14.0, "cabeca_tilt": -10.0,
                "inclinacao": -14.0},
    "nocaute": {"expressao": "dor", "braco_f": 110.0, "cotovelo_f": 10.0,
                "braco_t": 90.0, "cotovelo_t": 20.0, "mao_f": "aberta",
                "perna_f": 12.0, "perna_t": 6.0, "cabeca_tilt": 18.0,
                "inclinacao": 82.0, "squash_y": 0.8},
    "comemoracao": {"expressao": "triunfo", "braco_f": 160.0, "cotovelo_f": 10.0,
                    "braco_t": 155.0, "cotovelo_t": 10.0, "mao_f": "aberta",
                    "mao_t": "aberta", "cabeca_tilt": -8.0, "squash_y": 1.05},
}


def pose_luta(nome: str) -> dict:
    """Kwargs de compor() para a pose de luta nomeada (cópia)."""
    if nome not in POSE_LUTA:
        raise KeyError(f"pose de luta desconhecida: {nome!r} "
                       f"(opções: {sorted(POSE_LUTA)})")
    return dict(POSE_LUTA[nome])


def pose_dor(dano: int = 1) -> dict:
    """Postura de dor: corpo curvado, mão nas costelas, cabeça baixa.
    Combine com dano=N em compor() para os ferimentos no rosto/corpo."""
    return {"expressao": "dor", "cabeca_tilt": 12.0, "braco_f": 25.0,
            "cotovelo_f": 95.0, "mao_f": "fechada", "braco_t": 15.0,
            "cotovelo_t": 90.0, "squash_y": 0.97,
            "perna_f": 6.0, "perna_t": -4.0, "dano": max(0, min(3, int(dano)))}


def pose_para(objeto: str) -> dict:
    """Kwargs de compor() para segurar o objeto nomeado (cópia)."""
    if objeto not in POSE_SEGURAR:
        raise KeyError(f"objeto desconhecido: {objeto!r} "
                       f"(opções: {sorted(POSE_SEGURAR)})")
    return dict(POSE_SEGURAR[objeto])

# ---------------------------------------------------------------------------
# Classe Chibi — v1 intacta para os outros 4 canais; v2 para o trio.
# ---------------------------------------------------------------------------
class Chibi:
    """Personagem chibi por partes, com cache de partes pré-renderizadas."""

    LARG, ALT = 400, 1000  # canvas canônico v1 (pés em y=1000, centro x=200)

    def __init__(self, personagem_id: str, variante: str = ""):
        spec = dict(ELENCO_VISUAL[personagem_id])
        if variante and spec.get("variantes", {}).get(variante):
            spec.update(spec["variantes"][variante])
        self.id = personagem_id
        self.spec = spec
        self.v2 = bool(spec.get("rig_v2"))
        self.seed = _seed_personagem(personagem_id)
        self.pele = _hx(spec["pele"])
        self.cabelo = _hx(spec["cabelo"])
        self.roupa = _hx(spec["roupa"])
        self.calca = _hx(spec["calca"])
        self._cache: dict[str, Image.Image] = {}
        self._base_sem_bracos: Image.Image | None = None
        self._saia: Image.Image | None = None
        self.layout: dict = LAYOUT_V2.get(personagem_id, {}) if self.v2 else {}
        self.LARG = int(self.layout.get("larg", 400)) if self.v2 else 400
        self.ALT = int(self.layout.get("alt", 1000)) if self.v2 else 1000
        # Âncoras da última composição, em coordenadas da imagem devolvida:
        # {"mao_f": (x, y, ang_graus), "mao_t": (x, y, ang_graus)}.
        # (x, y) = centro da palma; ang = direção do antebraço (0 = para
        # baixo, 90 = para frente). O objeto segurado se prende aí.
        self.ultimas_ancoras: dict[str, tuple[float, float, float]] = {
            "mao_f": (0.0, 0.0, 0.0), "mao_t": (0.0, 0.0, 0.0)}
        self._ultima_mao: dict[str, tuple] = {}
        self._ultimo_tamanho: tuple[int, int] = (self.LARG, self.ALT)
        self._pre_render()

    # -- pré-render v1 (NÃO alterar) --------------------------------------
    def _cabeca_base(self) -> Image.Image:
        """Cabeça 360x360 (centro 180,170; pescoço em y~345)."""
        img = Image.new("RGBA", (360, 360), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        estilo = self.spec["cabelo_estilo"]
        # cabelo de fundo (longo / coque / preso caem atrás da cabeça)
        if estilo == "longo":
            d.rounded_rectangle([18, 60, 342, 350], radius=120, fill=self.cabelo)
        elif estilo == "preso":
            d.rounded_rectangle([18, 60, 342, 350], radius=120, fill=self.cabelo)
            d.ellipse([292, 150, 352, 300], fill=self.cabelo)  # rabo lateral
        elif estilo == "coque":
            d.ellipse([130, 8, 230, 92], fill=self.cabelo)  # coque
        # orelhas + cabeça
        d.ellipse([12, 150, 52, 200], fill=self.pele, outline=TRAÇO, width=4)
        d.ellipse([308, 150, 348, 200], fill=self.pele, outline=TRAÇO, width=4)
        d.ellipse([22, 22, 338, 338], fill=self.pele, outline=TRAÇO, width=6)
        # cabelo por cima
        if estilo == "curto":
            d.pieslice([22, 22, 338, 260], 180, 360, fill=self.cabelo)
            d.rounded_rectangle([22, 120, 338, 175], radius=20, fill=self.cabelo)
        elif estilo == "espetado":
            for x0, y0, x1, y1 in ((60, 30, 120, 110), (120, 0, 180, 100), (180, 0, 240, 100), (240, 30, 300, 110)):
                d.polygon([(x0, y1), ((x0 + x1) // 2, y0), (x1, y1)], fill=self.cabelo)
            d.pieslice([22, 22, 338, 200], 180, 360, fill=self.cabelo)
        elif estilo == "fedora":
            d.pieslice([22, 22, 338, 240], 180, 360, fill=self.cabelo)
            # chapéu fedora marrom
            d.ellipse([8, 78, 352, 128], fill=_hx("#6B4423"), outline=TRAÇO, width=4)
            d.pieslice([95, -10, 265, 120], 180, 360, fill=_hx("#6B4423"))
            d.rectangle([95, 55, 265, 82], fill=_hx("#3A2A18"))
        elif estilo in ("longo", "preso"):
            d.pieslice([22, 22, 338, 250], 180, 360, fill=self.cabelo)
        elif estilo == "coque":
            d.pieslice([22, 22, 338, 240], 180, 360, fill=self.cabelo)
        # blush
        d.ellipse([52, 215, 92, 238], fill=(255, 120, 120, 90))
        d.ellipse([268, 215, 308, 238], fill=(255, 120, 120, 90))
        return img

    def _desenhar_braco(self, d: ImageDraw.ImageDraw, ombro: tuple[int, int],
                        angulo: float, manga: tuple, escuro: bool = False) -> None:
        """Braço vetorial direto (linha grossa + mão): sem rotação de bitmap
        (a rotação cortava o braço fora do canvas ao apontar) e mais rápido.
        Ângulo em graus a partir da vertical para baixo; + = para frente."""
        import math as _m
        a = _m.radians(angulo)
        sx, sy = ombro
        # cotovelo com leve dobra; mão na ponta
        ex = sx + int(150 * _m.sin(a - _m.radians(6)))
        ey = sy + int(150 * _m.cos(a - _m.radians(6)))
        hx = sx + int(285 * _m.sin(a))
        hy = sy + int(285 * _m.cos(a))
        cor_manga = _escurecer(manga, 0.75) if escuro else manga
        d.line([(sx, sy), (ex, ey)], fill=TRAÇO, width=56)
        d.line([(sx, sy), (ex, ey)], fill=cor_manga, width=46)
        d.line([(ex, ey), (hx, hy)], fill=TRAÇO, width=48)
        d.line([(ex, ey), (hx, hy)], fill=self.pele, width=38)
        d.ellipse([hx - 26, hy - 26, hx + 26, hy + 26], fill=self.pele, outline=TRAÇO, width=5)

    def _desenhar_perna(self, d: ImageDraw.ImageDraw, quadril: tuple[int, int],
                        angulo: float, escuro: bool = False) -> None:
        """Perna vetorial direta (mesmo motivo do braço)."""
        import math as _m
        a = _m.radians(angulo)
        sx, sy = quadril
        fx = sx + int(250 * _m.sin(a))
        fy = sy + int(250 * _m.cos(a))
        cor = _escurecer(self.calca, 0.75) if escuro else self.calca
        d.line([(sx, sy), (fx, fy)], fill=TRAÇO, width=58)
        d.line([(sx, sy), (fx, fy)], fill=cor, width=48)
        d.rounded_rectangle([fx - 42, fy - 12, fx + 42, fy + 42], radius=16,
                            fill=_hx("#2A2A2A"), outline=TRAÇO, width=5)

    def _torso_img(self) -> Image.Image:
        """Tronco 300x380 (ombros y~0, quadril y~380)."""
        img = Image.new("RGBA", (300, 380), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        tipo = self.spec["roupa_tipo"]
        d.rounded_rectangle([20, 10, 280, 360], radius=60, fill=self.roupa, outline=TRAÇO, width=6)
        if tipo in ("terno", "sobretudo", "tailleur"):
            d.polygon([(150, 20), (110, 90), (150, 160), (190, 90)], fill=BRANCO, outline=TRAÇO, width=4)
            if self.spec.get("acessorio") == "gravata":
                d.polygon([(150, 95), (132, 130), (150, 240), (168, 130)], fill=_hx("#1F1A16"), outline=TRAÇO, width=3)
            d.line([(150, 160), (150, 350)], fill=_escurecer(self.roupa, 0.7), width=4)
            for y in (210, 260, 310):
                d.ellipse([142, y, 158, y + 16], fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)
        elif tipo == "uniforme":
            d.rounded_rectangle([20, 150, 280, 360], radius=40, fill=_hx("#F2F2F2"), outline=TRAÇO, width=5)
            d.rectangle([20, 150, 280, 175], fill=self.roupa)
            d.line([(150, 175), (150, 350)], fill=(180, 180, 180, 255), width=3)
        elif tipo == "moletom":
            d.rounded_rectangle([20, 10, 280, 130], radius=40, fill=_escurecer(self.roupa, 0.85), outline=TRAÇO, width=5)
            d.line([(60, 130), (240, 130)], fill=TRAÇO, width=4)
            if self.spec.get("acessorio") == "listra":
                d.rectangle([20, 180, 280, 210], fill=_hx("#A6FF00"))
        elif tipo == "vestido":
            d.polygon([(20, 120), (280, 120), (255, 360), (45, 360)], fill=self.roupa, outline=TRAÇO, width=5)
            d.ellipse([120, 300, 180, 330], fill=_hx("#F2E8D5"))
        if self.spec.get("acessorio") == "colar":
            for i, x in enumerate((110, 135, 160, 185, 210)):
                d.ellipse([x - 8, 62 + abs(i - 2) * 10, x + 8, 78 + abs(i - 2) * 10],
                          fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)
        if self.spec.get("acessorio") == "lupa":
            d.ellipse([205, 200, 265, 260], outline=_hx("#E8A33D"), width=8)
            d.line([(245, 255), (275, 290)], fill=_hx("#E8A33D"), width=8)
        if self.spec.get("acessorio") == "xicara":
            d.rounded_rectangle([200, 210, 260, 260], radius=10, fill=_hx("#F2E8D5"), outline=TRAÇO, width=4)
            d.arc([255, 220, 285, 250], -90, 90, fill=TRAÇO, width=4)
        return img

    def _pre_render(self) -> None:
        if not self.v2:
            self._cache["cabeca"] = self._cabeca_base()
            self._cache["torso"] = self._torso_img()
            for v in ("aberto", "fechado", "arco", "caido", "arregalado"):
                self._cache[f"olhos_{v}"] = _olhos(v)
            for v in ("reta", "levantada", "franzida"):
                self._cache[f"sobr_{v}"] = _sobrancelhas(v)
            for v in ("sorriso", "o_peq", "o_grande", "reta", "choro", "neutra"):
                self._cache[f"boca_{v}"] = _boca(v)
            # Base sem braços/pernas/cabeça: só o tronco (estático na cena).
            base = Image.new("RGBA", (self.LARG, self.ALT), (0, 0, 0, 0))
            base.paste(self._cache["torso"], (50, 330), self._cache["torso"])
            self._base_sem_bracos = base
            return
        # --- v2 ---
        variante_roupa = "presidencia" if self.spec.get("roupa_tipo") == "terno" \
            and self.id == "luna" and self.spec["roupa"] == "#1F2A44" else ""
        self._cache["cabeca"] = _cabeca_base_v2(self.id, self.pele, self.cabelo,
                                                variante_roupa)
        torso, saia = _torso_v2(self.id, self.roupa, self.spec["roupa_tipo"],
                                self.spec.get("acessorio", ""),
                                tuple(self.layout["torso_tam"]))
        self._cache["torso"] = torso
        self._saia = saia
        for v in ("aberto", "fechado", "arco", "caido", "arregalado", "bravo"):
            self._cache[f"olhos2_{v}"] = _olhos2(self.id, v)
        for v in ("normal", "levantada", "franzida"):
            self._cache[f"sobr2_{v}"] = _sobr2(self.id, v)
        for v in ("neutra", "sorriso", "sorriso_aberto", "o_peq", "o_grande",
                  "reta", "choro", "dentes"):
            self._cache[f"boca2_{v}"] = _boca2(self.id, v)
        base = Image.new("RGBA", (self.LARG, self.ALT), (0, 0, 0, 0))
        tx, ty = self.layout["torso_xy"]
        base.paste(torso, (tx, ty), torso)
        self._base_sem_bracos = base

    # -- cabeça -------------------------------------------------------------
    def cabeca(self, expressao: str, boca_estado: int, piscar: bool,
               falando: bool = False, dano: int = 0) -> Image.Image:
        """Compõe a cabeça com olhos/boca/sobrancelha da expressão.

        boca_estado: 0 fechada, 1 meio, 2 aberta (só vale quando falando).
        dano: 0–3, ferimentos progressivos (só v2)."""
        if not self.v2:
            olhos_v, boca_v, sobr_v = EXPRESSOES.get(expressao, EXPRESSOES["neutro"])
            if falando:
                boca_v = BOCA_FALA[max(0, min(2, boca_estado))]
            if piscar:
                olhos_v = "fechado"
            img = self._cache["cabeca"].copy()
            img.paste(self._cache[f"sobr_{sobr_v}"], (70, 108), self._cache[f"sobr_{sobr_v}"])
            img.paste(self._cache[f"olhos_{olhos_v}"], (70, 142), self._cache[f"olhos_{olhos_v}"])
            img.paste(self._cache[f"boca_{boca_v}"], (120, 232), self._cache[f"boca_{boca_v}"])
            if expressao in ("choro", "triste"):
                d = ImageDraw.Draw(img)
                for x in (92, 268):
                    d.ellipse([x - 7, 205, x + 7, 228], fill=(120, 180, 255, 220))
            if expressao in ("medo", "surpreso", "surpresa"):
                d = ImageDraw.Draw(img)
                d.ellipse([300, 90, 322, 118], fill=(140, 200, 255, 230))  # gota de suor
            return img
        # --- v2: rosto próprio, partes grandes e legíveis ---
        olhos_v, boca_v, sobr_v = EXPRESSOES_V2.get(expressao, EXPRESSOES_V2["neutro"])
        if falando:
            boca_v = BOCA_FALA_V2[max(0, min(2, boca_estado))]
        if piscar:
            olhos_v = "fechado"
        img = self._cache["cabeca"].copy()
        d = ImageDraw.Draw(img)
        img.paste(self._cache[f"sobr2_{sobr_v}"], (40, 100), self._cache[f"sobr2_{sobr_v}"])
        img.paste(self._cache[f"olhos2_{olhos_v}"], (40, 145), self._cache[f"olhos2_{olhos_v}"])
        img.paste(self._cache[f"boca2_{boca_v}"], (110, 250), self._cache[f"boca2_{boca_v}"])
        if dano > 0:
            _ferimento_rosto(d, max(0, min(3, int(dano))))
        if expressao in ("choro", "triste", "dor"):
            for x in (120, 280):
                d.ellipse([x - 9, 258, x + 9, 288], fill=(120, 180, 255, 220))
                d.line([(x, 284), (x, 306)], fill=(120, 180, 255, 220), width=6)
        if expressao in ("medo", "surpreso", "surpresa", "dor"):
            d.ellipse([336, 96, 362, 128], fill=(140, 200, 255, 230))  # gota de suor
            d.line([(349, 124), (349, 142)], fill=(140, 200, 255, 230), width=6)
        return img

    # -- braços/pernas v2 -----------------------------------------------------
    def _braco_v2(self, d, ombro, angulo: float, cotovelo: float, estado_mao: str,
                  escuro: bool, lado: int) -> tuple[tuple, tuple]:
        """Braço v2: manga até o cotovelo, antebraço, mão com dedos.
        Devolve (punho, direção_do_antebraço)."""
        lay = self.layout
        u = _dir(angulo)
        cot = _avancar(ombro, u, lay["braco_sup"])
        u2 = _dir(angulo + cotovelo)
        punho = _avancar(cot, u2, lay["braco_ant"])
        cor_manga = _escurecer(self.roupa, 0.72) if escuro else self.roupa
        _linha_redonda(d, ombro, cot, TRAÇO, 58)
        _linha_redonda(d, ombro, cot, cor_manga, 48)
        # punho da manga (faixa mais escura no cotovelo)
        _linha_redonda(d, _avancar(ombro, u, lay["braco_sup"] - 16),
                       _avancar(ombro, u, lay["braco_sup"] - 2),
                       _escurecer(cor_manga, 0.8), 50)
        cor_ant = self.pele if lay["antebraco"] == "pele" else cor_manga
        _linha_redonda(d, cot, punho, TRAÇO, 48)
        _linha_redonda(d, cot, punho, cor_ant, 38)
        # punho da camisa / relógio / pulseira
        if self.id == "luna" and lay["antebraco"] == "manga":
            _linha_redonda(d, _avancar(cot, u2, lay["braco_ant"] - 18),
                           _avancar(cot, u2, lay["braco_ant"] - 6),
                           _hx("#F2F2F2"), 42)
        elif self.id == "rafael" and lay.get("relogio") and lado == 1:
            centro = _avancar(cot, u2, lay["braco_ant"] - 12)
            _elipse_rot(d, centro[0], centro[1], 24, 10,
                        math.degrees(math.atan2(u2[0], u2[1])),
                        fill=_hx("#D8A93B"), outline=TRAÇO, width=3)
        elif self.id == "dona_celia" and lay.get("pulseira") and lado == 1:
            centro = _avancar(cot, u2, lay["braco_ant"] - 12)
            _elipse_rot(d, centro[0], centro[1], 24, 9,
                        math.degrees(math.atan2(u2[0], u2[1])),
                        fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)
        palma = _desenhar_mao(d, punho, u2, estado_mao, self.pele, lado=lado)
        return punho, u2, palma

    def _perna_v2(self, d, quadril, angulo: float, joelho: float,
                  escuro: bool, facing: int) -> tuple:
        """Perna v2: coxa + canela (joelho) + sapato próprio."""
        lay = self.layout
        u = _dir(angulo)
        joe = _avancar(quadril, u, lay["perna_coxa"])
        u2 = _dir(angulo + joelho)
        pe = _avancar(joe, u2, lay["perna_canela"])
        if lay["perna_cor"] == "pele":
            cor = _escurecer(self.pele, 0.92) if escuro else self.pele
        else:
            cor = _escurecer(self.calca, 0.72) if escuro else self.calca
        _linha_redonda(d, quadril, joe, TRAÇO, 58)
        _linha_redonda(d, quadril, joe, cor, 48)
        _linha_redonda(d, joe, pe, TRAÇO, 50)
        _linha_redonda(d, joe, pe, cor, 40)
        # sapato próprio (ponta para o lado do facing)
        sap = lay["sapato"]
        px, py = pe
        dx = 26 * facing
        if sap == "bico":  # Rafael: sapato de bico fino
            d.polygon([(px - 30, py - 8), (px + 30, py - 8), (px + 30 + dx, py + 16),
                       (px + 10 + dx, py + 26), (px - 30, py + 26)],
                      fill=_hx("#1F1A16"), outline=TRAÇO, width=5)
        elif sap == "salto":  # Dona Célia: salto baixo
            d.rounded_rectangle([px - 30, py - 10, px + 30, py + 22], radius=12,
                                fill=_hx("#2E7D4F"), outline=TRAÇO, width=5)
            d.rectangle([px + min(8, 20) * facing if facing > 0 else px + 20 * facing,
                         py + 20,
                         px + max(8, 20) * facing if facing > 0 else px + 8 * facing,
                         py + 40],
                        fill=_hx("#2E7D4F"), outline=TRAÇO, width=4)
        else:  # Luna: sapatilha
            d.rounded_rectangle([px - 30, py - 10, px + 32, py + 22], radius=14,
                                fill=_hx("#F2F2F2"), outline=TRAÇO, width=5)
            d.ellipse([px + 8 * facing - 8, py - 6, px + 8 * facing + 8, py + 6],
                      fill=_hx("#3A6EA5"), outline=TRAÇO, width=3)
        return pe

    # -- âncoras ---------------------------------------------------------------
    def ancoras(self, braco_f: float = 0.0, braco_t: float = 0.0,
                cotovelo_f: float = 0.0, cotovelo_t: float = 0.0
                ) -> dict[str, tuple[float, float, float]]:
        """Posição da palma em coordenadas do canvas do personagem (sem
        squash/escala/flip), para planejar onde prender um objeto sem
        renderizar: {"mao_f": (x, y, ang), "mao_t": (x, y, ang)}."""
        if not self.v2:
            out = {}
            for qual, ombro, ang in (("mao_f", (275, 380), braco_f),
                                     ("mao_t", (125, 380), braco_t)):
                u = _dir(ang)
                punho = _avancar(ombro, u, 285)
                palma = _avancar(punho, u, 20)
                out[qual] = (palma[0], palma[1], ang)
            return out
        out = {}
        for qual, ombro, ang, cot in (("mao_f", self.layout["ombro_f"], braco_f, cotovelo_f),
                                      ("mao_t", self.layout["ombro_t"], braco_t, cotovelo_t)):
            u = _dir(ang)
            cot_p = _avancar(ombro, u, self.layout["braco_sup"])
            u2 = _dir(ang + cot)
            punho = _avancar(cot_p, u2, self.layout["braco_ant"])
            palma = _avancar(punho, u2, 20)
            out[qual] = (palma[0], palma[1], ang + cot)
        return out

    def camada_mao(self, qual: str = "f") -> tuple[Image.Image, tuple[int, int]]:
        """Camada só com a mão (palma + dedos) da última composição, para
        colar POR CIMA do objeto segurado. Devolve (imagem, (x0, y0)) em
        coordenadas da imagem devolvida por compor(). O objeto se desenha
        entre o personagem e esta camada: a alça passa por trás dos dedos."""
        chave = "mao_f" if qual == "f" else "mao_t"
        punho, u, estado, lado = self._ultima_mao[chave]
        w, h = self._ultimo_tamanho
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        _desenhar_mao(d, punho, u, estado, self.pele, lado=lado)
        caixa = img.getbbox()
        if caixa is None:
            return img, (0, 0)
        return img.crop(caixa), (caixa[0], caixa[1])

    # -- pose -------------------------------------------------------------------
    def compor(self, *, expressao: str = "neutro", boca_estado: int = 0,
               falando: bool = False, piscar: bool = False,
               braco_f: float = 0.0, braco_t: float = 0.0,
               cabeca_tilt: float = 0.0, bob_y: float = 0.0,
               perna_f: float = 0.0, perna_t: float = 0.0,
               escala: float = 1.0, facing: int = 1,
               cotovelo_f: float = 0.0, cotovelo_t: float = 0.0,
               joelho_f: float = 0.0, joelho_t: float = 0.0,
               mao_f: str = "aberta", mao_t: str = "aberta",
               squash_x: float = 1.0, squash_y: float = 1.0,
               inclinacao: float = 0.0, dano: int = 0) -> Image.Image:
        """Compõe o personagem inteiro no canvas (400xALT, pés em y=ALT).

        Ângulos em graus a partir da vertical para baixo; positivo = para
        frente (direita, antes do flip). facing=-1 espelha (olha para a
        esquerda). Parâmetros novos (só valem no rig v2; no v1 são
        ignorados): cotovelo_f/t (dobra do cotovelo), joelho_f/t (dobra do
        joelho), mao_f/t ("aberta" | "fechada" | "segurando"),
        squash_x/squash_y (squash-and-stretch ao redor dos pés),
        inclinacao (inclina o corpo inteiro ao redor dos pés; ~80 = caído),
        dano (0–3, ferimentos progressivos no rosto e nos braços).
        As âncoras das mãos ficam em self.ultimas_ancoras."""
        if not self.v2:
            img = self._base_sem_bracos.copy() if self._base_sem_bracos is not None else Image.new("RGBA", (self.LARG, self.ALT), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            # Pernas vetoriais (quadril em y~660).
            self._desenhar_perna(d, (140, 660), perna_t, escuro=True)
            self._desenhar_perna(d, (240, 660), perna_f, escuro=False)
            # Braços vetoriais (ombros em y~380).
            self._desenhar_braco(d, (125, 380), braco_t, self.roupa, escuro=True)
            self._desenhar_braco(d, (275, 380), braco_f, self.roupa, escuro=False)
            # Cabeça com tilt ao redor do pescoço (200, 350) e bob vertical.
            cab = self.cabeca(expressao, boca_estado, piscar, falando=falando)
            if abs(cabeca_tilt) > 0.5:
                cab = cab.rotate(cabeca_tilt, resample=Image.BILINEAR, center=(180, 345))
            img.paste(cab, (20, int(round(bob_y))), cab)
            if escala != 1.0:
                nw, nh = int(self.LARG * escala), int(self.ALT * escala)
                img = img.resize((nw, nh), Image.BILINEAR)
            if facing < 0:
                img = img.transpose(Image.FLIP_LEFT_RIGHT)
            return img
        # --- v2 ---
        lay = self.layout
        dano = max(0, min(3, int(dano)))
        img = self._base_sem_bracos.copy() if self._base_sem_bracos is not None else Image.new("RGBA", (self.LARG, self.ALT), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Pernas (quadril do layout) — a de trás mais escura.
        self._perna_v2(d, lay["quadril_t"], perna_t, joelho_t, escuro=True, facing=facing)
        self._perna_v2(d, lay["quadril_f"], perna_f, joelho_f, escuro=False, facing=facing)
        # Saia (Dona Célia) por cima das pernas.
        if self._saia is not None:
            tx, ty = lay["torso_xy"]
            img.paste(self._saia, (tx, ty + lay["torso_tam"][1] - 40), self._saia)
            d = ImageDraw.Draw(img)
        # Braços — o de trás primeiro.
        punho_t, u_t, palma_t = self._braco_v2(d, lay["ombro_t"], braco_t, cotovelo_t,
                                               mao_t, escuro=True, lado=-1)
        punho_f, u_f, palma_f = self._braco_v2(d, lay["ombro_f"], braco_f, cotovelo_f,
                                               mao_f, escuro=False, lado=1)
        # Hematomas nos antebraços.
        _ferimento_braco(d, punho_t, u_t, dano)
        _ferimento_braco(d, punho_f, u_f, dano)
        # Cabeça com tilt ao redor do pescoço e bob vertical.
        tam_cab = lay["cabeca_tam"]
        cab = self.cabeca(expressao, boca_estado, piscar, falando=falando, dano=dano)
        if tam_cab != 400:
            cab = cab.resize((tam_cab, tam_cab), Image.BILINEAR)
        pescoco = (tam_cab / 2.0, tam_cab * 345.0 / 400.0)
        if abs(cabeca_tilt) > 0.5:
            cab = cab.rotate(cabeca_tilt, resample=Image.BILINEAR, center=pescoco)
        hx, hy = lay["cabeca_xy"]
        img.paste(cab, (hx, hy + int(lay.get("cabeca_dy", 0)) + int(round(bob_y))), cab)
        # --- transformações: squash (pés fixos) -> escala -> inclinação -> flip ---
        W, H = self.LARG, self.ALT
        anc = {"mao_f": (palma_f[0], palma_f[1], braco_f + cotovelo_f),
               "mao_t": (palma_t[0], palma_t[1], braco_t + cotovelo_t)}
        maos = {"mao_f": (punho_f, u_f, mao_f, 1),
                "mao_t": (punho_t, u_t, mao_t, -1)}
        if squash_x != 1.0 or squash_y != 1.0:
            nw, nh = int(W * squash_x), int(H * squash_y)
            red = img.resize((nw, nh), Image.BILINEAR)
            nova = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            nova.paste(red, ((W - nw) // 2, H - nh), red)
            img = nova
            for k in anc:
                x, y, a = anc[k]
                anc[k] = (W / 2.0 + (x - W / 2.0) * squash_x, H + (y - H) * squash_y, a)
            for k in maos:
                p, u, e, l = maos[k]
                maos[k] = ((W / 2.0 + (p[0] - W / 2.0) * squash_x, H + (p[1] - H) * squash_y), u, e, l)
        if escala != 1.0:
            nw, nh = int(W * escala), int(H * escala)
            img = img.resize((nw, nh), Image.BILINEAR)
            W, H = nw, nh
            for k in anc:
                x, y, a = anc[k]
                anc[k] = (x * escala, y * escala, a)
            for k in maos:
                p, u, e, l = maos[k]
                maos[k] = ((p[0] * escala, p[1] * escala), u, e, l)
        if abs(inclinacao) > 0.5:
            # Rotação afim exata ao redor dos pés, com a caixa calculada
            # sobre o conteúdo rodado. (O rotate(expand=True) do PIL usa
            # o centro da imagem para a translação e CORTA o conteúdo
            # quando o pivô não é o centro — por isso o afim manual.)
            th = math.radians(inclinacao)
            cos_t, sin_t = math.cos(th), math.sin(th)
            cx_pes, cy_pes = W / 2.0, float(H)
            caixa0 = img.getbbox() or (0, 0, W, H)
            cantos = [(caixa0[0], caixa0[1]), (caixa0[2], caixa0[1]),
                      (caixa0[2], caixa0[3]), (caixa0[0], caixa0[3])]
            rot = []
            for (x, y) in cantos:
                dx, dy = x - cx_pes, y - cy_pes
                rot.append((cx_pes + dx * cos_t - dy * sin_t,
                            cy_pes + dx * sin_t + dy * cos_t))
            min_x = min(p[0] for p in rot)
            min_y = min(p[1] for p in rot)
            max_x = max(p[0] for p in rot)
            max_y = max(p[1] for p in rot)
            nw = max(1, int(math.ceil(max_x - min_x)))
            nh = max(1, int(math.ceil(max_y - min_y)))
            ccx = cx_pes + cos_t * (min_x - cx_pes) + sin_t * (min_y - cy_pes)
            ccy = cy_pes - sin_t * (min_x - cx_pes) + cos_t * (min_y - cy_pes)
            img = img.transform((nw, nh), Image.AFFINE,
                                (cos_t, sin_t, ccx, -sin_t, cos_t, ccy),
                                resample=Image.BILINEAR, fillcolor=(0, 0, 0, 0))
            for k in anc:
                x, y, a = anc[k]
                dx, dy = x - cx_pes, y - cy_pes
                anc[k] = (cx_pes + dx * cos_t - dy * sin_t - min_x,
                          cy_pes + dx * sin_t + dy * cos_t - min_y, a + inclinacao)
            for k in maos:
                p, u, e, l = maos[k]
                dx, dy = p[0] - cx_pes, p[1] - cy_pes
                p2 = (cx_pes + dx * cos_t - dy * sin_t - min_x,
                      cy_pes + dx * sin_t + dy * cos_t - min_y)
                a2 = math.degrees(math.atan2(u[0], u[1])) + inclinacao
                maos[k] = (p2, _dir(a2), e, l)
            W, H = img.size
        if facing < 0:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
            for k in anc:
                x, y, a = anc[k]
                anc[k] = (W - 1 - x, y, -a)
            for k in maos:
                p, u, e, l = maos[k]
                maos[k] = ((W - 1 - p[0], p[1]), (-u[0], u[1]), e, -l)
        self.ultimas_ancoras = anc
        self._ultima_mao = maos
        self._ultimo_tamanho = img.size
        return img


def piscar_em(t: float, personagem_id: str) -> bool:
    """Piscar determinístico: olhos fechados 0,12 s a cada 2,5–4,0 s (§6.4)."""
    seed = _seed_personagem(personagem_id)
    periodo = 2.5 + seed * 1.5
    fase = (t + seed * 7.0) % periodo
    return fase > periodo - 0.12


def bob_cabeca(t: float, personagem_id: str, amplitude: float = 3.0) -> float:
    """Balanço contínuo da cabeça sincronizado à fala (§2.1)."""
    seed = _seed_personagem(personagem_id)
    return amplitude * math.sin(2.0 * math.pi * (t / 2.4) + seed * 6.28)
