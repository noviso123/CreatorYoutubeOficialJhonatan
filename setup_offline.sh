#!/usr/bin/env bash
# ==============================================================================
# CreatorYoutube — instalação OFFLINE (Linux / VM)
# ==============================================================================
# Prepara um clone novo do repositório para rodar sozinho, sem o assistente:
#   1. cria o venv .venv (Python 3.12) e instala requirements.txt
#   2. verifica o FFmpeg
#   3. baixa as 7 vozes Piper pt-BR (423 MB, UMA vez com internet)
#   4. roda o teste de fumaça do projeto
#
# Uso:
#   bash setup_offline.sh [--skip-voices] [--with-kokoro] [--skip-node]
#                         [--skip-rhubarb] [--check-only]
#
#   --skip-voices   pula o download das vozes Piper (usa as que já existem)
#   --with-kokoro   instala também o Kokoro (voz offline alternativa, +~2 GB
#                   de venv e +310 MB de modelo; o padrão é só o Piper)
#   --skip-node     pula o `npm ci` (publicação no YouTube via Node)
#   --skip-rhubarb  pula o download do Rhubarb Lip Sync (~87 MB)
#   --check-only    só verifica o que já está instalado, sem instalar nada
#
# Depois de instalado, TUDO roda offline, exceto:
#   - publicar no YouTube (precisa de internet + credentials/)
#   - radar de temas / download de materiais (internet, opcional)
#   - edge-tts (nuvem, só demonstração; nunca é fallback do Piper)
#
# O que NÃO vem no git e precisa ser restaurado do backup do usuário:
#   credentials/  (OAuth do YouTube + tokens dos 5 canais — NUNCA vai ao GitHub)
#   Copie a pasta credentials/ do backup para a raiz do repositório.
#
# Regras do projeto: nada de IA local/Ollama, nada de API com chave externa.
# ==============================================================================
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_DIR"

SKIP_VOICES=0; WITH_KOKORO=0; SKIP_NODE=0; SKIP_RHUBARB=0; CHECK_ONLY=0
for arg in "$@"; do
    case "$arg" in
        --skip-voices)  SKIP_VOICES=1 ;;
        --with-kokoro)  WITH_KOKORO=1 ;;
        --skip-node)    SKIP_NODE=1 ;;
        --skip-rhubarb) SKIP_RHUBARB=1 ;;
        --check-only)   CHECK_ONLY=1 ;;
        *) echo "[setup] argumento desconhecido: $arg" >&2; exit 2 ;;
    esac
done

VOZES_DIR="${PIPER_VOICES_DIR:-$HOME/workspace/piper-voices/pt_BR}"
VENV="$REPO_DIR/.venv"
PY="$VENV/bin/python"
PIP="$VENV/bin/pip"

ok()   { echo "[setup] OK: $*"; }
aviso(){ echo "[setup] AVISO: $*" >&2; }
falha(){ echo "[setup] ERRO: $*" >&2; exit 1; }

# ---------------------------------------------------------------- 1. Python --
echo "[setup] == 1. Python =="
command -v python3 >/dev/null || falha "python3 não encontrado. Instale o Python 3.12 (https://www.python.org/downloads/)."
PY_VER="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
[ "$PY_VER" = "3.12" ] || aviso "Python $PY_VER detectado; o projeto foi validado com Python 3.12."
ok "Python $(python3 --version 2>&1 | cut -d' ' -f2)"

# ---------------------------------------------------------------- 2. FFmpeg --
echo "[setup] == 2. FFmpeg =="
if command -v ffmpeg >/dev/null; then
    ok "FFmpeg do sistema: $(ffmpeg -version 2>/dev/null | head -1)"
else
    aviso "FFmpeg NÃO encontrado no PATH. Instale (ex.: sudo apt install ffmpeg)."
    aviso "O projeto continua com o FFmpeg embutido do imageio-ffmpeg, mas o FFmpeg do sistema é o recomendado."
fi

# ------------------------------------------------------------------ 3. venv --
echo "[setup] == 3. Ambiente virtual e requirements =="
if [ "$CHECK_ONLY" = 1 ]; then
    [ -x "$PY" ] && ok "venv .venv existe ($("$PY" --version 2>&1))" || aviso "venv .venv NÃO existe — rode sem --check-only para criar."
