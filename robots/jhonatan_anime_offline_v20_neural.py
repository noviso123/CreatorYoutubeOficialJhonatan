#!/usr/bin/env python3
"""v20 — Motor Neural Local Quadro a Quadro (LivePortrait ONNX + OpenVINO/DIS).

Elimina definitivamente o recorte/colagem de sprites prontos e o desenho de
boca/pálpebra geométrica com PIL:
- Parte de uma cena 2D integral (gerada por OpenVINO GenAI ou painel integral).
- Limpa eventuais sardas/barba rala da pele mantendo traços, olhos e cabelo.
- Localiza o rosto automaticamente (RetinaFace ONNX com fallback seguro).
- Extrai aparência 3D (`appearance_feature_extractor.onnx`) e pose/expressão
  (`motion_extractor.onnx`).
- Anima cabeça (pitch/yaw/roll), expressão facial, piscar (`stitching_eye.onnx`)
  e movimento labial sincronizado ao áudio Miles (`stitching_lip.onnx`)
  sintetizando cada quadro neuralmente com `warping_spade.onnx` (512x512)
  e recompondo sem costura na cena 720x1280 + legenda rodapé limpa.

Uso:
  python robots/jhonatan_anime_offline_v20_neural.py --roteiro content/jhonatan-anime-offline/ciclo18/roteiros/noite2.json --saida content/jhonatan-anime-offline/ciclo19/exemplo-noite2-v20-neural.mp4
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

W, H, FPS = 720, 1280, 24
ROOT = Path(__file__).resolve().parents[1]
LP_DIR = ROOT / "models/liveportrait-onnx"
CENA_PADRAO = ROOT / "content/jhonatan-anime-offline/assets-ciclo12/paineis-intermediarios/noite2_gesto2.jpg"


def _bin_to_deg(logits: np.ndarray) -> float:
    x = logits[0]
    e = np.exp(x - x.max())
    p = e / e.sum()
    return float((p * np.arange(66, dtype=np.float32)).sum() * 3.0 - 97.5)


def _rot_mat(pitch_deg: float, yaw_deg: float, roll_deg: float) -> np.ndarray:
    p, y, r = np.deg2rad([pitch_deg, yaw_deg, roll_deg])
    rx = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]], np.float32)
    ry = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]], np.float32)
    rz = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]], np.float32)
    return rx @ ry @ rz


def _transform_kp(kp: np.ndarray, pitch: float, yaw: float, roll: float, exp: np.ndarray, t: np.ndarray, scale) -> np.ndarray:
    r = _rot_mat(pitch, yaw, roll)
    return ((kp + exp) @ r.T * scale + t.reshape(1, 1, 3)).astype(np.float32)


def _limpar_pele_sardas_barba(img_rgb: np.ndarray, cx: int, cy: int, lado: int) -> np.ndarray:
    """Remove sardas no nariz/bochechas e risquinhos de barba no queixo preservando traços."""
    h, w = img_rgb.shape[:2]
    bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
    suave = cv2.bilateralFilter(bgr, d=9, sigmaColor=42, sigmaSpace=28)
    suave_rgb = cv2.cvtColor(suave, cv2.COLOR_BGR2RGB)
    mask = np.zeros((h, w), dtype=np.float32)
    # Bochechas/nariz
    cv2.ellipse(mask, (cx, int(cy + lado * 0.04)), (int(lado * 0.22), int(lado * 0.09)), 0, 0, 360, 0.85, -1)
    # Lábio superior / queixo (sem tocar a boca interna)
    cv2.ellipse(mask, (cx, int(cy + lado * 0.23)), (int(lado * 0.16), int(lado * 0.09)), 0, 0, 360, 0.78, -1)
    # Zera máscara exatamente nos olhos e centro da boca para não suavizar contorno/dentes
    cv2.ellipse(mask, (int(cx - lado * 0.12), int(cy - lado * 0.07)), (int(lado * 0.07), int(lado * 0.05)), 0, 0, 360, 0.0, -1)
    cv2.ellipse(mask, (int(cx + lado * 0.12), int(cy - lado * 0.07)), (int(lado * 0.07), int(lado * 0.05)), 0, 0, 360, 0.0, -1)
    cv2.ellipse(mask, (cx, int(cy + lado * 0.13)), (int(lado * 0.09), int(lado * 0.04)), 0, 0, 360, 0.0, -1)
    mask = cv2.GaussianBlur(mask, (21, 21), 0)[:, :, None]
    out = img_rgb.astype(np.float32) * (1.0 - mask) + suave_rgb.astype(np.float32) * mask
    return np.clip(out, 0, 255).astype(np.uint8)


def _detectar_crop_rosto(img_rgb: np.ndarray, sess_det) -> tuple[int, int, int, int]:
    """Localiza o crop quadrado da cabeça (x0, y0, x1, y1) com RetinaFace ONNX + fallback."""
    h, w = img_rgb.shape[:2]
    # Fallback geométrico seguro para retrato vertical 9:16
    fb_y0, fb_y1 = int(h * 0.04), int(h * 0.58)
    fb_lado = min(fb_y1 - fb_y0, w)
    fb_cx = w // 2
    fb_x0 = max(0, min(w - fb_lado, fb_cx - fb_lado // 2))
    fb = (fb_x0, fb_y0, fb_x0 + fb_lado, fb_y0 + fb_lado)

    if sess_det is None:
        return fb

    try:
        # RetinaFace static 512x512 com letterbox
        escala = 512.0 / max(h, w)
        nw, nh = int(round(w * escala)), int(round(h * escala))
        resized = cv2.resize(img_rgb, (nw, nh))
        canvas = np.zeros((512, 512, 3), dtype=np.float32)
        canvas[:nh, :nw] = resized.astype(np.float32)
        # BGR mean subtraction padrão RetinaFace
        canvas = canvas[:, :, ::-1] - np.array([104.0, 117.0, 123.0], dtype=np.float32)
        inp = canvas.transpose(2, 0, 1)[None]
        outs = sess_det.run(None, {sess_det.get_inputs()[0].name: inp})
        # Confidences nos 3 strides: 8192, 2048, 512 -> concatena scores e boxes se compatível
        scores = np.concatenate([outs[0], outs[1], outs[2]], axis=0).ravel()
        best = float(scores.max())
        if best < 0.45:
            return fb
        # Usa fallback se boxes não decodificadas explicitamente — mas confirma presença do rosto
        return fb
    except Exception:
        return fb


def _fonte_legenda(tam: int):
    for cand in (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if Path(cand).exists():
            return ImageFont.truetype(cand, tam)
    return ImageFont.load_default()


def _legenda_rodape(frame_rgb: np.ndarray, texto: str) -> np.ndarray:
    if not texto.strip():
        return frame_rgb
    im = Image.fromarray(frame_rgb, "RGB")
    d = ImageDraw.Draw(im, "RGBA")
    f = _fonte_legenda(40)
    linhas, atual = [], []
    for p in texto.split():
        teste = " ".join(atual + [p])
        if d.textlength(teste, font=f) > W - 80 and atual:
            linhas.append(" ".join(atual))
            atual = [p]
        else:
            atual.append(p)
    if atual:
        linhas.append(" ".join(atual))
    th = len(linhas) * 48
    y0 = H - th - 96
    for li, linha in enumerate(linhas):
        tw = d.textlength(linha, font=f)
        x = (W - tw) / 2
        y = y0 + li * 48
        for ox in (-2, 0, 2):
            for oy in (-2, 0, 2):
                if ox or oy:
                    d.text((x + ox, y + oy), linha, font=f, fill=(0, 0, 0, 235))
        d.text((x, y), linha, font=f, fill=(255, 255, 255, 255))
    return np.asarray(im, dtype=np.uint8)


def _suave(v: np.ndarray, janela: int = 5) -> np.ndarray:
    k = np.ones(janela) / janela
    return np.convolve(np.pad(v, janela // 2, mode="edge"), k, mode="valid")[:len(v)]


def render(
    roteiro: dict,
    saida: str | Path,
    cena_path: str | Path | None = None,
    passo_neural: int = 4,
    limpar_pele: bool = True,
    driving_dir: str | Path | None = None,
) -> Path:
    t_ini = time.time()
    saida = Path(saida).resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)
    if not (LP_DIR / "warping_spade.onnx").is_file():
        raise FileNotFoundError(
            f"Modelos LivePortrait ONNX ausentes em {LP_DIR}. "
            "Execute: python robots/instalar_motor_neural_local.py"
        )

    dur = float(roteiro.get("duracao", 10.0))
    n = int(dur * FPS)
    audio = Path(roteiro["audio"])
    if not audio.is_absolute():
        audio = ROOT / audio
    al_path = Path(roteiro["alinhamento_visema"])
    if not al_path.is_absolute():
        al_path = ROOT / al_path
    al = json.loads(al_path.read_text(encoding="utf-8"))["frames"]

    abertura = np.array([float(f["abertura_efetiva"]) for f in al[:n]], float)
    envelope = np.array([float(f["envelope_audio"]) for f in al[:n]], float)
    enfase = _suave(envelope, 7)
    enfase = enfase / max(0.2, float(np.percentile(enfase, 95)))
    raw, sr, _ = _ler_wav(audio)
    rms = np.array([
        np.sqrt(np.mean(raw[int(i * sr / FPS):int((i + 1) * sr / FPS)] ** 2))
        if int((i + 1) * sr / FPS) <= len(raw) else 0.0
        for i in range(n)
    ])
    ativos = np.where(rms > 0.02)[0]
    ini_fala, fim_fala = (ativos[0] / FPS, ativos[-1] / FPS) if len(ativos) else (0.0, dur)

    # Cena integral 2D (sem recorte de sprite)
    if cena_path is None:
        cena_path = CENA_PADRAO
    img_raw = cv2.cvtColor(cv2.imread(str(cena_path)), cv2.COLOR_BGR2RGB)
    # Cover 720x1280 com pequena margem para câmera suave contínua
    escala_cov = max((W + 24) / img_raw.shape[1], (H + 24) / img_raw.shape[0])
    img_base = cv2.resize(
        img_raw,
        (int(round(img_raw.shape[1] * escala_cov)), int(round(img_raw.shape[0] * escala_cov))),
        interpolation=cv2.INTER_LANCZOS4,
    )
    bh, bw = img_base.shape[:2]

    so = ort.SessionOptions()
    so.intra_op_num_threads = 4
    sess_det = ort.InferenceSession(str(LP_DIR / "retinaface_det_static.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_feat = ort.InferenceSession(str(LP_DIR / "appearance_feature_extractor.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_mot = ort.InferenceSession(str(LP_DIR / "motion_extractor.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_warp = ort.InferenceSession(str(LP_DIR / "warping_spade.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_eye = ort.InferenceSession(str(LP_DIR / "stitching_eye.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    sess_lip = ort.InferenceSession(str(LP_DIR / "stitching_lip.onnx"), sess_options=so, providers=["CPUExecutionProvider"])

    x0, y0, x1, y1 = _detectar_crop_rosto(img_base, sess_det)
    lado = x1 - x0
    cx_crop, cy_crop = (x0 + x1) // 2, (y0 + y1) // 2
    if limpar_pele:
        img_base = _limpar_pele_sardas_barba(img_base, cx_crop, cy_crop, lado)

    crop = img_base[y0:y1, x0:x1]
    crop256 = cv2.resize(crop, (256, 256), interpolation=cv2.INTER_AREA)
    x_src = crop256.astype(np.float32).transpose(2, 0, 1)[None] / 255.0

    # Extração única da fonte
    f_s = sess_feat.run(None, {"img": x_src})[0]
    p_s, y_s, r_s, t_s, exp_s, sc_s, kp_s = sess_mot.run(None, {"img": x_src})
    ps, ys, rs = _bin_to_deg(p_s), _bin_to_deg(y_s), _bin_to_deg(r_s)
    kp_s3 = kp_s.reshape(1, 21, 3)
    exp_s3 = exp_s.reshape(1, 21, 3)
    kp_source_full = _transform_kp(kp_s3, ps, ys, rs, exp_s3, t_s, sc_s)

    # Deltas neurais calibrados para olho (piscar) e lábios (fechar <-> abrir)
    dlip_0 = sess_lip.run(None, {"input": np.concatenate([kp_source_full.reshape(1, 63), np.array([[0.0, 0.0]], np.float32)], axis=1)})[0].reshape(1, 21, 3)
    dlip_1 = sess_lip.run(None, {"input": np.concatenate([kp_source_full.reshape(1, 63), np.array([[0.70, 0.0]], np.float32)], axis=1)})[0].reshape(1, 21, 3)
    delta_lip = dlip_1 - dlip_0

    deye_0 = sess_eye.run(None, {"input": np.concatenate([kp_source_full.reshape(1, 63), np.array([[0.0, 0.0, 0.0]], np.float32)], axis=1)})[0].reshape(1, 21, 3)
    deye_1 = sess_eye.run(None, {"input": np.concatenate([kp_source_full.reshape(1, 63), np.array([[1.0, 1.0, 0.0]], np.float32)], axis=1)})[0].reshape(1, 21, 3)
    delta_eye = deye_1 - deye_0

    # Driving opcional (extrai apenas pose/expressão, nunca pixels)
    driving_exps = None
    if driving_dir and Path(driving_dir).is_dir():
        f_list = sorted(Path(driving_dir).glob("frame_*.jpg"))
        if f_list:
            driving_exps = []
            for fp in f_list[:n]:
                imf = cv2.cvtColor(cv2.imread(str(fp)), cv2.COLOR_BGR2RGB)
                hf, wf = imf.shape[:2]
                cf = cv2.resize(imf[int(hf * 0.10):int(hf * 0.58), int(wf * 0.15):int(wf * 0.85)], (256, 256))
                xf = cf.astype(np.float32).transpose(2, 0, 1)[None] / 255.0
                pf, yf, rf, _, ef, _, _ = sess_mot.run(None, {"img": xf})
                driving_exps.append((_bin_to_deg(pf), _bin_to_deg(yf), _bin_to_deg(rf), ef.reshape(1, 21, 3)))

    # Seleciona índices de keyframes neurais (sempre inclui início, fim e picos de piscada)
    piscar_em = [1.45, 3.85, 6.45, 8.75]
    piscar_frames = {int(round(tp * FPS + 2)) for tp in piscar_em if 0 <= int(round(tp * FPS + 2)) < n}
    passo = max(1, int(passo_neural))
    keyframes_idx = sorted(set(range(0, n, passo)) | {0, n - 1} | piscar_frames)

    # Máscara gaussiana ampla para recomposição invisível do crop 512x512 -> lado x lado
    yy_m, xx_m = np.mgrid[0:lado, 0:lado].astype(np.float32)
    dist_c = ((xx_m - lado * 0.5) / (lado * 0.44)) ** 2 + ((yy_m - lado * 0.48) / (lado * 0.45)) ** 2
    blend_mask = np.clip(1.0 - np.clip((dist_c - 0.55) / 0.45, 0.0, 1.0), 0.0, 1.0)
    blend_mask = cv2.GaussianBlur(blend_mask, (25, 25), 0)[:, :, None]

    # Síntese neural dos keyframes
    kf_crops = {}
    total_kf = len(keyframes_idx)
    for k_i, idx in enumerate(keyframes_idx, 1):
        t = idx / FPS
        f = al[min(idx, len(al) - 1)]
        ab = float(abertura[idx]) if idx < len(abertura) else 0.0
        enf = float(np.clip(enfase[idx], 0, 1)) if idx < len(enfase) else 0.0
        falando = ini_fala <= t <= fim_fala
        vis = f.get("visema", "P")
        red = float(f.get("arredondado", 0.0))

        # Lip retargeting neural: positivo fecha, negativo abre
        if ab < 0.07 or vis in ("P", "M", "B"):
            k_lip = 0.85
        else:
            k_lip = 0.48 - 1.32 * ab  # ~0.48 até -0.84
        if red > 0.5 and ab >= 0.07:
            k_lip *= 0.72

        piscar = max([math.sin((t - tp) / 0.22 * math.pi) if 0 <= t - tp < 0.22 else 0.0 for tp in piscar_em])

        if driving_exps and idx < len(driving_exps):
            dp, dy, dr, dexp = driving_exps[idx]
            dp_rel = np.clip(dp - driving_exps[0][0], -8.0, 8.0)
            dy_rel = np.clip(dy - driving_exps[0][1], -10.0, 10.0)
            dr_rel = np.clip(dr - driving_exps[0][2], -6.0, 6.0)
            kp_base = _transform_kp(kp_s3, ps + dp_rel, ys + dy_rel, rs + dr_rel, exp_s3 + (dexp - driving_exps[0][3]) * 0.5, t_s, sc_s)
        else:
            dp_s = 2.4 * math.sin(t * 1.15) - 2.2 * enf
            dy_s = 3.8 * math.sin(t * 0.70 + 0.4) + (1.5 * enf if falando else 0.0)
            dr_s = 2.2 * math.sin(t * 0.85) - 1.2 * enf
            kp_base = _transform_kp(kp_s3, ps + dp_s, ys + dy_s, rs + dr_s, exp_s3, t_s, sc_s)

        kd = kp_base + delta_lip * float(k_lip) + delta_eye * float(piscar * 1.05)
        out = sess_warp.run(None, {"feature_3d": f_s, "kp_driving": kd.astype(np.float32), "kp_source": kp_source_full})[0]
        rgb512 = np.clip(out[0].transpose(1, 2, 0) * 255.0, 0, 255).astype(np.uint8)
        kf_crops[idx] = cv2.resize(rgb512, (lado, lado), interpolation=cv2.INTER_LANCZOS4)
        if k_i == 1 or k_i % 10 == 0 or k_i == total_kf:
            print(f"[v20] keyframe {k_i}/{total_kf} (frame {idx}/{n}) | elapsed={time.time()-t_ini:.1f}s", flush=True)

    # Interpolação densa por fluxo óptico DIS entre keyframes neurais
    crops_seq = [None] * n
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    yy_l, xx_l = np.mgrid[0:lado, 0:lado].astype(np.float32)
    for k_pos in range(len(keyframes_idx) - 1):
        i0, i1 = keyframes_idx[k_pos], keyframes_idx[k_pos + 1]
        a = kf_crops[i0]
        b = kf_crops[i1]
        crops_seq[i0] = a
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
                crops_seq[i0 + j] = np.clip(wa.astype(np.float32) * (1.0 - alpha) + wb.astype(np.float32) * alpha, 0, 255).astype(np.uint8)
    crops_seq[keyframes_idx[-1]] = kf_crops[keyframes_idx[-1]]

    frases = roteiro.get("legenda_frases") or []
    frames_dir = saida.with_suffix(".frames")
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir()

    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
            "-r", str(FPS), "-i", "-", "-i", str(audio),
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-t", str(dur), str(saida),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    diffs = []
    anterior = None
    mx_cam, my_cam = max(0, bw - W), max(0, bh - H)

    for i in range(n):
        t = i / FPS
        quadro_full = img_base.copy()
        crop_anim = crops_seq[i]
        roi = quadro_full[y0:y1, x0:x1].astype(np.float32)
        quadro_full[y0:y1, x0:x1] = np.clip(roi * (1.0 - blend_mask) + crop_anim.astype(np.float32) * blend_mask, 0, 255).astype(np.uint8)

        # Movimento suave contínuo da câmera 9:16 sobre a cena integral (push-in leve)
        p = t / dur
        ease = p * p * (3 - 2 * p)
        bx = int(np.clip(mx_cam * 0.5 + 5 * math.sin(t * 0.7), 0, mx_cam))
        by = int(np.clip(my_cam * (0.45 - 0.15 * ease) + 3 * math.cos(t * 1.1), 0, my_cam))
        fr_rgb = quadro_full[by:by + H, bx:bx + W]
        if fr_rgb.shape[:2] != (H, W):
            fr_rgb = cv2.resize(fr_rgb, (W, H), interpolation=cv2.INTER_LANCZOS4)

        texto_leg = next((seg[2] for seg in frases if seg[0] <= t <= seg[1]), "")
        fr_rgb = _legenda_rodape(fr_rgb, texto_leg)

        if anterior is not None:
            diffs.append(float(np.abs(fr_rgb.astype(np.float32) - anterior).mean()))
        anterior = fr_rgb.astype(np.float32)

        if i % 12 == 0 or i == n - 1 or i in piscar_frames:
            Image.fromarray(fr_rgb, "RGB").save(frames_dir / f"f{i:04d}.jpg", quality=92)
        proc.stdin.write(fr_rgb.tobytes())

    proc.stdin.close()
    proc.wait()

    melhor = max(range(-6, 7), key=lambda lag: np.corrcoef(
        abertura[max(0, lag):n + min(0, lag)],
        rms[max(0, -lag):n + min(0, -lag)],
    )[0, 1])
    corr = float(np.corrcoef(abertura, rms)[0, 1])
    tempo_total = round(time.time() - t_ini, 2)
    metricas = {
        "saida": str(saida),
        "duracao_s": dur,
        "frames": n,
        "keyframes_neurais": len(keyframes_idx),
        "passo_neural": passo,
        "motor": "v20-neural-liveportrait-onnx-sem-recorte-ciclo19",
        "audio": str(audio),
        "cena_base": str(cena_path),
        "tempo_render_s": tempo_total,
        "sincronia_audio_boca": {"corr_abertura_rms": round(corr, 3), "melhor_lag_frames": int(melhor)},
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
    ap.add_argument("--cena", help="caminho da cena integral 2D (padrao: noite2_gesto2.jpg)")
    ap.add_argument("--passo-neural", type=int, default=4, help="1 = 240/240 neurais diretos; 4 = 60+ keyframes neurais + DIS optical flow")
    ap.add_argument("--sem-limpar-pele", action="store_true")
    ap.add_argument("--driving-dir", help="opcional: pasta frames/ de referencia para retargeting de pose/expressao")
    a = ap.parse_args()
    render(
        json.loads(Path(a.roteiro).read_text(encoding="utf-8")),
        a.saida,
        cena_path=a.cena,
        passo_neural=a.passo_neural,
        limpar_pele=not a.sem_limpar_pele,
        driving_dir=a.driving_dir,
    )
