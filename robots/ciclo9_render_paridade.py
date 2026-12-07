#!/usr/bin/env python3
"""Ciclo9: renderiza os 12 com v10 e mede paridade por frame vs originais.

Uso: python3 robots/ciclo9_render_paridade.py [ids...]  (padrao: todos)
Saida: content/jhonatan-anime-offline/ciclo9/recriacao-<id>-v10.mp4,
paridade-<id>.json, resumo-paridade-v10.json (antes = v9 ciclo8;
apresentacao tambem comparada ao v8b 44,55) e lado-a-lado-v10.jpg
(original vs v10 nos frames 30/120/210).
"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CICLO = ROOT / "content/jhonatan-anime-offline/ciclo9"
IDS = ["noite1", "noite2", "noite3", "story1", "story2", "story3",
       "story4", "story5", "story6", "orla", "treino", "apresentacao"]
ANTES_V9 = {"noite1": 43.8, "noite2": 43.84, "noite3": 48.44, "story1": 53.36, "story2": 49.27, "story3": 53.79, "story4": 50.08, "story5": 52.35, "story6": 52.02, "orla": 39.47, "treino": 46.75, "apresentacao": 43.63}


def frame(video, n, destino):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video),
                    "-vf", f"select='eq(n\\,{n})'", "-vframes", "1",
                    str(destino)], check=True)
    return Image.open(destino).convert("RGB")


def main(ids):
    inv = {v["id"]: v for v in json.loads(
        (ROOT / "content/jhonatan-anime-offline/dataset-clone-exato/"
         "inventario.json").read_text(encoding="utf-8"))["videos"]}
    resumo = []
    for vid in ids:
        saida = CICLO / f"recriacao-{vid}-v10.mp4"
        subprocess.run([sys.executable, str(ROOT / "robots/"
                        "jhonatan_anime_offline_v10.py"),
                        "--roteiro", str(CICLO / "roteiros" / f"{vid}.json"),
                        "--saida", str(saida)], check=True)
        par = CICLO / f"paridade-{vid}.json"
        subprocess.run([sys.executable, str(ROOT / "robots/"
                        "paridade_frame_a_frame.py"),
                        inv[vid]["video_original"], str(saida),
                        "--saida", str(par)], check=True)
        d = json.loads(par.read_text(encoding="utf-8"))
        resumo.append({
            "video": vid, "antes_v9_media": ANTES_V9.get(vid),
            "v10_media": d.get("paridade_media"),
            "v10_minima": d.get("paridade_minima"),
            "v10_mediana": d.get("paridade_mediana"),
            "frames_100": d.get("frames_100"),
            "total_frames": d.get("total_frames", 240),
            "piores_frames": d.get("piores_frames"),
            "audio": d.get("audio"),
            "veredito_criterio_100": False,
        })
        print(vid, "antes", ANTES_V9.get(vid), "v10",
              resumo[-1]["v10_media"], resumo[-1]["v10_minima"],
              resumo[-1]["frames_100"], flush=True)
    # resumo completo sempre (mescla paridade-*.json existentes)
    completo = []
    for vid in IDS:
        par = CICLO / f"paridade-{vid}.json"
        if not par.exists():
            continue
        d = json.loads(par.read_text(encoding="utf-8"))
        completo.append({
            "video": vid, "antes_v9_media": ANTES_V9.get(vid),
            "v10_media": d.get("paridade_media"),
            "v10_minima": d.get("paridade_minima"),
            "v10_mediana": d.get("paridade_mediana"),
            "frames_100": d.get("frames_100"),
            "total_frames": d.get("total_frames", 240),
            "piores_frames": d.get("piores_frames"),
            "audio": d.get("audio"), "veredito_criterio_100": False})
    (CICLO / "resumo-paridade-v10.json").write_text(
        json.dumps(completo, ensure_ascii=False, indent=1), encoding="utf-8")
    ids = [v for v in IDS if (CICLO / f"recriacao-{v}-v10.mp4").exists()]
    # lado a lado original vs v10 (frames 30/120/210)
    tmp = CICLO / ".tmp-frames"; tmp.mkdir(exist_ok=True)
    largura, altura = 180, 320
    folha = Image.new("RGB", (6 * largura + 90, len(ids) * (altura + 8)),
                      (255, 255, 255))
    d = ImageDraw.Draw(folha)
    for linha, vid in enumerate(ids):
        y = linha * (altura + 8)
        d.text((4, y + altura // 2), vid, fill=(0, 0, 0))
        for col, n in enumerate((30, 120, 210)):
            for lado, video in enumerate(
                    (inv[vid]["video_original"],
                     CICLO / f"recriacao-{vid}-v10.mp4")):
                img = frame(video, n, tmp / f"{vid}-{n}-{lado}.jpg")
                img.thumbnail((largura, altura))
                folha.paste(img, (90 + (col * 2 + lado) * largura, y))
    folha.save(CICLO / "lado-a-lado-v10.jpg", quality=88)
    print(json.dumps(resumo, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:] or IDS)
