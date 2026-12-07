#!/usr/bin/env python3
"""Casa envelope/pausas/RMS do clone Miles com o audio original aprovado.

Nao troca a voz nem usa a voz pessoal: pega o clone Miles ja sintetizado
(XTTS, cache), detecta rajadas de fala nos dois audios, reposiciona cada
rajada do clone no inicio da rajada correspondente do original, ajusta o
tempo da rajada (rubberband, sem mudar pitch) p/ a duracao original e o
ganho p/ o RMS original da rajada. Pausas do original viram silencio.
Depois de casar, mede o F0 mediano do original e do resultado; se desviar
>2%, corrige o pitch do arquivo inteiro com rubberband (tempo=1,
formant=preserved, via voz_miles_neural.corrigir_pitch), iterando ate 3x
p/ o desvio residual ficar <=2% sem mudar duracao/envelope. Metricas
antes/depois (correlacao de envelope, F0, RMS, duracao) vao no .json.
Limite: nao corrige timbre/prosodia interna da frase; identidade so o
Jhonatan aprova ouvindo. Licenca XTTS CPML nao-comercial (registrado).
"""
import argparse, json, math, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
SR = 22050


def ler(p):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as t:
        tmp = t.name
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), "-ac", "1",
                    "-ar", str(SR), "-c:a", "pcm_s16le", tmp], check=True)
    with wave.open(tmp) as w:
        y = np.frombuffer(w.readframes(w.getnframes()),
                          dtype=np.int16).astype(float) / 32768
    return y


def escrever(p, y):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(y, -0.98, 0.98) * 32767).astype(np.int16).tobytes())


def rajadas(y):
    jan = int(SR * 0.05)
    env = np.array([np.sqrt(np.mean(y[i:i + jan] ** 2))
                    for i in range(0, max(1, len(y) - jan), jan)])
    lim = max(0.015, 0.18 * float(np.percentile(env, 95))) if len(env) else 0.02
    ativo = env > lim
    out, i = [], 0
    while i < len(ativo):
        if ativo[i]:
            j = i
            while j < len(ativo) and (ativo[j] or (j + 6 < len(ativo)
                                                   and ativo[j + 3:j + 7].any())):
                j += 1
            if (j - i) * 0.05 >= 0.25:
                out.append((i * 0.05, j * 0.05))
            i = j
        else:
            i += 1
    return out


def esticar(y, tempo):
    """Rubberband via ffmpeg: tempo>1 acelera, sem mudar pitch."""
    if abs(tempo - 1.0) < 0.03:
        return y
    with tempfile.TemporaryDirectory() as td:
        a, b = f"{td}/a.wav", f"{td}/b.wav"
        escrever(a, y)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-filter:a",
                        f"rubberband=tempo={tempo:.4f}", b], check=True)
        return ler(b)


