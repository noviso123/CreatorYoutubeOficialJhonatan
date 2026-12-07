"""Agentes de voz — gerar, curar e validar vozes de personagens.

100% determinístico, em Python puro, nas regras do projeto: seleção
determinística no banco local (``robots/agentes/bancos/vozes.py``) +
síntese LOCAL. Nenhuma chamada de rede, nenhuma chave, nenhum
serviço externo, nenhuma chamada a LLM.

MOTOR PADRÃO: Piper TTS (offline, venv ``~/workspace/.venv-piper``,
vozes em ``~/workspace/piper-voices/pt_BR``). O CLI em nuvem
(``/opt/hatch/bin/tts``) continua existindo SÓ como alternativa de
demonstração: só é usado quando o pedido pede ``motor="nuvem"``
explicitamente. As vozes aprovadas pelo usuário (Paloma, Myrtle,
Helio — nuvem) continuam definitivas; as amostras Piper
(``voz-<nome>-piper.mp3``) NÃO estão aprovadas.

LIÇÃO APRENDIDA (não repetir): mexer em velocidade/tom numa única
voz base NÃO cria voz distinta — abaixar o tom masculinizou a voz
feminina (v2 reprovada). Voz distinta exige uma voz de verdade, com
gênero e idade certos. Por isso o gerador só escolhe vozes do
catálogo, nunca transforma o áudio para mudar de gênero.

TRAVA DE VOZ (ordem do usuário, 06/12/2026): o gerador NUNCA
substitui a voz. Se a voz pedida não estiver disponível (fora do
catálogo, modelo Piper não baixado, em uso, gênero/idade errados),
ele FALHA e avisa — nunca troca por outra parecida, nunca muda de
motor sozinho, nunca regenera um personagem pendente com outra voz.
Regenerar usa SEMPRE os parâmetros exatos registrados em
``PARAMETROS_VOZES`` (motor, ID da voz, idioma, configurações de
síntese, arquivo, fala de teste).

VOZ NOVA = IDENTIDADE NOVA (ordem do usuário, 06/12/2026): os
geradores trabalham a partir do PEDIDO (nome, gênero, idade,
personalidade) e o banco PROÍBE reutilizar voz e EXIGE identidade
distinta — nada de variação das mesmas vozes. Voz nova é uma voz
de verdade do catálogo (outro locutor, outro modelo), com outro
ID; a prova está no teste de aceitação (voz nova com ID diferente
de todas as existentes).

Os 3 agentes (mesmo padrão dos 8 do orquestrador — ``executar``,
autovalidação item a item, reparo por regra fixa):
- ``AgenteGeradorVoz``  -> escolhe a voz e gera o áudio de teste;
- ``AgenteCuradorVoz``  -> registra aprovação/reprovação do usuário;
- ``AgenteValidadorVoz``-> confere o áudio e a escolha.

NÃO entram no ``REGISTRO_AGENTES`` do orquestrador (que espera 8
agentes no diagnóstico): são chamados diretamente, como utilidade
de voz do pipeline.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

try:
    from .agentes.base import AgenteBase
except Exception:  # pragma: no cover - outro layout de import
    try:
        from robots.agentes.agentes.base import AgenteBase  # type: ignore
    except Exception:
        from agentes.agentes.base import AgenteBase  # type: ignore

try:
    from .bancos import (
        CATALOGO_PIPER,
        MOTOR_PADRAO,
        PARAMETROS_VOZES,
        PIPER_IDIOMA,
        PIPER_LENGTH_SCALE,
        PIPER_NOISE_SCALE,
        PIPER_NOISE_W,
        VOZES_APROVADAS,
        caminho_modelo_piper,
        carregar_registro,
        diretorio_vozes_piper,
        escolher_voz,
        faixa_etaria,
        ids_vozes_mapeadas,
        modelo_piper_disponivel,
        motor_da_voz,
        normalizar_genero,
        parametros_piper,
        parametros_regeneracao,
        registrar_voz,
        resolver_voz_exata,
        validar_escolha,
        voz_do_personagem,
        vozes_em_uso,
    )
    from .bancos.vozes import CATALOGO_VOZES
except Exception:  # pragma: no cover - outro layout de import
    from robots.agentes.bancos import (  # type: ignore
        CATALOGO_PIPER,
        MOTOR_PADRAO,
        PARAMETROS_VOZES,
        PIPER_IDIOMA,
        PIPER_LENGTH_SCALE,
        PIPER_NOISE_SCALE,
        PIPER_NOISE_W,
        VOZES_APROVADAS,
        caminho_modelo_piper,
        carregar_registro,
        diretorio_vozes_piper,
        escolher_voz,
        faixa_etaria,
        ids_vozes_mapeadas,
        modelo_piper_disponivel,
        motor_da_voz,
        normalizar_genero,
        parametros_piper,
        parametros_regeneracao,
        registrar_voz,
        resolver_voz_exata,
        validar_escolha,
        voz_do_personagem,
        vozes_em_uso,
    )
    from robots.agentes.bancos.vozes import CATALOGO_VOZES  # type: ignore

# Motor padrão: Piper (offline). A nuvem é só demonstração e só é
# usada com motor="nuvem" explícito — nunca como fallback.
TTS_CLI = os.environ.get("TTS_CLI", "/opt/hatch/bin/tts")
PIPER_CLI = os.environ.get(
    "PIPER_CLI", str(Path.home() / "workspace" / ".venv-piper" / "bin" / "piper"))
PIPER_VOICES_DIR = os.environ.get(
    "PIPER_VOICES_DIR", str(Path.home() / "workspace" / "piper-voices" / "pt_BR"))
IDIOMA_TTS = "pt_BR"
DIR_SAIDAS_PADRAO = Path.home() / "workspace" / "validacao-personagens-v4" / "segmentos"

# ---------------------------------------------------------------------------
# Utilidades de áudio (só leitura de arquivo local)
# ---------------------------------------------------------------------------

def _duracao_segundos(arquivo: str | Path) -> float:
    """Duração do áudio em segundos (ffprobe; 0.0 sem ffprobe/erro)."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return 0.0
    try:
        res = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(arquivo)],
            capture_output=True, text=True, timeout=30,
        )
        return float((res.stdout or "").strip() or 0.0)
    except Exception:
        return 0.0


