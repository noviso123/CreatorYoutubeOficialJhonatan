"""Núcleo do CreatorYoutube — camada central (Fase 1).

Missão Principal, seção 2: sistema próprio de agentes, orquestração,
tarefas, modelos locais, banco de dados central, memória persistente,
logs, recursos, hardware, interface, API interna e versionamento.

Determinístico: regras, templates e bancos locais em Python. Sem API
externa, sem IA externa, sem modelo local de linguagem — a "IA mestre"
é o orquestrador determinístico (robots/nucleo/orquestrador.py).

Import lazy de propósito: ``python3 -m robots.nucleo.hardware`` (e os
demais módulos) não devem carregar o orquestrador inteiro só para rodar.
"""
from __future__ import annotations

__all__ = ["OrquestradorMestre"]


def __getattr__(name: str):
    if name == "OrquestradorMestre":
        from .orquestrador import OrquestradorMestre

        return OrquestradorMestre
    raise AttributeError(f"módulo {__name__!r} não tem atributo {name!r}")
