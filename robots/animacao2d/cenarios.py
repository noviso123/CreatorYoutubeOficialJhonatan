#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cenários do motor de animação 2D — PADRÃO ANIME v3.

Reescrita completa do desenho para o padrão anime das referências
(``~/workspace/animacao2d_ref/anime/``): profundidade real em 3 planos,
perspectiva com ponto de fuga, luz e sombra com fonte definida por cena,
textura desenhada (tábuas de madeira, tecido, vidro, folhagem em camadas)
e sombreamento cel com contorno consistente.

O cenário continua sendo função do instante ``t``: o céu se move, o sol
anda, a chuva cai, o relâmpago pisca, o tornado gira, as plantas
balançam, a luz muda — nada de pano de fundo parado.

Contrato (PRESERVADO — não mudar)
---------------------------------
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

Sistema de luz (v3)
-------------------
Cada cenário tem UMA fonte de luz principal — a janela. O lado claro de
cada objeto fica virado para a janela e o lado escuro para o lado
oposto; as sombras projetadas caem no piso e nas paredes para longe da
janela. Escritório: luz da esquerda. Presidência: luz da direita.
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
        # identidade do escritório (§6): o lugar da humilhação — paredes
        # cinza-azuladas frias, piso acinzentado, luz fluorescente fria.
        # (variante 0 = padrão do piloto; C0-C3 usam a mesma paleta.)
        {"parede": "#C7D0D6", "parede2": "#A9B6BE", "chao": "#6E6258", "detalhe": "#7A1F2B"},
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


def _esc(cor: tuple, q: int = 40) -> tuple:
    """Versão mais escura (sombra cel) de uma cor."""
    return (max(0, cor[0] - q), max(0, cor[1] - q), max(0, cor[2] - q))


def _claro(cor: tuple, q: int = 40) -> tuple:
    """Versão mais clara (lado da luz) de uma cor."""
    return (min(255, cor[0] + q), min(255, cor[1] + q), min(255, cor[2] + q))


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


def _mesclar(tela: Image.Image, fn) -> None:
    """Desenha ``fn(d)`` num overlay transparente e mescla de verdade na
    tela — o ImageDraw NÃO mescla alfa sozinho (ele substitui o pixel)."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fn(ImageDraw.Draw(ov, "RGBA"))
    tela.alpha_composite(ov)


def _colar(tela: Image.Image, box: tuple, fn) -> None:
    """Desenha ``fn(d, ox, oy)`` num overlay RECORTADO a ``box`` e compõe
    na tela — mesmos pixels que desenhar direto na tela cheia, por uma
    fração do custo.

    Por que: o ImageDraw é O(tela cheia) em dois pontos — o outline de
    ``polygon`` (~4,5 ms por chamada num canvas 1080x1920, contra
    ~0,4 ms num recorte 320x320) e o ``alpha_composite`` de um overlay
    do tamanho da tela (~26 ms, contra ~2 ms num recorte 340x330).
    O desenho é clipado aos limites da imagem de qualquer forma, então
    desenhar no recorte e compor só ele não muda nenhum pixel visível.
    ``fn`` recebe um Draw cujas coordenadas são relativas à origem do
    recorte (ox, oy) — o chamador desloca as coordenadas absolutas.
    """
    tw, th = tela.size
    x0, y0, x1, y1 = (int(v) for v in box)
    ox, oy = max(0, x0), max(0, y0)
    ex, ey = min(tw, x1), min(th, y1)
    if ex <= ox or ey <= oy:
        return
    ov = Image.new("RGBA", (ex - ox, ey - oy), (0, 0, 0, 0))
    fn(ImageDraw.Draw(ov, "RGBA"), ox, oy)
    tela.alpha_composite(ov, (ox, oy))


def _sombra_suave(tela: Image.Image, box: tuple, alfa: int = 70) -> None:
    """Sombra projetada suave (elipse com alfa) no piso/parede."""
    _mesclar(tela, lambda dd: dd.ellipse(list(box), fill=(0, 0, 0, alfa)))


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


# ---------------------------------------------------------------------------
# Céu anime: nuvens volumosas, sol com halo, pássaros
# ---------------------------------------------------------------------------
def _nuvem_anime(d: ImageDraw.ImageDraw, x: int, y: int, s: int,
                 sombra: tuple = (198, 214, 236)) -> None:
    """Nuvem anime volumosa: topo branco iluminado, base em sombra
    azulada, contorno suave. ``s`` = escala (raio da maior bolha)."""
    # base em sombra (bolhas de baixo, mais escuras)
    for dx, dy, rr in ((-s, s // 3, int(s * 0.62)), (0, s // 2, int(s * 0.72)),
                       (s, s // 3, int(s * 0.58))):
        d.ellipse([x + dx - rr, y + dy - rr, x + dx + rr, y + dy + rr], fill=sombra)
    # topo iluminado (bolhas de cima, brancas)
    for dx, dy, rr in ((-int(s * 0.7), -s // 4, int(s * 0.7)), (0, -int(s * 0.55), s),
                       (int(s * 0.75), -s // 5, int(s * 0.66))):
        d.ellipse([x + dx - rr, y + dy - rr, x + dx + rr, y + dy + rr],
                  fill=(255, 255, 255))
    # brilho do topo (reflexo do sol)
    d.ellipse([x - int(s * 0.5), y - s - int(s * 0.35), x + int(s * 0.4),
               y - s + int(s * 0.35)], fill=(255, 250, 225))


def _desenhar_sol(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, cor: tuple,
                  t: float, raios: bool = True, tela: Image.Image | None = None) -> None:
    """Sol com raios girando lentamente + halo (mesclado de verdade)."""
    if tela is not None:
        # halo recortado ao redor do sol: o _mesclar antigo criava um
        # overlay do tamanho da tela cheia (~26 ms) para um halo de
        # ~200 px — mesmos pixels, fração do custo.
        _colar(tela, (cx - r - 80, cy - r - 80, cx + r + 80, cy + r + 80),
               lambda dd, ox, oy: dd.ellipse(
                   [cx - ox - r - 18, cy - oy - r - 18,
                    cx - ox + r + 18, cy - oy + r + 18], fill=(*cor, 60)))
    else:
        d.ellipse([cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18],
                  fill=_mistura(cor, (255, 255, 255), 0.45))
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
    """Nuvens anime deslizando — posição é função de t."""
    x0, y0, x1, y1 = box
    larg = x1 - x0
    for i in range(n):
        r0 = _rand(seed, i)
        vel = velocidade * (0.6 + 0.8 * r0)
        x = x0 - 160 + int((r0 * (larg + 320) + t * vel) % (larg + 320))
        y = int(y0 + 30 + _rand(seed, i + 50) * max(10, (y1 - y0) * 0.45))
        s = 26 + int(_rand(seed, i + 90) * 30)
        if cor == (255, 255, 255):
            _nuvem_anime(d, x, y, s)
        else:
            # nuvem tingida (pôr do sol / tempestade): bolhas simples
            for dx, dy, rr in ((-s, 8, s), (0, -6, int(s * 1.25)), (s, 8, s)):
                d.ellipse([x + dx - rr, y + dy - rr, x + dx + rr, y + dy + rr], fill=cor)


def _passaros(d: ImageDraw.ImageDraw, box: tuple, t: float, seed: int = 55,
              n: int = 3) -> None:
    """Pássaros em "V" deslizando pelo céu (função de t)."""
    x0, y0, x1, y1 = box
    larg = x1 - x0
    for i in range(n):
        r0 = _rand(seed, i)
        x = int(x0 + ((r0 * larg + t * 26.0) % larg))
        y = int(y0 + 40 + _rand(seed, i + 30) * max(20, (y1 - y0) * 0.3))
        s = 10 + int(_rand(seed, i + 60) * 8)
        bate = int(3 * math.sin(t * 6.0 + i * 2.0))
        d.line([(x - s, y - bate), (x, y), (x + s, y - bate)], fill=(40, 45, 60), width=4)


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
    """Água com ondas se movendo (linhas que deslizam com t) + reflexos."""
    x0, y0, x1, y1 = box
    d.rectangle([x0, y0, x1, y1], fill=cor)
    # faixa de reflexo do sol (clara, tremendo)
    for i in range(8):
        xx = (x0 + x1) // 2 + int((_rand(77, i) - 0.5) * 260)
        yy = y0 + 8 + i * ((y1 - y0) // 9)
        larg = 18 + i * 8
        d.line([(xx - larg, yy), (xx + larg, yy)], fill=(255, 240, 190), width=4)
    for k in range(6):
        y = y0 + 14 + k * ((y1 - y0) // 6)
        fase = t * (1.2 + k * 0.25)
        pts = []
        for x in range(x0, x1 + 1, 24):
            pts.append((x, y + int(5 * math.sin(x * 0.02 + fase))))
        d.line(pts, fill=(200, 230, 245), width=3)


# ---------------------------------------------------------------------------
# Vegetação anime: folha, planta, árvore, grama, montanhas
# ---------------------------------------------------------------------------
def _folha(d: ImageDraw.ImageDraw, cx: int, cy: int, ang_graus: float, comp: int,
           larg: int, cor: tuple, cor_veia: tuple | None = None) -> None:
    """Uma folha: losango alongado apontando para ``ang_graus`` (0 = cima),
    com nervura central. A folha é um polígono — gira de verdade."""
    a = math.radians(ang_graus)
    dx, dy = math.sin(a), -math.cos(a)  # direção da ponta
    px, py = math.cos(a), math.sin(a)   # perpendicular
    ponta = (cx + dx * comp, cy + dy * comp)
    base = (cx - dx * comp * 0.15, cy - dy * comp * 0.15)
    lado1 = (cx + px * larg, cy + py * larg)
    lado2 = (cx - px * larg, cy - py * larg)
    d.polygon([base, lado1, ponta, lado2], fill=cor, outline=TRAÇO, width=2)
    if cor_veia is not None:
        d.line([base, ponta], fill=cor_veia, width=2)


def _planta(d: ImageDraw.ImageDraw, x: int, y_chao: int, t: float = 0.0, fase: float = 0.0,
            escala: float = 1.0, cor_vaso: tuple = (150, 60, 50)) -> None:
    """Planta em vaso anime: vaso com borda e brilho, terra, folhas em
    camadas balançando (t=0: pose neutra, igual à antiga)."""
    e = escala
    # vaso: trapézio com borda, lado da luz mais claro
    d.polygon([(x - 45 * e, y_chao - 30 * e), (x + 45 * e, y_chao - 30 * e),
               (x + 30 * e, y_chao + 55 * e), (x - 30 * e, y_chao + 55 * e)],
              fill=cor_vaso, outline=TRAÇO, width=4)
    d.rectangle([x - 50 * e, y_chao - 48 * e, x + 50 * e, y_chao - 26 * e],
                fill=_claro(cor_vaso, 25), outline=TRAÇO, width=4)
    d.ellipse([x - 42 * e, y_chao - 46 * e, x + 42 * e, y_chao - 30 * e],
              fill=(60, 40, 25))
    # folhas em 3 camadas (trás escura, meio, frente clara), balançando
    for camada, cor_f in ((0, (28, 88, 48)), (1, (40, 120, 60)), (2, (62, 150, 78))):
        for ang, comp in ((-58, 130), (-30, 175), (0, 200), (30, 175), (58, 130)):
            if (camada == 0 and abs(ang) < 30) or (camada == 2 and abs(ang) > 40):
                continue
            bal = 6.0 * math.sin(t * 1.1 + fase + camada * 0.7) * (comp / 200.0)
            cx = x + int(math.sin(math.radians(ang)) * comp * 0.45) + int(bal)
            cy = y_chao - 40 * e - int(math.cos(math.radians(ang)) * comp * 0.55)
            _folha(d, cx, cy, ang + bal * 0.4, int(comp * 0.52 * e), int(24 * e),
                   cor_f, _esc(cor_f, 30))


def _planta_colada(tela: Image.Image, x: int, y_chao: int, t: float = 0.0,
                   fase: float = 0.0, escala: float = 1.0,
                   cor_vaso: tuple = (150, 60, 50)) -> None:
    """Planta desenhada num recorte ao redor dela e colada na tela.

    Mesmos pixels que ``_planta`` direto na tela cheia: as folhas são
    polígonos com outline (~4,5 ms cada no canvas 1080x1920, ~0,4 ms
    no recorte 350x320) e a planta tem ~22 folhas por quadro.
    """
    _colar(tela, (x - 175, y_chao - 260, x + 175, y_chao + 60),
           lambda dd, ox, oy: _planta(dd, x - ox, y_chao - oy, t, fase,
                                      escala, cor_vaso))


def _desenhar_arvore(d: ImageDraw.ImageDraw, x: int, y_chao: int, t: float,
                     fase: float = 0.0, escala: float = 1.0, vento: float = 1.0,
                     tons: tuple | None = None) -> None:
    """Árvore anime: tronco com textura e galhos, copa em 3 camadas de
    cel (trás escura, meio, frente iluminada) com borda recortada,
    folhas caindo. A copa inclina com o vento — sin(t)."""
    balanco = 10.0 * vento * math.sin(t * 1.3 + fase)
    escuro, meio, claro = tons or ((32, 90, 48), (45, 120, 60), (66, 152, 80))
    tronco_h = int(150 * escala)
    # tronco com textura (linhas da casca) + galho
    d.polygon([(x - int(14 * escala), y_chao), (x + int(14 * escala), y_chao),
               (x + int(8 * escala), y_chao - tronco_h), (x - int(8 * escala), y_chao - tronco_h)],
              fill=(90, 60, 35), outline=TRAÇO, width=3)
    d.line([(x, y_chao - tronco_h + 20), (x + int(40 * escala), y_chao - tronco_h - 40)],
           fill=(70, 45, 25), width=7)
    d.line([(x - 4, y_chao - 30), (x - 2, y_chao - tronco_h + 10)], fill=(70, 45, 25), width=3)
    cx, cy = x + int(balanco), y_chao - tronco_h - int(70 * escala)
    r = int(95 * escala)
    # copa em camadas: trás escura deslocada p/ longe da luz, meio, frente clara
    d.ellipse([cx - r - 18, cy - r + 6, cx + r - 18, cy + r + 6], fill=escuro, outline=TRAÇO, width=4)
    d.ellipse([cx - r + 6, cy - r - 8, cx + r + 6, cy + r - 8], fill=meio, outline=TRAÇO, width=3)
    d.ellipse([cx - r // 2, cy - r - 30, cx + r // 2, cy - r + 40], fill=claro)
    # borda recortada: bolinhas de folha ao longo da copa
    for i in range(9):
        ang = math.pi * (0.08 + 0.84 * i / 8.0)
        bx = cx + int(math.cos(ang) * r * 0.92)
        by = cy - int(math.sin(ang) * r * 0.85)
        d.ellipse([bx - 16, by - 16, bx + 16, by + 16], fill=claro, outline=TRAÇO, width=2)
    # folhas caindo (ciclo de 6 s, função de t)
    for i in range(4):
        ciclo = (t * 0.5 + _rand(63, i) * 2.0) % 2.0
        fx = cx + int((_rand(63, i + 10) - 0.5) * 260 + 30 * math.sin(t * 2.0 + i))
        fy = cy + int(ciclo * 160)
        d.ellipse([fx - 5, fy - 3, fx + 5, fy + 3], fill=(90, 160, 70))


def _arvore_colada(tela: Image.Image, x: int, y_chao: int, t: float,
                   fase: float = 0.0, escala: float = 1.0, vento: float = 1.0,
                   tons: tuple | None = None) -> None:
    """Árvore desenhada num recorte ao redor dela e colada na tela.

    Mesmos pixels que ``_desenhar_arvore`` direto na tela cheia: o
    tronco é um polígono com outline (~4,5 ms no canvas 1080x1920).
    O recorte cobre tronco, copa (com balanço do vento) e folhas caindo.
    """
    e = max(1.0, float(escala))
    _colar(tela, (int(x - 200 * e), int(y_chao - 360 * e),
                  int(x + 200 * e), y_chao + 110),
           lambda dd, ox, oy: _desenhar_arvore(dd, x - ox, y_chao - oy, t,
                                               fase, escala, vento, tons))


def _grama_primeiro_plano(d: ImageDraw.ImageDraw, y0: int, y1: int, t: float,
                          cor: tuple = (28, 70, 38), n: int = 34, seed: int = 13) -> None:
    """Primeiro plano escuro e detalhado: faixa de grama com folhas
    balançando + flores. Fica na base do quadro (perto da câmera)."""
    d.rectangle([0, y0, W, y1], fill=cor)
    for i in range(n):
        x = int(20 + _rand(seed, i) * (W - 40))
        # duas fileiras: base do quadro e meio da faixa (textura no meio)
        base_y = y1 if i % 2 == 0 else y0 + 150
        h = 26 + int(_rand(seed, i + 30) * 34)
        dx = int(6 * math.sin(t * 1.6 + i))
        d.line([(x, base_y), (x + dx, base_y - h)], fill=_claro(cor, 35), width=5)
        d.line([(x + 8, base_y), (x + 8 + dx, base_y - h + 12)],
               fill=_claro(cor, 18), width=4)
    # flores no primeiro plano (espalhadas pela faixa, não só embaixo)
    for i in range(12):
        x = int(60 + _rand(seed, i + 70) * (W - 120))
        y = y0 + 30 + int(_rand(seed, i + 90) * (y1 - y0 - 60))
        for dx, dy in ((-7, 0), (7, 0), (0, -7), (0, 7)):
            d.ellipse([x + dx - 5, y + dy - 5, x + dx + 5, y + dy + 5],
                      fill=(255, 220, 90) if i % 2 == 0 else (255, 150, 180))
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 140, 40))


def _montanhas(d: ImageDraw.ImageDraw, y_horiz: int, t: float = 0.0) -> None:
    """Montanhas em 2 planos com perspectiva atmosférica: longe pálida e
    azulada (com neve), perto verde escura."""
    # plano de fundo (longe, pálido) + sombreamento cel na encosta direita
    d.polygon([(0, y_horiz), (220, y_horiz - 300), (430, y_horiz)], fill=(140, 165, 185))
    d.polygon([(220, y_horiz - 300), (430, y_horiz), (220, y_horiz)], fill=(118, 144, 164))
    d.polygon([(200, y_horiz - 280), (220, y_horiz - 300), (245, y_horiz - 272)],
              fill=(245, 248, 252))
    d.polygon([(380, y_horiz), (640, y_horiz - 350), (900, y_horiz)], fill=(125, 150, 175))
    d.polygon([(640, y_horiz - 350), (900, y_horiz), (640, y_horiz)], fill=(104, 128, 154))
    d.polygon([(610, y_horiz - 322), (640, y_horiz - 350), (672, y_horiz - 318)],
              fill=(245, 248, 252))
    # plano próximo (perto, verde escuro, com textura de mata)
    d.polygon([(0, y_horiz), (300, y_horiz - 210), (620, y_horiz)], fill=(62, 96, 66))
    d.polygon([(300, y_horiz - 210), (620, y_horiz), (300, y_horiz)], fill=(50, 80, 54))
    d.polygon([(520, y_horiz), (780, y_horiz - 240), (1080, y_horiz)], fill=(52, 84, 58))
    d.polygon([(780, y_horiz - 240), (1080, y_horiz), (780, y_horiz)], fill=(42, 70, 48))
    for i in range(12):
        x = int(40 + _rand(47, i) * 1000)
        y = y_horiz - 30 - int(_rand(47, i + 20) * 130)
        d.ellipse([x - 14, y - 20, x + 14, y + 20], fill=(40, 70, 46))


def _relogio_parede(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, t: float,
                    hora_inicial: float = 9.0) -> None:
    """Relógio de parede anime: aro, marcadores, ponteiros ANDANDO
    (1 s de cena = 1 min) e brilho no vidro."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255), outline=TRAÇO, width=5)
    d.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], outline=(180, 180, 190), width=2)
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        x1 = cx + int(math.cos(ang) * (r - 8))
        y1 = cy + int(math.sin(ang) * (r - 8))
        x2 = cx + int(math.cos(ang) * (r - 16 if i % 3 == 0 else r - 12))
        y2 = cy + int(math.sin(ang) * (r - 16 if i % 3 == 0 else r - 12))
        d.line([(x1, y1), (x2, y2)], fill=TRAÇO, width=4 if i % 3 == 0 else 2)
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
    # brilho do vidro (diagonal)
    d.polygon([(cx - r + 12, cy - r + 22), (cx - r + 30, cy - r + 8),
               (cx - 6, cy + 4), (cx - 22, cy + 12)], fill=(255, 255, 255))


