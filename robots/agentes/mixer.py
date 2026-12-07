"""Agente Mixer — etapa do elenco de especialistas.

100% determinístico, em Python puro, nas regras do projeto: banco
``robots/agentes/bancos/mixer.py`` em cima da trava de áudio
(PICO_SFX 0.95, PICO_TRILHA 0.82). Nenhuma chamada de rede, nenhuma
chave, nenhum serviço externo, nenhuma chamada a LLM.

O QUE ELE FAZ: recebe o plano de áudio do agente de música
(``plano_mix``: trilha + SFX + ambiente) e os trechos de fala do
plano de edição, e define a mixagem final — volumes de voz/trilha/SFX
por trecho, alvo de loudness (-14 LUFS, padrão YouTube Shorts) e o
que fica por cima (voz > SFX > trilha > ambiente). NÃO muda nenhum
pico: a trava de áudio continua valendo.

ENTRADA:
    {
      "plano_musica": {...},            # saída do agente de música
      "falas": [                        # trechos de fala (plano de edição)
        {"inicio_seg": 0.0, "fim_seg": 3.2, "personagem": "luna"},
      ],
      "duracao_total_seg": 62.0,
    }

SAÍDA:
    {
      "agente": "mixer", "status": "ok" | "erro",
      "mixagem": {"trechos": [...], "alvo_loudness_lufs": -14.0,
                  "teto_pico_dbtp": -1.0, "picos": {...}},
      "problemas": [...],
      "validacao": {"ok": bool, "itens": [...]}, "recuperado": False,
    }

LIGAÇÃO COM OS OUTROS AGENTES:
- Anterior (música): recebe ``plano_mix`` (IDs exatos, arquivos,
  instantes dos SFX) — nunca troca um ID.
- Anterior (edição): recebe os trechos de fala com início/fim — o
  ducking segue esses tempos.
- Próximo (montagem): entrega a mixagem por trecho — o render aplica
  os volumes com ffmpeg amix/loudnorm, nos mesmos valores que a
  montagem já usa (trilha 0.45 sem fala / 0.25 com fala, SFX 1.0,
  voz 1.0).
"""
from __future__ import annotations

try:
    from .agentes.base import AgenteBase
except Exception:  # pragma: no cover - outro layout de import
    try:
        from robots.agentes.agentes.base import AgenteBase  # type: ignore
    except Exception:
        from agentes.agentes.base import AgenteBase  # type: ignore

try:
    from ..bancos.mixer import plano_mixagem, validar_mixagem
except Exception:  # pragma: no cover - outro layout de import
    from robots.agentes.bancos.mixer import plano_mixagem, validar_mixagem  # type: ignore


def extrair_falas_do_plano_edicao(plano_edicao: dict) -> list[dict]:
    """Trechos de fala do plano de edição: [{inicio_seg, fim_seg, personagem}]."""
    falas: list[dict] = []
    for bloco in (plano_edicao or {}).get("blocos") or []:
        for seg in bloco.get("segmentos") or []:
            if not isinstance(seg, dict):
                continue
            falas.append({
                "inicio_seg": float(seg.get("inicio_seg") or 0),
                "fim_seg": float(seg.get("fim_seg") or 0),
                "personagem": str(seg.get("personagem") or ""),
                "fase": str(bloco.get("fase") or ""),
            })
    return sorted(falas, key=lambda f: f["inicio_seg"])


