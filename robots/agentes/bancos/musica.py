"""Banco de seleção de trilhas/música/SFX — 100% determinístico, sem API e sem IA.

Mapeia emoção -> trilhas do catálogo, evento da cena -> SFX do catálogo e
clima -> ambiente, tudo por ID EXATO de ``robots/mega_catalogo_audiovisual.py``.
Nenhuma substituição por ID "parecido": ID inexistente falha (ValueError no
catálogo; erro com motivo aqui) e quem chama avisa.

A seleção é determinística: para a mesma emoção e a mesma lista de IDs já
usados na produção, sai sempre a mesma trilha (primeiro ID livre da lista
ordenada, que é a ordem de preferência curada). A rotação anti-repetição
não inventa nada — só pula os IDs já usados na mesma produção.

Intensidade por trecho (banco ``INTENSIDADE_POR_TRECHO``): ganho por trecho
da cena aplicado por ``gerar_trilha_monetizavel_procedural(...,
variacao_intensidade=True)`` — início 0.75 / desenvolvimento 1.00 /
clímax 1.00 / desfecho 0.85, com rampas de 1 compasso. Sem o flag, a
trilha sai byte-idêntica à de antes.
"""
from __future__ import annotations

import unicodedata

try:
    from ...mega_catalogo_audiovisual import (
        CATALOGO_AMBIENTES_52,
        CATALOGO_SFX_55,
        CATALOGO_TRILHAS_52,
    )
except Exception:  # pragma: no cover - outro layout de import
    try:
        from robots.mega_catalogo_audiovisual import (  # type: ignore
            CATALOGO_AMBIENTES_52,
            CATALOGO_SFX_55,
            CATALOGO_TRILHAS_52,
        )
    except Exception:
        from mega_catalogo_audiovisual import (  # type: ignore
            CATALOGO_AMBIENTES_52,
            CATALOGO_SFX_55,
            CATALOGO_TRILHAS_52,
        )

# ---------------------------------------------------------------------------
# Emoções canônicas e sinônimos (entrada do roteiro -> emoção do banco)
# ---------------------------------------------------------------------------

EMOCOES = (
    "tensao",
    "triste",
    "triunfo",
    "esperanca",
    "drama",
    "misterio",
    "acao",
    "calma",
    "maravilha",
    "diversao",
)

SINONIMOS_EMOCAO: dict[str, str] = {
    # tensão / suspense
    "tensao": "tensao", "tensão": "tensao", "suspense": "tensao",
    "conflito": "tensao", "confronto": "tensao", "ameaca": "tensao",
    "ameaça": "tensao", "pressao": "tensao", "pressão": "tensao",
    "medo": "tensao", "panico": "tensao", "pânico": "tensao",
    "humilhacao": "tensao", "humilhação": "tensao",
    # tristeza
    "triste": "triste", "tristeza": "triste", "dor": "triste",
    "luto": "triste", "choro": "triste", "melancolia": "triste",
    "sofrimento": "triste", "perda": "triste",
    # triunfo / vingança / volta por cima
    "triunfo": "triunfo", "vitoria": "triunfo", "vitória": "triunfo",
    "vinganca": "triunfo", "vingança": "triunfo", "retorno": "triunfo",
    "volta por cima": "triunfo", "justica": "triunfo", "justiça": "triunfo",
    "vence": "triunfo", "vencedor": "triunfo",
    # esperança / revelação
    "esperanca": "esperanca", "esperança": "esperanca",
    "revelacao": "esperanca", "revelação": "esperanca",
    "redencao": "esperanca", "redenção": "esperanca",
    "novo comeco": "esperanca", "novo começo": "esperanca",
    "amanhecer": "esperanca", "verdade": "esperanca",
    # drama
    "drama": "drama", "dramatico": "drama", "dramático": "drama",
    "familia": "drama", "família": "drama",
    # mistério
    "misterio": "misterio", "mistério": "misterio", "segredo": "misterio",
    "investigacao": "misterio", "investigação": "misterio",
    "enigma": "misterio", "oculto": "misterio",
    # ação
    "acao": "acao", "ação": "acao", "fuga": "acao",
    "perseguicao": "acao", "perseguição": "acao", "tiroteio": "acao",
    "emboscada": "acao",
    # calma / intimista
    "calma": "calma", "calmo": "calma", "intimista": "calma",
    "intimo": "calma", "íntimo": "calma", "reflexao": "calma",
    "reflexão": "calma", "romance": "calma", "ternura": "calma",
    # maravilha / descoberta
    "maravilha": "maravilha", "encanto": "maravilha",
    "descoberta": "maravilha", "surpresa": "maravilha",
    "deslumbramento": "maravilha",
    # diversão / glamour
    "diversao": "diversao", "diversão": "diversao", "festa": "diversao",
    "glamour": "diversao", "luxo": "diversao", "ostentacao": "diversao",
    "ostentação": "diversao",
}

