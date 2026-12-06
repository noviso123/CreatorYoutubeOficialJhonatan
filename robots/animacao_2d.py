#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Plumbing da camada visual 2D ANIMADA — Shorts totalmente animados (2026-12-06).

NOVO ALVO (pivô do usuário, 06/12/2026): Shorts 2D TOTALMENTE ANIMADOS —
personagens se movendo e agindo frame a frame, não cards estáticos com zoom
(Ken Burns). O MESMO formato animado vale para os 5 canais, adaptado a cada
nicho, tema e características — não um caminho visual por canal nem um piloto
de um canal só.

ESTRATÉGIA EM DUAS FASES (definida pelo usuário, 06/12/2026):
- FASE 1 (agora): replicar o formato dos 5 Shorts de referência com a MÁXIMA
  precisão possível — determinístico, em escala, sem atalhos. O encaixe aqui
  mira a RÉPLICA EXATA do formato, não uma versão "parecida" ou "melhorada".
- FASE 2 (só DEPOIS da precisão máxima): diferenciais e melhorias próprios.
  NÃO inverter a ordem: nada de variações criativas antes da réplica estar
  no nível máximo. Possíveis diferenciais identificados vão para a seção
  "FASE 2 — NÃO FAZER AGORA" em docs/animacao-2d-plumbing.md, sem implementar.

CONSEQUÊNCIA PRÁTICA: o elenco abaixo define só os PAPÉIS por canal (que vêm
das estruturas por nicho de docs/padroes-virais.md). Os desenhos visuais
(`descricao_visual`, paletas) são PLACEHOLDERS — o desenho exato de cada
personagem/cenário/câmera vem da análise frame a frame dos 5 vídeos de
referência (agente dedicado) e SUBSTITUI estes placeholders; eles NÃO são
design final e NÃO devem ser tratados como diferencial criativo.

O QUE ESTE MÓDULO FAZ (encaixe, não o motor):
- Define o ELENCO PRÓPRIO de cada canal (personagens nossos, nunca cópias
  dos personagens/histórias dos 5 Shorts de referência do usuário).
- Converte os blocos do roteiro + tempos reais da narração num PLANO DE
  CENAS ANIMADAS (JSON determinístico): cada cena tem cenário, personagens
  com posição/expressão/ação, câmera, transição e gatilho de interatividade.
- Define a INTERFACE que o motor de animação 2D precisa implementar
  (`robots/motor_animacao_2d.py`, a ser construído pelo próximo agente com
  base na análise frame a frame dos 5 vídeos de referência).

O QUE ESTE MÓDULO NÃO FAZ: não renderiza personagens. Enquanto o motor não
existe, o pipeline segue o caminho legado (Ken Burns + cards) e registra isso
no log e no plano — com honestidade, sem fingir animação onde não há.

100% determinístico, sem API e sem IA: só regras, templates e bancos locais.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

# Padrão de formato para o "momento secreto": quando o texto da cena
# casa, o vídeo precisa mostrar estrelas douradas (HUD GTA) naquele bloco.
# 'presidência' casa via 'cia'.
_RE_ESPERA_EST = re.compile(r"(cia|pent[aá]gono|militar|stargate|ultra\s+secret|fbi|nsa|secret)", re.I)

