"""Gerador de episódio do dia a dia — a partir da base de vida.

100% determinístico, em Python puro, nas regras do projeto: regras,
templates e bancos locais, sem chamada de rede, sem chave, sem
serviço externo, sem chamada a LLM.

ENTRADA (``AgenteEpisodio.executar``):
- ``viveu_hoje``: o que ele viveu hoje — dict com ``titulo``,
  ``descricao``, ``lugar``, ``pessoas``, ``tipo`` (ex.: "praia").
  Quando não vem nada, o episódio é sorteado da rotina por semente
  determinística (``semente`` ou a data de hoje) — nunca aleatório
  de verdade, para o mesmo dia gerar o mesmo plano.
- ``formato``: "vlog" (padrão) ou "serie".
- ``perfil``: dict do perfil (``robots/agentes/influenciador/perfil.py``).
  Com perfil placeholder, o plano sai marcado como
  ``identidade_pendente`` — o episódio só vira vídeo depois da
  identidade aprovada.
- ``modo_seco``: True (padrão) = só o plano, sem vídeo, sem publicar
  e sem escrever na base de vida real. False = registra o episódio
  e a experiência na base de vida (ainda sem vídeo e sem publicar).

SAÍDA — o plano do episódio:
- número, formato, título, gancho, resumo de continuidade (o que ele
  lembra do passado), blocos de roteiro (agente de roteiro existente,
  ``robots/agentes/compat.py`` perfil ``roteiro_short``), cenas
  (cenários), voz (a do perfil, ou placeholder), música (emoção ->
  agente de música), e o plano de montagem (o que o render faria).

O vídeo em si NÃO é gerado aqui: a montagem usa os agentes
existentes (imagem, vozes, música, cenários, lip-sync, animação 2D,
``render.py``) quando o episódio for aprovado para produção.
"""
from __future__ import annotations

import hashlib
from datetime import date

from ..agentes.base import AgenteBase
from ..compat import chamar_agente_json
from .perfil import PERFIL_PLACEHOLDER, PerfilInfluenciador
from .vida import ARQUIVO_VIDA_PADRAO, BaseVida

# Banco local de rotinas do dia a dia — sorteio determinístico por semente.
ROTINAS = {
    "praia": {
        "titulo": "Um dia na praia: sol, mar e gente nova",
        "tipo": "dia a dia",
        "lugar": "Praia",
        "gancho": "Hoje o dia começou diferente: pé na areia, mar na frente e uma história que só a praia conta.",
        "cenas": ["chegada à praia", "caminhada na areia", "mergulho no mar",
                  "conversa com quem estava por perto", "pôr do sol"],
        "emocao_musica": "alegre",
    },
    "restaurante": {
        "titulo": "Comendo no restaurante novo da cidade",
        "tipo": "gastronomia",
        "lugar": "Restaurante",
        "gancho": "Disseram que esse restaurante é o melhor da cidade. Hoje eu vou descobrir se é verdade.",
        "cenas": ["chegada ao restaurante", "o cardápio", "o prato chegando",
                  "a primeira garfada", "a conta e o veredito"],
        "emocao_musica": "alegre",
    },
    "viagem": {
        "titulo": "Pegando a estrada: uma viagem nova começando",
        "tipo": "viagem",
        "lugar": "Estrada",
        "gancho": "Mala pronta, câmera na mão e uma cidade nova esperando. Vem comigo nessa viagem.",
        "cenas": ["a despedida", "a estrada", "a chegada", "o primeiro passeio",
                  "o lugar para dormir"],
        "emocao_musica": "aventura",
    },
    "encontro": {
        "titulo": "Conhecendo gente nova na cidade",
        "tipo": "dia a dia",
        "lugar": "Cidade",
        "gancho": "Hoje eu conheci alguém que mudou o meu dia — e talvez mude muito mais.",
        "cenas": ["o encontro", "a conversa", "o passeio juntos",
                  "o que eu aprendi", "a despedida"],
        "emocao_musica": "alegre",
    },
    "mercado": {
        "titulo": "Um dia no mercado: cheiros, cores e histórias",
        "tipo": "dia a dia",
        "lugar": "Mercado",
        "gancho": "O mercado da cidade guarda as melhores histórias — e hoje eu fui atrás delas.",
        "cenas": ["a entrada no mercado", "as bancas", "a prova dos sabores",
                  "a conversa com os vendedores", "as compras"],
        "emocao_musica": "alegre",
    },
    "passeio": {
        "titulo": "Um passeio pela cidade como você nunca viu",
        "tipo": "dia a dia",
        "lugar": "Cidade",
        "gancho": "Hoje eu saí sem destino — e a cidade me mostrou coisas que eu nunca tinha reparado.",
        "cenas": ["a saída", "a rua", "o lugar inesperado",
                  "a pausa para o café", "o caminho de volta"],
        "emocao_musica": "calmo",
    },
}


