"""Regras do playbook viral — 100% determinístico, sem API e sem IA.

Regras de retenção, gancho, loops e CTA usadas para validar (nunca
para inventar) roteiros gerados localmente. Nada aqui faz rede.
"""
from __future__ import annotations

import re

# Gancho de abertura: no máximo 2,6 s de fala (~6 palavras a 2,5 pal/s).
GANCHO_MAX_SEGUNDOS = 2.6
PALAVRAS_POR_SEGUNDO = 2.5
GANCHO_MAX_PALAVRAS = int(GANCHO_MAX_SEGUNDOS * PALAVRAS_POR_SEGUNDO)  # 6

# Retenção: uma virada/revelação a cada ~30 s de vídeo longo.
VIRADA_INTERVALO_SEGUNDOS = 30

# Short: duração alvo 85–120 s; longo: alvo mínimo de palavras por cena.
SHORT_DURACAO_MIN_SEGUNDOS = 85
SHORT_DURACAO_MAX_SEGUNDOS = 120
LONGO_PALAVRAS_MIN_POR_CENA = 40
LONGO_PALAVRAS_MAX_POR_CENA = 90

# Short de novela/drama (~60 s, diálogo com falas por personagem):
# 160–195 palavras faladas. A duração é medida nas falas (sem os
# rótulos "NOME:"), e o gancho pode ter até 20 palavras porque carrega
# o tema completo como frase — nunca truncado no meio (S3).
NOVELA_DURACAO_MIN_SEGUNDOS = 50
NOVELA_DURACAO_MAX_SEGUNDOS = 75
NOVELA_PALAVRAS_MIN = 160
NOVELA_PALAVRAS_MAX = 195
NOVELA_GANCHO_MAX_PALAVRAS = 20

# Linguagem de investigação/documentário, proibida na novela (S3).
PALAVRAS_PROIBIDAS_NOVELA_VALIDACAO = (
    "arquivo", "arquivos", "documento", "documentos", "registro",
    "registros", "versão oficial", "versao oficial", "evidência",
    "evidencia", "investigação", "investigacao", "dossiê", "dossie",
)

REGRAS_RETENCAO = [
    "Abrir com o gancho em até 2,6 s, sem introdução nem saudação.",
    "Reabrir um loop de curiosidade antes de fechar o anterior (loop aberto).",
    "Uma virada ou revelação a cada ~30 s no vídeo longo.",
    "Nunca repetir a mesma informação em dois blocos seguidos.",
    "Fechar cada bloco com uma frase que empurra para o próximo.",
]

REGRAS_LOOP = [
    "Apresentar a pergunta central no gancho e só respondê-la na virada.",
    "Deixar um detalhe sem explicar até o bloco seguinte.",
    "Usar 'mas', 'só que' e 'e então' para reabrir a curiosidade.",
]

REGRAS_CTA = [
    "CTA só no bloco final, nunca no meio do roteiro.",
    "CTA com pergunta concreta sobre o tema (não 'se inscreva' seco).",
    "CTA em uma frase, sem repetir o gancho.",
]


def estimar_duracao_segundos(texto: str) -> float:
    """Duração estimada de fala (palavras / 2,5 pal/s)."""
    palavras = len(str(texto or "").split())
    return round(palavras / PALAVRAS_POR_SEGUNDO, 1)


def gancho_dentro_do_limite(texto: str) -> bool:
    """True se o gancho cabe em 2,6 s de fala."""
    return estimar_duracao_segundos(texto) <= GANCHO_MAX_SEGUNDOS


def encurtar_gancho(texto: str) -> str:
    """Corta o gancho para caber em 2,6 s (primeira frase, até 6 palavras)."""
    texto = str(texto or "").strip()
    primeira = re.split(r"[.!?]", texto, maxsplit=1)[0].strip()
    palavras = primeira.split()
    if len(palavras) <= GANCHO_MAX_PALAVRAS:
        return primeira
    return " ".join(palavras[:GANCHO_MAX_PALAVRAS]) + "?"


def _palavras_faladas_bloco(bloco: dict) -> int:
    """Palavras faladas de um bloco: falas (sem rótulos) quando há
    diálogo, senão o texto. É a contagem que calibra o TTS."""
    falas = bloco.get("falas") or []
    if falas:
        return sum(
            len(str(f.get("fala") or "").split())
            for f in falas if isinstance(f, dict)
        )
    return len(str(bloco.get("texto") or bloco.get("text") or "").split())