# ---------------------------------------------------------------------------
# Elenco próprio por canal — SÓ OS PAPÉIS (vêm das estruturas por nicho).
# `descricao_visual`/`paleta` são PLACEHOLDERS (FASE 1): o desenho exato vem
# da análise frame a frame dos 5 vídeos de referência e os substitui.
# Personagens NOSSOS — nunca cópias dos personagens/histórias de referência.
# posicao: (x, y) em coordenadas 0–1000 no quadro 1080x1920 (y ~1100 = terço inferior).
# ---------------------------------------------------------------------------
ELENCO_STATUS = "desenho_chibi_v1"
ELENCO_POR_CANAL: dict[str, list[dict]] = {
    "jhonatansatiro1": [
        {"id": "detetive", "papel": "protagonista", "nome": "Detetive Satiro",
         "descricao_visual": "Chibi de sobretudo bege, fedora marrom, lupa na mão, cabelo castanho curto, bigode fino; paleta azul-noite e âmbar.",
         "paleta": ["#1b2a4a", "#e8a33d", "#d8d8d8"],
         "expressoes": ["neutro", "duvida", "surpresa", "triunfo"],
         "acoes_padrao": ["apontar", "olhar", "pegar", "andar"]},
        {"id": "testemunha", "papel": "coadjuvante", "nome": "Testemunha",
         "descricao_visual": "Chibi de casaco bege, mãos juntas; paleta bege e cinza.",
         "paleta": ["#c9b18c", "#6b6b6b"],
         "expressoes": ["neutro", "medo", "vergonha"],
         "acoes_padrao": ["olhar", "falar", "reagir"]},
    ],
    "jhonatan-diaadia": [
        {"id": "vlogueiro", "papel": "protagonista", "nome": "Jhona",
         "descricao_visual": "Chibi de moletom coral, calça jeans, tênis branco, cabelo castanho preso, xícara de matcha na mão; paleta creme e coral.",
         "paleta": ["#f2e8d5", "#ff7a6b", "#fff3e0"],
         "expressoes": ["neutro", "alegria", "calmo"],
         "acoes_padrao": ["andar", "pegar", "sentar", "olhar"]},
    ],
    "spot-the-glitch": [
        {"id": "observador", "papel": "protagonista", "nome": "Glitch",
         "descricao_visual": "Chibi de moletom cinza com listra verde-limão, cabelo preto espetado; paleta preto/roxo e verde-limão.",
         "paleta": ["#14101f", "#a6ff00", "#5a5a5a"],
         "expressoes": ["neutro", "surpresa", "medo"],
         "acoes_padrao": ["apontar", "olhar", "reagir", "filmar"]},
        {"id": "anomalia", "papel": "fenomeno", "nome": "Anomalia",
         "descricao_visual": "Forma instável (vulto/objeto) com contorno tremido e distorção; paleta magenta e preto.",
         "paleta": ["#ff2e88", "#000000"],
         "expressoes": ["neutro"],
         "acoes_padrao": ["tremer", "desaparecer", "girar"]},
    ],
    "constelacao-sistemica-terapia": [
        {"id": "terapeuta", "papel": "protagonista", "nome": "Terapeuta Lia",
         "descricao_visual": "Chibi de vestido lilás longo, cabelo longo castanho, colar circular, mãos abertas em acolhimento; paleta terrosa e lilás.",
         "paleta": ["#9b7ede", "#f5ede3"],
         "expressoes": ["calmo", "neutro", "alegria"],
         "acoes_padrao": ["falar", "apontar", "olhar"]},
        {"id": "cliente", "papel": "coadjuvante", "nome": "Cliente",
         "descricao_visual": "Chibi sentado, postura fechada que se abre; paleta azul suave e cinza.",
         "paleta": ["#7a9cc6", "#6b6b6b"],
         "expressoes": ["vergonha", "choro", "alegria", "calmo"],
         "acoes_padrao": ["sentar", "levantar", "reagir", "falar"]},
    ],
    "drama-shorts-play": [
        {"id": "protagonista", "papel": "protagonista", "nome": "Luna",
         "descricao_visual": "Chibi heroína de vestido azul (uniforme de trabalho) e, na presidência, de terno azul-escuro; cabelo longo castanho; paleta azul.",
         "paleta": ["#3a6ea5", "#1f2a44", "#f2f2f2"],
         "expressoes": ["vergonha", "choro", "raiva", "triunfo", "calmo"],
         "acoes_padrao": ["andar", "pegar", "levantar", "olhar", "falar"]},
        {"id": "antagonista", "papel": "antagonista", "nome": "Rafael",
         "descricao_visual": "Chibi vilão de terno vinho com gravata, postura imponente, gesto de apontar acusador; paleta vinho e grafite.",
         "paleta": ["#7a1f2b", "#2b2b2b", "#ffffff"],
         "expressoes": ["raiva", "surpresa", "medo", "neutro"],
         "acoes_padrao": ["apontar", "gritar", "andar", "reagir"]},
        {"id": "defensora", "papel": "defensora", "nome": "Dona Célia",
         "descricao_visual": "Chibi de tailleur verde, cabelo grisalho em coque, colar de pérolas; paleta verde.",
         "paleta": ["#2e7d4f", "#f2f2f2"],
         "expressoes": ["calmo", "alegria", "raiva"],
         "acoes_padrao": ["falar", "olhar", "reagir"]},
    ],
}

