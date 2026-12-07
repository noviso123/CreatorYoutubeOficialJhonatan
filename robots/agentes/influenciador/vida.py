"""Base de dados de vida do influenciador — a memória dele.

100% determinístico, em Python puro, nas regras do projeto: JSON
local em ``content/influenciador-vida.json``, sem rede, sem chave,
sem serviço externo, sem chamada a LLM.

O QUE GUARDA (continuidade: ele lembra onde esteve e quem conheceu):
- ``experiencias``   o que ele viveu (um dia na praia, um jantar...)
- ``viagens``        viagens, com destino, datas e lugares visitados
- ``pessoas``        quem ele conheceu (nome, relação, encontros)
- ``restaurantes``   onde ele comeu (nome, cidade, avaliação, visitas)
- ``lugares``        lugares que ele frequenta (praia, parque, rua...)
- ``episodios``      episódios já gerados (número, título, formato)

FLUXO: antes de gerar o próximo episódio, o gerador lê
``resumo_continuidade()`` — os últimos acontecimentos, as pessoas
recentes e os lugares já visitados — e o roteiro referencia essa
memória ("como naquela praia de..."). Depois do episódio, o que ele
viveu é registrado com ``registrar_experiencia()`` (e as pessoas e
lugares novos entram nas tabelas deles). Nada é apagado: a base só
cresce, episódio a episódio.

IDs determinísticos: ``slug`` do nome + contador, sem aleatoriedade.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path

from ..agentes.base import AgenteBase

ARQUIVO_VIDA_PADRAO = "content/influenciador-vida.json"
VERSAO_ESQUEMA = 1


def _slug(texto: str) -> str:
    texto = re.sub(r"[^a-z0-9]+", "-", str(texto or "").strip().lower())
    return texto.strip("-") or "sem-nome"


def _novo_id(prefixo: str, nome: str, existentes: list[dict]) -> str:
    base = f"{prefixo}-{_slug(nome)}"
    if not any(item.get("id") == base for item in existentes):
        return base
    n = 2
    while any(item.get("id") == f"{base}-{n}" for item in existentes):
        n += 1
    return f"{base}-{n}"


def base_vazia() -> dict:
    """Estrutura vazia da base de vida — o ponto de partida do framework."""
    return {
        "versao": VERSAO_ESQUEMA,
        "influenciador": "Influenciador Exemplo",
        "experiencias": [],
        "viagens": [],
        "pessoas": [],
        "restaurantes": [],
        "lugares": [],
        "episodios": [],
    }


class BaseVida:
    """A base de vida do influenciador, persistida em JSON local."""

    def __init__(self, caminho: str | Path = ARQUIVO_VIDA_PADRAO):
        self.caminho = Path(caminho)
        self.dados = base_vazia()
        if self.caminho.exists():
            carregado = json.loads(self.caminho.read_text(encoding="utf-8"))
            if isinstance(carregado, dict):
                self.dados = {**base_vazia(), **carregado}

    # -- persistência ---------------------------------------------------
    def salvar(self) -> Path:
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self.caminho.write_text(
            json.dumps(self.dados, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return self.caminho

    # -- registros ------------------------------------------------------
    def registrar_pessoa(self, nome: str, relacao: str = "conhecido",
                         notas: str = "") -> dict:
        pessoas = self.dados["pessoas"]
        for pessoa in pessoas:
            if _slug(pessoa.get("nome", "")) == _slug(nome):
                pessoa["encontros"] = int(pessoa.get("encontros", 1)) + 1
                if notas:
                    pessoa["notas"] = (pessoa.get("notas", "") + " | " + notas).strip(" |")
                self.salvar()
                return pessoa
        pessoa = {
            "id": _novo_id("pessoa", nome, pessoas),
            "nome": nome,
            "relacao": relacao,
            "primeira_vez": date.today().isoformat(),
            "encontros": 1,
            "notas": notas,
        }
        pessoas.append(pessoa)
        self.salvar()
        return pessoa

    def registrar_lugar(self, nome: str, tipo: str = "lugar",
                        cidade: str = "", notas: str = "") -> dict:
        lugares = self.dados["lugares"]
        for lugar in lugares:
            if _slug(lugar.get("nome", "")) == _slug(nome):
                lugar["visitas"] = int(lugar.get("visitas", 1)) + 1
                self.salvar()
                return lugar
        lugar = {
            "id": _novo_id("lugar", nome, lugares),
            "nome": nome,
            "tipo": tipo,
            "cidade": cidade,
            "visitas": 1,
            "notas": notas,
        }
        lugares.append(lugar)
        self.salvar()
        return lugar

    def registrar_restaurante(self, nome: str, cidade: str = "",
                              avaliacao: int | None = None,
                              notas: str = "") -> dict:
        restaurantes = self.dados["restaurantes"]
        for rest in restaurantes:
            if _slug(rest.get("nome", "")) == _slug(nome):
                rest["visitas"] = int(rest.get("visitas", 1)) + 1
                if avaliacao is not None:
                    rest["avaliacao"] = avaliacao
                self.salvar()
                return rest
        restaurante = {
            "id": _novo_id("restaurante", nome, restaurantes),
            "nome": nome,
            "cidade": cidade,
            "visitas": 1,
            "avaliacao": avaliacao,
            "notas": notas,
        }
        restaurantes.append(restaurante)
        self.salvar()
        return restaurante

    def registrar_viagem(self, destino: str, data_inicio: str = "",
                         data_fim: str = "", notas: str = "") -> dict:
        viagens = self.dados["viagens"]
        viagem = {
            "id": _novo_id("viagem", destino, viagens),
            "destino": destino,
            "data_inicio": data_inicio or date.today().isoformat(),
            "data_fim": data_fim,
            "lugares_visitados": [],
            "notas": notas,
        }
        viagens.append(viagem)
        self.salvar()
        return viagem

    def registrar_experiencia(self, titulo: str, descricao: str = "",
                              tipo: str = "dia a dia", lugar: str = "",
                              pessoas: list[str] | None = None,
                              tags: list[str] | None = None,
                              episodio_id: str | None = None) -> dict:
        experiencias = self.dados["experiencias"]
        experiencia = {
            "id": _novo_id("experiencia", titulo, experiencias),
            "data": date.today().isoformat(),
            "tipo": tipo,
            "titulo": titulo,
            "descricao": descricao,
            "lugar": lugar,
            "pessoas": list(pessoas or []),
            "tags": list(tags or []),
            "episodio_id": episodio_id,
        }
        experiencias.append(experiencia)
        if lugar:
            self.registrar_lugar(lugar)
        for nome in pessoas or []:
            self.registrar_pessoa(nome)
        self.salvar()
        return experiencia

    def registrar_episodio(self, numero: int, titulo: str, formato: str,
                           resumo: str = "") -> dict:
        episodio = {
            "id": f"ep-{numero:03d}",
            "numero": numero,
            "titulo": titulo,
            "formato": formato,
            "resumo": resumo,
            "data": date.today().isoformat(),
        }
        self.dados["episodios"].append(episodio)
        self.salvar()
        return episodio

    # -- leitura / continuidade -----------------------------------------
    def proximo_numero_episodio(self) -> int:
        numeros = [int(ep.get("numero", 0)) for ep in self.dados["episodios"]]
        return (max(numeros) if numeros else 0) + 1

    def lembrar_pessoa(self, nome: str) -> dict | None:
        for pessoa in self.dados["pessoas"]:
            if _slug(pessoa.get("nome", "")) == _slug(nome):
                return pessoa
        return None

    def lembrar_lugar(self, nome: str) -> dict | None:
        for lugar in self.dados["lugares"]:
            if _slug(lugar.get("nome", "")) == _slug(nome):
                return lugar
        for rest in self.dados["restaurantes"]:
            if _slug(rest.get("nome", "")) == _slug(nome):
                return rest
        return None

    def resumo_continuidade(self, ultimas: int = 5) -> dict:
        """O que o gerador de episódio lê antes de criar o próximo.

        Devolve a memória recente: últimas experiências, pessoas que ele
        já conhece, lugares já visitados e o último episódio — para o
        próximo episódio referenciar o passado em vez de recomeçar do zero.
        """
        experiencias = self.dados["experiencias"][-ultimas:]
        return {
            "total_experiencias": len(self.dados["experiencias"]),
            "total_pessoas": len(self.dados["pessoas"]),
            "total_lugares": len(self.dados["lugares"]) + len(self.dados["restaurantes"]),
            "total_viagens": len(self.dados["viagens"]),
            "total_episodios": len(self.dados["episodios"]),
            "ultimas_experiencias": [
                {"titulo": e.get("titulo"), "lugar": e.get("lugar"),
                 "pessoas": e.get("pessoas"), "data": e.get("data")}
                for e in experiencias
            ],
            "pessoas_conhecidas": [p.get("nome") for p in self.dados["pessoas"]],
            "lugares_visitados": [l.get("nome") for l in self.dados["lugares"]]
            + [r.get("nome") for r in self.dados["restaurantes"]],
            "ultimo_episodio": self.dados["episodios"][-1] if self.dados["episodios"] else None,
            "memoria_texto": self._memoria_texto(experiencias),
        }

    def _memoria_texto(self, experiencias: list[dict]) -> str:
        if not experiencias:
            return ("Primeiro episódio: o influenciador ainda não viveu nada "
                    "registrado — a base de vida começa agora.")
        partes = []
        for exp in experiencias:
            lugar = f" em {exp.get('lugar')}" if exp.get("lugar") else ""
            pessoas = ""
            if exp.get("pessoas"):
                pessoas = " com " + ", ".join(exp["pessoas"])
            partes.append(f"{exp.get('titulo')}{lugar}{pessoas}")
        return "Ele já viveu: " + "; ".join(partes) + "."


class AgenteVida(AgenteBase):
    """Agente da base de vida: registra e resume a memória do influenciador."""

    nome = "vida_influenciador"
    descricao = "Registra experiências/pessoas/lugares e resume a continuidade."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        acao = str(entrada.get("acao") or "resumo").strip().lower()
        base = BaseVida(entrada.get("caminho") or ARQUIVO_VIDA_PADRAO)
        resultado: dict | None = None
        if acao == "resumo":
            resultado = base.resumo_continuidade(int(entrada.get("ultimas", 5)))
        elif acao == "registrar_experiencia":
            resultado = base.registrar_experiencia(
                entrada.get("titulo", "Experiência sem título"),
                descricao=entrada.get("descricao", ""),
                tipo=entrada.get("tipo", "dia a dia"),
                lugar=entrada.get("lugar", ""),
                pessoas=entrada.get("pessoas"),
                tags=entrada.get("tags"),
                episodio_id=entrada.get("episodio_id"),
            )
        elif acao == "registrar_pessoa":
            resultado = base.registrar_pessoa(
                entrada.get("nome", "Desconhecido"),
                relacao=entrada.get("relacao", "conhecido"),
                notas=entrada.get("notas", ""))
        elif acao == "registrar_lugar":
            resultado = base.registrar_lugar(
                entrada.get("nome", "Lugar sem nome"),
                tipo=entrada.get("tipo", "lugar"),
                cidade=entrada.get("cidade", ""),
                notas=entrada.get("notas", ""))
        elif acao == "registrar_restaurante":
            resultado = base.registrar_restaurante(
                entrada.get("nome", "Restaurante sem nome"),
                cidade=entrada.get("cidade", ""),
                avaliacao=entrada.get("avaliacao"),
                notas=entrada.get("notas", ""))
        elif acao == "registrar_viagem":
            resultado = base.registrar_viagem(
                entrada.get("destino", "Destino sem nome"),
                data_inicio=entrada.get("data_inicio", ""),
                data_fim=entrada.get("data_fim", ""),
                notas=entrada.get("notas", ""))
        else:
            return {
                "agente": self.nome, "status": "erro", "acao": acao,
                "recuperado": False,
                "erro": f"ação desconhecida: {acao!r}",
                "validacao": self._validacao([self._item("acao_valida", False, acao)]),
            }
        self._log(f"ação={acao} arquivo={base.caminho}")
        return {
            "agente": self.nome,
            "status": "ok",
            "acao": acao,
            "recuperado": False,
            "resultado": resultado,
            "validacao": self._validacao([self._item("acao_executada", True, acao)]),
        }
