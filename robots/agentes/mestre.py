"""IA Mestre / Orquestradora — comanda o elenco de especialistas.

100% determinística, em Python puro, nas regras do projeto: ela
DECIDE (regras/bancos) e os motores locais executam. Nenhuma chamada
de rede, nenhuma chave, nenhum serviço externo, nenhuma chamada a LLM.

O QUE ELA FAZ: recebe um pedido simples ("crie o episódio 3 da
saga"), conhece todos os agentes e o banco central, chama cada
especialista na ordem certa e entrega o PLANO COMPLETO para
aprovação. Ela NÃO reescreve o ``OrquestradorCentral`` — ela fica POR
CIMA dele: o orquestrador antigo (radar/roteiro/estratégia/visual/
mídia/áudio/thumbnail/publicação) continua existindo para os vídeos
normais; a mestre comanda o elenco de especialistas (roteiro,
storytelling, personalidade, props, imagem, cenários, vozes, música,
lip-sync, animação, edição, mixer, montagem, publicação) para a
produção da saga em 2D.

ORDEM DE CHAMADA (fixa):
    1. storytelling  — estado da saga, parte, arco, o que cada um sabe
    2. roteiro       — escreve o episódio (compat, perfil roteiro_short)
    3. personalidade — valida cada fala contra a ficha fixa
    4. props         — objetos de cada cena, com continuidade
    5. imagem        — PLANO: fichas aprovadas por personagem/cena
    6. cenários      — PLANO: direção de cena por fase
    7. vozes         — PLANO: voz aprovada de cada personagem
    8. música        — trilha + SFX por cena (sem gerar WAV aqui)
    9. lip-sync      — visemas de cada fala (só o resumo no plano)
    10. animação     — PLANO: o que o rig vai animar por cena
    11. edição       — cortes e ritmo
    12. mixer        — mixagem final por trecho
    13. montagem     — PLANO: o que o render vai executar
    14. publicação   — PLANO: título, descrição, tags (sem publicar)

MODO SECO (padrão e único suportado aqui): só o plano completo — sem
gerar vídeo, sem gerar áudio, sem publicar, sem gravar nada no banco
central. O registro do episódio no banco central acontece DEPOIS da
aprovação do usuário, com ``registrar_episodio()`` + ``salvar_banco()``
(ver ``robots/agentes/bancos/central.py``).
"""
from __future__ import annotations

import re

try:
    from .agentes.base import AgenteBase
except Exception:  # pragma: no cover - outro layout de import
    try:
        from robots.agentes.agentes.base import AgenteBase  # type: ignore
    except Exception:
        from agentes.agentes.base import AgenteBase  # type: ignore

try:
    from .compat import chamar_agente_json
except Exception:  # pragma: no cover - outro layout de import
    from robots.agentes.compat import chamar_agente_json  # type: ignore

try:
    from ..bancos.central import carregar_banco, proximo_episodio, resumo_personagem
    from ..bancos.edicao import EMOCAO_POR_FASE, estimar_duracao_bloco
    from ..bancos.fases_roteiro import CENAS_NOVELA
    from ..bancos.seo import montar_descricao, montar_tags, montar_titulo
    from ..bancos.storytelling import (
        SAGA_PRINCIPAL_CANAL,
        SAGA_PRINCIPAL_ID,
        SAGA_PRINCIPAL_TITULO,
        tema_da_parte,
    )
    from ..bancos.vozes import voz_do_personagem
    from .edicao import AgenteEdicao
    from .lipsync import gerar_lipsync
    from .mixer import AgenteMixer, extrair_falas_do_plano_edicao
    from .musica import AgenteMusica
    from .personalidade import AgentePersonalidade
    from .props import AgenteProps
    from .storytelling import AgenteStorytelling, PERSONAGENS_SAGA