else
    if [ ! -x "$PY" ]; then
        python3 -m venv "$VENV" || falha "não consegui criar o venv (falta python3-venv? sudo apt install python3.12-venv)."
        ok "venv criado em $VENV"
    else
        ok "venv já existe em $VENV"
    fi
    "$PY" -m pip install --upgrade pip
    "$PIP" install -r requirements.txt
    ok "requirements.txt instalado"
    if [ "$WITH_KOKORO" = 1 ]; then
        "$PY" -m pip install torch --index-url https://download.pytorch.org/whl/cpu
        "$PY" -m pip install -r requirements-kokoro.txt
        ok "Kokoro instalado (torch SOMENTE-CPU)"
    fi
fi

# ------------------------------------------------------- 4. Vozes Piper -----
# 7 vozes pt-BR, ~63 MB cada (.onnx) + ~6 KB (.onnx.json). Total: 423 MB.
# Fontes (Hugging Face, download único; depois é 100% offline):
#   cadu/jeff/faber/edresson: rhasspy/piper-voices (oficial, MIT)
#   sage:  srxz/sage-voice-pt-br (arquivo original pt_BR-sage_13364-medium.onnx)
#   dii:   Phoonnx/pipertts_pt-BR_dii (arquivo original dii_pt-BR.onnx)
#   miro:  TarcisoAmorim/piper-pt_BR-miro-high (model.onnx + config.json,
#          que vira o pt_BR-miro-high.onnx.json — conteúdo idêntico, 7178 bytes)
baixar_voz() { # baixar_voz <pasta> <url_onnx> <url_json> <nome_onnx> <nome_json>
    local pasta="$1" url_onnx="$2" url_json="$3" nome_onnx="$4" nome_json="$5"
    local dir="$VOZES_DIR/$pasta"
    mkdir -p "$dir"
    if [ -s "$dir/$nome_onnx" ] && [ -s "$dir/$nome_json" ]; then
        ok "voz $pasta já baixada ($(du -h "$dir/$nome_onnx" | cut -f1))"
        return 0
    fi
    echo "[setup] baixando voz $pasta (~63 MB)..."
    curl -fL -C - -o "$dir/$nome_onnx.tmp" "$url_onnx" \
        || falha "falhou o download de $url_onnx"
    curl -fL -o "$dir/$nome_json.tmp" "$url_json" \
        || falha "falhou o download de $url_json"
    mv "$dir/$nome_onnx.tmp" "$dir/$nome_onnx"
    mv "$dir/$nome_json.tmp" "$dir/$nome_json"
    ok "voz $pasta pronta"
}

echo "[setup] == 4. Vozes Piper ($VOZES_DIR) =="
if [ "$SKIP_VOICES" = 1 ]; then
    aviso "download de vozes pulado (--skip-voices)."
else
    command -v curl >/dev/null || falha "curl não encontrado (sudo apt install curl)."
    RH="https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR"
    baixar_voz cadu-medium     "$RH/cadu/medium/pt_BR-cadu-medium.onnx"         "$RH/cadu/medium/pt_BR-cadu-medium.onnx.json"         pt_BR-cadu-medium.onnx     pt_BR-cadu-medium.onnx.json
    baixar_voz jeff-medium     "$RH/jeff/medium/pt_BR-jeff-medium.onnx"         "$RH/jeff/medium/pt_BR-jeff-medium.onnx.json"         pt_BR-jeff-medium.onnx     pt_BR-jeff-medium.onnx.json
    baixar_voz faber-medium    "$RH/faber/medium/pt_BR-faber-medium.onnx"       "$RH/faber/medium/pt_BR-faber-medium.onnx.json"       pt_BR-faber-medium.onnx    pt_BR-faber-medium.onnx.json
    baixar_voz edresson-low    "$RH/edresson/low/pt_BR-edresson-low.onnx"       "$RH/edresson/low/pt_BR-edresson-low.onnx.json"       pt_BR-edresson-low.onnx    pt_BR-edresson-low.onnx.json
    baixar_voz sage-medium     "https://huggingface.co/srxz/sage-voice-pt-br/resolve/main/pt_BR-sage_13364-medium.onnx"      "https://huggingface.co/srxz/sage-voice-pt-br/resolve/main/pt_BR-sage_13364-medium.onnx.json"      pt_BR-sage-medium.onnx pt_BR-sage-medium.onnx.json
    baixar_voz dii-medium      "https://huggingface.co/Phoonnx/pipertts_pt-BR_dii/resolve/main/dii_pt-BR.onnx"                "https://huggingface.co/Phoonnx/pipertts_pt-BR_dii/resolve/main/dii_pt-BR.onnx.json"                pt_BR-dii-medium.onnx  pt_BR-dii-medium.onnx.json
    baixar_voz miro-high       "https://huggingface.co/TarcisoAmorim/piper-pt_BR-miro-high/resolve/main/model.onnx"           "https://huggingface.co/TarcisoAmorim/piper-pt_BR-miro-high/resolve/main/config.json"           pt_BR-miro-high.onnx   pt_BR-miro-high.onnx.json
    ok "vozes Piper: $(du -sh "$VOZES_DIR" 2>/dev/null | cut -f1) em $VOZES_DIR"
