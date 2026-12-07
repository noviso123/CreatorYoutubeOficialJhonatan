#!/usr/bin/env python3
"""Voz Miles offline: dataset dos videos aprovados + conversao casada ao perfil medido.

Sem rede/cota/credenciais. Extrai audio dos videos aprovados do Jhonatan Anime,
monta dataset (wavs 22050Hz mono + metadata.csv + referencia.wav para clonagem
neural futura, ex. XTTS/F5 quando houver modelo local), mede F0/centroide/ritmo
da Miles e sintetiza com Piper local + pitch/tempo/EQ ajustados a esse perfil.
Nao e clonagem neural identica: e conversao de voz deterministica casada as
metricas medidas. Identidade final so o usuario aprova ouvindo.
"""
import argparse, csv, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parents[1]
DATASET = ROOT / "content/voz-miles-dataset"
VLOG = WS / "jhonatan-anime-perfis/vlog-manha-2026-12-07"
NOITE = WS / "jhonatan-anime-perfis/primeiro-post-2026-12-06/do-zero"
SEG = WS / "validacao-personagens-v4/segmentos"

# Somente aprovados/publicados (roteiros conhecidos da conversa)
APROVADOS = [
    ("story1", VLOG/"media-generation-video1-opcao2-melhorada-1-0-7629ec42-043a-4562-b469-257003fd7645.mp4",
     "Bom dia, galera! Acordei agora aqui em Vitória. Tá nublado, mas bora começar o dia. Lá ele!"),
    ("story2", VLOG/"media-generation-story2-opcao1-esquentando-agua-0-82945cc4-73c9-4ac8-a1ff-96874c0dcb0a.mp4",
     "Primeira missão do dia: fazer meu café. Vou esquentar a água aqui rapidinho, galera."),
    ("story3", VLOG/"media-generation-story3-opcao1-melhorada-1-0-266c94f7-93ba-4f7b-906b-45c98eb901d0.mp4",
     "Água quente, agora é só passar o café e colocar na garrafa. Cheirinho top demais, né?"),
    ("story4", VLOG/"media-generation-story4-opcao3-dois-ovos-queijo-0-34ddc63c-f86e-42d3-b51a-22fd13fcd6f1.mp4",
     "Agora dois ovinhos com queijo, do jeito que eu gosto. Simples, rápido e top."),
    ("story5", VLOG/"media-generation-story5-opcao2-comendo-na-cama-0-e6318e55-3b70-4dc3-a9e7-02490b608243.mp4",
     "Aqui não tem mesa, galera, então o café da manhã é na cama mesmo. E tá bom demais!"),
    ("story6", VLOG/"media-generation-story6-anime2d-1-0-5c0d2649-e756-4a03-9819-c2c1ef4c7133.mp4",
     "Café tomado, agora bora pra academia. Vem comigo que o dia só tá começando."),
    ("orla", VLOG/"media-generation-story-vertical-orla-2d-v6-0-56f7b291-a13f-49b0-b331-c7bc4cfe8ebf.mp4",
     "Café tomado, agora caminhando aqui pelo calçadão, indo treinar. Hoje é bíceps, tríceps e peito, bora comigo."),
    ("treino", VLOG/"media-generation-story-academia-treino-aprovado-0-7a6a6e77-9c20-4bc4-9e26-24f33731ae8a.mp4",
     "Cheguei, agora treino de bíceps, tríceps e peito."),
    ("apresentacao", VLOG/"media-generation-apresentacao-praia-2d-mais-lon-0-4fbec1ca-2947-4925-ac5e-0bb038ce294b.mp4",
     "Eu sou o Jhonatan. Sou CLT, vivo na correria de Transcol, trabalho e trânsito. Tirei 30 dias de férias e vou ficar 100% focado nas redes sociais pra mudar minha vida. Meu sonho é pedir conta e não voltar pra CLT. Me segue, se inscreve e bora comigo?"),
    ("noite1", NOITE/"story-1-jhonatan-anime-do-zero.mp4",
     "Boa noite, galera! Cheguei em Vitória. Tá nublado, mas a noite tá top demais. Bora viver esse dia comigo? Lá ele!"),
    ("noite2", NOITE/"story-2-jhonatan-anime-do-zero.mp4",
     "Hoje foi corrido, galera. Organizei minhas redes, preparei meu primeiro post e finalmente cheguei por aqui. Top demais!"),
    ("noite3", NOITE/"story-3-jhonatan-anime-do-zero.mp4",
     "Pra fechar a noite, me conta: qual lugar de Vitória você quer conhecer comigo amanhã? Boa noite, galera!"),
    ("voz-aprovada", SEG/"voz-jhonatan-influenciador.mp3", ""),
    ("voz-teste-aprovacao", SEG/"voz-jhonatan-teste-aprovacao.mp3", ""),
]

def run(cmd, **kw): subprocess.run(cmd, check=True, **kw)

