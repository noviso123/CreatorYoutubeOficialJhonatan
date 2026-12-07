#!/usr/bin/env python3
"""v15 movimento continuo + ancoras de boca corrigidas (ciclo14).

Feedback Jhonatan 07/12/2026 ~17h29 orla/story6 v14: travado, nada
acontece, boca na camisa. v15: bob/sway/pan/zoom continuos (corpo
inteiro/painel inteiro, sem warp/deformar), ancoras de boca corrigidas
por conferencia visual sprite/painel (contato ciclo14), boca nunca fora
do rosto (costas escala 0). Nota de paridade nao e qualidade percebida.

Base v14 alinhamento fonema/visema por frame (ciclo13, clone exato).

Igual v13 + chave opcional "alinhamento_visema" no roteiro: JSON com
params de visema por frame (240) vindos do alinhamento DTW clone->original
(robots/voz_miles_alinhamento.py), p/ visema certo no frame certo em vez
da distribuicao uniforme do texto sobre a fala. Sem a chave, v13.

Varios keyframes integrados do mesmo plano (orla andando sem quiosque,
cozinha executando, apresentacao gestos, treino cortes, noite);
transicao painel->painel curta (chave "transicao", padrao 0,12s) ou
corte seco ("corte": true) p/ nao gerar fantasma nem deformar.

Chave com "painel": personagem ja integrado no cenario/escala do plano
(apresentacao pessoas atras dos ombros, orla sem quiosque, noite ponte,
cozinha/quarto/treino selfie), zoom/pan suaves do painel inteiro, boca/
olho do indice dos paineis, crossfade 0,25s painel<->sprite. Sem painel,
comportamento v10. Travas: sem warp/deformar membro, tudo 2D.

Diferencas p/ v7: sprites poses-v8 (selfie braco estendido 3/4 inclinado,
sentado joelhos dobrados, perfil cozinhando/despejando, costas, treino
rosca/polia/supino) com boca/olho/escala do indice.json; crossfade curto
0,12s ou corte seco por chave ("corte": true, ex. cortes do treino) p/
matar o fantasma; faixa de legenda no tamanho/posicao do original
(fonte 30, y 0,66H); giro leve do corpo inteiro por chave ("giro" graus,
interpolado, quantizado) sem deformar. Travas: sprite inteira, sem
warp/escala nao-uniforme/corte de membro, tudo 2D, boca pequena por
visema+amplitude, pausa = boca original. Fallback: poses v6 pelo nome.
"""
import argparse, json, math, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline import cover, fonte
from jhonatan_anime_offline_v3 import (CENARIOS_V3, linha_visemas,
    params_visema, _fala_info, _ler_wav, legenda_original, piscadas,
    nivel_piscar, _suave)
from jhonatan_anime_offline_v5 import _pele_local, piscar_fino
from jhonatan_anime_offline_v6 import POSES as POSES_V6, SPRITES as SPRITES_V6
from jhonatan_anime_offline_v7 import CENARIOS, regata_azul, legenda_caixinha, _interp

W, H, FPS = 720, 1280, 24
ROOT = Path(__file__).resolve().parents[1]
SPRITES_V8 = ROOT / "content/jhonatan-anime-offline/poses-v8/sprites"
INDICE_V8 = ROOT / "content/jhonatan-anime-offline/poses-v8/indice.json"
SPRITES_V9 = ROOT / "content/jhonatan-anime-offline/poses-v9/sprites"
INDICE_V9 = ROOT / "content/jhonatan-anime-offline/poses-v9/indice.json"
PAINEIS = ROOT / "content/jhonatan-anime-offline/assets-ciclo8/paineis"
for _nome in ("orla_tracking", "areia_pessoas", "orla_noite_feira",
              "orla_noite_ponte", "cozinha_bancada_ovos",
              "cozinha_bancada_cafe", "quarto_ciclo8", "academia_ciclo8"):
    CENARIOS[_nome] = PAINEIS / f"{_nome}.jpg"
PAINEIS9 = ROOT / "content/jhonatan-anime-offline/assets-ciclo9/paineis"
for _nome in ("areia_proximas", "orla_parallax"):
    CENARIOS[_nome] = PAINEIS9 / f"{_nome}.jpg"
