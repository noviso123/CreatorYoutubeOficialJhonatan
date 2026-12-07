#!/usr/bin/env python3
"""Jhonatan Anime offline v5: poses 3/4 inteiras, sem deformar (100% 2D).

Resposta ao ciclo3/v4 reprovado ("boca nao natural, movimento nada
natural, deformado"): o problema era animar 1 ficha FRONTAL rigida.
v5 usa sprites 3/4 geradas por imagem (autorizado) a partir da ficha
aprovada - falando/gesticulando, caminhando, sentado, cozinhando -
cada uma INTEIRA, sem cortar braco/cabeca (cortar = desmontar, o
defeito reprovado no ciclo2) e sem warp/escala nao-uniforme.

Rig articulado por KEYFRAMES de pose: segmento declara lista de poses
com instante de troca; troca = crossfade com ease in/out + leve
deslocamento (animacao limitada, como anime), nunca membro solto.
Vida natural sem deformar: balanco/respiracao do corpo inteiro com
easing senoidal, micro-bob sincronizado ao envelope da fala (cabeca
acompanha a enfase), camera push-in/parallax suaves.

Boca natural (perfil 3/4): nada da elipse com dentes/lingua do v4.
Labio superior fixo, labio inferior desce no maximo ~0,35% da altura
do sprite, interior escuro fino so em abertura alta, largura por
visema pt-BR, abertura pela amplitude real do audio com ataque/
release e fechamento em pausa/M/B/P. Em pausa, boca original intacta.
Piscar = linha fina de cilios, sem mancha de pele.

Limite honesto: entre keyframes nao ha articulacao continua de
cotovelo/joelho; acao nova exige nova pose gerada/aprovada. Identidade
das poses geradas so o Jhonatan aprova assistindo. Nada de 3D.
"""
import argparse, json, math, shutil, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline import cover, WS
from jhonatan_anime_offline_v3 import (
    CENARIOS_V3, linha_visemas, params_visema, _fala_info, _ler_wav,
    _falar_neural_lote, legenda_original, piscadas, nivel_piscar, _suave)
from jhonatan_anime_offline_v2 import falar

W, H, FPS = 720, 1280, 24
POSES_DIR = (Path(__file__).resolve().parents[1]
             / "content/jhonatan-anime-offline/poses-3-4")
# boca/olho em fracoes da imagem original (visual grounding conferido)
POSES = {
    "falando": ("media-generation-pose-3-4-falando-gesticulando-0-"
                "d0286afb-7449-4b3d-9276-d0570bb0699c.webp",
                (0.562, 0.163), (0.540, 0.125)),
    "caminhando": ("media-generation-pose-3-4-caminhando-0-"
                   "98b2e31d-0a13-4fe6-a126-43580b07202d.webp",
                   (0.543, 0.161), (0.514, 0.119)),
    "sentado": ("media-generation-pose-3-4-sentado-falando-0-"
                "40790991-b41d-48ca-9dd4-069d3c29081f.webp",
                (0.518, 0.285), (0.484, 0.213)),
    "cozinhando": ("media-generation-pose-3-4-cozinhando-0-"
                   "03ac094d-685c-4538-836d-89e6134ba6b2.webp",
                   (0.552, 0.173), (0.538, 0.136)),
}


def recortar_pose(nome):
    """Remove fundo branco conectado a borda (dentes/olhos internos ficam)."""
    arq, boca, olho = POSES[nome]
    im = Image.open(POSES_DIR / arq).convert("RGB")
    a = np.asarray(im).astype(int)
    quase_branco = (a.min(2) > 225) & (a.max(2) - a.min(2) < 28)
    rot, _ = ndimage.label(quase_branco)
    borda = set(np.unique(np.concatenate(
        [rot[0], rot[-1], rot[:, 0], rot[:, -1]]))) - {0}
    fundo = np.isin(rot, list(borda))
    dist = 255 - a.min(2)
    alpha = np.where(fundo, np.clip((dist - 12) * 6, 0, 255), 255)
    alpha = ndimage.gaussian_filter(alpha.astype(float), 0.7)
    out = Image.fromarray(
        np.dstack([a.astype(np.uint8),
                   np.clip(alpha, 0, 255).astype(np.uint8)]), "RGBA")
    caixa = out.getchannel("A").getbbox()
    sprite = out.crop(caixa)
    def ajustar(p):
        return ((p[0] * im.width - caixa[0]) / sprite.width,
                (p[1] * im.height - caixa[1]) / sprite.height)
    return sprite, ajustar(boca), ajustar(olho)


def _pele_local(img, cx, cy):
    x, y = int(cx), int(max(0, cy - img.height * 0.012))
    caixa = img.crop((max(0, x - 6), max(0, y - 6),
                      min(img.width, x + 6), min(img.height, y + 6)))
    arr = np.asarray(caixa).astype(float)
    opaco = arr[:, :, 3] > 200
    if opaco.sum() < 8:
        return (190, 130, 95)
    return tuple(int(v) for v in np.median(arr[opaco][:, :3], axis=0))