# Moods do catálogo que cada emoção aceita (checagem emoção x trilha).
MOODS_POR_EMOCAO: dict[str, tuple[str, ...]] = {
    "tensao": ("tension", "dark", "drama"),
    "triste": ("sad",),
    "triunfo": ("triumph", "epic"),
    "esperanca": ("hopeful", "triumph", "wonder"),
    "drama": ("drama", "epic", "sad"),
    "misterio": ("mystery", "dark"),
    "acao": ("action",),
    "calma": ("calm",),
    "maravilha": ("wonder", "hopeful"),
    "diversao": ("playful", "calm"),
}

# ---------------------------------------------------------------------------
# Trilhas por emoção — ordem = preferência curada (primeiro = melhor ajuste)
# ---------------------------------------------------------------------------

TRILHAS_POR_EMOCAO: dict[str, list[str]] = {
    "tensao": [
        "trilha_02_confronto_bilionario",
        "trilha_35_confronto_no_elevador",
        "trilha_04_traicao_familiar",
        "trilha_07_clube_dos_poderosos",
        "trilha_33_jogo_de_mentiras",
        "trilha_37_a_segunda_esposa",
        "trilha_41_traicao_corporativa",
        "trilha_30_leilao_de_joias",
    ],
    "triste": [
        "trilha_11_filho_perdido",
        "trilha_13_hospital_vida_por_fio",
        "trilha_15_dna_da_dor",
        "trilha_12_divorcio_amargo",
        "trilha_14_promessa_quebrada",
        "trilha_34_descoberta_do_bastardo",
        "trilha_44_mae_biologica_reaparece",
        "trilha_50_adeus_definitivo",
    ],
    "triunfo": [
        "trilha_16_a_herdeira_retorna",
        "trilha_19_justica_feita",
        "trilha_40_herdeiro_humilhado_vence",
        "trilha_51_reino_reconquistado",
        "trilha_47_vinganca_do_rejeitado",
        "trilha_17_comprando_o_ex_marido",
    ],
    "esperanca": [
        "trilha_18_humilhacao_vingada",
        "trilha_39_revelacao_do_comoma",
        "trilha_16_a_herdeira_retorna",
        "trilha_19_justica_feita",
    ],
    "drama": [
        "trilha_49_confronto_na_sala_de_estar",
        "trilha_36_vinganca_vestida_de_noiva",
        "trilha_46_fim_da_farsa",
        "trilha_10_queda_do_imperio",
        "trilha_20_o_novo_ceo",
    ],
    "misterio": [
        "trilha_01_heranca_sombria",
        "trilha_05_investigacao_noturna",
        "trilha_09_segredo_de_estado",
        "trilha_32_o_testamento_revelado",
        "trilha_42_o_falso_exame",
        "trilha_48_testemunha_chave",
        "trilha_52_gancho_final_cliffhanger",
    ],
    "acao": [
        "trilha_21_fuga_no_heliporto",
        "trilha_23_perseguicao_na_rodovia",
        "trilha_25_golpe_fatal",
        "trilha_24_invasao_ao_cofre",
        "trilha_22_tiroteio_no_galpao",
        "trilha_45_o_acidente_planejado",
        "trilha_08_relogio_do_apocalipse",
    ],
    "calma": [
        "trilha_26_festa_em_monaco",
        "trilha_43_casamento_de_fachada",
    ],
    "maravilha": [
        "trilha_27_iate_em_dubai",
        "trilha_39_revelacao_do_comoma",
        "trilha_29_cobertura_em_manhattan",
    ],
    "diversao": [
        "trilha_28_desfile_de_paris",
        "trilha_26_festa_em_monaco",
    ],
}

