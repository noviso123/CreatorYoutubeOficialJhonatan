#!/usr/bin/env python3
"""Jhonatan Anime offline v4: rig RIGIDO anti-deformacao (100% 2D).

Correcao direta do ciclo2/v3, reprovado por deformar o personagem:
- Personagem = UMA peca rigida (ficha aprovada inteira). PROIBIDO aqui:
  girar braco/cabeca/base separados, warp, escala nao-uniforme, apagar
  ombro/manga, recolorir roupa, props desenhados. So transformacoes
  rigidas do corpo inteiro: translacao (balanco/respiracao), rotacao
  <=0,6 grau e escala UNIFORME <=0,4% (respiracao). Nada estica.
- Boca: sem o borrao do v3 (elipse de pele com GaussianBlur sobre o
  sorriso). Base limpa da boca e clonada da pele logo acima (flip
  vertical da regiao do filtro/queixo, textura real da ficha, feather
  de 2px so na borda) e a boca e desenhada NITIDA em supersample 4x:
  labios, cavidade, dentes superiores e lingua por visema pt-BR,
  abertura modulada pela amplitude real do audio com ataque/release
  suaves e fechamento em pausa e em M/B/P. Em pausa volta o sorriso
  original da ficha, intacto.
- Piscar: palpebra clonada da pele acima do olho + linha de cilios,
  sem elipse borrada.
- Vida sem deformar: balanco lento do corpo inteiro, respiracao,
  camera com push-in suave e parallax do cenario aprovado.
- Voz neural (clone Miles XTTS, cache) ou piper, igual ao v3.

Limite honesto: 1 ficha frontal nao vira pose 3/4 nem acao nova sem
deformar ou sem modelo de imagem/vídeo; v4 prefere frontal limpo e
vivo a 3/4 deformado. Pose 3/4 real exige sprites aprovadas novas
(geracao de imagem autorizada) ou modelo local no notebook.
Nada de 3D: regra absoluta do projeto e tudo 2D.
"""
import argparse, json, math, shutil, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline import recortar, cover, FICHA, WS
from jhonatan_anime_offline_v3 import (
    CENARIOS_V3, linha_visemas, params_visema, _fala_info, _ler_wav,
    _falar_neural_lote, legenda_original, piscadas, nivel_piscar, _suave)
from jhonatan_anime_offline_v2 import falar

W, H, FPS = 720, 1280, 24
# Calibracao na ficha recortada (578x1894), conferida em crop ampliado.
OLHOS = [(0.430, 0.073), (0.575, 0.073)]
BOCA_C = (0.503, 0.1095)      # centro da boca (fracoes do sprite)
BOCA_LARG = 0.150             # largura do sorriso original / larg. sprite


def sprite_limpo():
    s = recortar(FICHA)
    a = np.asarray(s).astype(np.float32)
    a[:, :, 3] = np.clip((a[:, :, 3] - 45) * 1.5, 0, 255)  # tira franja
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def _patch_pele(sprite, cx, cy, rw, rh):
    """Pele limpa p/ cobrir boca/olho: flip vertical da pele logo acima
    da regiao (textura real, mesmo tom), feather so na borda."""
    x0, y0 = int(cx - rw), int(cy - rh)
    fonte = sprite.crop((x0, int(cy - rh * 3.1), int(cx + rw), int(cy - rh * 1.1)))
    patch = fonte.resize((int(rw * 2), int(rh * 2)), Image.LANCZOS) \
                 .transpose(Image.FLIP_TOP_BOTTOM)
    masc = Image.new("L", patch.size, 0)
    ImageDraw.Draw(masc).ellipse([1, 1, patch.width - 2, patch.height - 2], fill=255)
    patch.putalpha(masc.filter(ImageFilter.GaussianBlur(2)))
    return patch, (x0, y0)


