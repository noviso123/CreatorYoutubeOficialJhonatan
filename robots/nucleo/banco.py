"""Banco de dados central do núcleo (Fase 1) — SQLite relacional.

Missão Principal, seções 2, 6 e 7: banco relacional próprio com projetos,
séries, temporadas, episódios, personagens, universos, tarefas, decisões,
publicações e logs. Arquivos (assets) ficam no disco; o banco guarda os
metadados (id, origem, versão, projeto relacionado, histórico).

Padrão: ``<data_dir>/nucleo.db`` (por omissão ``content/nucleo/nucleo.db``
na raiz do repo). ``data_dir`` pode ser outro diretório (testes usam um
temporário) ou vir da variável ``CREATORYOUTUBE_NUCLEO_DIR``. Só stdlib.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS projetos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    tipo TEXT NOT NULL DEFAULT 'episodio',
    descricao TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'ativo',
    criado_em TEXT NOT NULL DEFAULT (datetime('now')),
    atualizado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS universos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE,
    regras TEXT DEFAULT '',
    descricao TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS series (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    projeto_id INTEGER,
    titulo TEXT NOT NULL,
    universo_id INTEGER,
    FOREIGN KEY (projeto_id) REFERENCES projetos(id),
    FOREIGN KEY (universo_id) REFERENCES universos(id)
);
CREATE TABLE IF NOT EXISTS temporadas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    serie_id INTEGER NOT NULL,
    numero INTEGER NOT NULL,
    FOREIGN KEY (serie_id) REFERENCES series(id),
    UNIQUE (serie_id, numero)
);
CREATE TABLE IF NOT EXISTS episodios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    temporada_id INTEGER,
    projeto_id INTEGER,
    numero INTEGER NOT NULL,
    titulo TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'planejado',
    roteiro_path TEXT DEFAULT '',
    FOREIGN KEY (temporada_id) REFERENCES temporadas(id),
    FOREIGN KEY (projeto_id) REFERENCES projetos(id)
);
CREATE TABLE IF NOT EXISTS personagens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE,
    ficha TEXT NOT NULL DEFAULT '{}',
    universo_id INTEGER,
    FOREIGN KEY (universo_id) REFERENCES universos(id)
);
CREATE TABLE IF NOT EXISTS tarefas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plano_id INTEGER NOT NULL,
    agente_id TEXT NOT NULL,
    nome TEXT NOT NULL,
    entrada TEXT NOT NULL DEFAULT '{}',
    dependencias TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'pendente',
    tentativas INTEGER NOT NULL DEFAULT 0,
    resultado TEXT DEFAULT '',
    criado_em TEXT NOT NULL DEFAULT (datetime('now')),
    atualizado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS planos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    projeto_id INTEGER,
    titulo TEXT NOT NULL,
    pedido_original TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'criado',
    criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS decisoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    projeto_id INTEGER,
    modulo TEXT NOT NULL,
    assunto TEXT NOT NULL,
    decisao TEXT NOT NULL,
    motivo TEXT DEFAULT '',
    criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS publicacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    episodio_id INTEGER,
    canal TEXT NOT NULL,
    plataforma TEXT NOT NULL DEFAULT 'youtube',
    status TEXT NOT NULL DEFAULT 'rascunho',
    url TEXT DEFAULT '',
    criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS memorias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,
    escopo TEXT NOT NULL DEFAULT 'global',
    projeto_id INTEGER,
    personagem TEXT DEFAULT '',
    conteudo TEXT NOT NULL,
    origem TEXT DEFAULT '',
    criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL DEFAULT (datetime('now')),
    nivel TEXT NOT NULL,
    modulo TEXT NOT NULL,
    evento TEXT NOT NULL,
    mensagem TEXT DEFAULT '',
    contexto TEXT DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS modelos_registro (
    id TEXT PRIMARY KEY,
    nome TEXT NOT NULL,
    uso TEXT NOT NULL,
    origem TEXT DEFAULT '',
    licenca TEXT DEFAULT '',
    versao TEXT DEFAULT '',
    checksum TEXT DEFAULT '',
    requisitos TEXT DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'registrado',
    atualizado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def data_dir_padrao() -> Path:
    raiz = Path(__file__).resolve().parents[2]
    return Path(os.environ.get("CREATORYOUTUBE_NUCLEO_DIR") or (raiz / "content" / "nucleo"))


class BancoCentral:
    """Acesso ao SQLite central. Cria o esquema na primeira abertura."""

    def __init__(self, data_dir: str | Path | None = None):
        self.data_dir = Path(data_dir) if data_dir else data_dir_padrao()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.caminho_db = self.data_dir / "nucleo.db"
        # O orquestrador executa tarefas em paralelo (threads): a conexão
        # precisa aceitar uso multi-thread, serializado por um lock —
        # sem isso, o sqlite levanta ProgrammingError na thread operária
        # e a tarefa ficaria "pendente" para sempre (loop infinito).
        self._lock = threading.Lock()
        self._con = sqlite3.connect(str(self.caminho_db), check_same_thread=False)
        self._con.row_factory = sqlite3.Row
        self._con.execute("PRAGMA foreign_keys = ON")
        self._con.executescript(ESQUEMA)
        self._con.commit()

    # -- utilidades ------------------------------------------------------
    def executar(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        with self._lock:
            cur = self._con.execute(sql, params)
            self._con.commit()
            return cur

    def consultar(self, sql: str, params: tuple = ()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._con.execute(sql, params).fetchall()]

    def consultar_um(self, sql: str, params: tuple = ()) -> dict | None:
        with self._lock:
            row = self._con.execute(sql, params).fetchone()
            return dict(row) if row else None

    def fechar(self) -> None:
        with self._lock:
            self._con.close()

    # -- projetos / séries / episódios ------------------------------------
    def criar_projeto(self, nome: str, tipo: str = "episodio", descricao: str = "") -> int:
        cur = self.executar(
            "INSERT INTO projetos (nome, tipo, descricao) VALUES (?, ?, ?)", (nome, tipo, descricao)
        )
        return int(cur.lastrowid)

    def criar_plano(self, projeto_id: int, titulo: str, pedido_original: str) -> int:
        cur = self.executar(
            "INSERT INTO planos (projeto_id, titulo, pedido_original) VALUES (?, ?, ?)",
            (projeto_id, titulo, pedido_original),
        )
        return int(cur.lastrowid)

    def atualizar_status_plano(self, plano_id: int, status: str) -> None:
        self.executar("UPDATE planos SET status = ? WHERE id = ?", (status, plano_id))

    def criar_episodio(self, projeto_id: int, numero: int, titulo: str = "") -> int:
        cur = self.executar(
            "INSERT INTO episodios (projeto_id, numero, titulo) VALUES (?, ?, ?)",
            (projeto_id, numero, titulo),
        )
        return int(cur.lastrowid)

    def atualizar_episodio(self, episodio_id: int, **campos) -> None:
        permitidos = {"titulo", "status", "roteiro_path"}
        pares = [(k, v) for k, v in campos.items() if k in permitidos]
        if not pares:
            return
        sets = ", ".join(f"{k} = ?" for k, _ in pares)
        self.executar(f"UPDATE episodios SET {sets} WHERE id = ?", tuple(v for _, v in pares) + (episodio_id,))

    def criar_personagem(self, nome: str, ficha: dict | None = None) -> int:
        cur = self.executar(
            "INSERT OR REPLACE INTO personagens (nome, ficha) VALUES (?, ?)",
            (nome, json.dumps(ficha or {}, ensure_ascii=False)),
        )
        return int(cur.lastrowid)

    # -- decisões / logs ---------------------------------------------------
    def registrar_decisao(self, modulo: str, assunto: str, decisao: str, motivo: str = "", projeto_id: int | None = None) -> int:
        cur = self.executar(
            "INSERT INTO decisoes (projeto_id, modulo, assunto, decisao, motivo) VALUES (?, ?, ?, ?, ?)",
            (projeto_id, modulo, assunto, decisao, motivo),
        )
        return int(cur.lastrowid)

    def registrar_log(self, nivel: str, modulo: str, evento: str, mensagem: str = "", contexto: dict | None = None) -> int:
        cur = self.executar(
            "INSERT INTO logs (nivel, modulo, evento, mensagem, contexto) VALUES (?, ?, ?, ?, ?)",
            (nivel, modulo, evento, mensagem, json.dumps(contexto or {}, ensure_ascii=False)),
        )
        return int(cur.lastrowid)

    def resumo(self) -> dict:
        """Contagem de linhas por tabela — diagnóstico rápido de integridade."""
        tabelas = ["projetos", "series", "temporadas", "episodios", "personagens",
                   "universos", "tarefas", "planos", "decisoes", "publicacoes",
                   "memorias", "logs", "modelos_registro"]
        return {
            t: (self.consultar_um(f"SELECT COUNT(*) AS n FROM {t}") or {}).get("n", 0)
            for t in tabelas
        }