# ---------------------------------------------------------------------------
# SFX por evento da cena — palavra-chave -> (id principal, [alternativas])
# ---------------------------------------------------------------------------

SFX_POR_EVENTO: dict[str, tuple[str, list[str]]] = {
    # Balde e água (piloto drama — o balde da Luna cai no chão)
    "balde cai": ("balde_agua_impacto", ["balde_caindo", "agua_espalhando"]),
    "balde com agua": ("balde_agua_impacto", ["balde_caindo", "agua_espalhando"]),
    "balde cheio": ("balde_agua_impacto", ["balde_caindo", "agua_espalhando"]),
    "balde": ("balde_caindo", ["balde_agua_impacto", "agua_espalhando"]),
    "balde vazio": ("balde_caindo", ["balde_agua_impacto"]),
    "agua espalha": ("agua_espalhando", ["balde_agua_impacto"]),
    "agua": ("agua_espalhando", ["balde_agua_impacto"]),
    "splash": ("agua_espalhando", ["balde_agua_impacto"]),
    # Portas e objetos
    "porta bate": ("porta_batendo_violenta", ["porta_pesada_cofre"]),
    "porta": ("porta_batendo_violenta", ["porta_pesada_cofre"]),
    "vidro quebra": ("vidro_quebrando_choque", []),
    "vidro": ("vidro_quebrando_choque", []),
    "tapa": ("tapa_confronto", ["batida_mesa_acusacao"]),
    "bofetada": ("tapa_confronto", ["batida_mesa_acusacao"]),
    "mesa": ("batida_mesa_acusacao", ["documento_caindo_mesa"]),
    "batida na mesa": ("batida_mesa_acusacao", []),
    "documento cai": ("documento_caindo_mesa", []),
    "papel rasga": ("papel_rasgando_contrato", ["papel_folheando_rapido"]),
    "papel": ("papel_folheando_rapido", ["papel_rasgando_contrato"]),
    "carimbo": ("carimbo_cartorio_oficial", []),
    "caneta": ("caneta_assinando_cheque", []),
    "assinatura": ("caneta_assinando_cheque", []),
    "envelope": ("envelope_abrindo_lacre", []),
    "chave": ("chave_fechadura_segredo", []),
    "fechadura": ("chave_fechadura_segredo", []),
    "gaveta": ("gaveta_abrindo_misterio", []),
    "maleta": ("maleta_dinheiro_fechando", []),
    "moedas": ("moedas_tilintando_ouro", ["contador_milhao_atingido"]),
    "contador": ("contador_numeros_subindo", ["contador_milhao_atingido"]),
    "copo": ("copo_uísque_gelo", []),
    "isqueiro": ("isqueiro_acendendo_charuto", []),
    # Corpo e emoção
    "batimento": ("batimento_cardiaco_panico", []),
    "coracao": ("batimento_cardiaco_panico", []),
    "respiracao": ("respiracao_ofegante_medo", []),
    "engole": ("engolir_seco_nervoso", []),
    "suspiro": ("suspiro_alivio_final", []),
    "alivio": ("suspiro_alivio_final", []),
    "passos pesados": ("passos_pesados_aproximando", ["passos_salto_marmore"]),
    "passos": ("passos_salto_marmore", ["passos_pesados_aproximando"]),
    "salto": ("passos_salto_marmore", []),
    # Sons externos / casa
    "telefone": ("telefone_tocando_urgente", ["celular_notificacao_bomba"]),
    "celular toca": ("telefone_tocando_urgente", []),
    "notificacao": ("celular_notificacao_bomba", ["mensagem_vazada_alerta"]),
    "mensagem": ("mensagem_vazada_alerta", ["celular_notificacao_bomba"]),
    "campainha": ("campainha_mansao_inesperada", ["elevador_chegando_ding"]),
    "sino": ("sino_tribunal_martelo", ["campainha_mansao_inesperada"]),
    "martelo": ("sino_tribunal_martelo", []),
    "relogio": ("relogio_tique_taque_pressao", ["relogio_digital_bip"]),
    "chuva": ("chuva_janela_gota", ["raio_trovao_distante"]),
    "gota": ("chuva_janela_gota", []),
    "trovao": ("raio_trovao_distante", ["chuva_janela_gota"]),
    "elevador": ("elevador_chegando_ding", ["porta_elevador_abrindo"]),
    "carro": ("freio_carro_cantando", ["batida_carro_distante"]),
    "freio": ("freio_carro_cantando", []),
    "batida de carro": ("batida_carro_distante", ["freio_carro_cantando"]),
    "aplausos": ("aplausos_ironicos_concorrente", []),
    "alarme": ("alarme_biometrico_negado", ["tranca_biometrica_acesso"]),
    "scanner": ("scanner_documento_laser", []),
    "teclado": ("computador_teclado_hacker", []),
    # Transições / drama sonoro
    "impacto": ("impacto_grave_cinema", ["impacto_revelacao"]),
    "revelacao": ("impacto_revelacao", ["impacto_grave_cinema", "stinger_choque_orquestral"]),
    "stinger": ("stinger_choque_orquestral", ["impacto_revelacao"]),
    "choque": ("stinger_choque_orquestral", ["impacto_grave_cinema"]),
    "whoosh": ("whoosh_corte_rapido", ["whoosh_dramatico_reverso", "whoosh_subgrave_transicao"]),
    "corte": ("whoosh_corte_rapido", ["whoosh_dramatico_reverso"]),
    "riser": ("riser_tensao_pre_climax", ["zoom_in_dramatico_riser"]),
    "climax": ("riser_tensao_pre_climax", ["zoom_in_dramatico_riser"]),
    "glitch": ("glitch_audio_revelacao", []),
    "flash": ("flash_camera_fotografo", []),
    "foto": ("flash_camera_fotografo", []),
    "violino": ("violino_estridente_suspense", ["riser_tensao_pre_climax"]),
    "drone": ("grave_drone_queda_poder", ["riser_tensao_pre_climax"]),
}

