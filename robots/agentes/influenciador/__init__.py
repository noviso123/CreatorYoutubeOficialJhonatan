"""Framework do projeto Influenciador Digital — ponto de entrada.

100% determinístico, sem API e sem IA: regras, templates e bancos
locais em Python puro. Nenhuma chamada de rede, nenhuma chave.

Módulos:
- ``perfil``   estrutura do personagem (placeholder até o usuário decidir)
- ``vida``     base de dados de vida dele (continuidade entre episódios)
- ``episodio`` gerador do plano do episódio do dia a dia (vlog/série)
- ``fila``     fila de publicação em massa (YouTube/Instagram), sem publicar

Uso rápido (modo seco, sem vídeo, sem publicar):

    from robots.agentes.influenciador import AgenteEpisodio, PERFIL_PLACEHOLDER
    plano = AgenteEpisodio().executar({
        "perfil": PERFIL_PLACEHOLDER.to_dict(),
        "viveu_hoje": {"rotina": "praia", "titulo": "Um dia na praia"},
        "formato": "vlog",
        "modo_seco": True,
    })
"""
from __future__ import annotations

from .episodio import ROTINAS, AgenteEpisodio, montar_plano_episodio, sortear_rotina
from .fila import AgenteFila, FilaPublicacao
from .perfil import (
    PERFIL_INFLUENCIADOR_1,
    PERFIL_INFLUENCIADOR_2,
    PERFIL_PLACEHOLDER,
    AgentePerfil,
    PerfilInfluenciador,
    aprovar_perfil,
    criar_perfil,
)
from .vida import AgenteVida, BaseVida

__all__ = [
    "PERFIL_INFLUENCIADOR_1",
    "PERFIL_INFLUENCIADOR_2",
    "PERFIL_PLACEHOLDER",
    "ROTINAS",
    "AgenteEpisodio",
    "AgenteFila",
    "AgentePerfil",
    "AgenteVida",
    "BaseVida",
    "FilaPublicacao",
    "PerfilInfluenciador",
    "aprovar_perfil",
    "criar_perfil",
    "montar_plano_episodio",
    "sortear_rotina",
]
