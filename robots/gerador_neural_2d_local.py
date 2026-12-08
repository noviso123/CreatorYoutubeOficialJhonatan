#!/usr/bin/env python3
"""Gerador Neural Local 2D (OpenVINO GenAI — Text2Image & Image2Image quadro a quadro).

Substitui definitivamente a abordagem de recortar/colar sprite pronto:
gera cenas e quadros 2D integrais localmente na máquina (Intel Iris Xe GPU ou CPU),
sem API externa, sem chave, sem nuvem e sem borda branca/recorte.

Uso:
  python robots/gerador_neural_2d_local.py --saida content/jhonatan-anime-offline/ciclo19/cena-integral-noite2-v20.png
"""
import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import openvino as ov
import openvino_genai as ov_genai
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR_DEFAULT = ROOT / "models/lcm-dreamshaper-v7-int8-ov"

PROMPT_BASE_JHONATAN = (
    "2D semi-realistic cinematic adult anime illustration, young Brazilian man 28 years old, "
    "warm brown skin, short tight curly black hair with clean fade, clean smooth face, "
    "athletic build, dark navy t-shirt, natural expressive face, speaking to camera, "
    "Vitoria ES waterfront promenade at night with warm lantern lights, palm trees, "
    "detailed background, clean lineart, rich shading, vertical 9:16 portrait composition"
)
NEGATIVE_PROMPT_PADRAO = (
    "freckles, beard, mustache, stubble, facial hair, tattoo, 3D, CGI, render, photorealistic, "
    "chibi, oversized eyes, flat cartoon, white border, sticker, cutout, collage, "
    "deformed, extra fingers, text, watermark, logo, blurry, low quality"
)


def _escolher_device(preferencia="AUTO"):
    core = ov.Core()
    devs = core.available_devices
    if preferencia and preferencia != "AUTO":
        return preferencia
    return "GPU" if "GPU" in devs else "CPU"


def _pil_para_ov_tensor(img_rgb: Image.Image) -> ov.Tensor:
    arr = np.asarray(img_rgb.convert("RGB"), dtype=np.uint8)
    return ov.Tensor(np.ascontiguousarray(arr[None, ...]))


def _ov_tensor_para_pil(tensor: ov.Tensor) -> Image.Image:
    arr = np.asarray(tensor.data)
    if arr.ndim == 4:
        arr = arr[0]
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def _carregar_pipeline(kind: str, model_dir: Path, device: str):
    cls = ov_genai.Text2ImagePipeline if kind == "t2i" else ov_genai.Image2ImagePipeline
    try:
        return cls(str(model_dir), device), device
    except Exception as exc:
        if device != "CPU":
            print(f"[gerador_neural_2d] aviso: falha ao iniciar {device} ({exc}); usando CPU", flush=True)
            return cls(str(model_dir), "CPU"), "CPU"
        raise


def gerar_cena_integral(
    prompt: str,
    saida: str | Path,
    imagem_base: str | Path | None = None,
    negative_prompt: str = NEGATIVE_PROMPT_PADRAO,
    strength: float = 0.50,
    steps: int = 6,
    guidance_scale: float = 1.5,
    width: int = 512,
    height: int = 768,
    seed: int = 42,
    device: str = "AUTO",
    model_dir: str | Path = MODEL_DIR_DEFAULT,
    redimensionar_saida: tuple[int, int] | None = (720, 1280),
) -> dict:
    """Gera uma cena 2D integral (sem recorte) e salva em disco."""
    t0 = time.time()
    saida = Path(saida).resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)
    model_dir = Path(model_dir)
    if not (model_dir / "unet" / "openvino_model.xml").is_file():
        raise FileNotFoundError(
            f"Modelo OpenVINO não encontrado em {model_dir}. "
            "Execute: python robots/instalar_motor_neural_local.py"
        )

    dev = _escolher_device(device)
    if imagem_base is not None:
        base_img = Image.open(imagem_base).convert("RGB").resize((width, height), Image.LANCZOS)
        pipe, dev_usado = _carregar_pipeline("i2i", model_dir, dev)
        ov_img = _pil_para_ov_tensor(base_img)
        kwargs_gen = dict(
            image=ov_img,
            strength=float(strength),
            num_inference_steps=int(steps),
            guidance_scale=float(guidance_scale),
            width=int(width),
            height=int(height),
            rng_seed=int(seed),
        )
        if negative_prompt and "lcm" not in model_dir.name.lower():
            kwargs_gen["negative_prompt"] = negative_prompt
        res = pipe.generate(prompt, **kwargs_gen)
        modo = "image2image"
    else:
        pipe, dev_usado = _carregar_pipeline("t2i", model_dir, dev)
        kwargs_gen = dict(
            num_inference_steps=int(steps),
            guidance_scale=float(guidance_scale),
            width=int(width),
            height=int(height),
            rng_seed=int(seed),
        )
        if negative_prompt and "lcm" not in model_dir.name.lower():
            kwargs_gen["negative_prompt"] = negative_prompt
        res = pipe.generate(prompt, **kwargs_gen)
        modo = "text2image"

    img = _ov_tensor_para_pil(res)
    if redimensionar_saida:
        img = img.resize(redimensionar_saida, Image.LANCZOS)
    img.save(saida)
    dt = round(time.time() - t0, 2)
    info = {
        "saida": str(saida),
        "modo": modo,
        "device": dev_usado,
        "steps": steps,
        "resolucao_inferencia": [width, height],
        "resolucao_final": list(img.size),
        "tempo_s": dt,
        "seed": seed,
    }
    print(json.dumps(info, ensure_ascii=False), flush=True)
    return info