# ---------------------------------------------------------------------------
# Ambientes por clima
# ---------------------------------------------------------------------------

AMBIENTES_POR_CLIMA: dict[str, str] = {
    "tenso": "amb_mansao_silencio_tenso",
    "intimista": "amb_mansao_lareira_crepitante",
    "conspiratorio": "amb_jantar_alta_sociedade",
    "misterio": "amb_adega_subterranea",
    "revelacao": "amb_biblioteca_antiga",
    "drama": "amb_quarto_casal_desconfianca",
    "suspense": "amb_jardim_mansao_madrugada",
    "poder": "amb_escritorio_ceo_madrugada",
    "guerra corporativa": "amb_sala_reuniao_conselho",
    "confronto": "amb_sala_reuniao_conselho",
    "segredo": "amb_banco_investimentos_sala_cofre",
    "juridico": "amb_cartorio_advocacia",
    "solidao": "amb_andar_corporativo_vazio",
    "ascensao": "amb_elevador_panoramico_subindo",
    "perigo": "amb_galpao_abandonado_chuva",
    "emboscada": "amb_estacionamento_subsolo_noturno",
    "fuga": "amb_lancha_fuga_rio",
    "pressao": "amb_sala_interrogatorio_policia",
    "vida ou morte": "amb_hospital_uti_cardiaco",
    "verdade": "amb_laboratorio_exame_dna",
    "luto": "amb_sala_espera_hospital_familia",
    "triste": "amb_sala_espera_hospital_familia",
    "sentenca": "amb_tribunal_justica_juri",
    "mascaras": "amb_coquetel_beneficente_luzes",
    "recomeco": "amb_cemiterio_chuva_velorio",
    "origens": "amb_fazenda_haras_luxo",
    "raiva": "amb_cobertura_duplex_tempestade",
    "vigilancia": "amb_sala_seguranca_cameras_cftv",
    "denuncia": "amb_delegacia_noite_movimento",
    "traicao": "amb_quarto_hotel_encontro_secreto",
    "decisao": "amb_varanda_frente_mar_reflexao",
    "urgencia": "amb_heliponto_vento_forte",
    "heranca": "amb_sala_leitura_testamento",
    "ostentacao": "amb_garagem_mansao_colecao",
    "acordo": "amb_restaurante_fechado_conversa",
    "vinganca": "amb_passarela_desfile_moda",
    "falencia": "amb_cassino_clandestino_fichas",
    "ultimato": "amb_torre_relogio_badalada",
    "novo dia": "amb_cobertura_nascer_sol",
    "esperanca": "amb_cobertura_nascer_sol",
    "filho": "amb_quarto_bebe_vazio",
    "flagrante": "amb_cozinha_mansao_madrugada",
    "angustia": "amb_sala_espera_dna_resultado",
    "testemunha": "amb_quarto_empregada_escuta",
    "descoberta": "amb_sotao_mansao_baus",
}

