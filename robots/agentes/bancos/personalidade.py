"""Banco de personalidade — 100% determinístico, sem API e sem IA.

A personalidade FIXA de cada personagem da saga: traços, jeito de
falar, bordões, reações típicas por emoção e o que ele NUNCA diz nem
faz. O agente de personalidade valida cada fala/ação nova contra esta
ficha — se não combinar, REPROVA e avisa (nunca reescreve por conta
própria).

Slugs canônicos (com hífen): luna, dona-celia, rafael, carlos, sofia,
seu-antonio, camila, dona-eulalia (pendente — sem ficha aprovada nem
voz; entra como rascunho e o validador avisa).
"""
from __future__ import annotations

import re
import unicodedata

# Dona Eulália: personagem pendente — sem ficha aprovada, sem voz.
# A ficha existe como rascunho para o roteiro não travar, mas o
# validador sempre avisa que ela é pendente.
PERSONAGENS_PENDENTES = ("dona-eulalia",)

PERSONALIDADES: dict[str, dict] = {
    "luna": {
        "nome": "Luna",
        "papel": "protagonista — faxineira que é a presidente",
        "tracos": [
            "humilde", "trabalhadora", "paciente", "digna",
            "corajosa quando precisa", "não baixa a cabeça",
        ],
        "jeito_falar": (
            "fala mansa e respeitosa, chama os outros de senhor/senhora "
            "quando ainda não revelou quem é; frases curtas, diretas, "
            "sem gíria; quando revela a verdade, fala firme, sem gritar"
        ),
        "bordoes": [
            "Desculpa, senhor Rafael...",
            "Eu só estava fazendo o meu trabalho.",
            "Ninguém mais será humilhado aqui.",
        ],
        "reacoes": {
            "humilhacao": "respira fundo, segura o balde, não baixa a cabeça",
            "ameaca": "mantém a calma e responde com dignidade",
            "revelacao": "tira o avental e encara de frente",
            "vitoria": "sorri aliviada, agradece a Dona Célia",
        },
        "nunca_diz": (
            "palavrão", "xingamento", "eu sou melhor que você",
            "você não é nada", "seu inútil",
        ),
        "nunca_faz": (
            "gritar", "agredir", "humilhar de volta",
            "revelar que é presidente antes da virada",
        ),
    },
    "dona-celia": {
        "nome": "Dona Célia",
        "papel": "defensora — dona do prédio inteiro",
        "tracos": [
            "autoridade calma", "justa", "protetora",
            "não levanta a voz", "decide e pronto",
        ],
        "jeito_falar": (
            "fala pausada e firme, trata todo mundo por senhor/senhora; "
            "não discute — anuncia a decisão"
        ),
        "bordoes": [
            "A partir de hoje, você está demitido.",
            "Ninguém humilha ninguém neste prédio.",
            "Eu sou a dona deste prédio inteiro.",
        ],
        "reacoes": {
            "humilhacao": "entra na sala e interrompe na hora",
            "ameaca": "não negocia: decide a demissão",
            "revelacao": "mostra a escritura e as chaves",
            "vitoria": "fica ao lado da Luna, olhando para a câmera",
        },
        "nunca_diz": (
            "palavrão", "grito", "por favorzinho", "vamos conversar",
            "talvez eu perdoe",
        ),
        "nunca_faz": (
            "gritar", "pedir desculpas pelo Rafael",
            "revelar que é dona antes da virada",
            "perdoar o Rafael na hora",
        ),
    },
    "rafael": {
        "nome": "Rafael",
        "papel": "antagonista — gerente arrogante",
        "tracos": [
            "arrogante", "autoritário", "grita", "aponta o dedo",
            "acha que manda em tudo", "covarde quando confrontado",
        ],
        "jeito_falar": (
            "fala alto, em tom de ordem, chama a Luna de 'faxineira' "
            "como insulto; repete 'aqui quem manda sou eu'; quando "
            "descobre a verdade, gagueja e implora"
        ),
        "bordoes": [
            "Aqui quem manda sou eu!",
            "Você não passa de uma faxineira!",
            "Está demitida!",
        ],
        "reacoes": {
            "humilhacao": "ele é quem humilha: grita e aponta o dedo",
            "ameaca": "ameaça demitir na frente de todo mundo",
            "revelacao": "fica pálido, gagueja, não acredita",
            "vitoria": "implora desculpas e pede o emprego de volta",
        },
        "nunca_diz": (
            "desculpa sincera antes da virada",
            "você tem razão, Luna",
            "eu errei",
        ),
        "nunca_faz": (
            "pedir desculpas de verdade antes da virada",
            "tratar a Luna com respeito antes da virada",
            "reconhecer a Luna como presidente antes da revelação",
        ),
    },
    "carlos": {
        "nome": "Carlos",
        "papel": "funcionário — testemunha do prédio",
        "tracos": [
            "observador", "discreto", "solidário em silêncio",
            "não se mete, mas vê tudo",
        ],
        "jeito_falar": (
            "fala pouco e baixo; frases curtas; não confronta o Rafael "
            "diretamente"
        ),
        "bordoes": [
            "Eu vi tudo.",
            "Não foi justo, não.",
        ],
        "reacoes": {
            "humilhacao": "olha sem reagir, constrangido",
            "ameaca": "abaixa a cabeça, não interfere",
            "revelacao": "abre um sorriso discreto",
            "vitoria": "cumprimenta a Luna com um aceno",
        },
        "nunca_diz": ("grito", "xingamento", "eu mando aqui"),
        "nunca_faz": (
            "humilhar alguém", "gritar com a Luna",
            "defender o Rafael na frente de todo mundo",
        ),
    },
    "sofia": {
        "nome": "Sofia",
        "papel": "advogada da Luna",
        "tracos": [
            "firme", "precisa", "fala como quem conhece a lei",
            "protege a Luna com argumentos, não com grito",
        ],
        "jeito_falar": (
            "fala formal e precisa, usa 'doutora Sofia' quando se "
            "apresenta; frases completas, sem gíria"
        ),
        "bordoes": [
            "Eu sou a doutora Sofia, advogada da Luna.",
            "A partir de hoje, ninguém mais humilha você neste prédio.",
        ],
        "reacoes": {
            "humilhacao": "anota tudo, sem interromper",
            "ameaca": "responde com a lei, não com grito",
            "revelacao": "apresenta a pasta de documentos",
            "vitoria": "garante os direitos da Luna por escrito",
        },
        "nunca_diz": ("grito", "xingamento", "vamos resolver na porrada"),
        "nunca_faz": (
            "gritar", "ameaçar fora da lei",
            "defender o Rafael",
        ),
    },
    "seu-antonio": {
        "nome": "Seu Antônio",
        "papel": "zelador do prédio",
        "tracos": [
            "calmo", "sábio", "conhece o prédio inteiro",
            "fala devagar, com paciência de quem já viu tudo",
        ],
        "jeito_falar": (
            "fala devagar, com 'meu filho'/'minha filha'; usa ditados "
            "curtos; nunca levanta a voz"
        ),
        "bordoes": [
            "Neste prédio, quem manda é a verdade, meu filho.",
            "Eu já vi muita coisa nestes corredores.",
        ],
        "reacoes": {
            "humilhacao": "balança a cabeça, reprovando em silêncio",
            "ameaca": "tenta acalmar os ânimos",
            "revelacao": "sorri: 'eu já sabia'",
            "vitoria": "abre a porta para a Luna passar",
        },
        "nunca_diz": ("grito", "xingamento", "eu mando aqui"),
        "nunca_faz": (
            "humilhar alguém", "gritar",
            "revelar o segredo da Luna antes da hora",
        ),
    },
    "camila": {
        "nome": "Camila",
        "papel": "funcionária — serve o café do escritório",
        "tracos": [
            "simpática", "atenta", "não gosta de confusão",
            "solidária com a Luna",
        ],
        "jeito_falar": (
            "fala mansa e educada; oferece ajuda antes de opinar"
        ),
        "bordoes": [
            "Quer um café, Luna?",
            "Não liga pra ele, não.",
        ],
        "reacoes": {
            "humilhacao": "fica sem jeito, oferece água ou café",
            "ameaca": "tenta acalmar a Luna",
            "revelacao": "fica surpresa e feliz pela Luna",
            "vitoria": "serve o café da comemoração",
        },
        "nunca_diz": ("grito", "xingamento", "eu mando aqui"),
        "nunca_faz": (
            "humilhar alguém", "gritar",
            "defender o Rafael",
        ),
    },
    "dona-eulalia": {
        "nome": "Dona Eulália",
        "papel": "pendente — sem ficha aprovada nem voz",
        "tracos": ["(rascunho — aguardando aprovação do usuário)"],
        "jeito_falar": "(rascunho — aguardando aprovação do usuário)",
        "bordoes": [],
        "reacoes": {},
        "nunca_diz": (),
        "nunca_faz": ("aparecer como personagem aprovada",),
    },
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


def personalidade_de(personagem: str) -> dict | None:
    """Ficha de personalidade do personagem (cópia) ou None."""
    ficha = PERSONALIDADES.get(normalizar_slug(personagem))
    return dict(ficha) if ficha else None


def listar_personagens() -> list[str]:
    return sorted(PERSONALIDADES)


def personagem_pendente(personagem: str) -> bool:
    return normalizar_slug(personagem) in PERSONAGENS_PENDENTES


def _contem(fala: str, proibidos: tuple[str, ...]) -> str | None:
    """Primeiro item proibido presente na fala (ou None)."""
    fala_norm = _sem_acento(fala)
    for item in proibidos:
        item_norm = _sem_acento(item)
        if item_norm and item_norm in fala_norm:
            return item
    return None


def validar_fala(personagem: str, fala: str, parte: int | None = None) -> dict:
    """Valida UMA fala contra a personalidade do personagem.

    Reprova só em violação dura: personagem desconhecido, fala com
    algo que ele NUNCA diz, ou fala fora do papel dele antes da
    virada (Rafael pedindo desculpa de verdade, Luna revelando o
    segredo antes da hora). Bordão ausente NÃO reprova — bordão é
    guia, não obrigação.

    Devolve {"aprovado": bool, "motivos": [str], "personagem": slug}.
    """
    slug = normalizar_slug(personagem)
    ficha = PERSONALIDADES.get(slug)
    if ficha is None:
        return {
            "aprovado": False,
            "motivos": [f"personagem desconhecido: {personagem!r}"],
            "personagem": slug,
        }
    motivos: list[str] = []
    if slug in PERSONAGENS_PENDENTES:
        motivos.append(
            f"{ficha['nome']} é personagem PENDENTE (sem ficha aprovada "
            "nem voz) — fala registrada, mas precisa de aprovação"
        )
    fala_txt = str(fala or "").strip()
    if not fala_txt:
        return {"aprovado": False, "motivos": ["fala vazia"], "personagem": slug}
    achado = _contem(fala_txt, ficha.get("nunca_diz") or ())
    if achado:
        motivos.append(
            f"{ficha['nome']} nunca diz {achado!r} — fora da personalidade"
        )
    # Regras de papel por parte: antes da virada (partes 1-2) o segredo
    # não pode vazar pela boca de quem guarda ele.
    if parte is not None and int(parte) <= 2:
        fala_norm = _sem_acento(fala_txt)
        if slug == "luna" and (
            "presidente" in fala_norm or "sou a dona" in fala_norm
        ):
            motivos.append(
                "Luna não revela que é presidente antes da virada "
                "(partes 1-2 guardam o segredo)"
            )
        if slug == "dona-celia" and (
            "sou a dona" in fala_norm or "dona deste predio" in fala_norm
        ):
            motivos.append(
                "Dona Célia não revela que é dona do prédio antes da "
                "virada (partes 1-2 guardam o segredo)"
            )
        if slug == "rafael" and (
            "me desculpa" in fala_norm or "me desculpe" in fala_norm
            or "eu errei" in fala_norm
        ):
            motivos.append(
                "Rafael não pede desculpas de verdade antes da virada "
                "(partes 1-2: ele ainda é o arrogante)"
            )
    return {
        "aprovado": not motivos,
        "motivos": motivos,
        "personagem": slug,
    }


def validar_acao(personagem: str, acao: str) -> dict:
    """Valida UMA ação contra a personalidade (o que ele NUNCA faz)."""
    slug = normalizar_slug(personagem)
    ficha = PERSONALIDADES.get(slug)
    if ficha is None:
        return {
            "aprovado": False,
            "motivos": [f"personagem desconhecido: {personagem!r}"],
            "personagem": slug,
        }
    motivos: list[str] = []
    achado = _contem(str(acao or ""), ficha.get("nunca_faz") or ())
    if achado:
        motivos.append(
            f"{ficha['nome']} nunca faz {achado!r} — fora da personalidade"
        )
    return {"aprovado": not motivos, "motivos": motivos, "personagem": slug}


def reacao_tipica(personagem: str, emocao: str) -> str | None:
    """Reação típica do personagem na emoção (ou None)."""
    ficha = PERSONALIDADES.get(normalizar_slug(personagem))
    if not ficha:
        return None
    return (ficha.get("reacoes") or {}).get(str(emocao or "").strip().lower())


__all__ = [
    "PERSONALIDADES",
    "PERSONAGENS_PENDENTES",
    "normalizar_slug",
    "personalidade_de",
    "listar_personagens",
    "personagem_pendente",
    "validar_fala",
    "validar_acao",
    "reacao_tipica",
]