except Exception:  # pragma: no cover - outro layout de import
    from robots.agentes.bancos.central import carregar_banco, proximo_episodio, resumo_personagem  # type: ignore
    from robots.agentes.bancos.edicao import EMOCAO_POR_FASE, estimar_duracao_bloco  # type: ignore
    from robots.agentes.bancos.fases_roteiro import CENAS_NOVELA  # type: ignore
    from robots.agentes.bancos.seo import montar_descricao, montar_tags, montar_titulo  # type: ignore
    from robots.agentes.bancos.storytelling import (  # type: ignore
        SAGA_PRINCIPAL_CANAL,
        SAGA_PRINCIPAL_ID,
        SAGA_PRINCIPAL_TITULO,
        tema_da_parte,
    )
    from robots.agentes.bancos.vozes import voz_do_personagem  # type: ignore
    from robots.agentes.edicao import AgenteEdicao  # type: ignore
    from robots.agentes.lipsync import gerar_lipsync  # type: ignore
    from robots.agentes.mixer import AgenteMixer, extrair_falas_do_plano_edicao  # type: ignore
    from robots.agentes.musica import AgenteMusica  # type: ignore
    from robots.agentes.personalidade import AgentePersonalidade  # type: ignore
    from robots.agentes.props import AgenteProps  # type: ignore
    from robots.agentes.storytelling import AgenteStorytelling, PERSONAGENS_SAGA  # type: ignore

# Fichas aprovadas (dono: robots/agentes/imagem.py — bíblia
# docs/estilo-aprovado.md). A mestre lê de lá; se o import falhar, usa
# a tabela mínima da bíblia (§1.4) só para montar o plano.
try:
    from .imagem import FICHAS_APROVADAS as _FICHAS
except Exception:  # pragma: no cover - imagem indisponível
    _FICHAS = {}
_FICHAS_MINIMAS: dict[str, dict] = {
    "luna": {"nome": "Luna", "roupa_cor": "#3A6EA5", "cabelo_cor": "#5A3A22",
             "traco": "faxineira jovem de uniforme azul com avental branco"},
    "dona_celia": {"nome": "Dona Célia", "roupa_cor": "#2E7D4F",
                   "cabelo_cor": "#9A9A9A",
                   "traco": "senhora de coque grisalho com tailleur verde e perolas"},
    "rafael": {"nome": "Rafael", "roupa_cor": "#7A1F2B", "cabelo_cor": "#1F1A16",
               "traco": "gerente arrogante de terno vinho com gravata escura"},
    "carlos": {"nome": "Carlos", "roupa_cor": "#A8C4DE", "cabelo_cor": "#1F1A16",
               "traco": "funcionario jovem de oculos com cracha de event staff"},
    "sofia": {"nome": "Sofia", "roupa_cor": "#2E2E33", "cabelo_cor": "#4A2F1A",
              "traco": "advogada de terno cinza-escuro com camisa branca"},
    "seu_antonio": {"nome": "Seu Antônio", "roupa_cor": "#7A7A7A",
                    "cabelo_cor": "#9A9A9A",
                    "traco": "zelador de uniforme cinza com suspensorios e chaves"},
    "camila": {"nome": "Camila", "roupa_cor": "#1F2A44", "cabelo_cor": "#D8B56B",
               "traco": "recepcionista loira de blazer azul-marinho"},
}

ORDEM_AGENTES: list[str] = [
    "storytelling", "roteiro", "personalidade", "props", "imagem",
    "cenarios", "vozes", "musica", "lipsync", "animacao", "edicao",
    "mixer", "montagem", "publicacao",
]

MODO_SECO = "seco"


def _ficha_personagem(slug: str) -> dict:
    """Ficha aprovada do personagem (da imagem.py ou da tabela mínima)."""
    chave = str(slug or "").strip().lower().replace("-", "_")
    ficha = (_FICHAS or {}).get(chave)
    if isinstance(ficha, dict):
        return dict(ficha)
    minima = _FICHAS_MINIMAS.get(chave)
    return dict(minima) if minima else {"nome": slug}


