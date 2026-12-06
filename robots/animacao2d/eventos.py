#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fachada da biblioteca de EVENTOS do motor de animação 2D.

Banco local determinístico (templates de beats) — ver
robots/animacao2d/bancos/nucleo.py para o contrato de consumo completo e
robots/animacao2d/bancos/__init__.py para o registro.

Uso rápido:
    from robots.animacao2d.eventos import EVENTO, listar_eventos
    for beat in EVENTO["acidente_carro"]["beats"]:
        # beat: t0, t1, acao, personagens, cenario, dialogo, sfx, clima, nota
        ...
"""
from robots.animacao2d.bancos import (
    EVENTO, AMBIENTE, OBJETO, listar_eventos, listar_ambientes, buscar, resumo,
)

__all__ = ["EVENTO", "AMBIENTE", "OBJETO", "listar_eventos",
           "listar_ambientes", "buscar", "resumo"]
