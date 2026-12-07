#!/usr/bin/env python3
"""v6: sprites v6 limpas (sem sardas/barba) + sequencias de pose inteira.

Mesmas travas do v5: personagem inteiro, sem cortar membro, sem warp,
sem escala nao-uniforme, tudo 2D. Diferencas: 16 sprites em
poses-v6/sprites (selfie falando x4, caminhando x4, cozinhando/comendo
x4, sentado/treino x4), boca frontal pequena p/ selfie, duracao_alvo
respeitada (10s como os aprovados). Paridade medida por
robots/paridade_frame_a_frame.py; 100%/frame e o unico criterio de pronto.
"""
import argparse, json, math, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline import cover
from jhonatan_anime_offline_v3 import (CENARIOS_V3, linha_visemas,
    params_visema, _fala_info, _ler_wav, _falar_neural_lote,
    legenda_original, piscadas, nivel_piscar, _suave)
from jhonatan_anime_offline_v5 import _pele_local, piscar_fino

W, H, FPS = 720, 1280, 24
SPRITES = (Path(__file__).resolve().parents[1]
           / "content/jhonatan-anime-offline/poses-v6/sprites")
# boca, olho (fracoes do sprite) estimados no contato e conferidos no zoom
POSES = {
    "selfie_repouso": ((0.500, 0.205), (0.455, 0.152)),
    "selfie_gesto": ((0.570, 0.205), (0.528, 0.152)),
    "selfie_aponta": ((0.630, 0.198), (0.588, 0.148)),
    "selfie_duas_maos": ((0.560, 0.208), (0.518, 0.155)),
    "caminhando1": ((0.165, 0.098), (0.180, 0.078)),
    "caminhando2": ((0.165, 0.098), (0.180, 0.078)),
    "caminhando3": ((0.165, 0.098), (0.180, 0.078)),
    "caminhando4": ((0.165, 0.098), (0.180, 0.078)),
    "cozinhando1": ((0.420, 0.105), (0.400, 0.085)),
    "cozinhando2": ((0.420, 0.105), (0.400, 0.085)),
    "segurando_prato": ((0.500, 0.110), (0.465, 0.090)),
    "comendo_sentado": ((0.500, 0.205), (0.465, 0.170)),
    "sentado_gesto": ((0.245, 0.278), (0.232, 0.238)),
    "sentado_repouso": ((0.500, 0.262), (0.462, 0.218)),
    "treino_baixo": ((0.500, 0.105), (0.468, 0.085)),
    "treino_alto": ((0.500, 0.105), (0.468, 0.085)),
}


