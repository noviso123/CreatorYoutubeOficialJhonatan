"""Teste de fumaça da Fase 1 — fundação do núcleo.

Um pedido simples ("crie o episódio 3 da saga") vira plano → tarefas →
execução de agentes REAIS existentes (roteiro, visual, thumbnail) com
evidência verificada pelo supervisor independente.

NÃO gera vídeo, NÃO publica nada. Usa um diretório temporário como banco
de dados, para não poluir o repositório — o teste prova o ciclo, não
deixa projeto de teste no banco real.

Uso:
  python3 -m robots.nucleo.teste_fase1
  (ou: python3 robots/nucleo/teste_fase1.py)
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from robots.nucleo.orquestrador import OrquestradorMestre


def main() -> int:
    print("[fase1] pedido: 'crie o episódio 3 da saga'")
    with tempfile.TemporaryDirectory(prefix="nucleo-fase1-") as tmp:
        mestre = OrquestradorMestre(data_dir=tmp)
        try:
            print(f"[fase1] banco temporário: {tmp}")

            # 1) Memória: um fato prévio que o plano deve recuperar como contexto.
            mestre.memoria.registrar("fato", "A saga tem Luna, Rafael e Dona Célia como personagens centrais.",
                                     origem="teste_fase1")

            # 2) Pedido -> plano -> tarefas (com auditoria do supervisor antes de executar).
            plano = mestre.criar_plano("crie o episódio 3 da saga")
            assert plano["id"], "plano sem id"
            assert plano["pedido"]["episodio"] == 3, f"episódio interpretado errado: {plano['pedido']}"
            tarefas = plano["tarefas"]
            assert [t["agente_id"] for t in tarefas] == ["roteiro", "visual", "thumbnail"], \
                f"etapas inesperadas: {[t['agente_id'] for t in tarefas]}"
            assert plano["contexto_memoria"], "memória não recuperou o fato prévio"
            print(f"[fase1] plano {plano['id']}: {plano['titulo']} — {len(tarefas)} tarefa(s), "
                  f"contexto recuperado: {len(plano['contexto_memoria'])} lembrança(s)")

            # 3) Execução do plano com agentes reais.
            resultado = mestre.executar_plano(plano["id"])
            assert resultado["status"] == "concluido", f"plano não concluído: {resultado['status']}"
            print(f"[fase1] plano concluído: {resultado['status']}")

            # 4) Evidência: cada tarefa tem artefato em disco, hash conferido,
            #    e o supervisor aprovou o resultado (senão a tarefa teria falhado).
            for tarefa in resultado["tarefas"]:
                assert tarefa["status"] == "concluida", f"tarefa {tarefa['id']} não concluída: {tarefa['status']}"
                res = tarefa["resultado"] or {}
                assert res.get("status") == "ok", f"agente {tarefa['agente_id']} sem status ok"
                evidencias = res.get("evidencias") or []
                assert evidencias, f"tarefa {tarefa['id']} sem evidências"
                ev = evidencias[0]
                caminho = Path(ev["caminho"])
                assert caminho.is_file(), f"artefato inexistente: {caminho}"
                real = hashlib.sha256(caminho.read_bytes()).hexdigest()
                assert real == ev["sha256"], f"hash divergente em {caminho.name}"
                print(f"[fase1] evidência OK — {tarefa['agente_id']}: {caminho.name} "
                      f"(sha256 {ev['sha256'][:12]}…, {caminho.stat().st_size} bytes)")

            # 5) Roteiro real: o agente de roteiro produziu blocos com gancho.
            roteiro = resultado["resultados"][tarefas[0]["id"]]
            blocos = ((roteiro.get("roteiro") or {}).get("blocos") or [])
            assert blocos, "roteiro sem blocos"
            fases = [b.get("fase") for b in blocos]
            assert "gancho" in fases, f"roteiro sem gancho: {fases}"
            print(f"[fase1] roteiro real: {len(blocos)} bloco(s), fases={fases}, "
                  f"tema={roteiro.get('tema')!r}, parte={roteiro.get('parte')}")

            # 6) Persistência: projeto, episódio, plano e tarefas estão no banco.
            resumo = mestre.banco.resumo()
            assert resumo["projetos"] >= 1 and resumo["episodios"] >= 1, f"banco incompleto: {resumo}"
            assert resumo["tarefas"] >= 3 and resumo["planos"] >= 1, f"banco incompleto: {resumo}"
            print(f"[fase1] banco persistido: {json.dumps(resumo, ensure_ascii=False)}")

            # 7) Reexecução seletiva: reexecutar só o roteiro invalida os
            #    dependentes e preserva o restante — aqui tudo depende dele.
            afetados = mestre.tarefas.reexecutar(tarefas[0]["id"])
            assert afetados == [t["id"] for t in tarefas], f"afetados inesperados: {afetados}"
            estados = {t["id"]: t["status"] for t in mestre.tarefas.listar(plano_id=plano["id"])}
            assert all(s == "pendente" for s in estados.values()), f"estados após reexecutar: {estados}"
            print(f"[fase1] reexecução seletiva OK — invalidados: {afetados}")

            # 8) Hardware: detecção real, sem especificação inventada.
            hw = mestre.status_sistema()["hardware"]
            assert hw["cpu"]["modelo"], "CPU não detectada"
            assert hw["ram_gb"], "RAM não detectada"
            print(f"[fase1] hardware: {hw['cpu']['modelo']} | RAM {hw['ram_gb']} GB | "
                  f"GPUs: {len(hw['gpus'])} | falta saber: {len(hw['falta_saber'])} item(ns)")
        finally:
            mestre.banco.fechar()

    print("[fase1] OK — fundação funciona: pedido → plano → tarefas → agentes reais → evidência verificada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
