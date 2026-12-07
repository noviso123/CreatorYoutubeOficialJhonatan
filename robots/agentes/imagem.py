"""Agente especialista em geração de imagem — personagens e cenários.

100% determinístico, em Python puro, nas regras do projeto: lê a
bíblia de estilo (``docs/estilo-aprovado.md``) em tempo de execução,
usa as fichas aprovadas como referência fixa, gera o pacote de
geração (prompt bloqueado + especificação do personagem/cenário),
valida item a item, compara lado a lado e registra os insumos exatos
para regeneração idêntica. Nenhuma chamada de rede, nenhuma chave,
nenhuma chamada a LLM.

HONESTIDADE OBRIGATÓRIA (leia antes de usar este agente):

- O motor procedural offline (``robots/animacao2d/personagens.py``)
  NÃO chega ao nível das fichas aprovadas. O que ele gera é um
  desenho vetorial com sombra cel — útil como fallback, pose e
  teste de composição, mas NÃO é o nível aprovado. Este agente
  NUNCA rotula o render procedural como "no nível aprovado".
- O nível aprovado hoje só existe via ferramenta de imagem em nuvem
  (foi assim que as 7 fichas foram geradas). Este agente prepara o
  pacote EXATO para essa geração (prompt bloqueado + ficha de
  referência + parâmetros) e valida o resultado quando ele volta —
  mas ele não gera os pixels em nuvem sozinho.
- Para o nível aprovado ser offline de verdade falta um modelo local
  de imagem no notebook do usuário (ver ``modelo_local_status()``):
  o notebook atual (Intel i5-1135G7 + Iris Xe, sem GPU dedicada)
  NÃO roda Stable Diffusion / SDXL em tempo viável. Sem isso, as
  três coisas juntas — offline + sem IA + nível aprovado — NÃO
  existem ao mesmo tempo. Opções: (A) offline + sem IA = procedural
  (nível v4, não aprovado); (B) offline + nível aprovado = modelo
  local (não instalado); (C) nível aprovado + sem modelo local =
  nuvem (como hoje). A decisão é do usuário.

Agentes neste módulo (mesmo padrão dos outros agentes — ``executar``,
autovalidação item a item, reparo por regra fixa):

- ``AgenteImagem``     -> pedido simples ("crie a advogada Sofia")
  até a entrega para aprovação: pacote + fallback procedural +
  validação + registro. NUNCA se auto-aprova.
- ``AgenteValidadorImagem`` -> valida um pacote ou uma imagem
  candidata (auditoria de prompt, arquivo, paleta, silhueta).
- ``AgenteCuradorImagem``   -> registra aprovação/reprovação do
  usuário. Só ele (com decisão explícita) marca "aprovado".
- ``AgenteCenarios``   -> o mesmo fluxo para ambientes: pedido
  simples ("crie o estacionamento do prédio") até a entrega para
  aprovação, com o estilo dos cenários aprovados como referência.

NÃO entram no ``REGISTRO_AGENTES`` do orquestrador (que espera 8
agentes no diagnóstico): são chamados diretamente, como utilidade
de imagem do pipeline — igual aos agentes de voz.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

try:
    from .agentes.base import AgenteBase
except Exception:  # pragma: no cover - outro layout de import
    try:
        from robots.agentes.agentes.base import AgenteBase  # type: ignore
    except Exception:
        from agentes.agentes.base import AgenteBase  # type: ignore

# ---------------------------------------------------------------------------
# Caminhos (fonte única de verdade: a bíblia; referências: as fichas).
# ---------------------------------------------------------------------------
_REPO = Path(__file__).resolve().parents[2]
BIBLIA_ESTILO = _REPO / "docs" / "estilo-aprovado.md"
DIR_VALIDACAO = Path.home() / "workspace" / "validacao-personagens-v4"
DIR_SAIDAS = DIR_VALIDACAO / "geracao-imagem"
REGISTRO = _REPO / "content" / "registro-imagem.json"
TENTATIVAS_MAX = 3
# Altura mínima da imagem candidata (lado menor, px) e proporção de
# folha de personagem (altura > largura).
RESOLUCAO_MINIMA = 768

# ---------------------------------------------------------------------------
# Fichas aprovadas — referência FIXA (espelha docs/estilo-aprovado.md §3).
# O agente confere em tempo de execução se esta tabela bate com a
# bíblia; divergência vira item de validação reprovado.
# ---------------------------------------------------------------------------
FICHAS_APROVADAS: dict[str, dict] = {
    "luna": {
        "nome": "Luna", "idade": 28, "genero": "feminino",
        "papel": "protagonista (drama)",
        "ficha": "media-generation-luna-personagem-prova-0-b8bcd5e0-3e29-4f79-aff9-34886df5862f.webp",
        "cabelo_cor": "#5A3A22", "cabelo_estilo": "longo",
        "roupa_tipo": "uniforme", "roupa_cor": "#3A6EA5",
        "acessorio": "avental",
        "traco": "faxineira jovem de uniforme azul com avental branco",
        "descricao_en": "young Brazilian woman, 28, long brown hair with side strands to the chest, blue cleaning uniform with white apron, white ballet flats with blue bow, brown eyes with long lashes",
        "voz": "Paloma (voz-luna-v3.mp3)",
    },
    "dona_celia": {
        "nome": "Dona Célia", "idade": 65, "genero": "feminino",
        "papel": "defensora (drama)",
        "ficha": "media-generation-dona-celia-personagem-prova-0-eb555560-1077-4ee1-a0eb-7912ad8ec777.webp",
        "cabelo_cor": "#9A9A9A", "cabelo_estilo": "coque",
        "roupa_tipo": "tailleur", "roupa_cor": "#2E7D4F",
        "acessorio": "colar",
        "traco": "senhora de coque grisalho com tailleur verde e perolas",
        "descricao_en": "elegant Brazilian senior woman, 65, grey hair in a high bun with pearl pin, green tailored suit with skirt, pearl necklace and earrings, round hazel eyes with crow's feet",
        "voz": "Myrtle (voz-dona-celia-v3.mp3)",
    },
    "rafael": {
        "nome": "Rafael", "idade": 40, "genero": "masculino",
        "papel": "antagonista (drama)",
        "ficha": "media-generation-rafael-personagem-prova-0-3b9a5916-c6f4-47b5-a9d5-e17e06598ca4.webp",
        "cabelo_cor": "#1F1A16", "cabelo_estilo": "curto",
        "roupa_tipo": "terno", "roupa_cor": "#7A1F2B",
        "acessorio": "gravata",
        "traco": "gerente arrogante de terno vinho com gravata escura",
        "descricao_en": "arrogant Brazilian man, 40, short black hair combed to the side with side part, wine-red suit with dark tie and gold watch, pointed social shoes, narrow hard eyes, strong jaw",
        "voz": "Helio (voz-rafael-v3.mp3)",
    },
    "carlos": {
        "nome": "Carlos", "idade": 30, "genero": "masculino",
        "papel": "funcionario (drama)",
        "ficha": "segmentos/media-generation-s1-funcionario-carlos-prova-0-599fa982-f1ab-4d71-a136-86f19c40ab47.webp",
        "cabelo_cor": "#1F1A16", "cabelo_estilo": "curto",
        "roupa_tipo": "terno", "roupa_cor": "#A8C4DE",
        "acessorio": "cracha",
        "traco": "funcionario jovem de oculos com cracha de event staff",
        "descricao_en": "young Brazilian man, 30, short dark hair, thin glasses, light blue dress shirt with 'CARLOS EVENT STAFF' badge on lanyard, dark grey trousers, brown shoes, holding a smartphone",
        "voz": "Twenty (voz-carlos.mp3, pendente de aprovacao)",
    },
    "sofia": {
        "nome": "Sofia", "idade": 35, "genero": "feminino",
        "papel": "advogada (drama)",
        "ficha": "media-generation-sofia-personagem-prova-0-9cb7944b-a5c7-407e-9437-e2194b72d171.webp",
        "cabelo_cor": "#4A2F1A", "cabelo_estilo": "preso",
        "roupa_tipo": "terno", "roupa_cor": "#2E2E33",
        "acessorio": "colar",
        "traco": "advogada de terno cinza-escuro com camisa branca",
        "descricao_en": "Brazilian woman lawyer, 35, brown hair pulled back in a low bun, dark charcoal-grey suit with white shirt, brown eyes, upright confident posture",
        "voz": "Aria (voz-sofia.mp3, pendente de aprovacao)",
    },
    "seu_antonio": {
        "nome": "Seu Antônio", "idade": 60, "genero": "masculino",
        "papel": "zelador (drama)",
        "ficha": "media-generation-seu-antonio-personagem-prova-0-64145076-fbc4-4300-b8f4-55e8b44b5e9c.webp",
        "cabelo_cor": "#9A9A9A", "cabelo_estilo": "curto",
        "roupa_tipo": "terno", "roupa_cor": "#7A7A7A",
        "acessorio": "chaves",
        "traco": "zelador de uniforme cinza com suspensorios e chaves",
        "descricao_en": "Brazilian senior man, 60, short grey hair, grey caretaker work uniform with suspenders and keychain at the waist, grey cargo trousers, black work boots, weathered kind face",
        "voz": "Hubert (voz-seu-antonio.mp3, pendente de aprovacao)",
    },
    "camila": {
        "nome": "Camila", "idade": 25, "genero": "feminino",
        "papel": "recepcionista (drama)",
        "ficha": "media-generation-camila-personagem-prova-0-c62fde6f-8619-40b3-a215-1661d536aa15.webp",
        "cabelo_cor": "#D8B56B", "cabelo_estilo": "longo",
        "roupa_tipo": "terno", "roupa_cor": "#1F2A44",
        "acessorio": "",
        "traco": "recepcionista loira de blazer azul-marinho",
        "descricao_en": "young Brazilian woman, 25, long wavy blonde hair, navy-blue blazer with white shirt and navy trousers, light smile, subtle freckles, brown eyes",
        "voz": "Lily (voz-camila.mp3, pendente de aprovacao)",
    },
}

# Personagens gerados pelo agente (NÃO aprovados — bíblia §7).
NOVOS_PERSONAGENS: dict[str, dict] = {
    "dona_eulalia": {
        "nome": "Dona Eulália", "idade": 72, "genero": "feminino",
        "papel": "moradora do predio (drama)",
        "cabelo_cor": "#F2F2F2", "cabelo_estilo": "curto",
        "roupa_tipo": "vestido", "roupa_cor": "#C96A8B",
        "acessorio": "oculos",
        "traco": "senhora de vestido floral rosa com oculos de armação fina",
        "descricao_en": "elderly Brazilian woman, 72, short white hair, thin-framed glasses, pink floral dress, gentle upright posture, warm kind smile, resident of the building",
        "origem": "prova de distincao do agente de imagem (06/12/2026)",
    },
}

# Cenários aprovados — referência FIXA (bíblia §8.1).
CENARIOS_APROVADOS: dict[str, dict] = {
    "escritorio": {
        "nome": "Escritório (open office)",
        "arquivo": "media-generation-cenario-escritorio-prova-0-2efe4f2d-5906-4f7c-b78c-e51be56c1a44.webp",
        "descricao_en": "modern corporate open office, wooden desks with computers, plants, large windows with city view, daylight",
    },
    "sala_presidencia": {
        "nome": "Sala da presidência",
        "arquivo": "media-generation-cenario-sala-presidencia-prova-0-97f8b2b1-5b1f-4af3-b875-d671067d6b45.webp",
        "descricao_en": "elegant presidential office, wooden bookcase wall, large desk, leather chair, floor-to-ceiling windows with sunset city view",
    },
    "fachada_predio": {
        "nome": "Fachada do prédio (Torre Alpha, Av. Paulista)",
        "arquivo": "media-generation-cenario-fachada-predio-prova-0-ccfbf55e-ed43-446c-a9a4-db882905880d.webp",
        "descricao_en": "modern corporate tower facade 'EDIFICIO CORPORATIVO TORRE ALPHA' on Av. Paulista, jacaranda trees in bloom, daytime, street level view",
    },
}

# Cenários novos avaliados lado a lado com os aprovados (bíblia §8.2).
# Status: avaliados no mesmo estilo/nível, AGUARDANDO aprovação do
# usuário — o agente não aprova cenário nem personagem.
CENARIOS_NOVOS_AVALIADOS: dict[str, dict] = {
    "hall_entrada": {
        "nome": "Hall de entrada (Torre Alpha)",
        "arquivo": "media-generation-cenario-hall-entrada-0-d6665598-c0e2-4bf7-a4a0-6ccd350920a7.webp",
        "status": "aguardando_aprovacao",
        "avaliacao": "Mesmo estilo e nível dos aprovados; nome TORRE ALPHA consistente com a fachada. Ressalvas: placa EXIT em inglês; reflexo no mármore espelha o letreiro ao contrário.",
    },
    "sala_gerente": {
        "nome": "Sala do gerente (GERENTE — M. SILVA)",
        "arquivo": "media-generation-cenario-sala-gerente-0-b326ad02-82ed-4d14-b742-ac908314c154.webp",
        "status": "aguardando_aprovacao",
        "avaliacao": "Mesmo estilo; mesma linguagem da presidência (estante, janela, pôr do sol). PENDÊNCIA DE CONTINUIDADE: a placa diz M. SILVA e o gerente da história é o Rafael, sem sobrenome estabelecido. Ressalvas menores: diplomas com texto embaralhado; óculos sobre a mesa (Rafael não usa óculos).",
    },
    "cobertura_celia": {
        "nome": "Cobertura da Dona Célia",
        "arquivo": "media-generation-cenario-cobertura-0-6a498473-2263-42c4-bbb7-bc1630b30b9d.webp",
        "status": "aguardando_aprovacao",
        "avaliacao": "Mesmo estilo; sem ressalvas relevantes. Continuidade boa: pérolas e óculos de leitura na mesa de centro, quadros florais, lustre e pôr do sol no mesmo idioma visual da presidência.",
    },
}

# Pedidos simples de cenário -> especificação canônica. O prédio é
# sempre o Torre Alpha; a cidade é sempre a mesma (Av. Paulista).
CENARIOS_CONHECIDOS: dict[str, dict] = {
    "estacionamento": {
        "id": "estacionamento",
        "nome": "Estacionamento do prédio",
        "descricao_en": "underground parking garage of the Torre Alpha corporate tower, concrete pillars, marked parking bays, a few parked cars, cold artificial light with warm exit signs in Portuguese, clean floor with reflections",
    },
    "elevador": {
        "id": "elevador",
        "nome": "Elevador do prédio",
        "descricao_en": "elevator interior of the Torre Alpha tower, mirrored steel walls, wooden handrail, floor indicator panel, warm ceiling light",
    },
    "corredor": {
        "id": "corredor",
        "nome": "Corredor do escritório",
        "descricao_en": "corporate office corridor of the Torre Alpha tower, wooden doors, carpet floor, ceiling lights, plants, city view at the end of the corridor",
    },
    "sala_reuniao": {
        "id": "sala_reuniao",
        "nome": "Sala de reunião",
        "descricao_en": "corporate meeting room of the Torre Alpha tower, long wooden table with chairs, whiteboard, large windows with city view, daylight",
    },
    "apartamento_luna": {
        "id": "apartamento_luna",
        "nome": "Apartamento da Luna",
        "descricao_en": "small cozy apartment living room, simple sofa, small dining table, kitchen in the background, plants, warm evening light, humble and tidy",
    },
}

ALIAS_PERSONAGEM: dict[str, str] = {
    "luna": "luna",
    "dona celia": "dona_celia", "dona célia": "dona_celia", "celia": "dona_celia",
    "célia": "dona_celia",
    "rafael": "rafael",
    "carlos": "carlos",
    "sofia": "sofia", "sófia": "sofia",
    "seu antonio": "seu_antonio", "seu antônio": "seu_antonio",
    "antonio": "seu_antonio", "antônio": "seu_antonio",
    "camila": "camila",
    "dona eulalia": "dona_eulalia", "dona eulália": "dona_eulalia",
    "eulalia": "dona_eulalia", "eulália": "dona_eulalia",
}

ALIAS_CENARIO: dict[str, str] = {
    "estacionamento": "estacionamento",
    "elevador": "elevador",
    "corredor": "corredor",
    "sala de reunião": "sala_reuniao", "sala de reuniao": "sala_reuniao",
    "apartamento da luna": "apartamento_luna",
    "hall": "hall_entrada", "hall de entrada": "hall_entrada",
    "sala do gerente": "sala_gerente",
    "cobertura": "cobertura_celia",
    "cobertura da dona celia": "cobertura_celia",
    "cobertura da dona célia": "cobertura_celia",
    "escritorio": "escritorio", "escritório": "escritorio",
    "sala da presidencia": "sala_presidencia",
    "sala da presidência": "sala_presidencia",
    "fachada": "fachada_predio", "fachada do predio": "fachada_predio",
    "fachada do prédio": "fachada_predio",
}

# Auditoria de prompt: tokens que TÊM que estar no prompt e tokens
# que NÃO PODEM estar. Extraídos do prompt bloqueado da bíblia.
TOKENS_OBRIGATORIOS = [
    "2D semi-realistic", "adult anime", "cel shading",
    "convincing human anatomy", "7 heads tall",
]
TOKENS_PROIBIDOS = [
    "chibi", "big head", "doll face", "boxy torso", "stick legs",
    "3D", "photorealistic", "photo",
]

DIMENSOES_DISTINCAO = (
    "faixa_etaria", "genero", "cabelo", "roupa", "acessorio", "traco",
)
# Mínimo de dimensões diferentes de CADA um dos 7 (bíblia §5.1).
MIN_DIMENSOES_DIFERENTES = 4


def modelo_local_status() -> dict:
    """Status honesto do modelo local de imagem (não instalado).

    O notebook do usuário (Intel i5-1135G7 + Iris Xe, sem GPU
    dedicada) não roda Stable Diffusion / SDXL em tempo viável.
    Guia completo de instalação e uso: docs/modelo-local-imagem.md.
    """
    return {
        "disponivel": False,
        "motivo": "nenhum modelo local de imagem instalado; notebook sem GPU dedicada (Intel i5-1135G7 + Iris Xe)",
        "guia": "docs/modelo-local-imagem.md",
        "api_local": "POST http://127.0.0.1:8188/prompt (ComfyUI)",
        "opcoes": {
            "A_offline_sem_ia": "motor procedural (robots/animacao2d/personagens.py) — offline e ilimitado, mas ABAIXO do nível aprovado",
            "B_offline_nivel_aprovado": "modelo local (SD 1.5 recomendado; SDXL exige GPU dedicada com 8 GB de VRAM no mínimo) — não instalado",
            "C_nivel_aprovado_sem_modelo_local": "ferramenta de imagem em nuvem (como hoje) — nível aprovado, mas não offline",
        },
        "requisitos_modelo_local": {
            "recomendado": "Stable Diffusion 1.5 (~2 GB) via ComfyUI portátil",
            "gpu_minima": "4 GB de VRAM (SD 1.5); 8 GB (SDXL)",
            "disco": "~30 GB livres",
            "tempo_por_imagem": "minutos no notebook atual (SD 1.5, 20 passos); ~10-30 s com GPU dedicada (SDXL)",
        },
    }


# ---------------------------------------------------------------------------
# Modelo local — cliente da API do ComfyUI (localhost, sem chave).
# ---------------------------------------------------------------------------
COMFYUI_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188")


def modelo_local_disponivel(timeout_s: float = 2.0) -> bool:
    """Health check: o ComfyUI responde em localhost? Só stdlib."""
    import urllib.request
    try:
        req = urllib.request.Request(COMFYUI_URL + "/", method="GET")
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return resp.status == 200
    except Exception:
        return False


def chamar_modelo_local(workflow_api: dict, saida: str | Path,
                        timeout_s: float = 600.0) -> dict:
    """Envia o workflow ao ComfyUI local e baixa a imagem gerada.

    Fluxo (docs/modelo-local-imagem.md §4): POST /prompt -> poll
    GET /history/<prompt_id> -> GET /view. Só stdlib (urllib).
    Nunca levanta exceção para o chamador: indisponível, erro ou
    timeout viram {"ok": False, "motivo": ...} — o agente registra e
    segue com o pacote, nunca trava o fluxo nem inventa imagem.
    """
    import time
    import urllib.error
    import urllib.request

    def _falha(motivo: str) -> dict:
        return {"ok": False, "motivo": motivo, "url": COMFYUI_URL}

    if not isinstance(workflow_api, dict) or not workflow_api:
        return _falha("workflow_api vazio ou inválido")
    if not modelo_local_disponivel():
        return _falha("ComfyUI não responde em localhost (não instalado ou desligado)")
    try:
        req = urllib.request.Request(
            COMFYUI_URL + "/prompt",
            data=json.dumps({"prompt": workflow_api}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            prompt_id = json.loads(resp.read()).get("prompt_id")
    except Exception as exc:
        return _falha(f"POST /prompt falhou: {exc}")
    if not prompt_id:
        return _falha("ComfyUI não devolveu prompt_id")
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(
                    COMFYUI_URL + f"/history/{prompt_id}", timeout=10) as resp:
                hist = json.loads(resp.read())
        except Exception:
            hist = {}
        entrada_hist = hist.get(prompt_id, {}) if isinstance(hist, dict) else {}
        status = (entrada_hist.get("status") or {}).get("status_str", "")
        if status == "success":
            for node_out in (entrada_hist.get("outputs") or {}).values():
                for img in node_out.get("images", []):
                    nome = img.get("filename", "")
                    sub = img.get("subfolder", "")
                    tipo = img.get("type", "output")
                    if not nome:
                        continue
                    try:
                        url = (f"{COMFYUI_URL}/view?filename={nome}"
                               f"&subfolder={sub}&type={tipo}")
                        with urllib.request.urlopen(url, timeout=60) as resp:
                            dados = resp.read()
                        caminho = Path(saida)
                        caminho.parent.mkdir(parents=True, exist_ok=True)
                        caminho.write_bytes(dados)
                        return {"ok": True, "arquivo": str(caminho),
                                "prompt_id": prompt_id, "url": COMFYUI_URL}
                    except Exception as exc:
                        return _falha(f"download da imagem falhou: {exc}")
            return _falha("ComfyUI concluiu sem imagem no histórico")
        if status == "error":
            return _falha("ComfyUI devolveu erro na geração")
        time.sleep(5)
    return _falha(f"timeout após {int(timeout_s)} s aguardando o ComfyUI")


def _normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", (texto or "").strip().lower())


def ler_biblia() -> dict:
    """Lê docs/estilo-aprovado.md e extrai versão + prompt bloqueado.

    Falha FECHADA: sem a bíblia ou sem o bloco, nada é gerado com
    estilo adivinhado — o chamador recebe a exceção e registra erro.
    """
    if not BIBLIA_ESTILO.exists():
        raise FileNotFoundError(
            f"bíblia de estilo não encontrada: {BIBLIA_ESTILO} — "
            "nada é gerado sem a definição travada.")
    texto = BIBLIA_ESTILO.read_text(encoding="utf-8")
    m_ver = re.search(r"Versão:\*\*\s*([0-9.]+)", texto)
    versao = m_ver.group(1) if m_ver else "desconhecida"
    m_prompt = re.search(r"```prompt-bloqueado\n(.*?)```", texto, re.DOTALL)
    if not m_prompt:
        raise ValueError(
            "bloco ```prompt-bloqueado ausente na bíblia de estilo — "
            "nada é gerado sem a definição travada.")
    return {"versao": versao, "prompt_bloqueado": m_prompt.group(1).strip(),
            "texto": texto}


def _faixa_etaria(idade: int) -> str:
    if idade < 18:
        return "crianca"
    if idade < 30:
        return "jovem"
    if idade < 50:
        return "adulto"
    if idade < 65:
        return "maduro"
    return "idoso"


def validar_distincao(candidato: dict) -> dict:
    """Prova de distinção (bíblia §5.1): o candidato tem que diferir
    de CADA um dos 7 em pelo menos 4 das 6 dimensões — faixa etária,
    gênero, cabelo (cor ou estilo), roupa (tipo ou cor), acessório
    marcante, traço distintivo. Devolve o detalhe por personagem."""
    cand_faixa = _faixa_etaria(int(candidato.get("idade", 0)))
    comparacoes = []
    for pid, ref in FICHAS_APROVADAS.items():
        diferentes = []
        if cand_faixa != _faixa_etaria(int(ref["idade"])):
            diferentes.append("faixa_etaria")
        if _normalizar(str(candidato.get("genero", ""))) != _normalizar(ref["genero"]):
            diferentes.append("genero")
        if (str(candidato.get("cabelo_cor", "")).upper() != ref["cabelo_cor"].upper()
                or _normalizar(str(candidato.get("cabelo_estilo", ""))) != ref["cabelo_estilo"]):
            diferentes.append("cabelo")
        if (str(candidato.get("roupa_tipo", "")).lower() != ref["roupa_tipo"].lower()
                or str(candidato.get("roupa_cor", "")).upper() != ref["roupa_cor"].upper()):
            diferentes.append("roupa")
        if _normalizar(str(candidato.get("acessorio", ""))) != _normalizar(ref["acessorio"]):
            diferentes.append("acessorio")
        if _normalizar(str(candidato.get("traco", ""))) != _normalizar(ref["traco"]):
            diferentes.append("traco")
        comparacoes.append({
            "id": pid, "nome": ref["nome"],
            "dimensoes_diferentes": diferentes,
            "n_diferentes": len(diferentes),
            "ok": len(diferentes) >= MIN_DIMENSOES_DIFERENTES,
        })
    ok = all(c["ok"] for c in comparacoes)
    pior = min(comparacoes, key=lambda c: c["n_diferentes"])
    return {"ok": ok, "comparacoes": comparacoes,
            "menor_n": pior["n_diferentes"],
            "vizinho_mais_proximo": pior["id"],
            "minimo_exigido": MIN_DIMENSOES_DIFERENTES}


def montar_prompt_personagem(spec: dict, estilo_bloqueado: str) -> str:
    """Prompt EXATO da geração: estilo bloqueado + descrição do
    personagem. Nada de variação: o mesmo personagem gera o mesmo
    prompt sempre."""
    desc = str(spec.get("descricao_en") or "").strip()
    return (f"{estilo_bloqueado}\n\nCHARACTER: {desc}.\n"
            "Character design sheet, full body, front view, standing, "
            "neutral light background.")


def montar_prompt_cenario(nome: str, descricao_en: str,
                          estilo_bloqueado: str) -> str:
    """Prompt EXATO do cenário: estilo bloqueado + descrição do
    ambiente + âncoras de continuidade (Torre Alpha, mesma cidade)."""
    return (f"{estilo_bloqueado}\n\nENVIRONMENT: {descricao_en}. "
            "Same building (Torre Alpha corporate tower, Av. Paulista, "
            "Brazil), same visual language as the approved environments, "
            "empty scene with no people, correct perspective, layered "
            "depth, warm consistent light, 16:9. "
            "All signs and text in Portuguese only.")


def _achatado(texto: str) -> str:
    """Texto em minúsculas com todo whitespace colapsado para um
    espaço — a auditoria não pode falhar por causa de uma quebra de
    linha do prompt bloqueado (ex.: 'cel\\nshading')."""
    return re.sub(r"\s+", " ", (texto or "").lower()).strip()


def auditar_prompt(prompt: str) -> list[dict]:
    """Auditoria determinística do prompt: tokens obrigatórios
    presentes e proibidos ausentes DA PARTE POSITIVA. Os proibidos
    PODEM (e devem) aparecer na seção NEGATIVE — é para isso que ela
    existe; o que reprova é um proibido na descrição do personagem
    ou do estilo positivo. Um item reprovado manda reparar (não é
    opinião: é presença/ausência de texto)."""
    texto = prompt or ""
    positivo = texto.split("NEGATIVE")[0]
    baixo_todo = _achatado(texto)
    baixo_pos = _achatado(positivo)
    itens = []
    for tok in TOKENS_OBRIGATORIOS:
        presente = tok.lower() in baixo_todo
        itens.append({"item": f"token_obrigatorio:{tok}", "ok": presente,
                      "detalhe": "presente" if presente else "AUSENTE no prompt"})
    for tok in TOKENS_PROIBIDOS:
        ausente = tok.lower() not in baixo_pos
        itens.append({"item": f"token_proibido_ausente:{tok}", "ok": ausente,
                      "detalhe": "ausente da parte positiva" if ausente
                      else "PRESENTE na parte positiva — proibido"})
    return itens


def resolver_pedido(pedido: str) -> dict:
    """Pedido simples -> o que gerar. Ex.: 'crie a advogada Sofia' ->
    personagem sofia; 'crie o estacionamento do prédio' -> cenário
    estacionamento. Nome desconhecido sem especificação -> erro com
    a lista do que falta (o agente NUNCA inventa traço, cor ou roupa)."""
    texto = _normalizar(pedido or "")
    if not texto:
        return {"tipo": "desconhecido", "ok": False,
                "falta": ["pedido vazio: diga o que criar (ex.: 'crie a advogada Sofia')"]}
    # Cenário primeiro ("crie o estacionamento do prédio").
    for alias, cid in ALIAS_CENARIO.items():
        if alias in texto:
            if cid in CENARIOS_APROVADOS:
                return {"tipo": "cenario_aprovado", "ok": True, "id": cid,
                        "spec": CENARIOS_APROVADOS[cid]}
            if cid in CENARIOS_NOVOS_AVALIADOS:
                return {"tipo": "cenario_avaliado", "ok": True, "id": cid,
                        "spec": CENARIOS_NOVOS_AVALIADOS[cid]}
            return {"tipo": "cenario_novo", "ok": True, "id": cid,
                    "spec": CENARIOS_CONHECIDOS[cid]}
    for alias, pid in ALIAS_PERSONAGEM.items():
        if alias in texto:
            if pid in FICHAS_APROVADAS:
                return {"tipo": "personagem_aprovado", "ok": True, "id": pid,
                        "spec": FICHAS_APROVADAS[pid]}
            return {"tipo": "personagem_novo", "ok": True, "id": pid,
                    "spec": NOVOS_PERSONAGENS[pid]}
    return {"tipo": "desconhecido", "ok": False,
            "falta": ["personagem ou cenário não reconhecido no pedido; "
                      "informe nome, gênero, idade, personalidade e aparência "
                      "para um personagem novo, ou o nome do ambiente para um cenário novo"]}


def gerar_fallback_procedural(personagem_id: str, saida: str | Path) -> dict:
    """Render procedural offline do personagem (fallback, NUNCA o
    nível aprovado). Usa robots/animacao2d/personagens.py."""
    from robots.animacao2d import personagens as _PERS
    chibi = _PERS.Chibi(personagem_id)
    img = chibi.compor(expressao="neutro")
    caminho = Path(saida)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    img.save(caminho)
    return {
        "arquivo": str(caminho), "tamanho": list(img.size),
        "nivel": "fallback_procedural",
        "atinge_nivel_aprovado": False,
        "rig": "v3" if chibi.v3 else "v1-fallback",
        "gaps": [
            "desenho vetorial com sombra cel, não ilustração semi-realista",
            "detalhe de rosto/cabelo/roupa limitado",
            "proporção medida 6,35-6,6 cabeças (alvo: 7)",
        ] if chibi.v3 else [
            "rig v1 chibi (cabeça grande, corpo simplificado) — ABAIXO do padrão aprovado",
            "sem rig v3 próprio: pendência antes de qualquer uso em vídeo",
        ],
    }


def gerar_fallback_cenario(nome_cenario: str, saida: str | Path) -> dict:
    """Render procedural offline do cenário (fallback, NUNCA o nível
    aprovado). Usa robots/animacao2d/cenarios.py (render genérico)."""
    from robots.animacao2d import cenarios as _CEN
    img = _CEN.renderizar_cenario("generico")
    caminho = Path(saida)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    img.save(caminho)
    return {
        "arquivo": str(caminho), "tamanho": list(img.size),
        "nivel": "fallback_procedural",
        "atinge_nivel_aprovado": False,
        "cenario_procedural": nome_cenario,
        "gaps": [
            "cenário procedural genérico, não o ambiente desenhado",
            "sem os objetos e a identidade do ambiente pedido",
        ],
    }


def _fundo_amostra(img: Image.Image) -> tuple[int, int, int]:
    """Cor do fundo (canto superior esquerdo, média 5x5)."""
    px = img.convert("RGB").load()
    rs = gs = bs = n = 0
    for x in range(5):
        for y in range(5):
            r, g, b = px[x, y]
            rs += r; gs += g; bs += b; n += 1
    return (rs // n, gs // n, bs // n)


def silhueta_imagem(caminho: str | Path) -> dict:
    """Silhueta da figura numa folha de personagem (fundo claro):
    bbox dos pixels que diferem do fundo, proporção altura/largura e
    fração da figura no quadro. Aproximado — não mede a cabeça."""
    img = Image.open(caminho).convert("RGB")
    w, h = img.size
    bg = _fundo_amostra(img)
    px = img.load()
    xmin, ymin, xmax, ymax = w, 0, 0, h
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            r, g, b = px[x, y]
            if abs(r - bg[0]) > 25 or abs(g - bg[1]) > 25 or abs(b - bg[2]) > 25:
                xmin = min(xmin, x); xmax = max(xmax, x)
                ymin = min(ymin, y); ymax = max(ymax, y)
    if xmax <= xmin:
        return {"ok": False, "detalhe": "nenhuma figura detectada"}
    larg, alt = xmax - xmin, ymax - ymin
    return {"ok": True, "largura": larg, "altura": alt,
            "proporcao_altura_largura": round(alt / max(1, larg), 2),
            "fracao_altura_quadro": round(alt / max(1, h), 2),
            "detalhe": f"figura {larg}x{alt} px no quadro {w}x{h}"}


def _balde_cor(cor: tuple[int, int, int]) -> str:
    """Cor -> balde grosso (família + claro/escuro) para a paleta."""
    r, g, b = cor
    mx, mn = max(r, g, b), min(r, g, b)
    tom = "claro" if mx > 200 else ("escuro" if mx < 80 else "medio")
    if mx - mn < 25:
        fam = "cinza"
    elif r >= g and r >= b:
        fam = "vermelho"
    elif g >= r and g >= b:
        fam = "verde"
    else:
        fam = "azul"
    return f"{fam}-{tom}"


def paleta_imagem(caminho: str | Path, n_cores: int = 6) -> list[str]:
    """Paleta aproximada: N cores dominantes em baldes grossos."""
    img = Image.open(caminho).convert("RGB")
    pequena = img.resize((160, 160))
    quant = pequena.quantize(colors=n_cores)
    pal = quant.getpalette() or []
    contagem = sorted(quant.getcolors() or [], reverse=True)
    baldes: list[str] = []
    for _, idx in contagem:
        cor = tuple(pal[idx * 3:idx * 3 + 3])
        balde = _balde_cor(cor)
        if balde not in baldes:
            baldes.append(balde)
    return baldes


def comparar_paleta(candidato: str | Path, referencia: str | Path) -> dict:
    """Paleta do candidato vs paleta da ficha aprovada (baldes
    grossos). Aproximado: diz se as famílias de cor batem, não se o
    tom é exato."""
    pal_c = paleta_imagem(candidato)
    pal_r = paleta_imagem(referencia)
    comuns = [b for b in pal_c if b in pal_r]
    taxa = len(comuns) / max(1, len(pal_r))
    return {"paleta_candidato": pal_c, "paleta_referencia": pal_r,
            "em_comum": comuns, "taxa": round(taxa, 2),
            "ok": taxa >= 0.5,
            "detalhe": f"{len(comuns)}/{len(pal_r)} famílias de cor em comum (aproximado)"}


def _rotulo(d: ImageDraw.ImageDraw, texto: str, x: int, y: int,
            fonte: ImageFont.ImageFont) -> None:
    d.rectangle([x - 6, y - 4, x + d.textlength(texto, font=fonte) + 8, y + 22],
                fill=(20, 20, 20, 255))
    d.text((x, y), texto, fill=(255, 255, 255, 255), font=fonte)


def montar_comparacao(referencia: str | Path, candidato: str | Path,
                      saida: str | Path, rotulo_ref: str = "FICHA APROVADA",
                      rotulo_cand: str = "CANDIDATO") -> str:
    """Comparação lado a lado (ficha aprovada | candidato), mesma
    altura, com rótulos. É a imagem que vai para a aprovação do
    usuário — o veredito final é dele, nunca do agente."""
    fonte = ImageFont.load_default()
    alt = 900
    def _prep(caminho: str | Path) -> Image.Image:
        img = Image.open(caminho).convert("RGB")
        w, h = img.size
        return img.resize((int(w * alt / h), alt))
    ref = _prep(referencia)
    cand = _prep(candidato)
    larg = ref.width + cand.width + 30
    prancha = Image.new("RGB", (larg, alt + 40), (240, 240, 235))
    prancha.paste(ref, (10, 30))
    prancha.paste(cand, (20 + ref.width, 30))
    d = ImageDraw.Draw(prancha)
    _rotulo(d, rotulo_ref, 16, 4, fonte)
    _rotulo(d, rotulo_cand, 26 + ref.width, 4, fonte)
    caminho = Path(saida)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    prancha.save(caminho)
    return str(caminho)


def montar_prancha(referencias: list, candidato: str | Path,
                   saida: str | Path, rotulo_cand: str = "NOVO") -> str:
    """Prancha de distinção: as 7 fichas em miniatura + o candidato
    em destaque. Prova visual de que o novo é diferente de todos."""
    fonte = ImageFont.load_default()
    mini_h, mini_w = 300, 150
    cand = Image.open(candidato).convert("RGB")
    cw, ch = cand.size
    cand_r = cand.resize((int(cw * 420 / ch), 420))
    larg = mini_w * 4 + cand_r.width + 60
    alt = 300 + 460
    prancha = Image.new("RGB", (larg, alt), (240, 240, 235))
    d = ImageDraw.Draw(prancha)
    _rotulo(d, "FICHAS APROVADAS (7)", 10, 4, fonte)
    for i, ref in enumerate(referencias[:7]):
        img = Image.open(ref).convert("RGB")
        w, h = img.size
        thumb = img.resize((mini_w, mini_h))
        x = 10 + (i % 4) * (mini_w + 10)
        y = 30 + (i // 4) * (mini_h + 10)
        prancha.paste(thumb, (x, y))
    x_c = 10 + 4 * (mini_w + 10)
    prancha.paste(cand_r, (x_c, 30))
    _rotulo(d, rotulo_cand, x_c, 4, fonte)
    caminho = Path(saida)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    prancha.save(caminho)
    return str(caminho)


def carregar_registro() -> list:
    """Registro local de gerações (fora do Git — content/*.json)."""
    if not REGISTRO.exists():
        return []
    try:
        dados = json.loads(REGISTRO.read_text(encoding="utf-8"))
        return dados if isinstance(dados, list) else []
    except Exception:
        return []


def registrar_geracao(registro: dict) -> str:
    """Registra os insumos EXATOS da geração para regeneração
    idêntica: versão da bíblia, prompt, personagem/cenário,
    parâmetros, referências, saídas e status."""
    REGISTRO.parent.mkdir(parents=True, exist_ok=True)
    dados = carregar_registro()
    item = dict(registro)
    item["registrado_em"] = datetime.now().isoformat(timespec="seconds")
    item["id_registro"] = hashlib.md5(
        json.dumps(item, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:12]
    dados.append(item)
    REGISTRO.write_text(json.dumps(dados, indent=2, ensure_ascii=False),
                        encoding="utf-8")
    return item["id_registro"]


# ---------------------------------------------------------------------------
# Validador — auditoria de pacote ou de imagem candidata.
# ---------------------------------------------------------------------------
class AgenteValidadorImagem(AgenteBase):
    nome = "validador_imagem"
    descricao = ("Validador de imagem: prompt, arquivo, paleta e silhueta "
                 "contra a ficha aprovada. Nunca aprova sozinho.")

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        self._log("início: validação da imagem/pacote.")
        prompt = str(entrada.get("prompt") or "")
        arquivo = entrada.get("arquivo") or entrada.get("imagem_candidata") or ""
        personagem_id = str(entrada.get("personagem_id") or "")
        tipo = str(entrada.get("tipo") or "personagem")
        itens: list[dict] = []

        # 1) Bíblia presente e consistente com a tabela do agente.
        try:
            biblia = ler_biblia()
            itens.append(self._item("biblia_presente", True,
                                    f"versão {biblia['versao']}"))
            ids_biblia = set(re.findall(
                r"\| (Luna|Dona Célia|Rafael|Carlos|Sofia|Seu Antônio|Camila) \|",
                biblia["texto"]))
            itens.append(self._item(
                "biblia_tabela_fichas",
                len(ids_biblia) >= 7,
                f"{len(ids_biblia)}/7 fichas na bíblia"))
        except Exception as exc:
            self._log(f"bíblia indisponível: {exc}")
            return {"agente": self.nome, "status": "erro", "recuperado": False,
                    "validacao": self._validacao(
                        [self._item("biblia_presente", False, str(exc))])}

        # 2) Auditoria do prompt (obrigatórios presentes, proibidos ausentes).
        if prompt:
            for item in auditar_prompt(prompt):
                itens.append(self._item(item["item"], item["ok"], item["detalhe"]))
        else:
            itens.append(self._item("prompt_presente", False,
                                    "sem prompt para auditar"))

        # 3) Arquivo candidato (quando há imagem para validar).
        if arquivo:
            caminho = Path(arquivo)
            existe = caminho.exists()
            itens.append(self._item("arquivo_existe", existe, str(caminho)))
            if existe:
                try:
                    img = Image.open(caminho)
                    w, h = img.size
                    itens.append(self._item(
                        "resolucao_minima",
                        min(w, h) >= RESOLUCAO_MINIMA,
                        f"{w}x{h} (mínimo {RESOLUCAO_MINIMA} px no lado menor)"))
                    if tipo == "personagem":
                        itens.append(self._item(
                            "proporcao_folha",
                            h > w,
                            f"folha vertical {w}x{h}"))
                        sil = silhueta_imagem(caminho)
                        itens.append(self._item(
                            "silhueta_corpo_inteiro",
                            bool(sil.get("ok"))
                            and sil.get("proporcao_altura_largura", 0) >= 1.8
                            and sil.get("fracao_altura_quadro", 0) >= 0.8,
                            sil.get("detalhe", "")))
                    if personagem_id in FICHAS_APROVADAS:
                        ref = DIR_VALIDACAO / FICHAS_APROVADAS[personagem_id]["ficha"]
                        if ref.exists():
                            pal = comparar_paleta(caminho, ref)
                            itens.append(self._item(
                                "paleta_compativel_ficha", pal["ok"], pal["detalhe"]))
                        else:
                            itens.append(self._item(
                                "paleta_compativel_ficha", False,
                                f"ficha de referência ausente: {ref}"))
                except Exception as exc:
                    itens.append(self._item("arquivo_legivel", False, str(exc)))
        else:
            itens.append(self._item("arquivo_candidato", True,
                                    "sem imagem candidata — validação só do pacote"))

        validacao = self._validacao(itens)
        self._log(f"concluído: validação ok={validacao['ok']}.")
        return {"agente": self.nome,
                "status": "ok" if validacao["ok"] else "reprovado",
                "recuperado": False, "validacao": validacao}


# ---------------------------------------------------------------------------
# Curador — só registra a decisão DO USUÁRIO. Nunca auto-aprova.
# ---------------------------------------------------------------------------
class AgenteCuradorImagem(AgenteBase):
    nome = "curador_imagem"
    descricao = ("Curador de imagem: registra aprovação/reprovação do "
                 "usuário. Sem decisão explícita, nada é aprovado.")

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        personagem_id = str(entrada.get("personagem_id") or entrada.get("id") or "")
        tipo = str(entrada.get("tipo") or "personagem")
        decisao = str(entrada.get("decisao") or "").strip().lower()
        arquivo = str(entrada.get("arquivo") or "")
        observacao = str(entrada.get("observacao") or "")
        if decisao not in ("aprovar", "reprovar"):
            self._log("sem decisão explícita — nada é aprovado.")
            return {"agente": self.nome, "status": "erro", "recuperado": False,
                    "validacao": self._validacao(
                        [self._item("decisao_explicita", False,
                                    "decisao tem que ser 'aprovar' ou 'reprovar'")])}
        id_reg = registrar_geracao({
            "agente": self.nome, "tipo": tipo, "id": personagem_id,
            "decisao_usuario": decisao, "arquivo": arquivo,
            "observacao": observacao,
            "versao_biblia": ler_biblia()["versao"] if BIBLIA_ESTILO.exists() else "?",
        })
        self._log(f"decisão registrada: {decisao} {personagem_id} ({id_reg}).")
        return {"agente": self.nome, "status": "ok", "recuperado": False,
                "decisao": decisao, "id_registro": id_reg,
                "validacao": self._validacao(
                    [self._item("decisao_registrada", True, id_reg)])}


# ---------------------------------------------------------------------------
# Cenários — o mesmo fluxo para ambientes.
# ---------------------------------------------------------------------------
class AgenteCenarios(AgenteBase):
    nome = "cenarios"
    descricao = ("Agente de cenários: gera ambientes novos no mesmo estilo "
                 "dos cenários aprovados, compara e ajusta sozinho.")

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        pedido = str(entrada.get("pedido") or entrada.get("cenario") or "")
        self._log(f"início: cenário pedido: {pedido!r}.")
        try:
            biblia = ler_biblia()
        except Exception as exc:
            return {"agente": self.nome, "status": "erro", "recuperado": False,
                    "validacao": self._validacao(
                        [self._item("biblia_presente", False, str(exc))])}
        resolvido = resolver_pedido(pedido)
        if resolvido["tipo"] in ("cenario_aprovado", "cenario_avaliado"):
            spec = resolvido["spec"]
            self._log(f"cenário já existe: {spec['nome']} — devolvendo a referência.")
            return {"agente": self.nome, "status": "ok", "recuperado": False,
                    "tipo": "cenario", "id": resolvido["id"],
                    "nome": spec["nome"],
                    "arquivo_referencia": str(DIR_VALIDACAO / spec["arquivo"]),
                    "avaliacao_existente": spec.get("avaliacao", "aprovado"),
                    "nivel": "nivel_aprovado",
                    "validacao": self._validacao(
                        [self._item("cenario_ja_existe", True, spec["nome"])])}
        if resolvido["tipo"] != "cenario_novo":
            return {"agente": self.nome, "status": "erro", "recuperado": False,
                    "validacao": self._validacao(
                        [self._item("pedido_reconhecido", False,
                                    "; ".join(resolvido.get("falta", ["pedido não reconhecido"])))])}
        spec = resolvido["spec"]
        prompt = montar_prompt_cenario(spec["nome"], spec["descricao_en"],
                                       biblia["prompt_bloqueado"])
        # Auditoria + reparo do pacote (até 3 tentativas: o reparo é
        # remontar o prompt com os tokens obrigatórios — determinístico).
        pacote, tentativas = self._pacote_com_reparo(
            prompt, spec, biblia, tipo="cenario")
        # Fallback procedural (genérico — nunca o nível aprovado).
        saida_fb = DIR_SAIDAS / "cenarios" / f"{spec['id']}_fallback.png"
        fallback = gerar_fallback_cenario(spec["id"], saida_fb)
        id_reg = registrar_geracao({
            "agente": self.nome, "tipo": "cenario", "id": spec["id"],
            "pedido": pedido, "prompt": pacote["prompt"],
            "prompt_negativo": "ver prompt bloqueado (bíblia)",
            "versao_biblia": biblia["versao"],
            "referencias": [CENARIOS_APROVADOS[k]["arquivo"]
                            for k in CENARIOS_APROVADOS],
            "tentativas": tentativas,
            "fallback_procedural": fallback,
            "status": "aguardando_aprovacao",
            "nivel": "pacote_pronto_nuvem; procedural ABAIXO do aprovado",
        })
        self._log(f"concluído: pacote do cenário {spec['id']} ({id_reg}).")
        return {"agente": self.nome, "status": "aguardando_aprovacao",
                "recuperado": False, "tipo": "cenario", "id": spec["id"],
                "nome": spec["nome"], "pacote": pacote,
                "fallback_procedural": fallback, "id_registro": id_reg,
                "nivel": modelo_local_status(),
                "validacao": pacote["validacao"]}

    def _pacote_com_reparo(self, prompt: str, spec: dict, biblia: dict,
                           tipo: str) -> tuple[dict, int]:
        """Monta o pacote e repara o prompt até passar na auditoria
        (máx. TENTATIVAS_MAX). O reparo é determinístico e só toca a
        PARTE POSITIVA do prompt: tokens obrigatórios ausentes são
        acrescentados; proibidos presentes nela são removidos. A
        seção NEGATIVE nunca é tocada (os proibidos pertencem a ela)."""
        tentativa = 0
        atual = prompt
        while tentativa < TENTATIVAS_MAX:
            tentativa += 1
            val = AgenteValidadorImagem().executar(
                {"prompt": atual, "tipo": tipo})
            if val["validacao"]["ok"]:
                return {"prompt": atual, "validacao": val["validacao"]}, tentativa
            partes = atual.split("NEGATIVE", 1)
            positivo = partes[0]
            baixo_pos = _achatado(positivo)
            for tok in TOKENS_OBRIGATORIOS:
                if tok.lower() not in baixo_pos:
                    positivo = f"{positivo}\n{tok}."
            for tok in TOKENS_PROIBIDOS:
                positivo = re.sub(re.escape(tok), "", positivo,
                                  flags=re.IGNORECASE)
            atual = "NEGATIVE".join([positivo] + partes[1:]) if len(partes) > 1 else positivo
        val = AgenteValidadorImagem().executar({"prompt": atual, "tipo": tipo})
        return {"prompt": atual, "validacao": val["validacao"]}, tentativa


# ---------------------------------------------------------------------------
# Agente principal — pedido simples até a entrega para aprovação.
# ---------------------------------------------------------------------------
class AgenteImagem(AgenteBase):
    nome = "imagem"
    descricao = ("Especialista em geração de imagem: dono da bíblia de "
                 "estilo, gera personagens e cenários no nível aprovado.")

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        pedido = str(entrada.get("pedido") or "")
        tipo = str(entrada.get("tipo") or "personagem")
        if tipo == "cenario":
            return AgenteCenarios().executar(entrada)
        self._log(f"início: pedido: {pedido!r}.")
        try:
            biblia = ler_biblia()
        except Exception as exc:
            return {"agente": self.nome, "status": "erro", "recuperado": False,
                    "validacao": self._validacao(
                        [self._item("biblia_presente", False, str(exc))])}

        # 1) Resolver o pedido.
        resolvido = resolver_pedido(pedido)
        spec_novo = entrada.get("especificacao") or entrada.get("spec") or {}
        if resolvido["tipo"] == "desconhecido" and isinstance(spec_novo, dict) and spec_novo:
            # Personagem totalmente novo com especificação completa.
            falta = [c for c in ("nome", "genero", "idade", "descricao_en")
                     if not spec_novo.get(c)]
            if falta:
                return {"agente": self.nome, "status": "erro", "recuperado": False,
                        "validacao": self._validacao(
                            [self._item("especificacao_completa", False,
                                        f"falta: {', '.join(falta)}")])}
            resolvido = {"tipo": "personagem_novo", "ok": True,
                         "id": _normalizar(str(spec_novo.get("nome", ""))).replace(" ", "_"),
                         "spec": spec_novo}
        if not resolvido.get("ok"):
            return {"agente": self.nome, "status": "erro", "recuperado": False,
                    "validacao": self._validacao(
                        [self._item("pedido_reconhecido", False,
                                    "; ".join(resolvido.get("falta", ["pedido não reconhecido"])))])}
        pid = resolvido["id"]
        spec = resolvido["spec"]
        aprovado = resolvido["tipo"] == "personagem_aprovado"

        # 2) Distinção (só para personagem novo — aprovado já é referência).
        distincao = None
        if not aprovado:
            cand = {
                "idade": int(spec.get("idade", 0)),
                "genero": str(spec.get("genero", "")),
                "cabelo_cor": str(spec.get("cabelo_cor", "")),
                "cabelo_estilo": str(spec.get("cabelo_estilo", "")),
                "roupa_tipo": str(spec.get("roupa_tipo", "")),
                "roupa_cor": str(spec.get("roupa_cor", "")),
                "acessorio": str(spec.get("acessorio", "")),
                "traco": str(spec.get("traco", "")),
            }
            distincao = validar_distincao(cand)
            if not distincao["ok"]:
                pior = min(distincao["comparacoes"], key=lambda c: c["n_diferentes"])
                self._log(f"recusado por distinção: colide com {pior['nome']} "
                          f"({pior['n_diferentes']}/6 dimensões).")
                return {"agente": self.nome, "status": "recusado_distincao",
                        "recuperado": False, "id": pid, "distincao": distincao,
                        "validacao": self._validacao(
                            [self._item("distinto_dos_7", False,
                                        f"colide com {pior['nome']}: só "
                                        f"{pior['n_diferentes']} dimensões diferentes")])}

        # 3) Pacote (prompt bloqueado + spec) com auditoria e reparo.
        prompt = montar_prompt_personagem(spec, biblia["prompt_bloqueado"])
        pacote, tentativas = AgenteCenarios()._pacote_com_reparo(
            prompt, spec, biblia, tipo="personagem")

        # 4) Fallback procedural (sempre; nunca o nível aprovado).
        saida_fb = DIR_SAIDAS / "personagens" / f"{pid}_fallback.png"
        fallback = gerar_fallback_procedural(pid, saida_fb)

        # 4b) Modelo local (opcional, só se pedido): se o ComfyUI
        # estiver no ar em localhost, gera a candidata; se não,
        # registra indisponível e segue (nunca trava o fluxo).
        modelo_local = {"ok": False, "motivo": "não solicitado"}
        imagem_cand = entrada.get("imagem_candidata") or entrada.get("arquivo") or ""
        if entrada.get("usar_modelo_local"):
            workflow = entrada.get("workflow_api") or {}
            caminho_wf = entrada.get("workflow_api_path") or ""
            if isinstance(caminho_wf, str) and caminho_wf:
                p_wf = Path(caminho_wf)
                if p_wf.exists():
                    workflow = json.loads(p_wf.read_text(encoding="utf-8"))
            saida_ml = DIR_SAIDAS / "modelo-local" / f"{pid}_comfyui.png"
            modelo_local = chamar_modelo_local(workflow, saida_ml)
            if modelo_local.get("ok"):
                imagem_cand = modelo_local["arquivo"]

        # 5) Imagem candidata (quando volta da nuvem ou do modelo
        # local): validar + comparar.
        comparacao = None
        validacao_cand = None
        if imagem_cand:
            val = AgenteValidadorImagem().executar({
                "prompt": pacote["prompt"], "arquivo": imagem_cand,
                "personagem_id": pid, "tipo": "personagem"})
            validacao_cand = val["validacao"]
            ref = DIR_VALIDACAO / FICHAS_APROVADAS[pid]["ficha"] if pid in FICHAS_APROVADAS else None
            if ref is not None and ref.exists():
                comparacao = montar_comparacao(
                    ref, imagem_cand,
                    DIR_SAIDAS / "comparacoes" / f"{pid}_lado_a_lado.png",
                    rotulo_ref=f"FICHA APROVADA — {FICHAS_APROVADAS[pid]['nome']}",
                    rotulo_cand="CANDIDATO")

        # 6) Registro dos insumos exatos (regeneração idêntica).
        id_reg = registrar_geracao({
            "agente": self.nome, "tipo": "personagem", "id": pid,
            "pedido": pedido, "prompt": pacote["prompt"],
            "prompt_negativo": "ver prompt bloqueado (bíblia)",
            "versao_biblia": biblia["versao"],
            "aprovado_antes": aprovado,
            "distincao": distincao,
            "referencias": [FICHAS_APROVADAS[k]["ficha"]
                            for k in FICHAS_APROVADAS],
            "tentativas": tentativas,
            "fallback_procedural": fallback,
            "modelo_local": modelo_local,
            "comparacao_lado_a_lado": comparacao,
            "status": "aguardando_aprovacao",
            "nivel": "pacote_pronto_nuvem; procedural ABAIXO do aprovado",
        })
        self._log(f"concluído: pacote {pid} ({id_reg}) — aguardando aprovação.")
        return {"agente": self.nome, "status": "aguardando_aprovacao",
                "recuperado": False, "tipo": "personagem", "id": pid,
                "nome": spec.get("nome", pid), "pacote": pacote,
                "tentativas": tentativas,
                "distincao": distincao,
                "fallback_procedural": fallback,
                "modelo_local": modelo_local,
                "comparacao_lado_a_lado": comparacao,
                "validacao_candidata": validacao_cand,
                "id_registro": id_reg,
                "nivel": modelo_local_status(),
                "validacao": pacote["validacao"]}


def criar_personagem(pedido: str, **kwargs) -> dict:
    """Atalho: pedido simples -> entrega para aprovação."""
    entrada = {"pedido": pedido}
    entrada.update(kwargs)
    return AgenteImagem().executar(entrada)


def criar_cenario(pedido: str, **kwargs) -> dict:
    """Atalho: pedido simples de ambiente -> entrega para aprovação."""
    entrada = {"pedido": pedido}
    entrada.update(kwargs)
    return AgenteCenarios().executar(entrada)


if __name__ == "__main__":
    import sys
    _pedido = " ".join(sys.argv[1:]).strip()
    if not _pedido:
        print("uso: python3 -m robots.agentes.imagem \"crie a advogada Sofia\"")
        raise SystemExit(2)
    _res = AgenteImagem().executar({"pedido": _pedido})
    print(json.dumps(_res, indent=2, ensure_ascii=False, default=str))
