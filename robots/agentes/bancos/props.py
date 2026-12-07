"""Banco de objetos/props — 100% determinístico, sem API e sem IA.

Catálogo fixo dos objetos que os personagens usam e seguram na saga
do drama (canal drama-shorts-play). Cada prop tem UMA descrição
visual canônica — o mesmo objeto, com a mesma aparência, em todas as
cenas (regra de continuidade). O agente de props nunca inventa um
objeto fora da cena: só entram props do catálogo, e só quando a cena
(roteiro ou direção de cena) os pede.

Slugs de personagem (canônicos, com hífen, iguais aos de
``robots/agentes/bancos/vozes.py`` e ``ELENCO_NOVELA``): luna,
dona-celia, rafael, carlos, sofia, seu-antonio, camila, dona-eulalia.
"""
from __future__ import annotations

import re
import unicodedata

# ---------------------------------------------------------------------------
# Catálogo de props
# ---------------------------------------------------------------------------

# descricao_visual: a aparência FIXA do objeto (vale para a bíblia de
# estilo — o agente de imagem usa esta string, sem variação).
# portador: quem segura/usa o objeto ("" = objeto de cenário, sem dono).
# acoes: o que o personagem faz com ele (para o rig/animação).
CATALOGO_PROPS: dict[str, dict] = {
    "balde": {
        "nome": "Balde",
        "descricao_visual": (
            "balde de metal cinza com alça, meio cheio de água, "
            "segurado com as duas mãos na altura da cintura"
        ),
        "portador": "luna",
        "acoes": ["segurar", "carregar", "derrubar", "apoiar no chão"],
        "palavras_chave": ("balde",),
    },
    "avental": {
        "nome": "Avental",
        "descricao_visual": (
            "avental branco sobre o uniforme azul #3A6EA5, amarrado "
            "na cintura; quando tirado, dobrado sobre o braço"
        ),
        "portador": "luna",
        "acoes": ["vestir", "tirar", "segurar dobrado"],
        "palavras_chave": ("avental",),
    },
    "xicara_cafe": {
        "nome": "Xícara de café",
        "descricao_visual": (
            "xícara branca de café, derramada no corredor — poça "
            "escura no chão ao lado da xícara caída"
        ),
        "portador": "",
        "acoes": ["derrubar", "cair no chão"],
        "palavras_chave": ("café", "cafe", "xícara", "xicara"),
    },
    "celular_rafael": {
        "nome": "Celular do Rafael",
        "descricao_visual": (
            "smartphone preto de tela grande, segurado numa mão, "
            "tela acesa"
        ),
        "portador": "rafael",
        "acoes": ["segurar", "apontar com ele", "ligar", "mostrar a tela"],
        "palavras_chave": ("celular", "telefone", "smartphone"),
    },
    "celular_luna": {
        "nome": "Celular da Luna",
        "descricao_visual": (
            "smartphone simples de capa azul, segurado com as duas "
            "mãos"
        ),
        "portador": "luna",
        "acoes": ["segurar", "mostrar a tela", "gravar"],
        "palavras_chave": ("celular", "telefone", "smartphone"),
    },
    "escritura_predio": {
        "nome": "Escritura do prédio",
        "descricao_visual": (
            "pasta de documentos com a escritura do prédio: folha "
            "oficial com selo e assinatura, segurada aberta com as "
            "duas mãos"
        ),
        "portador": "dona-celia",
        "acoes": ["mostrar", "segurar aberta", "entregar"],
        "palavras_chave": ("escritura", "documento", "papel"),
    },
    "chaves_predio": {
        "nome": "Chaves do prédio",
        "descricao_visual": (
            "molho de chaves douradas num chaveiro redondo, segurado "
            "na mão ou pendurado na cintura"
        ),
        "portador": "dona-celia",
        "acoes": ["segurar", "mostrar", "entregar"],
        "palavras_chave": ("chave", "chaves"),
    },
    "pasta_documentos": {
        "nome": "Pasta de documentos",
        "descricao_visual": (
            "pasta de advogada cinza-escura com papéis dentro, "
            "segurada sob o braço ou aberta sobre a mesa"
        ),
        "portador": "sofia",
        "acoes": ["segurar", "abrir", "mostrar documento", "entregar"],
        "palavras_chave": ("pasta", "documento", "papel"),
    },
    "cracha": {
        "nome": "Crachá",
        "descricao_visual": (
            "crachá de gerente num cordão preto, pendurado no pescoço, "
            "com foto e o nome RAFAEL"
        ),
        "portador": "rafael",
        "acoes": ["usar", "mostrar", "tirar"],
        "palavras_chave": ("crachá", "cracha",),
    },
    "caneta": {
        "nome": "Caneta",
        "descricao_visual": (
            "caneta esferográfica preta, segurada entre o polegar e o "
            "indicador"
        ),
        "portador": "sofia",
        "acoes": ["segurar", "assinar", "apontar"],
        "palavras_chave": ("caneta",),
    },
    "oculos_leitura": {
        "nome": "Óculos de leitura",
        "descricao_visual": (
            "óculos de armação fina, usados na ponta do nariz ou "
            "segurados na mão"
        ),
        "portador": "seu-antonio",
        "acoes": ["usar", "segurar", "limpar"],
        "palavras_chave": ("óculos", "oculos"),
    },
    "bandeja_cafe": {
        "nome": "Bandeja de café",
        "descricao_visual": (
            "bandeja redonda de metal com duas xícaras de café, "
            "segurada com uma mão na altura do peito"
        ),
        "portador": "camila",
        "acoes": ["segurar", "servir", "apoiar na mesa"],
        "palavras_chave": ("bandeja", "café", "cafe"),
    },
}