# Verbos do roteiro -> ações animadas (PT + EN). O motor só precisa suportar
# este vocabulário fechado; qualquer verbo fora dele cai na ação padrão do formato.
VERBOS_ACAO: dict[str, str] = {
    "aponta": "apontar", "apontar": "apontar", "point": "apontar", "points": "apontar",
    "anda": "andar", "andar": "andar", "caminha": "andar", "walk": "andar", "walks": "andar",
    "corre": "correr", "correr": "correr", "run": "correr", "runs": "correr",
    "senta": "sentar", "sentar": "sentar", "sit": "sentar",
    "levanta": "levantar", "levantar": "levantar", "stand": "levantar",
    "pega": "pegar", "pegar": "pegar", "take": "pegar", "takes": "pegar",
    "olha": "olhar", "olhar": "olhar", "look": "olhar", "looks": "olhar",
    "fala": "falar", "falar": "falar", "diz": "falar", "say": "falar", "says": "falar",
    "grita": "gritar", "gritar": "gritar", "shout": "gritar",
    "chora": "chorar", "chorar": "chorar", "cry": "chorar",
    "abre": "abrir", "abrir": "abrir", "open": "abrir",
    "fecha": "fechar", "fechar": "fechar", "close": "fechar",
    "gira": "girar", "girar": "girar", "turn": "girar",
    "pula": "pular", "pular": "pular", "jump": "pular",
    "cai": "cair", "cair": "cair", "fall": "cair",
    "filma": "filmar", "filmar": "filmar", "record": "filmar",
    "treme": "tremer", "tremer": "tremer", "shake": "tremer",
    "some": "desaparecer", "desaparece": "desaparecer", "disappear": "desaparecer",
    "reage": "reagir", "reagir": "reagir", "react": "reagir",
}

ACOES_SUPORTADAS: tuple[str, ...] = tuple(sorted(set(VERBOS_ACAO.values())))

# Regime de câmera por formato (mesmos números de robots/shorts_regras.py,
# _SUB_DUR_POR_RITMO; decisão C1: drama = planos longos com push-in).
CAMERA_POR_FORMATO: dict[str, dict[str, object]] = {
    "drama": {"tipo": "push_in_lento", "duracao_plano_s": 25.0, "cortes_por_min": 2.5},
    "vlog": {"tipo": "estatica_tripe", "duracao_plano_s": 12.0, "cortes_por_min": 5.0},
    "constelacao": {"tipo": "push_in_suave", "duracao_plano_s": 15.0, "cortes_por_min": 4.0},
    "misterio": {"tipo": "cortes", "duracao_plano_s": 2.65, "cortes_por_min": 22.0},
    "narracao": {"tipo": "cortes", "duracao_plano_s": 2.65, "cortes_por_min": 22.0},
    "tutorial": {"tipo": "cortes", "duracao_plano_s": 1.6, "cortes_por_min": 37.0},
    "glitch": {"tipo": "cortes_rapidos", "duracao_plano_s": 1.6, "cortes_por_min": 37.0},
    "enigma": {"tipo": "cortes", "duracao_plano_s": 2.65, "cortes_por_min": 22.0},
}

# Cenários de vlog por take (1 manhã, 6–8 takes, ordem cronológica fixa).
CENARIOS_VLOG: tuple[str, ...] = (
    "quarto_amanhecer_luz_natural", "cozinha_cafe_manha", "banheiro_skincare",
    "sala_organizar_mesa", "varanda_matcha", "quarto_arrumar_cama",
    "cozinha_cozinhar", "sala_trabalho",
)

VERSAO_PLANO = "animacao-2d-v1"
MOTOR_MODULO = "robots.motor_animacao_2d"


def listar_personagens(canal_id: str) -> list[dict]:
    """Elenco próprio do canal (funciona sem o motor)."""
    return [dict(p) for p in ELENCO_POR_CANAL.get(canal_id, ELENCO_POR_CANAL["drama-shorts-play"])]


