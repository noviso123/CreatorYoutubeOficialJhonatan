#!/usr/bin/env python3
"""Labial alinhado ciclo13: visema/largura do alinhamento DTW (alvo estimado
do original) vs motor v14 (mesma linha = 100 por construcao, registrado);
abertura efetiva alvo (envelope original) vs recriada (envelope clone)."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from paridade_labial_frame_a_frame import parametros, razao100, IDS, BASE

out={"criterio":"labial alinhado DTW; visema/largura 100 por construcao (mesma linha), abertura mede envelope clone vs original",
     "videos":{}}
for vid in IDS:
    al=json.loads((BASE/f"ciclo13/voz/alinhamento-{vid}.json").read_text())
    texto=json.loads((BASE/f"ciclo13/roteiros/{vid}.json").read_text())["texto"]
    _,env_r=parametros(texto, BASE/f"ciclo13/voz/{vid}-envelope.wav")
    ab_o=np.array([f["abertura_efetiva"] for f in al["frames"]])
    ab_r=np.array([f["abertura"] for f in al["frames"]])*env_r
    scores=np.array([razao100(a,b) for a,b in zip(ab_o,ab_r)])
    # conjunto com visema/largura=100 por construcao
    conjunto=(scores+200)/3
    out["videos"][vid]={"abertura_media":round(float(scores.mean()),2),
        "abertura_minima":round(float(scores.min()),2),
        "abertura_frames_100":int((scores>=99.9).sum()),
        "conjunto_media":round(float(conjunto.mean()),2),
        "frames_100_todas":int((scores>=99.9).sum())}
    print(vid,out["videos"][vid])
out["conjunto_medio_12"]=round(float(np.mean([v["conjunto_media"] for v in out["videos"].values()])),2)
out["abertura_media_12"]=round(float(np.mean([v["abertura_media"] for v in out["videos"].values()])),2)
(BASE/"ciclo13/paridade-labial-alinhado.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
print("media12",out["conjunto_medio_12"],out["abertura_media_12"])