# Props fixos por fase da novela (da direção de cena de
# ``CENAS_NOVELA`` em fases_roteiro.py — a cena PEDE o objeto, o
# agente nunca inventa). Chave: fase -> [(prop_id, personagem, acao)].
PROPS_POR_FASE: dict[str, list[tuple[str, str, str]]] = {
    "gancho": [],
    "contexto": [
        ("balde", "luna", "segurar"),
        ("xicara_cafe", "", "cair no chão"),
    ],
    "evidencia_1": [("balde", "luna", "segurar")],
    "evidencia_2": [("balde", "luna", "segurar")],
    "contraponto": [
        ("balde", "luna", "segurar"),
        ("avental", "luna", "vestir"),
    ],
    "virada": [
        ("avental", "luna", "tirar"),
        ("chaves_predio", "dona-celia", "segurar"),
    ],
    "consequencia": [
        ("escritura_predio", "dona-celia", "mostrar"),
        ("chaves_predio", "dona-celia", "segurar"),
    ],
    "cta": [],
}

# Personagem que NUNCA segura o prop (continuidade: o objeto tem dono).
# Ex.: o balde é da Luna — o Rafael nunca aparece segurando o balde.
PROPS_PROIBIDOS_POR_PERSONAGEM: dict[str, tuple[str, ...]] = {
    "rafael": ("balde", "avental", "escritura_predio", "chaves_predio"),
    "luna": ("escritura_predio", "chaves_predio", "cracha"),
    "dona-celia": ("balde", "avental", "cracha"),
    "carlos": ("escritura_predio", "chaves_predio", "balde"),
    "sofia": ("balde", "avental", "chaves_predio"),
    "seu-antonio": ("balde", "avental", "escritura_predio"),
    "camila": ("balde", "escritura_predio", "chaves_predio"),
    "dona-eulalia": ("balde", "avental", "cracha"),
}


def _sem_acento(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", str(texto or ""))
        if unicodedata.category(c) != "Mn"
    ).lower()


