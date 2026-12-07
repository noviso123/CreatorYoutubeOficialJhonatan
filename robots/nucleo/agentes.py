"""Registro e descoberta de agentes (Fase 1).

Missão Principal, seções 4, 14 e 21: cada agente novo se integra por um
contrato padronizado; o orquestrador reconhece novas competências pelo
catálogo de capacidades. Nenhum agente é reescrito aqui — o adaptador
REGISTRA os agentes EXISTENTES de ``robots/agentes/`` sem tocá-los.

Duas vias de descoberta:
1. Importação do registro oficial (``robots/agentes/agentes/__init__.py``,
   os 8 agentes executáveis) — classes reais, instanciáveis.
2. Varredura por AST de ``robots/agentes/*.py`` (imagem, voz, música,
   storytelling, ...) — sem importar os módulos (alguns puxam dependências
   pesadas); o contrato é registrado com ``classe=None`` e marcado como
   ``descoberto_por_ast`` até que alguém o importe de fato.

Só stdlib.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path

from .logs import LogNucleo

# Especialidade inferida do nome do módulo quando a classe não declara.
ESPECIALIDADE_POR_MODULO = {
    "roteiro": "roteiro",
    "visual": "visual",
    "audio": "audio",
    "estrategia": "estrategia",
    "radar": "radar",
    "midia": "midia",
    "thumbnail": "thumbnail",
    "publicacao": "publicacao",
    "imagem": "imagem",
    "voz": "voz",
    "musica": "musica",
    "storytelling": "storytelling",
    "personalidade": "personalidade",
    "edicao": "edicao",
    "mixer": "mixagem",
    "lipsync": "lip-sync",
    "props": "props",
}


@dataclass
class ContratoAgente:
    """Contrato padronizado de um agente (arquitetura §3)."""

    id: str
    nome: str
    especialidade: str
    descricao: str = ""
    entrada: dict = field(default_factory=lambda: {"tipo": "dict", "campos": ["tema", "tipo", "canal"]})
    saida: dict = field(default_factory=lambda: {"tipo": "dict", "campos": ["agente", "status", "validacao", "evidencias"]})
    banco: str = ""
    dependencias: list = field(default_factory=list)
    criterios_de_qualidade: list = field(default_factory=list)
    classe: object = None  # classe AgenteBase instanciável, quando importada
    origem: str = "registro"  # registro | ast | manual


class RegistroAgentes:
    """Catálogo de capacidades: registra, descobre e resolve agentes."""

    def __init__(self, log: LogNucleo | None = None):
        self._contratos: dict[str, ContratoAgente] = {}
        self.log = log or LogNucleo()

    # -- registro ------------------------------------------------------------
    def registrar(self, contrato: ContratoAgente) -> None:
        self._contratos[contrato.id] = contrato
        self.log.registrar("agente.registrado", modulo="nucleo.agentes",
                           mensagem=f"agente registrado: {contrato.id} ({contrato.especialidade})",
                           contexto={"agente_id": contrato.id, "origem": contrato.origem})

    def registrar_classe(self, classe, especialidade: str = "", banco: str = "") -> ContratoAgente:
        nome = str(getattr(classe, "nome", "") or classe.__name__).strip().lower()
        contrato = ContratoAgente(
            id=nome or classe.__name__.lower(),
            nome=nome or classe.__name__,
            especialidade=especialidade or ESPECIALIDADE_POR_MODULO.get(classe.__module__.rsplit(".", 1)[-1], "geral"),
            descricao=str(getattr(classe, "descricao", "") or ""),
            banco=banco,
            classe=classe,
            origem="registro",
        )
        self.registrar(contrato)
        return contrato

    # -- descoberta ------------------------------------------------------------
    def registrar_agentes_existentes(self) -> list[str]:
        """Adaptador: registra os 8 agentes de robots/agentes/ sem reescrevê-los."""
        try:
            from robots.agentes.agentes import REGISTRO_AGENTES
        except Exception as exc:
            self.log.erro("agente.descoberta_falhou", modulo="nucleo.agentes",
                          mensagem=f"não foi possível importar robots.agentes.agentes: {exc}")
            return []
        registrados = []
        for agente_id, classe in REGISTRO_AGENTES.items():
            contrato = self.registrar_classe(classe)
            registrados.append(contrato.id)
        # Varredura AST dos demais módulos de robots/agentes/ (sem importar).
        registrados.extend(self._descobrir_por_ast())
        return registrados

    def _descobrir_por_ast(self) -> list[str]:
        raiz = Path(__file__).resolve().parents[2] / "robots" / "agentes"
        novos: list[str] = []
        for arquivo in sorted(raiz.glob("*.py")):
            if arquivo.name.startswith("teste") or arquivo.name in {"__init__.py", "compat.py", "erros.py", "texto.py", "orquestrador.py"}:
                continue
            try:
                arvore = ast.parse(arquivo.read_text(encoding="utf-8"), filename=str(arquivo))
            except (OSError, SyntaxError):
                continue
            for no in ast.walk(arvore):
                if not isinstance(no, ast.ClassDef):
                    continue
                bases = [ast.unparse(b) for b in no.bases]
                if not any("AgenteBase" in b for b in bases):
                    continue
                nome_attr = ""
                for item in no.body:
                    if isinstance(item, ast.Assign) and any(
                        isinstance(t, ast.Name) and t.id == "nome" for t in item.targets
                    ):
                        try:
                            nome_attr = str(ast.literal_eval(item.value))
                        except (ValueError, TypeError):
                            nome_attr = ""
                agente_id = (nome_attr or no.name).strip().lower()
                if agente_id in self._contratos:
                    continue
                self.registrar(ContratoAgente(
                    id=agente_id,
                    nome=agente_id,
                    especialidade=ESPECIALIDADE_POR_MODULO.get(arquivo.stem, "geral"),
                    descricao=f"classe {no.name} em robots/agentes/{arquivo.name} (descoberta por AST, sem import)",
                    banco=f"robots/agentes/{arquivo.name}",
                    classe=None,
                    origem="ast",
                ))
                novos.append(agente_id)
        return novos

    # -- catálogo ---------------------------------------------------------------
    def listar(self) -> list[ContratoAgente]:
        return [self._contratos[k] for k in sorted(self._contratos)]

    def por_especialidade(self, especialidade: str) -> list[ContratoAgente]:
        return [c for c in self.listar() if c.especialidade == especialidade]

    def obter(self, agente_id: str) -> ContratoAgente | None:
        return self._contratos.get(agente_id)

    def catalogo_capacidades(self) -> dict:
        """Catálogo interno de capacidades (o que o orquestrador consulta ao planejar)."""
        return {
            c.id: {"nome": c.nome, "especialidade": c.especialidade, "descricao": c.descricao,
                   "executavel": c.classe is not None, "origem": c.origem,
                   "dependencias": c.dependencias, "banco": c.banco}
            for c in self.listar()
        }

    def instanciar(self, agente_id: str):
        """Devolve uma instância do agente, ou erro claro quando não é instanciável."""
        contrato = self.obter(agente_id)
        if contrato is None:
            raise ValueError(f"agente desconhecido: {agente_id}")
        if contrato.classe is None:
            raise ValueError(
                f"agente {agente_id} descoberto por AST e não instanciável nesta sessão "
                f"(origem {contrato.banco}); importar o módulo antes de executar"
            )
        return contrato.classe()
