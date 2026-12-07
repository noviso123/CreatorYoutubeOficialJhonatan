#!/usr/bin/env python3
"""Clonagem neural offline da voz Miles com XTTS-v2 (Coqui), CPU.

Diferente de robots/voz_miles.py (Piper + conversao por pitch/EQ), aqui a
identidade vem do embedding de locutor extraido dos audios aprovados da
Miles em content/voz-miles-dataset/ -- clonagem neural de verdade
(zero-shot), sem rede apos o download inicial do modelo, sem credenciais.

Uso:
    python3 robots/voz_miles_neural.py "Texto em portugues." saida.wav
    python3 robots/voz_miles_neural.py --lote lote.json
    python3 robots/voz_miles_neural.py --medir arquivo.wav
    python3 robots/voz_miles_neural.py --corrigir bruto.wav corrigido.wav

Correcao de F0 pos-sintese: o clone XTTS sai ~108 Hz vs Miles aprovada
~128 Hz (medido 07/12/2026: cache 108,1 Hz vs referencias 125-128 Hz,
autoavaliar_recriacao.analisar_audio). Por padrao aplica +2,9 semitons
(fator 1,182) com ffmpeg rubberband (tempo=1, formant=preserved,
pitchq=quality): sobe o pitch sem mudar a duracao e sem deslocar os
formantes. Configuravel: --semitons X / env VOZ_MILES_SEMITONS,
--formante preserved|shifted, --sem-correcao (= 0 semitons). Sem o
filtro rubberband no ffmpeg, cai p/ asetrate+aresample+atempo (mesma
duracao/F0, mas formantes deslocam junto). librosa nao e necessario.

Lote: JSON = [{"texto": "...", "saida": "seg0.wav"}, ...] (ou
{"segmentos": [...]}). O modelo XTTS e carregado UMA vez para todos os
segmentos sem cache; textos repetidos no mesmo lote sao sintetizados uma
vez so. Cache em content/voz-miles-cache/ em duas camadas, chave = hash de
(texto exato + conteudo das referencias + modelo/idioma [+ correcao de F0]):
o wav BRUTO do XTTS (chave legada, sem correcao) e o wav CORRIGIDO (chave
inclui semitons/formante/motor). Acerto do corrigido so copia; se so o
bruto existe (ex.: cache anterior a correcao), corrige a partir dele SEM
regenerar o XTTS; XTTS so roda se nem o bruto existir. Nada disso carrega
o modelo nem precisa do venv, exceto a sintese em si.

Se chamado com o Python do sistema e houver sintese a fazer, re-executa
sozinho no venv dedicado ~/workspace/.venv-clone-voz (torch CPU +
coqui-tts), onde o modelo roda. Receita que funcionou nesta VM
(07/12/2026): python3 -m venv no caminho acima; pip install
torch==2.8.0+cpu torchaudio==2.8.0+cpu --index-url
https://download.pytorch.org/whl/cpu; pip install coqui-tts==0.28.0 six
"transformers>=4.57,<5" (transformers 5.x quebra com torch 2.5; six falta
no pacote). Modelo XTTS-v2 baixa p/ ~/.cache/huggingface na 1a vez (~2,6GB
com cache); depois roda 100% offline. CPU nesta VM: ~4,5min p/ frase de
~12s (carga do modelo inclusa), RSS ~2,4-4,1GB.

Referencias padrao: wavs/voz-aprovada.wav (voz Miles aprovada, limpa) +
wavs/story1.wav + wavs/story6.wav (frases aprovadas/publicadas). O XTTS
aceita lista de speaker_wav e media o embedding.

Licenca: XTTS-v2 e CPML (Coqui Public Model License) -- uso nao-comercial.
Para monetizacao, confirmar licenca comercial com a Coqui ou trocar o motor.
Identidade final: so o usuario aprova ouvindo; nao declarar identica sem isso.
"""
import argparse
import hashlib
import subprocess
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parents[1]
DATASET = ROOT / "content/voz-miles-dataset"
CACHE_PADRAO = ROOT / "content/voz-miles-cache"
VENV_PY = WS / ".venv-clone-voz/bin/python"
REFERENCIAS_PADRAO = [
    DATASET / "wavs/voz-aprovada.wav",
    DATASET / "wavs/story1.wav",
    DATASET / "wavs/story6.wav",
]
MODELO = "tts_models/multilingual/multi-dataset/xtts_v2"
# +2,9 semitons: 108 Hz (clone) -> ~128 Hz (Miles aprovada). Ver docstring.
# None = adaptativo: mede o F0 do bruto e corrige p/ ~128 Hz (Miles
# aprovada). Correcao fixa +2,9 estourou em frases cujo bruto ja saia
# alto (medido 07/12/2026: stories 2-6/apresentacao F0 152-165 Hz).
SEMITONS_PADRAO = (float(os.environ["VOZ_MILES_SEMITONS"])
                   if "VOZ_MILES_SEMITONS" in os.environ else None)