# Ganho por trecho da cena (fração da duração) — ver _envelope_intensidade.
INTENSIDADE_POR_TRECHO: dict[str, float] = {
    "inicio": 0.75,
    "desenvolvimento": 1.00,
    "climax": 1.00,
    "desfecho": 0.85,
}

# Níveis de mix fixos (trava de áudio — iguais aos do catálogo).
PICO_SFX = 0.95
PICO_TRILHA = 0.82
# Ganho da trilha de fundo no mix final (mesmo valor que a montagem já
# usa hoje para a cama de tensão em fabrica_novela_2d.py).
VOLUME_TRILHA_MIX = 0.45
VOLUME_SFX_MIX = 1.0


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def _sem_acento(texto: str) -> str:
    """Minúsculas, sem acento, espaços normalizados (para casar chaves)."""
    s = unicodedata.normalize("NFD", str(texto or "").strip().lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.split())


def _trilhas_por_id() -> dict[str, dict]:
    return {t["id"]: t for t in CATALOGO_TRILHAS_52}


def _ambientes_por_id() -> dict[str, dict]:
    return {a["id"]: a for a in CATALOGO_AMBIENTES_52}


# ---------------------------------------------------------------------------
# Resolução exata (trava de áudio — nunca substitui por ID parecido)
# ---------------------------------------------------------------------------

def trilha_existe(trilha_id: str) -> bool:
    return str(trilha_id) in _trilhas_por_id()


def sfx_existe(sfx_id: str) -> bool:
    return str(sfx_id) in CATALOGO_SFX_55


def ambiente_existe(ambiente_id: str) -> bool:
    return str(ambiente_id) in _ambientes_por_id()


def resolver_trilha_exata(trilha_id: str) -> tuple[dict | None, str]:
    """Resolve a trilha pelo ID exato; (None, motivo) se não existir."""
    tid = str(trilha_id or "").strip()
    cfg = _trilhas_por_id().get(tid)
    if cfg is None:
        return None, (
            f"trilha desconhecida: {tid!r} — não existe em CATALOGO_TRILHAS_52. "
            "Trava de áudio: nenhuma substituição por trilha parecida."
        )
    return dict(cfg), ""


