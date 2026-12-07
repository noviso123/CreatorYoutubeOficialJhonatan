#!/usr/bin/env python3
"""Ciclo14 visual: busca de variantes so com assets existentes.

Renderiza cada variante com robots/jhonatan_anime_offline_v14.py (sem
edicao do motor) e mede paridade visual por frame com a mesma regua de
robots/paridade_frame_a_frame.py (frames_video/ssim/hist; 0,5 SSIM +
0,3 histograma + 0,2(1-MAE/255), 180x320, 240 frames) contra o
video_original do dataset-clone-exato/inventario.json. Audio fora da
medicao (roteiros apontam para ciclo13/voz). Sem imagem nova, sem
deformar personagem: so zoom/pan fino, fundo_x/y, keyframes/paineis ja
existentes, troca de painel existente e tempos de corte/crossfade.

Uso: python3 busca_variantes.py etapa1|etapa2 [videos...]
Saida: /tmp/ciclo14-visual/resultados-<etapa>.json (registro completo
consolidado depois em variantes-visuais.json).
"""
import copy, json, sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "robots"))
BASE_DIR = ROOT / "content/jhonatan-anime-offline/ciclo13/roteiros"
TMP = Path("/tmp/ciclo14-visual"); TMP.mkdir(parents=True, exist_ok=True)

VIDEOS = ["treino", "noite2", "orla", "story2", "noite1", "apresentacao"]


def base(vid):
    return json.loads((BASE_DIR / f"{vid}.json").read_text(encoding="utf-8"))


# --- mutacoes (operam numa copia do roteiro ciclo13) -----------------------
def glob(r, campo, valor, idxs=None, delta=False):
    for i, c in enumerate(r["chaves"]):
        if idxs is not None and i not in idxs:
            continue
        c[campo] = round(c.get(campo, 0) + valor, 4) if delta else valor
    return r


def chave(r, i, **kw):
    r["chaves"][i].update(kw)
    return r


def add_chave(r, t, copia_de, **kw):
    nova = copy.deepcopy(r["chaves"][copia_de]); nova["t"] = t
    nova.pop("corte", None); nova.update(kw)
    r["chaves"].append(nova)
    r["chaves"].sort(key=lambda c: c["t"])
    return r


def sem_corte(r, transicao):
    for c in r["chaves"][1:]:
        c.pop("corte", None); c["transicao"] = transicao
    return r


def com_corte(r):
    for c in r["chaves"][1:]:
        c["corte"] = True; c.pop("transicao", None)
    return r


