#!/usr/bin/env python3
"""Ciclo12: fatia folhas de keyframes intermediarios mesma luz/fundo.

4 folhas geradas (imagem autorizada, personagem limpo sem sardas/barba,
2D, sem texto): quarto story5/6, orla fim + apresentacao, story3 +
noite2, story1 + noite1. Boca estimada visualmente nas folhas
(07/12/2026); olho acima da boca. Painel so entra onde medir melhor
que v12. Desvio: folha story1 janela maior que a janelinha aprovada.
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "content/jhonatan-anime-offline/assets-ciclo12/paineis-intermediarios"

FOLHAS = {
    "media-generation-folha-quarto-story56-seq-0-8848a737-fe8e-454e-8df5-f8b0b040b322.webp":
        ["story5_cama", "story5_gesto", "story6_corpo", "story6_acena"],
    "media-generation-folha-orla-apresentacao-seq-0-e6beb330-2aee-4aa6-a9b3-553b4392f274.webp":
        ["orla_fim1", "orla_fim2", "apres_gesto2", "apres_aponta2"],
    "media-generation-folha-story3-noite2-seq-0-eebc54ad-b8f7-4a43-b0cd-a945b9a57197.webp":
        ["story3_despeja1", "story3_despeja2", "noite2_gesto2", "noite2_repouso2"],
    "media-generation-folha-story1-noite1-seq-0-91b73434-a22f-46cc-9ab4-81745b6aa784.webp":
        ["story1_corpo2", "story1_acena2", "noite1_gesto2", "noite1_aponta2"],
}

INDICE = {
    "story5_cama": {"boca": [0.42, 0.405], "olho": [0.42, 0.345], "boca_escala": 1.0},
    "story5_gesto": {"boca": [0.50, 0.375], "olho": [0.50, 0.315], "boca_escala": 1.3},
    "story6_corpo": {"boca": [0.50, 0.215], "olho": [0.50, 0.180], "boca_escala": 0.55},
    "story6_acena": {"boca": [0.68, 0.375], "olho": [0.68, 0.300], "boca_escala": 1.6},
    "orla_fim1": {"boca": [0.50, 0.205], "olho": [0.50, 0.175], "boca_escala": 0.5},
    "orla_fim2": {"boca": [0.50, 0.205], "olho": [0.50, 0.175], "boca_escala": 0.5},
    "apres_gesto2": {"boca": [0.62, 0.335], "olho": [0.62, 0.255], "boca_escala": 1.5},
    "apres_aponta2": {"boca": [0.58, 0.315], "olho": [0.58, 0.240], "boca_escala": 1.4},
    "story3_despeja1": {"boca": [0.63, 0.285], "olho": [0.60, 0.235], "boca_escala": 0.6},
    "story3_despeja2": {"boca": [0.50, 0.315], "olho": [0.50, 0.255], "boca_escala": 0.8},
    "noite2_gesto2": {"boca": [0.58, 0.440], "olho": [0.58, 0.355], "boca_escala": 1.6},
    "noite2_repouso2": {"boca": [0.60, 0.425], "olho": [0.60, 0.345], "boca_escala": 1.6},
    "story1_corpo2": {"boca": [0.43, 0.205], "olho": [0.43, 0.175], "boca_escala": 0.45},
    "story1_acena2": {"boca": [0.58, 0.415], "olho": [0.58, 0.335], "boca_escala": 1.7},
    "noite1_gesto2": {"boca": [0.58, 0.420], "olho": [0.58, 0.340], "boca_escala": 1.6},
    "noite1_aponta2": {"boca": [0.60, 0.400], "olho": [0.60, 0.325], "boca_escala": 1.5},
}


def main():
    nomes = []
    for folha_nome, paineis in FOLHAS.items():
        folha = Image.open(DIR / folha_nome).convert("RGB")
        w, h = folha.size
        for i, nome in enumerate(paineis):
            painel = folha.crop((int(w * i / 4) + 3, 3,
                                 int(w * (i + 1) / 4) - 3, h - 3))
            painel.save(DIR / f"{nome}.jpg", quality=92)
            nomes.append(nome)
            print(nome, painel.size)
    (DIR / "indice.json").write_text(
        json.dumps(INDICE, ensure_ascii=False, indent=1), encoding="utf-8")
    larg, alt = 180, 320
    contato = Image.new("RGB", (4 * larg, 4 * (alt + 18)), (255, 255, 255))
    d = ImageDraw.Draw(contato)
    for i, nome in enumerate(nomes):
        img = Image.open(DIR / f"{nome}.jpg").convert("RGB")
        img.thumbnail((larg, alt))
        x, y = (i % 4) * larg, (i // 4) * (alt + 18)
        contato.paste(img, (x, y + 18))
        d.text((x + 4, y + 4), nome, fill=(0, 0, 0))
    contato.save(DIR.parent / "contato-paineis-intermediarios.jpg", quality=88)
    print("indice.json", nomes)


if __name__ == "__main__":
    main()
