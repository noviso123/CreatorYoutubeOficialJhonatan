#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Personagens anime 2D do motor de animação (RIG v3 — estilo anime completo).

Desenho 100% vetorial por código (PIL), sem foto, sem asset externo e sem
cópia dos personagens dos vídeos de referência. O rig v3 reconstrói o trio
do drama como anime de corpo inteiro, com proporções humanas corretas
(~7 cabeças de altura): pernas longas e reais (coxa, joelho, canela, pé,
sapato), braços com cotovelo e antebraço, mãos com dedos articulados,
tronco com cintura e quadril (não retângulo), pescoço e ombros. Cabeça e
rosto anime: olhos grandes com brilho/highlight e cílios, sobrancelha
expressiva, nariz pequeno, boca articulada (para lip-sync), cabelo
detalhado em mechas com volume e estilo próprio por personagem, orelhas.
Roupas em camadas com dobras, gola, bolsos, cinto, mangas, calça/saia com
caimento, sapatos detalhados; sombreamento cel anime (luz e sombra em
camadas duras, não gradiente) e contorno (lineart) consistente.

Dois caminhos de desenho convivem aqui:

* v1 — os 4 personagens dos outros canais (detetive, jhona, glitch, lia).
  NÃO mexer: o desenho deles é o que já foi validado.
* v3 — o trio do drama (luna, rafael, dona_celia), reconstruído como
  anime. Cada um é uma pessoa diferente de verdade: rosto próprio
  (formato, olhos, nariz, boca, sobrancelhas), cabelo próprio (corte,
  cor, volume), corpo próprio (altura, largura, postura) e roupa própria
  (modelo que veste o corpo, com dobra, volume e sombreamento cel).
  Silhueta reconhecível sem cor.

Rig v3 por partes com pivôs: pescoço, ombro/cotovelo, quadril/joelho.
A boca NUNCA é deformada por warp: ela é uma parte desenhada que troca de
forma (sorriso / "o" pequeno / "o" grande / reta / choro / dentes) guiada
pelo envelope da fala. Olhos, sobrancelha e boca compõem as expressões.

MÃOS (v3): mão desenhada com palma e dedos de verdade, em 3 estados —
"aberta", "fechada" e "segurando" (dedos envolvendo alça/cabo). compor()
expõe a posição da palma em ``chibi.ultimas_ancoras`` (``{"mao_f":
(x, y, ang), ...}``, coordenadas da imagem devolvida) para o render
prender o objeto na mão; ``camada_mao()`` devolve a camada dos dedos para
colar POR CIMA do objeto segurado. ``pose_para(objeto)`` devolve os
kwargs de compor() para segurar balde, caneta, documento, celular ou
cadeira.