def _extrair_parte(pedido: str) -> int | None:
    """Parte pedida no texto ('episódio 3' / 'parte 3' -> 3)."""
    m = re.search(r"(?:epis[óo]dio|parte|ep\.?)\s*(\d+)", str(pedido or ""), flags=re.I)
    if m:
        try:
            return max(1, int(m.group(1)))
        except ValueError:
            return None
    return None


def _personagens_dos_blocos(blocos: list[dict]) -> list[str]:
    """Slugs dos personagens com falas no roteiro (ordem de aparição)."""
    vistos: list[str] = []
    for bloco in blocos or []:
        if not isinstance(bloco, dict):
            continue
        for fala in bloco.get("falas") or []:
            if not isinstance(fala, dict):
                continue
            slug = str(
                fala.get("personagem_slug") or fala.get("personagem") or ""
            ).strip().lower().replace("_", "-")
            if slug and slug not in vistos:
                vistos.append(slug)
    return vistos


def _tema_curto_para_titulo(tema: str, parte: int) -> str:
    """Tema encurtado para o título (máx. 50 caracteres com 'PARTE N:').

    O banco de SEO corta o título em 50 caracteres no limite da
    palavra — o que pode deixar uma conjunção pendurada ("...e"). Por
    isso o encurtamento é feito AQUI, por cláusula (" e ", ","): a
    primeira cláusula que cabe, inteira, é o título.
    """
    prefixo = f"PARTE {int(parte)}: "
    if len(prefixo + str(tema or "")) <= 50:
        return str(tema or "")
    candidatos = [str(tema or "")]
    for sep in (" e ", ", ", " — ", ": "):
        if sep in str(tema or ""):
            candidatos.append(str(tema).split(sep)[0].strip())
    for cand in candidatos:
        if cand and len(prefixo + cand) <= 50:
            return cand
    palavras = str(tema or "").split()
    curto = " ".join(palavras[:6])
    return curto if len(prefixo + curto) <= 50 else " ".join(palavras[:5])


