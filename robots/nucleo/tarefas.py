"""Gerenciador de tarefas (Fase 1) — fila persistente em SQLite.

Missão Principal, seções 10 e 14: execução por tarefas e dependências,
com pausar, retomar, cancelar e reexecutar qualquer etapa. Se uma cena
apresenta erro, não é preciso gerar o episódio inteiro novamente: o
sistema preserva os resultados válidos e reconstrói somente o afetado.

Armazenamento: tabela ``tarefas`` do banco central. Só stdlib.
"""
from __future__ import annotations

import json

from .api import STATUS_TAREFA
from .banco import BancoCentral


class GerenciadorTarefas:
    def __init__(self, banco: BancoCentral):
        self.banco = banco

    # -- criação ------------------------------------------------------------
    def criar(self, plano_id: int, agente_id: str, nome: str, entrada: dict | None = None,
              dependencias: list[int] | None = None) -> int:
        cur = self.banco.executar(
            "INSERT INTO tarefas (plano_id, agente_id, nome, entrada, dependencias) "
            "VALUES (?, ?, ?, ?, ?)",
            (plano_id, agente_id, nome, json.dumps(entrada or {}, ensure_ascii=False),
             json.dumps(list(dependencias or []))),
        )
        return int(cur.lastrowid)

    # -- leitura --------------------------------------------------------------
    def obter(self, tarefa_id: int) -> dict | None:
        row = self.banco.consultar_um("SELECT * FROM tarefas WHERE id = ?", (tarefa_id,))
        return self._decodificar(row) if row else None

    def listar(self, plano_id: int | None = None, status: str | None = None) -> list[dict]:
        sql = "SELECT * FROM tarefas WHERE 1=1"
        params: list = []
        if plano_id is not None:
            sql += " AND plano_id = ?"
            params.append(plano_id)
        if status:
            sql += " AND status = ?"
            params.append(status)
        sql += " ORDER BY id"
        return [self._decodificar(r) for r in self.banco.consultar(sql, tuple(params))]

    @staticmethod
    def _decodificar(row: dict) -> dict:
        row = dict(row)
        for campo in ("entrada", "dependencias", "resultado"):
            valor = row.get(campo)
            if isinstance(valor, str) and valor:
                try:
                    row[campo] = json.loads(valor)
                except json.JSONDecodeError:
                    row[campo] = {} if campo != "dependencias" else []
            elif valor is None:
                row[campo] = {} if campo != "dependencias" else []
        return row

    # -- estado ----------------------------------------------------------------
    def _mudar_status(self, tarefa_id: int, status: str) -> None:
        if status not in STATUS_TAREFA:
            raise ValueError(f"status inválido: {status!r}")
        self.banco.executar(
            "UPDATE tarefas SET status = ?, atualizado_em = datetime('now') WHERE id = ?",
            (status, tarefa_id),
        )

    def prontas(self, plano_id: int) -> list[dict]:
        """Tarefas pendentes cujas dependências já estão concluídas."""
        tarefas = self.listar(plano_id=plano_id)
        concluidas = {t["id"] for t in tarefas if t["status"] == "concluida"}
        return [t for t in tarefas
                if t["status"] == "pendente"
                and all(dep in concluidas for dep in (t.get("dependencias") or []))]

    def iniciar(self, tarefa_id: int) -> None:
        self._mudar_status(tarefa_id, "em_execucao")
        self.banco.executar("UPDATE tarefas SET tentativas = tentativas + 1 WHERE id = ?", (tarefa_id,))

    def concluir(self, tarefa_id: int, resultado: dict) -> None:
        self.banco.executar(
            "UPDATE tarefas SET status = 'concluida', resultado = ?, atualizado_em = datetime('now') WHERE id = ?",
            (json.dumps(resultado, ensure_ascii=False), tarefa_id),
        )

    def falhar(self, tarefa_id: int, resultado: dict) -> None:
        self.banco.executar(
            "UPDATE tarefas SET status = 'falhou', resultado = ?, atualizado_em = datetime('now') WHERE id = ?",
            (json.dumps(resultado, ensure_ascii=False), tarefa_id),
        )

    def pausar(self, tarefa_id: int) -> None:
        tarefa = self.obter(tarefa_id)
        if tarefa and tarefa["status"] in ("pendente", "em_execucao"):
            self._mudar_status(tarefa_id, "pausada")

    def retomar(self, tarefa_id: int) -> None:
        tarefa = self.obter(tarefa_id)
        if tarefa and tarefa["status"] == "pausada":
            self._mudar_status(tarefa_id, "pendente")

    def cancelar(self, tarefa_id: int) -> None:
        tarefa = self.obter(tarefa_id)
        if tarefa and tarefa["status"] not in ("concluida", "cancelada"):
            self._mudar_status(tarefa_id, "cancelada")

    def reexecutar(self, tarefa_id: int) -> list[int]:
        """Reexecuta só a tarefa afetada e invalida seus dependentes.

        Preserva os resultados válidos: tarefas concluídas que não
        dependem (direta ou indiretamente) da afetada não são tocadas.
        Devolve os ids invalidados (a própria + dependentes).
        """
        tarefa = self.obter(tarefa_id)
        if tarefa is None:
            raise ValueError(f"tarefa inexistente: id={tarefa_id}")
        plano_id = tarefa["plano_id"]
        tarefas = self.listar(plano_id=plano_id)
        afetados = {tarefa_id}
        mudou = True
        while mudou:
            mudou = False
            for t in tarefas:
                if t["id"] not in afetados and any(d in afetados for d in (t.get("dependencias") or [])):
                    afetados.add(t["id"])
                    mudou = True
        for tid in sorted(afetados):
            t = self.obter(tid)
            if t and t["status"] in ("concluida", "falhou", "pausada", "cancelada"):
                self.banco.executar(
                    "UPDATE tarefas SET status = 'pendente', resultado = '', atualizado_em = datetime('now') WHERE id = ?",
                    (tid,),
                )
        return sorted(afetados)
