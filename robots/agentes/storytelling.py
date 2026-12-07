"""Agente de Storytelling — etapa do elenco de especialistas.

100% determinístico, em Python puro, nas regras do projeto: banco
``robots/agentes/bancos/storytelling.py`` + estado vivo no banco
central (``robots/agentes/bancos/central.py``). Nenhuma chamada de
rede, nenhuma chave, nenhum serviço externo, nenhuma chamada a LLM.

O QUE ELE FAZ: recebe a ideia da saga (saga + parte) e mantém a
continuidade de toda a história — arcos, episódios (PARTE 1, 2, 3...),
o que cada personagem sabe/viveu em cada parte, ganchos de
continuação. Trabalha JUNTO com o roteiro: o roteiro escreve o
episódio; o storytelling guarda a saga.

ENTRADA:
    {
      "saga_id": "saga-gerente-faxineira",   # opcional (padrão: principal)
      "parte": 3,                            # opcional (padrão: próxima do central)
      "fatos_do_episodio": [...],            # opcional: fatos novos do episódio
      "personagens_presentes": ["luna", ...],# opcional
      "banco": {...},                        # opcional: banco central já carregado
      "caminho_banco": "/tmp/...json",       # opcional: onde ler o central
    }

SAÍDA:
    {
      "agente": "storytelling", "status": "ok" | "erro",
      "saga_id": ..., "parte": 3, "arco": {...},
      "tema": "...", "gancho_anterior": "...",
      "gancho_proximo": "...", "sabe": {"luna": [...]},
      "personagens_presentes": [...],
      "problemas_continuidade": [...],
      "validacao": {"ok": bool, "itens": [...]}, "recuperado": False,
    }

LIGAÇÃO COM OS OUTROS AGENTES:
- Anterior (mestre/roteiro): recebe a saga e a parte pedida.
- Próximo (roteiro): entrega tema, arco, gancho anterior (o episódio
  novo tem que responder ao gancho deixado) e o que cada personagem
  sabe — o roteiro escreve DENTRO disso.
- Banco central: lê o estado vivo (episódio atual, gancho pendente);
  NÃO grava aqui — quem registra o episódio novo é a mestre, depois
  da aprovação.
"""
from __future__ import annotations

try:
    from .agentes.base import AgenteBase
except Exception:  # pragma: no cover - outro layout de import
    try:
        from robots.agentes.agentes.base import AgenteBase  # type: ignore
    except Exception:
        from agentes.agentes.base import AgenteBase  # type: ignore

try:
    from ..bancos.central import carregar_banco, proximo_episodio
    from ..bancos.storytelling import (
        SAGA_PRINCIPAL_CANAL,
        SAGA_PRINCIPAL_ID,
        SAGA_PRINCIPAL_TITULO,
        arco_da_parte,
        gancho_continuacao,
        o_que_sabe,
        tema_da_parte,
        validar_continuidade,
    )
except Exception:  # pragma: no cover - outro layout de import
    from robots.agentes.bancos.central import carregar_banco, proximo_episodio  # type: ignore
    from robots.agentes.bancos.storytelling import (  # type: ignore
        SAGA_PRINCIPAL_CANAL,
        SAGA_PRINCIPAL_ID,
        SAGA_PRINCIPAL_TITULO,
        arco_da_parte,
        gancho_continuacao,
        o_que_sabe,
        tema_da_parte,
        validar_continuidade,
    )

PERSONAGENS_SAGA = (
    "luna", "rafael", "dona-celia", "carlos", "sofia",
    "seu-antonio", "camila",
)


def estado_saga(saga_id: str, parte: int, banco: dict | None = None,
                fatos_do_episodio: list | None = None,
                personagens_presentes: list | None = None) -> dict:
    """Estado de continuidade da saga na parte pedida.

    ``banco``: banco central já carregado (ou None — carrega do disco).
    A parte padrão (sem ``parte``) é a próxima do banco central.
    """
    saga_id = str(saga_id or SAGA_PRINCIPAL_ID).strip()
    banco = banco if isinstance(banco, dict) else carregar_banco()
    if parte is None:
        parte = proximo_episodio(banco, saga_id)
    parte = int(parte)
    saga_banco = (banco.get("sagas") or {}).get(saga_id) or {}
    episodios = saga_banco.get("episodios") or []
    anterior = next(
        (e for e in episodios if isinstance(e, dict) and e.get("parte") == parte - 1),
        None,
    )
    gancho_anterior = ""
    if anterior:
        gancho_anterior = str(anterior.get("gancho_proximo") or "")
    elif parte > 1:
        gancho_anterior = gancho_continuacao(parte - 1)
    presentes = list(personagens_presentes or PERSONAGENS_SAGA)
    problemas = validar_continuidade(
        parte, list(fatos_do_episodio or []), presentes
    )
    # Parte além do registro do central: avisar que a memória viva
    # (banco central) não cobre a parte — a mestre precisa registrar
    # o episódio anterior antes.
    if parte > 3 and not episodios:
        problemas.append(
            f"parte {parte} sem episódio anterior no banco central — "
            "registre as partes anteriores antes de continuar a saga"
        )
    return {
        "status": "ok" if not problemas else "erro",
        "saga_id": saga_id,
        "titulo_saga": SAGA_PRINCIPAL_TITULO,
        "canal": SAGA_PRINCIPAL_CANAL,
        "parte": parte,
        "arco": arco_da_parte(parte),
        "tema": tema_da_parte(parte),
        "gancho_anterior": gancho_anterior,
        "gancho_proximo": gancho_continuacao(parte),
        "sabe": {p: o_que_sabe(p, parte) for p in presentes},
        "personagens_presentes": presentes,
        "episodio_anterior_registrado": bool(anterior),
        "problemas_continuidade": problemas,
    }


class AgenteStorytelling(AgenteBase):
    nome = "storytelling"
    descricao = "Storytelling: guarda a saga — arcos, partes, o que cada um sabe, ganchos."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        saga_id = str(entrada.get("saga_id") or SAGA_PRINCIPAL_ID).strip()
        parte = entrada.get("parte")
        parte = int(parte) if parte is not None else None
        banco = entrada.get("banco") if isinstance(entrada.get("banco"), dict) else None
        if banco is None:
            caminho = entrada.get("caminho_banco")
            banco = carregar_banco(caminho) if caminho else carregar_banco()
        self._log(f"início: storytelling da saga {saga_id}, parte {parte or 'próxima'}.")
        resultado = estado_saga(
            saga_id, parte, banco=banco,
            fatos_do_episodio=entrada.get("fatos_do_episodio"),
            personagens_presentes=entrada.get("personagens_presentes"),
        )
        saida = {"agente": self.nome, **resultado, "recuperado": False}
        saida["validacao"] = self._validacao([
            self._item("status_ok", saida["status"] == "ok",
                       "; ".join(saida.get("problemas_continuidade") or [])),
            self._item("parte_valida", isinstance(saida.get("parte"), int)
                       and saida["parte"] >= 1, f"parte {saida.get('parte')}"),
            self._item("gancho_proximo_presente",
                       bool(str(saida.get("gancho_proximo") or "").strip())),
            self._item("arco_conhecido", saida.get("arco") is not None,
                       str((saida.get("arco") or {}).get("nome") or "")),
        ])
        self._log(
            f"concluído: parte {saida['parte']} (arco "
            f"{(saida.get('arco') or {}).get('nome') or '?'}), "
            f"status={saida['status']}."
        )
        return saida


__all__ = [
    "AgenteStorytelling",
    "estado_saga",
    "PERSONAGENS_SAGA",
]