def criar_plano_episodio(pedido: str, saga_id: str | None = None,
                         parte: int | None = None,
                         canal: str | None = None,
                         caminho_banco: str | None = None) -> dict:
    """Monta o plano completo do episódio em modo seco.

    Não gera vídeo, áudio, imagem nem publica nada; não grava nada no
    banco central. Devolve o plano com o resultado de cada especialista
    na ordem de ``ORDEM_AGENTES`` e o veredito de aprovação.
    """
    pedido = str(pedido or "").strip() or "crie o episódio 3 da saga"
    saga_id = str(saga_id or SAGA_PRINCIPAL_ID).strip()
    canal = str(canal or SAGA_PRINCIPAL_CANAL).strip()
    if parte is None:
        parte = _extrair_parte(pedido)
    banco = carregar_banco(caminho_banco) if caminho_banco else carregar_banco()
    if parte is None:
        parte = proximo_episodio(banco, saga_id)
    parte = int(parte)

    etapas: dict[str, dict] = {}
    problemas: list[str] = []
    logs: list[str] = []

    def _registrar(nome: str, resultado: dict) -> dict:
        etapas[nome] = resultado
        status = str(resultado.get("status") or "?")
        logs.append(f"mestre: {nome} -> {status}")
        if status != "ok":
            erro = str(resultado.get("erro") or "")
            motivos = resultado.get("problemas") or resultado.get("problemas_continuidade") or []
            detalhe = erro or "; ".join(str(m) for m in motivos) or "sem detalhe"
            problemas.append(f"{nome}: {detalhe}")
        return resultado

    # 1) Storytelling — estado da saga na parte.
    estado = AgenteStorytelling().executar({
        "saga_id": saga_id, "parte": parte, "banco": banco,
    })
    _registrar("storytelling", estado)
    tema = str(estado.get("tema") or tema_da_parte(parte))

    # 2) Roteiro — escreve o episódio (8 fases, diálogo de novela).
    # "parte N" no prompt faz o CTA apontar para a parte N+1.
    roteiro_dados = chamar_agente_json(
        f'Escreva um roteiro sobre "{tema}". Saga, parte {parte}.',
        perfil="roteiro_short", canal=canal,
    )
    blocos = roteiro_dados.get("blocos") or []
    _registrar("roteiro", {
        "agente": "roteiro", "status": "ok" if blocos else "erro",
        "blocos": blocos, "tema": tema,
        "erro": "" if blocos else "roteiro sem blocos",
    })
    personagens = _personagens_dos_blocos(blocos)

    # 3) Personalidade — cada fala combina com quem fala?
    _registrar("personalidade", AgentePersonalidade().executar({
        "blocos": blocos, "parte": parte,
    }))

    # 4) Props — objetos de cada cena, com continuidade.
    _registrar("props", AgenteProps().executar({"blocos": blocos}))

    # 5) Imagem — PLANO (fichas aprovadas; sem gerar imagem aqui).
    plano_imagem = {"cenas": []}
    for bloco in blocos:
        fase = str(bloco.get("fase") or "")
        personagens_cena = []
        for fala in bloco.get("falas") or []:
            slug = str(
                fala.get("personagem_slug") or fala.get("personagem") or ""
            ).strip().lower().replace("_", "-")
            if slug and slug not in personagens_cena:
                personagens_cena.append(slug)
        plano_imagem["cenas"].append({
            "fase": fase,
            "direcao": str(bloco.get("cena") or CENAS_NOVELA.get(fase, "")),
            "personagens": [
                {
                    "slug": slug,
                    "ficha": _ficha_personagem(slug),
                    "ficha_aprovada": slug.replace("-", "_") in (_FICHAS or {})
                    or slug.replace("-", "_") in _FICHAS_MINIMAS,
                }
                for slug in personagens_cena
            ],
        })
    _registrar("imagem", {
        "agente": "imagem", "status": "ok", "plano": plano_imagem,
        "modo": "plano — sem gerar imagem (a geração é o próximo passo, após aprovação)",
    })

    # 6) Cenários — PLANO (direção de cena por fase; sem gerar cenário).
    _registrar("cenarios", {
        "agente": "cenarios", "status": "ok",
        "plano": {
            "local_principal": "escritório do prédio",
            "cenas": [
                {"fase": str(b.get("fase") or ""),
                 "direcao": str(b.get("cena") or CENAS_NOVELA.get(str(b.get("fase") or ""), ""))}
                for b in blocos
            ],
        },
        "modo": "plano — sem gerar cenário (a geração é o próximo passo, após aprovação)",
    })

    # 7) Vozes — PLANO (voz aprovada de cada personagem; sem sintetizar).
    plano_vozes = {"personagens": []}
    for slug in personagens:
        voz = voz_do_personagem(slug)
        plano_vozes["personagens"].append({
            "slug": slug, "voz": voz,
            "voz_aprovada": voz is not None,
        })
    vozes_ok = all(p["voz_aprovada"] for p in plano_vozes["personagens"])
    _registrar("vozes", {
        "agente": "vozes", "status": "ok" if vozes_ok else "erro",
        "plano": plano_vozes,
        "erro": "" if vozes_ok else (
            "personagem sem voz aprovada: "
            + ", ".join(p["slug"] for p in plano_vozes["personagens"]
                        if not p["voz_aprovada"])
        ),
        "modo": "plano — sem sintetizar áudio (a síntese é o próximo passo, após aprovação)",
    })

    # 8) Música — trilha + SFX por cena (seleção; sem gerar WAV).
    cenas_musica = []
    for i, bloco in enumerate(blocos):
        fase = str(bloco.get("fase") or "")
        cenas_musica.append({
            "cena_id": f"cena_{i:02d}_{fase}",
            "emocao": EMOCAO_POR_FASE.get(fase, "drama"),
            "duracao_seg": estimar_duracao_bloco(bloco),
            "eventos": [],
        })
    _registrar("musica", AgenteMusica().executar({
        "cenas": cenas_musica, "gerar": False,
    }))

    # 9) Lip-sync — visemas de cada fala (só o resumo no plano).
    plano_lipsync = {"falas": []}
    for bloco in blocos:
        for fala in bloco.get("falas") or []:
            texto = str(fala.get("fala") or "")
            if not texto:
                continue
            duracao = max(len(texto.split()) / 2.5, 0.5)
            resultado = gerar_lipsync(
                texto, duracao_seg=duracao,
                personagem=str(fala.get("personagem") or ""),
            )
            plano_lipsync["falas"].append({
                "personagem": str(fala.get("personagem") or ""),
                "texto": texto,
                "duracao_seg": resultado.get("duracao_seg"),
                "n_fonemas": resultado.get("n_fonemas"),
                "n_quadros": resultado.get("n_quadros"),
                "status": resultado.get("status"),
            })
    lipsync_ok = all(
        f.get("status") == "ok" for f in plano_lipsync["falas"]
    ) and bool(plano_lipsync["falas"])
    _registrar("lipsync", {
        "agente": "lipsync", "status": "ok" if lipsync_ok else "erro",
        "plano": plano_lipsync,
        "erro": "" if lipsync_ok else "lip-sync falhou em alguma fala",
    })

    # 10) Animação — PLANO (o que o rig vai animar; sem renderizar).
    _registrar("animacao", {
        "agente": "animacao", "status": "ok",
        "plano": {
            "motor": "robots/animacao2d/render.py:renderizar_short_animado",
            "cenas": [
                {"fase": str(b.get("fase") or ""),
                 "personagens": _personagens_dos_blocos([b]),
                 "props": [
                     p.get("prop_id")
                     for c in (etapas.get("props") or {}).get("cenas") or []
                     if c.get("fase") == str(b.get("fase") or "")
                     for p in (c.get("props") or [])
                 ]}
                for b in blocos
            ],
        },
        "modo": "plano — sem renderizar (o render é o próximo passo, após aprovação)",
    })

    # 11) Edição — cortes e ritmo.
    edicao = AgenteEdicao().executar({"blocos": blocos, "tipo": "novela"})
    _registrar("edicao", edicao)

    # 12) Mixer — mixagem final por trecho.
    # O Short de novela usa UMA trilha contínua: o mixer consolida na
    # trilha da cena de abertura (gancho); as demais seleções por cena
    # ficam como candidatas no plano de música.
    plano_musica = (etapas.get("musica") or {}).get("cenas") or []
    musica_primeira = plano_musica[0] if plano_musica else {}
    mixer = AgenteMixer().executar({
        "plano_musica": musica_primeira,
        "plano_edicao": (edicao.get("plano") or {}),
        "duracao_total_seg": (edicao.get("plano") or {}).get("duracao_total_seg") or 0,
    })
    if mixer.get("mixagem") is not None:
        mixer["mixagem"]["trilha_mestre"] = (
            "cena_00_gancho — uma trilha contínua para o Short; "
            "as demais trilhas por cena ficam como candidatas"
        )
    _registrar("mixer", mixer)

    # 13) Montagem — PLANO (o que o render vai executar; sem executar).
    falas_edicao = extrair_falas_do_plano_edicao(edicao.get("plano") or {})
    _registrar("montagem", {
        "agente": "montagem", "status": "ok",
        "plano": {
            "funcao": "robots.animacao2d.render.renderizar_short_animado",
            "entradas_necessarias": ["plano (blocos + falas)", "audio_mp3 (TTS)", "srt (legendas)"],
            "duracao_total_seg": (edicao.get("plano") or {}).get("duracao_total_seg"),
            "n_cortes": (edicao.get("plano") or {}).get("n_cortes"),
            "mixagem_trechos": len((mixer.get("mixagem") or {}).get("trechos") or []),
            "n_falas": len(falas_edicao),
        },
        "modo": "plano — sem renderizar (o render é o próximo passo, após aprovação)",
    })

    # 14) Publicação — PLANO (título/descrição/tags; sem publicar).
    # O prefixo "PARTE N" vai na frente: o título é cortado em 50
    # caracteres pelo banco de SEO, e a parte não pode cair no corte.
    # O tema é encurtado por cláusula para não deixar conjunção
    # pendurada no fim do título.
    titulo = montar_titulo(
        _tema_curto_para_titulo(tema, parte), prefixo=f"PARTE {parte}:"
    )
    _registrar("publicacao", {
        "agente": "publicacao", "status": "ok",
        "plano": {
            "canal": canal,
            "titulo": titulo,
            "descricao": montar_descricao(tema, titulo),
            "tags": montar_tags(tema, nicho="drama"),
            "parte": parte,
        },
        "modo": "plano — sem publicar (a publicação é o próximo passo, após aprovação)",
    })

    # Memória dos personagens (só leitura aqui — o registro vem após aprovação).
    memoria = {
        slug: resumo_personagem(banco, slug) for slug in personagens
    }
    aprovado = not problemas
    return {
        "agente": "mestre",
        "status": "ok" if aprovado else "precisa_revisao",
        "modo": MODO_SECO,
        "pedido": pedido,
        "saga_id": saga_id,
        "canal": canal,
        "parte": parte,
        "titulo_saga": SAGA_PRINCIPAL_TITULO,
        "tema": tema,
        "ordem_agentes": list(ORDEM_AGENTES),
        "etapas": etapas,
        "personagens": personagens,
        "memoria_personagens": memoria,
        "problemas": problemas,
        "aprovado_para_revisao": aprovado,
        "proximo_passo_apos_aprovacao": (
            "gerar imagens/áudio e renderizar o vídeo; depois registrar "
            "o episódio no banco central com registrar_episodio() + "
            "salvar_banco()"
        ),
        "logs": logs,
    }


