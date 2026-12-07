#!/usr/bin/env python3
"""Rotula o dataset clone-exato (12 videos x 240 frames) por plano/segmento.

Segmentos curados a partir da folha de contato dos originais
(dataset-clone-exato/contato-originais.jpg, frames 1/30/.../240) e dos
picos de movimento do manifesto (cortes). Cada frame herda o rotulo do
segmento (enquadramento, pose, cenario, roupa, legenda, camera, luz) e
mantem audio_rms/pico, movimento e cor media medidos. Rotulo e alvo de
reproducao plano a plano; nao e geracao nem copia de frame.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "content/jhonatan-anime-offline/dataset-clone-exato"

CAM = "camiseta azul-marinho + calca azul"
REG_AZUL = "regata azul-marinho sem marca + bermuda preta"
# id: (cenario, roupa, luz, legenda_estilo, [(ini, fim, enquadramento, pose, camera, legenda_texto)])
ROTULOS = {
 "noite1": ("orla noite, ponte iluminada ao fundo", CAM, "noite nublada, luzes da ponte/orla", "rodape pequeno branco",
   [(1, 45, "corpo inteiro", "em pe na orla, olhando p/ camera", "push-in continuo", "Boa noite, galera!"),
    (46, 150, "medio selfie", "falando, acena/gesticula", "push-in continuo", "Cheguei em Vitoria. Ta nublado, mas a noite"),
    (151, 240, "close selfie", "aponta p/ o lado, sorri", "push-in ate close", "Bora viver esse dia comigo? La ele!")]),
 "noite2": ("orla noite, feira/luzes ao fundo", CAM, "noite, luzes quentes da orla", "rodape pequeno branco",
   [(1, 240, "medio selfie", "falando p/ camera, gestos com as maos", "selfie estavel, leve balanco", "frases da transcricao no rodape")]),
 "noite3": ("orla noite, ponte iluminada ao fundo", CAM, "noite nublada, luzes da ponte", "rodape pequeno branco",
   [(1, 150, "medio", "aponta p/ camera, polegar p/ cima", "push-in leve", "Pra fechar a noite, me conta: qual lugar..."),
    (151, 180, "medio", "acena tchau", "estatica", "Boa noite, galera!"),
    (181, 240, "corpo inteiro de costas", "vira e caminha p/ longe na orla", "estatica, ele se afasta", "")]),
 "story1": ("quarto kitnet (cama azul, guarda-roupa fundo)", CAM, "manha nublada clara", "faixa translucida texto completo",
   [(1, 25, "corpo inteiro", "em pe ao lado da cama", "push-in", "texto completo na faixa"),
    (26, 60, "medio", "acena p/ camera", "push-in", "texto completo na faixa"),
    (61, 240, "close selfie", "falando, sorri", "push-in ate close", "texto completo na faixa")]),
 "story2": ("cozinha kitnet (bancada granito, escorredor vermelho)", CAM, "manha clara", "faixa translucida texto completo",
   [(1, 35, "corpo inteiro", "entra na cozinha", "acompanha/push-in", ""),
    (36, 110, "medio perfil", "mexe na panela/fogao de perfil", "push-in", "texto completo na faixa"),
    (111, 240, "close selfie", "vira p/ camera, gesto com a mao", "push-in ate close", "texto completo na faixa")]),
 "story3": ("cozinha kitnet, bancada em primeiro plano", CAM, "manha clara", "faixa translucida texto completo",
   [(1, 240, "medio perfil", "despeja bule vermelho no coador/garrafa", "push-in lento", "texto completo na faixa")]),
 "story4": ("cozinha kitnet, fogao/frigideira em primeiro plano", CAM, "manha clara", "faixa translucida texto completo",
   [(1, 95, "medio perfil", "frita dois ovos na frigideira", "push-in", "texto completo na faixa"),
    (96, 240, "close selfie", "vira p/ camera, sorri", "push-in ate close", "texto completo na faixa")]),
 "story5": ("quarto kitnet, sentado na cama azul", CAM, "manha nublada clara", "faixa translucida texto completo",
   [(1, 55, "corpo inteiro sentado", "sentado na cama com prato/caneca", "push-in", "texto completo na faixa"),
    (56, 150, "medio sentado", "segura prato de ovos + caneca vermelha", "push-in", "texto completo na faixa"),
    (151, 240, "close selfie", "falando, sorri", "push-in ate close", "texto completo na faixa")]),
 "story6": ("quarto kitnet (cama azul, guarda-roupa fundo)", CAM, "manha nublada clara", "faixa translucida texto completo",
   [(1, 45, "corpo inteiro", "em pe no quarto", "push-in continuo", "Cafe tomado, agora bora pra academia."),
    (46, 110, "medio", "gesticula falando", "push-in continuo", "texto completo na faixa"),
    (111, 240, "close selfie", "falando p/ camera, sorri", "push-in ate close", "texto completo na faixa")]),
 "orla": ("calcadao orla Camburi, praia/coqueiros/quiosques", REG_AZUL, "manha ensolarada/nublada clara", "rodape pequeno branco",
   [(1, 240, "medio/corpo inteiro caminhando", "caminha pelo calcadao falando", "camera acompanha (tracking lateral/frontal)", "frases da transcricao no rodape")]),
 "treino": ("interior Wellness (equipamentos, halteres, supino)", REG_AZUL, "luz interna academia", "rodape pequeno branco",
   [(1, 85, "medio", "chega, acena, fala p/ camera", "push-in leve", "Cheguei, agora treino de biceps, triceps e peito."),
    (86, 129, "medio perfil", "rosca biceps com halteres", "estatica lateral", ""),
    (130, 172, "medio perfil", "triceps na polia", "corte p/ polia", ""),
    (173, 240, "medio", "supino com barra deitado", "corte p/ supino", "")]),
 "apresentacao": ("areia da praia, mar/coqueiros/pessoas ao fundo", "regata preta GYM + bermuda preta", "dia claro ensolarado", "caixinha branca rodape por frase",
   [(1, 240, "selfie sentado fechado", "sentado na areia falando p/ camera", "push-in continuo ate close", "frase atual em caixinha branca no rodape")]),
}


def main():
    inventario = json.loads((BASE / "inventario.json").read_text(encoding="utf-8"))
    resumo = {"criterio": inventario["criterio"], "total_videos": 0,
              "total_frames_rotulados": 0, "videos": []}
    for v in inventario["videos"]:
        vid = v["id"]
        cenario, roupa, luz, legenda_estilo, segmentos = ROTULOS[vid]
        manifesto = json.loads((BASE / vid / "manifesto.json")
                               .read_text(encoding="utf-8"))["manifesto"]
        assert len(manifesto) == 240, (vid, len(manifesto))
        # cobertura total 1..240 sem buraco/sobreposicao
        coberto = []
        for ini, fim, *_ in segmentos:
            coberto += list(range(ini, fim + 1))
        assert coberto == list(range(1, 241)), vid
        frames = []
        for m in manifesto:
            f = m["frame"]
            ini, fim, enq, pose, camera, leg = next(
                s for s in segmentos if s[0] <= f <= s[1])
            frames.append({
                "frame": f, "tempo_s": m["tempo_s"], "arquivo": m["arquivo"],
                "segmento": [ini, fim], "enquadramento": enq, "pose": pose,
                "cenario": cenario, "roupa": roupa, "luz": luz,
                "legenda_estilo": legenda_estilo, "legenda_texto": leg,
                "camera": camera, "audio_rms": m["audio_rms"],
                "audio_pico": m["audio_pico"],
                "movimento_mae_vs_anterior": m["movimento_mae_vs_anterior"],
                "cor_media_rgb": m["cor_media_rgb"]})
        saida = {"id": vid, "transcricao": v["transcricao"],
                 "largura": v["largura"], "altura": v["altura"],
                 "cenario": cenario, "roupa": roupa, "luz": luz,
                 "legenda_estilo": legenda_estilo,
                 "segmentos": [{"frames": [s[0], s[1]], "enquadramento": s[2],
                                "pose": s[3], "camera": s[4],
                                "legenda_texto": s[5]} for s in segmentos],
                 "frames": frames}
        (BASE / vid / "rotulos.json").write_text(
            json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
        resumo["videos"].append({
            "id": vid, "cenario": cenario, "roupa": roupa, "luz": luz,
            "legenda_estilo": legenda_estilo,
            "segmentos": saida["segmentos"], "frames_rotulados": 240})
        resumo["total_videos"] += 1
        resumo["total_frames_rotulados"] += 240
    (BASE / "rotulos-resumo.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    linhas = ["# Rotulos dataset clone-exato (12 videos x 240 frames)", "",
              "Segmentos curados da folha de contato dos originais; cada frame",
              "em `<video>/rotulos.json` herda o segmento + audio/movimento/cor medidos.", ""]
    for v in resumo["videos"]:
        linhas.append(f"## {v['id']} — {v['cenario']}; {v['roupa']}; {v['luz']}; legenda: {v['legenda_estilo']}")
        for s in v["segmentos"]:
            linhas.append(f"- frames {s['frames'][0]}-{s['frames'][1]}: {s['enquadramento']}; "
                          f"{s['pose']}; camera: {s['camera']}; legenda: {s['legenda_texto']}")
        linhas.append("")
    (BASE / "rotulos-resumo.md").write_text("\n".join(linhas), encoding="utf-8")
    print(json.dumps({k: resumo[k] for k in
                      ("total_videos", "total_frames_rotulados")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
