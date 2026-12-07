"""Teste de fumaça do framework do Influenciador Digital.

100% determinístico, sem API e sem IA, sem vídeo e sem publicar:

    python3 -m robots.agentes.influenciador.teste_fumaca
    (ou: python3 robots/agentes/influenciador/teste_fumaca.py)

Usa o perfil PLACEHOLDER ("Influenciador Exemplo") e gera o plano de
1 episódio de vlog ("um dia na praia") em modo seco, com a base de
vida e a fila em diretório temporário — nada é escrito em
``content/`` e nada é publicado. Valida:

1. perfil placeholder é detectado como identidade pendente;
2. o plano do episódio sai completo (título, gancho, blocos de
   roteiro, cenas, voz, música, plano de montagem) sem gerar vídeo;
3. a base de vida registra a experiência e lembra dela no resumo de
   continuidade;
4. a fila enfileira como pendente, recusa marcar como publicado sem
   aprovação, aceita após aprovar — e nunca publica de verdade.
"""
from __future__ import annotations

import os
import sys
import tempfile

# Sem rede, sem chave: garante que nenhuma variável de API/IA influencia o teste.
for var in list(os.environ):
    if "GROQ" in var or "OPENROUTER" in var or "NIM" in var or "AGENTES_API" in var:
        del os.environ[var]

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from robots.agentes.influenciador import (  # noqa: E402
    PERFIL_PLACEHOLDER,
    AgenteEpisodio,
    AgenteFila,
    AgentePerfil,
    AgenteVida,
)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="influenciador-fumaca-") as tmp:
        caminho_vida = os.path.join(tmp, "influenciador-vida.json")
        caminho_fila = os.path.join(tmp, "fila-influenciador.json")

        # 1. Perfil placeholder: identidade pendente, sem inventar nada.
        perfil = AgentePerfil().executar({"perfil": PERFIL_PLACEHOLDER.to_dict()})
        print("[fumaca] perfil:", perfil["perfil"]["nome"],
              "| identidade_pendente:", perfil["identidade_pendente"])
        print("[fumaca] decisões pendentes:", perfil["decisoes_pendentes"])
        assert perfil["identidade_pendente"] is True, "placeholder deveria ter identidade pendente"
        assert perfil["perfil"]["nome"] == "Influenciador Exemplo"
        assert perfil["perfil"]["aprovado"] is False

        # 2. Plano de 1 episódio de vlog ("um dia na praia"), modo seco.
        episodio = AgenteEpisodio().executar({
            "perfil": PERFIL_PLACEHOLDER.to_dict(),
            "viveu_hoje": {
                "rotina": "praia",
                "titulo": "Um dia na praia",
                "descricao": "Sol, mar e gente nova na areia.",
                "lugar": "Praia",
                "pessoas": ["um surfista", "uma vendedora de água de coco"],
            },
            "formato": "vlog",
            "caminho_vida": caminho_vida,
            "modo_seco": True,
        })
        plano = episodio["plano"]
        print("[fumaca] episódio:", plano["episodio_id"], "|", plano["titulo"],
              "| formato:", plano["formato"])
        print("[fumaca] gancho:", plano["gancho"])
        print("[fumaca] blocos de roteiro:", len(plano["blocos_roteiro"]),
              "| cenas:", len(plano["cenas"]),
              "| música:", plano["musica"]["emocao"])
        assert plano["titulo"] == "Um dia na praia"
        assert plano["formato"] == "vlog"
        assert plano["video_gerado"] is False, "modo seco não gera vídeo"
        assert plano["publicado"] is False, "modo seco não publica"
        assert plano["identidade_pendente"] is True
        assert len(plano["blocos_roteiro"]) >= 1, "sem blocos de roteiro"
        assert len(plano["cenas"]) == 5, "a rotina praia tem 5 cenas"
        assert episodio["status"] == "ok"

        # 3. Base de vida: registra e lembra (continuidade).
        vida = AgenteVida().executar({
            "acao": "registrar_experiencia",
            "caminho": caminho_vida,
            "titulo": "Um dia na praia",
            "descricao": "Sol, mar e gente nova na areia.",
            "tipo": "dia a dia",
            "lugar": "Praia",
            "pessoas": ["um surfista"],
            "episodio_id": plano["episodio_id"],
        })
        assert vida["status"] == "ok"
        resumo = AgenteVida().executar({"acao": "resumo", "caminho": caminho_vida})
        memoria = resumo["resultado"]
        print("[fumaca] continuidade:", memoria["memoria_texto"])
        assert memoria["total_experiencias"] == 1
        assert "Praia" in memoria["lugares_visitados"]
        assert "um surfista" in memoria["pessoas_conhecidas"]

        # 4. Fila: pendente -> recusa publicar sem aprovar -> aprova -> marca.
        fila = AgenteFila()
        enfileirado = fila.executar({
            "acao": "enfileirar", "caminho": caminho_fila,
            "plano": plano, "plataforma": "ambas",
        })
        item = enfileirado["resultado"]
        print("[fumaca] fila:", item["id"], "|", item["titulo"],
              "| plataforma:", item["plataforma"], "| status:", item["status"])
        assert item["status"] == "pendente"

        sem_aprovar = fila.executar({
            "acao": "marcar_publicado", "caminho": caminho_fila, "item_id": item["id"],
        })
        print("[fumaca] publicar sem aprovar:", sem_aprovar["status"],
              "|", sem_aprovar.get("erro"))
        assert sem_aprovar["status"] == "erro", "publicar sem aprovação deveria falhar"

        aprovado = fila.executar({
            "acao": "aprovar", "caminho": caminho_fila, "item_id": item["id"],
        })
        assert aprovado["resultado"]["status"] == "aprovado"
        publicado = fila.executar({
            "acao": "marcar_publicado", "caminho": caminho_fila, "item_id": item["id"],
        })
        assert publicado["resultado"]["status"] == "publicado"
        resumo_fila = fila.executar({"acao": "resumo", "caminho": caminho_fila})
        print("[fumaca] resumo da fila:", resumo_fila["resultado"])
        assert resumo_fila["resultado"]["por_status"]["publicado"] == 1

    print("[fumaca] OK — framework do influenciador: perfil placeholder, "
          "plano de episódio em modo seco, continuidade e fila, "
          "sem vídeo, sem publicar, sem API, sem IA.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
