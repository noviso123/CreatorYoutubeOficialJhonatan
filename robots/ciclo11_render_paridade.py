#!/usr/bin/env python3
"""Ciclo10: renderiza os 12 com v12 paineis integrados e mede paridade por frame vs originais.

Uso: python3 robots/ciclo9_render_paridade.py [ids...]  (padrao: todos)
Saida: content/jhonatan-anime-offline/ciclo11/recriacao-<id>-v12.mp4,
paridade-<id>.json, resumo-paridade-v12.json (antes = v10 ciclo9;
apresentacao tambem comparada ao v8b 44,55) e lado-a-lado-v12.jpg
(original vs v12 nos frames 30/120/210).
"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CICLO = ROOT / "content/jhonatan-anime-offline/ciclo11"
IDS = ["noite1", "noite2", "noite3", "story1", "story2", "story3",
       "story4", "story5", "story6", "orla", "treino", "apresentacao"]
ANTES_V11 = {"noite1": 46.19, "noite2": 43.83, "noite3": 48.44, "story1": 53.37, "story2": 49.27, "story3": 53.79, "story4": 50.07, "story5": 52.35, "story6": 54.88, "orla": 40.29, "treino": 46.74, "apresentacao": 50.5}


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
        saida = CICLO / f"recriacao-{vid}-v12.mp4"
        subprocess.run([sys.executable, str(ROOT / "robots/"
                        "jhonatan_anime_offline_v12.py"),
                        "--roteiro", str(CICLO / "roteiros" / f"{vid}.json"),
                        "--saida", str(saida)], check=True)
        par = CICLO / f"paridade-{vid}.json"
        subprocess.run([sys.executable, str(ROOT / "robots/"
                        "paridade_frame_a_frame.py"),
                        inv[vid]["video_original"], str(saida),
                        "--saida", str(par)], check=True)
        d = json.loads(par.read_text(encoding="utf-8"))
        resumo.append({
            "video": vid, "antes_v11_media": ANTES_V11.get(vid),
            "v12_media": d.get("paridade_media"),
            "v12_minima": d.get("paridade_minima"),
            "v12_mediana": d.get("paridade_mediana"),
            "frames_100": d.get("frames_100"),
            "total_frames": d.get("total_frames", 240),
            "piores_frames": d.get("piores_frames"),
            "audio": d.get("audio"),
            "veredito_criterio_100": False,
        })
        print(vid, "antes", ANTES_V11.get(vid), "v12",
              resumo[-1]["v12_media"], resumo[-1]["v12_minima"],
              resumo[-1]["frames_100"], flush=True)
    # resumo completo sempre (mescla paridade-*.json existentes)
    completo = []
    for vid in IDS:
        par = CICLO / f"paridade-{vid}.json"
        if not par.exists():
            continue
        d = json.loads(par.read_text(encoding="utf-8"))
        completo.append({
            "video": vid, "antes_v11_media": ANTES_V11.get(vid),
            "v12_media": d.get("paridade_media"),
            "v12_minima": d.get("paridade_minima"),
            "v12_mediana": d.get("paridade_mediana"),
            "frames_100": d.get("frames_100"),
            "total_frames": d.get("total_frames", 240),
            "piores_frames": d.get("piores_frames"),
            "audio": d.get("audio"), "veredito_criterio_100": False})
    (CICLO / "resumo-paridade-v12.json").write_text(
        json.dumps(completo, ensure_ascii=False, indent=1), encoding="utf-8")
    ids = [v for v in IDS if (CICLO / f"recriacao-{v}-v12.mp4").exists()]
    # lado a lado original vs v12 (frames 30/120/210)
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
                     CICLO / f"recriacao-{vid}-v12.mp4")):
                img = frame(video, n, tmp / f"{vid}-{n}-{lado}.jpg")
                img.thumbnail((largura, altura))
                folha.paste(img, (90 + (col * 2 + lado) * largura, y))
    folha.save(CICLO / "lado-a-lado-v12.jpg", quality=88)
    print(json.dumps(resumo, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:] or IDS)
