"""Detecção de hardware (Fase 1) — CPU/GPU/RAM/VRAM/disco.

Missão Principal, seções 7–8: o gerenciador de modelos só oferece modelos
compatíveis com o hardware detectado. O hardware do notebook do usuário
NÃO foi informado — este script DETECTA e registra o que falta saber;
nunca inventa especificações. O que não for detectável sai como
"desconhecido" e entra na lista ``falta_saber``.

CLI: ``python3 -m robots.nucleo.hardware`` imprime o relatório.
Só stdlib (psutil é opcional, quando existir).
"""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


def _ler_meminfo() -> dict:
    info: dict[str, int] = {}
    try:
        for linha in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            m = re.match(r"(\w+):\s+(\d+)\s+kB", linha)
            if m:
                info[m.group(1)] = int(m.group(2)) * 1024
    except OSError:
        pass
    if not info and sys.platform.startswith("win"):
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX(dwLength=ctypes.sizeof(MEMORYSTATUSEX))
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                info["MemTotal"] = int(stat.ullTotalPhys)
                info["MemAvailable"] = int(stat.ullAvailPhys)
        except Exception:
            pass
    return info


def _cpu_modelo() -> str:
    try:
        for linha in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if linha.startswith("model name"):
                return linha.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "desconhecido"


def _gpu_nvidia() -> list[dict]:
    """GPUs NVIDIA via nvidia-smi (quando existir). Lista vazia = sem NVIDIA detectada."""
    try:
        saida = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    gpus: list[dict] = []
    for linha in (saida.stdout or "").splitlines():
        partes = [p.strip() for p in linha.split(",")]
        if len(partes) >= 2:
            m = re.search(r"(\d+)", partes[1])
            gpus.append({"nome": partes[0], "vram_bytes": int(m.group(1)) * 1024 * 1024 if m else None, "origem": "nvidia-smi"})
    return gpus


def _gpu_lspci() -> list[dict]:
    """GPUs via lspci (Linux, quando existir) — sem VRAM, só o nome."""
    try:
        saida = subprocess.run(["lspci"], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return []
    gpus: list[dict] = []
    for linha in (saida.stdout or "").splitlines():
        if re.search(r"vga|3d controller|display", linha, re.I):
            nome = linha.split(":", 2)[-1].strip()
            gpus.append({"nome": nome, "vram_bytes": None, "origem": "lspci"})
    return gpus


def detectar_hardware() -> dict:
    """Detecta o hardware desta máquina. Nunca inventa: o ausente é 'desconhecido'."""
    mem = _ler_meminfo()
    try:
        import psutil  # type: ignore

        ram_total = int(psutil.virtual_memory().total)
        ram_disponivel = int(psutil.virtual_memory().available)
    except Exception:
        ram_total = mem.get("MemTotal")
        ram_disponivel = mem.get("MemAvailable")
    disco = shutil.disk_usage(Path.home())
    gpus = _gpu_nvidia() or _gpu_lspci()
    vram_total = None
    vram_conhecida = [g["vram_bytes"] for g in gpus if g.get("vram_bytes")]
    if vram_conhecida:
        vram_total = sum(vram_conhecida)

    falta_saber: list[str] = []
    if not gpus:
        falta_saber.append("GPU: nenhuma GPU detectada por nvidia-smi nem lspci")
    elif vram_total is None:
        falta_saber.append("VRAM: GPU detectada mas a VRAM não pôde ser medida (sem nvidia-smi)")
    if ram_total is None:
        falta_saber.append("RAM: total não detectável nesta máquina")
    if not _cpu_modelo() or _cpu_modelo() == "desconhecido":
        falta_saber.append("CPU: modelo não detectável")

    return {
        "sistema_operacional": f"{platform.system()} {platform.release()}",
        "arquitetura": platform.machine(),
        "python": platform.python_version(),
        "cpu": {
            "modelo": _cpu_modelo(),
            "nucleos_logicos": os.cpu_count(),
            "nucleos_fisicos": None,  # sem psutil não é confiável; não inventar
        },
        "ram_bytes": ram_total,
        "ram_disponivel_bytes": ram_disponivel,
        "ram_gb": round(ram_total / (1024 ** 3), 2) if ram_total else None,
        "disco": {
            "total_bytes": disco.total,
            "livre_bytes": disco.free,
            "livre_gb": round(disco.free / (1024 ** 3), 2),
            "caminho": str(Path.home()),
        },
        "gpus": gpus,
        "vram_total_bytes": vram_total,
        "vram_gb": round(vram_total / (1024 ** 3), 2) if vram_total else None,
        "ferramentas": {
            "ffmpeg": shutil.which("ffmpeg") is not None,
            "nvidia_smi": shutil.which("nvidia-smi") is not None,
            "psutil": _tem_psutil(),
        },
        "falta_saber": falta_saber,
    }


def _tem_psutil() -> bool:
    try:
        import psutil  # type: ignore

        return True
    except Exception:
        return False


def _gb(n: int | None) -> str:
    return f"{n / (1024 ** 3):.1f} GB" if n else "desconhecido"


def relatorio_texto(hw: dict) -> str:
    linhas = [
        "=== HARDWARE DETECTADO (robots/nucleo/hardware.py) ===",
        f"Sistema: {hw['sistema_operacional']} ({hw['arquitetura']}) — Python {hw['python']}",
        f"CPU: {hw['cpu']['modelo']} — {hw['cpu']['nucleos_logicos']} núcleos lógicos",
        f"RAM: {_gb(hw['ram_bytes'])} total ({_gb(hw['ram_disponivel_bytes'])} disponíveis)",
        f"Disco livre: {hw['disco']['livre_gb']} GB em {hw['disco']['caminho']}",
    ]
    if hw["gpus"]:
        for g in hw["gpus"]:
            linhas.append(f"GPU: {g['nome']} — VRAM {_gb(g.get('vram_bytes'))} (origem: {g['origem']})")
    else:
        linhas.append("GPU: nenhuma detectada")
    linhas.append(f"Ferramentas: ffmpeg={'sim' if hw['ferramentas']['ffmpeg'] else 'não'}, "
                  f"nvidia-smi={'sim' if hw['ferramentas']['nvidia_smi'] else 'não'}, "
                  f"psutil={'sim' if hw['ferramentas']['psutil'] else 'não'}")
    if hw["falta_saber"]:
        linhas.append("O QUE AINDA FALTA SABER (não inventado — medir no notebook do usuário):")
        linhas.extend(f"  - {item}" for item in hw["falta_saber"])
    return "\n".join(linhas)


def main() -> int:
    hw = detectar_hardware()
    print(relatorio_texto(hw))
    print()
    print(json.dumps(hw, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
