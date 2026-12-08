#!/usr/bin/env python3
"""Ciclo 20 — Treinamento do Dicionário Neural de Visemas e Expressões nos 12 Vídeos + Calibração 2D do stitching_lip.

1. Valida e exporta `detectar_crop_rosto_preciso` (SCRFD `retinaface_det_static.onnx`).
2. Analisa os 12 áudios originais com Rhubarb Lip Sync (`-r phonetic`, 24 fps).
3. Extrai apenas vetores 3D de movimento (`exp[21,3]`, `pitch`, `yaw`, `roll`) dos 12 vídeos via
   `motion_extractor.onnx` (ZERO pixels copiados) e constrói `dicionario-visemas-neural.json`
   para as formas A, B, C, D, E, F, G, H, X + estatísticas naturais de cabeça.
4. Gera prancha 3x3 de calibração 2D de `stitching_lip.onnx` (`calibracao-stitching-lip-2d.jpg`)
   variando d0 e d1 em [-0.85, 0.0, +0.85] para inspeção visual.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from jhonatan_anime_offline_v3 import _ler_wav
from jhonatan_anime_offline_v20_neural import _bin_to_deg
from rhubarb_lipsync import FONEMAS_VALIDOS, analisar_fonemas_wav

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline"
LP_DIR = ROOT / "models/liveportrait-onnx"
IDS = [
    "noite1", "noite2", "noite3", "story1", "story2", "story3",
    "story4", "story5", "story6", "orla", "treino", "apresentacao",
]
FPS = 24
N_FRAMES = 240


def detectar_scrfd(img_rgb: np.ndarray, sess_det, conf_thresh: float = 0.35):
    """Decodifica RetinaFace/SCRFD 512x512 retornando (score, bbox_xyxy, kps5_xy) ou None."""
    if sess_det is None:
        return None
    h, w = img_rgb.shape[:2]
    scale = 512.0 / max(h, w)
    nw, nh = int(round(w * scale)), int(round(h * scale))
    res = cv2.resize(img_rgb, (nw, nh), interpolation=cv2.INTER_AREA)
    canvas = np.zeros((512, 512, 3), dtype=np.float32)
    canvas[:nh, :nw] = res.astype(np.float32)
    blob = ((canvas - 127.5) / 128.0).transpose(2, 0, 1)[None].astype(np.float32)
    inp_name = sess_det.get_inputs()[0].name
    outs = sess_det.run(None, {inp_name: blob})

    best = None
    for idx, stride in enumerate((8, 16, 32)):
        scores = outs[idx].ravel()
        bboxes = outs[idx + 3]
        kpss = outs[idx + 6]
        gh = gw = 512 // stride
        yy, xx = np.mgrid[:gh, :gw]
        centers = np.stack([xx, yy], axis=-1).reshape(-1, 2) * stride
        centers = np.repeat(centers, 2, axis=0).astype(np.float32)
        m = scores >= conf_thresh
        if not m.any():
            continue
        sc = scores[m]
        bb = bboxes[m] * stride
        kp = kpss[m] * stride
        c = centers[m]
        x1 = c[:, 0] - bb[:, 0]
        y1 = c[:, 1] - bb[:, 1]
        x2 = c[:, 0] + bb[:, 2]
        y2 = c[:, 1] + bb[:, 3]
        boxes = np.stack([x1, y1, x2, y2], axis=1) / scale
        # Escolhe detecção com melhor score * área suavizada (evita micro falsos positivos)
        areas = np.maximum(1.0, (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1]))
        rank = sc * np.sqrt(np.minimum(areas, 400.0 * 400.0))
        top = int(np.argmax(rank))
        cand_score = float(sc[top])
        cand_rank = float(rank[top])
        if best is None or cand_rank > best[0]:
            kps5 = (kp[top].reshape(5, 2) + c[top]) / scale
            best = (cand_rank, cand_score, boxes[top], kps5)

    if best is None:
        return None
    _, sc, box, kps5 = best
    return sc, box.astype(np.float32), kps5.astype(np.float32)


def detectar_crop_rosto_preciso(
    img_rgb: np.ndarray,
    sess_det,
    scale_crop: float = 2.25,
    hint_olho_norm: tuple[float, float] | None = None,
) -> tuple[tuple[int, int, int, int], np.ndarray | None, float]:
    """Retorna crop quadrado LivePortrait (x0, y0, x1, y1), kps5 e confidence."""
    h, w = img_rgb.shape[:2]
    det = detectar_scrfd(img_rgb, sess_det, conf_thresh=0.35)
    if det is not None:
        sc, box, kps5 = det
        bw = float(box[2] - box[0])
        bh = float(box[3] - box[1])
        s_face = max(bw, bh * 0.85)
        lado = int(round(min(max(s_face * scale_crop, 140.0), float(min(h, w)))))
        cx = float((box[0] + box[2]) * 0.5)
        cy = float(box[1] + bh * 0.43)
        x0 = int(round(max(0.0, min(float(w - lado), cx - lado * 0.5))))
        y0 = int(round(max(0.0, min(float(h - lado), cy - lado * 0.48))))
        return (x0, y0, x0 + lado, y0 + lado), kps5, sc

    # Fallback usando hint se disponível ou padrão retrato 9:16
    if hint_olho_norm is not None:
        hx, hy = hint_olho_norm[0] * w, hint_olho_norm[1] * h
        lado = int(min(w, h * 0.52))
        x0 = int(max(0, min(w - lado, hx - lado * 0.5)))
        y0 = int(max(0, min(h - lado, hy - lado * 0.42)))
        return (x0, y0, x0 + lado, y0 + lado), None, 0.0

    y0, y1 = int(h * 0.04), int(h * 0.58)
    lado = min(y1 - y0, w)
    x0 = max(0, min(w - lado, w // 2 - lado // 2))
    return (x0, y0, x0 + lado, y0 + lado), None, 0.0


def _gerar_calibracao_lip_2d(sess_feat, sess_mot, sess_warp, sess_lip, sess_det, out_img: Path):
    """Sonda e renderiza matriz 3x3 de stitching_lip(d0, d1) na cena padrão."""
    cena_p = BASE / "assets-ciclo12/paineis-intermediarios/noite2_gesto2.jpg"
    img = cv2.cvtColor(cv2.imread(str(cena_p)), cv2.COLOR_BGR2RGB)
    (x0, y0, x1, y1), _, sc = detectar_crop_rosto_preciso(img, sess_det)
    crop = img[y0:y1, x0:x1]
    crop256 = cv2.resize(crop, (256, 256), interpolation=cv2.INTER_AREA)
    x_src = crop256.astype(np.float32).transpose(2, 0, 1)[None] / 255.0

    f_s = sess_feat.run(None, {"img": x_src})[0]
    p_s, y_s, r_s, t_s, exp_s, sc_s, kp_s = sess_mot.run(None, {"img": x_src})
    ps, ys, rs = _bin_to_deg(p_s), _bin_to_deg(y_s), _bin_to_deg(r_s)

    def rot_mat(p, y, r):
        pr, yr, rr = np.deg2rad([p, y, r])
        rx = np.array([[1, 0, 0], [0, np.cos(pr), -np.sin(pr)], [0, np.sin(pr), np.cos(pr)]], np.float32)
        ry = np.array([[np.cos(yr), 0, np.sin(yr)], [0, 1, 0], [-np.sin(yr), 0, np.cos(yr)]], np.float32)
        rz = np.array([[np.cos(rr), -np.sin(rr), 0], [np.sin(rr), np.cos(rr), 0], [0, 0, 1]], np.float32)
        return rx @ ry @ rz

    rmat = rot_mat(ps, ys, rs)
    kp0 = ((kp_s.reshape(1, 21, 3) + exp_s.reshape(1, 21, 3)) @ rmat.T * sc_s + t_s.reshape(1, 1, 3)).astype(np.float32)

    d0_vals = [-0.85, -0.40, 0.0, 0.65]
    d1_vals = [-0.85, 0.0, 0.85]
    cell = 260
    grid = Image.new("RGB", (len(d0_vals) * cell, len(d1_vals) * cell), (18, 22, 30))
    draw = ImageDraw.Draw(grid)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    dl_zero = sess_lip.run(None, {"input": np.concatenate([kp0.reshape(1, 63), np.array([[0.0, 0.0]], np.float32)], axis=1)})[0].reshape(1, 21, 3)

    diffs_stats = []
    for ri, d1 in enumerate(d1_vals):
        for ci, d0 in enumerate(d0_vals):
            dl = sess_lip.run(None, {"input": np.concatenate([kp0.reshape(1, 63), np.array([[d0, d1]], np.float32)], axis=1)})[0].reshape(1, 21, 3)
            kd = (kp0 + (dl - dl_zero)).astype(np.float32)
            out = sess_warp.run(None, {"feature_3d": f_s, "kp_driving": kd, "kp_source": kp0})[0]
            rgb512 = np.clip(out[0].transpose(1, 2, 0) * 255.0, 0, 255).astype(np.uint8)
            # Recorta foco no rosto/boca (parte central-inferior do 512x512)
            rosto = rgb512[140:440, 110:410]
            im_c = Image.fromarray(rosto).resize((cell, cell), Image.Resampling.LANCZOS)
            grid.paste(im_c, (ci * cell, ri * cell))
            draw.rectangle([ci * cell + 4, ri * cell + 4, ci * cell + 185, ri * cell + 30], fill=(0, 0, 0))
            draw.text((ci * cell + 8, ri * cell + 7), f"d0={d0:+.2f} d1={d1:+.2f}", fill=(255, 255, 0), font=font)
            diffs_stats.append({"d0": d0, "d1": d1, "delta_norm": round(float(np.linalg.norm(dl - dl_zero)), 4)})

    out_img.parent.mkdir(parents=True, exist_ok=True)
    grid.save(out_img, quality=92)
    return diffs_stats, sc


def treinar(stride: int = 2):
    t0 = time.time()
    so = ort.SessionOptions()
    so.intra_op_num_threads = 4
    sess_det = ort.InferenceSession(str(LP_DIR / "retinaface_det_static.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_mot = ort.InferenceSession(str(LP_DIR / "motion_extractor.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_feat = ort.InferenceSession(str(LP_DIR / "appearance_feature_extractor.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_warp = ort.InferenceSession(str(LP_DIR / "warping_spade.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_lip = ort.InferenceSession(str(LP_DIR / "stitching_lip.onnx"), sess_options=so, providers=["CPUExecutionProvider"])

    out_dir = BASE / "ciclo20"
    out_dir.mkdir(parents=True, exist_ok=True)
    rh_cache = out_dir / "rhubarb_cache"
    rh_cache.mkdir(parents=True, exist_ok=True)

    print("1/3 Gerando prancha de calibração 2D de stitching_lip.onnx...", flush=True)
    diffs_lip, det_sc = _gerar_calibracao_lip_2d(
        sess_feat, sess_mot, sess_warp, sess_lip, sess_det, out_dir / "calibracao-stitching-lip-2d.jpg"
    )
    print(f"    det_score cena padrão={det_sc:.3f} | variações={len(diffs_lip)}", flush=True)

    print("2/3 Extraindo fonemas Rhubarb + motion_extractor (exp/pose) dos 12 vídeos...", flush=True)
    por_visema = {v: [] for v in FONEMAS_VALIDOS}
    det_hits = 0
    det_total = 0
    cabeca_stats = {"dp": [], "dy": [], "dr": [], "vp": [], "vy": [], "vr": []}
    exp_fala_rms = []
    exp_all_deltas = []

    for vid in IDS:
        wav_p = BASE / f"dataset-clone-exato/{vid}/audio.wav"
        frames_dir = BASE / f"dataset-clone-exato/{vid}/frames"
        fonemas = analisar_fonemas_wav(wav_p, fps=FPS, cache_dir=rh_cache, n_frames=N_FRAMES)
        raw, sr, _ = _ler_wav(wav_p)
        rms_f = np.array([
            np.sqrt(np.mean(raw[int(i * sr / FPS):int((i + 1) * sr / FPS)] ** 2))
            if int((i + 1) * sr / FPS) <= len(raw) else 0.0
            for i in range(N_FRAMES)
        ])
        max_rms = max(1e-6, float(np.percentile(rms_f, 95)))
        rms_norm = rms_f / max_rms

        exps_vid = []
        ps_vid, ys_vid, rs_vid = [], [], []
        idx_valid = []
        last_box = None

        for i in range(0, N_FRAMES, stride):
            fp = frames_dir / f"frame_{i:04d}.jpg"
            if not fp.is_file():
                continue
            im = cv2.cvtColor(cv2.imread(str(fp)), cv2.COLOR_BGR2RGB)
            # Re-detecta a cada 10 frames ou no primeiro
            if last_box is None or (i // stride) % 10 == 0:
                box, _, sc = detectar_crop_rosto_preciso(im, sess_det)
                det_total += 1
                if sc > 0.35:
                    det_hits += 1
                last_box = box
            x0, y0, x1, y1 = last_box
            crop = im[y0:y1, x0:x1]
            if crop.size == 0:
                continue
            c256 = cv2.resize(crop, (256, 256), interpolation=cv2.INTER_AREA)
            x_in = c256.astype(np.float32).transpose(2, 0, 1)[None] / 255.0
            p, y, r, _, exp, _, _ = sess_mot.run(None, {"img": x_in})
            exps_vid.append(exp.reshape(21, 3))
            ps_vid.append(_bin_to_deg(p))
            ys_vid.append(_bin_to_deg(y))
            rs_vid.append(_bin_to_deg(r))
            idx_valid.append(i)

        if len(exps_vid) < 10:
            continue
        exps_arr = np.stack(exps_vid, axis=0)
        # Neutro do vídeo = mediana dos frames de visema X ou 20% menor RMS
        neutro_idx = [k for k, fi in enumerate(idx_valid) if fonemas[fi] == "X" or rms_norm[fi] < 0.12]
        if len(neutro_idx) < 4:
            q20 = np.percentile([rms_norm[fi] for fi in idx_valid], 25)
            neutro_idx = [k for k, fi in enumerate(idx_valid) if rms_norm[fi] <= q20]
        exp_neutro = np.median(exps_arr[neutro_idx], axis=0)

        for k, fi in enumerate(idx_valid):
            d_exp = exps_arr[k] - exp_neutro
            por_visema[fonemas[fi]].append(d_exp)
            exp_all_deltas.append(d_exp)
            exp_fala_rms.append(float(rms_norm[fi]))

        p_arr = np.array(ps_vid) - np.median(ps_vid)
        y_arr = np.array(ys_vid) - np.median(ys_vid)
        r_arr = np.array(rs_vid) - np.median(rs_vid)
        cabeca_stats["dp"].append(float(np.std(p_arr)))
        cabeca_stats["dy"].append(float(np.std(y_arr)))
        cabeca_stats["dr"].append(float(np.std(r_arr)))
        cabeca_stats["vp"].append(float(np.mean(np.abs(np.diff(p_arr))) / stride))
        cabeca_stats["vy"].append(float(np.mean(np.abs(np.diff(y_arr))) / stride))
        cabeca_stats["vr"].append(float(np.mean(np.abs(np.diff(r_arr))) / stride))
        print(f"    {vid:13s}: {len(exps_vid)} frames | std_p={np.std(p_arr):.2f}° y={np.std(y_arr):.2f}° r={np.std(r_arr):.2f}°", flush=True)

    print("3/3 Consolidando dicionário neural de visemas e descoberta de keypoints...", flush=True)
    # Descobre automaticamente os keypoints mais correlacionados à fala (D vs X/A + correlação RMS)
    all_d = np.stack(exp_all_deltas, axis=0)  # (M, 21, 3)
    rms_v = np.array(exp_fala_rms)
    kp_norm = np.linalg.norm(all_d, axis=2)  # (M, 21)
    d_med = np.median(np.stack(por_visema["D"], axis=0), axis=0) if por_visema["D"] else np.zeros((21, 3))
    x_med = np.median(np.stack(por_visema["X"], axis=0), axis=0) if por_visema["X"] else np.zeros((21, 3))
    contraste_kp = np.linalg.norm(d_med - x_med, axis=1)
    corr_kp = np.array([
        float(np.corrcoef(kp_norm[:, k], rms_v)[0, 1]) if kp_norm[:, k].std() > 1e-6 else 0.0
        for k in range(21)
    ])
    score_boca = contraste_kp * (0.5 + np.maximum(0.0, corr_kp))
    kps_boca = sorted(np.argsort(score_boca)[-7:].tolist())
    kps_expr = [k for k in range(21) if k not in kps_boca]

    # Mapa calibrado empiricamente via calibracao-stitching-lip-2d.jpg:
    # d0 > 0 fecha lábios, d0 < 0 abre verticalmente; d1 >= 0 arredonda ("O"/"U");
    # d1 negativo apaga contorno labial e deve permanecer >= 0.
    alvos_lip_2d = {
        "X": [0.68, 0.00],    # repouso fechado
        "A": [0.78, 0.00],    # bilabial fechada (/p/, /b/, /m/)
        "B": [-0.12, 0.00],   # levemente aberto com dentes cerrados (/k/, /s/, /t/)
        "C": [-0.46, 0.05],   # aberto médio (/e/, /a/ suave)
        "D": [-0.78, 0.00],   # bem aberto (/a/, /á/)
        "E": [-0.08, 0.62],   # arredondado médio (/o/, /ô/)
        "F": [0.15, 0.55],    # bico / lábios projetados (/u/, /v/, /f/)
        "G": [0.12, 0.25],    # labiodental (/f/, /v/)
        "H": [-0.32, 0.10],   # língua/lateral (/l/)
    }

    vis_dict = {}
    for v in FONEMAS_VALIDOS:
        lista = por_visema[v]
        if lista:
            arr = np.stack(lista, axis=0)
            med = np.median(arr, axis=0)
            p75 = np.percentile(arr, 75, axis=0)
            std = np.std(arr, axis=0)
        else:
            med = np.zeros((21, 3))
            p75 = np.zeros((21, 3))
            std = np.zeros((21, 3))
        vis_dict[v] = {
            "frames_treinados": len(lista),
            "lip_2d_alvo": alvos_lip_2d[v],
            "delta_exp_mediana": np.round(med, 6).tolist(),
            "delta_exp_p75": np.round(p75, 6).tolist(),
            "delta_exp_std": np.round(std, 6).tolist(),
        }

    dicionario = {
        "metodo": "motion_extractor.onnx (exp 21x3 + pose) nos 12 videos aprovados agrupados por Rhubarb -r phonetic (ZERO pixels copiados)",
        "tempo_treino_s": round(time.time() - t0, 2),
        "stride_frames": stride,
        "taxa_deteccao_scrfd": round(det_hits / max(1, det_total), 3),
        "deteccoes_testadas": det_total,
        "keypoints_boca": kps_boca,
        "keypoints_expressao": kps_expr,
        "contraste_D_vs_X_por_kp": [round(float(x), 5) for x in contraste_kp],
        "calibracao_lip_2d_stats": diffs_lip,
        "estatisticas_cabeca_12videos": {
            k: round(float(np.median(v)), 3) for k, v in cabeca_stats.items() if v
        },
        "visemas": vis_dict,
    }
    saida_json = out_dir / "dicionario-visemas-neural.json"
    saida_json.write_text(json.dumps(dicionario, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OK: {saida_json} salvo em {dicionario['tempo_treino_s']}s | SCRFD hits={det_hits}/{det_total} | kps_boca={kps_boca}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stride", type=int, default=2)
    a = ap.parse_args()
    treinar(stride=a.stride)