def validar_roteiro_short(blocos: list) -> list[str]:
    """Valida blocos de Short contra o playbook; devolve lista de avisos.

    Novela/drama (blocos com ``falas``): alvo ~60 s / 160–195 palavras
    faladas, gancho com o tema completo (até 20 palavras), CTA de saga
    com "PARTE N" e zero linguagem de investigação. Os demais Shorts
    seguem a faixa 85–120 s e o gancho de até 2,6 s de antes.
    """
    avisos: list[str] = []
    if not blocos:
        return ["roteiro short sem blocos"]
    fases = [str(b.get("fase") or "").lower() for b in blocos if isinstance(b, dict)]
    if "gancho" not in fases:
        avisos.append("falta a fase 'gancho'")
    if "cta" not in fases:
        avisos.append("falta a fase 'cta'")
    if fases and fases[0] != "gancho":
        avisos.append("primeiro bloco não é o gancho")
    if fases and fases[-1] != "cta":
        avisos.append("último bloco não é o CTA")
    novela = any(
        isinstance(b, dict) and bool(b.get("falas")) for b in blocos
    )
    for b in blocos:
        if not isinstance(b, dict):
            continue
        texto = str(b.get("texto") or b.get("text") or "")
        fase_b = str(b.get("fase") or "").lower()
        if fase_b == "gancho":
            if novela:
                n_gancho = _palavras_faladas_bloco(b)
                if n_gancho > NOVELA_GANCHO_MAX_PALAVRAS:
                    avisos.append(
                        f"gancho de novela com {n_gancho} palavras "
                        f"(limite {NOVELA_GANCHO_MAX_PALAVRAS})"
                    )
            elif not gancho_dentro_do_limite(texto):
                avisos.append(
                    f"gancho com {estimar_duracao_segundos(texto)}s "
                    f"(limite {GANCHO_MAX_SEGUNDOS}s)"
                )
        if not texto.strip():
            avisos.append(f"bloco '{b.get('fase')}' com texto vazio")
        if novela:
            baixo = texto.lower()
            for proibida in PALAVRAS_PROIBIDAS_NOVELA_VALIDACAO:
                if re.search(r"\b" + re.escape(proibida) + r"\b", baixo):
                    avisos.append(
                        f"bloco '{b.get('fase')}': linguagem de investigação "
                        f"na novela ({proibida!r})"
                    )
                    break
    if novela:
        n_palavras = sum(
            _palavras_faladas_bloco(b) for b in blocos if isinstance(b, dict)
        )
        duracao = n_palavras / PALAVRAS_POR_SEGUNDO
        if n_palavras < NOVELA_PALAVRAS_MIN or n_palavras > NOVELA_PALAVRAS_MAX:
            avisos.append(
                f"novela com {n_palavras} palavras faladas "
                f"(alvo {NOVELA_PALAVRAS_MIN}–{NOVELA_PALAVRAS_MAX})"
            )
        if duracao < NOVELA_DURACAO_MIN_SEGUNDOS:
            avisos.append(f"novela curta demais: ~{duracao:.0f}s (mínimo {NOVELA_DURACAO_MIN_SEGUNDOS}s)")
        if duracao > NOVELA_DURACAO_MAX_SEGUNDOS:
            avisos.append(f"novela longa demais: ~{duracao:.0f}s (máximo {NOVELA_DURACAO_MAX_SEGUNDOS}s)")
        cta = next(
            (str(b.get("texto") or "") for b in blocos
             if isinstance(b, dict) and str(b.get("fase") or "").lower() == "cta"),
            "",
        )
        if not re.search(r"PARTE\s*\d+", cta, flags=re.I):
            avisos.append("cta de novela sem 'PARTE N' (saga)")
        if not any(
            isinstance(b, dict) and bool(b.get("falas")) for b in blocos
        ):
            avisos.append("novela sem falas de diálogo")
        return avisos
    duracao = sum(estimar_duracao_segundos(b.get("texto") or b.get("text") or "") for b in blocos if isinstance(b, dict))
    if duracao < SHORT_DURACAO_MIN_SEGUNDOS:
        avisos.append(f"short curto demais: ~{duracao:.0f}s (mínimo {SHORT_DURACAO_MIN_SEGUNDOS}s)")
    if duracao > SHORT_DURACAO_MAX_SEGUNDOS:
        avisos.append(f"short longo demais: ~{duracao:.0f}s (máximo {SHORT_DURACAO_MAX_SEGUNDOS}s)")
    return avisos


def validar_roteiro_longo(sentences: list) -> list[str]:
    """Valida cenas do vídeo longo contra o playbook; devolve avisos."""
    avisos: list[str] = []
    if not sentences:
        return ["roteiro longo sem cenas"]
    for i, s in enumerate(sentences):
        if not isinstance(s, dict):
            continue
        texto = str(s.get("text") or s.get("texto") or "")
        n = len(texto.split())
        if n < LONGO_PALAVRAS_MIN_POR_CENA:
            avisos.append(f"cena {i} curta demais: {n} palavras (mínimo {LONGO_PALAVRAS_MIN_POR_CENA})")
        if n > LONGO_PALAVRAS_MAX_POR_CENA:
            avisos.append(f"cena {i} longa demais: {n} palavras (máximo {LONGO_PALAVRAS_MAX_POR_CENA})")
        if not str(s.get("visual_query") or s.get("busca_visual") or "").strip():
            avisos.append(f"cena {i} sem busca visual")
    return avisos
