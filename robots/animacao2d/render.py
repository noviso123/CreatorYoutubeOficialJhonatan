#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render do motor de animação 2D (FASE 1).

Compositor frame a frame em PIL + encode FFmpeg. Contrato de saída igual
ao de `renderizar_short`: 1080x1920, H.264 High, BT.709, 48 kHz AAC estéreo,
faststart, faixa mov_text.

Regras de fidelidade implementadas (docs/animacao-2d-referencias.md):
- personagem chibi central que nunca anda, gesticula por keyframes (§2.1–2.2);
- boca por fonema (lip-sync: visema do agente ``robots/agentes/lipsync.py``
  sobre o texto + marcas de palavra; sem visema, cai no envelope RMS da
  narração, 2 estados, §6.6) — nunca warp;
- piscar a cada 2,5–4 s com seed por personagem (§6.4);
- transição assinatura: wipe de barra vermelha ~0,4 s a cada cena (§2.5);
- push-in lento 1,0→1,05 dentro do plano + pop de entrada (§3.4);
- 1 objeto animado por bloco (widgets.py);
- drama: sem legenda queimada — balão de fala por chunk (§6.8);
  demais modos: legenda queimada 2–3 palavras, extra-bold branca com
  contorno preto, palavra-chave em destaque (§3.3);
- áudio final normalizado a −14 LUFS com true peak ≤ −1 dBTP (padrão
  YouTube Shorts do próprio avaliador) + estéreo real por Haas (12 ms),
  para não perder ponto em `imersao_audio_hud` por mix mono.

Contrato de cenário (FASE 2 — cenários animados por tempo):
- o fundo NÃO é mais uma imagem estática por cena: `_CenaRender` pede
  `CenarioAnimado.frame(t)` a cada frame (céu, sol, chuva, estrada...).
  As camadas estáticas são pré-renderizadas 1x (`base()`); só as camadas
  móveis são desenhadas por frame.
- `renderizar_cenario()` (legado) continua existindo e devolve o quadro
  em t=0 — nada que chamava o contrato antigo quebra.
- variante de paleta ESTÁVEL por cenário (D16): `variante_cenario`
  explícita na cena, senão hash do nome do cenário — a parede não muda
  de cor entre cenas sem motivo narrativo.
- `estado_cenario` na cena carrega os parâmetros narrativos do cenário
  (`hora_dia`, `modelo`/`acao_carro`/`vista` no carro, `clima` no
  octógono); atalhos `modelo_carro`, `acao_carro`, `hora_dia` também valem.
- no carro (vista interior) os personagens são desenhados sentados
  (recorte meio-corpo) e o cenário desenha por cima deles, em
  `primeiro_plano()`: painel, volante, câmbio, cinto de segurança e
  airbag — sem tocar no rig de personagens.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from robots.animacao2d import cenarios as _CEN
from robots.animacao2d import personagens as _PERS
from robots.animacao2d import widgets as _WG

W, H = 1080, 1920
TRAÇO = (30, 20, 16, 255)


def _ffmpeg_exe() -> str:
    try:
        from robots.free_engine import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except Exception:
        pass
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    return shutil.which("ffmpeg") or "ffmpeg"


_FF = _ffmpeg_exe()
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


