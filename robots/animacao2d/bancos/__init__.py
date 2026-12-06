#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Registro da biblioteca de exemplos do motor de animação 2D.

Agrega os lotes por categoria em 4 registros:
    ACAO      — todas as ações (id -> dict, ver bancos/nucleo.py)
    EVENTO    — todos os eventos (id -> dict)
    AMBIENTE  — climas e lugares (id -> dict)
    OBJETO    — objetos seguráveis/manipuláveis (id -> dict)

Uso (contrato de consumo — a integração no render.py vem depois):
    from robots.animacao2d.bancos import ACAO, EVENTO, amostra_acao
    quadro = amostra_acao("andar", t=0.4)   # {"compor", "dx", "dy", "fase", "sfx", "tremor"}
    listar_acoes(categoria="luta")
    listar_eventos(nicho="drama-shorts-play")
    buscar("soco")                          # busca por nome/id/categoria

Para ampliar: crie um novo arquivo de lote (ex. acoes_*.py, eventos.py)
expondo um dict (ACOES_X / EVENTOS / AMBIENTES / OBJETOS) e registre-o
em _LOTES abaixo — nada mais precisa mudar.
"""
from __future__ import annotations

from robots.animacao2d.bancos.nucleo import (
    A, E, AMB, OBJ, _ciclo, _pose, amostra_acao,
    validar_acao, validar_evento, validar_ambiente, validar_objeto,
)

# Lotes registrados (categoria -> módulo.atributo). Novos lotes entram aqui.
from robots.animacao2d.bancos import acoes_corpo as _lote_corpo
from robots.animacao2d.bancos import acoes_objetos as _lote_objetos
from robots.animacao2d.bancos import acoes_esportes as _lote_esportes
from robots.animacao2d.bancos import acoes_profissoes as _lote_profissoes
from robots.animacao2d.bancos import acoes_cotidiano as _lote_cotidiano
from robots.animacao2d.bancos import acoes_veiculos as _lote_veiculos
from robots.animacao2d.bancos import acoes_animais as _lote_animais
from robots.animacao2d.bancos import acoes_complementos as _lote_complementos
from robots.animacao2d.bancos import eventos as _lote_eventos
from robots.animacao2d.bancos import ambientes as _lote_ambientes
from robots.animacao2d.bancos import objetos as _lote_objetos_lib

_LOTES_ACOES = [
    ("corpo", _lote_corpo.ACOES_CORPO),
    ("objetos", _lote_objetos.ACOES_OBJETOS),
    ("esportes", _lote_esportes.ACOES_ESPORTES),
    ("profissoes", _lote_profissoes.ACOES_PROFISSOES),
    ("cotidiano", _lote_cotidiano.ACOES_COTIDIANO),
    ("veiculos", _lote_veiculos.ACOES_VEICULOS),
    ("animais", _lote_animais.ACOES_ANIMAIS),
    ("complementos", _lote_complementos.ACOES_COMPLEMENTOS),
]
_LOTES_EVENTOS = [("eventos", _lote_eventos.EVENTOS)]
_LOTES_AMBIENTES = [("ambientes", _lote_ambientes.AMBIENTES)]
_LOTES_OBJETOS = [("objetos", _lote_objetos_lib.OBJETOS)]

ACAO: dict[str, dict] = {}
for _nome, _lote in _LOTES_ACOES:
    for _aid, _a in _lote.items():
        if _aid in ACAO:
            raise ValueError(f"ação duplicada no registro: {_aid!r} (lote {_nome})")
        ACAO[_aid] = _a

EVENTO: dict[str, dict] = {}
for _nome, _lote in _LOTES_EVENTOS:
    for _eid, _e in _lote.items():
        if _eid in EVENTO:
            raise ValueError(f"evento duplicado no registro: {_eid!r} (lote {_nome})")
        EVENTO[_eid] = _e

AMBIENTE: dict[str, dict] = {}
for _nome, _lote in _LOTES_AMBIENTES:
    for _aid, _a in _lote.items():
        if _aid in AMBIENTE:
            raise ValueError(f"ambiente duplicado no registro: {_aid!r} (lote {_nome})")
        AMBIENTE[_aid] = _a

OBJETO: dict[str, dict] = {}
for _nome, _lote in _LOTES_OBJETOS:
    for _oid, _o in _lote.items():
        if _oid in OBJETO:
            raise ValueError(f"objeto duplicado no registro: {_oid!r} (lote {_nome})")
        OBJETO[_oid] = _o


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------
def listar_acoes(categoria: str | None = None, nicho: str | None = None) -> list[str]:
    """Ids de ações, opcionalmente filtrados por categoria e/ou nicho."""
    out = []
    for aid, a in ACAO.items():
        if categoria and a["categoria"] != categoria:
            continue
        if nicho and nicho not in a["nichos"]:
            continue
        out.append(aid)
    return sorted(out)


def listar_eventos(categoria: str | None = None, nicho: str | None = None) -> list[str]:
    """Ids de eventos, opcionalmente filtrados por categoria e/ou nicho."""
    out = []
    for eid, e in EVENTO.items():
        if categoria and e["categoria"] != categoria:
            continue
        if nicho and nicho not in e["nichos"]:
            continue
        out.append(eid)
    return sorted(out)


def listar_ambientes(tipo: str | None = None) -> list[str]:
    """Ids de ambientes (tipo 'clima' ou 'lugar')."""
    return sorted(aid for aid, a in AMBIENTE.items() if tipo is None or a["tipo"] == tipo)


def buscar(termo: str) -> dict[str, list[str]]:
    """Busca por nome/id/categoria em ações, eventos, ambientes e objetos."""
    t = termo.lower().strip()
    achados: dict[str, list[str]] = {"acoes": [], "eventos": [], "ambientes": [], "objetos": []}
    for aid, a in ACAO.items():
        if t in aid or t in a["nome"].lower() or t in a["categoria"]:
            achados["acoes"].append(aid)
    for eid, e in EVENTO.items():
        if t in eid or t in e["nome"].lower() or t in e["categoria"]:
            achados["eventos"].append(eid)
    for aid, a in AMBIENTE.items():
        if t in aid or t in a["nome"].lower() or t in a["tipo"]:
            achados["ambientes"].append(aid)
    for oid, o in OBJETO.items():
        if t in oid or t in o["nome"].lower():
            achados["objetos"].append(oid)
    return achados


def resumo() -> dict:
    """Contagem por registro e por categoria (para o relatório de volume)."""
    por_categoria: dict[str, int] = {}
    for a in ACAO.values():
        por_categoria[a["categoria"]] = por_categoria.get(a["categoria"], 0) + 1
    por_categoria_evento: dict[str, int] = {}
    for e in EVENTO.values():
        por_categoria_evento[e["categoria"]] = por_categoria_evento.get(e["categoria"], 0) + 1
    return {"acoes": len(ACAO), "eventos": len(EVENTO),
            "ambientes": len(AMBIENTE), "objetos": len(OBJETO),
            "acoes_por_categoria": por_categoria,
            "eventos_por_categoria": por_categoria_evento}


__all__ = ["ACAO", "EVENTO", "AMBIENTE", "OBJETO", "A", "E", "AMB", "OBJ",
           "_ciclo", "_pose", "amostra_acao", "listar_acoes", "listar_eventos",
           "listar_ambientes", "buscar", "resumo",
           "validar_acao", "validar_evento", "validar_ambiente", "validar_objeto"]
