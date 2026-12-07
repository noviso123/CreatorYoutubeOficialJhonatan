"""Monitor de recursos computacionais (Fase 1).

Missão Principal, seção 9: monitora CPU, RAM, disco (e GPU/VRAM quando
disponível), adapta a carga ao hardware, usa cache e reutilização para
não refazer trabalho. Sem psutil, usa /proc e os.getloadavg (Linux);
em outras plataformas, o que não for medível sai como None — nunca
inventado.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
from pathlib import Path

from .hardware import detectar_hardware


def snapshot_recursos() -> dict:
    """Foto instantânea do uso de recursos desta máquina."""
    carga = None
    try:
        carga = list(os.getloadavg())
    except (OSError, AttributeError):
        pass
    hw = detectar_hardware()
    ram_total = hw.get("ram_bytes")
    ram_disp = hw.get("ram_disponivel_bytes")
    ram_usada_pct = None
    if ram_total and ram_disp is not None:
        ram_usada_pct = round(100.0 * (ram_total - ram_disp) / ram_total, 1)
    disco = shutil.disk_usage(Path.home())
    return {
        "ts": time.time(),
        "carga_media_1_5_15min": carga,
        "nucleos_logicos": os.cpu_count(),
        "ram_total_bytes": ram_total,
        "ram_disponivel_bytes": ram_disp,
        "ram_usada_pct": ram_usada_pct,
        "disco_livre_gb": round(disco.free / (1024 ** 3), 2),
        "disco_livre_pct": round(100.0 * disco.free / disco.total, 1),
        "gpus": hw.get("gpus") or [],
        "vram_gb": hw.get("vram_gb"),
    }


def adaptar_carga(snap: dict, tarefa_pesada: bool = False) -> dict:
    """Decide o modo de execução a partir do snapshot.

    Modos: "normal" | "economico" (sequencial, sem paralelismo pesado) |
    "restrito" (só tarefas leves; pesadas ficam na fila).
    """
    ram_disp = snap.get("ram_disponivel_bytes")
    disco_pct = snap.get("disco_livre_pct")
    carga = (snap.get("carga_media_1_5_15min") or [0])[0]
    nucleos = snap.get("nucleos_logicos") or 1
    motivos: list[str] = []
    modo = "normal"
    if disco_pct is not None and disco_pct < 5:
        modo, motivos = "restrito", ["disco com menos de 5% livre"]
    elif ram_disp is not None and ram_disp < 512 * 1024 * 1024:
        modo, motivos = "restrito", ["menos de 512 MB de RAM disponível"]
    elif carga > 2.0 * nucleos:
        modo, motivos = "economico", ["carga de CPU acima de 2x os núcleos"]
    elif ram_disp is not None and ram_disp < 2 * 1024 * 1024 * 1024:
        modo, motivos = "economico", ["menos de 2 GB de RAM disponível"]
    if tarefa_pesada and modo == "normal":
        # Tarefa pesada (render/imagem) nunca roda em paralelo com outra pesada.
        motivos.append("tarefa pesada: executar sozinha, sem paralelismo")
    return {
        "modo": modo,
        "paralelismo_max": 1 if modo != "normal" else max(1, min(4, (nucleos or 1) // 2)),
        "executar_agora": not (modo == "restrito" and tarefa_pesada),
        "motivos": motivos,
    }


class CacheNucleo:
    """Cache simples por hash da entrada: reutiliza resultados sem refazer."""

    def __init__(self, data_dir: str | Path):
        self.dir = Path(data_dir) / "cache"
        self.dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def chave(entrada: dict) -> str:
        texto = json.dumps(entrada, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(texto.encode("utf-8")).hexdigest()

    def obter(self, agente_id: str, entrada: dict) -> dict | None:
        arquivo = self.dir / f"{agente_id}-{self.chave(entrada)}.json"
        if arquivo.is_file():
            try:
                return json.loads(arquivo.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return None
        return None

    def guardar(self, agente_id: str, entrada: dict, resultado: dict) -> Path:
        arquivo = self.dir / f"{agente_id}-{self.chave(entrada)}.json"
        arquivo.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
        return arquivo
