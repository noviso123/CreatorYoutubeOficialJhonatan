"""Log estruturado + trilha de auditoria do núcleo (Fase 1).

Missão Principal, seções 3, 7 e 15: cada execução, decisão e erro é
registrado com data, módulo, evento e evidência; a trilha de auditoria
permite reconstruir o que o orquestrador decidiu e por quê.

Formato: JSON Lines, um evento por linha, em
``<data_dir>/logs/nucleo-AAAA-MM-DD.jsonl``. Só stdlib.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

NIVEIS = ("DEBUG", "INFO", "AVISO", "ERRO", "AUDITORIA")


def _data_dir_padrao() -> Path:
    raiz = Path(__file__).resolve().parents[2]
    return Path(os.environ.get("CREATORYOUTUBE_NUCLEO_DIR") or (raiz / "content" / "nucleo"))


class LogNucleo:
    """Registrador estruturado. Uma instância por data_dir."""

    def __init__(self, data_dir: str | Path | None = None):
        self.data_dir = Path(data_dir) if data_dir else _data_dir_padrao()
        self.dir_logs = self.data_dir / "logs"
        self.dir_logs.mkdir(parents=True, exist_ok=True)

    def _arquivo_hoje(self) -> Path:
        return self.dir_logs / f"nucleo-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"

    def registrar(
        self,
        evento: str,
        modulo: str = "nucleo",
        nivel: str = "INFO",
        mensagem: str = "",
        contexto: dict | None = None,
    ) -> dict:
        """Registra um evento e devolve o registro. Sempre retorna dict."""
        registro = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "nivel": nivel if nivel in NIVEIS else "INFO",
            "modulo": modulo,
            "evento": evento,
            "mensagem": mensagem,
            "contexto": dict(contexto or {}),
        }
        try:
            with open(self._arquivo_hoje(), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(registro, ensure_ascii=False) + "\n")
        except OSError:
            pass  # log nunca deve derrubar a execução
        return registro

    def auditoria(self, evento: str, modulo: str, mensagem: str, contexto: dict | None = None) -> dict:
        """Entrada da trilha de auditoria (nível AUDITORIA, imutável por append)."""
        return self.registrar(evento, modulo=modulo, nivel="AUDITORIA", mensagem=mensagem, contexto=contexto)

    def erro(self, evento: str, modulo: str, mensagem: str, contexto: dict | None = None) -> dict:
        return self.registrar(evento, modulo=modulo, nivel="ERRO", mensagem=mensagem, contexto=contexto)

    def ler_hoje(self, nivel: str | None = None, limite: int = 200) -> list[dict]:
        """Lê os eventos de hoje (mais recentes por último)."""
        arquivo = self._arquivo_hoje()
        if not arquivo.is_file():
            return []
        eventos: list[dict] = []
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            try:
                eventos.append(json.loads(linha))
            except json.JSONDecodeError:
                continue
        if nivel:
            eventos = [e for e in eventos if e.get("nivel") == nivel]
        return eventos[-limite:]


# Instância padrão do módulo (uso rápido pelos outros módulos do núcleo).
_log_padrao: LogNucleo | None = None


def log_padrao() -> LogNucleo:
    global _log_padrao
    if _log_padrao is None:
        _log_padrao = LogNucleo()
    return _log_padrao