Vistas: compor(vista="frente" | "lado" | "costas") — frente é o caminho
do render; lado (perfil) e costas existem para as folhas de design.
Nas vistas de lado/costas a pose é neutra (braços ao lado do corpo).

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
    # --- drama-shorts-play (Mininovelas) — rig v3: cada um é único ---
    "luna": {
        "canal": "drama-shorts-play", "nome": "Luna", "rig_v3": True,
        "pele": "#F2C9A0", "cabelo": "#5A3A22", "cabelo_estilo": "longo",
        "roupa": "#3A6EA5", "roupa_tipo": "uniforme", "calca": "#2C4A6B",
        "acessorio": "avental", "cor_assinatura": "#3A6EA5",
        "variantes": {"presidencia": {"roupa": "#1F2A44", "roupa_tipo": "terno", "acessorio": "colar"}},
    },
    "rafael": {
        "canal": "drama-shorts-play", "nome": "Rafael", "rig_v3": True,
        "pele": "#E8B88A", "cabelo": "#1F1A16", "cabelo_estilo": "curto",
        "roupa": "#7A1F2B", "roupa_tipo": "terno", "calca": "#3A3A3A",
        "acessorio": "gravata", "cor_assinatura": "#7A1F2B",
    },
    "dona_celia": {
        "canal": "drama-shorts-play", "nome": "Dona Célia", "rig_v3": True,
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
    # --- drama-shorts-play (elenco ampliado) — rig v1 FALLBACK, NÃO é o
    # padrão aprovado. Estes 4 têm ficha APROVADA em imagem (a referência
    # canônica é a ficha, não este desenho): o rig v1 aqui é só um
    # placeholder para o motor offline conseguir compor a cena sem
    # KeyError. O desenho v1 é chibi (cabeça grande, corpo simplificado)
    # e está ABAIXO do padrão de docs/estilo-aprovado.md — NÃO usar como
    # visual aprovado. Pendência: construir o rig v3 de cada um deles
    # (layout, rosto, cabelo, torso próprios) comparando lado a lado com
    # a ficha, antes de qualquer uso em vídeo. Cores extraídas das fichas.
    "carlos": {
        "canal": "drama-shorts-play", "nome": "Carlos", "fallback_v1": True,
        "ficha": "workspace/validacao-personagens-v4/segmentos/"
                 "media-generation-s1-funcionario-carlos-prova-0-"
                 "599fa982-f1ab-4d71-a136-86f19c40ab47.webp",
        "pele": "#E8B88A", "cabelo": "#1F1A16", "cabelo_estilo": "curto",
        "roupa": "#A8C4DE", "roupa_tipo": "terno", "calca": "#3A3A3A",
        "acessorio": "cracha", "cor_assinatura": "#A8C4DE",
    },
    "sofia": {
        "canal": "drama-shorts-play", "nome": "Sofia", "fallback_v1": True,
        "ficha": "workspace/validacao-personagens-v4/"
                 "media-generation-sofia-personagem-prova-0-"
                 "9cb7944b-a5c7-407e-9437-e2194b72d171.webp",
        "pele": "#F2C9A0", "cabelo": "#4A2F1A", "cabelo_estilo": "preso",
        "roupa": "#2E2E33", "roupa_tipo": "terno", "calca": "#2E2E33",
        "acessorio": "colar", "cor_assinatura": "#2E2E33",
    },
    "seu_antonio": {
        "canal": "drama-shorts-play", "nome": "Seu Antônio", "fallback_v1": True,
        "ficha": "workspace/validacao-personagens-v4/"
                 "media-generation-seu-antonio-personagem-prova-0-"
                 "64145076-fbc4-4300-b8f4-55e8b44b5e9c.webp",
        "pele": "#D8A67C", "cabelo": "#9A9A9A", "cabelo_estilo": "curto",
        "roupa": "#7A7A7A", "roupa_tipo": "terno", "calca": "#6E6E6E",
        "acessorio": "chaves", "cor_assinatura": "#7A7A7A",
    },
    "camila": {
        "canal": "drama-shorts-play", "nome": "Camila", "fallback_v1": True,
        "ficha": "workspace/validacao-personagens-v4/"
                 "media-generation-camila-personagem-prova-0-"
                 "c62fde6f-8619-40b3-a215-1661d536aa15.webp",
        "pele": "#F2C9A0", "cabelo": "#D8B56B", "cabelo_estilo": "longo",
        "roupa": "#1F2A44", "roupa_tipo": "terno", "calca": "#1F2A44",
        "acessorio": "", "cor_assinatura": "#1F2A44",
    },
    # --- drama-shorts-play — PROVA DE DISTINÇÃO do agente de imagem ---
    # Dona Eulália, ~72 anos, moradora do prédio: gerada pelo agente
    # (robots/agentes/imagem.py) como prova de que o gerador cria
    # personagens NOVOS e TOTALMENTE DIFERENTES dos 7 existentes —
    # outra idade, outro cabelo, óculos, vestido floral. NÃO aprovada:
    # a ficha em nuvem e a aprovação do usuário estão pendentes.
    # Fallback v1 (chibi) até ganhar ficha + rig v3 próprio.
    "dona_eulalia": {
        "canal": "drama-shorts-play", "nome": "Dona Eulália", "fallback_v1": True,
        "gerado_pelo_agente": True, "idade": 72, "genero": "feminino",
        "pele": "#F2C9A0", "cabelo": "#F2F2F2", "cabelo_estilo": "curto",
        "roupa": "#C96A8B", "roupa_tipo": "vestido", "calca": "#C96A8B",
        "acessorio": "oculos", "cor_assinatura": "#C96A8B",
        "oculos": True, "estampa": "floral",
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

TRAÇO = (30, 20, 16, 255)  # traço preto grosso do estilo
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
# Utilidades de desenho v3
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


def _sombra(img: Image.Image, poligono, cor=(20, 10, 10), alfa: int = 110) -> None:
    """Sombreamento cel: polígono translúcido sobre a imagem."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon(poligono, fill=cor + (alfa,))
    img.paste(Image.alpha_composite(img, ov), (0, 0))


def _luz(img: Image.Image, poligono, alfa: int = 90) -> None:
    """Luz cel: polígono branco translúcido sobre a imagem."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon(poligono, fill=(255, 255, 255, alfa))
    img.paste(Image.alpha_composite(img, ov), (0, 0))


def _cel(d: ImageDraw.ImageDraw, poligono, cor_base, f: float = 0.66) -> None:
    """Sombra cel SÓLIDA (tom mais escuro da própria cor, borda dura):
    é o que faz o desenho ler como anime em vez de forma vetorial
    chapada. A luz vem da ESQUERDA: a sombra fica à direita/embaixo."""
    d.polygon(poligono, fill=_escurecer(cor_base, f))


def _cel_luz(d: ImageDraw.ImageDraw, poligono, cor_base, f: float = 1.16) -> None:
    """Luz cel SÓLIDA (tom mais claro da própria cor, borda dura)."""
    d.polygon(poligono, fill=_clarear(cor_base, f))


def _faixa_larga(pts_linha, largura: float) -> list:
    """Converte uma polilinha numa faixa (polígono) de `largura` total,
    para desenhar DOBRAS como formas de sombra — não só linhas finas.
    A largura afunila nas pontas (começa e termina em ponta)."""
    n = len(pts_linha)
    if n < 2:
        return list(pts_linha)
    esq, dir_ = [], []
    for i, p in enumerate(pts_linha):
        p0 = pts_linha[max(0, i - 1)]
        p1 = pts_linha[min(n - 1, i + 1)]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        comp = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / comp, dx / comp
        # afunila nas pontas: 40% da largura nas extremidades
        k = 0.4 + 0.6 * math.sin(math.pi * i / max(1, n - 1)) if n > 2 else 1.0
        w = largura * k / 2.0
        esq.append((p[0] + nx * w, p[1] + ny * w))
        dir_.append((p[0] - nx * w, p[1] - ny * w))
    return esq + list(reversed(dir_))


def _bola_articulacao(d: ImageDraw.ImageDraw, centro, r: float, cor,
                      sombra_f: float = 0.68) -> None:
    """Bola de articulação (joelho/cotovelo) com volume: círculo com
    contorno + sombra cel no quadrante inferior-direito + luz em cima.
    (Na v3 era um círculo chapado da cor do membro.)"""
    cx, cy = centro
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=cor, outline=TRAÇO, width=3)
    d.pieslice([cx - r, cy - r, cx + r, cy + r], 0, 90,
               fill=_escurecer(cor, sombra_f))
    d.pieslice([cx - r * 0.85, cy - r * 0.85, cx + r * 0.85, cy + r * 0.85],
               200, 330, fill=_clarear(cor, 1.14))
    d.arc([cx - r, cy - r, cx + r, cy + r], 0, 90,
          fill=_escurecer(cor, 0.55), width=2)


def _pts_segmento(p0, p1, w0: float, w1: float) -> list:
    """Polígono de um segmento afunilado p0 -> p1 (larguras w0, w1)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    comp = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / comp, dx / comp
    return [(p0[0] + nx * w0 / 2, p0[1] + ny * w0 / 2),
            (p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2),
            (p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2),
            (p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2)]


def _membro(d: ImageDraw.ImageDraw, p0, p1, w0: float, w1: float, fill,
            sombra: bool = True, bulge: float = 0.16) -> None:
    """Membro com VOLUME (não tubo reto): a largura segue um perfil com
    bojo — coxa/panturrilha/antebraço incham no meio e afunilam nas
    pontas — e o sombreamento cel é SÓLIDO e largo: sombra dura cobrindo
    ~45% do lado OPOSTO à luz + faixa de luz fina no lado da luz.
    A luz vem do alto-esquerda (padrão anime): a sombra fica sempre no
    lado que aponta para baixo-direita, qualquer que seja a direção do
    membro. (Na v3 o membro era um tubo reto com uma sombra translúcida
    estreita: lia como palito chapado.)"""
    n = 12
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    comp = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / comp, dx / comp
    # lado da sombra: a normal que aponta para baixo-direita (longe da luz)
    lado_sombra = 1.0 if (nx * 0.7 + ny * 0.7) >= 0 else -1.0
    wmax = max(w0, w1)
    lado_a, lado_b, centro, larguras = [], [], [], []
    for i in range(n + 1):
        t = i / n
        x = p0[0] + dx * t
        y = p0[1] + dy * t
        w = (w0 + (w1 - w0) * t) / 2.0
        w += bulge * wmax * 0.5 * math.sin(math.pi * t)
        centro.append((x, y))
        larguras.append(w)
        lado_a.append((x + nx * w, y + ny * w))
        lado_b.append((x - nx * w, y - ny * w))
    d.polygon(lado_a + list(reversed(lado_b)), fill=fill, outline=TRAÇO, width=4)
    if sombra:
        borda_sombra = lado_a if lado_sombra > 0 else lado_b
        borda_luz = lado_b if lado_sombra > 0 else lado_a
        # sombra cel sólida: borda interna curva (mais larga no bojo)
        sombra_pts = []
        for i in range(n + 1):
            t = i / n
            x, y = centro[i]
            w = larguras[i]
            k = -0.05 + 0.35 * t
            sombra_pts.append((x + lado_sombra * nx * w * k,
                               y + lado_sombra * ny * w * k))
        d.polygon(sombra_pts + list(reversed(borda_sombra)),
                  fill=_escurecer(fill, 0.66))
        # faixa de luz sólida no lado da luz, fina
        luz_pts = []
        for i in range(n + 1):
            t = i / n
            x, y = centro[i]
            w = larguras[i]
            luz_pts.append((x - lado_sombra * nx * w * 0.72,
                            y - lado_sombra * ny * w * 0.72))
        d.polygon(luz_pts + list(reversed(borda_luz)),
                  fill=_clarear(fill, 1.14))
    # contorno externo por cima (a sombra/luz cobrem parte dele)
    d.line(lado_a + list(reversed(lado_b)) + [lado_a[0]], fill=TRAÇO, width=4,
           joint="curve")


def _dir(ang_graus: float) -> tuple[float, float]:
    a = math.radians(ang_graus)
    return (math.sin(a), math.cos(a))


def _avancar(p, u, dist: float):
    return (p[0] + u[0] * dist, p[1] + u[1] * dist)

# ---------------------------------------------------------------------------
# Rosto v3 — anime: olhos grandes com brilho, sobrancelha expressiva,
# nariz mínimo, boca articulada. As partes são desenhadas no canvas da
# cabeça (tamanho final), nas coordenadas de LAYOUT_V3["rosto"].
# ---------------------------------------------------------------------------
# Olho por estilo: (rx, ry, raio da íris, cor da íris, cílios?, rugas?)
# Diretrizes gerais 2D (§2): anime ADULTO — olhos com tamanho e
# proporção de adulto, NÃO exageradamente grandes: olhos amendoados
# (ry bem menor que no v3), íris proporcional, traço fino.
OLHOS_ESTILO_V3: dict[str, dict] = {
    # Luna: olhos amendoados (adulto), cílios longos, íris castanha.
    "luna": {"rx": 16, "ry": 17, "iris": 8, "cor_iris": (74, 47, 26, 255),
             "cilios": True, "rugas": False, "linha": 4},
    # Rafael: olhos estreitos e duros, pálpebra grossa, íris quase preta.
    "rafael": {"rx": 17, "ry": 13, "iris": 8, "cor_iris": (28, 20, 16, 255),
               "cilios": False, "rugas": False, "linha": 5},
    # Dona Célia: olhos menores e redondos, pés-de-galinha, íris avelã.
    "dona_celia": {"rx": 14, "ry": 15, "iris": 7, "cor_iris": (96, 70, 46, 255),
                   "cilios": False, "rugas": True, "linha": 3},
}

# Boca por estilo: escala do desenho (Luna tem boca mais cheia).
BOCA_ESCALA_V3 = {"luna": 1.15, "rafael": 0.95, "dona_celia": 0.9}


def _olhos3(estilo: str, variante: str, tam: tuple[int, int],
            olhar_dx: float = 0.0, olho_escala: float = 1.0) -> Image.Image:
    """Olhos v3 no canvas da cabeça. Centros em LAYOUT_V3[estilo]
    ["rosto"]["olho_e"/"olho_d"]. Variantes: aberto, fechado, arco,
    caido, arregalado, bravo. olhar_dx (-1..1) desloca a íris: o
    personagem olha para o lado sem mexer a cabeça (microexpressão).

    Desenho v4: íris com anel escuro, metade inferior mais clara,
    pupila, brilho principal grande + reflexo secundário, sombra cel
    forte no topo da íris (pálpebra), linha superior GROSSA com flick
    no canto externo e cílios separados, linha inferior fina e dobra
    da pálpebra — o olho tem que ler como anime à primeira vista, não
    como oval com bolinha."""
    p = OLHOS_ESTILO_V3[estilo]
    rosto = LAYOUT_V3[estilo]["rosto"]
    img = Image.new("RGBA", tam, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    esc = 1.08 if variante == "arregalado" else 1.0
    rx, ry = p["rx"] * esc * olho_escala, p["ry"] * esc * olho_escala
    ri_base = p["iris"] * olho_escala
    for cx, cy in (rosto["olho_e"], rosto["olho_d"]):
        lado = 1 if cx > tam[0] // 2 else -1
        if variante == "fechado":
            d.arc([cx - p["rx"], cy - 6, cx + p["rx"], cy + 22], 10, 170,
                  fill=TRAÇO, width=p["linha"] + 1)
            if p["cilios"]:
                for dx in (-14, 0, 14):
                    d.line([(cx + dx, cy + 14), (cx + dx * 1.3, cy + 26)],
                           fill=TRAÇO, width=3)
            continue
        if variante == "arco":  # feliz: ^ ^
            d.arc([cx - p["rx"], cy - 22, cx + p["rx"], cy + 22], 180, 360,
                  fill=TRAÇO, width=p["linha"] + 1)
            if p["cilios"]:
                for dx in (-16, 0, 16):
                    d.line([(cx + dx, cy - 8), (cx + dx * 1.2, cy - 20)],
                           fill=TRAÇO, width=3)
            # brilho de olho feliz: pontinho branco sob o arco
            d.ellipse([cx - 4, cy - 2, cx + 4, cy + 6], fill=BRANCO)
            continue
        # branco do olho (amêndoa anime: mais alto que largo)
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=BRANCO,
                  outline=TRAÇO, width=p["linha"])
        # íris + pupila + brilhos (menor quando arregalado = susto)
        # ix: centro da íris (desloca com o olhar; o branco fica parado)
        ix = cx + olhar_dx * rx * 0.4
        ri = ri_base * (0.85 if variante == "arregalado" else 1.0)
        # íris: anel externo escuro + corpo + metade inferior clara
        d.ellipse([ix - ri, cy - ri * 1.1, ix + ri, cy + ri * 1.1],
                  fill=p["cor_iris"])
        d.ellipse([ix - ri, cy - ri * 1.1, ix + ri, cy + ri * 1.1],
                  outline=_escurecer(p["cor_iris"], 0.45), width=2)
        d.pieslice([ix - ri + 1, cy - ri * 1.1 + 1, ix + ri - 1, cy + ri * 1.1 - 1],
                   0, 180, fill=_clarear(p["cor_iris"], 1.35))
        # sombra cel no topo da íris (a pálpebra cobre a luz)
        d.pieslice([ix - ri, cy - ri * 1.1, ix + ri, cy + ri * 1.1], 180, 360,
                   fill=_escurecer(p["cor_iris"], 0.5))
        # pupila + brilho principal grande + reflexo secundário
        d.ellipse([ix - ri * 0.55, cy - ri * 0.6, ix + ri * 0.55, cy + ri * 0.6],
                  fill=(15, 10, 8, 255))
        d.ellipse([ix - ri * 0.55, cy - ri * 0.9, ix - ri * 0.1, cy - ri * 0.4],
                  fill=BRANCO)
        d.ellipse([ix + ri * 0.3, cy + ri * 0.3, ix + ri * 0.58, cy + ri * 0.58],
                  fill=BRANCO)
        # dobra da pálpebra superior (o olho tem profundidade)
        d.arc([cx - rx * 0.85, cy - ry - 6, cx + rx * 0.85, cy - ry + 16],
              200, 340, fill=_escurecer(p["cor_iris"], 0.6), width=3)
        # linha inferior fina (pálpebra de baixo)
        d.arc([cx - rx * 0.8, cy - ry * 0.4, cx + rx * 0.8, cy + ry + 4],
              15, 165, fill=(90, 60, 45, 255), width=2)
        if variante == "caido":  # pálpebra cobre metade de cima
            pele = _hx("#F2C9A0") if estilo == "luna" else (
                _hx("#E8B88A") if estilo == "rafael" else _hx("#EFC39A"))
            d.pieslice([cx - rx, cy - ry, cx + rx, cy + ry], 180, 360, fill=pele)
            d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 180, 360,
                  fill=TRAÇO, width=p["linha"])
            d.line([(cx - rx, cy), (cx + rx, cy)], fill=TRAÇO, width=3)
            # sombra da pálpebra sobre o olho (borda dura)
            d.arc([cx - rx, cy - ry + 4, cx + rx, cy + ry + 4], 180, 360,
                  fill=_escurecer(pele, 0.75), width=3)
        elif variante == "bravo":  # pálpebra inclinada cobre o topo
            pele = _hx("#F2C9A0") if estilo == "luna" else (
                _hx("#E8B88A") if estilo == "rafael" else _hx("#EFC39A"))
            d.polygon([(cx - rx - 3, cy - ry), (cx + rx + 3, cy - ry - 5),
                       (cx + rx + 3, cy - ry + 12), (cx - rx - 3, cy - ry + 20)],
                      fill=pele)
            d.line([(cx - rx, cy - ry + 18), (cx + rx, cy - ry + 8)],
                   fill=TRAÇO, width=p["linha"])
        # cílio superior GROSSO (o traço do olhar anime) + flick externo
        d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 200, 340,
              fill=TRAÇO, width=p["linha"] + 1)
        d.line([(cx + lado * rx, cy - ry * 0.55),
                (cx + lado * (rx + 11), cy - ry * 0.9)], fill=TRAÇO,
               width=p["linha"])
        d.line([(cx + lado * rx * 0.85, cy - ry * 0.75),
                (cx + lado * (rx + 6), cy - ry * 1.05)], fill=TRAÇO,
               width=max(2, p["linha"] - 2))
        if p["cilios"] and variante not in ("caido", "bravo"):
            for dx in (-rx + 5, -rx + 14):
                d.line([(cx + dx * lado, cy - ry + 6),
                        (cx + dx * 1.25 * lado, cy - ry - 8)], fill=TRAÇO, width=3)
        if p["rugas"]:
            d.arc([cx - rx - 10, cy - 14, cx - rx + 10, cy + 14], 300, 60,
                  fill=TRAÇO, width=2)
            d.arc([cx + rx - 10, cy - 14, cx + rx + 10, cy + 14], 120, 240,
                  fill=TRAÇO, width=2)
    return img


def _sobr3(estilo: str, variante: str, tam: tuple[int, int],
         tilt: float = 0.0) -> Image.Image:
    """Sobrancelhas v3 no canvas da cabeça. Luna: fina e arqueada.
    Rafael: grossa e reta, quase junta. Célia: fina, curta e grisalha.
    Variantes: normal, levantada, franzida.

    Desenho v4: a sobrancelha é uma FORMA afunilada preenchida (larga
    na base interna, ponta fina no lado externo), com curva própria —
    não um traço fino. A forma segue o arco da testa e tem ponta
    afiada, como no anime. No neutro o arco é SUAVE (a ponta interna
    NUNCA desce para o nariz — isso é cara de bravo)."""
    rosto = LAYOUT_V3[estilo]["rosto"]
    img = Image.new("RGBA", tam, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if estilo == "luna":
        larg, comp, cor = 4, 26, TRAÇO
    elif estilo == "rafael":
        larg, comp, cor = 7, 28, (35, 25, 20, 255)
    else:
        larg, comp, cor = 3, 22, (110, 110, 110, 255)
    for cx, cy in (rosto["sobr_e"], rosto["sobr_d"]):
        cy = cy + tilt  # microexpressão: sobe (-) ou desce (+) a sobrancelha
        lado = 1 if cx > tam[0] // 2 else -1
        # espinha da sobrancelha: do lado interno (perto do nariz) ao
        # externo; a curva depende da variante
        if variante == "franzida":
            # V para dentro: ponta interna desce
            pts = [(cx - comp * lado, cy - 8), (cx, cy - 2),
                   (cx + comp * lado, cy + 8)]
        elif variante == "levantada":
            pts = [(cx - comp * lado, cy + 2), (cx, cy - 10),
                   (cx + comp * lado, cy - 8)]
        else:
            if estilo == "luna":
                # arco suave: interna alta, meio mais alto, externa média
                pts = [(cx - comp * lado, cy - 6), (cx, cy - 9),
                       (cx + comp * lado, cy - 5)]
            elif estilo == "rafael":
                # quase reta, levemente dura (ele é o antagonista)
                pts = [(cx - comp * lado, cy + 1), (cx, cy - 1),
                       (cx + comp * lado, cy)]
            else:
                # arco suave e curto (senhora gentil)
                pts = [(cx - comp * lado, cy - 2), (cx, cy - 4),
                       (cx + comp * lado, cy - 2)]
        # forma afunilada: largura cheia na base interna -> ponta fina
        n = 8
        sup, inf = [], []
        for i in range(n + 1):
            t = i / n
            # interpola a espinha por 2 segmentos
            if t < 0.5:
                k = t / 0.5
                x = pts[0][0] + (pts[1][0] - pts[0][0]) * k
                y = pts[0][1] + (pts[1][1] - pts[0][1]) * k
            else:
                k = (t - 0.5) / 0.5
                x = pts[1][0] + (pts[2][0] - pts[1][0]) * k
                y = pts[1][1] + (pts[2][1] - pts[1][1]) * k
            # largura: cheia no início, afina até a ponta
            w = larg * (1.0 - 0.85 * t)
            sup.append((x, y - w))
            inf.append((x, y + w * 0.7))
        d.polygon(sup + list(reversed(inf)), fill=cor)
    return img


def _boca3(estilo: str, variante: str, tam: tuple[int, int],
         escala: float = 1.0) -> Image.Image:
    """Boca v3 no canvas da cabeça, no centro de LAYOUT_V3[estilo]
    ["rosto"]["boca"]. Variantes: neutra, sorriso, sorriso_aberto,
    o_peq, o_grande, reta, choro, dentes + formas de fonema (§8):
    a_grande, dentes_abertos, dentes_inf, bico, sorriso_estreito,
    sussurro, suspiro, hesitacao. `escala` multiplica o tamanho
    (microexpressão: a mesma emoção com a boca maior ou menor).

    Desenho v4: a boca tem LÁBIOS — linha do lábio superior (faixa
    rosada por trás do traço), sombra do lábio inferior e cantos
    marcados; a boca aberta tem interior escuro + língua + sombra
    interna no topo (profundidade), não só uma elipse chapada."""
    s = BOCA_ESCALA_V3[estilo] * escala
    cx, cy = LAYOUT_V3[estilo]["rosto"]["boca"]
    img = Image.new("RGBA", tam, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # boca de adulto: ~40% da largura do rosto (no v3 era ~67% — boca
    # de boneca). larg 27 * escala (Luna 1.15) ≈ 31 px de meia-largura.
    larg = int(27 * s)
    # cor do lábio por personagem (Luna mais rosada; Rafael e Célia,
    # discretos — lábio de homem/idosa não é batom)
    cor_labio = {"luna": (205, 105, 98, 255), "rafael": (175, 95, 82, 255),
                 "dona_celia": (198, 112, 102, 255)}[estilo]
    cor_labio_claro = _clarear(cor_labio, 1.25)
    escuro_boca = (110, 22, 22, 255)
    lingua = (230, 110, 110, 255)

    def _labios_fechados(bbox, sombra_baixo=True):
        """Lábios de boca fechada: faixa rosada por trás do traço da
        boca + sombra clara do lábio inferior."""
        d.arc(bbox, 0, 180, fill=cor_labio, width=6)
        if sombra_baixo:
            d.arc([bbox[0] + 8, bbox[1] + 6, bbox[2] - 8, bbox[3] + 16],
                  0, 180, fill=cor_labio_claro, width=3)

    def _contorno_labio_aberto(rx, ry, dy=0):
        """Contorno de lábio ao redor de uma boca aberta: elipse rosada
        um pouco maior por trás da abertura."""
        d.ellipse([cx - rx - 3, cy - ry - 3 + dy, cx + rx + 3, cy + ry + 3 + dy],
                  fill=cor_labio, outline=TRAÇO, width=3)

    def _interior(rx, ry, dy=0):
        """Interior da boca aberta: fundo escuro + sombra no topo +
        língua embaixo."""
        d.ellipse([cx - rx, cy - ry + dy, cx + rx, cy + ry + dy],
                  fill=escuro_boca, outline=TRAÇO, width=4)
        d.pieslice([cx - rx, cy - ry + dy, cx + rx, cy + ry + dy], 180, 360,
                   fill=_escurecer(escuro_boca, 0.6))
        d.ellipse([cx - rx * 0.65, cy + ry * 0.1 + dy, cx + rx * 0.65,
                   cy + ry * 0.9 + dy], fill=lingua)

    if variante == "sorriso":
        _labios_fechados([cx - larg, cy - 16, cx + larg, cy + 22])
        d.arc([cx - larg, cy - 16, cx + larg, cy + 22], 0, 180, fill=TRAÇO, width=5)
        d.line([(cx - larg, cy + 3), (cx + larg, cy + 3)], fill=TRAÇO, width=3)
        # cantos da boca marcados
        for sx in (-1, 1):
            d.ellipse([cx + sx * larg - 4, cy - 1, cx + sx * larg + 4, cy + 7],
                      fill=TRAÇO)
    elif variante == "sorriso_aberto":  # sorriso com dentes e língua
        _contorno_labio_aberto(larg, 19)
        d.pieslice([cx - larg, cy - 16, cx + larg, cy + 22], 0, 180,
                   fill=escuro_boca, outline=TRAÇO, width=4)
        d.pieslice([cx - larg + 3, cy - 14, cx + larg - 3, cy + 2], 0, 180,
                   fill=BRANCO, outline=TRAÇO, width=3)
        d.ellipse([cx - larg // 2, cy + 5, cx + larg // 2, cy + 19],
                  fill=lingua)
        d.pieslice([cx - larg, cy - 16, cx + larg, cy + 22], 180, 360,
                   fill=_escurecer(escuro_boca, 0.6))
    elif variante == "o_peq":
        _contorno_labio_aberto(9 * s, 11 * s)
        _interior(9 * s, 11 * s)
    elif variante == "o_grande":
        _contorno_labio_aberto(14 * s, 15 * s)
        _interior(14 * s, 15 * s)
    elif variante == "reta":
        d.line([(cx - larg + 5, cy), (cx + larg - 5, cy)], fill=cor_labio, width=10)
        d.line([(cx - larg + 5, cy), (cx + larg - 5, cy)], fill=TRAÇO, width=5)
        d.arc([cx - larg + 10, cy + 2, cx + larg - 10, cy + 14], 0, 180,
              fill=cor_labio_claro, width=3)
    elif variante == "choro":
        _labios_fechados([cx - larg, cy - 4, cx + larg, cy + 32], sombra_baixo=False)
        d.arc([cx - larg, cy - 4, cx + larg, cy + 32], 180, 360, fill=TRAÇO, width=5)
        d.arc([cx - larg + 10, cy + 2, cx + larg - 10, cy + 20], 0, 180,
              fill=cor_labio_claro, width=3)
    elif variante == "a_grande":  # vogal "a": boca bem aberta
        _contorno_labio_aberto(18 * s, 16 * s)
        _interior(18 * s, 16 * s)
    elif variante == "dentes_abertos":  # s/t/d/n/l: dentes com abertura
        ld = int(larg * 0.7)  # boca de dentes é mais estreita que o sorriso
        d.rounded_rectangle([cx - ld - 4, cy - 15, cx + ld + 4, cy + 15], radius=8,
                            fill=cor_labio, outline=TRAÇO, width=3)
        d.rounded_rectangle([cx - ld, cy - 12, cx + ld, cy + 12], radius=6,
                            fill=BRANCO, outline=TRAÇO, width=4)
        d.line([(cx - ld, cy), (cx + ld, cy)], fill=TRAÇO, width=3)
        for x in (cx - ld // 2, cx, cx + ld // 2):
            d.line([(x, cy - 12), (x, cy - 2)], fill=TRAÇO, width=2)
            d.line([(x, cy + 2), (x, cy + 12)], fill=TRAÇO, width=2)
    elif variante == "dentes_inf":  # f/v: lábio inferior + dentes de cima
        ld = int(larg * 0.7)
        d.rounded_rectangle([cx - ld, cy - 12, cx + ld, cy + 2], radius=5,
                            fill=BRANCO, outline=TRAÇO, width=4)
        d.arc([cx - ld + 4, cy - 2, cx + ld - 4, cy + 16], 0, 180,
              fill=cor_labio, width=5)
        d.arc([cx - ld + 4, cy - 2, cx + ld - 4, cy + 16], 0, 180,
              fill=TRAÇO, width=3)
    elif variante == "bico":  # u: lábios franzidos
        d.ellipse([cx - 10 * s, cy - 10 * s, cx + 10 * s, cy + 10 * s],
                  fill=cor_labio, outline=TRAÇO, width=4)
        d.ellipse([cx - 7 * s, cy - 7 * s, cx + 7 * s, cy + 7 * s],
                  fill=(150, 60, 60, 255), outline=TRAÇO, width=3)
        d.ellipse([cx - 5 * s, cy - 6 * s, cx + 1 * s, cy - 1 * s],
                  fill=cor_labio_claro)
    elif variante == "sorriso_estreito":  # i: sorriso fino lateral
        _labios_fechados([cx - larg * 0.7, cy - 10, cx + larg * 0.7, cy + 14])
        d.arc([cx - larg * 0.7, cy - 10, cx + larg * 0.7, cy + 14], 0, 180,
              fill=TRAÇO, width=4)
    elif variante == "sussurro":  # sussurro: abertura pequena
        _contorno_labio_aberto(8 * s, 6 * s)
        _interior(8 * s, 6 * s)
    elif variante == "suspiro":  # suspiro: boca aberta + ar saindo
        _contorno_labio_aberto(14 * s, 15 * s)
        _interior(14 * s, 15 * s)
        d.line([(cx + 20 * s, cy - 6), (cx + 34 * s, cy - 10)], fill=TRAÇO, width=3)
        d.line([(cx + 20 * s, cy + 2), (cx + 34 * s, cy + 4)], fill=TRAÇO, width=3)
    elif variante == "hesitacao":  # hesitação: meio-aberta, trêmula
        _labios_fechados([cx - larg // 2, cy - 8, cx + larg // 2, cy + 12])
        d.arc([cx - larg // 2, cy - 8, cx + larg // 2, cy + 12], 0, 180,
              fill=TRAÇO, width=4)
        d.line([(cx - larg // 2, cy + 2), (cx + larg // 2, cy + 2)],
               fill=TRAÇO, width=3)
    elif variante == "dentes":  # careta de raiva: dentes cerrados
        ld = int(larg * 0.7)
        d.rounded_rectangle([cx - ld - 4, cy - 15, cx + ld + 4, cy + 15], radius=8,
                            fill=cor_labio, outline=TRAÇO, width=3)
        d.rounded_rectangle([cx - ld, cy - 12, cx + ld, cy + 12], radius=6,
                            fill=BRANCO, outline=TRAÇO, width=4)
        for x in (cx - ld // 2, cx, cx + ld // 2):
            d.line([(x, cy - 12), (x, cy + 12)], fill=TRAÇO, width=3)
    else:  # neutra: sorrisinho pequeno
        _labios_fechados([cx - larg + 9, cy - 12, cx + larg - 9, cy + 20])
        d.arc([cx - larg + 9, cy - 12, cx + larg - 9, cy + 20], 0, 180,
              fill=TRAÇO, width=4)
    return img


def _nariz3(d: ImageDraw.ImageDraw, estilo: str) -> None:
    """Nariz desenhado direto na cabeça — diferente por personagem.
    Desenho v4: além do traço, sombra cel sob a ponta do nariz +
    narinas marcadas (dois pontinhos escuros) — o nariz deixa de ser
    um risquinho solto e ganha volume."""
    cx, cy = LAYOUT_V3[estilo]["rosto"]["nariz"]
    if estilo == "luna":  # narizinho em curva
        d.arc([cx - 5, cy - 4, cx + 6, cy + 8], 300, 60, fill=TRAÇO, width=3)
        d.polygon([(cx - 4, cy + 6), (cx + 5, cy + 6), (cx + 2, cy + 11),
                   (cx - 2, cy + 11)], fill=(190, 130, 95, 255))
        d.ellipse([cx - 4, cy + 7, cx - 1, cy + 10], fill=(120, 70, 50, 255))
        d.ellipse([cx + 1, cy + 7, cx + 4, cy + 10], fill=(120, 70, 50, 255))
    elif estilo == "rafael":  # nariz grande e reto
        d.line([(cx + 3, cy - 10), (cx + 1, cy + 7)], fill=TRAÇO, width=4)
        d.arc([cx - 7, cy + 1, cx + 9, cy + 12], 0, 180, fill=TRAÇO, width=4)
        d.polygon([(cx - 6, cy + 8), (cx + 8, cy + 8), (cx + 4, cy + 14),
                   (cx - 3, cy + 14)], fill=(180, 120, 85, 255))
        d.ellipse([cx - 5, cy + 9, cx - 1, cy + 13], fill=(110, 60, 40, 255))
        d.ellipse([cx + 2, cy + 9, cx + 6, cy + 13], fill=(110, 60, 40, 255))
    else:  # dona_celia: nariz redondo
        d.ellipse([cx - 6, cy - 3, cx + 6, cy + 7], outline=TRAÇO, width=3)
        d.ellipse([cx - 6, cy + 2, cx + 6, cy + 7], fill=(185, 125, 90, 255))
        d.ellipse([cx - 4, cy + 4, cx - 1, cy + 7], fill=(120, 70, 50, 255))
        d.ellipse([cx + 1, cy + 4, cx + 4, cy + 7], fill=(120, 70, 50, 255))


# Expressão v3 -> (olhos, boca, sobrancelha). Os nomes são os mesmos do
# v1/v2, mas o desenho de cada traço é o do estilo do personagem.
EXPRESSOES_V3: dict[str, tuple[str, str, str]] = {
    "neutro": ("aberto", "neutra", "normal"),
    "feliz": ("arco", "sorriso_aberto", "levantada"),
    "alegria": ("arco", "sorriso_aberto", "levantada"),
    "surpreso": ("arregalado", "o_peq", "levantada"),
    "surpresa": ("arregalado", "o_peq", "levantada"),
    "choque": ("arregalado", "o_grande", "levantada"),
    "triste": ("caido", "choro", "levantada"),
    "choro": ("fechado", "choro", "levantada"),
    "bravo": ("bravo", "dentes", "franzida"),
    "raiva": ("bravo", "dentes", "franzida"),
    "medo": ("arregalado", "o_grande", "levantada"),
    "triunfo": ("arco", "sorriso_aberto", "levantada"),
    "calmo": ("arco", "neutra", "normal"),
    "duvida": ("aberto", "neutra", "levantada"),
    "vergonha": ("caido", "neutra", "levantada"),
    "dor": ("caido", "choro", "franzida"),
}

# Boca por estado de fala v3 (envelope RMS): 0 fechada, 1 meio, 2 aberta.
BOCA_FALA_V3 = ("neutra", "o_peq", "o_grande")

# ---------------------------------------------------------------------------
# Layout v3 — esqueleto anime por personagem (números no canvas do corpo).
# Tamanhos de canvas MANTIDOS do v2 (luna 1200x940, rafael 1200x1060,
# celia 1200x990): o piloto (render_correcao.py) usa constantes fixas
# dessas dimensões (552/865/940/975). O que muda é a proporção DENTRO do
# canvas: cabeça ~1/6,6 da altura, pernas longas, tronco com cintura.
# ---------------------------------------------------------------------------
LAYOUT_V3: dict[str, dict] = {
    "luna": {
        "larg": 1200, "alt": 940,
        "cabeca_tam": (280, 260), "cabeca_xy": (460, 0),
        "rosto": {"cx": 140, "cy": 90, "rx": 58, "ry": 58,
                  "olho_e": (103, 92), "olho_d": (177, 92),
                  "sobr_e": (105, 66), "sobr_d": (175, 66),
                  "nariz": (140, 110), "boca": (140, 134),
                  "orelha_e": (80, 92), "orelha_d": (200, 92)},
        "torso_xy": (472, 175), "torso_tam": (255, 355),
        "ombro_f": (720, 195), "ombro_t": (480, 195),
        "quadril_f": (648, 530), "quadril_t": (552, 530),
        "braco_sup": 185, "braco_ant": 165,
        "perna_coxa": 195, "perna_canela": 170,
        "antebraco": "manga", "perna_cor": "calca", "sapato": "sapatilha",
    },
    "rafael": {
        "larg": 1200, "alt": 1060,
        "cabeca_tam": (300, 280), "cabeca_xy": (450, 0),
        "rosto": {"cx": 150, "cy": 96, "rx": 64, "ry": 64,
                  "olho_e": (113, 98), "olho_d": (187, 98),
                  "sobr_e": (113, 70), "sobr_d": (187, 70),
                  "nariz": (150, 118), "boca": (150, 140),
                  "orelha_e": (84, 98), "orelha_d": (216, 98)},
        "torso_xy": (455, 190), "torso_tam": (290, 410),
        "ombro_f": (738, 210), "ombro_t": (462, 210),
        "quadril_f": (655, 600), "quadril_t": (545, 600),
        "braco_sup": 205, "braco_ant": 185,
        "perna_coxa": 225, "perna_canela": 190,
        "antebraco": "manga", "perna_cor": "calca", "sapato": "bico",
        "relogio": True,
    },
    "dona_celia": {
        "larg": 1200, "alt": 990,
        "cabeca_tam": (290, 270), "cabeca_xy": (455, 0),
        "rosto": {"cx": 145, "cy": 93, "rx": 60, "ry": 61,
                  "olho_e": (108, 95), "olho_d": (182, 95),
                  "sobr_e": (108, 68), "sobr_d": (182, 68),
                  "nariz": (145, 114), "boca": (145, 136),
                  "orelha_e": (83, 95), "orelha_d": (207, 95)},
        "torso_xy": (462, 180), "torso_tam": (275, 380),
        "ombro_f": (730, 200), "ombro_t": (470, 200),
        "quadril_f": (650, 560), "quadril_t": (550, 560),
        "braco_sup": 190, "braco_ant": 170,
        "perna_coxa": 205, "perna_canela": 180,
        "antebraco": "pele", "perna_cor": "pele", "sapato": "salto",
        "pulseira": True, "saia": True,
    },
}

# ---------------------------------------------------------------------------
# Cabeça v3 — rosto, cabelo, nariz, blush e pescoço por personagem.
# O cabelo de TRÁS é uma camada separada (vai antes do torso); a cabeça
# da frente traz rosto + franja + mechas laterais + pescoço.
# ---------------------------------------------------------------------------
def _rosto_poligono(rosto: dict, estilo: str) -> list:
    """Contorno do rosto anime: largo nas maçãs, queixo pontudo (Luna),
    mandíbula quadrada (Rafael) ou intermediário (Célia)."""
    cx, cy, rx, ry = rosto["cx"], rosto["cy"], rosto["rx"], rosto["ry"]
    queixo = {"luna": 0.42, "rafael": 0.62, "dona_celia": 0.5}[estilo]
    pts = []
    # metade de cima (elipse, 180°..360°)
    for i in range(13):
        t = math.pi + math.pi * i / 12.0
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    # lado direito descendo até o queixo
    pts += [(cx + rx * 0.94, cy + ry * 0.42),
            (cx + rx * 0.78, cy + ry * 0.68),
            (cx + rx * queixo, cy + ry * 0.92),
            (cx, cy + ry),
            (cx - rx * queixo, cy + ry * 0.92),
            (cx - rx * 0.78, cy + ry * 0.68),
            (cx - rx * 0.94, cy + ry * 0.42)]
    return pts


def _cabeca_base_v3(estilo: str, pele, cabelo, variante_roupa: str = "",
                    vista: str = "frente") -> Image.Image:
    """Cabeça v3 no canvas de LAYOUT_V3[estilo]['cabeca_tam']."""
    tam = LAYOUT_V3[estilo]["cabeca_tam"]
    img = Image.new("RGBA", tam, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if vista == "costas":
        return _cabeca_costas_v3(estilo, cabelo, tam, d)
    if vista == "lado":
        return _cabeca_lado_v3(estilo, pele, cabelo, tam, d)
    rosto = LAYOUT_V3[estilo]["rosto"]
    # --- orelhas (atrás do rosto, na frente do cabelo de trás) ---
    for (ex, ey) in (rosto["orelha_e"], rosto["orelha_d"]):
        d.ellipse([ex - 8, ey - 12, ex + 8, ey + 12], fill=pele,
                  outline=TRAÇO, width=3)
        # interior da orelha: arco + sombra cel (volume, não oval chapada)
        d.arc([ex - 4, ey - 6, ex + 4, ey + 6], 300, 120, fill=TRAÇO, width=2)
        d.pieslice([ex - 6, ey - 8, ex + 6, ey + 8], 300, 120,
                   fill=_escurecer(pele, 0.72))
    # --- rosto ---
    d.polygon(_rosto_poligono(rosto, estilo), fill=pele, outline=TRAÇO, width=3)
    # sombra cel FORTE no lado direito do rosto (a luz vem da esquerda):
    # faixa estreita junto à borda direita, mais larga só na mandíbula
    # (no v4.1 era uma banda larga cobrindo metade da bochecha)
    _cel(d, [(rosto["cx"] + rosto["rx"] * 0.70, rosto["cy"] - rosto["ry"] * 0.5),
             (rosto["cx"] + rosto["rx"] * 0.97, rosto["cy"] - rosto["ry"] * 0.05),
             (rosto["cx"] + rosto["rx"] * 0.93, rosto["cy"] + rosto["ry"] * 0.45),
             (rosto["cx"] + rosto["rx"] * 0.75, rosto["cy"] + rosto["ry"] * 0.7),
             (rosto["cx"] + rosto["rx"] * 0.48, rosto["cy"] + rosto["ry"] * 0.9),
             (rosto["cx"] + rosto["rx"] * 0.38, rosto["cy"] + rosto["ry"] * 0.72),
             (rosto["cx"] + rosto["rx"] * 0.50, rosto["cy"] + rosto["ry"] * 0.4),
             (rosto["cx"] + rosto["rx"] * 0.55, rosto["cy"] - rosto["ry"] * 0.05)],
         pele, f=0.82)
    # luz cel na bochecha esquerda (lado da luz)
    _cel_luz(d, [(rosto["cx"] - rosto["rx"] * 0.98, rosto["cy"] - rosto["ry"] * 0.2),
                 (rosto["cx"] - rosto["rx"] * 0.55, rosto["cy"] - rosto["ry"] * 0.35),
                 (rosto["cx"] - rosto["rx"] * 0.62, rosto["cy"] + rosto["ry"] * 0.35),
                 (rosto["cx"] - rosto["rx"] * 0.9, rosto["cy"] + rosto["ry"] * 0.4)],
             pele, f=1.07)
    # variação sutil de tonalidade da pele (§7 das diretrizes): meio-tom
    # quente na bochecha inferior esquerda — a pele não é uma cor só
    _cel(d, [(rosto["cx"] - rosto["rx"] * 0.92, rosto["cy"] + rosto["ry"] * 0.28),
             (rosto["cx"] - rosto["rx"] * 0.42, rosto["cy"] + rosto["ry"] * 0.18),
             (rosto["cx"] - rosto["rx"] * 0.38, rosto["cy"] + rosto["ry"] * 0.55),
             (rosto["cx"] - rosto["rx"] * 0.78, rosto["cy"] + rosto["ry"] * 0.62)],
         pele, f=0.88)
    # sombra cel sob o queixo / mandíbula (forte, não sutil)
    if estilo == "rafael":
        _sombra(img, [(rosto["cx"] - 52, rosto["cy"] + 30),
                      (rosto["cx"] + 52, rosto["cy"] + 30),
                      (rosto["cx"] + 40, rosto["cy"] + rosto["ry"]),
                      (rosto["cx"] - 40, rosto["cy"] + rosto["ry"])], alfa=70)
    else:
        _sombra(img, [(rosto["cx"] - 30, rosto["cy"] + rosto["ry"] - 14),
                      (rosto["cx"] + 30, rosto["cy"] + rosto["ry"] - 14),
                      (rosto["cx"] + 18, rosto["cy"] + rosto["ry"]),
                      (rosto["cx"] - 18, rosto["cy"] + rosto["ry"])], alfa=60)
    # contorno do rosto por cima (a sombra cobre parte dele)
    d.line(_rosto_poligono(rosto, estilo) + [_rosto_poligono(rosto, estilo)[0]],
           fill=TRAÇO, width=3, joint="curve")
    # --- franja + mechas laterais (por personagem) ---
    if estilo == "luna":
        _franja_luna_v3(d, cabelo, rosto, variante_roupa)
    elif estilo == "rafael":
        _franja_rafael_v3(d, cabelo, rosto)
    else:
        _franja_celia_v3(d, cabelo, rosto)
    # --- nariz, blush, marcas do rosto ---
    _nariz3(d, estilo)
    # blush SUTIL (§7: variação sutil de tonalidade — no v4.0 eram
    # dois círculos rosa fortes demais, cara de boneca)
    if estilo == "luna":
        d.ellipse([rosto["cx"] - 50, rosto["cy"] + 34, rosto["cx"] - 30, rosto["cy"] + 46],
                  fill=(255, 110, 110, 70))
        d.ellipse([rosto["cx"] + 30, rosto["cy"] + 34, rosto["cx"] + 50, rosto["cy"] + 46],
                  fill=(255, 110, 110, 70))
    elif estilo == "rafael":
        d.ellipse([rosto["cx"] - 52, rosto["cy"] + 36, rosto["cx"] - 36, rosto["cy"] + 46],
                  fill=(255, 120, 120, 50))
        d.ellipse([rosto["cx"] + 36, rosto["cy"] + 36, rosto["cx"] + 52, rosto["cy"] + 46],
                  fill=(255, 120, 120, 65))
    else:
        d.ellipse([rosto["cx"] - 50, rosto["cy"] + 32, rosto["cx"] - 30, rosto["cy"] + 44],
                  fill=(255, 120, 120, 80))
        d.ellipse([rosto["cx"] + 30, rosto["cy"] + 32, rosto["cx"] + 50, rosto["cy"] + 44],
                  fill=(255, 120, 120, 80))
        # linhas de expressão: testa e cantos da boca
        d.arc([rosto["cx"] - 26, rosto["cy"] - 52, rosto["cx"] + 26, rosto["cy"] - 34],
              180, 360, fill=_escurecer(pele, 0.8), width=2)
        d.arc([rosto["cx"] - 26, rosto["cy"] - 44, rosto["cx"] + 26, rosto["cy"] - 26],
              180, 360, fill=_escurecer(pele, 0.8), width=2)
        # brincos de pérola
        for (ex, ey) in (rosto["orelha_e"], rosto["orelha_d"]):
            d.ellipse([ex - 5, ey + 10, ex + 5, ey + 20],
                      fill=_hx("#F2E8D5"), outline=TRAÇO, width=2)
    # --- pescoço + sombra do queixo ---
    # O pescoço termina logo abaixo do topo do torso (a gola o envolve):
    # pescoço comprido demais vira "girafa" — defeito visto na v3.0.
    # Largura ±24 (era ±20): o pescoço de ±20 lia como palito fino
    # entre a cabeça e o torso — no render de corpo inteiro ele era o
    # elemento mais frágil da silhueta. ±24 ainda é esguio (anime), mas
    # sustenta a cabeça; a largura é a mesma nas 3 vistas.
    cx = rosto["cx"]
    pescoco_y0 = rosto["cy"] + rosto["ry"] - 18
    pescoco_fim = (LAYOUT_V3[estilo]["torso_xy"][1]
                   - LAYOUT_V3[estilo]["cabeca_xy"][1] + 12)
    d.rectangle([cx - 24, pescoco_y0, cx + 24, pescoco_fim], fill=pele)
    d.line([(cx - 24, pescoco_y0), (cx - 24, pescoco_fim)], fill=TRAÇO, width=3)
    d.line([(cx + 24, pescoco_y0), (cx + 24, pescoco_fim)], fill=TRAÇO, width=3)
    # sombra do queixo sobre o pescoço (suave — no v4.0 era uma faixa
    # escura que virava "colar") + sombra lateral direita do pescoço
    # + luz na esquerda — o pescoço tem volume, não é barra
    _sombra(img, [(cx - 24, pescoco_y0), (cx + 24, pescoco_y0),
                  (cx + 24, pescoco_y0 + 12), (cx - 24, pescoco_y0 + 12)], alfa=70)
    _cel(d, [(cx + 6, pescoco_y0 + 10), (cx + 24, pescoco_y0 + 10),
             (cx + 24, pescoco_fim), (cx + 8, pescoco_fim)], pele, f=0.78)
    _cel_luz(d, [(cx - 24, pescoco_y0 + 14), (cx - 8, pescoco_y0 + 14),
                 (cx - 8, pescoco_fim), (cx - 24, pescoco_fim)], pele, f=1.08)
    # contorno do pescoço por cima (a sombra cobre parte dele)
    d.line([(cx - 24, pescoco_y0), (cx - 24, pescoco_fim)], fill=TRAÇO, width=3)
    d.line([(cx + 24, pescoco_y0), (cx + 24, pescoco_fim)], fill=TRAÇO, width=3)
    return img


def _franja_ziguezague(d, cabelo, cx, cy, rx, ry, pontas_y=24, n_dentes=3):
    """Franja anime: arco no topo + borda inferior em zigue-zague (mechas
    LARGAS). As pontas ficam em cy-ry+pontas_y, sempre ACIMA dos olhos.
    (Na v3.2 as mechas eram longas e estreitas e viravam "presas" sobre
    os olhos e uma cortina no meio da testa — defeito visto no close.)

    Desenho v4: as mechas são polígonos SEPARADOS e sobrepostos (cada
    uma com contorno próprio), com faixa de brilho no topo e sombra
    entre as mechas — nada de massa chapada de uma cor só. Os dentes
    são CURTOS (pontas_y pequeno): dente comprido vira "presa" sobre
    os olhos e testa espetada."""
    claro = _clarear(cabelo, 1.28)
    escuro = _escurecer(cabelo, 0.62)
    # massa de fundo (topo da cabeça, sem contorno no topo: ela some
    # atrás do cabelo de trás) — arco com coroa ARREDONDADA
    pts = []
    for i in range(13):
        t = math.pi + math.pi * i / 12.0
        pts.append((cx + (rx + 6) * math.cos(t), cy - ry + 2 + 24 * math.sin(t)))
    borda = []
    for j in range(2 * n_dentes + 1):
        x = cx + rx - j * (2 * rx) / (2 * n_dentes)
        y = cy - ry + pontas_y if j % 2 == 1 else cy - ry + 2
        borda.append((x, y))
    d.polygon(pts + borda, fill=cabelo)
    # mechas sobrepostas: uma por dente, com ponta e contorno próprios
    larg_mecha = (2 * rx) / n_dentes
    for k in range(n_dentes):
        x0 = cx - rx + k * larg_mecha
        x1 = x0 + larg_mecha
        xm = (x0 + x1) / 2
        # ponta da mecha: desce só um pouco além da borda, afunilada
        ponta_y = cy - ry + pontas_y + (3 if k % 2 == 0 else 1)
        mecha = [(x0 + 2, cy - ry + 4), (x1 - 2, cy - ry + 4),
                 (xm + larg_mecha * 0.18, ponta_y),
                 (xm, ponta_y + 3),
                 (xm - larg_mecha * 0.18, ponta_y)]
        # contorno SÓ nas laterais e na ponta (o topo da mecha NÃO tem
        # contorno: no v4.1 ele desenhava uma linha horizontal escura
        # no meio da testa, virando "W" na testa)
        d.polygon(mecha, fill=cabelo)
        d.line([mecha[0], mecha[4], mecha[3]], fill=TRAÇO, width=3,
               joint="curve")
        d.line([mecha[1], mecha[2], mecha[3]], fill=TRAÇO, width=3,
               joint="curve")
        # sombra entre as mechas (linha escura na junção)
        d.line([(x0 + 3, cy - ry + 6), (xm - larg_mecha * 0.1, ponta_y - 4)],
               fill=escuro, width=2)
        # brilho no topo da mecha
        d.line([(x0 + larg_mecha * 0.3, cy - ry + 2),
                (x0 + larg_mecha * 0.55, cy - ry + 8)], fill=claro, width=4)


def _franja_luna_v3(d, cabelo, rosto, variante_roupa: str = "") -> None:
    """Franja anime com 4 mechas pontudas + mechas laterais longas que
    emolduram o rosto e caem até o peito. Na presidência, grampo dourado.

    Desenho v4: cada mecha lateral é DUAS mechas sobrepostas (a de trás
    mais escura e deslocada, a da frente com brilho e contorno) com
    ponta afunilada e fio solto — volume em camadas, não placa única."""
    cx, cy, rx, ry = rosto["cx"], rosto["cy"], rosto["rx"], rosto["ry"]
    claro = _clarear(cabelo, 1.25)
    escuro = _escurecer(cabelo, 0.7)
    # massa da franja (topo da cabeça, cobrindo a testa) — zigue-zague
    # com mechas largas; as pontas ficam acima dos olhos (v3.3)
    _franja_ziguezague(d, cabelo, cx, cy, rx, ry, pontas_y=18, n_dentes=3)
    d.line([(cx - rx + 8, cy - ry + 6), (cx - rx + 20, cy - ry - 4)],
           fill=claro, width=4)
    d.line([(cx, cy - ry - 8), (cx + 2, cy - ry + 14)], fill=claro, width=4)
    # mechas laterais longas (na frente das orelhas, até o peito):
    # camada de trás (escura) + camada da frente (com brilho)
    for s in (-1, 1):
        # camada de trás: deslocada para fora, mais escura
        d.polygon([(cx + s * (rx + 8), cy - 10), (cx + s * (rx - 10), cy - 10),
                   (cx + s * (rx - 24), cy + ry + 82), (cx + s * (rx - 4), cy + ry + 96),
                   (cx + s * (rx + 12), cy + ry + 62)], fill=escuro)
        # camada da frente: mecha principal com contorno e ponta
        d.polygon([(cx + s * (rx + 4), cy - 10), (cx + s * (rx - 14), cy - 10),
                   (cx + s * (rx - 20), cy + ry + 78), (cx + s * (rx + 2), cy + ry + 92),
                   (cx + s * (rx + 10), cy + ry + 60)],
                  fill=cabelo, outline=TRAÇO, width=3)
        # brilho ao longo da mecha + sombra na borda interna
        d.line([(cx + s * (rx - 4), cy + 10), (cx + s * (rx - 8), cy + ry + 70)],
               fill=claro, width=4)
        d.line([(cx + s * (rx - 2), cy + 40), (cx + s * (rx - 4), cy + ry + 40)],
               fill=escuro, width=3)
        # fio solto fino na ponta
        d.line([(cx + s * (rx + 2), cy + ry + 60), (cx + s * (rx + 6), cy + ry + 96)],
               fill=TRAÇO, width=2)
    if variante_roupa == "presidencia":
        d.ellipse([cx + rx - 14, cy - ry + 18, cx + rx + 2, cy - ry + 34],
                  fill=_hx("#D8A93B"), outline=TRAÇO, width=2)


def _franja_rafael_v3(d, cabelo, rosto) -> None:
    """Cabelo curto preto, penteado para o lado com gel, repartido —
    volume só no topo, nuca curta, risca lateral marcada.

    Desenho v4: massa lisa varrida para o lado com risca marcada e
    brilho SUTIL de gel (tom cinza-escuro, não cinza-claro — no v4.0
    o brilho claro em cabelo preto virou "coroa de espinhos"). Sem
    espetos: o topo é uma massa única com mechas varridas."""
    cx, cy, rx, ry = rosto["cx"], rosto["cy"], rosto["rx"], rosto["ry"]
    # brilho de gel em cabelo preto: cinza bem escuro, nunca claro
    claro = (88, 82, 76, 255)
    escuro = _escurecer(cabelo, 0.6)
    # franja em zigue-zague raso (cabelo curto penteado para o lado)
    _franja_ziguezague(d, cabelo, cx, cy, rx, ry, pontas_y=14, n_dentes=3)
    # mechas varridas no topo: 3 faixas curvas para a direita, com
    # brilho sutil no topo de cada uma
    for bx, by, comp in ((cx - rx + 10, cy - ry + 2, 46),
                         (cx - 8, cy - ry - 4, 52),
                         (cx + 18, cy - ry, 44)):
        d.line([(bx, by), (bx + comp, by - 6)], fill=claro, width=3)
        d.line([(bx + 4, by + 6), (bx + comp - 4, by)], fill=escuro, width=2)
    # risca lateral: faixa escura varrendo para a direita
    d.line([(cx - rx + 14, cy - ry - 2), (cx + rx - 10, cy - ry + 6)],
           fill=escuro, width=4)
    d.line([(cx - rx + 16, cy - ry + 4), (cx + rx - 8, cy - ry + 10)],
           fill=claro, width=2)
    # costeletas curtas com ponta
    d.polygon([(cx - rx - 2, cy - 6), (cx - rx + 10, cy - 6),
               (cx - rx + 8, cy + 34), (cx - rx - 2, cy + 30)], fill=cabelo,
              outline=TRAÇO, width=3)
    d.polygon([(cx + rx - 10, cy - 6), (cx + rx + 2, cy - 6),
               (cx + rx + 2, cy + 30), (cx + rx - 8, cy + 34)], fill=cabelo,
              outline=TRAÇO, width=3)
    # fios escuros DENTRO do cabelo (nunca abaixo da linha do cabelo)
    for x0, y0, x1, y1 in ((cx - 32, 34, cx - 22, 48), (cx - 6, 28, cx + 2, 46),
                           (cx + 20, 34, cx + 28, 48)):
        d.line([(x0, y0), (x1, y1)], fill=claro, width=2)


def _franja_celia_v3(d, cabelo, rosto) -> None:
    """Cabelo grisalho puxado para trás, coque alto com redemoinho,
    grampo de pérola e fios soltos nas têmporas.

    Desenho v4: o coque tem camadas de mechas enroladas (arcos
    sobrepostos com sombra entre elas) + faixa de brilho no topo +
    sombra de oclusão onde ele encontra a cabeça; o cabelo puxado tem
    risca central e fios radiando; as têmporas têm mechas afuniladas
    com contorno."""
    cx, cy, rx, ry = rosto["cx"], rosto["cy"], rosto["rx"], rosto["ry"]
    claro = _clarear(cabelo, 1.3)
    escuro = _escurecer(cabelo, 0.75)
    # coque no topo: bola REDONDA e menor (no v4.0 era uma elipse larga
    # achatada que lia como "prato" cinza sobre a cabeça)
    d.ellipse([cx - 22, cy - ry - 32, cx + 22, cy - ry + 12], fill=cabelo,
              outline=TRAÇO, width=3)
    # mechas enroladas do coque: arcos sobrepostos (camadas)
    d.arc([cx - 18, cy - ry - 26, cx + 18, cy - ry + 8], 200, 80,
          fill=escuro, width=4)
    d.arc([cx - 13, cy - ry - 20, cx + 13, cy - ry + 4], 200, 80,
          fill=escuro, width=4)
    d.arc([cx - 7, cy - ry - 13, cx + 7, cy - ry - 1], 200, 80, fill=escuro, width=3)
    d.arc([cx - 22, cy - ry, cx + 22, cy - ry + 14], 0, 180, fill=escuro, width=4)
    # brilho no topo do coque + sombra de oclusão na base dele
    d.arc([cx - 15, cy - ry - 28, cx + 15, cy - ry - 4], 200, 340,
          fill=claro, width=4)
    d.arc([cx - 20, cy - ry + 4, cx + 20, cy - ry + 14], 0, 180,
          fill=escuro, width=4)
    d.ellipse([cx - 6, cy - ry - 16, cx + 6, cy - ry - 4],
              fill=_hx("#F2E8D5"), outline=TRAÇO, width=2)
    # massa puxada (fina, rente à cabeça, MAIS ESTREITA que o rosto —
    # no v4.0 ela ultrapassava as laterais e virava "capacete") —
    # linha do cabelo em ARCO PROFUNDO (centro alto, têmporas baixas:
    # no v4.1 o arco era raso e lia como uma faixa reta na testa)
    pts = []
    for i in range(13):
        t = math.pi + math.pi * i / 12.0
        pts.append((cx + (rx - 2) * math.cos(t), cy - ry + 10 + 26 * math.sin(t)))
    pts += [(cx + rx - 2, cy - ry + 26), (cx + rx * 0.5, cy - ry + 14),
            (cx, cy - ry + 2), (cx - rx * 0.5, cy - ry + 14),
            (cx - rx + 2, cy - ry + 26)]
    d.polygon(pts, fill=cabelo, outline=TRAÇO, width=3)
    # risca central + fios radiando do topo
    d.line([(cx, cy - ry + 4), (cx, cy - ry - 14)], fill=escuro, width=3)
    d.line([(cx - rx + 10, cy - ry + 2), (cx - rx + 34, cy - ry - 6)],
           fill=claro, width=3)
    d.line([(cx + rx - 10, cy - ry + 2), (cx + rx - 34, cy - ry - 6)],
           fill=claro, width=3)
    d.line([(cx - rx * 0.5, cy - ry + 6), (cx - rx * 0.6, cy - ry - 10)],
           fill=escuro, width=2)
    d.line([(cx + rx * 0.5, cy - ry + 6), (cx + rx * 0.6, cy - ry - 10)],
           fill=escuro, width=2)
    # fios soltos nas têmporas (afiados, curtos, com contorno)
    d.polygon([(cx - rx + 4, cy - 6), (cx - rx - 2, cy - 6),
               (cx - rx - 4, cy + 22), (cx - rx + 1, cy + 22)], fill=cabelo,
              outline=TRAÇO, width=2)
    d.polygon([(cx + rx - 4, cy - 6), (cx + rx + 2, cy - 6),
               (cx + rx + 4, cy + 22), (cx + rx - 1, cy + 22)], fill=cabelo,
              outline=TRAÇO, width=2)


def _cabelo_tras_v3(estilo: str, cabelo, tam: tuple[int, int],
                    vista: str = "frente") -> Image.Image | None:
    """Massa de cabelo de TRÁS (camada atrás do torso). Luna: longa, até
    os ombros, borda ondulada com mechas pontudas. Rafael: curta, nuca.
    Célia: puxada + coque (o coque já está na cabeça da frente).

    Desenho v4: camada de trás mais escura e mais larga (volume) +
    camada da frente com borda inferior em mechas pontudas separadas
    (cada uma com contorno) + faixas de brilho e sombra entre mechas."""
    img = Image.new("RGBA", tam, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rosto = LAYOUT_V3[estilo]["rosto"]
    cx, cy, rx, ry = rosto["cx"], rosto["cy"], rosto["rx"], rosto["ry"]
    claro = _clarear(cabelo, 1.25)
    escuro = _escurecer(cabelo, 0.7)
    if vista == "costas":
        return None  # costas: a cabeça já é cabelo; o painel longo é separado
    if estilo == "luna":
        # camada de trás (escura, mais larga e mais comprida): o volume.
        # TRAPÉZIO (estreita em cima, larga embaixo) — era um retângulo
        # de cantos quadrados que lia como uma placa chapada atrás da
        # cabeça; o afunilamento em cima some atrás da franja e o
        # volume fica nas laterais e embaixo, como cabelo de verdade.
        d.polygon([(cx - rx - 8, cy - ry - 18), (cx + rx + 8, cy - ry - 18),
                   (cx + rx + 30, cy + ry + 100),
                   (cx - rx - 30, cy + ry + 100)], fill=escuro)
        # massa principal com borda inferior em mechas pontudas
        topo = []
        for i in range(13):
            t = math.pi + math.pi * i / 12.0
            topo.append((cx + (rx + 22) * math.cos(t), cy - ry - 18 + 12 * math.sin(t)))
        # borda inferior: 5 mechas pontudas
        pontas = []
        for k in range(5):
            fx = cx - rx - 6 + k * (2 * rx + 12) / 4
            pontas.append((fx, cy + ry + 92 - (10 if k % 2 == 0 else 0)))
        borda_inf = []
        for k, (px, py) in enumerate(pontas):
            borda_inf.append((px - 14, cy + ry + 66))
            borda_inf.append((px, py))
            borda_inf.append((px + 14, cy + ry + 66))
        d.polygon(topo + list(reversed(borda_inf)), fill=cabelo)
        # contorno só na borda inferior (o topo some atrás da cabeça)
        d.line(borda_inf, fill=TRAÇO, width=3, joint="curve")
        # separação entre mechas + brilhos longos + sombras
        for k in range(4):
            fx = cx - rx + 6 + k * (2 * rx - 12) / 3
            d.line([(fx, cy + ry + 30), (fx - 4, cy + ry + 78)],
                   fill=escuro, width=3)
        for x0, y0, x1, y1 in ((cx - rx - 8, cy - 30, cx - rx - 14, cy + ry + 60),
                               (cx - rx + 22, cy - 40, cx - rx + 14, cy + ry + 70),
                               (cx + rx + 8, cy - 30, cx + rx + 14, cy + ry + 60),
                               (cx + rx - 22, cy - 40, cx + rx - 14, cy + ry + 70)):
            d.line([(x0, y0), (x1, y1)], fill=claro, width=4)
        d.line([(cx - 30, cy - ry - 6), (cx - 38, cy + ry + 40)], fill=escuro, width=4)
        d.line([(cx + 30, cy - ry - 6), (cx + 38, cy + ry + 40)], fill=escuro, width=4)
        if vista == "lado":
            # perfil: o cabelo comprido cai atrás (lado esquerdo)
            d.polygon([(cx - rx - 22, cy - ry), (cx - rx + 6, cy - ry),
                       (cx - rx + 2, cy + ry + 110), (cx - rx - 26, cy + ry + 110)],
                      fill=cabelo)
    elif estilo == "rafael":
        # cabelo curto: a massa de trás termina NO MEIO DA ORELHA
        # (no v4.1 ela descia até o queixo e virava um "bob" preto)
        d.rounded_rectangle([cx - rx - 10, cy - ry - 18, cx + rx + 10,
                             cy + ry * 0.25], radius=50, fill=cabelo)
        d.line([(cx - rx + 6, cy - ry - 4), (cx - rx + 2, cy + ry * 0.15)],
               fill=(88, 82, 76, 255), width=3)
        d.line([(cx + rx - 6, cy - ry - 4), (cx + rx - 2, cy + ry * 0.15)],
               fill=(88, 82, 76, 255), width=3)
        d.line([(cx - rx + 2, cy + ry - 4), (cx - rx, cy + ry * 0.2)],
               fill=_escurecer(cabelo, 0.6), width=3)
    else:
        d.rounded_rectangle([cx - rx - 8, cy - ry - 12, cx + rx + 8,
                             cy + ry + 26], radius=50, fill=cabelo)
        d.line([(cx - rx + 8, cy - ry - 2), (cx - rx + 4, cy + ry + 8)],
               fill=_clarear(cabelo, 1.3), width=3)
        d.line([(cx + rx - 8, cy - ry - 2), (cx + rx - 4, cy + ry + 8)],
               fill=_clarear(cabelo, 1.3), width=3)
    return img


def _cabelo_costas_longo(estilo: str, cabelo) -> Image.Image | None:
    """Painel de cabelo comprido descendo pelas costas (vista 'costas').
    Só Luna tem cabelo longo; Rafael/Célia voltam None. Afunilado e com
    a borda inferior em mechas (na v3.0 era um retângulo largo). Sem
    contorno no topo: ele é colado DEPOIS da cabeça e a emenda some.

    Desenho v4: camada de trás escura e mais larga + camada da frente
    com mechas pontudas separadas por sombras + faixas de brilho."""
    if estilo != "luna":
        return None
    tam = (280, 380)
    img = Image.new("RGBA", tam, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 140
    claro = _clarear(cabelo, 1.25)
    escuro = _escurecer(cabelo, 0.7)
    # camada de trás (escura, mais larga): o volume
    d.polygon([(cx - 78, 0), (cx + 78, 0), (cx + 104, 330), (cx + 58, 380),
               (cx + 18, 344), (cx - 18, 380), (cx - 58, 344), (cx - 104, 330)],
              fill=escuro)
    # camada da frente: mechas pontudas com contorno na borda
    d.polygon([(cx - 70, 0), (cx + 70, 0), (cx + 96, 330), (cx + 52, 378),
               (cx + 18, 340), (cx - 18, 378), (cx - 52, 340), (cx - 96, 330)],
              fill=cabelo)
    # contorno só nas laterais (abaixo da cabeça) e na borda inferior
    d.line([(cx - 82, 150), (cx - 96, 330), (cx - 52, 340), (cx - 18, 378)],
           fill=TRAÇO, width=4, joint="curve")
    d.line([(cx + 82, 150), (cx + 96, 330), (cx + 52, 340), (cx + 18, 378)],
           fill=TRAÇO, width=4, joint="curve")
    d.line([(cx - 18, 378), (cx + 18, 340)], fill=TRAÇO, width=4)
    d.line([(cx + 18, 340), (cx + 52, 378)], fill=TRAÇO, width=4)
    # separação entre mechas (sombra) + brilhos longos
    for x0, y0, x1, y1 in ((cx - 60, 20, cx - 70, 320), (cx - 20, 10, cx - 26, 330),
                           (cx + 20, 10, cx + 26, 330), (cx + 60, 20, cx + 70, 320)):
        d.line([(x0, y0), (x1, y1)], fill=claro, width=5)
    d.line([(cx - 40, 30), (cx - 48, 300)], fill=escuro, width=4)
    d.line([(cx + 40, 30), (cx + 48, 300)], fill=escuro, width=4)
    d.line([(cx - 52, 40), (cx - 60, 310)], fill=escuro, width=3)
    d.line([(cx + 52, 40), (cx + 60, 310)], fill=escuro, width=3)
    return img


def _cabeca_lado_v3(estilo: str, pele, cabelo, tam, d) -> Image.Image:
    """Cabeça em perfil (olhando para a direita): testa, nariz, lábios e
    queixo em silhueta; um olho, uma sobrancelha, uma orelha."""
    img = Image.new("RGBA", tam, (0, 0, 0, 0))
    dd = ImageDraw.Draw(img)
    rosto = LAYOUT_V3[estilo]["rosto"]
    cx, cy, rx, ry = rosto["cx"], rosto["cy"], rosto["rx"], rosto["ry"]
    # silhueta do perfil (frente para a direita)
    perfil = [(cx - rx + 6, cy - ry - 6), (cx + rx * 0.35, cy - ry - 10),
              (cx + rx * 0.72, cy - ry * 0.55), (cx + rx * 0.82, cy - ry * 0.25),
              (cx + rx * 0.78, cy - 2),   # ponta do nariz
              (cx + rx * 0.82, cy + ry * 0.22),
              (cx + rx * 0.88, cy + ry * 0.42),  # lábio superior
              (cx + rx * 0.80, cy + ry * 0.52),  # lábio inferior
              (cx + rx * 0.86, cy + ry * 0.68),
              (cx + rx * 0.55, cy + ry * 0.95),  # queixo
              (cx + rx * 0.1, cy + ry * 1.02),
              (cx - rx * 0.5, cy + ry * 0.9),
              (cx - rx * 0.85, cy + ry * 0.4),
              (cx - rx * 0.95, cy - ry * 0.3)]
    dd.polygon(perfil, fill=pele, outline=TRAÇO, width=3)
    # sombra cel no perfil: faixa sob a maçã do rosto e na mandíbula
    # (a luz vem da esquerda; o perfil olha para a direita, então a
    # sombra fica na parte de trás da bochecha e sob o queixo)
    _cel(dd, [(cx - rx * 0.7, cy - ry * 0.1), (cx - rx * 0.2, cy - ry * 0.15),
              (cx - rx * 0.1, cy + ry * 0.3), (cx - rx * 0.45, cy + ry * 0.75),
              (cx - rx * 0.85, cy + ry * 0.4)], pele, f=0.76)
    # orelha
    dd.ellipse([cx - rx * 0.45, cy - 8, cx - rx * 0.45 + 18, cy + 16],
               fill=pele, outline=TRAÇO, width=3)
    dd.arc([cx - rx * 0.45 + 4, cy - 2, cx - rx * 0.45 + 14, cy + 10],
           300, 120, fill=TRAÇO, width=2)
    # cabelo de perfil: massa atrás + franja varrida
    claro = _clarear(cabelo, 1.25)
    escuro = _escurecer(cabelo, 0.7)
    if estilo == "luna":
        # camada de trás escura (volume) + camada da frente
        dd.polygon([(cx - rx - 20, cy - ry - 16), (cx + rx * 0.3, cy - ry - 14),
                    (cx + rx * 0.5, cy - ry * 0.5), (cx - rx * 0.2, cy - ry * 0.1),
                    (cx - rx - 6, cy + ry * 0.4), (cx - rx - 24, cy - ry * 0.4)],
                   fill=escuro)
        dd.polygon([(cx - rx - 14, cy - ry - 16), (cx + rx * 0.3, cy - ry - 14),
                    (cx + rx * 0.5, cy - ry * 0.5), (cx - rx * 0.2, cy - ry * 0.1),
                    (cx - rx - 6, cy + ry * 0.4), (cx - rx - 18, cy - ry * 0.4)],
                   fill=cabelo)
        # cabelo comprido atrás, até os ombros
        dd.polygon([(cx - rx - 14, cy - ry * 0.4), (cx - rx + 10, cy - ry * 0.4),
                    (cx - rx + 16, cy + ry + 110), (cx - rx - 30, cy + ry + 110)],
                   fill=cabelo)
        dd.line([(cx - rx - 4, cy - ry + 10), (cx - rx - 8, cy + ry + 80)],
                fill=claro, width=4)
        dd.line([(cx - rx + 6, cy - ry + 20), (cx - rx + 2, cy + ry + 90)],
                fill=escuro, width=3)
    elif estilo == "rafael":
        dd.polygon([(cx - rx - 12, cy - ry - 14), (cx + rx * 0.35, cy - ry - 12),
                    (cx + rx * 0.55, cy - ry * 0.5), (cx - rx * 0.1, cy - ry * 0.1),
                    (cx - rx - 4, cy + ry * 0.3), (cx - rx - 14, cy - ry * 0.4)],
                   fill=cabelo)
        dd.line([(cx - rx + 2, cy - ry - 4), (cx + rx * 0.2, cy - ry + 8)],
                fill=(88, 82, 76, 255), width=3)
        dd.line([(cx - rx - 2, cy - ry + 2), (cx - rx - 6, cy + ry * 0.2)],
                fill=_escurecer(cabelo, 0.6), width=3)
    else:
        dd.ellipse([cx - 24, cy - ry - 34, cx + 24, cy - ry + 14], fill=cabelo,
                   outline=TRAÇO, width=4)
        dd.arc([cx - 16, cy - ry - 26, cx + 16, cy - ry + 4], 200, 80,
               fill=escuro, width=3)
        dd.polygon([(cx - rx - 10, cy - ry - 12), (cx + rx * 0.3, cy - ry - 10),
                    (cx + rx * 0.45, cy - ry * 0.5), (cx - rx * 0.1, cy - ry * 0.1),
                    (cx - rx - 2, cy + ry * 0.3), (cx - rx - 12, cy - ry * 0.4)],
                   fill=cabelo)
    # pescoço (curto: termina logo abaixo do topo do torso) — largura
    # igual à da frente (±22/±18 no perfil ≈ ±24 de frente, descontado
    # o afunilamento do perfil)
    dd.rectangle([cx - 22, cy + ry - 12, cx + 18, cy + ry + 24], fill=pele)
    dd.line([(cx - 22, cy + ry - 12), (cx - 22, cy + ry + 24)], fill=TRAÇO, width=3)
    dd.line([(cx + 18, cy + ry - 12), (cx + 18, cy + ry + 24)], fill=TRAÇO, width=3)
    _sombra(img, [(cx - 22, cy + ry - 12), (cx + 18, cy + ry - 12),
                  (cx + 18, cy + ry + 4), (cx - 22, cy + ry + 4)], alfa=100)
    # sombra lateral do pescoço (volume) + contorno por cima
    _cel(dd, [(cx + 4, cy + ry - 8), (cx + 18, cy + ry - 8),
              (cx + 18, cy + ry + 24), (cx + 6, cy + ry + 24)], pele, f=0.72)
    dd.line([(cx + 18, cy + ry - 12), (cx + 18, cy + ry + 24)], fill=TRAÇO, width=3)
    return img


def _cabeca_costas_v3(estilo: str, cabelo, tam, d) -> Image.Image:
    """Cabeça por trás: só cabelo (massa + mechas), pescoço e nuca."""
    img = Image.new("RGBA", tam, (0, 0, 0, 0))
    dd = ImageDraw.Draw(img)
    rosto = LAYOUT_V3[estilo]["rosto"]
    cx, cy, rx, ry = rosto["cx"], rosto["cy"], rosto["rx"], rosto["ry"]
    claro = _clarear(cabelo, 1.25)
    escuro = _escurecer(cabelo, 0.7)
    if estilo == "luna":
        dd.rounded_rectangle([cx - rx - 16, cy - ry - 16, cx + rx + 16,
                              cy + ry + 96], radius=58, fill=cabelo,
                             outline=TRAÇO, width=3)
        for px, py, r in ((cx - rx - 2, cy + ry + 82, 20), (cx - rx // 2, cy + ry + 90, 22),
                          (cx, cy + ry + 92, 22), (cx + rx // 2, cy + ry + 90, 22),
                          (cx + rx + 2, cy + ry + 82, 20)):
            dd.ellipse([px - r, py - r, px + r, py + r], fill=cabelo)
        for x0, y0, x1, y1 in ((cx - rx - 4, cy - 30, cx - rx - 10, cy + ry + 60),
                               (cx - 30, cy - ry - 4, cx - 36, cy + ry + 70),
                               (cx + 30, cy - ry - 4, cx + 36, cy + ry + 70),
                               (cx + rx + 4, cy - 30, cx + rx + 10, cy + ry + 60)):
            dd.line([(x0, y0), (x1, y1)], fill=claro, width=4)
        dd.line([(cx - 48, cy - 10), (cx - 54, cy + ry + 30)], fill=escuro, width=4)
        dd.line([(cx + 48, cy - 10), (cx + 54, cy + ry + 30)], fill=escuro, width=4)
    elif estilo == "rafael":
        dd.rounded_rectangle([cx - rx - 10, cy - ry - 14, cx + rx + 10,
                              cy + ry + 20], radius=52, fill=cabelo,
                             outline=TRAÇO, width=3)
        dd.line([(cx - rx + 8, cy - ry - 2), (cx - rx + 4, cy + ry + 6)],
                fill=(88, 82, 76, 255), width=3)
        dd.line([(cx + rx - 8, cy - ry - 2), (cx + rx - 4, cy + ry + 6)],
                fill=(88, 82, 76, 255), width=3)
    else:
        dd.ellipse([cx - 22, cy - ry - 32, cx + 22, cy - ry + 12], fill=cabelo,
                   outline=TRAÇO, width=3)
        dd.arc([cx - 14, cy - ry - 24, cx + 14, cy - ry + 4], 200, 80,
               fill=escuro, width=4)
        dd.rounded_rectangle([cx - rx - 8, cy - ry - 12, cx + rx + 8,
                              cy + ry + 22], radius=48, fill=cabelo,
                             outline=TRAÇO, width=3)
        dd.line([(cx - rx + 8, cy - ry - 2), (cx - rx + 4, cy + ry + 8)],
                fill=claro, width=3)
    # pescoço / nuca (curto: o painel de cabelo comprido cobre o resto;
    # na v3.0 o pescoço aparecia como uma barra bege no meio do cabelo)
    # — mesma largura da frente (±24)
    pele = _hx("#F2C9A0") if estilo == "luna" else (
        _hx("#E8B88A") if estilo == "rafael" else _hx("#EFC39A"))
    dd.rectangle([cx - 24, cy + ry - 6, cx + 24, cy + ry + 26], fill=pele)
    dd.line([(cx - 24, cy + ry - 6), (cx - 24, cy + ry + 26)], fill=TRAÇO, width=4)
    dd.line([(cx + 24, cy + ry - 6), (cx + 24, cy + ry + 26)], fill=TRAÇO, width=4)
    return img

# ---------------------------------------------------------------------------
# Torso v3 — a roupa VESTE o corpo: cintura marcada, lapela, gola, botões,
# bolso, dobra e sombra cel. Cada personagem tem o seu modelo.
# ---------------------------------------------------------------------------
def _tronco_curvo(w: int, h: int, cintura: float = 0.86,
                  busto: float = 0.0) -> list:
    """Polígono do tronco com cintura: ombros largos, afina na cintura,
    abre no quadril. (0,0) é o topo do tronco. `busto` (0..0.06) alarga
    o peito em y≈0.35 — o tronco feminino tem peito, não é tábua reta
    até a cintura; sem ele a blusa lia como retângulo."""
    cx = w // 2
    # topo com trapézio: o centro (pescoço) fica mais alto que os ombros,
    # como no anime — o pescoço não emerge de uma linha reta (v3.1).
    hw = (w / 2) * 0.96
    topo = [(cx - hw, 14), (cx - hw * 0.5, 6), (cx, 0),
            (cx + hw * 0.5, 6), (cx + hw, 14)]
    perfil = [(0.18, 0.97), (0.35, 0.99 + busto), (0.55, cintura),
              (0.78, 0.93), (1.00, 0.97)]
    esq = [(cx - (w / 2) * f, y * h) for y, f in perfil]
    dir_baixo = [(cx + (w / 2) * f, y * h) for y, f in perfil]
    return topo + dir_baixo + list(reversed(esq))


def _base_blusa_v3(d, img, roupa, w, h, cintura: float = 0.86,
                   busto: float = 0.0) -> None:
    """Corpo da blusa/jaqueta com cintura marcada (lados curvados).

    Desenho v4: o sombreamento cel é SÓLIDO e largo — sombra dura
    cobrindo ~40% do lado direito seguindo a curva do tronco (mais
    larga no quadril, estreita na cintura), faixa de luz sólida no
    lado esquerdo, sombra de oclusão sob o busto e na barra. A roupa
    tem que ler volume à primeira vista, não placa de cor."""
    cx = w // 2
    pts = _tronco_curvo(w, h, cintura, busto)
    d.polygon(pts, fill=roupa, outline=TRAÇO, width=4)
    # sombra cel sólida no lado direito, SEGUINDO a curva do tronco
    # (a borda interna acompanha a cintura: a sombra afunila ali)
    dir_pts = [pt for pt in pts[5:] if pt[0] >= cx]
    esq_pts = [pt for pt in pts[5:] if pt[0] < cx]
    sombra_pts = dir_pts + [(cx + (x - cx) * (0.42 + 0.18 * (y / h)), y)
                            for x, y in reversed(dir_pts)]
    d.polygon(sombra_pts, fill=_escurecer(roupa, 0.62))
    # faixa de luz sólida no lado esquerdo
    luz_pts = esq_pts + [(cx + (x - cx) * (0.72 - 0.12 * (y / h)), y)
                         for x, y in reversed(esq_pts)]
    d.polygon(luz_pts, fill=_clarear(roupa, 1.13))
    # sombra de oclusão sob o busto (crescente horizontal)
    if busto > 0:
        d.polygon([(cx - w * 0.30, h * 0.44), (cx + w * 0.30, h * 0.44),
                   (cx + w * 0.26, h * 0.50), (cx - w * 0.26, h * 0.50)],
                  fill=_escurecer(roupa, 0.66))
    # sombra de oclusão na barra inferior
    d.polygon([(cx - w * 0.48, h - 26), (cx + w * 0.48, h - 26),
               (cx + w * 0.485, h - 6), (cx - w * 0.485, h - 6)],
              fill=_escurecer(roupa, 0.7))
    # o contorno externo por cima (a sombra/luz cobrem parte dele)
    d.line(pts + [pts[0]], fill=TRAÇO, width=4, joint="curve")


def _costura(d, pts, cor, largura: int = 2) -> None:
    """Costura da roupa (§7 das diretrizes): linha tracejada (pesponto)
    ao longo de `pts`, em tom um pouco mais escuro que o tecido. A
    costura é o que separa 'roupa' de 'forma colorida'."""
    n = len(pts)
    for i in range(n - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        comp = math.hypot(x1 - x0, y1 - y0)
        if comp < 1:
            continue
        passos = max(1, int(comp // 9))
        for k in range(passos):
            t0 = k / passos
            t1 = (k + 0.55) / passos
            d.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0),
                    (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)],
                   fill=cor, width=largura)


def _dobras(d, cor, linhas, luz=None, largura: float = 12) -> None:
    """Dobras como FORMAS de sombra (faixas afuniladas preenchidas) +
    vinco fino no centro + faixa de luz ao lado, quando `luz` é dada.
    (Na v3 as dobras eram só linhas finas: não davam volume nenhum.)"""
    for pts in linhas:
        d.polygon(_faixa_larga(pts, largura), fill=cor)
        d.line(pts, fill=_escurecer(cor, 0.7), width=3, joint="curve")
        if luz is not None:
            # faixa de luz paralela, deslocada 8 px para o lado da luz
            desloc = [(x - 8, y) for x, y in pts]
            d.line(desloc, fill=luz, width=3, joint="curve")


def _torso_v3(estilo: str, roupa, roupa_tipo: str, acessorio: str,
              tam: tuple[int, int], vista: str = "frente"
              ) -> tuple[Image.Image, Image.Image | None]:
    """Devolve (tronco, saia_ou_None). A saia é separada para ser colada
    DEPOIS das pernas (cobre a coxa)."""
    w, h = tam
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if vista == "lado":
        _torso_lado_v3(d, img, estilo, roupa, w, h)
    elif vista == "costas":
        _torso_costas_v3(d, img, estilo, roupa, w, h)
    elif estilo == "luna" and roupa_tipo == "uniforme":
        _torso_luna_uniforme_v3(d, img, roupa, w, h)
    elif estilo == "luna":
        _torso_luna_presidencia_v3(d, img, roupa, w, h)
    elif estilo == "rafael":
        _torso_rafael_v3(d, img, roupa, w, h)
    else:
        _torso_celia_v3(d, img, roupa, w, h)
    saia = None
    if estilo == "dona_celia" and vista == "frente":
        saia = Image.new("RGBA", (w, 150), (0, 0, 0, 0))
        sd = ImageDraw.Draw(saia)
        verde = roupa
        esc = _escurecer(verde, 0.62)
        sd.polygon([(w // 2 - 88, 0), (w // 2 + 88, 0), (w // 2 + 132, 148),
                    (w // 2 - 132, 148)], fill=verde)
        # pregas como FORMAS de sombra (não só linhas) + faixa de luz
        for x0, x1 in ((w // 2 - 55, w // 2 - 70), (w // 2 - 5, w // 2 - 8),
                       (w // 2 + 45, w // 2 + 62)):
            sd.polygon(_faixa_larga([(x0, 8), (x1, 142)], 13), fill=esc)
            sd.line([(x0 - 8, 8), (x1 - 8, 142)], fill=_clarear(verde, 1.18), width=3)
        # sombra cel sólida no lado direito + sombra de oclusão na barra
        _cel(sd, [(w // 2 + 40, 0), (w // 2 + 88, 0), (w // 2 + 132, 148),
                  (w // 2 + 60, 148)], verde, f=0.62)
        sd.polygon([(w // 2 - 132, 132), (w // 2 + 132, 132),
                    (w // 2 + 132, 148), (w // 2 - 132, 148)],
                   fill=_escurecer(verde, 0.7))
        sd.line([(w // 2 - 88, 0), (w // 2 - 132, 148), (w // 2 + 132, 148),
                 (w // 2 + 88, 0)], fill=TRAÇO, width=4)
        sd.line([(w // 2 - 132, 148), (w // 2 + 132, 148)], fill=TRAÇO, width=4)
        # costura da barra da saia
        _costura(sd, [(w // 2 - 120, 138), (w // 2 + 120, 138)],
                 _escurecer(verde, 0.6))
    return img, saia


def _torso_luna_uniforme_v3(d, img, roupa, w, h) -> None:
    """Blusa azul de faxineira + avental branco (alças, babador, bolso, laço).

    Desenho v4: o avental tem sombra de oclusão nas bordas (ele está
    POR CIMA da blusa) + dobras como formas + bolso com sombra interna;
    a gola tem sombra sob as abas; os botões têm brilho e sombra."""
    cx = w // 2
    _base_blusa_v3(d, img, roupa, w, h, cintura=0.80, busto=0.05)
    esc = _escurecer(roupa, 0.68)
    _dobras(d, esc, [[(cx - 62, h * 0.42), (cx - 54, h * 0.68), (cx - 60, h * 0.92)],
                     [(cx + 62, h * 0.42), (cx + 54, h * 0.68), (cx + 60, h * 0.92)]],
            luz=_clarear(roupa, 1.2))
    # gola branca (duas abas largas e planas) + sombra sob as abas
    d.polygon([(cx - 4, 10), (cx - 38, 34), (cx - 28, 68), (cx - 6, 46)],
              fill=BRANCO, outline=TRAÇO, width=3)
    d.polygon([(cx + 4, 10), (cx + 38, 34), (cx + 28, 68), (cx + 6, 46)],
              fill=BRANCO, outline=TRAÇO, width=3)
    d.polygon([(cx - 38, 34), (cx - 28, 68), (cx - 20, 62), (cx - 30, 34)],
              fill=_escurecer(BRANCO, 0.8))
    d.polygon([(cx + 38, 34), (cx + 28, 68), (cx + 20, 62), (cx + 30, 34)],
              fill=_escurecer(BRANCO, 0.8))
    # avental branco: alças + babador + saia do avental + bolso + laço
    d.line([(cx - 48, 16), (cx - 34, 96)], fill=_hx("#F2F2F2"), width=12)
    d.line([(cx + 48, 16), (cx + 34, 96)], fill=_hx("#F2F2F2"), width=12)
    # sombra de oclusão do babador sobre a blusa (o avental está por
    # cima): polígono escuro um pouco maior, por baixo do babador
    d.polygon([(cx - 40, 96), (cx + 40, 96), (cx + 54, 172), (cx - 54, 172)],
              fill=_escurecer(roupa, 0.55))
    d.polygon([(cx - 40, 92), (cx + 40, 92), (cx + 52, 168), (cx - 52, 168)],
              fill=_hx("#F2F2F2"), outline=TRAÇO, width=3)
    # dobras do babador como formas de sombra
    _dobras(d, _escurecer(_hx("#F2F2F2"), 0.82),
            [[(cx - 20, 100), (cx - 16, 130), (cx - 20, 162)],
             [(cx + 24, 100), (cx + 20, 130), (cx + 24, 162)]],
            luz=_clarear(_hx("#F2F2F2"), 1.05), largura=9)
    d.polygon([(cx - 52, 168), (cx + 52, 168), (cx + 62, h - 8), (cx - 62, h - 8)],
              fill=_hx("#F2F2F2"), outline=TRAÇO, width=3)
    # sombra lateral direita da saia do avental (volume — no v4.0 o
    # avental era um retângulo branco chapado)
    d.polygon([(cx + 34, 176), (cx + 62, 176), (cx + 62, h - 8), (cx + 40, h - 8)],
              fill=_escurecer(_hx("#F2F2F2"), 0.82))
    # sombra de oclusão na emenda do babador com a saia do avental
    d.polygon([(cx - 52, 168), (cx + 52, 168), (cx + 54, 182), (cx - 54, 182)],
              fill=_escurecer(_hx("#F2F2F2"), 0.78))
    d.line([(cx - 52, 168), (cx + 52, 168)], fill=TRAÇO, width=3)
    # dobras verticais da saia do avental
    _dobras(d, _escurecer(_hx("#F2F2F2"), 0.82),
            [[(cx - 30, 190), (cx - 26, h * 0.8), (cx - 30, h - 16)],
             [(cx + 30, 190), (cx + 26, h * 0.8), (cx + 30, h - 16)]],
            luz=_clarear(_hx("#F2F2F2"), 1.05), largura=9)
    # bolso com sombra interna + borda
    d.rectangle([cx - 4, h * 0.68, cx + 40, h * 0.82], fill=_hx("#E8E8E8"),
                outline=TRAÇO, width=3)
    d.rectangle([cx - 4, h * 0.68, cx + 40, h * 0.68 + 10], fill=_escurecer(_hx("#E8E8E8"), 0.8))
    # laço da cintura (lateral direita) + sombra
    d.polygon([(cx + 52, 168), (cx + 76, 152), (cx + 76, 180)], fill=_hx("#F2F2F2"),
              outline=TRAÇO, width=3)
    d.polygon([(cx + 52, 168), (cx + 76, 176), (cx + 76, 202)], fill=_hx("#F2F2F2"),
              outline=TRAÇO, width=3)
    d.polygon([(cx + 52, 168), (cx + 66, 162), (cx + 66, 188)], fill=_escurecer(_hx("#F2F2F2"), 0.8))
    # botões da blusa (visíveis nas laterais do avental) com brilho
    for y in (0.38, 0.62, 0.86):
        d.ellipse([cx - 88, h * y, cx - 76, h * y + 12],
                  fill=_hx("#F2E8D5"), outline=TRAÇO, width=2)
        d.ellipse([cx - 86, h * y + 2, cx - 81, h * y + 7], fill=BRANCO)
    # costuras: ombros + barra do avental
    _costura(d, [(cx - w * 0.42, 26), (cx - w * 0.30, 18)], _escurecer(roupa, 0.6))
    _costura(d, [(cx + w * 0.30, 18), (cx + w * 0.42, 26)], _escurecer(roupa, 0.6))
    _costura(d, [(cx - 56, h - 16), (cx + 56, h - 16)], _escurecer(_hx("#F2F2F2"), 0.75))


def _torso_luna_presidencia_v3(d, img, roupa, w, h) -> None:
    """Blazer azul-marinho de presidente: lapelas, blusa branca, botão
    dourado, bolso e colar de pérolas.

    Desenho v4: lapelas com sombra de oclusão por baixo, blusa branca
    em V com dobras, botão dourado com brilho, bolso com sombra."""
    cx = w // 2
    _base_blusa_v3(d, img, roupa, w, h, cintura=0.80, busto=0.05)
    esc = _escurecer(roupa, 0.6)
    _dobras(d, esc, [[(cx - 48, h * 0.44), (cx - 40, h * 0.72)],
                     [(cx + 48, h * 0.44), (cx + 40, h * 0.72)]],
            luz=_clarear(roupa, 1.2))
    # blusa branca em V
    d.polygon([(cx, 14), (cx - 30, 62), (cx, 128), (cx + 30, 62)], fill=BRANCO,
              outline=TRAÇO, width=3)
    # sombra de oclusão da blusa sob o blazer (V mais escuro nas bordas)
    d.polygon([(cx - 30, 62), (cx, 128), (cx - 12, 96), (cx - 22, 62)],
              fill=_escurecer(BRANCO, 0.82))
    d.polygon([(cx + 30, 62), (cx, 128), (cx + 12, 96), (cx + 22, 62)],
              fill=_escurecer(BRANCO, 0.82))
    # lapelas do blazer + sombra por baixo delas
    d.polygon([(cx, 14), (cx - 36, 62), (cx - 6, 128), (cx, 92)], fill=esc,
              outline=TRAÇO, width=3)
    d.polygon([(cx, 14), (cx + 36, 62), (cx + 6, 128), (cx, 92)], fill=esc,
              outline=TRAÇO, width=3)
    d.line([(cx - 36, 62), (cx - 6, 128)], fill=_clarear(esc, 1.3), width=3)
    d.line([(cx + 36, 62), (cx + 6, 128)], fill=_clarear(esc, 1.3), width=3)
    # botão dourado com brilho + bolso com sombra interna
    d.ellipse([cx - 8, h * 0.6, cx + 8, h * 0.6 + 16], fill=_hx("#D8A93B"),
              outline=TRAÇO, width=2)
    d.ellipse([cx - 5, h * 0.6 + 3, cx, h * 0.6 + 8], fill=(255, 235, 170, 255))
    d.rectangle([cx + 30, h * 0.78, cx + 84, h * 0.78 + 18], fill=esc,
                outline=TRAÇO, width=3)
    d.rectangle([cx + 30, h * 0.78, cx + 84, h * 0.78 + 6],
                fill=_escurecer(esc, 0.7))
    # colar de pérolas com sombra sob cada pérola
    for i, x in enumerate((cx - 36, cx - 18, cx, cx + 18, cx + 36)):
        y = 26 + abs(i - 2) * 8
        d.ellipse([x - 7, y + 3, x + 7, y + 17], fill=_escurecer(roupa, 0.6))
        d.ellipse([x - 7, y, x + 7, y + 14],
                  fill=_hx("#F2E8D5"), outline=TRAÇO, width=2)
        d.ellipse([x - 4, y + 2, x, y + 6], fill=BRANCO)
    # costuras: ombros do blazer
    _costura(d, [(cx - w * 0.42, 26), (cx - w * 0.30, 18)], _escurecer(roupa, 0.6))
    _costura(d, [(cx + w * 0.30, 18), (cx + w * 0.42, 26)], _escurecer(roupa, 0.6))


def _torso_rafael_v3(d, img, roupa, w, h) -> None:
    """Terno vinho largo, ombros retos: lapelas, camisa branca, gravata
    escura, lenço no bolso, 2 botões e cinto.

    Desenho v4: gravata com brilho central e sombra lateral, lapelas
    com sombra de oclusão, cinto com sombra e fivela com brilho, lenço
    com dobra, botões com brilho."""
    cx = w // 2
    _base_blusa_v3(d, img, roupa, w, h, cintura=0.80)
    esc = _escurecer(roupa, 0.62)
    _dobras(d, esc, [[(cx - 62, h * 0.44), (cx - 54, h * 0.74)],
                     [(cx + 62, h * 0.44), (cx + 54, h * 0.74)]],
            luz=_clarear(roupa, 1.2))
    # camisa branca em V largo + sombra de oclusão nas bordas do V
    d.polygon([(cx, 16), (cx - 38, 70), (cx, 140), (cx + 38, 70)], fill=BRANCO,
              outline=TRAÇO, width=3)
    d.polygon([(cx - 38, 70), (cx, 140), (cx - 12, 104), (cx - 26, 70)],
              fill=_escurecer(BRANCO, 0.82))
    d.polygon([(cx + 38, 70), (cx, 140), (cx + 12, 104), (cx + 26, 70)],
              fill=_escurecer(BRANCO, 0.82))
    # gravata escura: nó + lâmina com brilho central e sombra lateral
    d.polygon([(cx - 14, 68), (cx + 14, 68), (cx + 10, 96), (cx - 10, 96)],
              fill=_hx("#1F1A16"), outline=TRAÇO, width=2)
    d.polygon([(cx - 10, 96), (cx + 10, 96), (cx + 14, 238), (cx, 256),
               (cx - 14, 238)], fill=_hx("#1F1A16"), outline=TRAÇO, width=2)
    d.line([(cx - 2, 100), (cx - 1, 232)], fill=(90, 80, 75, 255), width=4)
    d.line([(cx + 8, 100), (cx + 11, 230)], fill=(10, 8, 6, 255), width=3)
    # lapelas do terno + sombra por baixo
    d.polygon([(cx, 16), (cx - 38, 70), (cx - 8, 140), (cx, 104)], fill=esc,
              outline=TRAÇO, width=3)
    d.polygon([(cx, 16), (cx + 38, 70), (cx + 8, 140), (cx, 104)], fill=esc,
              outline=TRAÇO, width=3)
    d.line([(cx - 38, 70), (cx - 8, 140)], fill=_clarear(esc, 1.3), width=3)
    d.line([(cx + 38, 70), (cx + 8, 140)], fill=_clarear(esc, 1.3), width=3)
    # lenço no bolso + botões + cinto
    d.polygon([(cx + 58, 100), (cx + 82, 100), (cx + 72, 122), (cx + 60, 122)],
              fill=BRANCO, outline=TRAÇO, width=2)
    d.polygon([(cx + 58, 100), (cx + 82, 100), (cx + 78, 112), (cx + 62, 112)],
              fill=_escurecer(BRANCO, 0.8))
    for y in (0.74, 0.84):
        d.ellipse([cx - 8, h * y, cx + 8, h * y + 16], fill=_hx("#2A2A2A"),
                  outline=TRAÇO, width=2)
        d.ellipse([cx - 5, h * y + 3, cx, h * y + 8], fill=(120, 110, 100, 255))
    # cinto com sombra de oclusão em cima + fivela dourada com brilho
    d.rectangle([w * 0.12, h - 36, w * 0.88, h - 12], fill=_hx("#2A2A2A"),
                outline=TRAÇO, width=3)
    d.rectangle([w * 0.12, h - 36, w * 0.88, h - 28], fill=_escurecer(_hx("#2A2A2A"), 0.6))
    d.rectangle([cx - 11, h - 36, cx + 11, h - 12], fill=_hx("#D8A93B"),
                outline=TRAÇO, width=2)
    d.rectangle([cx - 7, h - 32, cx - 1, h - 26], fill=(255, 235, 170, 255))
    # costuras: ombros + borda da lapela
    _costura(d, [(cx - w * 0.42, 26), (cx - w * 0.30, 18)], _escurecer(roupa, 0.6))
    _costura(d, [(cx + w * 0.30, 18), (cx + w * 0.42, 26)], _escurecer(roupa, 0.6))
    _costura(d, [(cx - 36, 64), (cx - 8, 136)], _escurecer(esc, 0.7))
    _costura(d, [(cx + 36, 64), (cx + 8, 136)], _escurecer(esc, 0.7))


def _torso_celia_v3(d, img, roupa, w, h) -> None:
    """Tailleur verde: jaqueta de gola redonda, blusa branca, botões de
    pérola, broche de flor e colar.

    Desenho v4: gola com sombra sob as abas, botões de pérola com
    brilho e sombra, broche com pétalas sombreadas, colar com sombra
    sob cada pérola."""
    cx = w // 2
    _base_blusa_v3(d, img, roupa, w, h, cintura=0.82, busto=0.05)
    esc = _escurecer(roupa, 0.68)
    _dobras(d, esc, [[(cx - 58, h * 0.42), (cx - 52, h * 0.74)],
                     [(cx + 58, h * 0.42), (cx + 52, h * 0.74)]],
            luz=_clarear(roupa, 1.2))
    # gola redonda branca (duas abas) + sombra sob as abas
    d.polygon([(cx - 4, 10), (cx - 36, 34), (cx - 26, 64), (cx - 6, 44)],
              fill=BRANCO, outline=TRAÇO, width=3)
    d.polygon([(cx + 4, 10), (cx + 36, 34), (cx + 26, 64), (cx + 6, 44)],
              fill=BRANCO, outline=TRAÇO, width=3)
    d.polygon([(cx - 36, 34), (cx - 26, 64), (cx - 18, 58), (cx - 28, 34)],
              fill=_escurecer(BRANCO, 0.8))
    d.polygon([(cx + 36, 34), (cx + 26, 64), (cx + 18, 58), (cx + 28, 34)],
              fill=_escurecer(BRANCO, 0.8))
    # botões de pérola com brilho e sombra
    for y in (0.34, 0.5, 0.66):
        d.ellipse([cx - 8, h * y + 3, cx + 8, h * y + 19],
                  fill=_escurecer(roupa, 0.6))
        d.ellipse([cx - 8, h * y, cx + 8, h * y + 16], fill=_hx("#F2E8D5"),
                  outline=TRAÇO, width=2)
        d.ellipse([cx - 5, h * y + 3, cx, h * y + 8], fill=BRANCO)
    # broche de flor com pétalas sombreadas
    for ang in range(0, 360, 72):
        a = math.radians(ang)
        px, py = cx + 58 + 9 * math.cos(a), h * 0.3 + 9 * math.sin(a)
        d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=_hx("#F2E8D5"),
                  outline=TRAÇO, width=2)
        d.ellipse([px - 3, py - 4, px + 1, py], fill=BRANCO)
    d.ellipse([cx + 52, h * 0.3 - 6, cx + 64, h * 0.3 + 6], fill=_hx("#D8A93B"),
              outline=TRAÇO, width=2)
    d.ellipse([cx + 54, h * 0.3 - 4, cx + 58, h * 0.3], fill=(255, 235, 170, 255))
    # colar de pérolas com sombra sob cada pérola
    for i, x in enumerate((cx - 36, cx - 18, cx, cx + 18, cx + 36)):
        y = 24 + abs(i - 2) * 8
        d.ellipse([x - 7, y + 3, x + 7, y + 17], fill=_escurecer(roupa, 0.6))
        d.ellipse([x - 7, y, x + 7, y + 14],
                  fill=_hx("#F2E8D5"), outline=TRAÇO, width=2)
        d.ellipse([x - 4, y + 2, x, y + 6], fill=BRANCO)
    # costuras: ombros do tailleur
    _costura(d, [(cx - w * 0.42, 26), (cx - w * 0.30, 18)], _escurecer(roupa, 0.6))
    _costura(d, [(cx + w * 0.30, 18), (cx + w * 0.42, 26)], _escurecer(roupa, 0.6))


def _torso_lado_v3(d, img, estilo, roupa, w, h) -> None:
    """Tronco em perfil (olhando para a direita): profundidade estreita,
    peito/busto na frente, costas retas, cinto na base.

    Desenho v4: sombra cel sólida e larga nas costas (lado oposto à
    luz) + luz na frente + sombra de oclusão sob o cinto."""
    cx = w // 2
    larg = int(w * 0.30)  # meia-profundidade
    peito = 1.0 if estilo == "rafael" else 1.12
    pts = [(cx - larg, 6), (cx + larg * 0.7, 0), (cx + larg * peito, h * 0.34),
           (cx + larg * 0.82, h * 0.55), (cx + larg * 0.95, h - 8),
           (cx - larg * 0.95, h - 8), (cx - larg, h * 0.55), (cx - larg, 6)]
    d.polygon(pts, fill=roupa, outline=TRAÇO, width=4)
    # sombra cel sólida nas costas (lado esquerdo do perfil) + luz na frente
    _cel(d, [(cx - larg, 6), (cx - larg * 0.35, 6), (cx - larg * 0.3, h * 0.55),
             (cx - larg * 0.35, h - 8), (cx - larg * 0.95, h - 8),
             (cx - larg, h * 0.55)], roupa, f=0.62)
    _cel_luz(d, [(cx + larg * 0.55, 8), (cx + larg * peito, h * 0.34),
                 (cx + larg * 0.82, h * 0.55), (cx + larg * 0.6, h * 0.55),
                 (cx + larg * 0.7, h * 0.2)], roupa, f=1.13)
    # gola/costura lateral + cinto
    d.line([(cx - larg + 6, 10), (cx - larg + 6, h - 12)], fill=_escurecer(roupa, 0.7),
           width=3)
    d.rectangle([cx - larg, h - 34, cx + larg, h - 12], fill=_hx("#2A2A2A"),
                outline=TRAÇO, width=3)
    d.rectangle([cx - larg, h - 34, cx + larg, h - 26],
                fill=_escurecer(_hx("#2A2A2A"), 0.6))
    if estilo == "rafael":
        # ponta da gravata na frente
        d.polygon([(cx + larg * peito - 4, h * 0.2), (cx + larg * peito + 8, h * 0.34),
                   (cx + larg * peito - 2, h * 0.62), (cx + larg * peito - 16, h * 0.34)],
                  fill=_hx("#1F1A16"), outline=TRAÇO, width=2)
    if estilo == "luna":
        # borda do avental na frente (só um trecho no peito; na v3.4 a
        # linha ia até a base e parecia um fio solto ao lado do tronco)
        d.line([(cx + larg * peito - 6, h * 0.28), (cx + larg * peito - 2, h * 0.5)],
               fill=_hx("#F2F2F2"), width=5)


def _torso_costas_v3(d, img, estilo, roupa, w, h) -> None:
    """Tronco por trás: painel liso, costura central, gola de trás.

    Desenho v4: sombra cel sólida no lado direito + luz no esquerdo,
    como na frente — as costas também têm volume."""
    cx = w // 2
    pts = _tronco_curvo(w, h, 0.88)
    d.polygon(pts, fill=roupa, outline=TRAÇO, width=4)
    dir_pts = [pt for pt in pts[5:] if pt[0] >= cx]
    sombra_pts = dir_pts + [(cx + (x - cx) * (0.42 + 0.18 * (y / h)), y)
                            for x, y in reversed(dir_pts)]
    d.polygon(sombra_pts, fill=_escurecer(roupa, 0.62))
    esq_pts = [pt for pt in pts[5:] if pt[0] < cx]
    luz_pts = esq_pts + [(cx + (x - cx) * (0.72 - 0.12 * (y / h)), y)
                         for x, y in reversed(esq_pts)]
    d.polygon(luz_pts, fill=_clarear(roupa, 1.13))
    d.line(pts + [pts[0]], fill=TRAÇO, width=4, joint="curve")
    # costura central + gola de trás
    d.line([(cx, 26), (cx, h - 10)], fill=_escurecer(roupa, 0.65), width=3)
    d.rounded_rectangle([cx - 34, 4, cx + 34, 26], radius=10,
                        fill=_escurecer(roupa, 0.8), outline=TRAÇO, width=3)
    if estilo == "luna":
        # alças do avental cruzadas + laço nas costas
        d.line([(cx - 44, 14), (cx + 44, 96)], fill=_hx("#F2F2F2"), width=10)
        d.line([(cx + 44, 14), (cx - 44, 96)], fill=_hx("#F2F2F2"), width=10)
        d.polygon([(cx, h * 0.48), (cx - 26, h * 0.48 - 14), (cx - 26, h * 0.48 + 14)],
                  fill=_hx("#F2F2F2"), outline=TRAÇO, width=3)
        d.polygon([(cx, h * 0.48), (cx + 26, h * 0.48 - 14), (cx + 26, h * 0.48 + 14)],
                  fill=_hx("#F2F2F2"), outline=TRAÇO, width=3)
    elif estilo == "rafael":
        # abertura (vent) do paletó
        d.line([(cx, h * 0.72), (cx, h - 8)], fill=_escurecer(roupa, 0.6), width=4)
    else:
        # zíper do tailleur
        for y in range(40, h - 20, 22):
            d.line([(cx - 5, y), (cx + 5, y)], fill=_escurecer(roupa, 0.6), width=3)

# ---------------------------------------------------------------------------
# Braços, pernas e MÃOS v3 — com cotovelo, joelho e dedos de verdade.
# Ângulo em graus a partir da vertical para baixo; + = para frente.
# ---------------------------------------------------------------------------
def _desenhar_mao_v3(d: ImageDraw.ImageDraw, punho, u, estado: str, pele,
                     lado: int = 1, traco_larg: int = 3) -> tuple[float, float]:
    """Desenha a mão anime na ponta do antebraço.

    punho: ponto do punho; u: direção do antebraço (unitária); lado: +1
    polegar para a esquerda da direção, -1 para a direita.
    Estados: "aberta" (palma + 4 dedos + polegar), "fechada" (punho com
    juntas) e "segurando" (dedos envolvendo a alça/cabo + fenda do cabo).
    Devolve o centro da palma (âncora do objeto segurado).

    Desenho v4: a palma tem sombra cel (lado oposto à luz) + luz; cada
    dedo tem vinco central e junta marcada; as pontas têm unha clara.
    A mão deixa de ser uma elipse com palitos e ganha volume."""
    v = (u[1], -u[0])  # perpendicular à direção do antebraço
    cx, cy = _avancar(punho, u, 16)
    ang = math.degrees(math.atan2(u[0], u[1]))
    esc_pele = _escurecer(pele, 0.7)
    luz_pele = _clarear(pele, 1.12)

    def _palma():
        _elipse_rot(d, cx, cy, 15, 18, ang, fill=pele, outline=TRAÇO,
                    width=traco_larg)
        # sombra cel na metade inferior-direita da palma + luz em cima
        _elipse_rot(d, cx + v[0] * 4 + u[0] * 5, cy + v[1] * 4 + u[1] * 5,
                    10, 12, ang, fill=esc_pele)
        _elipse_rot(d, cx - v[0] * 6 - u[0] * 6, cy - v[1] * 6 - u[1] * 6,
                    6, 7, ang, fill=luz_pele)
        # contorno da palma por cima (a sombra cobre parte dele)
        _elipse_rot(d, cx, cy, 15, 18, ang, outline=TRAÇO, width=traco_larg)

    def _dedo(base, ponta, larg=8):
        """Dedo: cápsula com contorno + vinco central + junta + unha.
        Largura 8 (era 7): os dedos de 7 px com vãos largos liam como
        um ancinho; 8 px com os dedos mais juntos lê como mão."""
        _linha_redonda(d, base, ponta, TRAÇO, larg + 3)
        _linha_redonda(d, base, ponta, pele, larg)
        # vinco central (dobra do dedo) + junta na base
        mx, my = (base[0] + ponta[0]) / 2, (base[1] + ponta[1]) / 2
        d.line([base, (mx, my)], fill=esc_pele, width=2)
        d.ellipse([base[0] - 3, base[1] - 3, base[0] + 3, base[1] + 3],
                  fill=esc_pele)
        # unha clara na ponta
        d.ellipse([ponta[0] - 3, ponta[1] - 3, ponta[0] + 3, ponta[1] + 3],
                  fill=_clarear(pele, 1.25))

    def _polegar():
        a = math.radians(ang - 55 * lado)
        uu = (math.sin(a), math.cos(a))
        base_p = (cx - v[0] * 13 * lado, cy - v[1] * 13 * lado)
        ponta_p = (base_p[0] + uu[0] * 18, base_p[1] + uu[1] * 18)
        _dedo(base_p, ponta_p, larg=7)

    if estado == "aberta":
        _palma()
        # 4 dedos (cápsulas com contorno, leque aberto) — offsets mais
        # juntos e comprimentos mais curtos que antes: o leque largo
        # com dedos longos e finos era o "ancinho" do render.
        for off, comp, fan in ((-11, 18, -10), (-4, 21, -3), (4, 20, 3),
                               (11, 16, 10)):
            a = math.radians(ang + fan)
            uu = (math.sin(a), math.cos(a))
            base = (cx + uu[0] * 14 + v[0] * off, cy + uu[1] * 14 + v[1] * off)
            ponta = (base[0] + uu[0] * comp, base[1] + uu[1] * comp)
            _dedo(base, ponta)
        _polegar()
    elif estado == "segurando":
        _palma()
        # dedos enrolados: 3 linhas curvas na frente do punho
        for k, off_u in enumerate((4, 11, 18)):
            p0 = (cx + u[0] * off_u - v[0] * 13, cy + u[1] * off_u - v[1] * 13)
            p1 = (cx + u[0] * (off_u + 3) + v[0] * 13, cy + u[1] * (off_u + 3) + v[1] * 13)
            d.line([p0, p1], fill=TRAÇO, width=3)
            # junta de cada dedo enrolado (bolinha escura na ponta)
            d.ellipse([p1[0] - 3, p1[1] - 3, p1[0] + 3, p1[1] + 3], fill=esc_pele)
        # fenda por onde passa a alça/cabo
        _elipse_rot(d, cx + u[0] * 8, cy + u[1] * 8, 6, 9, ang,
                    fill=(45, 28, 20, 255))
        # polegar por cima, fechando o punho
        a = math.radians(ang - 70 * lado)
        uu = (math.sin(a), math.cos(a))
        base_p = (cx - v[0] * 13 * lado, cy - v[1] * 13 * lado)
        ponta_p = (base_p[0] + uu[0] * 16 + v[0] * 10 * lado,
                   base_p[1] + uu[1] * 16 + v[1] * 10 * lado)
        _dedo(base_p, ponta_p, larg=6)
    else:  # fechada: punho com juntas marcadas
        _palma()
        # juntas dos 4 dedos: bolinhas ao longo da borda superior
        for k, off_u in enumerate((2, 8, 14, 20)):
            jx = cx + u[0] * off_u - v[0] * (8 - k * 2)
            jy = cy + u[1] * off_u - v[1] * (8 - k * 2)
            d.ellipse([jx - 5, jy - 5, jx + 5, jy + 5], fill=pele,
                      outline=TRAÇO, width=2)
            d.ellipse([jx - 2, jy - 3, jx + 2, jy + 1], fill=luz_pele)
        for off_u in (6, 12, 18):
            p0 = (cx + u[0] * off_u - v[0] * 10, cy + u[1] * off_u - v[1] * 10)
            p1 = (cx + u[0] * off_u + v[0] * 10, cy + u[1] * off_u + v[1] * 10)
            d.line([p0, p1], fill=esc_pele, width=3)
        a = math.radians(ang - 60 * lado)
        uu = (math.sin(a), math.cos(a))
        base_p = (cx - v[0] * 13 * lado, cy - v[1] * 13 * lado)
        ponta_p = (base_p[0] + uu[0] * 14 + v[0] * 9 * lado,
                   base_p[1] + uu[1] * 14 + v[1] * 9 * lado)
        _dedo(base_p, ponta_p, larg=6)
    return (cx, cy)


def _ferimento_braco(d: ImageDraw.ImageDraw, punho, u, dano: int) -> None:
    """Hematomas no antebraço (roxo) que acompanham o nível de dano."""
    if dano <= 0:
        return
    roxo = (96, 60, 120, 255)
    meio = _avancar(punho, u, -60)
    _elipse_rot(d, meio[0], meio[1], 20, 12, math.degrees(math.atan2(u[0], u[1])),
                fill=roxo)
    if dano >= 2:
        meio2 = _avancar(punho, u, -95)
        _elipse_rot(d, meio2[0], meio2[1], 14, 9,
                    math.degrees(math.atan2(u[0], u[1])), fill=roxo)


def _sapato_v3(d: ImageDraw.ImageDraw, pe, facing: int, sapato: str,
               vista: str = "frente") -> None:
    """Sapato próprio no tornozelo (pe). A ponta aponta para o lado do
    facing (frente/lado) ou é vista por trás (costas: calcanhar).

    Desenho v4: sola contrastante + faixa de brilho no peito do pé +
    sombra de oclusão sob o tornozelo + detalhes próprios (cadarço no
    social, salto com sombra, laço da sapatilha com sombra)."""
    px, py = pe
    dx = 22 * facing
    if vista == "costas":
        # calcanhar: retângulo arredondado + sola
        cor_tras = {"bico": "#1F1A16", "salto": "#2E7D4F",
                    "sapatilha": "#F2F2F2"}[sapato]
        d.rounded_rectangle([px - 18, py - 8, px + 18, py + 16], radius=10,
                            fill=_hx(cor_tras), outline=TRAÇO, width=3)
        d.rounded_rectangle([px - 18, py + 8, px + 18, py + 16], radius=6,
                            fill=_escurecer(_hx(cor_tras), 0.65))
        d.line([(px - 18, py + 10), (px + 18, py + 10)], fill=TRAÇO, width=3)
        return
    if sapato == "bico":  # Rafael: sapato social de bico fino
        d.polygon([(px - 20, py - 8), (px + 16, py - 10), (px + 16 + dx, py - 2),
                   (px + 34 + dx, py + 8), (px + 8 + dx, py + 16),
                   (px - 20, py + 16)], fill=_hx("#1F1A16"), outline=TRAÇO, width=3)
        # sola + brilho no peito do pé + cadarço (3 linhas)
        d.polygon([(px - 20, py + 10), (px + 8 + dx, py + 10),
                   (px + 8 + dx, py + 16), (px - 20, py + 16)],
                  fill=_escurecer(_hx("#1F1A16"), 0.55))
        d.line([(px - 20, py + 10), (px + 8 + dx, py + 10)], fill=TRAÇO, width=3)
        d.line([(px - 2, py - 6), (px + 12, py - 2)], fill=(110, 100, 92, 255), width=4)
        for lx in (0, 6, 12):
            d.line([(px - 2 + lx, py - 8), (px + 4 + lx, py + 2)],
                   fill=(90, 80, 75, 255), width=2)
    elif sapato == "salto":  # Dona Célia: salto baixo
        d.rounded_rectangle([px - 20, py - 10, px + 20 + dx, py + 14], radius=10,
                            fill=_hx("#2E7D4F"), outline=TRAÇO, width=3)
        # sola + brilho + tira do peito do pé
        d.rounded_rectangle([px - 20, py + 8, px + 20 + dx, py + 14], radius=5,
                            fill=_escurecer(_hx("#2E7D4F"), 0.6))
        d.line([(px - 20, py + 8), (px + 20 + dx, py + 8)], fill=TRAÇO, width=3)
        d.line([(px - 8, py - 6), (px + 8 + dx, py - 4)], fill=_clarear(_hx("#2E7D4F"), 1.25), width=4)
        d.polygon([(px - 4 * facing, py + 12), (px + 10 * facing, py + 12),
                   (px + 8 * facing, py + 34), (px - 6 * facing, py + 34)],
                  fill=_hx("#2E7D4F"), outline=TRAÇO, width=3)
        d.polygon([(px - 4 * facing, py + 12), (px + 10 * facing, py + 12),
                   (px + 9 * facing, py + 20), (px - 5 * facing, py + 20)],
                  fill=_escurecer(_hx("#2E7D4F"), 0.65))
    else:  # Luna: sapatilha branca com lacinho
        d.rounded_rectangle([px - 22, py - 10, px + 26 + dx, py + 16], radius=12,
                            fill=_hx("#F2F2F2"), outline=TRAÇO, width=3)
        # sola + brilho + lacinho com sombra
        d.rounded_rectangle([px - 22, py + 8, px + 26 + dx, py + 16], radius=6,
                            fill=_escurecer(_hx("#F2F2F2"), 0.78))
        d.line([(px - 20, py + 8), (px + 22 + dx, py + 8)], fill=TRAÇO, width=3)
        d.ellipse([px + 6 * facing - 6, py - 6, px + 6 * facing + 6, py + 4],
                  fill=_hx("#3A6EA5"), outline=TRAÇO, width=2)
        d.ellipse([px + 6 * facing - 6, py - 6, px + 6 * facing + 6, py - 1],
                  fill=_clarear(_hx("#3A6EA5"), 1.25))
        d.line([(px - 10, py - 6), (px + 10 + dx, py - 4)],
               fill=_clarear(_hx("#F2F2F2"), 1.05), width=3)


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
# Dano progressivo (0–3) — hematomas, inchaço, cortes e sangue (rosto v3).
# ---------------------------------------------------------------------------
def _ferimento_rosto_v3(d: ImageDraw.ImageDraw, dano: int, estilo: str) -> None:
    """Ferimentos no rosto, nas coordenadas de LAYOUT_V3[estilo]['rosto']."""
    rosto = LAYOUT_V3[estilo]["rosto"]
    cx, cy = rosto["cx"], rosto["cy"]
    olho_e, olho_d = rosto["olho_e"], rosto["olho_d"]
    nariz = rosto["nariz"]
    boca = rosto["boca"]
    roxo = (96, 60, 120, 255)
    sangue = (138, 22, 22, 255)
    if dano >= 1:
        # hematoma na bochecha esquerda
        _elipse_rot(d, cx - 38, cy + 32, 18, 11, -15, fill=roxo)
        _elipse_rot(d, cx - 38, cy + 32, 11, 6, -15, fill=(120, 80, 140, 255))
    if dano >= 2:
        # olho roxo direito (anel + pálpebra inchada)
        _elipse_rot(d, olho_d[0], olho_d[1], 30, 32, 0, outline=roxo, width=7)
        d.arc([olho_d[0] - 30, olho_d[1] - 32, olho_d[0] + 30, olho_d[1] + 32],
              180, 360, fill=roxo, width=6)
        # nariz sangrando
        d.ellipse([nariz[0] - 4, nariz[1] + 4, nariz[0] + 4, nariz[1] + 14],
                  fill=sangue)
        d.line([(nariz[0], nariz[1] + 12), (nariz[0], nariz[1] + 24)],
               fill=sangue, width=4)
        d.ellipse([nariz[0] - 3, nariz[1] + 22, nariz[0] + 3, nariz[1] + 28],
                  fill=sangue)
        # corte na sobrancelha esquerda
        d.line([(olho_e[0] - 16, olho_e[1] - 34), (olho_e[0] + 6, olho_e[1] - 26)],
               fill=sangue, width=4)
        d.ellipse([olho_e[0] + 2, olho_e[1] - 28, olho_e[0] + 10, olho_e[1] - 20],
                  fill=sangue)
    if dano >= 3:
        # olho roxo esquerdo também + inchaço da bochecha
        _elipse_rot(d, olho_e[0], olho_e[1], 30, 32, 0, outline=roxo, width=7)
        _elipse_rot(d, cx - 38, cy + 32, 22, 14, -15, fill=(240, 200, 160, 255),
                    outline=_escurecer((240, 200, 160, 255), 0.8), width=3)
        # corte no lábio + testa
        d.line([(boca[0] - 16, boca[1] - 4), (boca[0] - 2, boca[1] + 4)],
               fill=sangue, width=4)
        d.ellipse([boca[0] - 4, boca[1] + 2, boca[0] + 4, boca[1] + 10],
                  fill=sangue)
        d.line([(cx - 18, cy - 44), (cx + 2, cy - 36)], fill=sangue, width=4)
        d.ellipse([cx - 2, cy - 38, cx + 6, cy - 30], fill=sangue)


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
# Classe Chibi — v1 intacta para os outros 4 canais; v3 para o trio.
# (O nome da classe é API pública: render.py e o piloto instanciam Chibi.)
# ---------------------------------------------------------------------------
_COMPOSICAO_CACHE: dict = {}
"""Cache de quadros já compostos por ``Chibi.compor()`` (memoização).

Medido: ``compor()`` custa ~23-29 ms por quadro e personagem. Poses
estáticas (olhar) e trechos de fala repetem os mesmos parâmetros
quantizados, então o quadro composto é reutilizado em vez de redesenhar
braços, pernas e cabeça. A chave quantiza os ângulos a 2° e o bob a 1 px
(desvio visual ≤ 1° / 0,5 px, invisível) e inclui TODOS os parâmetros
que afetam o desenho + a identidade do personagem (id + spec). Limitado
a 24 entradas (~38 MB) e compartilhado entre cenas — o mesmo personagem
em cenas diferentes reaproveita o cache. A imagem devolvida NUNCA é
mutada pelos chamadores (só paste/crop/resize/save), então devolver a
imagem em cache é seguro; as âncoras (``ultimas_ancoras``/``_ultima_mao``/
``_ultimo_tamanho``) são restauradas junto com ela.
"""
_COMPOSICAO_CACHE_MAX = 24


class Chibi:
    """Personagem anime/chibi por partes, com cache de partes pré-renderizadas."""

    LARG, ALT = 400, 1000  # canvas canônico v1 (pés em y=1000, centro x=200)

    def __init__(self, personagem_id: str, variante: str = ""):
        spec = dict(ELENCO_VISUAL[personagem_id])
        if variante and spec.get("variantes", {}).get(variante):
            spec.update(spec["variantes"][variante])
        self.id = personagem_id
        self.spec = spec
        # impressão digital do spec (id + variante): a chave do cache de
        # composição — dois Chibi do mesmo personagem/variante desenham
        # igual e compartilham o cache mesmo sendo instâncias diferentes.
        self._spec_key = tuple(sorted((k, repr(v)) for k, v in spec.items()))
        self.v3 = bool(spec.get("rig_v3"))
        self.v2 = self.v3  # alias de compatibilidade (o rig v2 virou v3)
        self.seed = _seed_personagem(personagem_id)
        self.pele = _hx(spec["pele"])
        self.cabelo = _hx(spec["cabelo"])
        self.roupa = _hx(spec["roupa"])
        self.calca = _hx(spec["calca"])
        self._cache: dict[str, Image.Image] = {}
        self._base_sem_bracos: Image.Image | None = None
        self._saia: Image.Image | None = None
        self.layout: dict = LAYOUT_V3.get(personagem_id, {}) if self.v3 else {}
        self.LARG = int(self.layout.get("larg", 400)) if self.v3 else 400
        self.ALT = int(self.layout.get("alt", 1000)) if self.v3 else 1000
        # Âncoras da última composição, em coordenadas da imagem devolvida:
        # {"mao_f": (x, y, ang_graus), "mao_t": (x, y, ang_graus),
        #  "peito": (x, y, 0), "cabeca_topo": (x, y, 0)}.
        # (x, y) = centro da palma; ang = direção do antebraço (0 = para
        # baixo, 90 = para frente). O objeto segurado se prende aí.
        self.ultimas_ancoras: dict[str, tuple[float, float, float]] = {
            "mao_f": (0.0, 0.0, 0.0), "mao_t": (0.0, 0.0, 0.0),
            "peito": (0.0, 0.0, 0.0), "cabeca_topo": (0.0, 0.0, 0.0)}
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
            if self.spec.get("estampa") == "floral":
                # Vestido floral (só quem tem estampa "floral" — Dona
                # Eulália): flores pequenas claras com miolo escuro
                # sobre o vestido. Nenhum outro personagem tem a flag.
                for fx, fy in ((90, 180), (200, 200), (140, 250),
                               (210, 290), (95, 300)):
                    for ang in range(0, 360, 72):
                        a = math.radians(ang)
                        px, py = fx + 7 * math.cos(a), fy + 7 * math.sin(a)
                        d.ellipse([px - 4, py - 4, px + 4, py + 4],
                                  fill=_hx("#F2E8D5"))
                    d.ellipse([fx - 3, fy - 3, fx + 3, fy + 3],
                              fill=_hx("#7A1F2B"))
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
        if not self.v3:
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
        # --- v3 ---
        variante_roupa = "presidencia" if self.spec.get("roupa_tipo") == "terno" \
            and self.id == "luna" and self.spec["roupa"] == "#1F2A44" else ""
        tam_cab = tuple(self.layout["cabeca_tam"])
        for vista in ("frente", "lado", "costas"):
            self._cache[f"cabeca_{vista}"] = _cabeca_base_v3(
                self.id, self.pele, self.cabelo, variante_roupa, vista)
        self._cache["cabelo_tras"] = _cabelo_tras_v3(self.id, self.cabelo, tam_cab, "frente")
        self._cache["cabelo_tras_lado"] = _cabelo_tras_v3(self.id, self.cabelo, tam_cab, "lado")
        self._cache["cabelo_costas"] = _cabelo_costas_longo(self.id, self.cabelo)
        for vista in ("frente", "lado", "costas"):
            torso, saia = _torso_v3(self.id, self.roupa, self.spec["roupa_tipo"],
                                    self.spec.get("acessorio", ""),
                                    tuple(self.layout["torso_tam"]), vista)
            self._cache[f"torso_{vista}"] = torso
            if vista == "frente":
                self._saia = saia
        for v in ("aberto", "fechado", "arco", "caido", "arregalado", "bravo"):
            self._cache[f"olhos3_{v}"] = _olhos3(self.id, v, tam_cab)
        for v in ("normal", "levantada", "franzida"):
            self._cache[f"sobr3_{v}"] = _sobr3(self.id, v, tam_cab)
        for v in ("neutra", "sorriso", "sorriso_aberto", "o_peq", "o_grande",
                  "reta", "choro", "dentes"):
            self._cache[f"boca3_{v}"] = _boca3(self.id, v, tam_cab)

    # -- cabeça -------------------------------------------------------------
    def cabeca(self, expressao: str, boca_estado: int, piscar: bool,
               falando: bool = False, dano: int = 0, vista: str = "frente",
               olhar_dx: float = 0.0, variacao: int = 0,
               boca_fonema: str | None = None) -> Image.Image:
        """Compõe a cabeça com olhos/boca/sobrancelha da expressão.

        boca_estado: 0 fechada, 1 meio, 2 aberta (só vale quando falando).
        dano: 0–3, ferimentos progressivos (só v3). vista: "frente" |
        "lado" (perfil) | "costas" (só cabelo). olhar_dx (-1..1) desloca
        a íris: o personagem olha para o lado sem mexer a cabeça.
        variacao (0–3, só v3/frente): microexpressão — a mesma emoção
        com sobrancelha/boca/olhos levemente diferentes (nunca a mesma
        cara estática). boca_fonema: forma de boca por fonema (ex.:
        "a_grande", "bico", "sussurro") — quando falando, substitui o
        envelope; use boca_em() para calcular a forma no instante t."""
        if not self.v3:
            olhos_v, boca_v, sobr_v = EXPRESSOES.get(expressao, EXPRESSOES["neutro"])
            if falando:
                boca_v = BOCA_FALA[max(0, min(2, boca_estado))]
            if piscar:
                olhos_v = "fechado"
            img = self._cache["cabeca"].copy()
            img.paste(self._cache[f"sobr_{sobr_v}"], (70, 108), self._cache[f"sobr_{sobr_v}"])
            img.paste(self._cache[f"olhos_{olhos_v}"], (70, 142), self._cache[f"olhos_{olhos_v}"])
            img.paste(self._cache[f"boca_{boca_v}"], (120, 232), self._cache[f"boca_{boca_v}"])
            if self.spec.get("oculos"):
                # Óculos de armação fina (só quem tem "oculos": True no
                # spec — Dona Eulália): dois arcos sobre os olhos +
                # ponte + hastes até as orelhas. Os centros dos olhos
                # são (125, 177) e (235, 177) — a armação é desenhada
                # DEPOIS dos olhos, por cima deles, como óculos de
                # verdade. Nenhum outro personagem tem a flag: zero
                # efeito nos 11 existentes.
                d = ImageDraw.Draw(img)
                for gx in (125, 235):
                    d.ellipse([gx - 30, 147, gx + 30, 207], outline=TRAÇO, width=4)
                d.line([(155, 177), (205, 177)], fill=TRAÇO, width=4)
                d.line([(95, 177), (52, 168)], fill=TRAÇO, width=3)
                d.line([(265, 177), (308, 168)], fill=TRAÇO, width=3)
            if expressao in ("choro", "triste"):
                d = ImageDraw.Draw(img)
                for x in (92, 268):
                    d.ellipse([x - 7, 205, x + 7, 228], fill=(120, 180, 255, 220))
            if expressao in ("medo", "surpreso", "surpresa"):
                d = ImageDraw.Draw(img)
                d.ellipse([300, 90, 322, 118], fill=(140, 200, 255, 230))  # gota de suor
            return img
        # --- v3 ---
        if vista == "costas":
            return self._cache["cabeca_costas"].copy()
        rosto = self.layout["rosto"]
        if vista == "lado":
            img = self._cache["cabeca_lado"].copy()
            d = ImageDraw.Draw(img)
            olhos_v, boca_v, sobr_v = EXPRESSOES_V3.get(expressao, EXPRESSOES_V3["neutro"])
            if falando:
                boca_v = BOCA_FALA_V3[max(0, min(2, boca_estado))]
            if piscar:
                olhos_v = "fechado"
            # olho de perfil (um só, do lado da frente)
            ex, ey = rosto["cx"] + rosto["rx"] * 0.35, rosto["cy"] - 2
            p = OLHOS_ESTILO_V3[self.id]
            if olhos_v == "fechado":
                d.arc([ex - 15, ey - 6, ex + 15, ey + 16], 10, 170, fill=TRAÇO, width=4)
            elif olhos_v == "arco":
                d.arc([ex - 15, ey - 14, ex + 15, ey + 14], 180, 360, fill=TRAÇO, width=4)
            else:
                esc = 1.15 if olhos_v == "arregalado" else 1.0
                rx, ry = int(12 * esc), int(16 * esc)
                d.ellipse([ex - rx, ey - ry, ex + rx, ey + ry], fill=BRANCO,
                          outline=TRAÇO, width=3)
                ri = 8
                # íris com anel escuro + metade inferior clara + sombra no topo
                d.ellipse([ex - ri, ey - ri, ex + ri, ey + ri], fill=p["cor_iris"])
                d.ellipse([ex - ri, ey - ri, ex + ri, ey + ri],
                          outline=_escurecer(p["cor_iris"], 0.45), width=2)
                d.pieslice([ex - ri + 1, ey - ri + 1, ex + ri - 1, ey + ri - 1],
                           0, 180, fill=_clarear(p["cor_iris"], 1.35))
                d.pieslice([ex - ri, ey - ri, ex + ri, ey + ri], 180, 360,
                           fill=_escurecer(p["cor_iris"], 0.5))
                d.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=(15, 10, 8, 255))
                d.ellipse([ex - 5, ey - 7, ex + 1, ey - 1], fill=BRANCO)
                d.ellipse([ex + 3, ey + 3, ex + 6, ey + 6], fill=BRANCO)
                # cílio superior grosso + flick para frente
                d.arc([ex - rx, ey - ry, ex + rx, ey + ry], 200, 340, fill=TRAÇO, width=5)
                d.line([(ex + rx, ey - ry * 0.5), (ex + rx + 9, ey - ry * 0.85)],
                       fill=TRAÇO, width=3)
                if olhos_v == "caido":
                    d.pieslice([ex - rx, ey - ry, ex + rx, ey + ry], 180, 360, fill=self.pele)
                    d.arc([ex - rx, ey - ry, ex + rx, ey + ry], 180, 360, fill=TRAÇO, width=4)
                elif olhos_v == "bravo":
                    d.polygon([(ex - rx - 2, ey - ry), (ex + rx + 2, ey - ry - 4),
                               (ex + rx + 2, ey - ry + 8), (ex - rx - 2, ey - ry + 14)],
                              fill=self.pele)
                    d.line([(ex - rx, ey - ry + 12), (ex + rx, ey - ry + 4)],
                           fill=TRAÇO, width=4)
            # sobrancelha de perfil (forma afunilada, não traço fino)
            if sobr_v == "franzida":
                d.polygon([(ex - 16, ey - 28), (ex + 16, ey - 18), (ex + 14, ey - 12),
                           (ex - 14, ey - 20)], fill=TRAÇO)
            elif sobr_v == "levantada":
                d.arc([ex - 16, ey - 34, ex + 16, ey - 12], 200, 340, fill=TRAÇO, width=6)
            else:
                d.polygon([(ex - 16, ey - 24), (ex + 16, ey - 24), (ex + 14, ey - 18),
                           (ex - 14, ey - 18)], fill=TRAÇO)
            # boca de perfil (na ponta dos lábios) — formas de fonema
            # caem no desenho mais próximo do perfil
            if boca_v in ("a_grande", "suspiro"):
                boca_v = "o_grande"
            elif boca_v in ("sussurro", "bico"):
                boca_v = "o_peq"
            elif boca_v in ("dentes_abertos", "dentes_inf"):
                boca_v = "dentes"
            elif boca_v == "sorriso_estreito":
                boca_v = "sorriso"
            elif boca_v == "hesitacao":
                boca_v = "neutra"
            bx, by = rosto["cx"] + rosto["rx"] * 0.62, rosto["cy"] + rosto["ry"] * 0.45
            if boca_v in ("o_peq", "o_grande"):
                r = 6 if boca_v == "o_peq" else 9
                d.ellipse([bx - r, by - r, bx + r, by + r],
                          fill=(110, 22, 22, 255), outline=TRAÇO, width=3)
            elif boca_v == "choro":
                d.arc([bx - 10, by - 2, bx + 10, by + 16], 180, 360, fill=TRAÇO, width=4)
            elif boca_v in ("sorriso", "sorriso_aberto"):
                d.arc([bx - 10, by - 10, bx + 10, by + 10], 0, 180, fill=TRAÇO, width=4)
            elif boca_v == "dentes":
                d.rounded_rectangle([bx - 10, by - 6, bx + 10, by + 6], radius=3,
                                    fill=BRANCO, outline=TRAÇO, width=3)
            elif boca_v == "reta":
                d.line([(bx - 10, by), (bx + 10, by)], fill=TRAÇO, width=4)
            else:
                d.arc([bx - 8, by - 8, bx + 8, by + 8], 0, 180, fill=TRAÇO, width=3)
            if expressao in ("choro", "triste", "dor"):
                d.ellipse([ex - 5, ey + 22, ex + 5, ey + 40], fill=(120, 180, 255, 220))
            if expressao in ("medo", "surpreso", "surpresa", "dor"):
                d.ellipse([ex + 22, ey - 34, ex + 34, ey - 16], fill=(140, 200, 255, 230))
            return img
        # --- v3 frente ---
        olhos_v, boca_v, sobr_v = EXPRESSOES_V3.get(expressao, EXPRESSOES_V3["neutro"])
        if falando:
            boca_v = BOCA_FALA_V3[max(0, min(2, boca_estado))]
            if boca_fonema:
                boca_v = boca_fonema  # fonema manda sobre o envelope
        if piscar:
            olhos_v = "fechado"
        img = self._cache["cabeca_frente"].copy()
        d = ImageDraw.Draw(img)
        tam_cab = tuple(self.layout["cabeca_tam"])
        olho_esc, sobr_tilt, boca_esc = _variacao_delta(expressao, variacao)
        if variacao or boca_fonema or olhar_dx:
            # microexpressão / fonema: camadas frescas, não o cache
            sobr_img = _sobr3(self.id, sobr_v, tam_cab, tilt=sobr_tilt)
            img.paste(sobr_img, (0, 0), sobr_img)
            olhos_img = _olhos3(self.id, olhos_v, tam_cab, olhar_dx=olhar_dx,
                                olho_escala=olho_esc)
            img.paste(olhos_img, (0, 0), olhos_img)
            boca_img = _boca3(self.id, boca_v, tam_cab, escala=boca_esc)
            img.paste(boca_img, (0, 0), boca_img)
        else:
            img.paste(self._cache[f"sobr3_{sobr_v}"], (0, 0), self._cache[f"sobr3_{sobr_v}"])
            img.paste(self._cache[f"olhos3_{olhos_v}"], (0, 0),
                      self._cache[f"olhos3_{olhos_v}"])
            img.paste(self._cache[f"boca3_{boca_v}"], (0, 0), self._cache[f"boca3_{boca_v}"])
        if dano > 0:
            _ferimento_rosto_v3(d, max(0, min(3, int(dano))), self.id)
        if expressao in ("choro", "triste", "dor"):
            for (ox, oy) in (rosto["olho_e"], rosto["olho_d"]):
                d.ellipse([ox - 6, oy + 26, ox + 6, oy + 44], fill=(120, 180, 255, 220))
                d.line([(ox, oy + 42), (ox, oy + 56)], fill=(120, 180, 255, 220), width=4)
        if expressao in ("medo", "surpreso", "surpresa", "dor"):
            d.ellipse([rosto["cx"] + rosto["rx"] - 6, rosto["cy"] - 48,
                       rosto["cx"] + rosto["rx"] + 6, rosto["cy"] - 32],
                      fill=(140, 200, 255, 230))  # gota de suor (têmpora)
            d.line([(rosto["cx"] + rosto["rx"], rosto["cy"] - 34),
                    (rosto["cx"] + rosto["rx"], rosto["cy"] - 24)],
                   fill=(140, 200, 255, 230), width=2)
        return img

    # -- braços/pernas v3 -----------------------------------------------------
    def _braco_v3(self, d, ombro, angulo: float, cotovelo: float, estado_mao: str,
                  escuro: bool, lado: int) -> tuple[tuple, tuple]:
        """Braço v3: manga afunilada até o cotovelo, antebraço, mão com
        dedos. Devolve (punho, direção_do_antebraço, palma).

        Desenho v4: cotovelo com volume (bola sombreada), dobras de
        tecido na manga, punho da camisa/relógio/pulseira com sombra."""
        lay = self.layout
        u = _dir(angulo)
        cot = _avancar(ombro, u, lay["braco_sup"])
        u2 = _dir(angulo + cotovelo)
        punho = _avancar(cot, u2, lay["braco_ant"])
        cor_manga = _escurecer(self.roupa, 0.72) if escuro else self.roupa
        # ombro arredondado (deltóide): o braço nasce redondo do tronco,
        # não como um tubo cortado reto (no v4.0 o ombro era quadrado).
        # Raio 16 (era 19): a bola de 19 px lia como uma dragonas
        # separada do tronco no render de corpo inteiro.
        _bola_articulacao(d, ombro, 16, cor_manga)
        _membro(d, ombro, cot, 38, 30, cor_manga)
        # dobras de tecido na manga (formas de sombra diagonais)
        meio_manga = _avancar(ombro, u, lay["braco_sup"] * 0.55)
        _dobras(d, _escurecer(cor_manga, 0.66),
                [[(meio_manga[0] - u[1] * 12, meio_manga[1] + u[0] * 12),
                  (meio_manga[0] - u[1] * 4, meio_manga[1] + u[0] * 4)]],
                largura=8)
        _bola_articulacao(d, cot, 13, cor_manga)
        cor_ant = self.pele if lay["antebraco"] == "pele" else cor_manga
        _membro(d, cot, punho, 28, 22, cor_ant)
        # punho da camisa / relógio / pulseira
        if self.id == "luna" and lay["antebraco"] == "manga":
            c = _avancar(cot, u2, lay["braco_ant"] - 12)
            _elipse_rot(d, c[0], c[1], 15, 7,
                        math.degrees(math.atan2(u2[0], u2[1])),
                        fill=_hx("#F2F2F2"), outline=TRAÇO, width=3)
            _elipse_rot(d, c[0] + u2[0] * 3, c[1] + u2[1] * 3, 12, 4,
                        math.degrees(math.atan2(u2[0], u2[1])),
                        fill=_escurecer(_hx("#F2F2F2"), 0.8))
        elif self.id == "rafael" and lay.get("relogio") and lado == 1:
            c = _avancar(cot, u2, lay["braco_ant"] - 12)
            _elipse_rot(d, c[0], c[1], 16, 7,
                        math.degrees(math.atan2(u2[0], u2[1])),
                        fill=_hx("#D8A93B"), outline=TRAÇO, width=3)
            _elipse_rot(d, c[0], c[1], 7, 4,
                        math.degrees(math.atan2(u2[0], u2[1])),
                        fill=(255, 255, 255, 255), outline=TRAÇO, width=2)
        elif self.id == "dona_celia" and lay.get("pulseira") and lado == 1:
            c = _avancar(cot, u2, lay["braco_ant"] - 12)
            _elipse_rot(d, c[0], c[1], 16, 7,
                        math.degrees(math.atan2(u2[0], u2[1])),
                        fill=_hx("#F2E8D5"), outline=TRAÇO, width=3)
            _elipse_rot(d, c[0], c[1], 12, 4,
                        math.degrees(math.atan2(u2[0], u2[1])),
                        fill=_escurecer(_hx("#F2E8D5"), 0.8))
        palma = _desenhar_mao_v3(d, punho, u2, estado_mao, self.pele, lado=lado)
        return punho, u2, palma

    def _perna_v3(self, d, quadril, angulo: float, joelho: float,
                  escuro: bool, facing: int, vista: str = "frente") -> tuple:
        """Perna v3: coxa + canela afuniladas (joelho) + sapato próprio.

        Desenho v4: coxa com bojo, joelho com volume (bola sombreada),
        canela com bojo de panturrilha, sombra de oclusão no tornozelo.
        Larguras 48/36 (coxa) e 34/24 (canela): eram 44/34 e 32/22 e a
        perna lia como palito ao lado do torso largo."""
        lay = self.layout
        u = _dir(angulo)
        joe = _avancar(quadril, u, lay["perna_coxa"])
        u2 = _dir(angulo + joelho)
        pe = _avancar(joe, u2, lay["perna_canela"])
        if lay["perna_cor"] == "pele":
            cor = _escurecer(self.pele, 0.92) if escuro else self.pele
        else:
            cor = _escurecer(self.calca, 0.72) if escuro else self.calca
        _membro(d, quadril, joe, 48, 36, cor, bulge=0.2)
        _bola_articulacao(d, joe, 14, cor)
        _membro(d, joe, pe, 34, 24, cor, bulge=0.18)
        # sombra de oclusão no tornozelo (a perna some dentro do sapato)
        d.ellipse([pe[0] - 12, pe[1] - 10, pe[0] + 12, pe[1] + 4],
                  fill=_escurecer(cor, 0.7))
        _sapato_v3(d, pe, facing, lay["sapato"], vista)
        return pe

    # -- âncoras ---------------------------------------------------------------
    def ancoras(self, braco_f: float = 0.0, braco_t: float = 0.0,
                cotovelo_f: float = 0.0, cotovelo_t: float = 0.0
                ) -> dict[str, tuple[float, float, float]]:
        """Posição da palma em coordenadas do canvas do personagem (sem
        squash/escala/flip), para planejar onde prender um objeto sem
        renderizar: {"mao_f": (x, y, ang), "mao_t": (x, y, ang),
        "peito": (x, y, 0), "cabeca_topo": (x, y, 0)}."""
        if not self.v3:
            out = {}
            for qual, ombro, ang in (("mao_f", (275, 380), braco_f),
                                     ("mao_t", (125, 380), braco_t)):
                u = _dir(ang)
                punho = _avancar(ombro, u, 285)
                palma = _avancar(punho, u, 20)
                out[qual] = (palma[0], palma[1], ang)
            out["peito"] = (200.0, 480.0, 0.0)
            out["cabeca_topo"] = (200.0, 20.0, 0.0)
            return out
        out = {}
        for qual, ombro, ang, cot in (("mao_f", self.layout["ombro_f"], braco_f, cotovelo_f),
                                      ("mao_t", self.layout["ombro_t"], braco_t, cotovelo_t)):
            u = _dir(ang)
            cot_p = _avancar(ombro, u, self.layout["braco_sup"])
            u2 = _dir(ang + cot)
            punho = _avancar(cot_p, u2, self.layout["braco_ant"])
            palma = _avancar(punho, u2, 16)
            out[qual] = (palma[0], palma[1], ang + cot)
        tx, ty = self.layout["torso_xy"]
        tw, th = self.layout["torso_tam"]
        out["peito"] = (tx + tw / 2.0, ty + th * 0.30, 0.0)
        hx, hy = self.layout["cabeca_xy"]
        out["cabeca_topo"] = (hx + self.layout["rosto"]["cx"], hy + 4.0, 0.0)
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
        if self.v3:
            _desenhar_mao_v3(d, punho, u, estado, self.pele, lado=lado)
        else:
            d.ellipse([punho[0] - 26, punho[1] - 26, punho[0] + 26, punho[1] + 26],
                      fill=self.pele, outline=TRAÇO, width=5)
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
               inclinacao: float = 0.0, dano: int = 0,
               vista: str = "frente", olhar_dx: float = 0.0,
               cabelo_dx: float = 0.0, cabelo_dy: float = 0.0,
               variacao: int = 0, boca_fonema: str | None = None,
               rotacao: float = 0.0) -> Image.Image:
        """Compõe o personagem inteiro no canvas (pés em y=ALT).

        Memoizada em ``_COMPOSICAO_CACHE`` (ver o comentário do cache):
        parâmetros quantizados repetidos devolvem o quadro já composto
        com as âncoras restauradas. O desenho de verdade está em
        ``_compor_desenhar``.
        """
        q2 = lambda v: round(float(v) / 2.0)  # ângulos: balde de 2°
        chave = (
            self.id, self._spec_key,
            expressao, int(boca_estado), bool(falando), bool(piscar),
            q2(braco_f), q2(braco_t), q2(cabeca_tilt), round(float(bob_y)),
            q2(perna_f), q2(perna_t), round(float(escala), 2), int(facing),
            q2(cotovelo_f), q2(cotovelo_t), q2(joelho_f), q2(joelho_t),
            mao_f, mao_t, round(float(squash_x), 2), round(float(squash_y), 2),
            q2(inclinacao), int(dano), vista, round(float(olhar_dx), 2),
            round(float(cabelo_dx)), round(float(cabelo_dy)),
            int(variacao), boca_fonema, q2(rotacao),
        )
        hit = _COMPOSICAO_CACHE.get(chave)
        if hit is not None:
            img, ancoras, maos, tamanho = hit
            self.ultimas_ancoras = ancoras
            self._ultima_mao = maos
            self._ultimo_tamanho = tamanho
            return img
        img = self._compor_desenhar(
            expressao=expressao, boca_estado=boca_estado, falando=falando,
            piscar=piscar, braco_f=braco_f, braco_t=braco_t,
            cabeca_tilt=cabeca_tilt, bob_y=bob_y, perna_f=perna_f,
            perna_t=perna_t, escala=escala, facing=facing,
            cotovelo_f=cotovelo_f, cotovelo_t=cotovelo_t,
            joelho_f=joelho_f, joelho_t=joelho_t, mao_f=mao_f, mao_t=mao_t,
            squash_x=squash_x, squash_y=squash_y, inclinacao=inclinacao,
            dano=dano, vista=vista, olhar_dx=olhar_dx, cabelo_dx=cabelo_dx,
            cabelo_dy=cabelo_dy, variacao=variacao, boca_fonema=boca_fonema,
            rotacao=rotacao)
        if len(_COMPOSICAO_CACHE) >= _COMPOSICAO_CACHE_MAX:
            _COMPOSICAO_CACHE.pop(next(iter(_COMPOSICAO_CACHE)))
        _COMPOSICAO_CACHE[chave] = (img, self.ultimas_ancoras,
                                    self._ultima_mao, self._ultimo_tamanho)
        return img

    def _compor_desenhar(self, *, expressao: str = "neutro", boca_estado: int = 0,
               falando: bool = False, piscar: bool = False,
               braco_f: float = 0.0, braco_t: float = 0.0,
               cabeca_tilt: float = 0.0, bob_y: float = 0.0,
               perna_f: float = 0.0, perna_t: float = 0.0,
               escala: float = 1.0, facing: int = 1,
               cotovelo_f: float = 0.0, cotovelo_t: float = 0.0,
               joelho_f: float = 0.0, joelho_t: float = 0.0,
               mao_f: str = "aberta", mao_t: str = "aberta",
               squash_x: float = 1.0, squash_y: float = 1.0,
               inclinacao: float = 0.0, dano: int = 0,
               vista: str = "frente", olhar_dx: float = 0.0,
               cabelo_dx: float = 0.0, cabelo_dy: float = 0.0,
               variacao: int = 0, boca_fonema: str | None = None,
               rotacao: float = 0.0) -> Image.Image:
        """Compõe o personagem inteiro no canvas (pés em y=ALT).

        Ângulos em graus a partir da vertical para baixo; positivo = para
        frente (direita, antes do flip). facing=-1 espelha (olha para a
        esquerda). Parâmetros novos (só valem no rig v3; no v1 são
        ignorados): cotovelo_f/t (dobra do cotovelo), joelho_f/t (dobra do
        joelho), mao_f/t ("aberta" | "fechada" | "segurando"),
        squash_x/squash_y (squash-and-stretch ao redor dos pés),
        inclinacao (inclina o corpo inteiro ao redor dos pés; ~80 = caído),
        dano (0–3, ferimentos progressivos no rosto e nos braços),
        vista ("frente" | "lado" | "costas" — lado/costas são para a folha
        de design, com pose neutra), olhar_dx (-1..1, direção do olhar),
        cabelo_dx/dy (movimento secundário do cabelo de trás),
        variacao (0–3, microexpressão — ver cabeca()), boca_fonema
        (forma de boca por fonema — ver cabeca()), rotacao (graus,
        corpo inteiro ao redor do centro: 90 = deitado, cabeça para a
        esquerda; 360 = giro completo — deitar/girar usam isso).
        As âncoras das mãos ficam em self.ultimas_ancoras."""
        if not self.v3:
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
            # v1 também devolve as âncoras (antes o ramo v1 nunca as
            # atualizava e camada_mao() quebrava com KeyError nos 4
            # personagens v1 — defeito pré-existente do v2, sem regressão
            # de desenho: só preenche o estado que faltava).
            pts = self.ancoras(braco_f, braco_t)
            maos = {
                "mao_f": (_avancar((275, 380), _dir(braco_f), 285),
                          _dir(braco_f), "aberta", 1),
                "mao_t": (_avancar((125, 380), _dir(braco_t), 285),
                          _dir(braco_t), "aberta", -1),
            }
            if escala != 1.0:
                for k in pts:
                    x, y, a = pts[k]
                    pts[k] = (x * escala, y * escala, a)
                for k in maos:
                    p, u, e, l = maos[k]
                    maos[k] = ((p[0] * escala, p[1] * escala), u, e, l)
            if facing < 0:
                W = img.size[0]
                for k in pts:
                    x, y, a = pts[k]
                    pts[k] = (W - 1 - x, y, -a)
                for k in maos:
                    p, u, e, l = maos[k]
                    maos[k] = ((W - 1 - p[0], p[1]), (-u[0], u[1]), e, -l)
            self.ultimas_ancoras = pts
            self._ultima_mao = maos
            self._ultimo_tamanho = img.size
            return img
        # --- v3 ---
        lay = self.layout
        dano = max(0, min(3, int(dano)))
        W, H = self.LARG, self.ALT
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        hx, hy = lay["cabeca_xy"]
        tx, ty = lay["torso_xy"]
        # cabelo de trás (atrás do torso; com movimento secundário)
        chave_cabelo = "cabelo_tras_lado" if vista == "lado" else "cabelo_tras"
        cab_tras = self._cache.get(chave_cabelo)
        if cab_tras is not None and vista != "costas":
            img.paste(cab_tras, (int(hx + cabelo_dx), int(hy + cabelo_dy)), cab_tras)
        # torso
        img.paste(self._cache[f"torso_{vista}"], (tx, ty), self._cache[f"torso_{vista}"])
        d = ImageDraw.Draw(img)
        # Pernas — frente: ângulos; lado: frente reta, trás recuada;
        # costas: retas (sapato visto por trás).
        if vista == "frente":
            self._perna_v3(d, lay["quadril_t"], perna_t, joelho_t, escuro=True,
                           facing=facing, vista=vista)
            self._perna_v3(d, lay["quadril_f"], perna_f, joelho_f, escuro=False,
                           facing=facing, vista=vista)
        elif vista == "lado":
            self._perna_v3(d, (lay["quadril_t"][0] - 26, lay["quadril_t"][1]),
                           -6.0, 4.0, escuro=True, facing=facing, vista=vista)
            self._perna_v3(d, lay["quadril_f"], 0.0, 0.0, escuro=False,
                           facing=facing, vista=vista)
        else:
            self._perna_v3(d, lay["quadril_t"], 0.0, 0.0, escuro=True,
                           facing=facing, vista=vista)
            self._perna_v3(d, lay["quadril_f"], 0.0, 0.0, escuro=False,
                           facing=facing, vista=vista)
        # Saia (Dona Célia) por cima das pernas.
        if self._saia is not None:
            img.paste(self._saia, (tx, ty + lay["torso_tam"][1] - 40), self._saia)
            d = ImageDraw.Draw(img)
        # Braços — frente: ângulos; lado: só o da frente, ao lado do corpo;
        # costas: os dois ao lado do corpo.
        if vista == "frente":
            punho_t, u_t, palma_t = self._braco_v3(d, lay["ombro_t"], braco_t, cotovelo_t,
                                                   mao_t, escuro=True, lado=-1)
            punho_f, u_f, palma_f = self._braco_v3(d, lay["ombro_f"], braco_f, cotovelo_f,
                                                   mao_f, escuro=False, lado=1)
        elif vista == "lado":
            # perfil: os braços pendem JUNTO ao tronco (na v3.0 eles
            # ficavam flutuando longe do corpo, nas posições de frente)
            cx_tronco = tx + lay["torso_tam"][0] // 2
            y_ombro = ty + 18
            punho_t, u_t, palma_t = self._braco_v3(d, (cx_tronco - 34, y_ombro),
                                                   -6.0, 0.0, "aberta",
                                                   escuro=True, lado=-1)
            punho_f, u_f, palma_f = self._braco_v3(d, (cx_tronco + 34, y_ombro),
                                                   6.0, 0.0, "aberta",
                                                   escuro=False, lado=1)
        else:
            punho_t, u_t, palma_t = self._braco_v3(d, lay["ombro_t"], 0.0, 0.0,
                                                   "aberta", escuro=True, lado=-1)
            punho_f, u_f, palma_f = self._braco_v3(d, lay["ombro_f"], 0.0, 0.0,
                                                   "aberta", escuro=False, lado=1)
        # Hematomas nos antebraços.
        _ferimento_braco(d, punho_t, u_t, dano)
        _ferimento_braco(d, punho_f, u_f, dano)
        # Cabeça com tilt ao redor do pescoço e bob vertical.
        cab = self.cabeca(expressao, boca_estado, piscar, falando=falando,
                          dano=dano, vista=vista, olhar_dx=olhar_dx,
                          variacao=variacao, boca_fonema=boca_fonema)
        rosto = lay["rosto"]
        pescoco = (rosto["cx"], rosto["cy"] + rosto["ry"])
        if abs(cabeca_tilt) > 0.5:
            cab = cab.rotate(cabeca_tilt, resample=Image.BILINEAR, center=pescoco)
        img.paste(cab, (hx, hy + int(round(bob_y))), cab)
        # cabelo comprido nas costas: colado DEPOIS da cabeça, para cobrir
        # o pescoço (na v3.0 o pescoço aparecia como barra bege no meio do
        # cabelo). Sem contorno no topo, a emenda com o cabelo some.
        if vista == "costas" and self._cache.get("cabelo_costas") is not None:
            cc = self._cache["cabelo_costas"]
            img.paste(cc, (int(600 - cc.width // 2 + cabelo_dx), int(110 + cabelo_dy)), cc)
            d = ImageDraw.Draw(img)
        # --- âncoras e transformações: squash (pés fixos) -> escala ->
        # inclinação -> flip ---
        pts = {"mao_f": (palma_f[0], palma_f[1], braco_f + cotovelo_f),
               "mao_t": (palma_t[0], palma_t[1], braco_t + cotovelo_t),
               "peito": (tx + lay["torso_tam"][0] / 2.0,
                         ty + lay["torso_tam"][1] * 0.30, 0.0),
               "cabeca_topo": (hx + rosto["cx"], hy + 4.0 + bob_y, 0.0)}
        maos = {"mao_f": (punho_f, u_f, mao_f, 1),
                "mao_t": (punho_t, u_t, mao_t, -1)}
        if squash_x != 1.0 or squash_y != 1.0:
            nw, nh = int(W * squash_x), int(H * squash_y)
            red = img.resize((nw, nh), Image.BILINEAR)
            nova = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            nova.paste(red, ((W - nw) // 2, H - nh), red)
            img = nova
            for k in pts:
                x, y, a = pts[k]
                pts[k] = (W / 2.0 + (x - W / 2.0) * squash_x, H + (y - H) * squash_y, a)
            for k in maos:
                p, u, e, l = maos[k]
                maos[k] = ((W / 2.0 + (p[0] - W / 2.0) * squash_x, H + (p[1] - H) * squash_y), u, e, l)
        if escala != 1.0:
            nw, nh = int(W * escala), int(H * escala)
            img = img.resize((nw, nh), Image.BILINEAR)
            W, H = nw, nh
            for k in pts:
                x, y, a = pts[k]
                pts[k] = (x * escala, y * escala, a)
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
            for k in pts:
                x, y, a = pts[k]
                dx, dy = x - cx_pes, y - cy_pes
                pts[k] = (cx_pes + dx * cos_t - dy * sin_t - min_x,
                          cy_pes + dx * sin_t + dy * cos_t - min_y, a + inclinacao)
            for k in maos:
                p, u, e, l = maos[k]
                dx, dy = p[0] - cx_pes, p[1] - cy_pes
                p2 = (cx_pes + dx * cos_t - dy * sin_t - min_x,
                      cy_pes + dx * sin_t + dy * cos_t - min_y)
                a2 = math.degrees(math.atan2(u[0], u[1])) + inclinacao
                maos[k] = (p2, _dir(a2), e, l)
            W, H = img.size
        if abs(rotacao) > 0.5:
            # Rotação do corpo inteiro ao redor do centro da imagem
            # (o centro do corpo coincide com o centro do canvas nos 3).
            # PIL rotate(θ): ponto (x,y) -> (cx+(x-cx)cosθ+(y-cy)sinθ,
            # cy-(x-cx)sinθ+(y-cy)cosθ); θ=90 leva a cabeça para a esquerda.
            th = math.radians(rotacao)
            cos_t, sin_t = math.cos(th), math.sin(th)
            cx_c, cy_c = W / 2.0, H / 2.0
            img = img.rotate(rotacao, resample=Image.BILINEAR,
                             center=(cx_c, cy_c))
            for k in pts:
                x, y, a = pts[k]
                dx, dy = x - cx_c, y - cy_c
                pts[k] = (cx_c + dx * cos_t + dy * sin_t,
                          cy_c - dx * sin_t + dy * cos_t, a + rotacao)
            for k in maos:
                p, u, e, l = maos[k]
                dx, dy = p[0] - cx_c, p[1] - cy_c
                p2 = (cx_c + dx * cos_t + dy * sin_t,
                      cy_c - dx * sin_t + dy * cos_t)
                a2 = math.degrees(math.atan2(u[0], u[1])) + rotacao
                maos[k] = (p2, _dir(a2), e, l)
        if facing < 0:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
            for k in pts:
                x, y, a = pts[k]
                pts[k] = (W - 1 - x, y, -a)
            for k in maos:
                p, u, e, l = maos[k]
                maos[k] = ((W - 1 - p[0], p[1]), (-u[0], u[1]), e, -l)
        self.ultimas_ancoras = pts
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

# ---------------------------------------------------------------------------
# Prompt mestre 2D (§2/§3/§4/§11) — aplicado ao rig v3.
# Tudo 2D, quadro a quadro / rigging 2D, 100% determinístico e off-line:
# NENHUMA API externa, nenhum modelo 3D, nenhum serviço de geração.
# (O prompt mestre 3D foi descartado pelo usuário em 06/12/2026; o único
# padrão é docs/prompt-mestre-2d.md. As vozes do piloto seguem Kokoro
# local — sintetizador local, não API externa.)
#
# - §2 animação corporal completa: acao_completa() devolve kwargs de
#   compor() para andar/correr/parar/sentar/levantar/virar/cair/
#   tropeçar/pular/empurrar/puxar/reagir a impacto, com as 5 fases
#   (preparação, execução, impacto, reação, recuperação), peso e
#   inércia (squash-and-stretch), respiração e movimento secundário
#   do cabelo (cabelo_dx/dy). Chaves com "_" ("_dx", "_dy", "_poeira") são para o render,
#   NÃO vão para compor(); "tremor" segue a convenção do banco
#   (o chamador o remove antes de compor, como em acoes.py).
# - §3 expressões completas: ansiedade, preocupação, sorriso natural,
#   suspeita, determinação + direção do olhar (olhar_dx) + transição
#   gradual entre expressões (expressao_em). Lip-sync: a boca troca de
#   forma por estado do envelope (BOCA_FALA_V3), nunca por warp.
# - §4 física/impactos: desenhar_poeira / desenhar_linhas_velocidade /
#   efeito_impacto — camadas de efeito para colar sobre o quadro.
# - §11 consistência: resumo_identidade() devolve a identidade canônica
#   (cores, proporções, traços) — a folha de design e a checagem usam
#   ela; o rig nunca muda cor, roupa ou proporção entre cenas.
# ---------------------------------------------------------------------------
EXPRESSOES_V3.update({
    "ansiedade": ("arregalado", "reta", "levantada"),
    "nervoso": ("arregalado", "reta", "levantada"),
    "preocupacao": ("caido", "neutra", "levantada"),
    "preocupado": ("caido", "neutra", "levantada"),
    "sorriso": ("arco", "sorriso", "normal"),
    "suspeita": ("aberto", "reta", "franzida"),
    "determinacao": ("bravo", "reta", "franzida"),
    "entusiasmo": ("arregalado", "sorriso_aberto", "levantada"),
    "frustracao": ("caido", "reta", "franzida"),
})


def expressao_em(expr_a: str, expr_b: str, t: float, t_troca: float = 0.5) -> str:
    """Transição gradual entre duas expressões: antes de t_troca vale
    expr_a, depois vale expr_b. No 2D a troca é por chaveamento no meio
    da transição (com um piscar no instante da troca, o olho não
    "morfoseia" — é o padrão quadro a quadro)."""
    return expr_a if t < t_troca else expr_b


def _suavizar(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _acao_andar(t: float, dur: float) -> dict:
    ph = 2.0 * math.pi * ((t / dur) % 1.0)
    s = math.sin(ph)
    return {"perna_f": 24.0 * s, "perna_t": -24.0 * s,
            "joelho_f": 14.0 * max(0.0, math.sin(ph)),
            "joelho_t": 14.0 * max(0.0, -math.sin(ph)),
            "braco_f": 14.0 * math.sin(ph + math.pi),
            "braco_t": 14.0 * s,
            "bob_y": 2.5 * abs(s), "squash_y": 1.0 - 0.02 * abs(s),
            "cabelo_dy": 2.0 * s, "expressao": "neutro"}


def _acao_correr(t: float, dur: float) -> dict:
    ph = 2.0 * math.pi * ((t / dur) % 1.0)
    s = math.sin(ph)
    return {"perna_f": 38.0 * s, "perna_t": -38.0 * s,
            "joelho_f": 26.0 * max(0.0, math.sin(ph)),
            "joelho_t": 26.0 * max(0.0, -math.sin(ph)),
            "braco_f": 30.0 * math.sin(ph + math.pi),
            "braco_t": 30.0 * s,
            "inclinacao": 10.0, "bob_y": 3.0 * abs(s),
            "squash_y": 0.96 + 0.02 * abs(s), "cabelo_dy": 4.0 * s,
            "cabelo_dx": -3.0, "expressao": "determinacao"}


def _acao_parar(t: float, dur: float) -> dict:
    k = _suavizar(t / dur)
    return {"perna_f": 18.0 * (1.0 - k), "perna_t": -18.0 * (1.0 - k),
            "inclinacao": 6.0 * (1.0 - k),
            "squash_y": 1.0 - 0.03 * math.sin(math.pi * min(1.0, t / dur)),
            "cabelo_dy": 2.0 * (1.0 - k), "expressao": "neutro"}


def _acao_sentar(t: float, dur: float) -> dict:
    k = _suavizar(t / dur)
    return {"perna_f": 75.0 * k, "joelho_f": -65.0 * k,
            "perna_t": 60.0 * k, "joelho_t": -50.0 * k,
            "squash_y": 1.0 - 0.07 * k, "bob_y": 10.0 * k,
            "inclinacao": 6.0 * k, "expressao": "neutro"}


def _acao_levantar(t: float, dur: float) -> dict:
    k = _suavizar(t / dur)
    return {"perna_f": 75.0 * (1.0 - k), "joelho_f": -65.0 * (1.0 - k),
            "perna_t": 60.0 * (1.0 - k), "joelho_t": -50.0 * (1.0 - k),
            "squash_y": 0.93 + 0.07 * k, "bob_y": 10.0 * (1.0 - k),
            "inclinacao": 6.0 * (1.0 - k), "expressao": "neutro"}


def _acao_virar(t: float, dur: float) -> dict:
    # Giro 2D: o corpo afina no meio (squash_x) e volta; o facing troca
    # no meio do giro (o render inverte o facing quando k >= 0.5).
    k = min(1.0, t / dur)
    return {"squash_x": 1.0 - 0.8 * math.sin(math.pi * k),
            "cabeca_tilt": 6.0 * math.sin(math.pi * k),
            "expressao": "neutro"}


def _acao_cair(t: float, dur: float) -> dict:
    k = min(1.0, t / dur)
    if k < 0.25:  # preparação: desequilíbrio, braços abrem
        q = k / 0.25
        return {"inclinacao": -6.0 * q, "braco_f": 40.0 * q, "braco_t": 35.0 * q,
                "cabeca_tilt": 6.0 * q, "expressao": "surpreso"}
    if k < 0.60:  # execução: o corpo vai ao chão
        q = _ease_out((k - 0.25) / 0.35)
        return {"inclinacao": -6.0 + 84.0 * q, "squash_y": 1.0 - 0.15 * q,
                "perna_f": 20.0 * q, "perna_t": 10.0 * q,
                "braco_f": 40.0 + 80.0 * q, "braco_t": 35.0 + 65.0 * q,
                "cabeca_tilt": 6.0 + 9.0 * q, "expressao": "dor"}
    if k < 0.70:  # impacto: poeira + tremor
        return {"inclinacao": 78.0, "squash_y": 0.85, "perna_f": 20.0,
                "perna_t": 10.0, "braco_f": 120.0, "braco_t": 100.0,
                "cabeca_tilt": 15.0, "expressao": "dor",
                "_poeira": 1.0, "tremor": 2.0}
    # reação + recuperação: fica no chão, dor, poeira assentando
    q = _suavizar((k - 0.70) / 0.30)
    return {"inclinacao": 78.0 - 8.0 * q, "squash_y": 0.85 + 0.05 * q,
            "perna_f": 20.0, "perna_t": 10.0, "braco_f": 120.0, "braco_t": 100.0,
            "cabeca_tilt": 15.0 - 5.0 * q, "expressao": "dor",
            "_poeira": 1.0 - q}


def _acao_tropecar(t: float, dur: float) -> dict:
    k = min(1.0, t / dur)
    if k < 0.30:  # preparação: pé prende, corpo vai para frente
        q = k / 0.30
        return {"inclinacao": 6.0 * q, "perna_f": 30.0 * q,
                "braco_f": 50.0 * q, "expressao": "surpreso"}
    if k < 0.55:  # execução: braços de proteção, poeira no pé
        q = _ease_out((k - 0.30) / 0.25)
        return {"inclinacao": 6.0 + 10.0 * q, "perna_f": 30.0,
                "braco_f": 50.0 + 40.0 * q, "braco_t": 40.0 * q,
                "cabeca_tilt": -8.0 * q, "expressao": "surpreso",
                "_poeira": 0.6 * q}
    # reação + recuperação: volta ao equilíbrio
    q = _suavizar((k - 0.55) / 0.45)
    return {"inclinacao": 16.0 * (1.0 - q), "perna_f": 30.0 * (1.0 - q),
            "braco_f": 90.0 * (1.0 - q), "braco_t": 40.0 * (1.0 - q),
            "cabeca_tilt": -8.0 * (1.0 - q), "expressao": "neutro",
            "_poeira": 0.6 * (1.0 - q)}


def _acao_pular(t: float, dur: float) -> dict:
    k = min(1.0, t / dur)
    if k < 0.30:  # preparação: agacha (antecipação do peso)
        q = _suavizar(k / 0.30)
        return {"squash_y": 1.0 - 0.15 * q, "perna_f": 30.0 * q,
                "joelho_f": 60.0 * q, "perna_t": 20.0 * q, "joelho_t": 50.0 * q,
                "braco_f": -20.0 * q, "expressao": "neutro"}
    if k < 0.60:  # execução: no ar, corpo esticado
        q = (k - 0.30) / 0.30
        return {"squash_y": 1.08, "_dy": -120.0 * math.sin(math.pi * q),
                "perna_f": -12.0, "perna_t": -8.0,
                "braco_f": 40.0 * q, "braco_t": 30.0 * q,
                "cabelo_dy": -6.0 * math.sin(math.pi * q),
                "expressao": "surpreso"}
    # impacto + recuperação: pouso com poeira e squash
    q = _suavizar((k - 0.60) / 0.40)
    return {"squash_y": 0.88 + 0.12 * q, "perna_f": 20.0 * (1.0 - q),
            "joelho_f": 40.0 * (1.0 - q), "braco_f": 40.0 * (1.0 - q),
            "expressao": "neutro", "_poeira": 0.8 * (1.0 - q)}


def _acao_empurrar(t: float, dur: float) -> dict:
    k = _suavizar(min(1.0, t / dur))
    return {"braco_f": 70.0 * k, "cotovelo_f": 10.0, "mao_f": "aberta",
            "braco_t": 60.0 * k, "cotovelo_t": 15.0, "mao_t": "aberta",
            "inclinacao": 8.0 * k, "perna_f": 18.0 * k, "perna_t": -10.0 * k,
            "expressao": "bravo", "tremor": 0.5 * k}


def _acao_puxar(t: float, dur: float) -> dict:
    k = _suavizar(min(1.0, t / dur))
    return {"braco_f": 40.0 * k, "cotovelo_f": 100.0, "mao_f": "fechada",
            "braco_t": 35.0 * k, "cotovelo_t": 95.0, "mao_t": "fechada",
            "inclinacao": -8.0 * k, "perna_t": -15.0 * k, "perna_f": 10.0 * k,
            "expressao": "bravo", "tremor": 0.5 * k}


def _acao_impacto(t: float, dur: float) -> dict:
    # Reação a um golpe: proteção no impacto, recuperação gradual.
    k = min(1.0, t / dur)
    if k < 0.20:
        q = k / 0.20
        return {"inclinacao": -12.0 * q, "cabeca_tilt": 15.0 * q,
                "braco_f": 100.0 * q, "cotovelo_f": 30.0,
                "braco_t": 90.0 * q, "cotovelo_t": 30.0,
                "expressao": "dor", "tremor": 2.0 * q}
    q = _suavizar((k - 0.20) / 0.80)
    return {"inclinacao": -12.0 * (1.0 - q), "cabeca_tilt": 15.0 * (1.0 - q),
            "braco_f": 100.0 * (1.0 - q), "braco_t": 90.0 * (1.0 - q),
            "expressao": "dor", "tremor": 2.0 * (1.0 - q)}


def _acao_respirar(t: float, dur: float) -> dict:
    # Idle: respiração, balanço da cabeça e do cabelo (involuntário).
    s = math.sin(2.0 * math.pi * t / 2.4)
    return {"bob_y": 1.2 * s, "squash_y": 1.0 + 0.008 * s,
            "cabelo_dy": 0.8 * math.sin(2.0 * math.pi * t / 2.4 + 0.5),
            "expressao": "neutro"}


ACAO_COMPLETA: dict[str, object] = {
    "andar": _acao_andar, "correr": _acao_correr, "parar": _acao_parar,
    "sentar": _acao_sentar, "levantar": _acao_levantar, "virar": _acao_virar,
    "cair": _acao_cair, "tropecar": _acao_tropecar, "pular": _acao_pular,
    "empurrar": _acao_empurrar, "puxar": _acao_puxar,
    "impacto": _acao_impacto, "respirar": _acao_respirar,
}


def acao_completa(nome: str, t: float, duracao: float = 1.0) -> dict:
    """Kwargs de compor() (+ extras com '_') para a ação completa nomeada,
    no instante t (s) de uma ação de `duracao` (s). Ações: andar, correr,
    parar, sentar, levantar, virar, cair, tropecar, pular, empurrar,
    puxar, impacto, respirar, deitar, girar, inclinar, carregar. Cada uma
    tem preparação, execução, impacto, reação e recuperação (prompt
    mestre §2/§4). "andar" genérico usa o ciclo padrão; para o andar
    PRÓPRIO de cada personagem use ciclo_andar(pid, t) (§1)."""
    if nome not in ACAO_COMPLETA:
        raise KeyError(f"ação completa desconhecida: {nome!r} "
                       f"(opções: {sorted(ACAO_COMPLETA)})")
    return dict(ACAO_COMPLETA[nome](t, max(0.1, float(duracao))))  # type: ignore[operator]


# ---------------------------------------------------------------------------
# Efeitos de física/impacto (§4) — camadas RGBA para colar sobre o quadro.
# ---------------------------------------------------------------------------
def desenhar_poeira(img: Image.Image, cx: float, cy: float,
                    intensidade: float = 1.0, fase: float = 0.0) -> None:
    """Nuvem de poeira no chão (queda, pouso, tropeço): 7 borrifos
    determinísticos ao redor de (cx, cy)."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(7):
        ang = i * 2.4 + fase
        dist = (26 + i * 16) * max(0.1, intensidade)
        px, py = cx + dist * math.cos(ang), cy - 6 + dist * 0.28 * math.sin(ang)
        r = 12 + i * 4
        alfa = int(150 - i * 14)
        d.ellipse([px - r, py - r * 0.6, px + r, py + r * 0.6],
                  fill=(198, 188, 168, max(0, alfa)))
    img.paste(Image.alpha_composite(img, ov), (0, 0))


def desenhar_linhas_velocidade(img: Image.Image, x0: float, y0: float,
                               x1: float, y1: float, n: int = 5) -> None:
    """Linhas de velocidade ao longo do movimento (x0,y0) -> (x1,y1)."""
    d = ImageDraw.Draw(img, "RGBA")
    dx, dy = x1 - x0, y1 - y0
    comp = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / comp, dx / comp
    for i in range(n):
        off = (i - n // 2) * 22
        ax, ay = x0 + nx * off, y0 + ny * off
        bx, by = x1 + nx * off, y1 + ny * off
        d.line([(ax, ay), (bx, by)], fill=(255, 255, 255, 150), width=5)


def efeito_impacto(img: Image.Image, cx: float, cy: float,
                   escala: float = 1.0) -> None:
    """Estrela de impacto amarela + linhas radiais (o golpe acertou)."""
    d = ImageDraw.Draw(img, "RGBA")
    r = int(70 * escala)
    pts = []
    for i in range(16):
        ang = math.pi * i / 8
        rr = r if i % 2 == 0 else int(r * 0.55)
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=(255, 220, 0, 255), outline=TRAÇO)
    for i in range(8):
        ang = math.pi * i / 4 + 0.4
        d.line([(cx + r * 0.9 * math.cos(ang), cy + r * 0.9 * math.sin(ang)),
                (cx + r * 1.5 * math.cos(ang), cy + r * 1.5 * math.sin(ang))],
               fill=(255, 220, 0, 220), width=6)


# ---------------------------------------------------------------------------
# Identidade canônica (§1/§11) — uma única fonte de verdade por personagem.
# ---------------------------------------------------------------------------
def resumo_identidade(personagem_id: str) -> dict:
    """Identidade visual canônica: cores, proporções e traços distintivos.
    O rig NUNCA muda esses valores entre cenas — é a garantia de
    consistência absoluta do prompt mestre §11."""
    spec = ELENCO_VISUAL[personagem_id]
    lay = LAYOUT_V3.get(personagem_id, {})
    rosto = lay.get("rosto", {})
    altura_cabeca = (rosto.get("cy", 90) + rosto.get("ry", 58)) if rosto else 148
    tracos = {
        "luna": ["cabelo longo castanho com mechas laterais até o peito",
                 "uniforme azul de faxineira + avental branco com laço",
                 "sapatilha branca com lacinho azul",
                 "olhos grandes castanhos com cílios longos"],
        "rafael": ["cabelo curto preto penteado para o lado, risca lateral",
                   "terno vinho + gravata escura + relógio dourado",
                   "sapato social de bico fino",
                   "olhos estreitos e duros, maxilar marcado"],
        "dona_celia": ["cabelo grisalho em coque alto com grampo de pérola",
                       "tailleur verde + colar e brincos de pérola",
                       "saia + sapato de salto baixo verde",
                       "olhos redondos avelã com pés-de-galinha"],
    }.get(personagem_id, [])
    return {
        "id": personagem_id, "nome": spec["nome"], "canal": spec["canal"],
        "cores": {"pele": spec["pele"], "cabelo": spec["cabelo"],
                  "roupa": spec["roupa"], "calca": spec["calca"],
                  "assinatura": spec["cor_assinatura"]},
        "canvas": {"larg": lay.get("larg"), "alt": lay.get("alt")},
        "proporcao_cabecas": round(lay.get("alt", 940) / max(1, altura_cabeca), 2),
        "cabelo_estilo": spec["cabelo_estilo"],
        "roupa_tipo": spec["roupa_tipo"], "acessorio": spec["acessorio"],
        "tracos_distintivos": tracos,
    }


# ===========================================================================
# Prompt mestre 2D DEFINITIVO (versão ampliada, 06/12/2026 ~12:12) — §1/§2/
# §3/§4/§8/§11. Substitui a versão anterior do prompt. Tudo 2D, quadro a
# quadro / rigging 2D, 100% determinístico e off-line: NENHUMA API externa,
# nenhum modelo 3D, nenhum serviço de geração. (O prompt mestre 3D foi
# descartado pelo usuário; o único padrão é docs/prompt-mestre-2d.md.)
#
# O que esta versão acrescenta ao rig v3:
# - §1 identidade COMPORTAMENTAL: PERFIL_COMPORTAMENTAL + ciclo_andar() +
#   postura_repouso() + gesto() — cada personagem anda, fica em pé e
#   gesticula do seu jeito. A Luna humilhada NÃO se move como o Rafael
#   arrogante nem como a Dona Célia autoritária.
# - §2 animação ampliada: deitar, girar, inclinar, carregar (além de
#   virar, que já existia) — com peso, continuidade e naturalidade.
# - §3 expressões ampliadas: entusiasmo e frustração + microexpressão
#   (variacao 0–3: a mesma emoção nunca é a mesma cara estática).
# - §4 física com consequência EMOCIONAL: estado_apos_evento() — a
#   postura e o comportamento DEPOIS do evento intenso, com recuperação
#   gradual (t_recuperacao 0..1).
# - §8 dublagem por fonema: BOCA_FONEMA + boca_para_fonema() +
#   fonema_para_boca() + sequencia_labial() + boca_em() — o render
#   aciona a forma de boca pelo som, além de sussurro, hesitação e
#   suspiro. (O v2 usava só o envelope RMS: BOCA_FALA_V3 continua
#   valendo como fallback.)
# - §10/§11 storyboard: STORYBOARD_C0_C6 + pose_cena() — a pose-chave
#   de cada personagem em cada cena do piloto, com legenda.
# ===========================================================================

def _variacao_delta(expressao: str, variacao: int) -> tuple[float, float, float]:
    """Microexpressão (§3): a mesma emoção nunca é a mesma cara estática.
    variacao 0 = base; 1 = sobrancelha mais levantada + boca maior;
    2 = olhos mais estreitos + sobrancelha mais baixa + boca menor;
    3 = intensidade máxima (olhos maiores + boca maior + sobrancelha
    mais marcada). Devolve (olho_escala, sobr_tilt, boca_escala).
    `sobr_tilt` negativo = sobrancelha levantada."""
    v = max(0, min(3, int(variacao)))
    return ((1.0, 0.0, 1.0), (1.0, -5.0, 1.12), (0.92, 5.0, 0.9),
            (1.06, 8.0, 1.2))[v]


# ---------------------------------------------------------------------------
# §8 — sincronização labial por fonema (visemas do português brasileiro).
# Mapeamento grafema -> classe articulatória -> forma de boca do rig.
# É uma aproximação determinística (não é um fonetizador real): serve
# para o render acionar a boca a partir do texto da fala + duração,
# com precisão de fonema em vez de só abrir/fechar pelo envelope.
# ---------------------------------------------------------------------------
BOCA_FONEMA: dict[str, str] = {
    "a": "a_grande", "e": "o_grande", "i": "sorriso_estreito",
    "o": "o_peq", "u": "bico", "bilabial": "reta",
    "labiodental": "dentes_inf", "alveolar": "dentes_abertos",
    "fricativa": "o_peq", "vibrante": "o_grande", "pausa": "neutra",
    "sussurro": "sussurro", "suspiro": "suspiro", "hesitacao": "hesitacao",
}

_VOGAL: dict[str, str] = {
    "a": "a", "á": "a", "à": "a", "ã": "a", "â": "a",
    "e": "e", "é": "e", "ê": "e", "i": "i", "í": "i",
    "o": "o", "ó": "o", "ô": "o", "õ": "o", "u": "u", "ú": "u", "ü": "u",
}

_CONSOANTE: dict[str, str] = {
    "m": "bilabial", "b": "bilabial", "p": "bilabial",
    "f": "labiodental", "v": "labiodental",
    "s": "alveolar", "z": "alveolar", "c": "alveolar", "ç": "alveolar",
    "t": "alveolar", "d": "alveolar", "n": "alveolar", "l": "alveolar",
    "x": "fricativa", "j": "fricativa", "g": "fricativa",
    "r": "vibrante",
}


def boca_para_fonema(fonema: str) -> str:
    """Forma de boca do rig para um fonema/classe ("a", "bilabial",
    "sussurro", ...). Desconhecido -> "neutra" (boca fechada)."""
    f = (fonema or "").strip().lower()
    if f in BOCA_FONEMA:
        return BOCA_FONEMA[f]
    if f in _VOGAL:
        return BOCA_FONEMA[_VOGAL[f]]
    if f in _CONSOANTE:
        return BOCA_FONEMA[_CONSOANTE[f]]
    return "neutra"


def fonema_para_boca(texto: str) -> list[tuple[str, str, str]]:
    """Texto -> lista de (letra, classe, forma_de_boca). "ch" vira um só
    fonema fricativo; "h" mudo e outros caracteres não abrem a boca."""
    out: list[tuple[str, str, str]] = []
    txt = (texto or "").lower()
    i = 0
    while i < len(txt):
        if txt[i:i + 2] == "ch":
            out.append(("ch", "fricativa", BOCA_FONEMA["fricativa"]))
            i += 2
            continue
        ch = txt[i]
        if ch in _VOGAL:
            out.append((ch, _VOGAL[ch], BOCA_FONEMA[_VOGAL[ch]]))
        elif ch in _CONSOANTE:
            out.append((ch, _CONSOANTE[ch], BOCA_FONEMA[_CONSOANTE[ch]]))
        elif ch in " \t\n.,;:!?…":
            out.append((ch, "pausa", BOCA_FONEMA["pausa"]))
        i += 1
    return out


def sequencia_labial(texto: str, duracao_s: float) -> list[tuple[float, float, str]]:
    """Texto + duração -> [(t0, t1, forma_de_boca), ...]: a boca de cada
    fonema, com o tempo distribuído pelo peso do som (vogal dura mais
    que consoante; pausa é mais curta). Determinístico."""
    seq = fonema_para_boca(texto)
    if not seq:
        return []
    pesos = [1.5 if cl in ("a", "e", "i", "o", "u") else
             0.8 if cl == "pausa" else 1.0 for (_, cl, _) in seq]
    total = sum(pesos) or 1.0
    dur = max(0.1, float(duracao_s))
    t = 0.0
    out: list[tuple[float, float, str]] = []
    for (_, _, boca), peso in zip(seq, pesos):
        dt = max(0.01, dur * peso / total)
        out.append((round(t, 3), round(t + dt, 3), boca))
        t += dt
    return out


def boca_em(texto: str, duracao_s: float, t: float) -> str:
    """Forma de boca no instante t (s) da fala `texto` de `duracao_s`.
    É a função que o render chama por quadro para o lip-sync por fonema.
    Fora da fala (t >= duracao) -> a última forma (geralmente "neutra")."""
    seq = sequencia_labial(texto, duracao_s)
    if not seq:
        return "neutra"
    for (t0, t1, boca) in seq:
        if t < t1:
            return boca
    return seq[-1][2]


# ---------------------------------------------------------------------------
# §1 — identidade COMPORTAMENTAL: como cada um fica em pé, anda, gesticula
# e reage. Não é só roupa e cor: é postura, ritmo e maneirismo.
# ---------------------------------------------------------------------------
PERFIL_COMPORTAMENTAL: dict[str, dict] = {
    "luna": {
        "descricao": "Faxineira jovem, humilhada no escritório e dona do "
                     "prédio na presidência. Contida quando humilhada, "
                     "firme e calma quando revelada.",
        "postura": "ombros caídos, cabeça levemente baixa, mãos juntas "
                   "na frente do corpo",
        "andar": {"perna_amp": 16.0, "braco_amp": 8.0, "bob": 2.0,
                  "cabeca_tilt": -6.0, "inclinacao": -2.0, "cadencia": 1.25},
        "gestos": ["encolher_ombros", "olhar_chao", "ajustar_avental",
                   "segurar_balde_duas_maos", "recolher"],
        "maneirismos": ["olha para o chão quando envergonhada",
                        "ajusta o avental com as duas mãos",
                        "passos curtos e rápidos",
                        "segura o balde com as duas mãos",
                        "encolhe os ombros quando gritam com ela"],
        "reacao_humilhacao": "encolhe, cabeça baixa, recolhe em silêncio",
        "reacao_revelacao": "ereta, queixo alto, voz calma e firme",
    },
    "rafael": {
        "descricao": "Gerente arrogante do escritório. Peito estufado, "
                     "queixo alto, gestos largos — até congelar na "
                     "presidência e desabar na demissão.",
        "postura": "peito estufado, queixo alto, passos longos e lentos",
        "andar": {"perna_amp": 30.0, "braco_amp": 18.0, "bob": 3.0,
                  "cabeca_tilt": 6.0, "inclinacao": 3.0, "cadencia": 0.85},
        "gestos": ["apontar", "cruzar_bracos", "ajustar_gravata", "rir",
                   "congelar"],
        "maneirismos": ["aponta com o dedo quando grita",
                        "ajusta a gravata antes de falar",
                        "ri com a cabeça para trás",
                        "congela inteiro quando é surpreendido",
                        "anda devagar, como quem é dono do lugar"],
        "reacao_humilhacao": "grita e aponta; não aceita ser contrariado",
        "reacao_revelacao": "congela, olhos arregalados, boca entreaberta",
    },
    "dona_celia": {
        "descricao": "Senhora madura, autoridade silenciosa. Viu a "
                     "humilhação, chamou o Rafael e revelou a verdade "
                     "com calma. Postura ereta, gestos medidos.",
        "postura": "ereta, passos firmes e medidos, mãos na cintura ou "
                   "juntas na frente",
        "andar": {"perna_amp": 22.0, "braco_amp": 10.0, "bob": 1.5,
                  "cabeca_tilt": 0.0, "inclinacao": 0.0, "cadencia": 1.0},
        "gestos": ["mao_cintura", "aceno_autoridade", "mostrar_documento",
                   "consolar"],
        "maneirismos": ["mão na cintura quando decide",
                        "acena com autoridade, sem pressa",
                        "fala devagar e olhando nos olhos",
                        "consola com a mão no ombro"],
        "reacao_humilhacao": "observa em silêncio; depois consola a Luna",
        "reacao_revelacao": "ainda mais autoritária: mostra a escritura",
    },
}


def perfil_comportamental(personagem_id: str) -> dict:
    """Perfil comportamental completo do personagem (cópia)."""
    if personagem_id not in PERFIL_COMPORTAMENTAL:
        raise KeyError(f"sem perfil comportamental: {personagem_id!r} "
                       f"(opções: {sorted(PERFIL_COMPORTAMENTAL)})")
    return dict(PERFIL_COMPORTAMENTAL[personagem_id])


def ciclo_andar(personagem_id: str, t: float, duracao: float = 1.0) -> dict:
    """Ciclo de andar PRÓPRIO do personagem (§1): kwargs de compor() no
    instante t (s) de um passo de `duracao` (s). Luna: passos curtos e
    rápidos, cabeça baixa; Rafael: passos longos e lentos, queixo alto;
    Célia: passos firmes e medidos. (O _acao_andar genérico é o ciclo
    padrão, sem personalidade.)"""
    perfil = PERFIL_COMPORTAMENTAL[personagem_id]["andar"]
    ph = 2.0 * math.pi * ((t * perfil["cadencia"] / max(0.1, duracao)) % 1.0)
    s = math.sin(ph)
    pa, ba = perfil["perna_amp"], perfil["braco_amp"]
    return {"perna_f": pa * s, "perna_t": -pa * s,
            "joelho_f": 0.6 * pa * max(0.0, math.sin(ph)),
            "joelho_t": 0.6 * pa * max(0.0, -math.sin(ph)),
            "braco_f": ba * math.sin(ph + math.pi), "braco_t": ba * s,
            "bob_y": perfil["bob"] * abs(s),
            "squash_y": 1.0 - 0.02 * abs(s),
            "cabeca_tilt": perfil["cabeca_tilt"],
            "inclinacao": perfil["inclinacao"],
            "cabelo_dy": 2.0 * s, "expressao": "neutro"}


def postura_repouso(personagem_id: str) -> dict:
    """Postura de repouso do personagem (§1): kwargs de compor() para
    ele parado, do jeito dele — não é a pose neutra genérica."""
    posturas = {
        "luna": {"cabeca_tilt": -6.0, "inclinacao": -2.0, "braco_f": 6.0,
                 "braco_t": 6.0, "cotovelo_f": 20.0, "cotovelo_t": 20.0,
                 "expressao": "neutro"},
        "rafael": {"cabeca_tilt": 6.0, "inclinacao": 3.0, "braco_f": -8.0,
                   "braco_t": -8.0, "cotovelo_f": 10.0, "cotovelo_t": 10.0,
                   "expressao": "neutro"},
        "dona_celia": {"cabeca_tilt": 0.0, "inclinacao": 0.0, "braco_f": 4.0,
                       "braco_t": 4.0, "cotovelo_f": 15.0, "cotovelo_t": 15.0,
                       "expressao": "neutro"},
    }
    if personagem_id not in posturas:
        raise KeyError(f"sem postura de repouso: {personagem_id!r}")
    return dict(posturas[personagem_id])


# Gestos próprios por personagem (§1): nome -> kwargs de compor().
GESTOS: dict[str, dict[str, dict]] = {
    "luna": {
        "encolher_ombros": {"expressao": "vergonha", "cabeca_tilt": 8.0,
                            "squash_y": 0.97, "braco_f": 8.0, "braco_t": 8.0,
                            "cotovelo_f": 30.0, "cotovelo_t": 30.0},
        "olhar_chao": {"expressao": "triste", "cabeca_tilt": 14.0,
                       "inclinacao": -3.0},
        "ajustar_avental": {"expressao": "neutro", "braco_f": 45.0,
                            "cotovelo_f": -70.0, "mao_f": "fechada",
                            "braco_t": 20.0, "cotovelo_t": -50.0},
        "segurar_balde_duas_maos": {"expressao": "neutro", "braco_f": 15.0,
                                    "cotovelo_f": 8.0, "mao_f": "segurando",
                                    "braco_t": 12.0, "cotovelo_t": 10.0,
                                    "mao_t": "segurando"},
        "recolher": {"expressao": "triste", "squash_y": 0.90, "bob_y": 12.0,
                     "perna_f": 35.0, "joelho_f": -30.0, "perna_t": 20.0,
                     "joelho_t": -15.0, "braco_f": 30.0, "cotovelo_f": 10.0,
                     "mao_f": "segurando", "cabeca_tilt": 12.0,
                     "inclinacao": 6.0},
    },
    "rafael": {
        "apontar": {"expressao": "bravo", "braco_f": 85.0, "cotovelo_f": 5.0,
                    "mao_f": "aberta", "braco_t": 10.0, "cabeca_tilt": -4.0,
                    "inclinacao": 4.0},
        "cruzar_bracos": {"expressao": "suspeita", "braco_f": 35.0,
                          "cotovelo_f": -105.0, "mao_f": "fechada",
                          "braco_t": 30.0, "cotovelo_t": 100.0,
                          "mao_t": "fechada", "cabeca_tilt": 4.0},
        "ajustar_gravata": {"expressao": "neutro", "braco_f": 60.0,
                            "cotovelo_f": -100.0, "mao_f": "fechada",
                            "cabeca_tilt": -4.0},
        "rir": {"expressao": "triunfo", "cabeca_tilt": -10.0, "braco_f": 20.0,
                "cotovelo_f": 20.0, "squash_y": 1.03},
        "congelar": {"expressao": "choque", "braco_f": 0.0, "braco_t": 0.0,
                     "cotovelo_f": 0.0, "cotovelo_t": 0.0, "cabeca_tilt": 0.0,
                     "inclinacao": 0.0, "squash_y": 1.0},
    },
    "dona_celia": {
        "mao_cintura": {"expressao": "determinacao", "braco_f": 30.0,
                        "cotovelo_f": -95.0, "mao_f": "fechada",
                        "braco_t": 8.0, "cabeca_tilt": -3.0},
        "aceno_autoridade": {"expressao": "determinacao", "braco_f": 70.0,
                             "cotovelo_f": 20.0, "mao_f": "aberta",
                             "cabeca_tilt": -4.0},
        "mostrar_documento": {"expressao": "determinacao", "braco_f": 80.0,
                              "cotovelo_f": 10.0, "mao_f": "segurando",
                              "braco_t": 15.0, "cabeca_tilt": -2.0},
        "consolar": {"expressao": "preocupacao", "braco_f": 40.0,
                     "cotovelo_f": 30.0, "mao_f": "aberta",
                     "cabeca_tilt": 6.0, "inclinacao": 2.0},
    },
}


def gesto(personagem_id: str, nome: str) -> dict:
    """Kwargs de compor() para o gesto próprio nomeado (cópia)."""
    if personagem_id not in GESTOS or nome not in GESTOS[personagem_id]:
        opcoes = sorted(GESTOS.get(personagem_id, {}))
        raise KeyError(f"gesto desconhecido: {personagem_id!r}/{nome!r} "
                       f"(opções: {opcoes})")
    return dict(GESTOS[personagem_id][nome])


# ---------------------------------------------------------------------------
# §2 — ações ampliadas: deitar, girar, inclinar, carregar (5 fases cada).
# ---------------------------------------------------------------------------
def _acao_deitar(t: float, dur: float) -> dict:
    k = min(1.0, t / dur)
    if k < 0.25:  # preparação: agacha (antecipação do peso)
        q = _suavizar(k / 0.25)
        return {"squash_y": 1.0 - 0.08 * q, "bob_y": 8.0 * q,
                "perna_f": 25.0 * q, "joelho_f": 45.0 * q,
                "perna_t": 15.0 * q, "joelho_t": 35.0 * q,
                "expressao": "neutro"}
    if k < 0.55:  # execução: o corpo vai ao chão (rotação 0 -> 90°)
        q = _ease_out((k - 0.25) / 0.30)
        return {"rotacao": 90.0 * q, "squash_y": 0.92, "bob_y": 8.0,
                "perna_f": 25.0, "perna_t": 15.0,
                "braco_f": 30.0 * q, "braco_t": 25.0 * q,
                "expressao": "surpreso"}
    if k < 0.65:  # impacto: poeira + tremor
        return {"rotacao": 90.0, "squash_y": 0.88, "perna_f": 25.0,
                "perna_t": 15.0, "braco_f": 30.0, "braco_t": 25.0,
                "expressao": "dor", "_poeira": 1.0, "tremor": 2.0}
    # reação + recuperação: fica deitado, poeira assentando
    q = _suavizar((k - 0.65) / 0.35)
    return {"rotacao": 90.0, "squash_y": 0.88 + 0.04 * q,
            "perna_f": 25.0, "perna_t": 15.0, "braco_f": 30.0,
            "braco_t": 25.0, "expressao": "dor", "_poeira": 1.0 - q}


def _acao_girar(t: float, dur: float) -> dict:
    # Giro completo 360°: o corpo afina de lado (squash_x) no meio do giro.
    k = min(1.0, t / dur)
    giro = 360.0 * k
    afina = math.sin(2.0 * math.pi * k) ** 2  # 1 nos quartos (de lado)
    return {"rotacao": giro, "squash_x": 1.0 - 0.45 * afina,
            "cabelo_dx": 6.0 * math.sin(2.0 * math.pi * k),
            "expressao": "triunfo" if k > 0.9 else "surpreso",
            "_linhas": 1.0 if 0.1 < k < 0.9 else 0.0}


def _acao_inclinar(t: float, dur: float) -> dict:
    # Inclinar o corpo para frente e voltar: peso deslocado, cabeça
    # compensa no sentido contrário (equilíbrio), _dx move o corpo.
    k = min(1.0, t / dur)
    if k < 0.40:
        q = _suavizar(k / 0.40)
        inc = 14.0 * q
    elif k < 0.60:
        inc = 14.0
    else:
        inc = 14.0 * (1.0 - _suavizar((k - 0.60) / 0.40))
    return {"inclinacao": inc, "cabeca_tilt": -0.4 * inc,
            "_dx": 30.0 * (inc / 14.0), "expressao": "neutro"}


def _acao_carregar(t: float, dur: float) -> dict:
    # Carregar objeto com as duas mãos: passo curto e lento, corpo
    # inclinado para frente pelo peso, braços estendidos segurando.
    ph = 2.0 * math.pi * ((t / dur) % 1.0)
    s = math.sin(ph)
    return {"perna_f": 12.0 * s, "perna_t": -12.0 * s,
            "joelho_f": 8.0 * max(0.0, math.sin(ph)),
            "joelho_t": 8.0 * max(0.0, -math.sin(ph)),
            "braco_f": 55.0, "cotovelo_f": 25.0, "mao_f": "segurando",
            "braco_t": 50.0, "cotovelo_t": 30.0, "mao_t": "segurando",
            "inclinacao": 5.0, "bob_y": 1.5 * abs(s),
            "cabelo_dy": 1.5 * s, "expressao": "determinacao"}


ACAO_COMPLETA.update({
    "deitar": _acao_deitar, "girar": _acao_girar,
    "inclinar": _acao_inclinar, "carregar": _acao_carregar,
})


# ---------------------------------------------------------------------------
# §4 — física com consequência EMOCIONAL: o estado do personagem DEPOIS
# do evento intenso. A postura fica alterada (a Luna humilhada não volta
# a andar como antes; o Rafael congelado não gesticula como antes) e só
# volta ao normal com t_recuperacao -> 1 (a expressão de recuperação é
# o passo do meio: choque -> frustração -> neutro).
# ---------------------------------------------------------------------------
ESTADOS_APOS_EVENTO: dict[tuple[str, str], dict] = {
    ("luna", "humilhacao"): {
        "compor": {"cabeca_tilt": 12.0, "inclinacao": -4.0, "squash_y": 0.97,
                   "braco_f": 6.0, "braco_t": 6.0, "cotovelo_f": 25.0,
                   "cotovelo_t": 25.0},
        "cabeca": {"expressao": "vergonha", "olhar_dx": -0.3, "variacao": 1},
        "recuperacao": "triste",
        "descricao": "Depois da humilhação, a Luna fica encolhida: ombros "
                     "caídos, cabeça baixa, olhar desviado. A postura só "
                     "volta ao normal quando t_recuperacao chega a 1.",
    },
    ("rafael", "congelamento"): {
        "compor": {"cabeca_tilt": 0.0, "inclinacao": 0.0, "braco_f": 0.0,
                   "braco_t": 0.0, "squash_y": 1.0},
        "cabeca": {"expressao": "choque", "variacao": 2},
        "recuperacao": "frustracao",
        "descricao": "Depois de ver a Luna na presidência, o Rafael "
                     "congela: corpo rígido, olhos arregalados, boca "
                     "entreaberta. Na recuperação ele passa pela "
                     "frustração antes de voltar ao neutro.",
    },
    ("rafael", "demissao"): {
        "compor": {"cabeca_tilt": 10.0, "inclinacao": -3.0, "squash_y": 0.98,
                   "braco_f": 4.0, "braco_t": 4.0},
        "cabeca": {"expressao": "frustracao", "variacao": 1},
        "recuperacao": "triste",
        "descricao": "Depois da demissão, o Rafael fica cabisbaixo e sem "
                     "reação: cabeça baixa, ombros caídos, sem os gestos "
                     "de antes.",
    },
    ("luna", "revelacao"): {
        "compor": {"cabeca_tilt": -4.0, "inclinacao": 2.0, "braco_f": -6.0,
                   "braco_t": -6.0},
        "cabeca": {"expressao": "triunfo", "variacao": 0},
        "recuperacao": "determinacao",
        "descricao": "Na presidência, a Luna fica ereta e firme: queixo "
                     "alto, postura aberta, voz calma. É o oposto da Luna "
                     "humilhada do escritório.",
    },
    ("dona_celia", "revelacao"): {
        "compor": {"cabeca_tilt": -3.0, "inclinacao": 2.0},
        "cabeca": {"expressao": "determinacao", "variacao": 0},
        "recuperacao": "determinacao",
        "descricao": "Na revelação, a Dona Célia fica ainda mais "
                     "autoritária: ereta, olhar firme, gestos de comando.",
    },
}

ESTADOS_APOS_EVENTO_GENERICOS: dict[str, dict] = {
    "queda": {
        "compor": {"cabeca_tilt": 12.0, "inclinacao": -6.0, "squash_y": 0.96,
                   "braco_f": 20.0, "braco_t": 15.0},
        "cabeca": {"expressao": "dor", "variacao": 1},
        "recuperacao": "triste",
        "descricao": "Depois da queda, o personagem fica curvado e com dor; "
                     "a recuperação é lenta.",
    },
    "impacto": {
        "compor": {"cabeca_tilt": 10.0, "inclinacao": -8.0, "squash_y": 0.97},
        "cabeca": {"expressao": "dor", "variacao": 2},
        "recuperacao": "neutro",
        "descricao": "Depois do impacto, o personagem protege o corpo e "
                     "recua; volta ao neutro com a recuperação.",
    },
    "susto": {
        "compor": {"cabeca_tilt": 0.0, "inclinacao": -2.0, "squash_y": 1.0},
        "cabeca": {"expressao": "choque", "variacao": 1},
        "recuperacao": "neutro",
        "descricao": "Depois do susto, o personagem fica parado e "
                     "arregalado por um instante.",
    },
}


def estado_apos_evento(personagem_id: str, evento: str,
                       t_recuperacao: float = 0.0) -> dict:
    """Estado emocional/comportamental DEPOIS de um evento intenso (§4).
    Devolve {"compor": {...}, "cabeca": {...}, "descricao": ...} — os
    kwargs de compor() já misturados com o neutro por t_recuperacao
    (0 = no auge do estado; 1 = totalmente recuperado). A "cabeca" traz
    expressao/olhar_dx/variacao para compor()."""
    t = max(0.0, min(1.0, float(t_recuperacao)))
    base = ESTADOS_APOS_EVENTO.get((personagem_id, evento))
    if base is None:
        base = ESTADOS_APOS_EVENTO_GENERICOS.get(evento)
    if base is None:
        opcoes = sorted({e for (_, e) in ESTADOS_APOS_EVENTO}
                        | set(ESTADOS_APOS_EVENTO_GENERICOS))
        raise KeyError(f"evento desconhecido: {evento!r} (opções: {opcoes})")
    compor: dict = {}
    for k, v in base["compor"].items():
        neutro = 1.0 if k == "squash_y" else 0.0
        compor[k] = v + (neutro - v) * t
    cabeca = dict(base["cabeca"])
    if t >= 1.0:
        cabeca["expressao"] = "neutro"
    elif t >= 0.6:
        cabeca["expressao"] = base.get("recuperacao", "neutro")
    return {"compor": compor, "cabeca": cabeca,
            "descricao": base["descricao"]}


# ---------------------------------------------------------------------------
# §10/§11 — storyboard do piloto: a pose-chave de cada personagem em cada
# cena C0–C6 (ancorado em piloto_drama_2026-12-06/correcao_v2:
# plano_animacao_2d.json + falas_timing.json + roteiro_drama.txt).
# tipo: "gesto" (GESTOS), "pose" (POSE_SEGURAR), "luta" (POSE_LUTA),
# "acao" (ciclo_andar no instante t), "estado" (estado_apos_evento).
# pose_cena() devolve None quando o personagem não está na cena.
# ---------------------------------------------------------------------------
STORYBOARD_C0_C6: dict[int, dict[str, dict]] = {
    0: {
        "luna": {"tipo": "pose", "ref": "balde", "expressao": "neutro",
                 "legenda": "C0 — Luna limpa o escritório com o balde."},
    },
    1: {
        "rafael": {"tipo": "gesto", "ref": "apontar", "expressao": "bravo",
                   "legenda": "C1 — Rafael grita: 'Faxineira não entra na "
                              "sala de reunião!'"},
        "luna": {"tipo": "gesto", "ref": "encolher_ombros",
                 "expressao": "vergonha",
                 "legenda": "C1 — Luna encolhe, cabeça baixa, sem responder."},
    },
    2: {
        "luna": {"tipo": "gesto", "ref": "recolher", "expressao": "triste",
                 "legenda": "C2 — Luna recolhe tudo em silêncio."},
        "dona_celia": {"tipo": "gesto", "ref": "consolar",
                       "expressao": "preocupacao",
                       "legenda": "C2 — Célia: 'Eu vi tudo, querida.'"},
    },
    3: {
        "dona_celia": {"tipo": "gesto", "ref": "aceno_autoridade",
                       "expressao": "determinacao",
                       "legenda": "C3 — Célia chama Rafael à presidência."},
        "rafael": {"tipo": "acao", "ref": "andar", "t": 0.12,
                   "expressao": "entusiasmo",
                   "legenda": "C3 — Rafael: 'Finalmente, a minha promoção!'"},
    },
    4: {
        "rafael": {"tipo": "gesto", "ref": "ajustar_gravata",
                   "expressao": "entusiasmo",
                   "legenda": "C4 — Rafael entra sorrindo: 'Bom dia! Vim "
                              "assinar a minha promoção!'"},
        "dona_celia": {"tipo": "gesto", "ref": "mao_cintura",
                       "expressao": "determinacao",
                       "legenda": "C4 — Célia: 'Sente-se, Rafael. A reunião "
                                  "já começou.'"},
    },
    5: {
        "dona_celia": {"tipo": "gesto", "ref": "mostrar_documento",
                       "expressao": "determinacao",
                       "legenda": "C5 — Célia mostra a escritura do prédio."},
        "luna": {"tipo": "estado", "ref": "revelacao",
                 "expressao": "determinacao", "variante": "presidencia",
                 "legenda": "C5 — Luna, de terno: 'Hoje a reunião é sobre "
                            "a sua demissão.'"},
        "rafael": {"tipo": "gesto", "ref": "congelar", "expressao": "choque",
                   "legenda": "C5 — Rafael congela ao ver a Luna na "
                              "presidência."},
    },
    6: {
        "luna": {"tipo": "luta", "ref": "comemoracao", "expressao": "triunfo",
                 "variante": "presidencia",
                 "legenda": "C6 — Luna: 'Comenta PARTE 2 para ver a "
                            "reviravolta!'"},
        "rafael": {"tipo": "estado", "ref": "demissao",
                   "expressao": "frustracao",
                   "legenda": "C6 — Rafael derrotado, cabeça baixa."},
    },
}


def pose_cena(personagem_id: str, cena: int) -> dict | None:
    """Pose-chave do personagem na cena C0–C6 do piloto (§11).
    Devolve {"compor": {...}, "legenda": ..., "variante": ...} ou None
    quando o personagem não está na cena. Os kwargs de "compor" já
    incluem a expressão da cena."""
    cena = int(cena)
    if cena not in STORYBOARD_C0_C6:
        raise KeyError(f"cena desconhecida: {cena} (opções: 0–6)")
    item = STORYBOARD_C0_C6[cena].get(personagem_id)
    if item is None:
        return None
    tipo, ref = item["tipo"], item.get("ref", "")
    if tipo == "gesto":
        kw = gesto(personagem_id, ref)
    elif tipo == "pose":
        kw = pose_para(ref)
    elif tipo == "luta":
        kw = pose_luta(ref)
    elif tipo == "acao":
        kw = ciclo_andar(personagem_id, item.get("t", 0.25))
    elif tipo == "estado":
        kw = estado_apos_evento(personagem_id, ref)["compor"]
    else:
        kw = {}
    kw = dict(kw)
    kw["expressao"] = item.get("expressao", kw.get("expressao", "neutro"))
    return {"compor": kw, "legenda": item["legenda"],
            "variante": item.get("variante", "")}
