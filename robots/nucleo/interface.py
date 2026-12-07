"""CLI de comando central do núcleo (Fase 1).

Missão Principal, seção 12: uma central de comando onde o usuário escreve
uma ideia em linguagem natural e o sistema transforma num projeto
executável. Sem botões sem função: cada comando faz algo real.

Uso (da raiz do repo):
  python3 -m robots.nucleo.interface criar "crie o episódio 3 da saga"
  python3 -m robots.nucleo.interface executar --plano 1
  python3 -m robots.nucleo.interface listar agentes
  python3 -m robots.nucleo.interface listar tarefas --plano 1
  python3 -m robots.nucleo.interface status
  python3 -m robots.nucleo.interface hardware
  python3 -m robots.nucleo.interface modelos
  python3 -m robots.nucleo.interface memoria "saga"
  python3 -m robots.nucleo.interface lembrar fato "Luna tem 19 anos" --projeto 1
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from robots.nucleo.hardware import detectar_hardware, relatorio_texto
from robots.nucleo.orquestrador import OrquestradorMestre


def _imprimir(obj) -> None:
    if isinstance(obj, str):
        print(obj)
    else:
        print(json.dumps(obj, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="robots.nucleo.interface",
                                     description="Central de comando do CreatorYoutube (núcleo, Fase 1).")
    sub = parser.add_subparsers(dest="comando", required=True)

    p_criar = sub.add_parser("criar", help="Transforma uma ideia em projeto executável (plano + tarefas).")
    p_criar.add_argument("ideia", help="Ideia em linguagem natural, ex.: 'crie o episódio 3 da saga'")
    p_criar.add_argument("--etapas", default="", help="Etapas separadas por vírgula (padrão: roteiro,visual,thumbnail)")

    p_exec = sub.add_parser("executar", help="Executa um plano criado.")
    p_exec.add_argument("--plano", type=int, required=True)

    p_listar = sub.add_parser("listar", help="Lista agentes, projetos, planos ou tarefas.")
    p_listar.add_argument("o_que", choices=["agentes", "projetos", "planos", "tarefas"])
    p_listar.add_argument("--plano", type=int, default=None)

    sub.add_parser("status", help="Diagnóstico da fundação (banco, agentes, modelos, hardware).")
    sub.add_parser("hardware", help="Relatório do hardware detectado nesta máquina.")
    sub.add_parser("modelos", help="Modelos locais registrados e compatibilidade com o hardware.")

    p_mem = sub.add_parser("memoria", help="Recupera o contexto da memória para uma consulta.")
    p_mem.add_argument("consulta", help="Texto da consulta")
    p_mem.add_argument("--projeto", type=int, default=None)

    p_lem = sub.add_parser("lembrar", help="Registra uma lembrança na memória persistente.")
    p_lem.add_argument("tipo", choices=["fato", "hipotese", "ideia", "temporaria", "aprovada"])
    p_lem.add_argument("conteudo", help="Conteúdo da lembrança")
    p_lem.add_argument("--projeto", type=int, default=None)

    args = parser.parse_args(argv)
    mestre = OrquestradorMestre()

    if args.comando == "criar":
        etapas = [e.strip() for e in args.etapas.split(",") if e.strip()] or None
        plano = mestre.criar_plano(args.ideia, etapas=etapas)
        print(f"Projeto {plano['projeto_id']} criado — plano {plano['id']}: {plano['titulo']}")
        print(f"Tarefas: {[(t['id'], t['agente_id'], t['status']) for t in plano['tarefas']]}")
        print(f"Contexto recuperado da memória: {plano['contexto_memoria'] or '(nenhum)'}")
        print(f"Execute com: python3 -m robots.nucleo.interface executar --plano {plano['id']}")
        return 0

    if args.comando == "executar":
        resultado = mestre.executar_plano(args.plano)
        print(f"Plano {args.plano}: {resultado['status']}")
        for t in resultado["tarefas"]:
            print(f"  tarefa {t['id']} [{t['agente_id']}] — {t['status']}")
        return 0 if resultado["status"] == "concluido" else 1

    if args.comando == "listar":
        if args.o_que == "agentes":
            _imprimir(mestre.registro.catalogo_capacidades())
        elif args.o_que == "projetos":
            _imprimir(mestre.banco.consultar("SELECT * FROM projetos ORDER BY id"))
        elif args.o_que == "planos":
            _imprimir(mestre.banco.consultar("SELECT * FROM planos ORDER BY id"))
        elif args.o_que == "tarefas":
            if args.plano is None:
                print("erro: listar tarefas exige --plano N", file=sys.stderr)
                return 2
            _imprimir(mestre.tarefas.listar(plano_id=args.plano))
        return 0

    if args.comando == "status":
        _imprimir(mestre.status_sistema())
        return 0

    if args.comando == "hardware":
        print(relatorio_texto(detectar_hardware()))
        return 0

    if args.comando == "modelos":
        hw = detectar_hardware()
        for m in mestre.modelos.compativeis(hw):
            disp = mestre.modelos.verificar_disponibilidade(m["id"])
            print(f"- {m['nome']} [{m['uso']}] — compatível: {'sim' if m['compativel'] else 'NÃO: ' + '; '.join(m['motivos_incompatibilidade'])}"
                  f" — disponível nesta máquina: {'sim' if disp['disponivel'] else 'não (' + disp['motivo'] + ')'}")
            print(f"  origem: {m['origem']}")
        return 0

    if args.comando == "memoria":
        lembrancas = mestre.memoria.recuperar_contexto(args.consulta, projeto_id=args.projeto)
        if not lembrancas:
            print("(nenhum contexto relevante na memória)")
        for lem in lembrancas:
            print(f"[{lem.tipo}] {lem.conteudo}")
        return 0

    if args.comando == "lembrar":
        mid = mestre.memoria.registrar(args.tipo, args.conteudo, projeto_id=args.projeto)
        print(f"Memória registrada: id={mid} ({args.tipo})")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
