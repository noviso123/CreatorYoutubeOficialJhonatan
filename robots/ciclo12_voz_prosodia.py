#!/usr/bin/env python3
"""Ciclo12 voz: prosodia restantes com forca menor.

Restantes descartados ciclo10/11 (story4, story6, orla, apresentacao)
tentados com forca 0,15/0,22, teto 0,8 semitom + recentragem F0, a
partir do clone ciclo9. Trava igual: contorno sobe sem piorar desvio
F0 mediano >1pp nem envelope >0,02. Sem adotado, mantem ciclo11.
Noite1/noite3 F0 188/182 Hz: decisao do Jhonatan pendente.
XTTS CPML nao-comercial. Saida: ciclo12/voz/<id>-envelope.wav.
"""
import json, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from voz_miles_prosodia import prosodia

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline"
IDS = ["noite1", "noite2", "noite3", "story1", "story2", "story3",
       "story4", "story5", "story6", "orla", "treino", "apresentacao"]
RESTANTES = ["story4", "story6", "orla", "apresentacao"]


def main():
    inv = {v["id"]: v for v in json.loads(
        (BASE / "dataset-clone-exato/inventario.json")
        .read_text(encoding="utf-8"))["videos"]}
    saida_dir = BASE / "ciclo12/voz"; saida_dir.mkdir(parents=True, exist_ok=True)
    resumo = {}
    for vid in IDS:
        destino = saida_dir / f"{vid}-envelope.wav"
        if vid not in RESTANTES:
            shutil.copy(BASE / f"ciclo11/voz/{vid}-envelope.wav", destino)
            resumo[vid] = {"origem": "ciclo11", "adotado_ciclo12": False}
            print(vid, "mantido ciclo11", flush=True)
            continue
        original = inv[vid].get(
            "audio_original",
            str(BASE / f"dataset-clone-exato/{vid}/audio.wav"))
        clone9 = BASE / f"ciclo9/voz/{vid}-envelope.wav"
        candidatos = []
        for forca in (0.15, 0.22):
            tmp = saida_dir / f".tmp-{vid}-{forca}.wav"
            met = prosodia(original, str(clone9), str(tmp),
                           forca=forca, teto=0.8, recentrar=True)
            candidatos.append((forca, tmp, met))
            print(vid, "forca", forca, "contorno",
                  met["correlacao_contorno_antes"], "->",
                  met["correlacao_contorno_depois"], "desvioF0",
                  met["desvio_f0_antes_pct"], "->",
                  met["desvio_f0_depois_pct"], "adotado", met["adotado"],
                  flush=True)
        adotados = [c for c in candidatos if c[2]["adotado"]]
        if adotados:
            forca, tmp, met = max(
                adotados, key=lambda c: c[2]["correlacao_contorno_depois"])
            shutil.copy(tmp, destino)
            resumo[vid] = {"origem": f"ciclo12 forca {forca} teto 0,8 "
                                     "recentrar F0",
                           "adotado_ciclo12": True, **met}
        else:
            shutil.copy(BASE / f"ciclo11/voz/{vid}-envelope.wav", destino)
            resumo[vid] = {"origem": "ciclo11 (candidatos descartados)",
                           "adotado_ciclo12": False,
                           "candidatos": [c[2] for c in candidatos]}
        for _, tmp, _ in candidatos:
            tmp.unlink(missing_ok=True)
            Path(str(tmp) + ".json").unlink(missing_ok=True)
    (saida_dir / "resumo-prosodia.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v.get("adotado_ciclo12")
                      for k, v in resumo.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