F0_ALVO_HZ = 128.0
FORMANTE_PADRAO = "preserved"  # rubberband: nao desloca os formantes
_MOTOR_CORRECAO = "rubberband-ffmpeg-v1"  # entra na chave de cache


class _PrecisaVenv(RuntimeError):
    """Ha sintese a fazer e este Python nao e o do venv dedicado."""


def _no_venv():
    # nao usar resolve(): o python do venv e symlink p/ o do sistema
    return Path(sys.prefix) == VENV_PY.parent.parent


def _reexecutar_no_venv():
    """Re-executa este script no venv dedicado (se existir e nao estamos nele)."""
    if VENV_PY.exists() and not _no_venv():
        os.execv(str(VENV_PY), [str(VENV_PY), str(Path(__file__).resolve()), *sys.argv[1:]])


def _refs_validas(referencias):
    refs = [Path(p) for p in (referencias or REFERENCIAS_PADRAO) if Path(p).exists()]
    if not refs:
        raise FileNotFoundError(f"nenhuma referencia Miles em {DATASET}")
    return refs


def _correcao(semitons, formante):
    """Dict da correcao de F0, ou None se desativada (0 semitons)."""
    if formante not in ("preserved", "shifted"):
        raise ValueError(f"formante invalido: {formante!r} (preserved|shifted)")
    semitons = float(semitons)
    if not -12.0 <= semitons <= 12.0:
        raise ValueError(f"semitons fora de -12..12: {semitons}")
    if semitons == 0.0:
        return None
    return {"semitons": round(semitons, 4), "formante": formante,
            "motor": _MOTOR_CORRECAO}


def chave_cache(texto, referencias=None, semitons=2.9,
                formante=FORMANTE_PADRAO):
    """Hash de texto + referencias + modelo/idioma + correcao de F0.

    Com semitons=0 a chave e identica a legada (wav bruto do XTTS), o que
    permite reaproveitar cache antigo sem regenerar a sintese.
    """
    dados = {"modelo": MODELO, "idioma": "pt",
             "split_sentences": False, "texto": texto.strip()}
    correcao = _correcao(semitons, formante)
    if correcao:
        dados["correcao_f0"] = correcao
    h = hashlib.sha256()
    h.update(json.dumps(dados, ensure_ascii=False,
                        sort_keys=True).encode("utf-8"))
    for ref in _refs_validas(referencias):
        h.update(b"\0" + ref.name.encode("utf-8") + b"\0")
        h.update(hashlib.sha256(ref.read_bytes()).digest())
    return h.hexdigest()


def caminho_cache(texto, referencias=None, cache_dir=None,
                  semitons=2.9, formante=FORMANTE_PADRAO):
    chave = chave_cache(texto, referencias, semitons, formante)
    return Path(cache_dir or CACHE_PADRAO) / f"miles-{chave}.wav"


