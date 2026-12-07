@echo off
REM ==============================================================================
REM  CreatorYoutube — instalação OFFLINE (Windows / notebook)
REM ==============================================================================
REM  Prepara um clone novo do repositório para rodar sozinho, sem o assistente:
REM    1. cria o venv .venv (Python 3.12) e instala requirements.txt
REM    2. verifica o FFmpeg
REM    3. baixa as 7 vozes Piper pt-BR (423 MB, UMA vez com internet)
REM    4. roda o teste de fumaça do projeto
REM
REM  Como rodar: duplo clique neste arquivo, ou no terminal, na pasta do repo:
REM    setup_offline.bat
REM
REM  Argumentos opcionais (na linha de comando):
REM    skip-voices   pula o download das vozes Piper (usa as que já existem)
REM    kokoro        instala também o Kokoro (voz offline alternativa, +~2 GB
REM                  de venv e +310 MB de modelo; o padrão é só o Piper)
REM    skip-node     pula o `npm ci` (publicação no YouTube via Node)
REM    skip-rhubarb  pula o download do Rhubarb Lip Sync (~87 MB)
REM    check-only    só verifica o que já está instalado, sem instalar nada
REM
REM  Depois de instalado, TUDO roda offline, exceto:
REM    - publicar no YouTube (precisa de internet + credentials/)
REM    - radar de temas / download de materiais (internet, opcional)
REM    - edge-tts (nuvem, só demonstração; nunca é fallback do Piper)
REM
REM  O que NÃO vem no git e precisa ser restaurado do backup do usuário:
REM    credentials\  (OAuth do YouTube + tokens dos 5 canais — NUNCA vai ao GitHub)
REM    Copie a pasta credentials\ do backup para a raiz do repositório.
REM
REM  Regras do projeto: nada de IA local/Ollama, nada de API com chave externa.
REM  ATENÇÃO: este .bat NÃO foi testado em Windows (foi revisado só por leitura
REM  nesta VM Linux). Se algum passo falhar, anote a mensagem e rode o passo
REM  manualmente conforme as instruções impressas na tela.
REM ==============================================================================
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "SKIP_VOICES=0"
set "WITH_KOKORO=0"
set "SKIP_NODE=0"
set "SKIP_RHUBARB=0"
set "CHECK_ONLY=0"
for %%A in (%*) do (
    if /i "%%A"=="skip-voices"  set "SKIP_VOICES=1"
    if /i "%%A"=="kokoro"       set "WITH_KOKORO=1"
    if /i "%%A"=="skip-node"    set "SKIP_NODE=1"
    if /i "%%A"=="skip-rhubarb" set "SKIP_RHUBARB=1"
    if /i "%%A"=="check-only"   set "CHECK_ONLY=1"
)

set "VOZES_DIR=%USERPROFILE%\workspace\piper-voices\pt_BR"
set "VENV=%CD%\.venv"
set "PY=%VENV%\Scripts\python.exe"
set "PIPER_EXE=%VENV%\Scripts\piper.exe"

echo [setup] == 1. Python ==
where python >nul 2>&1
if errorlevel 1 (
    echo [setup] ERRO: Python não encontrado no PATH. Instale o Python 3.12 em https://www.python.org/downloads/
    echo [setup] Na instalação, marque "Add python.exe to PATH".
    goto :fim_com_erro
)
for /f "tokens=2 delims= " %%V in ('python --version 2^>^&1') do set "PYVER=%%V"
echo [setup] OK: Python %PYVER% (validado com 3.12; se for 3.13+, pode haver incompatibilidade com algum pacote)
echo %PYVER% | findstr /b "3.12" >nul || echo [setup] AVISO: versão diferente de 3.12 — o projeto foi validado com Python 3.12.

echo [setup] == 2. FFmpeg ==
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo [setup] AVISO: FFmpeg NÃO encontrado no PATH. Instale com: winget install Gyan.FFmpeg
    echo [setup] AVISO: o projeto continua com o FFmpeg embutido do imageio-ffmpeg, mas o FFmpeg do sistema é o recomendado.
    echo [setup] AVISO: depois de instalar, feche e reabra o terminal.
) else (
    echo [setup] OK: FFmpeg encontrado.
)

echo [setup] == 3. Ambiente virtual e requirements ==
if "%CHECK_ONLY%"=="1" (
    if exist "%PY%" (
        echo [setup] OK: venv .venv existe.
    ) else (
        echo [setup] AVISO: venv .venv NÃO existe — rode sem check-only para criar.
    )
) else (
    if not exist "%PY%" (
        python -m venv "%VENV%" || goto :fim_com_erro
        echo [setup] OK: venv criado em %VENV%
    ) else (
        echo [setup] OK: venv já existe em %VENV%
    )
    "%PY%" -m pip install --upgrade pip || goto :fim_com_erro
    "%PY%" -m pip install -r requirements.txt || goto :fim_com_erro
    echo [setup] OK: requirements.txt instalado.
    if "%WITH_KOKORO%"=="1" (
        "%PY%" -m pip install torch --index-url https://download.pytorch.org/whl/cpu || goto :fim_com_erro
        "%PY%" -m pip install -r requirements-kokoro.txt || goto :fim_com_erro
        echo [setup] OK: Kokoro instalado (torch SOMENTE-CPU).
    )
)