fi

# ------------------------------------------------------------- 5. Rhubarb ----
echo "[setup] == 5. Rhubarb Lip Sync (opcional, ~87 MB) =="
if [ "$SKIP_RHUBARB" = 1 ]; then
    aviso "Rhubarb pulado (--skip-rhubarb). Rode depois: python tools/rhubarb/baixar_rhubarb.py"
elif [ -x "$PY" ]; then
    "$PY" tools/rhubarb/baixar_rhubarb.py || aviso "não consegui baixar o Rhubarb (precisa de internet; o lip-sync fica indisponível até baixar)."
else
    aviso "sem venv, Rhubarb não foi baixado."
fi

# ------------------------------------------------------------------ 6. Node --
echo "[setup] == 6. Node.js (só para publicar no YouTube) =="
if [ "$SKIP_NODE" = 1 ]; then
    aviso "Node pulado (--skip-node)."
elif command -v node >/dev/null && command -v npm >/dev/null; then
    ok "Node $(node --version), npm $(npm --version) (requerido: Node >= 18)"
    [ "$CHECK_ONLY" = 0 ] && npm ci --no-audit --no-fund && ok "dependências Node instaladas (express, googleapis)"
else
    aviso "Node.js NÃO encontrado — a publicação no YouTube (node conectar_youtube.js) fica indisponível."
    aviso "Instale o Node >= 18 (https://nodejs.org) e rode: npm ci"
fi

# ------------------------------------------------------- 7. Teste de fumaça --
echo "[setup] == 7. Verificação final =="
if [ ! -x "$PY" ]; then
    if [ "$CHECK_ONLY" = 1 ]; then
        aviso "sem venv, teste de fumaça pulado (--check-only)."
        echo
        echo "[setup] VERIFICAÇÃO (--check-only) CONCLUÍDA."
        exit 0
    fi
    falha "venv não existe; rode sem --check-only."
fi
"$PY" -m robots.agentes.teste_fumaca || falha "teste de fumaça falhou."
ok "teste de fumaça passou (pipeline determinístico, sem API, sem IA)"

PIPER_BIN="$VENV/bin/piper"
VOZ_TESTE="$VOZES_DIR/sage-medium/pt_BR-sage-medium.onnx"
if [ -x "$PIPER_BIN" ] && [ -s "$VOZ_TESTE" ]; then
    echo "Teste de voz Piper." | "$PIPER_BIN" --model "$VOZ_TESTE" --output_file /tmp/teste-piper.wav \
        && [ -s /tmp/teste-piper.wav ] && ok "Piper sintetizou áudio de teste (/tmp/teste-piper.wav)" \
        || aviso "Piper não sintetizou o áudio de teste."
else
    aviso "teste de voz Piper pulado (sem piper CLI ou sem a voz sage-medium)."
fi

# ------------------------------------------------------------- 8. Credenciais -
echo "[setup] == 8. Credenciais (restaurar do backup) =="
if [ -d "$REPO_DIR/credentials" ] && [ -n "$(ls -A "$REPO_DIR/credentials" 2>/dev/null)" ]; then
    ok "pasta credentials/ presente ($(ls "$REPO_DIR/credentials" | wc -l) arquivo(s))."
else
    aviso "credentials/ VAZIA ou ausente — copie a pasta credentials/ do seu backup para $REPO_DIR/credentials"
    aviso "Sem ela não dá para conectar/publicar no YouTube. Ela NUNCA vai ao GitHub (.gitignore)."
fi

echo
echo "[setup] INSTALAÇÃO CONCLUÍDA."
echo "[setup] Para usar: source .venv/bin/activate"
echo "[setup] Vozes em: $VOZES_DIR (PIPER_VOICES_DIR — já é o padrão de robots/agentes/voz.py)"
echo "[setup] O CLI piper está no venv ativo; rode sempre com o venv ativado."