def variantes_etapa1(vid):
    """Lista (nome, descricao, roteiro_mutado)."""
    V = []
    def add(nome, desc, fn):
        r = base(vid); fn(r); V.append((nome, desc, r))
    add("base-v14-replica", "roteiro ciclo13 sem mudanca (conferencia da regua)",
        lambda r: None)
    if vid == "treino":
        for d in (0.02, 0.04, 0.06, 0.10, -0.02):
            add(f"zoom-global{'+' if d>0 else ''}{d}", f"fundo_zoom {d:+} em todas",
                lambda r, d=d: glob(r, "fundo_zoom", d, delta=True))
        for x in (0.40, 0.45, 0.55, 0.60):
            add(f"fundo-x-{x}", f"fundo_x {x} em todas",
                lambda r, x=x: glob(r, "fundo_x", x))
        for y in (0.20, 0.25, 0.45, 0.50):
            add(f"fundo-y-{y}", f"fundo_y {y} em todas",
                lambda r, y=y: glob(r, "fundo_y", y))
        for d in (-0.3, -0.15, 0.15, 0.3):
            def cortes(r, d=d):
                for c in r["chaves"][1:]:
                    c["t"] = round(c["t"] + d, 2)
            add(f"cortes-todos{'+' if d>0 else ''}{d}s", f"todos os cortes {d:+}s", cortes)
        for i, nome_c in ((1, "rosca"), (2, "polia"), (3, "supino")):
            for d in (-0.3, 0.3):
                add(f"corte-{nome_c}{'+' if d>0 else ''}{d}s",
                    f"corte {nome_c} {d:+}s",
                    lambda r, i=i, d=d: chave(r, i, t=round(r["chaves"][i]["t"] + d, 2)))
        add("transicao-0.12", "crossfade 0,12s em vez de corte seco",
            lambda r: sem_corte(r, 0.12))
        add("transicao-0.25", "crossfade 0,25s em vez de corte seco",
            lambda r: sem_corte(r, 0.25))
        add("selfie-treino_integrado", "painel treino_integrado (ciclo10) no selfie inicial",
            lambda r: chave(r, 0, painel="treino_integrado"))
        add("zoom-rosca-polia+0.04", "fundo_zoom +0,04 nas chaves rosca/polia",
            lambda r: glob(r, "fundo_zoom", 0.04, idxs=(1, 2), delta=True))
        add("zoom-supino+0.04", "fundo_zoom +0,04 na chave supino",
            lambda r: glob(r, "fundo_zoom", 0.04, idxs=(3,), delta=True))
        for z in (1.04, 1.08):
            add(f"zoom-inicio-{z}", f"primeira chave fundo_zoom {z}",
                lambda r, z=z: chave(r, 0, fundo_zoom=z))
        add("supino-zoom-fim-1.06", "chave extra 8,6s supino fundo_zoom 1,06",
            lambda r: add_chave(r, 8.6, 3, fundo_zoom=1.06))
        add("supino-pan-fim-x0.40", "chave extra 8,6s supino fundo_x 0,40",
            lambda r: add_chave(r, 8.6, 3, fundo_x=0.40))
    elif vid == "noite2":
        for d in (0.02, 0.04, 0.06, -0.02):
            add(f"zoom-global{'+' if d>0 else ''}{d}", f"fundo_zoom {d:+} em todas",
                lambda r, d=d: glob(r, "fundo_zoom", d, delta=True))
        for x in (0.40, 0.45, 0.55, 0.60):
            add(f"fundo-x-{x}", f"fundo_x {x} em todas",
                lambda r, x=x: glob(r, "fundo_x", x))
        for y in (0.20, 0.25, 0.45, 0.50):
            add(f"fundo-y-{y}", f"fundo_y {y} em todas",
                lambda r, y=y: glob(r, "fundo_y", y))
        for t in (4.0, 4.5, 5.5, 6.0):
            add(f"troca-repouso-{t}s", f"noite2_repouso2 a partir de {t}s",
                lambda r, t=t: chave(r, 1, t=t))
        for tr in (0.25, 0.5):
            add(f"transicao-{tr}", f"crossfade {tr}s na troca de painel",
                lambda r, tr=tr: chave(r, 1, transicao=tr))
        add("corte-seco", "corte seco na troca de painel", com_corte)
        for p in ("noite_seq_gesto", "noite_seq_feira", "noite_seq_aponta",
                  "noite_ponte_integrado", "noite1_gesto2", "noite1_aponta2",
                  "noite2_gesto2"):
            add(f"trecho2-{p}", f"painel {p} no trecho 2 (5s+)",
                lambda r, p=p: chave(r, 1, painel=p))
        for p in ("noite_seq_gesto", "noite_seq_feira"):
            add(f"trecho1-{p}", f"painel {p} no trecho 1 (0-5s)",
                lambda r, p=p: chave(r, 0, painel=p))
        for z in (1.08, 1.12):
            add(f"zoom-fim-{z}", f"chave extra 7,5s repouso fundo_zoom {z}",
                lambda r, z=z: add_chave(r, 7.5, 1, fundo_zoom=z))
        add("pan-fim-x0.40", "chave extra 7,5s repouso fundo_x 0,40",
            lambda r: add_chave(r, 7.5, 1, fundo_x=0.40))
        add("pan-fim-x0.60", "chave extra 7,5s repouso fundo_x 0,60",
            lambda r: add_chave(r, 7.5, 1, fundo_x=0.60))
    elif vid == "orla":
        # foco: fim 200-240 (media 38,09 na v14)
        add("fim-passo2-8.33", "orla_seq_passo2 a partir de 8,33s (zoom/x/y atuais)",
            lambda r: add_chave(r, 8.33, 3, painel="orla_seq_passo2", transicao=0.12))
        add("fim-passo2-9.16", "orla_seq_passo2 a partir de 9,16s",
            lambda r: add_chave(r, 9.16, 3, painel="orla_seq_passo2", transicao=0.12))
        add("fim-passo2-7.5", "ultima chave orla_seq_passo2 em 7,5s",
            lambda r: chave(r, 3, painel="orla_seq_passo2"))
        add("fim-orla_integrado-8.33", "orla_integrado (ciclo10) a partir de 8,33s",
            lambda r: add_chave(r, 8.33, 3, painel="orla_integrado", transicao=0.12))
        add("fim-orla_fim1-8.33", "orla_fim1 (ciclo12) a partir de 8,33s no zoom atual",
            lambda r: add_chave(r, 8.33, 3, painel="orla_fim1", transicao=0.12))
        add("fim-orla_fim2-8.33", "orla_fim2 (ciclo12) a partir de 8,33s no zoom atual",
            lambda r: add_chave(r, 8.33, 3, painel="orla_fim2", transicao=0.12))
        add("fim-orla_fim1-7.5", "orla_fim1 em 7,5s no zoom atual",
            lambda r: chave(r, 3, painel="orla_fim1"))
        def fim12(r):
            add_chave(r, 8.33, 3, painel="orla_fim1", transicao=0.12)
            add_chave(r, 9.16, 3, painel="orla_fim2", transicao=0.12)
        add("fim-orla_fim1-fim2", "orla_fim1 8,33s -> orla_fim2 9,16s no zoom atual", fim12)
        for z in (1.40, 1.52, 1.56, 1.60):
            add(f"fim-zoom-ancora-{z}", f"chave extra 9,9s fundo_zoom {z}",
                lambda r, z=z: add_chave(r, 9.9, 3, fundo_zoom=z))
        for z in (1.40, 1.54):
            add(f"fim-zoom-chave7.5-{z}", f"ultima chave fundo_zoom {z}",
                lambda r, z=z: chave(r, 3, fundo_zoom=z))
        for x in (0.30, 0.47, 0.55):
            add(f"fim-pan-x{x}", f"chave extra 9,9s fundo_x {x}",
                lambda r, x=x: add_chave(r, 9.9, 3, fundo_x=x))
        for y in (0.06, 0.12):
            add(f"fim-pan-y{y}", f"chave extra 9,9s fundo_y {y}",
                lambda r, y=y: add_chave(r, 9.9, 3, fundo_y=y))
        for d in (0.01, 0.02, -0.01, -0.02):
            add(f"zoom-global{'+' if d>0 else ''}{d}", f"fundo_zoom {d:+} em todas",
                lambda r, d=d: glob(r, "fundo_zoom", d, delta=True))
        for x in (0.365, 0.405):
            add(f"fundo-x-{x}", f"fundo_x {x} em todas",
                lambda r, x=x: glob(r, "fundo_x", x))
        add("fundo-y-0.03", "fundo_y 0,03 em todas",
            lambda r: glob(r, "fundo_y", 0.03))
        def alterna(r):
            add_chave(r, 8.33, 3, painel="orla_seq_passo2", transicao=0.12)
            add_chave(r, 9.16, 3, painel="orla_seq_passo1", transicao=0.12)
        add("fim-alternancia-p2-p1", "passo2 8,33s -> passo1 9,16s", alterna)
        def alterna_corte(r):
            add_chave(r, 8.33, 3, painel="orla_seq_passo2", corte=True)
            add_chave(r, 9.16, 3, painel="orla_seq_passo1", corte=True)
        add("fim-alternancia-corte", "passo2/passo1 fim com corte seco", alterna_corte)
        for tr in (0.25, 0.5):
            add(f"fim-passo2-8.33-transicao{tr}",
                f"passo2 8,33s crossfade {tr}s",
                lambda r, tr=tr: add_chave(r, 8.33, 3,
                                            painel="orla_seq_passo2", transicao=tr))
    elif vid == "story2":
        for p in ("cozinha_integrado", "cozinha_seq_ovos",
                  "cozinha_seq_despejando", "cozinha_seq_selfie"):
            add(f"panela-{p}", f"painel {p} no trecho panela (1,5s)",
                lambda r, p=p: chave(r, 1, painel=p))
        for t in (3.5, 4.0, 5.2):
            add(f"troca-selfie-{t}s", f"cozinha_seq_selfie a partir de {t}s",
                lambda r, t=t: chave(r, 2, t=t))
        for t in (1.0, 2.0):
            add(f"troca-panela-{t}s", f"cozinha_seq_panela a partir de {t}s",
                lambda r, t=t: chave(r, 1, t=t))
        for p in ("cozinha_seq_panela", "cozinha_integrado", "cozinha_seq_selfie"):
            add(f"inicio-painel-{p}", f"painel {p} desde 0s (sem sprite inicial)",
                lambda r, p=p: chave(r, 0, painel=p, fundo_x=0.5))
        for d in (0.03, 0.06):
            add(f"zoom-global+{d}", f"fundo_zoom +{d} em todas",
                lambda r, d=d: glob(r, "fundo_zoom", d, delta=True))
        for x in (0.40, 0.60):
            add(f"fundo-x-{x}", f"fundo_x {x} em todas",
                lambda r, x=x: glob(r, "fundo_x", x))
        for y in (0.20, 0.50):
            add(f"fundo-y-{y}", f"fundo_y {y} em todas",
                lambda r, y=y: glob(r, "fundo_y", y))
        for a in (0.85, 1.02):
            add(f"inicio-altura-{a}", f"sprite inicial altura_frac {a}",
                lambda r, a=a: chave(r, 0, altura_frac=a))
        for dx in (-0.18, -0.38):
            add(f"inicio-desloc-{dx}", f"sprite inicial desloc_x {dx}",
                lambda r, dx=dx: chave(r, 0, desloc_x=dx))
        for tp in (0.0, 0.06):
            add(f"inicio-topo-{tp}", f"sprite inicial topo_frac {tp}",
                lambda r, tp=tp: chave(r, 0, topo_frac=tp))
        for z in (1.0, 1.16):
            add(f"inicio-fundo-zoom-{z}", f"primeira chave fundo_zoom {z}",
                lambda r, z=z: chave(r, 0, fundo_zoom=z))
        for z in (1.0, 1.14):
            add(f"zoom-fim-{z}", f"ultima chave fundo_zoom {z}",
                lambda r, z=z: chave(r, 3, fundo_zoom=z))
        add("transicao-0.25", "crossfade 0,25s nas trocas de painel",
            lambda r: sem_corte(r, 0.25))
        add("corte-seco", "corte seco nas trocas de painel", com_corte)
    elif vid == "noite1":
        for d in (0.01, 0.02, -0.01, -0.02):
            add(f"zoom-global{'+' if d>0 else ''}{d}", f"fundo_zoom {d:+} em todas",
                lambda r, d=d: glob(r, "fundo_zoom", d, delta=True))
        for x in (0.45, 0.55):
            add(f"fundo-x-painel-{x}", f"fundo_x {x} nas chaves com painel",
                lambda r, x=x: glob(r, "fundo_x", x, idxs=(1, 2, 3)))
        for y in (0.10, 0.20):
            add(f"fundo-y-painel-{y}", f"fundo_y {y} nas chaves com painel",
                lambda r, y=y: glob(r, "fundo_y", y, idxs=(1, 2, 3)))
        for t in (6.0, 7.0):
            add(f"troca-aponta-{t}s", f"noite_seq_aponta a partir de {t}s",
                lambda r, t=t: chave(r, 3, t=t))
        for t in (1.6, 2.2):
            add(f"troca-gesto-{t}s", f"noite_seq_gesto a partir de {t}s",
                lambda r, t=t: chave(r, 1, t=t))
        for t in (4.0, 5.0):
            add(f"troca-integrado-{t}s", f"noite_ponte_integrado a partir de {t}s",
                lambda r, t=t: chave(r, 2, t=t))
        add("aponta-noite1_aponta2", "painel noite1_aponta2 (ciclo12) na ultima chave",
            lambda r: chave(r, 3, painel="noite1_aponta2"))
        add("gesto-noite1_gesto2", "painel noite1_gesto2 (ciclo12) na 2a chave",
            lambda r: chave(r, 1, painel="noite1_gesto2"))
        add("integrado-noite_seq_gesto", "painel noite_seq_gesto na 3a chave",
            lambda r: chave(r, 2, painel="noite_seq_gesto"))
        add("transicao-0.25", "crossfade 0,25s nas trocas de painel",
            lambda r: sem_corte(r, 0.25))
        add("corte-seco", "corte seco nas trocas de painel", com_corte)
        for a in (0.72, 0.85):
            add(f"inicio-altura-{a}", f"sprite inicial altura_frac {a}",
                lambda r, a=a: chave(r, 0, altura_frac=a))
        for dx in (-0.10, -0.26):
            add(f"inicio-desloc-{dx}", f"sprite inicial desloc_x {dx}",
                lambda r, dx=dx: chave(r, 0, desloc_x=dx))
    elif vid == "apresentacao":
        for z in (0.98, 1.02, 1.04):
            add(f"zoom-inicio-{z}", f"primeira chave fundo_zoom {z}",
                lambda r, z=z: chave(r, 0, fundo_zoom=z))
        for d in (0.01, 0.02, -0.01):
            add(f"zoom-global{'+' if d>0 else ''}{d}", f"fundo_zoom {d:+} em todas",
                lambda r, d=d: glob(r, "fundo_zoom", d, delta=True))
        for x in (0.38, 0.42, 0.45):
            add(f"fundo-x-{x}", f"fundo_x {x} em todas",
                lambda r, x=x: glob(r, "fundo_x", x))
        for y in (0.82, 0.83, 0.87, 0.88):
            add(f"fundo-y-{y}", f"fundo_y {y} em todas",
                lambda r, y=y: glob(r, "fundo_y", y))
        for p in ("apres_gesto2", "apres_aponta2", "apresentacao_seq_gesto",
                  "apresentacao_seq_aponta"):
            add(f"fim-{p}-7.5", f"painel {p} a partir de 7,5s",
                lambda r, p=p: add_chave(r, 7.5, 2, painel=p,
                                         fundo_zoom=1.083, transicao=0.12))
        for p in ("apresentacao_seq_gesto", "apres_gesto2"):
            add(f"inicio-{p}", f"painel {p} na primeira chave",
                lambda r, p=p: chave(r, 0, painel=p))
        for z in (1.06, 1.14):
            add(f"zoom-fim-{z}", f"ultima chave fundo_zoom {z}",
                lambda r, z=z: chave(r, 3, fundo_zoom=z))
    return V