def desenhar_boca(img, cx, cy, larg_sprite, vis, abertura_audio):
    """Boca nitida (supersample 4x) sobre base de pele clonada.
    vis=(largura, abertura, arredondado, dentes); abertura_audio 0..1."""
    largura_v, abertura_v, redondo, dentes = [float(v) for v in vis]
    abertura = abertura_v * abertura_audio
    rw = larg_sprite * BOCA_LARG * 0.62
    rh = larg_sprite * 0.030
    patch, pos = _patch_pele(img, cx, cy, rw, rh)
    img.alpha_composite(patch, pos)
    S = 4
    tela = Image.new("RGBA", (int(rw * 2 * S), int(rh * 2.6 * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tela)
    mx, my = tela.width / 2, tela.height / 2
    rx = larg_sprite * BOCA_LARG * 0.42 * max(0.35, largura_v) * S
    ry = max(1.2 * S, larg_sprite * 0.023 * abertura * S)
    labio = (150, 84, 72, 255); contorno = (105, 52, 44, 255)
    if abertura < 0.07:  # M/B/P ou pausa curta: labios fechados, linha limpa
        d.line([mx - rx * 0.82, my, mx + rx * 0.82, my], fill=contorno, width=int(2.2 * S))
        d.arc([mx - rx, my - ry * 2.2, mx + rx, my + ry * 2.6], 15, 165,
              fill=labio, width=int(2.6 * S))
    else:
        # labios (forma externa), cavidade, dentes, lingua
        d.ellipse([mx - rx * 1.10, my - ry * 1.35, mx + rx * 1.10, my + ry * 1.55],
                  fill=labio)
        d.ellipse([mx - rx, my - ry, mx + rx, my + ry * 1.25],
                  fill=(96, 40, 42, 255))
        if dentes > 0.12:
            th = ry * (0.45 + 0.55 * dentes)
            d.pieslice([mx - rx * 0.82, my - ry - th * 0.55,
                        mx + rx * 0.82, my - ry + th * 1.5], 0, 180,
                       fill=(246, 243, 236, 255))
            d.line([mx - rx * 0.82, my - ry + th * 0.48,
                    mx + rx * 0.82, my - ry + th * 0.48],
                   fill=(214, 206, 192, 255), width=int(1.1 * S))
        if abertura > 0.45 and not redondo:
            d.ellipse([mx - rx * 0.52, my + ry * 0.45,
                       mx + rx * 0.52, my + ry * 1.30], fill=(168, 84, 84, 255))
        d.arc([mx - rx * 1.10, my - ry * 1.35, mx + rx * 1.10, my + ry * 1.55],
              0, 360, fill=contorno, width=int(1.6 * S))
        # cantos da boca
        for sinal in (-1, 1):
            d.line([mx + sinal * rx * 1.02, my - ry * 0.15,
                    mx + sinal * rx * 1.22, my - ry * 0.45],
                   fill=contorno, width=int(1.6 * S))
    tela = tela.resize((tela.width // S, tela.height // S), Image.LANCZOS)
    img.alpha_composite(tela, (int(cx - tela.width / 2), int(cy - tela.height / 2)))


def desenhar_piscar(img, larg_sprite, alt_sprite, nivel):
    if nivel < 0.25:
        return
    for ex, ey in OLHOS:
        cx, cy = ex * larg_sprite, ey * alt_sprite
        rw, rh = larg_sprite * 0.034, alt_sprite * 0.0042
        patch, pos = _patch_pele(img, cx, cy, rw, rh * (0.4 + nivel))
        img.alpha_composite(patch, pos)
        d = ImageDraw.Draw(img, "RGBA")
        d.arc([cx - rw, cy - rh * 1.6, cx + rw, cy + rh * 2.2], 25, 155,
              fill=(72, 44, 32, int(230 * nivel)), width=max(2, larg_sprite // 220))


def render(segmentos, saida, voz="neural", salvar_frames=True):
    saida = Path(saida).resolve(); saida.parent.mkdir(parents=True, exist_ok=True)
    sprite = sprite_limpo()
    audios = [saida.with_suffix(f".seg{i}.wav") for i in range(len(segmentos))]
    if voz == "neural":
        _falar_neural_lote(segmentos, audios, saida)
        falas = [_ler_wav(a) for a in audios]
    else:
        falas = [falar(seg["texto"], a) for seg, a in zip(segmentos, audios)]
    infos = []
    for seg, (raw, sr, dur) in zip(segmentos, falas):
        ini, fim, rms, janela = _fala_info(raw, sr)
        dur_visual = max(dur + 0.35, float(seg.get("duracao_alvo", 0)))
        infos.append((raw, sr, dur, dur_visual, ini, fim, rms, janela,
                      linha_visemas(seg["texto"])))
    # audio final com pausas = duracao visual (igual v3)
    with wave.open(str(audios[0])) as wf:
        sr0, canais = wf.getframerate(), wf.getnchannels()
    linhas = []
    for i, (a, info) in enumerate(zip(audios, infos)):
        pausa = max(0.05, info[3] - info[2])
        sil = saida.with_suffix(f".silencio{i}.wav")
        with wave.open(str(sil), "wb") as wf:
            wf.setnchannels(canais); wf.setsampwidth(2); wf.setframerate(sr0)
            wf.writeframes(b"\x00\x00" * canais * int(sr0 * pausa))
        linhas.append(f"file '{a.name}'\nfile '{sil.name}'\n")
    lista = saida.with_suffix(".txt"); lista.write_text("".join(linhas))
    wav_final = saida.with_suffix(".wav")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-c:a", "pcm_s16le", str(wav_final)],
                   check=True, capture_output=True, cwd=saida.parent)

    total = sum(i[3] for i in infos)
    tempos_piscar = piscadas(total)
    frames_dir = saida.with_suffix(".frames")
    if salvar_frames:
        shutil.rmtree(frames_dir, ignore_errors=True)
        frames_dir.mkdir(exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(wav_final), "-c:v", "libx264",
         "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-shortest", str(saida)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cache_bg, cache_sprite = {}, {}
    t_global, anterior, fade = 0.0, None, int(FPS * 0.35)
    metricas = []
    for si, seg in enumerate(segmentos):
        raw, sr, dur_a, dur, ini, fim, rms, janela, seq = infos[si]
        n = int(dur * FPS)
        # envelope de abertura: RMS -> 0..1, ataque rapido, release suave
        env, atual = [], 0.0
        ref = max(1.0, np.percentile(rms, 92)) if len(rms) else 1.0
        for i in range(n):
            t = i / FPS
            idx = min(len(rms) - 1, int(t * sr / janela)) if len(rms) else 0
            alvo = float(np.clip((rms[idx] / ref - 0.10) / 0.75, 0, 1)) \
                if ini <= t <= fim else 0.0
            atual += (alvo - atual) * (0.55 if alvo > atual else 0.28)
            env.append(atual)
        for i in range(n):
            t = i / FPS
            nome = seg.get("cenario", "orla")
            if nome not in cache_bg:
                src = Image.open(CENARIOS_V3[nome]).convert("RGB")
                cache_bg[nome] = cover(src, int(W * 1.16), int(H * 1.16))
            grande = cache_bg[nome]
            prog = _suave(t / dur)
            mx, my = grande.width - W, grande.height - H
            bx = int(mx * (0.5 + 0.16 * (prog - 0.5)))
            by = int(my * float(seg.get("fundo_y", 0.30)))
            fr = grande.crop((bx, by, bx + W, by + H)).convert("RGBA")
            # personagem rigido: escala uniforme + translacao + rotacao minima
            altura = int(H * float(seg.get("altura_frac", 1.28))
                         * (1 + 0.0035 * math.sin(t * 2.0)))
            if altura not in cache_sprite:
                larg = int(sprite.width * altura / sprite.height)
                cache_sprite[altura] = sprite.resize((larg, altura), Image.LANCZOS)
            pers = cache_sprite[altura].copy()
            if ini <= t <= fim and fim > ini:
                vis = params_visema(seq, (t - ini) / (fim - ini))
                if vis[0] > 0 and env[i] > 0.04:
                    desenhar_boca(pers, BOCA_C[0] * pers.width,
                                  BOCA_C[1] * pers.height, pers.width,
                                  vis, env[i])
            desenhar_piscar(pers, pers.width, pers.height,
                            nivel_piscar(t_global + t, tempos_piscar))
            ang = 0.55 * math.sin(t * 0.85 + si)
            if abs(ang) > 0.03:
                pers = pers.rotate(ang, resample=Image.BILINEAR, expand=False,
                                   center=(pers.width / 2, pers.height * 0.42))
            px = (W - pers.width) // 2 + int(7 * math.sin(t * 0.85 + si)) \
                + int(float(seg.get("desloc_x", 0)) * W)
            py = int(H * float(seg.get("topo_frac", 0.015))
                     + 5 * math.sin(t * 2.0))
            sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sombra).ellipse(
                [W // 2 - pers.width // 3, H - 130, W // 2 + pers.width // 3, H - 84],
                fill=(0, 0, 0, 70))
            fr.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(16)))
            fr.alpha_composite(pers, (px, py))
            # camera push-in suave (crop+resize uniforme, sem deformar)
            zoom = 1.0 + 0.035 * prog
            cw, ch = int(W / zoom), int(H / zoom)
            fr = fr.crop(((W - cw) // 2, int((H - ch) * 0.30),
                          (W - cw) // 2 + cw, int((H - ch) * 0.30) + ch)) \
                   .resize((W, H), Image.LANCZOS)
            if anterior is not None and i < fade:
                fr = Image.blend(anterior, fr, (i + 1) / fade)
            visual = fr.copy()
            fr = legenda_original(fr, seg["texto"])
            if salvar_frames and i in (n // 4, n // 2, (3 * n) // 4):
                fr.convert("RGB").save(frames_dir / f"seg{si}-{i}.jpg", quality=90)
            proc.stdin.write(fr.convert("RGB").tobytes())
            if i == n - 1:
                anterior = visual
        metricas.append({"segmento": si, "duracao_s": round(dur, 2),
                         "fala_s": [round(ini, 2), round(fim, 2)],
                         "abertura_media": round(float(np.mean(env)), 3),
                         "abertura_max": round(float(np.max(env)), 3)})
        t_global += dur
    proc.stdin.close(); proc.wait()
    resultado = {"saida": str(saida), "duracao_s": round(total, 1),
                 "segmentos": len(segmentos), "voz": voz,
                 "rig": "rigido-peca-unica", "metricas": metricas}
    saida.with_suffix(".metricas.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resultado, ensure_ascii=False))
    return saida


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--roteiro", required=True)
    ap.add_argument("--voz", choices=("piper", "neural"), default="neural")
    a = ap.parse_args()
    segs = json.loads(Path(a.roteiro).read_text(encoding="utf-8"))
    render(segs, a.saida, voz=a.voz)
