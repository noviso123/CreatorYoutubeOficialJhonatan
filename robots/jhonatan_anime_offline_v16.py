#!/usr/bin/env python3
"""v16 plano unico limpo (ciclo15).

Feedback Jhonatan 07/12/2026 ~18h27 sobre exemplo v15: cheio de
buraco/falha, todo travado, bugado. Causas achadas inspecionando frames:
1. troca corpo->selfie->painel com crossfade fantasma e salto de escala;
2. painel quarto_integrado com rosto gigante e faixa de legenda preta
   cortando o corpo no meio (parece buraco/desconexao);
3. tremida de alta frequencia (senos 5-9 Hz) no painel/sprite inteiro;
4. ancora da boca do sprite selfie_braco_gesto fora do centro da boca
   (0,44/0,305; centro real medido em zoom 0,484/0,329);
5. alfa duro (0/255, sem semitransparencia) = borda serrilhada/halo.

v16: UM plano so, uma pose so (selfie_braco_gesto), sem crossfade, sem
painel, cabeca inteira no quadro, push-in lento e balanco suave de baixa
frequencia subpixel (supersample), alfa com buracos internos preenchidos
e borda suavizada, boca exatamente no centro medido da boca, legenda so
da fala embaixo sem cortar o corpo. Sem warp/deformar, tudo 2D.
"""
import argparse, json, math, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline import fonte
from jhonatan_anime_offline_v3 import (linha_visemas, params_visema,
    _fala_info, _ler_wav, piscadas, nivel_piscar)
from jhonatan_anime_offline_v5 import piscar_fino
from jhonatan_anime_offline_v7 import CENARIOS

W, H, FPS, SS = 720, 1280, 24, 2
ROOT = Path(__file__).resolve().parents[1]
SPRITE = ROOT / "content/jhonatan-anime-offline/poses-v8/sprites/selfie_braco_gesto.png"
BOCA = (0.484, 0.329)   # centro real da boca, medido em zoom ciclo15
OLHO = (0.50, 0.225)


def sprite_limpo():
    """Preenche buracos internos do alfa e suaviza a borda serrilhada."""
    from scipy import ndimage
    im = Image.open(SPRITE).convert("RGBA")
    arr = np.asarray(im).astype(np.uint8)
    alfa = arr[:, :, 3]
    solido = ndimage.binary_fill_holes(alfa > 0)
    buraco = solido & (alfa == 0)
    if buraco.any():  # cor do vizinho solido mais proximo
        _, idx = ndimage.distance_transform_edt(alfa == 0, return_indices=True)
        arr[buraco] = arr[idx[0][buraco], idx[1][buraco]]
        arr[buraco, 3] = 255
    im = Image.fromarray(arr, "RGBA")
    a = im.split()[3].filter(ImageFilter.GaussianBlur(0.9))
    im.putalpha(a)
    return im


def boca_v16(img, vis, abertura_audio):
    """Boca sincronizada frame a frame (ciclo15, prioridade Jhonatan).

    O sprite vem com sorriso aberto: sem redesenhar o estado fechado, a
    boca fica aberta na pausa/fonema fechado e a sincronia nao existe
    visualmente. Aqui, durante a fala, a boca e redesenhada sempre:
    fechada (linha) com abertura ~0, abrindo proporcional a
    abertura_efetiva do alinhamento (visema x envelope do audio, sem
    suavizacao extra que atrasa). Fora da fala, sorriso original.
    """
    largura_v, abertura_v, redondo, _ = [float(v) for v in vis]
    abertura = float(np.clip(abertura_audio, 0, 1))
    cx, cy = BOCA[0] * img.width, BOCA[1] * img.height
    meia = img.width * 0.054 * (0.55 if redondo else max(0.72, largura_v))
    # apaga o sorriso original clonando a pele acima da boca (textura e
    # sombreamento reais), com mascara radial bem suave p/ nao virar
    # remendo/buraco visivel
    pw, ph = int(meia * 2.35), int(img.height * 0.062)
    fonte_pele = img.crop((int(cx - pw / 2), int(cy - ph * 1.55),
                           int(cx + pw / 2), int(cy - ph * 0.55))) \
        .transpose(Image.FLIP_TOP_BOTTOM)
    mascara = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mascara).ellipse(
        [pw * 0.08, ph * 0.08, pw * 0.92, ph * 0.92], fill=255)
    mascara = mascara.filter(ImageFilter.GaussianBlur(ph * 0.22))
    img.paste(fonte_pele, (int(cx - pw / 2), int(cy - ph / 2)), mascara)
    d = ImageDraw.Draw(img, "RGBA")
    if abertura < 0.06:  # fechada: linha dos labios
        d.arc([cx - meia, cy - img.height * 0.010, cx + meia,
               cy + img.height * 0.012], 15, 165,
              fill=(122, 64, 54, 255),
              width=max(2, int(img.height * 0.0035)))
        return
    alto = img.height * 0.030 * abertura + 2
    d.pieslice([cx - meia, cy - alto * 0.55, cx + meia, cy + alto * 1.25],
               0, 180, fill=(96, 42, 38, 240))
    d.pieslice([cx - meia * 0.92, cy - alto * 0.55,
                cx + meia * 0.92, cy + alto * 0.35],
               0, 180, fill=(250, 248, 244, 240))
    d.arc([cx - meia * 0.95, cy + alto * 0.55, cx + meia * 0.95,
           cy + alto * 1.45], 15, 165, fill=(150, 84, 66, 255),
          width=max(2, int(img.height * 0.003)))