def gerar_sequencia_quadro_a_quadro(
    prompts: list[str],
    imagem_inicial: str | Path,
    saida_dir: str | Path,
    negative_prompt: str = NEGATIVE_PROMPT_PADRAO,
    strength: float = 0.30,
    steps: int = 4,
    guidance_scale: float = 1.5,
    width: int = 512,
    height: int = 768,
    seed: int = 42,
    device: str = "AUTO",
    interpolar_entre_keyframes: int = 4,
    model_dir: str | Path = MODEL_DIR_DEFAULT,
) -> dict:
    """Gera keyframes integrais condicionados no frame anterior + interpolação por fluxo óptico."""
    t0 = time.time()
    saida_dir = Path(saida_dir).resolve()
    saida_dir.mkdir(parents=True, exist_ok=True)
    dev = _escolher_device(device)
    pipe, dev_usado = _carregar_pipeline("i2i", Path(model_dir), dev)

    atual = Image.open(imagem_inicial).convert("RGB").resize((width, height), Image.LANCZOS)
    keyframes = [atual]
    for idx, prompt in enumerate(prompts):
        kwargs_gen = dict(
            image=_pil_para_ov_tensor(atual),
            strength=float(strength),
            num_inference_steps=int(steps),
            guidance_scale=float(guidance_scale),
            width=int(width),
            height=int(height),
            rng_seed=int(seed + idx),
        )
        if negative_prompt and "lcm" not in Path(model_dir).name.lower():
            kwargs_gen["negative_prompt"] = negative_prompt
        res = pipe.generate(prompt, **kwargs_gen)
        atual = _ov_tensor_para_pil(res)
        keyframes.append(atual)

    # Interpolação densa por fluxo óptico DIS entre keyframes (sem recorte!)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    frames_out = []
    for k in range(len(keyframes) - 1):
        a = np.asarray(keyframes[k], dtype=np.uint8)
        b = np.asarray(keyframes[k + 1], dtype=np.uint8)
        ga = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
        gb = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY)
        flow_ab = dis.calc(ga, gb, None)
        flow_ba = dis.calc(gb, ga, None)
        frames_out.append(a)
        for step in range(1, interpolar_entre_keyframes):
            alpha = step / float(interpolar_entre_keyframes)
            wa = cv2.remap(a, xx - alpha * flow_ab[:, :, 0], yy - alpha * flow_ab[:, :, 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            wb = cv2.remap(b, xx - (1.0 - alpha) * flow_ba[:, :, 0], yy - (1.0 - alpha * 1.0) * flow_ba[:, :, 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            mix = np.clip(wa.astype(np.float32) * (1.0 - alpha) + wb.astype(np.float32) * alpha, 0, 255).astype(np.uint8)
            frames_out.append(mix)
    frames_out.append(np.asarray(keyframes[-1], dtype=np.uint8))

    for idx, fr in enumerate(frames_out):
        Image.fromarray(fr, "RGB").save(saida_dir / f"frame_{idx:04d}.jpg", quality=92)

    return {
        "saida_dir": str(saida_dir),
        "device": dev_usado,
        "keyframes": len(keyframes),
        "frames_totais": len(frames_out),
        "tempo_s": round(time.time() - t0, 2),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prompt", default=PROMPT_BASE_JHONATAN)
    ap.add_argument("--negative", default=NEGATIVE_PROMPT_PADRAO)
    ap.add_argument("--imagem-base", help="imagem de entrada para modo Image2Image")
    ap.add_argument("--strength", type=float, default=0.45)
    ap.add_argument("--steps", type=int, default=6)
    ap.add_argument("--width", type=int, default=512)
    ap.add_argument("--height", type=int, default=768)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--device", default="AUTO")
    ap.add_argument("--saida", required=True)
    args = ap.parse_args()
    gerar_cena_integral(
        prompt=args.prompt,
        saida=args.saida,
        imagem_base=args.imagem_base,
        negative_prompt=args.negative,
        strength=args.strength,
        steps=args.steps,
        width=args.width,
        height=args.height,
        seed=args.seed,
        device=args.device,
    )


if __name__ == "__main__":
    main()