_ORIG = {}
def medir(tarefa):
    vid, nome, desc, roteiro = tarefa
    import contextlib, io
    import numpy as np
    from jhonatan_anime_offline_v14 import render
    from paridade_frame_a_frame import frames_video, ssim, hist
    if vid not in _ORIG:
        inv = {v["id"]: v for v in json.loads(
            (ROOT / "content/jhonatan-anime-offline/dataset-clone-exato/"
             "inventario.json").read_text(encoding="utf-8"))["videos"]}
        _ORIG[vid], _ = frames_video(inv[vid]["video_original"])
    orig = _ORIG[vid]
    saida = TMP / f"{vid}--{nome}.mp4"
    with contextlib.redirect_stdout(io.StringIO()):
        render(roteiro, str(saida))
    recr, _ = frames_video(str(saida), n_alvo=len(orig))
    par = []
    for a, b in zip(orig, recr):
        mae = float(np.mean(np.abs(a.astype(float) - b.astype(float))))
        par.append(round(100 * (0.5 * max(0.0, ssim(a.mean(2), b.mean(2)))
                                + 0.3 * float(np.minimum(hist(a), hist(b)).sum())
                                + 0.2 * (1 - mae / 255)), 2))
    p = np.array(par)
    saida.unlink(missing_ok=True)
    saida.with_suffix(".metricas.json").unlink(missing_ok=True)
    import shutil
    shutil.rmtree(saida.with_suffix(".frames"), ignore_errors=True)
    return {
        "video": vid, "variante": nome, "descricao": desc,
        "media": round(float(p.mean()), 2), "minima": round(float(p.min()), 2),
        "mediana": round(float(np.median(p)), 2),
        "frames_100": int((p >= 99.9).sum()), "total_frames": int(len(p)),
        "frame_minimo": int(p.argmin()) + 1,
        "media_1_60": round(float(p[:60].mean()), 2),
        "media_61_120": round(float(p[60:120].mean()), 2),
        "media_121_180": round(float(p[120:180].mean()), 2),
        "media_181_240": round(float(p[180:].mean()), 2),
        "media_200_240": round(float(p[199:].mean()), 2),
        "minima_200_240": round(float(p[199:].min()), 2),
        "roteiro": roteiro,
    }


def main():
    etapa = sys.argv[1] if len(sys.argv) > 1 else "etapa1"
    videos = sys.argv[2:] or VIDEOS
    if etapa == "etapa1":
        tarefas = [(vid, n, d, r) for vid in videos
                   for n, d, r in variantes_etapa1(vid)]
    else:
        from etapa2_defs import variantes_etapa2
        tarefas = [(vid, n, d, r) for vid in videos
                   for n, d, r in variantes_etapa2(vid)]
    print(f"{etapa}: {len(tarefas)} variantes", flush=True)
    resultados = []
    with Pool(3) as pool:
        for i, res in enumerate(pool.imap_unordered(medir, tarefas), 1):
            resultados.append(res)
            print(f"[{i}/{len(tarefas)}] {res['video']} {res['variante']} "
                  f"{res['media']}/{res['minima']} f100={res['frames_100']}",
                  flush=True)
    destino = TMP / f"resultados-{etapa}.json"
    destino.write_text(json.dumps(resultados, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print("salvo", destino)


if __name__ == "__main__":
    main()