def normalizar_slug(nome: str) -> str:
    """Slug canônico do personagem: 'Dona Célia' -> 'dona-celia'."""
    base = _sem_acento(nome).strip()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    return base


def prop_existe(prop_id: str) -> bool:
    return str(prop_id or "").strip() in CATALOGO_PROPS


def listar_props() -> list[str]:
    return sorted(CATALOGO_PROPS)


def descricao_prop(prop_id: str) -> dict | None:
    """Ficha canônica do prop (cópia) — a descrição visual é fixa."""
    prop = CATALOGO_PROPS.get(str(prop_id or "").strip())
    return dict(prop) if prop else None


def props_do_personagem(personagem: str) -> list[str]:
    """Props que o personagem pode segurar (ele é o portador)."""
    slug = normalizar_slug(personagem)
    return sorted(
        pid for pid, prop in CATALOGO_PROPS.items()
        if prop.get("portador") == slug
    )


def props_da_fase(fase: str) -> list[dict]:
    """Props fixos da fase, com descrição visual canônica."""
    saida: list[dict] = []
    for prop_id, personagem, acao in PROPS_POR_FASE.get(
        str(fase or "").strip().lower(), []
    ):
        prop = CATALOGO_PROPS.get(prop_id)
        if prop is None:
            continue
        saida.append({
            "prop_id": prop_id,
            "nome": prop["nome"],
            "descricao_visual": prop["descricao_visual"],
            "personagem": personagem,
            "acao": acao,
        })
    return saida


def detectar_props_no_texto(texto: str) -> list[str]:
    """Props citados no texto da cena/roteiro (palavras-chave do catálogo).

    Só detecta — nunca inventa: um prop só entra no plano se a palavra
    dele aparece no texto OU se está em ``PROPS_POR_FASE``.
    """
    texto_norm = _sem_acento(texto)
    encontrados: list[str] = []
    for prop_id, prop in CATALOGO_PROPS.items():
        for palavra in prop.get("palavras_chave") or ():
            if re.search(rf"\b{re.escape(_sem_acento(palavra))}\b", texto_norm):
                encontrados.append(prop_id)
                break
    return sorted(encontrados)


def validar_props_cena(props: list[dict]) -> list[str]:
    """Valida a lista de props de uma cena; devolve a lista de problemas.

    Problemas: prop fora do catálogo, ação não prevista para o prop,
    personagem segurando prop proibido para ele.
    """
    problemas: list[str] = []
    if not isinstance(props, list):
        return ["props da cena não é uma lista"]
    for item in props:
        if not isinstance(item, dict):
            problemas.append(f"prop inválido (esperado dict): {item!r}")
            continue
        prop_id = str(item.get("prop_id") or "").strip()
        if not prop_existe(prop_id):
            problemas.append(f"prop fora do catálogo: {prop_id!r}")
            continue
        prop = CATALOGO_PROPS[prop_id]
        acao = str(item.get("acao") or "").strip()
        if acao and acao not in (prop.get("acoes") or []):
            problemas.append(
                f"ação {acao!r} não prevista para o prop {prop_id!r} "
                f"(válidas: {', '.join(prop.get('acoes') or [])})"
            )
        personagem = normalizar_slug(str(item.get("personagem") or ""))
        if personagem:
            proibidos = PROPS_PROIBIDOS_POR_PERSONAGEM.get(personagem, ())
            if prop_id in proibidos:
                problemas.append(
                    f"{personagem} não segura {prop_id} "
                    f"(o prop tem outro dono)"
                )
    return problemas


__all__ = [
    "CATALOGO_PROPS",
    "PROPS_POR_FASE",
    "PROPS_PROIBIDOS_POR_PERSONAGEM",
    "normalizar_slug",
    "prop_existe",
    "listar_props",
    "descricao_prop",
    "props_do_personagem",
    "props_da_fase",
    "detectar_props_no_texto",
    "validar_props_cena",
]
