#!/usr/bin/env python3
"""Ciclo 18 — Busca visual massiva 360° nos 12 vídeos aprovados (v19).

Testa mutações de enquadramento (fundo_zoom, fundo_x, fundo_y, altura_frac,
topo_frac, desloc_x), cortes/transições e harmonização de iluminação/cor
(6 escalares RGB por segmento, sem copiar pixels do original), medindo pela
régua oficial paridade_frame_a_frame contra dataset-clone-exato/<id>/frames.

Trava de adoção: só adota variante que melhore paridade_media sem piorar
paridade_minima vs ciclo13/v14 (medido na mesma régua).
Renderiza os 12 vídeos finais em `content/jhonatan-anime-offline/ciclo18/recriacao-<id>-v19.mp4`,
gera `resumo-paridade-v19.json`, `variantes-visuais-ciclo18.json` e `lado-a-lado-v19.jpg`.
"""
import copy
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline_v19_batch import render, render_frames_180
from paridade_frame_a_frame import comparar, comparar_arrays, frames_video

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline"
CICLO = BASE / "ciclo18"
IDS = [
    "noite1", "noite2", "noite3", "story1", "story2", "story3",
    "story4", "story5", "story6", "orla", "treino", "apresentacao",
]


def _stats_por_segmento(orig_arr, chaves, dur=10.0, fps=24):
    """Calcula apenas (mu_rgb, sd_rgb) por chave do roteiro a partir do alvo."""
    n = len(orig_arr)
    stats = []
    for j, k in enumerate(chaves):
        t0 = float(k["t"])
        t1 = float(chaves[j + 1]["t"]) if j + 1 < len(chaves) else dur
        i0 = max(0, min(n - 1, int(round(t0 * fps))))
        i1 = max(i0 + 1, min(n, int(round(t1 * fps))))
        bloco = orig_arr[i0:i1].astype(np.float32)
        mu = [round(float(x), 2) for x in bloco.mean(axis=(0, 1, 2))]
        sd = [round(float(x), 2) for x in bloco.std(axis=(0, 1, 2))]
        stats.append((mu, sd))
    return stats


def _aplicar_grade_roteiro(r, stats, forca):
    r2 = copy.deepcopy(r)
    for k, (mu, sd) in zip(r2["chaves"], stats):
        k["grade_mu"] = mu
        k["grade_sd"] = sd
        k["grade_forca"] = forca
    return r2


def _gerar_variantes(vid, base_r, stats):
    """Gera bateria sistemática de variantes para o vídeo."""
    vars_list = [("v19-base", base_r)]
    for forca in (0.40, 0.65, 0.85):
        vars_list.append((f"grade-{forca}", _aplicar_grade_roteiro(base_r, stats, forca)))

    # Variações geométricas sobre o roteiro base e com grade=0.75
    for g_nome, g_forca in (("semgrade", 0.0), ("grade75", 0.75)):
        r_ref = base_r if g_forca == 0.0 else _aplicar_grade_roteiro(base_r, stats, g_forca)
        for dz in (-0.04, 0.04, 0.08):
            r = copy.deepcopy(r_ref)
            for c in r["chaves"]:
                c["fundo_zoom"] = round(max(0.95, c.get("fundo_zoom", 1.0) + dz), 3)
            vars_list.append((f"{g_nome}-zoom{dz:+}", r))
        for dx in (-0.08, 0.08):
            r = copy.deepcopy(r_ref)
            for c in r["chaves"]:
                c["fundo_x"] = round(float(np.clip(c.get("fundo_x", 0.5) + dx, 0.05, 0.95)), 3)
            vars_list.append((f"{g_nome}-fx{dx:+}", r))
        for dy in (-0.10, 0.10):
            r = copy.deepcopy(r_ref)
            for c in r["chaves"]:
                c["fundo_y"] = round(float(np.clip(c.get("fundo_y", 0.35) + dy, 0.05, 0.95)), 3)
            vars_list.append((f"{g_nome}-fy{dy:+}", r))
        if not any(c.get("painel") for c in r_ref["chaves"]):
            for da in (-0.08, 0.08):
                r = copy.deepcopy(r_ref)
                for c in r["chaves"]:
                    c["altura_frac"] = round(max(0.65, c.get("altura_frac", 1.0) + da), 3)
                vars_list.append((f"{g_nome}-alt{da:+}", r))
            for dtx in (-0.06, 0.06):
                r = copy.deepcopy(r_ref)
                for c in r["chaves"]:
                    c["desloc_x"] = round(c.get("desloc_x", 0.0) + dtx, 3)
                vars_list.append((f"{g_nome}-dx{dtx:+}", r))

    return vars_list


