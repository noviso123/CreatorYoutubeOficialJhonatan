"""Contratos internos padronizados entre os módulos do núcleo (Fase 1).

Missão Principal, seção 2 e 14: nenhum agente depende da implementação
interna de outro — a comunicação ocorre por contratos, mensagens, eventos
e interfaces padronizadas. Este módulo é o dicionário desses contratos:
as estruturas de dados que circulam entre agentes, orquestrador,
supervisor, tarefas, banco e memória, e as funções que validam cada uma.

Só stdlib. Nada aqui executa nada: só define e valida.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

# ---------------------------------------------------------------------------
# Eventos padronizados (o orquestrador emite; agentes e supervisores reagem)
# ---------------------------------------------------------------------------
EVENTO_TAREFA_INICIADA = "tarefa.iniciada"
EVENTO_TAREFA_CONCLUIDA = "tarefa.concluida"
EVENTO_TAREFA_FALHOU = "tarefa.falhou"
EVENTO_CORRECAO_SOLICITADA = "correcao.solicitada"
EVENTO_PLANO_CRIADO = "plano.criado"
EVENTO_PLANO_CONCLUIDO = "plano.concluido"
EVENTO_DECISAO_REGISTRADA = "decisao.registrada"

TIPOS_MEMORIA = ("fato", "hipotese", "ideia", "temporaria", "aprovada")
STATUS_TAREFA = ("pendente", "em_execucao", "concluida", "falhou", "pausada", "cancelada")
STATUS_PLANO = ("criado", "em_execucao", "concluido", "falhou", "pausado", "cancelado")


# ---------------------------------------------------------------------------
# Estruturas
# ---------------------------------------------------------------------------
@dataclass
class Evidencia:
    """Prova verificável de uma execução (arquitetura §3: evidência obrigatória).

    tipo: "arquivo" (caminho + sha256), "numero" (valor + unidade) ou
    "registro" (tabela + id no banco central).
    """

    tipo: str  # arquivo | numero | registro
    descricao: str
    caminho: str = ""
    sha256: str = ""
    valor: float | None = None
    unidade: str = ""
    tabela: str = ""
    registro_id: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def de_arquivo(caminho: str | Path, descricao: str = "") -> "Evidencia":
        p = Path(caminho)
        digest = ""
        if p.is_file():
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
        return Evidencia(
            tipo="arquivo",
            descricao=descricao or f"arquivo gerado: {p.name}",
            caminho=str(p),
            sha256=digest,
        )


@dataclass
class SaidaAgente:
    """Saída padronizada de todo agente: executar(entrada) -> dict com isto."""

    agente: str
    status: str  # ok | erro
    validacao: dict = field(default_factory=dict)
    evidencias: list = field(default_factory=list)
    recuperado: bool = False
    dados: dict = field(default_factory=dict)
    erro: str = ""


@dataclass
class TarefaContrato:
    id: int = 0
    plano_id: int = 0
    agente_id: str = ""
    nome: str = ""
    entrada: dict = field(default_factory=dict)
    dependencias: list = field(default_factory=list)  # ids de tarefas
    status: str = "pendente"
    tentativas: int = 0
    resultado: dict = field(default_factory=dict)


@dataclass
class PlanoContrato:
    id: int = 0
    projeto_id: int = 0
    titulo: str = ""
    pedido_original: str = ""
    tarefas: list = field(default_factory=list)  # TarefaContrato
    status: str = "criado"


# ---------------------------------------------------------------------------
# Validação de contratos
# ---------------------------------------------------------------------------
def validar_saida_agente(saida: dict) -> tuple[bool, list[str]]:
    """Valida a saída de um agente contra o contrato. Devolve (ok, problemas)."""
    problemas: list[str] = []
    if not isinstance(saida, dict):
        return False, ["saida nao e um dict"]
    if not str(saida.get("agente") or "").strip():
        problemas.append("sem campo 'agente'")
    if saida.get("status") not in ("ok", "erro"):
        problemas.append(f"status invalido: {saida.get('status')!r}")
    if "validacao" not in saida:
        problemas.append("sem bloco 'validacao'")
    if saida.get("status") == "ok" and not saida.get("evidencias"):
        problemas.append("status ok sem evidencias (evidencia obrigatoria)")
    return (not problemas), problemas


def validar_plano(plano: dict) -> tuple[bool, list[str]]:
    """Valida um plano: tarefas com agente, dependências existentes, sem ciclo."""
    problemas: list[str] = []
    tarefas = plano.get("tarefas") or []
    if not tarefas:
        problemas.append("plano sem tarefas")
    ids = set()
    for t in tarefas:
        tid = t.get("id")
        if tid in ids:
            problemas.append(f"tarefa duplicada: id={tid}")
        ids.add(tid)
        if not str(t.get("agente_id") or "").strip():
            problemas.append(f"tarefa id={tid} sem agente_id")
        if not str(t.get("nome") or "").strip():
            problemas.append(f"tarefa id={tid} sem nome")
    for t in tarefas:
        for dep in t.get("dependencias") or []:
            if dep not in ids:
                problemas.append(f"tarefa id={t.get('id')} depende de id inexistente {dep}")
            if dep == t.get("id"):
                problemas.append(f"tarefa id={t.get('id')} depende de si mesma")
    # Ciclo: ordenação topológica simples.
    visitados: set = set()
    em_pilha: set = set()
    por_id = {t.get("id"): t for t in tarefas}

    def _visitar(tid: int) -> bool:
        if tid in em_pilha:
            return False
        if tid in visitados:
            return True
        em_pilha.add(tid)
        for dep in (por_id.get(tid) or {}).get("dependencias") or []:
            if not _visitar(dep):
                return False
        em_pilha.discard(tid)
        visitados.add(tid)
        return True

    for tid in ids:
        if not _visitar(tid):
            problemas.append(f"ciclo de dependencias envolvendo a tarefa id={tid}")
            break
    return (not problemas), problemas


def para_json(obj) -> str:
    """Serializa um contrato/dataclass para JSON determinístico."""
    if hasattr(obj, "to_dict"):
        obj = obj.to_dict()
    elif hasattr(obj, "__dataclass_fields__"):
        obj = asdict(obj)
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2)
