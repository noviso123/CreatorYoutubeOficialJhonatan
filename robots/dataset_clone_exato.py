#!/usr/bin/env python3
"""Dataset clone exato: TODOS os frames + audio alinhado dos aprovados.

Criterio do Jhonatan (07/12/2026): so conta evolucao com clone exato,
paridade 100% em cada frame de todos os videos aprovados/publicados.
Este script constroi o alvo verificavel: inventario confirmado no disco,
todos os frames extraidos (nao amostras), audio wav e manifesto por frame
(tempo, RMS do audio no intervalo do frame, movimento vs frame anterior,
cor media) + transcricao conhecida. Extrair frame NAO e gerar: reencodar
estes frames seria copia, nao sistema; servem de dataset/alvo de paridade.
"""
import csv, json, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parents[1]
DEST = ROOT / "content/jhonatan-anime-offline/dataset-clone-exato"
NOITE = WS / "jhonatan-anime-perfis/primeiro-post-2026-12-06/do-zero"
MANHA = WS / "jhonatan-anime-perfis/vlog-manha-2026-12-07"
VIDEOS = [
    ("noite1", NOITE / "story-1-jhonatan-anime-do-zero.mp4"),
    ("noite2", NOITE / "story-2-jhonatan-anime-do-zero.mp4"),
    ("noite3", NOITE / "story-3-jhonatan-anime-do-zero.mp4"),
    ("story1", MANHA / "media-generation-video1-opcao2-melhorada-1-0-7629ec42-043a-4562-b469-257003fd7645.mp4"),
    ("story2", MANHA / "media-generation-story2-opcao1-esquentando-agua-0-82945cc4-73c9-4ac8-a1ff-96874c0dcb0a.mp4"),
    ("story3", MANHA / "media-generation-story3-opcao1-melhorada-1-0-266c94f7-93ba-4f7b-906b-45c98eb901d0.mp4"),
    ("story4", MANHA / "media-generation-story4-opcao3-dois-ovos-queijo-0-34ddc63c-f86e-42d3-b51a-22fd13fcd6f1.mp4"),
    ("story5", MANHA / "media-generation-story5-opcao2-comendo-na-cama-0-e6318e55-3b70-4dc3-a9e7-02490b608243.mp4"),
    ("story6", MANHA / "media-generation-story6-anime2d-1-0-5c0d2649-e756-4a03-9819-c2c1ef4c7133.mp4"),
    ("orla", MANHA / "media-generation-story-vertical-orla-2d-v6-0-56f7b291-a13f-49b0-b331-c7bc4cfe8ebf.mp4"),
    ("treino", MANHA / "media-generation-story-academia-treino-aprovado-0-7a6a6e77-9c20-4bc4-9e26-24f33731ae8a.mp4"),
    ("apresentacao", MANHA / "media-generation-apresentacao-praia-2d-mais-lon-0-4fbec1ca-2947-4925-ac5e-0bb038ce294b.mp4"),
]


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height,r_frame_rate,nb_frames,duration",
                        "-of", "json", str(p)], capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return {"largura": s["width"], "altura": s["height"],
            "fps": round(int(num) / int(den), 3),
            "frames_declarados": int(s.get("nb_frames") or 0),
            "duracao_s": round(float(s["duration"]), 3)}


def transcricoes():
    meta = ROOT / "content/voz-miles-dataset/metadata.csv"
    out = {}
    with open(meta, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="|"):
            out[row["arquivo"]] = row["texto"]
    return out


def extrair(nome, video, texto):
    pasta = DEST / nome
    frames = pasta / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    info = probe(video)
    if len(list(frames.glob("frame_*.jpg"))) != info["frames_declarados"]:
        for old in frames.glob("frame_*.jpg"):
            old.unlink()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video),
                        "-q:v", "3", str(frames / "frame_%04d.jpg")],
                       check=True)
    audio = pasta / "audio.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video),
                    "-vn", "-ac", "1", "-ar", "22050", "-c:a", "pcm_s16le",
                    str(audio)], check=True)
    with wave.open(str(audio)) as w:
        sr, n = w.getframerate(), w.getnframes()
        y = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float) / 32768
    arquivos = sorted(frames.glob("frame_*.jpg"))
    manifesto, anterior = [], None
    for i, arq in enumerate(arquivos):
        t0, t1 = i / info["fps"], (i + 1) / info["fps"]
        seg = y[int(t0 * sr):int(t1 * sr)]
        im = Image.open(arq).convert("RGB")
        pequeno = np.asarray(im.resize((90, 160))).astype(float)
        movimento = (float(np.mean(np.abs(pequeno - anterior)))
                     if anterior is not None else 0.0)
        anterior = pequeno
        manifesto.append({
            "frame": i + 1, "arquivo": f"frames/{arq.name}",
            "tempo_s": round(t0, 4),
            "audio_rms": round(float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0, 5),
            "audio_pico": round(float(np.max(np.abs(seg))) if len(seg) else 0.0, 5),
            "movimento_mae_vs_anterior": round(movimento, 3),
            "cor_media_rgb": [round(float(v), 1) for v in pequeno.reshape(-1, 3).mean(0)],
        })
    registro = {"id": nome, "video_original": str(video), **info,
                "frames_extraidos": len(arquivos), "audio": "audio.wav",
                "audio_duracao_s": round(len(y) / sr, 3),
                "transcricao": texto, "manifesto": manifesto}
    (pasta / "manifesto.json").write_text(
        json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    return {k: registro[k] for k in registro if k != "manifesto"}


def main():
    textos = transcricoes()
    inventario = []
    for nome, video in VIDEOS:
        if not video.exists():
            raise FileNotFoundError(video)
        reg = extrair(nome, video, textos.get(nome, ""))
        inventario.append(reg)
        print(nome, reg["frames_extraidos"], "frames", reg["largura"], "x",
              reg["altura"], reg["fps"], "fps", reg["duracao_s"], "s")
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "inventario.json").write_text(json.dumps(
        {"criterio": "paridade 100% em cada frame de todos os aprovados/publicados",
         "total_videos": len(inventario),
         "total_frames": sum(v["frames_extraidos"] for v in inventario),
         "videos": inventario}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("TOTAL", len(inventario), "videos",
          sum(v["frames_extraidos"] for v in inventario), "frames")


if __name__ == "__main__":
    main()
