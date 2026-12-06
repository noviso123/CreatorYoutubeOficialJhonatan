#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fachada da biblioteca de AÇÕES do motor de animação 2D.

Banco local determinístico (regras/templates/dados) — ver
robots/animacao2d/bancos/nucleo.py para o contrato de consumo completo e
robots/animacao2d/bancos/__init__.py para o registro.

Uso rápido:
    from robots.animacao2d.acoes import ACAO, amostra_acao, listar_acoes
    quadro = amostra_acao("andar", t=0.4)
    img = chibi.compor(**quadro["compor"])
    tela.paste(img, (x + quadro["dx"], pes_y + quadro["dy"]), img)
"""
from robots.animacao2d.bancos import (
    ACAO, amostra_acao, listar_acoes, buscar, resumo,
)

__all__ = ["ACAO", "amostra_acao", "listar_acoes", "buscar", "resumo"]
