#!/usr/bin/env python3
"""Instalador reproduzível dos motores neurais locais (OpenVINO GenAI + LivePortrait ONNX).

Baixa (uma vez, depois 100% offline):
1. `OpenVINO/LCM_Dreamshaper_v7-int8-ov` -> `models/lcm-dreamshaper-v7-int8-ov/`
2. `warmshao/FasterLivePortrait` (`liveportrait_onnx/*.onnx`) -> `models/liveportrait-onnx/`

Calcula SHA-256 de todos os pesos, grava `models/manifesto-modelos.json`,
diagnostica dispositivos OpenVINO (`CPU` / `GPU` Intel Iris Xe) e inspeciona
entradas/saídas de cada modelo ONNX do LivePortrait.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = ROOT / "models"
LCM_DIR = MODELS_DIR / "lcm-dreamshaper-v7-int8-ov"
LP_DIR = MODELS_DIR / "liveportrait-onnx"

LP_ARQUIVOS = [
    "appearance_feature_extractor.onnx",
    "motion_extractor.onnx",
    "warping_spade.onnx",
    "stitching.onnx",
    "stitching_eye.onnx",
    "stitching_lip.onnx",
    "retinaface_det_static.onnx",
    "face_2dpose_106_static.onnx",
    "landmark.onnx",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            bloco = f.read(1024 * 1024)
            if not bloco:
                break
            h.update(bloco)
    return h.hexdigest()


def baixar_modelos():
    from huggingface_hub import hf_hub_download, snapshot_download

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    print("[1/2] Baixando OpenVINO/LCM_Dreamshaper_v7-int8-ov...", flush=True)
    snapshot_download(
        repo_id="OpenVINO/LCM_Dreamshaper_v7-int8-ov",
        local_dir=str(LCM_DIR),
    )
    print(f"OK LCM_Dreamshaper_v7-int8-ov em {LCM_DIR}", flush=True)

    print("[2/2] Baixando warmshao/FasterLivePortrait (liveportrait_onnx)...", flush=True)
    LP_DIR.mkdir(parents=True, exist_ok=True)
    for nome in LP_ARQUIVOS:
        destino = LP_DIR / nome
        if destino.is_file() and destino.stat().st_size > 0:
            print(f"  ja existe: {nome}", flush=True)
            continue
        baixado = hf_hub_download(
            repo_id="warmshao/FasterLivePortrait",
            filename=f"liveportrait_onnx/{nome}",
            local_dir=str(LP_DIR / "_hf_tmp"),
        )
        Path(baixado).replace(destino)
        print(f"  baixado: {nome} ({destino.stat().st_size // 1024} KB)", flush=True)
    tmp_dir = LP_DIR / "_hf_tmp"
    if tmp_dir.exists():
        import shutil
        shutil.rmtree(tmp_dir, ignore_errors=True)


def diagnosticar_e_registrar():
    import onnxruntime as ort
    import openvino as ov

    core = ov.Core()
    devices = core.available_devices
    print(f"\n[OpenVINO] versao={ov.__version__} | dispositivos={devices}", flush=True)
    for d in devices:
        try:
            print(f"  {d}: {core.get_property(d, 'FULL_DEVICE_NAME')}", flush=True)
        except Exception:
            pass

    print(f"\n[ONNXRuntime] versao={ort.__version__} | providers={ort.get_available_providers()}", flush=True)
    inspecao_lp = {}
    for nome in LP_ARQUIVOS:
        p = LP_DIR / nome
        if not p.is_file():
            continue
        sess = ort.InferenceSession(str(p), providers=["CPUExecutionProvider"])
        ins = [{"name": i.name, "shape": i.shape, "type": i.type} for i in sess.get_inputs()]
        outs = [{"name": o.name, "shape": o.shape, "type": o.type} for o in sess.get_outputs()]
        inspecao_lp[nome] = {"inputs": ins, "outputs": outs, "sha256": _sha256(p), "bytes": p.stat().st_size}
        print(f"  {nome}: IN={[(x['name'], x['shape']) for x in ins]} -> OUT={[(x['name'], x['shape']) for x in outs]}", flush=True)

    lcm_files = {}
    for p in sorted(LCM_DIR.rglob("*")):
        if p.is_file() and p.suffix in (".xml", ".bin"):
            rel = str(p.relative_to(LCM_DIR)).replace("\\", "/")
            lcm_files[rel] = {"bytes": p.stat().st_size, "sha256": _sha256(p)}

    manifesto = {
        "aviso": "Modelos pre-treinados baixados e executados localmente (nao treinados localmente).",
        "openvino_version": ov.__version__,
        "openvino_devices": devices,
        "onnxruntime_providers": ort.get_available_providers(),
        "lcm_dreamshaper_v7_int8_ov": {
            "repo": "OpenVINO/LCM_Dreamshaper_v7-int8-ov",
            "licenca": "CreativeML Open RAIL-M",
            "arquivos": lcm_files,
        },
        "liveportrait_onnx": {
            "repo": "warmshao/FasterLivePortrait",
            "licenca": "MIT",
            "modelos": inspecao_lp,
        },
    }
    manifesto_path = MODELS_DIR / "manifesto-modelos.json"
    manifesto_path.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nManifesto salvo em {manifesto_path}", flush=True)


if __name__ == "__main__":
    baixar_modelos()
    diagnosticar_e_registrar()
