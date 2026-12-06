#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LOTE 8 — Eventos: templates de acontecimentos (beats com ação, cenário,
personagens, diálogo, sons e timing) — a estrutura de uma história inteira.

~115 eventos. Contrato e formato: ver robots/animacao2d/bancos/nucleo.py.
Uso: from robots.animacao2d.bancos import EVENTO; EVENTO["acidente_carro"]["beats"].

Cada beat referencia uma ação do banco (id) e um cenário de cenarios.py
(escritorio_corporativo, sala_presidencia, dia, por_do_sol, noite, chuva,
tempestade, tornado, carro, octogono, generico) ou um ambiente de
bancos/ambientes.py. "clima" é id de ambiente (clima) ou None.
Papéis: protagonista, antagonista, defensora, coadjuvante, vitima,
plateia, reporter, medico, policial, juiz, familia, publico...
"""
from __future__ import annotations

from robots.animacao2d.bancos.nucleo import E

EVENTOS: dict[str, dict] = {}


def B(t0, t1, acao, personagens, cenario="generico", dialogo="", sfx=(), clima=None, nota=""):
    """Beat compacto: (t0, t1, ação, [papéis], cenário, diálogo, sfx, clima, nota)."""
    return {"t0": t0, "t1": t1, "acao": acao, "personagens": personagens,
            "cenario": cenario, "dialogo": dialogo, "sfx": list(sfx),
            "clima": clima, "nota": nota}


def _reg(*eventos):
    for e in eventos:
        EVENTOS[e["id"]] = e


# ---------------------------------------------------------------------------
# 8.1 Luta, briga, perseguição, resgate
# ---------------------------------------------------------------------------
_reg(
    E("luta_octogono", "Luta no octógono (UFC)", "luta", 90.0, [
        B(0, 12, "guarda", ["protagonista", "antagonista"], "octogono", "O sino toca. Os dois se encaram.", ["sino"]),
        B(12, 24, "soco_direto", ["protagonista"], "octogono", "Direto no queixo!", ["soco", "publico"]),
        B(24, 36, "esquiva", ["antagonista"], "octogono", "Ele desvia por pouco!", ["esquiva"]),
        B(36, 50, "chute_frontal", ["antagonista"], "octogono", "Chute na barriga!", ["chute"]),
        B(50, 60, "dor_pos_golpe", ["protagonista"], "octogono", "Ele sente o golpe...", ["publico"]),
        B(60, 72, "soco_gancho", ["protagonista"], "octogono", "Gancho de esquerda!", ["soco"]),
        B(72, 82, "nocaute", ["antagonista"], "octogono", "E está no chão! NOCAUTE!", ["impacto", "publico"]),
        B(82, 90, "comemorar_vitoria", ["protagonista"], "octogono", "O campeão levanta os braços!", ["grito_alegria", "publico"]),
    ], nichos=["drama-shorts-play"], descricao="Luta completa de MMA: guarda, trocação, nocaute e comemoração."),
    E("briga_rua", "Briga na rua", "luta", 60.0, [
        B(0, 10, "ficar_bravo", ["protagonista", "antagonista"], "dia", "Você me deve dinheiro!", []),
        B(10, 20, "apontar", ["protagonista"], "dia", "Eu sei o que você fez!", []),
        B(20, 32, "empurrar", ["antagonista"], "dia", "Sai da minha frente!", ["empurrao"]),
        B(32, 44, "soco_direto", ["protagonista"], "dia", "Ele revida!", ["soco"]),
        B(44, 52, "cair", ["antagonista"], "dia", "Ele cai no chão!", ["impacto"]),
        B(52, 60, "ficar_bravo", ["protagonista"], "dia", "E ainda sai andando...", []),
    ], nichos=["drama-shorts-play"], descricao="Briga de rua: discussão, empurrão, soco, queda."),
    E("briga_escritorio", "Briga no escritório", "luta", 60.0, [
        B(0, 12, "dar_ordem_gerente", ["antagonista"], "escritorio_corporativo", "Você está demitido!", []),
        B(12, 24, "reagir", ["protagonista"], "escritorio_corporativo", "Como assim? Eu fiz tudo certo!", ["surpresa"]),
        B(24, 36, "ficar_bravo", ["protagonista"], "escritorio_corporativo", "Isso é injusto!", ["grito"]),
        B(36, 48, "bater_porta", ["protagonista"], "escritorio_corporativo", "Ele bate a porta e sai.", ["batida_porta"]),
        B(48, 60, "ficar_triste", ["protagonista"], "escritorio_corporativo", "No corredor, ele desaba...", []),
    ], nichos=["drama-shorts-play"], descricao="Conflito de trabalho: demissão injusta, reação, saída."),
    E("assalto", "Assalto", "luta", 60.0, [
        B(0, 10, "andar", ["vitima"], "noite", "Ele anda sozinho na rua escura.", ["passo"]),
        B(10, 20, "andar_sorrateiro", ["antagonista"], "noite", "Alguém se aproxima por trás...", ["passo_suave"]),
        B(20, 30, "assustar", ["vitima"], "noite", "Passa tudo!", ["susto"]),
        B(30, 40, "congelar", ["vitima"], "noite", "Ele congela de medo.", []),
        B(40, 50, "correr_disparado", ["antagonista"], "noite", "O assaltante foge correndo.", ["passo_corrida"]),
        B(50, 60, "chorar", ["vitima"], "noite", "Ele fica ali, tremendo...", ["choro"]),
    ], nichos=["jhonatansatiro1", "drama-shorts-play"], descricao="Assalto à noite: abordagem, medo, fuga, trauma."),
    E("perseguicao_pe", "Perseguição a pé", "luta", 60.0, [
        B(0, 10, "correr_disparado", ["protagonista"], "dia", "Ele corre sem olhar para trás!", ["passo_corrida"]),
        B(10, 22, "correr", ["antagonista"], "dia", "O perseguidor está logo atrás!", ["passo_corrida"]),
        B(22, 34, "saltar_obstaculo", ["protagonista"], "dia", "Pula o muro!", ["salto"]),
        B(34, 46, "tropecar", ["protagonista"], "dia", "Quase cai!", ["tropeco"]),
        B(46, 60, "esconder", ["protagonista"], "dia", "Se esconde atrás da caixa...", []),
    ], nichos=["jhonatansatiro1", "drama-shorts-play"], descricao="Fuga a pé: corrida, salto, tropeço, esconderijo."),
    E("perseguicao_carro", "Perseguição de carro", "luta", 75.0, [
        B(0, 12, "dirigir", ["protagonista"], "carro", "Ele acelera para fugir!", ["motor"]),
        B(12, 24, "carro_andando", ["antagonista"], "carro", "A viatura vem atrás!", ["motor", "sirene"]),
        B(24, 36, "ultrapassar", ["protagonista"], "carro", "Ultrapassa o caminhão!", ["motor"]),
        B(36, 48, "frear_brusco", ["protagonista"], "carro", "Freia na curva!", ["freio", "pneu"]),
        B(48, 60, "carro_derrapando", ["protagonista"], "carro", "O carro derrapa!", ["pneu"]),
        B(60, 75, "carro_batendo", ["protagonista"], "carro", "E bate no poste!", ["batida"]),
    ], nichos=["drama-shorts-play", "jhonatansatiro1"], descricao="Perseguição de carro: fuga, ultrapassagem, derrapagem, batida."),
    E("resgate_incendio", "Resgate no incêndio", "luta", 75.0, [
        B(0, 12, "apagar_fogo", ["protagonista"], "noite", "O bombeiro entra com a mangueira.", ["jato_agua"]),
        B(12, 24, "andar_sorrateiro", ["protagonista"], "noite", "Fumaça por todo lado...", ["passo_suave"]),
        B(24, 36, "resgatar_vitima", ["protagonista", "vitima"], "noite", "Achou a vítima!", ["esforco"]),
        B(36, 48, "carregar_pesado", ["protagonista"], "noite", "Carrega ela para fora.", ["esforco"]),
        B(48, 60, "cair", ["protagonista"], "noite", "Ele tropeça na escada!", ["impacto"]),
        B(60, 75, "comemorar", ["protagonista", "vitima"], "dia", "Os dois saem vivos. Herói!", ["grito_alegria"]),
    ], nichos=["drama-shorts-play"], descricao="Resgate: bombeiro entra no fogo, acha a vítima, sai vivo."),
    E("sequestro_resgate", "Sequestro e resgate", "luta", 75.0, [
        B(0, 12, "amarrar", ["antagonista", "vitima"], "noite", "A vítima está amarrada no porão.", []),
        B(12, 24, "chorar", ["vitima"], "noite", "Ela chora pedindo ajuda...", ["choro"]),
        B(24, 36, "investigar_detetive", ["protagonista"], "noite", "O detetive encontra a pista.", ["encontrou"]),
        B(36, 48, "arrombar_porta", ["protagonista"], "noite", "Ele arromba a porta!", ["batida_porta"]),
        B(48, 60, "soco_direto", ["protagonista"], "noite", "Um soco no sequestrador!", ["soco"]),
        B(60, 75, "abracar", ["protagonista", "vitima"], "dia", "Ela está livre. Abraço de alívio.", []),
    ], nichos=["jhonatansatiro1", "drama-shorts-play"], descricao="Sequestro: cativeiro, investigação, invasão, libertação."),
    E("briga_casal", "Briga de casal", "luta", 60.0, [
        B(0, 10, "ficar_bravo", ["protagonista", "antagonista"], "generico", "Você esqueceu de novo!", []),
        B(10, 22, "gritar", ["antagonista"], "generico", "Eu trabalho o dia todo!", ["grito"]),
        B(22, 34, "gritar", ["protagonista"], "generico", "E eu não faço nada aqui?!", ["grito"]),
        B(34, 46, "bater_porta", ["antagonista"], "generico", "Ele sai batendo a porta.", ["batida_porta"]),
        B(46, 60, "chorar", ["protagonista"], "generico", "Ela fica sozinha, chorando...", ["choro"]),
    ], nichos=["drama-shorts-play"], descricao="Briga de casal: acusações, gritos, porta batida, choro."),
    E("vinganca", "Vingança", "luta", 75.0, [
        B(0, 12, "pensar", ["protagonista"], "noite", "Ele planeja há meses...", []),
        B(12, 24, "andar_sorrateiro", ["protagonista"], "noite", "Espera o inimigo na esquina.", ["passo_suave"]),
        B(24, 36, "assustar", ["antagonista"], "noite", "Lembra de mim?", ["susto"]),
        B(36, 50, "soco_direto", ["protagonista"], "noite", "Um soco. Dois. Três.", ["soco"]),
        B(50, 62, "cair", ["antagonista"], "noite", "Ele cai no chão.", ["impacto"]),
        B(62, 75, "andar", ["protagonista"], "noite", "E vai embora, sem olhar para trás.", ["passo"]),
    ], nichos=["drama-shorts-play"], descricao="Vingança: plano, espera, confronto, saída fria."),
    E("desafio_luta", "Desafio de luta", "luta", 60.0, [
        B(0, 10, "apontar", ["antagonista"], "octogono", "Eu te desafio!", []),
        B(10, 20, "ficar_bravo", ["protagonista"], "octogono", "Aceito. Agora mesmo.", []),
        B(20, 30, "guarda", ["protagonista", "antagonista"], "octogono", "Os dois entram em guarda.", ["sino"]),
        B(30, 44, "soco_boxe", ["protagonista"], "octogono", "Trocação franca!", ["soco"]),
        B(44, 52, "bloqueio", ["antagonista"], "octogono", "Ele bloqueia tudo!", ["bloqueio"]),
        B(52, 60, "comemorar_vitoria", ["protagonista"], "octogono", "Vitória por pontos!", ["grito_alegria"]),
    ], nichos=["drama-shorts-play"], descricao="Desafio: provocação, aceitação, luta, vitória."),
    E("duelo_espadas", "Duelo", "luta", 60.0, [
        B(0, 10, "ficar_bravo", ["protagonista", "antagonista"], "dia", "Saque sua espada!", []),
        B(10, 22, "esgrima", ["protagonista"], "dia", "O primeiro golpe!", ["espada"]),
        B(22, 34, "esquiva", ["antagonista"], "dia", "Ele desvia!", ["esquiva"]),
        B(34, 46, "esgrima", ["antagonista"], "dia", "Contra-ataque!", ["espada"]),
        B(46, 60, "cair", ["antagonista"], "dia", "A espada cai da mão dele. Fim.", ["impacto"]),
    ], nichos=["drama-shorts-play"], descricao="Duelo: desafio, golpes, esquiva, desfecho."),
    E("emboscada", "Emboscada", "luta", 60.0, [
        B(0, 10, "andar", ["vitima"], "noite", "Ele anda distraído...", ["passo"]),
        B(10, 20, "esconder", ["antagonista"], "noite", "Dois homens escondidos atrás do muro.", []),
        B(20, 30, "assustar", ["vitima"], "noite", "Eles saltam de repente!", ["susto"]),
        B(30, 42, "agarrao", ["antagonista"], "noite", "Seguram ele pelos braços!", ["agarrao"]),
        B(42, 52, "gritar", ["vitima"], "noite", "Socorro!", ["grito"]),
        B(52, 60, "correr_disparado", ["vitima"], "noite", "Ele se solta e foge!", ["passo_corrida"]),
    ], nichos=["jhonatansatiro1", "drama-shorts-play"], descricao="Emboscada: distração, salto, agarrão, fuga."),
    E("defesa_pessoal", "Defesa pessoal", "luta", 60.0, [
        B(0, 10, "andar_sorrateiro", ["antagonista"], "noite", "Ele se aproxima por trás...", ["passo_suave"]),
        B(10, 20, "agarrao", ["antagonista"], "noite", "Ele agarra o braço dela!", ["agarrao"]),
        B(20, 30, "esquiva", ["protagonista"], "noite", "Ela gira e escapa!", ["esquiva"]),
        B(30, 42, "joelhada", ["protagonista"], "noite", "Joelhada certeira!", ["joelhada"]),
        B(42, 52, "cair", ["antagonista"], "noite", "Ele cai no chão.", ["impacto"]),
        B(52, 60, "correr", ["protagonista"], "noite", "Ela corre para a delegacia.", ["passo_corrida"]),
    ], nichos=["drama-shorts-play"], descricao="Defesa pessoal: abordagem, esquiva, joelhada, fuga."),
    E("guerra_gangues", "Guerra de gangues", "luta", 75.0, [
        B(0, 12, "andar", ["protagonista"], "noite", "Ele cruza o território rival.", ["passo"]),
        B(12, 24, "apontar", ["antagonista"], "noite", "Você não devia estar aqui!", []),
        B(24, 36, "ficar_bravo", ["protagonista"], "noite", "Eu vou onde eu quiser!", ["grito"]),
        B(36, 50, "soco_boxe", ["protagonista"], "noite", "Começa a briga!", ["soco"]),
        B(50, 62, "chute_frontal", ["antagonista"], "noite", "Chute voador!", ["chute"]),
        B(62, 75, "correr_disparado", ["protagonista"], "noite", "A polícia chega. Todo mundo foge!", ["passo_corrida", "sirene"]),
    ], nichos=["drama-shorts-play"], descricao="Território rival: provocação, briga generalizada, fuga."),
)

# ---------------------------------------------------------------------------
# 8.2 Carro e trânsito
# ---------------------------------------------------------------------------
_reg(
    E("acidente_carro", "Acidente de carro", "carro", 75.0, [
        B(0, 12, "dirigir", ["protagonista"], "carro", "Ele dirige tranquilo, ouvindo música.", ["motor"]),
        B(12, 22, "olhar_retrovisor", ["protagonista"], "carro", "Olha no espelho...", []),
        B(22, 32, "dirigir_com_passageiro", ["protagonista", "coadjuvante"], "carro", "O passageiro distrai ele.", []),
        B(32, 42, "frear_brusco", ["protagonista"], "carro", "O caminhão freia na frente!", ["freio", "pneu"]),
        B(42, 52, "carro_batendo", ["protagonista"], "carro", "Batida!", ["batida", "vidro"]),
        B(52, 64, "dor_pos_golpe", ["protagonista"], "carro", "Ele segura o peito, com dor...", []),
        B(64, 75, "resgatar_vitima", ["coadjuvante"], "carro", "O passageiro chama o socorro.", ["sirene"]),
    ], nichos=["drama-shorts-play", "jhonatan-diaadia"], descricao="Acidente: distração, frenagem, batida, socorro."),
    E("batida_leve", "Batida leve (estacionamento)", "carro", 45.0, [
        B(0, 10, "estacionar", ["protagonista"], "carro", "Tentando estacionar...", []),
        B(10, 20, "dar_re", ["protagonista"], "carro", "Dá ré devagar...", ["marcha"]),
        B(20, 30, "carro_batendo", ["protagonista"], "carro", "Bate no carro de trás!", ["batida"]),
        B(30, 45, "ficar_bravo", ["protagonista", "antagonista"], "carro", "Os dois descem discutindo.", ["grito"]),
    ], nichos=["jhonatan-diaadia"], descricao="Batidinha de estacionamento: ré, toque, discussão."),
    E("capotamento", "Capotamento", "carro", 60.0, [
        B(0, 10, "dirigir", ["protagonista"], "carro", "Na estrada, à noite.", ["motor"]),
        B(10, 20, "dirigir_nervoso", ["protagonista"], "carro", "Chuva forte, pista molhada.", ["chuva"]),
        B(20, 30, "carro_derrapando", ["protagonista"], "carro", "O carro derrapa!", ["pneu"]),
        B(30, 45, "carro_capotando", ["protagonista"], "carro", "Capota três vezes!", ["capotagem"]),
        B(45, 60, "dor_pos_golpe", ["protagonista"], "carro", "Ele sai do carro, tonto...", []),
    ], nichos=["drama-shorts-play"], descricao="Capotamento na chuva: derrapagem, giros, sobrevivência.", clima="clima_chuva"),
    E("fuga_carro", "Fuga de carro", "carro", 60.0, [
        B(0, 10, "ligar_carro", ["protagonista"], "carro", "Liga o carro às pressas.", ["motor"]),
        B(10, 20, "acelerar", ["protagonista"], "carro", "Acelera fundo!", ["motor"]),
        B(20, 32, "ultrapassar", ["protagonista"], "carro", "Ultrapassa todo mundo!", ["motor"]),
        B(32, 44, "olhar_retrovisor", ["protagonista"], "carro", "A polícia está atrás!", ["sirene"]),
        B(44, 60, "carro_andando", ["protagonista"], "carro", "Ele some na neblina...", ["motor"]),
    ], nichos=["drama-shorts-play"], descricao="Fuga: partida, aceleração, ultrapassagens, sumiço."),
    E("corrida_ilegal", "Corrida ilegal", "carro", 60.0, [
        B(0, 10, "acelerar", ["protagonista", "antagonista"], "carro", "Os dois motores roncam...", ["motor"]),
        B(10, 22, "carro_andando", ["protagonista"], "carro", "Largada! Os dois disparam!", ["motor"]),
        B(22, 34, "ultrapassar", ["antagonista"], "carro", "O rival passa na frente!", ["motor"]),
        B(34, 46, "ultrapassar", ["protagonista"], "carro", "Ele retoma na curva!", ["motor", "pneu"]),
        B(46, 60, "comemorar_vitoria", ["protagonista"], "carro", "Vitória na linha de chegada!", ["grito_alegria"]),
    ], nichos=["drama-shorts-play"], descricao="Racha: largada, ultrapassagens, vitória no fim."),
    E("engarrafamento", "Engarrafamento", "carro", 45.0, [
        B(0, 12, "carro_buzina_fila", ["protagonista"], "carro", "Trânsito parado há uma hora...", ["buzina"]),
        B(12, 24, "buzinar", ["protagonista"], "carro", "Ele buzina, impaciente.", ["buzina"]),
        B(24, 34, "ficar_nervoso", ["protagonista"], "carro", "Olha o relógio pela décima vez.", []),
        B(34, 45, "carro_andando", ["protagonista"], "carro", "Finalmente anda!", ["motor"]),
    ], nichos=["jhonatan-diaadia"], descricao="Engarrafamento: espera, buzina, nervosismo, alívio."),
    E("blitz", "Blitz policial", "carro", 45.0, [
        B(0, 10, "dirigir", ["protagonista"], "carro", "Dirigindo tranquilo...", ["motor"]),
        B(10, 20, "assustar", ["protagonista"], "carro", "Blitz na frente!", ["susto"]),
        B(20, 30, "frear", ["protagonista"], "carro", "Para o carro.", ["freio"]),
        B(30, 45, "mostrar_documento", ["protagonista"], "carro", "Documento e habilitação, por favor.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Blitz: susto, parada, documentos."),
    E("pneu_furado", "Pneu furado", "carro", 45.0, [
        B(0, 10, "dirigir", ["protagonista"], "carro", "Na estrada...", ["motor"]),
        B(10, 20, "assustar", ["protagonista"], "carro", "O carro balança! Pneu furado!", ["susto"]),
        B(20, 30, "frear", ["protagonista"], "carro", "Encosta no acostamento.", ["freio"]),
        B(30, 45, "consertar_carro", ["protagonista"], "carro", "Troca o pneu no sol quente.", ["chave_inglesa"]),
    ], nichos=["jhonatan-diaadia"], descricao="Pneu furado na estrada: susto, parada, troca."),
    E("carro_quebra", "Carro quebra", "carro", 45.0, [
        B(0, 10, "dirigir", ["protagonista"], "carro", "O motor falha...", ["motor"]),
        B(10, 20, "assustar", ["protagonista"], "carro", "O carro morre no meio da rua!", ["susto"]),
        B(20, 30, "empurrar", ["protagonista"], "carro", "Empurra o carro para o lado.", ["empurrao"]),
        B(30, 45, "ligar_para_alguem", ["protagonista"], "carro", "Liga para o mecânico...", ["chamada"]),
    ], nichos=["jhonatan-diaadia"], descricao="Carro quebra: falha, empurrão, ligação para o socorro."),
    E("viagem_estrada", "Viagem de estrada", "carro", 75.0, [
        B(0, 12, "colocar_cinto", ["protagonista", "coadjuvante"], "carro", "Todo mundo de cinto!", ["click_cinto"]),
        B(12, 24, "ligar_carro", ["protagonista"], "carro", "Ligou. Vamos!", ["motor"]),
        B(24, 36, "dirigir_com_passageiro", ["protagonista", "coadjuvante"], "carro", "Cantando junto no caminho.", ["musica"]),
        B(36, 48, "olhar_retrovisor", ["protagonista"], "carro", "Paisagem linda pela janela...", []),
        B(48, 60, "carro_andando", ["protagonista"], "carro", "Horas de estrada...", ["motor"]),
        B(60, 75, "comemorar", ["protagonista", "coadjuvante"], "carro", "Chegamos na praia!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Viagem: cinto, partida, música, paisagem, chegada."),
    E("primeira_aula_direcao", "Primeira aula de direção", "carro", 60.0, [
        B(0, 10, "colocar_cinto", ["protagonista"], "carro", "Cinto colocado. Respira...", ["click_cinto"]),
        B(10, 20, "ligar_carro", ["protagonista"], "carro", "Liga o carro.", ["motor"]),
        B(20, 32, "dirigir_nervoso", ["protagonista"], "carro", "Mãos tremendo no volante...", []),
        B(32, 44, "trocar_marcha", ["protagonista"], "carro", "O carro morre. De novo.", ["marcha"]),
        B(44, 60, "dirigir", ["protagonista"], "carro", "Na terceira tentativa, vai!", ["motor"]),
    ], nichos=["jhonatan-diaadia"], descricao="Primeira aula: nervosismo, carro morrendo, vitória."),
)

# ---------------------------------------------------------------------------
# 8.3 Amor, família e relacionamentos
# ---------------------------------------------------------------------------
_reg(
    E("casamento", "Casamento", "amor", 90.0, [
        B(0, 12, "vestir_roupa", ["protagonista"], "generico", "A noiva se veste...", []),
        B(12, 24, "andar_elegante", ["protagonista"], "generico", "Ela entra na igreja.", ["musica"]),
        B(24, 36, "casar", ["protagonista", "antagonista"], "generico", "Aceitam um ao outro?", ["musica"]),
        B(36, 48, "abracar", ["protagonista", "antagonista"], "generico", "O beijo!", ["grito_alegria"]),
        B(48, 60, "comemorar", ["protagonista", "antagonista", "familia"], "generico", "Os noivos saem sob chuva de arroz!", ["grito_alegria"]),
        B(60, 75, "dancar_festa", ["protagonista", "antagonista"], "generico", "A primeira dança.", ["musica"]),
        B(75, 90, "fazer_festa", ["protagonista", "antagonista", "familia"], "generico", "Festa até de madrugada!", ["musica"]),
    ], nichos=["drama-shorts-play"], descricao="Casamento completo: preparo, entrada, votos, festa."),
    E("pedido_namoro", "Pedido de namoro", "amor", 60.0, [
        B(0, 12, "pensar", ["protagonista"], "por_do_sol", "Ele ensaia o que vai dizer...", []),
        B(12, 24, "andar", ["protagonista"], "por_do_sol", "Caminha até ela no parque.", ["passo"]),
        B(24, 36, "pedir_em_namoro", ["protagonista"], "por_do_sol", "Ajoelha com a caixinha...", ["pedido"]),
        B(36, 48, "assustar", ["antagonista"], "por_do_sol", "Ela cobre a boca, surpresa!", ["surpresa"]),
        B(48, 60, "abracar", ["protagonista", "antagonista"], "por_do_sol", "Ela diz SIM!", ["grito_alegria"]),
    ], nichos=["drama-shorts-play"], descricao="Pedido de namoro ao pôr do sol: ensaio, ajoelho, sim."),
    E("reconciliacao", "Reconciliação", "amor", 60.0, [
        B(0, 12, "ficar_triste", ["protagonista"], "generico", "Dias sem se falar...", []),
        B(12, 24, "andar", ["protagonista"], "generico", "Ele vai até a casa dela.", ["passo"]),
        B(24, 36, "pedir", ["protagonista"], "generico", "Me desculpa. Eu errei.", []),
        B(36, 48, "pensar", ["antagonista"], "generico", "Ela pensa... respira...", []),
        B(48, 60, "fazer_as_pazes", ["protagonista", "antagonista"], "generico", "Abraço. As pazes.", ["abraco"]),
    ], nichos=["drama-shorts-play", "constelacao-sistemica-terapia"], descricao="Reconciliação: distância, pedido de desculpas, perdão."),
    E("traicao_descoberta", "Traição descoberta", "amor", 75.0, [
        B(0, 12, "segurar_celular", ["protagonista"], "generico", "Ela pega o celular dele...", []),
        B(12, 24, "reagir", ["protagonista"], "generico", "Mensagens. Fotos. Tudo.", ["surpresa"]),
        B(24, 36, "ficar_bravo", ["protagonista"], "generico", "Quem é ela?!", ["grito"]),
        B(36, 48, "mostrar_documento", ["protagonista"], "generico", "Olha aqui! A prova!", []),
        B(48, 60, "chorar", ["antagonista"], "generico", "Ele não sabe o que dizer...", ["choro"]),
        B(60, 75, "bater_porta", ["protagonista"], "generico", "Ela sai. Fim.", ["batida_porta"]),
    ], nichos=["drama-shorts-play"], descricao="Traição: celular, prova, confronto, fim."),
    E("separacao", "Separação", "amor", 60.0, [
        B(0, 12, "ficar_triste", ["protagonista", "antagonista"], "generico", "A conversa que ninguém quer ter...", []),
        B(12, 24, "falar_gesticulando", ["protagonista"], "generico", "Não dá mais. A gente tentou.", []),
        B(24, 36, "chorar", ["antagonista"], "generico", "Ela chora...", ["choro"]),
        B(36, 48, "carregar_caixa", ["protagonista"], "generico", "Ele arruma as caixas.", []),
        B(48, 60, "sair_de_casa", ["protagonista"], "generico", "E vai embora.", ["abrir_porta"]),
    ], nichos=["drama-shorts-play"], descricao="Separação: conversa, choro, caixas, partida."),
    E("nascimento_bebe", "Nascimento do bebê", "amor", 75.0, [
        B(0, 12, "assustar", ["protagonista"], "generico", "A bolsa estourou!", ["susto"]),
        B(12, 24, "correr", ["antagonista"], "generico", "Corre para o carro!", ["passo_corrida"]),
        B(24, 36, "dirigir", ["antagonista"], "carro", "Dirige para o hospital!", ["motor"]),
        B(36, 48, "esperar", ["antagonista"], "generico", "Na sala de espera, nervoso...", []),
        B(48, 60, "cuidar_bebe", ["protagonista"], "generico", "O bebê nasce. Ele segura pela primeira vez.", ["choro_bebe"]),
        B(60, 75, "comemorar", ["protagonista", "antagonista"], "generico", "Nasceu! É menino!", ["grito_alegria"]),
    ], nichos=["drama-shorts-play"], descricao="Nascimento: bolsa estoura, corrida, espera, bebê."),
    E("aniversario_surpresa", "Aniversário surpresa", "amor", 60.0, [
        B(0, 10, "fazer_silencio", ["familia"], "generico", "Shhh! Ele está chegando!", []),
        B(10, 20, "abrir_porta", ["protagonista"], "generico", "A porta abre...", ["abrir_porta"]),
        B(20, 30, "surpreender_aniversario", ["familia"], "generico", "SURPRESA!", ["surpresa"]),
        B(30, 42, "assustar", ["protagonista"], "generico", "Ele quase cai para trás!", ["susto"]),
        B(42, 60, "fazer_aniversario", ["protagonista", "familia"], "generico", "Parabéns! Bolo, vela, festa!", ["cantar_parabens"]),
    ], nichos=["drama-shorts-play", "jhonatan-diaadia"], descricao="Festa surpresa: silêncio, porta, grito, bolo."),
    E("reencontro", "Reencontro", "amor", 60.0, [
        B(0, 12, "esperar", ["protagonista"], "generico", "Ele espera no aeroporto...", []),
        B(12, 24, "olhar_retrovisor", ["protagonista"], "generico", "Olha para todos os lados.", []),
        B(24, 36, "assustar", ["protagonista"], "generico", "É ela! Depois de 10 anos!", ["surpresa"]),
        B(36, 48, "correr", ["protagonista"], "generico", "Ele corre!", ["passo_corrida"]),
        B(48, 60, "abracar", ["protagonista", "antagonista"], "generico", "Abraço apertado. Lágrimas.", ["abraco"]),
    ], nichos=["drama-shorts-play"], descricao="Reencontro: espera, reconhecimento, corrida, abraço."),
    E("primeiro_encontro", "Primeiro encontro", "amor", 60.0, [
        B(0, 12, "ficar_nervoso", ["protagonista"], "generico", "Ele chega antes, nervoso...", []),
        B(12, 24, "acenar", ["antagonista"], "generico", "Ela chega sorrindo.", []),
        B(24, 36, "cumprimentar", ["protagonista", "antagonista"], "generico", "Oi! Prazer!", []),
        B(36, 48, "jantar_familia", ["protagonista", "antagonista"], "generico", "Jantam, conversam, riem.", ["risada"]),
        B(48, 60, "andar", ["protagonista", "antagonista"], "por_do_sol", "Caminham juntos ao pôr do sol.", ["passo"]),
    ], nichos=["drama-shorts-play"], descricao="Primeiro encontro: nervosismo, cumprimento, jantar, caminhada."),
    E("ciume", "Ciúme", "amor", 60.0, [
        B(0, 12, "observar", ["protagonista"], "generico", "Ele vê ela rindo com outro...", []),
        B(12, 24, "ficar_bravo", ["protagonista"], "generico", "Quem é esse cara?", ["grito"]),
        B(24, 36, "apontar", ["protagonista"], "generico", "Você está flertando na minha frente!", []),
        B(36, 48, "ficar_triste", ["antagonista"], "generico", "É só um amigo! Você não confia em mim?", ["choro"]),
        B(48, 60, "pedir", ["protagonista"], "generico", "Desculpa... foi o ciúme.", []),
    ], nichos=["drama-shorts-play"], descricao="Ciúme: observação, acusação, mágoa, desculpa."),
)

# ---------------------------------------------------------------------------
# 8.4 Trabalho
# ---------------------------------------------------------------------------
_reg(
    E("demissao", "Demissão", "trabalho", 60.0, [
        B(0, 12, "dar_ordem_gerente", ["antagonista"], "escritorio_corporativo", "Precisamos conversar.", []),
        B(12, 24, "reagir", ["protagonista"], "escritorio_corporativo", "O que está acontecendo?", ["surpresa"]),
        B(24, 36, "demitir_funcionario", ["antagonista"], "escritorio_corporativo", "Você está demitido.", []),
        B(36, 48, "carregar_caixa", ["protagonista"], "escritorio_corporativo", "Ele arruma as coisas na caixa.", []),
        B(48, 60, "sair_de_casa", ["protagonista"], "escritorio_corporativo", "E sai do prédio pela última vez.", []),
    ], nichos=["drama-shorts-play"], descricao="Demissão: chamado, notícia, caixa, saída."),
    E("promocao", "Promoção", "trabalho", 60.0, [
        B(0, 12, "esperar", ["protagonista"], "escritorio_corporativo", "Esperando a reunião...", []),
        B(12, 24, "apresentar", ["antagonista"], "escritorio_corporativo", "Temos uma notícia para você.", []),
        B(24, 36, "assustar", ["protagonista"], "escritorio_corporativo", "Você foi promovido!", ["surpresa"]),
        B(36, 48, "comemorar", ["protagonista"], "escritorio_corporativo", "Ele comemora no escritório!", ["grito_alegria"]),
        B(48, 60, "ligar_para_alguem", ["protagonista"], "escritorio_corporativo", "Liga para contar em casa!", ["chamada"]),
    ], nichos=["drama-shorts-play", "jhonatan-diaadia"], descricao="Promoção: espera, anúncio, comemoração, ligação."),
    E("entrevista_emprego", "Entrevista de emprego", "trabalho", 60.0, [
        B(0, 12, "ficar_nervoso", ["protagonista"], "escritorio_corporativo", "Na sala de espera, nervoso...", []),
        B(12, 24, "cumprimentar", ["protagonista", "antagonista"], "escritorio_corporativo", "Prazer! Sente-se.", []),
        B(24, 36, "falar_gesticulando", ["protagonista"], "escritorio_corporativo", "Conta sua experiência...", []),
        B(36, 48, "pensar", ["antagonista"], "escritorio_corporativo", "O entrevistador pensa...", []),
        B(48, 60, "joinha", ["antagonista"], "escritorio_corporativo", "Você está contratado!", []),
    ], nichos=["jhonatan-diaadia", "drama-shorts-play"], descricao="Entrevista: nervosismo, apresentação, decisão, contrato."),
    E("primeiro_dia_trabalho", "Primeiro dia de trabalho", "trabalho", 60.0, [
        B(0, 12, "chegar_em_casa", ["protagonista"], "escritorio_corporativo", "Chega no novo escritório.", []),
        B(12, 24, "cumprimentar", ["protagonista", "coadjuvante"], "escritorio_corporativo", "Oi! Eu sou o novo!", []),
        B(24, 36, "sentar", ["protagonista"], "escritorio_corporativo", "Senta na sua mesa.", []),
        B(36, 48, "digitar", ["protagonista"], "escritorio_corporativo", "Começa a trabalhar...", []),
        B(48, 60, "comemorar", ["protagonista"], "escritorio_corporativo", "Primeiro dia: deu tudo certo!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Primeiro dia: chegada, apresentação, mesa, trabalho."),
    E("reuniao_tensa", "Reunião tensa", "trabalho", 60.0, [
        B(0, 12, "apresentar_jornal", ["antagonista"], "sala_presidencia", "Os números caíram 40%.", []),
        B(12, 24, "ficar_bravo", ["protagonista"], "sala_presidencia", "Isso é inaceitável!", ["grito"]),
        B(24, 36, "apontar", ["protagonista"], "sala_presidencia", "Quem é o responsável?", []),
        B(36, 48, "ficar_nervoso", ["coadjuvante"], "sala_presidencia", "Todo mundo olha para o chão...", []),
        B(48, 60, "pensar", ["antagonista"], "sala_presidencia", "Silêncio. Alguém tem uma ideia?", []),
    ], nichos=["drama-shorts-play"], descricao="Reunião tensa: números ruins, cobrança, silêncio."),
    E("apresentacao_projeto", "Apresentação de projeto", "trabalho", 60.0, [
        B(0, 12, "ficar_nervoso", ["protagonista"], "escritorio_corporativo", "Respira fundo antes de entrar...", []),
        B(12, 24, "apresentar", ["protagonista"], "escritorio_corporativo", "Bom dia! Este é o projeto.", []),
        B(24, 36, "falar_gesticulando", ["protagonista"], "escritorio_corporativo", "Explica cada parte...", []),
        B(36, 48, "mostrar_documento", ["protagonista"], "escritorio_corporativo", "Aqui estão os resultados!", []),
        B(48, 60, "bater_palma", ["plateia"], "escritorio_corporativo", "Aplausos! Projeto aprovado!", []),
    ], nichos=["drama-shorts-play", "jhonatan-diaadia"], descricao="Apresentação: nervosismo, exposição, resultados, aplausos."),
    E("greve", "Greve", "trabalho", 60.0, [
        B(0, 12, "andar", ["protagonista", "coadjuvante"], "dia", "Os trabalhadores marcham.", ["passo"]),
        B(12, 24, "gritar", ["protagonista"], "dia", "Queremos aumento!", ["grito"]),
        B(24, 36, "mandar_parar", ["antagonista"], "dia", "A polícia barra a marcha.", ["apito"]),
        B(36, 48, "ficar_bravo", ["protagonista"], "dia", "Não vamos recuar!", ["grito"]),
        B(48, 60, "comemorar", ["protagonista", "coadjuvante"], "dia", "A empresa cedeu! Vitória!", ["grito_alegria"]),
    ], nichos=["drama-shorts-play"], descricao="Greve: marcha, gritos, bloqueio, vitória."),
    E("aposentadoria", "Aposentadoria", "trabalho", 60.0, [
        B(0, 12, "trabalhar", ["protagonista"], "escritorio_corporativo", "Último dia de trabalho...", []),
        B(12, 24, "apresentar", ["antagonista"], "escritorio_corporativo", "Uma homenagem para você.", []),
        B(24, 36, "segurar_presente", ["antagonista"], "escritorio_corporativo", "Um presente de todos nós!", []),
        B(36, 48, "chorar", ["protagonista"], "escritorio_corporativo", "Ele se emociona...", ["choro"]),
        B(48, 60, "abracar", ["protagonista", "coadjuvante"], "escritorio_corporativo", "Abraços de despedida. 40 anos de empresa.", []),
    ], nichos=["drama-shorts-play"], descricao="Aposentadoria: último dia, homenagem, presente, emoção."),
    E("fechamento_empresa", "Fechamento da empresa", "trabalho", 60.0, [
        B(0, 12, "apresentar_jornal", ["antagonista"], "sala_presidencia", "A empresa vai fechar.", []),
        B(12, 24, "reagir", ["protagonista", "coadjuvante"], "sala_presidencia", "Como assim?!", ["surpresa"]),
        B(24, 36, "ficar_triste", ["protagonista"], "sala_presidencia", "Todo mundo em choque...", []),
        B(36, 48, "carregar_caixa", ["protagonista"], "escritorio_corporativo", "Caixas, caixas, caixas...", []),
        B(48, 60, "sair_de_casa", ["protagonista"], "escritorio_corporativo", "O prédio fica vazio.", []),
    ], nichos=["drama-shorts-play"], descricao="Fechamento: anúncio, choque, caixas, prédio vazio."),
    E("bonus_inesperado", "Bônus inesperado", "trabalho", 45.0, [
        B(0, 10, "trabalhar", ["protagonista"], "escritorio_corporativo", "Um dia normal...", []),
        B(10, 20, "entregar_encomenda", ["antagonista"], "escritorio_corporativo", "Chega um envelope para você.", []),
        B(20, 30, "abrir_presente", ["protagonista"], "escritorio_corporativo", "Abre... é um bônus!", ["surpresa"]),
        B(30, 45, "comemorar", ["protagonista"], "escritorio_corporativo", "Bônus! Ele comemora!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Bônus surpresa: envelope, abertura, comemoração."),
)

# ---------------------------------------------------------------------------
# 8.5 Mistério e investigação
# ---------------------------------------------------------------------------
_reg(
    E("investigacao_crime", "Investigação de crime", "misterio", 75.0, [
        B(0, 12, "investigar_detetive", ["protagonista"], "noite", "O detetive chega à cena do crime.", []),
        B(12, 24, "usar_lupa", ["protagonista"], "noite", "Examina cada detalhe com a lupa.", []),
        B(24, 36, "encontrar_pista", ["protagonista"], "noite", "Uma pegada. Um fio de cabelo.", ["encontrou"]),
        B(36, 48, "pensar", ["protagonista"], "noite", "Ele monta o quebra-cabeça...", []),
        B(48, 60, "apontar", ["protagonista"], "noite", "Foi você!", []),
        B(60, 75, "prender_suspeito", ["protagonista", "antagonista"], "noite", "Caso encerrado.", ["algema"]),
    ], nichos=["jhonatansatiro1"], descricao="Investigação: cena, lupa, pista, revelação, prisão."),
    E("pista_encontrada", "Pista encontrada", "misterio", 45.0, [
        B(0, 10, "procurar", ["protagonista"], "generico", "Ele procura por toda parte...", []),
        B(10, 20, "abrir_geladeira", ["protagonista"], "generico", "Olha até na geladeira!", ["abrir_porta"]),
        B(20, 30, "assustar", ["protagonista"], "generico", "Achou! Atrás do quadro!", ["surpresa"]),
        B(30, 45, "segurar_chave", ["protagonista"], "generico", "A chave estava aqui o tempo todo.", []),
    ], nichos=["jhonatansatiro1"], descricao="Busca: procura, abre tudo, acha a chave escondida."),
    E("interrogatorio", "Interrogatório", "misterio", 60.0, [
        B(0, 12, "sentar", ["antagonista"], "generico", "O suspeito senta, nervoso.", []),
        B(12, 24, "ficar_nervoso", ["antagonista"], "generico", "Ele sua frio...", []),
        B(24, 36, "apontar", ["protagonista"], "generico", "Onde você estava ontem à noite?", []),
        B(36, 48, "mentir", ["antagonista"], "generico", "Eu... eu estava em casa!", []),
        B(48, 60, "mostrar_documento", ["protagonista"], "generico", "Então explica isso aqui!", []),
    ], nichos=["jhonatansatiro1"], descricao="Interrogatório: nervosismo, perguntas, mentira, prova."),
    E("revelacao_segredo", "Revelação de segredo", "misterio", 60.0, [
        B(0, 12, "falar_gesticulando", ["protagonista"], "generico", "Preciso te contar uma coisa...", []),
        B(12, 24, "fazer_silencio", ["protagonista"], "generico", "Ninguém pode saber.", []),
        B(24, 36, "reagir", ["antagonista"], "generico", "Você está brincando?!", ["surpresa"]),
        B(36, 48, "congelar", ["antagonista"], "generico", "Ela fica paralisada...", []),
        B(48, 60, "chorar", ["antagonista"], "generico", "O segredo muda tudo.", ["choro"]),
    ], nichos=["jhonatansatiro1", "drama-shorts-play"], descricao="Segredo: confidência, choque, paralisia, choro."),
    E("casa_assombrada", "Casa assombrada", "misterio", 75.0, [
        B(0, 12, "andar_sorrateiro", ["protagonista"], "noite", "Ele entra na casa abandonada...", ["passo_suave"]),
        B(12, 24, "assustar", ["protagonista"], "noite", "A porta bate sozinha!", ["batida_porta"]),
        B(24, 36, "congelar", ["protagonista"], "noite", "Um barulho no andar de cima...", []),
        B(36, 48, "olhar_retrovisor", ["protagonista"], "noite", "Ele olha para trás... ninguém.", []),
        B(48, 60, "gritar", ["protagonista"], "noite", "Um vulto passa correndo!", ["grito"]),
        B(60, 75, "correr_disparado", ["protagonista"], "noite", "Ele foge da casa!", ["passo_corrida"]),
    ], nichos=["jhonatansatiro1"], descricao="Casa assombrada: entrada, porta, barulho, vulto, fuga."),
    E("objeto_desaparecido", "Objeto desaparecido", "misterio", 60.0, [
        B(0, 12, "procurar", ["protagonista"], "generico", "Cadê minha aliança?", []),
        B(12, 24, "abrir_geladeira", ["protagonista"], "generico", "Procura em todo lugar...", ["abrir_porta"]),
        B(24, 36, "ficar_nervoso", ["protagonista"], "generico", "Não está em lugar nenhum!", []),
        B(36, 48, "pensar", ["protagonista"], "generico", "Espera... ontem eu estava no parque.", []),
        B(48, 60, "encontrar_pista", ["protagonista"], "generico", "Achou! Estava no bolso do casaco!", ["encontrou"]),
    ], nichos=["jhonatansatiro1"], descricao="Objeto sumido: busca, nervosismo, lembrança, achado."),
    E("carta_misteriosa", "Carta misteriosa", "misterio", 60.0, [
        B(0, 12, "receber_encomenda", ["protagonista"], "generico", "Uma carta sem remetente...", []),
        B(12, 24, "abrir_presente", ["protagonista"], "generico", "Ele abre com cuidado...", ["rasgar"]),
        B(24, 36, "ler_livro", ["protagonista"], "generico", "Lê... e o rosto muda.", []),
        B(36, 48, "assustar", ["protagonista"], "generico", "Se você está lendo isso, fuja!", ["susto"]),
        B(48, 60, "correr", ["protagonista"], "generico", "Ele corre para a porta!", ["passo_corrida"]),
    ], nichos=["jhonatansatiro1"], descricao="Carta anônima: entrega, leitura, aviso, fuga."),
    E("testemunha", "Testemunha", "misterio", 60.0, [
        B(0, 12, "usar_binoculo", ["protagonista"], "noite", "Ele viu tudo da janela...", []),
        B(12, 24, "falar_no_celular", ["protagonista"], "noite", "Liga para a polícia.", ["chamada"]),
        B(24, 36, "apontar", ["protagonista"], "noite", "Foi aquele homem de casaco preto!", []),
        B(36, 48, "ficar_nervoso", ["protagonista"], "noite", "E se ele me viu também?", []),
        B(48, 60, "trancar_porta", ["protagonista"], "noite", "Tranca a porta e apaga a luz.", ["girar_chave"]),
    ], nichos=["jhonatansatiro1"], descricao="Testemunha: viu, ligou, apontou, medo, tranca."),
    E("armadilha", "Armadilha", "misterio", 60.0, [
        B(0, 12, "andar", ["vitima"], "noite", "Ele entra no beco...", ["passo"]),
        B(12, 24, "assustar", ["vitima"], "noite", "A luz apaga!", ["susto"]),
        B(24, 36, "congelar", ["vitima"], "noite", "Passos ao redor...", []),
        B(36, 48, "agarrao", ["antagonista"], "noite", "É uma armadilha!", ["agarrao"]),
        B(48, 60, "correr_disparado", ["vitima"], "noite", "Ele escapa por um triz!", ["passo_corrida"]),
    ], nichos=["jhonatansatiro1", "drama-shorts-play"], descricao="Armadilha: beco, luz apaga, cerco, escape."),
    E("desaparecimento", "Desaparecimento", "misterio", 75.0, [
        B(0, 12, "chegar_em_casa", ["protagonista"], "generico", "Chega em casa. Silêncio.", ["abrir_porta"]),
        B(12, 24, "procurar", ["protagonista"], "generico", "Maria? Você está aí?", []),
        B(24, 36, "assustar", ["protagonista"], "generico", "As coisas dela sumiram!", ["susto"]),
        B(36, 48, "ligar_para_alguem", ["protagonista"], "generico", "Liga para todo mundo. Nada.", ["chamada"]),
        B(48, 60, "chorar", ["protagonista"], "generico", "Ela desapareceu...", ["choro"]),
        B(60, 75, "investigar_detetive", ["protagonista"], "generico", "O detetive assume o caso.", []),
    ], nichos=["jhonatansatiro1"], descricao="Desaparecimento: casa vazia, busca, ligações, investigação."),
)


# ---------------------------------------------------------------------------
# 8.6 Notícia (recriação de acontecimento real)
# ---------------------------------------------------------------------------
_reg(
    E("noticia_acidente", "Notícia: acidente", "noticia", 60.0, [
        B(0, 12, "apresentar_jornal", ["reporter"], "generico", "Um acidente agora há pouco na estrada...", []),
        B(12, 24, "carro_batendo", ["vitima"], "carro", "O carro perdeu o controle...", ["batida"]),
        B(24, 36, "resgatar_vitima", ["coadjuvante"], "carro", "O socorro chegou rápido.", ["sirene"]),
        B(36, 48, "dor_pos_golpe", ["vitima"], "carro", "O motorista passa bem.", []),
        B(48, 60, "apresentar_jornal", ["reporter"], "generico", "A pista já foi liberada.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Recriação de notícia: acidente, socorro, desfecho."),
    E("noticia_luta", "Notícia: luta histórica", "noticia", 75.0, [
        B(0, 12, "apresentar_jornal", ["reporter"], "generico", "A luta do século aconteceu ontem...", []),
        B(12, 24, "guarda", ["protagonista", "antagonista"], "octogono", "Os dois entraram cautelosos.", ["sino"]),
        B(24, 38, "soco_boxe", ["protagonista"], "octogono", "Trocação no segundo round!", ["soco"]),
        B(38, 52, "nocaute", ["antagonista"], "octogono", "Nocaute no terceiro round!", ["impacto"]),
        B(52, 64, "comemorar_vitoria", ["protagonista"], "octogono", "O campeão comemora!", ["grito_alegria"]),
        B(64, 75, "apresentar_jornal", ["reporter"], "generico", "E o cinturão fica com ele.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Recriação de luta famosa: rounds, nocaute, cinturão."),
    E("noticia_crime", "Notícia: crime resolvido", "noticia", 60.0, [
        B(0, 12, "apresentar_jornal", ["reporter"], "generico", "A polícia resolveu o caso...", []),
        B(12, 24, "investigar_detetive", ["protagonista"], "noite", "O detetive seguiu as pistas.", []),
        B(24, 36, "encontrar_pista", ["protagonista"], "noite", "A prova estava no bolso do suspeito.", ["encontrou"]),
        B(36, 48, "prender_suspeito", ["protagonista", "antagonista"], "noite", "Prisão em flagrante.", ["algema"]),
        B(48, 60, "apresentar_jornal", ["reporter"], "generico", "O caso está encerrado.", []),
    ], nichos=["jhonatansatiro1"], descricao="Recriação de crime: investigação, pista, prisão."),
    E("noticia_tempo", "Notícia: tempo extremo", "noticia", 60.0, [
        B(0, 12, "apresentar_jornal", ["reporter"], "generico", "A tempestade chega hoje à noite...", []),
        B(12, 24, "segurar_guarda_chuva", ["protagonista"], "chuva", "O vento já está forte.", ["chuva"]),
        B(24, 36, "correr", ["protagonista"], "chuva", "Todo mundo corre para se abrigar!", ["passo_corrida"]),
        B(36, 48, "esconder", ["protagonista"], "tempestade", "Abrigo na garagem...", []),
        B(48, 60, "apresentar_jornal", ["reporter"], "generico", "A tempestade passa de madrugada.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Recriação de temporal: aviso, chuva, abrigo, passagem.", clima="clima_tempestade"),
    E("noticia_esporte", "Notícia: final de campeonato", "noticia", 75.0, [
        B(0, 12, "apresentar_jornal", ["reporter"], "generico", "A final foi decidida nos pênaltis...", []),
        B(12, 24, "cobrar_penalti", ["protagonista"], "dia", "Ele cobra... e erra!", ["chute"]),
        B(24, 36, "defender_gol", ["antagonista"], "dia", "O goleiro defende!", ["defesa"]),
        B(36, 48, "cobrar_penalti", ["antagonista"], "dia", "Agora é a vez dele... GOL!", ["chute"]),
        B(48, 60, "comemorar_gol", ["antagonista"], "dia", "Campeão! Festa no estádio!", ["grito_gol"]),
        B(60, 75, "apresentar_jornal", ["reporter"], "generico", "O time levanta a taça.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Recriação de final: pênaltis, defesa, gol, taça."),
    E("noticia_famoso", "Notícia: famoso flagrado", "noticia", 60.0, [
        B(0, 12, "apresentar_jornal", ["reporter"], "generico", "O famoso foi flagrado ontem...", []),
        B(12, 24, "fotografar", ["coadjuvante"], "dia", "Os paparazzi clicam sem parar!", ["click"]),
        B(24, 36, "assustar", ["protagonista"], "dia", "Ele tenta esconder o rosto...", ["susto"]),
        B(36, 48, "correr", ["protagonista"], "dia", "Corre para o carro!", ["passo_corrida"]),
        B(48, 60, "apresentar_jornal", ["reporter"], "generico", "A assessoria ainda não se pronunciou.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Recriação de flagra: paparazzi, susto, fuga."),
    E("entrevista_coletiva", "Entrevista coletiva", "noticia", 60.0, [
        B(0, 12, "sentar", ["protagonista"], "generico", "Ele senta diante dos microfones.", []),
        B(12, 24, "entrevistar_reporter", ["reporter"], "generico", "Primeira pergunta...", []),
        B(24, 36, "falar_gesticulando", ["protagonista"], "generico", "Ele responde com calma.", []),
        B(36, 48, "ficar_bravo", ["protagonista"], "generico", "Essa pergunta eu não respondo!", ["grito"]),
        B(48, 60, "levantar", ["protagonista"], "generico", "Levanta e sai da coletiva.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Coletiva: perguntas, resposta, explosão, saída."),
    E("noticia_animal", "Notícia: animal resgatado", "noticia", 60.0, [
        B(0, 12, "apresentar_jornal", ["reporter"], "generico", "Um cachorro ficou preso no telhado...", []),
        B(12, 24, "cachorro_latir", ["vitima"], "dia", "Ele late pedindo ajuda.", ["latido"]),
        B(24, 36, "apagar_fogo", ["protagonista"], "dia", "Os bombeiros chegam com a escada.", ["sirene"]),
        B(36, 48, "resgatar_vitima", ["protagonista"], "dia", "Descem ele com cuidado.", []),
        B(48, 60, "cachorro_abanar_rabo", ["vitima"], "dia", "Ele abana o rabo, salvo!", []),
    ], nichos=["jhonatan-diaadia"], descricao="Resgate animal: preso, latido, escada, salvo."),
)

# ---------------------------------------------------------------------------
# 8.7 Festa e celebração
# ---------------------------------------------------------------------------
_reg(
    E("festa_aniversario", "Festa de aniversário", "festa", 75.0, [
        B(0, 12, "fazer_festa", ["protagonista", "familia"], "generico", "A festa começa!", ["musica"]),
        B(12, 24, "dancar_festa", ["protagonista"], "generico", "Todo mundo dançando!", ["musica"]),
        B(24, 36, "fazer_aniversario", ["protagonista", "familia"], "generico", "Parabéns! Assopra a vela!", ["cantar_parabens"]),
        B(36, 48, "abrir_presente", ["protagonista"], "generico", "Hora dos presentes!", ["rasgar"]),
        B(48, 60, "comer", ["protagonista", "familia"], "generico", "Bolo para todo mundo!", []),
        B(60, 75, "tirar_foto_familia", ["protagonista", "familia"], "generico", "Foto de família para guardar.", ["click"]),
    ], nichos=["jhonatan-diaadia", "drama-shorts-play"], descricao="Aniversário: festa, dança, bolo, presentes, foto."),
    E("formatura", "Formatura", "festa", 60.0, [
        B(0, 12, "andar_elegante", ["protagonista"], "generico", "Os formandos entram...", ["musica"]),
        B(12, 24, "sentar", ["protagonista"], "generico", "Sentam para a cerimônia.", []),
        B(24, 36, "apresentar", ["antagonista"], "generico", "Chamam o nome dele!", []),
        B(36, 48, "levantar", ["protagonista"], "generico", "Ele levanta, emocionado.", []),
        B(48, 60, "comemorar", ["protagonista", "familia"], "generico", "Diploma na mão! Formado!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Formatura: entrada, cerimônia, diploma, comemoração."),
    E("churrasco", "Churrasco", "festa", 60.0, [
        B(0, 12, "fritar", ["protagonista"], "dia", "A carne na chapa...", ["chiado"]),
        B(12, 24, "servir_comida", ["protagonista"], "dia", "Serve para todo mundo.", []),
        B(24, 36, "comer", ["protagonista", "familia"], "dia", "Todo mundo comendo e rindo.", ["risada"]),
        B(36, 48, "beber", ["protagonista"], "dia", "Cerveja gelada...", ["gole"]),
        B(48, 60, "dancar_samba", ["protagonista", "familia"], "dia", "Samba no quintal!", ["musica"]),
    ], nichos=["jhonatan-diaadia"], descricao="Churrasco: chapa, serviço, comida, samba."),
    E("show_musica", "Show de música", "festa", 75.0, [
        B(0, 12, "tocar_show", ["protagonista"], "noite", "O show começa!", ["musica"]),
        B(12, 24, "cantar_microfone", ["protagonista"], "noite", "Ele canta o primeiro sucesso.", ["canto"]),
        B(24, 36, "tocar_bateria", ["coadjuvante"], "noite", "A bateria entra pesada!", ["musica"]),
        B(36, 48, "dancar_festa", ["plateia"], "noite", "A plateia dança junto!", ["musica"]),
        B(48, 60, "comemorar", ["protagonista"], "noite", "Bis! Bis! Bis!", ["grito_alegria"]),
        B(60, 75, "bater_palma", ["plateia"], "noite", "Aplausos de pé!", []),
    ], nichos=["jhonatan-diaadia"], descricao="Show: abertura, canto, bateria, plateia, bis."),
    E("carnaval", "Carnaval", "festa", 60.0, [
        B(0, 12, "dancar_samba", ["protagonista", "coadjuvante"], "dia", "O bloco passa na rua!", ["musica"]),
        B(12, 24, "dancar_funk", ["protagonista"], "dia", "Todo mundo dançando!", ["musica"]),
        B(24, 36, "comemorar", ["protagonista"], "dia", "Confete e serpentina!", ["grito_alegria"]),
        B(36, 48, "beber", ["protagonista"], "dia", "Água para aguentar o calor...", ["gole"]),
        B(48, 60, "dancar_samba", ["protagonista", "coadjuvante"], "dia", "Até o sol se pôr!", ["musica"]),
    ], nichos=["jhonatan-diaadia"], descricao="Carnaval: bloco, samba, confete, festa na rua."),
    E("natal", "Natal em família", "festa", 75.0, [
        B(0, 12, "arrumar_cama", ["protagonista"], "generico", "A casa toda arrumada...", []),
        B(12, 24, "cozinhar_jantar", ["protagonista"], "generico", "A ceia no forno...", []),
        B(24, 36, "jantar_familia", ["protagonista", "familia"], "generico", "Ceia de Natal, todo mundo junto.", []),
        B(36, 48, "segurar_presente", ["protagonista"], "generico", "Hora de trocar os presentes!", []),
        B(48, 60, "abrir_presente", ["protagonista", "familia"], "generico", "Papel voando para todo lado!", ["rasgar"]),
        B(60, 75, "abracar", ["protagonista", "familia"], "generico", "Feliz Natal!", ["abraco"]),
    ], nichos=["jhonatan-diaadia", "drama-shorts-play"], descricao="Natal: arrumação, ceia, presentes, abraço."),
    E("ano_novo", "Ano Novo", "festa", 60.0, [
        B(0, 12, "esperar", ["protagonista", "familia"], "noite", "Contagem regressiva...", []),
        B(12, 24, "olhar_retrovisor", ["protagonista"], "noite", "Olha o relógio...", []),
        B(24, 36, "comemorar", ["protagonista", "familia"], "noite", "Feliz Ano Novo!", ["grito_alegria"]),
        B(36, 48, "abracar", ["protagonista", "familia"], "noite", "Abraços e votos...", []),
        B(48, 60, "fazer_festa", ["protagonista", "familia"], "noite", "Fogos no céu!", ["musica"]),
    ], nichos=["jhonatan-diaadia"], descricao="Ano Novo: espera, contagem, fogos, abraços."),
    E("cha_bebe", "Chá de bebê", "festa", 60.0, [
        B(0, 12, "fazer_festa", ["protagonista", "familia"], "generico", "O chá de bebê começa!", ["musica"]),
        B(12, 24, "abrir_presente", ["protagonista"], "generico", "Presentes para o bebê!", ["rasgar"]),
        B(24, 36, "cuidar_bebe", ["protagonista"], "generico", "Ela segura o bonequinho...", []),
        B(36, 48, "comer", ["protagonista", "familia"], "generico", "Docinhos e salgados.", []),
        B(48, 60, "tirar_foto_familia", ["protagonista", "familia"], "generico", "Foto com todas as amigas.", ["click"]),
    ], nichos=["jhonatan-diaadia"], descricao="Chá de bebê: festa, presentes, doces, foto."),
    E("baile_formatura", "Baile de formatura", "festa", 60.0, [
        B(0, 12, "vestir_roupa", ["protagonista"], "generico", "Vestido de gala...", []),
        B(12, 24, "andar_elegante", ["protagonista"], "generico", "Entrada triunfal no salão.", ["musica"]),
        B(24, 36, "dancar_ballet", ["protagonista", "antagonista"], "generico", "A valsa...", ["musica"]),
        B(36, 48, "dancar_festa", ["protagonista", "antagonista"], "generico", "Depois a festa solta!", ["musica"]),
        B(48, 60, "comemorar", ["protagonista"], "generico", "A noite é nossa!", ["grito_alegria"]),
    ], nichos=["drama-shorts-play"], descricao="Baile: gala, entrada, valsa, festa."),
    E("festa_junina", "Festa junina", "festa", 60.0, [
        B(0, 12, "dancar_forro", ["protagonista", "coadjuvante"], "noite", "Quadrilha no arraial!", ["musica"]),
        B(12, 24, "comer", ["protagonista"], "noite", "Pipoca, paçoca, quentão...", []),
        B(24, 36, "dancar_forro", ["protagonista", "coadjuvante"], "noite", "Forró até de madrugada!", ["musica"]),
        B(36, 48, "comemorar", ["protagonista"], "noite", "Fogueira acesa!", ["grito_alegria"]),
        B(48, 60, "tirar_foto_familia", ["protagonista", "familia"], "noite", "Foto no arraial.", ["click"]),
    ], nichos=["jhonatan-diaadia"], descricao="Festa junina: quadrilha, comidas, fogueira, forró."),
)

# ---------------------------------------------------------------------------
# 8.8 Cotidiano e vlog
# ---------------------------------------------------------------------------
_reg(
    E("rotina_manha", "Rotina da manhã (vlog)", "cotidiano", 75.0, [
        B(0, 12, "acordar", ["protagonista"], "generico", "Bom dia! Acordando...", ["bocejo"]),
        B(12, 24, "escovar_dentes", ["protagonista"], "generico", "Escova os dentes.", []),
        B(24, 36, "tomar_cafe", ["protagonista"], "generico", "Café da manhã.", ["gole"]),
        B(36, 48, "vestir_roupa", ["protagonista"], "generico", "Escolhe a roupa do dia.", []),
        B(48, 60, "sair_de_casa", ["protagonista"], "generico", "E sai para o dia!", ["abrir_porta"]),
        B(60, 75, "gravar_video", ["protagonista"], "dia", "E aí, galera! Começando o dia!", ["gravando"]),
    ], nichos=["jhonatan-diaadia"], descricao="Vlog da manhã: acordar, higiene, café, saída."),
    E("dia_trabalho_vlog", "Um dia de trabalho (vlog)", "cotidiano", 75.0, [
        B(0, 12, "ir_ao_trabalho", ["protagonista"], "dia", "Indo para o trabalho...", ["passo"]),
        B(12, 24, "trabalhar", ["protagonista"], "escritorio_corporativo", "Mesa, computador, café.", []),
        B(24, 36, "digitar", ["protagonista"], "escritorio_corporativo", "Reunião atrás de reunião...", []),
        B(36, 48, "comer", ["protagonista"], "escritorio_corporativo", "Almoço rapidinho.", []),
        B(48, 60, "voltar_do_trabalho", ["protagonista"], "dia", "Fim do expediente!", []),
        B(60, 75, "chegar_em_casa", ["protagonista"], "generico", "Em casa, enfim!", ["suspiro"]),
    ], nichos=["jhonatan-diaadia"], descricao="Vlog de trabalho: ida, expediente, almoço, volta."),
    E("compras_mercado", "Compras no mercado", "cotidiano", 60.0, [
        B(0, 10, "fazer_compras", ["protagonista"], "generico", "Lista na mão...", []),
        B(10, 22, "pegar", ["protagonista"], "generico", "Pega o arroz, o feijão...", ["pegar"]),
        B(22, 34, "passar_no_caixa", ["protagonista"], "generico", "Passa tudo no caixa.", []),
        B(34, 46, "pagar_conta", ["protagonista"], "generico", "Paga no cartão.", ["pagar"]),
        B(46, 60, "segurar_sacola", ["protagonista"], "generico", "Sacolas pesadas para casa!", []),
    ], nichos=["jhonatan-diaadia"], descricao="Mercado: lista, prateleira, caixa, pagamento, sacolas."),
    E("viagem_praia", "Viagem à praia", "cotidiano", 75.0, [
        B(0, 12, "viajar", ["protagonista", "familia"], "dia", "Mala pronta! Partiu praia!", []),
        B(12, 24, "carro_andando", ["protagonista"], "carro", "Estrada com vista para o mar.", ["motor"]),
        B(24, 36, "ir_a_praia", ["protagonista"], "dia", "Chegou! Corre para o mar!", ["grito_alegria"]),
        B(36, 48, "nadar_crawl", ["protagonista"], "dia", "Mergulho no mar!", ["splash"]),
        B(48, 60, "tomar_sol", ["protagonista"], "dia", "Sol, descanso, paz...", []),
        B(60, 75, "tirar_foto_familia", ["protagonista", "familia"], "dia", "Foto do pôr do sol na praia.", ["click"]),
    ], nichos=["jhonatan-diaadia"], descricao="Viagem à praia: mala, estrada, mar, sol, foto."),
    E("passeio_parque", "Passeio no parque", "cotidiano", 60.0, [
        B(0, 12, "passear_cachorro", ["protagonista"], "dia", "Passeio com o cachorro.", ["passo"]),
        B(12, 24, "cachorro_correr", ["vitima"], "dia", "Ele corre atrás da bolinha!", ["passo_corrida"]),
        B(24, 36, "fazer_piquenique", ["protagonista", "familia"], "dia", "Piquenique na grama.", ["servir"]),
        B(36, 48, "brincar_crianca", ["protagonista"], "dia", "Brinca com as crianças.", ["risada"]),
        B(48, 60, "tomar_sol", ["protagonista"], "dia", "Descansa debaixo da árvore.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Parque: cachorro, piquenique, brincadeira, descanso."),
    E("academia", "Treino na academia", "cotidiano", 60.0, [
        B(0, 10, "alongar", ["protagonista"], "generico", "Aquecimento...", []),
        B(10, 22, "correr_maratona", ["protagonista"], "generico", "Esteira, 30 minutos.", ["passo_corrida"]),
        B(22, 34, "levantar_peso", ["protagonista"], "generico", "Supino!", ["esforco"]),
        B(34, 46, "fazer_abdominal", ["protagonista"], "generico", "Abdominais...", ["esforco"]),
        B(46, 60, "beber", ["protagonista"], "generico", "Água! Treino completo!", ["gole"]),
    ], nichos=["jhonatan-diaadia"], descricao="Academia: aquecimento, esteira, peso, abdominal, água."),
    E("consulta_medica", "Consulta médica", "cotidiano", 60.0, [
        B(0, 12, "ir_ao_medico", ["protagonista"], "generico", "Chega no consultório.", []),
        B(12, 24, "esperar", ["protagonista"], "generico", "Espera ser chamado...", []),
        B(24, 36, "examinar_paciente", ["coadjuvante"], "generico", "O médico examina.", []),
        B(36, 48, "aplicar_injecao", ["coadjuvante"], "generico", "Uma injeção rapidinha...", ["injecao"]),
        B(48, 60, "agradecer", ["protagonista"], "generico", "Obrigado, doutor!", []),
    ], nichos=["jhonatan-diaadia"], descricao="Consulta: chegada, espera, exame, injeção, agradecimento."),
    E("mudanca_casa", "Mudança de casa", "cotidiano", 75.0, [
        B(0, 12, "carregar_caixa", ["protagonista"], "generico", "Caixa por caixa...", []),
        B(12, 24, "pegar_cadeira", ["protagonista"], "generico", "Move os móveis.", ["arrastar"]),
        B(24, 36, "empurrar", ["protagonista"], "generico", "Empurra o sofá.", ["empurrao"]),
        B(36, 48, "carregar_pesado", ["protagonista"], "generico", "A geladeira é o pior!", ["esforco"]),
        B(48, 60, "arrumar_cama", ["protagonista"], "generico", "Arruma a cama nova.", []),
        B(60, 75, "comemorar", ["protagonista"], "generico", "Casa nova! Lar doce lar!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Mudança: caixas, móveis, sofá, geladeira, casa nova."),
    E("reforma_casa", "Reforma da casa", "cotidiano", 75.0, [
        B(0, 12, "martelar", ["protagonista"], "generico", "Martelo na parede...", []),
        B(12, 24, "furar_parede", ["protagonista"], "generico", "Furadeira!", ["furadeira"]),
        B(24, 36, "pintar_parede", ["protagonista"], "generico", "Pinta a parede de novo.", []),
        B(36, 48, "assentar_tijolo", ["protagonista"], "generico", "Levanta a parede.", ["assentar"]),
        B(48, 60, "limpar_janela", ["protagonista"], "generico", "Limpa tudo no final.", []),
        B(60, 75, "comemorar", ["protagonista"], "generico", "Reforma pronta!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Reforma: martelo, furadeira, tinta, tijolo, limpeza."),
    E("dia_chuva", "Dia de chuva em casa", "cotidiano", 60.0, [
        B(0, 12, "olhar_retrovisor", ["protagonista"], "chuva", "Chuva lá fora...", ["chuva"]),
        B(12, 24, "ler_livro", ["protagonista"], "generico", "Livro e cobertor.", []),
        B(24, 36, "tomar_cafe", ["protagonista"], "generico", "Café quentinho.", ["gole"]),
        B(36, 48, "assistir_tv", ["protagonista"], "generico", "Filme na TV.", ["risada"]),
        B(48, 60, "dormir", ["protagonista"], "generico", "Cochilo com o barulho da chuva.", ["chuva"]),
    ], nichos=["jhonatan-diaadia"], descricao="Dia chuvoso: janela, livro, café, filme, cochilo.", clima="clima_chuva"),
)

# ---------------------------------------------------------------------------
# 8.9 Terapia e constelação
# ---------------------------------------------------------------------------
_reg(
    E("sessao_terapia", "Sessão de terapia", "terapia", 75.0, [
        B(0, 12, "sentar", ["protagonista"], "generico", "Senta na poltrona...", []),
        B(12, 24, "aconselhar_terapeuta", ["defensora"], "generico", "A terapeuta escuta em silêncio.", []),
        B(24, 36, "falar_gesticulando", ["protagonista"], "generico", "Ele conta tudo o que sente...", []),
        B(36, 48, "chorar", ["protagonista"], "generico", "As lágrimas vêm...", ["choro"]),
        B(48, 60, "consolar", ["defensora"], "generico", "Ela acolhe, sem julgar.", []),
        B(60, 75, "suspirar", ["protagonista"], "generico", "Respira fundo. Mais leve.", ["suspiro"]),
    ], nichos=["constelacao-sistemica-terapia"], descricao="Terapia: chegada, escuta, desabafo, choro, acolhimento."),
    E("constelacao_familiar", "Constelação familiar", "terapia", 75.0, [
        B(0, 12, "sentar", ["protagonista", "familia"], "generico", "O círculo se forma...", []),
        B(12, 24, "aconselhar_terapeuta", ["defensora"], "generico", "A facilitadora explica.", []),
        B(24, 36, "apontar", ["defensora"], "generico", "Você representa o pai...", []),
        B(36, 48, "falar_gesticulando", ["protagonista"], "generico", "Ele sente o que o pai sentia.", []),
        B(48, 60, "chorar", ["protagonista"], "generico", "A emoção toma conta...", ["choro"]),
        B(60, 75, "abracar", ["protagonista", "familia"], "generico", "Abraço de reconciliação.", ["abraco"]),
    ], nichos=["constelacao-sistemica-terapia"], descricao="Constelação: círculo, representantes, emoção, abraço."),
    E("meditacao_guiada", "Meditação guiada", "terapia", 60.0, [
        B(0, 12, "meditar", ["protagonista"], "generico", "Fecha os olhos...", []),
        B(12, 24, "suspirar", ["protagonista"], "generico", "Respira fundo...", ["suspiro"]),
        B(24, 36, "meditar", ["protagonista"], "generico", "Solta os ombros, relaxa...", []),
        B(36, 48, "cochilar", ["protagonista"], "generico", "Quase dorme de tão relaxado...", []),
        B(48, 60, "alongar", ["protagonista"], "generico", "Abre os olhos, renovado.", []),
    ], nichos=["constelacao-sistemica-terapia"], descricao="Meditação: olhos fechados, respiração, relaxamento."),
    E("perdao_familiar", "Perdão em família", "terapia", 75.0, [
        B(0, 12, "ficar_triste", ["protagonista", "antagonista"], "generico", "Anos sem se falar...", []),
        B(12, 24, "falar_gesticulando", ["protagonista"], "generico", "Eu vim pedir perdão.", []),
        B(24, 36, "pensar", ["antagonista"], "generico", "Silêncio longo...", []),
        B(36, 48, "chorar", ["antagonista"], "generico", "As lágrimas vêm dos dois lados.", ["choro"]),
        B(48, 60, "implorar_perdao", ["protagonista"], "generico", "De joelhos, pede perdão.", []),
        B(60, 75, "fazer_as_pazes", ["protagonista", "antagonista"], "generico", "Abraço. Família de novo.", ["abraco"]),
    ], nichos=["constelacao-sistemica-terapia", "drama-shorts-play"], descricao="Perdão: distância, pedido, choro, reconciliação."),
    E("luto", "Luto e despedida", "terapia", 75.0, [
        B(0, 12, "ficar_triste", ["protagonista"], "generico", "A notícia chega...", []),
        B(12, 24, "chorar", ["protagonista"], "generico", "O choro não para...", ["choro"]),
        B(24, 36, "consolar", ["familia"], "generico", "A família abraça.", ["abraco"]),
        B(36, 48, "rezar", ["protagonista"], "generico", "Uma oração em silêncio.", []),
        B(48, 60, "suspirar", ["protagonista"], "generico", "Respira. A dor fica, mas passa.", ["suspiro"]),
        B(60, 75, "olhar_retrovisor", ["protagonista"], "por_do_sol", "Olha o pôr do sol. Ele vive em nós.", []),
    ], nichos=["constelacao-sistemica-terapia"], descricao="Luto: notícia, choro, abraço, oração, aceitação."),
    E("superacao", "Superação", "terapia", 75.0, [
        B(0, 12, "desanimar", ["protagonista"], "generico", "Ele pensou em desistir...", []),
        B(12, 24, "ficar_triste", ["protagonista"], "generico", "Dias difíceis.", []),
        B(24, 36, "aconselhar_terapeuta", ["defensora"], "generico", "Você é mais forte do que pensa.", []),
        B(36, 48, "pensar", ["protagonista"], "generico", "Ele reflete...", []),
        B(48, 60, "levantar", ["protagonista"], "generico", "Levanta. De novo.", []),
        B(60, 75, "comemorar", ["protagonista"], "generico", "Conseguiu! Superação!", ["grito_alegria"]),
    ], nichos=["constelacao-sistemica-terapia"], descricao="Superação: desistência, apoio, reflexão, vitória."),
    E("reconciliacao_familiar", "Reconciliação familiar", "terapia", 75.0, [
        B(0, 12, "jantar_familia", ["protagonista", "familia"], "generico", "Jantar em silêncio...", []),
        B(12, 24, "falar_gesticulando", ["protagonista"], "generico", "Precisamos conversar.", []),
        B(24, 36, "chorar", ["antagonista"], "generico", "Mágoas antigas vêm à tona.", ["choro"]),
        B(36, 48, "consolar", ["defensora"], "generico", "A mãe medeia a conversa.", []),
        B(48, 60, "fazer_as_pazes", ["protagonista", "antagonista"], "generico", "As pazes, enfim.", ["abraco"]),
        B(60, 75, "jantar_familia", ["protagonista", "familia"], "generico", "E o jantar continua, agora com risos.", ["risada"]),
    ], nichos=["constelacao-sistemica-terapia", "drama-shorts-play"], descricao="Reconciliação: jantar tenso, conversa, choro, paz."),
)

# ---------------------------------------------------------------------------
# 8.10 Glitch e estranho (spot-the-glitch)
# ---------------------------------------------------------------------------
_reg(
    E("glitch_tela", "Glitch na tela", "glitch", 45.0, [
        B(0, 10, "segurar_celular", ["protagonista"], "generico", "Olhando o celular...", []),
        B(10, 20, "assustar", ["protagonista"], "generico", "A tela pisca sozinha!", ["susto"]),
        B(20, 30, "congelar", ["protagonista"], "generico", "O celular trava... e volta.", []),
        B(30, 45, "reagir", ["protagonista"], "generico", "Isso não era para acontecer!", ["surpresa"]),
    ], nichos=["spot-the-glitch"], descricao="Glitch: tela pisca, trava, volta — erro impossível."),
    E("objeto_some", "Objeto some", "glitch", 60.0, [
        B(0, 12, "segurar_copo", ["protagonista"], "generico", "Ele segura o copo...", []),
        B(12, 24, "assustar", ["protagonista"], "generico", "O copo some da mão dele!", ["susto"]),
        B(24, 36, "procurar", ["protagonista"], "generico", "Procura em todo lugar. Nada.", []),
        B(36, 48, "reagir", ["protagonista"], "generico", "Ele pisca... e o copo volta!", ["surpresa"]),
        B(48, 60, "congelar", ["protagonista"], "generico", "Ele fica parado, sem entender.", []),
    ], nichos=["spot-the-glitch"], descricao="Objeto some e volta: impossível, gravado, real."),
    E("tempo_repete", "O tempo repete", "glitch", 60.0, [
        B(0, 12, "andar", ["protagonista"], "dia", "Ele anda pela rua...", ["passo"]),
        B(12, 24, "tropecar", ["protagonista"], "dia", "Tropeça na mesma pedra.", ["tropeco"]),
        B(24, 36, "andar", ["protagonista"], "dia", "De novo. A mesma rua.", ["passo"]),
        B(36, 48, "tropecar", ["protagonista"], "dia", "De novo! A mesma pedra!", ["tropeco"]),
        B(48, 60, "assustar", ["protagonista"], "dia", "O dia está repetindo!", ["susto"]),
    ], nichos=["spot-the-glitch"], descricao="Loop temporal: mesmo tropeço, mesmo dia, de novo."),
    E("espelho_estranho", "Espelho estranho", "glitch", 60.0, [
        B(0, 12, "escovar_dentes", ["protagonista"], "generico", "Escovando os dentes...", []),
        B(12, 24, "assustar", ["protagonista"], "generico", "O reflexo não acompanha!", ["susto"]),
        B(24, 36, "acenar", ["protagonista"], "generico", "Ele acena... o reflexo não.", []),
        B(36, 48, "congelar", ["protagonista"], "generico", "O reflexo sorri sozinho.", []),
        B(48, 60, "correr_disparado", ["protagonista"], "generico", "Ele foge do banheiro!", ["passo_corrida"]),
    ], nichos=["spot-the-glitch"], descricao="Espelho: reflexo com vida própria, sorriso, fuga."),
    E("voz_misteriosa", "Voz misteriosa", "glitch", 60.0, [
        B(0, 12, "ficar_parado", ["protagonista"], "noite", "Silêncio na casa...", []),
        B(12, 24, "assustar", ["protagonista"], "noite", "Uma voz chama o nome dele!", ["susto"]),
        B(24, 36, "procurar", ["protagonista"], "noite", "Procura. Ninguém em casa.", []),
        B(36, 48, "congelar", ["protagonista"], "noite", "A voz chama de novo...", []),
        B(48, 60, "correr", ["protagonista"], "noite", "Ele sai correndo!", ["passo_corrida"]),
    ], nichos=["spot-the-glitch"], descricao="Voz sem dono: chama, procura, chama de novo, fuga."),
    E("celular_liga_sozinho", "Celular liga sozinho", "glitch", 45.0, [
        B(0, 10, "dormir", ["protagonista"], "noite", "Ele dorme...", []),
        B(10, 20, "assustar", ["protagonista"], "noite", "O celular acende sozinho!", ["susto"]),
        B(20, 30, "segurar_celular", ["protagonista"], "noite", "Tela acesa. Nenhuma notificação.", []),
        B(30, 45, "falar_no_celular", ["protagonista"], "noite", "Alguém liga... e desliga.", ["chamada"]),
    ], nichos=["spot-the-glitch"], descricao="Celular assombrado: acende, liga, desliga sozinho."),
    E("realidade_falha", "A realidade falha", "glitch", 60.0, [
        B(0, 12, "andar", ["protagonista"], "dia", "Caminhando normal...", ["passo"]),
        B(12, 24, "assustar", ["protagonista"], "dia", "O prédio some por um segundo!", ["susto"]),
        B(24, 36, "congelar", ["protagonista"], "dia", "As pessoas congelam no lugar...", []),
        B(36, 48, "reagir", ["protagonista"], "dia", "Tudo volta... como se nada tivesse acontecido.", ["surpresa"]),
        B(48, 60, "ficar_nervoso", ["protagonista"], "dia", "Só ele percebeu.", []),
    ], nichos=["spot-the-glitch"], descricao="Falha na realidade: prédio some, pessoas congelam, volta."),
    E("sonho_lucido", "Sonho lúcido", "glitch", 60.0, [
        B(0, 12, "dormir", ["protagonista"], "noite", "Ele dorme...", []),
        B(12, 24, "sonhar", ["protagonista"], "noite", "Sonha que está voando...", []),
        B(24, 36, "assustar", ["protagonista"], "noite", "Percebe que está sonhando!", ["susto"]),
        B(36, 48, "voar", ["protagonista"], "noite", "E voa de verdade no sonho!", []),
        B(48, 60, "acordar", ["protagonista"], "noite", "Acorda... ou será que não?", []),
    ], nichos=["spot-the-glitch"], descricao="Sonho lúcido: dorme, percebe, voa, acorda em dúvida."),
)

# ---------------------------------------------------------------------------
# 8.11 Esportes
# ---------------------------------------------------------------------------
_reg(
    E("final_futebol", "Final de futebol", "esporte", 90.0, [
        B(0, 12, "correr", ["protagonista", "antagonista"], "dia", "O jogo começa!", ["passo_corrida"]),
        B(12, 24, "driblar", ["protagonista"], "dia", "Drible desconcertante!", ["drible"]),
        B(24, 36, "chutar_bola", ["protagonista"], "dia", "Chute! Na trave!", ["chute"]),
        B(36, 48, "defender_gol", ["antagonista"], "dia", "Que defesa do goleiro!", ["defesa"]),
        B(48, 60, "cabecear_bola", ["protagonista"], "dia", "Cabeçada! É GOL!", ["cabecada"]),
        B(60, 72, "comemorar_gol", ["protagonista"], "dia", "Gol do título!", ["grito_gol"]),
        B(72, 90, "comemorar", ["protagonista", "coadjuvante"], "dia", "Campeões! Taça levantada!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Final: drible, trave, defesa, gol de cabeça, taça."),
    E("luta_titulo", "Luta pelo título", "esporte", 90.0, [
        B(0, 12, "guarda", ["protagonista", "antagonista"], "octogono", "Os lutadores se encaram.", ["sino"]),
        B(12, 24, "soco_boxe", ["protagonista"], "octogono", "Sequência de socos!", ["soco"]),
        B(24, 36, "bloqueio", ["antagonista"], "octogono", "O campeão bloqueia tudo!", ["bloqueio"]),
        B(36, 48, "chute_giratorio", ["protagonista"], "octogono", "Chute giratório!", ["chute"]),
        B(48, 60, "queda_luta", ["protagonista"], "octogono", "Queda! Ele derruba o campeão!", ["queda"]),
        B(60, 72, "finalizacao", ["protagonista"], "octogono", "Chave de braço! Ele vai desistir!", ["agarrao"]),
        B(72, 82, "nocaute", ["antagonista"], "octogono", "Desistência! Novo campeão!", ["impacto"]),
        B(82, 90, "comemorar_vitoria", ["protagonista"], "octogono", "E o cinturão é dele!", ["grito_alegria"]),
    ], nichos=["drama-shorts-play"], descricao="Disputa de cinturão: rounds, queda, finalização, título."),
    E("maratona", "Maratona", "esporte", 75.0, [
        B(0, 12, "correr_maratona", ["protagonista"], "dia", "Largada! Milhares correndo!", ["passo_corrida"]),
        B(12, 24, "correr", ["protagonista"], "dia", "Km 10. Ritmo bom.", ["passo_corrida"]),
        B(24, 36, "beber", ["protagonista"], "dia", "Água no posto de hidratação.", ["gole"]),
        B(36, 48, "cambalear", ["protagonista"], "dia", "Km 30. As pernas pesam...", []),
        B(48, 60, "correr_disparado", ["protagonista"], "dia", "Últimos 100 metros! Sprint!", ["passo_corrida"]),
        B(60, 75, "comemorar", ["protagonista"], "dia", "Cruzou a linha! Maratonista!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Maratona: largada, ritmo, cansaço, sprint, chegada."),
    E("campeonato_natacao", "Campeonato de natação", "esporte", 60.0, [
        B(0, 10, "mergulhar", ["protagonista", "antagonista"], "dia", "Mergulho na largada!", ["mergulho"]),
        B(10, 22, "nadar_crawl", ["protagonista"], "dia", "Crawl forte!", ["splash"]),
        B(22, 34, "nadar_crawl", ["antagonista"], "dia", "O rival encosta!", ["splash"]),
        B(34, 46, "nadar_crawl", ["protagonista"], "dia", "Últimos 25 metros!", ["splash"]),
        B(46, 60, "comemorar", ["protagonista"], "dia", "Vitória por um dedo! Ouro!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Natação: mergulho, crawl, disputa, toque, ouro."),
    E("treino_dificil", "Treino difícil", "esporte", 60.0, [
        B(0, 10, "alongar", ["protagonista"], "generico", "Aquecimento...", []),
        B(10, 22, "fazer_flexao", ["protagonista"], "generico", "Flexões! Mais dez!", ["esforco"]),
        B(22, 34, "fazer_abdominal", ["protagonista"], "generico", "Abdominais...", ["esforco"]),
        B(34, 46, "pular_corda", ["protagonista"], "generico", "Corda! Sem parar!", []),
        B(46, 60, "levantar_peso", ["protagonista"], "generico", "Última série! Conseguiu!", ["levantamento"]),
    ], nichos=["jhonatan-diaadia"], descricao="Treino: aquecimento, flexão, abdominal, corda, peso."),
    E("lesao_esporte", "Lesão no esporte", "esporte", 60.0, [
        B(0, 12, "correr", ["protagonista"], "dia", "Correndo atrás da bola...", ["passo_corrida"]),
        B(12, 24, "tropecar", ["protagonista"], "dia", "Torceu o tornozelo!", ["tropeco"]),
        B(24, 36, "cair", ["protagonista"], "dia", "Ele cai gritando de dor!", ["impacto"]),
        B(36, 48, "dor_pos_golpe", ["protagonista"], "dia", "Segura a perna, com dor...", []),
        B(48, 60, "resgatar_vitima", ["coadjuvante"], "dia", "A maca entra em campo.", ["sirene"]),
    ], nichos=["jhonatan-diaadia"], descricao="Lesão: corrida, torção, queda, dor, maca."),
    E("vitoria_time", "Vitória do time", "esporte", 60.0, [
        B(0, 12, "driblar", ["protagonista"], "dia", "O time joga junto, tocando a bola.", ["drible"]),
        B(12, 24, "chutar_bola", ["protagonista"], "dia", "Chute de longe!", ["chute"]),
        B(24, 36, "comemorar_gol", ["protagonista"], "dia", "GOOOL!", ["grito_gol"]),
        B(36, 48, "abracar", ["protagonista", "coadjuvante"], "dia", "Abraço do time inteiro!", ["abraco"]),
        B(48, 60, "comemorar", ["protagonista", "coadjuvante"], "dia", "Vitória! Classificados!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Vitória: chute, gol, abraço do time, classificação."),
)

# ---------------------------------------------------------------------------
# 8.12 Clima e natureza
# ---------------------------------------------------------------------------
_reg(
    E("tempestade", "Tempestade", "clima", 60.0, [
        B(0, 12, "olhar_retrovisor", ["protagonista"], "dia", "O céu escurece...", []),
        B(12, 24, "segurar_guarda_chuva", ["protagonista"], "chuva", "Começa a chover.", ["chuva"]),
        B(24, 36, "correr", ["protagonista"], "tempestade", "Vento forte! Corre para casa!", ["passo_corrida"]),
        B(36, 48, "esconder", ["protagonista"], "tempestade", "Abrigo em casa, janela fechada.", []),
        B(48, 60, "olhar_retrovisor", ["protagonista"], "tempestade", "O raio ilumina tudo!", []),
    ], nichos=["jhonatan-diaadia"], descricao="Tempestade: céu escuro, chuva, vento, raio, abrigo.", clima="clima_tempestade"),
    E("tornado", "Tornado", "clima", 60.0, [
        B(0, 12, "olhar_retrovisor", ["protagonista"], "dia", "Uma nuvem estranha no céu...", []),
        B(12, 24, "assustar", ["protagonista"], "dia", "É um tornado!", ["susto"]),
        B(24, 36, "correr_disparado", ["protagonista"], "tornado", "Corre para o porão!", ["passo_corrida"]),
        B(36, 48, "esconder", ["protagonista"], "tornado", "No porão, segurando a porta.", []),
        B(48, 60, "olhar_retrovisor", ["protagonista"], "dia", "O tornado passa... a casa está de pé.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Tornado: nuvem, susto, fuga, porão, passagem.", clima="clima_tornado"),
    E("enchente", "Enchente", "clima", 75.0, [
        B(0, 12, "segurar_guarda_chuva", ["protagonista"], "chuva", "Chove sem parar há horas...", ["chuva"]),
        B(12, 24, "assustar", ["protagonista"], "chuva", "A água está subindo!", ["susto"]),
        B(24, 36, "carregar_caixa", ["protagonista"], "chuva", "Levanta as coisas para o alto.", []),
        B(36, 48, "andar", ["protagonista"], "chuva", "Água no joelho na rua...", ["passo"]),
        B(48, 60, "resgatar_vitima", ["coadjuvante"], "chuva", "O resgate chega de barco.", ["sirene"]),
        B(60, 75, "comemorar", ["protagonista"], "dia", "Salvos! A água baixa.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Enchente: chuva, água subindo, resgate, alívio.", clima="clima_chuva"),
    E("incendio_floresta", "Incêndio na floresta", "clima", 75.0, [
        B(0, 12, "olhar_retrovisor", ["protagonista"], "dia", "Fumaça no horizonte...", []),
        B(12, 24, "assustar", ["protagonista"], "dia", "O fogo está se espalhando!", ["susto"]),
        B(24, 36, "apagar_fogo", ["coadjuvante"], "dia", "Bombeiros combatem o fogo.", ["jato_agua"]),
        B(36, 48, "correr_disparado", ["protagonista"], "dia", "Os animais fogem!", ["passo_corrida"]),
        B(48, 60, "cavalo_galopar", ["vitima"], "dia", "O cavalo galopa para longe!", []),
        B(60, 75, "olhar_retrovisor", ["protagonista"], "noite", "O fogo apaga ao amanhecer.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Incêndio: fumaça, fogo, bombeiros, fuga dos animais."),
    E("onda_calor", "Onda de calor", "clima", 60.0, [
        B(0, 12, "tomar_sol", ["protagonista"], "dia", "Sol de 40 graus...", []),
        B(12, 24, "beber", ["protagonista"], "dia", "Água! Muita água!", ["gole"]),
        B(24, 36, "nadar_crawl", ["protagonista"], "dia", "Mergulho na piscina!", ["splash"]),
        B(36, 48, "segurar_guarda_chuva", ["protagonista"], "dia", "Sombra! Preciso de sombra!", []),
        B(48, 60, "dormir", ["protagonista"], "dia", "Cochilo na sombra...", []),
    ], nichos=["jhonatan-diaadia"], descricao="Calor: sol, água, piscina, sombra, cochilo.", clima="clima_calor"),
    E("nevasca", "Nevasca", "clima", 60.0, [
        B(0, 12, "olhar_retrovisor", ["protagonista"], "noite", "Começa a nevar...", []),
        B(12, 24, "andar_devagar", ["protagonista"], "noite", "Neve até o joelho!", ["passo"]),
        B(24, 36, "esquiar", ["protagonista"], "noite", "Esqui na neve!", []),
        B(36, 48, "esconder", ["protagonista"], "noite", "Abrigo na cabana.", []),
        B(48, 60, "tomar_cafe", ["protagonista"], "noite", "Chocolate quente na cabana.", ["gole"]),
    ], nichos=["jhonatan-diaadia"], descricao="Nevasca: neve, caminhada, esqui, cabana, chocolate."),
    E("eclipse", "Eclipse", "clima", 60.0, [
        B(0, 12, "olhar_retrovisor", ["protagonista"], "dia", "O dia escurece no meio da tarde...", []),
        B(12, 24, "assustar", ["protagonista"], "dia", "É um eclipse!", ["susto"]),
        B(24, 36, "apontar", ["protagonista"], "dia", "Olha o sol! Coberto!", []),
        B(36, 48, "fotografar", ["protagonista"], "dia", "Todo mundo fotografando!", ["click"]),
        B(48, 60, "comemorar", ["protagonista"], "dia", "O sol volta! Que espetáculo!", ["grito_alegria"]),
    ], nichos=["jhonatan-diaadia"], descricao="Eclipse: escurece, sol coberto, fotos, volta."),
    E("arco_iris", "Arco-íris", "clima", 45.0, [
        B(0, 10, "olhar_retrovisor", ["protagonista"], "chuva", "A chuva passa...", ["chuva"]),
        B(10, 20, "assustar", ["protagonista"], "dia", "Olha! Um arco-íris!", ["surpresa"]),
        B(20, 30, "apontar", ["protagonista"], "dia", "Aponta para o céu!", []),
        B(30, 45, "fotografar", ["protagonista"], "dia", "Foto do arco-íris!", ["click"]),
    ], nichos=["jhonatan-diaadia"], descricao="Arco-íris: chuva passa, céu abre, foto.", clima="clima_arco_iris"),
    E("terremoto", "Terremoto", "clima", 60.0, [
        B(0, 12, "ficar_parado", ["protagonista"], "generico", "Tudo tranquilo...", []),
        B(12, 24, "assustar", ["protagonista"], "generico", "O chão treme!", ["susto"]),
        B(24, 36, "congelar", ["protagonista"], "generico", "Todo mundo parado, sem saber o que fazer.", []),
        B(36, 48, "correr_disparado", ["protagonista"], "generico", "Corre para a rua!", ["passo_corrida"]),
        B(48, 60, "olhar_retrovisor", ["protagonista"], "generico", "O tremor passa... foi só um susto.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Terremoto: calma, tremor, pânico, rua, alívio."),
    E("tsunami", "Tsunami", "clima", 75.0, [
        B(0, 12, "tomar_sol", ["protagonista"], "dia", "Praia tranquila...", []),
        B(12, 24, "assustar", ["protagonista"], "dia", "O mar recua de repente!", ["susto"]),
        B(24, 36, "apontar", ["protagonista"], "dia", "Olha aquela onda!", []),
        B(36, 48, "correr_disparado", ["protagonista"], "dia", "Corre para o alto!", ["passo_corrida"]),
        B(48, 60, "esconder", ["protagonista"], "dia", "No alto do morro, seguro.", []),
        B(60, 75, "olhar_retrovisor", ["protagonista"], "dia", "A onda passa... a praia some.", []),
    ], nichos=["jhonatan-diaadia"], descricao="Tsunami: mar recua, onda, fuga, morro, passagem."),
)