echo [setup] == 4. Vozes Piper (%VOZES_DIR%) ==
REM  7 vozes pt-BR, ~63 MB cada (.onnx) + ~6 KB (.onnx.json). Total: 423 MB.
REM  Fontes (Hugging Face, download único; depois é 100%% offline):
REM    cadu/jeff/faber/edresson: rhasspy/piper-voices (oficial, MIT)
REM    sage:  srxz/sage-voice-pt-br (arquivo original pt_BR-sage_13364-medium.onnx)
REM    dii:   Phoonnx/pipertts_pt-BR_dii (arquivo original dii_pt-BR.onnx)
REM    miro:  TarcisoAmorim/piper-pt_BR-miro-high (model.onnx + config.json,
REM           que vira o pt_BR-miro-high.onnx.json — conteúdo idêntico, 7178 bytes)
if "%SKIP_VOICES%"=="1" (
    echo [setup] AVISO: download de vozes pulado (skip-voices).
) else (
    where curl >nul 2>&1
    if errorlevel 1 (
        echo [setup] ERRO: curl.exe não encontrado (Windows 10 1803+ já traz o curl). Atualize o Windows.
        goto :fim_com_erro
    )
    set "RH=https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR"
    call :baixar_voz cadu-medium     "!RH!/cadu/medium/pt_BR-cadu-medium.onnx"     "!RH!/cadu/medium/pt_BR-cadu-medium.onnx.json"     pt_BR-cadu-medium.onnx     pt_BR-cadu-medium.onnx.json
    call :baixar_voz jeff-medium     "!RH!/jeff/medium/pt_BR-jeff-medium.onnx"     "!RH!/jeff/medium/pt_BR-jeff-medium.onnx.json"     pt_BR-jeff-medium.onnx     pt_BR-jeff-medium.onnx.json
    call :baixar_voz faber-medium    "!RH!/faber/medium/pt_BR-faber-medium.onnx"   "!RH!/faber/medium/pt_BR-faber-medium.onnx.json"   pt_BR-faber-medium.onnx    pt_BR-faber-medium.onnx.json
    call :baixar_voz edresson-low    "!RH!/edresson/low/pt_BR-edresson-low.onnx"   "!RH!/edresson/low/pt_BR-edresson-low.onnx.json"   pt_BR-edresson-low.onnx    pt_BR-edresson-low.onnx.json
    call :baixar_voz sage-medium     "https://huggingface.co/srxz/sage-voice-pt-br/resolve/main/pt_BR-sage_13364-medium.onnx"  "https://huggingface.co/srxz/sage-voice-pt-br/resolve/main/pt_BR-sage_13364-medium.onnx.json"  pt_BR-sage-medium.onnx  pt_BR-sage-medium.onnx.json
    call :baixar_voz dii-medium      "https://huggingface.co/Phoonnx/pipertts_pt-BR_dii/resolve/main/dii_pt-BR.onnx"            "https://huggingface.co/Phoonnx/pipertts_pt-BR_dii/resolve/main/dii_pt-BR.onnx.json"            pt_BR-dii-medium.onnx   pt_BR-dii-medium.onnx.json
    call :baixar_voz miro-high       "https://huggingface.co/TarcisoAmorim/piper-pt_BR-miro-high/resolve/main/model.onnx"       "https://huggingface.co/TarcisoAmorim/piper-pt_BR-miro-high/resolve/main/config.json"       pt_BR-miro-high.onnx    pt_BR-miro-high.onnx.json
    if errorlevel 1 goto :fim_com_erro
    echo [setup] OK: vozes Piper em %VOZES_DIR%
    REM  Grava as variáveis para os próximos terminais (o robots/agentes/voz.py
    REM  lê PIPER_VOICES_DIR e PIPER_CLI do ambiente; sem isso ele procura o
    REM  caminho da VM Linux e cai no `piper` do PATH, que só existe com o venv ativo).
    setx PIPER_VOICES_DIR "%VOZES_DIR%" >nul
    setx PIPER_CLI "%PIPER_EXE%" >nul
    set "PIPER_VOICES_DIR=%VOZES_DIR%"
    set "PIPER_CLI=%PIPER_EXE%"
    echo [setup] OK: variáveis PIPER_VOICES_DIR e PIPER_CLI gravadas (valem para os próximos terminais).
)

