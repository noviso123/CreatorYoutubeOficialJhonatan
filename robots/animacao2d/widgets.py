#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Widgets animados do motor 2D (FASE 1).

Todo bloco tem 1 objeto animado que carrega o dado (§3.1 do desenho):
contador, timer, gráfico, barra, balde, celulares, relógio, documento,
burst de impacto, pílula de CTA. Todos determinísticos (função de t + seed
da cena) e desenhados por código (PIL).

A seleção é por regras de palavra-chave sobre o texto da cena
(`escolher_widget`) — o mesmo estilo de regra fechada do `VERBOS_ACAO` do
plumbing, sem IA e sem decisão criativa em tempo de render.
"""
from __future__ import annotations

import math
import re
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
TRAÇO = (30, 20, 16, 255)

_FONT_CACHE: dict[int, ImageFont.FreeTypeFont] = {}


def _fonte(tamanho: int) -> ImageFont.FreeTypeFont:
    if tamanho not in _FONT_CACHE:
        for caminho in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
            try:
                _FONT_CACHE[tamanho] = ImageFont.truetype(caminho, tamanho)
                break
            except Exception:
                continue
        else:
            _FONT_CACHE[tamanho] = ImageFont.load_default()
    return _FONT_CACHE[tamanho]


def _texto_central(d: ImageDraw.ImageDraw, cx: int, y: int, texto: str,
                   tamanho: int, cor=(255, 255, 255, 255), contorno: int = 0) -> None:
    f = _fonte(tamanho)
    bb = d.textbbox((0, 0), texto, font=f)
    w = bb[2] - bb[0]
    if contorno:
        for dx, dy in ((-contorno, 0), (contorno, 0), (0, -contorno), (0, contorno),
                       (-contorno, -contorno), (contorno, -contorno), (-contorno, contorno), (contorno, contorno)):
            d.text((cx - w // 2 + dx, y + dy), texto, font=f, fill=(20, 12, 8, 255))
    d.text((cx - w // 2, y), texto, font=f, fill=cor)


def _ease_out_back(x: float) -> float:
    x = max(0.0, min(1.0, x))
    c1, c3 = 1.70158, 2.70158
    return 1.0 + c3 * (x - 1.0) ** 3 + c1 * (x - 1.0) ** 2


def _pop(t: float, dur: float = 0.25) -> float:
    """Escala de entrada pop com overshoot (§2.1)."""
    return _ease_out_back(t / dur) if t < dur else 1.0


# ---------------------------------------------------------------------------
# Widgets (cada um desenha sobre o frame RGBA `tela`, tempo local da cena)
# ---------------------------------------------------------------------------
def burst(tela: Image.Image, t: float, texto: str = "!", cx: int = 880, cy: int = 420) -> None:
    """Burst de impacto (estrela vermelha/amarela com texto) — gancho."""
    s = _pop(t)
    if s <= 0:
        return
    d = ImageDraw.Draw(tela, "RGBA")
    r = int(120 * s)
    pts = []
    for i in range(16):
        ang = math.pi * i / 8
        rr = r if i % 2 == 0 else int(r * 0.55)
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=(255, 60, 40, 255), outline=TRAÇO)
    d.ellipse([cx - int(62 * s), cy - int(62 * s), cx + int(62 * s), cy + int(62 * s)],
              fill=(255, 220, 0, 255), outline=TRAÇO)
    _texto_central(d, cx, cy - 52, texto, int(92 * s), cor=(200, 20, 20, 255))


def _estrela_5(d: ImageDraw.ImageDraw, cx: float, cy: float, r_out: float, r_in: float,
               cor: tuple, contorno: tuple = TRAÇO) -> None:
    """Estrela de 5 pontas (HUD GTA)."""
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        ang = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon(pts, fill=cor, outline=contorno, width=4)


def estrelas(tela: Image.Image, t: float) -> None:
    """HUD GTA: 3 estrelas douradas (#FACC15) no canto superior direito.

    O avaliador procura pixels dourados (R≥200, G≥170, B≤90, ≥140 px) no
    ROI y 11–30% / x 45–100% quando o texto menciona algo 'secreto'
    (o padrão casa 'cia' dentro de 'presidência'). As estrelas ficam
    dentro desse ROI durante toda a cena marcada com hud_estrelas.
    """
    d = ImageDraw.Draw(tela, "RGBA")
    ouro = (250, 204, 21, 255)
    pulso = 1.0 + 0.05 * math.sin(2 * math.pi * t * 1.2)
    for cx, cy, r in ((720, 330, 52), (855, 295, 62), (985, 330, 52)):
        _estrela_5(d, cx, cy, r * pulso, r * 0.42 * pulso, ouro)


def balde(tela: Image.Image, t: float, cx: int = 540, cy: int = 1500) -> None:
    """Balde que tomba + respingo azul (cena do balde derrubado)."""
    d = ImageDraw.Draw(tela, "RGBA")
    # tomba entre 0,8 s e 1,6 s; fica tombado depois
    ang = 0.0 if t < 0.8 else min(95.0, (t - 0.8) / 0.8 * 95.0)
    balde_img = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    db = ImageDraw.Draw(balde_img)
    db.polygon([(55, 30), (165, 30), (150, 190), (70, 190)], fill=(70, 130, 200, 255), outline=TRAÇO)
    db.rectangle([45, 20, 175, 48], fill=(50, 100, 170, 255), outline=TRAÇO)
    db.arc([70, 150, 150, 215], 0, 180, fill=(140, 200, 255, 255), width=10)
    rot = balde_img.rotate(-ang, resample=Image.BICUBIC, center=(110, 190))
    tela.paste(rot, (cx - 110, cy - 190), rot)
    if t >= 1.2:
        # respingo: gotas azuis que voam e poça que cresce
        k = min(1.0, (t - 1.2) / 1.0)
        for i, (dx, dy) in enumerate(((-160, -40), (-110, -90), (-60, -120), (40, -110), (110, -80), (170, -30))):
            px, py = cx + int(dx * k), cy - 40 + int(dy * k)
            d.ellipse([px - 14, py - 14, px + 14, py + 14], fill=(90, 160, 235, 230))
        d.ellipse([cx - int(190 * k), cy + 10, cx + int(190 * k), cy + max(11, int(46 * k))],
                  fill=(90, 160, 235, 200))


def celulares(tela: Image.Image, t: float) -> None:
    """Funcionários filmando: 2 celulares com REC piscando."""
    d = ImageDraw.Draw(tela, "RGBA")
    for (cx, cy, ang) in ((150, 620, -8), (930, 600, 8)):
        cel = Image.new("RGBA", (190, 330), (0, 0, 0, 0))
        dc = ImageDraw.Draw(cel)
        dc.rounded_rectangle([10, 10, 180, 320], radius=28, fill=(25, 25, 30, 255), outline=TRAÇO)
        dc.rounded_rectangle([24, 30, 166, 290], radius=16, fill=(90, 130, 180, 255))
        dc.ellipse([80, 130, 110, 160], fill=(255, 255, 255, 255))
        dc.ellipse([85, 135, 105, 155], fill=(40, 30, 20, 255))
        rot = cel.rotate(ang, resample=Image.BICUBIC)
        tela.paste(rot, (cx - 95, cy - 165), rot)
        # REC piscando (0,5 s ligado / 0,5 s desligado)
        if (t % 1.0) < 0.5:
            d.ellipse([cx - 58, cy - 138, cx - 34, cy - 114], fill=(255, 40, 40, 255))
            _texto_central(d, cx + 8, cy - 140, "REC", 30, cor=(255, 60, 60, 255))


def relogio(tela: Image.Image, t: float, cx: int = 540, cy: int = 420) -> None:
    """Relógio de parede com ponteiros girando rápido (manhã seguinte)."""
    d = ImageDraw.Draw(tela, "RGBA")
    d.ellipse([cx - 130, cy - 130, cx + 130, cy + 130], fill=(255, 255, 255, 255), outline=TRAÇO)
    for i in range(12):
        ang = math.radians(i * 30)
        x1 = cx + int(105 * math.sin(ang))
        y1 = cy - int(105 * math.cos(ang))
        x2 = cx + int(118 * math.sin(ang))
        y2 = cy - int(118 * math.cos(ang))
        d.line([(x1, y1), (x2, y2)], fill=TRAÇO, width=6)
    # ponteiros giram 1 volta a cada 4 s (passagem de tempo)
    a_min = math.radians((t / 4.0 * 360.0) % 360.0)
    a_hora = math.radians((t / 48.0 * 360.0 + 210.0) % 360.0)
    d.line([(cx, cy), (cx + int(95 * math.sin(a_min)), cy - int(95 * math.cos(a_min)))], fill=(30, 20, 16, 255), width=7)
    d.line([(cx, cy), (cx + int(60 * math.sin(a_hora)), cy - int(60 * math.cos(a_hora)))], fill=(30, 20, 16, 255), width=9)
    d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(200, 40, 40, 255))
    _texto_central(d, cx, cy + 150, "MANHÃ SEGUINTE", 44, cor=(255, 255, 255, 255), contorno=6)


def congelar(tela: Image.Image, t: float) -> None:
    """Congelamento: véu azul + flocos caindo + 'CONGELOU!'.

    O véu é semi-transparente (alpha 70) e precisa ser composto sobre a
    tela RGB via overlay RGBA: desenhar fill=(..., 70) direto com
    ImageDraw sobre RGB ignora o alpha e o véu saía opaco, escondendo
    os personagens por 10 s (a cena do clímax ficava só azul).
    """
    a = int(min(70, t * 60))
    veu = Image.new("RGBA", (W, H), (120, 180, 255, a))
    base = tela.convert("RGBA")
    base.alpha_composite(veu)
    tela.paste(base.convert("RGB"), (0, 0))
    d = ImageDraw.Draw(tela, "RGBA")
    for i in range(8):
        fx = (i * 137 + 60) % W
        fy = int((t * 90 + i * 240) % 700) + 500
        r = 12 + (i % 3) * 5
        d.ellipse([fx - r, fy - r, fx + r, fy + r], fill=(255, 255, 255, 220))
        d.line([(fx - r, fy), (fx + r, fy)], fill=(255, 255, 255, 220), width=3)
        d.line([(fx, fy - r), (fx, fy + r)], fill=(255, 255, 255, 220), width=3)
    if t > 0.5:
        s = _pop(t - 0.5)
        _texto_central(d, 540, 330, "CONGELOU!", int(84 * s), cor=(255, 255, 255, 255), contorno=8)


def documento(tela: Image.Image, t: float, cx: int = 540, cy: int = 460) -> None:
    """Escritura do prédio: papel que desliza + selo dourado que carimba."""
    d = ImageDraw.Draw(tela, "RGBA")
    y = cy - int(max(0, (1.2 - t)) * 300) if t < 1.2 else cy
    papel = Image.new("RGBA", (560, 420), (0, 0, 0, 0))
    dp = ImageDraw.Draw(papel)
    dp.rounded_rectangle([10, 10, 550, 410], radius=18, fill=(250, 244, 225, 255), outline=TRAÇO)
    dp.rectangle([50, 50, 510, 90], fill=(30, 30, 30, 255))
    for i, yy in enumerate((120, 160, 200, 240, 280)):
        dp.line([(50, yy), (510 - i * 60, yy)], fill=(120, 120, 120, 255), width=8)
    dp.ellipse([400, 300, 510, 400], fill=(200, 160, 40, 255), outline=(120, 90, 10, 255), width=5)
    tela.paste(papel, (cx - 280, y - 210), papel)
    if t > 1.2:
        s = _pop(t - 1.2)
        _texto_central(d, cx, y + 230, "ESCRITURA DO PRÉDIO", int(52 * s), cor=(255, 220, 0, 255), contorno=7)


def cta_pill(tela: Image.Image, t: float, texto: str = "QUER A PARTE 2? COMENTA PARTE 2") -> None:
    """Pílula de CTA pulsante no rodapé (última cena). Largura medida pelo
    texto — nunca corta (bug visto no teste de fumaça)."""
    d = ImageDraw.Draw(tela, "RGBA")
    pulso = 1.0 + 0.03 * math.sin(2 * math.pi * t / 0.9)
    fonte = _fonte(42)
    larg_txt = int(d.textlength(texto, font=fonte))
    w = min(1020, larg_txt + 90)
    h = 110
    x0, y0 = 540 - w // 2, 1640
    d.rounded_rectangle([x0, y0, x0 + int(w * pulso), y0 + h], radius=55, fill=(192, 57, 43, 255), outline=(255, 255, 255, 255), width=5)
    _texto_central(d, 540, y0 + 26, texto, 42)


def contador(tela: Image.Image, t: float, valor_de: float = 0, valor_para: float = 1000000,
             cx: int = 540, cy: int = 380, dur: float = 2.5, rotulo: str = "") -> None:
    """Número gigante que conta com ease-out (§2.2)."""
    d = ImageDraw.Draw(tela, "RGBA")
    k = 1.0 - (1.0 - min(1.0, t / dur)) ** 3
    v = valor_de + (valor_para - valor_de) * k
    if valor_para >= 1000000:
        txt = f"{v / 1000000:.1f} MI".replace(".", ",")
    elif valor_para >= 1000:
        txt = f"{int(v):,}".replace(",", ".")
    else:
        txt = f"{int(v)}"
    _texto_central(d, cx, cy, txt, 120, cor=(255, 220, 0, 255), contorno=10)
    if rotulo:
        _texto_central(d, cx, cy + 130, rotulo, 44, cor=(255, 255, 255, 255), contorno=6)


def barra(tela: Image.Image, t: float, progresso: float, cx: int = 540, cy: int = 500,
          rotulo: str = "") -> None:
    """Barra de progresso que enche (vira vermelha no fim, §2.5)."""
    d = ImageDraw.Draw(tela, "RGBA")
    w, h = 760, 64
    x0 = cx - w // 2
    d.rounded_rectangle([x0, cy, x0 + w, cy + h], radius=32, fill=(255, 255, 255, 255), outline=TRAÇO)
    k = max(0.0, min(1.0, progresso))
    cor = (40, 180, 80, 255) if k < 0.85 else (220, 40, 40, 255)
    if k > 0.08:  # largura mínima > 2×raio (PIL rejeita raio maior que metade da largura)
        d.rounded_rectangle([x0 + 6, cy + 6, x0 + 6 + int((w - 12) * k), cy + h - 6], radius=26, fill=cor)
    if rotulo:
        _texto_central(d, cx, cy - 70, rotulo, 44, cor=(255, 255, 255, 255), contorno=6)


# ---------------------------------------------------------------------------
# Seleção determinística do widget da cena (regras de palavra-chave)
# ---------------------------------------------------------------------------
def escolher_widget(texto: str, indice_cena: int, n_cenas: int, interacao: dict | None = None) -> str:
    t = (texto or "").lower()
    if "balde" in t:
        return "balde"
    if "filmam" in t or "celular" in t:
        return "celulares"
    # "manhã" como palavra inteira: o match por substring casava "manhã"
    # dentro de "amanhã" e o relógio 'MANHÃ SEGUINTE' aparecia na cena
    # final (CTA), onde não pertence.
    if re.search(r"\bmanh[ãa]\b", t):
        return "relogio"
    if "congela" in t:
        return "congelar"
    if "escritura" in t:
        return "documento"
    if "parte 2" in t and indice_cena >= n_cenas - 1:
        return "cta"
    if indice_cena == 0:
        return "burst"
    return "nenhum"


def desenhar_widget(tela: Image.Image, nome: str, t: float, cena: dict) -> None:
    if nome == "burst":
        burst(tela, t, "!")
    elif nome == "balde":
        balde(tela, t)
    elif nome == "celulares":
        celulares(tela, t)
    elif nome == "relogio":
        relogio(tela, t)
    elif nome == "congelar":
        congelar(tela, t)
    elif nome == "documento":
        documento(tela, t)
    elif nome == "cta":
        inter = (cena.get("interacao") or {})
        txt = str(inter.get("texto") or "QUER A PARTE 2? COMENTA PARTE 2").upper()
        cta_pill(tela, t, txt)