def resolver_sfx_exato(sfx_id: str) -> tuple[dict | None, str]:
    """Resolve o SFX pelo ID exato; (None, motivo) se não existir."""
    sid = str(sfx_id or "").strip()
    cfg = CATALOGO_SFX_55.get(sid)
    if cfg is None:
        return None, (
            f"SFX desconhecido: {sid!r} — não existe em CATALOGO_SFX_55. "
            "Trava de áudio: nenhuma substituição por SFX parecido."
        )
    return {"id": sid, **dict(cfg)}, ""


# ---------------------------------------------------------------------------
# Seleção por emoção / evento / clima
# ---------------------------------------------------------------------------

def normalizar_emocao(emocao: str) -> str:
    """Normaliza a emoção do roteiro para a emoção canônica (ou '')."""
    chave = _sem_acento(emocao)
    if chave in EMOCOES:
        return chave
    return SINONIMOS_EMOCAO.get(chave, SINONIMOS_EMOCAO.get(str(emocao or "").strip().lower(), ""))


def listar_emocoes() -> list[str]:
    return list(EMOCOES)


def listar_eventos() -> list[str]:
    return sorted(SFX_POR_EVENTO.keys())


def escolher_trilha(emocao: str, usados: tuple[str, ...] | list[str] = ()) -> tuple[dict | None, str]:
    """Escolhe a trilha da emoção: primeiro ID livre da lista curada.

    ``usados`` = IDs já usados na produção (anti-repetição: pula os
    usados e pega o próximo; se todos estiverem usados, volta ao
    primeiro — repetir é melhor que falhar, e a repetição é avisada
    no motivo). Emoção desconhecida -> (None, motivo).
    """
    canonica = normalizar_emocao(emocao)
    if not canonica:
        return None, (
            f"emoção desconhecida: {emocao!r}. Emoções válidas: "
            + ", ".join(EMOCOES)
        )
    usados_set = set(usados or ())
    lista = TRILHAS_POR_EMOCAO.get(canonica, [])
    for tid in lista:
        if tid not in usados_set:
            cfg, _ = resolver_trilha_exata(tid)
            return cfg, f"emoção {canonica} -> {tid} (1ª livre da lista curada)"
    if lista:
        cfg, _ = resolver_trilha_exata(lista[0])
        return cfg, (
            f"emoção {canonica} -> {lista[0]} (todas as trilhas da emoção "
            "já foram usadas nesta produção; repetição avisada)"
        )
    return None, f"emoção {canonica} sem trilhas mapeadas"


def sfx_para_evento(evento: str) -> tuple[dict | None, str]:
    """Resolve o SFX do evento da cena (casamento por palavra-chave).

    Casa a palavra-chave mais longa contida no texto do evento
    ("o balde cai no chão" casa "balde cai", não "balde"). Sem
    casamento -> (None, motivo com os eventos válidos).
    """
    texto = _sem_acento(evento)
    if not texto:
        return None, "evento vazio — informe o que acontece na cena (ex.: 'balde cai')"
    melhor: str | None = None
    for chave in SFX_POR_EVENTO:
        if _sem_acento(chave) in texto:
            if melhor is None or len(chave) > len(melhor):
                melhor = chave
    if melhor is None:
        return None, (
            f"evento sem SFX mapeado: {evento!r}. Eventos válidos: "
            + ", ".join(sorted(SFX_POR_EVENTO.keys()))
        )
    sfx_id, _alternativas = SFX_POR_EVENTO[melhor]
    cfg, motivo = resolver_sfx_exato(sfx_id)
    if cfg is None:
        return None, motivo
    return cfg, f"evento {evento!r} -> {sfx_id} (casou '{melhor}')"


def alternativas_sfx(evento: str) -> list[str]:
    """IDs alternativos do mesmo evento (para repetir o evento sem repetir o som)."""
    texto = _sem_acento(evento)
    melhor: str | None = None
    for chave in SFX_POR_EVENTO:
        if _sem_acento(chave) in texto:
            if melhor is None or len(chave) > len(melhor):
                melhor = chave
    if melhor is None:
        return []
    return list(SFX_POR_EVENTO[melhor][1])


