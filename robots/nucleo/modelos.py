"""Gerenciador de modelos locais (Fase 1).

Missão Principal, seção 8: carregar, executar, descarregar e administrar
modelos no computador do usuário. Modelos intercambiáveis, com origem,
licença, versão, checksum e requisitos registrados. O sistema só oferece
modelos compatíveis com o hardware detectado.

HONESTIDADE OBRIGATÓRIA: nenhum modelo foi treinado localmente — todos
foram baixados e executados. "Treinado" só se for treinado de fato, um dia.
O campo ``origem`` de cada modelo deixa isso explícito.

Modelos registrados hoje (arquitetura §5):
- Piper TTS 1.9.0 (+ 7 vozes pt-BR) — baixado, executado localmente.
- Kokoro-82M — baixado, executado localmente.
- Stable Diffusion 1.5 — baixado, executado localmente no notebook.
- SDXL — baixado; exige GPU dedicada (não roda em tempo viável sem ela).
- Música/SFX procedurais — código próprio, não é modelo de IA.
Só stdlib.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

# Requisitos mínimos conhecidos (arquitetura §5 e §7).
MODELOS_CONHECIDOS: list[dict] = [
    {
        "id": "piper-tts-1.9.0",
        "nome": "Piper TTS 1.9.0 (+ 7 vozes pt-BR)",
        "uso": "voz",
        "origem": "baixado — rhasspy/piper-voices (MIT) + vozes da comunidade; executado localmente, NÃO treinado localmente",
        "licenca": "MIT (motor); vozes CC BY-NC-SA / CC BY-NC-ND / sem licença declarada",
        "versao": "1.9.0",
        "checksum": "registrado na instalação (ver robots/agentes/voz.py)",
        "requisitos": {"ram_gb": 0.5, "vram_gb": 0, "disco_gb": 0.7, "cpu": True},
        "caminho_binario": "~/workspace/.venv-piper/bin/piper",
        "caminho_dados": "~/workspace/piper-voices/pt_BR",
    },
    {
        "id": "kokoro-82m",
        "nome": "Kokoro-82M (1 voz feminina pt-BR)",
        "uso": "voz",
        "origem": "baixado — Kokoro (Apache 2.0); executado localmente, NÃO treinado localmente",
        "licenca": "Apache 2.0",
        "versao": "82M",
        "checksum": "registrado na instalação",
        "requisitos": {"ram_gb": 1.0, "vram_gb": 0, "disco_gb": 0.5, "cpu": True},
        "caminho_binario": "",
        "caminho_dados": "",
    },
    {
        "id": "sd-1.5",
        "nome": "Stable Diffusion 1.5",
        "uso": "imagem",
        "origem": "baixado — runwayml/stable-diffusion-v1-5; executado localmente, NÃO treinado localmente",
        "licenca": "CreativeML Open RAIL-M",
        "versao": "v1.5",
        "checksum": "ver docs/modelo-local-imagem.md",
        "requisitos": {"ram_gb": 16, "vram_gb": 4, "disco_gb": 2, "cpu": False},
        "caminho_binario": "",
        "caminho_dados": "",
    },
    {
        "id": "sdxl",
        "nome": "SDXL (base + refiner)",
        "uso": "imagem",
        "origem": "baixado — Stability AI; executado localmente, NÃO treinado localmente",
        "licenca": "CreativeML Open RAIL++-M",
        "versao": "base+refiner",
        "checksum": "ver docs/modelo-local-imagem.md",
        "requisitos": {"ram_gb": 16, "vram_gb": 8, "disco_gb": 7, "cpu": False},
        "caminho_binario": "",
        "caminho_dados": "",
    },
    {
        "id": "musica-procedural",
        "nome": "Música/SFX procedurais (catálogo próprio)",
        "uso": "audio",
        "origem": "código próprio — robots/mega_catalogo_audiovisual.py (52 trilhas, 58 SFX); NÃO é modelo de IA",
        "licenca": "própria (projeto)",
        "versao": "catálogo atual",
        "checksum": "",
        "requisitos": {"ram_gb": 0.5, "vram_gb": 0, "disco_gb": 0.1, "cpu": True},
        "caminho_binario": "",
        "caminho_dados": "robots/mega_catalogo_audiovisual.py",
    },
    {
        "id": "lcm-dreamshaper-v7-int8-ov",
        "nome": "LCM Dreamshaper v7 (OpenVINO INT8)",
        "uso": "imagem",
        "origem": "baixado — OpenVINO/LCM_Dreamshaper_v7-int8-ov (Hugging Face); executado localmente, NÃO treinado localmente",
        "licenca": "CreativeML Open RAIL-M",
        "versao": "v7-int8-ov",
        "checksum": "ver models/manifesto-modelos.json",
        "requisitos": {"ram_gb": 8, "vram_gb": 0, "disco_gb": 2.5, "cpu": True},
        "caminho_binario": "",
        "caminho_dados": "models/lcm-dreamshaper-v7-int8-ov",
    },
    {
        "id": "liveportrait-onnx",
        "nome": "FasterLivePortrait (ONNX Runtime)",
        "uso": "video",
        "origem": "baixado — warmshao/FasterLivePortrait (liveportrait_onnx); executado localmente, NÃO treinado localmente",
        "licenca": "MIT",
        "versao": "onnx-v1",
        "checksum": "ver models/manifesto-modelos.json",
        "requisitos": {"ram_gb": 4, "vram_gb": 0, "disco_gb": 0.6, "cpu": True},
        "caminho_binario": "",
        "caminho_dados": "models/liveportrait-onnx",
    },
]


class GerenciadorModelos:
    """Registro + compatibilidade + ciclo carregar/executar/descarregar."""

    def __init__(self, banco=None):
        self.banco = banco
        self.carregados: dict[str, dict] = {}  # id -> info de carga (em memória)
        if banco is not None:
            for m in MODELOS_CONHECIDOS:
                banco.executar(
                    "INSERT OR REPLACE INTO modelos_registro "
                    "(id, nome, uso, origem, licenca, versao, checksum, requisitos) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (m["id"], m["nome"], m["uso"], m["origem"], m["licenca"],
                     m["versao"], m["checksum"], json.dumps(m["requisitos"], ensure_ascii=False)),
                )

    # -- registro ---------------------------------------------------------
    def listar(self) -> list[dict]:
        return [dict(m) for m in MODELOS_CONHECIDOS]

    def obter(self, modelo_id: str) -> dict | None:
        return next((dict(m) for m in MODELOS_CONHECIDOS if m["id"] == modelo_id), None)

    # -- disponibilidade (o que existe de fato nesta máquina) --------------
    def verificar_disponibilidade(self, modelo_id: str) -> dict:
        modelo = self.obter(modelo_id)
        if modelo is None:
            return {"modelo_id": modelo_id, "disponivel": False, "motivo": "modelo desconhecido"}
        if modelo_id == "musica-procedural":
            raiz = Path(__file__).resolve().parents[2]
            existe = (raiz / "robots" / "mega_catalogo_audiovisual.py").is_file()
            return {"modelo_id": modelo_id, "disponivel": existe,
                    "motivo": "catálogo presente" if existe else "robots/mega_catalogo_audiovisual.py ausente"}
        if modelo_id == "piper-tts-1.9.0":
            binario = Path(os.path.expanduser(modelo["caminho_binario"]))
            vozes = Path(os.path.expanduser(modelo["caminho_dados"]))
            ok = binario.is_file() and vozes.is_dir()
            return {"modelo_id": modelo_id, "disponivel": ok,
                    "motivo": "binário + vozes presentes" if ok else f"ausente: binario={binario.is_file()}, vozes={vozes.is_dir()}"}
        if modelo_id == "kokoro-82m":
            return {"modelo_id": modelo_id, "disponivel": False,
                    "motivo": "não verificado nesta máquina — robots/kokoro_tts.py existe, mas o peso local não foi confirmado"}
        if modelo_id == "lcm-dreamshaper-v7-int8-ov":
            raiz = Path(__file__).resolve().parents[2]
            pasta = raiz / modelo["caminho_dados"]
            ok = (pasta / "unet" / "openvino_model.xml").is_file() and (pasta / "vae_decoder" / "openvino_model.xml").is_file()
            return {"modelo_id": modelo_id, "disponivel": ok,
                    "motivo": "modelo OpenVINO pronto em models/" if ok else "execute: python robots/instalar_motor_neural_local.py"}
        if modelo_id == "liveportrait-onnx":
            raiz = Path(__file__).resolve().parents[2]
            pasta = raiz / modelo["caminho_dados"]
            ok = (pasta / "warping_spade.onnx").is_file() and (pasta / "motion_extractor.onnx").is_file()
            return {"modelo_id": modelo_id, "disponivel": ok,
                    "motivo": "modelos LivePortrait ONNX prontos em models/" if ok else "execute: python robots/instalar_motor_neural_local.py"}
        return {"modelo_id": modelo_id, "disponivel": False,
                "motivo": "modelo de imagem: baixar/instalar no notebook conforme docs/modelo-local-imagem.md"}

    # -- compatibilidade ----------------------------------------------------
    def compativeis(self, hardware: dict) -> list[dict]:
        """Só oferece modelos cujos requisitos o hardware detectado atende."""
        ram_gb = hardware.get("ram_gb")
        vram_gb = hardware.get("vram_gb")
        disco_livre = (hardware.get("disco") or {}).get("livre_gb")
        resultado = []
        for m in MODELOS_CONHECIDOS:
            req = m["requisitos"]
            motivos = []
            if ram_gb is not None and ram_gb < req["ram_gb"]:
                motivos.append(f"RAM {ram_gb} GB < {req['ram_gb']} GB exigidos")
            if req["vram_gb"] and (vram_gb is None or vram_gb < req["vram_gb"]):
                motivos.append(f"VRAM {vram_gb} GB < {req['vram_gb']} GB exigidos")
            if disco_livre is not None and disco_livre < req["disco_gb"]:
                motivos.append(f"disco livre {disco_livre} GB < {req['disco_gb']} GB exigidos")
            resultado.append({**dict(m), "compativel": not motivos, "motivos_incompatibilidade": motivos})
        return resultado

    # -- ciclo de vida -------------------------------------------------------
    def carregar(self, modelo_id: str, hardware: dict | None = None) -> dict:
        modelo = self.obter(modelo_id)
        if modelo is None:
            return {"status": "erro", "erro": f"modelo desconhecido: {modelo_id}"}
        disp = self.verificar_disponibilidade(modelo_id)
        if not disp["disponivel"]:
            return {"status": "erro", "erro": f"modelo indisponivel: {disp['motivo']}"}
        if hardware is not None:
            compat = next((c for c in self.compativeis(hardware) if c["id"] == modelo_id), None)
            if compat and not compat["compativel"]:
                return {"status": "erro", "erro": "hardware incompatível: " + "; ".join(compat["motivos_incompatibilidade"])}
        self.carregados[modelo_id] = {"modelo": modelo["nome"], "origem": modelo["origem"]}
        return {"status": "ok", "modelo_id": modelo_id, "mensagem": f"{modelo['nome']} carregado (em memória, nesta sessão)"}

    def descarregar(self, modelo_id: str) -> dict:
        if modelo_id in self.carregados:
            del self.carregados[modelo_id]
            return {"status": "ok", "modelo_id": modelo_id, "mensagem": "modelo descarregado"}
        return {"status": "erro", "erro": f"modelo não estava carregado: {modelo_id}"}

    def executar(self, modelo_id: str, entrada: dict) -> dict:
        """Execução delegada ao motor do modelo.

        Fase 1: só o catálogo procedural tem execução ligada aqui (ele é
        código próprio, sem peso de modelo). Vozes e imagens são
        executadas pelos agentes/motor dedicados (robots/agentes/voz.py,
        docs/modelo-local-imagem.md) — este gerenciador registra,
        verifica e carrega; não finge executar o que não executou.
        """
        if modelo_id not in self.carregados:
            return {"status": "erro", "erro": f"modelo não carregado: {modelo_id} (carregue antes)"}
        if modelo_id == "musica-procedural":
            return {"status": "ok", "modelo_id": modelo_id,
                    "mensagem": "catálogo procedural disponível — seleção por emoção via robots/agentes/musica.py"}
        return {"status": "erro",
                "erro": f"execução direta de {modelo_id} não ligada no gerenciador (usar o agente/motor dedicado)"}