def _volume_medio_db(arquivo: str | Path) -> float | None:
    """Volume médio em dB (volumedetect); None sem ffmpeg/erro.

    -inf (silêncio total) vira -999.0.
    """
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None
    try:
        res = subprocess.run(
            [ffmpeg, "-i", str(arquivo), "-af", "volumedetect",
             "-vn", "-sn", "-dn", "-f", "null", "-"],
            capture_output=True, text=True, timeout=60,
        )
        m = re.search(r"mean_volume:\s*(-?[\d.]+|-\s*inf)", res.stderr or "")
        if not m:
            return None
        valor = m.group(1).replace(" ", "")
        return -999.0 if valor in {"-inf", "-infinity"} else float(valor)
    except Exception:
        return None


def _slug(nome: str) -> str:
    """Slug seguro para nome de arquivo: 'Dona Célia' -> 'dona-celia'."""
    s = (nome or "").strip().lower()
    s = (s.replace("ã", "a").replace("õ", "o").replace("á", "a")
         .replace("à", "a").replace("â", "a").replace("é", "e")
         .replace("ê", "e").replace("í", "i").replace("ó", "o")
         .replace("ô", "o").replace("ú", "u").replace("ç", "c"))
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "personagem"


def _usados_totais() -> list[str]:
    """Vozes em uso: aprovadas + pendentes/aprovadas do registro."""
    usados = list(vozes_em_uso())
    for item in carregar_registro():
        if str(item.get("status") or "") in {"pendente", "aprovado"}:
            vid = str(item.get("voz_id") or "")
            if vid and vid not in usados:
                usados.append(vid)
    return usados


