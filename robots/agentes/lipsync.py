"""Agente de lip-sync por fonema — etapa 7 do elenco de especialistas.

100% determinístico, em Python puro, nas regras do projeto: o banco
local ``robots/agentes/bancos/visemas.py`` (grafema -> fonema ->
visema) + as marcas de tempo das palavras. Nenhuma chamada de rede,
nenhuma chave, nenhum serviço externo, nenhuma chamada a LLM, nenhum
modelo de lip-sync guiado por áudio.

O QUE ELE FAZ: recebe o texto da fala + a duração (do áudio, das
marcas do Kokoro ou estimada) e devolve, quadro a quadro, a forma da
boca (visema) de cada fonema — a mesma forma que o rig v3 já desenha
(``_boca3`` em ``robots/animacao2d/personagens.py``). O render
(``robots/animacao2d/render.py``) passa esse visema para
``Chibi.compor(boca_fonema=...)``; quando há visema, o fonema MANDA
sobre o envelope RMS (que continua como fallback sem texto/marcas).

REGRA CENTRAL: /p/, /b/, /m/ = boca FECHADA ("reta", abertura 0.0).
Vogais abertas = boca aberta ("a_grande", "o_grande"). É exatamente
o que reprovou no S6 (boca aberta em /m/ e /p/): aqui o fechamento
é garantido por tabela, não por sorte do envelope.

FONTES DE TEMPO (em ordem de preferência):
1. marcas de palavra do Kokoro (``robots/kokoro_tts.py`` devolve
   [{"text", "start", "duration"}]) — os fonemas da palavra são
   repartidos DENTRO do intervalo da palavra;
2. duração do áudio (ffprobe) sem marcas — reparte o texto todo;
3. duração estimada (0,08 s por caractere, calibrado no Kokoro).

LIMITAÇÃO HONESTA: as marcas do Kokoro em pt-BR NÃO são medidas no
áudio — o pipeline do Kokoro não devolve timestamps em português e
o próprio ``kokoro_tts.py`` as estima pelo tamanho das palavras.
Ou seja: a âncora é a palavra, não o fonema exato dentro dela. O
alinhamento fonema-a-fonema dentro da palavra é uma repartição por
peso (vogal dura mais), não uma medição acústica. Para precisão de
fonema medida no áudio seria preciso um alinhador forçado (ex.:
Rhubarb, que já existe no projeto em ``robots/rhubarb_lipsync.py``
e é usado pela novela 2D) — este agente é a via por texto, que
funciona sempre, offline, sem binário externo.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

try:
    from .agentes.base import AgenteBase
except Exception:  # pragma: no cover - outro layout de import
    try:
        from robots.agentes.agentes.base import AgenteBase  # type: ignore
    except Exception:
        from agentes.agentes.base import AgenteBase  # type: ignore

try:
    from .bancos.visemas import (
        ABERTURA_VISEMA,
        BILABIAIS,
        SEGUNDOS_POR_CARACTERE,
        VISEMAS_RIG,
        VOGAIS_FONEMA,
        abertura_do_fonema,
        fonemizar_palavra,
        fonemizar_texto,
        linha_tempo_visemas,
        visema_do_fonema,
        visema_em,
    )
except Exception:  # pragma: no cover - outro layout de import
    from robots.agentes.bancos.visemas import (  # type: ignore
        ABERTURA_VISEMA,
        BILABIAIS,
        SEGUNDOS_POR_CARACTERE,
        VISEMAS_RIG,
        VOGAIS_FONEMA,
        abertura_do_fonema,
        fonemizar_palavra,
        fonemizar_texto,
        linha_tempo_visemas,
        visema_do_fonema,
        visema_em,
    )

# Abertura mínima para uma vogal contar como "aberta" na validação.
# /i/ é estreita por natureza (0.5); /a/ chega a 1.0.
ABERTURA_MINIMA_VOGAL = 0.4


def _duracao_audio_segundos(arquivo: str | Path) -> float:
    """Duração do áudio em segundos (ffprobe; 0.0 sem ffprobe/erro)."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return 0.0
    try:
        res = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(arquivo)],
            capture_output=True, text=True, timeout=30,
        )
        return float((res.stdout or "").strip() or 0.0)
    except Exception:
        return 0.0


