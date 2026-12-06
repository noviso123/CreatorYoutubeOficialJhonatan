#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cenários do motor de animação 2D — CENÁRIOS ANIMADOS POR TEMPO (FASE 2).

O cenário agora é função do instante ``t``: o céu se move, o sol anda, a
chuva cai, o relâmpago pisca, o tornado gira, as plantas balançam, a luz
muda — nada de pano de fundo parado.

Contrato
--------
- ``obter_cenario(nome, variante=0, estado=None) -> CenarioAnimado``:
  objeto do cenário. ``estado`` carrega os parâmetros narrativos
  (``hora_dia``, ``modelo`` do carro, ``acao_carro``, ``clima`` do
  octógono, ...).
- ``CenarioAnimado.base()``: camadas ESTÁTICAS pré-renderizadas 1x
  (parede, chão, móveis, carroceria...).
- ``CenarioAnimado.frame(t)``: cópia da base + só as camadas MÓVEIS
  desenhadas para o instante ``t`` (céu, sol, nuvens, chuva, plantas,
  relógio, estrada...). Não re-renderiza o estático a cada frame.
- ``CenarioAnimado.primeiro_plano(tela, t, personagens, ancoras)``:
  overlays desenhados DEPOIS dos personagens (cinto de segurança,
  volante, mão no câmbio, poeira da batida...).
- ``CenarioAnimado.params(t)``: parâmetros do instante (velocidade, rpm,
  marcha, tremor, ...) para o render e para o áudio.
- ``renderizar_cenario(cenario, variante=0)`` (legado): quadro estático
  em t=0 — mantido para compatibilidade.

Regra D16 (auditoria do piloto drama): a cor da parede NÃO muda sozinha
entre cenas do mesmo cenário. A variante de paleta é estável por cenário
(o render usa um hash do nome); só muda com motivo narrativo explícito
(``variante_cenario`` ou ``hora_dia`` na cena).
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

W, H = 1080, 1920
TRAÇO = (30, 20, 16)

# Variantes de paleta por cenário. Estáveis por cenário (ver D16): a troca
# de variante só acontece por decisão narrativa explícita na cena.
PALETAS = {
    "escritorio_corporativo": [
        {"parede": "#E8D9B8", "parede2": "#D9C49A", "chao": "#8A6A44", "detalhe": "#7A1F2B"},
        {"parede": "#EFD9C0", "parede2": "#E0BE96", "chao": "#7A5A3A", "detalhe": "#3A6EA5"},
        {"parede": "#DCE8D0", "parede2": "#C2D4AE", "chao": "#6A5A44", "detalhe": "#2E7D4F"},
    ],
    "sala_presidencia": [
        {"parede": "#4A3A28", "parede2": "#3A2E20", "chao": "#5A4028", "detalhe": "#C9A227"},
        {"parede": "#3A2E3E", "parede2": "#2E2432", "chao": "#4A3428", "detalhe": "#C9A227"},
        {"parede": "#2E4038", "parede2": "#24332C", "chao": "#4A3A28", "detalhe": "#C9A227"},
    ],
    "generico": [
        {"parede": "#F2C94C", "parede2": "#E8B64C", "chao": "#8A6A44", "detalhe": "#C0392B"},
        {"parede": "#7FB3D5", "parede2": "#5A8FB5", "chao": "#6A5A44", "detalhe": "#F2C94C"},
        {"parede": "#E8A0B4", "parede2": "#D4889F", "chao": "#6A5A44", "detalhe": "#7A1F2B"},
    ],
}


def _hx(cor: str) -> tuple[int, int, int]:
    c = cor.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def _esc(cor: tuple) -> tuple:
    return (max(0, cor[0] - 40), max(0, cor[1] - 40), max(0, cor[2] - 40))


def _mistura(c1: tuple, c2: tuple, k: float) -> tuple:
    """Interpola duas cores (k=0 -> c1, k=1 -> c2)."""
    k = max(0.0, min(1.0, k))
    return tuple(int(round(a + (b - a) * k)) for a, b in zip(c1, c2))


def _rand(seed: int, i: int) -> float:
    """Pseudo-aleatório determinístico em [0, 1) — nada de random sem seed."""
    return (((seed * 2654435761) + (i * 40503) + 12345) % 100000) / 100000.0


def _gradiente_vertical(img: Image.Image, box: tuple, topo: tuple, base: tuple) -> None:
    """Preenche ``box`` com gradiente vertical topo -> base (1x, na base)."""
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    faixa = Image.new("RGB", (1, h))
    faixa.putdata([_mistura(topo, base, y / max(1, h - 1)) for y in range(h)])
    img.paste(faixa.resize((x1 - x0, h)), (x0, y0))


def _ceu_por_hora(hora: float) -> tuple[tuple, tuple, tuple]:
    """Cores do céu (topo, horizonte, sol) para a hora do dia (0-24)."""
    if 5.0 <= hora < 7.0:      # amanhecer
        return (110, 130, 190), (250, 180, 130), (255, 190, 90)
    if 7.0 <= hora < 11.0:     # manhã
        return (90, 160, 230), (180, 220, 245), (255, 240, 170)
    if 11.0 <= hora < 15.0:    # meio-dia
        return (60, 140, 225), (150, 205, 240), (255, 250, 200)
    if 15.0 <= hora < 17.5:    # tarde
        return (95, 165, 225), (200, 225, 240), (255, 235, 150)
    if 17.5 <= hora < 19.0:    # pôr do sol
        return (90, 70, 140), (255, 140, 80), (255, 120, 40)
    if 19.0 <= hora < 20.5:    # crepúsculo
        return (45, 45, 100), (180, 90, 90), (255, 110, 60)
    return (12, 16, 45), (35, 40, 80), (235, 235, 240)  # noite


def _pos_sol(hora: float, box: tuple) -> tuple[int, int]:
    """Posição do sol/lua na janela, seguindo o arco do dia."""
    x0, y0, x1, y1 = box
    frac = max(0.0, min(1.0, (hora - 5.0) / 14.0))  # 5h -> 19h
    x = int(x0 + (x1 - x0) * (0.12 + 0.76 * frac))
    y = int(y1 - (y1 - y0) * (0.15 + 0.65 * math.sin(math.pi * frac)))
    return x, y


def _mesclar(tela: Image.Image, fn) -> None:
    """Desenha ``fn(d)`` num overlay transparente e mescla de verdade na
    tela — o ImageDraw NÃO mescla alfa sozinho (ele substitui o pixel)."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fn(ImageDraw.Draw(ov, "RGBA"))
    tela.alpha_composite(ov)


def _desenhar_sol(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, cor: tuple,
                  t: float, raios: bool = True, tela: Image.Image | None = None) -> None:
    """Sol com raios girando lentamente + halo (mesclado de verdade)."""
    if tela is not None:
        _mesclar(tela, lambda dd: dd.ellipse(
            [cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18], fill=(*cor, 60)))
    else:
        d.ellipse([cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18],
                  fill=(*cor, 60) if len(cor) == 3 else cor)
    if raios:
        for i in range(12):
            ang = math.radians(i * 30 + t * 6.0)  # gira devagar
            x1 = cx + int(math.cos(ang) * (r + 8))
            y1 = cy + int(math.sin(ang) * (r + 8))
            x2 = cx + int(math.cos(ang) * (r + 34))
            y2 = cy + int(math.sin(ang) * (r + 34))
            d.line([(x1, y1), (x2, y2)], fill=cor, width=7)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=cor, outline=TRAÇO, width=4)


def _desenhar_nuvens(d: ImageDraw.ImageDraw, box: tuple, t: float, seed: int = 7,
                     velocidade: float = 14.0, cor: tuple = (255, 255, 255),
                     n: int = 5) -> None:
    """Nuvens deslizando pela janela — posição é função de t."""
    x0, y0, x1, y1 = box
    larg = x1 - x0
    for i in range(n):
        r0 = _rand(seed, i)
        vel = velocidade * (0.6 + 0.8 * r0)
        x = x0 - 160 + int((r0 * (larg + 320) + t * vel) % (larg + 320))
        y = int(y0 + 30 + _rand(seed, i + 50) * max(10, (y1 - y0) * 0.45))
        s = 26 + int(_rand(seed, i + 90) * 30)
        for dx, dy, rr in ((-34, 8, s), (0, -6, int(s * 1.25)), (36, 8, s)):
            d.ellipse([x + dx - rr, y + dy - rr, x + dx + rr, y + dy + rr], fill=cor)


def _desenhar_estrelas(d: ImageDraw.ImageDraw, box: tuple, t: float, seed: int = 11,
                       n: int = 26) -> None:
    """Estrelas cintilando (brilho = função de t, fase por estrela)."""
    x0, y0, x1, y1 = box
    for i in range(n):
        x = int(x0 + _rand(seed, i) * (x1 - x0))
        y = int(y0 + _rand(seed, i + 40) * (y1 - y0))
        brilho = 0.45 + 0.55 * abs(math.sin(t * 1.5 + i * 1.7))
        r = 2 + int(_rand(seed, i + 80) * 3)
        c = int(200 + 55 * brilho)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, int(c * 0.95)))


def _desenhar_chuva(d: ImageDraw.ImageDraw, box: tuple, t: float, seed: int = 21,
                    intensidade: int = 90, vento: float = 60.0) -> None:
    """Gotas caindo (y = função de t) + respingos no chão."""
    x0, y0, x1, y1 = box
    larg, alt = x1 - x0, y1 - y0
    vel_y = 1500.0
    for i in range(intensidade):
        r0 = _rand(seed, i)
        x = int(x0 + (r0 * larg + t * vento) % larg)
        y = int(y0 + ((_rand(seed, i + 100) * alt) + t * vel_y) % alt)
        d.line([(x, y), (x - 4, y + 34)], fill=(180, 205, 230), width=3)
    # respingos: anéis que nascem e somem no chão
    for i in range(14):
        fase = (t * 2.2 + _rand(seed, i + 200) * 3.0) % 1.0
        x = int(x0 + _rand(seed, i + 300) * larg)
        y = y1 - 8
        r = int(3 + fase * 16)
        d.ellipse([x - r, y - r // 3, x + r, y + r // 3],
                  outline=(200, 220, 240), width=2)


def _instantes_relampago(seed: int = 31) -> list[float]:
    """Instantes determinísticos dos relâmpagos numa cena de 12 s."""
    return [1.8 + _rand(seed, i) * 9.5 for i in range(3)]


def _flash_relampago(t: float, seed: int = 31) -> float:
    """Brilho do flash (0..1) no instante t — 0 fora dos relâmpagos."""
    for tr in _instantes_relampago(seed):
        dt = t - tr
        if 0.0 <= dt < 0.45:
            # duplo clarão: pico, queda, segundo pico menor
            if dt < 0.12:
                return 0.9
            if dt < 0.22:
                return 0.35
            if dt < 0.30:
                return 0.7
            return 0.7 * (1.0 - (dt - 0.30) / 0.15)
    return 0.0


def _desenhar_raio(d: ImageDraw.ImageDraw, box: tuple, t: float, seed: int = 31) -> None:
    """O raio em zigue-zague, visível só durante o flash."""
    if _flash_relampago(t, seed) < 0.3:
        return
    x0, y0, x1, y1 = box
    x = int(x0 + (x1 - x0) * (0.3 + 0.4 * _rand(seed, 999)))
    pts = [(x, y0)]
    y = y0
    i = 0
    while y < y1 - 40:
        y += 46
        x += int((_rand(seed, 500 + i) - 0.5) * 90)
        pts.append((x, y))
        i += 1
    d.line(pts, fill=(255, 250, 200), width=7)
    d.line(pts, fill=(255, 255, 255), width=3)


def _desenhar_tornado(d: ImageDraw.ImageDraw, cx: int, y_base: int, altura: int,
                      t: float, seed: int = 41) -> None:
    """Funil girando e balançando + detritos orbitando + poeira na base."""
    for k in range(14):
        frac = k / 13.0  # 0 = base, 1 = topo
        y = y_base - int(frac * altura)
        larg = int(26 + frac * 150 + 14 * math.sin(t * 2.6 + frac * 6.0))
        x = cx + int(46 * math.sin(t * 1.1 + frac * 3.0) * frac)
        cor = _mistura((90, 80, 75), (170, 165, 155), frac)
        d.ellipse([x - larg, y - 16, x + larg, y + 16], fill=cor, outline=(60, 55, 50), width=3)
    # detritos orbitando o funil
    for i in range(22):
        r0 = _rand(seed, i)
        ang = t * (2.0 + r0 * 2.5) + i * 1.3
        raio = 60 + r0 * 190
        y = y_base - int(40 + _rand(seed, i + 60) * 320)
        x = cx + int(math.cos(ang) * raio) + int(30 * math.sin(t * 1.1))
        tam = 4 + int(r0 * 8)
        d.rectangle([x, y, x + tam, y + tam // 2], fill=(70, 60, 50))
    # poeira na base
    for i in range(10):
        x = cx + int((_rand(seed, i + 90) - 0.5) * (320 + 60 * math.sin(t * 2.0 + i)))
        y = y_base - int(_rand(seed, i + 120) * 60)
        r = 14 + int(10 * abs(math.sin(t + i)))
        d.ellipse([x - r, y - r // 2, x + r, y + r // 2], fill=(150, 135, 115))


def _desenhar_agua(d: ImageDraw.ImageDraw, box: tuple, t: float, cor: tuple = (70, 130, 180)) -> None:
    """Água com ondas se movendo (linhas que deslizam com t)."""
    x0, y0, x1, y1 = box
    d.rectangle([x0, y0, x1, y1], fill=cor)
    for k in range(6):
        y = y0 + 14 + k * ((y1 - y0) // 6)
        fase = t * (1.2 + k * 0.25)
        pts = []
        for x in range(x0, x1 + 1, 24):
            pts.append((x, y + int(5 * math.sin(x * 0.02 + fase))))
        d.line(pts, fill=(200, 230, 245), width=3)


def _desenhar_arvore(d: ImageDraw.ImageDraw, x: int, y_chao: int, t: float,
                     fase: float = 0.0, escala: float = 1.0, vento: float = 1.0) -> None:
    """Árvore balançando com o vento — a copa inclina com sin(t)."""
    balanco = 10.0 * vento * math.sin(t * 1.3 + fase)
    tronco_h = int(150 * escala)
    d.polygon([(x - int(14 * escala), y_chao), (x + int(14 * escala), y_chao),
               (x + int(8 * escala), y_chao - tronco_h), (x - int(8 * escala), y_chao - tronco_h)],
              fill=(90, 60, 35), outline=TRAÇO, width=3)
    cx, cy = x + int(balanco), y_chao - tronco_h - int(70 * escala)
    r = int(95 * escala)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(45, 120, 60), outline=TRAÇO, width=4)
    d.ellipse([cx - r // 2, cy - r - 30, cx + r // 2, cy - r + 40], fill=(60, 145, 75))


def _relogio_parede(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, t: float,
                    hora_inicial: float = 9.0) -> None:
    """Relógio de parede com ponteiros ANDANDO (1 s de cena = 1 min)."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255), outline=TRAÇO, width=5)
    minutos = (hora_inicial * 60.0 + t) % 720.0
    ang_h = math.radians((minutos / 720.0) * 360.0 - 90.0)
    ang_m = math.radians(((minutos % 60.0) / 60.0) * 360.0 - 90.0)
    ang_s = math.radians(((t * 6.0) % 60.0) / 60.0 * 360.0 - 90.0)
    d.line([(cx, cy), (cx + int(math.cos(ang_h) * r * 0.5), cy + int(math.sin(ang_h) * r * 0.5))],
           fill=TRAÇO, width=6)
    d.line([(cx, cy), (cx + int(math.cos(ang_m) * r * 0.8), cy + int(math.sin(ang_m) * r * 0.8))],
           fill=TRAÇO, width=5)
    d.line([(cx, cy), (cx + int(math.cos(ang_s) * r * 0.85), cy + int(math.sin(ang_s) * r * 0.85))],
           fill=(200, 30, 30), width=3)
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=TRAÇO)