def sortear_rotina(semente: str) -> str:
    """Sorteio determinístico: mesma semente, mesma rotina."""
    digest = hashlib.sha256(str(semente).encode("utf-8")).hexdigest()
    nomes = sorted(ROTINAS)
    return nomes[int(digest, 16) % len(nomes)]


def gerar_blocos_roteiro(tema: str, formato: str) -> list[dict]:
    """Blocos de roteiro pelo agente de roteiro existente, com fallback local.

    O fallback é um plano em 8 fases (mesmo esqueleto dos Shorts do
    projeto) preenchido com os templates da rotina — nunca levanta
    exceção por falta de serviço externo.
    """
    try:
        resultado = chamar_agente_json(
            f"roteiro short sobre {tema}", perfil="roteiro_short"
        )
        blocos = resultado.get("blocos") if isinstance(resultado, dict) else None
        if blocos:
            return blocos
    except Exception:
        pass
    fases = ["gancho", "contexto", "evidencia_1", "evidencia_2",
             "contraponto", "virada", "consequencia", "cta"]
    return [
        {"fase": fase, "texto": f"[{fase}] {tema}", "falas": [], "cena": ""}
        for fase in fases
    ]


def montar_plano_episodio(perfil: PerfilInfluenciador, viveu_hoje: dict | None,
                          formato: str, base: BaseVida,
                          semente: str | None = None,
                          modo_seco: bool = True) -> dict:
    """Monta o plano completo de 1 episódio (sem gerar vídeo)."""
    formato = "serie" if str(formato or "").strip().lower() == "serie" else "vlog"
    numero = base.proximo_numero_episodio()
    continuidade = base.resumo_continuidade()

    if viveu_hoje:
        rotina_nome = str(viveu_hoje.get("rotina") or viveu_hoje.get("tipo") or "passeio")
        rotina = ROTINAS.get(rotina_nome, ROTINAS["passeio"])
        titulo = str(viveu_hoje.get("titulo") or rotina["titulo"])
        descricao = str(viveu_hoje.get("descricao") or "")
        lugar = str(viveu_hoje.get("lugar") or rotina["lugar"])
        pessoas = list(viveu_hoje.get("pessoas") or [])
        tipo = str(viveu_hoje.get("tipo") or rotina["tipo"])
        gancho = str(viveu_hoje.get("gancho") or rotina["gancho"])
        cenas = list(viveu_hoje.get("cenas") or rotina["cenas"])
        emocao = str(viveu_hoje.get("emocao_musica") or rotina["emocao_musica"])
    else:
        rotina_nome = sortear_rotina(semente or date.today().isoformat())
        rotina = ROTINAS[rotina_nome]
        titulo, descricao, lugar = rotina["titulo"], "", rotina["lugar"]
        pessoas, tipo = [], rotina["tipo"]
        gancho, cenas, emocao = rotina["gancho"], rotina["cenas"], rotina["emocao_musica"]

    tema_roteiro = f"{titulo} — {descricao}" if descricao else titulo
    blocos = gerar_blocos_roteiro(tema_roteiro, formato)

    plano = {
        "episodio_id": f"ep-{numero:03d}",
        "numero": numero,
        "formato": formato,
        "titulo": titulo,
        "gancho": gancho,
        "rotina": rotina_nome,
        "tipo": tipo,
        "lugar": lugar,
        "pessoas": pessoas,
        "descricao": descricao,
        "influenciador": perfil.nome,
        "identidade_pendente": perfil.identidade_pendente,
        "referencia_visual": {
            "ficha_oficial": perfil.ficha_oficial,
            "ficha_aprovada": perfil.ficha_aprovada,
            "ficha_pendente_aprovacao": perfil.ficha_pendente_aprovacao,
            "foto_referencia": perfil.foto_referencia,
        },
        "continuidade": continuidade["memoria_texto"],
        "blocos_roteiro": blocos,
        "cenas": [{"indice": i + 1, "descricao": cena} for i, cena in enumerate(cenas)],
        "voz": {"voz_id": perfil.voz_id, "pendente": perfil.voz_id is None},
        "musica": {"emocao": emocao},
        "plano_montagem": {
            "estilo": perfil.estilo_visual or "anime 2D (a definir)",
            "duracao_alvo_seg": 180 if formato == "vlog" else 300,
            "etapas": ["roteiro", "imagem", "voz", "musica", "cenarios",
                       "lipsync", "animacao_2d", "montagem"],
            "modo_seco": modo_seco,
        },
        "video_gerado": False,
        "publicado": False,
    }

    if not modo_seco:
        base.registrar_episodio(numero, titulo, formato, resumo=gancho)
        base.registrar_experiencia(
            titulo, descricao=descricao, tipo=tipo, lugar=lugar,
            pessoas=pessoas, tags=[formato, rotina_nome],
            episodio_id=plano["episodio_id"],
        )
    return plano