def _mesa(d: ImageDraw.ImageDraw, x0: int, y: int, x1: int, cor: tuple) -> None:
    """Mesa simples (legado): tampo com brilho + pernas. Mantida por
    compatibilidade; as mesas anime usam _mesa_escritorio/_mesa_presidencia."""
    d.rectangle([x0, y, x1, y + 26], fill=cor, outline=TRAÇO, width=5)
    d.rectangle([x0 + 8, y + 4, x1 - 8, y + 12], fill=_claro(cor, 30))
    d.rectangle([x0 + 20, y + 26, x0 + 44, y + 130], fill=_esc(cor), outline=TRAÇO, width=4)
    d.rectangle([x1 - 44, y + 26, x1 - 20, y + 130], fill=_esc(cor), outline=TRAÇO, width=4)


def _rodapé_neutro(d: ImageDraw.ImageDraw) -> None:
    """Faixa inferior neutra (dessaturada) — nunca dispara a borda colorida."""
    d.rectangle([0, H - 70, W, H], fill=(52, 44, 38))


# ---------------------------------------------------------------------------
# Piso de madeira em perspectiva + parede com painéis (interiores anime)
# ---------------------------------------------------------------------------
def _piso_madeira(d: ImageDraw.ImageDraw, img: Image.Image, y_horiz: int, vp_x: int,
                  cor: tuple, luz_x0: int | None = None, luz_x1: int | None = None) -> None:
    """Piso de tábuas com ponto de fuga: tábuas em leque convergindo para
    o VP no horizonte, juntas horizontais com espaçamento em perspectiva,
    veios de madeira e faixa de brilho da luz da janela."""
    base = cor
    d.rectangle([0, y_horiz, W, H], fill=base)
    # tábuas em leque suave convergindo para o VP (leque fechado: as
    # tábuas do piso real são quase paralelas — o leque exagerado virava
    # "raios de sol no chão")
    n = 16
    for i in range(n):
        bx0 = vp_x + (i - n // 2) * 170
        bx1 = vp_x + (i + 1 - n // 2) * 170
        tom = _claro(base, 8) if i % 2 == 0 else _esc(base, 8)
        d.polygon([(vp_x, y_horiz), (bx0, H), (bx1, H)], fill=tom)
        d.line([(vp_x, y_horiz), (bx0, H)], fill=_esc(base, 40), width=2)
        # veios da madeira ao longo da tábua
        for k in range(3):
            r0 = _rand(83, i * 10 + k)
            gx0 = int(bx0 + (bx1 - bx0) * (0.25 + 0.5 * r0))
            gy0 = int(y_horiz + (H - y_horiz) * (0.3 + 0.45 * r0))
            d.line([(vp_x + int((gx0 - vp_x) * 0.12), y_horiz + 60),
                    (gx0, gy0)], fill=_esc(base, 22), width=2)
    # juntas horizontais (espaçamento cresce para perto da câmera)
    for k in range(1, 7):
        frac = (k / 6.0) ** 2
        y = int(y_horiz + (H - y_horiz) * frac)
        d.line([(0, y), (W, y)], fill=_esc(base, 45), width=3)
        # emendas das tábuas (tracinhos verticais alternados por fileira)
        for i in range(n):
            if (i + k) % 2 == 0:
                bx = vp_x + (i - n // 2) * 170 + int(85 * frac)
                d.line([(bx, y), (bx, min(H, y + 26))], fill=_esc(base, 45), width=2)
    # brilho da luz da janela no piso (faixa clara em alfa, lado da janela)
    if luz_x0 is not None and luz_x1 is not None:
        _mesclar(img, lambda dd: dd.polygon(
            [(luz_x0, y_horiz + 40), (luz_x1, y_horiz + 40),
             (luz_x1 + 220, H), (luz_x0 - 120, H)], fill=(255, 240, 200, 38)))


def _parede_paineis(d: ImageDraw.ImageDraw, img: Image.Image, y_horiz: int,
                    cor: tuple, cor2: tuple, painel_escuro: bool = False) -> None:
    """Parede anime: gradiente, painéis verticais com moldura, faixa de
    cadeira (chair rail) e rodapé. ``painel_escuro`` = madeira escura
    (presidência) em vez de parede clara."""
    _gradiente_vertical(img, (0, 0, W, y_horiz), cor, cor2)
    # painéis verticais
    for x in range(0, W, 180):
        if painel_escuro:
            d.rectangle([x + 10, 40, x + 170, y_horiz - 40], outline=_claro(cor2, 18), width=4)
            d.rectangle([x + 22, 52, x + 158, y_horiz - 52], outline=(201, 162, 39), width=2)
        else:
            d.rectangle([x + 10, 60, x + 170, y_horiz - 200], outline=_esc(cor, 22), width=4)
    # faixa de cadeira + rodapé
    d.rectangle([0, y_horiz - 210, W, y_horiz - 196], fill=_esc(cor2, 15))
    d.rectangle([0, y_horiz - 34, W, y_horiz], fill=_esc(cor2, 45))
    d.line([(0, y_horiz - 34), (W, y_horiz - 34)], fill=_claro(cor2, 25), width=3)


def _feixe_luz_janela(tela: Image.Image, jan: tuple, y_chao: int, t: float,
                      cor: tuple = (255, 235, 170), alfa: int = 18,
                      fator: float = 1.0) -> None:
    """Volume de luz da janela: feixe em leque da janela até o piso +
    poeira flutuando dentro dele (função de t). ``fator`` modula a força
    do feixe (clima emocional: 0.7 na humilhação, 1.5 na revelação)."""
    x0, _y0, x1, y1 = jan
    # o feixe abre para o lado oposto à janela (luz entra em ângulo);
    # alfa baixo: o feixe é volume de luz, não uma placa clara no chão
    dx = 170 if x0 < W // 2 else -170
    # recorte ao redor do feixe: os dois _mesclar antigos criavam um
    # overlay da tela cheia cada (~26 ms) para um feixe de ~800x850 px.
    def _feixe(dd, ox, oy):
        dd.polygon([(x0 - ox, y1 - oy), (x1 - ox, y1 - oy),
                    (x1 + dx - ox, y_chao - oy), (x0 + dx - ox, y_chao - oy)],
                   fill=(*cor, int(alfa * fator)))
        for i in range(8):
            x = int(x0 + 40 + _rand(9, i) * (x1 - x0 - 80) + dx * 0.5
                    + 14 * math.sin(t * 0.6 + i * 2.0))
            y = int(y1 + 40 + _rand(9, i + 20) * (y_chao - y1 - 80)
                    + 10 * math.cos(t * 0.5 + i))
            dd.ellipse([x - ox - 3, y - oy - 3, x - ox + 3, y - oy + 3],
                       fill=(255, 240, 200, 130))
    _colar(tela, (min(x0, x0 + dx) - 10, y1 - 10,
                  max(x1, x1 + dx) + 10, y_chao + 10), _feixe)


_VEU_SOLIDO: dict[tuple, Image.Image] = {}
"""Imagens sólidas 1080x1920 por cor de véu (cache do _luz_viva/_veu)."""


def _veu_solido(cor: tuple) -> Image.Image:
    img = _VEU_SOLIDO.get(cor)
    if img is None:
        if len(_VEU_SOLIDO) > 8:
            _VEU_SOLIDO.clear()
        img = Image.new("RGBA", (W, H), (*cor, 255))
        _VEU_SOLIDO[cor] = img
    return img


def _aplicar_veu(tela: Image.Image, cor: tuple, alfa: int) -> None:
    """Véu uniforme de cor ``cor`` com opacidade ``alfa`` (0-255).

    ``Image.blend`` (~16 ms no quadro cheio) faz exatamente a mesma
    mistura que o overlay + ``alpha_composite`` antigo (~26 ms + o
    custo de criar o overlay): resultado = tela*(1-a) + cor*a.
    """
    if alfa <= 0:
        return
    if alfa >= 255:
        tela.paste(_veu_solido(cor), (0, 0))
        return
    tela.paste(Image.blend(tela, _veu_solido(cor), alfa / 255.0), (0, 0))


def _luz_viva(tela: Image.Image, t: float, intensidade: float = 14.0,
              quente: bool = True) -> None:
    """Luz ambiente que respira: véu quente/frio cuja opacidade varia com t."""
    alfa = int(intensidade + 8.0 * math.sin(t * 0.5))
    cor = (255, 220, 150) if quente else (170, 200, 255)
    _aplicar_veu(tela, cor, max(0, alfa))

# ---------------------------------------------------------------------------
# Clima emocional da cena (prompt mestre definitivo, §5/§6/§9): a luz e a
# atmosfera do cenário acompanham o arco emocional — a cena da humilhação
# NÃO tem a mesma luz da cena da revelação. Estado opcional
# ``clima_emocional`` (não confundir com ``clima`` do octógono):
# neutro | opressivo | tensao | amanhecer | revelacao.
# O véu é uniforme e NÃO muda a geometria do cômodo (continuidade §10).
# ---------------------------------------------------------------------------
CLIMAS_EMOCIONAIS = {
    # clima -> (véu RGBA sobre o quadro, fator do feixe de luz da janela)
    "neutro": (None, 1.0),
    "opressivo": ((72, 96, 132, 30), 0.7),    # humilhação: luz fria e dura
    "tensao": ((96, 106, 126, 20), 0.85),     # silêncio pesado, suspense
    "amanhecer": ((255, 226, 178, 16), 1.0),  # manhã seguinte: pálido, calmo
    "revelacao": ((255, 205, 118, 24), 1.5),  # virada: dourado e quente
}


def _clima_emocional(estado: dict) -> tuple:
    """(véu RGBA ou None, fator do feixe) do clima emocional do estado."""
    return CLIMAS_EMOCIONAIS.get(str(estado.get("clima_emocional", "neutro")),
                                 (None, 1.0))


def _veu_clima_emocional(tela: Image.Image, estado: dict) -> None:
    """Véu atmosférico do clima emocional (mesclado de verdade)."""
    veu, _fator = _clima_emocional(estado)
    if veu is not None:
        _aplicar_veu(tela, veu[:3], veu[3])


# ---------------------------------------------------------------------------
# Janela anime: céu vivo + skyline em 2 planos + vidro + cortinas
# ---------------------------------------------------------------------------
def _skyline(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, t: float,
             hora_dia: float, seed: int = 5) -> None:
    """Skyline em 2 planos com perspectiva atmosférica: prédios distantes
    pálidos, prédios próximos escuros com janelas (acesas à noite)."""
    noite = hora_dia < 5.5 or hora_dia >= 19.0
    larg = x1 - x0
    # plano distante (pálido, sem janelas)
    x = x0
    i = 0
    while x < x1 - 30:
        bw = 46 + int(_rand(seed, i) * 50)
        bh = int((y1 - y0) * (0.25 + _rand(seed, i + 40) * 0.30))
        cor = (150, 165, 195) if not noite else (38, 42, 66)
        d.rectangle([x, y1 - bh, x + bw, y1], fill=cor)
        x += bw + 6
        i += 1
    # plano próximo (escuro, com janelas)
    x = x0 + 8
    i = 0
    while x < x1 - 40:
        bw = 52 + int(_rand(seed, i + 100) * 56)
        bh = int((y1 - y0) * (0.40 + _rand(seed, i + 140) * 0.35))
        cor = (90, 110, 140) if not noite else (24, 28, 48)
        d.rectangle([x, y1 - bh, x + bw, y1], fill=cor, outline=TRAÇO, width=2)
        # antena em alguns prédios
        if _rand(seed, i + 180) > 0.7:
            d.line([(x + bw // 2, y1 - bh), (x + bw // 2, y1 - bh - 26)], fill=TRAÇO, width=4)
            if noite and int(t * 2 + i) % 2 == 0:
                d.ellipse([x + bw // 2 - 4, y1 - bh - 32, x + bw // 2 + 4, y1 - bh - 24],
                          fill=(255, 60, 60))
        # janelas
        for wy in range(y1 - bh + 14, y1 - 8, 30):
            for wx in range(x + 9, x + bw - 12, 20):
                if noite:
                    acesa = (wx * 7 + wy * 3 + int(t * 0.5)) % 4 == 0
                    if acesa:
                        d.rectangle([wx, wy, wx + 9, wy + 13], fill=(255, 220, 120))
                    else:
                        d.rectangle([wx, wy, wx + 9, wy + 13], fill=(50, 55, 75))
                else:
                    d.rectangle([wx, wy, wx + 9, wy + 13],
                                fill=(200, 225, 245) if _rand(seed, wx + wy) > 0.45
                                else (255, 230, 150))
        x += bw + 10
        i += 1


def _cortina(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int,
             cor: tuple, lado: str = "esquerda") -> None:
    """Cortina anime: painel com pregas verticais (luz e sombra por dobra)
    e barra superior. ``lado`` indica de que lado da janela ela pende."""
    d.rectangle([x0, y0, x1, y1], fill=cor, outline=TRAÇO, width=3)
    # pregas: faixas alternadas claro/escuro
    larg = max(8, (x1 - x0) // 4)
    for i in range(4):
        px0 = x0 + i * larg
        px1 = min(x1, px0 + larg)
        if i % 2 == 0:
            d.rectangle([px0, y0, px1, y1], fill=_claro(cor, 22))
        else:
            d.rectangle([px0, y0, px1, y1], fill=_esc(cor, 22))
        d.line([(px0, y0), (px0, y1)], fill=_esc(cor, 40), width=2)
    # barra da cortina
    d.rectangle([x0 - 8, y0 - 12, x1 + 8, y0 + 2], fill=(60, 45, 30), outline=TRAÇO, width=3)
    # laço que prende a cortina ao lado
    if lado == "esquerda":
        d.polygon([(x1 - 6, y0 + (y1 - y0) // 2 - 40), (x1 + 26, y0 + (y1 - y0) // 2),
                   (x1 - 6, y0 + (y1 - y0) // 2 + 40)], fill=_esc(cor, 30), outline=TRAÇO, width=3)
    else:
        d.polygon([(x0 + 6, y0 + (y1 - y0) // 2 - 40), (x0 - 26, y0 + (y1 - y0) // 2),
                   (x0 + 6, y0 + (y1 - y0) // 2 + 40)], fill=_esc(cor, 30), outline=TRAÇO, width=3)


def _janela(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, ceu: tuple,
            noite: bool = False) -> None:
    """Janela com skyline — versão estática legada (t=0)."""
    _janela_animada(d, x0, y0, x1, y1, t=0.0, hora_dia=10.0 if not noite else 22.0)


_JANELA_CACHE: dict = {}
"""Camadas estáticas da janela: (camada, topo, bx0, by0) por chave.
Limitado a 6 entradas (~3 MB cada); a janela é a mesma em todas as
cenas com os mesmos parâmetros, então o cache vale também entre cenas."""
_JANELA_CACHE_MAX = 6


def _janela_animada(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int,
                    t: float, hora_dia: float = 10.0, ceu_fixo: tuple | None = None,
                    img: Image.Image | None = None,
                    vista: str = "cidade", cor_cortina: tuple = (232, 214, 180)) -> None:
    """Janela VIVA em padrão anime: céu em gradiente pela hora do dia, sol
    andando, nuvens volumosas deslizando, skyline em 2 planos com janelas
    acesas à noite, reflexo no vidro, esquadrias com profundidade,
    cortinas com pregas e peitoril com sombra.

    O conteúdo é desenhado numa camada do tamanho da janela (nunca
    vaza para fora) e colado em ``img``; sem ``img``, desenha direto em
    ``d`` (legado).

    OTIMIZAÇÃO (medido: ~41 ms/quadro antes): a janela era redesenhada
    inteira a cada quadro — gradiente, skyline com centenas de janelas,
    cortinas, esquadrias. Só nuvens, pássaros, raios do sol, estrelas
    e árvores se movem com t. O resto (gradiente, skyline, sol/lua,
    reflexo, esquadrias, cortinas, peitoril) é construído 1x por chave
    e reutilizado; por quadro só se copia a camada estática e se
    desenham os elementos móveis (~3-4 ms). À noite a chave inclui
    ``int(t*2)`` (o pisca das antenas/janelas muda a cada 0,5 s).
    Diferença visual residual: nuvens e raios passam a ser desenhados
    por cima do topo dos prédios (antes ficavam atrás deles) — numa
    faixa de ~2% da altura da janela, imperceptível.
    """
    topo, base, cor_sol = _ceu_por_hora(hora_dia)
    if ceu_fixo is not None:
        topo, base = ceu_fixo, _mistura(ceu_fixo, (255, 255, 255), 0.35)
    noite = hora_dia < 5.5 or hora_dia >= 19.0
    lw, lh = max(1, x1 - x0), max(1, y1 - y0)
    if img is None:
        # caminho legado (t=0, sem camada): inalterado
        d.rectangle([x0, y0, x1, y1], fill=base)
        if noite:
            _desenhar_estrelas(d, (x0, y0, x1, y1), t)
        else:
            _desenhar_nuvens(d, (x0, y0, x1, y1), t, seed=7)
        if vista == "cidade":
            _skyline(d, x0, int(y0 + (y1 - y0) * 0.45), x1, y1, t, hora_dia)
        elif vista == "cidade_alta":
            _skyline(d, x0, int(y0 + (y1 - y0) * 0.62), x1, y1, t, hora_dia)
        d.rectangle([x0 - 10, y0 - 10, x1 + 10, y1 + 10], outline=(96, 66, 40), width=14)
        d.rectangle([x0 - 10, y0 - 10, x1 + 10, y1 + 10], outline=TRAÇO, width=3)
        d.rectangle([x0, y0, x1, y1], outline=TRAÇO, width=8)
        d.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=(200, 170, 120), width=3)
        d.line([(x0, (y0 + y1) // 2), (x1, (y0 + y1) // 2)], fill=TRAÇO, width=6)
        d.line([((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1)], fill=TRAÇO, width=6)
        d.rectangle([x0 - 22, y1 + 10, x1 + 22, y1 + 30], fill=(220, 200, 160),
                    outline=TRAÇO, width=4)
        d.rectangle([x0 - 22, y1 + 30, x1 + 22, y1 + 38], fill=_esc((220, 200, 160), 60))
        larg_cort = max(46, (x1 - x0) // 6)
        _cortina(d, x0 - 34, y0 - 30, x0 + larg_cort, y1 + 10, cor_cortina, "esquerda")
        _cortina(d, x1 - larg_cort, y0 - 30, x1 + 34, y1 + 10, cor_cortina, "direita")
        return
    # --- camada estática (1x por chave) ---------------------------------
    piscar = int(t * 2.0) if noite else 0
    chave = (x0, y0, x1, y1, round(hora_dia, 3), vista, cor_cortina, ceu_fixo, piscar)
    ent = _JANELA_CACHE.get(chave)
    if ent is None:
        camada_est = Image.new("RGBA", (lw, lh), (0, 0, 0, 255))
        dc = ImageDraw.Draw(camada_est, "RGBA")
        _gradiente_vertical(camada_est, (0, 0, lw, lh), topo, base)
        if noite:
            lx, ly = _pos_sol(hora_dia, (0, 0, lw, lh))
            dc.ellipse([lx - 42, ly - 42, lx + 42, ly + 42], fill=(235, 235, 240),
                       outline=TRAÇO, width=3)
            dc.ellipse([lx - 28, ly - 12, lx - 8, ly + 8], fill=(200, 200, 210))
            dc.ellipse([lx + 4, ly + 10, lx + 20, ly + 26], fill=(200, 200, 210))
            _colar(camada_est, (lx - 70, ly - 70, lx + 70, ly + 70),
                   lambda dd, ox, oy: dd.ellipse(
                       [lx - ox - 62, ly - oy - 62, lx - ox + 62, ly - oy + 62],
                       fill=(220, 225, 255, 45)))
        else:
            sx, sy = _pos_sol(hora_dia, (0, 0, lw, lh))
            _desenhar_sol(dc, sx, sy, 40, cor_sol, 0.0, raios=False, tela=camada_est)
        if vista == "cidade":
            _skyline(dc, 0, int(lh * 0.45), lw, lh, t, hora_dia)
        elif vista == "cidade_alta":
            # vista de cima (dona do prédio): prédios baixos, muito céu
            _skyline(dc, 0, int(lh * 0.62), lw, lh, t, hora_dia)
        elif vista == "jardim":
            # árvores ficam na parte DINÂMICA (balançam); aqui só a cerca
            dc.rectangle([0, lh - 60, lw, lh], fill=(70, 120, 70))
            for gx in range(10, lw, 46):
                dc.line([(gx, lh - 60), (gx, lh - 18)], fill=(240, 240, 230), width=5)
            dc.rectangle([0, lh - 52, lw, lh - 44], fill=(240, 240, 230))
        # reflexo no vidro: faixas diagonais claras (alfa)
        ov = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.polygon([(lw * 0.15, 0), (lw * 0.35, 0), (lw * 0.05, lh), (-lw * 0.15, lh)],
                   fill=(255, 255, 255, 42))
        od.polygon([(lw * 0.55, 0), (lw * 0.65, 0), (lw * 0.35, lh), (lw * 0.25, lh)],
                   fill=(255, 255, 255, 26))
        camada_est.alpha_composite(ov)
        # topo estático (esquadrias + peitoril + cortinas) num overlay
        # recortado, em coordenadas relativas à sua origem
        bx0, by0 = max(0, x0 - 40), max(0, y0 - 40)
        bw, bh = (x1 + 40) - bx0, (y1 + 40) - by0
        topo_img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        dt = ImageDraw.Draw(topo_img, "RGBA")
        dt.rectangle([x0 - 10 - bx0, y0 - 10 - by0, x1 + 10 - bx0, y1 + 10 - by0],
                     outline=(96, 66, 40), width=14)
        dt.rectangle([x0 - 10 - bx0, y0 - 10 - by0, x1 + 10 - bx0, y1 + 10 - by0],
                     outline=TRAÇO, width=3)
        dt.rectangle([x0 - bx0, y0 - by0, x1 - bx0, y1 - by0], outline=TRAÇO, width=8)
        dt.rectangle([x0 + 6 - bx0, y0 + 6 - by0, x1 - 6 - bx0, y1 - 6 - by0],
                     outline=(200, 170, 120), width=3)
        dt.line([(x0 - bx0, (y0 + y1) // 2 - by0), (x1 - bx0, (y0 + y1) // 2 - by0)],
                fill=TRAÇO, width=6)
        dt.line([((x0 + x1) // 2 - bx0, y0 - by0), ((x0 + x1) // 2 - bx0, y1 - by0)],
                fill=TRAÇO, width=6)
        dt.rectangle([x0 - 22 - bx0, y1 + 10 - by0, x1 + 22 - bx0, y1 + 30 - by0],
                     fill=(220, 200, 160), outline=TRAÇO, width=4)
        dt.rectangle([x0 - 22 - bx0, y1 + 30 - by0, x1 + 22 - bx0, y1 + 38 - by0],
                     fill=_esc((220, 200, 160), 60))
        larg_cort = max(46, (x1 - x0) // 6)
        _cortina(dt, x0 - 34 - bx0, y0 - 30 - by0, x0 + larg_cort - bx0, y1 + 10 - by0,
                 cor_cortina, "esquerda")
        _cortina(dt, x1 - larg_cort - bx0, y0 - 30 - by0, x1 + 34 - bx0, y1 + 10 - by0,
                 cor_cortina, "direita")
        ent = (camada_est, topo_img, bx0, by0)
        if len(_JANELA_CACHE) >= _JANELA_CACHE_MAX:
            _JANELA_CACHE.pop(next(iter(_JANELA_CACHE)))
        _JANELA_CACHE[chave] = ent
    camada_est, topo_img, bx0, by0 = ent
    # --- parte dinâmica por quadro (só o que se move com t) --------------
    camada = camada_est.copy()
    dc = ImageDraw.Draw(camada, "RGBA")
    if noite:
        _desenhar_estrelas(dc, (0, 0, lw, lh), t)
    else:
        sx, sy = _pos_sol(hora_dia, (0, 0, lw, lh))
        for i in range(12):  # raios girando (disco e halo já estão na estática)
            ang = math.radians(i * 30 + t * 6.0)
            dc.line([(sx + int(math.cos(ang) * 48), sy + int(math.sin(ang) * 48)),
                     (sx + int(math.cos(ang) * 74), sy + int(math.sin(ang) * 74))],
                    fill=cor_sol, width=7)
        _desenhar_nuvens(dc, (0, 0, lw, lh), t, seed=7)
        _passaros(dc, (0, 0, lw, lh), t)
    if vista == "jardim":
        _arvore_colada(camada, int(lw * 0.22), lh, t, fase=0.0, escala=0.55)
        _arvore_colada(camada, int(lw * 0.80), lh, t, fase=1.7, escala=0.45)
        # cerca por cima das árvores (mesma ordem do original)
        dc.rectangle([0, lh - 60, lw, lh], fill=(70, 120, 70))
        for gx in range(10, lw, 46):
            dc.line([(gx, lh - 60), (gx, lh - 18)], fill=(240, 240, 230), width=5)
        dc.rectangle([0, lh - 52, lw, lh - 44], fill=(240, 240, 230))
    img.paste(camada, (x0, y0))
    img.alpha_composite(topo_img, (bx0, by0))


# ---------------------------------------------------------------------------
# Móveis anime: mesa de escritório, cadeira, estante, quadro, tapete,
# luminária, porta, mesa da presidência
# ---------------------------------------------------------------------------
def _cadeira_escritorio(d: ImageDraw.ImageDraw, x: int, y_chao: int,
                        cor: tuple = (50, 60, 80), escala: float = 1.0,
                        tela: Image.Image | None = None) -> None:
    """Cadeira de escritório anime: base de 5 rodízios, pistão, assento,
    encosto com apoio lombar e braços."""
    e = escala
    # sombra de contato (mesclada de verdade — alfa via ImageDraw direto
    # substituiria o pixel e viraria preto chapado no RGB final)
    if tela is not None:
        _mesclar(tela, lambda dd: dd.ellipse(
            [x - 95 * e, y_chao - 8, x + 95 * e, y_chao + 18], fill=(0, 0, 0, 60)))
    else:
        d.ellipse([x - 95 * e, y_chao - 8, x + 95 * e, y_chao + 18], fill=(0, 0, 0, 60))
    # base de 5 rodízios
    for ang in (-70, -25, 25, 70, 180):
        a = math.radians(ang)
        rx = x + int(math.cos(a) * 78 * e)
        ry = y_chao - 6 + int(abs(math.sin(a)) * 10 * e)
        d.line([(x, y_chao - 14), (rx, ry)], fill=(40, 40, 45), width=int(10 * e))
        d.ellipse([rx - 12 * e, ry - 8, rx + 12 * e, ry + 12], fill=(30, 30, 35),
                  outline=TRAÇO, width=3)
    # pistão + assento + encosto
    d.rectangle([x - 10 * e, y_chao - 130 * e, x + 10 * e, y_chao - 10], fill=(120, 120, 130),
                outline=TRAÇO, width=3)
    d.rounded_rectangle([x - 85 * e, y_chao - 165 * e, x + 85 * e, y_chao - 115 * e],
                        radius=18, fill=cor, outline=TRAÇO, width=4)
    d.rounded_rectangle([x - 85 * e, y_chao - 165 * e, x + 85 * e, y_chao - 140 * e],
                        radius=18, fill=_claro(cor, 25))
    d.rounded_rectangle([x - 70 * e, y_chao - 330 * e, x + 70 * e, y_chao - 165 * e],
                        radius=24, fill=cor, outline=TRAÇO, width=4)
    d.rounded_rectangle([x - 70 * e, y_chao - 330 * e, x + 70 * e, y_chao - 300 * e],
                        radius=24, fill=_claro(cor, 25))
    d.rectangle([x - 40 * e, y_chao - 260 * e, x + 40 * e, y_chao - 235 * e],
                fill=_esc(cor, 25))  # apoio lombar
    # braços
    for sx in (-1, 1):
        d.line([(x + sx * 78 * e, y_chao - 165 * e), (x + sx * 78 * e, y_chao - 235 * e)],
               fill=(40, 40, 45), width=int(10 * e))
        d.rounded_rectangle([x + sx * 78 * e - 26 * e, y_chao - 248 * e,
                             x + sx * 78 * e + 26 * e, y_chao - 222 * e],
                            radius=10, fill=(40, 40, 45), outline=TRAÇO, width=3)


def _monitor(d: ImageDraw.ImageDraw, x0: int, y_base: int, larg: int = 150,
             alt: int = 95, cor_tela: tuple = (120, 190, 235), t: float = 0.0) -> None:
    """Monitor anime: tela com brilho (gráfico subindo), suporte e base.
    A tela pisca suavemente com t (luz da tela viva)."""
    brilho = 200 + int(30 * math.sin(t * 1.4 + x0))
    d.polygon([(x0 + larg // 2 - 8, y_base), (x0 + larg // 2 + 8, y_base),
               (x0 + larg // 2 + 26, y_base - 42), (x0 + larg // 2 - 26, y_base - 42)],
              fill=(45, 45, 52), outline=TRAÇO, width=3)
    d.rectangle([x0 + larg // 2 - 52, y_base - 6, x0 + larg // 2 + 52, y_base + 8],
                fill=(45, 45, 52), outline=TRAÇO, width=3)
    d.rectangle([x0, y_base - alt - 42, x0 + larg, y_base - 42], fill=(25, 25, 30),
                outline=TRAÇO, width=4)
    d.rectangle([x0 + 8, y_base - alt - 34, x0 + larg - 8, y_base - 50],
                fill=(cor_tela[0], cor_tela[1], min(255, brilho)))
    # gráfico subindo na tela + reflexo
    pts = [(x0 + 14, y_base - 62), (x0 + 50, y_base - 88), (x0 + 86, y_base - 72),
           (x0 + larg - 14, y_base - 100)]
    d.line(pts, fill=(255, 255, 255), width=4)
    d.polygon([(x0 + 14, y_base - 58), (x0 + 30, y_base - 58), (x0 + 14, y_base - 78)],
              fill=(255, 255, 255))


def _monitor_colado(tela: Image.Image, x0: int, y_base: int, larg: int = 150,
                    alt: int = 95, cor_tela: tuple = (120, 190, 235),
                    t: float = 0.0) -> None:
    """Monitor desenhado num recorte ao redor dele e colado na tela.

    Mesmos pixels que ``_monitor`` direto na tela cheia: o suporte e o
    gráfico são polígonos com outline (~4,5 ms cada no canvas cheio).
    """
    _colar(tela, (x0 - 10, y_base - alt - 50, x0 + larg + 10, y_base + 10),
           lambda dd, ox, oy: _monitor(dd, x0 - ox, y_base - oy, larg, alt,
                                       cor_tela, t))


def _mesa_escritorio(d: ImageDraw.ImageDraw, x0: int, y: int, x1: int,
                     cor: tuple, t: float = 0.0, com_monitor: bool = True,
                     tela: Image.Image | None = None) -> None:
    """Estação de trabalho anime: tampo de madeira com veios e brilho,
    pernas, monitor com gráfico, teclado, papéis, caneca e luminária de
    mesa. Sombra projetada no piso."""
    if tela is not None:
        _mesclar(tela, lambda dd: dd.ellipse(
            [x0 - 10, y + 128, x1 + 10, y + 158], fill=(0, 0, 0, 55)))
    else:
        d.ellipse([x0 - 10, y + 128, x1 + 10, y + 158], fill=(0, 0, 0, 55))
    # tampo com veio da madeira + brilho
    d.rectangle([x0, y, x1, y + 26], fill=cor, outline=TRAÇO, width=5)
    d.rectangle([x0 + 6, y + 4, x1 - 6, y + 11], fill=_claro(cor, 35))
    for k in range(3):
        gx = x0 + 40 + k * 120
        d.line([(gx, y + 16), (gx + 60, y + 20)], fill=_esc(cor, 25), width=2)
    # gaveteiro lateral
    d.rectangle([x1 - 110, y + 26, x1 - 14, y + 130], fill=_esc(cor, 15),
                outline=TRAÇO, width=4)
    for gy in (y + 44, y + 84):
        d.rectangle([x1 - 100, gy, x1 - 24, gy + 30], fill=_esc(cor, 30), outline=TRAÇO, width=3)
        d.line([(x1 - 76, gy + 15), (x1 - 48, gy + 15)], fill=(200, 200, 200), width=4)
    d.rectangle([x0 + 20, y + 26, x0 + 44, y + 130], fill=_esc(cor), outline=TRAÇO, width=4)
    if com_monitor:
        _monitor(d, (x0 + x1) // 2 - 150, y, larg=150, t=t)
        # teclado + papéis + caneca
        d.rounded_rectangle([(x0 + x1) // 2 - 60, y - 2, (x0 + x1) // 2 + 60, y + 16],
                            radius=6, fill=(230, 230, 235), outline=TRAÇO, width=3)
        for kx in range((x0 + x1) // 2 - 50, (x0 + x1) // 2 + 55, 14):
            d.line([(kx, y + 4), (kx, y + 11)], fill=(120, 120, 130), width=2)
        d.polygon([(x0 + 30, y - 4), (x0 + 110, y - 10), (x0 + 118, y + 8), (x0 + 38, y + 12)],
                  fill=(255, 255, 250), outline=TRAÇO, width=3)
        for ly in (-2, 3, 8):
            d.line([(x0 + 46, y + ly), (x0 + 100, y + ly - 2)], fill=(150, 150, 160), width=2)
        # caneca com café
        cx = x1 - 150
        d.rectangle([cx - 16, y - 34, cx + 16, y], fill=(122, 31, 43), outline=TRAÇO, width=3)
        d.arc([cx + 12, y - 26, cx + 34, y - 8], -90, 90, fill=TRAÇO, width=4)
        d.ellipse([cx - 12, y - 32, cx + 12, y - 24], fill=(90, 55, 30))


def _estante(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int,
             cor_madeira: tuple = (96, 62, 32)) -> None:
    """Estante anime: madeira com brilho, prateleiras com livros de cores
    e alturas variadas (alguns inclinados), um vaso e um troféu."""
    d.rectangle([x0, y0, x1, y1], fill=cor_madeira, outline=TRAÇO, width=6)
    d.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], fill=_esc(cor_madeira, 18))
    larg = x1 - x0
    n_prat = 3
    for pi in range(n_prat):
        py = y0 + 14 + (y1 - y0 - 28) * (pi + 1) // (n_prat + 1)
        d.rectangle([x0 + 12, py, x1 - 12, py + 10], fill=_claro(cor_madeira, 20),
                    outline=TRAÇO, width=3)
        # livros na prateleira
        bx = x0 + 20
        bi = 0
        while bx < x1 - 34:
            bw = 16 + int(_rand(97, pi * 20 + bi) * 12)
            bh = 44 + int(_rand(97, pi * 20 + bi + 50) * 26)
            cor_livro = ((122, 31, 43), (58, 110, 165), (46, 125, 79),
                         (201, 162, 39), (90, 60, 130), (200, 120, 60))[bi % 6]
            if _rand(97, pi * 20 + bi + 90) > 0.85:
                # livro inclinado
                d.polygon([(bx, py), (bx + bw, py - 12), (bx + bw + 10, py - bh),
                           (bx + 10, py - bh + 12)], fill=cor_livro, outline=TRAÇO, width=2)
            else:
                d.rectangle([bx, py - bh, bx + bw, py], fill=cor_livro, outline=TRAÇO, width=2)
                d.line([(bx + 4, py - bh + 8), (bx + bw - 4, py - bh + 8)],
                       fill=(255, 255, 255), width=2)
            bx += bw + 3
            bi += 1
    # troféu dourado na prateleira do meio + vaso na de cima
    tx = (x0 + x1) // 2
    ty = y0 + 14 + (y1 - y0 - 28) * 2 // 4
    d.polygon([(tx - 10, ty - 34), (tx + 10, ty - 34), (tx + 6, ty - 8), (tx - 6, ty - 8)],
              fill=(201, 162, 39), outline=TRAÇO, width=3)
    d.rectangle([tx - 16, ty - 8, tx + 16, ty], fill=(201, 162, 39), outline=TRAÇO, width=3)


def _quadro_paisagem(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int,
                     dourado: tuple = (201, 162, 39)) -> None:
    """Quadro anime com moldura dourada e paisagem dentro (céu, sol,
    montanhas, lago) + plaquinha de latão."""
    d.rectangle([x0, y0, x1, y1], fill=dourado, outline=(20, 12, 8), width=8)
    d.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], fill=(70, 100, 130))
    ix0, iy0, ix1, iy1 = x0 + 24, y0 + 24, x1 - 24, y1 - 24
    # mini-paisagem: céu, sol, montanhas, lago
    d.rectangle([ix0, iy0, ix1, iy1], fill=(135, 185, 225))
    d.ellipse([ix0 + 30, iy0 + 22, ix0 + 78, iy0 + 70], fill=(255, 230, 130),
              outline=TRAÇO, width=3)
    d.polygon([(ix0, iy1 - 70), (ix0 + 90, iy0 + 70), (ix0 + 180, iy1 - 70)],
              fill=(70, 105, 80))
    d.polygon([(ix0 + 120, iy1 - 70), (ix0 + 220, iy0 + 55), (ix1, iy1 - 70)],
              fill=(55, 88, 68))
    d.rectangle([ix0, iy1 - 70, ix1, iy1], fill=(70, 130, 180))
    d.line([(ix0 + 30, iy1 - 40), (ix1 - 30, iy1 - 40)], fill=(200, 230, 245), width=3)
    # plaquinha de latão
    d.rectangle([(x0 + x1) // 2 - 46, y1 - 6, (x0 + x1) // 2 + 46, y1 + 22],
                fill=(220, 185, 80), outline=TRAÇO, width=3)


def _tapete_anime(d: ImageDraw.ImageDraw, cx: int, cy: int, rx: int, ry: int,
                  cor: tuple = (122, 31, 43), borda: tuple = (201, 162, 39)) -> None:
    """Tapete persa anime: elipse com borda dourada, friso de losangos e
    medalhão central. A perspectiva achata a elipse (ry << rx)."""
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=cor, outline=TRAÇO, width=5)
    d.ellipse([cx - rx + 26, cy - ry + 16, cx + rx - 26, cy + ry - 16],
              outline=borda, width=6)
    d.ellipse([cx - rx + 44, cy - ry + 28, cx + rx - 44, cy + ry - 28],
              outline=borda, width=2)
    # friso de losangos na borda
    for i in range(14):
        ang = math.radians(i * (360.0 / 14.0))
        lx = cx + int(math.cos(ang) * (rx - 34))
        ly = cy + int(math.sin(ang) * (ry - 22))
        d.polygon([(lx, ly - 10), (lx + 10, ly), (lx, ly + 10), (lx - 10, ly)],
                  fill=borda)
    # medalhão central
    d.ellipse([cx - 90, cy - 34, cx + 90, cy + 34], outline=borda, width=4)
    d.ellipse([cx - 34, cy - 16, cx + 34, cy + 16], fill=borda)


def _luminaria_mesa(d: ImageDraw.ImageDraw, x: int, y_base: int, t: float,
                    cor_cupula: tuple = (255, 220, 140),
                    tela: Image.Image | None = None) -> None:
    """Luminária de mesa anime: base, haste, cúpula com luz quente e
    halo pulsando devagar + poça de luz na mesa."""
    brilho = 200 + int(35 * math.sin(t * 0.8))
    d.ellipse([x - 26, y_base - 6, x + 26, y_base + 6], fill=(60, 45, 30),
              outline=TRAÇO, width=3)
    d.line([(x, y_base - 6), (x, y_base - 78)], fill=(60, 45, 30), width=8)
    d.polygon([(x - 42, y_base - 78), (x + 42, y_base - 78), (x + 26, y_base - 128),
               (x - 26, y_base - 128)], fill=cor_cupula, outline=TRAÇO, width=4)
    d.ellipse([x - 26, y_base - 132, x + 26, y_base - 118], fill=(255, brilho, 120),
              outline=TRAÇO, width=3)
    if tela is not None:
        _colar(tela, (x - 70, y_base - 160, x + 70, y_base - 90),
               lambda dd, ox, oy: dd.ellipse(
                   [x - ox - 60, y_base - oy - 150, x - ox + 60, y_base - oy - 100],
                   outline=(255, 220, 120, 90), width=5))
    else:
        d.ellipse([x - 60, y_base - 150, x + 60, y_base - 100],
                  outline=(255, 220, 120, 90), width=5)


def _porta_anime(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int,
                 cor: tuple = (120, 80, 50), placa: str = "REUNIÃO") -> None:
    """Porta anime: madeira com painéis em relevo, vidro fosco no topo,
    maçaneta dourada e plaquinha com o nome da sala."""
    d.rectangle([x0, y0, x1, y1], fill=cor, outline=TRAÇO, width=8)
    d.rectangle([x0 + 12, y0 + 12, x1 - 12, y1 - 12], fill=_esc(cor, 15))
    # vidro fosco no topo
    d.rectangle([x0 + 30, y0 + 30, x1 - 30, y0 + 150], fill=(190, 210, 225),
                outline=TRAÇO, width=4)
    d.line([(x0 + 30, y0 + 90), (x1 - 30, y0 + 90)], fill=TRAÇO, width=3)
    # painéis em relevo
    for py in (y0 + 180, y0 + 420):
        d.rectangle([x0 + 30, py, x1 - 30, py + 200], outline=_claro(cor, 25), width=4)
        d.rectangle([x0 + 42, py + 12, x1 - 42, py + 188], outline=_esc(cor, 25), width=3)
    # maçaneta dourada + fechadura
    d.ellipse([x1 - 52, (y0 + y1) // 2 - 14, x1 - 22, (y0 + y1) // 2 + 14],
              fill=(220, 180, 60), outline=TRAÇO, width=3)
    d.rectangle([x1 - 46, (y0 + y1) // 2 - 4, x1 - 14, (y0 + y1) // 2 + 4],
                fill=(220, 180, 60))
    # plaquinha
    d.rectangle([x0 + 30, y0 + 165, x1 - 30, y0 + 205], fill=(220, 185, 80),
                outline=TRAÇO, width=3)


def _mesa_presidencia(d: ImageDraw.ImageDraw, x0: int, y: int, x1: int,
                      cor: tuple = (70, 45, 25), t: float = 0.0,
                      tela: Image.Image | None = None) -> None:
    """Mesa da presidência anime: tampo grosso de madeira nobre com filete
    de latão, gaveteiros com puxadores dourados, mata-borrão de couro,
    telefone, porta-canetas, papéis e plaquinha PRESIDÊNCIA."""
    if tela is not None:
        _mesclar(tela, lambda dd: dd.ellipse(
            [x0 - 10, y + 128, x1 + 10, y + 158], fill=(0, 0, 0, 60)))
    else:
        d.ellipse([x0 - 10, y + 128, x1 + 10, y + 158], fill=(0, 0, 0, 60))
    # tampo grosso com filete de latão + brilho da madeira
    d.rectangle([x0, y, x1, y + 34], fill=cor, outline=TRAÇO, width=6)
    d.rectangle([x0 + 8, y + 5, x1 - 8, y + 13], fill=_claro(cor, 32))
    d.rectangle([x0, y + 28, x1, y + 34], fill=(201, 162, 39))
    for k in range(4):
        gx = x0 + 60 + k * 160
        d.line([(gx, y + 18), (gx + 90, y + 22)], fill=_esc(cor, 30), width=2)
    # gaveteiros com puxadores dourados
    for gx0 in (x0 + 20, x1 - 190):
        d.rectangle([gx0, y + 34, gx0 + 170, y + 130], fill=_esc(cor, 12),
                    outline=TRAÇO, width=4)
        for gy in (y + 52, y + 92):
            d.rectangle([gx0 + 12, gy, gx0 + 158, gy + 30], fill=_esc(cor, 28),
                        outline=TRAÇO, width=3)
            d.rectangle([gx0 + 62, gy + 12, gx0 + 108, gy + 20], fill=(201, 162, 39),
                        outline=TRAÇO, width=2)
    # mata-borrão de couro verde + papéis + telefone + porta-canetas
    d.rectangle([(x0 + x1) // 2 - 130, y - 16, (x0 + x1) // 2 + 130, y + 10],
                fill=(30, 90, 60), outline=TRAÇO, width=4)
    d.polygon([(x0 + 60, y - 6), (x0 + 180, y - 14), (x0 + 190, y + 6), (x0 + 70, y + 10)],
              fill=(255, 255, 250), outline=TRAÇO, width=3)
    for ly in (0, 5):
        d.line([(x0 + 76, y + ly), (x0 + 168, y + ly - 2)], fill=(150, 150, 160), width=2)
    # telefone preto
    tx = x1 - 230
    d.rounded_rectangle([tx - 34, y - 30, tx + 34, y + 2], radius=10, fill=(30, 30, 35),
                        outline=TRAÇO, width=4)
    d.rectangle([tx - 22, y - 26, tx + 22, y - 12], fill=(60, 60, 70))
    # porta-canetas com canetas
    px = x0 + 260
    d.rectangle([px - 18, y - 30, px + 18, y], fill=(40, 40, 48), outline=TRAÇO, width=3)
    for dx, ccor in ((-8, (200, 30, 30)), (0, (40, 120, 255)), (8, (255, 220, 0))):
        d.line([(px + dx, y - 30), (px + dx + 4, y - 52)], fill=ccor, width=5)
    # plaquinha PRESIDÊNCIA
    d.rectangle([(x0 + x1) // 2 - 90, y - 52, (x0 + x1) // 2 + 90, y - 22],
                fill=(220, 185, 80), outline=TRAÇO, width=4)
    d.rectangle([(x0 + x1) // 2 - 78, y - 46, (x0 + x1) // 2 + 78, y - 28],
                fill=(201, 162, 39))

# ---------------------------------------------------------------------------
# Camadas, parallax e overscan (prompt mestre 2D §6–§7)
# ---------------------------------------------------------------------------
# Cada cenário é composto em 3 planos 2D independentes:
#   "fundo"           — parede/céu/longínquo + sua animação (janela, sol,
#                        nuvens, montanhas, telão da arena...);
#   "meio"            — onde a ação acontece (móveis, piso, árvores, rua,
#                        carro, jaula do octógono, plateia...);
#   "primeiro_plano"  — frente da câmera (feixes de luz, poeira, grama do
#                        primeiro plano, holofotes, chuva...).
# Os personagens ficam ENTRE "meio" e "primeiro_plano" (o render cola os
# personagens sobre o frame e depois desenha `primeiro_plano()` — painel,
# volante, cinto, grade frontal, árbitro — por cima deles).
#
# `camadas(t)` devolve os 3 planos SEPARADOS, cada um com OVERSCAN
# (maior que o quadro 1080x1920, com extensão de borda) para a câmera
# poder fazer travelling, zoom e panorâmica sem mostrar borda vazia, e
# parallax (cada plano desloca numa velocidade diferente). Profundidade
# de campo simulada: desfoque o "fundo" (ex.: GaussianBlur) num close.
# `frame(t)` continua sendo a composição dos 3 planos no quadro — o
# contrato do render NÃO muda.
OVERSCAN = 160
CAMADAS = ("fundo", "meio", "primeiro_plano")


def _overscan(img: Image.Image, ov: int = OVERSCAN) -> Image.Image:
    """Expande a imagem com extensão de borda (repete o pixel da borda)
    para travelling/parallax sem mostrar vazio. Saída (W+2*ov, H+2*ov)."""
    w, h = img.size
    out = Image.new("RGBA", (w + 2 * ov, h + 2 * ov), (0, 0, 0, 0))
    out.paste(img, (ov, ov))
    # bordas: estica a faixa de 1 px da borda
    out.paste(img.crop((0, 0, w, 1)).resize((w, ov)), (ov, 0))
    out.paste(img.crop((0, h - 1, w, h)).resize((w, ov)), (ov, h + ov))
    out.paste(img.crop((0, 0, 1, h)).resize((ov, h)), (0, ov))
    out.paste(img.crop((w - 1, 0, w, h)).resize((ov, h)), (w + ov, ov))
    # cantos: pixel do canto
    for (cx, cy, px, py) in ((0, 0, 0, 0), (w + ov, 0, w - 1, 0),
                             (0, h + ov, 0, h - 1), (w + ov, h + ov, w - 1, h - 1)):
        out.paste(img.crop((px, py, px + 1, py + 1)).resize((ov, ov)), (cx, cy))
    return out


def compor_camadas(fundo: Image.Image, meio: Image.Image,
                   primeiro_plano: Image.Image) -> Image.Image:
    """Compõe os 3 planos (com ou sem overscan) no quadro 1080x1920.
    Planos com overscan são recortados no centro; sem overscan, usados
    como estão. Devolve RGBA 1080x1920."""
    def _centro(im: Image.Image) -> Image.Image:
        if im.size == (W, H):
            return im
        ov_x = (im.width - W) // 2
        ov_y = (im.height - H) // 2
        return im.crop((ov_x, ov_y, ov_x + W, ov_y + H))
    out = _centro(fundo).copy()
    out.alpha_composite(_centro(meio))
    out.alpha_composite(_centro(primeiro_plano))
    return out


def enquadrar(camadas_dict: dict, dx: float = 0.0, dy: float = 0.0,
              zoom: float = 1.0, rot: float = 0.0,
              parallax: tuple = (0.0, 0.5, 1.0)) -> Image.Image:
    """Reenquadramento dramático (§7) a partir das camadas com overscan:
    travelling (``dx``/``dy`` em px), zoom in (``zoom`` > 1), tilt holandês
    (``rot`` em graus, |rot| <= 8 — acima disso o overscan não cobre os
    cantos) e parallax por plano (fundo/meio/primeiro_plano com fatores
    diferentes). Devolve RGBA 1080x1920.

    Uso: ``enquadrar(cenario.camadas(t), dx=60, zoom=1.2, rot=4)``.
    Os personagens são colados entre "meio" e "primeiro_plano" pelo
    render — para manter o enquadramento, aplique o MESMO (dx, dy, zoom,
    rot) à camada de personagens (fator de parallax 0.5, igual ao meio).

    Limitação honesta: isto é reenquadramento 2D do MESMO desenho — um
    ângulo realmente diferente do cômodo (ex.: contra-plongée mostrando
    o teto) exigiria desenhar uma variante nova do cenário, que ainda
    não existe."""
    ov = int(camadas_dict.get("overscan_px", OVERSCAN))
    planos = [camadas_dict["fundo"], camadas_dict["meio"],
              camadas_dict["primeiro_plano"]]
    zoom = max(1.0, float(zoom))
    rot = max(-8.0, min(8.0, float(rot)))
    saidas = []
    for plano, fator in zip(planos, parallax):
        im = plano
        if rot:
            im = im.rotate(rot, resample=Image.BILINEAR,
                           center=(im.width / 2, im.height / 2))
        # janela central com parallax: fundo quase parado, frente acompanha
        cx = im.width / 2 + dx * float(fator)
        cy = im.height / 2 + dy * float(fator)
        ww, hh = W / zoom, H / zoom
        rec = im.crop((int(cx - ww / 2), int(cy - hh / 2),
                       int(cx + ww / 2), int(cy + hh / 2)))
        saidas.append(rec.resize((W, H), Image.BILINEAR))
    out = saidas[0].copy()
    out.alpha_composite(saidas[1])
    out.alpha_composite(saidas[2])
    return out


# ---------------------------------------------------------------------------
# Classe central: cenário animado por tempo
# ---------------------------------------------------------------------------
class CenarioAnimado:
    """Um cenário vivo em 3 planos 2D: base estática 1x + camadas móveis
    por frame.

    ``estado`` (dict, opcional) carrega os parâmetros narrativos:
    ``hora_dia`` (0-24), ``modelo`` (carro), ``acao_carro``, ``clima``
    (octógono), ``vista`` (``interior``/``exterior`` no carro), etc.

    Continuidade (§11): a paleta é estável por cenário (D16) e a base
    estática é construída 1x por instância — o escritório é o MESMO
    escritório em todas as cenas que usam o mesmo nome/variante/hora.
    """

    def __init__(self, nome: str, variante: int = 0, estado: dict | None = None):
        self.nome = nome
        self.variante = variante
        self.estado = dict(estado or {})
        self.hora_dia = float(self.estado.get("hora_dia", 10.0))
        self._base: Image.Image | None = None
        self._base_fundo: Image.Image | None = None
        self._base_meio: Image.Image | None = None
        self._grad_cache: dict = {}  # gradientes de céu já construídos

    # -- propriedades que o render consulta ---------------------------------
    @property
    def sentados(self) -> bool:
        """Personagens sentados (recorte meio-corpo) — só o carro."""
        return self.nome == "carro" and str(self.estado.get("vista", "interior")) == "interior"

    @property
    def assento_y(self) -> int | None:
        """Y da base da imagem recortada do personagem sentado (carro)."""
        return 1330 if self.sentados else None

    # -- bases estáticas por plano (1x, em cache) ----------------------------
    def _img_fundo_estatico(self) -> Image.Image:
        if self._base_fundo is None:
            img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            fn = getattr(self, f"_base_fundo_{self.nome}", None)
            if fn is not None:
                fn(ImageDraw.Draw(img, "RGBA"), img)
            self._base_fundo = img
        return self._base_fundo

    def _img_meio_estatico(self) -> Image.Image:
        if self._base_meio is None:
            img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            fn = getattr(self, f"_base_meio_{self.nome}", None)
            if fn is not None:
                fn(ImageDraw.Draw(img, "RGBA"), img)
            self._base_meio = img
        return self._base_meio

    def base(self) -> Image.Image:
        """Quadro estático composto (fundo + meio) — 1x, em cache."""
        if self._base is None:
            img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
            img.alpha_composite(self._img_fundo_estatico())
            img.alpha_composite(self._img_meio_estatico())
            _rodapé_neutro(ImageDraw.Draw(img, "RGBA"))
            self._base = img
        return self._base

    def _gradiente_ceu(self, tela: Image.Image, box: tuple,
                       topo: tuple, base: tuple) -> None:
        """Gradiente vertical do céu com cache por (box, cores).

        Medido: ``_gradiente_vertical`` custa ~17 ms por quadro num céu
        1080x1250 (putdata + resize). As cores só mudam de hora em hora
        (dia/generico) ou devagar (por_do_sol) — quantizadas a múltiplos
        de 4 (erro ≤ 2 por canal, invisível), o gradiente é construído
        1x e colado nos quadros seguintes (~2 ms)."""
        tq = tuple(int(round(c / 4.0)) * 4 for c in topo)
        bq = tuple(int(round(c / 4.0)) * 4 for c in base)
        chave = (box, tq, bq)
        img = self._grad_cache.get(chave)
        if img is None:
            faixa = Image.new("RGB", (1, max(1, box[3] - box[1])))
            faixa.putdata([_mistura(tq, bq, y / max(1, box[3] - box[1] - 1))
                           for y in range(max(1, box[3] - box[1]))])
            img = faixa.resize((box[2] - box[0], box[3] - box[1]))
            if len(self._grad_cache) > 4:
                self._grad_cache.clear()
            self._grad_cache[chave] = img
        tela.paste(img, (box[0], box[1]))

    # -- frame no instante t (contrato do render) ----------------------------
    def frame(self, t: float) -> Image.Image:
        tela = self.base().copy()
        d = ImageDraw.Draw(tela, "RGBA")
        for prefixo in ("_anim_fundo_", "_anim_meio_", "_anim_frente_"):
            fn = getattr(self, prefixo + self.nome, None)
            if fn is not None:
                fn(d, tela, t)
        tremor = self.params(t).get("tremor", 0.0)
        if tremor and tremor > 0.4:
            dx = int(tremor * math.sin(t * 37.0))
            dy = int(tremor * 0.7 * math.sin(t * 29.0 + 1.0))
            tela = tela.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy),
                                  resample=Image.BILINEAR)
        return tela

    # -- planos separados com overscan (câmera / parallax / DOF) -------------
    def camadas(self, t: float) -> dict:
        """Os 3 planos separados no instante t, cada um RGBA com overscan
        (1400x2240). Uso (câmera): desloque cada plano com velocidade
        diferente (parallax), recorte o centro 1080x1920 e componha com
        `compor_camadas()`; desfoque o fundo para DOF simulado em close.
        Os personagens são colados entre "meio" e "primeiro_plano"."""
        fundo = self._img_fundo_estatico().copy()
        d = ImageDraw.Draw(fundo, "RGBA")
        fn = getattr(self, f"_anim_fundo_{self.nome}", None)
        if fn is not None:
            fn(d, fundo, t)
        meio = self._img_meio_estatico().copy()
        d = ImageDraw.Draw(meio, "RGBA")
        fn = getattr(self, f"_anim_meio_{self.nome}", None)
        if fn is not None:
            fn(d, meio, t)
        _rodapé_neutro(ImageDraw.Draw(meio, "RGBA"))
        frente = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(frente, "RGBA")
        fn = getattr(self, f"_anim_frente_{self.nome}", None)
        if fn is not None:
            fn(d, frente, t)
        # tremor: o MESMO deslocamento do frame() em cada plano (senão os
        # dois caminhos divergem na batida/nocaute)
        tremor = self.params(t).get("tremor", 0.0)
        if tremor and tremor > 0.4:
            dx = int(tremor * math.sin(t * 37.0))
            dy = int(tremor * 0.7 * math.sin(t * 29.0 + 1.0))
            fundo = fundo.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy),
                                    resample=Image.BILINEAR)
            meio = meio.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy),
                                  resample=Image.BILINEAR)
            frente = frente.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy),
                                      resample=Image.BILINEAR)
        return {"fundo": _overscan(fundo), "meio": _overscan(meio),
                "primeiro_plano": _overscan(frente), "overscan_px": OVERSCAN}

    # -- elementos ambientais animados (para o som acompanhar, §9) -----------
    def eventos_ambiente(self, t: float) -> list[dict]:
        """Elementos ambientais VISÍVEIS e animados no instante t, com a
        intensidade para o som acompanhar (o som é síntese local do
        re-render — aqui só sai o que está acontecendo na imagem).
        Tudo determinístico, função de t e do estado."""
        ev: list[dict] = []
        p = self.params(t)
        if self.nome in ("chuva", "tempestade"):
            ev.append({"elemento": "chuva", "intensidade": 0.7 if self.nome == "chuva" else 1.0})
            ev.append({"elemento": "vento", "intensidade": 0.5 if self.nome == "chuva" else 1.0})
        if self.nome == "tempestade":
            flash = _flash_relampago(t)
            if flash > 0.5:
                ev.append({"elemento": "trovao", "intensidade": round(flash, 2)})
        if self.nome == "tornado":
            ev.append({"elemento": "vento", "intensidade": 1.0})
            ev.append({"elemento": "tornado", "intensidade": 1.0})
        if self.nome in ("dia", "por_do_sol", "noite"):
            ev.append({"elemento": "vento", "intensidade": 0.3})
        if self.nome == "carro":
            ev.append({"elemento": "motor", "rpm": int(p.get("rpm", 0)),
                       "velocidade_kmh": round(float(p.get("velocidade_kmh", 0.0)), 1)})
            if p.get("buzina"):
                ev.append({"elemento": "buzina", "intensidade": 1.0})
            if float(p.get("tremor", 0.0)) > 10.0:
                ev.append({"elemento": "impacto", "intensidade": 1.0})
            if p.get("porta_aberta", 0.0) > 0.05:
                ev.append({"elemento": "porta", "abertura": round(float(p["porta_aberta"]), 2)})
        if self.nome == "octogono":
            ev.append({"elemento": "plateia", "excitacao": round(float(p.get("excitacao", 0.5)), 2)})
            if float(p.get("sino", 0.0)) > 0.05:
                ev.append({"elemento": "sino", "intensidade": round(float(p["sino"]), 2)})
            if p.get("clima") == "nocaute":
                ev.append({"elemento": "nocaute", "intensidade": 1.0})
        if self.nome in ("escritorio_corporativo", "sala_presidencia"):
            ev.append({"elemento": "ambiente_interno", "intensidade": 0.15})
            clima_e = str(self.estado.get("clima_emocional", "neutro"))
            if clima_e != "neutro":
                # a trilha varia com a emoção (§9): o som acompanha o clima
                ev.append({"elemento": "clima_emocional", "clima": clima_e})
        return ev

    def params(self, t: float) -> dict:
        """Parâmetros do instante t (velocidade, rpm, tremor...) — o carro
        e o octógono sobrescrevem; os demais devolvem {}."""
        return {}

    def primeiro_plano(self, tela: Image.Image, t: float, personagens: list | None = None,
                       ancoras: dict | None = None) -> None:
        """Overlays DEPOIS dos personagens. Padrão: nada."""
        return None

    # -- genérico (fallback animado) ------------------------------------------
    def _base_fundo_generico(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        return None  # o céu é redesenhado por frame no _anim_fundo

    def _base_meio_generico(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        pal = PALETAS["generico"][self.variante % len(PALETAS["generico"])]
        chao = _hx(pal["chao"])
        d.rectangle([0, 1250, W, H], fill=chao)
        d.ellipse([W // 2 - 330, 1230, W // 2 + 330, 1300], fill=_esc(chao))

    def _anim_fundo_generico(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        # céu anime com nuvens volumosas + sol + campo com flores
        hora = self.hora_dia + t / 120.0
        topo, base, cor_sol = _ceu_por_hora(hora)
        self._gradiente_ceu(tela, (0, 0, W, 1250), topo, base)
        sx, sy = _pos_sol(hora, (60, 120, 1020, 1100))
        _desenhar_sol(d, sx, sy, 90, cor_sol, t, tela=tela)
        _desenhar_nuvens(d, (0, 100, W, 800), t, seed=3, velocidade=10.0)
        _passaros(d, (0, 120, W, 600), t)
        _montanhas(d, 1250, t)

    def _anim_meio_generico(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        # faixa verde da borda do campo (no meio: o campo opaco a cobriria
        # se ficasse no fundo)
        d.rectangle([0, 1250, W, 1290], fill=(70, 115, 55))
        _arvore_colada(tela, 150, 1450, t, fase=0.0)
        _arvore_colada(tela, 930, 1470, t, fase=2.1, escala=0.85)

    def _anim_frente_generico(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _grama_primeiro_plano(d, 1560, 1920, t, cor=(44, 100, 52), n=40)

    # -- escritório corporativo (piloto) --------------------------------------
    def _base_fundo_escritorio_corporativo(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        pal = PALETAS["escritorio_corporativo"][self.variante % len(PALETAS["escritorio_corporativo"])]
        parede, parede2 = _hx(pal["parede"]), _hx(pal["parede2"])
        detalhe = _hx(pal["detalhe"])
        # parede com painéis + teto com luminárias
        _parede_paineis(d, img, 1080, parede, parede2)
        d.rectangle([0, 0, W, 120], fill=_esc(parede2, 30))
        d.line([(0, 120), (W, 120)], fill=TRAÇO, width=4)
        # luminárias de teto (painéis fluorescentes com brilho)
        for lx0 in (140, 480, 820):
            d.rounded_rectangle([lx0, 24, lx0 + 180, 84], radius=10, fill=(240, 244, 248),
                                outline=TRAÇO, width=4)
            d.rounded_rectangle([lx0 + 12, 34, lx0 + 168, 74], radius=8, fill=(232, 242, 250))
        # porta de reunião (direita) — geometria do piloto preservada
        _porta_anime(d, 760, 300, 1010, 1080)
        # quadro de avisos / pôster entre o relógio e a porta
        d.rectangle([640, 420, 745, 640], fill=(250, 246, 230), outline=TRAÇO, width=5)
        d.rectangle([650, 432, 735, 470], fill=detalhe)
        for gy, gl in ((490, 60), (520, 75), (550, 50), (580, 70)):
            d.line([(660, gy), (660 + gl, gy)], fill=(120, 120, 130), width=4)
        d.polygon([(660, 620), (680, 580), (700, 606), (720, 566), (735, 590), (735, 620)],
                  fill=(58, 110, 165))

    def _base_meio_escritorio_corporativo(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        pal = PALETAS["escritorio_corporativo"][self.variante % len(PALETAS["escritorio_corporativo"])]
        chao = _hx(pal["chao"])
        # piso de madeira em perspectiva (VP no centro do horizonte)
        _piso_madeira(d, img, 1080, 540, chao, luz_x0=70, luz_x1=620)
        # estações de trabalho (sombras já dentro das mesas)
        _mesa_escritorio(d, 90, 1150, 500, (110, 75, 45), t=0.0, tela=img)
        _mesa_escritorio(d, 620, 1150, 1000, (110, 75, 45), t=0.0, com_monitor=False,
                         tela=img)
        # cadeiras atrás das mesas
        _cadeira_escritorio(d, 300, 1520, cor=(50, 60, 80), escala=0.95, tela=img)
        _cadeira_escritorio(d, 810, 1540, cor=(122, 31, 43), escala=0.95, tela=img)
        # vasos das plantas (folhas são camada móvel)
        for x, yc in ((80, 1500), (1010, 1560)):
            d.polygon([(x - 45, yc - 30), (x + 45, yc - 30), (x + 30, yc + 55), (x - 30, yc + 55)],
                      fill=(150, 60, 50), outline=TRAÇO, width=4)
            d.rectangle([x - 50, yc - 48, x + 50, yc - 26], fill=(175, 85, 70),
                        outline=TRAÇO, width=4)

    def _anim_fundo_escritorio_corporativo(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        # janela VIVA com cidade (luz da esquerda)
        _janela_animada(d, 70, 300, 620, 900, t, hora_dia=self.hora_dia, img=tela,
                        vista="cidade", cor_cortina=(206, 213, 219))
        _relogio_parede(d, 700, 340, 40, t, hora_inicial=self.hora_dia)

    def _anim_meio_escritorio_corporativo(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _planta_colada(tela, 80, 1500, t, fase=0.0)
        _planta_colada(tela, 1010, 1560, t, fase=1.4)
        # brilho pulsante dos monitores (luz da tela viva)
        _monitor_colado(tela, 145, 1150, larg=150, t=t)

    def _anim_frente_escritorio_corporativo(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _veu, fator = _clima_emocional(self.estado)
        _feixe_luz_janela(tela, (70, 300, 620, 900), 1750, t, fator=fator)
        # ambiente frio de escritório: fluorescente, não luz quente
        _luz_viva(tela, t, intensidade=10.0, quente=False)
        _veu_clima_emocional(tela, self.estado)

    # -- sala da presidência (piloto) ------------------------------------------
    def _base_fundo_sala_presidencia(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        pal = PALETAS["sala_presidencia"][self.variante % len(PALETAS["sala_presidencia"])]
        parede, parede2 = _hx(pal["parede"]), _hx(pal["parede2"])
        dourado = _hx(pal["detalhe"])
        # parede de madeira escura com filetes dourados + teto
        _parede_paineis(d, img, 1080, parede, parede2, painel_escuro=True)
        d.rectangle([0, 0, W, 90], fill=_esc(parede2, 20))
        d.line([(0, 90), (W, 90)], fill=dourado, width=4)
        # lustre no teto (lugar de quem é dona do prédio)
        d.line([(540, 90), (540, 150)], fill=(40, 30, 20), width=6)
        d.ellipse([480, 150, 600, 210], fill=dourado, outline=TRAÇO, width=4)
        for dx in (-40, 0, 40):
            d.ellipse([540 + dx - 10, 210, 540 + dx + 10, 236], fill=(255, 230, 150),
                      outline=TRAÇO, width=3)
        # quadro com paisagem (esquerda)
        _quadro_paisagem(d, 90, 220, 420, 560, dourado)
        # estante de livros e troféus (entre o quadro e a janela)
        _estante(d, 440, 300, 620, 1060)

    def _base_meio_sala_presidencia(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        pal = PALETAS["sala_presidencia"][self.variante % len(PALETAS["sala_presidencia"])]
        chao = _hx(pal["chao"])
        # piso de madeira nobre polida (reflexo da janela da direita)
        _piso_madeira(d, img, 1080, 540, chao, luz_x0=640, luz_x1=1000)
        # tapete persa grande sob a mesa
        _tapete_anime(d, 540, 1450, 380, 130)
        # cadeira de presidente atrás da mesa (encosto alto de couro)
        d.rounded_rectangle([420, 950, 660, 1180], radius=40, fill=(60, 25, 25),
                            outline=(20, 12, 8), width=6)
        d.rounded_rectangle([440, 970, 640, 1080], radius=30, fill=(90, 35, 35))
        for yy in (1000, 1080):
            d.ellipse([520, yy, 560, yy + 20], fill=(60, 25, 25))
        d.rectangle([440, 1010, 640, 1022], fill=(201, 162, 39))
        # mesa da presidência com telefone, papéis e luminária
        _mesa_presidencia(d, 180, 1180, 900, (70, 45, 25), t=0.0, tela=img)
        _luminaria_mesa(d, 790, 1180, 0.0, tela=img)
        # vasos das plantas (folhas são camada móvel)
        for x in (90, 1010):
            d.polygon([(x - 45, 1560 - 30), (x + 45, 1560 - 30), (x + 30, 1560 + 55),
                       (x - 30, 1560 + 55)], fill=(150, 60, 50), outline=TRAÇO, width=4)
            d.rectangle([x - 50, 1560 - 48, x + 50, 1560 - 26], fill=(175, 85, 70),
                        outline=TRAÇO, width=4)

    def _anim_fundo_sala_presidencia(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        # janela panorâmica VIVA (luz da direita)
        _janela_animada(d, 640, 220, 1000, 700, t, hora_dia=self.hora_dia, img=tela,
                        vista="cidade_alta", cor_cortina=(150, 40, 50))
        # lustre brilhando
        brilho = 200 + int(40 * math.sin(t * 0.8))
        for dx in (-40, 0, 40):
            d.ellipse([540 + dx - 10, 210, 540 + dx + 10, 236],
                      fill=(255, brilho, 120), outline=TRAÇO, width=3)

    def _anim_meio_sala_presidencia(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _luminaria_mesa(d, 790, 1180, t, tela=tela)
        _planta_colada(tela, 90, 1560, t, fase=0.7)
        _planta_colada(tela, 1010, 1560, t, fase=2.1)

    def _anim_frente_sala_presidencia(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _veu, fator = _clima_emocional(self.estado)
        _feixe_luz_janela(tela, (640, 220, 1000, 700), 1750, t, fator=fator)
        _luz_viva(tela, t, intensidade=12.0, quente=True)
        _veu_clima_emocional(tela, self.estado)

    # -- externos: dia / pôr do sol / noite ------------------------------------
    def _base_fundo_dia(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        return None  # o céu é redesenhado por frame no _anim_fundo

    def _base_meio_dia(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        d.rectangle([0, 1250, W, H], fill=(90, 140, 70))
        d.rectangle([0, 1250, W, 1290], fill=(70, 115, 55))

    def _anim_fundo_dia(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        hora = self.hora_dia + t / 60.0  # o dia avança 1 min por segundo de cena
        topo, base, cor_sol = _ceu_por_hora(hora)
        self._gradiente_ceu(tela, (0, 0, W, 1250), topo, base)
        sx, sy = _pos_sol(hora, (60, 120, 1020, 1100))
        _desenhar_sol(d, sx, sy, 70, cor_sol, t, tela=tela)
        _desenhar_nuvens(d, (0, 100, W, 800), t, seed=7, velocidade=16.0)
        _passaros(d, (0, 120, W, 600), t)
        _montanhas(d, 1250, t)

    def _anim_meio_dia(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        # campo com caminho de terra + lagoa com reflexo
        d.rectangle([0, 1250, W, 1560], fill=(90, 140, 70))
        d.polygon([(480, 1250), (600, 1250), (760, 1560), (320, 1560)],
                  fill=(170, 140, 95))
        d.polygon([(480, 1250), (600, 1250), (640, 1380), (440, 1380)],
                  fill=(150, 120, 80))
        # textura do campo: tufos de grama + flores espalhadas
        for i in range(46):
            x = int(30 + _rand(61, i) * 1020)
            y = int(1280 + _rand(61, i + 40) * 250)
            bal = int(3 * math.sin(t * 1.4 + i))
            cor_t = (110, 165, 85) if i % 2 == 0 else (70, 115, 55)
            for dx in (-6, 0, 6):
                d.line([(x + dx, y), (x + dx + bal, y - 12)], fill=cor_t, width=3)
        for i in range(10):
            x = int(60 + _rand(61, i + 80) * 960)
            y = int(1300 + _rand(61, i + 100) * 220)
            for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 5)):
                d.ellipse([x + dx - 4, y + dy - 4, x + dx + 4, y + dy + 4],
                          fill=(255, 220, 90) if i % 2 == 0 else (255, 150, 180))
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 140, 40))
        # lagoa elíptica com margem de areia (o caminho termina na margem;
        # as árvores ficam no campo, fora d'água)
        cx, cy, rx, ry = 240, 1510, 190, 80
        d.ellipse([cx - rx - 14, cy - ry - 10, cx + rx + 14, cy + ry + 10],
                  fill=(170, 150, 110))
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(70, 130, 180),
                  outline=(40, 90, 140), width=3)
        for j, wy in enumerate((1470, 1500, 1530, 1560)):
            k = math.sqrt(max(0.0, 1 - ((wy - cy) / ry) ** 2))
            x0l, x1l = int(cx - rx * k * 0.85), int(cx + rx * k * 0.85)
            d.line([(x0l, wy), (x1l, wy)], fill=(200, 225, 245), width=3)
            d.line([(x0l + 30, wy + 8), (x1l - 40, wy + 8)],
                   fill=(255, 240, 180) if j % 2 == 0 else (200, 225, 245), width=2)
        _arvore_colada(tela, 150, 1400, t, fase=0.0)
        _arvore_colada(tela, 930, 1420, t, fase=2.1, escala=0.85)

    def _anim_frente_dia(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _grama_primeiro_plano(d, 1560, 1920, t)

    def _base_fundo_por_do_sol(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        return None  # o céu é redesenhado por frame no _anim_fundo

    def _base_meio_por_do_sol(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        d.rectangle([0, 1250, W, H], fill=(60, 45, 60))

    def _anim_fundo_por_do_sol(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        # o sol DESCE e o céu muda de cor ao longo da cena (transição de hora)
        dur = float(self.estado.get("duracao_cena", 10.0))
        k = max(0.0, min(1.0, t / max(1.0, dur)))
        topo = _mistura((120, 90, 160), (40, 30, 80), k)
        base = _mistura((255, 160, 90), (200, 80, 90), k)
        self._gradiente_ceu(tela, (0, 0, W, 1250), topo, base)
        d.polygon([(0, 1250), (300, 980), (620, 1250)], fill=(60, 40, 75))
        d.polygon([(520, 1250), (780, 940), (1080, 1250)], fill=(52, 36, 72))
        sx = 540 + int(120 * k)
        sy = int(760 - 560 * k)  # desce até o horizonte
        _desenhar_sol(d, sx, sy, 90, (255, 130, 50), t, tela=tela)
        # nuvens tingidas de laranja, deslizando
        _desenhar_nuvens(d, (0, 200, W, 900), t, seed=17, velocidade=10.0,
                         cor=(255, 180, 140), n=4)
        _passaros(d, (0, 200, W, 700), t)

    def _anim_meio_por_do_sol(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        dur = float(self.estado.get("duracao_cena", 10.0))
        k = max(0.0, min(1.0, t / max(1.0, dur)))
        sx = 540 + int(120 * k)
        # reflexo do sol no chão/lago (faixa que alonga conforme o sol desce)
        _colar(tela, (sx - 210, 1250, sx + 210, 1560),
               lambda dd, ox, oy: dd.polygon(
                   [(sx - ox - 60, 1250 - oy), (sx - ox + 60, 1250 - oy),
                    (sx - ox + 200, 1560 - oy), (sx - ox - 200, 1560 - oy)],
                   fill=(255, 150, 70, 90)))
        # lago ao entardecer
        _desenhar_agua(d, (120, 1380, 960, 1540), t, cor=(120, 70, 110))
        _arvore_colada(tela, 170, 1400, t, fase=0.5,
                      tons=((40, 32, 48), (52, 40, 58), (70, 52, 72)))
        _arvore_colada(tela, 920, 1410, t, fase=2.6, escala=0.9,
                      tons=((40, 32, 48), (52, 40, 58), (70, 52, 72)))

    def _anim_frente_por_do_sol(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _grama_primeiro_plano(d, 1560, 1920, t, cor=(40, 30, 44))

    def _base_fundo_noite(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        img.paste(Image.new("RGB", (W, H), (12, 16, 45)), (0, 0))
        for i, bx in enumerate(range(40, W - 100, 130)):
            bh = 200 + (i * 71) % 260
            d.rectangle([bx, 1250 - bh, bx + 95, 1250], fill=(25, 30, 55))

    def _base_meio_noite(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        d.rectangle([0, 1250, W, H], fill=(20, 28, 40))

    def _anim_fundo_noite(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _desenhar_estrelas(d, (0, 40, W, 1150), t, seed=11, n=40)
        # lua deslizando devagar pelo céu + halo
        lx = 830 + int(t * 6.0)
        _colar(tela, (lx - 40, 140, lx + 160, 340),
               lambda dd, ox, oy: dd.ellipse([lx - ox - 30, 150 - oy, lx - ox + 150, 330 - oy],
                                             fill=(220, 225, 255, 40)))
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

    def _anim_meio_noite(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _arvore_colada(tela, 150, 1400, t, fase=1.0,
                      tons=((20, 30, 26), (28, 42, 34), (40, 58, 46)))
        # vagalume
        fx = int(540 + 260 * math.sin(t * 0.7))
        fy = int(1500 + 60 * math.sin(t * 1.3))
        brilho = 150 + int(105 * abs(math.sin(t * 2.0)))
        _colar(tela, (fx - 12, fy - 12, fx + 12, fy + 12),
               lambda dd, ox, oy: dd.ellipse(
                   [fx - ox - 8, fy - oy - 8, fx - ox + 8, fy - oy + 8],
                   fill=(200, 255, 120, brilho)))

    def _anim_frente_noite(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _grama_primeiro_plano(d, 1560, 1920, t, cor=(14, 20, 18), n=26)

    # -- chuva / tempestade / tornado -------------------------------------------
    def _base_fundo_chuva(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        _gradiente_vertical(img, (0, 0, W, 1250), (70, 80, 95), (120, 130, 145))
        d.polygon([(0, 1250), (260, 1000), (520, 1250)], fill=(60, 70, 85))

    def _base_meio_chuva(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        d.rectangle([0, 1250, W, H], fill=(60, 68, 75))
        d.rectangle([0, 1250, W, 1290], fill=(50, 58, 65))

    def _anim_fundo_chuva(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _desenhar_nuvens(d, (0, 60, W, 500), t, seed=23, velocidade=30.0,
                         cor=(90, 95, 110), n=6)

    def _anim_meio_chuva(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _arvore_colada(tela, 160, 1400, t, fase=0.3, vento=1.6,
                      tons=((30, 70, 45), (42, 95, 58), (58, 120, 72)))
        _arvore_colada(tela, 920, 1410, t, fase=1.9, vento=1.6,
                      tons=((30, 70, 45), (42, 95, 58), (58, 120, 72)))

    def _anim_frente_chuva(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _desenhar_chuva(d, (0, 200, W, 1750), t, intensidade=110, vento=50.0)
        # chão molhado: poças com ondulação + reflexos que tremem
        def _pocas(dd, ox, oy):
            for i in range(10):
                x = int(80 + _rand(27, i) * 920)
                y = int(1330 + _rand(27, i + 40) * 380)
                larg = 40 + int(20 * math.sin(t * 2.0 + i))
                dd.ellipse([x - ox - larg, y - oy - 6, x - ox + larg, y - oy + 6],
                           fill=(150, 165, 180, 70))
                r_onda = int(8 + 10 * ((t * 1.5 + i * 0.37) % 1.0))
                dd.ellipse([x - ox - r_onda, y - oy - r_onda // 3,
                            x - ox + r_onda, y - oy + r_onda // 3],
                           outline=(210, 225, 240), width=2)
        _colar(tela, (0, 1320, 1080, 1720), _pocas)
        _grama_primeiro_plano(d, 1560, 1920, t, cor=(30, 42, 34), n=26)

    def _base_fundo_tempestade(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        _gradiente_vertical(img, (0, 0, W, 1250), (35, 38, 55), (70, 72, 90))
        d.polygon([(0, 1250), (300, 980), (640, 1250)], fill=(40, 42, 60))

    def _base_meio_tempestade(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        d.rectangle([0, 1250, W, H], fill=(45, 48, 58))

    def _anim_fundo_tempestade(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _desenhar_nuvens(d, (0, 40, W, 480), t, seed=29, velocidade=55.0,
                         cor=(55, 58, 75), n=7)
        _desenhar_raio(d, (0, 0, W, 1200), t)

    def _anim_meio_tempestade(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        # árvores vergando com o vento
        _arvore_colada(tela, 160, 1400, t, fase=0.0, vento=2.6,
                      tons=((28, 40, 34), (38, 55, 44), (52, 72, 58)))
        _arvore_colada(tela, 920, 1410, t, fase=1.2, vento=2.6,
                      tons=((28, 40, 34), (38, 55, 44), (52, 72, 58)))

    def _anim_frente_tempestade(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        # o clarão do relâmpago lava TUDO (por cima dos planos) — por isso
        # o véu fica na frente, não no fundo
        flash = _flash_relampago(t)
        if flash > 0:
            véu = Image.new("RGBA", (W, H), (255, 250, 220, int(90 * flash)))
            tela.alpha_composite(véu)
        _desenhar_chuva(d, (0, 200, W, 1750), t, intensidade=150, vento=140.0)
        _grama_primeiro_plano(d, 1560, 1920, t, cor=(26, 28, 32), n=26)

    def _base_fundo_tornado(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        _gradiente_vertical(img, (0, 0, W, 1250), (70, 85, 70), (140, 150, 120))
        d.polygon([(0, 1250), (240, 1020), (480, 1250)], fill=(70, 80, 65))

    def _base_meio_tornado(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
        d.rectangle([0, 1250, W, H], fill=(90, 85, 70))

    def _anim_fundo_tornado(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _desenhar_nuvens(d, (0, 40, W, 420), t, seed=37, velocidade=70.0,
                         cor=(80, 90, 75), n=6)
        _desenhar_tornado(d, 540, 1420, 900, t)

    def _anim_meio_tornado(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _arvore_colada(tela, 130, 1400, t, fase=0.0, vento=3.0,
                      tons=((45, 55, 40), (60, 72, 52), (78, 92, 66)))
        _arvore_colada(tela, 950, 1410, t, fase=2.0, vento=3.0,
                      tons=((45, 55, 40), (60, 72, 52), (78, 92, 66)))

    def _anim_frente_tornado(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
        _grama_primeiro_plano(d, 1560, 1920, t, cor=(48, 46, 36), n=26)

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
    """Roda anime: pneu com banda de rodagem, aro com 5 raios girando
    (raios = função de t e da velocidade), cubo e brilho no aro."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(25, 25, 28), outline=TRAÇO, width=5)
    # banda de rodagem (tracinhos ao redor do pneu)
    for i in range(12):
        a = math.radians(ang * 0.5 + i * 30)
        x1 = cx + int(math.cos(a) * (r - 4))
        y1 = cy + int(math.sin(a) * (r - 4))
        x2 = cx + int(math.cos(a) * (r - 12))
        y2 = cy + int(math.sin(a) * (r - 12))
        d.line([(x1, y1), (x2, y2)], fill=(70, 70, 78), width=4)
    d.ellipse([cx - r + 14, cy - r + 14, cx + r - 14, cy + r - 14], fill=(180, 180, 190),
              outline=TRAÇO, width=3)
    for i in range(5):
        a = math.radians(ang + i * 72)
        d.line([(cx, cy), (cx + int(math.cos(a) * (r - 18)), cy + int(math.sin(a) * (r - 18)))],
               fill=(90, 90, 100), width=7)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(60, 60, 70), outline=TRAÇO, width=3)
    d.ellipse([cx - r + 22, cy - r + 22, cx - r + 34, cy - r + 34], fill=(255, 255, 255))


def _desenhar_escada_teto(d: ImageDraw.ImageDraw, x0: int, y_teto: int, larg: int,
                          t: float, balanco: float = 1.0) -> None:
    """Escada de alumínio amarrada no teto do Uno — balança com o carro.
    Trilhos com degraus, cordas e nós de amarração."""
    osc = 4.0 * balanco * math.sin(t * 2.2)
    y = y_teto - 26
    # dois trilhos + degraus (alumínio com brilho)
    d.rectangle([x0, y - 8 + osc, x0 + larg, y + 8 + osc], fill=(190, 195, 205),
                outline=TRAÇO, width=3)
    d.rectangle([x0, y - 8 + osc, x0 + larg, y - 2 + osc], fill=(225, 230, 238))
    for i in range(6):
        x = x0 + 14 + i * ((larg - 28) // 5)
        d.rectangle([x, y - 8 + osc, x + 10, y + 8 + osc], fill=(160, 165, 175),
                    outline=TRAÇO, width=2)
    # cordas amarrando a escada no teto (com nó)
    for x in (x0 + 30, x0 + larg - 30):
        d.line([(x, y + 8 + osc), (x, y_teto + 6)], fill=(120, 80, 40), width=5)
        d.ellipse([x - 7, y_teto - 2, x + 7, y_teto + 12], fill=(120, 80, 40))
        d.line([(x - 8, y_teto + 4), (x + 8, y_teto + 10)], fill=(90, 55, 25), width=3)


def _vidro_lateral(d: ImageDraw.ImageDraw, box: tuple) -> None:
    """Vidro anime: azul claro com reflexo diagonal branco e contorno."""
    x0, y0, x1, y1 = box
    d.rectangle([x0, y0, x1, y1], fill=(170, 210, 235), outline=TRAÇO, width=4)
    d.polygon([(x0 + 12, y1 - 6), (x0 + 46, y0 + 6), (x0 + 66, y0 + 6), (x0 + 32, y1 - 6)],
              fill=(255, 255, 255))
    d.polygon([(x0 + (x1 - x0) // 2, y1 - 6), (x0 + (x1 - x0) // 2 + 26, y0 + 6),
               (x0 + (x1 - x0) // 2 + 40, y0 + 6), (x0 + (x1 - x0) // 2 + 14, y1 - 6)],
              fill=(235, 245, 255))


def _desenhar_exterior_veiculo(d: ImageDraw.ImageDraw, modelo: str, t: float,
                               params: dict, box: tuple,
                               img: Image.Image | None = None) -> None:
    """Exterior do veículo em vista lateral, fiel ao modelo, em padrão
    anime: lataria com cel (faixa de luz no topo, sombra embaixo), vidros
    com reflexo, farol com brilho, grade, para-choque, espelho, maçanetas
    e placa. Sombra projetada no chão.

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

    # sombra projetada no chão (deforma junto na batida)
    if img is not None:
        _mesclar(img, lambda dd: dd.ellipse(
            [x0 + 10, y_chao - 6, x1 - 10 + int(deform * -40), y_chao + 22],
            fill=(0, 0, 0, 70)))
    else:
        d.ellipse([x0 + 10, y_chao - 6, x1 - 10 + int(deform * -40), y_chao + 22],
                  fill=(0, 0, 0, 70))

    if tipo == "moto":
        # duas rodas + tanque + guidão (sem carroceria)
        for wx in (x0 + 150, x1 - 150):
            _roda(d, wx, _chão_y(wx) - 62, 62, ang_roda)
        d.polygon([(x0 + 180, _chão_y(x0) - 120), (x0 + 420, _chão_y(x0) - 190),
                   (x0 + 560, _chão_y(x0) - 150), (x0 + 480, _chão_y(x0) - 90)],
                  fill=cor, outline=TRAÇO, width=5)
        d.polygon([(x0 + 200, _chão_y(x0) - 128), (x0 + 420, _chão_y(x0) - 186),
                   (x0 + 470, _chão_y(x0) - 168), (x0 + 260, _chão_y(x0) - 108)],
                  fill=_claro(cor, 40))
        d.line([(x0 + 560, _chão_y(x0) - 150), (x0 + 640, _chão_y(x0) - 240)], fill=TRAÇO, width=10)
        d.line([(x0 + 640, _chão_y(x0) - 240), (x0 + 700, _chão_y(x0) - 230)], fill=TRAÇO, width=10)
        d.ellipse([x0 + 700, _chão_y(x0) - 270, x0 + 760, _chão_y(x0) - 210],
                  fill=(255, 240, 150), outline=TRAÇO, width=4)  # farol redondo
        d.ellipse([x0 + 706, _chão_y(x0) - 264, x0 + 754, _chão_y(x0) - 216],
                  outline=(255, 255, 220), width=3)
        d.line([(x0 + 200, _chão_y(x0) - 100), (x0 + 420, _chão_y(x0) - 95)], fill=(200, 200, 210),
               width=8)  # escapamento
        d.line([(x0 + 420, _chão_y(x0) - 95), (x0 + 470, _chão_y(x0) - 110)], fill=(160, 160, 170),
               width=10)
        return

    if tipo == "onibus":
        y_top = _chão_y(cx) - 300
        d.rounded_rectangle([x0, y_top, x1, _chão_y(cx) - 60], radius=30, fill=cor,
                            outline=TRAÇO, width=6)
        # faixa de luz no topo + sombra embaixo (cel)
        d.rounded_rectangle([x0 + 6, y_top + 6, x1 - 6, y_top + 46], radius=24,
                            fill=_claro(cor, 38))
        d.rectangle([x0 + 6, _chão_y(cx) - 110, x1 - 6, _chão_y(cx) - 60], fill=_esc(cor, 30))
        # janelas com passageiros (silhuetas)
        for i in range(6):
            wx0 = x0 + 60 + i * 140
            _vidro_lateral(d, (wx0, y_top + 40, wx0 + 100, y_top + 150))
            if i % 2 == 0:
                hx = wx0 + 50
                d.ellipse([hx - 16, y_top + 108, hx + 16, y_top + 140], fill=(60, 45, 35))
        _vidro_lateral(d, (x0 + 8, y_top + 40, x0 + 60, y_top + 150))  # para-brisa
        for wx in (x0 + 150, x1 - 150, cx):
            _roda(d, wx, _chão_y(wx) - 55, 55, ang_roda)
        d.ellipse([x1 - 46, _chão_y(x1) - 130, x1 - 6, _chão_y(x1) - 90],
                  fill=(255, 240, 150), outline=TRAÇO, width=4)
        # placa + letreiro de destino
        d.rectangle([x1 - 200, y_top + 8, x1 - 60, y_top + 34], fill=(20, 20, 25),
                    outline=TRAÇO, width=3)
        d.rectangle([x0 + 80, _chão_y(cx) - 58, x0 + 180, _chão_y(cx) - 30],
                    fill=(240, 240, 235), outline=TRAÇO, width=3)
        return

    if tipo == "caminhao":
        y_top = _chão_y(cx) - 330
        # baú com nervuras + faixa
        d.rectangle([x0 + 330, y_top + 30, x1 - 20, _chão_y(cx) - 70], fill=(220, 220, 215),
                    outline=TRAÇO, width=6)
        for bx in range(x0 + 380, x1 - 40, 70):
            d.line([(bx, y_top + 30), (bx, _chão_y(cx) - 70)], fill=(190, 190, 185), width=4)
        d.rectangle([x0 + 330, y_top + 30, x1 - 20, y_top + 70], fill=_claro((220, 220, 215), 20))
        # cabine com cel
        d.polygon([(x0 + 20, _chão_y(cx) - 70), (x0 + 20, y_top + 60), (x0 + 130, y_top),
                   (x0 + 330, y_top), (x0 + 330, _chão_y(cx) - 70)], fill=cor, outline=TRAÇO, width=6)
        d.polygon([(x0 + 24, y_top + 64), (x0 + 128, y_top + 6), (x0 + 326, y_top + 6),
                   (x0 + 326, y_top + 40), (x0 + 130, y_top + 40), (x0 + 24, y_top + 96)],
                  fill=_claro(cor, 38))
        _vidro_lateral(d, (x0 + 60, y_top + 70, x0 + 300, y_top + 110))
        d.line([(x0 + 180, y_top + 70), (x0 + 180, y_top + 110)], fill=TRAÇO, width=4)
        for i in range(4):  # grade com filetes verticais
            d.line([(x0 + 60 + i * 22, _chão_y(cx) - 150), (x0 + 60 + i * 22, _chão_y(cx) - 80)],
                   fill=(200, 200, 200), width=8)
        d.ellipse([x0 + 300, _chão_y(cx) - 150, x0 + 326, _chão_y(cx) - 124],
                  fill=(255, 240, 150), outline=TRAÇO, width=4)
        for wx in (x0 + 110, x0 + 420, x1 - 140):
            _roda(d, wx, _chão_y(wx) - 55, 55, ang_roda)
        # tanque lateral + placa
        d.rounded_rectangle([x0 + 340, _chão_y(cx) - 120, x0 + 430, _chão_y(cx) - 78],
                            radius=12, fill=(160, 160, 170), outline=TRAÇO, width=3)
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
    # cel: faixa de luz no teto/capô + sombra na saia
    topo_luz = [(x, y) for (x, y) in corpo if y <= y_top + 40]
    if len(topo_luz) >= 2:
        d.polygon([(topo_luz[0][0] + 8, topo_luz[0][1] + 10),
                   (topo_luz[-1][0] - 8, topo_luz[-1][1] + 10),
                   (topo_luz[-1][0] - 8, topo_luz[-1][1] + 26),
                   (topo_luz[0][0] + 8, topo_luz[0][1] + 26)], fill=_claro(cor, 42))
    d.polygon([(corpo[0][0] + 4, corpo[0][1] - 34), (corpo[-1][0] - 4, corpo[-1][1] - 34),
               (corpo[-1][0] - 4, corpo[-1][1] - 4), (corpo[0][0] + 4, corpo[0][1] - 4)],
              fill=_esc(cor, 30))
    # janelas com reflexo + coluna central
    _vidro_lateral(d, jan)
    d.line([(jan[0] + (jan[2] - jan[0]) // 2, jan[1]), (jan[0] + (jan[2] - jan[0]) // 2, jan[3])],
           fill=TRAÇO, width=4)
    # espelho retrovisor lateral
    d.rectangle([jan[2] + 6, jan[1] + 14, jan[2] + 34, jan[1] + 40], fill=_esc(cor, 20),
                outline=TRAÇO, width=3)
    # grade (Tesla não tem) + faróis com brilho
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
    d.ellipse([frente_x - 2, _chão_y(cx) - 159, frente_x + 16, _chão_y(cx) - 141],
              fill=(255, 255, 220))
    d.rectangle([x0 + 8, _chão_y(cx) - 150, x0 + 30, _chão_y(cx) - 120],
                fill=(200, 40, 40), outline=TRAÇO, width=3)  # lanterna traseira
    # para-choque preto do Uno / maçanetas / placa
    if tipo == "hatch_compacto":
        d.rectangle([x0 + 10, _chão_y(cx) - 95, x1 - 10, _chão_y(cx) - 70], fill=(30, 30, 32))
    if tipo == "sedan_eletrico":
        for hx in (x0 + 300, x0 + 480):  # maçanetas embutidas (friso)
            d.line([(hx, _chão_y(cx) - 115), (hx + 46, _chão_y(cx) - 115)], fill=(120, 125, 135), width=5)
    else:
        for hx in (x0 + 300, x0 + 480):
            d.rectangle([hx, _chão_y(cx) - 118, hx + 40, _chão_y(cx) - 106], fill=(30, 30, 32))
    d.rectangle([frente_x - 60, _chão_y(cx) - 100, frente_x + 2, _chão_y(cx) - 76],
                fill=(240, 240, 235), outline=TRAÇO, width=3)  # placa dianteira
    # caçamba da picape com carga
    if tipo == "picape":
        d.rectangle([x0 + 520, y_capô + 8, x1 - 40, _chão_y(cx) - 80], fill=_esc(cor, 25),
                    outline=TRAÇO, width=4)
        d.rectangle([x0 + 560, y_capô + 20, x1 - 80, _chão_y(cx) - 96], fill=(170, 140, 95),
                    outline=TRAÇO, width=3)
    # rodas (por cima da lataria, com arco da caixa de roda)
    for wx, wr in rodas:
        d.ellipse([wx - wr - 10, _chão_y(wx) - 2 * wr - 8, wx + wr + 10, _chão_y(wx) - 8],
                  fill=_esc(cor, 35))
        _roda(d, wx, _chão_y(wx) - wr, wr, ang_roda)
    # escada no teto (Uno com escada)
    if spec.get("escada"):
        _desenhar_escada_teto(d, x0 + 180, y_top + 4, 320, t, balanco=bal)
    # rack do SUV
    if tipo == "suv":
        d.rectangle([x0 + 150, y_top - 22, x0 + 480, y_top - 8], fill=(40, 40, 45),
                    outline=TRAÇO, width=3)
        d.line([(x0 + 180, y_top - 22), (x0 + 180, y_top - 8)], fill=(90, 90, 100), width=4)
        d.line([(x0 + 450, y_top - 22), (x0 + 450, y_top - 8)], fill=(90, 90, 100), width=4)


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


def _retrovisor_carro(d: ImageDraw.ImageDraw) -> None:
    """Retrovisor interno com reflexo do céu (redesenhado por cima do
    para-brisa animado — na v2 o céu cobria o retrovisor)."""
    d.rectangle([430, 150, 650, 235], fill=(25, 25, 30), outline=TRAÇO, width=4)
    d.rectangle([440, 160, 640, 225], fill=(120, 170, 210))
    d.polygon([(450, 225), (500, 160), (530, 160), (480, 225)], fill=(220, 235, 245))
    d.line([(540, 150), (540, 175)], fill=TRAÇO, width=8)


def _carro_para_brisa(d: ImageDraw.ImageDraw, tela: Image.Image, t: float,
                      p: dict, hora_dia: float, estado: dict) -> None:
    """Para-brisa VIVO (plano de fundo do carro): céu + estrada em
    movimento + postes/árvores passando + chuva opcional.

    O conteúdo é desenhado numa camada e RECORTADO ao retângulo da
    janela com máscara — sem isso as nuvens transbordavam para as
    colunas do interior (artefato da v2)."""
    vel = p["velocidade_kmh"]
    vel_px = vel * 3.5
    x0, y0, x1, y1 = _JANELA_CARRO
    lw, lh = x1 - x0, y1 - y0
    # camada RECORTADA ao tamanho da janela (960x570): o código antigo
    # criava uma camada 1080x1920 + máscara 1080x1920 + multiply +
    # putalpha + alpha_composite da tela cheia a cada quadro (~45 ms)
    # só para recortar o conteúdo à janela. Desenhando direto no
    # recorte, o recorte É a janela — máscara desnecessária, mesmos
    # pixels (o desenho é clipado aos limites da camada).
    camada = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    dc = ImageDraw.Draw(camada, "RGBA")
    topo, base, cor_sol = _ceu_por_hora(hora_dia)
    faixa = Image.new("RGB", (1, max(1, lh)))
    faixa.putdata([_mistura(topo, base, y / max(1, lh - 1)) for y in range(max(1, lh))])
    camada.paste(faixa.resize((lw, lh)), (0, 0))
    if hora_dia < 5.5 or hora_dia >= 19.0:
        _desenhar_estrelas(dc, (0, 0, lw, lh), t, seed=11, n=12)
    else:
        sx, sy = _pos_sol(hora_dia, (0, 0, lw, lh))
        _desenhar_sol(dc, sx, sy, 40, cor_sol, t, tela=camada)
        _desenhar_nuvens(dc, (0, 0, lw, lh), t, seed=7, velocidade=20.0)
    # estrada em perspectiva: faixas que descem com a velocidade
    curva = p.get("curva", 0.0)
    # acostamento verde nas laterais do para-brisa (coords relativas)
    dc.polygon([(0, lh), (0, 380 - y0), (470 + curva - x0, 380 - y0), (0, lh)],
               fill=(70, 120, 70))
    dc.polygon([(lw, lh), (lw, 380 - y0), (610 + curva - x0, 380 - y0), (lw, lh)],
               fill=(70, 120, 70))
    dc.polygon([(470 + curva - x0, 380 - y0), (610 + curva - x0, 380 - y0),
                (lw, lh), (0, lh)], fill=(88, 88, 96))
    for i in range(5):
        yy = 380 + int(((i * 95 + t * vel_px) % 475))
        if yy > 700:  # nunca desenhar faixa fora do para-brisa
            continue
        k = (yy - 380) / 340.0
        larg = int(6 + 26 * k)
        xc = 540 + int(curva * k)
        dc.rectangle([xc - x0 - larg // 2, yy - y0,
                      xc - x0 + larg // 2, yy - y0 + int(18 + 40 * k)],
                     fill=(240, 220, 90))
    # postes/árvores passando nas laterais
    for i in range(6):
        yy = 380 + int(((i * 130 + t * vel_px * 1.4) % 560))
        k = (yy - 380) / 340.0
        for xx in (150, 930):
            h = int(30 + 90 * k)
            dc.line([(xx - x0, yy - y0), (xx - x0, yy - y0 - h)],
                    fill=(50, 60, 50), width=int(3 + 6 * k))
    # chuva no para-brisa (se o estado pedir)
    if estado.get("chuva_no_carro"):
        _desenhar_chuva(dc, (0, 0, lw, lh), t, intensidade=40, vento=20.0)
    tela.paste(camada, (x0, y0))  # camada opaca no retângulo da janela
    # moldura + divisor + retrovisor por cima do céu
    d.rectangle([x0, y0, x1, y1], outline=TRAÇO, width=8)
    d.line([((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1)], fill=TRAÇO, width=5)
    _retrovisor_carro(d)


def _carro_vidros_laterais(d: ImageDraw.ImageDraw, t: float, vel: float) -> None:
    """Vidros laterais: paisagem deslizando (só na faixa do vidro, acima
    dos bancos). Fica no plano do meio — na camada de fundo ficaria
    escondida atrás do interior opaco."""
    vel_px = vel * 3.5
    for i in range(8):
        xx = int(60 + ((_rand(51, i) * 960 + t * vel_px * 1.2) % 960))
        yy = 770 + int(_rand(51, i + 20) * 100)
        d.ellipse([xx - 16, yy - 26, xx + 16, yy + 26], fill=(70, 130, 80))


# -- métodos do carro dentro de CenarioAnimado (em 3 planos) ---------------
def _carro_base_fundo(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
    """Plano de fundo do carro: na vista exterior, céu + asfalto; na
    vista interior, nada (o fundo é o para-brisa animado)."""
    if str(self.estado.get("vista", "interior")) != "exterior":
        return None
    topo, base, _ = _ceu_por_hora(self.hora_dia)
    _gradiente_vertical(img, (0, 0, W, 1100), topo, base)
    d.rectangle([0, 1100, W, H], fill=(70, 75, 80))  # asfalto
    d.rectangle([0, 1100, W, 1140], fill=(90, 110, 70))  # acostamento


def _carro_base_meio(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
    """Plano do meio do carro: na vista interior, teto, colunas, bancos
    e piso; na vista exterior, nada (o carro é camada móvel)."""
    if str(self.estado.get("vista", "interior")) == "exterior":
        return None
    modelo = str(self.estado.get("modelo", "sedan"))
    spec = VEICULOS.get(modelo, VEICULOS["sedan"])
    # --- interior: teto, colunas, bancos, piso (o para-brisa é animado) ---
    interior = _hx(spec.get("cor_interior", "#3A3A40"))
    img.paste(Image.new("RGB", (W, H), interior), (0, 0))
    # furo do para-brisa: o céu do plano de fundo aparece só na janela
    d.rectangle([_JANELA_CARRO[0], _JANELA_CARRO[1], _JANELA_CARRO[2], _JANELA_CARRO[3]],
                fill=(0, 0, 0, 0))
    d.rectangle([0, 0, W, 150], fill=_esc(interior))  # teto
    d.rectangle([0, 40, W, 52], fill=_claro(interior, 12))  # friso do teto
    # luz de cortesia no teto
    d.rounded_rectangle([480, 60, 600, 96], radius=12, fill=(255, 240, 190),
                        outline=TRAÇO, width=3)
    d.rectangle([0, 150, 60, 1250], fill=_esc(interior))  # coluna A esq.
    d.rectangle([1020, 150, W, 1250], fill=_esc(interior))  # coluna A dir.
    d.line([(30, 150), (30, 1250)], fill=_claro(interior, 10), width=3)
    d.line([(1050, 150), (1050, 1250)], fill=_claro(interior, 10), width=3)
    _retrovisor_carro(d)
    # bancos (atrás dos personagens) + encostos de cabeça + costura
    for x0b, x1b in ((180, 500), (660, 980)):
        d.rounded_rectangle([x0b, 900, x1b, 1420], radius=60, fill=_esc(interior),
                            outline=TRAÇO, width=5)
        d.rounded_rectangle([x0b + 14, 914, x1b - 14, 1406], radius=52,
                            outline=_claro(interior, 14), width=3)
        # costura central + laterais
        d.line([((x0b + x1b) // 2, 920), ((x0b + x1b) // 2, 1400)],
               fill=_claro(interior, 22), width=3)
        d.line([(x0b + 44, 920), (x0b + 44, 1400)], fill=_claro(interior, 10), width=2)
        d.line([(x1b - 44, 920), (x1b - 44, 1400)], fill=_claro(interior, 10), width=2)
        d.rounded_rectangle([x0b + 80, 820, x1b - 80, 920], radius=30, fill=_esc(interior),
                            outline=TRAÇO, width=5)
        d.rounded_rectangle([x0b + 92, 832, x1b - 92, 908], radius=24,
                            outline=_claro(interior, 14), width=3)
    d.rectangle([0, 1500, W, H], fill=(25, 25, 30))  # piso/tapete


def _carro_anim_fundo(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
    """Fundo animado do carro: só a vista interior tem (para-brisa)."""
    if str(self.estado.get("vista", "interior")) == "exterior":
        return None
    _carro_para_brisa(d, tela, t, self.params(t), self.hora_dia, self.estado)


def _carro_anim_meio(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
    """Meio animado do carro: vista exterior (rua + veículo) ou interior
    (paisagem dos vidros laterais)."""
    if str(self.estado.get("vista", "interior")) == "exterior":
        _carro_anim_exterior(self, d, tela, t, self.params(t))
    else:
        _carro_vidros_laterais(d, t, self.params(t)["velocidade_kmh"])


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
        _arvore_colada(tela, xx, 1100, t, fase=i, escala=0.9)
    # prédios ao fundo passando devagar (paralaxe)
    for i in range(4):
        xx = int(((i * 420 - t * vel * 1.2) % 1400) - 160)
        bh = 220 + (i * 67) % 160
        d.rectangle([xx, 1100 - bh, xx + 150, 1100], fill=(120, 130, 155))
        for wy in range(1100 - bh + 18, 1090, 34):
            for wx in range(xx + 14, xx + 136, 30):
                if (wx + wy) % 3 == 0:
                    d.rectangle([wx, wy, wx + 12, wy + 16], fill=(200, 225, 245))
    _desenhar_exterior_veiculo(d, str(self.estado.get("modelo", "sedan")), t, p,
                               (90, 1560, 990), img=tela)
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
            def _poeira_ext(dd, ox, oy):
                for i in range(16):
                    x = int(900 + _rand(61, i) * 160 + 30 * math.sin(t * 2 + i))
                    y = int(1450 + _rand(61, i + 30) * 120)
                    r = int(14 + 26 * p["poeira"] * _rand(61, i + 60))
                    dd.ellipse([x - ox - r, y - oy - r // 2, x - ox + r, y - oy + r // 2],
                               fill=(160, 145, 120, 150))
            _colar(tela, (890, 1440, 1080, 1580), _poeira_ext)
        return
    interior = _hx(spec.get("cor_interior", "#3A3A40"))
    # --- painel (cobre a base do tronco: personagem "atrás" do painel) ---
    d.rounded_rectangle([40, 1240, 1040, 1580], radius=40, fill=interior, outline=TRAÇO, width=6)
    d.rounded_rectangle([40, 1240, 1040, 1280], radius=40, fill=_claro(interior, 18))
    d.rectangle([40, 1260, 1040, 1280], fill=_claro(interior, 18))
    # costura do painel
    d.line([(60, 1300), (1020, 1300)], fill=_claro(interior, 22), width=3)
    # saídas de ar com lamelas
    for x in (120, 900):
        d.rectangle([x, 1310, x + 90, 1350], fill=(20, 20, 24), outline=TRAÇO, width=3)
        for lx in range(x + 12, x + 84, 14):
            d.line([(lx, 1314), (lx, 1346)], fill=(90, 90, 100), width=3)
    # mostradores: velocímetro + conta-giros (ou tela do Tesla)
    if spec["tela_central"] == "grande":
        d.rounded_rectangle([430, 1290, 660, 1530], radius=18, fill=(15, 18, 25),
                            outline=TRAÇO, width=5)
        d.text((470, 1330), f"{int(p['velocidade_kmh'])}", fill=(255, 255, 255))
        d.text((470, 1420), "km/h  •  D" if p["marcha"] == "D" else "km/h", fill=(150, 200, 255))
        d.rectangle([470, 1480, 470 + int(140 * p["rpm"] / 6000), 1500], fill=(80, 200, 120))
        d.rectangle([470, 1480, 610, 1500], outline=(60, 60, 70), width=2)
    else:
        for (gx, val, vmax, rotulo) in ((200, p["velocidade_kmh"], 200.0, "km/h"),
                                         (880, p["rpm"], 7000.0, "rpm")):
            d.ellipse([gx - 70, 1330, gx + 70, 1470], fill=(15, 15, 20), outline=TRAÇO, width=5)
            # marcadores do mostrador
            for mi in range(9):
                a0 = math.radians(-120 + 240 * mi / 8.0)
                d.line([(gx + int(math.cos(a0) * 58), 1400 + int(math.sin(a0) * 58)),
                        (gx + int(math.cos(a0) * 66), 1400 + int(math.sin(a0) * 66))],
                       fill=(200, 200, 210), width=3)
            ang = math.radians(-120 + 240 * min(1.0, val / vmax))
            d.line([(gx, 1400), (gx + int(math.cos(ang) * 52), 1400 + int(math.sin(ang) * 52))],
                   fill=(255, 60, 40), width=5)
            d.ellipse([gx - 8, 1392, gx + 8, 1408], fill=(200, 200, 210))
            d.text((gx - 24, 1440), rotulo, fill=(220, 220, 220))
        if spec["tela_central"] == "media":
            d.rectangle([470, 1330, 610, 1420], fill=(15, 18, 25), outline=TRAÇO, width=4)
            d.text((490, 1360), f"{int(p['velocidade_kmh'])}", fill=(255, 255, 255))
    # luzes do painel ao ligar
    if p.get("luzes_painel") is False:
        _colar(tela, (40, 1240, 1040, 1580),
               lambda dd, ox, oy: dd.rectangle([40 - ox, 1240 - oy, 1040 - ox, 1580 - oy],
                                               fill=(0, 0, 0, 90)))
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
        d.ellipse([alav[0] - 10, alav[1] - 12, alav[0] + 2, alav[1] - 2],
                  fill=(255, 255, 255))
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
    # couro do volante: arco claro no topo
    d.arc([vcx - vr, vcy - vr, vcx + vr, vcy + vr], 200, 340, fill=(120, 120, 130), width=8)
    for k in range(3):
        a = ang + math.radians(k * 120 + 90)
        d.line([(vcx, vcy), (vcx + int(math.cos(a) * (vr - 20)), vcy + int(math.sin(a) * (vr - 20)))],
               fill=TRAÇO, width=14)
    d.ellipse([vcx - 52, vcy - 52, vcx + 52, vcy + 52], fill=(40, 40, 48),
              outline=TRAÇO, width=5)
    d.ellipse([vcx - 22, vcy - 22, vcx + 22, vcy + 22], fill=(90, 90, 100),
              outline=TRAÇO, width=3)
    if p.get("buzina"):
        for r in (70, 100, 130):
            d.arc([vcx - r, vcy - r, vcx + r, vcy + r], -50, 50, fill=(255, 220, 0), width=7)
    # --- airbag (batida) ---
    if p.get("airbag", 0.0) > 0:
        r = int(150 * p["airbag"])
        d.ellipse([vcx - r, vcy - r, vcx + r, vcy + r], fill=(240, 240, 235),
                  outline=TRAÇO, width=5)
        d.ellipse([vcx - r + 20, vcy - r + 20, vcx + r - 20, vcy + r - 20],
                  outline=(200, 200, 195), width=3)
    # --- poeira da batida ---
    if p.get("poeira", 0.0) > 0:
        def _poeira_int(dd, ox, oy):
            for i in range(18):
                x = int(100 + _rand(71, i) * 880)
                y = int(900 + _rand(71, i + 40) * 700)
                r = int(10 + 30 * p["poeira"] * _rand(71, i + 80))
                dd.ellipse([x - ox - r, y - oy - r // 2, x - ox + r, y - oy + r // 2],
                           fill=(170, 155, 130, 110))
        _colar(tela, (90, 890, 990, 1610), _poeira_int)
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
        _colar(tela, (420, 110, 660, 200),
               lambda dd, ox, oy: dd.ellipse([430 - ox, 120 - oy, 650 - ox, 190 - oy],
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


def _octogono_base_fundo(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
    """Arena anime (plano de fundo): fundo em gradiente escuro, telão com
    letreiro, placas de LED, truss com holofotes."""
    _gradiente_vertical(img, (0, 0, W, 900), (26, 26, 40), (14, 14, 22))
    d.rectangle([0, 900, W, H], fill=(18, 18, 26))
    # telão / placas de LED no fundo
    d.rectangle([80, 90, 1000, 210], fill=(10, 10, 18), outline=(200, 30, 30), width=5)
    d.rectangle([90, 100, 990, 200], fill=(24, 24, 40))
    d.text((120, 120), "UFC  •  LUTA DA NOITE", fill=(255, 255, 255))
    d.text((120, 160), "AO VIVO", fill=(255, 60, 60))
    d.ellipse([930, 130, 950, 150], fill=(255, 60, 60))
    d.rectangle([80, 230, 1000, 280], fill=(20, 20, 30))
    for i, cor in enumerate(((200, 30, 30), (255, 220, 0), (40, 120, 255), (255, 255, 255))):
        d.rectangle([120 + i * 220, 240, 300 + i * 220, 270], fill=cor)
    # truss de luzes no topo
    d.rectangle([60, 40, 1020, 70], fill=(40, 40, 50))
    for x in (180, 380, 540, 700, 900):
        d.polygon([(x - 26, 70), (x + 26, 70), (x + 14, 110), (x - 14, 110)], fill=(60, 60, 75))
        d.ellipse([x - 12, 96, x + 12, 120], fill=(255, 240, 180))


def _octogono_base_meio(self, d: ImageDraw.ImageDraw, img: Image.Image) -> None:
    """Jaula do octógono (plano do meio): lona com marcas, grade de 8
    lados, postes e cantos com banquinho, balde e toalha."""
    # (a plateia é camada MÓVEL: cabeças desenhadas só em _octogono_anim_meio,
    # senão cada frame teria a cabeça da base + a cabeça balançando)
    # octógono: grade de 8 lados (vista frontal, leve perspectiva)
    oct_pts = [(140, 900), (940, 900), (1010, 1050), (1010, 1450),
               (940, 1620), (140, 1620), (70, 1450), (70, 1050)]
    d.polygon(oct_pts, fill=(150, 150, 160), outline=TRAÇO, width=8)
    # lona com textura (linhas de costura) e marcas de luta
    for lx in range(180, 940, 90):
        d.line([(lx, 950), (lx, 1580)], fill=(135, 135, 145), width=2)
    for i in range(6):
        mx = 200 + int(_rand(101, i) * 680)
        my = 1000 + int(_rand(101, i + 30) * 520)
        d.ellipse([mx - 26, my - 8, mx + 26, my + 8], fill=(120, 120, 130))
    # postes da grade em cada vértice + trilho superior
    for (vx, vy) in oct_pts:
        d.rectangle([vx - 12, vy - 130, vx + 12, vy + 130], fill=(40, 40, 48),
                    outline=TRAÇO, width=4)
        d.rectangle([vx - 16, vy - 138, vx + 16, vy - 118], fill=(200, 30, 30),
                    outline=TRAÇO, width=3)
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
        d.ellipse([cx + 100, 1590, cx + 140, 1610], fill=(255, 255, 255))
        d.rectangle([cx - 110, 1470, cx - 40, 1500], fill=(240, 240, 240), outline=TRAÇO, width=3)
        # garrafa de água no canto
        d.rectangle([cx + 60, 1470, cx + 78, 1500], fill=(80, 160, 220), outline=TRAÇO, width=2)


def _octogono_anim_meio(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
    p = self.params(t)
    excit = p["excitacao"]
    # plateia em 3 planos: fundo escuro e pequeno, meio detalhado,
    # frente grande com celulares acesos
    cores_pele = [(90, 70, 55), (120, 90, 65), (150, 115, 85), (200, 160, 120)]
    cores_cabelo = [(20, 15, 10), (60, 40, 20), (120, 90, 50), (180, 180, 190), (40, 40, 45)]
    for fila, y in enumerate((330, 420, 510, 600)):
        for i in range(12):
            x = 70 + i * 84 + (fila % 2) * 30
            bob = int((4 + 14 * excit) * math.sin(t * (2.0 + excit * 3.0) + i * 1.3 + fila))
            r = 16 + fila * 3
            pele = cores_pele[(i + fila) % len(cores_pele)]
            cabelo = cores_cabelo[(i * 2 + fila) % len(cores_cabelo)]
            if fila == 0:
                # fundo: silhueta escura, sem detalhe
                d.ellipse([x - r, y - r + bob, x + r, y + r + bob], fill=(45, 40, 55),
                          outline=TRAÇO, width=2)
                continue
            d.ellipse([x - r, y - r + bob, x + r, y + r + bob], fill=pele,
                      outline=TRAÇO, width=3)
            # cabelo (meia-lua no topo da cabeça)
            d.pieslice([x - r, y - r + bob, x + r, y - r + 22 + bob], 180, 360, fill=cabelo)
            if excit > 0.65 and (i + fila) % 2 == 0:
                d.line([(x - 20, y - 10 + bob), (x - 34, y - 70 + bob)], fill=pele, width=8)
                d.line([(x + 20, y - 10 + bob), (x + 34, y - 70 + bob)], fill=pele, width=8)
            if fila == 3 and (i + fila) % 3 == 0:
                # celular filmando com tela acesa
                d.rectangle([x + 22, y - 64 + bob, x + 44, y - 28 + bob],
                            fill=(20, 20, 25), outline=TRAÇO, width=2)
                d.rectangle([x + 25, y - 60 + bob, x + 41, y - 32 + bob],
                            fill=(140, 200, 255))
    # placar: round + tempo contando
    mins = int(p["tempo_round"] // 60)
    segs = int(p["tempo_round"] % 60)
    d.rounded_rectangle([380, 300, 700, 380], radius=14, fill=(10, 10, 18), outline=TRAÇO, width=4)
    d.text((410, 318), f"ROUND {p['round']}   {mins}:{segs:02d}", fill=(255, 220, 0))
    # sino: balançando + clarão quando toca
    sino = p["sino"]
    if sino > 0:
        sx, sy = 990, 330
        _colar(tela, (sx - 50, sy - 50, sx + 50, sy + 50),
               lambda dd, ox, oy: (
                   dd.ellipse([sx - ox - 26, sy - oy - 26, sx - ox + 26, sy - oy + 26],
                              fill=(255, 220, 0, int(200 * sino)), outline=TRAÇO, width=4),
                   dd.arc([sx - ox - 44, sy - oy - 44, sx - ox + 44, sy - oy + 44],
                          -40, 40, fill=(255, 220, 0, int(220 * sino)), width=6)))
        d.text((900, 300), "DING!", fill=(255, 220, 0))
    # (o árbitro é desenhado no primeiro plano: ele circula ENTRE a
    # câmera e os lutadores e precisa ficar visível, não atrás deles)


def _octogono_anim_frente(self, d: ImageDraw.ImageDraw, tela: Image.Image, t: float) -> None:
    p = self.params(t)
    # holofotes varrendo a arena (cones de luz mesclados, não sólidos)
    for k, x0l in enumerate((180, 540, 900)):
        ang = math.sin(t * 0.7 + k * 2.1) * 260
        _mesclar(tela, lambda dd, x0l=x0l, ang=ang: dd.polygon(
            [(x0l, 110), (x0l - 130 + int(ang), 900), (x0l + 130 + int(ang), 900)],
            fill=(255, 240, 180, 26)))
    # poça de luz no centro da lona (segue o holofote central)
    xc_luz = 540 + int(math.sin(t * 0.7 + 2.1) * 200)
    _mesclar(tela, lambda dd: dd.ellipse(
        [xc_luz - 260, 1150, xc_luz + 260, 1450], fill=(255, 240, 180, 22)))
    # flash de nocaute (véu mesclado — outline com alfa via ImageDraw
    # viraria amarelo chapado no RGB final)
    if p["clima"] == "nocaute":
        brilho = int(30 + 25 * math.sin(t * 6.0))
        _mesclar(tela, lambda dd: dd.rectangle(
            [0, 0, W, H], outline=(255, 220, 0, brilho), width=18))


def _desenhar_arbitro(d: ImageDraw.ImageDraw, x: int, y: int, t: float,
                      clima: str = "luta", vencedor: str = "esquerda",
                      escala: float = 2.2) -> None:
    """Árbitro de camisa preta listrada: circula, separa, levanta o braço
    do vencedor."""
    s = escala
    balanco = int(4 * math.sin(t * 1.8))
    # pernas + tronco + cabeça
    d.line([(x - int(14 * s), y + int(90 * s)), (x - int(18 * s), y + int(170 * s))],
           fill=(20, 20, 25), width=int(16 * s))
    d.line([(x + int(14 * s), y + int(90 * s)), (x + int(18 * s), y + int(170 * s))],
           fill=(20, 20, 25), width=int(16 * s))
    d.rounded_rectangle([x - int(34 * s), y - int(10 * s), x + int(34 * s), y + int(95 * s)],
                        radius=int(18 * s), fill=(15, 15, 20), outline=TRAÇO, width=4)
    # listras brancas da camisa de árbitro
    for lx in (-16, 0, 16):
        d.line([(x + int(lx * s), y + int(6 * s)), (x + int(lx * s), y + int(88 * s))],
               fill=(220, 220, 225), width=int(4 * s))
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
    _colar(tela, (70, 1450, 1010, 1620),
           lambda dd, ox, oy: (
               [dd.line([(x - ox, 1450 - oy), (x - ox + 60, 1620 - oy)],
                        fill=(220, 220, 230, 110), width=3)
                for x in range(70, 1010, 46)],
               [dd.line([(x - ox + 60, 1450 - oy), (x - ox, 1620 - oy)],
                        fill=(220, 220, 230, 110), width=3)
                for x in range(70, 1010, 46)]))


# ---------------------------------------------------------------------------
# Ligação das funções do carro/octógono à classe + fábrica + legado
# ---------------------------------------------------------------------------
CenarioAnimado._base_fundo_carro = _carro_base_fundo
CenarioAnimado._base_meio_carro = _carro_base_meio
CenarioAnimado._anim_fundo_carro = _carro_anim_fundo
CenarioAnimado._anim_meio_carro = _carro_anim_meio
CenarioAnimado._base_fundo_octogono = _octogono_base_fundo
CenarioAnimado._base_meio_octogono = _octogono_base_meio
CenarioAnimado._anim_meio_octogono = _octogono_anim_meio
CenarioAnimado._anim_frente_octogono = _octogono_anim_frente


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