echo [setup] == 5. Rhubarb Lip Sync (opcional, ~87 MB) ==
if "%SKIP_RHUBARB%"=="1" (
    echo [setup] AVISO: Rhubarb pulado (skip-rhubarb). Rode depois: python tools\rhubarb\baixar_rhubarb.py
) else if exist "%PY%" (
    "%PY%" tools\rhubarb\baixar_rhubarb.py
    if errorlevel 1 echo [setup] AVISO: não consegui baixar o Rhubarb (precisa de internet; o lip-sync fica indisponível até baixar).
) else (
    echo [setup] AVISO: sem venv, Rhubarb não foi baixado.
)

echo [setup] == 6. Node.js (só para publicar no YouTube) ==
if "%SKIP_NODE%"=="1" (
    echo [setup] AVISO: Node pulado (skip-node).
) else (
    where node >nul 2>&1
    if errorlevel 1 (
        echo [setup] AVISO: Node.js NÃO encontrado — a publicação no YouTube (node conectar_youtube.js) fica indisponível.
        echo [setup] AVISO: instale o Node ^>= 18 em https://nodejs.org e rode: npm ci
    ) else (
        echo [setup] OK: Node encontrado.
        if "%CHECK_ONLY%"=="0" (
            call npm ci --no-audit --no-fund || goto :fim_com_erro
            echo [setup] OK: dependências Node instaladas (express, googleapis).
        )
    )
)

echo [setup] == 7. Verificação final ==
if not exist "%PY%" (
    echo [setup] ERRO: venv não existe; rode sem check-only.
    goto :fim_com_erro
)
"%PY%" -m robots.agentes.teste_fumaca || goto :fim_com_erro
echo [setup] OK: teste de fumaça passou (pipeline determinístico, sem API, sem IA).

set "VOZ_TESTE=%VOZES_DIR%\sage-medium\pt_BR-sage-medium.onnx"
if exist "%PIPER_EXE%" if exist "%VOZ_TESTE%" (
    echo Teste de voz Piper. | "%PIPER_EXE%" --model "%VOZ_TESTE%" --output_file "%TEMP%\teste-piper.wav"
    if exist "%TEMP%\teste-piper.wav" (
        echo [setup] OK: Piper sintetizou áudio de teste (%TEMP%\teste-piper.wav).
    ) else (
        echo [setup] AVISO: Piper não sintetizou o áudio de teste.
    )
) else (
    echo [setup] AVISO: teste de voz Piper pulado (sem piper CLI ou sem a voz sage-medium).
)

echo [setup] == 8. Credenciais (restaurar do backup) ==
if exist "credentials\google-youtube.json" (
    echo [setup] OK: credentials\ presente.
) else (
    echo [setup] AVISO: credentials\ VAZIA ou ausente — copie a pasta credentials\ do seu backup para %CD%\credentials
    echo [setup] AVISO: sem ela não dá para conectar/publicar no YouTube. Ela NUNCA vai ao GitHub (.gitignore).
)

echo.
echo [setup] INSTALAÇÃO CONCLUÍDA.
echo [setup] Para usar: .venv\Scripts\activate
echo [setup] Vozes em: %VOZES_DIR%
goto :fim

:baixar_voz
REM  :baixar_voz <pasta> <url_onnx> <url_json> <nome_onnx> <nome_json>
set "PASTA=%~1"
set "URL_ONNX=%~2"
set "URL_JSON=%~3"
set "NOME_ONNX=%~4"
set "NOME_JSON=%~5"
set "DIR_VOZ=%VOZES_DIR%\%PASTA%"
if not exist "%DIR_VOZ%" mkdir "%DIR_VOZ%"
if exist "%DIR_VOZ%\%NOME_ONNX%" if exist "%DIR_VOZ%\%NOME_JSON%" (
    echo [setup] OK: voz %PASTA% já baixada.
    exit /b 0
)
echo [setup] baixando voz %PASTA% (~63 MB)...
curl.exe -fL -C - -o "%DIR_VOZ%\%NOME_ONNX%.tmp" "%URL_ONNX%" || (
    echo [setup] ERRO: falhou o download de %URL_ONNX%
    goto :fim_com_erro
)
curl.exe -fL -o "%DIR_VOZ%\%NOME_JSON%.tmp" "%URL_JSON%" || (
    echo [setup] ERRO: falhou o download de %URL_JSON%
    goto :fim_com_erro
)
move /y "%DIR_VOZ%\%NOME_ONNX%.tmp" "%DIR_VOZ%\%NOME_ONNX%" >nul
move /y "%DIR_VOZ%\%NOME_JSON%.tmp" "%DIR_VOZ%\%NOME_JSON%" >nul
echo [setup] OK: voz %PASTA% pronta.
exit /b 0

:fim_com_erro
echo.
echo [setup] INSTALAÇÃO INTERROMPIDA COM ERRO — veja a mensagem acima.
pause
exit /b 1

:fim
echo.
pause
exit /b 0