def _normalizar_marcas(marcas) -> list[dict]:
    """Aceita marcas Kokoro (text/start/duration) ou do plano
    (texto/t0/t1) e devolve [{"texto", "t0", "t1"}]."""
    out: list[dict] = []
    for m in (marcas or []):
        if not isinstance(m, dict):
            continue
        txt = str(m.get("texto") or m.get("text") or m.get("word") or "").strip()
        if not txt:
            continue
        t0 = m.get("t0", m.get("start"))
        t1 = m.get("t1", m.get("end"))
        if t0 is None:
            continue
        t0 = float(t0)
        if t1 is None:
            t1 = t0 + float(m.get("duration", 0.3))
        out.append({"texto": txt, "t0": t0, "t1": max(float(t1), t0 + 0.05)})
    return sorted(out, key=lambda p: p["t0"])


def gerar_lipsync(texto: str, duracao_seg: float | None = None,
                  marcas_palavra: list[dict] | None = None,
                  audio: str | Path | None = None, fps: int = 30,
                  personagem: str = "") -> dict:
    """Gera a sequência de visemas da fala.

    Entrada: texto da fala + (duração do áudio | marcas de palavra |
    duração explícita). Sem duração nem marcas, estima por caractere.
    Saída: dict com ``linha_tempo`` ([{"t0","t1","fonema","visema",
    "palavra"}]), ``quadros`` (um por frame: {"quadro","t","fonema",
    "visema","abertura","palavra"}), ``n_fonemas``, ``n_quadros``,
    ``duracao_seg``, ``fonte_tempo`` ("marcas_kokoro" | "audio" |
    "duracao_informada" | "estimada") e ``validacao``.

    Nunca levanta exceção por entrada incompleta: texto vazio devolve
    status=erro; resto usa fallback e registra em ``avisos``.
    """
    texto = (texto or "").strip()
    if not texto:
        return {"status": "erro", "erro": "texto da fala vazio",
                "personagem": personagem, "linha_tempo": [], "quadros": []}
    fps = max(1, int(fps or 30))
    marcas = _normalizar_marcas(marcas_palavra)
    avisos: list[str] = []
    fonte_tempo = "estimada"
    duracao: float | None = None
    if marcas:
        duracao = max(m["t1"] for m in marcas)
        fonte_tempo = "marcas_kokoro"
    if audio:
        dur_audio = _duracao_audio_segundos(audio)
        if dur_audio > 0:
            if duracao is None:
                duracao = dur_audio
                fonte_tempo = "audio"
            elif abs(dur_audio - duracao) > 0.5:
                avisos.append(
                    f"duração do áudio ({dur_audio:.2f}s) difere das marcas "
                    f"({duracao:.2f}s); marcas prevalecem")
    if duracao_seg and float(duracao_seg) > 0:
        if duracao is None:
            duracao = float(duracao_seg)
            fonte_tempo = "duracao_informada"
    if duracao is None or duracao <= 0:
        duracao = max(0.5, len(texto) * SEGUNDOS_POR_CARACTERE)
        fonte_tempo = "estimada"
        avisos.append("sem áudio nem marcas: duração estimada por caractere")
    if not marcas:
        avisos.append("sem marcas de palavra: fonemas repartidos no texto todo")

    linha = linha_tempo_visemas(texto, palavras=marcas or None,
                                inicio=0.0, fim=duracao)
    n_frames = max(1, int(round(duracao * fps)))
    quadros: list[dict] = []
    for fi in range(n_frames):
        t = (fi + 0.5) / fps  # amostra no centro do frame
        item = next((e for e in linha if e["t0"] <= t < e["t1"]), None)
        if item is None:
            quadros.append({"quadro": fi, "t": round(t, 4), "fonema": "pausa",
                            "visema": "neutra",
                            "abertura": ABERTURA_VISEMA["neutra"],
                            "palavra": ""})
        else:
            quadros.append({"quadro": fi, "t": round(t, 4),
                            "fonema": item["fonema"], "visema": item["visema"],
                            "abertura": ABERTURA_VISEMA.get(item["visema"], 0.0),
                            "palavra": item["palavra"]})
    resultado = {
        "status": "ok", "personagem": personagem, "texto": texto,
        "duracao_seg": round(duracao, 3), "fps": fps,
        "fonte_tempo": fonte_tempo, "avisos": avisos,
        "n_fonemas": len(linha), "n_quadros": n_frames,
        "linha_tempo": linha, "quadros": quadros,
    }
    resultado["validacao"] = validar_lipsync(linha, quadros)
    return resultado


