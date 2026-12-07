"""Banco de edição — 100% determinístico, sem API e sem IA.

Regras de corte e ritmo do Short viral. O agente de edição NÃO
reescreve o render: ele recebe o plano do vídeo (blocos do roteiro
com falas e duração estimada) e decide ONDE cortar, quanto dura cada
bloco e o ritmo — a montagem (``robots/animacao2d/render.py``) executa
depois, com estes cortes.

Regras do playbook (``robots/agentes/bancos/regras_virais.py``):
Short de novela ~60 s (50–75 s), 160–195 palavras faladas, gancho
com o tema completo (até 20 palavras), CTA só no final.
"""
from __future__ import annotations

# Ritmo por emoção: intervalo entre cortes (segundos) e tipo de corte.
RITMO_POR_EMOCAO: dict[str, dict] = {
    "tensao": {
        "corte_a_cada_seg": 1.5,
        "tipo_corte": "seco",
        "regra": "corte seco e rápido: um corte por fala, sem pausa longa",
    },
    "triste": {
        "corte_a_cada_seg": 3.0,
        "tipo_corte": "suave",
        "regra": "plano mais longo, corte suave; deixa a fala respirar",
    },
    "triunfo": {
        "corte_a_cada_seg": 1.2,
        "tipo_corte": "seco",
        "regra": "corte seco no impacto da revelação; close no rosto",
    },
    "esperanca": {
        "corte_a_cada_seg": 2.5,
        "tipo_corte": "suave",
        "regra": "corte suave, plano aberto para o alívio",
    },
    "drama": {
        "corte_a_cada_seg": 2.0,
        "tipo_corte": "seco",
        "regra": "corte no fim de cada fala; nunca no meio da frase",
    },
    "misterio": {
        "corte_a_cada_seg": 2.0,
        "tipo_corte": "suave",
        "regra": "segura o plano no detalhe; corte só na troca de fala",
    },
    "acao": {
        "corte_a_cada_seg": 1.0,
        "tipo_corte": "seco",
        "regra": "corte rápido, um por ação",
    },
    "calma": {
        "corte_a_cada_seg": 3.5,
        "tipo_corte": "suave",
        "regra": "plano longo, sem pressa",
    },
}

# Emoção de cada fase da novela (a edição segue a emoção do bloco).
EMOCAO_POR_FASE: dict[str, str] = {
    "gancho": "tensao",
    "contexto": "tensao",
    "evidencia_1": "tensao",
    "evidencia_2": "tensao",
    "contraponto": "triste",
    "virada": "triunfo",
    "consequencia": "esperanca",
    "cta": "tensao",
}

# Duração mínima de um bloco (s): abaixo disso o corte não existe.
BLOCO_MIN_SEG = 2.0
# Pausa entre blocos (s): respiro do corte, sem fala por cima.
PAUSA_ENTRE_BLOCOS_SEG = 0.3
# Gancho: plano único, sem corte interno (o gancho não pode quebrar).
GANCHO_SEM_CORTE_INTERNO = True

PALAVRAS_POR_SEGUNDO = 2.5


def emocao_da_fase(fase: str) -> str:
    """Emoção da fase (padrão 'drama' quando desconhecida)."""
    return EMOCAO_POR_FASE.get(str(fase or "").strip().lower(), "drama")


def ritmo_da_emocao(emocao: str) -> dict:
    """Regra de ritmo da emoção (padrão 'drama' quando desconhecida)."""
    ritmo = RITMO_POR_EMOCAO.get(str(emocao or "").strip().lower())
    return dict(ritmo) if ritmo else dict(RITMO_POR_EMOCAO["drama"])


def estimar_duracao_bloco(bloco: dict) -> float:
    """Duração estimada da fala do bloco (palavras / 2,5 pal/s)."""
    falas = bloco.get("falas") or []
    if falas:
        palavras = sum(
            len(str(f.get("fala") or "").split())
            for f in falas if isinstance(f, dict)
        )
    else:
        palavras = len(str(bloco.get("texto") or bloco.get("text") or "").split())
    return round(max(palavras / PALAVRAS_POR_SEGUNDO, BLOCO_MIN_SEG), 1)


