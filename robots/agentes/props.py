"""Agente de Objetos/Props — etapa do elenco de especialistas.

100% determinístico, em Python puro, nas regras do projeto: catálogo
fixo em ``robots/agentes/bancos/props.py``. Nenhuma chamada de rede,
nenhuma chave, nenhum serviço externo, nenhuma chamada a LLM.

O QUE ELE FAZ: recebe a cena (blocos do roteiro com falas e direção)
e lista os objetos que cada personagem usa/segura em cada cena, com
a descrição visual CANÔNICA do catálogo — o mesmo objeto, mesma
aparência, em todas as cenas (continuidade). NUNCA inventa objeto
fora da cena: só entram props do catálogo, e só quando a fase pede
(``PROPS_POR_FASE``) ou quando o texto da cena cita o objeto.

ENTRADA:
    {
      "blocos": [                       # blocos do roteiro
        {"fase": "contexto", "texto": "...", "falas": [...], "cena": "..."},
      ],
      # ou uma cena única:
      "fase": "virada", "texto": "...", "cena": "...",
    }

SAÍDA (por cena):
    {
      "agente": "props", "status": "ok" | "erro",
      "cenas": [
        {"fase": "contexto", "props": [
          {"prop_id": "balde", "nome": "Balde",
           "descricao_visual": "balde de metal cinza...",
           "personagem": "luna", "acao": "segurar"},
        ]},
      ],
      "validacao": {"ok": bool, "itens": [...]}, "recuperado": False,
    }

LIGAÇÃO COM OS OUTROS AGENTES:
- Anterior (roteiro): recebe os blocos com falas e direção de cena.
- Próximo (imagem/animação): consome ``descricao_visual`` (a mesma
  string em todas as cenas) e ``personagem`` + ``acao`` (quem segura
  o quê, fazendo o quê — o rig desenha a mão no estado "segurando").
- Validador (personalidade): o prop tem dono — se o roteiro mandar
  o Rafael segurar o balde, o validador reprova.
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
    from ..bancos.props import (
        CATALOGO_PROPS,
        detectar_props_no_texto,
        descricao_prop,
        normalizar_slug,
        props_da_fase,
        validar_props_cena,
    )
except Exception:  # pragma: no cover - outro layout de import
    from robots.agentes.bancos.props import (  # type: ignore
        CATALOGO_PROPS,
        detectar_props_no_texto,
        descricao_prop,
        normalizar_slug,
        props_da_fase,
        validar_props_cena,
    )


def selecionar_props_cena(bloco: dict) -> dict:
    """Lista os props de UMA cena do roteiro (fase + texto + direção).

    Fontes (nesta ordem): props fixos da fase + props citados no texto
    da cena (falas + direção). Um prop citado no texto que não é da
    fase entra com o portador do catálogo e a ação padrão ("segurar").
    Nunca inventa: tudo vem do catálogo.
    """
    bloco = dict(bloco or {})
    fase = str(bloco.get("fase") or "").strip().lower()
    texto_cena = " ".join(
        str(bloco.get(k) or "")
        for k in ("texto", "text", "cena")
    )
    falas_txt = " ".join(
        str(f.get("fala") or "") for f in (bloco.get("falas") or [])
        if isinstance(f, dict)
    )
    texto_total = f"{texto_cena} {falas_txt}".strip()

    props: list[dict] = []
    vistos: set[str] = set()

    # 1) Props fixos da fase (a cena PEDE o objeto).
    for item in props_da_fase(fase):
        props.append(dict(item))
        vistos.add(item["prop_id"])

    # 2) Props citados no texto (o roteiro citou o objeto).
    for prop_id in detectar_props_no_texto(texto_total):
        if prop_id in vistos:
            continue
        prop = descricao_prop(prop_id)
        if prop is None:
            continue
        props.append({
            "prop_id": prop_id,
            "nome": prop["nome"],
            "descricao_visual": prop["descricao_visual"],
            "personagem": prop.get("portador") or "",
            "acao": (prop.get("acoes") or ["segurar"])[0],
        })
        vistos.add(prop_id)

    problemas = validar_props_cena(props)
    return {
        "status": "ok" if not problemas else "erro",
        "fase": fase,
        "props": props,
        "problemas": problemas,
    }


def selecionar_props(blocos: list[dict]) -> dict:
    """Lista os props de TODAS as cenas do roteiro."""
    cenas: list[dict] = []
    problemas: list[str] = []
    for bloco in blocos or []:
        if not isinstance(bloco, dict):
            continue
        resultado = selecionar_props_cena(bloco)
        cenas.append(resultado)
        problemas.extend(
            f"{resultado['fase']}: {p}" for p in resultado["problemas"]
        )
    # Continuidade: o mesmo prop tem que ter a MESMA descrição visual
    # em todas as cenas (a descrição vem do catálogo, então é igual
    # por construção — aqui só se confere).
    descricoes: dict[str, set[str]] = {}
    for cena in cenas:
        for prop in cena.get("props") or []:
            descricoes.setdefault(
                str(prop.get("prop_id") or ""), set()
            ).add(str(prop.get("descricao_visual") or ""))
    for prop_id, descs in descricoes.items():
        if len(descs) > 1:
            problemas.append(
                f"prop {prop_id!r} com {len(descs)} descrições visuais "
                "diferentes — a continuidade quebrou"
            )
    return {
        "status": "ok" if not problemas else "erro",
        "cenas": cenas,
        "problemas": problemas,
        "n_props_distintos": len(descricoes),
    }


class AgenteProps(AgenteBase):
    nome = "props"
    descricao = "Objetos/Props: lista o que cada personagem usa/segura em cada cena, com continuidade."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        blocos = entrada.get("blocos")
        if isinstance(blocos, list) and blocos:
            self._log(f"início: props de {len(blocos)} cena(s).")
            resultado = selecionar_props(blocos)
        else:
            self._log(f"início: props da cena {entrada.get('fase') or '?'}")
            resultado = selecionar_props_cena(entrada)
            resultado = {"cenas": [resultado], "status": resultado["status"],
                         "problemas": resultado["problemas"],
                         "n_props_distintos": len(resultado["props"])}
        saida = {"agente": self.nome, **resultado, "recuperado": False}
        saida["validacao"] = self._validacao([
            self._item("status_ok", saida["status"] == "ok",
                       "; ".join(saida.get("problemas") or [])),
            self._item("cenas_presentes", bool(saida.get("cenas")),
                       f"{len(saida.get('cenas') or [])} cena(s)"),
            self._item("props_no_catalogo", all(
                str(p.get("prop_id") or "") in CATALOGO_PROPS
                for c in (saida.get("cenas") or [])
                for p in (c.get("props") or [])
            ), "todos os props estão no catálogo"),
        ])
        self._log(
            f"concluído: {saida['n_props_distintos']} prop(s) distinto(s), "
            f"status={saida['status']}."
        )
        return saida


def validar_props(plano: dict) -> dict:
    """Valida um plano de props (de ``selecionar_props`` ou do agente).

    Devolve {"veredito": "APROVADO"|"REPROVADO", "motivo": str, "itens": [...]}.
    """
    plano = dict(plano or {})
    itens: list[dict] = []

    def item(nome: str, ok: bool, detalhe: str = "") -> dict:
        return {"item": nome, "ok": bool(ok), "detalhe": detalhe}

    cenas = plano.get("cenas") or []
    itens.append(item("cenas_presentes", bool(cenas), f"{len(cenas)} cena(s)"))
    problemas: list[str] = list(plano.get("problemas") or [])
    for cena in cenas:
        if not isinstance(cena, dict):
            continue
        problemas.extend(validar_props_cena(cena.get("props") or []))
        # Continuidade por prop dentro da cena: sem duplicata.
        ids = [str(p.get("prop_id") or "") for p in (cena.get("props") or [])]
        if len(ids) != len(set(ids)):
            problemas.append(
                f"cena {cena.get('fase')}: prop duplicado ({ids})"
            )
    itens.append(item("sem_problemas", not problemas, "; ".join(problemas)))
    ok_geral = all(bool(i.get("ok")) for i in itens)
    return {
        "veredito": "APROVADO" if ok_geral else "REPROVADO",
        "motivo": "; ".join(problemas) or "todas as checagens passaram",
        "itens": itens,
    }


class AgenteValidadorProps(AgenteBase):
    nome = "props_validador"
    descricao = "Validador de Props: confere catálogo, dono do objeto e continuidade."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        plano = entrada.get("plano") if isinstance(entrada.get("plano"), dict) else entrada
        self._log("início: validar plano de props")
        resultado = validar_props(plano)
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
    "AgenteProps",
    "AgenteValidadorProps",
    "selecionar_props_cena",
    "selecionar_props",
    "validar_props",
]