def corrigir_pitch(entrada, saida, semitons=2.9,
                   formante=FORMANTE_PADRAO):
    """Sobe/baixa o pitch sem mudar a duracao (ffmpeg, sem venv/librosa).

    Preferido: rubberband pitch=fator, tempo=1, formant=preserved.
    Fallback (ffmpeg sem rubberband): asetrate+aresample+atempo, que
    mantem duracao e F0 mas desloca os formantes junto.
    Retorna {"motor", "semitons", "fator", "formante"}.
    """
    entrada, saida = Path(entrada), Path(saida)
    correcao = _correcao(semitons, formante)
    saida.parent.mkdir(parents=True, exist_ok=True)
    if correcao is None:
        if entrada.resolve() != saida.resolve():
            shutil.copyfile(entrada, saida)
        return {"motor": "nenhum", "semitons": 0.0, "fator": 1.0,
                "formante": formante}
    fator = 2.0 ** (correcao["semitons"] / 12.0)
    tmp = saida.with_suffix(".tmp.wav")
    filtro_rb = (f"rubberband=pitch={fator:.6f}:tempo=1:"
                 f"formant={formante}:pitchq=quality")
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(entrada),
         "-af", filtro_rb, "-c:a", "pcm_s16le", str(tmp)],
        capture_output=True, text=True)
    motor = _MOTOR_CORRECAO
    if r.returncode != 0 or not (tmp.exists() and tmp.stat().st_size > 44):
        import wave
        with wave.open(str(entrada), "rb") as w:
            sr = w.getframerate()
        filtro_fb = (f"asetrate={sr * fator:.2f},aresample={sr},"
                     f"atempo={1.0 / fator:.6f}")
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(entrada),
             "-af", filtro_fb, "-c:a", "pcm_s16le", str(tmp)],
            capture_output=True, text=True)
        motor = "asetrate-atempo-ffmpeg-v1"
        if r.returncode != 0:
            raise RuntimeError("correcao de pitch falhou (rubberband e "
                               f"fallback): {r.stderr[-500:]}")
    tmp.replace(saida)
    return {"motor": motor, "semitons": correcao["semitons"],
            "fator": round(fator, 6), "formante": formante}


