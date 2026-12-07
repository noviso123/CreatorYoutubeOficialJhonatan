#!/usr/bin/env python3
"""Ciclo8: fatia folhas geradas (cenarios por plano + poses v9 corrigidas).

Cenarios: 8 paineis em assets-ciclo8/paineis/ (orla tracking, areia c/
pessoas, feira noite, ponte noite, cozinha bancada ovos/cafe, quarto,
academia). Poses v9: 8 sprites alfa em poses-v9/sprites/ (selfie sentado
GYM inclinado, sentado chao pes visiveis, aponta indicador, sentado cama
prato+caneca pes visiveis, perfil cozinhando frigideira apoiada, perfil
despejando apoiado, caminhando perfil regata azul, selfie regata azul
acena) + indice.json boca/olho. Fundo branco removido so onde conectado
a borda (flood), sem warp/corte de membro. Desvios registrados no
relatorio do ciclo (rotulos das folhas ficam fora do recorte).
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline"
FOLHA_A = BASE / ("assets-ciclo8/media-generation-cenarios-ciclo8-folha-a-"
                  "orla-p-0-009053ef-0704-4b71-bc3e-166fb952d65b.webp")
FOLHA_B = BASE / ("assets-ciclo8/media-generation-cenarios-ciclo8-folha-b-"
                  "cozinh-0-e147f6f7-0963-43f6-99df-42a025cf486c.webp")
POSES_A = BASE / ("poses-v9/media-generation-poses-v9-folha-a-sentado-"
                  "apont-0-9c44209c-d1b2-4642-9ca6-a32df0ca268f.webp")
POSES_B = BASE / ("poses-v9/media-generation-poses-v9-folha-b-cozinha-"
                  "orla-0-6ea14809-5074-4b7c-b42d-502cb7018c8a.webp")


def paineis(img, xs, largura, y0, y1):
    W, H = img.size
    return [img.crop((int(x * W), int(y0 * H),
                      int((x + largura) * W), int(y1 * H))) for x in xs]


def alfa_fundo_branco(img, limiar=240):
    a = np.asarray(img.convert("RGB")).astype(int)
    branco = (a.min(2) > limiar) & ((a.max(2) - a.min(2)) < 26)
    rot, _ = ndimage.label(branco)
    borda = set(np.unique(np.concatenate(
        [rot[0], rot[-1], rot[:, 0], rot[:, -1]]))) - {0}
    fundo = np.isin(rot, list(borda))
    alfa = np.where(fundo, 0, 255).astype(np.uint8)
    alfa = np.asarray(Image.fromarray(alfa).filter(
        ImageFilter.GaussianBlur(0.8)))
    out = np.dstack([a.astype(np.uint8), alfa])
    ys, xs = np.where(alfa > 10)
    return Image.fromarray(
        out[ys.min():ys.max() + 1, xs.min():xs.max() + 1], "RGBA")


def main():
    paineis_dir = BASE / "assets-ciclo8/paineis"
    paineis_dir.mkdir(parents=True, exist_ok=True)
    nomes_a = ["orla_tracking", "areia_pessoas", "orla_noite_feira",
               "orla_noite_ponte"]
    img = Image.open(FOLHA_A).convert("RGB")
    for nome, p in zip(nomes_a, paineis(img, [0, .25, .5, .75], .25, 0, 1)):
        p.save(paineis_dir / f"{nome}.jpg", quality=92)
        print("cenario", nome, p.size)
    nomes_b = ["cozinha_bancada_ovos", "cozinha_bancada_cafe",
               "quarto_ciclo8", "academia_ciclo8"]
    img = Image.open(FOLHA_B).convert("RGB")
    for nome, p in zip(nomes_b, paineis(
            img, [.018, .261, .507, .752], .225, .054, .946)):
        p.save(paineis_dir / f"{nome}.jpg", quality=92)
        print("cenario", nome, p.size)

    sprites_dir = BASE / "poses-v9/sprites"
    sprites_dir.mkdir(parents=True, exist_ok=True)
    poses = [
        ("selfie_sentado_gym", POSES_A, [.016, .259, .502, .745], .228,
         .085, .862, 0, (0.42, 0.34), (0.42, 0.26), 1.0),
        ("sentado_chao_gym", POSES_A, [.016, .259, .502, .745], .228,
         .085, .862, 1, (0.50, 0.27), (0.50, 0.21), 0.85),
        ("aponta_indicador", POSES_A, [.016, .259, .502, .745], .228,
         .085, .862, 2, (0.50, 0.33), (0.50, 0.25), 1.0),
        ("sentado_cama_prato_v9", POSES_A, [.016, .259, .502, .745], .228,
         .085, .862, 3, (0.55, 0.25), (0.55, 0.19), 0.8),
        ("perfil_cozinhando_v9", POSES_B, [0, .25, .5, .75], .25,
         0, .80, 0, (0.72, 0.22), (0.70, 0.18), 0.35),
        ("perfil_despejando_v9", POSES_B, [0, .25, .5, .75], .25,
         0, .80, 1, (0.68, 0.22), (0.66, 0.18), 0.35),
        ("caminhando_perfil_v9", POSES_B, [0, .25, .5, .75], .25,
         0, .80, 2, (0.60, 0.145), (0.59, 0.115), 0.35),
        ("selfie_regata_azul_acena", POSES_B, [0, .25, .5, .75], .25,
         0, .80, 3, (0.55, 0.27), (0.55, 0.21), 1.0),
    ]
    indice, contato = {}, []
    for nome, folha, xs, larg, y0, y1, idx, boca, olho, escala in poses:
        painel = paineis(Image.open(folha).convert("RGB"),
                         xs, larg, y0, y1)[idx]
        painel = painel.crop((5, 5, painel.width - (23 if nome == 'caminhando_perfil_v9' else 5), painel.height - 5))
        sprite = alfa_fundo_branco(painel, 222)
        sprite.save(sprites_dir / f"{nome}.png")
        indice[nome] = {"boca": list(boca), "olho": list(olho),
                        "boca_escala": escala}
        print("sprite", nome, sprite.size)
        mini = sprite.copy(); mini.thumbnail((260, 380))
        contato.append((nome, mini))
    (BASE / "poses-v9/indice.json").write_text(
        json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    folha = Image.new("RGB", (4 * 270, 2 * 420), (240, 240, 240))
    d = ImageDraw.Draw(folha)
    for i, (nome, mini) in enumerate(contato):
        x, y = (i % 4) * 270, (i // 4) * 420
        folha.paste(mini, (x + 5, y + 25), mini)
        d.text((x + 8, y + 5), nome, fill=(0, 0, 0))
    folha.save(BASE / "poses-v9/contato-sprites-v9.jpg", quality=90)
    cen = Image.new("RGB", (4 * 270, 2 * 500), (240, 240, 240))
    d = ImageDraw.Draw(cen)
    for i, nome in enumerate(nomes_a + nomes_b):
        p = Image.open(paineis_dir / f"{nome}.jpg")
        p.thumbnail((260, 470))
        x, y = (i % 4) * 270, (i // 4) * 500
        cen.paste(p, (x + 5, y + 25)); d.text((x + 8, y + 5), nome,
                                              fill=(0, 0, 0))
    cen.save(BASE / "assets-ciclo8/contato-cenarios-ciclo8.jpg", quality=90)
    print("ok")


if __name__ == "__main__":
    main()
