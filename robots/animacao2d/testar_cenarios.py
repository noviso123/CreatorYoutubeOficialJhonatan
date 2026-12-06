#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validação dos cenários animados (FASE 2) — quadros de teste + movimento.

Renderiza cada tipo de cenário em vários instantes t, mede a diferença
média entre instantes distantes (prova de que o cenário está VIVO) e
monta contact sheets para conferência visual.

Saída: ~/workspace/cenarios_validacao/
Uso: python3 -m robots.animacao2d.testar_cenarios
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from robots.animacao2d import cenarios as CEN
from robots.animacao2d.render import _CenaRender

OUT = Path.home() / "workspace" / "cenarios_validacao"
OUT.mkdir(parents=True, exist_ok=True)


def _cinza(img: Image.Image) -> np.ndarray:
    return np.asarray(img.convert("L").resize((270, 480)), dtype=np.float32)


def _diff(a: Image.Image, b: Image.Image) -> float:
    return float(np.abs(_cinza(a) - _cinza(b)).mean())


def _diff_regiao(a: Image.Image, b: Image.Image, box: tuple) -> float:
    """Maior diff médio entre 4 quadrantes — capta movimento localizado."""
    ga, gb = _cinza(a), _cinza(b)
    h, w = ga.shape
    x0, y0, x1, y1 = box
    x0, y0 = int(x0 / 1080 * w), int(y0 / 1920 * h)
    x1, y1 = int(x1 / 1080 * w), int(y1 / 1920 * h)
    sub_a, sub_b = ga[y0:y1, x0:x1], gb[y0:y1, x0:x1]
    return float(np.abs(sub_a - sub_b).mean())


def _sheet(frames: list[Image.Image], nome: str, rotulos: list[str]) -> Path:
    mini = [f.resize((270, 480)) for f in frames]
    sheet = Image.new("RGB", (270 * len(mini), 480 + 30), (255, 255, 255))
    from PIL import ImageDraw
    d = ImageDraw.Draw(sheet)
    for i, m in enumerate(mini):
        sheet.paste(m, (i * 270, 30))
        d.text((i * 270 + 8, 8), rotulos[i], fill=(0, 0, 0))
    p = OUT / f"{nome}.jpg"
    sheet.save(p, quality=88)
    return p


def _testar_cenario(nome: str, estado: dict | None = None, variante: int = 0,
                    tempos: tuple = (0.0, 3.0, 6.0)) -> dict:
    cen = CEN.obter_cenario(nome, variante, estado)
    frames = [cen.frame(t).convert("RGB") for t in tempos]
    dg = _diff(frames[0], frames[-1])
    # região animada principal por cenário (janela, céu, estrada...)
    regioes = {
        "escritorio_corporativo": (70, 300, 620, 900),
        "sala_presidencia": (640, 220, 1000, 700),
        "dia": (0, 0, 1080, 1250),
        "por_do_sol": (0, 0, 1080, 1250),
        "noite": (0, 40, 1080, 1150),
        "chuva": (0, 200, 1080, 1750),
        "tempestade": (0, 0, 1080, 1250),
        "tornado": (200, 500, 900, 1450),
        "carro": (60, 150, 1020, 720),
        "octogono": (0, 300, 1080, 700),
        "generico": (0, 0, 1080, 1250),
    }
    regiao = regioes.get(nome, (0, 0, 1080, 1920))
    if estado and estado.get("vista") == "exterior":
        regiao = (0, 1100, 1080, 1750)  # rua + carro (não há para-brisa)
    dr = _diff_regiao(frames[0], frames[-1], regiao)
    vivo = dr > 2.0
    sufixo = f"_{estado.get('modelo', '')}" if estado and estado.get("modelo") else ""
    sufixo += f"_{estado.get('acao_carro', '')}" if estado and estado.get("acao_carro") else ""
    sufixo += f"_{estado.get('vista', '')}" if estado and estado.get("vista") == "exterior" else ""
    sheet = _sheet(frames, f"{nome}{sufixo}", [f"t={t}s" for t in tempos])
    print(f"  {nome}{sufixo:22s} diff_global={dg:5.2f} diff_regiao={dr:5.2f} "
          f"{'VIVO' if vivo else 'PARADO?'} -> {sheet.name}")
    return {"cenario": nome, "estado": estado or {}, "diff_global": round(dg, 2),
            "diff_regiao": round(dr, 2), "vivo": vivo, "sheet": str(sheet)}


def _cena_carro(modelo: str, acao: str, dur: float, vista: str = "interior",
               **kw) -> dict:
    estado = {"modelo": modelo, "acao_carro": acao, "vista": vista}
    estado.update(kw)
    return {"indice": 0, "inicio_s": 0.0, "fim_s": dur, "cenario": "carro",
            "estado_cenario": estado, "legenda_modo": "nenhuma", "texto": "",
            "personagens": [
                {"id": "rafael", "papel": "motorista", "posicao": [310, 1150],
                 "expressao": "neutro", "acao": "olhar", "em_destaque": True},
                {"id": "luna", "papel": "passageiro", "posicao": [740, 1150],
                 "expressao": "neutro", "acao": "olhar"},
            ]}