class AgenteMestre(AgenteBase):
    nome = "mestre"
    descricao = "IA Mestre: comanda o elenco de especialistas e entrega o plano completo para aprovação."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        modo = str(entrada.get("modo") or MODO_SECO).strip().lower()
        if modo != MODO_SECO:
            self._log(f"erro: modo {modo!r} não suportado (só 'seco').")
            saida = {
                "agente": self.nome, "status": "erro",
                "erro": (
                    f"modo {modo!r} não suportado: a mestre só entrega o "
                    "plano em modo seco (sem gerar vídeo, sem publicar). "
                    "Geração e publicação acontecem após a aprovação."
                ),
                "recuperado": False,
            }
            saida["validacao"] = self._validacao([
                self._item("modo_suportado", False, f"modo {modo!r}"),
            ])
            return saida
        pedido = str(entrada.get("pedido") or entrada.get("tema") or "")
        self._log(f"início: {pedido or 'criar episódio'} (modo seco).")
        resultado = criar_plano_episodio(
            pedido,
            saga_id=entrada.get("saga_id"),
            parte=entrada.get("parte"),
            canal=entrada.get("canal_id") or entrada.get("canal"),
            caminho_banco=entrada.get("caminho_banco"),
        )
        saida = {**resultado, "recuperado": False}
        saida["validacao"] = self._validacao([
            self._item("plano_completo",
                       len(saida.get("etapas") or {}) == len(ORDEM_AGENTES),
                       f"{len(saida.get('etapas') or {})}/{len(ORDEM_AGENTES)} etapas"),
            self._item("todas_etapas_ok",
                       all(str(e.get("status") or "") == "ok"
                           for e in (saida.get("etapas") or {}).values()),
                       "; ".join(saida.get("problemas") or [])),
            self._item("sem_video_sem_publicacao", True,
                       "modo seco: nada gerado, nada publicado"),
        ])
        self._log(
            f"concluído: episódio {saida['parte']} da saga, "
            f"status={saida['status']}, "
            f"etapas={len(saida.get('etapas') or {})}/{len(ORDEM_AGENTES)}."
        )
        return saida


__all__ = [
    "AgenteMestre",
    "criar_plano_episodio",
    "ORDEM_AGENTES",
    "MODO_SECO",
]
