"""IA mestre — orquestrador central do núcleo (Fase 1).

Missão Principal, seção 3: a inteligência coordenadora. Interpreta
ideias, cria planos executáveis, divide em tarefas, distribui aos
agentes, controla dependências, executa em paralelo quando possível,
acompanha, solicita correção, reexecuta e valida. NÃO declara conclusão
sem evidência verificável — cada tarefa concluída grava seu resultado
em arquivo (com hash) e passa pelo supervisor independente.

Camada ACIMA do orquestrador atual (robots/agentes/orquestrador.py),
que continua existindo: a mestre planeja por projeto/episódio e usa o
gerenciador de tarefas persistente; o orquestrador antigo executa o
pipeline de um vídeo. Só stdlib.
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .agentes import RegistroAgentes
from .api import EVENTO_CORRECAO_SOLICITADA, EVENTO_PLANO_CONCLUIDO, EVENTO_PLANO_CRIADO, Evidencia
from .banco import BancoCentral
from .hardware import detectar_hardware
from .logs import LogNucleo
from .memoria import Memoria
from .modelos import GerenciadorModelos
from .recursos import CacheNucleo, adaptar_carga, snapshot_recursos
from .supervisao import BloqueioSupervisao, Supervisor
from .tarefas import GerenciadorTarefas
from .versoes import Versionador

# Etapas reais e encadeáveis de um episódio na Fase 1 (agentes existentes,
# determinísticos, sem geração de mídia e sem publicação). As demais etapas
# do pipeline (áudio, montagem, render, publicação) entram nas Fases 4–7.
ETAPAS_EPISODIO = ["roteiro", "visual", "thumbnail"]
MAX_TENTATIVAS = 2


class OrquestradorMestre:
    def __init__(self, data_dir: str | Path | None = None):
        self.banco = BancoCentral(data_dir)
        self.data_dir = self.banco.data_dir
        self.log = LogNucleo(self.data_dir)
        self.memoria = Memoria(self.banco)
        self.tarefas = GerenciadorTarefas(self.banco)
        self.registro = RegistroAgentes(self.log)
        self.registro.registrar_agentes_existentes()
        self.supervisor = Supervisor(self.banco)
        self.modelos = GerenciadorModelos(self.banco)
        self.versoes = Versionador(self.data_dir)
        self.cache = CacheNucleo(self.data_dir)
        self.dir_projetos = self.data_dir / "projetos"
        self.dir_projetos.mkdir(parents=True, exist_ok=True)

    # -- interpretação do pedido ----------------------------------------------
    @staticmethod
    def interpretar_pedido(texto: str) -> dict:
        """Pedido em linguagem natural -> pedido estruturado (regras, sem IA)."""
        texto = str(texto or "").strip()
        numero = None
        m = re.search(r"epis[óo]dio\s+(\d+)", texto, re.I)
        if m:
            numero = int(m.group(1))
        formato = "episodio"
        if re.search(r"\bshort\b", texto, re.I):
            formato = "short"
        elif re.search(r"longo|longa", texto, re.I):
            formato = "longo"
        elif re.search(r"s[ée]rie|anime", texto, re.I):
            formato = "serie"
        tema = ""
        m = re.search(r"sobre\s+(.+)$", texto, re.I)
        if m:
            tema = m.group(1).strip().strip(".")
        elif re.search(r"\bsaga\b", texto, re.I):
            tema = "saga"
        if not tema:
            tema = texto[:80] or "tema a definir"
        return {"texto_original": texto, "formato": formato, "episodio": numero, "tema": tema}

    # -- planejamento -------------------------------------------------------------
    def criar_plano(self, pedido_texto: str, etapas: list[str] | None = None) -> dict:
        pedido = self.interpretar_pedido(pedido_texto)
        etapas = list(etapas or ETAPAS_EPISODIO)
        contexto = self.memoria.recuperar_contexto(pedido["tema"])
        titulo = f"Episódio {pedido['episodio']}" if pedido["episodio"] else f"Projeto: {pedido['tema'][:50]}"
        projeto_id = self.banco.criar_projeto(titulo, tipo=pedido["formato"], descricao=pedido_texto)
        if pedido["episodio"]:
            self.banco.criar_episodio(projeto_id, pedido["episodio"], titulo)
        plano_id = self.banco.criar_plano(projeto_id, titulo, pedido_texto)
        entrada_base = {"tema": pedido["tema"], "tipo": "short" if pedido["formato"] in ("short", "episodio") else pedido["formato"],
                        "canal": "", "projeto_id": projeto_id, "plano_id": plano_id}
        if pedido["episodio"]:
            entrada_base["parte"] = pedido["episodio"]
        tarefas_ids: list[int] = []
        anterior: int | None = None
        for etapa in etapas:
            contrato = self.registro.obter(etapa)
            if contrato is None:
                self.log.registrar("plano.etapa_sem_agente", modulo="nucleo.orquestrador",
                                   nivel="AVISO", mensagem=f"etapa {etapa} sem agente registrado — fora do plano",
                                   contexto={"plano_id": plano_id, "etapa": etapa})
                continue
            tid = self.tarefas.criar(plano_id, etapa, f"{etapa}: {titulo}",
                                     entrada=dict(entrada_base),
                                     dependencias=[anterior] if anterior else [])
            tarefas_ids.append(tid)
            anterior = tid
        plano = {"id": plano_id, "projeto_id": projeto_id, "titulo": titulo,
                 "pedido_original": pedido_texto, "pedido": pedido,
                 "tarefas": self.tarefas.listar(plano_id=plano_id),
                 "contexto_memoria": [c.conteudo for c in contexto],
                 "status": "criado"}
        # Auditoria independente ANTES de qualquer execução.
        self.supervisor.auditar_plano(plano, agentes_conhecidos={c.id for c in self.registro.listar()})
        self.banco.registrar_decisao(modulo="orquestrador", assunto=f"plano {plano_id} criado",
                                     decisao=f"{titulo} com {len(tarefas_ids)} tarefa(s): {etapas}",
                                     motivo="pedido do usuário", projeto_id=projeto_id)
        self.log.auditoria(EVENTO_PLANO_CRIADO, modulo="nucleo.orquestrador",
                           mensagem=f"plano {plano_id} criado: {titulo}",
                           contexto={"plano_id": plano_id, "tarefas": tarefas_ids})
        return plano

    # -- execução -------------------------------------------------------------------
    def _gravar_evidencia(self, plano_id: int, tarefa: dict, resultado: dict) -> dict:
        """Grava o resultado da tarefa em arquivo e anexa a evidência (arquivo+hash).

        O hash da evidência refere-se ao arquivo gravado SEM o campo
        "evidencias" (hash autorreferente é impossível: anexar a evidência
        ao arquivo mudaria o hash). O resultado completo — com a evidência
        — fica persistido no banco (tarefas.resultado); o arquivo em disco
        é o artefato verificado pelo supervisor.
        """
        pasta = self.dir_projetos / f"plano-{plano_id}"
        pasta.mkdir(parents=True, exist_ok=True)
        caminho = pasta / f"tarefa-{tarefa['id']}-{tarefa['agente_id']}.json"
        caminho.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
        evidencia = Evidencia.de_arquivo(caminho, f"resultado da tarefa {tarefa['nome']}")
        resultado = dict(resultado)
        resultado["evidencias"] = list(resultado.get("evidencias") or []) + [evidencia.to_dict()]
        resultado["artefato"] = str(caminho)
        return resultado

    def _executar_tarefa(self, tarefa: dict) -> dict:
        """Executa UMA tarefa: agente real, evidência, supervisão, correção/reexecução."""
        agente_id = tarefa["agente_id"]
        entrada = dict(tarefa.get("entrada") or {})
        # Encadeamento: a tarefa recebe o resultado da dependência anterior.
        for dep_id in tarefa.get("dependencias") or []:
            dep = self.tarefas.obter(dep_id)
            if dep and dep.get("resultado"):
                res_dep = dep["resultado"]
                entrada[f"anterior_{dep['agente_id']}"] = res_dep
                roteiro = (res_dep.get("roteiro") or {})
                if roteiro.get("blocos") or roteiro.get("sentences"):
                    entrada["cenas"] = roteiro.get("blocos") or roteiro.get("sentences")
                if res_dep.get("titulo"):
                    entrada.setdefault("titulo", res_dep["titulo"])
        # Cache: mesma entrada, mesmo agente -> reutiliza sem reexecutar.
        em_cache = self.cache.obter(agente_id, entrada)
        if em_cache is not None:
            self.log.registrar("tarefa.cache_hit", modulo="nucleo.orquestrador",
                               mensagem=f"tarefa {tarefa['id']} reutilizada do cache",
                               contexto={"tarefa_id": tarefa["id"], "agente": agente_id})
            self.tarefas.concluir(tarefa["id"], em_cache)
            return em_cache
        snap = snapshot_recursos()
        decisao_carga = adaptar_carga(snap, tarefa_pesada=False)
        if not decisao_carga["executar_agora"]:
            return {"agente": agente_id, "status": "erro", "erro": "recursos restritos: " + "; ".join(decisao_carga["motivos"]),
                    "validacao": {"ok": False, "itens": []}, "evidencias": []}
        ultimo_erro = ""
        for tentativa in range(1, MAX_TENTATIVAS + 1):
            self.tarefas.iniciar(tarefa["id"])
            try:
                agente = self.registro.instanciar(agente_id)
                resultado = agente.executar(entrada)
            except Exception as exc:  # falha fechada, nunca silenciosa
                ultimo_erro = str(exc)
                resultado = {"agente": agente_id, "status": "erro", "erro": ultimo_erro,
                             "validacao": {"ok": False, "itens": []}, "evidencias": []}
            if isinstance(resultado, dict) and resultado.get("status") == "ok":
                resultado = self._gravar_evidencia(tarefa["plano_id"], tarefa, resultado)
                parecer = self.supervisor.validar_resultado(resultado, tarefa)
                if parecer["aprovado"]:
                    self.tarefas.concluir(tarefa["id"], resultado)
                    self.cache.guardar(agente_id, entrada, resultado)
                    self.log.registrar("tarefa.concluida", modulo="nucleo.orquestrador",
                                       mensagem=f"tarefa {tarefa['id']} ({agente_id}) concluída",
                                       contexto={"tarefa_id": tarefa["id"], "tentativa": tentativa})
                    return resultado
                ultimo_erro = "; ".join(parecer["problemas"])
                self.log.registrar(EVENTO_CORRECAO_SOLICITADA, modulo="nucleo.supervisao",
                                   nivel="AVISO", mensagem=f"correção solicitada na tarefa {tarefa['id']}: {ultimo_erro}",
                                   contexto={"tarefa_id": tarefa["id"], "tentativa": tentativa})
            else:
                ultimo_erro = str(resultado.get("erro") or "agente devolveu status diferente de ok")
            if tentativa < MAX_TENTATIVAS:
                continue
        resultado_erro = {"agente": agente_id, "status": "erro", "erro": ultimo_erro,
                          "validacao": {"ok": False, "itens": []}, "evidencias": []}
        self.tarefas.falhar(tarefa["id"], resultado_erro)
        self.log.erro("tarefa.falhou", modulo="nucleo.orquestrador",
                      mensagem=f"tarefa {tarefa['id']} ({agente_id}) falhou após {MAX_TENTATIVAS} tentativas: {ultimo_erro}",
                      contexto={"tarefa_id": tarefa["id"]})
        return resultado_erro

    def executar_plano(self, plano_id: int) -> dict:
        """Executa o plano por níveis de dependência (paralelo dentro do nível)."""
        self.banco.atualizar_status_plano(plano_id, "em_execucao")
        plano = self.banco.consultar_um("SELECT * FROM planos WHERE id = ?", (plano_id,))
        if plano is None:
            raise ValueError(f"plano inexistente: id={plano_id}")
        # Auditoria do plano persistido antes de executar.
        plano_dict = {"tarefas": self.tarefas.listar(plano_id=plano_id)}
        self.supervisor.auditar_plano(plano_dict, agentes_conhecidos={c.id for c in self.registro.listar()})
        resultados: dict[int, dict] = {}
        while True:
            prontas = self.tarefas.prontas(plano_id)
            if not prontas:
                break
            antes = {t["id"]: t["status"] for t in self.tarefas.listar(plano_id=plano_id)}
            with ThreadPoolExecutor(max_workers=min(4, len(prontas))) as pool:
                futuros = {pool.submit(self._executar_tarefa, t): t for t in prontas}
                for futuro in as_completed(futuros):
                    tarefa = futuros[futuro]
                    try:
                        resultados[tarefa["id"]] = futuro.result()
                    except Exception as exc:  # nunca derruba o plano inteiro
                        resultados[tarefa["id"]] = {"agente": tarefa["agente_id"], "status": "erro",
                                                    "erro": str(exc), "validacao": {"ok": False, "itens": []},
                                                    "evidencias": []}
                        self.tarefas.falhar(tarefa["id"], resultados[tarefa["id"]])
            depois = {t["id"]: t["status"] for t in self.tarefas.listar(plano_id=plano_id)}
            # Trava de segurança: se uma passada inteira não mudou o estado
            # de nenhuma tarefa, parar em vez de girar em loop infinito.
            if all(depois.get(tid) == antes.get(tid) for tid in antes):
                self.log.erro("plano.sem_progresso", modulo="nucleo.orquestrador",
                              mensagem=f"plano {plano_id}: nenhuma tarefa mudou de estado numa passada — abortando",
                              contexto={"plano_id": plano_id})
                break
        tarefas_finais = self.tarefas.listar(plano_id=plano_id)
        concluidas = sum(1 for t in tarefas_finais if t["status"] == "concluida")
        status = "concluido" if concluidas == len(tarefas_finais) and tarefas_finais else "falhou"
        self.banco.atualizar_status_plano(plano_id, status)
        self.log.auditoria(EVENTO_PLANO_CONCLUIDO, modulo="nucleo.orquestrador",
                           mensagem=f"plano {plano_id} {status}: {concluidas}/{len(tarefas_finais)} tarefa(s) concluída(s)",
                           contexto={"plano_id": plano_id, "status": status})
        return {"plano_id": plano_id, "titulo": plano.get("titulo"), "status": status,
                "tarefas": tarefas_finais, "resultados": resultados}

    def status_sistema(self) -> dict:
        """Diagnóstico da fundação: banco, agentes, modelos, hardware."""
        hw = detectar_hardware()
        return {
            "banco": self.banco.resumo(),
            "agentes_registrados": len(self.registro.listar()),
            "capacidades": self.registro.catalogo_capacidades(),
            "modelos_compativeis": [m["id"] for m in self.modelos.compativeis(hw) if m["compativel"]],
            "hardware": hw,
            "recursos": snapshot_recursos(),
        }
