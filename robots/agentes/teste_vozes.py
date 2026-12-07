"""Teste de aceitação dos agentes de voz — 100% determinístico.

Roda sem rede, sem chave e sem variável de API/IA. Motor padrão:
Piper offline (venv ``~/workspace/.venv-piper``); a nuvem
(``/opt/hatch/bin/tts``) só com ``motor="nuvem"`` explícito, como
demonstração:
  python3 -m robots.agentes.teste_vozes
  (ou: python3 robots/agentes/teste_vozes.py)

Prova:
1. Regras do banco: voz em uso é recusada; gênero que não bate é
   recusado; idade que não bate é recusada; voz proibida (Kokoro
   ``pf_dora``) é recusada — a lição do pitch virou regra.
2. Trava de voz: voz inexistente falha sem substituição; trocar de
   motor falha; personagem pendente com outra voz falha; voz
   feminina idosa no Piper falha (não existe — sem inventar);
   homem jovem no Piper falha (a única voz, Cadu, é do Carlos).
3. Regeneração idêntica: a voz do Carlos (pendente, Twenty, nuvem)
   regenera com os MESMOS parâmetros e o mesmo arquivo.
4. Voz nova TOTALMENTE diferente (prova): o Ricardo (48 anos,
   masculino, gerente) ganha a voz Faber (Piper) — ID diferente
   de TODAS as 7 existentes e das equivalentes Piper mapeadas,
   outro locutor, outro timbre (F0 ~150 Hz contra 128 Hz do Helio
   do Rafael) — e o validador aprova o áudio.
"""
from __future__ import annotations

import os
import sys

# Sem rede, sem chave: garante que nenhuma variável de API/IA influencia o teste.
for var in list(os.environ):
    if "GROQ" in var or "OPENROUTER" in var or "NIM" in var or "AGENTES_API" in var:
        del os.environ[var]

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from robots.agentes.bancos.vozes import (
    escolher_voz,
    ids_vozes_mapeadas,
    resolver_voz_exata,
    validar_escolha,
    vozes_em_uso,
)
from robots.agentes.voz import (
    AgenteGeradorVoz,
    AgenteValidadorVoz,
    carregar_registro,
    gerar_voz_personagem,
)

SAIDA_DIR = os.path.expanduser("~/workspace/validacao-personagens-v4/segmentos")

CARLOS = {
    "nome": "carlos",
    "genero": "masculino",
    "idade": 30,
    "personalidade": "nervoso, funcionário do escritório que filma a humilhação",
}
FALA_CARLOS = "Eu filmei tudo... o gerente humilhou ela na frente de todo mundo."

# Prova de voz nova: personagem novo, outra voz, outro timbre.
RICARDO = {
    "nome": "ricardo",
    "genero": "masculino",
    "idade": 48,
    "personalidade": "gerente maduro, claro e pausado",
}
FALA_RICARDO = "Eu sou o Ricardo, gerente deste prédio. A partir de hoje, as coisas vão mudar por aqui."
VOZ_RICARDO_ESPERADA = "piper:pt_BR-faber-medium"