def _testar_render_cena(nome: str, cena: dict, tempos: list[float]) -> dict:
    r = _CenaRender(cena, "drama-shorts-play", float(cena["fim_s"]), 1)
    frames = [r.frame(t, 0, t).convert("RGB") for t in tempos]
    dg = _diff(frames[0], frames[-1])
    dr = _diff_regiao(frames[0], frames[-1], (60, 150, 1020, 1560))
    sheet = _sheet(frames, nome, [f"t={t}s" for t in tempos])
    print(f"  {nome:34s} diff_global={dg:5.2f} diff_regiao={dr:5.2f} -> {sheet.name}")
    return {"cena": nome, "diff_global": round(dg, 2), "diff_regiao": round(dr, 2),
            "sheet": str(sheet)}


def main() -> None:
    print("== cenários animados (quadros puros, sem personagens) ==")
    resultados = []
    for nome, estado in [
        ("escritorio_corporativo", {"hora_dia": 10.0}),
        ("escritorio_corporativo", {"hora_dia": 17.5}),
        ("sala_presidencia", {"hora_dia": 10.0}),
        ("dia", {"hora_dia": 9.0}),
        ("por_do_sol", {"duracao_cena": 8.0}),
        ("noite", {}),
        ("chuva", {}),
        ("tempestade", {}),
        ("tornado", {}),
        ("carro", {"modelo": "sedan", "acao_carro": "dirigindo"}),
        ("carro", {"modelo": "tesla", "acao_carro": "dirigindo"}),
        ("carro", {"modelo": "uno_escada", "acao_carro": "dirigindo",
                   "vista": "exterior"}),
        ("carro", {"modelo": "tesla", "acao_carro": "dirigindo",
                   "vista": "exterior"}),
        ("carro", {"modelo": "caminhao", "acao_carro": "dirigindo",
                   "vista": "exterior"}),
        ("octogono", {"clima": "luta", "round": 2}),
        ("octogono", {"clima": "decisao", "round": 3}),
        ("generico", {}),
    ]:
        resultados.append(_testar_cenario(nome, estado))

    print("== carro com 2 personagens (render completo) ==")
    _testar_render_cena("carro_troca_marcha_uno",
                        _cena_carro("uno", "trocar_marcha", 6.0,
                                    marcha_inicial="2", marcha_final="3"),
                        [0.2, 0.6, 1.1, 1.7, 2.5])
    _testar_render_cena("carro_batida_sedan",
                        _cena_carro("sedan", "batida", 4.0, t_impacto=0.8,
                                    velocidade_kmh=70),
                        [0.5, 0.85, 1.1, 2.0])
    _testar_render_cena("carro_dirigindo_tesla",
                        _cena_carro("tesla", "dirigindo", 6.0, velocidade_kmh=80),
                        [0.0, 2.0, 4.0])
    _testar_render_cena("carro_ligar_uno",
                        _cena_carro("uno", "ligar", 3.0),
                        [0.1, 0.8, 1.6])
    _testar_render_cena("carro_abrir_porta",
                        _cena_carro("sedan", "abrir_porta", 3.0),
                        [0.1, 0.8, 1.6])

    print("== octógono com 2 lutadores (render completo) ==")
    cena_oct = {"indice": 0, "inicio_s": 0.0, "fim_s": 9.0, "cenario": "octogono",
                "estado_cenario": {"clima": "luta", "round": 2},
                "legenda_modo": "nenhuma", "texto": "",
                "personagens": [
                    {"id": "luna", "papel": "protagonista", "posicao": [320, 850],
                     "escala": 0.85,
                     "expressao": "neutro", "acao": "falar", "em_destaque": True},
                    {"id": "rafael", "papel": "antagonista", "posicao": [740, 850],
                     "escala": 0.85,
                     "expressao": "neutro", "acao": "olhar"},
                ]}
    _testar_render_cena("octogono_luta", cena_oct, [0.0, 3.0, 6.0])

    print("== desempenho (30 frames de 1080x1920) ==")
    for nome, estado in [("escritorio_corporativo", {}),
                         ("carro", {"modelo": "uno", "acao_carro": "dirigindo"})]:
        cen = CEN.obter_cenario(nome, 0, estado)
        t0 = time.perf_counter()
        for i in range(30):
            cen.frame(i / 30.0)
        dt = time.perf_counter() - t0
        print(f"  {nome:28s} 30 frames em {dt:.2f}s ({dt / 30 * 1000:.0f} ms/frame)")

    parados = [r for r in resultados if not r["vivo"]]
    print(f"\nResumo: {len(resultados) - len(parados)}/{len(resultados)} cenários VIVOS. "
          f"Sheets em {OUT}")
    if parados:
        print("PARADOS (revisar):", [r["cenario"] for r in parados])


if __name__ == "__main__":
    main()