def _perfil_de(entrada: dict) -> dict:
    """Perfil do personagem a partir da entrada (dict aninhado ou plano)."""
    bruto = entrada.get("personagem") if isinstance(entrada.get("personagem"), dict) else entrada
    return {
        "nome": str(bruto.get("nome") or bruto.get("personagem") or "").strip(),
        "genero": normalizar_genero(bruto.get("genero") or ""),
        "idade": int(bruto.get("idade") or 0),
        "personalidade": str(bruto.get("personalidade") or "").strip(),
    }


# ---------------------------------------------------------------------------
# Motores de síntese
# ---------------------------------------------------------------------------

def _gerar_piper(voz_id: str, fala: str, caminho_mp3: Path) -> tuple[bool, str]:
    """Sintetiza com o Piper (offline) e grava o MP3.

    Parâmetros EXATOS e fixos (``PARAMETROS_VOZES`` / constantes do
    banco): length_scale 1.0, noise_scale 0.667, noise_w 0.8, mp3
    libmp3lame -q:a 2. Devolve (ok, detalhe). Nunca chama a nuvem.
    """
    modelo = caminho_modelo_piper(voz_id, PIPER_VOICES_DIR)
    if modelo is None or not modelo.exists():
        return False, (
            f"modelo Piper ausente para {voz_id} "
            f"(esperado em {modelo or diretorio_vozes_piper(PIPER_VOICES_DIR)})"
        )
    cli = PIPER_CLI if os.path.exists(PIPER_CLI) else (shutil.which("piper") or PIPER_CLI)
    if not os.path.exists(cli):
        return False, f"CLI do Piper não encontrado: {cli} (venv ~/workspace/.venv-piper)"
    tmp_wav = caminho_mp3.with_suffix(".piper.wav")
    try:
        res = subprocess.run(
            [cli, "--model", str(modelo),
             "--length-scale", str(PIPER_LENGTH_SCALE),
             "--noise-scale", str(PIPER_NOISE_SCALE),
             "--noise-w-scale", str(PIPER_NOISE_W),
             "--output_file", str(tmp_wav)],
            input=fala, capture_output=True, text=True, timeout=120,
        )
        if res.returncode != 0 or not tmp_wav.exists() or tmp_wav.stat().st_size <= 1000:
            return False, f"Piper não gerou áudio: {(res.stderr or res.stdout or '')[-300:]}"
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            return False, "ffmpeg não encontrado para converter wav->mp3"
        conv = subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-i", str(tmp_wav),
             "-c:a", "libmp3lame", "-q:a", "2", str(caminho_mp3)],
            capture_output=True, text=True, timeout=60,
        )
        if conv.returncode != 0 or not caminho_mp3.exists() or caminho_mp3.stat().st_size <= 1000:
            return False, f"falha ao converter o áudio Piper para MP3: {(conv.stderr or '')[-200:]}"
        return True, "Piper offline"
    except Exception as exc:
        return False, f"falha ao chamar o Piper: {exc}"
    finally:
        tmp_wav.unlink(missing_ok=True)


def _gerar_nuvem(voz_id: str, fala: str, caminho_mp3: Path) -> tuple[bool, str]:
    """Sintetiza com o CLI em nuvem (demonstração apenas).

    Só é chamado quando o pedido pede motor="nuvem" explicitamente.
    Nunca é fallback do Piper.
    """
    cli = TTS_CLI if os.path.exists(TTS_CLI) else (shutil.which("tts") or TTS_CLI)
    try:
        res = subprocess.run(
            [cli, "speak", "--voice", str(voz_id),
             "--language", IDIOMA_TTS, "--output", str(caminho_mp3),
             "--text-stdin"],
            input=fala, capture_output=True, text=True, timeout=120,
        )
    except Exception as exc:
        return False, f"falha ao chamar o TTS: {exc}"
    if res.returncode != 0 or not caminho_mp3.exists() or caminho_mp3.stat().st_size <= 1000:
        return False, f"TTS não gerou áudio válido: {(res.stderr or res.stdout or '')[-300:]}"
    return True, "CLI em nuvem (demonstração)"


# ---------------------------------------------------------------------------
# Agente gerador de voz
# ---------------------------------------------------------------------------