def validar_lipsync(linha_tempo: list[dict],
                    quadros: list[dict] | None = None) -> dict:
    """Valida a linha do tempo quadro a quadro (ou fonema a fonema).

    Checagens (as mesmas que reprovaram o S6):
    - bilabiais_fechados: todo quadro de /p/, /b/, /m/ com a boca
      fechada (visema "reta", abertura 0.0);
    - vogais_abertas: todo quadro de vogal com abertura >= 0.4;
    - sem_visema_desconhecido: todo visema existe no rig (_boca3);
    - cobertura_total: nenhum quadro sem fonema (sem buraco).
    Devolve {"ok", "itens": [...], "numeros": {...}} — nunca levanta.
    """
    itens: list[dict] = []

    def item(nome: str, ok: bool, detalhe: str = "") -> dict:
        return {"item": nome, "ok": bool(ok), "detalhe": detalhe}

    n_bilabial = n_bilabial_ok = 0
    n_vogal = n_vogal_ok = 0
    visemas_invalidos: list[str] = []
    for e in (linha_tempo or []):
        fon, vis = str(e.get("fonema") or ""), str(e.get("visema") or "")
        if vis not in VISEMAS_RIG:
            visemas_invalidos.append(vis)
        if fon in BILABIAIS:
            n_bilabial += 1
            if vis == "reta" and ABERTURA_VISEMA.get(vis, 1.0) == 0.0:
                n_bilabial_ok += 1
        if fon in VOGAIS_FONEMA:
            n_vogal += 1
            if ABERTURA_VISEMA.get(vis, 0.0) >= ABERTURA_MINIMA_VOGAL:
                n_vogal_ok += 1
    itens.append(item("bilabiais_fechados", n_bilabial_ok == n_bilabial,
                      f"{n_bilabial_ok}/{n_bilabial} fonemas /p,b,m/ com boca fechada"))
    itens.append(item("vogais_abertas", n_vogal_ok == n_vogal,
                      f"{n_vogal_ok}/{n_vogal} vogais com abertura >= {ABERTURA_MINIMA_VOGAL}"))
    itens.append(item("sem_visema_desconhecido", not visemas_invalidos,
                      f"visemas inválidos: {sorted(set(visemas_invalidos)) or 'nenhum'}"))
    if quadros is not None:
        sem_fonema = sum(1 for q in quadros if not q.get("fonema"))
        itens.append(item("cobertura_total", sem_fonema == 0,
                          f"{len(quadros) - sem_fonema}/{len(quadros)} quadros com fonema"))
        n_bq = sum(1 for q in quadros if q.get("fonema") in BILABIAIS)
        n_bq_ok = sum(1 for q in quadros
                      if q.get("fonema") in BILABIAIS and q.get("visema") == "reta")
        n_vq = sum(1 for q in quadros if q.get("fonema") in VOGAIS_FONEMA)
        n_vq_ok = sum(1 for q in quadros
                      if q.get("fonema") in VOGAIS_FONEMA
                      and float(q.get("abertura") or 0) >= ABERTURA_MINIMA_VOGAL)
        itens.append(item("bilabiais_fechados_quadros", n_bq_ok == n_bq,
                          f"{n_bq_ok}/{n_bq} quadros /p,b,m/ com boca fechada"))
        itens.append(item("vogais_abertas_quadros", n_vq_ok == n_vq,
                          f"{n_vq_ok}/{n_vq} quadros de vogal com abertura >= {ABERTURA_MINIMA_VOGAL}"))
    ok = all(bool(i.get("ok")) for i in itens) if itens else False
    return {
        "ok": ok, "itens": itens,
        "numeros": {
            "fonemas_bilabiais": n_bilabial, "bilabiais_fechados": n_bilabial_ok,
            "fonemas_vogais": n_vogal, "vogais_abertas": n_vogal_ok,
            "n_fonemas": len(linha_tempo or []),
            "n_quadros": len(quadros or []),
        },
    }


