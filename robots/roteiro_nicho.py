#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Estruturas de roteiro POR NICHO (reconstrução viral, 2026-12-06).

Fonte de evidência: docs/padroes-virais.md (§4, 32 vídeos reais) e
docs/avaliacao-shorts-2026-12-06.md (§6 — o template único com o tema colado
não combina com nenhum nicho). Cada canal tem estrutura própria, faixa de
duração própria (decisão C2), regime de ritmo próprio (decisão C1) e modo de
legenda próprio (decisão C3).

100% determinístico, sem API e sem IA: só regras, templates e bancos locais.
Usado por robots/roteiro.py (prompt do roteiro), robots/shorts_maker.py
(ritmo/legenda/faixa) e robots/aprendizado_roteiro.py (metas por nicho).
"""
from __future__ import annotations

import hashlib
import re

# Ritmo de edição por nicho (docs/padroes-virais.md regra 19):
#   rapido ......... narração/tutorial/glitch: 17–46 cortes/min
#   drama .......... mininovela: 2–3 planos/min, takes de 20–30 s, push-in lento
#   lento .......... constelação/entrevista: 2–5 cortes/min
#   vlog ........... rotina estética: 6–8 takes por Short (12 s/take)
# O valor vira VIDEO_MAKER_RITMO (lido por robots/shorts_regras._planejar_cenas).
RITMO_POR_FORMATO: dict[str, str] = {
    "misterio": "dinamico",
    "vlog": "vlog",
    "glitch": "rapido",
    "constelacao": "lento",
    "drama": "drama",
    "narracao": "dinamico",
    "tutorial": "rapido",
    "enigma": "dinamico",
}

# Modo de legenda queimada por nicho (decisão C3, regra 3):
#   grande ... karaokê palavra por palavra, destaque amarelo (narração)
#   gigante .. 1 palavra gigante por vez (glitch, A-09)
#   pequena .. discreta no rodapé (vlog ASMR)
#   nenhuma .. drama e mistério (o diálogo / a imagem carregam a atenção)
MODO_LEGENDA_POR_FORMATO: dict[str, str] = {
    "misterio": "nenhuma",
    "vlog": "pequena",
    "glitch": "gigante",
    "constelacao": "grande",
    "drama": "nenhuma",
    "narracao": "grande",
    "tutorial": "grande",
    "enigma": "grande",
}

# Metas de medição POR NICHO (docs/padroes-virais.md regra 18 — meta única
# para todos os canais mede errado). Registradas em content/aprendizado-canais.json.
METAS_POR_NICHO: dict[str, dict[str, float]] = {
    "misterio": {"like_view_min_pct": 3.0, "comentarios_por_1k_min": 0.5, "duracao_alvo_s": 90.0},
    "vlog": {"like_view_min_pct": 1.0, "comentarios_por_1k_min": 0.0, "duracao_alvo_s": 90.0},
    "glitch": {"like_view_min_pct": 1.5, "comentarios_por_1k_min": 0.5, "duracao_alvo_s": 55.0},
    "constelacao": {"like_view_min_pct": 2.0, "comentarios_por_1k_min": 2.0, "duracao_alvo_s": 55.0},
    "drama": {"like_view_min_pct": 3.0, "comentarios_por_1k_min": 1.0, "duracao_alvo_s": 55.0},
    "narracao": {"like_view_min_pct": 2.0, "comentarios_por_1k_min": 2.0, "duracao_alvo_s": 55.0},
    "tutorial": {"like_view_min_pct": 2.0, "comentarios_por_1k_min": 2.0, "duracao_alvo_s": 55.0},
}

# Interatividade por nicho (docs/padroes-virais.md: comentários vêm de DEBATE e
# CLIFFHANGER, não de pedido genérico; cada formato tem o seu gatilho).
# Usado pelo planejador de cenas animadas (robots/animacao_2d.py) e pelo
# check 15 do validador. `momento`: onde o gatilho aparece no Short.
INTERACAO_POR_FORMATO: dict[str, dict[str, str]] = {
    "misterio": {"tipo": "debate_voto", "gatilho": "comenta 1, 2 ou 3",
                 "texto": "Qual pista te convenceu mais? Comenta 1, 2 ou 3.",
                 "momento": "final"},
    "vlog": {"tipo": "serie_pergunta", "gatilho": "amanhã tem mais",
             "texto": "Qual parte da manhã você quer ver amanhã? Comenta.",
             "momento": "final"},
    "glitch": {"tipo": "debate_binario", "gatilho": "real or trick",
               "texto": "Real or trick? Comment REAL or TRICK.",
               "momento": "final"},
    "constelacao": {"tipo": "debate_binario", "gatilho": "sim ou não",
                    "texto": "Isso se repete na sua família? Comenta SIM ou NÃO.",
                    "momento": "final"},
    "drama": {"tipo": "cliffhanger_torcida", "gatilho": "parte 2",
              "texto": "Quer a PARTE 2? Comenta PARTE 2.",
              "momento": "climax"},
    "narracao": {"tipo": "escolha", "gatilho": "comenta",
                 "texto": "Comenta o que você achou e segue o canal para o próximo.",
                 "momento": "final"},
    "tutorial": {"tipo": "escolha", "gatilho": "comenta passo",
                 "texto": "Comenta PASSO 1, 2 ou 3 — qual você vai testar primeiro?",
                 "momento": "final"},
    "enigma": {"tipo": "desafio", "gatilho": "ache o erro",
               "texto": "Achou o erro? Comenta onde estava.",
               "momento": "meio"},
}

# Estrutura narrativa por nicho (o prompt do roteiro usa `regras_prompt`).
ESTRUTURAS_NICHO: dict[str, dict[str, str]] = {
    "misterio": {
        "nome": "Mistério — 1 caso concreto",
        "regras_prompt": (
            "ESTRUTURA DE MISTÉRIO (1 caso concreto por Short, 60–120 s): "
            "pergunta sem resposta → 3 PISTAS, cada uma com B-roll de documento legível "
            "(foto do lugar, extrato com valor legível, retrato — mostre o dado em tela cheia "
            "por pelo menos 2 s) → resolução PARCIAL + pergunta aberta no fim ('o caso segue "
            "aberto'). Narração calma e grave, trilha tensa, SEM legenda queimada. "
            "NUNCA fale de 'arquivos/documentos' em abstrato: cada pista tem nome, data, lugar "
            "ou número concreto. Ritmo 12–25 cortes/min."
        ),
        "cta": "Qual pista te convenceu mais? Comenta 1, 2 ou 3.",
    },
    "vlog": {
        "nome": "Vlog — 1 manhã em 6–8 takes",
        "regras_prompt": (
            "ESTRUTURA DE VLOG (1 manhã completa em 6–8 takes, 60–120 s): NUNCA talking head "
            "parado explicando a rotina. Cada bloco é UM take estático de tripé com luz natural "
            "da manhã (arrumar a cama, fazer matcha/café, cozinhar, skincare, organizar a mesa), "
            "em ordem cronológica, com o texto na tela marcando a hora/atividade. Legenda pequena "
            "e discreta no rodapé, música lo-fi contínua, sons reais da casa (ASMR). "
            "CTA de SÉRIE ('amanhã tem mais'), nunca CTA agressivo de comentário."
        ),
        "cta": "Amanhã tem mais — se inscreve para acompanhar a rotina.",
    },
    "glitch": {
        "nome": "Glitch — 1 glitch em 3 batidas",
        "regras_prompt": (
            "ESTRUTURA DE GLITCH (1 glitch por Short, 47–60 s, 3 batidas, EM INGLÊS): "
            "setup ('look at the woman in white...') → ANOMALIA com seta/círculo vermelho "
            "apontando o impossível (a marcação visual é obrigatória — sem ela o espectador "
            "não vê o glitch) → pergunta 'real or trick?'. Ou legenda GIGANTE de 1 palavra por "
            "vez, ou nenhuma legenda. Ritmo 30–46 cortes/min, volume alto. NUNCA explique "
            "demais: o comentário 'can someone explain?' É o engajamento. "
            "Título em inglês com 'Caught on Camera'."
        ),
        "cta": "Real or trick? Comment REAL or TRICK.",
    },
    "constelacao": {
        "nome": "Constelação — 1 tese forte em 2ª pessoa",
        "regras_prompt": (
            "ESTRUTURA DE CONSTELAÇÃO (1 tese forte por Short, 47–62 s): tese em 2ª pessoa "
            "('você repete a história da sua mãe sem perceber') + 1 EXEMPLO CONCRETO "
            "(dinheiro, amor ou doença ligado ao sistema familiar — cite as 3 Leis: "
            "pertencimento, ordem, equilíbrio) + pergunta final SIM/NÃO. "
            "Legenda AMARELA palavra por palavra. PROIBIDO selfie estática de 60 s sem "
            "cortes e sem legenda. A polêmica gera o comentário: defenda ou questione a "
            "prática com uma frase forte, nunca neutra e explicativa."
        ),
        "cta": "Isso se repete na sua família? Comenta SIM ou NÃO.",
    },
    "drama": {
        "nome": "Mininovela — 3 atos, 48–62 s, corte no clímax",
        "regras_prompt": (
            "ESTRUTURA DE MININOVELA (episódio de 48–62 s em 3 ATOS, com DIÁLOGO e personagens, "
            "nunca um ensaio sobre mininovelas): ATO 1 — HUMILHAÇÃO/INJUSTIÇA já no frame 1 "
            "(a ofensa é a primeira fala, sem apresentação); ATO 2 — ESCALADA (alguém defende "
            "a vítima e paga o preço); ATO 3 — REVIRAVOLTA (a identidade verdadeira é revelada: "
            "'ele era o dono', 'ela era a dona'). Planos LONGOS de 20–30 s com push-in lento, "
            "close no rosto, emoção na cara (choro, raiva, vergonha). SEM legenda queimada "
            "(só legenda de diálogo branca com contorno, se houver). CORTAR NO CLÍMAX com "
            "'PARTE 2 amanhã' — NUNCA resolver tudo no mesmo episódio."
        ),
        "cta": "Quer a PARTE 2? Comenta PARTE 2.",
    },
    "narracao": {
        "nome": "Narração/tutorial — 47–62 s, cortes rápidos",
        "regras_prompt": (
            "ESTRUTURA DE NARRAÇÃO/TUTORIAL (47–62 s): gancho → 3 passos numerados "
            "('PASSO 2/5' na tela) → dado concreto com número/objeto gigante na tela → "
            "CTA final. Fundos de cor sólida diferentes por passo, legenda grande palavra "
            "por palavra com destaque amarelo, 25–37 cortes/min."
        ),
        "cta": "Comenta o que você achou e segue o canal para o próximo.",
    },
    "tutorial": {
        "nome": "Tutorial animado — 47–62 s",
        "regras_prompt": (
            "ESTRUTURA DE TUTORIAL ANIMADO (47–62 s): gancho com promessa numerada "
            "('em 3 passos') → 1 passo por bloco, pílula numerada no topo → número/objeto "
            "gigante quando houver dado → card final 'link no perfil'. Legenda grande com "
            "destaque amarelo, 25–37 cortes/min, fundos de cor diferente por passo."
        ),
        "cta": "Comenta PASSO 1, 2 ou 3 — qual você vai testar primeiro?",
    },
}


def regras_nicho(formato: str) -> dict[str, str]:
    """Devolve a estrutura do nicho (fallback: narração)."""
    return ESTRUTURAS_NICHO.get((formato or "").strip().lower(), ESTRUTURAS_NICHO["narracao"])


def ritmo_para_formato(formato: str) -> str:
    return RITMO_POR_FORMATO.get((formato or "").strip().lower(), "dinamico")


def modo_legenda_para_formato(formato: str) -> str:
    return MODO_LEGENDA_POR_FORMATO.get((formato or "").strip().lower(), "grande")


def metas_para_formato(formato: str) -> dict[str, float]:
    return dict(METAS_POR_NICHO.get((formato or "").strip().lower(), METAS_POR_NICHO["narracao"]))


def interacao_para_formato(formato: str) -> dict[str, str]:
    """Gatilho de interatividade do nicho (debate/cliffhanger, nunca pedido genérico)."""
    return dict(INTERACAO_POR_FORMATO.get((formato or "").strip().lower(), INTERACAO_POR_FORMATO["narracao"]))


# --- Drama: o tema tem que ser uma HISTÓRIA, nunca a descrição do formato ---
_RE_DESCRICAO_FORMATO_DRAMA = re.compile(
    r"(mininovela|mini novela|epis[oó]dio[s]?\s+curto|at[ée]\s+60\s+segundos?|"
    r"drama[s]?\s+em\s+shorts?|v[íi]deo[s]?\s+curto[s]?|formato\s+de\s+drama)",
    re.I,
)

_HISTORIAS_DRAMA = (
    "A faxineira humilhada pelo gerente no primeiro dia de trabalho",
    "O entregador barrado na portaria do prédio de luxo",
    "A atendente demitida por dar a cadeira ao idoso",
    "O pedreiro humilhado na festa da empresa da filha",
    "A babá acusada de roubo pela patroa na frente dos convidados",
    "O motorista humilhado pelo cliente que não sabia quem ele era",
    "A cozinheira expulsa da cozinha do restaurante chique",
    "O porteiro tratado como invisível pelos moradores do condomínio",
)


def tema_historia_drama(tema: str) -> str:
    """Se o tema do drama descreve o FORMATO ('mininovelas em episódios curtos...'),
    troca por uma HISTÓRIA concreta (humilhação → escalada → reviravolta).

    O Short reprovado discorria sobre o formato porque o tema era a descrição
    do formato; o roteiro seguiu a descrição ao pé da letra. A troca é
    determinística (hash do tema escolhe a história no banco local).
    """
    tema = str(tema or "").strip()
    if not tema or not _RE_DESCRICAO_FORMATO_DRAMA.search(tema):
        return tema
    idx = int(hashlib.md5(tema.encode("utf-8")).hexdigest(), 16) % len(_HISTORIAS_DRAMA)
    return _HISTORIAS_DRAMA[idx]