def boca_frontal(img, boca_frac, vis, abertura_audio):
    largura_v, abertura_v, redondo, _ = [float(v) for v in vis]
    abertura = abertura_v * abertura_audio
    if abertura < 0.05:
        return
    cx, cy = boca_frac[0] * img.width, boca_frac[1] * img.height
    meia = img.height * 0.020 * (0.45 if redondo else max(0.6, largura_v))
    descida = img.height * 0.011 * abertura
    S = 4
    tela = Image.new("RGBA", (int(meia * 3 * S), int((descida + img.height * 0.016) * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tela)
    mx, my = tela.width / 2, tela.height * 0.36
    pele = _pele_local(img, cx, cy)
    d.ellipse([mx - meia * 1.3 * S, my - img.height * 0.007 * S,
               mx + meia * 1.3 * S, my + descida * S + img.height * 0.007 * S],
              fill=pele + (255,))
    tela = tela.filter(ImageFilter.GaussianBlur(1.0))
    d = ImageDraw.Draw(tela)
    if abertura > 0.15:
        d.pieslice([mx - meia * S, my - descida * 0.3 * S,
                    mx + meia * S, my + descida * 1.6 * S],
                   0, 180, fill=(105, 48, 44, 240))
    d.arc([mx - meia * 1.05 * S, my - img.height * 0.006 * S,
           mx + meia * 1.05 * S, my + img.height * 0.004 * S],
          10, 170, fill=(122, 64, 54, 255), width=max(2, int(0.0022 * img.height * S)))
    d.arc([mx - meia * 0.95 * S, my + descida * S - img.height * 0.005 * S,
           mx + meia * 0.95 * S, my + descida * S + img.height * 0.006 * S],
          15, 165, fill=(140, 76, 62, 255), width=max(2, int(0.002 * img.height * S)))
    tela = tela.resize((tela.width // S, tela.height // S), Image.LANCZOS)
    img.alpha_composite(tela, (int(cx - tela.width / 2), int(cy - tela.height * 0.36)))


def render(segmentos, saida, voz="neural"):
    saida = Path(saida).resolve(); saida.parent.mkdir(parents=True, exist_ok=True)
    sprites = {n: Image.open(SPRITES / f"{n}.png").convert("RGBA") for n in POSES}
    audios = [saida.with_suffix(f".seg{i}.wav") for i in range(len(segmentos))]
    _falar_neural_lote(segmentos, audios, saida)
    falas = [_ler_wav(a) for a in audios]
    infos = []
    for seg, (raw, sr, dur) in zip(segmentos, falas):
        ini, fim, rms, janela = _fala_info(raw, sr)
        dur_visual = max(dur + 0.35, float(seg.get("duracao_alvo", 0)))
        infos.append((raw, sr, dur, dur_visual, ini, fim, rms, janela,
                      linha_visemas(seg["texto"])))
    with wave.open(str(audios[0])) as wf:
        sr0, canais = wf.getframerate(), wf.getnchannels()
    linhas = []
    for i, (a, info) in enumerate(zip(audios, infos)):
        sil = saida.with_suffix(f".silencio{i}.wav")
        with wave.open(str(sil), "wb") as wf:
            wf.setnchannels(canais); wf.setsampwidth(2); wf.setframerate(sr0)
            wf.writeframes(b"\x00\x00" * canais * int(sr0 * max(0.05, info[3] - info[2])))
        linhas.append(f"file '{a.name}'\nfile '{sil.name}'\n")
    lista = saida.with_suffix(".txt"); lista.write_text("".join(linhas))
    wav_final = saida.with_suffix(".wav")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-c:a", "pcm_s16le", str(wav_final)],
                   check=True, capture_output=True, cwd=saida.parent)
    total = sum(i[3] for i in infos)
    tempos_piscar = piscadas(total)
    frames_dir = saida.with_suffix(".frames")
    shutil.rmtree(frames_dir, ignore_errors=True); frames_dir.mkdir(exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(wav_final), "-c:v", "libx264",
         "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-shortest", str(saida)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cache_bg, cache_sprite = {}, {}
    t_global = 0.0

    def sprite_pose(nome, altura):
        chave = (nome, altura)
        if chave not in cache_sprite:
            s = sprites[nome]
            cache_sprite[chave] = s.resize((int(s.width * altura / s.height), altura), Image.LANCZOS)
        return cache_sprite[chave]

    for si, seg in enumerate(segmentos):
        raw, sr, dur_a, dur, ini, fim, rms, janela, seq = infos[si]
        n = int(dur * FPS)
        env, atual = [], 0.0
        ref = max(1.0, np.percentile(rms, 92)) if len(rms) else 1.0
        for i in range(n):
            t = i / FPS
            idx = min(len(rms) - 1, int(t * sr / janela)) if len(rms) else 0
            alvo = float(np.clip((rms[idx] / ref - 0.10) / 0.75, 0, 1)) if ini <= t <= fim else 0.0
            atual += (alvo - atual) * (0.5 if alvo > atual else 0.22)
            env.append(atual)
        chaves = seg.get("poses") or [[0.0, seg.get("pose", "selfie_repouso")]]
        for i in range(n):
            t = i / FPS; frac = t / dur
            nome_bg = seg.get("cenario", "orla")
            if nome_bg not in cache_bg:
                src = Image.open(CENARIOS_V3[nome_bg]).convert("RGB")
                cache_bg[nome_bg] = cover(src, int(W * 1.16), int(H * 1.16))
            grande = cache_bg[nome_bg]
            prog = _suave(frac)
            mx, my = grande.width - W, grande.height - H
            bx = int(mx * (0.5 + 0.14 * (prog - 0.5)))
            by = int(my * float(seg.get("fundo_y", 0.30)))
            fr = grande.crop((bx, by, bx + W, by + H)).convert("RGBA")
            ativa, anterior_pose, mistura = chaves[0][1], None, 1.0
            for k in range(1, len(chaves)):
                if frac >= chaves[k][0]:
                    ativa, anterior_pose = chaves[k][1], chaves[k - 1][1]
                    mistura = min(1.0, (frac - chaves[k][0]) * dur / 0.45)
            alt_base = float(seg.get("altura_frac", 1.02))
            alt_fim = float(seg.get("altura_final_frac", alt_base))
            altura = int(H * (alt_base + (alt_fim - alt_base) * prog)
                         * (1 + 0.0028 * math.sin(t * 1.9)))

            def compor(nome, alfa):
                alt_pose = int(H * float(seg.get("pose_alturas", {}).get(nome, altura / H)))
                pers = sprite_pose(nome, alt_pose).copy()
                if ini <= t <= fim and fim > ini:
                    vis = params_visema(seq, (t - ini) / (fim - ini))
                    if vis[0] > 0:
                        boca_frontal(pers, POSES[nome][0], vis, env[i])
                piscar_fino(pers, POSES[nome][1], nivel_piscar(t_global + t, tempos_piscar))
                if alfa < 1.0:
                    a = np.asarray(pers).astype(float); a[:, :, 3] *= alfa
                    pers = Image.fromarray(a.astype(np.uint8), "RGBA")
                px = (W - pers.width) // 2 + int(6 * math.sin(t * 0.8 + si)) + int(float(seg.get("desloc_x", 0)) * W)
                py = int(H * float(seg.get("pose_topos", {}).get(nome, seg.get("topo_frac", 0.02)))
                         + 4 * math.sin(t * 1.9) - 5 * env[i])
                return pers, px, py

            if anterior_pose and mistura < 1.0:
                p0, x0, y0 = compor(anterior_pose, 1.0 - _suave(mistura))
                fr.alpha_composite(p0, (x0, y0))
            pers, px, py = compor(ativa, _suave(mistura) if anterior_pose else 1.0)
            sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sombra).ellipse(
                [W // 2 - pers.width // 3, H - 120, W // 2 + pers.width // 3, H - 78],
                fill=(0, 0, 0, 60))
            fr.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(16)))
            fr.alpha_composite(pers, (px, py))
            zoom = 1.0 + 0.03 * prog
            cw, ch = int(W / zoom), int(H / zoom)
            fr = fr.crop(((W - cw) // 2, int((H - ch) * 0.30),
                          (W - cw) // 2 + cw, int((H - ch) * 0.30) + ch)).resize((W, H), Image.LANCZOS)
            fr = legenda_original(fr, seg["texto"])
            if i in (n // 4, n // 2, (3 * n) // 4):
                fr.convert("RGB").save(frames_dir / f"seg{si}-{i}.jpg", quality=90)
            proc.stdin.write(fr.convert("RGB").tobytes())
        t_global += dur
    proc.stdin.close(); proc.wait()
    resultado = {"saida": str(saida), "duracao_s": round(total, 1),
                 "segmentos": len(segmentos), "voz": voz, "rig": "v6-sprites-limpas-sequencias"}
    saida.with_suffix(".metricas.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resultado, ensure_ascii=False))
    return saida


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--roteiro", required=True)
    a = ap.parse_args()
    render(json.loads(Path(a.roteiro).read_text(encoding="utf-8")), a.saida)
