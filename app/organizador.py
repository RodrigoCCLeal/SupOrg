"""Módulo de regras do Organizador pessoal.

Python puro: não importa Flask, não faz I/O e nunca lê o relógio.
Toda operação que dependa do tempo recebe `agora` como argumento.
A fachada `Organizador` é construída a partir do estado (estrutura
serializável em JSON) e expõe o estado atualizado em `estado`.
"""

import copy
import uuid

VERSAO_FORMATO = 1

# Dificuldade -> XP concedido ao concluir a Tarefa.
DIFICULDADES = {
    "Muito difícil": 100,
    "Difícil": 60,
    "Média": 40,
    "Fácil": 20,
}


class RegraViolada(Exception):
    """Ação recusada por uma regra do domínio (mensagem em português)."""


def estado_vazio():
    return {"versao": VERSAO_FORMATO, "tarefas": []}


class Organizador:
    def __init__(self, estado=None):
        self._estado = copy.deepcopy(estado) if estado is not None else estado_vazio()
        self._estado.setdefault("versao", VERSAO_FORMATO)
        self._estado.setdefault("tarefas", [])

    @property
    def estado(self):
        """Cópia do estado atual, pronta para ser persistida."""
        return copy.deepcopy(self._estado)

    # ---- Tarefas ----------------------------------------------------

    def criar_tarefa(self, titulo, dificuldade, descricao=""):
        titulo = (titulo or "").strip()
        if not titulo:
            raise RegraViolada("Informe um título para a Tarefa.")
        if dificuldade not in DIFICULDADES:
            raise RegraViolada(
                "Escolha uma Dificuldade: " + ", ".join(DIFICULDADES) + "."
            )
        tarefa = {
            "id": uuid.uuid4().hex,
            "titulo": titulo,
            "dificuldade": dificuldade,
            "descricao": (descricao or "").strip(),
        }
        self._estado["tarefas"].append(tarefa)
        return tarefa["id"]

    def listar_tarefas(self):
        return copy.deepcopy(self._estado["tarefas"])
