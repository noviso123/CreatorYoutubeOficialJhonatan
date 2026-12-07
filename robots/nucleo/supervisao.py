"""Supervisão independente (Fase 1).

Missão Principal, seção 3: mecanismo de supervisão independente que
audita as decisões do orquestrador e impede execuções inconsistentes.
A inteligência central não pode declarar uma tarefa concluída — o
supervisor exige evidências verificáveis (arquivo, hash, número) e
bloqueia o que não se sustenta.

O supervisor NÃO executa agentes e NÃO depende do orquestrador: recebe
plano/resultado e devolve um parecer (aprovado/bloqueado + motivos).
Só stdlib.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from .api import validar_plano, validar_saida_agente


class BloqueioSupervisao(Exception):
    """Execução inconsistente — bloqueada pelo supervisor."""


class Supervisor:
    def __init__(self, banco=None):
        self.banco = banco

    # -- evidências ------------------------------------------------------------
    def validar_evidencia(self, evidencia: dict) -> tuple[bool, str]:
        """Verifica UMA evidência. Devolve (ok, motivo)."""
        tipo = evidencia.get("tipo")
        if tipo == "arquivo":
            caminho = Path(str(evidencia.get("caminho") or ""))
            if not caminho.is_file():
                return False, f"arquivo de evidência inexistente: {caminho}"
            esperado = str(evidencia.get("sha256") or "")
            if esperado:
                real = hashlib.sha256(caminho.read_bytes()).hexdigest()
                if real != esperado:
                    return False, f"hash divergente em {caminho.name}: esperado {esperado[:12]}…, real {real[:12]}…"
            return True, f"arquivo presente: {caminho.name}"
        if tipo == "numero":
            valor = evidencia.get("valor")
            if valor is None:
                return False, "evidência numérica sem valor"
            try:
                float(valor)
            except (TypeError, ValueError):
                return False, f"evidência numérica inválida: {valor!r}"
            return True, f"número verificado: {valor} {evidencia.get('unidade', '')}"
        if tipo == "registro":
            if self.banco is None:
                return False, "sem banco para verificar registro"
            tabela = str(evidencia.get("tabela") or "")
            rid = evidencia.get("registro_id")
            if not tabela or rid is None:
                return False, "evidência de registro sem tabela/id"
            if not tabela.replace("_", "").isalnum():
                return False, f"nome de tabela inválido: {tabela!r}"
            row = self.banco.consultar_um(f"SELECT id FROM {tabela} WHERE id = ?", (rid,))
            if row is None:
                return False, f"registro inexistente: {tabela} id={rid}"
            return True, f"registro presente: {tabela} id={rid}"
        return False, f"tipo de evidência desconhecido: {tipo!r}"

    # -- plano --------------------------------------------------------------------
    def auditar_plano(self, plano: dict, agentes_conhecidos: set[str] | None = None) -> dict:
        """Audita um plano ANTES da execução. Bloqueia se for inconsistente."""
        ok, problemas = validar_plano(plano)
        if agentes_conhecidos is not None:
            for t in plano.get("tarefas") or []:
                if t.get("agente_id") not in agentes_conhecidos:
                    problemas.append(f"tarefa id={t.get('id')} usa agente desconhecido: {t.get('agente_id')!r}")
        parecer = {"aprovado": not problemas, "problemas": problemas}
        if not parecer["aprovado"]:
            raise BloqueioSupervisao("plano bloqueado: " + "; ".join(problemas))
        return parecer

    # -- resultado -------------------------------------------------------------------
    def validar_resultado(self, resultado: dict, tarefa: dict | None = None) -> dict:
        """Audita o resultado de UMA tarefa. Sem evidência verificável, não conclui."""
        ok_contrato, problemas = validar_saida_agente(resultado)
        evidencias = resultado.get("evidencias") or []
        detalhes: list[str] = []
        if resultado.get("status") == "ok":
            if not evidencias:
                problemas.append("status ok sem nenhuma evidência")
            for ev in evidencias:
                if not isinstance(ev, dict):
                    problemas.append(f"evidência mal formada: {ev!r}")
                    continue
                ok_ev, motivo = self.validar_evidencia(ev)
                detalhes.append(motivo)
                if not ok_ev:
                    problemas.append(f"evidência inválida: {motivo}")
            validacao = resultado.get("validacao") or {}
            if validacao and not validacao.get("ok", True):
                problemas.append("validação interna do agente falhou")
        parecer = {
            "aprovado": not problemas,
            "problemas": problemas,
            "evidencias_verificadas": detalhes,
            "tarefa": (tarefa or {}).get("nome", ""),
        }
        return parecer

    def exigir_conclusao(self, resultado: dict, tarefa: dict | None = None) -> dict:
        """Versão que bloqueia (levanta exceção) quando o resultado não se sustenta."""
        parecer = self.validar_resultado(resultado, tarefa)
        if not parecer["aprovado"]:
            raise BloqueioSupervisao(
                f"tarefa {(tarefa or {}).get('nome', '?')} bloqueada: " + "; ".join(parecer["problemas"])
            )
        return parecer
