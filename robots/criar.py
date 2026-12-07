#!/usr/bin/env python3
"""Comando único de criação sob demanda do CreatorYoutube.

Uso (a partir da raiz do repositório):
    python3 robots/criar.py personagem --nome Sofia
    python3 robots/criar.py personagem --nome Marina --descricao "Brazilian woman, 45, ..." \\
        --genero feminino --idade 45 --papel "vizinha (drama)"
    python3 robots/criar.py personagem --nome estacionamento --tipo cenario
    python3 robots/criar.py voz --personagem Marina --texto "Olá, eu sou a Marina."
    python3 robots/criar.py voz --personagem Sofia --texto "..." --genero feminino --idade 35
    python3 robots/criar.py trilha --estilo drama --duracao 15
    python3 robots/criar.py trilha --estilo tensao --trilha-id trilha_02_confronto_bilionario
    python3 robots/criar.py sfx --tipo porta_batendo_violenta
    python3 robots/criar.py sfx --tipo "porta bate"

O QUE CADA SUBCOMANDO FAZ (só chama o agente/módulo existente —
nada aqui reimplementa geração do zero; nada de IA local, Ollama,
free Claude, APIs de LLM ou rede):

- personagem: AgenteImagem (robots/agentes/imagem.py). Personagem
  conhecido -> pacote + fallback procedural. Personagem novo com
  especificação completa -> prova de distinção (bíblia §5.1),
  pacote com prompt bloqueado auditado e fallback procedural.
  Saída: ~/workspace/validacao-personagens-v4/geracao-imagem/
  (fallback PNG + registro em content/registro-imagem.json).
  HONESTO: o fallback procedural NÃO é o nível aprovado; o nível
  aprovado só existe via ferramenta de imagem em nuvem ou modelo
  local (ver docs/modelo-local-imagem.md). Personagem novo sem
  entrada no rig (robots/animacao2d/personagens.py ELENCO_VISUAL)
  não tem fallback: o comando salva só o pacote (prompt exato)
  e avisa — não inventa imagem.
- voz: AgenteGeradorVoz (robots/agentes/voz.py), motor Piper
  offline por padrão. Saída: ~/workspace/validacao-personagens-v4/
  segmentos/voz-<personagem>-piper.mp3, registrada como pendente
  de aprovação. A trava de voz vale aqui: voz pedida indisponível
  ou personagem com voz pendente/aprovada -> erro, sem substituir.
- trilha: AgenteMusica (robots/agentes/musica.py) + catálogo
  procedural (robots/mega_catalogo_audiovisual.py). Saída WAV em
  ~/workspace/validacao-personagens-v4/audio/. Emoção ou ID
  desconhecido -> erro, sem substituir por trilha parecida.
- sfx: o mesmo catálogo procedural, por ID exato ou pelo nome do
  evento ("porta bate" -> porta_batendo_violenta). Saída WAV no
  mesmo diretório de áudio. SFX desconhecido -> erro.

Saídas e códigos de saída: 0 = criado (ou pacote pronto, com o
aviso honesto impresso); 2 = erro de uso/falta argumento ou o
agente recusou (motivo impresso, sem arquivo gerado).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Raiz do repo no sys.path, para rodar como `python3 robots/criar.py`
# a partir de qualquer diretório (o comando resolve a própria pasta).
_REPO = Path(__file__).resolve().parents[1]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from robots.agentes.imagem import (  # noqa: E402
    AgenteCenarios,
    AgenteImagem,
    DIR_SAIDAS as DIR_SAIDAS_IMAGEM,
    FICHAS_APROVADAS,
    NOVOS_PERSONAGENS,
    auditar_prompt,
    ler_biblia,
    montar_prompt_personagem,
    registrar_geracao,
    resolver_pedido,
)
from robots.agentes.musica import selecionar_musica  # noqa: E402
from robots.agentes.voz import gerar_voz_personagem  # noqa: E402
from robots.agentes.bancos.musica import (  # noqa: E402
    listar_emocoes,
    resolver_sfx_exato,
    sfx_existe,
    sfx_para_evento,
)
from robots.mega_catalogo_audiovisual import gerar_onda_sfx_procedural  # noqa: E402

DIR_AUDIO = Path.home() / "workspace" / "validacao-personagens-v4" / "audio"
DIR_SEGMENTOS = Path.home() / "workspace" / "validacao-personagens-v4" / "segmentos"


def _erro(mensagem: str) -> int:
    print(f"ERRO: {mensagem}", file=sys.stderr)
    return 2


def _ok(titulo: str, linhas: list[str]) -> int:
    print(titulo)
    for linha in linhas:
        print(f"  {linha}")
    return 0


def _tamanho(caminho: str | Path) -> str:
    p = Path(caminho)
    if not p.exists():
        return "ausente"
    n = p.stat().st_size
    if n >= 1024 * 1024:
        return f"{n / (1024 * 1024):.2f} MB"
    if n >= 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n} bytes"


# ---------------------------------------------------------------------------
# personagem / cenario
# ---------------------------------------------------------------------------

def _perfil_conhecido(nome: str) -> dict | None:
    """Gênero/idade de personagem já tabelado (para o subcomando voz)."""
    chave = nome.strip().lower().replace(" ", "_")
    for tabela in (FICHAS_APROVADAS, NOVOS_PERSONAGENS):
        for pid, spec in tabela.items():
            if pid == chave or str(spec.get("nome", "")).lower() == nome.strip().lower():
                return {"genero": spec.get("genero"), "idade": spec.get("idade")}
    return None


def cmd_personagem(args: argparse.Namespace) -> int:
    nome = (args.nome or "").strip()
    if not nome:
        return _erro("--nome é obrigatório (ex.: --nome Sofia).")
    if args.tipo == "cenario":
        res = AgenteCenarios().executar({"pedido": f"crie {nome}"})
        return _relatar_imagem(res, nome)
    # Personagem conhecido, sem especificação nova: pedido simples.
    tem_spec = bool(args.descricao or args.genero or args.idade
                    or args.papel or args.traco)
    if not tem_spec:
        res = AgenteImagem().executar({"pedido": f"crie {nome}"})
        return _relatar_imagem(res, nome)
    # Personagem novo: especificação completa é obrigatória — o
    # agente nunca inventa traço, cor ou roupa.
    faltando = [c for c, v in
                (("--descricao", args.descricao), ("--genero", args.genero),
                 ("--idade", args.idade)) if not v]
    if faltando:
        return _erro(
            "personagem novo precisa de especificação completa; falta: "
            + ", ".join(faltando)
            + ". Ex.: --descricao \"Brazilian woman, 45, ...\" "
              "--genero feminino --idade 45")
    if str(args.genero).strip().lower() not in {"feminino", "masculino"}:
        return _erro(f"--genero inválido: {args.genero!r} (use feminino/masculino).")
    pid = nome.strip().lower().replace(" ", "_")
    spec = {
        "nome": nome,
        "genero": str(args.genero).strip().lower(),
        "idade": int(args.idade),
        "papel": args.papel or "",
        "cabelo_cor": args.cabelo_cor or "",
        "cabelo_estilo": args.cabelo_estilo or "",
        "roupa_tipo": args.roupa_tipo or "",
        "roupa_cor": args.roupa_cor or "",
        "acessorio": args.acessorio or "",
        "traco": args.traco or "",
        "descricao_en": args.descricao,
    }
    try:
        res = AgenteImagem().executar({
            "pedido": f"crie {nome}",
            "especificacao": spec,
        })
    except KeyError as exc:
        # Fallback procedural sem entrada no rig: o Chibi levanta
        # KeyError (ELENCO_VISUAL não tem o id). O pacote (prompt
        # exato) continua válido — salva só ele e avisa, sem fingir
        # que a imagem existe.
        return _pacote_sem_fallback(pid, spec, motivo=str(exc))
    return _relatar_imagem(res, nome)


def _pacote_sem_fallback(pid: str, spec: dict, motivo: str) -> int:
    """Salva só o pacote do personagem novo (prompt auditado).

    Caminho de contingência quando o rig procedural não conhece o
    personagem: usa as funções do próprio agente de imagem
    (montar_prompt_personagem + auditar_prompt + registrar_geracao),
    nunca inventa pixels.
    """
    try:
        biblia = ler_biblia()
    except Exception as exc:  # bíblia ausente: nada é gerado
        return _erro(f"bíblia de estilo indisponível: {exc}")
    prompt = montar_prompt_personagem(spec, biblia["prompt_bloqueado"])
    auditoria = auditar_prompt(prompt)
    saida = DIR_SAIDAS_IMAGEM / "personagens" / f"{pid}_pacote.json"
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps({
        "id": pid, "nome": spec.get("nome"), "tipo": "personagem",
        "especificacao": spec, "prompt": prompt,
        "prompt_negativo": "ver prompt bloqueado (bíblia)",
        "versao_biblia": biblia["versao"],
        "auditoria_prompt": auditoria,
        "auditoria_ok": all(i["ok"] for i in auditoria),
        "nivel": "pacote_pronto_nuvem; sem fallback procedural",
        "motivo_sem_fallback": motivo,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    id_reg = registrar_geracao({
        "agente": "imagem", "tipo": "personagem", "id": pid,
        "pedido": f"crie {spec.get('nome')}",
        "prompt": prompt,
        "prompt_negativo": "ver prompt bloqueado (bíblia)",
        "versao_biblia": biblia["versao"],
        "status": "pacote_pronto_sem_fallback",
        "nivel": "pacote_pronto_nuvem; sem fallback procedural",
        "motivo_sem_fallback": motivo,
    })
    print(f"AVISO: personagem novo '{pid}' sem entrada no rig procedural "
          f"(robots/animacao2d/personagens.py ELENCO_VISUAL): sem imagem "
          f"fallback. Pacote pronto para a ferramenta de imagem em nuvem "
          f"ou modelo local — nada foi inventado.")
    return _ok("PACOTE PRONTO (sem fallback procedural):", [
        f"personagem: {spec.get('nome')} (id {pid})",
        f"pacote: {saida} ({_tamanho(saida)})",
        f"auditoria do prompt: {'ok' if all(i['ok'] for i in auditoria) else 'REPROVADA — ver pacote'}",
        f"registro: {id_reg} (content/registro-imagem.json)",
        "próximo passo: gerar a imagem na nuvem com o prompt do pacote, "
        "ou adicionar o personagem ao ELENCO_VISUAL para ter fallback.",
    ])


def _relatar_imagem(res: dict, nome: str) -> int:
    status = str(res.get("status") or "erro")
    if status in {"erro", "recusado_distincao"}:
        detalhe = ""
        validacao = res.get("validacao") or {}
        itens = validacao.get("itens") or []
        detalhe = "; ".join(i.get("detalhe", "") for i in itens if not i.get("ok"))
        if status == "recusado_distincao":
            dist = res.get("distincao") or {}
            detalhe = (f"colide com {dist.get('vizinho_mais_proximo')} "
                       f"({dist.get('menor_n')}/6 dimensões diferentes; "
                       f"mínimo {dist.get('minimo_exigido')})")
        return _erro(f"personagem/cenário '{nome}' não criado: {detalhe or status}")
    linhas = [f"status: {status}"]
    if res.get("id"):
        linhas.append(f"id: {res['id']}")
    fb = res.get("fallback_procedural") or {}
    if fb.get("arquivo"):
        linhas.append(f"fallback procedural: {fb['arquivo']} ({_tamanho(fb['arquivo'])})")
        linhas.append("ATENÇÃO: fallback procedural NÃO é o nível aprovado "
                      "(desenho vetorial, não ilustração semi-realista).")
    if res.get("arquivo_referencia"):
        linhas.append(f"já existe (aprovado): {res['arquivo_referencia']}")
    if res.get("id_registro"):
        linhas.append(f"registro: {res['id_registro']} (content/registro-imagem.json)")
    if res.get("pacote"):
        linhas.append("pacote (prompt bloqueado auditado) pronto para a "
                      "ferramenta de imagem em nuvem ou modelo local.")
    return _ok(f"PERSONAGEM/CENÁRIO '{nome}' PRONTO PARA APROVAÇÃO:", linhas)


# ---------------------------------------------------------------------------
# voz
# ---------------------------------------------------------------------------

def cmd_voz(args: argparse.Namespace) -> int:
    personagem = (args.personagem or "").strip()
    texto = (args.texto or "").strip()
    if not personagem:
        return _erro("--personagem é obrigatório (ex.: --personagem Sofia).")
    if not texto:
        return _erro("--texto é obrigatório (ex.: --texto \"Olá, eu sou a Sofia.\").")
    genero = (args.genero or "").strip().lower()
    idade = args.idade
    if not genero or idade is None:
        conhecido = _perfil_conhecido(personagem)
        if conhecido is None:
            faltando = [c for c, v in
                        (("--genero", genero), ("--idade", idade)) if not v]
            return _erro("personagem desconhecido: informe "
                         + " e ".join(faltando)
                         + " (ex.: --genero feminino --idade 35).")
        genero = genero or str(conhecido["genero"] or "")
        idade = idade if idade is not None else conhecido["idade"]
    if genero not in {"feminino", "masculino"}:
        return _erro(f"--genero inválido: {genero!r} (use feminino/masculino).")
    if int(idade) <= 0:
        return _erro(f"--idade inválida: {idade!r}.")
    motor = (args.motor or "piper").strip().lower()
    if motor not in {"piper", "nuvem"}:
        return _erro(f"--motor inválido: {motor!r} (use piper/nuvem).")
    res = gerar_voz_personagem(
        {"nome": personagem, "genero": genero, "idade": int(idade)},
        texto,
        saida_dir=args.saida_dir,
        voz_id=args.voz_id,
        motor=motor,
    )
    if res.get("status") != "ok":
        return _erro(f"voz de '{personagem}' não gerada: {res.get('erro')}")
    if res.get("ja_aprovado"):
        return _ok(f"VOZ DE '{personagem}' JÁ APROVADA (não regenerada):", [
            f"voz: {res.get('voz')} ({res.get('voz_id')})",
            f"arquivo: {res.get('arquivo')}",
        ])
    return _ok(f"VOZ DE '{personagem}' GERADA (pendente de aprovação):", [
        f"voz: {res.get('voz')} ({res.get('voz_id')})",
        f"motor: {res.get('motor')}",
        f"arquivo: {res.get('arquivo')} ({_tamanho(res['arquivo'])}; "
        f"{res.get('duracao_seg')} s)",
        "a voz NÃO está aprovada: ouça e aprove/reprove antes de usar.",
    ])


# ---------------------------------------------------------------------------
# trilha
# ---------------------------------------------------------------------------

def cmd_trilha(args: argparse.Namespace) -> int:
    estilo = (args.estilo or args.emocao or "").strip()
    if not estilo:
        return _erro("--estilo é obrigatório. Emoções válidas: "
                     + ", ".join(listar_emocoes())
                     + ". Ex.: --estilo drama")
    if args.duracao is None or float(args.duracao) <= 0:
        return _erro(f"--duracao inválida: {args.duracao!r} (use segundos, ex.: --duracao 15).")
    saida_dir = Path(args.saida_dir) if args.saida_dir else DIR_AUDIO
    cena: dict = {
        "cena_id": f"criar-trilha-{estilo}",
        "emocao": estilo,
        "duracao_seg": float(args.duracao),
    }
    if args.trilha_id:
        cena["trilha_id"] = args.trilha_id
    res = selecionar_musica(cena, gerar=True, saida_dir=saida_dir)
    if res.get("status") != "ok":
        return _erro(f"trilha não gerada: {res.get('erro')}")
    trilha = res.get("trilha") or {}
    arquivo = trilha.get("arquivo") or ""
    return _ok("TRILHA GERADA:", [
        f"trilha: {trilha.get('id')} — {trilha.get('titulo')} "
        f"({trilha.get('mood')}, {trilha.get('bpm')} bpm)",
        f"arquivo: {arquivo} ({_tamanho(arquivo)}; {trilha.get('duracao_seg')} s)",
        f"justificativa: {res.get('justificativa')}",
    ])


# ---------------------------------------------------------------------------
# sfx
# ---------------------------------------------------------------------------

def cmd_sfx(args: argparse.Namespace) -> int:
    tipo = (args.tipo or "").strip()
    if not tipo:
        return _erro("--tipo é obrigatório (ID exato do catálogo, ex.: "
                     "--tipo porta_batendo_violenta, ou evento, ex.: "
                     "--tipo \"porta bate\").")
    if sfx_existe(tipo):
        sfx_id = tipo
    else:
        cfg, motivo = sfx_para_evento(tipo)
        if cfg is None:
            return _erro(f"SFX não resolvido: {motivo}")
        sfx_id = str(cfg["id"])
    saida_dir = Path(args.saida_dir) if args.saida_dir else DIR_AUDIO
    saida_dir.mkdir(parents=True, exist_ok=True)
    caminho = saida_dir / f"{sfx_id}.wav"
    try:
        _, arquivo = gerar_onda_sfx_procedural(sfx_id, str(caminho))
    except ValueError as exc:
        return _erro(str(exc))
    from robots.mega_catalogo_audiovisual import CATALOGO_SFX_55
    cfg = CATALOGO_SFX_55[sfx_id]
    return _ok("SFX GERADO:", [
        f"sfx: {sfx_id} (evento pedido: {tipo!r})",
        f"arquivo: {arquivo} ({_tamanho(arquivo)}; {cfg['duracao_s']} s)",
        f"tipo: {cfg['tipo']}",
    ])


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="criar.py",
        description="Comando único de criação sob demanda do CreatorYoutube "
                    "(determinístico, sem API/LLM): personagem | voz | trilha | sfx.",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("personagem", help="criar personagem ou cenário (pacote + fallback procedural)")
    p.add_argument("--nome", required=True, help="nome do personagem/cenário (ex.: Sofia, estacionamento)")
    p.add_argument("--tipo", choices=["personagem", "cenario"], default="personagem",
                   help="personagem (padrão) ou cenario")
    p.add_argument("--descricao", help="descrição em inglês (descricao_en) — obrigatória p/ personagem novo")
    p.add_argument("--genero", choices=["feminino", "masculino"], help="obrigatório p/ personagem novo")
    p.add_argument("--idade", type=int, help="obrigatória p/ personagem novo")
    p.add_argument("--papel", help="papel na história (ex.: vizinha (drama))")
    p.add_argument("--cabelo-cor", help="cor do cabelo em hex (ex.: #4A2F1A)")
    p.add_argument("--cabelo-estilo", help="estilo do cabelo (ex.: longo, curto, coque, preso)")
    p.add_argument("--roupa-tipo", help="tipo de roupa (ex.: vestido, terno, uniforme)")
    p.add_argument("--roupa-cor", help="cor da roupa em hex")
    p.add_argument("--acessorio", help="acessório marcante (ex.: óculos)")
    p.add_argument("--traco", help="traço distintivo (ex.: senhora de vestido floral rosa)")
    p.set_defaults(func=cmd_personagem)

    v = sub.add_parser("voz", help="gerar voz de teste de um personagem (Piper offline)")
    v.add_argument("--personagem", required=True, help="nome do personagem (ex.: Sofia)")
    v.add_argument("--texto", required=True, help="fala de teste (ex.: \"Olá, eu sou a Sofia.\")")
    v.add_argument("--genero", choices=["feminino", "masculino"],
                   help="obrigatório se o personagem não for conhecido")
    v.add_argument("--idade", type=int, help="obrigatória se o personagem não for conhecido")
    v.add_argument("--voz-id", help="voz exata do catálogo (ex.: piper:pt_BR-sage-medium)")
    v.add_argument("--motor", choices=["piper", "nuvem"], default="piper",
                   help="piper (offline, padrão) ou nuvem (demonstração, só com pedido explícito)")
    v.add_argument("--saida-dir", help=f"diretório de saída (padrão: {DIR_SEGMENTOS})")
    v.set_defaults(func=cmd_voz)

    t = sub.add_parser("trilha", help="gerar trilha procedural por emoção/estilo")
    t.add_argument("--estilo", required=True,
                   help="emoção/estilo: " + ", ".join(listar_emocoes()))
    t.add_argument("--emocao", help="alias de --estilo")
    t.add_argument("--duracao", type=float, default=15.0, help="duração em segundos (padrão: 15)")
    t.add_argument("--trilha-id", help="ID exato do catálogo (ex.: trilha_02_confronto_bilionario)")
    t.add_argument("--saida-dir", help=f"diretório de saída (padrão: {DIR_AUDIO})")
    t.set_defaults(func=cmd_trilha)

    s = sub.add_parser("sfx", help="gerar SFX procedural por ID exato ou evento")
    s.add_argument("--tipo", required=True,
                   help="ID exato (ex.: porta_batendo_violenta) ou evento (ex.: \"porta bate\")")
    s.add_argument("--saida-dir", help=f"diretório de saída (padrão: {DIR_AUDIO})")
    s.set_defaults(func=cmd_sfx)

    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:  # nunca despejar traceback no usuário
        return _erro(f"falha inesperada: {exc}")


if __name__ == "__main__":
    raise SystemExit(main())
