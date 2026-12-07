"""Memória persistente, contextual e episódica (Fase 1).

Missão Principal, seções 2, 5 e 7: nada depende da memória temporária
de conversas — tudo o que importa é persistido. Distinção obrigatória:
fatos estabelecidos × hipóteses × ideias × informações temporárias ×
aprovadas. Recuperação contextual antes da execução: o orquestrador
consulta a memória relevante antes de mandar um agente trabalhar.

Armazenamento: tabela ``memorias`` do banco central. Só stdlib.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .api import TIPOS_MEMORIA
from .banco import BancoCentral

# Prioridade de recuperação: fatos e aprovados pesam mais que hipóteses.
PESO_TIPO = {"fato": 3.0, "aprovada": 3.0, "ideia": 1.5, "hipotese": 1.0, "temporaria": 0.5}


@dataclass
class Lembranca:
    id: int
    tipo: str
    escopo: str
    conteudo: str
    origem: str = ""
    projeto_id: int | None = None
    personagem: str = ""


def _palavras(texto: str) -> set[str]:
    return {p for p in re.findall(r"[a-zà-ú0-9]{3,}", texto.lower()) if p not in {"que", "com", "para", "dos", "das", "uma", "uns", "por", "seu", "sua"}}


class Memoria:
    """Memória persistente do núcleo, sobre o banco central."""

    def __init__(self, banco: BancoCentral):
        self.banco = banco

    def registrar(self, tipo: str, conteudo: str, escopo: str = "global",
                  projeto_id: int | None = None, personagem: str = "", origem: str = "") -> int:
        if tipo not in TIPOS_MEMORIA:
            raise ValueError(f"tipo de memória inválido: {tipo!r} (usar {TIPOS_MEMORIA})")
        conteudo = str(conteudo or "").strip()
        if not conteudo:
            raise ValueError("conteúdo da memória não pode ser vazio")
        cur = self.banco.executar(
            "INSERT INTO memorias (tipo, escopo, projeto_id, personagem, conteudo, origem) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (tipo, escopo, projeto_id, personagem, conteudo, origem),
        )
        return int(cur.lastrowid)

    def aprovar(self, memoria_id: int) -> None:
        """Uma hipótese/ideia vira fato aprovado — com registro, não por edição silenciosa."""
        row = self.banco.consultar_um("SELECT * FROM memorias WHERE id = ?", (memoria_id,))
        if row is None:
            raise ValueError(f"memória inexistente: id={memoria_id}")
        self.banco.executar("UPDATE memorias SET tipo = 'aprovada' WHERE id = ?", (memoria_id,))
        self.banco.registrar_decisao(
            modulo="memoria", assunto=f"aprovar memoria {memoria_id}",
            decisao=f"'{row['conteudo'][:80]}' aprovado (era {row['tipo']})",
            motivo="aprovação explícita", projeto_id=row.get("projeto_id"),
        )

    def listar(self, tipo: str | None = None, escopo: str | None = None,
               projeto_id: int | None = None, personagem: str | None = None) -> list[Lembranca]:
        sql = "SELECT * FROM memorias WHERE 1=1"
        params: list = []
        if tipo:
            sql += " AND tipo = ?"
            params.append(tipo)
        if escopo:
            sql += " AND escopo = ?"
            params.append(escopo)
        if projeto_id is not None:
            sql += " AND projeto_id = ?"
            params.append(projeto_id)
        if personagem:
            sql += " AND personagem = ?"
            params.append(personagem)
        sql += " ORDER BY id"
        return [Lembranca(**{k: r[k] for k in ("id", "tipo", "escopo", "conteudo", "origem", "projeto_id", "personagem")})
                for r in self.banco.consultar(sql, tuple(params))]

    def recuperar_contexto(self, consulta: str, projeto_id: int | None = None, limite: int = 5) -> list[Lembranca]:
        """Recuperação contextual: as lembranças mais relevantes para a consulta.

        Relevância = sobreposição de palavras × peso do tipo. Fatos e
        aprovados ganham; temporárias quase não entram. Sem sobreposição,
        devolve os fatos/aprovados mais recentes do projeto.
        """
        termos = _palavras(consulta or "")
        candidatas = self.listar(projeto_id=projeto_id)
        pontuadas: list[tuple[float, Lembranca]] = []
        for lem in candidatas:
            sobreposicao = len(termos & _palavras(lem.conteudo))
            peso = PESO_TIPO.get(lem.tipo, 1.0)
            pontuadas.append((sobreposicao * peso, lem))
        pontuadas.sort(key=lambda p: (-p[0], -p[1].id))
        relevantes = [lem for pontos, lem in pontuadas if pontos > 0][:limite]
        if relevantes:
            return relevantes
        # Sem sobreposição: fatos/aprovados recentes do projeto (contexto mínimo).
        recentes = [lem for _, lem in pontuadas if lem.tipo in ("fato", "aprovada")][:limite]
        return recentes

    # -- memória episódica (personagens com vida contínua) -----------------
    def registrar_evento_episodico(self, personagem: str, episodio: str, descricao: str,
                                   projeto_id: int | None = None) -> int:
        """Um acontecimento vivido por um personagem vira fato episódico."""
        return self.registrar(
            tipo="fato", escopo="episodica", projeto_id=projeto_id,
            personagem=personagem,
            conteudo=f"[{episodio}] {descricao}",
            origem="episodio",
        )

    def historia_personagem(self, personagem: str) -> list[Lembranca]:
        """Linha temporal de um personagem, em ordem de acontecimento."""
        return self.listar(escopo="episodica", personagem=personagem)
