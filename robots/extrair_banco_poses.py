#!/usr/bin/env python3
"""Extrai frames-chave (1/s) dos videos aprovados do Jhonatan Anime.

Saida: content/jhonatan-anime-offline/banco-poses/<id>/frame-NNN.jpg
       content/jhonatan-anime-offline/banco-poses/indice.json

Limite honesto: frame de video aprovado NAO e sprite limpo - nao tem canal
alfa, traz cenario/legenda junto e a pose vem fundida ao fundo. Serve como
referencia de pose/cenario/roupa e alvo de comparacao, nao como recorte
reutilizavel direto. Sem rede, sem credenciais: so ffprobe/ffmpeg locais.
"""
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]          # projects/CreatorYoutube
WORKSPACE = Path(__file__).resolve().parents[3]     # ~/workspace
SAIDA = RAIZ / "content/jhonatan-anime-offline/banco-poses"

# (id, rotulo, caminho relativo ao workspace, como foi identificado)
APROVADOS = [
    ("story1-manha", "Story 1 manha - acordando",
     "jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-video1-opcao2-melhorada-1-0-7629ec42-043a-4562-b469-257003fd7645.mp4",
     "memoria-jhonatan-anime/memoria.json canonical_assets video1_manha_aprovado"),
    ("story2-manha", "Story 2 manha - esquentando a agua",
     "jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story2-opcao1-esquentando-agua-0-82945cc4-73c9-4ac8-a1ff-96874c0dcb0a.mp4",
     "memoria.json canonical_assets story2_manha_aprovado"),
    ("story3-manha", "Story 3 manha - passando o cafe",
     "jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story3-opcao1-melhorada-1-0-266c94f7-93ba-4f7b-906b-45c98eb901d0.mp4",
     "memoria.json canonical_assets story3_manha_aprovado"),
    ("story4-manha", "Story 4 manha - dois ovos com queijo",
     "jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story4-opcao3-dois-ovos-queijo-0-34ddc63c-f86e-42d3-b51a-22fd13fcd6f1.mp4",
     "memoria.json canonical_assets story4_manha_aprovado"),
    ("story5-manha", "Story 5 manha - comendo na cama",
     "jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story5-opcao2-comendo-na-cama-0-e6318e55-3b70-4dc3-a9e7-02490b608243.mp4",
     "memoria.json canonical_assets story5_manha_aprovado"),
    ("story6-manha", "Story 6 manha - chamada academia",
     "jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story6-anime2d-1-0-5c0d2649-e756-4a03-9819-c2c1ef4c7133.mp4",
     "memoria.json canonical_assets story6_manha_aprovado"),
    ("orla-v6", "Orla Camburi vertical v6",
     "jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story-vertical-orla-2d-v6-0-56f7b291-a13f-49b0-b331-c7bc4cfe8ebf.mp4",
     "nome do arquivo (v6 unico)"),
    ("treino-opcao2", "Treino academia opcao 2",
     "jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-story-academia-treino-aprovado-0-7a6a6e77-9c20-4bc4-9e26-24f33731ae8a.mp4",
     "INFERIDO: nome truncado sem 'opcao'; ordem json->mp4 (json opcao2 mais "
     "antigo, mp4 mais antigo dos 3), padrao confirmado nos trios story2/4/5"),
    ("apresentacao-praia-mais-longa", "Apresentacao praia 2D mais longa",
     "jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-apresentacao-praia-2d-mais-lon-0-4fbec1ca-2947-4925-ac5e-0bb038ce294b.mp4",
     "nome do arquivo (mais-lon[go] unico)"),
    ("do-zero-story1", "Primeiro post do-zero story 1",
     "jhonatan-anime-perfis/primeiro-post-2026-12-06/do-zero/story-1-jhonatan-anime-do-zero.mp4",
     "nome do arquivo"),
    ("do-zero-story2", "Primeiro post do-zero story 2",
     "jhonatan-anime-perfis/primeiro-post-2026-12-06/do-zero/story-2-jhonatan-anime-do-zero.mp4",
     "nome do arquivo"),
    ("do-zero-story3", "Primeiro post do-zero story 3",
     "jhonatan-anime-perfis/primeiro-post-2026-12-06/do-zero/story-3-jhonatan-anime-do-zero.mp4",
     "nome do arquivo"),
]


def probe(caminho):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(caminho)],
        capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), {})
    fps = 0.0
    if v.get("avg_frame_rate") and "/" in v["avg_frame_rate"]:
        num, den = v["avg_frame_rate"].split("/")
        fps = float(num) / float(den) if float(den) else 0.0
    return {
        "duracao_s": round(float(d["format"].get("duration", 0)), 3),
        "tamanho_bytes": int(d["format"].get("size", 0)),
        "video": {"codec": v.get("codec_name"), "largura": v.get("width"),
                  "altura": v.get("height"), "fps": round(fps, 3)},
        "audio": {"codec": a.get("codec_name"),
                  "sample_rate": int(a["sample_rate"]) if a.get("sample_rate") else None,
                  "canais": a.get("channels")},
    }


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    videos, frames, faltando = [], [], []
    for vid, rotulo, rel, como in APROVADOS:
        caminho = WORKSPACE / rel
        if not caminho.exists():
            faltando.append(rel)
            continue
        meta = probe(caminho)
        pasta = SAIDA / vid
        pasta.mkdir(exist_ok=True)
        for antigo in pasta.glob("frame-*.jpg"):
            antigo.unlink()
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(caminho),
             "-vf", "fps=1", "-q:v", "3", str(pasta / "frame-%03d.jpg")],
            check=True)
        extraidos = sorted(pasta.glob("frame-*.jpg"))
        videos.append({"id": vid, "rotulo": rotulo, "arquivo_origem": rel,
                       "identificacao": como, **meta,
                       "n_frames": len(extraidos)})
        for i, f in enumerate(extraidos):
            frames.append({"video_id": vid, "tempo_s": float(i),
                           "arquivo": f"{vid}/{f.name}"})
        print(f"{vid}: {meta['duracao_s']}s "
              f"{meta['video']['largura']}x{meta['video']['altura']} "
              f"{meta['video']['fps']}fps -> {len(extraidos)} frames")
    indice = {
        "descricao": "Banco de poses/referencias: frames 1/s dos videos "
                     "aprovados do Jhonatan Anime (2D, mesmo personagem).",
        "limite": "Frame de video aprovado nao e sprite limpo: sem canal "
                  "alfa, com cenario/legenda fundidos. Referencia de pose/"
                  "cenario/roupa e alvo de comparacao, nao recorte direto.",
        "amostragem": "ffmpeg fps=1 (frame i ~= t=i segundos)",
        "videos": videos,
        "frames": frames,
        "faltando": faltando,
    }
    (SAIDA / "indice.json").write_text(
        json.dumps(indice, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"TOTAL: {len(videos)} videos, {len(frames)} frames, "
          f"faltando={faltando}")
    print(f"Indice: {SAIDA / 'indice.json'}")
    return 1 if faltando else 0


if __name__ == "__main__":
    sys.exit(main())