def _planta(d: ImageDraw.ImageDraw, x: int, y_chao: int, t: float = 0.0, fase: float = 0.0) -> None:
    """Planta em vaso com folhas BALANÇANDO (t=0: pose neutra, igual à antiga)."""
    balanco = 5.0 * math.sin(t * 1.1 + fase)
    d.polygon([(x - 45, y_chao - 30), (x + 45, y_chao - 30), (x + 30, y_chao + 55), (x - 30, y_chao + 55)],
              fill=(150, 60, 50), outline=TRAÇO, width=4)
    for ang, comp in ((-55, 150), (-25, 190), (0, 210), (25, 190), (55, 150)):
        x2 = x + int(math.sin(math.radians(ang)) * comp * 0.55) + int(balanco * (comp / 210.0))
        y2 = y_chao - 30 - int(math.cos(math.radians(ang)) * comp * 0.8)
        d.line([(x, y_chao - 30), (x2, y2)], fill=(40, 120, 60), width=14)


def _mesa(d: ImageDraw.ImageDraw, x0: int, y: int, x1: int, cor: tuple) -> None:
    d.rectangle([x0, y, x1, y + 26], fill=cor, outline=TRAÇO, width=5)
    d.rectangle([x0 + 20, y + 26, x0 + 44, y + 130], fill=_esc(cor), outline=TRAÇO, width=4)
    d.rectangle([x1 - 44, y + 26, x1 - 20, y + 130], fill=_esc(cor), outline=TRAÇO, width=4)


def _rodapé_neutro(d: ImageDraw.ImageDraw) -> None:
    """Faixa inferior neutra (dessaturada) — nunca dispara a borda colorida."""
    d.rectangle([0, H - 70, W, H], fill=(52, 44, 38))


def _janela(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, ceu: tuple,
            noite: bool = False) -> None:
    """Janela com skyline — versão estática legada (t=0)."""
    _janela_animada(d, x0, y0, x1, y1, t=0.0, hora_dia=10.0 if not noite else 22.0)


