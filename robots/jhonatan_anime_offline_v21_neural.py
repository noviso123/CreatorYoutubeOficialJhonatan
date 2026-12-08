#!/usr/bin/env python3
"""v21 — Motor Neural Local Quadro a Quadro com Dicionário de Visemas Rhubarb & Sincronia Labial Fluida.

Corrige os bugs do v20:
1. Degrau na abertura da boca (`ab < 0.07`): substituído por Rhubarb fonético real (`-r phonetic`)
   sobre o áudio final fundido com envelope RMS 24 fps (ataque rápido 0.88, release 0.68) e curva
   contínua por visema sem zona morta.
2. Pulo de sílabas (`passo_neural=4`): substituído por Keyframing Neural Adaptativo Labial
   (coloca keyframe neural direto em TODA troca de fonema Rhubarb, pico/vale de RMS, ápice de
   piscada e troca de cena, com gap máximo configurável <= 3 frames — ou 240/240 direto).
3. Crop facial fixo: substituído por SCRFD (`detectar_crop_rosto_preciso` via `retinaface_det_static.onnx`).
4. Articulação 1D pobre e troca de cena rígida: usa calibração 2D não-linear do `stitching_lip.onnx`
   + vetores neurais `delta_exp` por visema treinados nos 12 vídeos aprovados (ZERO pixels copiados),
   piscadas assimétricas naturais, sobrancelhas/bochechas expressivas e crossfade entre múltiplas
   cenas integrais 2D do roteiro (`chaves`).
5. Métrica de sincronia: mede `corr_visual_boca_audio` e `melhor_lag_visual_frames` nos pixels reais
   da região da boca do vídeo gerado contra o RMS real do áudio 24 fps.

Uso:
  python robots/jhonatan_anime_offline_v21_neural.py --roteiro content/jhonatan-anime-offline/ciclo20/roteiros/noite2.json --saida content/jhonatan-anime-offline/ciclo20/exemplo-noite2-v21-neural.mp4
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline_v3 import _ler_wav
from jhonatan_anime_offline_v20_neural import (
    FPS,
    H,
    LP_DIR,
    W,
    _bin_to_deg,
    _legenda_rodape,
    _limpar_pele_sardas_barba,
    _rot_mat,
    _suave,
    _transform_kp,
)
from rhubarb_lipsync import analisar_fonemas_wav
from treinar_dicionario_visemas_neural import detectar_crop_rosto_preciso

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline"
DICT_PADRAO = BASE / "ciclo20/dicionario-visemas-neural.json"
CENA_PADRAO = BASE / "assets-ciclo12/paineis-intermediarios/noite2_gesto2.jpg"
INDICE_PAINEIS = BASE / "assets-ciclo12/paineis-intermediarios/indice.json"

ESCALA_ABERTURA_VISEMA = {
    "X": 0.00,
    "A": 0.00,
    "B": 0.42,
    "G": 0.48,
    "F": 0.56,
    "H": 0.65,
    "E": 0.76,
    "C": 0.85,
    "D": 1.00,
}

ALVOS_LIP_2D_PADRAO = {
    # Calibrados empiricamente em ciclo20/calibracao-stitching-lip-2d.jpg:
    # d1 nunca deve ser negativo (d1 < 0 apaga contorno labial); d1 positivo arredonda ("O"/"U").
    "X": [0.68, 0.00],
    "A": [0.78, 0.00],
    "B": [-0.12, 0.00],
    "C": [-0.46, 0.05],
    "D": [-0.78, 0.00],
    "E": [-0.08, 0.62],
    "F": [0.15, 0.55],
    "G": [0.12, 0.25],
    "H": [-0.32, 0.10],
}

MAPA_CENARIO_SEQ = {
    "orla_noite_feira": BASE / "assets-ciclo12/paineis-intermediarios/noite2_gesto2.jpg",
    "orla_noite_ponte": BASE / "assets-ciclo12/paineis-intermediarios/noite1_gesto2.jpg",
    "noite3_varanda": BASE / "assets-ciclo10/paineis-integrados/noite_ponte_integrado.jpg",
    "quarto_manha": BASE / "assets-ciclo12/paineis-intermediarios/story1_acena2.jpg",
    "cozinha": BASE / "assets-ciclo12/paineis-intermediarios/story3_despeja2.jpg",
    "quarto": BASE / "assets-ciclo12/paineis-intermediarios/story5_gesto.jpg",
    "orla": BASE / "assets-ciclo12/paineis-intermediarios/orla_fim1.jpg",
    "treino": BASE / "assets-ciclo10/paineis-integrados/treino_integrado.jpg",
    "apresentacao": BASE / "assets-ciclo12/paineis-intermediarios/apres_gesto2.jpg",
}


def _resolver_caminho_cena(chave: dict, hint_override: str | Path | None = None) -> Path:
    if hint_override is not None:
        p = Path(hint_override)
        return p if p.is_absolute() else (ROOT / p)
    painel = str(chave.get("painel", "")).strip()
    if painel:
        for pasta in (
            BASE / "assets-ciclo12/paineis-intermediarios",
            BASE / "assets-ciclo11/paineis-sequencia",
            BASE / "assets-ciclo10/paineis-integrados",
        ):
            for ext in (".jpg", ".png", ".jpeg"):
                cand = pasta / f"{painel}{ext}"
                if cand.is_file():
                    return cand
    cen = str(chave.get("cenario", "")).strip()
    if cen in MAPA_CENARIO_SEQ and MAPA_CENARIO_SEQ[cen].is_file():
        return MAPA_CENARIO_SEQ[cen]
    return CENA_PADRAO


def _limpar_pele_buco_preciso(img_rgb: np.ndarray, box: tuple[int, int, int, int], kps5: np.ndarray | None) -> np.ndarray:
    """Remove sardas no nariz/bochechas e risquinhos de barba/bigode fino sem encostar em olhos/lábios."""
    x0, y0, x1, y1 = box
    cx_crop, cy_crop = (x0 + x1) // 2, (y0 + y1) // 2
    lado = x1 - x0
    out = _limpar_pele_sardas_barba(img_rgb, cx_crop, cy_crop, lado)
    if kps5 is None:
        return out
    h, w = out.shape[:2]
    bgr = cv2.cvtColor(out, cv2.COLOR_RGB2BGR)
    suave = cv2.bilateralFilter(bgr, d=9, sigmaColor=46, sigmaSpace=30)
    suave_rgb = cv2.cvtColor(suave, cv2.COLOR_BGR2RGB)
    nose = kps5[2]
    ml, mr = kps5[3], kps5[4]
    mw = float(np.hypot(mr[0] - ml[0], mr[1] - ml[1]))
    mc_x = float((ml[0] + mr[0]) * 0.5)
    mc_y = float((ml[1] + mr[1]) * 0.5)
    # Centro do buço entre a base do nariz e o lábio superior
    buco_x = int(round((nose[0] + mc_x) * 0.5))
    buco_y = int(round(nose[1] + (mc_y - nose[1]) * 0.52))
    mask = np.zeros((h, w), dtype=np.float32)
    cv2.ellipse(mask, (buco_x, buco_y), (max(8, int(mw * 0.62)), max(4, int(mw * 0.16))), 0, 0, 360, 0.85, -1)
    # Protege lábio e contorno da boca
    cv2.ellipse(mask, (int(round(mc_x)), int(round(mc_y))), (max(8, int(mw * 0.55)), max(5, int(mw * 0.14))), 0, 0, 360, 0.0, -1)
    mask = cv2.GaussianBlur(mask, (13, 13), 0)[:, :, None]
    res = out.astype(np.float32) * (1.0 - mask) + suave_rgb.astype(np.float32) * mask
    return np.clip(res, 0, 255).astype(np.uint8)


def _preparar_cena(
    cena_path: Path,
    sess_det,
    sess_feat,
    sess_mot,
    sess_eye,
    limpar_pele: bool,
    indice_hints: dict,
) -> dict:
    """Carrega uma cena integral 2D, ajusta cover 720x1280 e extrai features/keypoints 3D."""
    img_raw = cv2.cvtColor(cv2.imread(str(cena_path)), cv2.COLOR_BGR2RGB)
    # Remove eventual moldura branca/preta fina de folhas de quadros fatiadas
    b_vals = [img_raw[0, :, :].mean(), img_raw[-1, :, :].mean(), img_raw[:, 0, :].mean(), img_raw[:, -1, :].mean()]
    if any(v > 235.0 or v < 25.0 for v in b_vals):
        rh, rw = img_raw.shape[:2]
        my, mx = max(6, int(rh * 0.025)), max(6, int(rw * 0.025))
        img_raw = img_raw[my:rh - my, mx:rw - mx]
    escala_cov = max((W + 28) / img_raw.shape[1], (H + 28) / img_raw.shape[0])
    img_base = cv2.resize(
        img_raw,
        (int(round(img_raw.shape[1] * escala_cov)), int(round(img_raw.shape[0] * escala_cov))),
        interpolation=cv2.INTER_LANCZOS4,
    )
    hint = indice_hints.get(cena_path.stem, {}).get("olho")
    (x0, y0, x1, y1), kps5, sc_det = detectar_crop_rosto_preciso(
        img_base, sess_det, scale_crop=2.25, hint_olho_norm=tuple(hint) if hint else None
    )
    lado = x1 - x0
    if limpar_pele:
        img_base = _limpar_pele_buco_preciso(img_base, (x0, y0, x1, y1), kps5)

    crop = img_base[y0:y1, x0:x1]
    crop256 = cv2.resize(crop, (256, 256), interpolation=cv2.INTER_AREA)
    x_src = crop256.astype(np.float32).transpose(2, 0, 1)[None] / 255.0

    f_s = sess_feat.run(None, {"img": x_src})[0]
    p_s, y_s, r_s, t_s, exp_s, sc_s, kp_s = sess_mot.run(None, {"img": x_src})
    ps, ys, rs = _bin_to_deg(p_s), _bin_to_deg(y_s), _bin_to_deg(r_s)
    kp_s3 = kp_s.reshape(1, 21, 3)
    exp_s3 = exp_s.reshape(1, 21, 3)
    kp_source_full = _transform_kp(kp_s3, ps, ys, rs, exp_s3, t_s, sc_s)

    deye_0 = sess_eye.run(None, {"input": np.concatenate([kp_source_full.reshape(1, 63), np.array([[0.0, 0.0, 0.0]], np.float32)], axis=1)})[0].reshape(1, 21, 3)
    deye_1 = sess_eye.run(None, {"input": np.concatenate([kp_source_full.reshape(1, 63), np.array([[1.0, 1.0, 0.0]], np.float32)], axis=1)})[0].reshape(1, 21, 3)
    delta_eye = deye_1 - deye_0

    # ROI relativa da boca dentro do crop (para medição visual real de sincronia)
    if kps5 is not None:
        mx = float((kps5[3][0] + kps5[4][0]) * 0.5 - x0) / lado
        my = float((kps5[3][1] + kps5[4][1]) * 0.5 - y0) / lado
        mouth_box_norm = (
            max(0.05, mx - 0.14), max(0.05, my - 0.08),
            min(0.95, mx + 0.14), min(0.95, my + 0.10),
        )
    else:
        mouth_box_norm = (0.34, 0.58, 0.66, 0.78)

    yy_m, xx_m = np.mgrid[0:lado, 0:lado].astype(np.float32)
    dist_c = ((xx_m - lado * 0.5) / (lado * 0.44)) ** 2 + ((yy_m - lado * 0.48) / (lado * 0.45)) ** 2
    blend_mask = np.clip(1.0 - np.clip((dist_c - 0.55) / 0.45, 0.0, 1.0), 0.0, 1.0)
    blend_mask = cv2.GaussianBlur(blend_mask, (25, 25), 0)[:, :, None]

    return {
        "path": str(cena_path),
        "img_base": img_base,
        "box": (x0, y0, x1, y1),
        "lado": lado,
        "det_score": round(float(sc_det), 3),
        "f_s": f_s,
        "ps": ps,
        "ys": ys,
        "rs": rs,
        "t_s": t_s,
        "sc_s": sc_s,
        "kp_s3": kp_s3,
        "exp_s3": exp_s3,
        "kp_source_full": kp_source_full,
        "delta_eye": delta_eye,
        "blend_mask": blend_mask,
        "mouth_box_norm": mouth_box_norm,
    }


def _curva_piscar(t: float, piscar_em: list[float]) -> float:
    """Piscada assimétrica natural (~2 frames fechando, 1.5 no ápice, ~3 frames abrindo)."""
    best = 0.0
    for tp in piscar_em:
        dt = t - tp
        if 0.0 <= dt < 0.085:
            best = max(best, dt / 0.085)
        elif 0.085 <= dt < 0.125:
            best = max(best, 1.0)
        elif 0.125 <= dt < 0.250:
            best = max(best, 1.0 - (dt - 0.125) / 0.125)
    return float(np.clip(best, 0.0, 1.0))


def _selecionar_keyframes_adaptativos(
    n: int,
    fonemas: list[str],
    env_fala: np.ndarray,
    piscar_em: list[float],
    max_gap: int = 3,
    min_step: int = 2,
    crossfade_frames: list[int] | None = None,
) -> list[int]:
    """Coloca keyframe neural no centro de cada visema Rhubarb, fechamentos A/X, picos RMS e piscadas."""
    obrigatorios = {0, n - 1}
    candidatos = set()

    # Segmentos contíguos de fonema Rhubarb
    ini = 0
    while ini < n:
        fim = ini + 1
        while fim < n and fonemas[fim] == fonemas[ini]:
            fim += 1
        vis = fonemas[ini]
        dur_seg = fim - ini
        # Escolhe frame representativo: fechamento no meio de A/X, ou pico RMS no visema aberto
        if vis in ("A", "X"):
            if dur_seg <= 2:
                candidatos.add(ini)
            else:
                candidatos.add(ini + dur_seg // 2)
                if dur_seg >= 6:
                    candidatos.add(ini + 1)
                    candidatos.add(fim - 2)
        else:
            best_f = ini + int(np.argmax(env_fala[ini:fim]))
            candidatos.add(best_f)
        ini = fim

    # Picos e vales locais fortes do envelope RMS
    for i in range(1, n - 1):
        v = env_fala[i]
        if v >= env_fala[i - 1] and v >= env_fala[i + 1] and v > 0.35:
            candidatos.add(i)
        elif v <= env_fala[i - 1] and v <= env_fala[i + 1] and (env_fala[i - 1] - v > 0.16 or env_fala[i + 1] - v > 0.16):
            candidatos.add(i)

    # Piscadas (início, ápice fechado, aberto) — obrigatórios para não perder o fechamento dos olhos
    for tp in piscar_em:
        f_ap = int(round((tp + 0.10) * FPS))
        for d in (-2, 0, 2):
            if 0 <= f_ap + d < n:
                obrigatorios.add(f_ap + d)

    if crossfade_frames:
        for cf in crossfade_frames:
            if 0 <= cf < n:
                candidatos.add(cf)

    # Filtra candidatos próximos (< min_step) preservando obrigatórios e pontos de fechamento/pico
    selecionados = sorted(obrigatorios)
    for f in sorted(candidatos):
        if any(abs(f - s) < min_step for s in selecionados):
            continue
        selecionados.append(f)
        selecionados.sort()

    # Garante gap máximo <= max_gap
    extras = set()
    for a, b in zip(selecionados[:-1], selecionados[1:]):
        if b - a > max_gap:
            passos = math.ceil((b - a) / max_gap)
            for p in range(1, passos):
                extras.add(int(round(a + (b - a) * p / passos)))
    return sorted(set(selecionados) | extras)


def _correlacao_com_lag(x: np.ndarray, y: np.ndarray, max_lag: int = 6):
    if x.std() < 1e-8 or y.std() < 1e-8:
        return 0.0, 0
    n = len(x)
    c0 = float(np.corrcoef(x, y)[0, 1])
    melhor_lag = 0
    melhor_c = -2.0
    for lag in range(-max_lag, max_lag + 1):
        xs = x[max(0, lag):n + min(0, lag)]
        ys = y[max(0, -lag):n + min(0, -lag)]
        if len(xs) >= 12 and xs.std() > 1e-8 and ys.std() > 1e-8:
            c = float(np.corrcoef(xs, ys)[0, 1])
            if c > melhor_c:
                melhor_c = c
                melhor_lag = lag
    return c0, melhor_lag


def gerar_pranchas_inspecao(
    frames_rgb: list[np.ndarray],
    cenas_boxes: list[tuple[int, int, int, int]],
    cenas_idx: list[int],
    fonemas: list[str],
    rms: np.ndarray,
    out_dir: Path,
    tag: str = "v21",
):
    """Gera contato-frames, contato-rosto e tira-boca-fala (16 frames consecutivos na fala ativa)."""
    n = len(frames_rgb)
    # 1. contato-frames (12 quadros espaçados 3x4)
    idxs_12 = [int(round(i * (n - 1) / 11)) for i in range(12)]
    cw, ch = 240, 426
    grid_f = Image.new("RGB", (4 * cw, 3 * ch), (12, 16, 22))
    draw_f = ImageDraw.Draw(grid_f)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 16)
    except Exception:
        font = ImageFont.load_default()

    for k, fi in enumerate(idxs_12):
        im = Image.fromarray(frames_rgb[fi]).resize((cw, ch), Image.Resampling.LANCZOS)
        gx, gy = (k % 4) * cw, (k // 4) * ch
        grid_f.paste(im, (gx, gy))
        draw_f.rectangle([gx + 4, gy + 4, gx + 150, gy + 26], fill=(0, 0, 0))
        draw_f.text((gx + 8, gy + 7), f"f={fi:03d} ({fonemas[fi]})", fill=(255, 255, 0), font=font)
    grid_f.save(out_dir / f"contato-frames-{tag}.jpg", quality=92)

    # 2. contato-rosto (12 closes focados no rosto, incluindo piscadas e visemas diversos)
    rc_sz = 260
    grid_r = Image.new("RGB", (4 * rc_sz, 3 * rc_sz), (12, 16, 22))
    draw_r = ImageDraw.Draw(grid_r)
    idxs_rosto = sorted(set([0, 24, 36, 48, 66, 94, 110, 140, 156, 185, 212, min(n - 1, 232)]))[:12]
    while len(idxs_rosto) < 12:
        idxs_rosto.append(min(n - 1, idxs_rosto[-1] + 5))
    for k, fi in enumerate(idxs_rosto):
        fr = frames_rgb[fi]
        x0, y0, x1, y1 = cenas_boxes[cenas_idx[fi]]
        # Recorta centrado no rosto ajustado para 720x1280
        fh, fw = fr.shape[:2]
        cx = max(140, min(fw - 140, (x0 + x1) // 2))
        cy = max(140, min(fh - 140, int(y0 + (y1 - y0) * 0.48)))
        half = max(130, int((x1 - x0) * 0.36))
        rx0, ry0 = max(0, cx - half), max(0, cy - half)
        rx1, ry1 = min(fw, cx + half), min(fh, cy + half)
        crop = Image.fromarray(fr[ry0:ry1, rx0:rx1]).resize((rc_sz, rc_sz), Image.Resampling.LANCZOS)
        gx, gy = (k % 4) * rc_sz, (k // 4) * rc_sz
        grid_r.paste(crop, (gx, gy))
        draw_r.rectangle([gx + 4, gy + 4, gx + 175, gy + 26], fill=(0, 0, 0))
        draw_r.text((gx + 8, gy + 7), f"f={fi:03d} {fonemas[fi]} r={rms[fi]:.2f}", fill=(0, 255, 180), font=font)
    grid_r.save(out_dir / f"contato-rosto-{tag}.jpg", quality=92)

    # 3. tira-boca-fala (16 frames consecutivos na janela de maior variedade/atividade vocal)
    best_ini, best_score = 12, -1.0
    for ini in range(0, max(1, n - 16)):
        seg_r = rms[ini:ini + 16]
        seg_f = set(fonemas[ini:ini + 16])
        sc = float(seg_r.mean()) + 0.15 * float(seg_r.std()) + 0.03 * len(seg_f)
        if sc > best_score:
            best_score = sc
            best_ini = ini
    tb_sz = 220
    grid_b = Image.new("RGB", (4 * tb_sz, 4 * tb_sz), (12, 16, 22))
    draw_b = ImageDraw.Draw(grid_b)
    for k in range(16):
        fi = min(n - 1, best_ini + k)
        fr = frames_rgb[fi]
        fh, fw = fr.shape[:2]
        x0, y0, x1, y1 = cenas_boxes[cenas_idx[fi]]
        cx = max(120, min(fw - 120, (x0 + x1) // 2))
        cy = max(120, min(fh - 120, int(y0 + (y1 - y0) * 0.62)))
        half = max(95, int((x1 - x0) * 0.25))
        rx0, ry0 = max(0, cx - half), max(0, cy - half)
        rx1, ry1 = min(fw, cx + half), min(fh, cy + half)
        crop = Image.fromarray(fr[ry0:ry1, rx0:rx1]).resize((tb_sz, tb_sz), Image.Resampling.LANCZOS)
        gx, gy = (k % 4) * tb_sz, (k // 4) * tb_sz
        grid_b.paste(crop, (gx, gy))
        draw_b.rectangle([gx + 4, gy + 4, gx + 195, gy + 26], fill=(0, 0, 0))
        draw_b.text((gx + 8, gy + 7), f"f={fi:03d} vis={fonemas[fi]} r={rms[fi]:.2f}", fill=(255, 220, 80), font=font)
    grid_b.save(out_dir / f"tira-boca-fala-{tag}.jpg", quality=92)


def render(
    roteiro: dict,
    saida: str | Path,
    cena_path: str | Path | None = None,
    dicionario_path: str | Path | None = None,
    modo_kf: str = "adaptativo",
    max_gap: int = 3,
    min_step: int = 2,
    limpar_pele: bool = True,
    peso_exp_dict: float = 0.45,
    lip_gain: float = 1.05,
    pranchas_tag: str | None = None,
) -> Path:
    t_ini = time.time()
    saida = Path(saida).resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)
    if not (LP_DIR / "warping_spade.onnx").is_file():
        raise FileNotFoundError(f"Modelos LivePortrait ONNX ausentes em {LP_DIR}")

    dur = float(roteiro.get("duracao", 10.0))
    n = int(round(dur * FPS))
    audio = Path(roteiro["audio"])
    if not audio.is_absolute():
        audio = ROOT / audio

    # 1. Análise fonética REAL Rhubarb (-r phonetic) diretamente sobre o áudio final
    rh_cache = BASE / "ciclo20/rhubarb_cache"
    fonemas = analisar_fonemas_wav(audio, fps=FPS, cache_dir=rh_cache, n_frames=n)

    raw, sr, _ = _ler_wav(audio)
    rms = np.array([
        np.sqrt(np.mean(raw[int(i * sr / FPS):int((i + 1) * sr / FPS)] ** 2))
        if int((i + 1) * sr / FPS) <= len(raw) else 0.0
        for i in range(n)
    ])
    ativos_idx = np.where(rms >= 0.010)[0]
    limiar_sil = 0.010
    if len(ativos_idx) >= 6:
        rms_ref = max(1e-5, float(np.percentile(rms[ativos_idx], 90)))
    else:
        rms_ref = max(1e-5, float(np.max(rms)))

    # Envelope contínuo de fala com ataque rápido (0.88) e release limpo (0.68), 0 no silêncio
    env_fala = np.zeros(n, dtype=np.float32)
    atual = 0.0
    for i in range(n):
        if rms[i] < limiar_sil:
            alvo = 0.0
        else:
            alvo = float(np.clip((rms[i] / rms_ref - 0.06) / 0.82, 0.05, 1.0))
        atual += (alvo - atual) * (0.88 if alvo > atual else 0.68)
        env_fala[i] = 0.0 if rms[i] < limiar_sil else atual
    enfase = _suave(env_fala, 7)
    enfase = enfase / max(0.25, float(np.percentile(enfase, 95)))

    # 2. Carrega dicionário neural de visemas treinado nos 12 vídeos
    dp = Path(dicionario_path) if dicionario_path else DICT_PADRAO
    if dp.is_file():
        dict_data = json.loads(dp.read_text(encoding="utf-8"))
        kps_boca = set(dict_data.get("keypoints_boca", []))
        vis_dict = dict_data.get("visemas", {})
        est_cab = dict_data.get("estatisticas_cabeca_12videos", {})
    else:
        kps_boca = set(range(21))
        vis_dict = {}
        est_cab = {}

    alvos_lip = {}
    delta_exps = {}
    for v, pad in ALVOS_LIP_2D_PADRAO.items():
        if v in vis_dict:
            alvos_lip[v] = np.array(vis_dict[v].get("lip_2d_alvo", pad), dtype=np.float32)
            delta_exps[v] = np.array(vis_dict[v].get("delta_exp_mediana", np.zeros((21, 3))), dtype=np.float32)
        else:
            alvos_lip[v] = np.array(pad, dtype=np.float32)
            delta_exps[v] = np.zeros((21, 3), dtype=np.float32)

    # 3. Calcula trajetória por frame de lip_2d e delta_exp (com fechamento seco em A/X)
    lip_seq = np.zeros((n, 2), dtype=np.float32)
    exp_seq = np.zeros((n, 21, 3), dtype=np.float32)
    abertura_ctrl = np.zeros(n, dtype=np.float32)

    mask_boca = np.zeros((21, 1), dtype=np.float32)
    for kb in kps_boca:
        mask_boca[kb, 0] = 1.0
    mask_expr = 1.0 - mask_boca

    for i in range(n):
        vis = fonemas[i] if i < len(fonemas) else "X"
        e = float(env_fala[i])
        silencio = rms[i] < limiar_sil
        if silencio or vis in ("X", "A"):
            v_use = "X" if silencio else "A"
            lip_seq[i] = alvos_lip[v_use]
            abertura_ctrl[i] = 0.0
            exp_seq[i] = delta_exps[v_use] * (mask_boca * 0.35 + mask_expr * 0.25)
        else:
            base_2d = alvos_lip[vis]
            ganho_h = float(np.clip(0.55 + 0.50 * e, 0.45, 1.05))
            if base_2d[0] < 0:
                ganho_v = float(np.clip((0.40 + 0.68 * e) * lip_gain, 0.30, 1.15))
                lip_seq[i, 0] = base_2d[0] * ganho_v
            else:
                lip_seq[i, 0] = base_2d[0] * float(np.clip(1.20 - 0.50 * e, 0.50, 1.20))
            lip_seq[i, 1] = max(0.0, float(base_2d[1] * ganho_h))
            abertura_ctrl[i] = float(np.clip(-lip_seq[i, 0] + 0.35 * lip_seq[i, 1], 0.0, 1.2))
            pb = float(peso_exp_dict * min(1.15, 0.38 + 0.85 * e))
            pe = float(peso_exp_dict * (0.35 + 0.50 * enfase[i]))
            exp_seq[i] = delta_exps[vis] * (mask_boca * pb + mask_expr * pe)

    # Suavização [0.18, 0.64, 0.18] desligada em frames A/X ou silêncio para manter fechamento instantâneo
    lip_sm = lip_seq.copy()
    exp_sm = exp_seq.copy()
    for i in range(1, n - 1):
        if rms[i] >= limiar_sil and fonemas[i] not in ("X", "A"):
            lip_sm[i] = 0.18 * lip_seq[i - 1] + 0.64 * lip_seq[i] + 0.18 * lip_seq[i + 1]
            exp_sm[i] = 0.18 * exp_seq[i - 1] + 0.64 * exp_seq[i] + 0.18 * exp_seq[i + 1]

    # 4. Carrega sessões ONNX e prepara cenas integrais do roteiro
    so = ort.SessionOptions()
    so.intra_op_num_threads = 4
    sess_det = ort.InferenceSession(str(LP_DIR / "retinaface_det_static.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_feat = ort.InferenceSession(str(LP_DIR / "appearance_feature_extractor.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_mot = ort.InferenceSession(str(LP_DIR / "motion_extractor.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_warp = ort.InferenceSession(str(LP_DIR / "warping_spade.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_eye = ort.InferenceSession(str(LP_DIR / "stitching_eye.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_lip = ort.InferenceSession(str(LP_DIR / "stitching_lip.onnx"), sess_options=so, providers=["CPUExecutionProvider"])

    indice_hints = json.loads(INDICE_PAINEIS.read_text(encoding="utf-8")) if INDICE_PAINEIS.is_file() else {}
    chaves = roteiro.get("chaves") or [{"t": 0.0, "painel": "noite2_gesto2"}]
    if cena_path is not None:
        chaves = [{"t": 0.0, "_override": cena_path}]

    cenas = []
    cena_por_frame = np.zeros(n, dtype=int)
    t_trocas = []
    paths_usados = {}
    for ch in sorted(chaves, key=lambda c: float(c.get("t", 0.0))):
        cp = _resolver_caminho_cena(ch, ch.get("_override")).resolve()
        if str(cp) not in paths_usados:
            paths_usados[str(cp)] = len(cenas)
            cenas.append(_preparar_cena(cp, sess_det, sess_feat, sess_mot, sess_eye, limpar_pele, indice_hints))
        idx_c = paths_usados[str(cp)]
        t_ini_ch = float(ch.get("t", 0.0))
        fi_ch = max(0, min(n - 1, int(round(t_ini_ch * FPS))))
        if fi_ch > 0:
            t_trocas.append(fi_ch)
        cena_por_frame[fi_ch:] = idx_c

    # 5. Seleciona keyframes neurais
    piscar_em = [1.35, 3.70, 6.25, 8.60]
    if modo_kf == "direto":
        keyframes_by_scene = {c_idx: list(range(n)) for c_idx in range(len(cenas))}
    else:
        cf_extras = []
        for tf in t_trocas:
            cf_extras.extend(range(max(0, tf - 3), min(n, tf + 4)))
        kfs_global = _selecionar_keyframes_adaptativos(
            n, fonemas, env_fala, piscar_em, max_gap=max_gap, min_step=min_step, crossfade_frames=cf_extras
        )
        # Cada cena só precisa de keyframes dentro do seu intervalo (+ margem de crossfade +-4)
        keyframes_by_scene = {}
        for c_idx in range(len(cenas)):
            mask_c = cena_por_frame == c_idx
            if not mask_c.any():
                continue
            indices_c = np.where(mask_c)[0]
            min_f = max(0, int(indices_c.min()) - 4)
            max_f = min(n - 1, int(indices_c.max()) + 4)
            kfs_c = sorted({f for f in kfs_global if min_f <= f <= max_f} | {min_f, max_f})
            keyframes_by_scene[c_idx] = kfs_c

    amp_p = max(1.8, min(3.4, float(est_cab.get("dp", 2.4)) * 0.9))
    amp_y = max(2.8, min(4.8, float(est_cab.get("dy", 3.6)) * 0.9))
    amp_r = max(1.4, min(2.8, float(est_cab.get("dr", 2.0)) * 0.9))

    def _rodar_cena(c_idx: int, kfs_c: list[int], total_label: str) -> list[np.ndarray | None]:
        c = cenas[c_idx]
        lado = c["lado"]
        kf_crops = {}
        ativos_c = ativos_idx
        ini_fala = ativos_c[0] / FPS if len(ativos_c) else 0.0
        fim_fala = ativos_c[-1] / FPS if len(ativos_c) else dur

        for ki, idx in enumerate(kfs_c, 1):
            t = idx / FPS
            enf = float(np.clip(enfase[idx], 0.0, 1.0))
            falando = (ini_fala <= t <= fim_fala) and rms[idx] >= limiar_sil
            piscar = _curva_piscar(t, piscar_em)

            dp_s = amp_p * math.sin(t * 1.18) - 2.0 * enf
            dy_s = amp_y * math.sin(t * 0.72 + 0.35) + (1.4 * enf if falando else 0.0)
            dr_s = amp_r * math.sin(t * 0.88) - 1.0 * enf

            exp_total = c["exp_s3"] + exp_sm[idx][None]
            kp_base = _transform_kp(c["kp_s3"], c["ps"] + dp_s, c["ys"] + dy_s, c["rs"] + dr_s, exp_total, c["t_s"], c["sc_s"])

            # Calibração 2D exata via stitching_lip.onnx no pose atual
            dl0 = sess_lip.run(None, {"input": np.concatenate([kp_base.reshape(1, 63), np.array([[0.0, 0.0]], np.float32)], axis=1)})[0].reshape(1, 21, 3)
            dlv = sess_lip.run(None, {"input": np.concatenate([kp_base.reshape(1, 63), lip_sm[idx][None]], axis=1)})[0].reshape(1, 21, 3)
            kd = kp_base + (dlv - dl0) + c["delta_eye"] * float(piscar * 1.05)

            out = sess_warp.run(None, {"feature_3d": c["f_s"], "kp_driving": kd.astype(np.float32), "kp_source": c["kp_source_full"]})[0]
            rgb512 = np.clip(out[0].transpose(1, 2, 0) * 255.0, 0, 255).astype(np.uint8)
            kf_crops[idx] = cv2.resize(rgb512, (lado, lado), interpolation=cv2.INTER_LANCZOS4)
            if ki == 1 or ki % 15 == 0 or ki == len(kfs_c):
                print(f"[v21 {total_label}] kf {ki}/{len(kfs_c)} (frame {idx}/{n}) | elapsed={time.time()-t_ini:.1f}s", flush=True)

        seq = [None] * n
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        yy_l, xx_l = np.mgrid[0:lado, 0:lado].astype(np.float32)
        for kp_i in range(len(kfs_c) - 1):
            i0, i1 = kfs_c[kp_i], kfs_c[kp_i + 1]
            a, b = kf_crops[i0], kf_crops[i1]
            seq[i0] = a
            span = i1 - i0
            if span > 1:
                ga = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
                gb = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY)
                fab = dis.calc(ga, gb, None)
                fba = dis.calc(gb, ga, None)
                for j in range(1, span):
                    alpha = j / float(span)
                    wa = cv2.remap(a, xx_l - alpha * fab[:, :, 0], yy_l - alpha * fab[:, :, 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                    wb = cv2.remap(b, xx_l - (1.0 - alpha) * fba[:, :, 0], yy_l - (1.0 - alpha) * fba[:, :, 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                    seq[i0 + j] = np.clip(wa.astype(np.float32) * (1.0 - alpha) + wb.astype(np.float32) * alpha, 0, 255).astype(np.uint8)
        seq[kfs_c[-1]] = kf_crops[kfs_c[-1]]
        return seq

    seqs_por_cena = {}
    total_kfs_render = 0
    for c_idx, kfs_c in keyframes_by_scene.items():
        total_kfs_render += len(kfs_c)
        seqs_por_cena[c_idx] = _rodar_cena(c_idx, kfs_c, f"cena{c_idx+1}/{len(keyframes_by_scene)}")

    # 6. Monta os 240 quadros 720x1280, mede abertura visual real na ROI da boca e encoda MP4
    def _render_frame_cena(c_idx: int, i: int) -> tuple[np.ndarray, np.ndarray, tuple[int, int, int, int]]:
        c = cenas[c_idx]
        x0, y0, x1, y1 = c["box"]
        quadro_full = c["img_base"].copy()
        crop_anim = seqs_por_cena[c_idx][i]
        roi = quadro_full[y0:y1, x0:x1].astype(np.float32)
        bm = c["blend_mask"]
        quadro_full[y0:y1, x0:x1] = np.clip(roi * (1.0 - bm) + crop_anim.astype(np.float32) * bm, 0, 255).astype(np.uint8)

        bh, bw = quadro_full.shape[:2]
        mx_cam, my_cam = max(0, bw - W), max(0, bh - H)
        t = i / FPS
        p = t / dur
        ease = p * p * (3 - 2 * p)
        bx = int(np.clip(mx_cam * 0.5 + 5 * math.sin(t * 0.7), 0, mx_cam))
        by = int(np.clip(my_cam * (0.45 - 0.14 * ease) + 3 * math.cos(t * 1.1), 0, my_cam))
        fr_rgb = quadro_full[by:by + H, bx:bx + W]
        if fr_rgb.shape[:2] != (H, W):
            fr_rgb = cv2.resize(fr_rgb, (W, H), interpolation=cv2.INTER_LANCZOS4)

        # Extrai patch normalizado da boca diretamente dos pixels sintetizados (56x40)
        mx0, my0, mx1, my1 = c["mouth_box_norm"]
        cl = c["lado"]
        mouth_patch = crop_anim[int(my0 * cl):int(my1 * cl), int(mx0 * cl):int(mx1 * cl)]
        mouth_patch = cv2.resize(mouth_patch, (56, 40), interpolation=cv2.INTER_AREA).astype(np.float32)
        return fr_rgb, mouth_patch, (x0 - bx, y0 - by, x1 - bx, y1 - by)

    frases = roteiro.get("legenda_frases") or []
    frames_dir = saida.with_suffix(".frames")
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    frames_leg_list = []
    frame_boxes = []
    mouth_patches = []
    diffs = []
    anterior = None

    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
            "-r", str(FPS), "-i", "-", "-i", str(audio),
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-t", str(dur), str(saida),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    for i in range(n):
        c_idx = int(cena_por_frame[i])
        fr_rgb, m_patch, f_box = _render_frame_cena(c_idx, i)

        # Crossfade suave de 6 frames centrado nos pontos de troca de cena
        for tf in t_trocas:
            if abs(i - tf) <= 3 and tf > 0:
                c_prev = int(cena_por_frame[tf - 1])
                c_next = int(cena_por_frame[tf])
                if c_prev != c_next and seqs_por_cena.get(c_prev, [None])[i] is not None and seqs_por_cena.get(c_next, [None])[i] is not None:
                    alpha = float(np.clip((i - (tf - 3)) / 6.0, 0.0, 1.0))
                    fr_a, mp_a, box_a = _render_frame_cena(c_prev, i)
                    fr_b, mp_b, box_b = _render_frame_cena(c_next, i)
                    fr_rgb = np.clip(fr_a.astype(np.float32) * (1.0 - alpha) + fr_b.astype(np.float32) * alpha, 0, 255).astype(np.uint8)
                    m_patch = mp_a * (1.0 - alpha) + mp_b * alpha
                    f_box = box_b if alpha >= 0.5 else box_a
                break

        mouth_patches.append((c_idx, m_patch))
        frame_boxes.append(f_box)

        t = i / FPS
        texto_leg = next((seg[2] for seg in frases if seg[0] <= t <= seg[1]), "")
        fr_leg = _legenda_rodape(fr_rgb, texto_leg)
        frames_leg_list.append(fr_leg)

        if anterior is not None:
            diffs.append(float(np.abs(fr_leg.astype(np.float32) - anterior).mean()))
        anterior = fr_leg.astype(np.float32)

        if i % 12 == 0 or i == n - 1:
            Image.fromarray(fr_leg, "RGB").save(frames_dir / f"f{i:04d}.jpg", quality=92)
        proc.stdin.write(fr_leg.tobytes())

    proc.stdin.close()
    proc.wait()

    # 7. Mede sincronia VISUAL REAL nos pixels da região da boca contra RMS 24 fps
    mov_visual = np.zeros(n, dtype=np.float32)
    for c_idx in set(cena_por_frame.tolist()):
        idx_c = [k for k in range(n) if mouth_patches[k][0] == c_idx]
        if not idx_c:
            continue
        fechado_idx = [k for k in idx_c if rms[k] < limiar_sil or fonemas[k] in ("X", "A")]
        if not fechado_idx:
            fechado_idx = sorted(idx_c, key=lambda k: rms[k])[:max(1, len(idx_c) // 5)]
        ref_m = np.median(np.stack([mouth_patches[k][1] for k in fechado_idx], axis=0), axis=0)
        for k in idx_c:
            mov_visual[k] = float(np.mean(np.abs(mouth_patches[k][1] - ref_m)))

    corr_ctrl, lag_ctrl = _correlacao_com_lag(abertura_ctrl, rms)
    corr_vis, lag_vis = _correlacao_com_lag(mov_visual, rms)

    if pranchas_tag:
        gerar_pranchas_inspecao(
            frames_leg_list,
            frame_boxes,
            list(range(n)),
            fonemas,
            rms,
            saida.parent,
            tag=pranchas_tag,
        )

    tempo_total = round(time.time() - t_ini, 2)
    metricas = {
        "saida": str(saida),
        "duracao_s": dur,
        "frames": n,
        "keyframes_neurais": total_kfs_render,
        "modo_kf": modo_kf,
        "max_gap": max_gap,
        "cenas_usadas": [{"path": c["path"], "det_score": c["det_score"], "box": list(c["box"])} for c in cenas],
        "motor": "v21-neural-rhubarb-dicionario-2d-ciclo20",
        "audio": str(audio),
        "tempo_render_s": tempo_total,
        "sincronia_controle_audio": {"corr_controle_rms": round(corr_ctrl, 3), "melhor_lag_frames": int(lag_ctrl)},
        "sincronia_visual_real": {"corr_visual_boca_audio": round(corr_vis, 3), "melhor_lag_visual_frames": int(lag_vis)},
        "movimento": {
            "diff_media_entre_frames": round(float(np.mean(diffs)), 3),
            "diff_max": round(float(np.max(diffs)), 3),
            "piscadas": len(piscar_em),
        },
    }
    saida.with_suffix(".metricas.json").write_text(json.dumps(metricas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(metricas, ensure_ascii=False), flush=True)
    return saida


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--roteiro", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--cena", help="caminho opcional de cena única integral 2D")
    ap.add_argument("--dicionario", help="caminho do dicionario-visemas-neural.json")
    ap.add_argument("--modo-kf", choices=["adaptativo", "direto"], default="adaptativo")
    ap.add_argument("--max-gap", type=int, default=3)
    ap.add_argument("--min-step", type=int, default=2)
    ap.add_argument("--sem-limpar-pele", action="store_true")
    ap.add_argument("--peso-exp", type=float, default=0.45)
    ap.add_argument("--lip-gain", type=float, default=1.05)
    ap.add_argument("--pranchas-tag", help="ex: v21 -> salva contato-frames, contato-rosto e tira-boca-fala")
    a = ap.parse_args()
    render(
        json.loads(Path(a.roteiro).read_text(encoding="utf-8")),
        a.saida,
        cena_path=a.cena,
        dicionario_path=a.dicionario,
        modo_kf=a.modo_kf,
        max_gap=a.max_gap,
        min_step=a.min_step,
        limpar_pele=not a.sem_limpar_pele,
        peso_exp_dict=a.peso_exp,
        lip_gain=a.lip_gain,
        pranchas_tag=a.pranchas_tag,
    )