PAINEIS10 = ROOT / "content/jhonatan-anime-offline/assets-ciclo10/paineis-integrados"
PAINEIS11 = ROOT / "content/jhonatan-anime-offline/assets-ciclo11/paineis-sequencia"
PAINEIS12 = ROOT / "content/jhonatan-anime-offline/assets-ciclo12/paineis-intermediarios"
INDICE_PAINEL = json.loads((PAINEIS10 / "indice.json").read_text(encoding="utf-8"))
INDICE_PAINEL.update(json.loads((PAINEIS11 / "indice.json").read_text(encoding="utf-8")))
INDICE_PAINEL.update(json.loads((PAINEIS12 / "indice.json").read_text(encoding="utf-8")))
PAINEL_DIRS = (PAINEIS12, PAINEIS11, PAINEIS10)


def _indice():
    indice = {}
    for caminho in (INDICE_V8, INDICE_V9):
        if caminho.exists():
            indice.update(json.loads(caminho.read_text(encoding="utf-8")))
    return indice


INDICE = _indice()
# Correcoes de ancora conferidas visualmente ciclo14 (contato marcadores):
# boca exatamente no rosto, nunca camisa/pescoco/bochecha/testa.
CORRECOES_BOCA_SPRITE = {
    "selfie_sentado_gym": (0.62, 0.315), "aponta_indicador": (0.54, 0.345),
    "selfie_regata_azul_acena": (0.50, 0.285), "selfie_regata_acena": (0.60, 0.36),
    "perfil_cozinhando": (0.24, 0.175), "perfil_despejando": (0.47, 0.17),
    "perfil_despejando_v9": (0.74, 0.245), "perfil_cozinhando_v9": (0.76, 0.24),
    "sentado_cama_prato": (0.58, 0.265), "sentado_cama_prato_v9": (0.52, 0.265),
    "treino_supino": (0.66, 0.375),
}
for _k, _v in CORRECOES_BOCA_SPRITE.items():
    if _k in INDICE:
        INDICE[_k] = dict(INDICE[_k], boca=list(_v))
CORRECOES_BOCA_PAINEL = {
    "orla_seq_passo1": (0.50, 0.155), "orla_seq_passo2": (0.50, 0.165),
    "orla_integrado": (0.50, 0.17), "story6_corpo": (0.50, 0.26),
    "orla_fim1": (0.50, 0.245), "orla_fim2": (0.50, 0.245),
    "story1_corpo2": (0.43, 0.245), "apres_gesto2": (0.56, 0.345),
    "apres_aponta2": (0.53, 0.325), "noite2_gesto2": (0.52, 0.445),
    "noite2_repouso2": (0.54, 0.43), "story6_acena": (0.60, 0.385),
    "quarto_integrado": (0.50, 0.575), "cozinha_integrado": (0.50, 0.55),
    "treino_integrado": (0.48, 0.525),
}
for _k, _v in CORRECOES_BOCA_PAINEL.items():
    if _k in INDICE_PAINEL:
        INDICE_PAINEL[_k] = dict(INDICE_PAINEL[_k], boca=list(_v))


