#!/usr/bin/env python3
"""Jhonatan Anime offline: anima fichas/cenarios aprovados, sem rede/cota.
Nao inventa personagem: recorta a ficha aprovada e compoe sobre cenario aprovado.
Movimento deterministico (respiracao/bob/zoom), legenda da fala e Piper local.
Limite honesto: nao cria poses novas nem lip-sync facial real a partir de 1 ficha.
"""
import argparse, math, os, subprocess, sys, textwrap, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
WS=Path.home()/"workspace"
FICHA=WS/"validacao-personagens-v4/media-generation-influenciador-jhonatan-persona-0-a1a7be43-27f8-41ac-8cdd-1638ada9e04a.webp"
CENARIOS={
 "orla":WS/"jhonatan-anime-perfis/referencias-orla-wellness/media-generation-orla-camburi-2d-fiel-0-3f44b292-1513-4102-9154-c04f0d0d2367.webp",
 "wellness":WS/"jhonatan-anime-perfis/referencias-orla-wellness/media-generation-wellness-interior-equipamentos-0-f6fc9917-3fd2-4422-80df-2a27e1eea390.webp",
 "cozinha":WS/"jhonatan-anime-perfis/referencias-atlantica-ville/media-generation-cozinha-kitnet-fiel-video-2d-0-d1f45c1f-b636-47c1-a4f9-bf8ee8367fa5.webp",
}
def recortar(p):
    im=Image.open(p).convert("RGB"); w,h=im.size
    im=im.crop((int(w*.18),int(h*.10),int(w*.82),int(h*.96)))
    a=np.asarray(im).astype(int); bg=np.median(np.concatenate([a[:20].reshape(-1,3),a[-20:].reshape(-1,3)]),axis=0)
    d=np.sqrt(((a-bg)**2).sum(2)); alpha=np.clip((d-18)*4,0,255).astype(np.uint8)
    out=Image.fromarray(np.dstack([a.astype(np.uint8),alpha]),"RGBA")
    return out.crop(out.getchannel("A").getbbox())
def cover(im,W,H,zoom=1.0):
    s=max(W/im.width,H/im.height)*zoom; im=im.resize((int(im.width*s),int(im.height*s)),Image.LANCZOS)
    return im.crop(((im.width-W)//2,(im.height-H)//2,(im.width+W)//2,(im.height+H)//2))
def fonte(n):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p,n)
    return ImageFont.load_default()
def render(texto,cenario,saida,dur=8,fps=24):
    W,H=720,1280; bg0=Image.open(CENARIOS[cenario]).convert("RGB"); pers=recortar(FICHA)
    tmp=Path(saida).with_suffix(".frames"); tmp.mkdir(exist_ok=True)
    wav=Path(saida).with_suffix(".wav"); piper=WS/".venv-piper/bin/piper"; voz=WS/"piper-voices/pt_BR/cadu-medium/pt_BR-cadu-medium.onnx"; amps=[]
    if piper.exists() and voz.exists():
        subprocess.run([str(piper),"-m",str(voz),"-f",str(wav)],input=texto.encode(),check=True)
        with wave.open(str(wav)) as wf:
            raw=np.frombuffer(wf.readframes(wf.getnframes()),dtype=np.int16).astype(float); sr=wf.getframerate()
        for i in range(dur*fps):
            seg=raw[int(i*sr/fps):int((i+1)*sr/fps)]; amps.append(float(np.sqrt((seg**2).mean())/9000) if len(seg) else 0)
    linhas=textwrap.wrap(texto,28)
    for i in range(dur*fps):
        t=i/fps; frame=cover(bg0,W,H,1.02+0.03*t/dur).convert("RGBA")
        ph=int(H*0.82*(1+0.006*math.sin(t*2.2))); pw=int(pers.width*ph/pers.height)
        p=pers.resize((pw,ph),Image.LANCZOS); y=H-ph+int(6*math.sin(t*2.2))
        frame.alpha_composite(p,((W-pw)//2,y))
        amp=min(1,amps[i]) if i<len(amps) else 0; mx,my=W//2,y+int(ph*0.135); mw,mh=int(pw*0.055),int(3+10*amp)
        ImageDraw.Draw(frame,"RGBA").ellipse([mx-mw,my-mh,mx+mw,my+mh],fill=(90,35,35,210))
        d=ImageDraw.Draw(frame,"RGBA"); f=fonte(38); txt="\n".join(linhas)
        box=d.multiline_textbbox((0,0),txt,font=f,align="center"); tw,th=box[2]-box[0],box[3]-box[1]
        d.rounded_rectangle([(W-tw)//2-18,H-th-70,(W+tw)//2+18,H-35],18,fill=(0,0,0,165))
        d.multiline_text(((W-tw)//2,H-th-52),txt,font=f,fill="white",align="center")
        frame.convert("RGB").save(tmp/f"{i:04d}.jpg",quality=90)
    audio=["-i",str(wav),"-shortest"] if wav.exists() else []
    cmd=["ffmpeg","-y","-framerate",str(fps),"-i",str(tmp/"%04d.jpg"),*audio,"-c:v","libx264","-pix_fmt","yuv420p","-r",str(fps)]
    if audio: cmd+=["-c:a","aac"]
    cmd+=[str(saida)]; subprocess.run(cmd,check=True,capture_output=True)
    return saida
if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--texto",required=True); ap.add_argument("--cenario",choices=CENARIOS,default="orla"); ap.add_argument("--saida",required=True); ap.add_argument("--duracao",type=int,default=8); a=ap.parse_args()
    print(render(a.texto,a.cenario,a.saida,a.duracao))
