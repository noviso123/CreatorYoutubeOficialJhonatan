"""Teste de aceitação do agente especialista em imagem — 100% determinístico.

Roda sem rede, sem chave e sem variável de API/IA:
  python3 -m robots.agentes.teste_imagem
  (ou: python3 robots/agentes/teste_imagem.py)

Prova:
1. Bíblia: o agente lê docs/estilo-aprovado.md e extrai o prompt
   bloqueado; sem a bíblia, nada é gerado (falha fechada).
2. Distinção: a Dona Eulália (72F, cabelo branco curto, óculos,
   vestido floral) difere em >= 4 de 6 dimensões de CADA um dos 7
   existentes — a tabela é impressa e conferida.
3. Aceitação (personagem novo): "crie a Dona Eulália" -> pacote com
   o prompt bloqueado + fallback procedural + comparação lado a lado
   com a vizinha mais próxima (Dona Célia) + prancha com as 7 fichas.
   Status final: aguardando_aprovacao — nunca auto-aprovado.
4. Aceitação (cenário novo): "crie o estacionamento do prédio" ->
   pacote + fallback procedural do cenário.
5. Regras que não podem falhar: validador reprova prompt com termo
   proibido na parte positiva; curador sem decisão explícita não
   aprova nada; personagem desconhecido sem especificação é erro
   (o agente nunca inventa traço, cor ou roupa).
6. Registro: os insumos exatos ficam em content/registro-imagem.json.

HONESTIDADE: o fallback procedural NÃO é o nível aprovado (é v1
chibi para a Eulália). O teste prova o FLUXO do agente e a
DISTINÇÃO da identidade — não que o render procedural seja igual
à ficha. A ficha em nuvem da Eulália continua pendente.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Sem rede, sem chave: garante que nenhuma variável de API/IA influencia o teste.
for var in list(os.environ):
    if "GROQ" in var or "OPENROUTER" in var or "NIM" in var or "AGENTES_API" in var:
        del os.environ[var]

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from robots.agentes.imagem import (
    DIR_SAIDAS,
    DIR_VALIDACAO,
    FICHAS_APROVADAS,
    NOVOS_PERSONAGENS,
    AgenteCenarios,
    AgenteCuradorImagem,
    AgenteImagem,
    AgenteValidadorImagem,
    auditar_prompt,
    carregar_registro,
    ler_biblia,
    montar_comparacao,
    montar_prancha,
    validar_distincao,
)

SAIDA_DIR = DIR_SAIDAS


def main() -> int:
    print("[imagem] bíblia de estilo:")
    biblia = ler_biblia()
    print(f"[imagem] versão {biblia['versao']}, prompt bloqueado com "
          f"{len(biblia['prompt_bloqueado'])} caracteres")
    assert biblia["versao"].startswith("1."), "versão da bíblia inesperada"
    assert "2D semi-realistic" in biblia["prompt_bloqueado"]

    # 2) Distinção da Dona Eulália --------------------------------------
    print("[imagem] prova de distinção — Dona Eulália vs os 7:")
    eulalia = NOVOS_PERSONAGENS["dona_eulalia"]
    dist = validar_distincao(eulalia)
    for comp in dist["comparacoes"]:
        print(f"[imagem]   vs {comp['nome']:<12} {comp['n_diferentes']}/6 "
              f"({', '.join(comp['dimensoes_diferentes'])})")
    print(f"[imagem] vizinha mais próxima: {dist['vizinho_mais_proximo']} "
          f"({dist['menor_n']}/6 dimensões diferentes)")
    assert dist["ok"], "Eulália deveria diferir em >=4 dimensões de cada um dos 7"
    assert dist["vizinho_mais_proximo"] == "dona_celia", "a vizinha mais próxima deveria ser a Dona Célia"
    assert dist["menor_n"] >= 4, "mínimo de 4 dimensões contra a vizinha mais próxima"

    # 3) Aceitação — personagem novo -------------------------------------
    print("[imagem] agente: 'crie a Dona Eulália'")
    res = AgenteImagem().executar({"pedido": "crie a Dona Eulália"})
    print(f"[imagem] status={res['status']}, id={res['id']}, "
          f"registro={res['id_registro']}")
    assert res["status"] == "aguardando_aprovacao", f"status inesperado: {res['status']}"
    assert res["id"] == "dona_eulalia"
    assert res["validacao"]["ok"], "pacote deveria passar na auditoria de prompt"
    fb = res["fallback_procedural"]
    print(f"[imagem] fallback procedural: {fb['arquivo']} "
          f"(rig {fb['rig']}, atinge_nivel_aprovado={fb['atinge_nivel_aprovado']})")
    assert fb["atinge_nivel_aprovado"] is False, "o fallback NUNCA é o nível aprovado"
    assert Path(fb["arquivo"]).exists(), "fallback não foi salvo"

    # Comparação lado a lado com a vizinha mais próxima (Dona Célia).
    ref_celia = DIR_VALIDACAO / FICHAS_APROVADAS["dona_celia"]["ficha"]
    lado_a_lado = montar_comparacao(
        ref_celia, fb["arquivo"],
        SAIDA_DIR / "comparacoes" / "dona_eulalia_vs_dona_celia.png",
        rotulo_ref="FICHA APROVADA — Dona Célia",
        rotulo_cand="NOVA — Dona Eulália (fallback)")
    print(f"[imagem] lado a lado: {lado_a_lado}")
    assert Path(lado_a_lado).exists()

    # Prancha de distinção: 7 fichas + Eulália.
    fichas = [str(DIR_VALIDACAO / FICHAS_APROVADAS[k]["ficha"])
              for k in FICHAS_APROVADAS]
    prancha = montar_prancha(
        fichas, fb["arquivo"],
        SAIDA_DIR / "comparacoes" / "dona_eulalia_prancha_distincao.png",
        rotulo_cand="NOVA — Dona Eulália")
    print(f"[imagem] prancha de distinção: {prancha}")
    assert Path(prancha).exists()

    # 4) Aceitação — cenário novo -----------------------------------------
    print("[imagem] agente de cenários: 'crie o estacionamento do prédio'")
    res_cen = AgenteCenarios().executar({"pedido": "crie o estacionamento do prédio"})
    print(f"[imagem] status={res_cen['status']}, id={res_cen['id']}, "
          f"registro={res_cen['id_registro']}")
    assert res_cen["status"] == "aguardando_aprovacao"
    assert res_cen["id"] == "estacionamento"
    assert "Torre Alpha" in res_cen["pacote"]["prompt"], "continuidade: Torre Alpha"
    assert Path(res_cen["fallback_procedural"]["arquivo"]).exists()

    # Cenário que já existe devolve a referência (não regenera).
    res_hall = AgenteCenarios().executar({"pedido": "crie o hall de entrada"})
    print(f"[imagem] hall existente: status={res_hall['status']}, "
          f"arquivo={res_hall.get('arquivo_referencia')}")
    assert res_hall["status"] == "ok"
    assert res_hall["id"] == "hall_entrada"

    # 5) Regras que não podem falhar --------------------------------------
    # Validador reprova prompt com termo proibido na parte positiva.
    itens = auditar_prompt("2D semi-realistic, chibi character, adult anime, "
                           "cel shading, convincing human anatomy, 7 heads tall")
    reprovados = [i for i in itens if not i["ok"]]
    print(f"[imagem] prompt com 'chibi' na parte positiva: "
          f"{len(reprovados)} item(ns) reprovado(s)")
    assert reprovados, "termo proibido na parte positiva deveria reprovar"

    # Curador sem decisão explícita não aprova nada.
    cur = AgenteCuradorImagem().executar({"personagem_id": "dona_eulalia"})
    print(f"[imagem] curador sem decisão: status={cur['status']}")
    assert cur["status"] == "erro", "curador sem decisão deveria falhar"

    # Auditoria do prompt bloqueado: passa na 1ª tentativa (a
    # normalização de whitespace não pode quebrar por quebra de linha).
    assert res["pacote"]["validacao"]["ok"], "pacote da Eulália deveria passar"
    assert res.get("tentativas", 99) == 1, (
        f"pacote deveria passar na 1ª tentativa, levou {res.get('tentativas')}")

    # Modelo local: sem ComfyUI no ar, o agente registra indisponível
    # e NÃO trava o fluxo.
    from robots.agentes.imagem import chamar_modelo_local
    ml = chamar_modelo_local({}, SAIDA_DIR / "modelo-local" / "teste.png")
    print(f"[imagem] modelo local sem servidor: ok={ml['ok']} ({ml['motivo']})")
    assert ml["ok"] is False
    res_ml = AgenteImagem().executar(
        {"pedido": "crie a advogada Sofia", "usar_modelo_local": True})
    print(f"[imagem] Sofia com modelo local indisponível: "
          f"status={res_ml['status']}, modelo_local ok={res_ml['modelo_local']['ok']}")
    assert res_ml["status"] == "aguardando_aprovacao", "fluxo não pode travar sem o ComfyUI"
    assert res_ml["modelo_local"]["ok"] is False

    # Personagem desconhecido sem especificação é erro (nunca inventa).
    desc = AgenteImagem().executar({"pedido": "crie o Zé Ninguém"})
    print(f"[imagem] personagem desconhecido: status={desc['status']}")
    assert desc["status"] == "erro", "personagem desconhecido deveria ser erro"

    # 6) Registro -----------------------------------------------------------
    regs = carregar_registro()
    print(f"[imagem] registro: {len(regs)} entrada(s) em content/registro-imagem.json")
    assert any(r.get("id") == "dona_eulalia" for r in regs), "Eulália deveria estar no registro"
    assert any(r.get("id") == "estacionamento" for r in regs), "estacionamento deveria estar no registro"

    print("[imagem] OK — agente de imagem: bíblia lida, Eulália distinta "
          "(>=4/6 de cada um dos 7), pacotes prontos, nada auto-aprovado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
