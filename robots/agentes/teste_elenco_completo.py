"""Teste de fumaça do elenco completo — 100% determinístico, sem API nem IA.

Exercita os 5 agentes novos (props, storytelling, edição, mixer,
personalidade) + o banco central + a IA Mestre com o pedido simples
"crie o episódio 3", em MODO SECO (sem gerar vídeo, sem gerar áudio,
sem publicar, sem gravar no banco central real):

  python3 -m robots.agentes.teste_elenco_completo
  (ou: python3 robots/agentes/teste_elenco_completo.py)

O banco central do teste usa um arquivo TEMPORÁRIO — o arquivo real
(``content/banco-central.json``) não é tocado.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

# Sem rede, sem chave: garante que nenhuma variável de API/IA influencia o teste.
for var in list(os.environ):
    if "GROQ" in var or "OPENROUTER" in var or "NIM" in var or "AGENTES_API" in var:
        del os.environ[var]

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from robots.agentes.bancos.central import (
    carregar_banco,
    estrutura_vazia,
    experiencias_de,
    lugares_de,
    proximo_episodio,
    registrar_episodio,
    registrar_experiencia,
    registrar_lugar,
    registrar_relacao,
    relacoes_de,
    resumo_personagem,
    salvar_banco,
)
from robots.agentes.compat import chamar_agente_json
from robots.agentes.edicao import AgenteEdicao
from robots.agentes.mestre import AgenteMestre, ORDEM_AGENTES, criar_plano_episodio
from robots.agentes.mixer import AgenteMixer
from robots.agentes.personalidade import AgentePersonalidade
from robots.agentes.props import AgenteProps
from robots.agentes.storytelling import AgenteStorytelling

CANAL = "drama-shorts-play"
TEMA = "O gerente humilha a faxineira sem saber que ela é a dona do prédio"


def _check(condicao: bool, mensagem: str, falhas: list[str]) -> None:
    status = "OK  " if condicao else "FALHA"
    print(f"[{status}] {mensagem}")
    if not condicao:
        falhas.append(mensagem)


def main() -> int:
    falhas: list[str] = []
    print("[elenco] roteiro base (compat, canal drama, parte 3)...")
    roteiro = chamar_agente_json(
        f'Escreva um roteiro sobre "{TEMA}". Saga, parte 3.',
        perfil="roteiro_short", canal=CANAL,
    )
    blocos = roteiro.get("blocos") or []
    _check(len(blocos) == 8, f"roteiro com 8 blocos (veio {len(blocos)})", falhas)
    _check(any(b.get("falas") for b in blocos),
           "roteiro de novela com falas por personagem", falhas)

    # 1) Storytelling ---------------------------------------------------
    print("[elenco] 1/7 storytelling...")
    estado = AgenteStorytelling().executar({"parte": 3})
    _check(estado.get("status") == "ok",
           f"storytelling parte 3 ok ({(estado.get('arco') or {}).get('nome')})", falhas)
    _check(estado.get("gancho_proximo", "").startswith("Comenta PARTE 4"),
           "gancho da parte 3 aponta para a PARTE 4", falhas)
    _check("presidente" in " ".join(estado.get("sabe", {}).get("rafael") or []),
           "na parte 3 o Rafael já sabe que a Luna é presidente", falhas)

    # 2) Personalidade --------------------------------------------------
    print("[elenco] 2/7 personalidade...")
    pers = AgentePersonalidade().executar({"blocos": blocos, "parte": 3})
    _check(pers.get("status") == "ok",
           f"personalidade aprovou as falas do roteiro "
           f"({pers.get('n_falas')} falas, {pers.get('n_reprovadas')} reprovadas)",
           falhas)
    reprova = AgentePersonalidade().executar({
        "personagem": "Rafael",
        "fala": "Me desculpa, Luna, eu errei.",
        "parte": 2,
    })
    _check(reprova.get("status") == "erro",
           "personalidade REPROVA o Rafael pedindo desculpa na parte 2", falhas)

    # 3) Props ----------------------------------------------------------
    print("[elenco] 3/7 props...")
    props = AgenteProps().executar({"blocos": blocos})
    _check(props.get("status") == "ok",
           f"props ok ({props.get('n_props_distintos')} distinto(s))", falhas)
    fases_com_balde = [
        c.get("fase") for c in props.get("cenas") or []
        if any(p.get("prop_id") == "balde" for p in c.get("props") or [])
    ]
    _check("contexto" in fases_com_balde and "evidencia_2" in fases_com_balde,
           "o balde da Luna aparece no contexto e na evidencia_2", falhas)
    _check(all(
        p.get("descricao_visual")
        == next(
            (q.get("descricao_visual") for c in props.get("cenas") or []
             for q in c.get("props") or []
             if q.get("prop_id") == p.get("prop_id")),
            None,
        )
        for c in props.get("cenas") or []
        for p in c.get("props") or []
    ), "mesmo prop, mesma descrição visual em todas as cenas (continuidade)", falhas)

    # 4) Edição ---------------------------------------------------------
    print("[elenco] 4/7 edição...")
    edicao = AgenteEdicao().executar({"blocos": blocos, "tipo": "novela"})
    duracao = (edicao.get("plano") or {}).get("duracao_total_seg") or 0
    _check(edicao.get("status") == "ok",
           f"edição ok ({duracao}s, {(edicao.get('plano') or {}).get('n_cortes')} cortes)",
           falhas)
    _check(50 <= duracao <= 75,
           f"duração da novela dentro do playbook (50-75s): {duracao}s", falhas)

    # 5) Mixer ----------------------------------------------------------
    print("[elenco] 5/7 mixer...")
    from robots.agentes.musica import AgenteMusica  # noqa: PLC0415 - só no teste
    musica = AgenteMusica().executar({
        "cenas": [{
            "cena_id": "cena_00_gancho", "emocao": "tensao",
            "duracao_seg": duracao, "eventos": [],
        }],
        "gerar": False,
    })
    _check(musica.get("status") == "ok", "música selecionou a trilha (sem gerar WAV)", falhas)
    plano_musica = (musica.get("cenas") or [{}])[0]
    mixer = AgenteMixer().executar({
        "plano_musica": plano_musica,
        "plano_edicao": edicao.get("plano") or {},
        "duracao_total_seg": duracao,
    })
    _check(mixer.get("status") == "ok",
           f"mixer ok ({(mixer.get('mixagem') or {}).get('n_trechos')} trechos, "
           f"alvo {(mixer.get('mixagem') or {}).get('alvo_loudness_lufs')} LUFS)",
           falhas)
    trechos = (mixer.get("mixagem") or {}).get("trechos") or []
    _check(all(
        float((t.get("trilha") or {}).get("volume") or 0) == 0.25
        for t in trechos if t.get("com_fala")
    ), "ducking: trilha a 0.25 em todos os trechos com fala", falhas)

    # 6) Banco central (arquivo TEMPORÁRIO) -----------------------------
    print("[elenco] 6/7 banco central (temporário)...")
    with tempfile.TemporaryDirectory(prefix="banco-central-teste-") as tmp:
        caminho = Path(tmp) / "banco-central.json"
        vazio = carregar_banco(caminho)
        _check(isinstance(vazio, dict) and "luna" in (vazio.get("personagens") or {}),
               "banco ausente recria a estrutura vazia (sem falhar)", falhas)
        _check(proximo_episodio(vazio, "saga-gerente-faxineira") == 1,
               "saga nova começa na parte 1", falhas)
        banco = estrutura_vazia()
        registrar_experiencia(banco, "luna", "foi humilhada pelo Rafael",
                              episodio=2, parte=2)
        registrar_experiencia(banco, "luna", "foi humilhada pelo Rafael",
                              episodio=2, parte=2)
        _check(len(experiencias_de(banco, "luna")) == 1,
               "experiência duplicada não entra duas vezes", falhas)
        registrar_relacao(banco, "luna", "rafael", "antagonista",
                          nivel="hostil", nota="demitiu a Luna na parte 2")
        _check(relacoes_de(banco, "luna").get("rafael", {}).get("tipo") == "antagonista",
               "relação Luna x Rafael registrada", falhas)
        _check(relacoes_de(banco, "rafael").get("luna", {}).get("tipo") == "antagonista",
               "relação é mão dupla (Rafael x Luna também)", falhas)
        registrar_lugar(banco, "luna", "escritório do prédio", parte=1)
        _check(any(l.get("lugar") == "escritório do prédio"
                   for l in lugares_de(banco, "luna")),
               "lugar registrado para a Luna", falhas)
        registrar_episodio(banco, "saga-gerente-faxineira", 2, TEMA,
                           "Rafael humilha e demite a Luna",
                           "Comenta PARTE 3 que eu mostro o que o Rafael fez depois da demissão!",
                           canal=CANAL)
        _check(proximo_episodio(banco, "saga-gerente-faxineira") == 3,
               "após registrar a parte 2, a próxima é a 3", falhas)
        resumo = resumo_personagem(banco, "luna")
        _check("humilhada" in resumo.get("resumo", ""),
               "resumo da Luna traz a experiência registrada", falhas)
        salvar_banco(banco, caminho)
        recarregado = carregar_banco(caminho)
        _check(len(experiencias_de(recarregado, "luna")) == 1
               and proximo_episodio(recarregado, "saga-gerente-faxineira") == 3,
               "banco salvo em disco e recarregado com os mesmos dados", falhas)

    # 7) IA Mestre (modo seco) ------------------------------------------
    print("[elenco] 7/7 IA Mestre — 'crie o episódio 3' (modo seco)...")
    with tempfile.TemporaryDirectory(prefix="banco-central-mestre-") as tmp:
        caminho = Path(tmp) / "banco-central.json"
        registrar_episodio(
            (b := estrutura_vazia()), "saga-gerente-faxineira", 2, TEMA,
            "Rafael humilha e demite a Luna",
            "Comenta PARTE 3 que eu mostro o que o Rafael fez depois da demissão!",
            canal=CANAL,
        )
        salvar_banco(b, caminho)
        plano = AgenteMestre().executar({
            "pedido": "crie o episódio 3 da saga",
            "caminho_banco": str(caminho),
        })
        etapas = plano.get("etapas") or {}
        _check(plano.get("status") == "ok",
               f"mestre entregou o plano (status={plano.get('status')})", falhas)
        _check(plano.get("parte") == 3, "mestre criou o episódio 3", falhas)
        _check(sorted(etapas.keys()) == sorted(ORDEM_AGENTES),
               f"mestre chamou as {len(ORDEM_AGENTES)} etapas na ordem "
               f"({', '.join(plano.get('ordem_agentes') or [])})", falhas)
        _check(all(str(e.get("status") or "") == "ok" for e in etapas.values()),
               "todas as etapas do plano com status ok", falhas)
        _check(plano.get("modo") == "seco",
               "modo seco: plano sem gerar vídeo e sem publicar", falhas)
        _check('"parte": 3' not in Path(str(caminho)).read_text(encoding="utf-8"),
               "modo seco: o episódio 3 NÃO foi registrado no banco central "
               "(o registro vem após a aprovação)", falhas)
        print("[elenco] plano da mestre:")
        for nome in ORDEM_AGENTES:
            etapa = etapas.get(nome) or {}
            print(f"  - {nome:15s} {etapa.get('status')}")
        print(f"[elenco] título: {(etapas.get('publicacao') or {}).get('plano', {}).get('titulo')}")
        print(f"[elenco] duração: {((etapas.get('edicao') or {}).get('plano') or {}).get('duracao_total_seg')}s")

    # Resumo ------------------------------------------------------------
    print()
    if falhas:
        print(f"[elenco] FALHOU — {len(falhas)} checagem(ns):")
        for falha in falhas:
            print(f"  - {falha}")
        return 1
    print("[elenco] OK — elenco completo (5 agentes + banco central + mestre) em modo seco.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