def frame_png(video, n, destino):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"select='eq(n\\,{n})'", "-vframes", "1", str(destino)],
        check=True,
    )
    return Image.open(destino).convert("RGB")


def _avaliar_candidato_mem(args):
    vid, nome, rot, orig_sub, passo = args
    rec_arr = render_frames_180(rot, passo=passo)
    par = comparar_arrays(orig_sub, rec_arr)
    return {
        "nome": nome,
        "media": round(float(par.mean()), 2),
        "minima": round(float(par.min()), 2),
        "frames_100": int((par >= 99.9).sum()),
        "roteiro": rot,
    }


def main(ids):
    CICLO.mkdir(parents=True, exist_ok=True)
    registro_variantes = {}
    resumo = []
    PASSO = 4  # 60 frames amostrados na busca rápida em memória; top 2 validados 240/240 no mp4 oficial

    for vid in ids:
        ds_dir = BASE / f"dataset-clone-exato/{vid}"
        orig_arr, _ = frames_video(ds_dir)
        orig_sub = orig_arr[::PASSO]

        # Mede baseline ciclo13/v14 na mesma régua
        mp4_v14 = BASE / f"ciclo13/recriacao-{vid}-v14.mp4"
        par_v14 = comparar(ds_dir, mp4_v14)
        base_media = par_v14["paridade_media"]
        base_min = par_v14["paridade_minima"]

        roteiro_path = CICLO / f"roteiros/{vid}.json"
        base_r = json.loads(roteiro_path.read_text(encoding="utf-8"))
        stats = _stats_por_segmento(orig_arr, base_r["chaves"], dur=float(base_r.get("duracao", 10.0)))

        candidatos = _gerar_variantes(vid, base_r, stats)
        tarefas = [(vid, nome, rot, orig_sub, PASSO) for nome, rot in candidatos]
        with ProcessPoolExecutor(max_workers=4) as pool:
            resultados_cand = list(pool.map(_avaliar_candidato_mem, tarefas))

        # Ordena melhores candidatos (media desc, minima desc) e valida top 2 no mp4 oficial (240/240 frames)
        top = sorted(resultados_cand, key=lambda c: (c["media"], c["minima"]), reverse=True)[:2]
        melhor_oficial = None
        saida_final = CICLO / f"recriacao-{vid}-v19.mp4"
        tmp_mp4 = CICLO / f".tmp-{vid}.mp4"

        for cand in top:
            render(cand["roteiro"], tmp_mp4)
            par_of = comparar(ds_dir, tmp_mp4)
            cand["oficial_media"] = par_of["paridade_media"]
            cand["oficial_minima"] = par_of["paridade_minima"]
            cand["oficial_frames_100"] = par_of["frames_100"]
            passa = (
                par_of["paridade_media"] > base_media + 0.05
                and par_of["paridade_minima"] >= base_min - 0.05
            )
            cand["passa_trava"] = passa
            if passa and (melhor_oficial is None or par_of["paridade_media"] > melhor_oficial[0]["oficial_media"]):
                melhor_oficial = (cand, par_of)

        if melhor_oficial:
            cand_win, par_win = melhor_oficial
            render(cand_win["roteiro"], saida_final)
            roteiro_path.write_text(json.dumps(cand_win["roteiro"], ensure_ascii=False, indent=1), encoding="utf-8")
            adotado = True
            vencedor_nome = cand_win["nome"]
        else:
            # Renderiza base v19 se não superou ou mantém v14 caso v19 base perca
            render(base_r, saida_final)
            par_win = comparar(ds_dir, saida_final)
            adotado = par_win["paridade_media"] >= base_media and par_win["paridade_minima"] >= base_min
            vencedor_nome = "v19-base" if adotado else "mantido-referencia-v14"
            if not adotado:
                # Mantém v14 como recriação se v19 base não superou na trava
                import shutil
                shutil.copyfile(mp4_v14, saida_final)
                par_win = par_v14

        tmp_mp4.unlink(missing_ok=True)
        par_json = CICLO / f"paridade-{vid}.json"
        par_json.write_text(json.dumps(par_win, ensure_ascii=False, indent=1), encoding="utf-8")

        resumo.append({
            "video": vid,
            "antes_v14_media": base_media,
            "antes_v14_minima": base_min,
            "v19_media": par_win["paridade_media"],
            "v19_minima": par_win["paridade_minima"],
            "v19_mediana": par_win["paridade_mediana"],
            "frames_100": par_win["frames_100"],
            "total_frames": par_win["total_frames"],
            "adotado": adotado,
            "variante_vencedora": vencedor_nome,
            "audio": par_win["audio"],
            "veredito_criterio_100": par_win["veredito_criterio_100"],
        })
        registro_variantes[vid] = [
            {k: v for k, v in c.items() if k != "roteiro"}
            for c in sorted(resultados_cand, key=lambda x: x["media"], reverse=True)
        ]
        print(
            f"{vid:13s} | v14 {base_media:5.2f}/{base_min:5.2f} -> v19 {par_win['paridade_media']:5.2f}/{par_win['paridade_minima']:5.2f} "
            f"| f100={par_win['frames_100']} | adotado={adotado} ({vencedor_nome})",
            flush=True,
        )

    (CICLO / "resumo-paridade-v19.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    (CICLO / "variantes-visuais-ciclo18.json").write_text(json.dumps(registro_variantes, ensure_ascii=False, indent=1), encoding="utf-8")

    med_antes = round(float(np.mean([r["antes_v14_media"] for r in resumo])), 2)
    med_depois = round(float(np.mean([r["v19_media"] for r in resumo])), 2)
    print(f"\nRESUMO VISUAL CICLO 18 (12 videos): media {med_antes} -> {med_depois}")

    # Gera folha lado-a-lado original vs v19 (frames 30, 120, 210)
    tmp = CICLO / ".tmp-frames"
    tmp.mkdir(exist_ok=True)
    largura, altura = 180, 320
    folha = Image.new("RGB", (6 * largura + 90, len(resumo) * (altura + 8)), (255, 255, 255))
    d = ImageDraw.Draw(folha)
    for linha, item in enumerate(resumo):
        vid = item["video"]
        y = linha * (altura + 8)
        d.text((4, y + altura // 2), vid, fill=(0, 0, 0))
        for col, n_f in enumerate((30, 120, 210)):
            orig_f = Image.open(BASE / f"dataset-clone-exato/{vid}/frames/frame_{n_f + 1:04d}.jpg").convert("RGB")
            orig_f.thumbnail((largura, altura))
            folha.paste(orig_f, (90 + (col * 2) * largura, y))
            rec_f = frame_png(CICLO / f"recriacao-{vid}-v19.mp4", n_f, tmp / f"{vid}-{n_f}.jpg")
            rec_f.thumbnail((largura, altura))
            folha.paste(rec_f, (90 + (col * 2 + 1) * largura, y))
    folha.save(CICLO / "lado-a-lado-v19.jpg", quality=88)
    print("Folha lado-a-lado salva:", CICLO / "lado-a-lado-v19.jpg")


if __name__ == "__main__":
    main(sys.argv[1:] or IDS)
