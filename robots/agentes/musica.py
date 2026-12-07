"""Agente de Trilhas/Música/SFX — etapa 5 do elenco de especialistas.

100% determinístico, em Python puro, nas regras do projeto: seleção
determinística no banco local (``robots/agentes/bancos/musica.py``) +
síntese procedural do catálogo (``robots/mega_catalogo_audiovisual.py``).
Nenhuma chamada de rede, nenhuma chave, nenhum serviço externo, nenhuma
chamada a LLM.

O QUE ELE FAZ: recebe a cena (emoção/clima, duração, eventos) e SELECIONA
por emoção a trilha certa do catálogo e os SFX certos para cada evento,
devolvendo os IDs exatos + parâmetros + a justificativa da escolha, e
(opcionalmente) gera os arquivos WAV.

TRAVA DE ÁUDIO (ordem do usuário, 06/12/2026): o agente NUNCA substitui
um ID por outro "parecido". Trilha/SFX/emoção/evento desconhecido FALHA
com ``status=erro`` e motivo claro — nunca cai silenciosamente em outro
som. Regeneração com o mesmo ID + mesma duração dá o mesmo arquivo
(hash idêntico): o RNG do catálogo é semeado pelo CRC32 do ID e o
envelope de intensidade é pura matemática.

ENTRADA (uma cena — ou ``{"cenas": [...]}`` para várias):
    {
      "cena_id": "cena_01_humilhacao",
      "emocao": "tensao",              # canônica ou sinônimo ("humilhação")
      "emocao_secundaria": "triste",   # opcional, só contexto
      "clima": "drama",                # opcional -> ambiente
      "duracao_seg": 15.0,             # duração da trilha (padrão 60)
      "eventos": [                      # opcional
        {"tipo": "balde cai", "instante_seg": 12.5},
        {"tipo": "porta bate", "instante_seg": 3.0, "sfx_id": "porta_batendo_violenta"},
      ],
      "trilha_id": "trilha_02_...",    # opcional: força o ID exato
      "ambiente_id": "amb_...",        # opcional: força o ID exato
      "usados": ["trilha_..."],        # IDs já usados na produção
      "intensidade": "variada",        # "variada" (padrão) | "plana"
      "saida_dir": "/tmp/...",         # obrigatório se gerar=True
      "gerar": true,                   # gera os WAVs (padrão false)
    }

SAÍDA (por cena):
    {
      "agente": "musica", "status": "ok" | "erro", "cena_id": ...,
      "emocao": "tensao", "trilha": {"id", "titulo", "mood", "bpm",
        "escala", "duracao_seg", "arquivo"?},
      "sfx": [{"evento", "sfx_id", "instante_seg", "duracao_s", "arquivo"?}],
      "ambiente": {"id", "nome", "clima"} | None,
      "justificativa": "...", "parametros": {"pico_trilha": 0.82,
        "pico_sfx": 0.95, "intensidade": "variada",
        "variacao_intensidade": true},
      "plano_mix": {"trilha": {"arquivo", "volume": 0.45, "pico": 0.82},
        "sfx": [{"arquivo", "instante_seg", "volume": 1.0, "pico": 0.95}],
        "ambiente": {"id", "volume": 0.3} | None},
      "validacao": {"ok": bool, "itens": [...]}, "recuperado": False,
    }

LIGAÇÃO COM OS OUTROS AGENTES:
- Anterior (roteiro): recebe de cada cena do roteiro a emoção, o clima
  e os eventos (o roteiro já marca os eventos sonoros: "o balde cai",
  "a porta bate"). O agente de roteiro não precisa saber IDs de áudio.
- Próximo (montagem): consome ``plano_mix`` — trilha + SFX com arquivo,
  instante e volume. Hoje ``fabrica_novela_2d.montar_timeline_audio``
  gera a própria cama de tensão (``_gerar_trilha_tensao``); o ponto de
  troca é passar ``plano_mix["trilha"]["arquivo"]`` como bgm e misturar
  cada SFX no seu ``instante_seg`` com ffmpeg amix/loudnorm, nos mesmos
  volumes que a montagem já usa (trilha 0.45, SFX 1.0).

NÃO entra no ``REGISTRO_AGENTES`` do orquestrador (que espera 8 agentes
no diagnóstico): é chamado diretamente, como utilidade de música do
pipeline — mesmo padrão dos agentes de voz.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

try:
    from .agentes.base import AgenteBase
except Exception:  # pragma: no cover - outro layout de import
    try:
        from robots.agentes.agentes.base import AgenteBase  # type: ignore
    except Exception:
        from agentes.agentes.base import AgenteBase  # type: ignore

try:
    from ...mega_catalogo_audiovisual import (
        PICO_SFX,
        PICO_TRILHA,
        gerar_onda_sfx_procedural,
        gerar_trilha_monetizavel_procedural,
    )
    from ..bancos.musica import (
        INTENSIDADE_POR_TRECHO,
        VOLUME_SFX_MIX,
        VOLUME_TRILHA_MIX,
        ambiente_existe,
        escolher_ambiente,
        escolher_trilha,
        listar_emocoes,
        normalizar_emocao,
        resolver_sfx_exato,
        resolver_trilha_exata,
        sfx_existe,
        sfx_para_evento,
        trilha_existe,
        validar_mood_trilha,
    )
except Exception:  # pragma: no cover - outro layout de import
    from robots.mega_catalogo_audiovisual import (  # type: ignore
        PICO_SFX,
        PICO_TRILHA,
        gerar_onda_sfx_procedural,
        gerar_trilha_monetizavel_procedural,
    )
    from robots.agentes.bancos.musica import (  # type: ignore
        INTENSIDADE_POR_TRECHO,
        VOLUME_SFX_MIX,
        VOLUME_TRILHA_MIX,
        ambiente_existe,
        escolher_ambiente,
        escolher_trilha,
        listar_emocoes,
        normalizar_emocao,
        resolver_sfx_exato,
        resolver_trilha_exata,
        sfx_existe,
        sfx_para_evento,
        trilha_existe,
        validar_mood_trilha,
    )

DURACAO_PADRAO_SEG = 60.0
INTENSIDADE_PADRAO = "variada"


def _sha256_arquivo(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def selecionar_musica(
    cena: dict,
    usados: list[str] | tuple[str, ...] | None = None,
    gerar: bool = False,
    saida_dir: str | Path | None = None,
) -> dict:
    """Seleciona trilha + SFX + ambiente para uma cena e (opcional) gera os WAVs.

    TRAVA DE ÁUDIO: qualquer ID/emoção/evento desconhecido devolve
    ``status=erro`` com o motivo — nunca substitui por ID parecido.
    """
    cena = dict(cena or {})
    cena_id = str(cena.get("cena_id") or cena.get("id") or "cena").strip()
    emocao_bruta = str(cena.get("emocao") or "").strip()
    emocao = normalizar_emocao(emocao_bruta)
    clima = str(cena.get("clima") or "").strip()
    try:
        duracao = float(cena.get("duracao_seg") or DURACAO_PADRAO_SEG)
    except (TypeError, ValueError):
        return {"status": "erro", "cena_id": cena_id,
                "erro": f"duracao_seg inválida: {cena.get('duracao_seg')!r}"}
    if duracao <= 0:
        return {"status": "erro", "cena_id": cena_id,
                "erro": f"duracao_seg inválida: {duracao}"}
    intensidade = str(cena.get("intensidade") or INTENSIDADE_PADRAO).strip().lower()
    if intensidade not in {"variada", "plana"}:
        return {"status": "erro", "cena_id": cena_id,
                "erro": f"intensidade inválida: {intensidade!r} (use variada/plana)"}
    variacao = intensidade == "variada"
    usados_lista = list(usados or []) + list(cena.get("usados") or [])
    eventos = cena.get("eventos") or []
    if not isinstance(eventos, list):
        return {"status": "erro", "cena_id": cena_id,
                "erro": "eventos deve ser uma lista de {tipo, instante_seg}"}

    if not emocao:
        return {"status": "erro", "cena_id": cena_id,
                "erro": f"emoção desconhecida: {emocao_bruta!r}. "
                        f"Emoções válidas: {', '.join(listar_emocoes())}"}

    # -- trilha: ID exato pedido, ou seleção por emoção ------------------
    trilha_pedida = str(cena.get("trilha_id") or "").strip()
    if trilha_pedida:
        trilha, motivo_trilha = resolver_trilha_exata(trilha_pedida)
        if trilha is None:
            return {"status": "erro", "cena_id": cena_id, "erro": motivo_trilha}
        ok_mood, detalhe_mood = validar_mood_trilha(trilha_pedida, emocao)
        if not ok_mood:
            return {"status": "erro", "cena_id": cena_id,
                    "erro": f"trilha pedida não bate com a cena: {detalhe_mood}"}
        motivo_trilha = f"trilha pedida (ID exato) {trilha_pedida} — {detalhe_mood}"
    else:
        trilha, motivo_trilha = escolher_trilha(emocao, usados=usados_lista)
        if trilha is None:
            return {"status": "erro", "cena_id": cena_id, "erro": motivo_trilha}

    # -- SFX: um por evento ----------------------------------------------
    sfx_escolhidos: list[dict] = []
    motivos_sfx: list[str] = []
    for ev in eventos:
        if not isinstance(ev, dict):
            return {"status": "erro", "cena_id": cena_id,
                    "erro": f"evento inválido (esperado dict): {ev!r}"}
        tipo = str(ev.get("tipo") or ev.get("evento") or "").strip()
        sfx_pedido = str(ev.get("sfx_id") or "").strip()
        try:
            instante = float(ev.get("instante_seg") or 0.0)
        except (TypeError, ValueError):
            return {"status": "erro", "cena_id": cena_id,
                    "erro": f"instante_seg inválido no evento {tipo!r}"}
        if sfx_pedido:
            sfx, motivo_sfx = resolver_sfx_exato(sfx_pedido)
            if sfx is None:
                return {"status": "erro", "cena_id": cena_id, "erro": motivo_sfx}
            motivo_sfx = f"SFX pedido (ID exato) {sfx_pedido}"
        else:
            sfx, motivo_sfx = sfx_para_evento(tipo)
            if sfx is None:
                return {"status": "erro", "cena_id": cena_id, "erro": motivo_sfx}
        if instante < 0 or instante >= duracao:
            return {"status": "erro", "cena_id": cena_id,
                    "erro": f"evento {tipo!r} em {instante}s fora da cena "
                            f"(duração {duracao}s)"}
        sfx_escolhidos.append({
            "evento": tipo,
            "sfx_id": sfx["id"],
            "instante_seg": instante,
            "duracao_s": float(sfx["duracao_s"]),
            "arquivo": None,
        })
        motivos_sfx.append(f"{tipo!r} -> {sfx['id']} ({motivo_sfx})")

    # -- ambiente: ID exato pedido, ou por clima (opcional) ---------------
    ambiente = None
    motivo_ambiente = "sem clima informado; cena sem ambiente"
    ambiente_pedido = str(cena.get("ambiente_id") or "").strip()
    if ambiente_pedido:
        if not ambiente_existe(ambiente_pedido):
            return {"status": "erro", "cena_id": cena_id,
                    "erro": f"ambiente desconhecido: {ambiente_pedido!r}"}
        ambiente = {"id": ambiente_pedido}
        motivo_ambiente = f"ambiente pedido (ID exato) {ambiente_pedido}"
    elif clima:
        ambiente, motivo_ambiente = escolher_ambiente(clima)
        if ambiente is None:
            return {"status": "erro", "cena_id": cena_id, "erro": motivo_ambiente}

    # -- geração dos WAVs (opcional) ---------------------------------------
    arquivos: dict[str, str] = {}
    hashes: dict[str, str] = {}
    if gerar:
        if not saida_dir:
            return {"status": "erro", "cena_id": cena_id,
                    "erro": "gerar=True exige saida_dir (ex.: /tmp/audio-cena)"}
        diretorio = Path(saida_dir)
        diretorio.mkdir(parents=True, exist_ok=True)
        try:
            caminho_trilha = diretorio / f"{trilha['id']}.wav"
            gerar_trilha_monetizavel_procedural(
                trilha["id"], duracao, str(caminho_trilha),
                variacao_intensidade=variacao,
            )
            arquivos["trilha"] = str(caminho_trilha)
            hashes["trilha"] = _sha256_arquivo(caminho_trilha)
            for item in sfx_escolhidos:
                caminho_sfx = diretorio / f"{item['sfx_id']}.wav"
                _, caminho = gerar_onda_sfx_procedural(item["sfx_id"], str(caminho_sfx))
                item["arquivo"] = caminho
                arquivos[item["sfx_id"]] = caminho
                hashes[item["sfx_id"]] = _sha256_arquivo(Path(caminho))
        except ValueError as exc:
            # Trava do catálogo: ID sumiu do catálogo entre a seleção e a
            # geração — falha e avisa, sem substituir.
            return {"status": "erro", "cena_id": cena_id, "erro": str(exc)}

    trilha_saida = {
        "id": trilha["id"], "titulo": trilha.get("titulo"),
        "mood": trilha.get("mood"), "bpm": trilha.get("bpm"),
        "escala": trilha.get("escala"), "duracao_seg": duracao,
        "arquivo": arquivos.get("trilha"),
    }
    justificativa_partes = [motivo_trilha]
    if motivos_sfx:
        justificativa_partes.append("SFX: " + "; ".join(motivos_sfx))
    justificativa_partes.append(motivo_ambiente)
    if cena.get("emocao_secundaria"):
        justificativa_partes.append(
            f"emoção secundária registrada: {cena.get('emocao_secundaria')}")
    justificativa_partes.append(
        "intensidade " + ("variada (início 0.75 / desenvolvimento 1.00 / "
                          "clímax 1.00 / desfecho 0.85)" if variacao
                          else "plana (sem variação de ganho)"))
    plano_mix = {
        "trilha": {"arquivo": arquivos.get("trilha"),
                   "volume": VOLUME_TRILHA_MIX, "pico": PICO_TRILHA},
        "sfx": [{"arquivo": item.get("arquivo"),
                 "sfx_id": item["sfx_id"],
                 "instante_seg": item["instante_seg"],
                 "volume": VOLUME_SFX_MIX, "pico": PICO_SFX}
                for item in sfx_escolhidos],
        "ambiente": ({"id": ambiente["id"], "volume": 0.3}
                     if ambiente else None),
    }
    resultado = {
        "status": "ok", "cena_id": cena_id, "emocao": emocao,
        "emocao_original": emocao_bruta,
        "trilha": trilha_saida, "sfx": sfx_escolhidos,
        "ambiente": ambiente,
        "justificativa": " | ".join(justificativa_partes),
        "parametros": {
            "pico_trilha": PICO_TRILHA, "pico_sfx": PICO_SFX,
            "intensidade": intensidade, "variacao_intensidade": variacao,
            "intensidade_por_trecho": dict(INTENSIDADE_POR_TRECHO),
        },
        "plano_mix": plano_mix,
        "arquivos": arquivos,
        "hashes": hashes,
        "recuperado": False,
    }
    resultado["validacao"] = _validar(resultado)
    return resultado


def _validar(resultado: dict) -> dict:
    """Validação item a item da saída (mesmo padrão dos outros agentes)."""
    def item(nome: str, ok: bool, detalhe: str = "") -> dict:
        return {"item": nome, "ok": bool(ok), "detalhe": detalhe}

    trilha = resultado.get("trilha") or {}
    sfx_lista = resultado.get("sfx") or []
    itens = [
        item("status_ok", resultado.get("status") == "ok",
             str(resultado.get("erro") or "")),
        item("trilha_existe", trilha_existe(str(trilha.get("id") or "")),
             str(trilha.get("id") or "")),
        item("mood_bate_com_emocao",
             validar_mood_trilha(str(trilha.get("id") or ""),
                                 str(resultado.get("emocao") or ""))[0]
             if trilha.get("id") else False,
             f"mood {trilha.get('mood')} x emoção {resultado.get('emocao')}"),
        item("sfx_existem", all(sfx_existe(str(s.get("sfx_id") or ""))
                                for s in sfx_lista),
             f"{len(sfx_lista)} SFX"),
        item("instantes_dentro_da_cena", all(
            0 <= float(s.get("instante_seg") or 0) < float(trilha.get("duracao_seg") or 0)
            for s in sfx_lista),
             "instante_seg < duracao_seg em todos os eventos"),
        item("justificativa_presente",
             bool(str(resultado.get("justificativa") or "").strip())),
    ]
    arquivos = resultado.get("arquivos") or {}
    if arquivos:
        itens.append(item("arquivos_gerados_existem", all(
            Path(str(p)).exists() and Path(str(p)).stat().st_size > 1000
            for p in arquivos.values()),
            f"{len(arquivos)} arquivo(s)"))
    ok = all(bool(i.get("ok")) for i in itens)
    return {"ok": ok, "itens": itens}


# ---------------------------------------------------------------------------
# Agente
# ---------------------------------------------------------------------------

class AgenteMusica(AgenteBase):
    nome = "musica"
    descricao = "Trilhas/Música/SFX: seleciona trilha e SFX do catálogo por emoção e gera os WAVs."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        cenas = entrada.get("cenas")
        if isinstance(cenas, list) and cenas:
            self._log(f"início: música de {len(cenas)} cena(s).")
            usados: list[str] = list(entrada.get("usados") or [])
            planos: list[dict] = []
            for cena in cenas:
                plano = selecionar_musica(
                    cena, usados=usados,
                    gerar=bool(entrada.get("gerar", False)),
                    saida_dir=entrada.get("saida_dir"),
                )
                planos.append(plano)
                if plano.get("status") == "ok":
                    usados.append(str((plano.get("trilha") or {}).get("id") or ""))
            ok = all(p.get("status") == "ok" for p in planos)
            resultado: dict = {
                "agente": self.nome,
                "status": "ok" if ok else "erro",
                "cenas": planos,
                "recuperado": False,
            }
            if not ok:
                resultado["erro"] = "; ".join(
                    str(p.get("erro") or "") for p in planos if p.get("status") != "ok")
            resultado["validacao"] = self._validacao([
                self._item("todas_as_cenas_ok", ok, str(resultado.get("erro") or "")),
                self._item("planos_nao_vazios", bool(planos), f"{len(planos)} plano(s)"),
            ])
            self._log(f"concluído: {len(planos)} plano(s), status={resultado['status']}.")
            return resultado

        self._log(f"início: música da cena {entrada.get('cena_id') or '?'} "
                  f"(emoção {entrada.get('emocao') or '?'}).")
        resultado = selecionar_musica(
            entrada,
            gerar=bool(entrada.get("gerar", False)),
            saida_dir=entrada.get("saida_dir"),
        )
        resultado = {"agente": self.nome, **resultado}
        if resultado.get("status") == "ok":
            trilha = resultado.get("trilha") or {}
            self._log(f"concluído: {trilha.get('id')} "
                      f"({trilha.get('titulo')}, {trilha.get('bpm')} bpm) + "
                      f"{len(resultado.get('sfx') or [])} SFX.")
        else:
            self._log(f"erro: {resultado.get('erro')}")
        return resultado


# ---------------------------------------------------------------------------
# Validador
# ---------------------------------------------------------------------------

def validar_musica(plano: dict) -> dict:
    """Valida um plano de música (de ``selecionar_musica`` ou do agente).

    Devolve ``{"veredito": "APROVADO"|"REPROVADO", "motivo": str,
    "itens": [...]}`` — nunca levanta exceção.
    """
    plano = dict(plano or {})
    validacao = _validar(plano) if plano.get("status") != "erro" else {
        "ok": False,
        "itens": [{"item": "status_ok", "ok": False,
                   "detalhe": str(plano.get("erro") or "plano com erro")}],
    }
    itens = validacao.get("itens") or []
    # Arquivos gerados: hash presente e arquivo existe.
    for caminho in (plano.get("arquivos") or {}).values():
        existe = Path(str(caminho)).exists()
        itens.append({"item": f"arquivo_existe:{Path(str(caminho)).name}",
                      "ok": existe, "detalhe": str(caminho)})
    ok_geral = all(bool(i.get("ok")) for i in itens)
    return {
        "veredito": "APROVADO" if ok_geral else "REPROVADO",
        "motivo": "; ".join(i["detalhe"] for i in itens if not i["ok"])
                  or "todas as checagens passaram",
        "cena_id": plano.get("cena_id"),
        "itens": itens,
    }


class AgenteValidadorMusica(AgenteBase):
    nome = "musica_validador"
    descricao = "Validador de Música: confere IDs, emoção x mood e arquivos gerados."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        plano = entrada.get("plano") if isinstance(entrada.get("plano"), dict) else entrada
        self._log(f"início: validar plano de música da cena {plano.get('cena_id') or '?'}")
        resultado = validar_musica(plano)
        saida = {
            "agente": self.nome,
            "status": "ok" if resultado["veredito"] == "APROVADO" else "erro",
            "veredito": resultado["veredito"], "motivo": resultado["motivo"],
            "cena_id": resultado.get("cena_id"), "recuperado": False,
        }
        saida["validacao"] = self._validacao([
            self._item(i["item"], bool(i["ok"]), i.get("detalhe", ""))
            for i in resultado["itens"]
        ])
        self._log(f"concluído: veredito={resultado['veredito']} ({resultado['motivo']}).")
        return saida


__all__ = [
    "AgenteMusica",
    "AgenteValidadorMusica",
    "selecionar_musica",
    "validar_musica",
    "DURACAO_PADRAO_SEG",
    "INTENSIDADE_PADRAO",
]
