#!/usr/bin/env python3
"""Ciclo10: nomeia paineis integrados gerados e fatia a folha 3 planos.

Paineis integrados = personagem ja no cenario/escala do plano aprovado
(sprite generica sobre fundo limitava a paridade). Boca/olho localizados
por grounding visual nas imagens geradas; conferir contato antes de usar.
Personagem limpo sem sardas/barba/bigode/tatuagem; tudo 2D, sem texto.
"""
import json, shutil
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "content/jhonatan-anime-offline/assets-ciclo10/paineis-integrados"

FONTE = {
    "apresentacao_integrado": "media-generation-apresentacao-integrado-0-3cb13514-5fba-45b1-b86f-a560d91e0da6.webp",
    "orla_integrado": "media-generation-orla-integrado-0-9c4f51aa-c845-4dbb-972b-719dafed8206.webp",
    "noite_ponte_integrado": "media-generation-noite-ponte-integrado-0-6088a652-1873-4e5a-b066-85b96f365e5b.webp",
}
FOLHA = "media-generation-planos-cozinha-quarto-treino-0-d70e1f64-b7e6-4b14-8f0a-11bc62c30666.webp"

# boca/olho em fracao do painel (grounding visual 07/12/2026)
INDICE = {
    "apresentacao_integrado": {"boca": [0.503, 0.408], "olho": [0.594, 0.295], "boca_escala": 1.6},
    "orla_integrado": {"boca": [0.494, 0.184], "olho": [0.526, 0.151], "boca_escala": 0.55},
    "noite_ponte_integrado": {"boca": [0.524, 0.408], "olho": [0.582, 0.318], "boca_escala": 1.5},
    "cozinha_integrado": {"boca": [0.528, 0.535], "olho": [0.60, 0.42], "boca_escala": 1.1},
    "quarto_integrado": {"boca": [0.527, 0.556], "olho": [0.60, 0.44], "boca_escala": 1.1},
    "treino_integrado": {"boca": [0.505, 0.514], "olho": [0.58, 0.40], "boca_escala": 1.1},
}


def main():
    for nome, fonte in FONTE.items():
        Image.open(DIR / fonte).convert("RGB").save(DIR / f"{nome}.jpg", quality=92)
    folha = Image.open(DIR / FOLHA).convert("RGB")
    w, h = folha.size
    for i, nome in enumerate(("cozinha_integrado", "quarto_integrado",
                              "treino_integrado")):
        # margem interna p/ nao pegar a linha branca divisoria
        painel = folha.crop((int(w * i / 3) + 3, 0,
                             int(w * (i + 1) / 3) - 3, h))
        painel.save(DIR / f"{nome}.jpg", quality=92)
        print(nome, painel.size)
    (DIR / "indice.json").write_text(
        json.dumps(INDICE, ensure_ascii=False, indent=1), encoding="utf-8")
    print("indice.json", list(INDICE))


if __name__ == "__main__":
    main()