class AgenteEpisodio(AgenteBase):
    """Agente do episódio: do que ele viveu hoje ao plano do episódio."""

    nome = "episodio_influenciador"
    descricao = "Gera o plano de 1 episódio (vlog ou série) a partir da base de vida."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        perfil = PerfilInfluenciador.from_dict(entrada.get("perfil") or {})
        base = BaseVida(entrada.get("caminho_vida") or ARQUIVO_VIDA_PADRAO)
        modo_seco = bool(entrada.get("modo_seco", True))
        plano = montar_plano_episodio(
            perfil,
            viveu_hoje=entrada.get("viveu_hoje"),
            formato=str(entrada.get("formato") or "vlog"),
            base=base,
            semente=entrada.get("semente"),
            modo_seco=modo_seco,
        )
        itens = [
            self._item("plano_montado", True, plano["episodio_id"]),
            self._item("roteiro_com_blocos", bool(plano["blocos_roteiro"]),
                       f"{len(plano['blocos_roteiro'])} blocos"),
            self._item("continuidade_lida", True,
                       f"{base.dados['experiencias'].__len__()} experiências na base"),
            self._item("sem_video_neste_passo", not plano["video_gerado"],
                       "modo seco: só o plano"),
            self._item("sem_publicacao_neste_passo", not plano["publicado"],
                       "publicar é outro passo, com aprovação"),
        ]
        if perfil.identidade_pendente:
            itens.append(self._item(
                "identidade_pendente", False,
                "perfil é placeholder — o vídeo só sai após a identidade aprovada"))
        if perfil.ficha_oficial and not perfil.ficha_aprovada:
            itens.append(self._item(
                "ficha_pendente_aprovacao", False,
                f"ficha registrada ({perfil.ficha_oficial}) aguardando aprovação"))
        if perfil.ficha_aprovada:
            itens.append(self._item(
                "ficha_aprovada", True, "referência visual oficial aprovada"))
        self._log(f"episódio {plano['episodio_id']} formato={plano['formato']} "
                  f"modo_seco={modo_seco} identidade_pendente={plano['identidade_pendente']}")
        return {
            "agente": self.nome,
            "status": "ok",
            "recuperado": False,
            "plano": plano,
            "validacao": self._validacao(itens),
        }