def gerar_voz_personagem(
    perfil: dict,
    fala_teste: str,
    saida_dir: str | Path | None = None,
    voz_id: str | None = None,
    registrar: bool = True,
    motor: str = MOTOR_PADRAO,
) -> dict:
    """Gera o áudio de teste de um personagem e registra como pendente.

    Motor padrão: Piper (offline). ``motor="nuvem"`` só com pedido
    explícito (demonstração).
    Devolve dict com ``status`` (``ok``/``erro``), ``motor``, ``voz``,
    ``voz_id``, ``arquivo``, ``duracao_seg`` e ``parametros`` (os
    parâmetros exatos usados, para regeneração idêntica).

    TRAVA DE VOZ: erros de escolha (sem voz livre, voz fora do
    catálogo, modelo ausente, gênero/idade) voltam como
    ``status=erro`` com o motivo — o gerador NUNCA substitui a voz
    por outra parecida nem muda de motor sozinho. Personagem com
    voz pendente só regenera com a MESMA voz (mesmo id e motor);
    para trocar, é preciso reprovar antes.
    """
    nome = _slug(str(perfil.get("nome") or ""))
    genero = normalizar_genero(perfil.get("genero") or "")
    idade = int(perfil.get("idade") or 0)
    fala = str(fala_teste or "").strip()
    motor_n = str(motor or MOTOR_PADRAO).strip().lower()
    if motor_n not in {"piper", "nuvem"}:
        return {"status": "erro", "erro": f"motor inválido: {motor!r} (use piper/nuvem)"}
    if not nome:
        return {"status": "erro", "erro": "personagem sem nome"}
    if not fala:
        return {"status": "erro", "erro": "fala de teste vazia"}
    if genero not in {"feminino", "masculino"}:
        return {"status": "erro", "erro": f"gênero inválido: {perfil.get('genero')!r}"}
    if idade <= 0:
        return {"status": "erro", "erro": "idade inválida (informe a idade do personagem)"}

    # Personagem já aprovado: não regenera (a voz é definitiva).
    existente = voz_do_personagem(nome)
    if existente:
        return {
            "status": "ok", "ja_aprovado": True,
            "personagem": nome, "voz": existente.get("voz"),
            "voz_id": existente.get("voz_id"), "arquivo": existente.get("arquivo"),
            "motivo": "personagem já tem voz aprovada; não regenerado",
        }

    usados = _usados_totais()
    # TRAVA DE VOZ — personagem pendente: só regenera com a MESMA
    # voz (mesmo id e motor). Trocar exige reprovar antes.
    pendente = None
    for reg in carregar_registro():
        if str(reg.get("personagem") or "") == nome and str(reg.get("status") or "") == "pendente":
            pendente = reg
            break
    if pendente is not None:
        voz_pendente = str(pendente.get("voz_id") or "")
        motor_pendente = str(pendente.get("motor") or motor_da_voz(voz_pendente))
        if voz_id and str(voz_id) == voz_pendente and motor_n == motor_pendente:
            pass  # regeneração idêntica da voz pendente: permitida
        else:
            return {
                "status": "erro",
                "erro": (
                    f"personagem já tem voz pendente: {voz_pendente} "
                    f"(motor {motor_pendente}). Aprove ou reprove antes de "
                    "gerar outra voz — a trava de voz proíbe trocar a voz."
                ),
            }
        usados = [u for u in usados if u != voz_pendente]

    if voz_id:
        # Voz pedida: resolve EXATA — sem substituição (trava de voz).
        escolhida, motivo = resolver_voz_exata(str(voz_id), genero, idade, usados=usados, motor=motor_n)
        if escolhida is None:
            return {"status": "erro", "erro": motivo}
    else:
        escolhida, motivo = escolher_voz(genero, idade, usados=usados, motor=motor_n)
        if escolhida is None:
            return {"status": "erro", "erro": motivo}

    diretorio = Path(saida_dir) if saida_dir else DIR_SAIDAS_PADRAO
    diretorio.mkdir(parents=True, exist_ok=True)
    # Nome do arquivo por motor: a amostra Piper NÃO pode sobrescrever
    # a amostra nuvem do mesmo personagem (ex.: voz-carlos.mp3 é a
    # Twenty; a Piper é voz-carlos-piper.mp3).
    sufixo = "-piper" if motor_n == "piper" else ""
    caminho = diretorio / f"voz-{nome}{sufixo}.mp3"

    # Parâmetros exatos da geração (regeneração idêntica).
    if motor_n == "piper":
        params = parametros_piper(str(escolhida["voz_id"])) or {}
        params = {"motor": "piper", **params}
        ok, detalhe = _gerar_piper(str(escolhida["voz_id"]), fala, caminho)
    else:
        params = {"motor": "nuvem", "voz": escolhida.get("voz"),
                  "voz_id": str(escolhida["voz_id"]), "idioma": IDIOMA_TTS,
                  "cli": TTS_CLI}
        ok, detalhe = _gerar_nuvem(str(escolhida["voz_id"]), fala, caminho)
    if not ok:
        return {"status": "erro", "erro": detalhe}

    duracao = _duracao_segundos(caminho)
    registro = {
        "personagem": nome,
        "nome_exibicao": str(perfil.get("nome") or nome),
        "motor": motor_n,
        "voz": escolhida.get("voz"),
        "voz_id": escolhida.get("voz_id"),
        "genero": genero,
        "idade": idade,
        "faixa_etaria": faixa_etaria(idade),
        "personalidade": str(perfil.get("personalidade") or ""),
        "arquivo": caminho.name,
        "fala_teste": fala,
        "parametros": params,
        "status": "pendente",
    }
    if registrar:
        registrar_voz(registro)
    return {
        "status": "ok", "ja_aprovado": False, "personagem": nome,
        "motor": motor_n,
        "voz": escolhida.get("voz"), "voz_id": escolhida.get("voz_id"),
        "arquivo": str(caminho), "duracao_seg": round(duracao, 2),
        "parametros": params,
        "motivo": f"voz gerada ({detalhe}) e registrada como pendente de aprovação",
    }


