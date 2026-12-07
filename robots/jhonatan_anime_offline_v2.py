#!/usr/bin/env python3
"""Jhonatan Anime offline v2: video longo multi-cena, sem rede/cota.
Segmentos (texto+cenario+pose) -> Piper local por segmento (duracao real),
legenda sincronizada por segmento, crossfade, pan/zoom, balanco corporal,
boca/visema por amplitude do audio. Poses = enquadramentos da ficha aprovada
e fotos aprovadas do dia (academia/almoco/cafe/noite) como B-roll.
Limite honesto: nao inventa pose/acao nova nem lip-sync facial real.
"""
import argparse, json, math, subprocess, textwrap, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import sys
sys.path.insert(0,str(Path(__file__).parent))
from jhonatan_anime_offline import recortar, cover, fonte, FICHA, CENARIOS, WS

FOTOS={
 "academia":WS/"jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-foto-academia-pos-treino-2d-0-5c520492-113d-48c5-a52d-ab61273e008e.webp",
 "almoco":WS/"jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-foto-almoco-estrogonofe-2d-0-b42c6b38-515a-4297-a92f-5a19be9870f8.webp",
 "cafe":WS/"jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-foto-cafe-tarde-2d-0-840ff79e-319d-481e-93a8-be41bbf206f0.webp",
 "noite":WS/"jhonatan-anime-perfis/vlog-manha-2026-12-07/media-generation-foto-noite-2d-0-bcb3007d-5cc6-480f-a6ab-12021f183d07.webp",
}
W,H,FPS=720,1280,24
PIPER=WS/".venv-piper/bin/piper"; VOZ=WS/"piper-voices/pt_BR/cadu-medium/pt_BR-cadu-medium.onnx"

def falar(texto,wav):
    # Voz Miles (conversao casada ao perfil medido dos aprovados); fallback Piper
    py=WS/".venv-kokoro/bin/python"; vm=Path(__file__).parent/"voz_miles.py"
    try:
        subprocess.run([str(py),str(vm),"--texto",texto,"--saida",str(wav)],check=True,capture_output=True,timeout=300)
    except Exception:
        subprocess.run([str(PIPER),"-m",str(VOZ),"-f",str(wav)],input=texto.encode(),check=True,capture_output=True)
    with wave.open(str(wav)) as wf:
        raw=np.frombuffer(wf.readframes(wf.getnframes()),dtype=np.int16).astype(float); sr=wf.getframerate()
    return raw,sr,len(raw)/sr