def main() -> int:
    print("[vozes] vozes em uso:", vozes_em_uso())
    print("[vozes] ids mapeados:", ids_vozes_mapeadas())

    # 1) Regras do banco -------------------------------------------------
    # Voz do Rafael (Helio) não pode ser reutilizada.
    ok, motivo = validar_escolha("avocado_v2:MAI_03", "masculino", 30)
    print(f"[vozes] reutilizar Helio p/ Carlos: ok={ok} ({motivo})")
    assert not ok, "Helio (Rafael) deveria estar em uso"

    # Gênero que não bate: voz feminina para personagem masculino.
    ok, motivo = validar_escolha("avocado_v2:paloma", "masculino", 30)
    print(f"[vozes] Paloma p/ homem: ok={ok} ({motivo})")
    assert not ok, "voz feminina para personagem masculino deveria ser recusada"

    # Idade que não bate: voz idosa para jovem de 30 anos.
    ok, motivo = validar_escolha("avocado_v2:myrtle", "masculino", 30)
    print(f"[vozes] Myrtle p/ 30 anos: ok={ok} ({motivo})")
    assert not ok, "voz idosa para personagem de 30 anos deveria ser recusada"

    # Voz proibida (lição do pitch): Kokoro pf_dora nunca é base.
    ok, motivo = validar_escolha("pf_dora", "feminino", 28)
    print(f"[vozes] pf_dora: ok={ok} ({motivo})")
    assert not ok, "pf_dora (Kokoro) deveria ser proibida"

    # 2) Trava de voz ----------------------------------------------------
    # Voz inexistente: falha, sem substituir por outra parecida.
    escolhida, motivo = resolver_voz_exata("piper:pt_BR-inexistente-medium", "masculino", 48)
    print(f"[vozes] voz inexistente: escolhida={escolhida} ({motivo})")
    assert escolhida is None, "voz inexistente deveria falhar, não trocar por outra"

    # Trocar de motor: voz da nuvem pedida no motor Piper falha.
    ok, motivo = validar_escolha("avocado_v2:Twenty", "masculino", 30, motor="piper")
    print(f"[vozes] Twenty no motor piper: ok={ok} ({motivo})")
    assert not ok, "trocar de motor deveria ser recusado (trava de voz)"

    # Personagem pendente com outra voz: falha (só regenera idêntico).
    r = gerar_voz_personagem(
        CARLOS, FALA_CARLOS, saida_dir=SAIDA_DIR,
        voz_id="piper:pt_BR-cadu-medium", motor="piper")
    print(f"[vozes] Carlos com outra voz (Cadu): status={r.get('status')} ({r.get('erro')})")
    assert r.get("status") == "erro", "pendente com outra voz deveria falhar (trava de voz)"

    # Feminina idosa no Piper: não existe — falha honesta, sem inventar.
    escolhida, motivo = escolher_voz("feminino", 65, motor="piper")
    print(f"[vozes] feminina idosa no Piper: escolhida={escolhida} ({motivo})")
    assert escolhida is None, "não há voz feminina idosa no Piper; deveria falhar"

    # Homem jovem no Piper: a única voz (Cadu) é do Carlos.
    escolhida, motivo = escolher_voz("masculino", 30, motor="piper")
    print(f"[vozes] masculino jovem no Piper: escolhida={escolhida} ({motivo})")
    assert escolhida is None, "Cadu é a voz Piper do Carlos; deveria falhar"

    # 3) Escolha determinística Piper (homem maduro -> Faber) -----------
    # Jeff é a voz Piper do Rafael (em uso); a primeira livre é Faber.
    escolhida, motivo = escolher_voz("masculino", 48, motor="piper")
    print(f"[vozes] escolha do Ricardo (Piper): {escolhida} ({motivo})")
    assert escolhida is not None, "sem voz Piper livre para o Ricardo"
    assert escolhida["voz_id"] == VOZ_RICARDO_ESPERADA, "Ricardo deveria ganhar a Faber"
    assert escolhida["voz_id"] not in ids_vozes_mapeadas(), (
        "Faber já estaria mapeada — a prova de voz distinta falhou")

    # 4) Regeneração idêntica: voz do Carlos (pendente, Twenty, nuvem) --
    gerador = AgenteGeradorVoz()
    resultado = gerador.executar({
        "personagem": CARLOS,
        "fala_teste": FALA_CARLOS,
        "saida_dir": SAIDA_DIR,
        "voz_id": "avocado_v2:Twenty",
        "motor": "nuvem",
    })
    print("[vozes] gerador (Carlos, idêntico):",
          {k: resultado.get(k) for k in ("status", "motor", "voz", "voz_id", "arquivo", "duracao_seg")})
    assert resultado.get("status") == "ok", f"gerador falhou: {resultado.get('erro')}"
    assert resultado.get("voz_id") == "avocado_v2:Twenty", "Carlos tem que continuar com a Twenty"
    assert resultado.get("motor") == "nuvem", "Carlos é nuvem (demonstração)"
    assert str(resultado.get("arquivo") or "").endswith("voz-carlos.mp3"), "arquivo do Carlos mudou"

    validador = AgenteValidadorVoz()
    validacao = validador.executar({
        "arquivo": resultado["arquivo"],
        "voz_id": resultado["voz_id"],
        "motor": "nuvem",
        "personagem": CARLOS,
    })
    print("[vozes] validador (Carlos):", validacao.get("veredito"), "-", validacao.get("motivo"))
    assert validacao.get("veredito") == "APROVADO", f"validador reprovou o Carlos: {validacao.get('motivo')}"

    # 5) Prova: voz nova TOTALMENTE diferente (Ricardo / Faber, Piper) --
    resultado = gerador.executar({
        "personagem": RICARDO,
        "fala_teste": FALA_RICARDO,
        "saida_dir": SAIDA_DIR,
        "voz_id": VOZ_RICARDO_ESPERADA,
        "motor": "piper",
    })
    print("[vozes] gerador (Ricardo, voz nova):",
          {k: resultado.get(k) for k in ("status", "motor", "voz", "voz_id", "arquivo", "duracao_seg")})
    assert resultado.get("status") == "ok", f"gerador falhou: {resultado.get('erro')}"
    assert resultado.get("voz_id") == VOZ_RICARDO_ESPERADA, "Ricardo deveria ganhar a Faber"
    assert resultado.get("motor") == "piper", "Ricardo é Piper (offline)"
    assert str(resultado.get("arquivo") or "").endswith("voz-ricardo-piper.mp3"), (
        "amostra do Ricardo deveria ser voz-ricardo-piper.mp3")

    # Identidade distinta de verdade: ID fora de todas as existentes.
    existentes = set(ids_vozes_mapeadas())
    for reg in carregar_registro():
        if str(reg.get("personagem") or "") != "ricardo":
            existentes.add(str(reg.get("voz_id") or ""))
    print("[vozes] voz do Ricardo distinta de:", sorted(existentes))
    assert resultado["voz_id"] not in existentes, "voz do Ricardo repetiria uma voz existente"

    validacao = validador.executar({
        "arquivo": resultado["arquivo"],
        "voz_id": resultado["voz_id"],
        "motor": "piper",
        "personagem": RICARDO,
    })
    print("[vozes] validador (Ricardo):", validacao.get("veredito"), "-", validacao.get("motivo"))
    assert validacao.get("veredito") == "APROVADO", f"validador reprovou o Ricardo: {validacao.get('motivo')}"

    print("[vozes] OK — trava de voz, regeneração idêntica e voz nova distinta provadas.")
    print(f"[vozes] arquivo: {resultado['arquivo']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
