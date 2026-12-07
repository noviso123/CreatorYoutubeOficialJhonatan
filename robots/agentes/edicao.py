"""Agente de Edição — etapa do elenco de especialistas.

100% determinístico, em Python puro, nas regras do projeto: banco
``robots/agentes/bancos/edicao.py`` + playbook viral
(``robots/agentes/bancos/regras_virais.py``). Nenhuma chamada de rede,
nenhuma chave, nenhum serviço externo, nenhuma chamada a LLM.

O QUE ELE FAZ: recebe o plano do vídeo (blocos do roteiro com falas)
e decide cortes e ritmo — onde cortar, duração de cada bloco, ritmo
por emoção. NÃO reescreve o render: a montagem
(``robots/animacao2d/render.py``) executa depois, com estes cortes.

ENTRADA:
    {
      "blocos": [                       # blocos do roteiro
        {"fase": "gancho", "texto": "...", "falas": [...]},
      ],
      "tipo": "novela",                 # "novela" (padrão) | "short"
    }

SAÍDA:
    {
      "agente": "edicao", "status": "ok" | "erro",
      "plano": {"blocos": [...], "duracao_total_seg": float,
                "n_cortes": int, "pausa_entre_blocos_seg": 0.3},
      "problemas": [...],
      "validacao": {"ok": bool, "itens": [...]}, "recuperado": False,
    }

LIGAÇÃO COM OS OUTROS AGENTES:
- Anterior (roteiro): recebe os blocos com falas.
- Próximo (mixer): entrega os trechos de fala com início/fim — o
  mixer usa esses tempos para o ducking da trilha.
- Próximo (montagem): entrega os cortes (um por fala, no fim da
  fala) e a transição de saída de cada bloco.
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
    from ..bancos.edicao import plano_edicao, validar_plano_edicao
except Exception:  # pragma: no cover - outro layout de import
    from robots.agentes.bancos.edicao import plano_edicao, validar_plano_edicao  # type: ignore


class AgenteEdicao(AgenteBase):
    nome = "edicao"
    descricao = "Edição: decide cortes e ritmo do Short viral, sem reescrever o render."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        blocos = entrada.get("blocos")
        if not isinstance(blocos, list) or not blocos:
            self._log("erro: edição sem blocos do roteiro.")
            saida = {
                "agente": self.nome, "status": "erro",
                "erro": "edição precisa dos blocos do roteiro (entrada['blocos'])",
                "plano": {"blocos": [], "duracao_total_seg": 0.0, "n_cortes": 0},
                "problemas": ["sem blocos"], "recuperado": False,
            }
            saida["validacao"] = self._validacao([
                self._item("blocos_presentes", False, "entrada sem blocos"),
            ])
            return saida
        tipo = str(entrada.get("tipo") or "novela").strip().lower()
        self._log(f"início: edição de {len(blocos)} bloco(s) ({tipo}).")
        plano = plano_edicao(blocos)
        problemas = validar_plano_edicao(plano, tipo=tipo)
        saida = {
            "agente": self.nome,
            "status": "ok" if not problemas else "erro",
            "plano": plano,
            "problemas": problemas,
            "recuperado": False,
        }
        saida["validacao"] = self._validacao([
            self._item("status_ok", saida["status"] == "ok",
                       "; ".join(problemas)),
            self._item("duracao_no_playbook",
                       not any("longa demais" in p or "curta demais" in p
                               for p in problemas),
                       f"{plano['duracao_total_seg']}s"),
            self._item("gancho_primeiro",
                       bool(plano["blocos"])
                       and plano["blocos"][0].get("fase") == "gancho"),
            self._item("cta_ultimo",
                       bool(plano["blocos"])
                       and plano["blocos"][-1].get("fase") == "cta"),
        ])
        self._log(
            f"concluído: {plano['duracao_total_seg']}s, "
            f"{plano['n_cortes']} corte(s) interno(s), status={saida['status']}."
        )
        return saida


def validar_edicao(plano: dict, tipo: str = "novela") -> dict:
    """Valida um plano de edição (de ``plano_edicao`` ou do agente).

    Devolve {"veredito": "APROVADO"|"REPROVADO", "motivo": str, "itens": [...]}.
    """
    plano = dict(plano or {})
    problemas = validar_plano_edicao(plano, tipo=tipo)
    itens = [
        {"item": "duracao_no_playbook",
         "ok": not any("longa demais" in p or "curta demais" in p for p in problemas),
         "detalhe": f"{plano.get('duracao_total_seg')}s"},
        {"item": "sem_problemas", "ok": not problemas,
         "detalhe": "; ".join(problemas)},
    ]
    ok_geral = all(bool(i.get("ok")) for i in itens)
    return {
        "veredito": "APROVADO" if ok_geral else "REPROVADO",
        "motivo": "; ".join(problemas) or "todas as checagens passaram",
        "itens": itens,
    }


class AgenteValidadorEdicao(AgenteBase):
    nome = "edicao_validador"
    descricao = "Validador de Edição: confere duração, cortes e ordem gancho/CTA."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        plano = entrada.get("plano") if isinstance(entrada.get("plano"), dict) else entrada
        tipo = str(entrada.get("tipo") or "novela").strip().lower()
        self._log("início: validar plano de edição")
        resultado = validar_edicao(plano, tipo=tipo)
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
    "AgenteEdicao",
    "AgenteValidadorEdicao",
    "validar_edicao",
]