def sintetizar_lote(itens, referencias=None, cache_dir=None,
                    semitons=SEMITONS_PADRAO, formante=FORMANTE_PADRAO):
    """Sintetiza varios segmentos carregando o XTTS uma vez so.

    itens: [{"texto": str, "saida": caminho}, ...]. Retorna lista de
    {"texto", "saida", "cache", "arquivo_cache", "arquivo_bruto",
     "correcao_f0"}, com cache em "acerto" (corrigido ja existia),
    "corrigido-do-cache" (bruto existia; so aplicou a correcao de F0,
    sem XTTS) ou "sintetizado" (XTTS rodou). Levanta _PrecisaVenv se
    houver sintese e este Python nao for o do venv (a CLI re-executa
    nele; quem importa como biblioteca deve chamar a CLI via subprocess,
    como faz jhonatan_anime_offline_v3 --voz neural).
    """
    refs = _refs_validas(referencias)
    cache_dir = Path(cache_dir or CACHE_PADRAO)
    cache_dir.mkdir(parents=True, exist_ok=True)
    plano = []
    for item in itens:
        texto, saida = str(item["texto"]).strip(), Path(item["saida"])
        if not texto:
            raise ValueError("item de lote com texto vazio")
        plano.append({
            "texto": texto, "saida": saida,
            "arquivo_cache": None,  # definido apos medir o bruto
            "arquivo_bruto": caminho_cache(texto, refs, cache_dir,
                                           semitons=0.0),
        })

    def _valido(p):
        return p.exists() and p.stat().st_size > 44

    # XTTS so p/ quem nao tem nem o corrigido nem o bruto em cache.
    faltantes = {}
    for p in plano:
        if not _valido(p["arquivo_bruto"]):
            faltantes[str(p["arquivo_bruto"])] = p
    if faltantes:
        if VENV_PY.exists() and not _no_venv():
            raise _PrecisaVenv("sintese XTTS exige o venv .venv-clone-voz")
        os.environ.setdefault("COQUI_TOS_AGREED", "1")  # CPML, ver docstring
        import torch

        torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
        from TTS.api import TTS

        tts = TTS(MODELO, gpu=False)  # carga unica p/ todo o lote
        for p in faltantes.values():
            tmp = p["arquivo_bruto"].with_suffix(".tmp.wav")
            # split_sentences=False: frases curtas soltas ("La ele!") fazem o
            # GPT do XTTS loopear ate o teto de tokens em CPU; uma frase so
            # e bem mais rapida.
            tts.tts_to_file(text=p["texto"],
                            speaker_wav=[str(r) for r in refs], language="pt",
                            file_path=str(tmp), split_sentences=False)
            tmp.replace(p["arquivo_bruto"])
            p["arquivo_bruto"].with_suffix(".json").write_text(json.dumps(
                {"texto": p["texto"], "modelo": MODELO, "idioma": "pt",
                 "referencias": [r.name for r in refs],
                 "licenca": "XTTS-v2 CPML (nao-comercial)"},
                ensure_ascii=False, indent=1), encoding="utf-8")
    resultado = []
    for p in plano:
        if semitons is None:  # adaptativo por frase
            import math as _math
            f0 = medir(p["arquivo_bruto"]).get("f0_mediana_hz")
            semi = (max(-3.0, min(4.0, 12 * _math.log2(F0_ALVO_HZ / f0)))
                    if f0 else 2.9)
            semi = round(semi * 2) / 2  # quantiza p/ cache estavel
        else:
            semi = semitons
        correcao = _correcao(semi, formante)
        p["arquivo_cache"] = caminho_cache(p["texto"], refs, cache_dir,
                                           semi, formante)
        if _valido(p["arquivo_cache"]):
            estado = "acerto"
        elif correcao is None:
            estado = "sintetizado"  # corrigido == bruto, recem-sintetizado
        else:
            # Bruto em cache (novo ou legado): corrige sem regenerar XTTS.
            info = corrigir_pitch(p["arquivo_bruto"], p["arquivo_cache"],
                                  semi, formante)
            p["arquivo_cache"].with_suffix(".json").write_text(json.dumps(
                {"texto": p["texto"], "modelo": MODELO, "idioma": "pt",
                 "referencias": [r.name for r in refs],
                 "arquivo_bruto": p["arquivo_bruto"].name,
                 "correcao_f0": info,
                 "licenca": "XTTS-v2 CPML (nao-comercial)"},
                ensure_ascii=False, indent=1), encoding="utf-8")
            estado = ("sintetizado" if str(p["arquivo_bruto"]) in faltantes
                      else "corrigido-do-cache")
        p["saida"].parent.mkdir(parents=True, exist_ok=True)
        if p["saida"].resolve() != p["arquivo_cache"].resolve():
            shutil.copyfile(p["arquivo_cache"], p["saida"])
        resultado.append({"texto": p["texto"], "saida": str(p["saida"]),
                          "cache": estado,
                          "arquivo_cache": str(p["arquivo_cache"]),
                          "arquivo_bruto": str(p["arquivo_bruto"]),
                          "correcao_f0": correcao})
    return resultado


def sintetizar(texto, saida, referencias=None, semitons=SEMITONS_PADRAO,
               formante=FORMANTE_PADRAO):
    """Sintetiza `texto` (pt) clonando a Miles. Retorna Path da saida."""
    sintetizar_lote([{"texto": texto, "saida": saida}], referencias,
                    semitons=semitons, formante=formante)
    return Path(saida)


