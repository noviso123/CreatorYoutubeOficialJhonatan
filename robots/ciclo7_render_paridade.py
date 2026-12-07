#!/usr/bin/env python3
"""Ciclo7: renderiza os 12 com v8 e mede paridade por frame vs originais.

Uso: python3 robots/ciclo7_render_paridade.py [ids...]  (padrao: todos)
Saida: content/jhonatan-anime-offline/ciclo7/recriacao-<id>-v8.mp4,
paridade-<id>.json e resumo-paridade-v8.json (antes = v7/melhor anterior).
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CICLO = ROOT / "content/jhonatan-anime-offline/ciclo7"
IDS = ["noite1", "noite2", "noite3", "story1", "story2", "story3",
       "story4", "story5", "story6", "orla", "treino", "apresentacao"]
# antes_media: v7 (ciclo6); melhor_anterior: melhor media ja medida
ANTES = {
    "story1": (47.07, 56.59), "story2": (50.82, 50.82),
    "story3": (45.16, 54.05), "story4": (43.90, 47.62),
    "story5": (52.3, 57.9), "story6": (51.8, 56.7),
    "apresentacao": (44.6, 48.0),
}


def main(ids):
    inv = {v["id"]: v for v in json.loads(
        (ROOT / "content/jhonatan-anime-offline/dataset-clone-exato/"
         "inventario.json").read_text(encoding="utf-8"))["videos"]}
    resumo = []
    for vid in ids:
        saida = CICLO / f"recriacao-{vid}-v8.mp4"
        subprocess.run([sys.executable, str(ROOT / "robots/"
                        "jhonatan_anime_offline_v8.py"),
                        "--roteiro", str(CICLO / "roteiros" / f"{vid}.json"),
                        "--saida", str(saida)], check=True)
        par = CICLO / f"paridade-{vid}.json"
        subprocess.run([sys.executable, str(ROOT / "robots/"
                        "paridade_frame_a_frame.py"),
                        inv[vid]["video_original"], str(saida),
                        "--saida", str(par)], check=True)
        d = json.loads(par.read_text(encoding="utf-8"))
        antes, melhor = ANTES.get(vid, (None, None))
        resumo.append({
            "video": vid, "antes_v7_media": antes,
            "melhor_anterior_media": melhor,
            "v8_media": d.get("paridade_media"),
            "v8_minima": d.get("paridade_minima"),
            "v8_mediana": d.get("paridade_mediana"),
            "frames_100": d.get("frames_100"),
            "total_frames": d.get("total_frames", 240),
            "piores_frames": d.get("piores_frames"),
            "audio": d.get("audio"),
            "veredito_criterio_100": False,
        })
        print(vid, resumo[-1]["v8_media"], resumo[-1]["v8_minima"],
              resumo[-1]["frames_100"], flush=True)
    (CICLO / "resumo-paridade-v8.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:] or IDS)
