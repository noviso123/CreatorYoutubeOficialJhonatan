#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Núcleo da biblioteca de exemplos do motor de animação 2D.

BANCO LOCAL DETERMINÍSTICO — regras, templates e dados em Python, como os
bancos dos agentes que já existem no projeto. Não é treino de IA, não coleta
imagem: cada exemplo é uma capacidade que o motor passa a ter.

CONTRATO DE CONSUMO (para o render.py — a integração vem depois, por outro
agente):
    from robots.animacao2d.bancos import amostra_acao, ACAO, EVENTO

    # 1) Uma ação num instante t (segundos desde o início da ação):
    quadro = amostra_acao("andar", t=0.4)
    # quadro = {"compor": {...kwargs de Chibi.compor()...},
    #           "dx": 12.0, "dy": 0.0,          # deslocamento (px) no frame
    #           "fase": "acao",                 # antecipacao|acao|reacao|consequencia
    #           "sfx": ["passo"],               # cues de SFX ativos neste instante
    #           "tremor": 0.0}                  # tremor (px) p/ render._pose_acao
    img = chibi.compor(**quadro["compor"])
    tela.paste(img, (x + quadro["dx"], pes_y + quadro["dy"]), img)

    # 2) Um evento inteiro (beats com ações, cenário, diálogo, timing):
    evento = EVENTO["acidente_carro"]
    for beat in evento["beats"]:
        # beat = {"t0","t1","acao","personagens","cenario","dialogo","sfx","nota"}

    # 3) Listar o que existe:
    from robots.animacao2d.bancos import listar_acoes, listar_eventos
    listar_acoes(categoria="luta")          # -> [ids...]
    listar_eventos(nicho="drama-shorts-play")

FORMATO DOS DADOS
-----------------
Ação (dict): {"id","nome","categoria","duracao_s","loop","expressao",
  "requer": [o que o rig/cena precisa, ex. "mao_segurando","chao"],
  "nichos": [canais onde é mais útil], "descricao": str,
  "keyframes": [{"t": 0..1, "pose": {...}, "dx": px, "dy": px,
                 "sfx": [...], "fase": "antecipacao|acao|reacao|consequencia"}]}

"pose" usa os MESMOS nomes de Chibi.compor(): expressao, boca_estado,
braco_f, braco_t, cotovelo_f, cotovelo_t, perna_f, perna_t, joelho_f,
joelho_t, cabeca_tilt, bob_y, escala, inclinacao, squash_x, squash_y,
mao_f, mao_t, dano — mais "tremor" (extra, usado pelo render).
Valores ausentes = padrão neutro (braço 0, perna 0, ...).

Keyframes são escritos de forma compacta nos arquivos de categoria como
tuplas (t, {pose...}, dx, dy, sfx) — _normalizar_keyframes() expande.
Ações cíclicas (andar, correr, nadar, dançar, pedalar) são geradas por
_ciclo(): os parâmetros do ciclo SÃO os dados (amplitude, frequência,
deslocamento por ciclo); os keyframes gerados ficam guardados na ação.

Evento (dict): {"id","nome","categoria","duracao_s","nichos","descricao",
  "beats": [{"t0","t1","acao","personagens","cenario","dialogo","sfx",
             "clima","nota"}]} — "acao" é id de ação (ou None = só diálogo/
  reação), "cenario" é nome de cenarios.py (ou de bancos.ambientes),
  "personagens" são papéis ("protagonista","antagonista","defensora",
  "coadjuvante","vitima","plateia"...).

Ambiente (dict): {"id","nome","tipo": "clima"|"lugar","cenario_base",
  "hora_dia","efeitos","descricao"} — "cenario_base" é o cenário real de
cenarios.py que o render usa; "efeitos" descreve o que muda por cima.

Objeto (dict): {"id","nome","pose": {kwargs de compor p/ segurar},
  "mao": "segurando","ancora": "mao_f"|"mao_t","acoes": [ids de ação],
  "descricao"} — extensão de POSE_SEGURAR de personagens.py.

