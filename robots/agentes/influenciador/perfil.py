"""Perfil do personagem-influenciador — estrutura e espaço reservado.

100% determinístico, em Python puro, nas regras do projeto: regras,
templates e bancos locais, sem chamada de rede, sem chave, sem
serviço externo, sem chamada a LLM.

ATENÇÃO — PLACEHOLDER OBRIGATÓRIO: a identidade do influenciador
(gênero, idade, estilo, nome definitivo) AINDA NÃO foi decidida pelo
usuário. Este módulo NÃO inventa identidade: o perfil padrão é um
espaço reservado explícito (``PERFIL_PLACEHOLDER``, nome
"Influenciador Exemplo", ``placeholder=True``, ``aprovado=False``) e
toda saída que depende da identidade carrega o aviso
``identidade_pendente``. Só o usuário decide a identidade; quando ele
decidir, o perfil real é preenchido com ``criar_perfil()`` e aprovado
com ``aprovar_perfil()`` — nunca por este módulo sozinho.

DECISÃO DO USUÁRIO (06/12/2026 ~15:17) — registrada, não inventada:
- Podem ser DOIS influenciadores (um homem e uma mulher), mas o
  trabalho começa especificamente com o HOMEM, como teste. A mulher
  fica para depois.
- Influenciador 1: HOMEM, 28 ANOS (a mesma idade do usuário),
  ATLÉTICO, BASEADO NO PRÓPRIO USUÁRIO (Jhonatan) — um personagem 2D
  dele mesmo. Nome ainda não definido (não inventar). A foto de
  referência dele AINDA NÃO CHEGOU: NÃO gerar a ficha dele antes da
  foto chegar — a ficha tem que ser baseada na foto dele, com a mesma
  regra de identidade visual persistente das outras fichas aprovadas.
  Quando a foto chegar, a ficha segue o mesmo fluxo de aprovação das
  outras: gerar, comparar com o padrão aprovado, mandar para o
  usuário aprovar.
- Influenciador 2: MULHER, a definir depois (tudo pendente).

ATUALIZAÇÃO (06/12/2026 ~15:19) — foto chegou, ficha gerada:
- A foto de referência do Jhonatan chegou
  (workspace/user/files/8E3A1048-FE49-4285-8824-E75480A85C09-photo-498AA68D-80AF-4009-9521-05F938136EE2.jpg)
  e a ficha do influenciador 1 já foi gerada no mesmo estilo das
  fichas aprovadas
  (workspace/validacao-personagens-v4/media-generation-influenciador-jhonatan-persona-0-a1a7be43-27f8-41ac-8cdd-1638ada9e04a.webp).
  A ficha está registrada como referência visual oficial do
  influenciador 1, PENDENTE de aprovação do usuário
  (``ficha_oficial`` + ``ficha_aprovada=False``).
- RESSALVA HONESTA — os textos da ficha estão inconsistentes: o
  cabeçalho diz "MATEUS" e "LIMPEZA (CLEANING PROFESSIONAL)", e o
  rodapé diz "Name: Luna • Occupation: Cleaning Professional" — a
  ocupação é a da Luna, não a do influenciador, e o nome "Mateus" NÃO
  foi definido pelo usuário (nome continua pendente). O desenho em si
  confere com a foto (cabelo cacheado, olhos castanhos, sardas,
  camiseta azul-marinho, corpo atlético, mesmo estilo das fichas
  aprovadas), mas os rótulos precisam de correção/confirmação antes
  da aprovação. Não tratar "Mateus" como nome decidido.

ATUALIZAÇÃO (06/12/2026 ~15:20) — nome definido pelo usuário:
- O nome do influenciador 1 é **Jhonatan** — o nome dele mesmo, com
  H (Jhonatan, não Jonathan). Registrado em ``nome_definitivo``.
- Com isso, o "MATEUS" do cabeçalho da ficha está definitivamente
  errado, e o rodapé "Luna / Cleaning Professional" também — os
  rótulos da ficha precisam ser corrigidos para "Jhonatan" antes da
  aprovação. A ficha continua PENDENTE de aprovação.

ATUALIZAÇÃO (06/12/2026 ~15:20) — FICHA APROVADA pelo usuário:
- "Aprovado desta forma". A ficha é agora a REFERÊNCIA VISUAL
  OFICIAL do influenciador 1 (``ficha_aprovada=True``). Os rótulos
  errados ("MATEUS" / "Luna / Cleaning Professional") foram aceitos
  junto com a aprovação desta forma — qualquer correção futura de
  rótulo é uma nova versão da ficha, não uma mudança silenciosa.
- VOZ CANDIDATA (pendente de aprovação dele):
  workspace/validacao-personagens-v4/segmentos/voz-jhonatan-influenciador.mp3
  — Miles (avocado_v2:miles), masculina jovem animada, distinta de
  Helio (Rafael) e Twenty (Carlos). Registrada em ``voz_candidata`` +
  ``voz_candidata_arquivo`` com ``voz_aprovada=False``. Só vira
  ``voz_id`` quando ele aprovar.

ATUALIZAÇÃO (06/12/2026 ~15:21) — CLONAGEM DE VOZ (a caminho)
[CANCELADO em ~16:01 — ver CORREÇÃO IMPORTANTE abaixo; esta seção
fica só como histórico do que foi planejado e desfeito]:
- O usuário vai mandar um áudio da voz DELE para clonar e colocar no
  influenciador Jhonatan. Quando a amostra chegar, a voz clonada —
  aprovada por ele — vira a identidade vocal persistente do
  personagem, no lugar da Miles candidata.
- REGRA: voz clonada só no personagem do próprio usuário, com o
  consentimento dele — nunca clonar voz de terceiros.
- Rotas: (1) imediata — CLI de TTS com clonagem (a confirmar quando
  a amostra chegar: o flag ``--clone-voice`` NÃO foi encontrado no
  CLI desta VM, que só tem ``speak`` e ``synthesize-script``);
  (2) offline — Coqui XTTS v2 como motor local de clonagem (em
  avaliação/integração; amostra de ~6 a 10 s, roda local, sem API,
  amostra guardada localmente e nunca enviada para lugar nenhum).

REFINO (06/12/2026 ~15:23) — MÁXIMA QUALIDADE, o mais idêntico possível:
- PLANO DE GRAVAÇÃO passado a ele: 3 a 5 minutos no total, em 6
  tomadas variadas (apresentação, história calma, animado,
  conversa/perguntas, sério/reflexivo, frases do personagem), lugar
  silencioso, celular a ~20 cm da boca, mesmo lugar e mesmo
  microfone em todas as tomadas, ritmo natural.
- No XTTS, usar o CONJUNTO COMPLETO de amostras (não só 10 s) e as
  melhores configurações de qualidade; avaliar o clone com LINHAS
  NOVAS (não só as frases gravadas) e registrar o nível com
  honestidade — o mais idêntico possível, nunca "perfeito".
- CICLO DE MELHORIA: se ele mandar mais amostras depois, o clone
  pode ser refeito/melhorado com elas (versão do clone registrada
  com data e amostras usadas); a amostra fica guardada localmente e
  nunca é enviada para lugar nenhum.

CORREÇÃO IMPORTANTE (06/12/2026 ~16:01) — a seção acima (~16:00)
estava ERRADA, desconsidere-a:
- A aprovação dele ("Pode usar essa voz mesmo para o Jhonatan eu
  aprovo") foi para a voz MILES (voz-jhonatan-influenciador.mp3),
  NÃO para a voz clonada. Ele esclareceu: "Eu aprovei uma voz que
  não a clonada".
- A clonagem foi REJEITADA — ele não gostou do clone e mandou
  desfazer tudo: os arquivos do clone foram removidos
  (voz-jhonatan-clonada.mp3/.wav, voz-jhonatan-amostra.m4a,
  voz-jhonatan-amostra-10s.wav — na lixeira recuperável por 30 dias),
  o venv ~/.venv-xtts e o modelo XTTS (~1,9 GB) foram apagados, e a
  integração XTTS foi removida do código.
- A voz oficial do influenciador Jhonatan é a MILES
  (avocado_v2:miles, masculina jovem animada, distinta de Helio e
  Twenty) — APROVADA (``voz_id`` = "avocado_v2:miles",
  ``voz_aprovada=True``).
- A clonagem de voz está CANCELADA e desfeita; o XTTS sai do escopo
  até ele pedir de volta. NÃO gerar nenhuma outra voz clonada sem
  ele pedir explicitamente.
- A gravação original dele continua em
  workspace/user/files/AUDIO-2026-12-06-15-27-20.m4a (guardada só
  localmente, nunca sobe ao GitHub).

CORREÇÃO SOBRE A PERSONALIDADE (06/12/2026 ~16:04):
- NÃO usar a gravação dele para construir a personalidade. A
  gravação (AUDIO-2026-12-06-15-27-20.m4a) foi EXCLUÍDA a pedido
  dele (lixeira recuperável, 30 dias). Nenhuma transcrição foi
  feita. Nunca usar a gravação dele nem a voz clonada para nada sem
  ele pedir explicitamente.
- A PERSONALIDADE do Jhonatan é igual à da VOZ QUE ELE APROVOU
  (Miles): animada, calorosa, divertida, ritmo médio-baixo,
  energia de vlog — e ao personagem aprovado (28 anos, atlético,
  baseado nele visualmente; a FOTO dele continua valendo como
  referência visual). Não tem nada a ver com a voz clonada nem com
  a voz enviada.
- Ficha de personalidade registrada em
  docs/personalidade-jhonatan.md (``ficha_personalidade``),
  PENDENTE de aprovação dele (``personalidade_aprovada=False``).

Campos do perfil:
- ``nome``               nome de exibição do influenciador
- ``genero``             "masculino" | "feminino" | "outro" | None (a decidir)
- ``idade``              idade aparente do personagem (a decidir)
- ``fisico``             porte físico (ex.: "atlético")
- ``baseado_em``         pessoa real em quem o personagem se baseia (ex.: "Jhonatan")
- ``foto_referencia``    caminho da foto de referência (None = ainda não chegou)
- ``ficha_oficial``      caminho da ficha gerada a partir da foto (None = ainda não gerada)
- ``ficha_aprovada``     True só depois da aprovação explícita do usuário
- ``voz_candidata``      ID da voz candidata, pendente de aprovação (None = nenhuma)
- ``voz_candidata_arquivo`` caminho do áudio da voz candidata
- ``voz_aprovada``       True só depois da aprovação explícita da voz
- ``voz_oficial_arquivo`` caminho do áudio da voz oficial (aprovada)
- ``ficha_personalidade`` caminho da ficha de personalidade (docs/personalidade-jhonatan.md)
- ``personalidade_aprovada`` True só depois da aprovação explícita da personalidade
- ``estilo_visual``      estilo do anime 2D (ex.: "anime realista", a decidir)
- ``voz_id``             ID da voz no catálogo (robots/agentes/bancos/vozes.py)
- ``personalidade``      traços fixos (ex.: ["curioso", "engraçado"])
- ``nicho``              nicho principal (ex.: "viagem e gastronomia")
- ``plataformas``        ["youtube", "instagram"]
- ``slogan``             frase de abertura/fechamento dos episódios
- ``ordem``              1 = primeiro influenciador (em teste), 2 = segundo (depois)
- ``em_teste``           True enquanto for o teste inicial
- ``placeholder``        True enquanto a identidade não for decidida
- ``aprovado``           True só depois da aprovação explícita do usuário
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..agentes.base import AgenteBase

# Caminho padrão do arquivo do perfil (mesmo padrão de content/*.json).
ARQUIVO_PERFIL_PADRAO = "content/influenciador-perfil.json"

# Campos de identidade que SÓ o usuário pode decidir. Enquanto
# qualquer um deles estiver vazio, o perfil é placeholder.
CAMPOS_IDENTIDADE = ("nome_definitivo", "genero", "idade", "estilo_visual", "voz_id")

PLATAFORMAS_PADRAO = ["youtube", "instagram"]


@dataclass
class PerfilInfluenciador:
    """Perfil do influenciador. Tudo vazio/None = a decidir pelo usuário."""

    nome: str = "Influenciador Exemplo"
    nome_definitivo: str | None = None
    genero: str | None = None
    idade: int | None = None
    fisico: str | None = None
    baseado_em: str | None = None
    foto_referencia: str | None = None
    ficha_oficial: str | None = None
    ficha_aprovada: bool = False
    voz_candidata: str | None = None
    voz_candidata_arquivo: str | None = None
    voz_aprovada: bool = False
    voz_oficial_arquivo: str | None = None
    ficha_personalidade: str | None = None
    personalidade_aprovada: bool = False
    estilo_visual: str | None = None
    voz_id: str | None = None
    personalidade: list[str] = field(default_factory=list)
    nicho: str = "vida cotidiana, viagens e gastronomia"
    plataformas: list[str] = field(default_factory=lambda: list(PLATAFORMAS_PADRAO))
    slogan: str | None = None
    ordem: int = 1
    em_teste: bool = False
    placeholder: bool = True
    aprovado: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, dados: dict) -> "PerfilInfluenciador":
        dados = dict(dados or {})
        conhecido = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in dados.items() if k in conhecido})

    def decisoes_pendentes(self) -> list[str]:
        """O que falta o usuário decidir antes de o perfil existir de verdade."""
        pendentes = []
        if not self.nome_definitivo:
            pendentes.append("nome_definitivo: o nome do influenciador")
        if not self.genero:
            pendentes.append("genero: homem, mulher ou outro")
        if not self.idade:
            pendentes.append("idade: a idade aparente do personagem")
        if not self.estilo_visual:
            pendentes.append("estilo_visual: o estilo do anime 2D")
        if not self.voz_id:
            pendentes.append("voz_id: a voz dele no catálogo de vozes")
        if not self.personalidade:
            pendentes.append("personalidade: os traços fixos dele")
        if not self.slogan:
            pendentes.append("slogan: a frase de abertura/fechamento")
        if self.baseado_em and not self.foto_referencia:
            pendentes.append(
                "foto_referencia: a foto de referência de "
                f"{self.baseado_em} para basear a ficha (obrigatória antes de gerar)"
            )
        return pendentes

    @property
    def identidade_pendente(self) -> bool:
        return self.placeholder or bool(self.decisoes_pendentes())

    @property
    def pode_gerar_ficha(self) -> bool:
        """A ficha só pode ser gerada quando a identidade está decidida
        E, se o personagem é baseado numa pessoa real, a foto de
        referência já chegou. Sem foto, sem ficha — sem exceção."""
        if self.identidade_pendente:
            return False
        if self.baseado_em and not self.foto_referencia:
            return False
        return True

    @property
    def ficha_pendente_aprovacao(self) -> bool:
        """True quando existe uma ficha gerada aguardando aprovação."""
        return self.ficha_oficial is not None and not self.ficha_aprovada


# O perfil placeholder: exemplo genérico, marcado, nunca confundido
# com um personagem real. Usado por todos os testes em modo seco.
PERFIL_PLACEHOLDER = PerfilInfluenciador()


# Influenciador 1 — DECISÃO DO USUÁRIO (06/12/2026 ~15:17 + nome em
# ~15:20 + ficha aprovada em ~15:20 "Aprovado desta forma" + voz
# aprovada em ~16:00 "Pode usar essa voz mesmo para o Jhonatan eu
# aprovo" — CORREÇÃO em ~16:01: a aprovação foi para a MILES, NÃO
# para o clone; a clonagem foi REJEITADA e desfeita): homem, 28 anos
# (a mesma idade do usuário), atlético, baseado no próprio Jhonatan,
# em teste. Nome DEFINIDO: **Jhonatan** (o nome dele mesmo, com H —
# Jhonatan, não Jonathan). Foto de referência CHEGOU em 06/12/2026 e
# a ficha já foi gerada no mesmo estilo das fichas aprovadas —
# registrada como REFERÊNCIA VISUAL OFICIAL, APROVADA
# (ficha_aprovada=True). VOZ OFICIAL: a MILES (avocado_v2:miles),
# APROVADA — identidade vocal persistente do influenciador 1.
PERFIL_INFLUENCIADOR_1 = PerfilInfluenciador(
    nome="Jhonatan",
    nome_definitivo="Jhonatan",
    genero="masculino",
    idade=28,
    fisico="atlético",
    baseado_em="Jhonatan (o próprio usuário)",
    foto_referencia="workspace/user/files/8E3A1048-FE49-4285-8824-E75480A85C09-photo-498AA68D-80AF-4009-9521-05F938136EE2.jpg",
    ficha_oficial="workspace/validacao-personagens-v4/media-generation-influenciador-jhonatan-persona-0-a1a7be43-27f8-41ac-8cdd-1638ada9e04a.webp",
    ficha_aprovada=True,
    voz_candidata=None,
    voz_candidata_arquivo=None,
    voz_aprovada=True,
    voz_oficial_arquivo="workspace/validacao-personagens-v4/segmentos/voz-jhonatan-influenciador.mp3",
    ficha_personalidade="docs/personalidade-jhonatan.md",
    personalidade_aprovada=False,
    estilo_visual=None,
    voz_id="avocado_v2:miles",
    personalidade=["animado", "caloroso", "divertido", "curioso", "espontâneo", "otimista"],
    ordem=1,
    em_teste=True,
    placeholder=True,
    aprovado=False,
)

# Influenciador 2 — DECISÃO DO USUÁRIO (06/12/2026 ~15:17): mulher,
# fica para depois. Tudo pendente — nada definido, nada inventado.
PERFIL_INFLUENCIADOR_2 = PerfilInfluenciador(
    nome="Influenciadora 2 (a definir depois)",
    nome_definitivo=None,
    genero="feminino",
    idade=None,
    fisico=None,
    baseado_em=None,
    foto_referencia=None,
    estilo_visual=None,
    voz_id=None,
    personalidade=[],
    ordem=2,
    em_teste=False,
    placeholder=True,
    aprovado=False,
)


def criar_perfil(**campos) -> PerfilInfluenciador:
    """Cria um perfil a partir dos campos decididos pelo usuário.

    Não aprova nada sozinho: ``aprovado`` continua False até
    ``aprovar_perfil()`` ser chamado com decisão explícita do usuário.
    """
    perfil = PerfilInfluenciador(**{k: v for k, v in campos.items() if k in PerfilInfluenciador.__dataclass_fields__})
    perfil.placeholder = bool(perfil.decisoes_pendentes())
    return perfil


def aprovar_perfil(perfil: PerfilInfluenciador) -> PerfilInfluenciador:
    """Marca o perfil como aprovado — só chamar após decisão do usuário."""
    if perfil.decisoes_pendentes():
        raise ValueError(
            "Perfil incompleto, não pode ser aprovado. Falta decidir: "
            + "; ".join(perfil.decisoes_pendentes())
        )
    perfil.placeholder = False
    perfil.aprovado = True
    return perfil


def salvar_perfil(perfil: PerfilInfluenciador, caminho: str | Path = ARQUIVO_PERFIL_PADRAO) -> Path:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(perfil.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return caminho


def carregar_perfil(caminho: str | Path = ARQUIVO_PERFIL_PADRAO) -> PerfilInfluenciador:
    caminho = Path(caminho)
    if not caminho.exists():
        return PerfilInfluenciador()
    return PerfilInfluenciador.from_dict(json.loads(caminho.read_text(encoding="utf-8")))


class AgentePerfil(AgenteBase):
    """Agente do perfil: valida e resume — nunca inventa identidade."""

    nome = "perfil_influenciador"
    descricao = "Valida o perfil do influenciador e lista o que falta decidir."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        perfil = PerfilInfluenciador.from_dict(entrada.get("perfil") or {})
        acao = str(entrada.get("acao") or "validar").strip().lower()
        pendentes = perfil.decisoes_pendentes()
        itens = [
            self._item("perfil_carregado", True, f"nome={perfil.nome!r}"),
            self._item("identidade_definida", not perfil.identidade_pendente,
                       "identidade completa" if not perfil.identidade_pendente
                       else f"faltam {len(pendentes)} decisões do usuário"),
            self._item("pode_gerar_ficha", perfil.pode_gerar_ficha,
                       "pode gerar a ficha" if perfil.pode_gerar_ficha
                       else "ficha BLOQUEADA: falta decisão ou foto de referência"),
            self._item("ficha_oficial", perfil.ficha_oficial is not None,
                       f"ficha registrada: {perfil.ficha_oficial}"
                       if perfil.ficha_oficial
                       else "sem ficha gerada"),
            self._item("ficha_aprovada", perfil.ficha_aprovada,
                       "ficha aprovada" if perfil.ficha_aprovada
                       else "ficha aguardando aprovação do usuário"),
            self._item("voz_candidata", perfil.voz_id is not None or perfil.voz_candidata is not None,
                       f"voz oficial: {perfil.voz_id} (aprovada)"
                       if perfil.voz_aprovada and perfil.voz_id
                       else (f"voz candidata: {perfil.voz_candidata} (pendente de aprovação)"
                             if perfil.voz_candidata
                             else "sem voz definida")),
            self._item("aprovado_pelo_usuario", perfil.aprovado,
                       "aprovado" if perfil.aprovado else "aguardando aprovação do usuário"),
        ]
        self._log(f"ação={acao} placeholder={perfil.placeholder} pendentes={len(pendentes)}")
        return {
            "agente": self.nome,
            "status": "ok",
            "acao": acao,
            "recuperado": False,
            "perfil": perfil.to_dict(),
            "identidade_pendente": perfil.identidade_pendente,
            "pode_gerar_ficha": perfil.pode_gerar_ficha,
            "decisoes_pendentes": pendentes,
            "validacao": self._validacao(itens),
        }