def legenda_baixo(frame, texto):
    f = fonte(34); d = ImageDraw.Draw(frame, "RGBA")
    linhas, atual = [], []
    for palavra in texto.split():
        teste = " ".join(atual + [palavra])
        if d.textlength(teste, font=f) > W - 80 and atual:
            linhas.append(" ".join(atual)); atual = [palavra]
        else:
            atual.append(palavra)
    if atual:
        linhas.append(" ".join(atual))
    th = len(linhas) * 44
    y0 = H - th - 46
    d.rounded_rectangle([28, y0 - 14, W - 28, y0 + th + 12], radius=18,
                        fill=(0, 0, 0, 150))
    for li, linha in enumerate(linhas):
        tw = d.textlength(linha, font=f)
        d.text(((W - tw) / 2, y0 + li * 44), linha, font=f,
               fill=(255, 255, 255, 255))
    return frame


def render(roteiro, saida):
    saida = Path(saida).resolve(); saida.parent.mkdir(parents=True, exist_ok=True)
    dur = float(roteiro.get("duracao", 10.0)); n = int(dur * FPS)
    audio = Path(roteiro["audio"])
    if not audio.is_absolute():
        audio = ROOT / audio
    raw, sr, _ = _ler_wav(audio)
    ini, fim, rms, janela = _fala_info(raw, sr)
    seq = linha_visemas(roteiro["texto"])
    alinhamento = None
    if roteiro.get("alinhamento_visema"):
        caminho_al = ROOT / roteiro["alinhamento_visema"]
        dados_al = json.loads(caminho_al.read_text(encoding="utf-8"))
        alinhamento = dados_al["frames"] if isinstance(dados_al, dict) else dados_al
    env, atual = [], 0.0
    ref = max(1.0, np.percentile(rms, 92)) if len(rms) else 1.0
    for i in range(n):
        t = i / FPS
        idx = min(len(rms) - 1, int(t * sr / janela)) if len(rms) else 0
        alvo = float(np.clip((rms[idx] / ref - 0.10) / 0.75, 0, 1)) \
            if ini <= t <= fim else 0.0
        atual += (alvo - atual) * (0.55 if alvo > atual else 0.35)
        env.append(atual)

    def vis_frame(i, t):
        if alinhamento is not None and i < len(alinhamento):
            e = alinhamento[i]
            if isinstance(e, dict) and "largura" in e:
                return np.array([e["largura"], e["abertura"],
                                 e.get("arredondado", e.get("redondo", 0.0)),
                                 e.get("abertura_efetiva", 0.0)], float)
        if ini <= t <= fim and fim > ini:
            return params_visema(seq, (t - ini) / (fim - ini))
        return np.zeros(4)

    # Fundo: quarto manha aprovado, recorte vertical sem a TV preta
    bg_src = Image.open(CENARIOS["quarto_manha"]).convert("RGB")
    alvo_w = int(bg_src.height * W / H)
    x0 = int(bg_src.width * 0.30)
    bg = bg_src.crop((x0, 0, x0 + alvo_w, bg_src.height)) \
        .resize((W * SS, H * SS), Image.LANCZOS).convert("RGBA")
    sprite = sprite_limpo()
    tempos_piscar = piscadas(dur)
    frames_dir = saida.with_suffix(".frames")
    shutil.rmtree(frames_dir, ignore_errors=True); frames_dir.mkdir(exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(audio), "-c:v", "libx264",
         "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-t", str(dur), str(saida)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for i in range(n):
        t = i / FPS
        fr = bg.copy()
        # push-in lento com easing + balanco suave (baixa frequencia)
        p = t / dur
        ease = p * p * (3 - 2 * p)
        escala = 1.0 + 0.055 * ease
        altura = int(1030 * SS * escala)
        pers = sprite.resize(
            (max(1, int(sprite.width * altura / sprite.height)), altura),
            Image.LANCZOS)
        vis = vis_frame(i, t)
        if ini - 0.05 <= t <= fim + 0.10:
            # abertura_efetiva do alinhamento, sem suavizacao extra
            boca_v16(pers, vis, vis[3] if alinhamento is not None
                     else float(vis[1] * env[i]))
        piscar_fino(pers, OLHO, nivel_piscar(t, tempos_piscar))
        px = int((W * SS - pers.width) / 2 - 72 * SS
                 + 7 * SS * math.sin(t * 1.55))
        py = int(120 * SS - 40 * SS * ease + 5 * SS * math.sin(t * 2.2))
        fr.alpha_composite(pers, (px, py))
        fr = fr.resize((W, H), Image.LANCZOS)
        fr = legenda_baixo(fr, roteiro["texto"])
        if i % 12 == 0 or i == n - 1:
            fr.convert("RGB").save(frames_dir / f"f{i:04d}.jpg", quality=90)
        proc.stdin.write(fr.convert("RGB").tobytes())
    proc.stdin.close(); proc.wait()
    resultado = {"saida": str(saida), "duracao_s": dur, "frames": n,
                 "motor": "v16-plano-unico-limpo-ciclo15", "audio": str(audio)}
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
