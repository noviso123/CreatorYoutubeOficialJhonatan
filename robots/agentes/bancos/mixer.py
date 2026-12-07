"""Banco do mixer — 100% determinístico, sem API e sem IA.

A mixagem final: volumes de voz/trilha/SFX por trecho, alvo de
loudness e o que fica por cima. Em cima da TRAVA DE ÁUDIO que já
existe (``robots/agentes/bancos/musica.py`` / ``mega_catalogo``):
PICO_SFX 0.95, PICO_TRILHA 0.82 — o mixer NUNCA muda um pico, só
decide o volume de cada camada em cada trecho.

Prioridade fixa (quem fica por cima): voz > SFX > trilha > ambiente.
Quando há fala, a trilha ABAIXA (ducking); quando não há fala, a
trilha sobe. O alvo de loudness é o do YouTube Shorts.
"""
from __future__ import annotations

# Trava de áudio (valores fixos — nunca alterados pelo mixer).
PICO_VOZ = 0.95
PICO_SFX = 0.95
PICO_TRILHA = 0.82
VOLUME_VOZ = 1.0
VOLUME_SFX = 1.0
VOLUME_TRILHA_MIX = 0.45
VOLUME_AMBIENTE = 0.3

# Ducking: trilha com fala por cima / sem fala por cima.
VOLUME_TRILHA_COM_FALA = 0.25
VOLUME_TRILHA_SEM_FALA = 0.45

# Alvo de loudness do YouTube Shorts (LUFS integrados) e teto de pico.
ALVO_LOUDNESS_LUFS = -14.0
TETO_PICO_TRUE_PEAK_DBTP = -1.0

# Prioridade das camadas (1 = fica por cima de tudo).
PRIORIDADE_CAMADAS = {
    "voz": 1,
    "sfx": 2,
    "trilha": 3,
    "ambiente": 4,
}


def volume_trilha(com_fala: bool) -> float:
    """Volume da trilha no trecho: abaixa com fala (ducking)."""
    return VOLUME_TRILHA_COM_FALA if com_fala else VOLUME_TRILHA_SEM_FALA


def plano_mixagem(plano_musica: dict, falas: list[dict],
                  duracao_total_seg: float) -> dict:
    """Monta a mixagem final por trecho.

    ``plano_musica``: saída do agente de música (``plano_mix`` com
    trilha/SFX/ambiente). ``falas``: [{inicio_seg, fim_seg,
    personagem}] — os trechos de fala (vindos do plano de edição).
    ``duracao_total_seg``: duração do vídeo.

    Devolve {"trechos": [...], "alvo_loudness_lufs": -14.0,
    "teto_pico_dbtp": -1.0, "picos": {...}} — um trecho por fala e um
    por intervalo sem fala, cada um com os volumes das 4 camadas.
    """
    duracao_total = max(float(duracao_total_seg or 0), 0.0)
    falas_ord = sorted(
        (f for f in (falas or []) if isinstance(f, dict)),
        key=lambda f: float(f.get("inicio_seg") or 0),
    )
    plano_mix = (plano_musica or {}).get("plano_mix") or {}
    trilha_base = plano_mix.get("trilha") or {}
    sfx_base = plano_mix.get("sfx") or []
    ambiente_base = plano_mix.get("ambiente")

    # SFX por instante (para saber qual SFX cai em cada trecho).
    sfx_por_trecho: list[dict] = []
    for item in sfx_base:
        if not isinstance(item, dict):
            continue
        sfx_por_trecho.append({
            "sfx_id": item.get("sfx_id"),
            "instante_seg": float(item.get("instante_seg") or 0),
            "volume": VOLUME_SFX,
            "pico": PICO_SFX,
        })

    # Fronteiras: início/fim de cada fala + início/fim do vídeo.
    fronteiras: list[float] = [0.0, duracao_total]
    for fala in falas_ord:
        fronteiras.append(float(fala.get("inicio_seg") or 0))
        fronteiras.append(float(fala.get("fim_seg") or 0))
    fronteiras = sorted({round(f, 3) for f in fronteiras if 0 <= f <= duracao_total})
    if not fronteiras:
        fronteiras = [0.0, duracao_total]

    trechos: list[dict] = []
    for inicio, fim in zip(fronteiras, fronteiras[1:]):
        if fim - inicio < 0.05:
            continue
        fala_no_trecho = next(
            (
                f for f in falas_ord
                if float(f.get("inicio_seg") or 0) <= inicio + 0.01
                and float(f.get("fim_seg") or 0) >= fim - 0.01
            ),
            None,
        )
        com_fala = fala_no_trecho is not None
        sfx_no_trecho = [
            s for s in sfx_por_trecho
            if inicio <= s["instante_seg"] < fim
        ]
        trechos.append({
            "inicio_seg": round(inicio, 2),
            "fim_seg": round(fim, 2),
            "com_fala": com_fala,
            "personagem": (
                str(fala_no_trecho.get("personagem") or "")
                if fala_no_trecho else ""
            ),
            "voz": {
                "volume": VOLUME_VOZ if com_fala else 0.0,
                "pico": PICO_VOZ,
                "prioridade": PRIORIDADE_CAMADAS["voz"],
            },
            "trilha": {
                "id": trilha_base.get("id"),
                "volume": volume_trilha(com_fala),
                "pico": PICO_TRILHA,
                "prioridade": PRIORIDADE_CAMADAS["trilha"],
            },
            "sfx": [
                {**s, "prioridade": PRIORIDADE_CAMADAS["sfx"]}
                for s in sfx_no_trecho
            ],
            "ambiente": (
                {
                    "id": ambiente_base.get("id"),
                    "volume": VOLUME_AMBIENTE,
                    "prioridade": PRIORIDADE_CAMADAS["ambiente"],
                }
                if ambiente_base else None
            ),
        })
    return {
        "trechos": trechos,
        "n_trechos": len(trechos),
        "duracao_total_seg": duracao_total,
        "alvo_loudness_lufs": ALVO_LOUDNESS_LUFS,
        "teto_pico_dbtp": TETO_PICO_TRUE_PEAK_DBTP,
        "picos": {
            "voz": PICO_VOZ,
            "sfx": PICO_SFX,
            "trilha": PICO_TRILHA,
        },
        "prioridade_camadas": dict(PRIORIDADE_CAMADAS),
        "regra_ducking": (
            "trilha a 0.25 com fala por cima, 0.45 sem fala; "
            "voz sempre 1.0 por cima de tudo"
        ),
    }