def legenda(frame,texto):
    d=ImageDraw.Draw(frame,"RGBA"); f=fonte(40); txt="\n".join(textwrap.wrap(texto,26))
    box=d.multiline_textbbox((0,0),txt,font=f,align="center"); tw,th=box[2]-box[0],box[3]-box[1]
    d.rounded_rectangle([(W-tw)//2-20,H-th-76,(W+tw)//2+20,H-36],20,fill=(0,0,0,170))
    d.multiline_text(((W-tw)//2,H-th-56),txt,font=f,fill="white",align="center")
    return frame

def frame_segmento(seg,t,dur,amp,pers,cache):
    pose=seg.get("pose","inteiro")
    if pose in FOTOS:  # B-roll aprovado tela cheia, Ken Burns
        if pose not in cache: cache[pose]=Image.open(FOTOS[pose]).convert("RGB")
        fr=cover(cache[pose],W,H,1.03+0.05*t/dur).convert("RGBA")
        return fr
    cen=seg.get("cenario","orla")
    if cen not in cache: cache[cen]=Image.open(CENARIOS[cen]).convert("RGB")
    fr=cover(cache[cen],W,H,1.02+0.04*t/dur).convert("RGBA")
    escala={"inteiro":0.84,"medio":1.02,"close":1.35}.get(pose,0.84)
    ph=int(H*escala*(1+0.005*math.sin(t*2.2))); pw=int(pers.width*ph/pers.height)
    p=pers.resize((pw,ph),Image.LANCZOS)
    if pose=="close": p=p.crop((0,0,pw,int(ph*0.62))); ph=p.height
    x=(W-pw)//2+int(8*math.sin(t*0.9)); y=H-ph+int(6*math.sin(t*2.2))
    if pose!="inteiro": y=max(0,H-ph+40)
    fr.alpha_composite(p,(x,y))
    # boca: posicao calibrada na ficha (fração da altura do sprite inteiro)
    base_h=int(H*escala); mx=x+pw//2; my=y+int(base_h*0.102)
    abertura=max(0.0,min(1.0,(amp-0.12)*1.6))
    if abertura>0.05:
        mw=int(pw*0.038); mh=int(2+9*abertura)
        ImageDraw.Draw(fr,"RGBA").ellipse([mx-mw,my-mh,mx+mw,my+mh],fill=(105,45,45,225))
    return fr

def render(segmentos,saida):
    saida=Path(saida).resolve(); saida.parent.mkdir(parents=True,exist_ok=True)
    pers=recortar(FICHA); cache={}
    audios=[]; infos=[]
    for i,seg in enumerate(segmentos):
        wav=saida.with_suffix(f".seg{i}.wav"); raw,sr,dur=falar(seg["texto"],wav)
        audios.append(wav); infos.append((raw,sr,dur+0.35))
    total=sum(d for _,_,d in infos)
    # concat audio com pausa 0.35s entre segmentos
    lista=saida.with_suffix(".txt"); lista.write_text("".join(f"file '{a.name}'\n" for a in audios))
    wav_final=saida.with_suffix(".wav")
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(lista),"-c:a","pcm_s16le",str(wav_final)],check=True,capture_output=True,cwd=saida.parent)
    proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),
        "-i","-","-i",str(wav_final),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",
        "-c:a","aac","-shortest",str(saida)],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    anterior=None; fade=int(FPS*0.4)
    for si,seg in enumerate(segmentos):
        raw,sr,dur=infos[si]; n=int(dur*FPS)
        for i in range(n):
            t=i/FPS; seg_audio=raw[int(t*sr):int((t+1/FPS)*sr)]
            amp=float(np.sqrt((seg_audio**2).mean())/7000) if len(seg_audio) else 0
            fr=frame_segmento(seg,t,dur,amp,pers,cache)
            if anterior is not None and i<fade:
                fr=Image.blend(anterior,fr,(i+1)/fade)
            anterior_visual=fr.copy(); fr=legenda(fr,seg["texto"])
            proc.stdin.write(fr.convert("RGB").tobytes())
            if i==n-1: anterior=anterior_visual
    proc.stdin.close(); proc.wait()
    print(json.dumps({"saida":str(saida),"duracao_s":round(total,1),"segmentos":len(segmentos)},ensure_ascii=False))
    return saida

APRESENTACAO=[
 {"texto":"Eu sou o Jhonatan, sou CLT e vivo na correria de Transcol, trabalho e trânsito.","cenario":"orla","pose":"medio"},
 {"texto":"Tirei trinta dias de férias e vou ficar cem por cento focado nas redes sociais pra mudar minha vida.","cenario":"orla","pose":"inteiro"},
 {"texto":"Treino feito, café tomado, e o dia um já começou de verdade.","pose":"academia"},
 {"texto":"Almoço de hoje foi estrogonofe, simples, do meu jeito, sem vida perfeita.","pose":"almoco"},
 {"texto":"Meu sonho é, no fim das férias, conseguir pedir conta e não voltar pra CLT.","cenario":"orla","pose":"close"},
 {"texto":"Tô começando de baixo, mostrando meu dia a dia, e quero crescer junto com vocês.","pose":"cafe"},
 {"texto":"Me segue, se inscreve, e bora viver esse dia comigo!","pose":"noite"},
]
if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--saida",required=True); ap.add_argument("--roteiro")
    a=ap.parse_args(); segs=json.loads(Path(a.roteiro).read_text()) if a.roteiro else APRESENTACAO
    render(segs,a.saida)