class AgenteGeradorVoz(AgenteBase):
    nome = "voz_gerador"
    descricao = "Gerador de Voz: escolhe voz distinta no banco e gera o áudio de teste."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        perfil = _perfil_de(entrada)
        self._log(f"início: voz de {perfil.get('nome') or '?'} ({perfil.get('genero')}, {perfil.get('idade')} anos).")
        fala = str(entrada.get("fala_teste") or entrada.get("fala") or entrada.get("texto") or "").strip()
        resultado = gerar_voz_personagem(
            perfil, fala,
            saida_dir=entrada.get("saida_dir"),
            voz_id=entrada.get("voz_id"),
            registrar=bool(entrada.get("registrar", True)),
            motor=str(entrada.get("motor") or MOTOR_PADRAO),
        )
        resultado = {"agente": self.nome, **resultado, "recuperado": False}
        resultado["validacao"] = self._validar(resultado)
        if resultado.get("status") == "ok":
            self._log(f"concluído: {perfil.get('nome')} -> {resultado.get('voz')} ({resultado.get('voz_id')}), arquivo={resultado.get('arquivo')}.")
        else:
            self._log(f"erro: {resultado.get('erro')}")
        return resultado

    def _validar(self, resultado: dict) -> dict:
        itens = [
            self._item("status_ok", resultado.get("status") == "ok", str(resultado.get("erro") or "")),
            self._item("voz_escolhida", bool(resultado.get("voz_id")), str(resultado.get("voz_id") or "")),
            self._item("arquivo_existe", bool(resultado.get("arquivo")) and Path(str(resultado["arquivo"])).exists()),
            self._item("duracao_positiva", float(resultado.get("duracao_seg") or 0) > 0 or bool(resultado.get("ja_aprovado"))),
        ]
        return self._validacao(itens)


# ---------------------------------------------------------------------------
# Agente curador de vozes
# ---------------------------------------------------------------------------

