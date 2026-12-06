#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LOTE 9 — Complementos: ações genéricas que os eventos precisavam
(esconder, procurar, trabalhar, observar...) e outras úteis para qualquer
história.

~15 ações. Contrato e formato: ver robots/animacao2d/bancos/nucleo.py.
"""
from __future__ import annotations

import math

from robots.animacao2d.bancos.nucleo import A, _ciclo

ACOES_COMPLEMENTOS: dict[str, dict] = {}


def _reg(*acoes):
    for a in acoes:
        ACOES_COMPLEMENTOS[a["id"]] = a


_reg(
    A("esconder", "Se esconder", "complemento", 1.6,
      [(0.0, {"perna_f": 10.0, "perna_t": -10.0, "expressao": "calmo"}),
       (0.4, {"perna_f": 30.0, "joelho_f": 70.0, "perna_t": -20.0, "joelho_t": 70.0, "squash_y": 0.85, "inclinacao": 8.0, "bob_y": 22.0, "cabeca_tilt": 8.0, "expressao": "medo"}, 0, 20, [], "acao"),
       (1.0, {"perna_f": 30.0, "joelho_f": 70.0, "perna_t": -20.0, "joelho_t": 70.0, "squash_y": 0.85, "inclinacao": 8.0, "bob_y": 22.0, "cabeca_tilt": 10.0, "expressao": "medo"})],
      expressao="medo", descricao="Agacha atrás de algo, encolhe, espreita (fuga, emboscada)."),
    A("procurar", "Procurar algo", "complemento", 2.0,
      [(0.0, {"braco_f": 10.0, "cabeca_tilt": 6.0, "expressao": "calmo"}),
       (0.4, {"braco_f": 60.0, "cotovelo_f": 40.0, "mao_f": "aberta", "cabeca_tilt": 10.0, "inclinacao": 8.0, "expressao": "duvida"}, 0, 0, [], "acao"),
       (0.7, {"braco_f": 70.0, "cotovelo_f": 30.0, "mao_f": "aberta", "cabeca_tilt": -4.0, "inclinacao": -4.0, "expressao": "duvida"}, 0, 0, [], "acao"),
       (1.0, {"braco_f": 20.0, "cabeca_tilt": 6.0, "expressao": "duvida"})],
      expressao="duvida", descricao="Olha embaixo, atrás, dentro: procurando algo perdido."),
    A("encontrar_pista", "Encontrar uma pista", "complemento", 1.6,
      [(0.0, {"braco_f": 20.0, "cabeca_tilt": 10.0, "expressao": "calmo"}),
       (0.4, {"braco_f": 60.0, "cotovelo_f": 40.0, "mao_f": "segurando", "cabeca_tilt": 14.0, "inclinacao": 10.0, "expressao": "duvida"}, 0, 4, [], "acao"),
       (0.7, {"braco_f": 80.0, "cotovelo_f": 30.0, "mao_f": "segurando", "cabeca_tilt": -6.0, "expressao": "surpreso"}, 0, 0, ["encontrou"], "reacao"),
       (1.0, {"braco_f": 70.0, "cotovelo_f": 40.0, "mao_f": "segurando", "expressao": "surpreso"})],
      expressao="surpreso", requer=["lupa"], nichos=["jhonatansatiro1"],
      descricao="Abaixa, pega a pista, levanta: encontrou! (detetive)."),
    A("trabalhar", "Trabalhar", "complemento", 2.0,
      [(0.0, {"braco_f": 55.0, "cotovelo_f": 70.0, "mao_f": "aberta", "braco_t": 50.0, "cotovelo_t": 70.0, "mao_t": "aberta", "cabeca_tilt": 10.0, "expressao": "calmo"}),
       (0.5, {"braco_f": 60.0, "cotovelo_f": 70.0, "mao_f": "aberta", "braco_t": 55.0, "cotovelo_t": 70.0, "mao_t": "aberta", "cabeca_tilt": 12.0, "expressao": "calmo", "bob_y": 2.0}, 0, 0, [], "acao"),
       (1.0, {"braco_f": 55.0, "cotovelo_f": 70.0, "mao_f": "aberta", "braco_t": 50.0, "cotovelo_t": 70.0, "mao_t": "aberta", "cabeca_tilt": 10.0, "expressao": "calmo"})],
      expressao="calmo", requer=["mesa"], descricao="Trabalhando na mesa: concentrado, ritmo constante."),
    A("observar", "Observar", "complemento", 1.8,
      [(0.0, {"braco_f": 10.0, "cabeca_tilt": 0.0, "expressao": "calmo"}),
       (0.4, {"braco_f": 15.0, "cabeca_tilt": 8.0, "expressao": "duvida", "inclinacao": 4.0}, 0, 0, [], "acao"),
       (0.7, {"braco_f": 15.0, "cabeca_tilt": -6.0, "expressao": "duvida", "inclinacao": 4.0}, 0, 0, [], "acao"),
       (1.0, {"braco_f": 10.0, "cabeca_tilt": 0.0, "expressao": "calmo"})],
      expressao="duvida", descricao="Observa de longe, cabeça virando: vigiando, desconfiado."),
    A("mentir", "Mentir", "complemento", 1.6,
      [(0.0, {"braco_f": 20.0, "expressao": "calmo"}),
       (0.4, {"braco_f": 40.0, "braco_t": 35.0, "cabeca_tilt": 8.0, "expressao": "duvida", "boca_estado": 1}, 0, 0, [], "acao"),
       (0.7, {"braco_f": 60.0, "cotovelo_f": 50.0, "mao_f": "aberta", "cabeca_tilt": -4.0, "expressao": "medo"}, 0, 0, [], "reacao"),
       (1.0, {"braco_f": 30.0, "expressao": "duvida", "cabeca_tilt": 6.0})],
      expressao="duvida", descricao="Mente: olha para o lado, gesticula demais, se contradiz."),
    A("amarrar", "Amarrar alguém", "complemento", 1.8,
      [(0.0, {"braco_f": 20.0, "braco_t": 15.0, "expressao": "calmo"}),
       (0.4, {"braco_f": 65.0, "cotovelo_f": 45.0, "mao_f": "segurando", "braco_t": 60.0, "cotovelo_t": 45.0, "mao_t": "segurando", "inclinacao": 8.0, "cabeca_tilt": 8.0, "expressao": "bravo"}, 0, 0, [], "acao"),
       (0.7, {"braco_f": 70.0, "cotovelo_f": 40.0, "mao_f": "segurando", "braco_t": 65.0, "cotovelo_t": 40.0, "mao_t": "segurando", "inclinacao": 8.0, "expressao": "bravo"}, 0, 0, ["amarrar"], "acao"),
       (1.0, {"braco_f": 40.0, "braco_t": 35.0, "expressao": "bravo"})],
      expressao="bravo", requer=["corda"], descricao="Amarra as mãos da vítima com a corda, aperta o nó."),
    A("arrombar_porta", "Arrombar a porta", "complemento", 1.4,
      [(0.0, {"braco_f": 20.0, "perna_f": 10.0, "perna_t": -10.0, "expressao": "bravo"}),
       (0.3, {"braco_f": 30.0, "perna_f": -15.0, "perna_t": 20.0, "inclinacao": -8.0, "expressao": "bravo"}, 0, 0, [], "antecipacao"),
       (0.55, {"braco_f": 60.0, "braco_t": 50.0, "perna_f": 70.0, "joelho_f": 15.0, "perna_t": -15.0, "inclinacao": 12.0, "expressao": "bravo"}, 25, 0, ["chute", "batida_porta"], "acao"),
       (1.0, {"braco_f": 40.0, "perna_f": 15.0, "perna_t": -10.0, "expressao": "bravo"}, 30, 0, [], "consequencia")],
      expressao="bravo", requer=["porta"], descricao="Chuta a porta: ela voa aberta, entra correndo."),
    A("esgrima", "Esgrima (espada)", "complemento", 1.4,
      [(0.0, {"braco_f": 60.0, "cotovelo_f": 40.0, "mao_f": "segurando", "perna_f": 18.0, "perna_t": -14.0, "expressao": "calmo"}),
       (0.3, {"braco_f": 40.0, "cotovelo_f": 60.0, "mao_f": "segurando", "inclinacao": -6.0, "perna_f": 12.0, "perna_t": -8.0, "expressao": "calmo"}, 0, 0, [], "antecipacao"),
       (0.55, {"braco_f": 100.0, "cotovelo_f": 10.0, "mao_f": "segurando", "inclinacao": 10.0, "perna_f": 25.0, "perna_t": -18.0, "expressao": "bravo"}, 20, 0, ["espada"], "acao"),
       (1.0, {"braco_f": 60.0, "cotovelo_f": 40.0, "mao_f": "segurando", "perna_f": 18.0, "perna_t": -14.0, "expressao": "calmo"}, 25, 0, [], "consequencia")],
      expressao="calmo", requer=["espada"], descricao="Golpe de espada: recua, estende o braço, perfura."),
    A("espiar", "Espiar", "complemento", 1.8,
      [(0.0, {"braco_f": 10.0, "cabeca_tilt": 0.0, "expressao": "calmo"}),
       (0.4, {"braco_f": 30.0, "cabeca_tilt": 12.0, "inclinacao": 10.0, "expressao": "duvida", "squash_y": 0.96}, 0, 0, [], "acao"),
       (0.7, {"braco_f": 35.0, "cabeca_tilt": 14.0, "inclinacao": 12.0, "expressao": "surpreso", "squash_y": 0.96}, 0, 0, [], "reacao"),
       (1.0, {"braco_f": 10.0, "cabeca_tilt": 6.0, "expressao": "duvida"})],
      expressao="duvida", descricao="Espia por trás da parede, só a cabeça aparece."),
    A("fugir_escondido", "Fugir escondido", "complemento", 1.6,
      [(0.0, {"perna_f": 15.0, "perna_t": -15.0, "inclinacao": 8.0, "expressao": "medo"}),
       (0.4, {"perna_f": 20.0, "perna_t": -20.0, "inclinacao": 10.0, "cabeca_tilt": -6.0, "braco_f": 30.0, "expressao": "medo"}, 25, 0, ["passo_suave"], "acao"),
       (1.0, {"perna_f": 15.0, "perna_t": -15.0, "inclinacao": 8.0, "expressao": "medo"}, 50, 0, [], "consequencia")],
      expressao="medo", descricao="Foge abaixado, devagar, sem fazer barulho."),
    A("se_render", "Se render", "complemento", 1.4,
      [(0.0, {"braco_f": 20.0, "braco_t": 15.0, "expressao": "medo"}),
       (0.4, {"braco_f": 130.0, "braco_t": 125.0, "mao_f": "aberta", "mao_t": "aberta", "cabeca_tilt": 8.0, "expressao": "medo", "joelho_f": 15.0, "joelho_t": 15.0, "squash_y": 0.96}, 0, 0, [], "acao"),
       (1.0, {"braco_f": 120.0, "braco_t": 115.0, "mao_f": "aberta", "mao_t": "aberta", "expressao": "medo", "cabeca_tilt": 10.0})],
      expressao="medo", descricao="Mãos para cima: eu me rendo! Não atira!"),
    A("implorar_perdao", "Implorar perdão", "complemento", 1.8,
      [(0.0, {"braco_f": 10.0, "expressao": "triste"}),
       (0.4, {"perna_f": 15.0, "joelho_f": 55.0, "perna_t": -40.0, "joelho_t": 115.0, "squash_y": 0.88, "bob_y": 18.0, "braco_f": 70.0, "cotovelo_f": 60.0, "mao_f": "aberta", "braco_t": 65.0, "cotovelo_t": 60.0, "mao_t": "aberta", "cabeca_tilt": 12.0, "expressao": "triste"}, 0, 18, [], "acao"),
       (1.0, {"perna_f": 15.0, "joelho_f": 55.0, "perna_t": -40.0, "joelho_t": 115.0, "squash_y": 0.88, "bob_y": 18.0, "braco_f": 70.0, "cotovelo_f": 60.0, "mao_f": "aberta", "braco_t": 65.0, "cotovelo_t": 60.0, "mao_t": "aberta", "cabeca_tilt": 14.0, "expressao": "choro"})],
      expressao="choro", descricao="De joelhos, mãos juntas: me perdoa, por favor!"),
    A("jurar", "Jurar", "complemento", 1.4,
      [(0.0, {"braco_f": 10.0, "expressao": "calmo"}),
       (0.4, {"braco_f": 90.0, "cotovelo_f": 20.0, "mao_f": "aberta", "cabeca_tilt": -4.0, "expressao": "calmo", "boca_estado": 1}, 0, 0, [], "acao"),
       (1.0, {"braco_f": 85.0, "cotovelo_f": 25.0, "mao_f": "aberta", "expressao": "calmo"})],
      expressao="calmo", descricao="Mão levantada: eu juro! Palavra de honra."),
    A("fazer_promessa", "Fazer promessa", "complemento", 1.6,
      [(0.0, {"braco_f": 20.0, "expressao": "calmo"}),
       (0.4, {"braco_f": 60.0, "cotovelo_f": 50.0, "mao_f": "aberta", "braco_t": 55.0, "cotovelo_t": 50.0, "mao_t": "aberta", "cabeca_tilt": 8.0, "expressao": "calmo", "boca_estado": 1}, 0, 0, [], "acao"),
       (1.0, {"braco_f": 70.0, "cotovelo_f": 40.0, "mao_f": "aberta", "cabeca_tilt": -4.0, "expressao": "feliz"})],
      expressao="feliz", descricao="Mão no peito: eu prometo, pode confiar."),
    A("voar", "Voar (sonho/super-herói)", "complemento", 2.0,
      [(0.0, {"braco_f": 20.0, "braco_t": 15.0, "perna_f": 10.0, "perna_t": -10.0, "expressao": "calmo"}),
       (0.3, {"braco_f": 90.0, "braco_t": 85.0, "perna_f": -10.0, "perna_t": -10.0, "inclinacao": 55.0, "cabeca_tilt": -8.0, "squash_y": 1.04, "expressao": "feliz"}, 0, -20, [], "antecipacao"),
       (0.6, {"braco_f": 100.0, "braco_t": 95.0, "perna_f": -15.0, "perna_t": -15.0, "inclinacao": 70.0, "cabeca_tilt": -10.0, "expressao": "alegria", "bob_y": -8.0}, 40, -50, [], "acao"),
       (1.0, {"braco_f": 90.0, "braco_t": 85.0, "perna_f": -10.0, "perna_t": -10.0, "inclinacao": 60.0, "expressao": "feliz", "bob_y": -6.0}, 80, -40, [], "consequencia")],
      expressao="feliz", descricao="Voando: corpo horizontal, braços à frente, subindo no sonho."),
)