def listar_acoes_suportadas() -> list[str]:
    """Vocabulário fechado de ações que o motor precisa implementar."""
    return list(ACOES_SUPORTADAS)


def motor_disponivel() -> bool:
    """True quando robots/motor_animacao_2d.py existir e importar."""
    try:
        import importlib
        importlib.import_module(MOTOR_MODULO)
        return True
    except Exception:
        return False


def _acao_do_texto(texto: str, acoes_padrao: list[str]) -> str:
    palavras = re.findall(r"[a-zà-ÿ]+", (texto or "").lower())
    for w in palavras:
        if w in VERBOS_ACAO:
            return VERBOS_ACAO[w]
    return acoes_padrao[0] if acoes_padrao else "olhar"


def _expressao_do_texto(texto: str, expressoes: list[str]) -> str:
    t = (texto or "").lower()
    mapa = {
        "raiva": ("raiva", "grita", "odeio", "absurdo", "angry", "shout"),
        "choro": ("choro", "chora", "lágrima", "lagrima", "cry"),
        "vergonha": ("vergonha", "humilha", "envergonha", "shame"),
        "surpresa": ("surpresa", "congela", "não acredita", "nao acredita", "surprise", "what"),
        "medo": ("medo", "tem medo", "afraid", "scared"),
        "triunfo": ("dona", "dono", "revel", "verdade", "descobr", "truth"),
        "alegria": ("alegria", "sorri", "feliz", "happy"),
        "calmo": ("calma", "silêncio", "silencio", "calm"),
    }
    for expr, gatilhos in mapa.items():
        if expr in expressoes and any(g in t for g in gatilhos):
            return expr
    return "neutro" if "neutro" in expressoes else expressoes[0]


def _cenarios_drama_misterio(formato: str, termo: str) -> list[str]:
    if formato == "drama":
        # Sequência narrativa por bloco (determinística): a humilhação
        # acontece no escritório (blocos 0–3) e a reviravolta na sala da
        # presidência (blocos 4–6). O ciclo antigo (idx % 3) colocava a
        # presidência já no bloco 1, quebrando a encenação.
        return ["escritorio_corporativo"] * 4 + ["sala_presidencia"] * 3
    if formato == "misterio":
        return ["escritorio_escuro_lanterna", "arquivo_documentos", "local_do_caso"]
    if formato == "constelacao":
        return ["sala_terapia_circulo", "sala_terapia_circulo"]
    if formato == "glitch":
        return ["rua_noite_celular", "quarto_escuro_tela"]
    return ["cenario_neutro"]


def _palavras_da_cena(palavras_tempos: list[dict] | None,
                      inicio: float, fim: float) -> list[dict]:
    """Timings de palavra do Kokoro dentro da cena (tempos absolutos).

    O motor usa para o balão de fala / legenda palavra por palavra (L1–L3)
    e para a troca de expressão no beat. Sem timings, a lista vem vazia e
    o motor distribui as palavras uniformemente (fallback determinístico).
    """
    out: list[dict] = []
    for p in (palavras_tempos or []):
        try:
            txt = str(p.get("word", p.get("texto", p.get("text", "")))).strip()
            t0 = float(p.get("start", p.get("t0", 0.0)))
            t1 = float(p.get("end", p.get("t1", t0 + 0.3)))
        except Exception:
            continue
        if not txt:
            continue
        if t1 < inicio - 0.05 or t0 > fim + 0.05:
            continue
        out.append({"texto": txt, "t0": round(max(t0, inicio), 3),
                    "t1": round(min(max(t1, t0 + 0.05), fim), 3)})
    return sorted(out, key=lambda x: x["t0"])