class AgenteLipSync(AgenteBase):
    nome = "lipsync"
    descricao = ("Lip-sync por fonema: texto + marcas do Kokoro -> "
                 "visema quadro a quadro (bilabial fecha a boca).")

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        texto = str(entrada.get("texto") or entrada.get("fala")
                    or entrada.get("fala_teste") or "").strip()
        personagem = str(entrada.get("personagem") or "").strip()
        self._log(f"início: lip-sync de {personagem or '?'} "
                  f"({len(texto)} caracteres).")
        resultado = gerar_lipsync(
            texto,
            duracao_seg=entrada.get("duracao_seg") or entrada.get("duracao"),
            marcas_palavra=entrada.get("marcas_palavra") or entrada.get("marcas"),
            audio=entrada.get("audio") or entrada.get("arquivo_audio"),
            fps=int(entrada.get("fps") or 30),
            personagem=personagem,
        )
        saida = {"agente": self.nome, **resultado, "recuperado": False}
        if saida.get("status") == "ok":
            nums = saida["validacao"]["numeros"]
            self._log(f"concluído: {nums['n_fonemas']} fonemas, "
                      f"{nums['n_quadros']} quadros, "
                      f"bilabiais {nums['bilabiais_fechados']}/{nums['fonemas_bilabiais']} "
                      f"fechados, vogais {nums['vogais_abertas']}/{nums['fonemas_vogais']} "
                      f"abertas, fonte={saida.get('fonte_tempo')}.")
        else:
            self._log(f"erro: {saida.get('erro')}")
        return saida


class AgenteValidadorLipSync(AgenteBase):
    nome = "lipsync_validador"
    descricao = ("Validador de lip-sync: confere quadro a quadro se "
                 "/p,b,m/ fecham a boca e se as vogais abrem.")

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        linha = entrada.get("linha_tempo") or []
        quadros = entrada.get("quadros")
        if not linha and entrada.get("texto"):
            gerado = gerar_lipsync(
                str(entrada.get("texto") or ""),
                duracao_seg=entrada.get("duracao_seg"),
                marcas_palavra=entrada.get("marcas_palavra"),
                audio=entrada.get("audio"),
                fps=int(entrada.get("fps") or 30),
            )
            if gerado.get("status") != "ok":
                return {"agente": self.nome, "status": "erro",
                        "erro": gerado.get("erro"), "recuperado": False,
                        "validacao": self._validacao([
                            self._item("entrada_valida", False,
                                       str(gerado.get("erro") or ""))])}
            linha, quadros = gerado["linha_tempo"], gerado["quadros"]
        validacao = validar_lipsync(linha, quadros)
        veredito = "APROVADO" if validacao["ok"] else "REPROVADO"
        self._log(f"concluído: veredito={veredito} "
                  f"({validacao['numeros']['bilabiais_fechados']}/"
                  f"{validacao['numeros']['fonemas_bilabiais']} bilabiais fechados).")
        return {
            "agente": self.nome, "status": "ok" if validacao["ok"] else "erro",
            "veredito": veredito, "recuperado": False,
            "numeros": validacao["numeros"], "validacao": self._validacao([
                self._item(i["item"], bool(i["ok"]), i.get("detalhe", ""))
                for i in validacao["itens"]
            ]),
        }


__all__ = [
    "ABERTURA_MINIMA_VOGAL",
    "AgenteLipSync",
    "AgenteValidadorLipSync",
    "gerar_lipsync",
    "validar_lipsync",
    "fonemizar_palavra",
    "fonemizar_texto",
    "linha_tempo_visemas",
    "visema_do_fonema",
    "visema_em",
    "abertura_do_fonema",
]