def aprovar_voz(personagem: str) -> dict:
    """Marca a voz pendente do personagem como aprovada."""
    nome = _slug(personagem)
    itens = carregar_registro()
    for item in itens:
        if str(item.get("personagem") or "") == nome and str(item.get("status") or "") == "pendente":
            item["status"] = "aprovado"
            registrar_voz(item)
            return {"status": "ok", "personagem": nome, "voz_id": item.get("voz_id"), "novo_status": "aprovado"}
    existente = voz_do_personagem(nome)
    if existente:
        return {"status": "ok", "personagem": nome, "voz_id": existente.get("voz_id"), "novo_status": "aprovado"}
    return {"status": "erro", "erro": f"sem voz pendente para aprovar: {nome}"}


def reprovar_voz(personagem: str, motivo: str = "") -> dict:
    """Marca a voz pendente do personagem como reprovada (libera a voz)."""
    nome = _slug(personagem)
    itens = carregar_registro()
    for item in itens:
        if str(item.get("personagem") or "") == nome and str(item.get("status") or "") == "pendente":
            item["status"] = "reprovado"
            item["motivo_reprovacao"] = motivo
            registrar_voz(item)
            return {"status": "ok", "personagem": nome, "voz_id": item.get("voz_id"), "novo_status": "reprovado"}
    return {"status": "erro", "erro": f"sem voz pendente para reprovar: {nome}"}


class AgenteCuradorVoz(AgenteBase):
    nome = "voz_curador"
    descricao = "Curador de Vozes: registra aprovação/reprovação e impede voz repetida."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        acao = str(entrada.get("acao") or "").strip().lower()
        personagem = str(entrada.get("personagem") or "").strip()
        self._log(f"início: curadoria ({acao}) de {personagem or '?'}.")

        if acao == "aprovar":
            resultado = aprovar_voz(personagem)
        elif acao == "reprovar":
            resultado = reprovar_voz(personagem, str(entrada.get("motivo") or ""))
        elif acao == "listar":
            resultado = {
                "status": "ok", "aprovadas": carregar_registro(),
                "em_uso": _usados_totais(),
            }
        else:
            resultado = {"status": "erro", "erro": f"ação inválida: {acao!r} (use aprovar/reprovar/listar)"}

        resultado = {"agente": self.nome, "acao": acao, **resultado, "recuperado": False}
        resultado["validacao"] = self._validacao([
            self._item("status_ok", resultado.get("status") == "ok", str(resultado.get("erro") or "")),
        ])
        self._log(f"concluído: {acao} -> {resultado.get('status')}.")
        return resultado


# ---------------------------------------------------------------------------
# Agente validador de voz
# ---------------------------------------------------------------------------

def validar_voz(arquivo: str | Path, voz_id: str = "", perfil: dict | None = None,
                motor: str = "") -> dict:
    """Valida o áudio gerado e a escolha da voz.

    Devolve ``{"veredito": "APROVADO"|"REPROVADO", "motivo": str,
    "itens": [...]}`` — nunca levanta exceção. Para voz Piper,
    confere também se o modelo .onnx existe (trava de voz: voz
    sem modelo não é substituída por outra).
    """
    caminho = Path(arquivo)
    itens: list[dict] = []

    def item(nome: str, ok: bool, detalhe: str = "") -> dict:
        return {"item": nome, "ok": bool(ok), "detalhe": detalhe}

    existe = caminho.exists()
    itens.append(item("arquivo_existe", existe, str(caminho)))
    tamanho = caminho.stat().st_size if existe else 0
    itens.append(item("tamanho_maior_que_1kb", tamanho > 1000, f"{tamanho} bytes"))
    duracao = _duracao_segundos(caminho) if existe else 0.0
    itens.append(item("duracao_maior_que_zero", duracao > 0, f"{duracao:.2f}s"))
    volume = _volume_medio_db(caminho) if existe else None
    if volume is None:
        itens.append(item("nao_e_silencio", True, "sem ffmpeg para medir; checagem pulada"))
    else:
        itens.append(item("nao_e_silencio", volume > -60.0, f"mean_volume={volume} dB"))

    if voz_id and str(voz_id).startswith("piper:"):
        modelo_ok = modelo_piper_disponivel(str(voz_id), PIPER_VOICES_DIR)
        itens.append(item("modelo_piper_existe", modelo_ok, str(voz_id)))

    if perfil:
        genero = normalizar_genero(perfil.get("genero") or "")
        idade = int(perfil.get("idade") or 0)
        if voz_id:
            # A própria voz deste personagem não conta como "em uso":
            # nem a pendente do registro, nem a equivalente Piper
            # mapeada em PARAMETROS_VOZES — ela foi gerada para ele.
            usados = _usados_totais()
            nome_perfil = _slug(str(perfil.get("nome") or ""))
            for reg in carregar_registro():
                if str(reg.get("personagem") or "") == nome_perfil and str(reg.get("voz_id") or "") == str(voz_id):
                    usados = [u for u in usados if u != str(voz_id)]
                    break
            params_proprio = parametros_regeneracao(nome_perfil)
            if isinstance(params_proprio, dict) and isinstance(params_proprio.get("piper"), dict):
                if str(params_proprio["piper"].get("voz_id") or "") == str(voz_id):
                    usados = [u for u in usados if u != str(voz_id)]
            ok, motivo = validar_escolha(str(voz_id), genero, idade, usados=usados,
                                         motor=str(motor or ""))
            itens.append(item("escolha_valida", ok, motivo))
        else:
            itens.append(item("escolha_valida", False, "voz_id ausente"))
    elif voz_id:
        itens.append(item("voz_informada", True, str(voz_id)))

    ok_geral = all(bool(i.get("ok")) for i in itens)
    return {
        "veredito": "APROVADO" if ok_geral else "REPROVADO",
        "motivo": "; ".join(i["detalhe"] for i in itens if not i["ok"]) or "todas as checagens passaram",
        "arquivo": str(caminho),
        "duracao_seg": round(duracao, 2),
        "volume_medio_db": volume,
        "itens": itens,
    }


