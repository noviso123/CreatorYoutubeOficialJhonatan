"""Banco de visemas — fonema -> forma de boca do rig (pt-BR).

100% determinístico, em Python puro, nas regras do projeto: tabela
local de grafema -> fonema -> visema, sem API, sem IA, sem modelo
externo. O áudio (Kokoro) só fornece as MARCAS DE TEMPO das
palavras; o que a boca faz em cada instante é decidido aqui, por
regra — nunca pelo envelope de volume nem por adivinhação.

REGRA CENTRAL (a que reprovou o S6): fonema bilabial /p/, /b/, /m/
= boca FECHADA (visema "reta", abertura 0.0). Vogal aberta = boca
aberta ("a_grande", "o_grande"). O resto segue o ponto de
articulação: /f, v/ lábio inferior + dentes de cima; /t, d, s, z,
n, l/ dentes; /u/ bico; /o/ arredondado; /i/ estreito com dentes.

Os visemas são os nomes que ``robots/animacao2d/personagens.py``
(``_boca3``) já desenha — nenhum visema novo foi inventado, então o
rig não precisou mudar para aceitar o lip-sync.

FONEMIZADOR: aproximação determinística por grafema + contexto
(não é um fonetizador real nem um analisador acústico). Decisões
documentadas — e limitações honestas no fim do arquivo:

- Dígrafos: "ch" -> /sh/, "lh" -> /lh/, "nh" -> /nh/, "rr" -> /R/,
  "ss" -> /s/, "sc" (antes de e/i) -> /s/, "qu"/"gu" -> /k, g/ +
  glide /w/ antes de a/o (em "que"/"guerra" o u é mudo).
- "c" antes de e/i -> /s/, senão /k/; "g" antes de e/i -> /zh/,
  senão /g/; "ç" -> /s/; "h" mudo fora dos dígrafos.
- "x": "ex" + vogal no início da palavra -> /z/ ("exame"), senão
  /sh/ ("xícara", "caixa"). O /ks/ de "táxi" vira /sh/ — aproximação.
- "s" entre vogais -> /z/ ("casa"); senão /s/.
- "r": inicial, antes de consoante, no fim da palavra ou depois de
  n/l -> /R/ forte ("Rafael", "porta", "senhor"); intervocálico
  simples -> /r/ fraco ("para").
- Ditongos: vogal átona depois de vogal, não seguida de vogal,
  vira glide — "i"/"e" -> /y/, "o"/"u" -> /w/ ("pai", "eu", "sou",
  "ão"). Vogal ACENTUADA depois de vogal é hiato, não glide
  ("saúde" -> /a/, /u/), exceto "í" final ("herói" -> /y/).
- Nasalização: "m"/"n" no FIM da palavra nasaliza a vogal anterior
  sem fechar a boca ("bom" -> /õ/); "n" antes de consoante também
  ("canto" -> /ã/). REGRA DE CLAREZA DA DUBLAGEM: "m" antes de
  consoante ou vogal É pronunciado com os lábios fechados
  ("limpando" -> /m/ fechado, "campo", "sempre"). Na fala
  corrente do Brasil esse /m/ muitas vezes é só uma vogal nasal,
  sem fechar a boca — mas o critério do S6 exige boca fechada em
  /m/, e no desenho animado o fechamento exagerado lê melhor na
  tela do que uma vogal nasal invisível. É uma escolha consciente,
  não um erro de fonética: está registrada como limitação.
- Pontuação vira pausa: "," curta, ";" ":" média, "." "!" "?"
  "..." longa. A pausa é boca fechada ("neutra").
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Visemas do rig (nomes aceitos por _boca3 em personagens.py)
# ---------------------------------------------------------------------------
VISEMAS_RIG: frozenset[str] = frozenset({
    "neutra", "sorriso", "sorriso_aberto", "o_peq", "o_grande",
    "reta", "choro", "dentes", "a_grande", "dentes_abertos",
    "dentes_inf", "bico", "sorriso_estreito", "sussurro", "suspiro",
    "hesitacao",
})

# Abertura da boca por visema: 0.0 = lábios fechados, 1.0 = bem aberta.
# É o que o validador usa para conferir "bilabial fechado / vogal aberta".
ABERTURA_VISEMA: dict[str, float] = {
    "reta": 0.0,            # lábios pressionados (bilabial) — fechada
    "neutra": 0.0,          # boca fechada em repouso
    "sorriso": 0.0,         # sorriso de lábios fechados
    "hesitacao": 0.1,       # quase fechada
    "sorriso_estreito": 0.25,  # /i/ e glide /y/: estreita, dentes à mostra
    "sussurro": 0.35,
    "dentes_inf": 0.4,      # /f, v/: lábio inferior + dentes de cima
    "dentes_abertos": 0.5,  # /t, d, s, z, n, l, r fraco/: dentes à mostra
    "bico": 0.5,            # /u/ e glide /w/: lábios franzidos
    "o_peq": 0.6,           # /o/ e fricativas arredondadas /sh, zh, R/
    "dentes": 0.7,
    "sorriso_aberto": 0.8,
    "o_grande": 0.85,       # /e/ e velares /k, g/: bem aberta
    "suspiro": 0.85,
    "a_grande": 1.0,        # /a/: a mais aberta
    "choro": 0.5,
}

# Fonema -> visema do rig.
VISEMA_POR_FONEMA: dict[str, str] = {
    # vogais (orais e nasais: a nasal abre igual à oral)
    "a": "a_grande", "an": "a_grande",
    "e": "o_grande", "en": "o_grande",
    "i": "dentes_abertos", "in": "dentes_abertos",
    "o": "o_peq", "on": "o_peq",
    "u": "bico", "un": "bico",
    # bilabiais — REGRA CENTRAL: boca FECHADA
    "p": "reta", "b": "reta", "m": "reta",
    # labiodentais
    "f": "dentes_inf", "v": "dentes_inf",
    # alveolares
    "t": "dentes_abertos", "d": "dentes_abertos",
    "s": "dentes_abertos", "z": "dentes_abertos",
    "n": "dentes_abertos", "l": "dentes_abertos",
    "r": "dentes_abertos", "lh": "dentes_abertos", "nh": "dentes_abertos",
    # velares (boca aberta como a vogal seguinte)
    "k": "o_grande", "g": "o_grande",
    # fricativas palatais / vibrante forte (lábios arredondados)
    "sh": "o_peq", "zh": "o_peq", "R": "o_peq",
    # glides
    "w": "bico", "y": "sorriso_estreito",
    # pausa / silêncio
    "pausa": "neutra",
}

# Peso de duração relativa de cada fonema (vogal dura mais que
# consoante; pausa é o que a pontuação disser). A soma dos pesos
# dentro de uma palavra reparte o tempo da palavra.
PESO_FONEMA: dict[str, float] = {
    "a": 1.5, "e": 1.5, "i": 1.4, "o": 1.5, "u": 1.4,
    "an": 1.6, "en": 1.6, "in": 1.5, "on": 1.6, "un": 1.5,
    "p": 0.9, "b": 0.9, "m": 0.9,
    "f": 1.0, "v": 1.0,
    "t": 0.9, "d": 0.9, "s": 1.0, "z": 1.0, "n": 0.9, "l": 1.0,
    "r": 0.9, "lh": 1.0, "nh": 1.0,
    "k": 0.9, "g": 0.9,
    "sh": 1.1, "zh": 1.1, "R": 1.1,
    "w": 1.0, "y": 1.0,
    "pausa": 0.8,
}

# Peso da pausa conforme a pontuação (em unidades de peso de fonema).
PESO_PAUSA: dict[str, float] = {
    ",": 0.8, ";": 1.2, ":": 1.2,
    ".": 2.0, "!": 2.0, "?": 2.0, "…": 2.4,
}

VOGAIS: frozenset[str] = frozenset("aeiou")
# Letras que são vogal (para testes de contexto; frozenset porque
# "" in "aeiou" é True em Python e corromperia os testes de vizinho).
VOGAIS_LETRA: frozenset[str] = frozenset(
    "aeiouáéíóúâêôãõàü")
VOGAIS_E_I: frozenset[str] = frozenset("eiéê")
VOGAIS_A_O_U: frozenset[str] = frozenset("aáàâãouóôõ")
VOGAIS_ACENTUADAS: dict[str, str] = {
    "á": "a", "à": "a", "â": "a", "ã": "an",
    "é": "e", "ê": "e",
    "í": "i",
    "ó": "o", "ô": "o", "õ": "on",
    "ú": "u", "ü": "u",
}
BILABIAIS: frozenset[str] = frozenset({"p", "b", "m"})
VOGAIS_FONEMA: frozenset[str] = frozenset(
    {"a", "e", "i", "o", "u", "an", "en", "in", "on", "un"})
NASAL_DE: dict[str, str] = {
    "a": "an", "e": "en", "i": "in", "o": "on", "u": "un",
}
GLIDE_DE: dict[str, str] = {"i": "y", "e": "y", "o": "w", "u": "w"}

# Duração estimada quando não há áudio nem marcas: segundos por
# caractere de fala (calibrado na frase da Luna: 57 caracteres em
# 4,475 s reais de Kokoro = 0,078 s/caractere).
SEGUNDOS_POR_CARACTERE = 0.08


def visema_do_fonema(fonema: str) -> str:
    """Visema do rig para um fonema; desconhecido -> "neutra" (fechada).

    A busca é sensível a maiúsculas: "R" (vibrante forte) e "r"
    (tepe) são fonemas diferentes e têm visemas diferentes.
    """
    f = (fonema or "").strip()
    if f in VISEMA_POR_FONEMA:
        return VISEMA_POR_FONEMA[f]
    return VISEMA_POR_FONEMA.get(f.lower(), "neutra")


def abertura_do_fonema(fonema: str) -> float:
    """Abertura da boca (0.0 fechada .. 1.0 aberta) no fonema."""
    return ABERTURA_VISEMA.get(visema_do_fonema(fonema), 0.0)


def _nasalizar(fonemas: list[str]) -> None:
    """Nasaliza a última vogal da lista (in place); sem vogal, nada faz."""
    if fonemas and fonemas[-1] in NASAL_DE:
        fonemas[-1] = NASAL_DE[fonemas[-1]]


def fonemizar_palavra(palavra: str) -> list[str]:
    """Palavra -> lista de fonemas (rótulos do banco).

    Só letras: pontuação é tratada em ``fonemizar_texto``. Devolve
    [] para palavra vazia. Determinístico: mesma entrada, mesma saída.
    """
    w = "".join(ch for ch in (palavra or "").strip().lower()
                if ch.isalpha() or ch in "ãõâêôáéíóúàüç")
    fonemas: list[str] = []
    i, n = 0, len(w)
    while i < n:
        c = w[i]
        nxt = w[i + 1] if i + 1 < n else ""
        nxt2 = w[i + 2] if i + 2 < n else ""
        # -- dígrafos -------------------------------------------------
        if w[i:i + 2] == "ch":
            fonemas.append("sh"); i += 2; continue
        if w[i:i + 2] == "lh":
            fonemas.append("lh"); i += 2; continue
        if w[i:i + 2] == "nh":
            fonemas.append("nh"); i += 2; continue
        if w[i:i + 2] == "rr":
            fonemas.append("R"); i += 2; continue
        if w[i:i + 2] == "ss":
            fonemas.append("s"); i += 2; continue
        if w[i:i + 2] == "sc" and nxt2 in VOGAIS_E_I:
            fonemas.append("s"); i += 2; continue
        if w[i:i + 2] == "sç":
            fonemas.append("s"); i += 2; continue
        if w[i:i + 2] in ("qu", "gu"):
            base = "k" if w[i] == "q" else "g"
            if nxt2 in VOGAIS_A_O_U:
                fonemas.extend([base, "w"])
            else:  # "que", "guerra": o u é mudo
                fonemas.append(base)
            i += 2; continue
        # -- letras únicas --------------------------------------------
        if c == "ç":
            fonemas.append("s"); i += 1; continue
        if c == "h":  # h mudo fora dos dígrafos
            i += 1; continue
        if c == "x":
            # "exame" -> /z/; resto -> /sh/ (aproximação: "táxi" vira /sh/)
            fonemas.append("z" if (i == 1 and w[0] == "e" and nxt in VOGAIS_LETRA) else "sh")
            i += 1; continue
        if c == "c":
            fonemas.append("s" if nxt in VOGAIS_E_I else "k"); i += 1; continue
        if c == "g":
            fonemas.append("zh" if nxt in VOGAIS_E_I else "g"); i += 1; continue
        if c in "bdfjptvz":  # consoantes sem regra de contexto
            fonemas.append("zh" if c == "j" else c); i += 1; continue
        if c == "l":
            # /l/ antes de vogal; antes de consoante ou no fim vira /w/
            # ("desculpa" -> /kuwpa/, "Rafael" -> /ɛw/)
            fonemas.append("l" if nxt in VOGAIS_LETRA else "w")
            i += 1; continue
        if c == "s":
            prev = w[i - 1] if i > 0 else ""
            fonemas.append("z" if (prev in VOGAIS_LETRA
                            and nxt in VOGAIS_LETRA) else "s")
            i += 1; continue
        if c == "r":
            prev = w[i - 1] if i > 0 else ""
            if i == 0 or nxt == "" or nxt not in VOGAIS_LETRA or prev in "nl":
                fonemas.append("R")
            else:
                fonemas.append("r")
            i += 1; continue
        if c in "mn":
            if c == "m":
                if nxt == "":  # m final: nasaliza, sem fechar a boca
                    _nasalizar(fonemas)
                else:  # antes de vogal ou consoante: /m/ com a boca fechada
                    fonemas.append("m")
            else:  # n
                if nxt == "" or nxt not in VOGAIS_LETRA:
                    _nasalizar(fonemas)
                else:
                    fonemas.append("n")
            i += 1; continue
        if c in VOGAIS or c in VOGAIS_ACENTUADAS:
            base = VOGAIS_ACENTUADAS.get(c, c)
            # glide: vogal átona depois de vogal, não seguida de vogal
            # ("pai" -> /a/+/y/, "eu" -> /e/+/w/); acentuada é hiato
            # ("saúde"), exceto "í" final ("herói" -> /y/).
            if (base in GLIDE_DE and fonemas and fonemas[-1] in VOGAIS_FONEMA
                    and nxt not in VOGAIS_LETRA and nxt != "l"):
                # (nxt != "l": antes de "l" a vogal fica cheia e o "l"
                # vira /w/ — "Rafael" -> /ɛw/, não /j/.)
                acentuada = c in VOGAIS_ACENTUADAS and c not in "ãõ"
                if not acentuada or (c == "í" and nxt == ""):
                    fonemas.append(GLIDE_DE[base[0]])
                    i += 1; continue
            fonemas.append(base)
            i += 1; continue
        i += 1  # caractere ignorado (não abre a boca)
    return fonemas


def fonemizar_texto(texto: str) -> list[dict]:
    """Texto -> lista de {"palavra", "fonemas", "pausa_apos"}.

    "pausa_apos" é o peso da pausa da pontuação colada no fim da
    palavra (0.0 sem pontuação). A pontuação solta ("...") vira um
    item só de pausa.
    """
    import re

    out: list[dict] = []
    for token in re.findall(r"[^\s]+", texto or ""):
        letras = "".join(ch for ch in token if ch.isalpha() or ch in "ãõâêôáéíóúàüç")
        pont = "".join(ch for ch in token if ch in ",;:.!?…")
        if not letras and pont:
            peso = max((PESO_PAUSA.get(ch, 0.8) for ch in pont), default=0.8)
            out.append({"palavra": "", "fonemas": ["pausa"], "pausa_apos": peso,
                        "texto": token})
            continue
        if not letras:
            continue
        letras = letras.lower()
        fonemas = fonemizar_palavra(letras)
        peso_pausa = 0.0
        if pont:
            peso_pausa = max((PESO_PAUSA.get(ch, 0.8) for ch in pont), default=0.8)
            fonemas = [*fonemas, "pausa"]
        out.append({"palavra": letras, "fonemas": fonemas,
                    "pausa_apos": peso_pausa, "texto": token})
    return out


def _distribuir(fonemas: list[str], pesos: list[float],
                t0: float, t1: float, palavra: str) -> list[dict]:
    """Reparte [t0, t1] entre os fonemas pelos pesos. Devolve a lista
    de {"t0", "t1", "fonema", "visema", "palavra"}."""
    total = sum(pesos) or 1.0
    dur = max(0.01, t1 - t0)
    out: list[dict] = []
    t = t0
    for fon, peso in zip(fonemas, pesos):
        dt = max(0.01, dur * peso / total)
        out.append({"t0": round(t, 4), "t1": round(t + dt, 4),
                    "fonema": fon, "visema": visema_do_fonema(fon),
                    "palavra": palavra})
        t += dt
    return out


def linha_tempo_visemas(texto: str, palavras: list[dict] | None = None,
                        inicio: float = 0.0, fim: float | None = None,
                        duracao_total: float | None = None) -> list[dict]:
    """Texto -> linha do tempo de visemas.

    ``palavras`` são as marcas de palavra (Kokoro ou do plano da
    cena): [{"texto"/"text"/"word", "t0"/"start", "t1"/"end"}] ou
    [{"texto", "start", "duration"}]. Os fonemas de cada palavra são
    distribuídos DENTRO do intervalo da palavra; os intervalos entre
    palavras viram pausa (boca fechada). Sem marcas, o texto é
    distribuído em [inicio, fim] (ou na duração estimada).

    Devolve [{"t0", "t1", "fonema", "visema", "palavra"}], ordenado.
    """
    tokens = fonemizar_texto(texto)
    if not tokens:
        return []
    if fim is None:
        if duracao_total:
            fim = inicio + float(duracao_total)
        else:
            fim = inicio + max(0.5, len(texto or "") * SEGUNDOS_POR_CARACTERE)
    fim = max(float(fim), float(inicio) + 0.1)

    def _marca(p: dict) -> tuple[str, float, float] | None:
        txt = str(p.get("texto") or p.get("text") or p.get("word") or "").strip()
        if not txt:
            return None
        t0 = p.get("t0", p.get("start"))
        t1 = p.get("t1", p.get("end"))
        if t0 is None:
            return None
        t0 = float(t0)
        if t1 is None:
            t1 = t0 + float(p.get("duration", 0.3))
        return txt, t0, max(float(t1), t0 + 0.05)

    marcas = [m for m in (_marca(p) for p in (palavras or [])) if m]
    linha: list[dict] = []
    if marcas:
        usados = [False] * len(tokens)
        cursor = float(inicio)
        for txt_marca, t0, t1 in sorted(marcas, key=lambda m: m[1]):
            if t0 > cursor + 0.005:  # silêncio entre palavras -> pausa
                linha.append({"t0": round(cursor, 4), "t1": round(t0, 4),
                              "fonema": "pausa", "visema": "neutra", "palavra": ""})
            alvo = None
            for k, tok in enumerate(tokens):
                if not usados[k] and tok["palavra"] == "".join(
                        ch for ch in txt_marca.lower()
                        if ch.isalpha() or ch in "ãõâêôáéíóúàüç"):
                    alvo = k
                    break
            if alvo is None:  # marca sem palavra correspondente no texto
                for k, tok in enumerate(tokens):
                    if not usados[k]:
                        alvo = k
                        break
            if alvo is None:
                continue
            usados[alvo] = True
            tok = tokens[alvo]
            fonemas = tok["fonemas"]
            pesos = [PESO_FONEMA.get(f, 1.0) for f in fonemas]
            if tok["pausa_apos"]:
                pesos[-1] = tok["pausa_apos"]
            linha.extend(_distribuir(fonemas, pesos, t0, t1, tok["palavra"]))
            cursor = max(cursor, t1)
        # palavras do texto sem marca: distribuem o que sobrou até o fim
        resto = [tok for k, tok in enumerate(tokens) if not usados[k]]
        if resto and cursor < fim:
            for tok in resto:
                pesos = [PESO_FONEMA.get(f, 1.0) for f in tok["fonemas"]]
                if tok["pausa_apos"]:
                    pesos[-1] = tok["pausa_apos"]
                span = (fim - cursor) / len(resto)
                linha.extend(_distribuir(tok["fonemas"], pesos, cursor,
                                         cursor + span, tok["palavra"]))
                cursor += span
        elif cursor < fim:
            linha.append({"t0": round(cursor, 4), "t1": round(fim, 4),
                          "fonema": "pausa", "visema": "neutra", "palavra": ""})
    else:
        pesos_totais = []
        for tok in tokens:
            pesos = [PESO_FONEMA.get(f, 1.0) for f in tok["fonemas"]]
            if tok["pausa_apos"]:
                pesos[-1] = tok["pausa_apos"]
            pesos_totais.append(sum(pesos))
        total = sum(pesos_totais) or 1.0
        t = float(inicio)
        for tok, peso_tok in zip(tokens, pesos_totais):
            dt = max(0.05, (fim - inicio) * peso_tok / total)
            pesos = [PESO_FONEMA.get(f, 1.0) for f in tok["fonemas"]]
            if tok["pausa_apos"]:
                pesos[-1] = tok["pausa_apos"]
            linha.extend(_distribuir(tok["fonemas"], pesos, t, t + dt, tok["palavra"]))
            t += dt
    linha.sort(key=lambda e: e["t0"])
    return linha


def visema_em(linha_tempo: list[dict], t: float) -> str | None:
    """Visema no instante t (s) da linha do tempo; None fora da fala."""
    for e in linha_tempo or []:
        if e["t0"] <= t < e["t1"]:
            return e["visema"]
    return None


__all__ = [
    "ABERTURA_VISEMA",
    "BILABIAIS",
    "PESO_FONEMA",
    "PESO_PAUSA",
    "SEGUNDOS_POR_CARACTERE",
    "VISEMA_POR_FONEMA",
    "VISEMAS_RIG",
    "VOGAIS_FONEMA",
    "abertura_do_fonema",
    "fonemizar_palavra",
    "fonemizar_texto",
    "linha_tempo_visemas",
    "visema_do_fonema",
    "visema_em",
]
