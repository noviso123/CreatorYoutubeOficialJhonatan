"""Fila de publicação em massa — YouTube e Instagram, sem publicar nada.

100% determinístico, em Python puro, nas regras do projeto: JSON
local em ``content/fila-influenciador.json``, sem rede, sem chave,
sem serviço externo, sem chamada a LLM.

STATUS (ordem fixa, sem pular etapa):
- ``pendente``   episódio pronto, aguardando aprovação do usuário
- ``aprovado``   o usuário aprovou este episódio para publicar
- ``publicado``  marcado como publicado (só depois de aprovado)

TRAVA DE PUBLICAÇÃO: esta fila NUNCA publica de verdade. Não há
chamada ao YouTube nem ao Instagram aqui. ``marcar_publicado()``
só registra o status — a publicação real é feita fora do framework,
episódio por episódio, com aprovação do usuário. Tentar publicar um
item ``pendente`` falha com erro explícito, nunca pula a aprovação.

Cada item guarda: episódio, título, formato, plataforma
("youtube" | "instagram" | "ambas"), ordem na fila e os carimbos de
aprovação/publicação.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from ..agentes.base import AgenteBase

ARQUIVO_FILA_PADRAO = "content/fila-influenciador.json"
PLATAFORMAS_VALIDAS = ("youtube", "instagram", "ambas")
STATUS_VALIDOS = ("pendente", "aprovado", "publicado")
# Transições permitidas — sem pular etapa, sem voltar de publicado.
TRANSICOES = {
    "pendente": ("aprovado",),
    "aprovado": ("publicado",),
    "publicado": (),
}


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def fila_vazia() -> dict:
    return {"versao": 1, "itens": []}


class FilaPublicacao:
    """A fila de episódios prontos para publicar em massa."""

    def __init__(self, caminho: str | Path = ARQUIVO_FILA_PADRAO):
        self.caminho = Path(caminho)
        self.dados = fila_vazia()
        if self.caminho.exists():
            carregado = json.loads(self.caminho.read_text(encoding="utf-8"))
            if isinstance(carregado, dict):
                self.dados = {**fila_vazia(), **carregado}

    def salvar(self) -> Path:
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self.caminho.write_text(
            json.dumps(self.dados, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return self.caminho

    def _proximo_id(self) -> str:
        return f"fila-{len(self.dados['itens']) + 1:03d}"

    def enfileirar(self, plano_episodio: dict,
                   plataforma: str = "ambas") -> dict:
        plataforma = str(plataforma or "ambas").strip().lower()
        if plataforma not in PLATAFORMAS_VALIDAS:
            raise ValueError(f"plataforma inválida: {plataforma!r} "
                             f"(use {PLATAFORMAS_VALIDAS})")
        item = {
            "id": self._proximo_id(),
            "episodio_id": plano_episodio.get("episodio_id"),
            "numero": plano_episodio.get("numero"),
            "titulo": plano_episodio.get("titulo"),
            "formato": plano_episodio.get("formato"),
            "plataforma": plataforma,
            "status": "pendente",
            "ordem": len(self.dados["itens"]) + 1,
            "criado_em": _agora(),
            "aprovado_em": None,
            "publicado_em": None,
        }
        self.dados["itens"].append(item)
        self.salvar()
        return item

    def _buscar(self, item_id: str) -> dict:
        for item in self.dados["itens"]:
            if item.get("id") == item_id:
                return item
        raise KeyError(f"item não encontrado na fila: {item_id!r}")

    def aprovar(self, item_id: str) -> dict:
        """Aprovação do usuário para este episódio (etapa obrigatória)."""
        item = self._buscar(item_id)
        if "aprovado" not in TRANSICOES[item["status"]]:
            raise ValueError(
                f"não dá para aprovar um item {item['status']!r} "
                f"(só 'pendente' vira 'aprovado')")
        item["status"] = "aprovado"
        item["aprovado_em"] = _agora()
        self.salvar()
        return item

    def marcar_publicado(self, item_id: str) -> dict:
        """Registra como publicado — NÃO publica de verdade.

        A publicação real (YouTube/Instagram) é feita fora do
        framework, com aprovação do usuário por episódio. Este método
        só marca o status, e só aceita item já aprovado.
        """
        item = self._buscar(item_id)
        if "publicado" not in TRANSICOES[item["status"]]:
            raise ValueError(
                f"não dá para marcar como publicado um item {item['status']!r} "
                f"— aprove o episódio antes (status 'aprovado')")
        item["status"] = "publicado"
        item["publicado_em"] = _agora()
        self.salvar()
        return item

    def listar(self, status: str | None = None,
               plataforma: str | None = None) -> list[dict]:
        itens = list(self.dados["itens"])
        if status:
            itens = [i for i in itens if i.get("status") == status]
        if plataforma:
            itens = [i for i in itens
                     if i.get("plataforma") in (plataforma, "ambas")]
        return sorted(itens, key=lambda i: i.get("ordem", 0))

    def resumo(self) -> dict:
        contagem = {s: 0 for s in STATUS_VALIDOS}
        for item in self.dados["itens"]:
            contagem[item.get("status", "pendente")] += 1
        return {
            "total": len(self.dados["itens"]),
            "por_status": contagem,
            "proximos": [i.get("id") for i in self.listar("pendente")],
        }


class AgenteFila(AgenteBase):
    """Agente da fila: enfileira, aprova e marca — nunca publica de verdade."""

    nome = "fila_influenciador"
    descricao = "Gerencia a fila de publicação (YouTube/Instagram) sem publicar."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        acao = str(entrada.get("acao") or "resumo").strip().lower()
        fila = FilaPublicacao(entrada.get("caminho") or ARQUIVO_FILA_PADRAO)
        try:
            if acao == "resumo":
                resultado = fila.resumo()
            elif acao == "listar":
                resultado = fila.listar(status=entrada.get("status"),
                                        plataforma=entrada.get("plataforma"))
            elif acao == "enfileirar":
                resultado = fila.enfileirar(
                    entrada.get("plano") or {},
                    plataforma=entrada.get("plataforma", "ambas"))
            elif acao == "aprovar":
                resultado = fila.aprovar(str(entrada.get("item_id", "")))
            elif acao == "marcar_publicado":
                resultado = fila.marcar_publicado(str(entrada.get("item_id", "")))
            else:
                raise ValueError(f"ação desconhecida: {acao!r}")
        except (ValueError, KeyError) as erro:
            self._log(f"ação={acao} ERRO: {erro}")
            return {
                "agente": self.nome, "status": "erro", "acao": acao,
                "recuperado": False, "erro": str(erro),
                "validacao": self._validacao([self._item("acao_valida", False, str(erro))]),
            }
        self._log(f"ação={acao} total={len(fila.dados['itens'])}")
        return {
            "agente": self.nome,
            "status": "ok",
            "acao": acao,
            "recuperado": False,
            "resultado": resultado,
            "validacao": self._validacao([self._item("acao_executada", True, acao)]),
        }