def escolher_ambiente(clima: str) -> tuple[dict | None, str]:
    """Escolhe o ambiente do clima; (None, motivo) sem casamento."""
    texto = _sem_acento(clima)
    if not texto:
        return None, "clima vazio"
    for chave, amb_id in AMBIENTES_POR_CLIMA.items():
        if _sem_acento(chave) in texto or texto in _sem_acento(chave):
            cfg = _ambientes_por_id().get(amb_id)
            if cfg is not None:
                return dict(cfg), f"clima {clima!r} -> {amb_id} (casou '{chave}')"
    return None, (
        f"clima sem ambiente mapeado: {clima!r}. Climas válidos: "
        + ", ".join(sorted(AMBIENTES_POR_CLIMA.keys()))
    )


def validar_mood_trilha(trilha_id: str, emocao: str) -> tuple[bool, str]:
    """Confere se o mood da trilha bate com a emoção da cena."""
    cfg, motivo = resolver_trilha_exata(trilha_id)
    if cfg is None:
        return False, motivo
    canonica = normalizar_emocao(emocao)
    if not canonica:
        return False, f"emoção desconhecida: {emocao!r}"
    moods = MOODS_POR_EMOCAO.get(canonica, ())
    ok = str(cfg.get("mood") or "") in moods
    return ok, (
        f"trilha {trilha_id} (mood {cfg.get('mood')}) "
        f"{'bate' if ok else 'NÃO bate'} com a emoção {canonica} "
        f"(moods aceitos: {', '.join(moods)})"
    )


# ---------------------------------------------------------------------------
# Validação do banco contra o catálogo (falha rápido se o banco divergir)
# ---------------------------------------------------------------------------

def validar_banco() -> list[str]:
    """Lista problemas do banco contra o catálogo (vazia = banco íntegro)."""
    problemas: list[str] = []
    for emocao, ids in TRILHAS_POR_EMOCAO.items():
        if emocao not in EMOCOES:
            problemas.append(f"emoção fora da lista canônica: {emocao!r}")
        for tid in ids:
            cfg, motivo = resolver_trilha_exata(tid)
            if cfg is None:
                problemas.append(motivo)
            else:
                ok, detalhe = validar_mood_trilha(tid, emocao)
                if not ok:
                    problemas.append(f"mood divergente: {detalhe}")
    for evento, (sfx_id, alts) in SFX_POR_EVENTO.items():
        for sid in [sfx_id, *alts]:
            if not sfx_existe(sid):
                problemas.append(f"evento {evento!r}: SFX inexistente {sid!r}")
    for clima, amb_id in AMBIENTES_POR_CLIMA.items():
        if not ambiente_existe(amb_id):
            problemas.append(f"clima {clima!r}: ambiente inexistente {amb_id!r}")
    return problemas


_PROBLEMAS_BANCO = validar_banco()
if _PROBLEMAS_BANCO:  # pragma: no cover - banco e catálogo andam juntos
    raise ValueError(
        "banco de música divergente do catálogo: " + "; ".join(_PROBLEMAS_BANCO)
    )

__all__ = [
    "AMBIENTES_POR_CLIMA",
    "EMOCOES",
    "INTENSIDADE_POR_TRECHO",
    "MOODS_POR_EMOCAO",
    "PICO_SFX",
    "PICO_TRILHA",
    "SFX_POR_EVENTO",
    "SINONIMOS_EMOCAO",
    "TRILHAS_POR_EMOCAO",
    "VOLUME_SFX_MIX",
    "VOLUME_TRILHA_MIX",
    "alternativas_sfx",
    "ambiente_existe",
    "escolher_ambiente",
    "escolher_trilha",
    "listar_emocoes",
    "listar_eventos",
    "normalizar_emocao",
    "resolver_sfx_exato",
    "resolver_trilha_exata",
    "sfx_existe",
    "sfx_para_evento",
    "trilha_existe",
    "validar_banco",
    "validar_mood_trilha",
]
