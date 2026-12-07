#!/usr/bin/env python3
"""Ciclo11: fatia folhas de paineis integrados em sequencia por acao.

4 folhas geradas (imagem autorizada, personagem limpo sem sardas/barba,
2D, sem texto): apresentacao gestos + orla andando sem quiosque,
cozinha executando, treino cortes, noite. Boca localizada por grounding
visual nas folhas (07/12/2026); olho estimado acima da boca. Conferir
contato antes de usar; painel so entra onde medir melhor que v11.
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "content/jhonatan-anime-offline/assets-ciclo11/paineis-sequencia"

FOLHAS = {
    "media-generation-folha-apresentacao-orla-seq-0-34be1f83-bf5e-4ee2-a006-91403239c869.webp":
        ["apresentacao_seq_gesto", "apresentacao_seq_aponta",
         "orla_seq_passo1", "orla_seq_passo2"],
    "media-generation-folha-cozinha-seq-0-1d19d0e5-176d-4a57-9ea7-7d7d250a32a6.webp":
        ["cozinha_seq_panela", "cozinha_seq_despejando",
         "cozinha_seq_ovos", "cozinha_seq_selfie"],
    "media-generation-folha-treino-seq-0-07bc506e-8ee5-40ff-9432-50cda4e3fdae.webp":
        ["treino_seq_selfie", "treino_seq_rosca",
         "treino_seq_polia", "treino_seq_supino"],
    "media-generation-folha-noite-seq-0-50325b24-6291-4da4-ac24-94319cc9c72d.webp":
        ["noite_seq_gesto", "noite_seq_feira",
         "noite_seq_aponta", "noite_seq_costas"],
}

# boca (grounding) / olho (estimado) em fracao do painel
INDICE = {
    "apresentacao_seq_gesto": {"boca": [0.524, 0.367], "olho": [0.58, 0.255], "boca_escala": 1.6},
    "apresentacao_seq_aponta": {"boca": [0.548, 0.340], "olho": [0.60, 0.235], "boca_escala": 1.6},
    "orla_seq_passo1": {"boca": [0.472, 0.168], "olho": [0.51, 0.140], "boca_escala": 0.55},
    "orla_seq_passo2": {"boca": [0.472, 0.180], "olho": [0.51, 0.150], "boca_escala": 0.55},
    "cozinha_seq_panela": {"boca": [0.532, 0.304], "olho": [0.52, 0.235], "boca_escala": 0.7},
    "cozinha_seq_despejando": {"boca": [0.552, 0.307], "olho": [0.53, 0.235], "boca_escala": 0.7},
    "cozinha_seq_ovos": {"boca": [0.476, 0.321], "olho": [0.47, 0.250], "boca_escala": 0.7},
    "cozinha_seq_selfie": {"boca": [0.524, 0.447], "olho": [0.60, 0.330], "boca_escala": 1.7},
    "treino_seq_selfie": {"boca": [0.544, 0.389], "olho": [0.60, 0.285], "boca_escala": 1.5},
    "treino_seq_rosca": {"boca": [0.640, 0.298], "olho": [0.62, 0.225], "boca_escala": 0.7},
    "treino_seq_polia": {"boca": [0.584, 0.262], "olho": [0.57, 0.195], "boca_escala": 0.65},
    "treino_seq_supino": {"boca": [0.572, 0.535], "olho": [0.60, 0.500], "boca_escala": 0.6},
    "noite_seq_gesto": {"boca": [0.652, 0.410], "olho": [0.66, 0.305], "boca_escala": 1.5},
    "noite_seq_feira": {"boca": [0.560, 0.342], "olho": [0.60, 0.250], "boca_escala": 1.3},
    "noite_seq_aponta": {"boca": [0.544, 0.355], "olho": [0.59, 0.260], "boca_escala": 1.3},
    # costas: sem boca visivel; escala 0 desliga a boca desenhada
    "noite_seq_costas": {"boca": [0.50, 0.30], "olho": [0.50, 0.28], "boca_escala": 0.0},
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
    # folha de contato dos paineis fatiados
    larg, alt = 180, 320
    contato = Image.new("RGB", (4 * larg, 4 * (alt + 18)), (255, 255, 255))
    d = ImageDraw.Draw(contato)
    for i, nome in enumerate(nomes):
        img = Image.open(DIR / f"{nome}.jpg").convert("RGB")
        img.thumbnail((larg, alt))
        x, y = (i % 4) * larg, (i // 4) * (alt + 18)
        contato.paste(img, (x, y + 18))
        d.text((x + 4, y + 4), nome, fill=(0, 0, 0))
    contato.save(DIR.parent / "contato-paineis-sequencia.jpg", quality=88)
    print("indice.json", nomes)


if __name__ == "__main__":
    main()