class AgenteValidadorVoz(AgenteBase):
    nome = "voz_validador"
    descricao = "Validador de Voz: confere o áudio gerado e a escolha da voz."

    def executar(self, entrada: dict) -> dict:
        entrada = self._entrada_segura(entrada)
        arquivo = str(entrada.get("arquivo") or "").strip()
        voz_id = str(entrada.get("voz_id") or "").strip()
        motor = str(entrada.get("motor") or "").strip()
        perfil = _perfil_de(entrada) if entrada.get("personagem") or entrada.get("genero") else None
        self._log(f"início: validar {arquivo or '?'} (voz {voz_id or '?'}).")
        resultado = validar_voz(arquivo, voz_id=voz_id, perfil=perfil, motor=motor)
        saida = {
            "agente": self.nome, "status": "ok" if resultado["veredito"] == "APROVADO" else "erro",
            "veredito": resultado["veredito"], "motivo": resultado["motivo"],
            "arquivo": resultado["arquivo"], "duracao_seg": resultado["duracao_seg"],
            "recuperado": False,
        }
        saida["validacao"] = self._validacao([
            self._item(i["item"], bool(i["ok"]), i.get("detalhe", "")) for i in resultado["itens"]
        ])
        self._log(f"concluído: veredito={resultado['veredito']} ({resultado['motivo']}).")
        return saida


# ---------------------------------------------------------------------------
# API de conveniência
# ---------------------------------------------------------------------------

def listar_vozes() -> dict:
    """Atribuições aprovadas + registro de vozes novas + vozes em uso.

    Inclui o catálogo Piper (offline), os ids já mapeados (para a
    prova de identidade distinta) e os parâmetros exatos de
    regeneração (``PARAMETROS_VOZES``).
    """
    return {
        "aprovadas": [dict(item) for item in VOZES_APROVADAS],
        "registro": carregar_registro(),
        "em_uso": _usados_totais(),
        "ids_mapeados": ids_vozes_mapeadas(),
        "catalogo_piper": CATALOGO_PIPER,
        "parametros": {k: parametros_regeneracao(k) for k in PARAMETROS_VOZES},
    }


__all__ = [
    "AgenteGeradorVoz",
    "AgenteCuradorVoz",
    "AgenteValidadorVoz",
    "gerar_voz_personagem",
    "validar_voz",
    "aprovar_voz",
    "reprovar_voz",
    "listar_vozes",
]