def _janela_animada(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int,
                    t: float, hora_dia: float = 10.0, ceu_fixo: tuple | None = None,
                    img: Image.Image | None = None) -> None:
    """Janela VIVA: céu em gradiente pela hora do dia, sol andando, nuvens
    deslizando, prédios com janelas acesas à noite, poeira de luz."""
    topo, base, cor_sol = _ceu_por_hora(hora_dia)
    if ceu_fixo is not None:
        topo, base = ceu_fixo, _mistura(ceu_fixo, (255, 255, 255), 0.35)
    noite = hora_dia < 5.5 or hora_dia >= 19.0
    # céu (gradiente desenhado em faixa e colado na janela)
    faixa = Image.new("RGB", (1, max(1, y1 - y0)))
    faixa.putdata([_mistura(topo, base, y / max(1, y1 - y0 - 1)) for y in range(max(1, y1 - y0))])
    if img is not None:
        img.paste(faixa.resize((x1 - x0, y1 - y0)), (x0, y0))
    else:
        d.rectangle([x0, y0, x1, y1], fill=base)
    if noite:
        _desenhar_estrelas(d, (x0, y0, x1, y1), t)
        lx, ly = _pos_sol(hora_dia, (x0, y0, x1, y1))
        d.ellipse([lx - 42, ly - 42, lx + 42, ly + 42], fill=(235, 235, 240), outline=TRAÇO, width=3)
        d.ellipse([lx - 28, ly - 12, lx - 8, ly + 8], fill=(200, 200, 210))
        d.ellipse([lx + 4, ly + 10, lx + 20, ly + 26], fill=(200, 200, 210))
    else:
        sx, sy = _pos_sol(hora_dia, (x0, y0, x1, y1))
        _desenhar_sol(d, sx, sy, 46, cor_sol, t, tela=img)
        _desenhar_nuvens(d, (x0, y0, x1, y1), t, seed=7)
    # skyline de prédios (estático) + janelas acesas à noite
    for i, bx in enumerate(range(x0 + 20, x1 - 60, 90)):
        bh = 120 + (i * 53) % 180
        d.rectangle([bx, y1 - bh, bx + 65, y1], fill=(60, 70, 95) if noite else (90, 110, 140))
        for wy in range(y1 - bh + 15, y1 - 10, 35):
            for wx in range(bx + 10, bx + 55, 22):
                if (wx + wy) % 3 == 0:
                    acesa = True if noite else (_rand(5, wx + wy) > 0.5)
                    if acesa:
                        d.rectangle([wx, wy, wx + 10, wy + 14], fill=(255, 220, 120))
    # esquadrias
    d.rectangle([x0, y0, x1, y1], outline=TRAÇO, width=8)
    d.line([(x0, (y0 + y1) // 2), (x1, (y0 + y1) // 2)], fill=TRAÇO, width=6)
    d.line([((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1)], fill=TRAÇO, width=6)


def _luz_viva(tela: Image.Image, t: float, intensidade: float = 14.0,
              quente: bool = True) -> None:
    """Luz ambiente que respira: véu quente/frio cuja opacidade varia com t."""
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    alfa = int(intensidade + 8.0 * math.sin(t * 0.5))
    cor = (255, 220, 150, max(0, alfa)) if quente else (170, 200, 255, max(0, alfa))
    d.rectangle([0, 0, W, H], fill=cor)
    tela.alpha_composite(overlay)


# ---------------------------------------------------------------------------
# Classe central: cenário animado por tempo
# ---------------------------------------------------------------------------
class CenarioAnimado:
    """Um cenário vivo: base estática 1x + camadas móveis por frame.

    ``estado`` (dict, opcional) carrega os parâmetros narrativos:
    ``hora_dia`` (0-24), ``modelo`` (carro), ``acao_carro``, ``clima``
    (octógono), ``vista`` (``interior``/``exterior`` no carro), etc.
    """

    def __init__(self, nome: str, variante: int = 0, estado: dict | None = None):
        self.nome = nome
        self.variante = variante
        self.estado = dict(estado or {})
        self.hora_dia = float(self.estado.get("hora_dia", 10.0))
        self._base: Image.Image | None = None

    # -- propriedades que o render consulta ---------------------------------
    @property
    def sentados(self) -> bool:
        """Personagens sentados (recorte meio-corpo) — só o carro."""
        return self.nome == "carro" and str(self.estado.get("vista", "interior")) == "interior"

    @property
    def assento_y(self) -> int | None:
        """Y da base da imagem recortada do personagem sentado (carro)."""
        return 1330 if self.sentados else None

    # -- base estática (1x) ---------------------------------------------------
    def base(self) -> Image.Image:
        if self._base is None:
            img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
            fn = getattr(self, f"_base_{self.nome}", None)
            if fn is None:
                fn = self._base_generico
            fn(ImageDraw.Draw(img, "RGBA"), img)
            _rodapé_neutro(ImageDraw.Draw(img, "RGBA"))
            self._base = img
        return self._base

    # -- frame no instante t --------------------------------------------------
    def frame(self, t: float) -> Image.Image:
        tela = self.base().copy()
        d = ImageDraw.Draw(tela, "RGBA")
        fn = getattr(self, f"_anim_{self.nome}", None)
        if fn is not None:
            fn(d, tela, t)
        else:
            self._anim_generico(d, tela, t)
        tremor = self.params(t).get("tremor", 0.0)
        if tremor and tremor > 0.4:
            dx = int(tremor * math.sin(t * 37.0))
            dy = int(tremor * 0.7 * math.sin(t * 29.0 + 1.0))
            tela = tela.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy),
                                  resample=Image.BILINEAR)
        return tela

    def params(self, t: float) -> dict:
        """Parâmetros do instante t (velocidade, rpm, tremor...) — o carro
        e o octógono sobrescrevem; os demais devolvem {}."""
        return {}

    def primeiro_plano(self, tela: Image.Image, t: float, personagens: list | None = None,
                       ancoras: dict | None = None) -> None:
        """Overlays DEPOIS dos personagens. Padrão: nada."""
        return None

    # -- genérico (fallback animado) ------------------------------------------
    def _base_generico(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        pal = PALETAS["generico"][self.variante % len(PALETAS["generico"])]
        parede, parede2, chao = _hx(pal["parede"]), _hx(pal["parede2"]), _hx(pal["chao"])
        _gradiente_vertical(img, (0, 0, W, 1250), parede, parede2)
        d.rectangle([0, 1250, W, H], fill=chao)
        d.ellipse([W // 2 - 330, 1230, W // 2 + 330, 1300], fill=_esc(chao))

    def _anim_generico(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        # sunburst girando devagar + sol subindo/descendo levemente
        cx, cy = W // 2, 700
        pal = PALETAS["generico"][self.variante % len(PALETAS["generico"])]
        parede2 = _hx(pal["parede2"])
        for i in range(12):
            ang = i * 30 + t * 4.0
            x2 = cx + int(math.cos(math.radians(ang)) * 1200)
            y2 = cy + int(math.sin(math.radians(ang)) * 1200)
            d.polygon([(cx, cy), (x2, y2),
                       (cx + int(math.cos(math.radians(ang + 15)) * 1200),
                        cy + int(math.sin(math.radians(ang + 15)) * 1200))], fill=parede2)
        _desenhar_sol(d, cx, cy + int(24 * math.sin(t * 0.4)), 150, (255, 245, 200), t, tela=tela)
        _desenhar_nuvens(d, (0, 120, W, 620), t, seed=3, velocidade=10.0)

    # -- escritório corporativo (piloto) --------------------------------------
    def _base_escritorio_corporativo(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        pal = PALETAS["escritorio_corporativo"][self.variante % len(PALETAS["escritorio_corporativo"])]
        parede, parede2, chao = _hx(pal["parede"]), _hx(pal["parede2"]), _hx(pal["chao"])
        img.paste(Image.new("RGB", (W, H), parede), (0, 0))
        d.rectangle([0, 0, W, 240], fill=parede2)
        d.rectangle([0, 240, W, 250], fill=TRAÇO)
        # porta de reunião (direita) + mesas ao fundo + chão
        d.rectangle([760, 300, 1010, 1080], fill=(120, 80, 50), outline=TRAÇO, width=8)
        d.rectangle([790, 330, 980, 1050], fill=(90, 60, 38), outline=TRAÇO, width=5)
        d.ellipse([930, 660, 960, 690], fill=(220, 180, 60))
        d.rectangle([790, 330, 980, 380], fill=(200, 170, 90))
        d.text((800, 338), "REUNIÃO", fill=(60, 40, 20))
        d.rectangle([0, 1080, W, H], fill=chao)
        for y in range(1120, H, 90):
            d.line([(0, y), (W, y)], fill=_esc(chao), width=4)
        _mesa(d, 90, 1150, 500, (110, 75, 45))
        d.rectangle([150, 1100, 230, 1150], fill=(200, 200, 200), outline=TRAÇO, width=4)
        d.rectangle([330, 1115, 420, 1150], fill=(255, 255, 255), outline=TRAÇO, width=4)
        _mesa(d, 620, 1150, 1000, (110, 75, 45))
        d.rectangle([680, 1100, 760, 1150], fill=(200, 200, 200), outline=TRAÇO, width=4)
        # vasos das plantas (folhas são camada móvel)
        for x, yc in ((80, 1500), (1010, 1560)):
            d.polygon([(x - 45, yc - 30), (x + 45, yc - 30), (x + 30, yc + 55), (x - 30, yc + 55)],
                      fill=(150, 60, 50), outline=TRAÇO, width=4)

    def _anim_escritorio_corporativo(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _janela_animada(d, 70, 300, 620, 900, t, hora_dia=self.hora_dia, img=tela)
        _relogio_parede(d, 700, 340, 40, t, hora_inicial=self.hora_dia)
        _planta(d, 80, 1500, t, fase=0.0)
        _planta(d, 1010, 1560, t, fase=1.4)
        _luz_viva(tela, t, intensidade=10.0, quente=True)
        # poeira flutuando na luz da janela
        for i in range(8):
            x = int(120 + _rand(9, i) * 420 + 14 * math.sin(t * 0.6 + i * 2.0))
            y = int(340 + _rand(9, i + 20) * 480 + 10 * math.cos(t * 0.5 + i))
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 240, 200, 130))

    # -- sala da presidência (piloto) ------------------------------------------
    def _base_sala_presidencia(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        pal = PALETAS["sala_presidencia"][self.variante % len(PALETAS["sala_presidencia"])]
        parede, parede2, chao = _hx(pal["parede"]), _hx(pal["parede2"]), _hx(pal["chao"])
        dourado = _hx(pal["detalhe"])
        img.paste(Image.new("RGB", (W, H), parede), (0, 0))
        for x in range(0, W, 180):
            d.rectangle([x + 8, 0, x + 172, 1060], outline=parede2, width=6)
        d.rectangle([0, 0, W, 90], fill=parede2)
        # quadro + mesa + cadeira + tapete + luminária
        d.rectangle([90, 220, 420, 560], fill=dourado, outline=(20, 12, 8), width=8)
        d.rectangle([115, 245, 395, 535], fill=(70, 100, 130))
        d.polygon([(255, 280), (180, 480), (330, 480)], fill=(40, 70, 50))
        d.rectangle([0, 1080, W, H], fill=chao)
        for y in range(1120, H, 90):
            d.line([(0, y), (W, y)], fill=_esc(chao), width=4)
        d.ellipse([330, 1240, 750, 1330], fill=(120, 30, 35))
        _mesa(d, 180, 1180, 900, (70, 45, 25))
        d.rectangle([240, 1130, 340, 1180], fill=(240, 240, 240), outline=TRAÇO, width=4)
        d.rectangle([700, 1130, 800, 1180], fill=(40, 40, 40), outline=TRAÇO, width=4)
        d.rounded_rectangle([420, 950, 660, 1180], radius=40, fill=(60, 25, 25),
                            outline=(20, 12, 8), width=6)
        d.rounded_rectangle([440, 970, 640, 1080], radius=30, fill=(90, 35, 35))
        d.polygon([(120, 1180), (170, 1080), (220, 1180)], fill=(30, 90, 60))
        d.polygon([(90 - 45, 1560 - 30), (90 + 45, 1560 - 30), (90 + 30, 1560 + 55), (90 - 30, 1560 + 55)],
                  fill=(150, 60, 50), outline=TRAÇO, width=4)

    def _anim_sala_presidencia(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _janela_animada(d, 640, 220, 1000, 700, t, hora_dia=self.hora_dia, img=tela)
        # sol do quadro: brilha e desce levemente com a hora
        d.ellipse([330, 270, 380, 320], fill=(255, 220, 120), outline=TRAÇO, width=3)
        # luminária: brilho pulsando devagar
        brilho = 200 + int(40 * math.sin(t * 0.8))
        d.ellipse([135, 1040, 205, 1090], fill=(255, brilho, 120), outline=TRAÇO, width=4)
        d.ellipse([120, 1030, 220, 1100], outline=(255, 220, 120, 60), width=6)
        _planta(d, 90, 1560, t, fase=0.7)
        _luz_viva(tela, t, intensidade=12.0, quente=True)

    # -- externos: dia / pôr do sol / noite ------------------------------------
    def _base_dia(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        _gradiente_vertical(img, (0, 0, W, 1250), (90, 160, 230), (180, 220, 245))
        d.rectangle([0, 1250, W, H], fill=(90, 140, 70))
        d.rectangle([0, 1250, W, 1290], fill=(70, 115, 55))
        # montanhas ao fundo + lago
        d.polygon([(0, 1250), (220, 950), (430, 1250)], fill=(90, 120, 110))
        d.polygon([(380, 1250), (640, 900), (900, 1250)], fill=(75, 105, 100))
        d.ellipse([80, 1380, 1000, 1560], fill=(70, 130, 180))

    def _anim_dia(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        hora = self.hora_dia + t / 60.0  # o dia avança 1 min por segundo de cena
        topo, base, cor_sol = _ceu_por_hora(hora)
        _gradiente_vertical(tela, (0, 0, W, 1250), topo, base)
        # montanhas (o gradiente cobre a base: redesenha por cima)
        d.polygon([(0, 1250), (220, 950), (430, 1250)], fill=(90, 120, 110))
        d.polygon([(380, 1250), (640, 900), (900, 1250)], fill=(75, 105, 100))
        sx, sy = _pos_sol(hora, (60, 120, 1020, 1100))
        _desenhar_sol(d, sx, sy, 70, cor_sol, t, tela=tela)
        _desenhar_nuvens(d, (0, 100, W, 800), t, seed=7, velocidade=16.0)
        _desenhar_arvore(d, 150, 1400, t, fase=0.0)
        _desenhar_arvore(d, 930, 1420, t, fase=2.1, escala=0.85)
        _desenhar_agua(d, (80, 1380, 1000, 1560), t)
        # grama balançando
        for i in range(24):
            x = int(40 + _rand(13, i) * 1000)
            h = 26 + int(_rand(13, i + 30) * 22)
            dx = int(6 * math.sin(t * 1.6 + i))
            d.line([(x, 1700), (x + dx, 1700 - h)], fill=(60, 130, 60), width=5)

    def _base_por_do_sol(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        d.rectangle([0, 1250, W, H], fill=(60, 45, 60))
        d.polygon([(0, 1250), (300, 980), (620, 1250)], fill=(50, 35, 70))
        d.polygon([(520, 1250), (780, 940), (1080, 1250)], fill=(45, 32, 66))

    def _anim_por_do_sol(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        # o sol DESCE e o céu muda de cor ao longo da cena (transição de hora)
        dur = float(self.estado.get("duracao_cena", 10.0))
        k = max(0.0, min(1.0, t / max(1.0, dur)))
        topo = _mistura((120, 90, 160), (40, 30, 80), k)
        base = _mistura((255, 160, 90), (200, 80, 90), k)
        _gradiente_vertical(tela, (0, 0, W, 1250), topo, base)
        # montanhas (o gradiente cobre a base: redesenha por cima)
        d.polygon([(0, 1250), (300, 980), (620, 1250)], fill=(50, 35, 70))
        d.polygon([(520, 1250), (780, 940), (1080, 1250)], fill=(45, 32, 66))
        sx = 540 + int(120 * k)
        sy = int(760 - 560 * k)  # desce até o horizonte
        _desenhar_sol(d, sx, sy, 90, (255, 130, 50), t, tela=tela)
        # nuvens tingidas de laranja, deslizando
        _desenhar_nuvens(d, (0, 200, W, 900), t, seed=17, velocidade=10.0,
                         cor=(255, 180, 140), n=4)
        # reflexo do sol no chão (faixa que alonga conforme o sol desce)
        _mesclar(tela, lambda dd: dd.polygon(
            [(sx - 60, 1250), (sx + 60, 1250), (sx + 200, 1560), (sx - 200, 1560)],
            fill=(255, 150, 70, 90)))
        _desenhar_arvore(d, 170, 1400, t, fase=0.5)
        _desenhar_arvore(d, 920, 1410, t, fase=2.6, escala=0.9)

    def _base_noite(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        img.paste(Image.new("RGB", (W, H), (12, 16, 45)), (0, 0))
        d.rectangle([0, 1250, W, H], fill=(20, 28, 40))
        for i, bx in enumerate(range(40, W - 100, 130)):
            bh = 200 + (i * 71) % 260
            d.rectangle([bx, 1250 - bh, bx + 95, 1250], fill=(25, 30, 55))

    def _anim_noite(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _desenhar_estrelas(d, (0, 40, W, 1150), t, seed=11, n=40)
        # lua deslizando devagar pelo céu
        lx = 830 + int(t * 6.0)
        d.ellipse([lx, 180, lx + 120, 300], fill=(235, 235, 240), outline=TRAÇO, width=3)
        d.ellipse([lx + 30, 210, lx + 55, 235], fill=(200, 200, 210))
        d.ellipse([lx + 70, 250, lx + 90, 270], fill=(200, 200, 210))
        # estrela cadente a cada ~4 s (risco que atravessa o céu)
        fase_cad = (t % 4.0)
        if fase_cad < 0.7:
            cx0 = int(200 + 700 * (1.0 - fase_cad / 0.7))
            cy0 = int(150 + 260 * (fase_cad / 0.7))
            d.line([(cx0, cy0), (cx0 + 90, cy0 - 45)], fill=(255, 255, 220), width=5)
            d.line([(cx0, cy0), (cx0 + 55, cy0 - 28)], fill=(255, 255, 255), width=3)
        # nuvens escuras deslizando na frente das estrelas
        _desenhar_nuvens(d, (0, 80, W, 500), t, seed=13, velocidade=12.0,
                         cor=(30, 34, 60), n=3)
        # janelas dos prédios acendendo/apagando com t
        for i, bx in enumerate(range(40, W - 100, 130)):
            bh = 200 + (i * 71) % 260
            for wy in range(1250 - bh + 20, 1240, 45):
                for wx in range(bx + 12, bx + 85, 28):
                    if (wx * 7 + wy * 3 + int(t * 2)) % 5 == 0:
                        d.rectangle([wx, wy, wx + 12, wy + 16], fill=(255, 220, 120))
        _desenhar_arvore(d, 150, 1400, t, fase=1.0)
        # vagalume
        fx = int(540 + 260 * math.sin(t * 0.7))
        fy = int(1500 + 60 * math.sin(t * 1.3))
        brilho = 150 + int(105 * abs(math.sin(t * 2.0)))
        d.ellipse([fx - 8, fy - 8, fx + 8, fy + 8], fill=(200, 255, 120, brilho))

    # -- chuva / tempestade / tornado -------------------------------------------
    def _base_chuva(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        _gradiente_vertical(img, (0, 0, W, 1250), (70, 80, 95), (120, 130, 145))
        d.rectangle([0, 1250, W, H], fill=(60, 68, 75))
        d.rectangle([0, 1250, W, 1290], fill=(50, 58, 65))
        d.polygon([(0, 1250), (260, 1000), (520, 1250)], fill=(60, 70, 85))

    def _anim_chuva(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _desenhar_nuvens(d, (0, 60, W, 500), t, seed=23, velocidade=30.0,
                         cor=(90, 95, 110), n=6)
        _desenhar_chuva(d, (0, 200, W, 1750), t, intensidade=110, vento=50.0)
        # chão molhado: reflexos que tremem
        for i in range(10):
            x = int(80 + _rand(27, i) * 920)
            y = int(1330 + _rand(27, i + 40) * 380)
            larg = 40 + int(20 * math.sin(t * 2.0 + i))
            d.ellipse([x - larg, y - 6, x + larg, y + 6], fill=(150, 165, 180, 70))
        _desenhar_arvore(d, 160, 1400, t, fase=0.3, vento=1.6)
        _desenhar_arvore(d, 920, 1410, t, fase=1.9, vento=1.6)

    def _base_tempestade(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        _gradiente_vertical(img, (0, 0, W, 1250), (35, 38, 55), (70, 72, 90))
        d.rectangle([0, 1250, W, H], fill=(45, 48, 58))
        d.polygon([(0, 1250), (300, 980), (640, 1250)], fill=(40, 42, 60))

    def _anim_tempestade(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        flash = _flash_relampago(t)
        if flash > 0:
            véu = Image.new("RGBA", (W, H), (255, 250, 220, int(90 * flash)))
            tela.alpha_composite(véu)
        _desenhar_nuvens(d, (0, 40, W, 480), t, seed=29, velocidade=55.0,
                         cor=(55, 58, 75), n=7)
        _desenhar_raio(d, (0, 0, W, 1200), t)
        _desenhar_chuva(d, (0, 200, W, 1750), t, intensidade=150, vento=140.0)
        # árvores vergando com o vento
        _desenhar_arvore(d, 160, 1400, t, fase=0.0, vento=2.6)
        _desenhar_arvore(d, 920, 1410, t, fase=1.2, vento=2.6)

    def _base_tornado(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        _gradiente_vertical(img, (0, 0, W, 1250), (70, 85, 70), (140, 150, 120))
        d.rectangle([0, 1250, W, H], fill=(90, 85, 70))
        d.polygon([(0, 1250), (240, 1020), (480, 1250)], fill=(70, 80, 65))

    def _anim_tornado(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _desenhar_nuvens(d, (0, 40, W, 420), t, seed=37, velocidade=70.0,
                         cor=(80, 90, 75), n=6)
        _desenhar_tornado(d, 540, 1420, 900, t)
        _desenhar_arvore(d, 130, 1400, t, fase=0.0, vento=3.0)
        _desenhar_arvore(d, 950, 1410, t, fase=2.0, vento=3.0)


# ---------------------------------------------------------------------------
# CARRO — biblioteca de veículos + ações
# ---------------------------------------------------------------------------
# Catálogo de modelos: cada um fiel ao carro real — formato, faróis, grade,
# rodas, proporções, painel, câmbio e comportamento. Não é "o mesmo carro
# com outra cor": o exterior e o interior são desenhados por modelo.
VEICULOS: dict[str, dict] = {
    "tesla": {
        "nome": "Tesla Model 3", "tipo": "sedan_eletrico", "cor": "#C0C8D0",
        "grade": False, "tela_central": "grande", "cambio": "automatico",
        "marchas": ["P", "R", "N", "D"], "volante_raio": 185,
        "arranque": "instantaneo", "balanco": 0.5,
        "motor_som": "elétrico silencioso — zumbido suave que sobe com a velocidade",
        "detalhes": ["sem grade dianteira", "faróis afilados em LED", "maçanetas embutidas",
                     "teto de vidro", "tela central de 15 polegadas", "sem alavanca de câmbio"],
        "proporcao": "sedã baixo e aerodinâmico, capô longo e teto em arco contínuo",
    },
    "uno": {
        "nome": "Fiat Uno Mille", "tipo": "hatch_compacto", "cor": "#D8D8D8",
        "grade": True, "tela_central": "nenhuma", "cambio": "manual",
        "marchas": ["1", "2", "3", "4", "5", "R"], "volante_raio": 195,
        "arranque": "lento", "balanco": 1.6,
        "motor_som": "motor 1.0 roncando — ronco grave e vibrado, típico de Uno",
        "detalhes": ["hatch curto e alto", "faróis quadrados", "grade com filetes",
                     "para-choques pretos", "rodas aro 13", "vidros retos"],
        "proporcao": "hatch compacto clássico brasileiro: curto, alto, traseira reta",
    },
    "uno_escada": {
        "nome": "Fiat Uno com escada no teto", "tipo": "hatch_compacto", "cor": "#E8E0C8",
        "grade": True, "tela_central": "nenhuma", "cambio": "manual",
        "marchas": ["1", "2", "3", "4", "5", "R"], "volante_raio": 195,
        "arranque": "lento", "balanco": 2.0,
        "motor_som": "motor 1.0 roncando, com a escada vibrando no teto",
        "detalhes": ["hatch curto e alto", "faróis quadrados", "grade com filetes",
                     "para-choques pretos", "ESCADA DE ALUMÍNIO AMARRADA NO TETO",
                     "escada balançando com o movimento do carro"],
        "proporcao": "Uno clássico + escada de alumínio presa no teto com cordas",
        "escada": True,
    },
    "sedan": {
        "nome": "Sedã", "tipo": "sedan", "cor": "#2E4A6B",
        "grade": True, "tela_central": "media", "cambio": "automatico",
        "marchas": ["P", "R", "N", "D"], "volante_raio": 190,
        "arranque": "medio", "balanco": 1.0,
        "motor_som": "motor 2.0 suave, rotação estável",
        "detalhes": ["três volumes (capô, cabine, porta-malas)", "grade cromada",
                     "faróis alongados", "rodas aro 16"],
        "proporcao": "sedã de três volumes, longo e baixo",
    },
    "suv": {
        "nome": "SUV", "tipo": "suv", "cor": "#5A3A28",
        "grade": True, "tela_central": "media", "cambio": "automatico",
        "marchas": ["P", "R", "N", "D"], "volante_raio": 200,
        "arranque": "medio", "balanco": 1.3,
        "motor_som": "motor 2.0 turbo, grave e encorpado",
        "detalhes": ["carroceria alta", "grade larga", "rack no teto",
                     "rodas grandes aro 18", "para-lamas robustos"],
        "proporcao": "alto, largo, com rack no teto e rodas grandes",
    },
    "picape": {
        "nome": "Picape", "tipo": "picape", "cor": "#7A1F2B",
        "grade": True, "tela_central": "media", "cambio": "manual",
        "marchas": ["1", "2", "3", "4", "5", "R"], "volante_raio": 200,
        "arranque": "medio", "balanco": 1.4,
        "motor_som": "motor diesel, ronco grave e batido",
        "detalhes": ["cabine dupla", "caçamba aberta com carga", "grade cromada",
                     "estribo lateral", "rodas aro 17"],
        "proporcao": "cabine + caçamba aberta atrás, longa",
    },
    "caminhao": {
        "nome": "Caminhão", "tipo": "caminhao", "cor": "#C9A227",
        "grade": True, "tela_central": "nenhuma", "cambio": "manual",
        "marchas": ["1", "2", "3", "4", "5", "6", "R"], "volante_raio": 230,
        "arranque": "lento", "balanco": 1.2,
        "motor_som": "motor diesel pesado, ronco grave com turbo assobiando",
        "detalhes": ["cabine alta com para-brisa dividido", "baú de carga",
                     "6 rodas", "grade com filetes verticais", "tanque lateral"],
        "proporcao": "cabine alta + baú longo, o maior da biblioteca",
    },
    "onibus": {
        "nome": "Ônibus", "tipo": "onibus", "cor": "#2E7D4F",
        "grade": True, "tela_central": "nenhuma", "cambio": "automatico",
        "marchas": ["P", "R", "N", "D"], "volante_raio": 220,
        "arranque": "lento", "balanco": 1.0,
        "motor_som": "motor diesel traseiro, ronco abafado e constante",
        "detalhes": ["corpo longo com 6 janelas", "porta dianteira dupla",
                     "para-brisa panorâmico", "retrovisores grandes"],
        "proporcao": "longo e alto, com fileira de janelas",
    },
    "moto": {
        "nome": "Moto", "tipo": "moto", "cor": "#C0392B",
        "grade": False, "tela_central": "nenhuma", "cambio": "manual",
        "marchas": ["1", "2", "3", "4", "5", "N"], "volante_raio": 0,
        "arranque": "rapido", "balanco": 2.2,
        "motor_som": "motor ronco alto e agudo, aceleração nervosa",
        "detalhes": ["duas rodas", "tanque alongado", "guidão", "farol redondo",
                     "escapamento cromado", "sem cinto — piloto de capacete"],
        "proporcao": "duas rodas, tanque e guidão — sem carroceria",
        "sem_cinto": True,
    },
}

# Posições do câmbio manual (grade em H) — coordenadas de tela no console.
_GRADE_MARCHAS: dict[str, tuple[int, int]] = {
    "N": (600, 1500), "1": (566, 1466), "2": (566, 1534),
    "3": (600, 1466), "4": (600, 1534), "5": (634, 1466), "R": (634, 1534),
}
_BASE_ALAVANCA = (600, 1562)

# Geometria do interior (vista interior, 1080x1920).
_JANELA_CARRO = (60, 150, 1020, 720)      # para-brisa
_VOLANTE_CENTRO = (335, 1210)
_ASSENTO_Y = 1330


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _ease_in_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _roda(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, ang: float) -> None:
    """Roda com aro girando (raios = função de t e da velocidade)."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(25, 25, 28), outline=TRAÇO, width=5)
    d.ellipse([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], fill=(180, 180, 190),
              outline=TRAÇO, width=3)
    for i in range(5):
        a = math.radians(ang + i * 72)
        d.line([(cx, cy), (cx + int(math.cos(a) * (r - 18)), cy + int(math.sin(a) * (r - 18)))],
               fill=(90, 90, 100), width=7)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(60, 60, 70))


def _desenhar_escada_teto(d: ImageDraw.ImageDraw, x0: int, y_teto: int, larg: int,
                          t: float, balanco: float = 1.0) -> None:
    """Escada de alumínio amarrada no teto do Uno — balança com o carro."""
    osc = 4.0 * balanco * math.sin(t * 2.2)
    y = y_teto - 26
    # dois trilhos + degraus
    d.rectangle([x0, y - 8 + osc, x0 + larg, y + 8 + osc], fill=(190, 195, 205),
                outline=TRAÇO, width=3)
    for i in range(6):
        x = x0 + 14 + i * ((larg - 28) // 5)
        d.rectangle([x, y - 8 + osc, x + 10, y + 8 + osc], fill=(160, 165, 175),
                    outline=TRAÇO, width=2)
    # cordas amarrando a escada no teto
    for x in (x0 + 30, x0 + larg - 30):
        d.line([(x, y + 8 + osc), (x, y_teto + 6)], fill=(120, 80, 40), width=5)
        d.ellipse([x - 7, y_teto - 2, x + 7, y_teto + 12], fill=(120, 80, 40))


def _desenhar_exterior_veiculo(d: ImageDraw.ImageDraw, modelo: str, t: float,
                               params: dict, box: tuple) -> None:
    """Exterior do veículo em vista lateral, fiel ao modelo.

    ``box`` = (x0, y_chao, x1) — o carro é desenhado sobre o chão y_chao.
    Rodas giram com a velocidade; a carroceria balança (suspensão)."""
    spec = VEICULOS.get(modelo, VEICULOS["sedan"])
    x0, y_chao, x1 = box
    cor = _hx(spec["cor"])
    esc = _esc(cor)
    tipo = spec["tipo"]
    vel = params.get("velocidade_kmh", 0.0)
    bal = spec["balanco"]
    # balanço da suspensão + inclinação (freio/aceleração)
    dy = int(bal * 3.0 * math.sin(t * 6.0) * min(1.0, vel / 40.0 + 0.2))
    pitch = params.get("inclinacao", 0.0)  # graus: + = traseira baixa
    larg = x1 - x0
    cx = (x0 + x1) // 2
    ang_roda = t * vel * 3.0  # raios giram com a velocidade
    deform = params.get("deformacao", 0.0)  # 0..1 — batida amassa a frente

    def _chão_y(x: int) -> int:
        return y_chao + dy + int(math.tan(math.radians(pitch)) * (x - cx) * 0.15)

    if tipo == "moto":
        # duas rodas + tanque + guidão (sem carroceria)
        for wx in (x0 + 150, x1 - 150):
            _roda(d, wx, _chão_y(wx) - 62, 62, ang_roda)
        d.polygon([(x0 + 180, _chão_y(x0) - 120), (x0 + 420, _chão_y(x0) - 190),
                   (x0 + 560, _chão_y(x0) - 150), (x0 + 480, _chão_y(x0) - 90)],
                  fill=cor, outline=TRAÇO, width=5)
        d.line([(x0 + 560, _chão_y(x0) - 150), (x0 + 640, _chão_y(x0) - 240)], fill=TRAÇO, width=10)
        d.line([(x0 + 640, _chão_y(x0) - 240), (x0 + 700, _chão_y(x0) - 230)], fill=TRAÇO, width=10)
        d.ellipse([x0 + 700, _chão_y(x0) - 270, x0 + 760, _chão_y(x0) - 210],
                  fill=(255, 240, 150), outline=TRAÇO, width=4)  # farol redondo
        d.line([(x0 + 200, _chão_y(x0) - 100), (x0 + 420, _chão_y(x0) - 95)], fill=(200, 200, 210),
               width=8)  # escapamento
        return

    if tipo == "onibus":
        y_top = _chão_y(cx) - 300
        d.rounded_rectangle([x0, y_top, x1, _chão_y(cx) - 60], radius=30, fill=cor,
                            outline=TRAÇO, width=6)
        for i in range(6):
            wx0 = x0 + 60 + i * 140
            d.rectangle([wx0, y_top + 40, wx0 + 100, y_top + 150], fill=(170, 210, 235),
                        outline=TRAÇO, width=4)
        d.rectangle([x0 + 8, y_top + 40, x0 + 60, y_top + 150], fill=(170, 210, 235),
                    outline=TRAÇO, width=4)  # para-brisa
        for wx in (x0 + 150, x1 - 150, cx):
            _roda(d, wx, _chão_y(wx) - 55, 55, ang_roda)
        d.ellipse([x1 - 46, _chão_y(x1) - 130, x1 - 6, _chão_y(x1) - 90],
                  fill=(255, 240, 150), outline=TRAÇO, width=4)
        return

    if tipo == "caminhao":
        y_top = _chão_y(cx) - 330
        # baú
        d.rectangle([x0 + 330, y_top + 30, x1 - 20, _chão_y(cx) - 70], fill=(220, 220, 215),
                    outline=TRAÇO, width=6)
        d.line([(x0 + 330, y_top + 30), (x0 + 330, _chão_y(cx) - 70)], fill=TRAÇO, width=4)
        # cabine
        d.polygon([(x0 + 20, _chão_y(cx) - 70), (x0 + 20, y_top + 60), (x0 + 130, y_top),
                   (x0 + 330, y_top), (x0 + 330, _chão_y(cx) - 70)], fill=cor, outline=TRAÇO, width=6)
        d.polygon([(x0 + 60, y_top + 70), (x0 + 140, y_top + 20), (x0 + 300, y_top + 20),
                   (x0 + 300, y_top + 110), (x0 + 60, y_top + 110)], fill=(170, 210, 235),
                  outline=TRAÇO, width=4)
        for i in range(4):  # grade com filetes verticais
            d.line([(x0 + 60 + i * 22, _chão_y(cx) - 150), (x0 + 60 + i * 22, _chão_y(cx) - 80)],
                   fill=(200, 200, 200), width=8)
        for wx in (x0 + 110, x0 + 420, x1 - 140):
            _roda(d, wx, _chão_y(wx) - 55, 55, ang_roda)
        return

    # --- carros de passeio: hatch / sedã / SUV / picape / elétrico ---
    if tipo == "hatch_compacto":
        y_top, y_capô = _chão_y(cx) - 250, _chão_y(cx) - 150
        corpo = [(x0 + 30, _chão_y(cx) - 70), (x0 + 30, y_capô), (x0 + 130, y_top),
                 (x0 + 420, y_top), (x0 + 560, y_capô), (x1 - 30, y_capô),
                 (x1 - 30, _chão_y(cx) - 70)]
        rodas = [(x0 + 160, 58), (x1 - 160, 58)]
        jan = (x0 + 170, y_top + 25, x0 + 400, y_capô - 15)
    elif tipo == "suv":
        y_top, y_capô = _chão_y(cx) - 290, _chão_y(cx) - 170
        corpo = [(x0 + 20, _chão_y(cx) - 70), (x0 + 20, y_capô), (x0 + 110, y_top),
                 (x0 + 480, y_top), (x0 + 620, y_capô), (x1 - 20, y_capô),
                 (x1 - 20, _chão_y(cx) - 70)]
        rodas = [(x0 + 170, 72), (x1 - 170, 72)]
        jan = (x0 + 150, y_top + 30, x0 + 460, y_capô - 15)
    elif tipo == "picape":
        y_top, y_capô = _chão_y(cx) - 270, _chão_y(cx) - 160
        corpo = [(x0 + 20, _chão_y(cx) - 70), (x0 + 20, y_capô), (x0 + 120, y_top),
                 (x0 + 430, y_top), (x0 + 500, y_capô), (x1 - 20, y_capô),
                 (x1 - 20, _chão_y(cx) - 70)]
        rodas = [(x0 + 170, 68), (x1 - 170, 68)]
        jan = (x0 + 160, y_top + 30, x0 + 400, y_capô - 15)
    else:  # sedan / sedan_eletrico
        y_top, y_capô = _chão_y(cx) - 240, _chão_y(cx) - 150
        corpo = [(x0 + 20, _chão_y(cx) - 70), (x0 + 20, y_capô), (x0 + 150, y_top),
                 (x0 + 480, y_top), (x0 + 620, y_capô), (x0 + 780, y_capô),
                 (x1 - 20, y_capô), (x1 - 20, _chão_y(cx) - 70)]
        rodas = [(x0 + 180, 62), (x1 - 180, 62)]
        jan = (x0 + 190, y_top + 25, x0 + 450, y_capô - 15)
    # frente amassada na batida (deformação = quanto a frente recua)
    if deform > 0:
        corpo = [(x - int(deform * 90) if x > cx else x, y) for (x, y) in corpo]
        corpo = [(x, y + int(deform * 30) if x > cx + 100 else y) for (x, y) in corpo]
    d.polygon(corpo, fill=cor, outline=TRAÇO, width=6)
    # janelas
    d.rectangle([jan[0], jan[1], jan[2], jan[3]], fill=(170, 210, 235), outline=TRAÇO, width=4)
    d.line([(jan[0] + (jan[2] - jan[0]) // 2, jan[1]), (jan[0] + (jan[2] - jan[0]) // 2, jan[3])],
           fill=TRAÇO, width=4)
    # grade (Tesla não tem) + faróis
    frente_x = x1 - 40
    if spec["grade"]:
        d.rectangle([frente_x - 10, _chão_y(cx) - 150, frente_x + 16, _chão_y(cx) - 105],
                    fill=(40, 40, 45), outline=TRAÇO, width=3)
        for i in range(3):
            d.line([(frente_x - 6, _chão_y(cx) - 142 + i * 12),
                    (frente_x + 12, _chão_y(cx) - 142 + i * 12)], fill=(200, 200, 200), width=3)
    else:
        d.line([(frente_x - 16, _chão_y(cx) - 130), (frente_x + 10, _chão_y(cx) - 130)],
               fill=(220, 220, 230), width=6)  # friso liso do elétrico
    d.ellipse([frente_x - 8, _chão_y(cx) - 165, frente_x + 22, _chão_y(cx) - 135],
              fill=(255, 240, 150), outline=TRAÇO, width=4)
    d.rectangle([x0 + 8, _chão_y(cx) - 150, x0 + 30, _chão_y(cx) - 120],
                fill=(200, 40, 40), outline=TRAÇO, width=3)  # lanterna traseira
    # para-choque preto do Uno / maçanetas
    if tipo == "hatch_compacto":
        d.rectangle([x0 + 10, _chão_y(cx) - 95, x1 - 10, _chão_y(cx) - 70], fill=(30, 30, 32))
    if tipo == "sedan_eletrico":
        for hx in (x0 + 300, x0 + 480):  # maçanetas embutidas (friso)
            d.line([(hx, _chão_y(cx) - 115), (hx + 46, _chão_y(cx) - 115)], fill=(120, 125, 135), width=5)
    else:
        for hx in (x0 + 300, x0 + 480):
            d.rectangle([hx, _chão_y(cx) - 118, hx + 40, _chão_y(cx) - 106], fill=(30, 30, 32))
    # rodas
    for wx, wr in rodas:
        _roda(d, wx, _chão_y(wx) - wr, wr, ang_roda)
    # escada no teto (Uno com escada)
    if spec.get("escada"):
        _desenhar_escada_teto(d, x0 + 180, y_top + 4, 320, t, balanco=bal)
    # rack do SUV
    if tipo == "suv":
        d.rectangle([x0 + 150, y_top - 22, x0 + 480, y_top - 8], fill=(40, 40, 45),
                    outline=TRAÇO, width=3)


# ---------------------------------------------------------------------------
# Ações do carro — sequências com antecipação, ação, reação e consequência
# ---------------------------------------------------------------------------
ACOES_CARRO: dict[str, str] = {
    "ligar": "chave/painel acendendo, rotação subindo até a marcha lenta",
    "dirigindo": "rodando: volante vivo, estrada passando, vibração do motor",
    "acelerar": "velocidade e rotação subindo, carro inclinando para trás",
    "trocar_marcha": "mão vai ao câmbio, alavanca percorre a grade, painel responde",
    "frear": "velocidade caindo, frente mergulhando, personagens indo para frente",
    "virar": "volante girando, carro inclinando, estrada curvando",
    "estacionar": "parando, volante centrando, motor desligando",
    "buzinar": "buzina: ondas sonoras do volante e da frente",
    "abrir_porta": "porta abrindo, luz interna acendendo",
    "entrar": "porta abre, personagem senta, porta fecha",
    "sair": "porta abre, personagem sai",
    "batida": "impacto: tremor forte, airbag, poeira, personagens contra o cinto",
}


def _params_carro(t: float, estado: dict) -> dict:
    """Estado do carro no instante t: velocidade, rpm, marcha, volante,
    tremor, mão no câmbio, porta, airbag... Tudo função de t e da ação."""
    modelo = str(estado.get("modelo", "sedan"))
    spec = VEICULOS.get(modelo, VEICULOS["sedan"])
    acao = str(estado.get("acao_carro", "dirigindo"))
    tl = max(0.0, t - float(estado.get("t_acao", 0.0)))
    dur = float(estado.get("duracao_acao", 3.0))
    v0 = float(estado.get("velocidade_kmh", 60.0))
    p: dict = {"modelo": modelo, "acao": acao, "motor_som": spec["motor_som"],
               "velocidade_kmh": v0, "rpm": 2300, "marcha": "3",
               "volante_ang": 0.0, "tremor": 0.8, "inclinacao": 0.0,
               "rolagem": 0.0, "curva": 0.0, "personagem_dy": 0.0,
               "mao_cambio": None, "alavanca_pos": _GRADE_MARCHAS.get("3", (600, 1500)),
               "porta_aberta": 0.0, "luz_interna": False, "buzina": False,
               "luzes_painel": True, "airbag": 0.0, "poeira": 0.0,
               "deformacao": 0.0, "ocupado": True, "freio": False}

    if acao == "ligar":
        p.update(velocidade_kmh=0.0, marcha="N", tremor=0.0, luzes_painel=False)
        p["luzes_painel"] = _ease_out(tl / 0.6) > 0.05
        p["rpm"] = int(900 * _ease_out(max(0.0, tl - 0.3) / 0.6))
        p["tremor"] = 1.1 * _ease_out(max(0.0, tl - 0.3) / 0.6)
        p["alavanca_pos"] = _GRADE_MARCHAS["N"]
    elif acao == "acelerar":
        v1 = float(estado.get("velocidade_final", 95.0))
        k = _ease_in_out(tl / 2.5)
        p["velocidade_kmh"] = v0 + (v1 - v0) * k
        p["rpm"] = int(2000 + 2200 * k)
        p["inclinacao"] = 3.0 * math.sin(math.pi * min(1.0, tl / 2.5))
        p["tremor"] = 0.8 + 1.2 * k
        p["marcha"] = "4" if k > 0.6 else "3"
    elif acao == "trocar_marcha":
        if spec["cambio"] == "automatico":
            # Tesla/automático não tem alavanca manual: o câmbio é o seletor
            # no volante/tela — a marcha fica em D e o painel só responde.
            p.update(marcha="D", alavanca_pos=None, mao_cambio=None,
                     rpm=int(2400 + 400 * math.sin(tl * 2.0)))
        else:
            m0 = str(estado.get("marcha_inicial", "2"))
            m1 = str(estado.get("marcha_final", "3"))
            g0 = _GRADE_MARCHAS.get(m0, _GRADE_MARCHAS["2"])
            g1 = _GRADE_MARCHAS.get(m1, _GRADE_MARCHAS["3"])
            gn = _GRADE_MARCHAS["N"]
            volante_pos = (455, 1150)  # borda do volante (mão direita)
            if tl < 0.4:  # antecipação: mão no volante, rotação alta
                p.update(mao_cambio={"pos": volante_pos, "segurando": False},
                         alavanca_pos=g0, marcha=m0, rpm=2600)
            elif tl < 0.8:  # mão vai ao câmbio
                k = _ease_in_out((tl - 0.4) / 0.4)
                mao = (int(volante_pos[0] + (g0[0] - volante_pos[0]) * k),
                       int(volante_pos[1] + (g0[1] - volante_pos[1]) * k))
                p.update(mao_cambio={"pos": mao, "segurando": False},
                         alavanca_pos=g0, marcha=m0, rpm=2600)
            elif tl < 1.5:  # mão segura e percorre a grade: m0 -> N -> m1
                k = (tl - 0.8) / 0.7
                if k < 0.5:
                    kk = _ease_in_out(k / 0.5)
                    alav = (int(g0[0] + (gn[0] - g0[0]) * kk), int(g0[1] + (gn[1] - g0[1]) * kk))
                    marcha = None  # neutro
                else:
                    kk = _ease_in_out((k - 0.5) / 0.5)
                    alav = (int(gn[0] + (g1[0] - gn[0]) * kk), int(gn[1] + (g1[1] - gn[1]) * kk))
                    marcha = None
                mao = (alav[0], alav[1] - 16)
                p.update(mao_cambio={"pos": mao, "segurando": True},
                         alavanca_pos=alav, marcha=marcha,
                         rpm=int(2600 - 1100 * min(1.0, k * 1.4)))
            elif tl < 1.9:  # reação do carro: rotação volta, mão volta ao volante
                k = _ease_in_out((tl - 1.5) / 0.4)
                mao = (int(g1[0] + (volante_pos[0] - g1[0]) * k),
                       int(g1[1] - 16 + (volante_pos[1] - (g1[1] - 16)) * k))
                p.update(mao_cambio={"pos": mao, "segurando": False},
                         alavanca_pos=g1, marcha=m1, rpm=int(1500 + 900 * k))
            else:  # consequência: nova marcha engatada, carro segue
                p.update(mao_cambio=None, alavanca_pos=g1, marcha=m1, rpm=2400)
        p["velocidade_kmh"] = v0 - (6.0 if 0.8 <= tl <= 1.5 else 0.0)
    elif acao == "frear":
        k = _ease_out(min(1.0, tl / 1.6))
        p["velocidade_kmh"] = v0 * (1.0 - k)
        p["rpm"] = int(2600 * (1.0 - k) + 900 * k)
        p["inclinacao"] = -5.0 * math.sin(math.pi * min(1.0, tl / 1.6))
        p["personagem_dy"] = 12.0 * math.sin(math.pi * min(1.0, tl / 1.6))
        p["freio"] = True
        p["marcha"] = "2"
    elif acao == "virar":
        direcao = -1.0 if str(estado.get("direcao", "esquerda")) == "esquerda" else 1.0
        k = math.sin(math.pi * min(1.0, tl / max(0.5, dur)))
        p["volante_ang"] = 55.0 * k * direcao
        p["rolagem"] = 3.0 * k * direcao
        p["curva"] = 60.0 * k * direcao
        p["velocidade_kmh"] = v0 * (1.0 - 0.25 * k)
    elif acao == "estacionar":
        k = _ease_out(min(1.0, tl / 2.0))
        p["velocidade_kmh"] = v0 * (1.0 - k)
        p["rpm"] = int(1800 * (1.0 - k))
        p["volante_ang"] = 20.0 * (1.0 - k)
        p["luzes_painel"] = tl < 2.4
        p["marcha"] = "P" if k >= 1.0 else "D"
        p["tremor"] = 0.8 * (1.0 - k)
    elif acao == "buzinar":
        p["buzina"] = 0.2 < tl < 0.9
        p["volante_ang"] = 3.0 * math.sin(t * 30.0) if p["buzina"] else 0.0
    elif acao == "abrir_porta":
        p.update(velocidade_kmh=0.0, marcha="P", rpm=0, tremor=0.0)
        p["porta_aberta"] = _ease_out(tl / 0.6)
        p["luz_interna"] = True
    elif acao == "entrar":
        p.update(velocidade_kmh=0.0, marcha="P", rpm=0, tremor=0.0)
        p["porta_aberta"] = 1.0 if tl < 1.2 else 1.0 - _ease_out((tl - 1.2) / 0.6)
        p["luz_interna"] = tl < 1.8
        p["ocupado"] = tl > 0.8
    elif acao == "sair":
        p.update(velocidade_kmh=0.0, marcha="P", rpm=0, tremor=0.0)
        p["porta_aberta"] = _ease_out(tl / 0.6)
        p["luz_interna"] = True
        p["ocupado"] = tl < 1.2
    elif acao == "batida":
        t_imp = float(estado.get("t_impacto", 0.8))
        if tl < t_imp:  # aproximação em velocidade
            p.update(velocidade_kmh=v0, rpm=3200, marcha="4")
        else:  # impacto + consequências
            dt = tl - t_imp
            p["velocidade_kmh"] = 0.0
            p["rpm"] = 0
            p["tremor"] = 16.0 * math.exp(-dt * 2.2)
            p["personagem_dy"] = 30.0 * math.exp(-dt * 1.6)
            p["airbag"] = _ease_out(min(1.0, (dt - 0.1) / 0.3)) if dt > 0.1 else 0.0
            p["poeira"] = min(1.0, dt / 0.5)
            p["deformacao"] = 1.0
            p["luzes_painel"] = False
    else:  # dirigindo
        p["velocidade_kmh"] = v0 + 4.0 * math.sin(t * 0.25)
        p["rpm"] = int(2300 + 250 * math.sin(t * 0.5))
        p["volante_ang"] = 7.0 * math.sin(t * 0.45)
        p["tremor"] = 0.6 + p["velocidade_kmh"] / 90.0
    return p


# -- métodos do carro dentro de CenarioAnimado -------------------------------
def _carro_base(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
    """Interior (vista interior) ou rua (vista exterior) — camadas estáticas."""
    modelo = str(self.estado.get("modelo", "sedan"))
    spec = VEICULOS.get(modelo, VEICULOS["sedan"])
    vista = str(self.estado.get("vista", "interior"))
    if vista == "exterior":
        topo, base, _ = _ceu_por_hora(self.hora_dia)
        _gradiente_vertical(img, (0, 0, W, 1100), topo, base)
        d.rectangle([0, 1100, W, H], fill=(70, 75, 80))  # asfalto
        d.rectangle([0, 1100, W, 1140], fill=(90, 110, 70))  # acostamento
        return
    # --- interior: teto, colunas, bancos, piso (o para-brisa é animado) ---
    interior = _hx(spec.get("cor_interior", "#3A3A40"))
    img.paste(Image.new("RGB", (W, H), interior), (0, 0))
    d.rectangle([0, 0, W, 150], fill=_esc(interior))  # teto
    d.rectangle([0, 150, 60, 1250], fill=_esc(interior))  # coluna A esq.
    d.rectangle([1020, 150, W, 1250], fill=_esc(interior))  # coluna A dir.
    d.rectangle([430, 150, 650, 235], fill=(25, 25, 30), outline=TRAÇO, width=4)  # retrovisor
    d.line([(540, 150), (540, 175)], fill=TRAÇO, width=8)
    # bancos (atrás dos personagens) + encostos de cabeça
    for x0b, x1b in ((180, 500), (660, 980)):
        d.rounded_rectangle([x0b, 900, x1b, 1420], radius=60, fill=_esc(interior),
                            outline=TRAÇO, width=5)
        d.rounded_rectangle([x0b + 80, 820, x1b - 80, 920], radius=30, fill=_esc(interior),
                            outline=TRAÇO, width=5)
    d.rectangle([0, 1500, W, H], fill=(25, 25, 30))  # piso/tapete


def _carro_anim(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
    modelo = str(self.estado.get("modelo", "sedan"))
    p = self.params(t)
    vista = str(self.estado.get("vista", "interior"))
    if vista == "exterior":
        _carro_anim_exterior(self, d, tela, t, p)
        return
    vel = p["velocidade_kmh"]
    vel_px = vel * 3.5
    # --- para-brisa: céu + estrada em movimento ---
    x0, y0, x1, y1 = _JANELA_CARRO
    topo, base, cor_sol = _ceu_por_hora(self.hora_dia)
    faixa = Image.new("RGB", (1, max(1, y1 - y0)))
    faixa.putdata([_mistura(topo, base, y / max(1, y1 - y0 - 1)) for y in range(max(1, y1 - y0))])
    tela.paste(faixa.resize((x1 - x0, y1 - y0)), (x0, y0))
    if self.hora_dia < 5.5 or self.hora_dia >= 19.0:
        _desenhar_estrelas(d, (x0, y0, x1, y1), t, seed=11, n=12)
    else:
        sx, sy = _pos_sol(self.hora_dia, (x0, y0, x1, y1))
        _desenhar_sol(d, sx, sy, 40, cor_sol, t, tela=tela)
        _desenhar_nuvens(d, (x0, y0, x1, y1), t, seed=7, velocidade=20.0)
    # estrada em perspectiva: faixas que descem com a velocidade
    curva = p.get("curva", 0.0)
    # acostamento verde nas laterais do para-brisa
    d.polygon([(x0, y1), (x0, 380), (470 + curva, 380), (60, y1)], fill=(70, 120, 70))
    d.polygon([(x1, y1), (x1, 380), (610 + curva, 380), (1020, y1)], fill=(70, 120, 70))
    d.polygon([(470 + curva, 380), (610 + curva, 380), (1020, y1), (60, y1)],
              fill=(88, 88, 96))
    for i in range(5):
        yy = 380 + int(((i * 95 + t * vel_px) % 475))
        if yy > 700:  # nunca desenhar faixa fora do para-brisa
            continue
        k = (yy - 380) / 340.0
        larg = int(6 + 26 * k)
        xc = 540 + int(curva * k)
        d.rectangle([xc - larg // 2, yy, xc + larg // 2, yy + int(18 + 40 * k)],
                    fill=(240, 220, 90))
    # postes/árvores passando nas laterais
    for i in range(6):
        yy = 380 + int(((i * 130 + t * vel_px * 1.4) % 560))
        k = (yy - 380) / 340.0
        for xx in (150, 930):
            h = int(30 + 90 * k)
            d.line([(xx, yy), (xx, yy - h)], fill=(50, 60, 50), width=int(3 + 6 * k))
    d.rectangle([x0, y0, x1, y1], outline=TRAÇO, width=8)
    d.line([((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1)], fill=TRAÇO, width=5)
    # --- vidros laterais: paisagem deslizando (só na faixa do vidro, acima dos bancos) ---
    for i in range(8):
        xx = int(60 + ((_rand(51, i) * 960 + t * vel_px * 1.2) % 960))
        yy = 770 + int(_rand(51, i + 20) * 100)
        d.ellipse([xx - 16, yy - 26, xx + 16, yy + 26], fill=(70, 130, 80))
    # chuva no para-brisa (se o estado pedir)
    if self.estado.get("chuva_no_carro"):
        _desenhar_chuva(d, (x0, y0, x1, y1), t, intensidade=40, vento=20.0)


def _carro_anim_exterior(self, d: ImageDraw.ImageDraw, tela: Image.Image,
                         t: float, p: dict) -> None:
    """Vista exterior: rua rolando, carro andando (ou batido)."""
    vel = p["velocidade_kmh"]
    # faixa da rua rolando com a velocidade
    for i in range(6):
        xx = int(((i * 260 - t * vel * 4.0) % 1300) - 120)
        d.rectangle([xx, 1500, xx + 130, 1522], fill=(240, 220, 90))
    for i in range(5):
        xx = int(((i * 340 - t * vel * 4.0) % 1500) - 200)
        _desenhar_arvore(d, xx, 1100, t, fase=i, escala=0.9)
    _desenhar_exterior_veiculo(d, str(self.estado.get("modelo", "sedan")), t, p,
                               (90, 1560, 990))
    if p.get("freio"):
        d.ellipse([60, 1560, 130, 1580], fill=(255, 60, 40))  # luz de freio
    if p.get("buzina"):
        for r in (40, 70, 100):
            d.arc([960, 1420 - r, 960 + 2 * r, 1420 + r], -60, 60,
                  fill=(255, 220, 0), width=6)


def _carro_primeiro_plano(self, tela: Image.Image, t: float,
                          personagens: list | None = None,
                          ancoras: dict | None = None) -> None:
    modelo = str(self.estado.get("modelo", "sedan"))
    spec = VEICULOS.get(modelo, VEICULOS["sedan"])
    p = self.params(t)
    d = ImageDraw.Draw(tela, "RGBA")
    vista = str(self.estado.get("vista", "interior"))
    if vista == "exterior":
        if p.get("poeira", 0.0) > 0:
            def _poeira_ext(dd):
                for i in range(16):
                    x = int(900 + _rand(61, i) * 160 + 30 * math.sin(t * 2 + i))
                    y = int(1450 + _rand(61, i + 30) * 120)
                    r = int(14 + 26 * p["poeira"] * _rand(61, i + 60))
                    dd.ellipse([x - r, y - r // 2, x + r, y + r // 2], fill=(160, 145, 120, 150))
            _mesclar(tela, _poeira_ext)
        return
    interior = _hx(spec.get("cor_interior", "#3A3A40"))
    # --- painel (cobre a base do tronco: personagem "atrás" do painel) ---
    d.rounded_rectangle([40, 1240, 1040, 1580], radius=40, fill=interior, outline=TRAÇO, width=6)
    d.rectangle([40, 1240, 1040, 1280], fill=_esc(interior))
    # saídas de ar
    for x in (120, 900):
        d.rectangle([x, 1310, x + 90, 1350], fill=(20, 20, 24), outline=TRAÇO, width=3)
    # mostradores: velocímetro + conta-giros (ou tela do Tesla)
    if spec["tela_central"] == "grande":
        d.rounded_rectangle([430, 1290, 660, 1530], radius=18, fill=(15, 18, 25),
                            outline=TRAÇO, width=5)
        d.text((470, 1330), f"{int(p['velocidade_kmh'])}", fill=(255, 255, 255))
        d.text((470, 1420), "km/h  •  D" if p["marcha"] == "D" else "km/h", fill=(150, 200, 255))
        d.rectangle([470, 1480, 470 + int(140 * p["rpm"] / 6000), 1500], fill=(80, 200, 120))
    else:
        for (gx, val, vmax, rotulo) in ((200, p["velocidade_kmh"], 200.0, "km/h"),
                                         (880, p["rpm"], 7000.0, "rpm")):
            d.ellipse([gx - 70, 1330, gx + 70, 1470], fill=(15, 15, 20), outline=TRAÇO, width=5)
            ang = math.radians(-120 + 240 * min(1.0, val / vmax))
            d.line([(gx, 1400), (gx + int(math.cos(ang) * 52), 1400 + int(math.sin(ang) * 52))],
                   fill=(255, 60, 40), width=5)
            d.text((gx - 24, 1440), rotulo, fill=(220, 220, 220))
        if spec["tela_central"] == "media":
            d.rectangle([470, 1330, 610, 1420], fill=(15, 18, 25), outline=TRAÇO, width=4)
            d.text((490, 1360), f"{int(p['velocidade_kmh'])}", fill=(255, 255, 255))
    # luzes do painel ao ligar
    if p.get("luzes_painel") is False:
        d.rectangle([40, 1240, 1040, 1580], fill=(0, 0, 0, 90))
    # --- console + alavanca de câmbio (manual) ---
    d.rounded_rectangle([520, 1420, 700, 1640], radius=24, fill=_esc(interior),
                        outline=TRAÇO, width=5)
    # túnel central + tapetes (o piso não fica um vazio preto)
    d.rectangle([480, 1640, 720, 1850], fill=_esc(interior), outline=TRAÇO, width=4)
    d.rounded_rectangle([120, 1680, 420, 1840], radius=20, fill=(35, 35, 42),
                        outline=TRAÇO, width=4)
    d.rounded_rectangle([780, 1680, 1010, 1840], radius=20, fill=(35, 35, 42),
                        outline=TRAÇO, width=4)
    if spec["cambio"] == "manual":
        for nome_m, (gx, gy) in _GRADE_MARCHAS.items():
            d.ellipse([gx - 12, gy - 12, gx + 12, gy + 12], outline=(200, 200, 200), width=3)
        alav = p.get("alavanca_pos") or _GRADE_MARCHAS["N"]
        d.line([_BASE_ALAVANCA, alav], fill=(30, 30, 34), width=12)
        d.ellipse([alav[0] - 20, alav[1] - 20, alav[0] + 20, alav[1] + 20],
                  fill=(200, 200, 210), outline=TRAÇO, width=4)
    else:
        d.text((560, 1470), "P R N D", fill=(220, 220, 220))
        d.rectangle([560, 1510, 660, 1530], fill=(80, 200, 120))  # seletor em D
    # --- volante (na frente do motorista) ---
    vcx, vcy = _VOLANTE_CENTRO
    vr = spec["volante_raio"]
    ang = math.radians(p.get("volante_ang", 0.0))
    d.ellipse([vcx - vr, vcy - vr, vcx + vr, vcy + vr], outline=TRAÇO, width=16)
    d.ellipse([vcx - vr + 26, vcy - vr + 26, vcx + vr - 26, vcy + vr - 26],
              outline=(60, 60, 68), width=8)
    for k in range(3):
        a = ang + math.radians(k * 120 + 90)
        d.line([(vcx, vcy), (vcx + int(math.cos(a) * (vr - 20)), vcy + int(math.sin(a) * (vr - 20)))],
               fill=TRAÇO, width=14)
    d.ellipse([vcx - 52, vcy - 52, vcx + 52, vcy + 52], fill=(40, 40, 48),
              outline=TRAÇO, width=5)
    if p.get("buzina"):
        for r in (70, 100, 130):
            d.arc([vcx - r, vcy - r, vcx + r, vcy + r], -50, 50, fill=(255, 220, 0), width=7)
    # --- airbag (batida) ---
    if p.get("airbag", 0.0) > 0:
        r = int(150 * p["airbag"])
        d.ellipse([vcx - r, vcy - r, vcx + r, vcy + r], fill=(240, 240, 235),
                  outline=TRAÇO, width=5)
    # --- poeira da batida ---
    if p.get("poeira", 0.0) > 0:
        def _poeira_int(dd):
            for i in range(18):
                x = int(100 + _rand(71, i) * 880)
                y = int(900 + _rand(71, i + 40) * 700)
                r = int(10 + 30 * p["poeira"] * _rand(71, i + 80))
                dd.ellipse([x - r, y - r // 2, x + r, y + r // 2], fill=(170, 155, 130, 110))
        _mesclar(tela, _poeira_int)
    # --- personagens: cinto + braço do câmbio ---
    pastes = {}
    for pers in (personagens or []):
        if pers.get("paste"):
            pastes[pers.get("papel", "")] = pers["paste"]
    driver_paste = pastes.get("motorista") or pastes.get("protagonista") or (
        list(pastes.values())[0] if pastes else None)
    if personagens and not spec.get("sem_cinto"):
        for pers in personagens:
            paste = pers.get("paste")
            if paste:
                _desenhar_cinto(d, paste, pers.get("papel", "") == "motorista")
    elif not personagens and not spec.get("sem_cinto"):
        # bancos vazios: cinto pendurado no encosto
        for (x0b, x1b) in ((180, 500), (660, 980)):
            d.line([(x0b + 90, 920), (x1b - 60, 1330)], fill=(35, 35, 40), width=18)
    # braço do motorista até o câmbio (troca de marcha).
    # O ombro é calculado da geometria do personagem colado na tela
    # (paste); quando o rig expuser ``chibi.ultimas_ancoras`` o render
    # passa a âncora real em ``ancoras`` e ela é usada como checagem.
    mao = p.get("mao_cambio")
    if mao and driver_paste:
        x0p, y0p, wp, hp = driver_paste
        ombro = (x0p + 0.6875 * wp, y0p + 0.5278 * hp)
        mx, my = mao["pos"]
        # cotovelo no meio do caminho (braço dobrado)
        ex, ey = (ombro[0] + mx) / 2 + 30, (ombro[1] + my) / 2 + 40
        roupa = (122, 31, 43)  # vinho do motorista (Rafael); o render passa a cor real
        if personagens:
            try:
                from robots.animacao2d import personagens as _PERS
                vis = personagens[0].get("vis_id", "")
                roupa = _PERS._hx(_PERS.ELENCO_VISUAL.get(vis, {}).get("roupa", "#7A1F2B"))
            except Exception:
                pass
        d.line([ombro, (ex, ey), (mx, my)], fill=roupa, width=34)
        d.line([ombro, (ex, ey), (mx, my)], fill=TRAÇO, width=34)  # contorno grosso por baixo
        d.line([ombro, (ex, ey), (mx, my)], fill=roupa, width=26)
        d.ellipse([mx - 26, my - 26, mx + 26, my + 26], fill=(242, 201, 160),
                  outline=TRAÇO, width=4)  # mão
        if mao.get("segurando"):
            for dx in (-12, 0, 12):
                d.arc([mx - 22 + dx, my - 8, mx + 6 + dx, my + 22], 0, 180,
                      fill=(200, 150, 110), width=4)
    # --- porta aberta: painel da porta + luz interna ---
    if p.get("porta_aberta", 0.0) > 0:
        k = p["porta_aberta"]
        d.polygon([(0, 700), (int(190 * k), 640), (int(190 * k), 1560), (0, 1620)],
                  fill=_esc(interior), outline=TRAÇO, width=5)
        d.rectangle([10, 900, int(150 * k), 1300], fill=(60, 60, 70), outline=TRAÇO, width=4)
    if p.get("luz_interna"):
        _mesclar(tela, lambda dd: dd.ellipse([430, 120, 650, 190],
                                             fill=(255, 240, 180, 90)))


def _desenhar_cinto(d: ImageDraw.ImageDraw, paste: tuple, motorista: bool) -> None:
    """Cinto de segurança VISÍVEL atravessando o peito do personagem
    sentado — faixa diagonal do ombro ao quadril + fivela.

    Desenhado por cima do personagem (primeiro plano), sem tocar no rig.
    """
    x0, y0, w, h = paste
    cx = x0 + w / 2
    if motorista:  # ombro direito -> quadril esquerdo
        p1 = (cx + 0.20 * w, y0 + 0.40 * h)
        p2 = (cx - 0.22 * w, y0 + 0.96 * h)
    else:  # passageiro: espelho
        p1 = (cx - 0.20 * w, y0 + 0.40 * h)
        p2 = (cx + 0.22 * w, y0 + 0.96 * h)
    d.line([p1, p2], fill=(25, 25, 30), width=30)
    d.line([p1, p2], fill=(70, 70, 78), width=22)
    d.line([p1, p2], fill=(120, 120, 130), width=4)
    # fivela no quadril
    bx, by = p2
    d.rounded_rectangle([bx - 22, by - 16, bx + 22, by + 16], radius=8,
                        fill=(200, 40, 40), outline=TRAÇO, width=4)
    d.rectangle([bx - 8, by - 8, bx + 8, by + 8], fill=(220, 220, 220))


# ---------------------------------------------------------------------------
# OCTÓGONO / UFC
# ---------------------------------------------------------------------------
# Climas do evento (estado["clima"]): entrada, luta, intervalo, nocaute,
# decisao. A plateia, as luzes e o sino respondem ao clima e ao instante t.
_CLIMAS_OCTOGONO = ("entrada", "luta", "intervalo", "nocaute", "decisao")


def _params_octogono(t: float, estado: dict) -> dict:
    clima = str(estado.get("clima", "luta"))
    round_atual = int(estado.get("round", 1))
    dur_round = float(estado.get("duracao_round", 12.0))
    tempo_round = max(0.0, dur_round - (t % (dur_round + 3.0)))
    # sino: toca no início de cada round (t=0 e a cada dur_round+3)
    ciclo = dur_round + 3.0
    fase_ciclo = t % ciclo
    sino = 0.0
    if fase_ciclo < 0.6:
        sino = 1.0 - fase_ciclo / 0.6
    # plateia: excitação por clima (0..1)
    excitacao = {"entrada": 0.7, "luta": 0.5, "intervalo": 0.3,
                 "nocaute": 1.0, "decisao": 0.9}.get(clima, 0.5)
    # árbitro circula o centro; no intervalo fica no meio; na decisão,
    # fica ao lado do vencedor levantando o braço dele
    if clima == "decisao":
        arb = (760, 1150)
    elif clima == "intervalo":
        arb = (540, 1000)
    else:
        # órbita larga para o árbitro ficar VISÍVEL ao lado dos lutadores
        ang = t * 0.35
        arb = (540 + int(330 * math.cos(ang)), 1120 + int(90 * math.sin(ang)))
    return {"clima": clima, "round": round_atual, "tempo_round": tempo_round,
            "sino": sino, "excitacao": excitacao, "arbitro_pos": arb,
            "vencedor": str(estado.get("vencedor", "esquerda"))}


def _octogono_base(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
    """Arena: plateia ao fundo, luzes, lona do octógono, cantos."""
    img.paste(Image.new("RGB", (W, H), (18, 18, 26)), (0, 0))
    # telão / placas de LED no fundo
    d.rectangle([80, 90, 1000, 210], fill=(10, 10, 18), outline=(200, 30, 30), width=5)
    d.text((120, 120), "UFC  •  LUTA DA NOITE", fill=(255, 255, 255))
    d.rectangle([80, 230, 1000, 280], fill=(20, 20, 30))
    for i, cor in enumerate(((200, 30, 30), (255, 220, 0), (40, 120, 255), (255, 255, 255))):
        d.rectangle([120 + i * 220, 240, 300 + i * 220, 270], fill=cor)
    # truss de luzes no topo
    d.rectangle([60, 40, 1020, 70], fill=(40, 40, 50))
    for x in (180, 380, 540, 700, 900):
        d.polygon([(x - 26, 70), (x + 26, 70), (x + 14, 110), (x - 14, 110)], fill=(60, 60, 75))
    # (a plateia é camada MÓVEL: cabeças desenhadas só em _octogono_anim,
    # senão cada frame teria a cabeça da base + a cabeça balançando)
    # octógono: grade de 8 lados (vista frontal, leve perspectiva)
    oct_pts = [(140, 900), (940, 900), (1010, 1050), (1010, 1450),
               (940, 1620), (140, 1620), (70, 1450), (70, 1050)]
    d.polygon(oct_pts, fill=(150, 150, 160), outline=TRAÇO, width=8)
    # postes da grade em cada vértice + trilho superior
    for (vx, vy) in oct_pts:
        d.rectangle([vx - 12, vy - 130, vx + 12, vy + 130], fill=(40, 40, 48),
                    outline=TRAÇO, width=4)
    d.line([(140, 900), (940, 900)], fill=(60, 60, 70), width=10)
    # lona com marcas
    d.ellipse([340, 1180, 740, 1420], outline=(200, 30, 30), width=6)
    d.text((470, 1270), "UFC", fill=(200, 30, 30))
    d.polygon([(140, 1620), (940, 1620), (1010, 1750), (70, 1750)], fill=(90, 90, 100))
    # cantos: banquinhos + balde + toalha (intervalo)
    for (cx, lado) in ((170, "azul"), (910, "vermelho")):
        d.rectangle([cx - 70, 1500, cx + 70, 1560], fill=(40, 40, 50), outline=TRAÇO, width=4)
        d.rectangle([cx - 60, 1560, cx - 30, 1640], fill=(30, 30, 40))
        d.rectangle([cx + 30, 1560, cx + 60, 1640], fill=(30, 30, 40))
        d.ellipse([cx + 90, 1580, cx + 150, 1640], fill=(30, 90, 160) if lado == "azul" else (180, 40, 40),
                  outline=TRAÇO, width=3)
        d.rectangle([cx - 110, 1470, cx - 40, 1500], fill=(240, 240, 240), outline=TRAÇO, width=3)


def _octogono_anim(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
    p = self.params(t)
    excit = p["excitacao"]
    # plateia reagindo: cabeças balançando + braços levantados na excitação
    for fila, y in enumerate((330, 420, 510, 600)):
        for i in range(12):
            x = 70 + i * 84 + (fila % 2) * 30
            bob = int((4 + 14 * excit) * math.sin(t * (2.0 + excit * 3.0) + i * 1.3 + fila))
            d.ellipse([x - 24, y - 24 + bob, x + 24, y + 24 + bob], fill=(90, 70, 55),
                      outline=TRAÇO, width=3)
            if excit > 0.65 and (i + fila) % 2 == 0:
                d.line([(x - 20, y - 10 + bob), (x - 34, y - 70 + bob)], fill=(90, 70, 55), width=8)
                d.line([(x + 20, y - 10 + bob), (x + 34, y - 70 + bob)], fill=(90, 70, 55), width=8)
    # holofotes varrendo a arena (cones de luz mesclados, não sólidos)
    for k, x0l in enumerate((180, 540, 900)):
        ang = math.sin(t * 0.7 + k * 2.1) * 260
        _mesclar(tela, lambda dd, x0l=x0l, ang=ang: dd.polygon(
            [(x0l, 110), (x0l - 130 + int(ang), 900), (x0l + 130 + int(ang), 900)],
            fill=(255, 240, 180, 26)))
    # placar: round + tempo contando
    mins = int(p["tempo_round"] // 60)
    segs = int(p["tempo_round"] % 60)
    d.rounded_rectangle([380, 300, 700, 380], radius=14, fill=(10, 10, 18), outline=TRAÇO, width=4)
    d.text((410, 318), f"ROUND {p['round']}   {mins}:{segs:02d}", fill=(255, 220, 0))
    # sino: balançando + clarão quando toca
    sino = p["sino"]
    if sino > 0:
        sx, sy = 990, 330
        _mesclar(tela, lambda dd: (
            dd.ellipse([sx - 26, sy - 26, sx + 26, sy + 26],
                       fill=(255, 220, 0, int(200 * sino)), outline=TRAÇO, width=4),
            dd.arc([sx - 44, sy - 44, sx + 44, sy + 44], -40, 40,
                   fill=(255, 220, 0, int(220 * sino)), width=6)))
        d.text((900, 300), "DING!", fill=(255, 220, 0))
    # (o árbitro é desenhado no primeiro plano: ele circula ENTRE a
    # câmera e os lutadores e precisa ficar visível, não atrás deles)
    # flash de nocaute
    if p["clima"] == "nocaute":
        brilho = int(30 + 25 * math.sin(t * 6.0))
        d.rectangle([0, 0, W, H], outline=(255, 220, 0, brilho), width=18)


def _desenhar_arbitro(d: ImageDraw.ImageDraw, x: int, y: int, t: float,
                      clima: str = "luta", vencedor: str = "esquerda",
                      escala: float = 2.2) -> None:
    """Árbitro de camisa preta: circula, separa, levanta o braço do vencedor."""
    s = escala
    balanco = int(4 * math.sin(t * 1.8))
    # pernas + tronco + cabeça
    d.line([(x - int(14 * s), y + int(90 * s)), (x - int(18 * s), y + int(170 * s))],
           fill=(20, 20, 25), width=int(16 * s))
    d.line([(x + int(14 * s), y + int(90 * s)), (x + int(18 * s), y + int(170 * s))],
           fill=(20, 20, 25), width=int(16 * s))
    d.rounded_rectangle([x - int(34 * s), y - int(10 * s), x + int(34 * s), y + int(95 * s)],
                        radius=int(18 * s), fill=(15, 15, 20), outline=TRAÇO, width=4)
    d.ellipse([x - int(30 * s), y - int(70 * s), x + int(30 * s), y - int(10 * s)],
              fill=(242, 201, 160), outline=TRAÇO, width=4)
    d.pieslice([x - int(30 * s), y - int(70 * s), x + int(30 * s), y - int(30 * s)],
               180, 360, fill=(40, 30, 22))
    if clima == "decisao":
        # braço levantado segurando o braço do vencedor
        bx = x - 90 if vencedor == "esquerda" else x + 90
        d.line([(x + int(30 * s), y + int(10 * s)), (bx, y - int(90 * s))],
               fill=(15, 15, 20), width=14)
        d.line([(bx, y - int(90 * s)), (bx, y - int(150 * s))], fill=(242, 201, 160), width=12)
    else:
        d.line([(x - int(30 * s), y + int(10 * s)), (x - int(44 * s), y + int(60 * s) + balanco)],
               fill=(15, 15, 20), width=12)
        d.line([(x + int(30 * s), y + int(10 * s)), (x + int(44 * s), y + int(60 * s) - balanco)],
               fill=(15, 15, 20), width=12)


def _octogono_primeiro_plano(self, tela: Image.Image, t: float,
                             personagens: list | None = None,
                             ancoras: dict | None = None) -> None:
    """Árbitro (por cima dos lutadores, circulando) + grade da frente."""
    p = self.params(t)
    d = ImageDraw.Draw(tela, "RGBA")
    ax, ay = p["arbitro_pos"]
    _desenhar_arbitro(d, ax, ay, t, clima=p["clima"], vencedor=p["vencedor"])
    # malha da grade frontal: linhas diagonais finas na parte inferior
    _mesclar(tela, lambda dd: (
        [dd.line([(x, 1450), (x + 60, 1620)], fill=(220, 220, 230, 110), width=3)
         for x in range(70, 1010, 46)],
        [dd.line([(x + 60, 1450), (x, 1620)], fill=(220, 220, 230, 110), width=3)
         for x in range(70, 1010, 46)]))


# ---------------------------------------------------------------------------
# Ligação das funções do carro/octógono à classe + fábrica + legado
# ---------------------------------------------------------------------------
CenarioAnimado._base_carro = _carro_base
CenarioAnimado._anim_carro = _carro_anim
CenarioAnimado._base_octogono = _octogono_base
CenarioAnimado._anim_octogono = _octogono_anim


def _params_dispatch(self, t: float) -> dict:
    if self.nome == "carro":
        return _params_carro(t, self.estado)
    if self.nome == "octogono":
        return _params_octogono(t, self.estado)
    return {}


def _primeiro_plano_dispatch(self, tela: Image.Image, t: float,
                             personagens: list | None = None,
                             ancoras: dict | None = None) -> None:
    if self.nome == "carro":
        _carro_primeiro_plano(self, tela, t, personagens, ancoras)
    elif self.nome == "octogono":
        _octogono_primeiro_plano(self, tela, t, personagens, ancoras)


CenarioAnimado.params = _params_dispatch
CenarioAnimado.primeiro_plano = _primeiro_plano_dispatch


def obter_cenario(nome: str, variante: int = 0, estado: dict | None = None) -> CenarioAnimado:
    """Fábrica de cenários animados. Nome desconhecido -> genérico animado."""
    conhecidos = {"escritorio_corporativo", "sala_presidencia", "dia", "por_do_sol",
                  "noite", "chuva", "tempestade", "tornado", "carro", "octogono", "generico"}
    if nome not in conhecidos:
        nome = "generico"
    return CenarioAnimado(nome, variante, estado)


def renderizar_cenario_frame(cenario: str, t: float, variante: int = 0,
                             estado: dict | None = None) -> Image.Image:
    """Um quadro do cenário animado no instante t (RGB)."""
    return obter_cenario(cenario, variante, estado).frame(t).convert("RGB")


def renderizar_cenario(cenario: str, variante: int = 0) -> Image.Image:
    """Compatibilidade legada: quadro estático em t=0 (mesma assinatura)."""
    return renderizar_cenario_frame(cenario, 0.0, variante)


# Wrappers legados (mesma assinatura de antes, agora vivos em t=0).
def escritorio_corporativo(variante: int = 0) -> Image.Image:
    return renderizar_cenario("escritorio_corporativo", variante)


def sala_presidencia(variante: int = 0) -> Image.Image:
    return renderizar_cenario("sala_presidencia", variante)


def generico(cenario: str, variante: int = 0) -> Image.Image:
    return renderizar_cenario("generico", variante)


CENARIOS = {
    "escritorio_corporativo": escritorio_corporativo,
    "sala_presidencia": sala_presidencia,
}

CENARIOS_ANIMADOS = ["escritorio_corporativo", "sala_presidencia", "dia", "por_do_sol",
                     "noite", "chuva", "tempestade", "tornado", "carro", "octogono",
                     "generico"]