def boca_v8(img, boca_frac, vis, abertura_audio, escala=1.0):
    if escala <= 0:
        return
    largura_v, abertura_v, redondo, _ = [float(v) for v in vis]
    abertura = abertura_v * abertura_audio
    if abertura < 0.05:
        return
    cx, cy = boca_frac[0] * img.width, boca_frac[1] * img.height
    meia = img.height * 0.020 * escala * (0.45 if redondo else max(0.6, largura_v))
    descida = img.height * 0.011 * escala * abertura
    S = 4
    tela = Image.new("RGBA", (max(4, int(meia * 3 * S)),
                              max(4, int((descida + img.height * 0.016 * escala) * S))),
                     (0, 0, 0, 0))
    d = ImageDraw.Draw(tela)
    mx, my = tela.width / 2, tela.height * 0.36
    pele = _pele_local(img, cx, cy)
    d.ellipse([mx - meia * 1.3 * S, my - img.height * 0.007 * escala * S,
               mx + meia * 1.3 * S, my + descida * S + img.height * 0.007 * escala * S],
              fill=pele + (255,))
    tela = tela.filter(ImageFilter.GaussianBlur(1.0))
    d = ImageDraw.Draw(tela)
    if abertura > 0.15:
        d.pieslice([mx - meia * S, my - descida * 0.3 * S,
                    mx + meia * S, my + descida * 1.6 * S],
                   0, 180, fill=(105, 48, 44, 240))
    d.arc([mx - meia * 1.05 * S, my - img.height * 0.006 * escala * S,
           mx + meia * 1.05 * S, my + img.height * 0.004 * escala * S],
          10, 170, fill=(122, 64, 54, 255),
          width=max(2, int(0.0022 * img.height * escala * S)))
    d.arc([mx - meia * 0.95 * S, my + descida * S - img.height * 0.005 * escala * S,
           mx + meia * 0.95 * S, my + descida * S + img.height * 0.006 * escala * S],
          15, 165, fill=(140, 76, 62, 255),
          width=max(2, int(0.002 * img.height * escala * S)))
    tela = tela.resize((max(1, tela.width // S), max(1, tela.height // S)),
                       Image.LANCZOS)
    img.alpha_composite(tela, (int(cx - tela.width / 2),
                               int(cy - tela.height * 0.36)))


def legenda_faixa_v8(frame, texto):
    """Faixa como no original: fonte menor, mais embaixo, 3 linhas."""
    f = fonte(30); d = ImageDraw.Draw(frame, "RGBA")
    linhas, atual = [], []
    for palavra in texto.split():
        teste = " ".join(atual + [palavra])
        if d.textlength(teste, font=f) > W - 90 and atual:
            linhas.append(" ".join(atual)); atual = [palavra]
        else:
            atual.append(palavra)
    if atual:
        linhas.append(" ".join(atual))
    th = len(linhas) * 40; y0 = int(H * 0.66)
    d.rectangle([0, y0, W, y0 + th + 26], fill=(0, 0, 0, 150))
    for li, linha in enumerate(linhas):
        tw = d.textlength(linha, font=f)
        d.text(((W - tw) / 2, y0 + 13 + li * 40), linha, font=f,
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
        caminho_al = Path(roteiro["alinhamento_visema"])
        if not caminho_al.is_absolute():
            caminho_al = ROOT / caminho_al
        dados_al = json.loads(caminho_al.read_text(encoding="utf-8"))
        alinhamento = dados_al["frames"] if isinstance(dados_al, dict) else dados_al
    env, atual = [], 0.0
    ref = max(1.0, np.percentile(rms, 92)) if len(rms) else 1.0
    for i in range(n):
        t = i / FPS
        idx = min(len(rms) - 1, int(t * sr / janela)) if len(rms) else 0
        alvo = float(np.clip((rms[idx] / ref - 0.10) / 0.75, 0, 1)) \
            if ini <= t <= fim else 0.0
        atual += (alvo - atual) * (0.9 if alvo > atual else 0.7)
        env.append(atual)
    def vis_frame(i, t):
        if alinhamento is not None and i < len(alinhamento):
            e = alinhamento[i]
            if isinstance(e, dict) and "largura" in e:
                return np.array([e["largura"], e["abertura"],
                                 e.get("redondo", e.get("arredondado", 0.0)), e.get("dentes", 0.0)], float)
            from jhonatan_anime_offline_v3 import VISEMAS
            return np.array(VISEMAS.get(e.get("visema", "P") if isinstance(e, dict) else e,
                                        VISEMAS["P"]), float)
        if ini <= t <= fim and fim > ini:
            return params_visema(seq, (t - ini) / (fim - ini))
        return np.zeros(4)

    sprites, cache_bg, cache_sprite = {}, {}, {}

    def sprite(nome, azul):
        chave = (nome, azul)
        if chave not in sprites:
            caminho = SPRITES_V9 / f"{nome}.png"
            if not caminho.exists():
                caminho = SPRITES_V8 / f"{nome}.png"
            if not caminho.exists():
                caminho = SPRITES_V6 / f"{nome}.png"
            s = Image.open(caminho).convert("RGBA")
            sprites[chave] = regata_azul(s) if azul else s
        return sprites[chave]

    def sprite_altura(nome, azul, altura, giro):
        chave = (nome, azul, altura, giro)
        if chave not in cache_sprite:
            s = sprite(nome, azul)
            s = s.resize((max(1, int(s.width * altura / s.height)), altura),
                         Image.LANCZOS)
            if giro:
                s = s.rotate(giro, resample=Image.BICUBIC, expand=True)
            cache_sprite[chave] = s
        return cache_sprite[chave]

    def boca_olho(nome):
        if nome in INDICE:
            e = INDICE[nome]
            return tuple(e["boca"]), tuple(e["olho"]), float(e.get("boca_escala", 1.0))
        boca, olho = POSES_V6[nome]
        return boca, olho, 1.0

    chaves = roteiro["chaves"]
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
        idx_ativa = max(j for j, k in enumerate(chaves) if k["t"] <= t)
        ativa = chaves[idx_ativa]
        anterior = chaves[idx_ativa - 1] if idx_ativa else None
        mistura = 1.0
        if anterior and ativa["pose"] != anterior["pose"] \
                and not ativa.get("corte"):
            mistura = min(1.0, (t - ativa["t"]) / 0.12)
        nome_bg = ativa.get("cenario", "orla")
        zoom_bg = _interp(chaves, t, "fundo_zoom", 1.16)
        chave_bg = (nome_bg, round(zoom_bg, 2))
        if chave_bg not in cache_bg:
            src = Image.open(CENARIOS[nome_bg]).convert("RGB")
            cache_bg[chave_bg] = cover(src, int(W * zoom_bg), int(H * zoom_bg))
        grande = cache_bg[chave_bg]
        mx, my = max(0, grande.width - W), max(0, grande.height - H)
        bx = int(mx * _interp(chaves, t, "fundo_x", 0.5))
        by = int(my * _interp(chaves, t, "fundo_y", 0.3))
        fr = grande.crop((bx, by, bx + W, by + H)).convert("RGBA")
        # Parallax de 1o plano (ciclo9): faixa inferior do mesmo painel
        # ampliada e deslocada mais rapido que o fundo (quiosque/pessoas/
        # coqueiros na orla; areia/guarda-sois na apresentacao), com
        # gradiente alfa na borda superior. Nao deforma o personagem.
        p_frac = _interp(chaves, t, "parallax_frac", 0.0)
        if p_frac > 0.01:
            p_zoom = zoom_bg * _interp(chaves, t, "parallax_zoom", 1.35)
            chave_p = (nome_bg, "parallax", round(p_zoom, 2))
            if chave_p not in cache_bg:
                src = Image.open(CENARIOS[nome_bg]).convert("RGB")
                cache_bg[chave_p] = cover(src, int(W * p_zoom),
                                          int(H * p_zoom))
            gp = cache_bg[chave_p]
            mxp, myp = max(0, gp.width - W), max(0, gp.height - H)
            vel = _interp(chaves, t, "parallax_vel", 1.8)
            fx = _interp(chaves, t, "fundo_x", 0.5)
            px_bg = int(mxp * min(1.0, max(0.0, 0.5 + (fx - 0.5) * vel)))
            py_bg = int(myp * _interp(chaves, t, "parallax_y", 1.0))
            faixa_h = int(H * p_frac)
            faixa = gp.crop((px_bg, py_bg + H - faixa_h,
                             px_bg + W, py_bg + H)).convert("RGBA")
            alfa = np.asarray(faixa).astype(float)
            grad = np.clip(np.linspace(0, 1, faixa_h) * 3, 0, 1)
            alfa[:, :, 3] *= grad[:, None]
            fr.alpha_composite(Image.fromarray(alfa.astype(np.uint8),
                                               "RGBA"), (0, H - faixa_h))
        altura = int(H * _interp(chaves, t, "altura_frac", 1.0)
                     * (1 + 0.010 * math.sin(t * 2.2) + 0.004 * math.sin(t * 4.4)))
        topo = _interp(chaves, t, "topo_frac", 0.02)
        desloc = _interp(chaves, t, "desloc_x", 0.0)
        giro = round(_interp(chaves, t, "giro", 0.0) * 4) / 4

        def compor(chave_pose, alfa):
            nome = chave_pose["pose"]; azul = bool(chave_pose.get("regata_azul"))
            pers = sprite_altura(nome, azul, altura, giro).copy()
            boca, olho, escala = boca_olho(nome)
            vis = vis_frame(i, t)
            if vis[0] > 0:
                boca_v8(pers, boca, vis, env[i], escala)
            piscar_fino(pers, olho, nivel_piscar(t, tempos_piscar))
            if alfa < 1.0:
                a = np.asarray(pers).astype(float); a[:, :, 3] *= alfa
                pers = Image.fromarray(a.astype(np.uint8), "RGBA")
            px = (W - pers.width) // 2 + int(desloc * W) + int(14 * math.sin(t * 2.2) + 6 * math.sin(t * 5.1))
            py = int(H * topo + 13 * math.sin(t * 4.4) + 5 * math.sin(t * 9.0) - 8 * env[i])
            return pers, px, py

        if anterior and mistura < 1.0:
            p0, x0, y0 = compor(anterior, 1.0 - _suave(mistura))
            fr.alpha_composite(p0, (x0, y0))
        pers, px, py = compor(ativa, _suave(mistura) if anterior else 1.0)
        fr.alpha_composite(pers, (px, py))
        def quadro_painel(chave_p):
            nome_p = chave_p["painel"]
            zoom_p = _interp(chaves, t, "fundo_zoom", 1.0) * (1 + 0.012 * math.sin(t * 1.6) + 0.02 * (t / max(dur, 1)))
            chave_cache = (nome_p, "painel", round(zoom_p, 2))
            if chave_cache not in cache_bg:
                caminho_p = next(d / f"{nome_p}.jpg" for d in PAINEL_DIRS
                                 if (d / f"{nome_p}.jpg").exists())
                src = Image.open(caminho_p).convert("RGB")
                cache_bg[chave_cache] = cover(src, int(W * zoom_p),
                                              int(H * zoom_p))
            grande_p = cache_bg[chave_cache]
            mxp, myp = max(0, grande_p.width - W), max(0, grande_p.height - H)
            bxp = int(mxp * _interp(chaves, t, "fundo_x", 0.5)
                      + 16 * math.sin(t * 2.2) + 6 * math.sin(t * 5.3))
            byp = int(myp * _interp(chaves, t, "fundo_y", 0.35)
                      + 14 * math.sin(t * 4.4) + 5 * math.sin(t * 8.7))
            bxp = min(max(0, bxp), mxp); byp = min(max(0, byp), myp)
            quadro = grande_p.crop((bxp, byp, bxp + W, byp + H)).convert("RGBA")
            info = INDICE_PAINEL[nome_p]
            boca_px = (info["boca"][0] * grande_p.width - bxp) / W
            boca_py = (info["boca"][1] * grande_p.height - byp) / H
            olho_px = (info["olho"][0] * grande_p.width - bxp) / W
            olho_py = (info["olho"][1] * grande_p.height - byp) / H
            vis = vis_frame(i, t)
            if vis[0] > 0:
                boca_v8(quadro, (boca_px, boca_py), vis, env[i],
                        float(info.get("boca_escala", 1.0)) * zoom_p)
            piscar_fino(quadro, (olho_px, olho_py),
                        nivel_piscar(t, tempos_piscar))
            return quadro

        if ativa.get("painel"):
            quadro_p = quadro_painel(ativa)
            if anterior and anterior.get("painel") \
                    and anterior["painel"] != ativa["painel"] \
                    and not ativa.get("corte"):
                # sequencia do mesmo plano: transicao curta anti-fantasma
                dur_tr = float(ativa.get("transicao", 0.12))
                mistura_p = _suave(min(1.0, (t - ativa["t"]) / dur_tr))
                fr = Image.blend(quadro_painel(anterior), quadro_p, mistura_p) \
                    if mistura_p < 1.0 else quadro_p
            elif anterior and not anterior.get("painel"):
                mistura_p = _suave(min(1.0, (t - ativa["t"]) / 0.25))
                fr = Image.blend(fr, quadro_p, mistura_p)
            else:
                fr = quadro_p
        elif anterior and anterior.get("painel"):
            mistura_p = _suave(min(1.0, (t - ativa["t"]) / 0.25))
            fr = Image.blend(quadro_painel(anterior), fr, mistura_p)
        estilo = roteiro.get("legenda_estilo", "rodape")
        frases = roteiro.get("legenda_frases") or []
        texto_leg = next((f[2] for f in frases if f[0] <= t <= f[1]), "")
        if estilo == "faixa":
            fr = legenda_faixa_v8(fr, roteiro["texto"])
        elif estilo == "caixinha":
            fr = legenda_caixinha(fr, texto_leg)
        elif texto_leg:
            fr = legenda_original(fr, texto_leg)
        if i in (0, n // 4, n // 2, (3 * n) // 4, n - 1):
            fr.convert("RGB").save(frames_dir / f"f{i:04d}.jpg", quality=90)
        proc.stdin.write(fr.convert("RGB").tobytes())
    proc.stdin.close(); proc.wait()
    resultado = {"saida": str(saida), "duracao_s": dur, "frames": n,
                 "motor": "v15-movimento-continuo-boca-rosto-ciclo14", "audio": str(audio)}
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