def planejar_cenas_animadas(
    blocos: list[dict],
    tempos: list[dict],
    formato: str,
    canal_id: str,
    termo: str,
    palavras_tempos: list[dict] | None = None,
) -> dict:
    """Converte blocos + tempos reais da narração no plano de cenas animadas.

    Determinístico. Cada bloco vira 1 cena nos formatos de plano longo
    (drama/vlog/constelação) e 1+ cenas nos formatos de cortes (o bloco é
    dividido a cada `duracao_plano_s` da câmera do formato).
    """
    from robots.roteiro_nicho import interacao_para_formato, modo_legenda_para_formato

    formato = (formato or "narracao").strip().lower()
    elenco = listar_personagens(canal_id)
    camera = dict(CAMERA_POR_FORMATO.get(formato, CAMERA_POR_FORMATO["narracao"]))
    interacao = interacao_para_formato(formato)
    legenda_modo = modo_legenda_para_formato(formato)
    cenarios = _cenarios_drama_misterio(formato, termo)
    dur_plano = float(camera["duracao_plano_s"])

    cenas: list[dict] = []
    # Tempos por bloco: se `tempos` não alinhar com os blocos (ex.: timings
    # por palavra), estima a duração de cada bloco pelas palavras (~2,6 pps).
    _tempos_bloco: list[tuple[float, float]] = []
    if len(tempos) == len(blocos) and all(
        isinstance(t, dict) and "start" in t and "end" in t for t in tempos
    ):
        _tempos_bloco = [
            (float(t["start"]), float(t["end"])) for t in tempos  # type: ignore[union-attr]
        ]
    else:
        _acc = 0.0
        for b in blocos:
            _d = max(1.5, len(str(b.get("texto") or "").split()) / 2.6)
            _tempos_bloco.append((_acc, _acc + _d))
            _acc += _d
    for idx_b, bloco in enumerate(blocos):
        texto = str(bloco.get("texto") or "").strip()
        if not texto:
            continue
        t_ini, t_fim = _tempos_bloco[idx_b]
        dur_b = max(0.8, t_fim - t_ini)
        # Quantas cenas este bloco vira (planos longos: 1; cortes: 1 por plano).
        n_sub = 1 if dur_plano >= 10.0 else max(1, int(dur_b / dur_plano + 0.5))
        for sub in range(n_sub):
            s_ini = t_ini + sub * (dur_b / n_sub)
            s_fim = t_ini + (sub + 1) * (dur_b / n_sub)
            # Elenco da cena: foco por formato.
            if formato == "drama":
                foco = "antagonista" if idx_b % 2 == 0 and idx_b < len(blocos) - 1 else "protagonista"
                outros = "protagonista" if foco == "antagonista" else "antagonista"
                personagens_cena = [foco, outros]
            elif formato == "constelacao":
                personagens_cena = ["terapeuta", "cliente"]
            elif formato == "glitch":
                personagens_cena = ["observador", "anomalia"] if sub == n_sub - 1 else ["observador"]
            elif formato == "misterio":
                personagens_cena = ["detetive", "testemunha"] if idx_b in (1, 2, 3) else ["detetive"]
            else:
                personagens_cena = [elenco[0]["id"]]
            pers: list[dict] = []
            for pos_i, pid in enumerate(personagens_cena):
                base = next((p for p in elenco if p["id"] == pid), elenco[0])
                pers.append({
                    "id": pid,
                    "papel": base["papel"],
                    "posicao": [300 + pos_i * 400, 1100],
                    "escala": 1.0 if pos_i == 0 else 0.9,
                    "expressao": _expressao_do_texto(texto, base["expressoes"]),
                    "acao": _acao_do_texto(texto, base["acoes_padrao"]),
                    "em_destaque": pos_i == 0,
                })
            if formato == "vlog":
                cenario = CENARIOS_VLOG[(idx_b + sub) % len(CENARIOS_VLOG)]
            else:
                cenario = cenarios[(idx_b + sub) % len(cenarios)]
            cena: dict = {
                "indice": len(cenas),
                "bloco_idx": idx_b,
                "subcena": sub,
                "texto": texto,
                "inicio_s": round(s_ini, 3),
                "fim_s": round(s_fim, 3),
                "duracao_s": round(s_fim - s_ini, 3),
                "cenario": cenario,
                "personagens": pers,
                "camera": dict(camera),
                "transicao": "corte" if formato in ("glitch", "tutorial", "narracao", "misterio") else "deslize_suave",
                "legenda_modo": legenda_modo,
                "marcacao_visual": None,
                # HUD Estrelas GTA: estrelas douradas no bloco do "momento
                # secreto" quando o texto casa o padrão
                # (cia|pentágono|militar|stargate|ultra secret|fbi|nsa|secret)
                # — 'presidência' casa via 'cia'.
                "hud_estrelas": bool(_RE_ESPERA_EST.search(texto)),
                "palavras": _palavras_da_cena(palavras_tempos, s_ini, s_fim),
            }
            if formato == "glitch" and idx_b == 1:
                cena["marcacao_visual"] = {"tipo": "seta_circulo_vermelho", "alvo": "anomalia"}
            if formato == "misterio" and idx_b in (1, 2, 3):
                cena["marcacao_visual"] = {"tipo": "documento_legivel_tela_cheia", "duracao_min_s": 2.0}
            cenas.append(cena)

    # Gatilho de interatividade na cena certa (clímax no drama, final nos demais).
    if cenas:
        alvo = cenas[-1]
        if formato == "drama" and len(cenas) >= 2:
            alvo = cenas[-2]
        alvo["interacao"] = dict(interacao)

    dur_total = round(sum(c["duracao_s"] for c in cenas), 2)
    return {
        "versao_plano": VERSAO_PLANO,
        "canal_id": canal_id,
        "formato": formato,
        "termo": termo,
        "duracao_total_s": dur_total,
        "n_cenas": len(cenas),
        "n_blocos": len(blocos),
        "motor": MOTOR_MODULO,
        "motor_disponivel": motor_disponivel(),
        "elenco_status": ELENCO_STATUS,
        "caminho_visual": "animacao_2d" if motor_disponivel() else "legado_ken_burns_cards",
        "elenco": elenco,
        "camera_regime": dict(camera),
        "legenda_modo": legenda_modo,
        "cenas": cenas,
    }


