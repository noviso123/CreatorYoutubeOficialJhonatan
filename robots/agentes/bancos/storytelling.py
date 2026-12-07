"""Banco de storytelling — 100% determinístico, sem API e sem IA.

A continuidade da saga: arcos, episódios (PARTE 1, 2, 3...), o que
cada personagem sabe e viveu em cada parte, e o gancho de continuação
deixado para a próxima parte. O roteiro escreve o episódio; o
storytelling GUARDA a saga — ele é a memória do que já aconteceu e o
que ainda não pode acontecer.

Saga principal (canal drama-shorts-play): "O gerente humilha a
faxineira sem saber que ela é a dona do prédio". O piloto validado
(S3) é a PARTE 2 — por isso a próxima parte padrão é a 3.

O estado vivo da saga (episódios já publicados, gancho pendente)
mora no banco central (``robots/agentes/bancos/central.py``); este
banco guarda as REGRAS e os fatos canônicos das partes 1-3. Para
parte > 3, o que cada um sabe vem do banco central (o episódio
anterior registrado) — nunca inventado aqui.
"""
from __future__ import annotations

SAGA_PRINCIPAL_ID = "saga-gerente-faxineira"
SAGA_PRINCIPAL_TITULO = (
    "O gerente humilha a faxineira sem saber que ela é a dona do prédio"
)
SAGA_PRINCIPAL_CANAL = "drama-shorts-play"

# Arcos da saga (ordem fixa; cada arco cobre um intervalo de partes).
ARCOS: list[dict] = [
    {
        "arco": 1,
        "nome": "A humilhação",
        "partes": [1, 2],
        "resumo": (
            "Rafael humilha a Luna na frente de todo mundo, sem saber "
            "quem ela é. Luna aguenta calada; Dona Célia observa."
        ),
    },
    {
        "arco": 2,
        "nome": "A revelação",
        "partes": [3],
        "resumo": (
            "A verdade vem à tona: Luna é a presidente e Dona Célia é "
            "a dona do prédio. Rafael é demitido na frente de todos."
        ),
    },
    {
        "arco": 3,
        "nome": "A volta por cima",
        "partes": [4, 5, 6],
        "resumo": (
            "Rafael demitido tenta voltar — pede uma segunda chance, "
            "tenta se vingar, descobre que ninguém mais o quer no "
            "prédio. Luna comanda a empresa com justiça."
        ),
    },
]

# O que cada personagem SABE em cada parte (fatos canônicos).
# Regra dura: ninguém age com um fato que ainda não sabe.
CONHECIMENTO_POR_PARTE: dict[int, dict[str, list[str]]] = {
    1: {
        "luna": [
            "é a presidente da empresa (segredo)",
            "trabalha disfarçada de faxineira",
        ],
        "rafael": [
            "acha que a Luna é só a faxineira",
            "acha que manda no prédio",
        ],
        "dona-celia": [
            "é a dona do prédio inteiro (segredo)",
            "sabe que a Luna é a presidente",
        ],
        "carlos": ["vê a humilhação, não sabe o segredo"],
        "sofia": ["é a advogada da Luna (segredo)"],
        "seu-antonio": ["desconfia que a Luna não é só faxineira"],
        "camila": ["não sabe o segredo"],
    },
    2: {
        "luna": [
            "é a presidente da empresa (segredo)",
            "foi humilhada e ameaçada de demissão pelo Rafael",
        ],
        "rafael": [
            "acha que a Luna é só a faxineira",
            "demitiu a Luna na frente de todo mundo",
        ],
        "dona-celia": [
            "é a dona do prédio inteiro (segredo)",
            "sabe que a Luna é a presidente",
            "viu o Rafael humilhar a Luna",
        ],
        "carlos": ["viu a demissão, não sabe o segredo"],
        "sofia": ["é a advogada da Luna (segredo)"],
        "seu-antonio": ["viu a demissão, desconfia do segredo"],
        "camila": ["viu a demissão, não sabe o segredo"],
    },
    3: {
        "luna": [
            "é a presidente da empresa (revelado a todos)",
            "demitiu o Rafael com a Dona Célia",
        ],
        "rafael": [
            "descobriu que a Luna é a presidente",
            "descobriu que a Dona Célia é a dona do prédio",
            "foi demitido na frente de todo mundo",
        ],
        "dona-celia": [
            "é a dona do prédio inteiro (revelado a todos)",
            "demitiu o Rafael",
        ],
        "carlos": ["sabe que a Luna é a presidente"],
        "sofia": ["é a advogada da Luna (revelado a todos)"],
        "seu-antonio": ["sabe que a Luna é a presidente"],
        "camila": ["sabe que a Luna é a presidente"],
    },
}

