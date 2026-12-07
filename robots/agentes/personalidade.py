"""Agente de Personalidade — etapa do elenco de especialistas.

100% determinístico, em Python puro, nas regras do projeto: banco
``robots/agentes/bancos/personalidade.py``. Nenhuma chamada de rede,
nenhuma chave, nenhum serviço externo, nenhuma chamada a LLM.

O QUE ELE FAZ: guarda a personalidade fixa de cada personagem
(traços, jeito de falar, bordões, reações típicas) e valida se cada
fala/ação nova combina com ele. Se não combinar, REPROVA e avisa —
nunca reescreve a fala por conta própria (a correção é do roteiro,
com o motivo em mãos).

ENTRADA:
    {
      "blocos": [                       # blocos do roteiro
        {"fase": "contexto", "falas": [
          {"personagem": "Luna", "fala": "Desculpa, senhor Rafael..."}]},
      ],
      "parte": 3,                       # opcional: regras de papel por parte
      # ou uma fala única:
      "personagem": "Rafael", "fala": "...", "parte": 3,
    }

SAÍDA:
    {
      "agente": "personalidade", "status": "ok" | "erro",
      "falas_validadas": [
        {"personagem": "luna", "fala": "...", "aprovado": True, "motivos": []},
      ],
      "reprovadas": [...],              # só as que não combinaram
      "validacao": {"ok": bool, "itens": [...]}, "recuperado": False,
    }

LIGAÇÃO COM OS OUTROS AGENTES:
- Anterior (roteiro): recebe os blocos com falas.
- Próximo (mestre): entrega o veredito — se alguma fala foi
  reprovada, a mestre marca o plano como "precisa_revisao" e lista
  os motivos; o roteiro corrige e o ciclo recomeça.
- Banco central: a personalidade é FIXA (não muda por episódio); o
  que muda por episódio é a MEMÓRIA (o que ele viveu) — essa vive no
  banco central, não aqui.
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
    from ..bancos.personalidade import (
        listar_personagens,
        normalizar_slug,
        personagem_pendente,
        personalidade_de,
        reacao_tipica,
        validar_acao,
        validar_fala,
    )
except Exception:  # pragma: no cover - outro layout de import
    from robots.agentes.bancos.personalidade import (  # type: ignore
        listar_personagens,
        normalizar_slug,
        personagem_pendente,
        personalidade_de,
        reacao_tipica,
        validar_acao,
        validar_fala,
    )


def validar_blocos(blocos: list[dict], parte: int | None = None) -> dict:
    """Valida todas as falas dos blocos do roteiro contra a personalidade."""
    falas_validadas: list[dict] = []
    reprovadas: list[dict] = []
    for bloco in blocos or []:
        if not isinstance(bloco, dict):
            continue
        fase = str(bloco.get("fase") or "")
        for fala in bloco.get("falas") or []:
            if not isinstance(fala, dict):
                continue
            personagem = str(
                fala.get("personagem") or fala.get("personagem_slug") or ""
            )
            texto = str(fala.get("fala") or "")
            resultado = validar_fala(personagem, texto, parte=parte)
            item = {
                "fase": fase,
                "personagem": resultado["personagem"],
                "fala": texto,
                "aprovado": resultado["aprovado"],
                "motivos": resultado["motivos"],
            }
            falas_validadas.append(item)
            if not resultado["aprovado"]:
                reprovadas.append(item)
    return {
        "status": "ok" if not reprovadas else "erro",
        "falas_validadas": falas_validadas,
        "reprovadas": reprovadas,
        "n_falas": len(falas_validadas),
        "n_reprovadas": len(reprovadas),
    }


class AgentePersonalidade(AgenteBase):
    nome = "personalidade"
    descricao = "Personalidade: guarda a ficha fixa de cada personagem e valida falas/ações."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        parte = entrada.get("parte")
        parte = int(parte) if parte is not None else None
        blocos = entrada.get("blocos")
        if isinstance(blocos, list) and blocos:
            self._log(f"início: validar {len(blocos)} bloco(s) (parte {parte or '?'}).")
            resultado = validar_blocos(blocos, parte=parte)
        else:
            personagem = str(entrada.get("personagem") or "")
            fala = str(entrada.get("fala") or "")
            acao = str(entrada.get("acao") or "")
            self._log(f"início: validar fala de {personagem or '?'}")
            if not personagem and not fala and not acao:
                resultado = {
                    "status": "erro", "falas_validadas": [], "reprovadas": [],
                    "n_falas": 0, "n_reprovadas": 0,
                    "erro": "personalidade precisa de blocos ou de personagem+fala",
                }
            else:
                checagens: list[dict] = []
                if fala:
                    r = validar_fala(personagem, fala, parte=parte)
                    checagens.append({
                        "fase": "", "personagem": r["personagem"],
                        "fala": fala, "aprovado": r["aprovado"],
                        "motivos": r["motivos"],
                    })
                if acao:
                    r = validar_acao(personagem, acao)
                    checagens.append({
                        "fase": "", "personagem": r["personagem"],
                        "fala": f"[ação] {acao}", "aprovado": r["aprovado"],
                        "motivos": r["motivos"],
                    })
                reprovadas = [c for c in checagens if not c["aprovado"]]
                resultado = {
                    "status": "ok" if not reprovadas else "erro",
                    "falas_validadas": checagens,
                    "reprovadas": reprovadas,
                    "n_falas": len(checagens),
                    "n_reprovadas": len(reprovadas),
                }
        saida = {"agente": self.nome, **resultado, "recuperado": False}
        saida["validacao"] = self._validacao([
            self._item("status_ok", saida["status"] == "ok",
                       "; ".join(
                           m for r in saida.get("reprovadas") or []
                           for m in r.get("motivos") or []
                       )),
            self._item("falas_presentes", saida.get("n_falas", 0) > 0,
                       f"{saida.get('n_falas', 0)} fala(s)"),
            self._item("nenhuma_reprovada", saida.get("n_reprovadas", 0) == 0,
                       f"{saida.get('n_reprovadas', 0)} reprovada(s)"),
        ])
        self._log(
            f"concluído: {saida.get('n_falas', 0)} fala(s), "
            f"{saida.get('n_reprovadas', 0)} reprovada(s), status={saida['status']}."
        )
        return saida


def validar_personalidade(plano: dict, parte: int | None = None) -> dict:
    """Valida falas de um plano (de ``validar_blocos`` ou do agente).

    Devolve {"veredito": "APROVADO"|"REPROVADO", "motivo": str, "itens": [...]}.
    """
    plano = dict(plano or {})
    reprovadas = plano.get("reprovadas") or []
    if "falas_validadas" not in plano and plano.get("blocos"):
        resultado = validar_blocos(plano.get("blocos") or [], parte=parte)
        reprovadas = resultado["reprovadas"]
    motivos = [
        m for r in reprovadas for m in (r.get("motivos") or [])
    ]
    itens = [
        {"item": "falas_presentes",
         "ok": bool(plano.get("falas_validadas") or plano.get("blocos")),
         "detalhe": f"{len(plano.get('falas_validadas') or [])} fala(s)"},
        {"item": "nenhuma_reprovada", "ok": not reprovadas,
         "detalhe": "; ".join(motivos)},
    ]
    ok_geral = all(bool(i.get("ok")) for i in itens)
    return {
        "veredito": "APROVADO" if ok_geral else "REPROVADO",
        "motivo": "; ".join(motivos) or "todas as checagens passaram",
        "itens": itens,
    }


class AgenteValidadorPersonalidade(AgenteBase):
    nome = "personalidade_validador"
    descricao = "Validador de Personalidade: confere se cada fala combina com quem fala."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        plano = entrada.get("plano") if isinstance(entrada.get("plano"), dict) else entrada
        parte = entrada.get("parte")
        parte = int(parte) if parte is not None else None
        self._log("início: validar personalidade das falas")
        resultado = validar_personalidade(plano, parte=parte)
        saida = {
            "agente": self.nome,
            "status": "ok" if resultado["veredito"] == "APROVADO" else "erro",
            "veredito": resultado["veredito"], "motivo": resultado["motivo"],
            "recuperado": False,
        }
        saida["validacao"] = self._validacao([
            self._item(i["item"], bool(i["ok"]), i.get("detalhe", ""))
            for i in resultado["itens"]
        ])
        self._log(f"concluído: veredito={resultado['veredito']} ({resultado['motivo']}).")
        return saida


__all__ = [
    "AgentePersonalidade",
    "AgenteValidadorPersonalidade",
    "validar_blocos",
    "validar_personalidade",
]