def boca_natural(img, boca_frac, vis, abertura_audio):
    """Boca de perfil pequena: labio inferior desce, sem elipse/dentes."""
    largura_v, abertura_v, redondo, _dentes = [float(v) for v in vis]
    abertura = abertura_v * abertura_audio
    if abertura < 0.05:
        return  # pausa/MBP: boca original intacta
    cx, cy = boca_frac[0] * img.width, boca_frac[1] * img.height
    # escala pela altura do sprite; boca de perfil e estreita
    meia_larg = img.height * 0.0085 * (0.45 if redondo else max(0.55, largura_v))
    descida = img.height * 0.0035 * abertura
    S = 4
    tw, th = int(meia_larg * 2.6 * S), int((descida + img.height * 0.006) * S)
    tela = Image.new("RGBA", (max(8, tw), max(8, th)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tela)
    mx, my = tela.width * 0.42, tela.height * 0.34
    pele = _pele_local(img, cx, cy)
    # cobre o sorriso original so na area da boca, tom local, borda suave
    d.ellipse([mx - meia_larg * 1.25 * S, my - img.height * 0.0028 * S,
               mx + meia_larg * 1.25 * S, my + descida * S + img.height * 0.0028 * S],
              fill=pele + (255,))
    tela = tela.filter(ImageFilter.GaussianBlur(1.2 * S / 4))
    d = ImageDraw.Draw(tela)
    if abertura > 0.18:  # interior fino entre labios
        d.pieslice([mx - meia_larg * S, my - descida * 0.25 * S,
                    mx + meia_larg * S, my + descida * 1.55 * S],
                   0, 180, fill=(110, 52, 48, 235))
    # linha dos labios: superior fixa, inferior acompanha a descida
    d.arc([mx - meia_larg * 1.05 * S, my - img.height * 0.0032 * S,
           mx + meia_larg * 1.05 * S, my + img.height * 0.0022 * S],
          10, 170, fill=(122, 64, 54, 255), width=max(2, int(0.0016 * img.height * S)))
    d.arc([mx - meia_larg * 0.95 * S, my + descida * S - img.height * 0.0026 * S,
           mx + meia_larg * 0.95 * S, my + descida * S + img.height * 0.0030 * S],
          15, 165, fill=(140, 76, 62, 255), width=max(2, int(0.0014 * img.height * S)))
    tela = tela.resize((tela.width // S, tela.height // S), Image.LANCZOS)
    img.alpha_composite(tela, (int(cx - tela.width * 0.42),
                               int(cy - tela.height * 0.34)))


def piscar_fino(img, olho_frac, nivel):
    if nivel < 0.3:
        return
    cx, cy = olho_frac[0] * img.width, olho_frac[1] * img.height
    rw = img.height * 0.0075
    d = ImageDraw.Draw(img, "RGBA")
    d.arc([cx - rw, cy - rw * 0.55, cx + rw, cy + rw * 0.75], 15, 165,
          fill=(60, 38, 28, int(235 * nivel)),
          width=max(2, img.height // 700))


def render(segmentos, saida, voz="neural", salvar_frames=True):
    saida = Path(saida).resolve(); saida.parent.mkdir(parents=True, exist_ok=True)
    poses = {n: recortar_pose(n) for n in POSES}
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
        shutil.rmtree(frames_dir, ignore_errors=True); frames_dir.mkdir(exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(wav_final), "-c:v", "libx264",
         "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-shortest", str(saida)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cache_bg, cache_sprite = {}, {}
    t_global, anterior, fade = 0.0, None, int(FPS * 0.35)
    metricas = []

    def sprite_pose(nome, altura):
        chave = (nome, altura)
        if chave not in cache_sprite:
            s = poses[nome][0]
            cache_sprite[chave] = s.resize(
                (int(s.width * altura / s.height), altura), Image.LANCZOS)
        return cache_sprite[chave]

    for si, seg in enumerate(segmentos):
        raw, sr, dur_a, dur, ini, fim, rms, janela, seq = infos[si]
        n = int(dur * FPS)
        env, atual = [], 0.0
        ref = max(1.0, np.percentile(rms, 92)) if len(rms) else 1.0
        for i in range(n):
            t = i / FPS
            idx = min(len(rms) - 1, int(t * sr / janela)) if len(rms) else 0
            alvo = float(np.clip((rms[idx] / ref - 0.10) / 0.75, 0, 1)) \
                if ini <= t <= fim else 0.0
            atual += (alvo - atual) * (0.5 if alvo > atual else 0.22)
            env.append(atual)
        # keyframes de pose: [[fracao, nome], ...] ordenados
        chaves = seg.get("poses") or [[0.0, seg.get("pose", "falando")]]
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
            # pose ativa + crossfade de 0,45s apos a troca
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
                alt_pose = int(H * float(seg.get("pose_alturas", {}).get(
                    nome, altura / H)))
                pers = sprite_pose(nome, alt_pose).copy()
                if ini <= t <= fim and fim > ini:
                    vis = params_visema(seq, (t - ini) / (fim - ini))
                    if vis[0] > 0:
                        boca_natural(pers, poses[nome][1], vis, env[i])
                piscar_fino(pers, poses[nome][2],
                            nivel_piscar(t_global + t, tempos_piscar))
                if alfa < 1.0:
                    a = np.asarray(pers).astype(float)
                    a[:, :, 3] *= alfa
                    pers = Image.fromarray(a.astype(np.uint8), "RGBA")
                # movimento natural: balanco + micro-bob na enfase da fala
                px = (W - pers.width) // 2 + int(6 * math.sin(t * 0.8 + si)) \
                    + int(float(seg.get("desloc_x", 0)) * W)
                py = int(H * float(seg.get("pose_topos", {}).get(
                    nome, seg.get("topo_frac", 0.02)))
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
                         "poses": chaves,
                         "abertura_media": round(float(np.mean(env)), 3),
                         "abertura_max": round(float(np.max(env)), 3)})
        t_global += dur
    proc.stdin.close(); proc.wait()
    resultado = {"saida": str(saida), "duracao_s": round(total, 1),
                 "segmentos": len(segmentos), "voz": voz,
                 "rig": "poses-3-4-keyframes-inteiras", "metricas": metricas}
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