def extrair():
    wavs = DATASET/"wavs"; wavs.mkdir(parents=True, exist_ok=True)
    linhas = []
    for nome, src, texto in APROVADOS:
        if not src.exists():
            print("FALTA", src); continue
        dst = wavs/f"{nome}.wav"
        # 22050 mono, remove silencio das pontas, normaliza pico
        run(["ffmpeg","-y","-v","error","-i",str(src),"-vn","-ac","1","-ar","22050",
             "-af","silenceremove=start_periods=1:start_threshold=-45dB:detection=peak,"
                   "areverse,silenceremove=start_periods=1:start_threshold=-45dB:detection=peak,areverse,"
                   "loudnorm=I=-16:TP=-1.5:LRA=11", str(dst)])
        dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration",
                                            "-of","csv=p=0",str(dst)]))
        linhas.append((nome, texto, round(dur,2)))
        print(nome, round(dur,2),"s")
    with open(DATASET/"metadata.csv","w",newline="",encoding="utf-8") as f:
        w = csv.writer(f, delimiter="|"); w.writerow(["arquivo","texto","duracao_s"]); w.writerows(linhas)
    # referencia limpa p/ clonagem neural futura: concatena os aprovados com texto
    lista = DATASET/"concat.txt"
    lista.write_text("".join(f"file 'wavs/{n}.wav'\n" for n,t,d in linhas if t), encoding="utf-8")
    run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",str(lista),
         "-ac","1","-ar","22050",str(DATASET/"referencia-miles.wav")])
    total = sum(d for _,_,d in linhas)
    print(f"dataset: {len(linhas)} arquivos, {total:.1f}s total -> {DATASET}")
    return linhas

def analisar(path):
    import librosa, numpy as np
    y, sr = librosa.load(str(path), sr=22050, mono=True)
    f0 = librosa.yin(y, fmin=60, fmax=400, sr=sr)
    # descarta quadros silenciosos
    rms = librosa.feature.rms(y=y)[0]
    n = min(len(f0), len(rms)); f0, rms = f0[:n], rms[:n]
    voiced = f0[rms > np.percentile(rms, 60)]
    cent = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    return {"f0_mediana_hz": round(float(np.median(voiced)),1),
            "f0_p25_hz": round(float(np.percentile(voiced,25)),1),
            "f0_p75_hz": round(float(np.percentile(voiced,75)),1),
            "centroide_hz": round(float(np.median(cent)),1),
            "duracao_s": round(len(y)/sr,2)}

def perfil():
    p = DATASET/"perfil-miles.json"
    if not (DATASET/"referencia-miles.wav").exists(): extrair()
    ref = analisar(DATASET/"referencia-miles.wav")
    # ritmo: caracteres com texto / duracao dos mesmos arquivos
    with open(DATASET/"metadata.csv",encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f, delimiter="|") if r["texto"]]
    ref["chars_por_s"] = round(sum(len(r["texto"]) for r in rows)/sum(float(r["duracao_s"]) for r in rows),2)
    p.write_text(json.dumps(ref,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(ref,ensure_ascii=False)); return ref

def sintetizar(texto, saida):
    import librosa, numpy as np, soundfile as sf
    ref = perfil() if not (DATASET/"perfil-miles.json").exists() else json.loads((DATASET/"perfil-miles.json").read_text())
    piper = WS/".venv-piper/bin/piper"
    # faber: faixa de entonacao (p25-p75) mais proxima da Miles que cadu
    voz = WS/"piper-voices/pt_BR/faber-medium/pt_BR-faber-medium.onnx"
    bruto = Path(saida).with_suffix(".bruto.wav")
    run([str(piper),"-m",str(voz),"-f",str(bruto)], input=texto.encode())
    base = analisar(bruto)
    y, sr = librosa.load(str(bruto), sr=22050, mono=True)
    # pitch: leva F0 mediano do Piper ao F0 mediano medido da Miles (clamp seguro)
    semis = float(np.clip(12*np.log2(ref["f0_mediana_hz"]/base["f0_mediana_hz"]), -6, 6))
    if abs(semis) > 0.15:
        y = librosa.effects.pitch_shift(y, sr=sr, n_steps=semis)
    # ritmo: aproxima chars/s medido
    alvo_dur = len(texto)/ref["chars_por_s"]; atual = len(y)/sr
    taxa = float(np.clip(atual/alvo_dur, 0.8, 1.25)) if alvo_dur else 1.0
    if abs(taxa-1) > 0.03:
        y = librosa.effects.time_stretch(y, rate=taxa)
    # EQ simples: realce/atenuacao de agudos p/ aproximar centroide
    cent_pos = base["centroide_hz"]*(2**(semis/12))
    ganho = float(np.clip((ref["centroide_hz"]/max(cent_pos,1)-1)*0.8, -0.4, 0.6))
    if abs(ganho) > 0.02:
        from scipy.signal import butter, sosfilt
        sos = butter(2, 3000, btype="highpass", fs=sr, output="sos")
        y = y + ganho*sosfilt(sos, y)
    y = y/max(np.max(np.abs(y)),1e-6)*0.89
    Path(saida).parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(saida), y, sr)
    print(f"base={base} semis={semis:.2f} taxa={taxa:.2f} ganho_agudos={ganho:.2f}")
    print("clone(conversao)=", analisar(saida)); print("referencia Miles=", ref)
    return saida

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--extrair",action="store_true")
    ap.add_argument("--perfil",action="store_true"); ap.add_argument("--texto")
    ap.add_argument("--saida",default=str(ROOT/"content/voz-miles-dataset/teste-clone-miles.wav"))
    a = ap.parse_args()
    if a.extrair: extrair()
    if a.perfil: perfil()
    if a.texto: sintetizar(a.texto, a.saida)
    if not (a.extrair or a.perfil or a.texto): ap.print_help()