def casar(original, clone, saida, modelar_envelope=False):
    yo, yc = ler(original), ler(clone)
    ro, rc = rajadas(yo), rajadas(yc)
    dur = len(yo) / SR
    out = np.zeros(int(dur * SR))
    pares = []
    if len(ro) == len(rc) and ro:
        pares = list(zip(rc, ro))
    elif ro and rc:
        # contagens diferentes: distribui as rajadas do clone pelas do
        # original proporcionalmente a duracao de fala acumulada
        tot_o = sum(b - a for a, b in ro); tot_c = sum(b - a for a, b in rc)
        acc_o, acc_c, j = 0.0, 0.0, 0
        for a, b in rc:
            alvo = (acc_c / tot_c) * tot_o if tot_c else 0
            while j < len(ro) - 1 and acc_o + (ro[j][1] - ro[j][0]) < alvo:
                acc_o += ro[j][1] - ro[j][0]; j += 1
            ini_o = ro[j][0] + max(0.0, alvo - acc_o)
            pares.append(((a, b), (ini_o, ini_o + (b - a) * tot_o / max(tot_c, 1e-9))))
            acc_c += b - a
    detalhes = []
    for (ca, cb), (oa, ob) in pares:
        seg = yc[int(ca * SR):int(cb * SR)]
        if not len(seg):
            continue
        tempo = float(np.clip((cb - ca) / max(ob - oa, 0.1), 0.75, 1.33))
        seg = esticar(seg, tempo)
        rms_o = float(np.sqrt(np.mean(yo[int(oa * SR):int(ob * SR)] ** 2))) if ob > oa else 0
        rms_c = float(np.sqrt(np.mean(seg ** 2))) or 1e-9
        ganho = float(np.clip(rms_o / rms_c, 0.4, 2.2)) if rms_o else 1.0
        seg = seg * ganho
        ini = int(oa * SR); fim = min(len(out), ini + len(seg))
        trecho = seg[:fim - ini].copy()
        fade = min(int(0.02 * SR), len(trecho) // 2)
        if fade > 0:
            trecho[:fade] *= np.linspace(0, 1, fade)
            trecho[-fade:] *= np.linspace(1, 0, fade)
        out[ini:fim] += trecho
        detalhes.append({"clone_s": [round(ca, 2), round(cb, 2)],
                         "original_s": [round(oa, 2), round(ob, 2)],
                         "tempo": round(tempo, 3), "ganho": round(ganho, 3)})
    escrever(saida, out)
    from paridade_frame_a_frame import audio_info, f0_mediano
    _, _, envo = audio_info(original, 240)
    _, _, envc = audio_info(clone, 240)
    corr = lambda a, b: round(float(np.corrcoef(a, b)[0, 1]), 3) \
        if a.std() > 0 and b.std() > 0 else None
    f0_o = f0_mediano(yo, SR)
    f0_antes = f0_mediano(out, SR)
    rms_antes = float(np.sqrt(np.mean(out ** 2)))
    _, _, env_antes = audio_info(saida, 240)
    # Correcao de F0 pos-envelope: sem ela o casado saia acima do original
    # (ciclo6: story6 130,9 vs 125,3 Hz; apresentacao 139,6 vs 123,2).
    correcao = {"aplicada": False, "semitons_total": 0.0, "iteracoes": 0,
                "motor": None, "formante": "preserved",
                "desvio_antes_pct": None, "desvio_depois_pct": None}
    f0_final = f0_antes
    if f0_o and f0_antes:
        correcao["desvio_antes_pct"] = round(100 * (f0_antes / f0_o - 1), 2)
        correcao["desvio_depois_pct"] = correcao["desvio_antes_pct"]
        if abs(f0_antes / f0_o - 1) > 0.02:
            # Busca o deslocamento total sempre a partir do casado original
            # (uma passada de rubberband por tentativa, sem degradar em
            # cascata) e fica com a tentativa de menor desvio: o F0 mediano
            # medido oscila entre passadas, entao a ultima nem sempre e a
            # melhor.
            from voz_miles_neural import corrigir_pitch
            atual = Path(saida)
            with tempfile.NamedTemporaryFile(suffix=".wav",
                                             delete=False) as t:
                pristino = Path(t.name)
            pristino.write_bytes(atual.read_bytes())
            cum, melhor = 0.0, (abs(f0_antes / f0_o - 1), 0.0, f0_antes)
            for _ in range(6):
                if not f0_final or abs(f0_final / f0_o - 1) <= 0.02:
                    break
                novo = float(np.clip(cum + 12 * math.log2(f0_o / f0_final),
                                     -8.0, 8.0))
                if abs(novo - cum) < 1e-6:
                    break
                cum = novo
                info = corrigir_pitch(pristino, atual, cum, "preserved")
                correcao.update(aplicada=True, motor=info["motor"])
                correcao["iteracoes"] += 1
                f0_final = f0_mediano(ler(atual), SR)
                print(f"[f0] iter {correcao['iteracoes']}: semi_total="
                      f"{cum:.3f} f0={f0_final} alvo={f0_o}",
                      file=sys.stderr)
                if f0_final and abs(f0_final / f0_o - 1) < melhor[0]:
                    melhor = (abs(f0_final / f0_o - 1), cum, f0_final)
            if melhor[1] != cum:  # reaplica a melhor tentativa
                corrigir_pitch(pristino, atual, melhor[1], "preserved")
                f0_final = melhor[2]
            correcao["semitons_total"] = round(melhor[1], 4)
            pristino.unlink(missing_ok=True)
            # Rubberband muda a energia: renormaliza p/ o RMS do casado
            # (ganho puro nao muda F0/envelope; teto de pico 0,98).
            y = ler(atual)
            rms_y = float(np.sqrt(np.mean(y ** 2))) or 1e-9
            ganho = rms_antes / rms_y
            pico = float(np.max(np.abs(y))) or 1e-9
            ganho = min(ganho, 0.98 / pico)
            if abs(ganho - 1.0) > 0.01:
                escrever(atual, y * ganho)
                correcao["ganho_pos_correcao"] = round(float(ganho), 4)
                f0_final = f0_mediano(ler(atual), SR) or f0_final
            if f0_final:
                correcao["desvio_depois_pct"] = round(
                    100 * (f0_final / f0_o - 1), 2)
    modelagem = {"aplicada": False}
    if modelar_envelope:
        # Modela o ganho por frame (1/24s) p/ o envelope do original:
        # razao suavizada e limitada, silencio onde o original cala, e
        # RMS final normalizado ao original (limitador suave so se o
        # pico estourar). Nao muda pitch/F0 nem copia audio do original;
        # risco de bombeamento contido pelo teto de razao.
        y = ler(saida)
        jan = int(SR / 24)
        n = max(1, len(yo) // jan)
        eo = np.array([np.sqrt(np.mean(yo[i*jan:(i+1)*jan] ** 2))
                       for i in range(n)])
        ec = np.array([np.sqrt(np.mean(y[i*jan:(i+1)*jan] ** 2))
                       for i in range(n)])
        lim = max(0.008, 0.12 * float(np.percentile(eo, 95)))
        razao = np.where(eo > lim,
                         np.clip(eo / np.maximum(ec, 1e-4), 0.4, 2.5), 0.05)
        razao = np.convolve(np.pad(razao, 2, mode="edge"),
                            np.ones(5) / 5, mode="valid")
        ganho = np.interp(np.arange(len(y)), (np.arange(n) + 0.5) * jan,
                          razao)
        y = y * ganho
        rms_alvo = float(np.sqrt(np.mean(yo ** 2)))
        rms_y = float(np.sqrt(np.mean(y ** 2))) or 1e-9
        y = y * (rms_alvo / rms_y)
        pico = float(np.max(np.abs(y))) or 1e-9
        limitador = False
        if pico > 0.98:
            y = 0.98 * np.tanh(y / 0.98); limitador = True
            rms_y = float(np.sqrt(np.mean(y ** 2))) or 1e-9
            y = np.clip(y * min(rms_alvo / rms_y, 1.15), -0.98, 0.98)
        escrever(saida, y)
        modelagem = {"aplicada": True, "razao_teto": [0.4, 2.5],
                     "limitador_suave": limitador,
                     "rms_alvo": round(rms_alvo, 4)}
    y_final = ler(saida)
    _, _, envr = audio_info(saida, 240)
    res = {"original": str(original), "clone": str(clone), "saida": str(saida),
           "rajadas_original": ro, "rajadas_clone": rc, "pares": detalhes,
           "duracao_original_s": round(len(yo) / SR, 3),
           "duracao_clone_s": round(len(yc) / SR, 3),
           "duracao_final_s": round(len(y_final) / SR, 3),
           "rms_original": round(float(np.sqrt(np.mean(yo ** 2))), 4),
           "rms_clone_antes": round(float(np.sqrt(np.mean(yc ** 2))), 4),
           "rms_casado_antes_correcao_f0": round(rms_antes, 4),
           "rms_casado": round(float(np.sqrt(np.mean(y_final ** 2))), 4),
           "rms_final": round(float(np.sqrt(np.mean(y_final ** 2))), 4),
           "f0_original_hz": f0_o,
           "f0_clone_antes_hz": f0_mediano(yc, SR),
           "f0_casado_antes_correcao_f0_hz": f0_antes,
           "f0_casado_hz": f0_final,
           "f0_final_hz": f0_final,
           "correcao_f0": correcao,
           "correlacao_envelope_antes": corr(envo, envc),
           "correlacao_envelope_casado_antes_correcao_f0": corr(envo, env_antes),
           "correlacao_envelope_casado": corr(envo, envr),
           "correlacao_envelope_final": corr(envo, envr),
           "modelagem_envelope": modelagem,
           "licenca": "XTTS-v2 CPML (nao-comercial)"}
    Path(str(saida) + ".json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--original", required=True)
    ap.add_argument("--clone", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--modelar-envelope", action="store_true")
    a = ap.parse_args()
    casar(a.original, a.clone, a.saida, a.modelar_envelope)