class AgenteMixer(AgenteBase):
    nome = "mixer"
    descricao = "Mixer: define a mixagem final (volumes por trecho, loudness, prioridade)."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        plano_musica = entrada.get("plano_musica")
        if not isinstance(plano_musica, dict) or not plano_musica.get("plano_mix"):
            self._log("erro: mixer sem plano de música (plano_musica.plano_mix).")
            saida = {
                "agente": self.nome, "status": "erro",
                "erro": "mixer precisa do plano de música (entrada['plano_musica'])",
                "mixagem": {"trechos": []},
                "problemas": ["sem plano de música"], "recuperado": False,
            }
            saida["validacao"] = self._validacao([
                self._item("plano_musica_presente", False, "entrada sem plano_musica"),
            ])
            return saida
        falas = entrada.get("falas")
        if not isinstance(falas, list):
            falas = extrair_falas_do_plano_edicao(entrada.get("plano_edicao") or {})
        try:
            duracao = float(entrada.get("duracao_total_seg") or 0)
        except (TypeError, ValueError):
            duracao = 0.0
        if duracao <= 0 and falas:
            duracao = max(float(f.get("fim_seg") or 0) for f in falas)
        self._log(f"início: mixagem de {len(falas)} trecho(s) de fala, {duracao}s.")
        mixagem = plano_mixagem(plano_musica, falas, duracao)
        problemas = validar_mixagem(mixagem)
        saida = {
            "agente": self.nome,
            "status": "ok" if not problemas else "erro",
            "mixagem": mixagem,
            "problemas": problemas,
            "recuperado": False,
        }
        saida["validacao"] = self._validacao([
            self._item("status_ok", saida["status"] == "ok",
                       "; ".join(problemas)),
            self._item("trechos_presentes", bool(mixagem.get("trechos")),
                       f"{mixagem.get('n_trechos')} trecho(s)"),
            self._item("picos_na_trava",
                       not any("acima da trava" in p for p in problemas),
                       "voz 0.95 / SFX 0.95 / trilha 0.82"),
            self._item("ducking_aplicado",
                       not any("ducking" in p for p in problemas),
                       "trilha 0.25 com fala, 0.45 sem fala"),
        ])
        self._log(
            f"concluído: {mixagem.get('n_trechos')} trecho(s), "
            f"alvo {mixagem.get('alvo_loudness_lufs')} LUFS, status={saida['status']}."
        )
        return saida


def validar_mixer(mixagem: dict) -> dict:
    """Valida um plano de mixagem (de ``plano_mixagem`` ou do agente).

    Devolve {"veredito": "APROVADO"|"REPROVADO", "motivo": str, "itens": [...]}.
    """
    mixagem = dict(mixagem or {})
    problemas = validar_mixagem(mixagem)
    itens = [
        {"item": "trechos_presentes", "ok": bool(mixagem.get("trechos")),
         "detalhe": f"{len(mixagem.get('trechos') or [])} trecho(s)"},
        {"item": "sem_problemas", "ok": not problemas,
         "detalhe": "; ".join(problemas)},
    ]
    ok_geral = all(bool(i.get("ok")) for i in itens)
    return {
        "veredito": "APROVADO" if ok_geral else "REPROVADO",
        "motivo": "; ".join(problemas) or "todas as checagens passaram",
        "itens": itens,
    }


class AgenteValidadorMixer(AgenteBase):
    nome = "mixer_validador"
    descricao = "Validador de Mixer: confere picos na trava, ducking e volumes."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        mixagem = entrada.get("mixagem") if isinstance(entrada.get("mixagem"), dict) else entrada
        self._log("início: validar plano de mixagem")
        resultado = validar_mixer(mixagem)
        saida = {
            "agente": self.nome,
            "status": "ok" if resultado["veredito"] == "APROVADO" else "erro",
            "veredito": resultado["veredito"], "motivo": resultado["motivo"],
            "recuperado": False,
        }
        saida["validacao"] = self._validacao([
            self._item(i["item"], bool(i["ok"]), i.get("detalhe", ""))
            for i in resultado["itens"]
        ])
        self._log(f"concluído: veredito={resultado['veredito']} ({resultado['motivo']}).")
        return saida


__all__ = [
    "AgenteMixer",
    "AgenteValidadorMixer",
    "extrair_falas_do_plano_edicao",
    "validar_mixer",
]