LIMITES DO RIG (validados em validar_bancos()): braço -180..180,
cotovelo 0..140, perna -90..90, joelho 0..140, cabeca_tilt -35..35,
bob_y -30..30, inclinacao -60..90 (negativo = desvio/esquiva para trás,
como em personagens.py: esquiva -14, chute -8; até -60 para nado de
costas, corpo quase horizontal para trás), squash 0.7..1.15, dano 0..3,
boca_estado 0..2, dx/dy -600..600, duração 0.2..30 s.
"""
from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# Vocabulário válido (espelha personagens.py — EXPRESSOES / EXPRESSOES_V2)
# ---------------------------------------------------------------------------
EXPRESSOES_VALIDAS = {
    "neutro", "feliz", "alegria", "surpreso", "surpresa", "triste", "choro",
    "bravo", "raiva", "medo", "triunfo", "calmo", "duvida", "vergonha", "dor",
}
MAOS_VALIDAS = {"aberta", "fechada", "segurando"}
FASES = ("antecipacao", "acao", "reacao", "consequencia")

# Campos numéricos da pose e seus limites (graus/px/fator).
LIMITES_POSE: dict[str, tuple[float, float]] = {
    "braco_f": (-180.0, 180.0), "braco_t": (-180.0, 180.0),
    "cotovelo_f": (0.0, 140.0), "cotovelo_t": (0.0, 140.0),
    "perna_f": (-90.0, 90.0), "perna_t": (-90.0, 90.0),
    "joelho_f": (0.0, 140.0), "joelho_t": (0.0, 140.0),
    "cabeca_tilt": (-35.0, 35.0), "bob_y": (-30.0, 30.0),
    "inclinacao": (-60.0, 90.0), "squash_x": (0.7, 1.15),
    "squash_y": (0.7, 1.15), "escala": (0.5, 1.5),
    "tremor": (0.0, 8.0), "dano": (0.0, 3.0), "boca_estado": (0.0, 2.0),
}
# Campos numéricos interpolados (lerp); os demais são discretos (degrau).
CAMPOS_NUMERICOS = tuple(LIMITES_POSE.keys())
CAMPOS_DISCRETOS = ("expressao", "mao_f", "mao_t")

POSE_PADRAO: dict = {
    "expressao": "neutro", "boca_estado": 0,
    "braco_f": 0.0, "braco_t": 0.0, "cotovelo_f": 0.0, "cotovelo_t": 0.0,
    "perna_f": 0.0, "perna_t": 0.0, "joelho_f": 0.0, "joelho_t": 0.0,
    "cabeca_tilt": 0.0, "bob_y": 0.0, "inclinacao": 0.0,
    "squash_x": 1.0, "squash_y": 1.0, "escala": 1.0,
    "mao_f": "aberta", "mao_t": "aberta", "dano": 0, "tremor": 0.0,
}


def _pose(**kw) -> dict:
    """Pose completa: preenche os campos ausentes com o padrão neutro."""
    p = dict(POSE_PADRAO)
    p.update(kw)
    return p


def _normalizar_keyframes(kfs) -> list[dict]:
    """Aceita keyframes compactos (t, pose, dx, dy, sfx, fase) e expande
    para o formato canônico. 'pose' pode ser dict parcial."""
    out = []
    for kf in kfs:
        if isinstance(kf, dict):
            t = float(kf["t"])
            pose = _pose(**dict(kf.get("pose") or {}))
            out.append({"t": t, "pose": pose, "dx": float(kf.get("dx", 0.0)),
                        "dy": float(kf.get("dy", 0.0)),
                        "sfx": list(kf.get("sfx") or []),
                        "fase": kf.get("fase") or _fase_por_t(t)})
            continue
        t = float(kf[0])
        pose = _pose(**dict(kf[1] if len(kf) > 1 else {}))
        dx = float(kf[2]) if len(kf) > 2 else 0.0
        dy = float(kf[3]) if len(kf) > 3 else 0.0
        sfx = list(kf[4]) if len(kf) > 4 else []
        fase = kf[5] if len(kf) > 5 else _fase_por_t(t)
        out.append({"t": t, "pose": pose, "dx": dx, "dy": dy, "sfx": sfx, "fase": fase})
    out.sort(key=lambda k: k["t"])
    return out


def _fase_por_t(t: float) -> str:
    if t < 0.25:
        return "antecipacao"
    if t < 0.6:
        return "acao"
    if t < 0.85:
        return "reacao"
    return "consequencia"


def A(acao_id: str, nome: str, categoria: str, duracao_s: float, keyframes,
      loop: bool = False, expressao: str = "neutro", requer=(),
      nichos=(), descricao: str = "") -> dict:
    """Constrói uma ação do banco (dados + metadados)."""
    kfs = _normalizar_keyframes(keyframes)
    if not kfs or kfs[0]["t"] != 0.0:
        kfs = [{"t": 0.0, "pose": _pose(expressao=expressao), "dx": 0.0,
                "dy": 0.0, "sfx": [], "fase": "antecipacao"}] + kfs
    if kfs[-1]["t"] != 1.0:
        kfs = kfs + [dict(kfs[-1], t=1.0)]
    return {"id": acao_id, "nome": nome, "categoria": categoria,
            "duracao_s": float(duracao_s), "loop": bool(loop),
            "expressao": expressao, "requer": list(requer),
            "nichos": list(nichos), "descricao": descricao, "keyframes": kfs}


def _ciclo(n_passos: int, duracao_s: float, fn, dx_por_ciclo: float = 0.0,
           dy_por_ciclo: float = 0.0) -> list[dict]:
    """Gera keyframes de um ciclo (andar, correr, nadar, dançar, pedalar):
    fn(fase 0..1) -> dict parcial de pose. Os parâmetros do ciclo são os
    dados; os keyframes gerados ficam guardados na ação."""
    kfs = []
    for i in range(n_passos + 1):
        f = i / n_passos
        pose = _pose(**fn(f))
        kfs.append({"t": f, "pose": pose,
                    "dx": dx_por_ciclo * f, "dy": dy_por_ciclo * f,
                    "sfx": [], "fase": "acao"})
    return kfs


def E(evento_id: str, nome: str, categoria: str, duracao_s: float, beats,
      nichos=(), descricao: str = "", clima: str | None = None) -> dict:
    """Constrói um evento (template de beats). Cada beat é dict com
    t0/t1 (s), acao (id ou None), personagens [papéis], cenario, dialogo,
    sfx [cues], clima (id de ambiente ou None), nota."""
    out = []
    for b in beats:
        out.append({
            "t0": float(b.get("t0", 0.0)), "t1": float(b.get("t1", 1.0)),
            "acao": b.get("acao"),
            "personagens": list(b.get("personagens") or ["protagonista"]),
            "cenario": b.get("cenario") or "generico",
            "dialogo": str(b.get("dialogo") or ""),
            "sfx": list(b.get("sfx") or []),
            "clima": b.get("clima"),
            "nota": str(b.get("nota") or ""),
        })
    out.sort(key=lambda b: b["t0"])
    return {"id": evento_id, "nome": nome, "categoria": categoria,
            "duracao_s": float(duracao_s), "nichos": list(nichos),
            "descricao": descricao, "clima": clima, "beats": out}


def AMB(amb_id: str, nome: str, tipo: str, cenario_base: str,
        hora_dia: float = 10.0, efeitos=(), descricao: str = "") -> dict:
    """Ambiente: clima ou lugar. 'cenario_base' é o cenário real de
    cenarios.py; 'efeitos' lista o que o render anima por cima."""
    return {"id": amb_id, "nome": nome, "tipo": tipo,
            "cenario_base": cenario_base, "hora_dia": float(hora_dia),
            "efeitos": list(efeitos), "descricao": descricao}


def OBJ(obj_id: str, nome: str, pose: dict, mao: str = "segurando",
        ancora: str = "mao_f", acoes=(), descricao: str = "") -> dict:
    """Objeto segurável/manipulável: pose de compor() + ações que o usam."""
    return {"id": obj_id, "nome": nome, "pose": dict(pose), "mao": mao,
            "ancora": ancora, "acoes": list(acoes), "descricao": descricao}


# ---------------------------------------------------------------------------
# Playback — amostra_acao()
# ---------------------------------------------------------------------------
def _suavizar(x: float) -> float:
    """Smoothstep 0..1 — evita salto seco entre keyframes."""
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def amostra_acao(acao, t: float, duracao_s: float | None = None) -> dict:
    """Amostra uma ação (dict ou id registrado em bancos.ACAO) no instante
    t (segundos). Devolve {"compor", "dx", "dy", "fase", "sfx", "tremor"}.

    Ações com loop=True repetem o ciclo (t mod duracao); sem loop, t além
    da duração trava no último keyframe. dx/dy são o deslocamento
    acumulado DENTRO da ação — o render soma ao x/y base do personagem
    (em loop, o render deve acumular ciclos: dx_total = ciclos*dx_ciclo
    + dx_atual)."""
    from robots.animacao2d.bancos import ACAO as _REG
    if isinstance(acao, str):
        if acao not in _REG:
            raise KeyError(f"ação desconhecida: {acao!r}")
        acao = _REG[acao]
    dur = float(duracao_s or acao["duracao_s"])
    kfs = acao["keyframes"]
    if acao.get("loop"):
        ciclos = int(t // dur) if dur > 0 else 0
        tn = (t % dur) / dur if dur > 0 else 0.0
    else:
        ciclos = 0
        tn = max(0.0, min(1.0, t / dur)) if dur > 0 else 0.0
    # segmento ativo
    i = 0
    while i < len(kfs) - 2 and kfs[i + 1]["t"] <= tn:
        i += 1
    k0, k1 = kfs[i], kfs[i + 1] if i + 1 < len(kfs) else kfs[i]
    span = max(1e-6, k1["t"] - k0["t"])
    k = _suavizar((tn - k0["t"]) / span) if k1 is not k0 else 0.0
    pose: dict = {}
    for campo in CAMPOS_NUMERICOS:
        v0 = float(k0["pose"].get(campo, POSE_PADRAO[campo]))
        v1 = float(k1["pose"].get(campo, POSE_PADRAO[campo]))
        pose[campo] = v0 + (v1 - v0) * k
    for campo in CAMPOS_DISCRETOS:
        pose[campo] = k1["pose"].get(campo) if k >= 0.5 else k0["pose"].get(campo)
    pose["dano"] = int(round(pose["dano"]))
    pose["boca_estado"] = int(round(max(0, min(2, pose["boca_estado"]))))
    dx = k0["dx"] + (k1["dx"] - k0["dx"]) * k
    dy = k0["dy"] + (k1["dy"] - k0["dy"]) * k
    if ciclos:
        dx += ciclos * (kfs[-1]["dx"] - kfs[0]["dx"])
        dy += ciclos * (kfs[-1]["dy"] - kfs[0]["dy"])
    sfx = list(k0["sfx"]) if k < 0.5 else list(k1["sfx"])
    return {"compor": {ch: pose[ch] for ch in
                       ("expressao", "boca_estado", "braco_f", "braco_t",
                        "cotovelo_f", "cotovelo_t", "perna_f", "perna_t",
                        "joelho_f", "joelho_t", "cabeca_tilt", "bob_y",
                        "inclinacao", "squash_x", "squash_y", "escala",
                        "mao_f", "mao_t", "dano")},
            "dx": dx, "dy": dy,
            "fase": k1["fase"] if k >= 0.5 else k0["fase"],
            "sfx": sfx, "tremor": pose["tremor"]}


# ---------------------------------------------------------------------------
# Validação programática
# ---------------------------------------------------------------------------
def validar_acao(acao: dict, acoes_conhecidas=None) -> list[str]:
    """Devolve a lista de problemas da ação (vazia = válida)."""
    erros = []
    if not acao.get("id"):
        erros.append("sem id")
    dur = acao.get("duracao_s", 0)
    if not (0.2 <= dur <= 30.0):
        erros.append(f"duracao_s fora de 0.2..30: {dur}")
    kfs = acao.get("keyframes") or []
    if len(kfs) < 2:
        erros.append("menos de 2 keyframes")
    ts = [k["t"] for k in kfs]
    if ts != sorted(ts):
        erros.append("keyframes fora de ordem")
    if ts and (ts[0] != 0.0 or ts[-1] != 1.0):
        erros.append(f"keyframes devem ir de 0.0 a 1.0 (vão de {ts[0] if ts else '?'} a {ts[-1] if ts else '?'})")
    for k in kfs:
        if not (0.0 <= k["t"] <= 1.0):
            erros.append(f"keyframe t fora de 0..1: {k['t']}")
        if k.get("fase") not in FASES:
            erros.append(f"fase inválida: {k.get('fase')!r}")
        if not (-600.0 <= k.get("dx", 0.0) <= 600.0) or not (-600.0 <= k.get("dy", 0.0) <= 600.0):
            erros.append(f"dx/dy fora de -600..600: {k.get('dx')}/{k.get('dy')}")
        for campo, (lo, hi) in LIMITES_POSE.items():
            v = k["pose"].get(campo, POSE_PADRAO[campo])
            if not (lo <= float(v) <= hi):
                erros.append(f"{campo}={v} fora de {lo}..{hi} (t={k['t']})")
        if k["pose"].get("expressao") not in EXPRESSOES_VALIDAS:
            erros.append(f"expressao inválida: {k['pose'].get('expressao')!r}")
        for m in ("mao_f", "mao_t"):
            if k["pose"].get(m) not in MAOS_VALIDAS:
                erros.append(f"{m} inválida: {k['pose'].get(m)!r}")
        for s in k.get("sfx") or []:
            if not isinstance(s, str) or not s:
                erros.append(f"sfx inválido: {s!r}")
    return erros


def validar_evento(evento: dict, acoes_conhecidas, cenarios_conhecidos,
                   ambientes_conhecidos) -> list[str]:
    """Devolve a lista de problemas do evento (vazia = válido)."""
    erros = []
    if not evento.get("id"):
        erros.append("sem id")
    if not (1.0 <= evento.get("duracao_s", 0) <= 300.0):
        erros.append(f"duracao_s fora de 1..300: {evento.get('duracao_s')}")
    beats = evento.get("beats") or []
    if not beats:
        erros.append("sem beats")
    if evento.get("clima") is not None and evento["clima"] not in ambientes_conhecidos:
        erros.append(f"clima do evento desconhecido: {evento['clima']!r}")
    t_prev = 0.0
    for b in beats:
        if b["t0"] < t_prev - 1e-9:
            erros.append(f"beat fora de ordem: t0={b['t0']} após {t_prev}")
        if not (0.0 <= b["t0"] < b["t1"] <= evento["duracao_s"] + 1e-9):
            erros.append(f"beat fora da duração: {b['t0']}..{b['t1']}")
        t_prev = b["t0"]
        if b.get("acao") is not None and b["acao"] not in acoes_conhecidas:
            erros.append(f"ação desconhecida no beat: {b['acao']!r}")
        if b.get("cenario") not in cenarios_conhecidos and b.get("cenario") not in ambientes_conhecidos:
            erros.append(f"cenário desconhecido no beat: {b['cenario']!r}")
        if b.get("clima") is not None and b["clima"] not in ambientes_conhecidos:
            erros.append(f"clima desconhecido no beat: {b['clima']!r}")
        if not b.get("personagens"):
            erros.append("beat sem personagens")
    return erros


def validar_ambiente(amb: dict, cenarios_conhecidos) -> list[str]:
    erros = []
    if amb.get("tipo") not in ("clima", "lugar"):
        erros.append(f"tipo inválido: {amb.get('tipo')!r}")
    if amb.get("cenario_base") not in cenarios_conhecidos:
        erros.append(f"cenario_base desconhecido: {amb.get('cenario_base')!r}")
    if not (0.0 <= amb.get("hora_dia", -1) <= 24.0):
        erros.append(f"hora_dia fora de 0..24: {amb.get('hora_dia')}")
    return erros


def validar_objeto(obj: dict, acoes_conhecidas) -> list[str]:
    erros = []
    if obj.get("mao") not in MAOS_VALIDAS:
        erros.append(f"mao inválida: {obj.get('mao')!r}")
    if obj.get("ancora") not in ("mao_f", "mao_t"):
        erros.append(f"ancora inválida: {obj.get('ancora')!r}")
    for campo, (lo, hi) in LIMITES_POSE.items():
        if campo in obj.get("pose", {}):
            v = float(obj["pose"][campo])
            if not (lo <= v <= hi):
                erros.append(f"pose.{campo}={v} fora de {lo}..{hi}")
    for a in obj.get("acoes") or []:
        if a not in acoes_conhecidas:
            erros.append(f"ação desconhecida em objeto: {a!r}")
    return erros