def plano_edicao(blocos: list[dict]) -> dict:
    """Calcula os cortes e o ritmo de cada bloco do roteiro.

    Nunca corta no meio de uma fala: cada fala vira um segmento, e o
    corte cai no fim da fala (+ pausa de respiro). O gancho é plano
    único. Devolve {"blocos": [...], "duracao_total_seg": float,
    "n_cortes": int}.
    """
    blocos = [b for b in (blocos or []) if isinstance(b, dict)]
    plano_blocos: list[dict] = []
    tempo = 0.0
    n_cortes = 0
    for indice, bloco in enumerate(blocos):
        fase = str(bloco.get("fase") or f"bloco_{indice}").strip().lower()
        emocao = emocao_da_fase(fase)
        ritmo = ritmo_da_emocao(emocao)
        duracao = estimar_duracao_bloco(bloco)
        inicio = round(tempo, 2)
        fim = round(tempo + duracao, 2)
        # Segmentos: um por fala (o corte cai no fim da fala).
        falas = bloco.get("falas") or []
        segmentos: list[dict] = []
        t_seg = inicio
        if falas:
            for fala in falas:
                if not isinstance(fala, dict):
                    continue
                dur_fala = round(
                    max(
                        len(str(fala.get("fala") or "").split())
                        / PALAVRAS_POR_SEGUNDO,
                        BLOCO_MIN_SEG / 2,
                    ),
                    2,
                )
                segmentos.append({
                    "personagem": fala.get("personagem") or fala.get("personagem_slug") or "",
                    "inicio_seg": round(t_seg, 2),
                    "fim_seg": round(t_seg + dur_fala, 2),
                    "corte_no_fim": True,
                })
                t_seg += dur_fala
            # Ajusta o último segmento para fechar no fim do bloco.
            if segmentos:
                segmentos[-1]["fim_seg"] = fim
        else:
            segmentos.append({
                "personagem": "",
                "inicio_seg": inicio,
                "fim_seg": fim,
                "corte_no_fim": True,
            })
        # Cortes do bloco: um por segmento (menos o último, que é o
        # corte de saída para o próximo bloco) — o gancho não tem
        # corte interno.
        cortes_bloco = max(0, len(segmentos) - 1)
        if fase == "gancho" and GANCHO_SEM_CORTE_INTERNO:
            cortes_bloco = 0
        n_cortes += cortes_bloco
        plano_blocos.append({
            "fase": fase,
            "indice": indice,
            "inicio_seg": inicio,
            "fim_seg": fim,
            "duracao_seg": duracao,
            "emocao": emocao,
            "ritmo": ritmo,
            "segmentos": segmentos,
            "n_cortes_internos": cortes_bloco,
            "transicao_saida": (
                "corte seco" if ritmo["tipo_corte"] == "seco" else "fusão curta"
            ),
        })
        tempo = fim + PAUSA_ENTRE_BLOCOS_SEG
    duracao_total = round(max(0.0, tempo - PAUSA_ENTRE_BLOCOS_SEG), 1)
    return {
        "blocos": plano_blocos,
        "duracao_total_seg": duracao_total,
        "n_cortes": n_cortes,
        "pausa_entre_blocos_seg": PAUSA_ENTRE_BLOCOS_SEG,
    }


def validar_plano_edicao(plano: dict, tipo: str = "novela") -> list[str]:
    """Valida o plano de edição contra o playbook; devolve problemas."""
    problemas: list[str] = []
    blocos = (plano or {}).get("blocos") or []
    if not blocos:
        return ["plano de edição sem blocos"]
    duracao = float((plano or {}).get("duracao_total_seg") or 0)
    if tipo == "novela":
        if duracao < 50:
            problemas.append(
                f"novela curta demais: {duracao}s (mínimo 50s)"
            )
        if duracao > 75:
            problemas.append(
                f"novela longa demais: {duracao}s (máximo 75s)"
            )
    else:
        if duracao < 85:
            problemas.append(f"short curto demais: {duracao}s (mínimo 85s)")
        if duracao > 120:
            problemas.append(f"short longo demais: {duracao}s (máximo 120s)")
    fases = [str(b.get("fase") or "") for b in blocos]
    if fases and fases[0] != "gancho":
        problemas.append("primeiro bloco não é o gancho")
    if fases and fases[-1] != "cta":
        problemas.append("último bloco não é o CTA")
    for bloco in blocos:
        if float(bloco.get("duracao_seg") or 0) < BLOCO_MIN_SEG:
            problemas.append(
                f"bloco {bloco.get('fase')} com {bloco.get('duracao_seg')}s "
                f"(mínimo {BLOCO_MIN_SEG}s)"
            )
        for seg in bloco.get("segmentos") or []:
            if float(seg.get("fim_seg") or 0) <= float(seg.get("inicio_seg") or 0):
                problemas.append(
                    f"segmento inválido no bloco {bloco.get('fase')}: "
                    "fim <= início"
                )
    return problemas


__all__ = [
    "RITMO_POR_EMOCAO",
    "EMOCAO_POR_FASE",
    "BLOCO_MIN_SEG",
    "PAUSA_ENTRE_BLOCOS_SEG",
    "GANCHO_SEM_CORTE_INTERNO",
    "PALAVRAS_POR_SEGUNDO",
    "emocao_da_fase",
    "ritmo_da_emocao",
    "estimar_duracao_bloco",
    "plano_edicao",
    "validar_plano_edicao",
]