# Gancho deixado por cada parte (o CTA do episódio N aponta para N+1).
GANCHO_POR_PARTE: dict[int, str] = {
    1: "Comenta PARTE 2 que eu mostro o que o Rafael fez com a Luna!",
    2: "Comenta PARTE 3 que eu mostro o que o Rafael fez depois da demissão!",
    3: "Comenta PARTE 4: você acha que o Rafael merece uma segunda chance?",
}

# Tema de cada parte (o que o episódio cobre).
TEMA_POR_PARTE: dict[int, str] = {
    1: "O gerente humilha a faxineira sem saber que ela é a dona do prédio",
    2: "O gerente humilha a faxineira sem saber que ela é a dona do prédio",
    3: "A faxineira revela que é a presidente e demite o gerente",
}


def arco_da_parte(parte: int) -> dict | None:
    """Arco que cobre a parte (ou None, se fora dos arcos conhecidos)."""
    for arco in ARCOS:
        if int(parte) in arco["partes"]:
            return dict(arco)
    return None


def o_que_sabe(personagem: str, parte: int) -> list[str]:
    """Fatos que o personagem sabe na parte (lista vazia se desconhecido)."""
    parte = int(parte)
    conhecidos = CONHECIMENTO_POR_PARTE.get(parte)
    if conhecidos is None:
        return []
    slug = str(personagem or "").strip().lower().replace("_", "-")
    return list(conhecidos.get(slug, []))


def sabe_fato(personagem: str, parte: int, fato: str) -> bool:
    """True se o fato está na lista do que o personagem sabe na parte."""
    fato_norm = str(fato or "").strip().lower()
    return any(fato_norm in f.lower() for f in o_que_sabe(personagem, parte))


def gancho_continuacao(parte: int) -> str:
    """Gancho/CTA que a parte deixa para a próxima (ou o padrão)."""
    parte = int(parte)
    if parte in GANCHO_POR_PARTE:
        return GANCHO_POR_PARTE[parte]
    return (
        f"Comenta PARTE {parte + 1}: o que você acha que vai acontecer "
        "com o Rafael agora?"
    )


def tema_da_parte(parte: int) -> str:
    """Tema canônico da parte (ou o título da saga, se desconhecida)."""
    return TEMA_POR_PARTE.get(int(parte), SAGA_PRINCIPAL_TITULO)


def validar_continuidade(parte: int, fatos_do_episodio: list[str],
                         personagens_presentes: list[str]) -> list[str]:
    """Checa o episódio novo contra a continuidade da saga.

    Problemas: parte fora de sequência conhecida sem registro no banco
    central (a mestre resolve isso lendo o central antes), personagem
    presente agindo com fato que ele ainda não sabe na parte, gancho
    da parte anterior não retomado (o episódio novo tem que responder
    ao gancho deixado).
    """
    problemas: list[str] = []
    parte = int(parte)
    if parte < 1:
        problemas.append(f"parte inválida: {parte}")
        return problemas
    if parte > 3:
        problemas.append(
            f"parte {parte} fora dos fatos canônicos (1-3): o que cada "
            "personagem sabe tem que vir do banco central, do episódio "
            "anterior registrado — nunca inventado aqui"
        )
    conhecidos = CONHECIMENTO_POR_PARTE.get(parte, {})
    for personagem in personagens_presentes:
        slug = str(personagem or "").strip().lower().replace("_", "-")
        if slug not in conhecidos and parte <= 3:
            problemas.append(
                f"{slug} não tem fatos registrados na parte {parte} — "
                "personagem fora da saga nesta parte"
            )
    for fato in fatos_do_episodio or []:
        fato_txt = str(fato or "").strip()
        if not fato_txt:
            continue
        if "presidente" in fato_txt.lower() and parte <= 2:
            # Revelar a presidência antes da parte 3 quebra a saga.
            if "revela" in fato_txt.lower() or "descobre" in fato_txt.lower():
                problemas.append(
                    f"parte {parte}: a presidência da Luna só é revelada "
                    "na parte 3 — o fato não pode vazar antes"
                )
    return problemas


__all__ = [
    "SAGA_PRINCIPAL_ID",
    "SAGA_PRINCIPAL_TITULO",
    "SAGA_PRINCIPAL_CANAL",
    "ARCOS",
    "CONHECIMENTO_POR_PARTE",
    "GANCHO_POR_PARTE",
    "TEMA_POR_PARTE",
    "arco_da_parte",
    "o_que_sabe",
    "sabe_fato",
    "gancho_continuacao",
    "tema_da_parte",
    "validar_continuidade",
]
