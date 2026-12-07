"""Banco de dados central + memória — 100% determinístico, sem API e sem IA.

A base persistente de cada personagem — experiências, relações,
lugares, o que viveu — alimentada a cada vídeo, e o estado vivo das
sagas (episódios publicados, gancho pendente). É o que a IA Mestre
consulta antes de criar qualquer episódio novo.

ARMAZENAMENTO: ``content/banco-central.json``. Atenção: ``content/*.json``
está no ``.gitignore`` — o arquivo NÃO vai para o GitHub. Por isso
``carregar_banco()`` RECRIA a estrutura vazia em memória quando o
arquivo não existe (nunca falha por falta de arquivo), e só grava
em disco quando uma função de escrita (``registrar_*`` com
``salvar=True`` ou ``salvar_banco()``) é chamada.

Leitura/escrita determinísticas: o arquivo é JSON com chaves
ordenadas (``sort_keys=True``) e indentação fixa — duas escritas do
mesmo conteúdo dão o mesmo arquivo.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
CAMINHO_PADRAO = ROOT / "content" / "banco-central.json"

VERSAO_ESQUEMA = 1

# Personagens conhecidos (slugs canônicos). A ficha de personalidade
# vive em ``bancos/personalidade.py``; aqui vive a MEMÓRIA do que cada
# um viveu.
PERSONAGENS_CONHECIDOS = (
    "luna", "dona-celia", "rafael", "carlos", "sofia",
    "seu-antonio", "camila", "dona-eulalia",
)


def _agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def estrutura_vazia() -> dict:
    """Estrutura vazia do banco central (a mesma que o arquivo teria)."""
    return {
        "versao": VERSAO_ESQUEMA,
        "atualizado_em": _agora_iso(),
        "personagens": {
            slug: {
                "nome": slug,
                "experiencias": [],
                "relacoes": {},
                "lugares": [],
            }
            for slug in PERSONAGENS_CONHECIDOS
        },
        "sagas": {},
    }


def carregar_banco(caminho: str | Path | None = None) -> dict:
    """Lê o banco central; sem arquivo (ou inválido), recria vazio.

    Nunca levanta exceção por falta de arquivo: arquivo ausente ou
    JSON inválido devolve a estrutura vazia (com o motivo registrado
    em ``_aviso_carga`` quando houve arquivo inválido).
    """
    caminho = Path(caminho) if caminho else CAMINHO_PADRAO
    if not caminho.exists():
        return estrutura_vazia()
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except Exception as exc:
        banco = estrutura_vazia()
        banco["_aviso_carga"] = f"arquivo inválido ({caminho.name}): {exc}"
        return banco
    if not isinstance(dados, dict):
        return estrutura_vazia()
    banco = estrutura_vazia()
    banco.update({k: v for k, v in dados.items() if k in banco})
    # Garante a estrutura de cada personagem conhecido.
    for slug in PERSONAGENS_CONHECIDOS:
        entrada = banco["personagens"].get(slug)
        if not isinstance(entrada, dict):
            continue
        entrada.setdefault("experiencias", [])
        entrada.setdefault("relacoes", {})
        entrada.setdefault("lugares", [])
    return banco


def salvar_banco(banco: dict, caminho: str | Path | None = None) -> str:
    """Grava o banco central em disco (JSON determinístico)."""
    caminho = Path(caminho) if caminho else CAMINHO_PADRAO
    caminho.parent.mkdir(parents=True, exist_ok=True)
    copia = {k: v for k, v in dict(banco or {}).items() if not k.startswith("_")}
    copia["atualizado_em"] = _agora_iso()
    copia["versao"] = VERSAO_ESQUEMA
    caminho.write_text(
        json.dumps(copia, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n",
        encoding="utf-8",
    )
    return str(caminho)


def _garantir_personagem(banco: dict, personagem: str) -> dict:
    """Entrada do personagem no banco (cria vazia se não existir)."""
    slug = str(personagem or "").strip().lower().replace("_", "-")
    personagens = banco.setdefault("personagens", {})
    entrada = personagens.get(slug)
    if not isinstance(entrada, dict):
        entrada = {
            "nome": slug, "experiencias": [], "relacoes": {}, "lugares": [],
        }
        personagens[slug] = entrada
    entrada.setdefault("experiencias", [])
    entrada.setdefault("relacoes", {})
    entrada.setdefault("lugares", [])
    return entrada


def registrar_experiencia(banco: dict, personagem: str, fato: str,
                          episodio: int | None = None,
                          parte: int | None = None,
                          quando: str | None = None) -> dict:
    """Registra uma experiência vivida pelo personagem (sem duplicar).

    A mesma experiência (mesmo fato, mesmo episódio) não entra duas
    vezes. Devolve o banco atualizado (não grava em disco — use
    ``salvar_banco()``).
    """
    entrada = _garantir_personagem(banco, personagem)
    fato_txt = str(fato or "").strip()
    if not fato_txt:
        return banco
    for exp in entrada["experiencias"]:
        if not isinstance(exp, dict):
            continue
        if (
            str(exp.get("fato") or "").strip().lower() == fato_txt.lower()
            and exp.get("episodio") == episodio
        ):
            return banco
    entrada["experiencias"].append({
        "fato": fato_txt,
        "episodio": episodio,
        "parte": parte,
        "quando": quando or _agora_iso(),
    })
    return banco


def registrar_relacao(banco: dict, personagem: str, outro: str,
                      tipo: str, nivel: str = "neutro",
                      nota: str = "") -> dict:
    """Registra/atualiza a relação entre dois personagens (mão dupla)."""
    slug_a = str(personagem or "").strip().lower().replace("_", "-")
    slug_b = str(outro or "").strip().lower().replace("_", "-")
    if slug_a == slug_b:
        return banco
    for origem, destino in ((slug_a, slug_b), (slug_b, slug_a)):
        entrada = _garantir_personagem(banco, origem)
        relacao = entrada["relacoes"].get(destino)
        if not isinstance(relacao, dict):
            relacao = {"tipo": tipo, "nivel": nivel, "notas": []}
            entrada["relacoes"][destino] = relacao
        relacao["tipo"] = tipo
        relacao["nivel"] = nivel
        if nota and nota not in relacao["notas"]:
            relacao["notas"].append(nota)
    return banco


def registrar_lugar(banco: dict, personagem: str, lugar: str,
                    parte: int | None = None, nota: str = "") -> dict:
    """Registra um lugar que o personagem frequentou (sem duplicar)."""
    entrada = _garantir_personagem(banco, personagem)
    lugar_txt = str(lugar or "").strip()
    if not lugar_txt:
        return banco
    for item in entrada["lugares"]:
        if (
            isinstance(item, dict)
            and str(item.get("lugar") or "").strip().lower() == lugar_txt.lower()
        ):
            return banco
    entrada["lugares"].append({
        "lugar": lugar_txt,
        "primeira_vez_parte": parte,
        "nota": nota,
    })
    return banco


def registrar_episodio(banco: dict, saga_id: str, parte: int, tema: str,
                       resumo: str, gancho_proximo: str,
                       canal: str = "") -> dict:
    """Registra um episódio publicado na saga (sem duplicar a parte)."""
    sagas = banco.setdefault("sagas", {})
    saga = sagas.get(saga_id)
    if not isinstance(saga, dict):
        saga = {
            "titulo": tema, "canal": canal,
            "episodio_atual": 0, "episodios": [], "gancho_pendente": "",
        }
        sagas[saga_id] = saga
    episodios = saga.setdefault("episodios", [])
    for ep in episodios:
        if isinstance(ep, dict) and ep.get("parte") == int(parte):
            return banco
    episodios.append({
        "parte": int(parte),
        "tema": tema,
        "resumo": resumo,
        "gancho_proximo": gancho_proximo,
        "criado_em": _agora_iso(),
    })
    episodios.sort(key=lambda e: int(e.get("parte") or 0))
    saga["episodio_atual"] = max(
        int(e.get("parte") or 0) for e in episodios
    )
    saga["gancho_pendente"] = gancho_proximo
    return banco


def proximo_episodio(banco: dict, saga_id: str) -> int:
    """Próxima parte da saga (1 se a saga ainda não existe no banco)."""
    saga = (banco or {}).get("sagas", {}).get(saga_id)
    if not isinstance(saga, dict):
        return 1
    atual = int(saga.get("episodio_atual") or 0)
    return atual + 1


def relacoes_de(banco: dict, personagem: str) -> dict:
    """Relações do personagem: {outro_slug: {tipo, nivel, notas}}."""
    slug = str(personagem or "").strip().lower().replace("_", "-")
    entrada = (banco or {}).get("personagens", {}).get(slug)
    if not isinstance(entrada, dict):
        return {}
    relacoes = entrada.get("relacoes")
    return dict(relacoes) if isinstance(relacoes, dict) else {}


def lugares_de(banco: dict, personagem: str) -> list[dict]:
    """Lugares que o personagem frequentou (cópia da lista)."""
    slug = str(personagem or "").strip().lower().replace("_", "-")
    entrada = (banco or {}).get("personagens", {}).get(slug)
    if not isinstance(entrada, dict):
        return []
    lugares = entrada.get("lugares")
    return [dict(l) for l in lugares] if isinstance(lugares, list) else []


def experiencias_de(banco: dict, personagem: str) -> list[dict]:
    """Experiências vividas pelo personagem (cópia da lista)."""
    slug = str(personagem or "").strip().lower().replace("_", "-")
    entrada = (banco or {}).get("personagens", {}).get(slug)
    if not isinstance(entrada, dict):
        return []
    exps = entrada.get("experiencias")
    return [dict(e) for e in exps] if isinstance(exps, list) else []


def resumo_personagem(banco: dict, personagem: str) -> dict:
    """Resumo da memória do personagem (para a mestre e o roteiro).

    Devolve {"personagem", "n_experiencias", "experiencias",
    "relacoes", "lugares", "resumo"} — o resumo em texto é a memória
    condensada que alimenta o próximo episódio.
    """
    slug = str(personagem or "").strip().lower().replace("_", "-")
    exps = experiencias_de(banco, slug)
    rels = relacoes_de(banco, slug)
    lugares = lugares_de(banco, slug)
    partes: list[str] = []
    if exps:
        fatos = "; ".join(str(e.get("fato") or "") for e in exps)
        partes.append(f"Viveu: {fatos}.")
    if rels:
        desc = "; ".join(
            f"{outro} ({r.get('tipo')}, {r.get('nivel')})"
            for outro, r in sorted(rels.items())
        )
        partes.append(f"Relações: {desc}.")
    if lugares:
        partes.append(
            "Lugares: " + ", ".join(str(l.get("lugar") or "") for l in lugares) + "."
        )
    return {
        "personagem": slug,
        "n_experiencias": len(exps),
        "experiencias": exps,
        "relacoes": rels,
        "lugares": lugares,
        "resumo": " ".join(partes) or "Sem memória registrada ainda.",
    }


__all__ = [
    "CAMINHO_PADRAO",
    "VERSAO_ESQUEMA",
    "PERSONAGENS_CONHECIDOS",
    "estrutura_vazia",
    "carregar_banco",
    "salvar_banco",
    "registrar_experiencia",
    "registrar_relacao",
    "registrar_lugar",
    "registrar_episodio",
    "proximo_episodio",
    "relacoes_de",
    "lugares_de",
    "experiencias_de",
    "resumo_personagem",
]
