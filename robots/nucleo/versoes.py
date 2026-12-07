"""Versionamento de assets e decisões + backup e recuperação (Fase 1).

Missão Principal, seções 7 e 16: cada asset possui identificador,
metadados, versão, origem, projeto relacionado e histórico. Controle de
versões, histórico de alterações, backups e mecanismos de recuperação.

Layout: ``<data_dir>/versoes/<nome-do-asset>/v<N>-<hash8>-<rotulo><ext>``
com um ``manifesto.json`` por asset. Backup do banco: cópia do arquivo
``nucleo.db`` em ``<data_dir>/backups/``. Só stdlib.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


class Versionador:
    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir)
        self.dir_versoes = self.data_dir / "versoes"
        self.dir_backups = self.data_dir / "backups"
        self.dir_versoes.mkdir(parents=True, exist_ok=True)
        self.dir_backups.mkdir(parents=True, exist_ok=True)

    # -- versões de asset -------------------------------------------------------
    def salvar_versao(self, caminho_arquivo: str | Path, rotulo: str = "", projeto: str = "") -> dict:
        origem = Path(caminho_arquivo)
        if not origem.is_file():
            raise FileNotFoundError(f"asset inexistente: {origem}")
        conteudo = origem.read_bytes()
        digest = hashlib.sha256(conteudo).hexdigest()
        nome = origem.stem
        pasta = self.dir_versoes / nome
        pasta.mkdir(parents=True, exist_ok=True)
        manifesto_path = pasta / "manifesto.json"
        manifesto = json.loads(manifesto_path.read_text(encoding="utf-8")) if manifesto_path.is_file() else {"asset": nome, "versoes": []}
        numero = len(manifesto["versoes"]) + 1
        destino = pasta / f"v{numero}-{digest[:8]}-{rotulo or 'sem-rotulo'}{origem.suffix}"
        shutil.copy2(origem, destino)
        registro = {
            "versao": numero, "sha256": digest, "arquivo": destino.name,
            "rotulo": rotulo, "projeto": projeto,
            "ts": datetime.now(timezone.utc).isoformat(),
            "origem": str(origem),
        }
        manifesto["versoes"].append(registro)
        manifesto_path.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
        return registro

    def listar_versoes(self, nome_asset: str) -> list[dict]:
        manifesto_path = self.dir_versoes / nome_asset / "manifesto.json"
        if not manifesto_path.is_file():
            return []
        return json.loads(manifesto_path.read_text(encoding="utf-8")).get("versoes", [])

    def restaurar(self, nome_asset: str, versao: int, destino: str | Path) -> Path:
        versoes = self.listar_versoes(nome_asset)
        registro = next((v for v in versoes if v["versao"] == versao), None)
        if registro is None:
            raise ValueError(f"versão inexistente: {nome_asset} v{versao}")
        origem = self.dir_versoes / nome_asset / registro["arquivo"]
        destino = Path(destino)
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origem, destino)
        if hashlib.sha256(destino.read_bytes()).hexdigest() != registro["sha256"]:
            raise ValueError(f"hash divergente ao restaurar {nome_asset} v{versao}")
        return destino

    # -- backup / recuperação do banco -------------------------------------------
    def backup_banco(self, caminho_db: str | Path) -> Path:
        origem = Path(caminho_db)
        if not origem.is_file():
            raise FileNotFoundError(f"banco inexistente: {origem}")
        carimbo = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        destino = self.dir_backups / f"nucleo-{carimbo}.db"
        shutil.copy2(origem, destino)
        return destino

    def listar_backups(self) -> list[str]:
        return sorted(p.name for p in self.dir_backups.glob("nucleo-*.db"))