def validar_plano(plano: dict) -> list[str]:
    """Valida o plano de cenas (erros vazios = válido)."""
    erros: list[str] = []
    cenas = plano.get("cenas") or []
    if not cenas:
        return ["plano sem cenas"]
    for c in cenas:
        if c["duracao_s"] < 0.5:
            erros.append(f"cena {c['indice']}: duração {c['duracao_s']}s < 0,5 s")
        if c["duracao_s"] > 32.0:
            erros.append(f"cena {c['indice']}: duração {c['duracao_s']}s > 32 s (plano longo demais)")
        if not c.get("personagens"):
            erros.append(f"cena {c['indice']}: sem personagem")
        for p in c.get("personagens", []):
            if not p.get("acao"):
                erros.append(f"cena {c['indice']}: personagem {p.get('id')} sem ação")
            if p.get("expressao") not in (
                "neutro", "raiva", "vergonha", "choro", "surpresa", "medo",
                "triunfo", "alegria", "calmo", "duvida",
            ):
                erros.append(f"cena {c['indice']}: expressão inválida '{p.get('expressao')}'")
    try:
        json.dumps(plano, ensure_ascii=False)
    except (TypeError, ValueError) as e:
        erros.append(f"plano não serializável em JSON: {e}")
    return erros


def emitir_plano_animado(plano: dict, pasta: str | Path) -> Path:
    """Grava plano_animacao_2d.json na pasta do tópico e devolve o caminho."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / "plano_animacao_2d.json"
    caminho.write_text(json.dumps(plano, ensure_ascii=False, indent=2), encoding="utf-8")
    return caminho


def renderizar_cena_animada(
    plano_cena: dict,
    pasta_saida: str | Path,
    fps: int = 30,
    resolucao: tuple[int, int] = (1080, 1920),
) -> Path:
    """Delega ao motor (`robots/motor_animacao_2d.py`); sem motor, falha fechada."""
    from robots import motor_animacao_2d as _MOTOR
    return _MOTOR.renderizar_cena_animada(plano_cena, pasta_saida, fps=fps, resolucao=resolucao)


def renderizar_short_animado(
    plano_completo: dict,
    audio_mp3: str | Path,
    srt: str | Path,
    saida_mp4: str | Path,
    fps: int = 30,
) -> Path:
    """Delega ao motor (`robots/motor_animacao_2d.py`); sem motor, falha fechada."""
    from robots import motor_animacao_2d as _MOTOR
    return _MOTOR.renderizar_short_animado(plano_completo, audio_mp3, srt, saida_mp4, fps=fps)