def validar_mixagem(plano: dict) -> list[str]:
    """Valida o plano de mixagem; devolve a lista de problemas."""
    problemas: list[str] = []
    trechos = (plano or {}).get("trechos") or []
    if not trechos:
        return ["plano de mixagem sem trechos"]
    picos = (plano or {}).get("picos") or {}
    if float(picos.get("voz") or 0) > PICO_VOZ:
        problemas.append(f"pico da voz acima da trava: {picos.get('voz')}")
    if float(picos.get("sfx") or 0) > PICO_SFX:
        problemas.append(f"pico do SFX acima da trava: {picos.get('sfx')}")
    if float(picos.get("trilha") or 0) > PICO_TRILHA:
        problemas.append(
            f"pico da trilha acima da trava: {picos.get('trilha')}"
        )
    for trecho in trechos:
        voz = (trecho.get("voz") or {}).get("volume", 0)
        trilha = (trecho.get("trilha") or {}).get("volume", 0)
        if trecho.get("com_fala"):
            if float(voz) != VOLUME_VOZ:
                problemas.append(
                    f"trecho {trecho.get('inicio_seg')}s com fala e voz "
                    f"!= {VOLUME_VOZ}"
                )
            if float(trilha) != VOLUME_TRILHA_COM_FALA:
                problemas.append(
                    f"trecho {trecho.get('inicio_seg')}s com fala e trilha "
                    f"!= {VOLUME_TRILHA_COM_FALA} (ducking)"
                )
        else:
            if float(voz) != 0.0:
                problemas.append(
                    f"trecho {trecho.get('inicio_seg')}s sem fala e voz "
                    "ligada"
                )
        if float(trilha) > VOLUME_TRILHA_SEM_FALA:
            problemas.append(
                f"trecho {trecho.get('inicio_seg')}s com trilha acima de "
                f"{VOLUME_TRILHA_SEM_FALA}"
            )
        for sfx in trecho.get("sfx") or []:
            if float(sfx.get("volume") or 0) != VOLUME_SFX:
                problemas.append(
                    f"SFX {sfx.get('sfx_id')} com volume "
                    f"!= {VOLUME_SFX}"
                )
    return problemas


__all__ = [
    "PICO_VOZ",
    "PICO_SFX",
    "PICO_TRILHA",
    "VOLUME_VOZ",
    "VOLUME_SFX",
    "VOLUME_TRILHA_MIX",
    "VOLUME_AMBIENTE",
    "VOLUME_TRILHA_COM_FALA",
    "VOLUME_TRILHA_SEM_FALA",
    "ALVO_LOUDNESS_LUFS",
    "TETO_PICO_TRUE_PEAK_DBTP",
    "PRIORIDADE_CAMADAS",
    "volume_trilha",
    "plano_mixagem",
    "validar_mixagem",
]
