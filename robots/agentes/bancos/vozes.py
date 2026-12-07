"""Banco de vozes — atribuições aprovadas e catálogo de candidatas.

100% determinístico, em Python puro: regras, tabelas e bancos locais.
Nenhuma chamada de rede, nenhuma chave, nenhum serviço externo.

HISTÓRICO (aprovado pelo usuário, 06/12/2026):
- v1 (Kokoro, offline): REPROVADA — o Kokoro pt-BR só tem 1 voz
  feminina (``pf_dora``); Luna e Dona Célia soavam iguais.
- v2 (pitch com ffmpeg): REPROVADA — mexer em velocidade/tom numa
  única voz base NÃO cria voz distinta; abaixar o tom masculinizou
  a voz feminina.
- v3 (vozes de verdade, gênero e idade certos): APROVADA — "Agora
  melhorou a voz". É o formato aprovado: um arquivo ``voz-<nome>.mp3``
  por personagem, voz distinta, gênero e idade certos.

REGRAS (nunca quebrar):
1. Uma voz por personagem — nunca reutilizar a voz de outro.
2. O gênero da voz tem que bater com o gênero do personagem.
3. A idade da voz tem que bater com a idade do personagem
   (jovem < 35, maduro 35–54, idoso >= 55).
4. NUNCA mudar o gênero de uma voz com pitch/velocidade (lição da v2).
5. Voz nova nasce como ``pendente`` e só vira ``aprovado`` quando o
   usuário aprovar. Voz reprovada nunca é reutilizada.
6. TRAVA DE VOZ (ordem do usuário, 06/12/2026): o gerador NUNCA
   substitui a voz. Se a voz pedida não estiver disponível (fora
   do catálogo, modelo não baixado, em uso, gênero/idade errados),
   ele FALHA e avisa — nunca troca por outra parecida, nunca muda
   de motor sozinho (Piper <-> nuvem), nunca regenera um
   personagem pendente com outra voz. Aprovado é definitivo.
7. REGENERAR IDÊNTICO: cada voz aprovada/pendente tem os
   parâmetros exatos registrados em ``PARAMETROS_VOZES`` (motor,
   ID da voz, idioma, configurações de síntese, arquivo, fala de
   teste). Regenerar usa SEMPRE esses parâmetros — nunca outros.
8. O motor padrão é o Piper (offline). A nuvem (CLI
   ``/opt/hatch/bin/tts``) é só demonstração e só é usada quando
   o pedido pede ``motor="nuvem"`` explicitamente.
9. VOZ NOVA = IDENTIDADE NOVA (ordem do usuário, 06/12/2026): os
   geradores trabalham a partir do PEDIDO (nome, gênero, idade,
   personalidade) e o banco PROÍBE reutilizar voz e EXIGE
   identidade distinta — nada de variação das mesmas vozes, nada
   de pitch/velocidade para "parecer outra". Toda voz nova é uma
   voz de verdade do catálogo (outro locutor, outro modelo), com
   outro ID, e nasce pendente. Prova no teste de aceitação:
   uma voz nova tem que ter ID diferente de TODAS as existentes
   (aprovadas + pendentes + equivalentes Piper mapeados).
10. Clonagem de voz: CANCELADA pelo usuário em 06/12/2026 — não
    gerar nenhuma voz clonada sem pedido explícito dele.

PIPER (offline, 06/12/2026 — verificado nesta VM):
- Motor: Piper TTS 1.9.0 (``piper-tts``, ONNX, CPU), venv
  ``~/workspace/.venv-piper``; vozes em
  ``~/workspace/piper-voices/pt_BR``. 100% offline depois do
  download; sem chave, sem limite.
- Vozes OFICIAIS pt-BR (rhasspy/piper-voices, MIT): cadu,
  edresson, faber, jeff — TODAS MASCULINAS. Não existe voz
  feminina oficial pt-BR no Piper.
- Vozes FEMININAS pt-BR só existem na comunidade: dii
  (Phoonnx, feminina confirmada pelo autor, CC BY-NC-ND 4.0) e
  sage (srxz, feminina provável por F0 245 Hz, licença NÃO
  declarada). Miro, apesar de algumas fontes chamarem de
  feminina, mediu F0 115 Hz (masculina) — é masculina grave.
- Gênero medido por F0 (mediana, mesma frase de teste; as v3
  aprovadas medem Luna 175 Hz, Dona Célia 181 Hz, Rafael 128 Hz,
  Carlos 103 Hz): sage 245 Hz, dii 208 Hz, faber 154 Hz,
  edresson 152 Hz, jeff 143 Hz, cadu 131 Hz, miro 115 Hz.
- GAPS HONESTOS: nenhuma voz feminina idosa no Piper (Dona
  Célia não tem equivalente offline); só 2 vozes femininas no
  total (Sofia e Camila ficam sem voz feminina livre no Piper);
  dii é NC-ND (uso comercial/monetizado é arriscado); sage não
  tem licença declarada. As vozes femininas aprovadas (Paloma e
  Myrtle, nuvem) continuam sendo a referência.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Atribuições aprovadas (formato aprovado pelo usuário)
# ---------------------------------------------------------------------------

VOZES_APROVADAS: list[dict] = [
    {
        "personagem": "luna",
        "nome_exibicao": "Luna",
        "voz": "Paloma",
        "voz_id": "avocado_v2:paloma",
        "genero": "feminino",
        "idade": 28,
        "faixa_etaria": "jovem",
        "personalidade": "jovem, mansa e hesitante",
        "arquivo": "voz-luna-v3.mp3",
        "status": "aprovado",
    },
    {
        "personagem": "dona-celia",
        "nome_exibicao": "Dona Célia",
        "voz": "Myrtle",
        "voz_id": "avocado_v2:myrtle",
        "genero": "feminino",
        "idade": 65,
        "faixa_etaria": "idoso",
        "personalidade": "calma, firme e autoritária",
        "arquivo": "voz-dona-celia-v3.mp3",
        "status": "aprovado",
    },
    {
        "personagem": "rafael",
        "nome_exibicao": "Rafael",
        "voz": "Helio",
        "voz_id": "avocado_v2:MAI_03",
        "genero": "masculino",
        "idade": 40,
        "faixa_etaria": "maduro",
        "personalidade": "alto, arrogante e mandão",
        "arquivo": "voz-rafael-v3.mp3",
        "status": "aprovado",
    },
]

# ---------------------------------------------------------------------------
# Catálogo de vozes candidatas (id, nome, gênero, faixa etária)
#
# Vozes do catálogo local do ambiente. A ordem da lista é a ordem de
# preferência: a escolha é sempre a primeira voz livre da faixa, o que
# torna a seleção determinística (o mesmo perfil sempre ganha a mesma
# voz, enquanto ela estiver livre).
# ---------------------------------------------------------------------------

CATALOGO_VOZES: dict[str, list[dict]] = {
    "feminino_jovem": [
        {"voz": "Paloma", "voz_id": "avocado_v2:paloma", "descricao": "feminina jovem, alegre e leve"},
        {"voz": "Lily", "voz_id": "avocado_v2:Lily", "descricao": "feminina jovem, aguda e clara"},
        {"voz": "Vanessa", "voz_id": "avocado_v2:Vanessa", "descricao": "feminina jovem adulta, rouca e jovem"},
    ],
    "feminino_maduro": [
        {"voz": "Aria", "voz_id": "avocado_v2:MAI_01", "descricao": "feminina madura, calorosa e amigável"},
        {"voz": "Marisol", "voz_id": "avocado_v2:marisol", "descricao": "feminina madura, brilhante e ensolarada"},
    ],
    "feminino_idoso": [
        {"voz": "Myrtle", "voz_id": "avocado_v2:myrtle", "descricao": "feminina idosa, rouca e pausada"},
    ],
    "masculino_jovem": [
        {"voz": "Twenty", "voz_id": "avocado_v2:Twenty", "descricao": "masculina jovem, precisa e heroica"},
        {"voz": "Casper", "voz_id": "avocado_v2:casper", "descricao": "masculina jovem, aguda e apaixonada"},
    ],
    "masculino_maduro": [
        {"voz": "Helio", "voz_id": "avocado_v2:MAI_03", "descricao": "masculina madura, gentil e curiosa"},
        {"voz": "Chip", "voz_id": "avocado_v2:chip", "descricao": "masculina madura, calorosa e profissional"},
    ],
    "masculino_idoso": [
        {"voz": "Hubert", "voz_id": "avocado_v2:hubert", "descricao": "masculina idosa, alta e rabugenta"},
        {"voz": "Briggs", "voz_id": "avocado_v2:briggs", "descricao": "masculina idosa, calorosa e rouca"},
    ],
}

# Vozes proibidas (lição aprendida): o Kokoro pt-BR só tem 1 voz
# feminina e o pitch não cria voz nova — nunca usar como base.
VOZES_PROIBIDAS: tuple[str, ...] = ("pf_dora", "pm_alex", "pm_santa")

# ---------------------------------------------------------------------------
# Motores de voz
#
# - "piper": motor PADRÃO — Piper TTS offline (venv
#   ~/workspace/.venv-piper, vozes em ~/workspace/piper-voices/pt_BR).
# - "nuvem": CLI /opt/hatch/bin/tts — só demonstração, só quando o
#   pedido pede motor="nuvem" explicitamente. Nunca é fallback:
#   se o Piper falhar, o gerador falha e avisa (trava de voz).
# ---------------------------------------------------------------------------

MOTOR_PADRAO = "piper"
MOTORES: tuple[str, ...] = ("piper", "nuvem")
PIPER_VENV_CLI = "workspace/.venv-piper/bin/piper"  # relativo a ~
PIPER_VOICES_DIR_NOME = "workspace/piper-voices/pt_BR"  # relativo a ~
PIPER_VERSAO = "1.9.0"
# Parâmetros exatos de síntese do Piper (padrões do modelo, fixos
# para regeneração idêntica — nunca mudar sem registrar).
# DETERMINISMO (medido 06/12/2026, mesma frase/voz): com estes
# valores o Piper NÃO é byte-idêntico entre execuções (o VITS usa
# ruído aleatório: 5,26s vs 5,28s, md5 diferentes, mesmo timbre
# F0 152/151 Hz). Com noise_scale=0 e noise_w=0, DUAS execuções
# saem byte-idênticas (md5 iguais, 5,07s, F0 153 Hz) — porém com
# prosódia mais reta. "Idêntico" aqui = mesma voz, mesmo modelo e
# mesmos parâmetros (mesma identidade); byte-idêntico exige
# ruído zero. Decisão sobre trocar para ruído zero é do usuário.
PIPER_LENGTH_SCALE = 1.0
PIPER_NOISE_SCALE = 0.667
PIPER_NOISE_W = 0.8
PIPER_IDIOMA = "pt_BR"
# Conversão wav -> mp3 (mesma em todas as amostras Piper).
PIPER_MP3_CODEC = "libmp3lame -q:a 2"

def diretorio_vozes_piper(base_dir: str | Path | None = None) -> Path:
    """Diretório das vozes Piper (env PIPER_VOICES_DIR ou padrão)."""
    if base_dir:
        return Path(base_dir)
    env = os.environ.get("PIPER_VOICES_DIR", "").strip()
    if env:
        return Path(os.path.expanduser(env))
    return Path.home() / PIPER_VOICES_DIR_NOME


def caminho_modelo_piper(voz_id: str, base_dir: str | Path | None = None) -> Path | None:
    """Caminho do .onnx da voz Piper (ou None se fora do catálogo)."""
    cand = None
    for item in listar_catalogo_piper():
        if item.get("voz_id") == str(voz_id or "").strip():
            cand = item
            break
    if cand is None:
        return None
    return diretorio_vozes_piper(base_dir) / str(cand["pasta"]) / str(cand["modelo"])


def modelo_piper_disponivel(voz_id: str, base_dir: str | Path | None = None) -> bool:
    """True se o modelo .onnx da voz Piper existe no disco."""
    caminho = caminho_modelo_piper(voz_id, base_dir)
    return bool(caminho and caminho.exists() and caminho.stat().st_size > 1_000_000)


# ---------------------------------------------------------------------------
# Catálogo Piper (motor offline) — vozes pt-BR reais, por gênero/faixa.
#
# Idade aproximada: o autor de cada voz NÃO declara idade; a faixa
# foi atribuída pelo timbre/F0 medido (ver docstring do módulo).
# Só há 2 vozes femininas e nenhuma feminina idosa — o catálogo
# reflete isso com listas vazias em vez de inventar voz.
# "f0_hz" é a F0 mediana medida na frase de teste, para referência.
# ---------------------------------------------------------------------------

CATALOGO_PIPER: dict[str, list[dict]] = {
    "feminino_jovem": [
        {"voz": "Sage", "voz_id": "piper:pt_BR-sage-medium",
         "descricao": "feminina jovem, aguda e brilhante",
         "pasta": "sage-medium", "modelo": "pt_BR-sage-medium.onnx",
         "fonte": "srxz/sage-voice-pt-br (Hugging Face)",
         "licenca": "não declarada pelo autor",
         "qualidade": "medium", "sample_rate": 22050, "f0_hz": 245,
         "observacao": "feminina PROVÁVEL (F0 245 Hz); o autor não confirma o gênero"},
    ],
    "feminino_maduro": [
        {"voz": "Dii", "voz_id": "piper:pt_BR-dii-medium",
         "descricao": "feminina madura, clara e pausada",
         "pasta": "dii-medium", "modelo": "pt_BR-dii-medium.onnx",
         "fonte": "Phoonnx/pipertts_pt-BR_dii (Hugging Face)",
         "licenca": "CC BY-NC-ND 4.0",
         "qualidade": "medium", "sample_rate": 22050, "f0_hz": 208,
         "observacao": "feminina CONFIRMADA pelo autor; NC-ND: uso comercial é arriscado"},
    ],
    "feminino_idoso": [
        # NENHUMA voz feminina idosa pt-BR no Piper (06/12/2026).
        # Não inventar: sem voz livre, o gerador falha e avisa.
    ],
    "masculino_jovem": [
        {"voz": "Cadu", "voz_id": "piper:pt_BR-cadu-medium",
         "descricao": "masculina jovem, quente e natural",
         "pasta": "cadu-medium", "modelo": "pt_BR-cadu-medium.onnx",
         "fonte": "rhasspy/piper-voices (oficial)",
         "licenca": "MIT", "qualidade": "medium", "sample_rate": 22050,
         "f0_hz": 131, "observacao": ""},
    ],
    "masculino_maduro": [
        {"voz": "Jeff", "voz_id": "piper:pt_BR-jeff-medium",
         "descricao": "masculina madura, clara e profissional",
         "pasta": "jeff-medium", "modelo": "pt_BR-jeff-medium.onnx",
         "fonte": "rhasspy/piper-voices (oficial)",
         "licenca": "MIT", "qualidade": "medium", "sample_rate": 22050,
         "f0_hz": 143, "observacao": ""},
        {"voz": "Faber", "voz_id": "piper:pt_BR-faber-medium",
         "descricao": "masculina madura, equilibrada",
         "pasta": "faber-medium", "modelo": "pt_BR-faber-medium.onnx",
         "fonte": "rhasspy/piper-voices (oficial)",
         "licenca": "MIT", "qualidade": "medium", "sample_rate": 22050,
         "f0_hz": 154, "observacao": ""},
    ],
    "masculino_idoso": [
        {"voz": "Miro", "voz_id": "piper:pt_BR-miro-high",
         "descricao": "masculina idosa, grave e pausada",
         "pasta": "miro-high", "modelo": "pt_BR-miro-high.onnx",
         "fonte": "TarcisoAmorim/piper-pt_BR-miro-high (Hugging Face)",
         "licenca": "CC BY-NC-SA 4.0",
         "qualidade": "high", "sample_rate": 22050, "f0_hz": 115,
         "observacao": "algumas fontes dizem 'feminina', mas a F0 medida (115 Hz) é masculina"},
        {"voz": "Edresson", "voz_id": "piper:pt_BR-edresson-low",
         "descricao": "masculina idosa, lenta (qualidade baixa)",
         "pasta": "edresson-low", "modelo": "pt_BR-edresson-low.onnx",
         "fonte": "rhasspy/piper-voices (oficial)",
         "licenca": "MIT", "qualidade": "low", "sample_rate": 16000,
         "f0_hz": 152, "observacao": "fala devagar; só low; último recurso"},
    ],
}


def listar_catalogo_piper(genero: str = "", faixa: str = "") -> list[dict]:
    """Candidatas Piper, filtradas por gênero/faixa (ou todas)."""
    genero_n = normalizar_genero(genero) if genero else ""
    out: list[dict] = []
    for chave, candidatas in CATALOGO_PIPER.items():
        gen, _, fx = chave.partition("_")
        if genero_n and gen != genero_n:
            continue
        if faixa and fx != faixa:
            continue
        for cand in candidatas:
            out.append({"motor": "piper", "genero": gen, "faixa_etaria": fx, **dict(cand)})
    return out


def voz_piper_no_catalogo(voz_id: str) -> dict | None:
    """Candidata Piper pelo id (ou None)."""
    alvo = str(voz_id or "").strip()
    for cand in listar_catalogo_piper():
        if cand.get("voz_id") == alvo:
            return dict(cand)
    return None


# ---------------------------------------------------------------------------
# Parâmetros exatos para regeneração idêntica (trava de voz).
#
# Cada personagem tem motor, ID da voz, idioma, configurações de
# síntese, arquivo e fala de teste EXATOS. Regenerar = repetir
# estes parâmetros, nunca outros. "piper" traz a voz Piper
# equivalente (amostra gerada em 06/12/2026) ou o motivo de não
# haver equivalente offline.
# ---------------------------------------------------------------------------

PARAMETROS_VOZES: dict[str, dict] = {
    "luna": {
        "personagem": "luna", "nome_exibicao": "Luna",
        "motor": "nuvem", "voz": "Paloma", "voz_id": "avocado_v2:paloma",
        "idioma": "pt_BR", "cli": "/opt/hatch/bin/tts",
        "comando": "tts speak --voice avocado_v2:paloma --language pt_BR --output <arquivo> --text-stdin",
        "arquivo": "voz-luna-v3.mp3", "status": "aprovado",
        "fala_teste": "Desculpa, senhor Rafael... eu só estava limpando o escritório.",
        "piper": {"motor": "piper", "voz": "Sage", "voz_id": "piper:pt_BR-sage-medium",
                  "modelo": "pt_BR-sage-medium.onnx", "idioma": "pt_BR",
                  "length_scale": 1.0, "noise_scale": 0.667, "noise_w": 0.8,
                  "sample_rate": 22050, "arquivo": "voz-luna-piper.mp3",
                  "fala_teste": "Desculpa, senhor Rafael... eu só estava limpando o escritório.",
                  "duracao_seg": 3.92, "f0_hz": 245, "status": "amostra gerada, NÃO aprovada"},
    },
    "dona-celia": {
        "personagem": "dona-celia", "nome_exibicao": "Dona Célia",
        "motor": "nuvem", "voz": "Myrtle", "voz_id": "avocado_v2:myrtle",
        "idioma": "pt_BR", "cli": "/opt/hatch/bin/tts",
        "comando": "tts speak --voice avocado_v2:myrtle --language pt_BR --output <arquivo> --text-stdin",
        "arquivo": "voz-dona-celia-v3.mp3", "status": "aprovado",
        "fala_teste": "Bom dia, Rafael. A reunião de hoje é sobre a sua demissão.",
        "piper": {"motor": "piper", "voz": "Dii", "voz_id": "piper:pt_BR-dii-medium",
                  "modelo": "pt_BR-dii-medium.onnx", "idioma": "pt_BR",
                  "length_scale": 1.0, "noise_scale": 0.667, "noise_w": 0.8,
                  "sample_rate": 22050, "arquivo": "voz-dona-celia-piper.mp3",
                  "fala_teste": "Bom dia, Rafael. A reunião de hoje é sobre a sua demissão.",
                  "duracao_seg": 4.10, "f0_hz": 208, "status": "amostra gerada, NÃO aprovada"},
    },
    "rafael": {
        "personagem": "rafael", "nome_exibicao": "Rafael",
        "motor": "nuvem", "voz": "Helio", "voz_id": "avocado_v2:MAI_03",
        "idioma": "pt_BR", "cli": "/opt/hatch/bin/tts",
        "comando": "tts speak --voice avocado_v2:MAI_03 --language pt_BR --output <arquivo> --text-stdin",
        "arquivo": "voz-rafael-v3.mp3", "status": "aprovado",
        "fala_teste": "Faxineira não entra na sala de reunião! Saia daqui agora!",
        "piper": {"motor": "piper", "voz": "Jeff", "voz_id": "piper:pt_BR-jeff-medium",
                  "modelo": "pt_BR-jeff-medium.onnx", "idioma": "pt_BR",
                  "length_scale": 1.0, "noise_scale": 0.667, "noise_w": 0.8,
                  "sample_rate": 22050, "arquivo": "voz-rafael-piper.mp3",
                  "fala_teste": "Faxineira não entra na sala de reunião! Saia daqui agora!",
                  "duracao_seg": 4.05, "f0_hz": 152, "status": "amostra gerada, NÃO aprovada"},
    },
    "carlos": {
        "personagem": "carlos", "nome_exibicao": "Carlos",
        "motor": "nuvem", "voz": "Twenty", "voz_id": "avocado_v2:Twenty",
        "idioma": "pt_BR", "cli": "/opt/hatch/bin/tts",
        "comando": "tts speak --voice avocado_v2:Twenty --language pt_BR --output <arquivo> --text-stdin",
        "arquivo": "voz-carlos.mp3", "status": "pendente",
        "fala_teste": "Eu filmei tudo... o gerente humilhou ela na frente de todo mundo.",
        "piper": {"motor": "piper", "voz": "Cadu", "voz_id": "piper:pt_BR-cadu-medium",
                  "modelo": "pt_BR-cadu-medium.onnx", "idioma": "pt_BR",
                  "length_scale": 1.0, "noise_scale": 0.667, "noise_w": 0.8,
                  "sample_rate": 22050, "arquivo": "voz-carlos-piper.mp3",
                  "fala_teste": "Eu filmei tudo... o gerente humilhou ela na frente de todo mundo.",
                  "duracao_seg": 3.75, "f0_hz": 133, "status": "amostra gerada, NÃO aprovada"},
    },
    "sofia": {
        "personagem": "sofia", "nome_exibicao": "Sofia",
        "motor": "nuvem", "voz": "Aria", "voz_id": "avocado_v2:MAI_01",
        "idioma": "pt_BR", "cli": "/opt/hatch/bin/tts",
        "comando": "tts speak --voice avocado_v2:MAI_01 --language pt_BR --output <arquivo> --text-stdin",
        "arquivo": "voz-sofia.mp3", "status": "pendente",
        "fala_teste": "Luna, eu sou a doutora Sofia, sua advogada. A partir de hoje, ninguém mais humilha você neste prédio.",
        "piper": None,
        "piper_motivo": "sem voz feminina livre no Piper: Sage está mapeada para a Luna e Dii para a Dona Célia",
    },
    "seu-antonio": {
        "personagem": "seu-antonio", "nome_exibicao": "Seu Antônio",
        "motor": "nuvem", "voz": "Hubert", "voz_id": "avocado_v2:hubert",
        "idioma": "pt_BR", "cli": "/opt/hatch/bin/tts",
        "comando": "tts speak --voice avocado_v2:hubert --language pt_BR --output <arquivo> --text-stdin",
        "arquivo": "voz-seu-antonio.mp3", "status": "pendente",
        "fala_teste": "Eu trabalho aqui há trinta anos, menina. Eu sei de tudo o que acontece neste prédio.",
        "piper": {"motor": "piper", "voz": "Miro", "voz_id": "piper:pt_BR-miro-high",
                  "modelo": "pt_BR-miro-high.onnx", "idioma": "pt_BR",
                  "length_scale": 1.0, "noise_scale": 0.667, "noise_w": 0.8,
                  "sample_rate": 22050, "arquivo": "voz-seu-antonio-piper.mp3",
                  "fala_teste": "Eu trabalho aqui há trinta anos, menina. Eu sei de tudo o que acontece neste prédio.",
                  "duracao_seg": None, "f0_hz": 115, "status": "mapeado, amostra NÃO gerada"},
    },
    "camila": {
        "personagem": "camila", "nome_exibicao": "Camila",
        "motor": "nuvem", "voz": "Lily", "voz_id": "avocado_v2:Lily",
        "idioma": "pt_BR", "cli": "/opt/hatch/bin/tts",
        "comando": "tts speak --voice avocado_v2:Lily --language pt_BR --output <arquivo> --text-stdin",
        "arquivo": "voz-camila.mp3", "status": "pendente",
        "fala_teste": "Bom dia, seja bem-vinda ao Edifício Torre Alpha! Em que posso ajudar?",
        "piper": None,
        "piper_motivo": "sem voz feminina livre no Piper: Sage está mapeada para a Luna e Dii para a Dona Célia",
    },
}


def ids_vozes_mapeadas() -> list[str]:
    """Todos os ids de voz já atribuídos ou mapeados (nuvem + Piper).

    Aprovadas + parâmetros exatos (``PARAMETROS_VOZES``, nuvem e
    equivalentes Piper). Uma voz nova tem que ter um ID fora desta
    lista — é a prova de identidade distinta (regra 9).
    """
    ids: list[str] = []
    for voz in VOZES_APROVADAS:
        vid = str(voz.get("voz_id") or "")
        if vid and vid not in ids:
            ids.append(vid)
    for item in PARAMETROS_VOZES.values():
        for fonte in (item, item.get("piper") if isinstance(item.get("piper"), dict) else None):
            if not isinstance(fonte, dict):
                continue
            vid = str(fonte.get("voz_id") or "")
            if vid and vid not in ids:
                ids.append(vid)
    return ids


def parametros_regeneracao(personagem: str) -> dict | None:
    """Parâmetros exatos de regeneração do personagem (ou None).

    Devolve cópia profunda rasa (o sub-dict "piper" é copiado
    junto).
    """
    alvo = str(personagem or "").strip().lower()
    item = PARAMETROS_VOZES.get(alvo)
    if item is None:
        return None
    copia = dict(item)
    for sub in ("piper",):
        if isinstance(copia.get(sub), dict):
            copia[sub] = dict(copia[sub])
    return copia


def parametros_piper(voz_id: str) -> dict | None:
    """Parâmetros exatos de síntese Piper da voz (ou None)."""
    cand = voz_piper_no_catalogo(voz_id)
    if cand is None:
        return None
    return {
        "motor": "piper",
        "voz": cand["voz"],
        "voz_id": cand["voz_id"],
        "modelo": str(cand["modelo"]),
        "pasta": str(cand["pasta"]),
        "idioma": PIPER_IDIOMA,
        "length_scale": PIPER_LENGTH_SCALE,
        "noise_scale": PIPER_NOISE_SCALE,
        "noise_w": PIPER_NOISE_W,
        "sample_rate": int(cand["sample_rate"]),
        "fonte": str(cand["fonte"]),
        "licenca": str(cand["licenca"]),
    }


# Faixas etárias (anos).
FAIXA_JOVEM_MAX = 34
FAIXA_MADURO_MAX = 54

# Registro persistente (aprovações/reprovações de vozes novas).
REGISTRO_VOZES_NOME = "vozes-registro.json"


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------

def faixa_etaria(idade: int) -> str:
    """Faixa etária da idade: jovem (<35), maduro (35–54), idoso (>=55)."""
    try:
        idade = int(idade)
    except (TypeError, ValueError):
        return "maduro"
    if idade <= FAIXA_JOVEM_MAX:
        return "jovem"
    if idade <= FAIXA_MADURO_MAX:
        return "maduro"
    return "idoso"


def normalizar_genero(genero: str) -> str:
    """Normaliza o gênero para 'feminino' ou 'masculino'."""
    g = str(genero or "").strip().lower()
    if g in {"f", "fem", "feminina", "mulher"}:
        return "feminino"
    if g in {"m", "masc", "masculina", "homem"}:
        return "masculino"
    return g


def vozes_em_uso(registro_extra: list[dict] | None = None) -> list[str]:
    """Ids de voz já atribuídos (aprovados + registro extra).

    Inclui os equivalentes Piper mapeados em ``PARAMETROS_VOZES``:
    uma voz por personagem vale nos dois motores — a voz Piper do
    Rafael (Jeff) não pode ser dada a outro personagem, assim como
    a voz nuvem dele (Helio) não pode.
    """
    usados = [str(v.get("voz_id") or "") for v in VOZES_APROVADAS if v.get("voz_id")]
    for item in PARAMETROS_VOZES.values():
        for sub in ("piper",):
            p = item.get(sub)
            if isinstance(p, dict):
                vid = str(p.get("voz_id") or "")
                if vid and vid not in usados:
                    usados.append(vid)
    for item in registro_extra or []:
        vid = str(item.get("voz_id") or "")
        if vid and vid not in usados:
            usados.append(vid)
    return usados


def voz_do_personagem(personagem: str) -> dict | None:
    """Atribuição aprovada do personagem (ou None)."""
    alvo = str(personagem or "").strip().lower()
    for voz in VOZES_APROVADAS:
        if str(voz.get("personagem") or "").lower() == alvo:
            return dict(voz)
    return None


def listar_atribuicoes() -> list[dict]:
    """Todas as atribuições aprovadas (cópia)."""
    return [dict(v) for v in VOZES_APROVADAS]


def listar_catalogo(genero: str = "", faixa: str = "", motor: str = "nuvem") -> list[dict]:
    """Candidatas do catálogo, filtradas por gênero/faixa (ou todas).

    ``motor="nuvem"`` (padrão, compatibilidade): catálogo do CLI em
    nuvem (demonstração). ``motor="piper"``: catálogo offline.
    """
    if str(motor or "").strip().lower() == "piper":
        return listar_catalogo_piper(genero, faixa)
    genero_n = normalizar_genero(genero) if genero else ""
    out: list[dict] = []
    for chave, candidatas in CATALOGO_VOZES.items():
        gen, _, fx = chave.partition("_")
        if genero_n and gen != genero_n:
            continue
        if faixa and fx != faixa:
            continue
        for cand in candidatas:
            out.append({"motor": "nuvem", "genero": gen, "faixa_etaria": fx, **dict(cand)})
    return out


def voz_no_catalogo(voz_id: str, motor: str = "") -> dict | None:
    """Candidata do catálogo pelo id (ou None).

    Sem ``motor``: procura nos dois catálogos (o prefixo do id
    decide: ``piper:...`` -> Piper, ``avocado_v2:...`` -> nuvem).
    """
    alvo = str(voz_id or "").strip()
    m = str(motor or "").strip().lower()
    if m == "piper":
        return voz_piper_no_catalogo(alvo)
    if m == "nuvem":
        for cand in listar_catalogo(motor="nuvem"):
            if cand.get("voz_id") == alvo:
                return dict(cand)
        return None
    if alvo.startswith("piper:"):
        return voz_piper_no_catalogo(alvo)
    for cand in listar_catalogo(motor="nuvem"):
        if cand.get("voz_id") == alvo:
            return dict(cand)
    return voz_piper_no_catalogo(alvo)


def motor_da_voz(voz_id: str) -> str:
    """Motor da voz pelo prefixo do id ('piper' ou 'nuvem')."""
    vid = str(voz_id or "").strip()
    if vid.startswith("piper:"):
        return "piper"
    return "nuvem"


# ---------------------------------------------------------------------------
# Escolha determinística
# ---------------------------------------------------------------------------

def escolher_voz(
    genero: str,
    idade: int,
    usados: list[str] | None = None,
    motor: str = MOTOR_PADRAO,
) -> tuple[dict | None, str]:
    """Escolhe a voz de um perfil (gênero + idade) no motor pedido.

    Devolve (candidata, motivo): a primeira voz livre do catálogo
    do motor na faixa etária do perfil. Se nenhuma estiver livre,
    devolve (None, motivo) — TRAVA DE VOZ: nunca reutiliza voz,
    nunca improvisa com pitch e nunca muda de motor sozinho para
    achar uma voz parecida.
    """
    motor_n = str(motor or MOTOR_PADRAO).strip().lower()
    if motor_n not in MOTORES:
        return None, f"motor inválido: {motor!r} (use piper/nuvem)"
    genero_n = normalizar_genero(genero)
    if genero_n not in {"feminino", "masculino"}:
        return None, f"gênero inválido: {genero!r} (use feminino/masculino)"
    faixa = faixa_etaria(idade)
    chave = f"{genero_n}_{faixa}"
    catalogo = CATALOGO_PIPER if motor_n == "piper" else CATALOGO_VOZES
    candidatas = catalogo.get(chave) or []
    em_uso = set(usados if usados is not None else vozes_em_uso())
    for cand in candidatas:
        if cand["voz_id"] not in em_uso:
            if motor_n == "piper" and not modelo_piper_disponivel(str(cand["voz_id"])):
                continue  # modelo não baixado: pula sem substituir por outro motor
            return (
                {"motor": motor_n, "genero": genero_n, "faixa_etaria": faixa, **dict(cand)},
                f"primeira voz livre de {genero_n}/{faixa} ({motor_n})",
            )
    return None, (
        f"sem voz livre em {genero_n}/{faixa} no motor {motor_n}: "
        f"todas as {len(candidatas)} candidata(s) já estão em uso ou sem modelo — "
        "o gerador deve FALHAR e avisar, nunca trocar por outra voz"
    )


def validar_escolha(
    voz_id: str,
    genero: str,
    idade: int,
    usados: list[str] | None = None,
    motor: str = "",
) -> tuple[bool, str]:
    """Valida uma escolha de voz: existe, gênero/idade batem, está livre.

    TRAVA DE VOZ: voz fora do catálogo do motor, ou com o modelo
    Piper ausente, é recusada — nunca substituída por outra.
    """
    vid = str(voz_id or "").strip()
    if not vid:
        return False, "voz vazia"
    if vid in VOZES_PROIBIDAS:
        return False, (
            f"voz proibida: {vid} (Kokoro pt-BR — 1 voz feminina só; "
            "não cria voz distinta)"
        )
    motor_n = str(motor or "").strip().lower() or motor_da_voz(vid)
    if motor_n not in MOTORES:
        return False, f"motor inválido: {motor_n!r}"
    if motor_da_voz(vid) != motor_n:
        return False, (
            f"voz {vid} é do motor {motor_da_voz(vid)} e o pedido é "
            f"do motor {motor_n} — trocar de motor é proibido (trava de voz)"
        )
    cand = voz_no_catalogo(vid, motor=motor_n)
    if cand is None:
        return False, f"voz fora do catálogo ({motor_n}): {vid}"
    genero_n = normalizar_genero(genero)
    if cand.get("genero") != genero_n:
        return False, (
            f"gênero não bate: voz {vid} é {cand.get('genero')} "
            f"e o personagem é {genero_n}"
        )
    faixa = faixa_etaria(idade)
    if cand.get("faixa_etaria") != faixa:
        return False, (
            f"idade não bate: voz {vid} é {cand.get('faixa_etaria')} "
            f"e o personagem tem {idade} anos ({faixa})"
        )
    em_uso = set(usados if usados is not None else vozes_em_uso())
    if vid in em_uso:
        return False, f"voz já em uso por outro personagem: {vid}"
    if motor_n == "piper" and not modelo_piper_disponivel(vid):
        return False, (
            f"modelo Piper ausente: {vid} — baixe o .onnx em "
            f"{diretorio_vozes_piper()} (o gerador falha em vez de trocar a voz)"
        )
    return True, "escolha válida"


def resolver_voz_exata(
    voz_id: str,
    genero: str,
    idade: int,
    usados: list[str] | None = None,
    motor: str = MOTOR_PADRAO,
) -> tuple[dict | None, str]:
    """Resolve a voz pedida SEM substituir (trava de voz).

    Devolve (candidata, motivo). Se a voz exata não puder ser
    usada — fora do catálogo, modelo ausente, em uso, gênero ou
    idade errados — devolve (None, motivo) e quem chamou FALHA e
    avisa. Nunca devolve "a mais parecida".
    """
    motor_n = str(motor or MOTOR_PADRAO).strip().lower()
    if motor_n not in MOTORES:
        return None, f"motor inválido: {motor!r} (use piper/nuvem)"
    ok, motivo = validar_escolha(voz_id, genero, idade, usados=usados, motor=motor_n)
    if not ok:
        return None, motivo
    cand = voz_no_catalogo(str(voz_id).strip(), motor=motor_n)
    if cand is None:  # não acontece se validar passou; defesa
        return None, f"voz fora do catálogo ({motor_n}): {voz_id}"
    if motor_n == "piper":
        params = parametros_piper(str(voz_id).strip())
        if params:
            cand = {**params, **{k: v for k, v in cand.items() if k not in params}}
    return {"motor": motor_n, **dict(cand)}, motivo


# ---------------------------------------------------------------------------
# Registro persistente (aprovações/reprovações)
# ---------------------------------------------------------------------------

def _caminho_registro(base_dir: str | Path | None = None) -> Path:
    if base_dir:
        return Path(base_dir) / REGISTRO_VOZES_NOME
    raiz = Path(__file__).resolve().parent.parent.parent.parent
    return raiz / "content" / REGISTRO_VOZES_NOME


def carregar_registro(base_dir: str | Path | None = None) -> list[dict]:
    """Registro de vozes novas (lista; [] quando não existe)."""
    caminho = _caminho_registro(base_dir)
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except Exception:
        return []
    return dados if isinstance(dados, list) else []


def registrar_voz(
    registro: dict,
    base_dir: str | Path | None = None,
) -> list[dict]:
    """Acrescenta um registro de voz (pendente/aprovado/reprovado).

    Nunca quebra: se não conseguir gravar, devolve a lista em memória.
    """
    itens = carregar_registro(base_dir)
    itens = [i for i in itens if str(i.get("personagem") or "") != str(registro.get("personagem") or "")]
    itens.append(dict(registro))
    try:
        caminho = _caminho_registro(base_dir)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(json.dumps(itens, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    return itens