def medir(path):
    """Duracao + F0 mediano (autocorrelacao) de um wav PCM16 mono."""
    import wave

    import numpy as np

    with wave.open(str(path), "rb") as w:
        sr, n, ch, largura = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        bruto = w.readframes(n)
    if largura != 2:
        raise ValueError(f"esperado PCM16, largura={largura}")
    y = np.frombuffer(bruto, dtype=np.int16).astype(np.float64) / 32768.0
    if ch > 1:
        y = y.reshape(-1, ch).mean(axis=1)
    dur = len(y) / sr
    # F0 por autocorrelacao em janelas de 40ms, faixa 60-400 Hz
    jan, passo = int(sr * 0.04), int(sr * 0.02)
    f0s = []
    for ini in range(0, max(0, len(y) - jan), passo):
        seg = y[ini:ini + jan]
        if np.sqrt(np.mean(seg ** 2)) < 0.02:  # silencio
            continue
        seg = seg - seg.mean()
        corr = np.correlate(seg, seg, mode="full")[jan - 1:]
        if corr[0] <= 0:
            continue
        corr = corr / corr[0]
        lo, hi = int(sr / 400), int(sr / 60)
        pico = lo + int(np.argmax(corr[lo:hi]))
        if corr[pico] > 0.35:
            f0s.append(sr / pico)
    return {
        "arquivo": str(path),
        "duracao_s": round(dur, 2),
        "sample_rate": sr,
        "f0_mediana_hz": round(float(np.median(f0s)), 1) if f0s else None,
        "f0_p25_hz": round(float(np.percentile(f0s, 25)), 1) if f0s else None,
        "f0_p75_hz": round(float(np.percentile(f0s, 75)), 1) if f0s else None,
        "quadros_vozeados": len(f0s),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("texto", nargs="?", help="frase nova em portugues")
    ap.add_argument("saida", nargs="?", default=str(DATASET / "teste-clone-neural.wav"))
    ap.add_argument("--lote", metavar="JSON",
                    help='arquivo JSON [{"texto","saida"},...] (ou "-": stdin); '
                         "modelo carrega uma vez, com cache por hash")
    ap.add_argument("--cache-dir", help=f"padrao: {CACHE_PADRAO}")
    ap.add_argument("--medir", metavar="WAV", help="so mede duracao/F0 e sai")
    ap.add_argument("--corrigir", nargs=2, metavar=("ENTRADA", "SAIDA"),
                    help="so aplica a correcao de F0 num wav existente e sai")
    ap.add_argument("--semitons", type=float, default=SEMITONS_PADRAO,
                    help=f"correcao de pitch pos-sintese (padrao "
                         f"{SEMITONS_PADRAO}; env VOZ_MILES_SEMITONS)")
    ap.add_argument("--sem-correcao", action="store_true",
                    help="desativa a correcao de F0 (= --semitons 0)")
    ap.add_argument("--formante", choices=("preserved", "shifted"),
                    default=FORMANTE_PADRAO,
                    help="rubberband: preserved (padrao) ou shifted")
    ap.add_argument("--referencia", action="append", help="wav de referencia (repetivel)")
    args = ap.parse_args()
    semitons = 0.0 if args.sem_correcao else args.semitons
    if args.medir:
        print(json.dumps(medir(args.medir), ensure_ascii=False))
        return
    if args.corrigir:
        entrada, saida = args.corrigir
        info = corrigir_pitch(entrada, saida, semitons, args.formante)
        print(json.dumps({"correcao_f0": info, "antes": medir(entrada),
                          "depois": medir(saida)}, ensure_ascii=False))
        return
    refs = [Path(p) for p in args.referencia] if args.referencia else None
    inicio = time.time()
    try:
        if args.lote:
            bruto = sys.stdin.read() if args.lote == "-" else Path(args.lote).read_text(encoding="utf-8")
            dados = json.loads(bruto)
            itens = dados["segmentos"] if isinstance(dados, dict) else dados
            resultado = sintetizar_lote(itens, refs, args.cache_dir,
                                        semitons, args.formante)
            print(json.dumps({"lote": resultado,
                              "tempo_s": round(time.time() - inicio, 1)},
                             ensure_ascii=False))
            return
        if not args.texto:
            ap.error("informe o texto, --lote, --medir ou --corrigir")
        saida = sintetizar(args.texto, args.saida, refs, semitons,
                           args.formante)
    except _PrecisaVenv:
        _reexecutar_no_venv()
        raise
    print(json.dumps(medir(saida), ensure_ascii=False))


if __name__ == "__main__":
    main()