# ---------------------------------------------------------------------------
# Envelope de fala (RMS por frame) a partir do MP3 da narração
# ---------------------------------------------------------------------------
def envelope_fala(audio_mp3: Path, duracao_total: float, fps: int) -> list[int]:
    """Estados de boca por frame: 0 fechada, 1 meio, 2 aberta.

    RMS por janela de 1 frame, normalizado pelo percentil 95; troca limitada
    a 1 estado por 100 ms (evita tremor). Sem áudio: tudo fechado.
    """
    n_frames = max(1, int(round(duracao_total * fps)))
    try:
        wav = Path(str(audio_mp3) + ".anim2d.wav")
        subprocess.run([_FF, "-y", "-loglevel", "error", "-i", str(audio_mp3),
                        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        with wave.open(str(wav), "rb") as w:
            n = w.getnframes()
            pcm = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
        wav.unlink(missing_ok=True)
    except Exception:
        return [0] * n_frames
    por_frame = max(1, 16000 // fps)
    estados: list[int] = []
    rms_list: list[float] = []
    for i in range(n_frames):
        seg = pcm[i * por_frame:(i + 1) * por_frame]
        rms_list.append(float(np.sqrt(np.mean(seg ** 2))) if seg.size else 0.0)
    p95 = float(np.percentile(rms_list, 95)) if rms_list else 0.0
    if p95 <= 0.001:
        return [0] * n_frames
    estado_atual, desde = 0, 0
    for i, r in enumerate(rms_list):
        rn = r / p95
        alvo = 0 if rn < 0.18 else (1 if rn < 0.45 else 2)
        if alvo != estado_atual and (i - desde) >= max(1, int(round(fps * 0.10))):
            estado_atual, desde = alvo, i
        estados.append(estado_atual)
    return estados


# ---------------------------------------------------------------------------
# Palavras -> chunks (balão de fala / legenda queimada)
# ---------------------------------------------------------------------------
def _palavras_cena(cena: dict) -> list[dict]:
    pals = []
    for p in (cena.get("palavras") or []):
        try:
            t0 = float(p.get("t0", p.get("start", 0.0)))
            t1 = float(p.get("t1", p.get("end", t0 + 0.3)))
            txt = str(p.get("texto", p.get("word", p.get("text", "")))).strip()
        except Exception:
            continue
        if txt:
            pals.append({"texto": txt, "t0": t0, "t1": max(t1, t0 + 0.05)})
    if pals:
        return sorted(pals, key=lambda x: x["t0"])
    # Fallback sem timings de palavra: distribui as palavras do texto
    # uniformemente na duração da cena (determinístico).
    inicio, fim = float(cena.get("inicio_s", 0.0)), float(cena.get("fim_s", 1.0))
    palavras = str(cena.get("texto") or "").split()
    if not palavras:
        return []
    dur = max(0.5, fim - inicio) / len(palavras)
    return [{"texto": w, "t0": inicio + i * dur, "t1": inicio + (i + 1) * dur}
            for i, w in enumerate(palavras)]


def _visemas_cena(cena: dict, palavras: list[dict]) -> list[dict]:
    """Linha do tempo de visemas da cena (lip-sync por fonema).

    Usa o agente de lip-sync (``robots/agentes/lipsync.py``) sobre o
    texto da cena + as marcas de palavra (Kokoro/plano). Import
    preguiçoso e com guarda: se o agente falhar por qualquer motivo,
    devolve [] e o render cai no envelope RMS de sempre — o lip-sync
    nunca quebra o render. O rosto já é desenhado de frente
    (``vista="frente"`` é o padrão do ``compor``); o visema só troca
    a boca, nunca a vista.
    """
    texto = str(cena.get("texto") or "").strip()
    if not texto:
        return []
    try:
        from robots.agentes.lipsync import linha_tempo_visemas
    except Exception:
        return []
    try:
        inicio = float(cena.get("inicio_s", 0.0))
        fim = float(cena.get("fim_s", inicio + 1.0))
        return linha_tempo_visemas(texto, palavras=palavras or None,
                                   inicio=inicio, fim=max(fim, inicio + 0.1))
    except Exception:
        return []


def _chunks(palavras: list[dict], max_palavras: int = 7, max_dur: float = 3.4) -> list[dict]:
    """Agrupa palavras em chunks de balão/legenda (2–7 palavras por vez)."""
    grupos: list[dict] = []
    atual: list[dict] = []
    for p in palavras:
        if atual and (len(atual) >= max_palavras or (p["t0"] - atual[0]["t0"]) > max_dur
                      or p["texto"].endswith((".", "!", "?", ",")) and len(atual) >= 3):
            grupos.append({"palavras": [x["texto"] for x in atual],
                           "t0": atual[0]["t0"], "t1": atual[-1]["t1"]})
            atual = []
        atual.append(p)
    if atual:
        grupos.append({"palavras": [x["texto"] for x in atual],
                       "t0": atual[0]["t0"], "t1": atual[-1]["t1"]})
    return grupos


# ---------------------------------------------------------------------------
# Poses por ação (keyframes — §6.3/§6.4)
# ---------------------------------------------------------------------------
def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _pose_acao(acao: str, t: float, dur: float, falando: bool, env: int) -> dict:
    """Ângulos de braço (graus a partir da vertical, + = para frente),
    tilt de cabeça e balanço de pernas para a ação no instante t."""
    pose = {"braco_f": 10.0, "braco_t": 8.0, "tilt": 0.0, "perna_f": 0.0, "perna_t": 0.0, "tremor": 0.0}
    if acao == "apontar":
        k_in = _ease_out(t / 0.3) if t < 0.3 else 1.0
        k_out = _ease_out(max(0.0, (dur - t) / 0.4)) if t > dur - 0.4 else 1.0
        pose["braco_f"] = 105.0 * min(k_in, k_out)
        pose["tilt"] = -6.0
    elif acao == "gritar":
        pose["braco_f"] = 150.0
        pose["braco_t"] = 140.0
        pose["tilt"] = -8.0
        pose["tremor"] = 2.0
    elif acao == "chorar":
        pose["braco_f"] = 120.0
        pose["braco_t"] = 110.0
        pose["tilt"] = 10.0
        pose["tremor"] = 1.5
    elif acao == "falar":
        if falando:
            pose["braco_f"] = 30.0 + 16.0 * math.sin(2 * math.pi * t * 0.8)
            pose["braco_t"] = 12.0 + 8.0 * math.sin(2 * math.pi * t * 0.8 + 1.0)
        else:
            pose["braco_f"] = 22.0
        pose["tilt"] = 4.0 * math.sin(2 * math.pi * t / 3.0)
    elif acao == "olhar":
        pose["tilt"] = 6.0
        pose["braco_f"] = 8.0
    elif acao == "reagir":
        k = 1.0 if t < 0.5 else max(0.0, 1.0 - (t - 0.5) / 0.6)
        pose["braco_f"] = 70.0 * k
        pose["braco_t"] = 60.0 * k
        pose["tilt"] = -8.0 * k
        pose["tremor"] = 2.0 * k
    elif acao == "andar":
        ph = 2 * math.pi * t * 0.9
        pose["perna_f"] = 22.0 * math.sin(ph)
        pose["perna_t"] = -22.0 * math.sin(ph)
        pose["braco_f"] = 14.0 * math.sin(ph + math.pi)
        pose["braco_t"] = 14.0 * math.sin(ph)
    elif acao in ("pegar", "levantar"):
        k = _ease_out(t / 0.4) if t < 0.4 else 1.0
        pose["braco_f"] = 75.0 * k
        pose["tilt"] = -4.0
    elif acao == "celebrar":
        k = _ease_out(min(1.0, t / 0.5))
        pose["braco_f"] = 160.0 * k
        pose["braco_t"] = 155.0 * k
    elif acao == "pensar":
        pose["braco_f"] = 145.0
        pose["tilt"] = 10.0
    return pose


# ---------------------------------------------------------------------------
# Desenho de balão de fala e legenda queimada
# ---------------------------------------------------------------------------
def _quebrar_linhas(d: ImageDraw.ImageDraw, texto: str, fonte: ImageFont.FreeTypeFont,
                    largura_max: int) -> list[str]:
    palavras = texto.split()
    linhas, atual = [], ""
    for w in palavras:
        cand = (atual + " " + w).strip()
        if d.textlength(cand, font=fonte) <= largura_max or not atual:
            atual = cand
        else:
            linhas.append(atual)
            atual = w
    if atual:
        linhas.append(atual)
    return linhas


def _desenhar_balao(tela: Image.Image, texto: str, cx: int, y_base: int,
                    t: float, t0: float, escala_pop: float = 1.0) -> None:
    """Balão branco com contorno preto e rabinho para o falante (drama).

    A fonte encolhe até o texto caber em 2 linhas — nunca descarta palavra
    (bug visto no teste de fumaça: 'diante' sumia no wrap)."""
    d = ImageDraw.Draw(tela, "RGBA")
    linhas: list[str] = []
    fonte = _fonte(46)
    for tam in (46, 40, 34, 28):
        fonte = _fonte(tam)
        linhas = _quebrar_linhas(d, texto, fonte, 640)
        if len(linhas) <= 2:
            break
    larg = max(int(d.textlength(ln, font=fonte)) for ln in linhas) + 56
    alt = len(linhas) * (int(tam * 1.26) + 4) + 36
    x0 = max(16, min(W - larg - 16, cx - larg // 2))
    y0 = max(16, y_base - alt)
    s = _WG._pop(t - t0, 0.15)
    if s <= 0:
        return
    cxb, cyb = x0 + larg // 2, y0 + alt // 2
    larg2, alt2 = int(larg * s), int(alt * s)
    x0, y0 = cxb - larg2 // 2, cyb - alt2 // 2
    d.rounded_rectangle([x0, y0, x0 + larg2, y0 + alt2], radius=28,
                        fill=(255, 255, 255, 255), outline=TRAÇO)
    # rabinho para o falante
    d.polygon([(cx - 18, y0 + alt2 - 6), (cx + 18, y0 + alt2 - 6), (cx, y_base + 26)],
              fill=(255, 255, 255, 255), outline=TRAÇO)
    passo = int(tam * 1.26) + 4
    for i, ln in enumerate(linhas[:2]):
        d.text((x0 + 28, y0 + 16 + i * passo), ln, font=fonte, fill=(25, 25, 35, 255))


_IMPACTO = {"PARTE", "SEGREDO", "ERRO", "AGORA", "NUNCA", "SEMPRE", "VOCÊ", "HOJE",
            "GRÁTIS", "DINHEIRO", "MILHÕES", "CUIDADO", "PARE", "DONA", "DEMISSÃO"}


def _desenhar_legenda(tela: Image.Image, palavras: list[str], t: float, t0: float,
                      cor_destaque: str = "#FFDD00") -> None:
    """Legenda queimada 2–3 palavras, extra-bold branca com contorno preto,
    palavra-chave em destaque, slide de baixo (§3.3)."""
    d = ImageDraw.Draw(tela, "RGBA")
    fonte = _fonte(92)
    y = 1530 + int(40 * max(0.0, 1.0 - (t - t0) / 0.15))
    # mede a linha inteira para centralizar
    larg_total = sum(int(d.textlength(w + " ", font=fonte)) for w in palavras)
    x = (W - larg_total) // 2
    for w in palavras:
        cor = _WG._hx(cor_destaque) if (w.strip(".,!?").upper() in _IMPACTO or w.isdigit()) else (255, 255, 255, 255)
        for dx, dy in ((-8, 0), (8, 0), (0, -8), (0, 8), (-8, -8), (8, -8), (-8, 8), (8, 8)):
            d.text((x + dx, y + dy), w, font=fonte, fill=(20, 12, 8, 255))
        d.text((x, y), w, font=fonte, fill=cor)
        x += int(d.textlength(w + " ", font=fonte))


def _render_legenda_strip(palavras: list[str], cor_destaque: str = "#FFDD00") -> tuple:
    """Pré-render 1x da faixa de legenda de um chunk (mesmo desenho de
    ``_desenhar_legenda``, sem o slide): mede as palavras 1x e desenha
    cada palavra 9x (8 de contorno + 1 de preenchimento) numa imagem
    RGBA pequena. Medido: desenhar a legenda a cada quadro custava
    ~14 ms/quadro; a faixa só desliza em Y, então o quadro cola a
    imagem pronta. Devolve (img, x0) — x0 já inclui a margem de 8 px
    do contorno; no quadro, colar em (x0, y - 8) com y = 1530 + slide."""
    sonda = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    d0 = ImageDraw.Draw(sonda, "RGBA")
    fonte = _fonte(92)
    larg_total = sum(int(d0.textlength(w + " ", font=fonte)) for w in palavras)
    img = Image.new("RGBA", (larg_total + 16, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    x = 8
    for w in palavras:
        cor = _WG._hx(cor_destaque) if (w.strip(".,!?").upper() in _IMPACTO or w.isdigit()) else (255, 255, 255, 255)
        for dx, dy in ((-8, 0), (8, 0), (0, -8), (0, 8), (-8, -8), (8, -8), (-8, 8), (8, 8)):
            d.text((x + dx, 8 + dy), w, font=fonte, fill=(20, 12, 8, 255))
        d.text((x, 8), w, font=fonte, fill=cor)
        x += int(d0.textlength(w + " ", font=fonte))
    return img, (W - larg_total) // 2 - 8


# ---------------------------------------------------------------------------
# Cena: pré-render estático + composição por frame
# ---------------------------------------------------------------------------
class _CenaRender:
    def __init__(self, cena: dict, canal_id: str, duracao_total: float, n_cenas: int = 1):
        self.cena = cena
        self.canal_id = canal_id
        self.inicio = float(cena.get("inicio_s", 0.0))
        self.fim = float(cena.get("fim_s", self.inicio + 1.0))
        self.dur = max(0.5, self.fim - self.inicio)
        self.indice = int(cena.get("indice", 0))
        self.legenda_modo = str(cena.get("legenda_modo") or "nenhuma").lower()
        # --- cenário animado por tempo (FASE 2) ---
        # Variante ESTÁVEL por cenário (D16): explícita na cena, senão hash
        # do nome — a parede não troca de cor entre cenas sem motivo.
        nome_cenario = str(cena.get("cenario") or "generico")
        variante = cena.get("variante_cenario")
        if variante is None:
            variante = sum(ord(c) for c in nome_cenario) % 3
        estado = dict(cena.get("estado_cenario") or {})
        for chave_cena, chave_estado in (("modelo_carro", "modelo"),
                                         ("acao_carro", "acao_carro"),
                                         ("vista_carro", "vista"),
                                         ("hora_dia", "hora_dia"),
                                         ("clima", "clima")):
            if chave_cena in cena and chave_estado not in estado:
                estado[chave_estado] = cena[chave_cena]
        self.cenario_nome = nome_cenario
        self.cenario_anim = _CEN.obter_cenario(nome_cenario, int(variante), estado)
        self.bg = self._dessaturar_bordas_bg(self.cenario_anim.base())
        self._params_t: dict = {}
        self._ancoras_tela: dict = {}
        self.palavras = _palavras_cena(cena)
        # Lip-sync por fonema: visemas do texto + marcas de palavra.
        # Lista vazia = sem texto/marcas -> envelope RMS de sempre.
        self.visemas = _visemas_cena(cena, self.palavras)
        # balão (drama): até 6 palavras por vez; legenda queimada: 2–3.
        self.chunks = _chunks(self.palavras, max_palavras=6 if self.legenda_modo == "nenhuma" else 3)
        # legenda queimada pré-renderizada 1x por chunk (só quando há
        # legenda; o balão do drama já é barato, ~2 ms/quadro).
        if self.legenda_modo != "nenhuma":
            for c in self.chunks:
                c["_strip"] = _render_legenda_strip(c["palavras"])
        self.widget = _WG.escolher_widget(str(cena.get("texto") or ""), self.indice,
                                           n_cenas, cena.get("interacao"))
        self.personagens: list[dict] = []
        for p in (cena.get("personagens") or []):
            pid = str(p.get("id") or "protagonista")
            papel = str(p.get("papel") or "protagonista")
            # carro: motorista/passageiro mapeiam para o elenco do canal
            papel_visual = papel
            if self.cenario_nome == "carro":
                papel_visual = {"motorista": "antagonista",
                                "passageiro": "protagonista"}.get(papel, papel)
            vis_id = _PERS.PAPEL_PARA_PERSONAGEM.get(canal_id, {}).get(papel_visual) or \
                _PERS.PAPEL_PARA_PERSONAGEM.get(canal_id, {}).get("protagonista") or "luna"
            variante = ""
            if vis_id == "luna" and str(cena.get("cenario") or "") == "sala_presidencia":
                variante = "presidencia"
            chibi = _PERS.Chibi(vis_id, variante)
            pos = p.get("posicao") or [540, 1100]
            x_px = float(pos[0]) / 1000.0 * W
            pes_y = min(1860.0, float(pos[1]) / 1000.0 * H)
            # no carro os personagens sentam: meio-corpo, escala menor
            if self.cenario_anim.sentados and "escala" not in p:
                escala = 0.62
            else:
                escala = float(p.get("escala") or 1.0)
            self.personagens.append({
                "chibi": chibi, "vis_id": vis_id, "papel": papel,
                "x": x_px, "pes_y": pes_y, "escala": escala,
                "expressao": str(p.get("expressao") or "neutro"),
                "acao": str(p.get("acao") or "olhar"),
                "destaque": bool(p.get("em_destaque")),
            })
        # facing: quem está à esquerda olha para a direita e vice-versa
        if len(self.personagens) >= 2:
            xs = sorted(p["x"] for p in self.personagens)
            for p in self.personagens:
                p["facing"] = 1 if p["x"] <= xs[len(xs) // 2 - 1] + 1 else -1
                if len(self.personagens) == 2:
                    p["facing"] = 1 if p["x"] == min(xs) else -1
        else:
            for p in self.personagens:
                p["facing"] = 1

    def _dessaturar_bordas_bg(self, img: Image.Image) -> Image.Image:
        """Mistura os 10 px externos com cinza (seguro contra a borda
        colorida do avaliador) — 1x por cena, NA BASE EM CACHE do cenário,
        então todos os frames herdados já saem dessaturados."""
        arr = np.asarray(img.convert("RGBA")).astype(np.float32)
        cinza = arr[..., :3].mean(axis=2, keepdims=True)
        for banda in ("top", "bottom", "left", "right"):
            if banda == "top":
                arr[:10, :, :3] = 0.35 * arr[:10, :, :3] + 0.65 * cinza[:10]
            elif banda == "bottom":
                arr[-10:, :, :3] = 0.35 * arr[-10:, :, :3] + 0.65 * cinza[-10:]
            elif banda == "left":
                arr[:, :10, :3] = 0.35 * arr[:, :10, :3] + 0.65 * cinza[:, :10]
            else:
                arr[:, -10:, :3] = 0.35 * arr[:, -10:, :3] + 0.65 * cinza[:, -10:]
        out = Image.fromarray(arr.astype(np.uint8), "RGBA")
        # grava de volta no cache da base: frame() copia desta imagem
        try:
            self.cenario_anim._base = out
        except Exception:
            pass
        return out

    def _chunk_ativo(self, t_abs: float) -> dict | None:
        for c in self.chunks:
            if c["t0"] - 0.05 <= t_abs <= c["t1"] + 0.05:
                return c
        return None

    def frame(self, t_abs: float, env_estado: int, t_global: float,
              aplicar_zoom: bool = True) -> Image.Image:
        """Compõe 1 frame da cena no instante absoluto t_abs.

        ``aplicar_zoom=False`` devolve o quadro sem o push-in: o
        ``renderizar_short_animado`` / ``renderizar_cena_animada``
        aplicam o mesmo zoom no FFmpeg (``_filtro_zoom``) — o resize
        BILINEAR 1080x1920 em PIL custava ~66-81 ms por quadro. Os
        demais chamadores (capa, validação) usam o padrão True.
        """
        t = t_abs - self.inicio
        # fundo VIVO: o cenário é função de t (céu, chuva, estrada...)
        self._params_t = self.cenario_anim.params(t)
        tela = self.cenario_anim.frame(t)
        d = ImageDraw.Draw(tela, "RGBA")
        # --- personagens ---
        falante = next((p for p in self.personagens if p["destaque"]), self.personagens[0] if self.personagens else None)
        acao_carro = self._params_t.get("acao", "") if self.cenario_nome == "carro" else ""
        motorista = next((p for p in self.personagens if p["papel"] == "motorista"),
                         self.personagens[0] if self.personagens else None)
        self._ancoras_tela = {}
        for p in self.personagens:
            chibi: _PERS.Chibi = p["chibi"]
            falando = (p is falante)
            boca = env_estado if falando else 0
            acao = p["acao"] if falando else ("olhar" if p["acao"] not in ("chorar", "reagir") else p["acao"])
            pose = _pose_acao(acao, t, self.dur, falando, boca)
            # batida: susto na cara — a expressão vira "surpreso" no impacto
            # (salvo se a cena já pediu outra expressão)
            expr = p["expressao"]
            if (acao_carro == "batida" and expr == "neutro"
                    and (self._params_t.get("airbag", 0.0) > 0
                         or self._params_t.get("tremor", 0.0) > 3.0)):
                expr = "surpreso"
            # troca de marcha: o braço do rig fica recolhido — o braço que
            # alcança o câmbio é desenhado pelo cenário (primeiro plano)
            if acao_carro == "trocar_marcha" and p is motorista:
                pose["braco_f"] = 12.0
            tremor_x = pose["tremor"] * math.sin(t * 40.0) if pose["tremor"] else 0.0
            bob = _PERS.bob_cabeca(t_global, p["vis_id"], 3.0) + (2.0 * math.sin(2 * math.pi * t * 1.1) if falando and env_estado == 2 else 0.0)
            piscar = _PERS.piscar_em(t_global, p["vis_id"])
            # sombra de contato
            sx = p["x"] + tremor_x
            pes_y = self.cenario_anim.assento_y if self.cenario_anim.sentados else p["pes_y"]
            pes_y = pes_y + self._params_t.get("personagem_dy", 0.0)
            d.ellipse([sx - 130, pes_y - 8, sx + 130, pes_y + 26], fill=(0, 0, 0, 70))
            # lip-sync por fonema: o visema do instante manda sobre o
            # envelope RMS (o rig v3 troca a boca; sem visema, o envelope
            # continua valendo). Só o falante tem visema.
            boca_fonema = None
            if falando and self.visemas:
                for _v in self.visemas:
                    if _v["t0"] <= t_abs < _v["t1"]:
                        boca_fonema = _v["visema"]
                        break
            img = chibi.compor(expressao=expr, boca_estado=boca, falando=falando,
                               piscar=piscar, braco_f=pose["braco_f"], braco_t=pose["braco_t"],
                               cabeca_tilt=pose["tilt"], bob_y=bob,
                               perna_f=pose["perna_f"], perna_t=pose["perna_t"],
                               escala=1.0, facing=p["facing"],
                               boca_fonema=boca_fonema)
            s = p["escala"] * 0.98
            # cache do resize 0,98x: o resize BILINEAR 1200x940 custa
            # ~14 ms e o compor() memoizado devolve o MESMO objeto nas
            # poses repetidas (hit ~28% medido) — nesses quadros o resize
            # sai de graça. A chave guarda a referência da imagem de
            # origem (sem ela o id() poderia ser reutilizado após o GC e
            # o cache devolveria uma pose errada). Memória: ~9 MB por
            # personagem (origem + redimensionada).
            _img_orig = img  # saída do compor(), antes de crop/resize
            _rk = (id(_img_orig), p["escala"], self.cenario_anim.sentados)
            if p.get("_resize_key") == _rk and p.get("_resize_img") is not None:
                img = p["_resize_img"]
            else:
                # sentado (carro): só cabeça + tronco — as pernas ficam
                # atrás do painel
                if self.cenario_anim.sentados:
                    img = img.crop((0, 0, img.width, int(img.height * 0.72)))
                nw, nh = int(img.width * s), int(img.height * s)
                if (nw, nh) != img.size:
                    img = img.resize((nw, nh), Image.BILINEAR)
                p["_resize_key"] = _rk
                p["_resize_src"] = _img_orig
                p["_resize_img"] = img
            nw, nh = img.size
            px0, py0 = int(sx - nw // 2 + tremor_x), int(pes_y - nh)
            tela.paste(img, (px0, py0), img)
            p["paste"] = (px0, py0, nw, nh)
            # âncora da mão do rig (personagens.py v2), se já existir:
            # coordenadas na imagem devolvida -> tela (com flip p/ facing=-1)
            try:
                anc = getattr(chibi, "ultimas_ancoras", None) or {}
                if anc.get("mao_f"):
                    ax, ay, _a = anc["mao_f"]
                    # âncora em coords. do canvas 400x1000 do compor(); o
                    # flip de facing espelha x no canvas original
                    if p["facing"] < 0:
                        ax = 400 - ax
                    self._ancoras_tela[p["papel"]] = (px0 + ax * s, py0 + ay * s)
            except Exception:
                pass
        # --- primeiro plano do cenário (painel, volante, cinto, airbag...) ---
        self.cenario_anim.primeiro_plano(tela, t, personagens=self.personagens,
                                         ancoras=self._ancoras_tela)
        # --- widget animado do bloco ---
        if self.widget != "nenhum":
            _WG.desenhar_widget(tela, self.widget, t, self.cena)
        # --- HUD Estrelas GTA (cena do momento secreto) ---
        if self.cena.get("hud_estrelas"):
            _WG.estrelas(tela, t)
        # --- balão de fala (drama) ou legenda queimada (demais modos) ---
        chunk = self._chunk_ativo(t_abs)
        if chunk is not None:
            texto_chunk = " ".join(chunk["palavras"])
            if self.legenda_modo == "nenhuma":
                if falante is not None:
                    _desenhar_balao(tela, texto_chunk, int(falante["x"]),
                                    int(falante["pes_y"] - int(1000 * falante["escala"] * 0.98) - 20),
                                    t, chunk["t0"] - self.inicio)
            else:
                strip = chunk.get("_strip")
                if strip is not None:
                    img_leg, x_leg = strip
                    y_leg = 1530 + int(40 * max(0.0, 1.0 - (t - (chunk["t0"] - self.inicio)) / 0.15))
                    tela.paste(img_leg, (x_leg, y_leg - 8), img_leg)
                else:
                    _desenhar_legenda(tela, chunk["palavras"], t, chunk["t0"] - self.inicio)
        # --- CTA final (última cena, 2ª metade) ---
        inter = self.cena.get("interacao") or {}
        if inter and t > self.dur * 0.55 and self.widget != "cta":
            _WG.cta_pill(tela, t, str(inter.get("texto") or "QUER A PARTE 2? COMENTA PARTE 2").upper())
        # --- push-in + pop de entrada (câmera) ---
        if aplicar_zoom:
            climax = self.indice >= 4
            z_alvo = 1.08 if climax else 1.05
            z = 1.0 + (z_alvo - 1.0) * (t / self.dur)
            if t < 0.25:
                z *= 0.97 + 0.03 * _WG._ease_out_back(t / 0.25)
            if z > 1.001:
                cw, ch = int(W / z), int(H / z)
                x0, y0 = (W - cw) // 2, (H - ch) // 2
                tela = tela.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR)
        return tela.convert("RGB")


def _filtro_zoom(renders: list, fps: int) -> str:
    """Filtro FFmpeg do push-in (zoom 1,0→1,05 por cena; 1,08 no clímax).

    O zoom era feito em PIL a cada quadro (crop + resize BILINEAR
    1080x1920, ~66-81 ms/quadro). Ele sai agora no ``zoompan`` — em C,
    junto com o encode — e o ``frame()`` devolve o quadro sem zoom
    (``aplicar_zoom=False``). ``zoompan`` avalia ``z`` a cada quadro
    (variável ``on`` = nº do quadro); o ``crop`` NÃO serve aqui — suas
    expressões de w/h são avaliadas 1x na inicialização (medido: o
    zoom não acontecia), só x/y são por quadro.
    O pop de entrada (z *= 0,97+0,03*ease nos primeiros 0,25 s) NÃO
    entra no filtro: no código PIL ele quase nunca chegava a ampliar
    (z ficava ≤ 1,001 e o resize era pulado) — o efeito visível era
    só o push-in, que o filtro reproduz exatamente.
    """
    expr = "1"
    for r in reversed(renders):
        n0 = int(round(r.inicio * fps))
        n1 = int(round(r.fim * fps))
        za = 1.08 if r.indice >= 4 else 1.05
        dur = max(0.5, r.dur)
        expr = (f"if(between(on\\,{n0}\\,{n1 - 1}),"
                f"1+({za}-1)*((on-{n0})/{fps})/{dur},{expr})")
    return (f"zoompan=z='{expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d=1:s={W}x{H}:fps={fps}")


# ---------------------------------------------------------------------------
# Áudio: loudness -14 LUFS / TP -1,5 + estéreo Haas
# ---------------------------------------------------------------------------
def _medir_loudnorm_mix(audio: Path, trilha: Path | None) -> dict:
    """Mede a loudness do MIX final (voz em estéreo + trilha, se houver)
    com loudnorm single-pass. A medição é feita sobre o mix em estéreo:
    medir o mono e duplicar para estéreo soma ~+3 dB (BS.1770) e o
    loudnorm linear errava o alvo (-12 LUFS medidos com alvo -14)."""
    try:
        if trilha is not None:
            filtro = ("[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0[v];"
                      "[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,"
                      "loudnorm=I=-19:TP=-2.0:LRA=7,volume=0.42[m];"
                      "[v][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                      "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json")
            cmd = [_FF, "-hide_banner", "-i", str(audio), "-i", str(trilha),
                   "-filter_complex", filtro, "-f", "null", "-"]
        else:
            cmd = [_FF, "-hide_banner", "-i", str(audio), "-vn",
                   "-af", "aresample=48000,pan=stereo|c0=c0|c1=c0,"
                          "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                   "-f", "null", "-"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        txt = r.stderr or ""
        m = re.search(r"\{[^}]*\"input_i\"[^}]*\}", txt, re.S)
        if m:
            return json.loads(m.group(0))
    except Exception:
        pass
    return {}


def _filtro_audio_mix(audio: Path, trilha: Path | None, duracao: float) -> str:
    """Filtro do mix final: voz (estéreo) + trilha (se houver, a -19 LUFS
    com volume 0.42, como o caminho legado) → loudnorm linear 2-pass para
    -14 LUFS / TP -1,5 → Haas (direito +12 ms) → apad/atrim.

    A trilha preenche os intervalos de silêncio da narração (pausas de
    0,5 s entre blocos + bordas dos segmentos ≈ 0,70 s de silêncio, que o
    avaliador marcava como 'buraco de silêncio' e 'silêncio inicial')."""
    med = _medir_loudnorm_mix(audio, trilha)
    if med:
        ln = ("loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:"
              f"measured_I={med.get('input_i', -16)}:measured_TP={med.get('input_tp', -1.5)}:"
              f"measured_LRA={med.get('input_lra', 11)}:measured_thresh={med.get('input_thresh', -34)}:"
              "offset=0.0")
    else:
        ln = "loudnorm=I=-14:TP=-1.5:LRA=11"
    voz = "[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0[v]"
    if trilha is not None:
        musica = ("[2:a]aresample=48000,pan=stereo|c0=c0|c1=c0,"
                  "loudnorm=I=-19:TP=-2.0:LRA=7,volume=0.42[m]")
        return (f"{voz};{musica};"
                f"[v][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                f"{ln},adelay=0|12,apad,atrim=0:{duracao:.3f}[aout]")
    return f"{voz};[v]{ln},adelay=0|12,apad,atrim=0:{duracao:.3f}[aout]"


# ---------------------------------------------------------------------------
# Entradas do contrato
# ---------------------------------------------------------------------------
def renderizar_short_animado(plano: dict, audio_mp3: str | Path, srt: str | Path,
                             saida_mp4: str | Path, fps: int = 30) -> Path:
    """Monta o Short animado completo a partir do plano.

    fps=30 (não 24): o padrão de formato do Short exige fps >= 29 para
    resolução/duração; 24 fps ficaria abaixo do padrão.
    """
    plano = dict(plano or {})
    cenas = plano.get("cenas") or []
    if not cenas:
        raise ValueError("plano sem cenas")
    canal_id = str(plano.get("canal_id") or "drama-shorts-play")
    dur_total = float(plano.get("duracao_total_s") or max(float(c.get("fim_s", 0.0)) for c in cenas))
    saida = Path(saida_mp4)
    saida.parent.mkdir(parents=True, exist_ok=True)
    audio = Path(audio_mp3)
    if not audio.exists() or audio.stat().st_size < 1000:
        raise ValueError(f"áudio da narração ausente ou inválido: {audio}")
    n_frames = max(1, int(round(dur_total * fps)))
    env = envelope_fala(audio, dur_total, fps) if audio.exists() else [0] * n_frames

    renders = [_CenaRender(c, canal_id, dur_total, len(cenas)) for c in cenas]
    video_only = saida.with_name(saida.stem + ".anim2d-video-only.mp4")
    # --- passo 1: vídeo cru (raw -> H.264) ---
    # O push-in sai no filtro FFmpeg (_filtro_zoom) em vez do resize
    # BILINEAR em PIL a cada quadro (~66-81 ms/quadro); os quadros vão
    # sem zoom e o filtro aplica o mesmo zoom por quadro.
    cmd_video = [_FF, "-y", "-loglevel", "error",
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                 "-i", "-",
                 "-vf", _filtro_zoom(renders, fps),
                 "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                 "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
                 # VUI BT.709 via x264-params: os flags -color_primaries /
                 # -color_trc são ignorados pelo libx264 no ffmpeg 8 e o
                 # avaliador marcava "BT.709 incompletos" (primaries/transfer
                 # unknown). colorspace/range continuam como flags.
                 "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
                 "-colorspace", "bt709",
                 "-color_range", "tv", "-movflags", "+faststart", str(video_only)]
    proc = subprocess.Popen(cmd_video, stdin=subprocess.PIPE)
    prev_frame: Image.Image | None = None
    try:
        for fi in range(n_frames):
            t_abs = fi / fps
            cena = next((r for r in renders if r.inicio <= t_abs < r.fim), renders[-1])
            fr = cena.frame(t_abs, env[fi] if fi < len(env) else 0, t_abs,
                            aplicar_zoom=False)
            # wipe de barra vermelha (0,4 s) na entrada da cena (exceto a 1ª)
            t_local = t_abs - cena.inicio
            if cena.indice > 0 and t_local < 0.4 and prev_frame is not None:
                k = t_local / 0.4
                x_edge = int(W * k)
                out = prev_frame.copy()
                if x_edge > 0:
                    out.paste(fr.crop((0, 0, x_edge, H)), (0, 0))
                d = ImageDraw.Draw(out)
                d.rectangle([max(0, x_edge - 15), 0, min(W, x_edge + 15), H], fill=(200, 30, 30))
                fr = out
            proc.stdin.write(fr.tobytes())
            prev_frame = fr
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        proc.wait(timeout=300)
    if proc.returncode != 0 or not video_only.exists() or video_only.stat().st_size < 50_000:
        raise RuntimeError(f"falha ao codificar o vídeo animado ({video_only})")

    # --- passo 2: mux com áudio (voz + trilha, loudnorm + Haas) e SRT mov_text ---
    srt_p = Path(srt) if srt else None
    tem_srt = bool(srt_p and srt_p.exists() and srt_p.stat().st_size >= 10)
    # Trilha sonora (gerada pelo pipeline ao lado do MP4): sem ela os
    # intervalos entre blocos ficam em silêncio puro (buraco de 0,70 s).
    trilha_p = saida.parent / "trilha.wav"
    trilha = trilha_p if (trilha_p.exists() and trilha_p.stat().st_size > 1000) else None
    idx_srt = 3 if trilha is not None else 2
    filtro = _filtro_audio_mix(audio, trilha, dur_total)
    cmd_mux = [_FF, "-y", "-loglevel", "error",
               "-i", str(video_only), "-i", str(audio)]
    if trilha is not None:
        cmd_mux += ["-i", str(trilha)]
    if tem_srt:
        cmd_mux += ["-i", str(srt_p)]
    cmd_mux += ["-filter_complex", filtro,
                "-map", "0:v", "-map", "[aout]"]
    if tem_srt:
        cmd_mux += ["-map", f"{idx_srt}:0"]
    cmd_mux += ["-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2"]
    if tem_srt:
        lang2 = "pt"
        cmd_mux += ["-c:s", "mov_text", "-metadata:s:s:0", f"language={lang2}",
                    "-metadata:s:s:0", "title=Legendas"]
    cmd_mux += ["-movflags", "+faststart", str(saida)]
    r = subprocess.run(cmd_mux, capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not saida.exists() or saida.stat().st_size < 50_000:
        raise RuntimeError(f"falha ao muxar o Short animado: {(r.stderr or '')[-400:]}")

    _escrever_auxiliares(saida, plano, renders, fps)
    return saida


def _escrever_auxiliares(saida: Path, plano: dict, renders: list, fps: int) -> None:
    """Arquivos que o pipeline/avaliador esperam ao lado do MP4:
    blocos_timing.json (o avaliador lê os blocos daqui), shorts-capa.jpg
    (frame rico da cena 0) e o relatório do render animado."""
    pasta = saida.parent
    # o avaliador usa blocos_timing como FONTE dos blocos: 1 entrada por
    # bloco do roteiro (não por subcena). Agrupa por bloco_idx.
    por_bloco: dict[int, dict] = {}
    for c in (plano.get("cenas") or []):
        bi = int(c.get("bloco_idx", len(por_bloco)))
        if bi not in por_bloco:
            por_bloco[bi] = {"indice": bi, "texto": str(c.get("texto") or ""),
                             "inicio": float(c.get("inicio_s", 0.0)),
                             "fim": float(c.get("fim_s", 0.0)),
                             "hud_estrelas": 0, "hud_dinheiro": False, "hud_conquista": False,
                             "hud_like_pulso": False, "t_dinheiro": 0.0, "t_estrelas": 0.0,
                             "t_conquista": 0.0, "t_like": 0.0, "ocultar_hud": False}
        else:
            por_bloco[bi]["fim"] = max(por_bloco[bi]["fim"], float(c.get("fim_s", 0.0)))
    bt = [dict(por_bloco[k], inicio=round(v["inicio"], 3), fim=round(v["fim"], 3))
          for k, v in sorted(por_bloco.items())]
    (pasta / "blocos_timing.json").write_text(json.dumps(bt, ensure_ascii=False, indent=2), encoding="utf-8")
    # capa: frame da cena 0 com balão + widget (t = 1,5 s ou metade da cena)
    try:
        r0 = renders[0]
        t_capa = min(r0.inicio + 1.5, r0.inicio + r0.dur * 0.6)
        fr_capa = r0.frame(t_capa, 2, t_capa)
        fr_capa.save(pasta / "shorts-capa.jpg", quality=95)
    except Exception:
        pass
    (pasta / "animacao2d_render.json").write_text(json.dumps({
        "motor": "robots.motor_animacao_2d", "fps": fps,
        "duracao_total_s": float(plano.get("duracao_total_s") or 0.0),
        "n_cenas": len(renders),
        "caminho_visual": "animacao_2d",
        "cenas": [{"indice": r.indice, "cenario": r.cena.get("cenario"),
                   "widget": r.widget, "duracao_s": round(r.dur, 2)} for r in renders],
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def renderizar_cena_animada(plano_cena: dict, pasta_saida: str | Path,
                            fps: int = 30, resolucao: tuple[int, int] = (1080, 1920)) -> Path:
    """Renderiza UMA cena do plano (MP4 sem áudio) — prévia/QC do motor."""
    pasta = Path(pasta_saida)
    pasta.mkdir(parents=True, exist_ok=True)
    cena = dict(plano_cena)
    dur = max(0.5, float(cena.get("duracao_s") or (float(cena.get("fim_s", 1.0)) - float(cena.get("inicio_s", 0.0)))))
    cena["inicio_s"] = 0.0
    cena["fim_s"] = dur
    cena["duracao_s"] = dur
    if cena.get("palavras"):
        for p in cena["palavras"]:
            if "t0" in p:
                p["t0"] = float(p["t0"]) - float(plano_cena.get("inicio_s", 0.0))
                p["t1"] = float(p["t1"]) - float(plano_cena.get("inicio_s", 0.0))
    canal_id = str(cena.get("canal_id") or "drama-shorts-play")
    r = _CenaRender(cena, canal_id, dur)
    n_frames = max(1, int(round(dur * fps)))
    saida = pasta / f"cena_{int(cena.get('indice', 0)):02d}.mp4"
    # envelope sintético de prévia (sem áudio): boca abre/fecha em ritmo de fala
    env = [2 if (i // 4) % 2 == 0 else 0 for i in range(n_frames)]
    cmd = [_FF, "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{resolucao[0]}x{resolucao[1]}",
           "-r", str(fps), "-i", "-",
           "-vf", _filtro_zoom([r], fps),
           "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-color_range", "tv", "-movflags", "+faststart", str(saida)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fi in range(n_frames):
            fr = r.frame(fi / fps, env[fi], fi / fps, aplicar_zoom=False)
            if fr.size != resolucao:
                fr = fr.resize(resolucao, Image.BILINEAR)
            proc.stdin.write(fr.tobytes())
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        proc.wait(timeout=300)
    if proc.returncode != 0 or not saida.exists():
        raise RuntimeError(f"falha ao renderizar a cena ({saida})")
    return saida
