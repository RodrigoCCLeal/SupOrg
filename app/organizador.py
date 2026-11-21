"""Módulo de regras do Organizador pessoal.

Python puro: não importa Flask, não faz I/O e nunca lê o relógio.
Toda operação que dependa do tempo recebe `agora` como argumento.
A fachada `Organizador` é construída a partir do estado (estrutura
serializável em JSON) e expõe o estado atualizado em `estado`.

Datas e horas são guardadas no estado como texto ISO 8601
(`datetime.isoformat()`), sem fuso horário.
"""

import calendar
import copy
import uuid
from datetime import datetime, timedelta

VERSAO_FORMATO = 1

# Dificuldade -> XP concedido ao concluir a Tarefa.
DIFICULDADES = {
    "Muito difícil": 100,
    "Difícil": 60,
    "Média": 40,
    "Fácil": 20,
}

# Tarefa concluída é apagada automaticamente após este intervalo.
PRAZO_LIMPEZA_CONCLUIDA = timedelta(days=7)

# A tela inicial mostra as Tarefas que vencem até este intervalo à frente.
JANELA_TELA_INICIAL = timedelta(days=7)

# Presença é marcável/desmarcável de início até término + este intervalo.
JANELA_PRESENCA = timedelta(days=7)


class RegraViolada(Exception):
    """Ação recusada por uma regra do domínio (mensagem em português)."""


def estado_vazio():
    return {
        "versao": VERSAO_FORMATO,
        "tarefas": [],
        "registros_conclusao": [],
        "eventos": [],
        "ultimo_processamento": None,
    }


def mais_um_mes(momento):
    """Mesmo dia e hora do mês seguinte; se o dia não existir, o último dia."""
    ano, mes = (momento.year + 1, 1) if momento.month == 12 else (momento.year, momento.month + 1)
    dia = min(momento.day, calendar.monthrange(ano, mes)[1])
    return momento.replace(year=ano, month=mes, day=dia)


def _para_texto(momento):
    return momento.isoformat() if momento is not None else None


def _para_data(texto):
    return datetime.fromisoformat(texto) if texto else None


def _dias_do_evento(evento):
    """Dias (date) que o intervalo [início, término) do Evento toca."""
    inicio = _para_data(evento["inicio"])
    ultimo = (_para_data(evento["termino"]) - timedelta(microseconds=1)).date()
    dia = inicio.date()
    dias = []
    while dia <= ultimo:
        dias.append(dia)
        dia += timedelta(days=1)
    return dias


class Organizador:
    def __init__(self, estado=None):
        self._estado = copy.deepcopy(estado) if estado is not None else estado_vazio()
        self._estado.setdefault("versao", VERSAO_FORMATO)
        self._estado.setdefault("tarefas", [])
        self._estado.setdefault("registros_conclusao", [])
        self._estado.setdefault("eventos", [])
        self._estado.setdefault("ultimo_processamento", None)
        # Tolerância a estados gravados antes da issue 02.
        for tarefa in self._estado["tarefas"]:
            tarefa.setdefault("prazo", None)
            tarefa.setdefault("concluida_em", None)
            tarefa.setdefault("tags", [])
        # Tolerância a estados gravados antes da issue 05.
        for evento in self._estado["eventos"]:
            evento.setdefault("xp", None)
            evento.setdefault("presente_em", None)

    @property
    def estado(self):
        """Cópia do estado atual, pronta para ser persistida."""
        return copy.deepcopy(self._estado)

    # ---- Manutenção por passagem do tempo ---------------------------

    def processar(self, agora):
        """Aplica tudo o que venceu até `agora`. Idempotente."""
        restantes = []
        for tarefa in self._estado["tarefas"]:
            concluida_em = _para_data(tarefa["concluida_em"])
            prazo = _para_data(tarefa["prazo"])
            if concluida_em is not None:
                if agora >= concluida_em + PRAZO_LIMPEZA_CONCLUIDA:
                    self._registrar_conclusao(tarefa)
                    continue
            elif prazo is not None and agora > mais_um_mes(prazo):
                self._registrar_conclusao(tarefa)
                continue
            restantes.append(tarefa)
        self._estado["tarefas"] = restantes
        self._estado["ultimo_processamento"] = _para_texto(agora)

    def ultimo_processamento(self):
        return _para_data(self._estado["ultimo_processamento"])

    # ---- Tarefas ----------------------------------------------------

    def criar_tarefa(self, titulo, dificuldade, descricao="", prazo=None):
        titulo, descricao = self._validar_tarefa(titulo, dificuldade, descricao)
        tarefa = {
            "id": uuid.uuid4().hex,
            "titulo": titulo,
            "dificuldade": dificuldade,
            "descricao": descricao,
            "prazo": _para_texto(prazo),
            "concluida_em": None,
            "tags": [],
        }
        self._estado["tarefas"].append(tarefa)
        return tarefa["id"]

    def editar_tarefa(self, id_tarefa, titulo, dificuldade, descricao="", prazo=None):
        tarefa = self._tarefa(id_tarefa)
        titulo, descricao = self._validar_tarefa(titulo, dificuldade, descricao)
        tarefa.update(
            titulo=titulo,
            dificuldade=dificuldade,
            descricao=descricao,
            prazo=_para_texto(prazo),
        )

    def concluir_tarefa(self, id_tarefa, agora):
        tarefa = self._tarefa(id_tarefa)
        if tarefa["concluida_em"] is not None:
            raise RegraViolada("Esta Tarefa já está concluída.")
        prazo = _para_data(tarefa["prazo"])
        if prazo is not None and agora > mais_um_mes(prazo):
            raise RegraViolada(
                "Não é mais possível concluir esta Tarefa: "
                "passou mais de 1 mês do prazo."
            )
        tarefa["concluida_em"] = _para_texto(agora)

    def desmarcar_tarefa(self, id_tarefa, agora):
        tarefa = self._tarefa(id_tarefa)
        if tarefa["concluida_em"] is None:
            raise RegraViolada("Esta Tarefa não está concluída.")
        prazo = _para_data(tarefa["prazo"])
        if prazo is not None and agora > prazo:
            raise RegraViolada(
                "Não é possível desmarcar: o prazo desta Tarefa já passou."
            )
        tarefa["concluida_em"] = None

    def apagar_tarefa(self, id_tarefa):
        tarefa = self._tarefa(id_tarefa)
        if tarefa["concluida_em"] is not None:
            self._registrar_conclusao(tarefa)
        self._estado["tarefas"].remove(tarefa)

    def listar_tarefas(self, agora=None):
        """Tarefas existentes, com `concluida` e, se `agora` for dado, `atrasada`."""
        tarefas = copy.deepcopy(self._estado["tarefas"])
        for tarefa in tarefas:
            tarefa["concluida"] = tarefa["concluida_em"] is not None
            if agora is not None:
                prazo = _para_data(tarefa["prazo"])
                tarefa["atrasada"] = (
                    not tarefa["concluida"] and prazo is not None and agora > prazo
                )
        return tarefas

    def obter_tarefa(self, id_tarefa, agora=None):
        for tarefa in self.listar_tarefas(agora):
            if tarefa["id"] == id_tarefa:
                return tarefa
        raise RegraViolada("Tarefa não encontrada.")

    # ---- Eventos ----------------------------------------------------

    def criar_evento(self, titulo, inicio, termino, descricao="", xp=None):
        titulo, descricao = self._validar_evento(titulo, inicio, termino, descricao)
        if xp is not None and (type(xp) is not int or xp <= 0):
            raise RegraViolada("O XP do Evento precisa ser um número inteiro positivo.")
        evento = {
            "id": uuid.uuid4().hex,
            "titulo": titulo,
            "inicio": _para_texto(inicio),
            "termino": _para_texto(termino),
            "descricao": descricao,
            "tags": [],
            "xp": xp,
            "presente_em": None,
        }
        self._estado["eventos"].append(evento)
        return evento["id"]

    def editar_evento(self, id_evento, titulo, inicio, termino, descricao=""):
        evento = self._evento(id_evento)
        titulo, descricao = self._validar_evento(titulo, inicio, termino, descricao)
        evento.update(
            titulo=titulo,
            inicio=_para_texto(inicio),
            termino=_para_texto(termino),
            descricao=descricao,
        )

    def apagar_evento(self, id_evento):
        self._estado["eventos"].remove(self._evento(id_evento))

    def marcar_presenca(self, id_evento, agora):
        evento = self._evento(id_evento)
        self._verificar_janela_presenca(evento, agora)
        if evento["presente_em"] is not None:
            raise RegraViolada("A Presença neste Evento já está marcada.")
        evento["presente_em"] = _para_texto(agora)

    def desmarcar_presenca(self, id_evento, agora):
        evento = self._evento(id_evento)
        self._verificar_janela_presenca(evento, agora)
        if evento["presente_em"] is None:
            raise RegraViolada("A Presença neste Evento não está marcada.")
        evento["presente_em"] = None

    def listar_eventos(self, agora=None):
        """Eventos ordenados por início, cada um com `sobreposicao` (bool).

        Cada Evento traz `presenca` (bool). Se `agora` for dado, traz também
        `presenca_aberta` (bool): se a Presença pode ser marcada/desmarcada.

        Sobreposição: intervalos [início, término) que se cruzam com o de
        outro Evento. Eventos encostados (um termina quando o outro começa)
        não se sobrepõem.
        """
        eventos = copy.deepcopy(self._estado["eventos"])
        intervalos = [(_para_data(e["inicio"]), _para_data(e["termino"])) for e in eventos]
        for i, evento in enumerate(eventos):
            ini, fim = intervalos[i]
            evento["sobreposicao"] = any(
                j != i and ini < outro_fim and outro_ini < fim
                for j, (outro_ini, outro_fim) in enumerate(intervalos)
            )
            evento["presenca"] = evento["presente_em"] is not None
            if agora is not None:
                evento["presenca_aberta"] = ini <= agora <= fim + JANELA_PRESENCA
        return sorted(eventos, key=lambda e: (_para_data(e["inicio"]), _para_data(e["termino"])))

    def obter_evento(self, id_evento):
        for evento in self.listar_eventos():
            if evento["id"] == id_evento:
                return evento
        raise RegraViolada("Evento não encontrado.")

    def eventos_por_dia(self, a_partir_de=None, agora=None):
        """Lista de `{"dia": date, "eventos": [...]}`, em ordem de dia.

        Um Evento aparece em cada dia que toca (pelo intervalo [início,
        término)); dentro do dia, em ordem de horário. Se `a_partir_de`
        (date) for dado, omite os dias anteriores.
        """
        grupos = {}
        for evento in self.listar_eventos(agora):
            for dia in _dias_do_evento(evento):
                if a_partir_de is None or dia >= a_partir_de:
                    grupos.setdefault(dia, []).append(evento)
        return [{"dia": dia, "eventos": grupos[dia]} for dia in sorted(grupos)]

    def eventos_do_dia(self, dia, agora=None):
        """Eventos que tocam o dia `dia` (date), em ordem de horário."""
        return [e for e in self.listar_eventos(agora) if dia in _dias_do_evento(e)]

    # ---- Consultas --------------------------------------------------

    def tela_inicial(self, agora):
        """Conteúdo da tela inicial em `agora`.

        - `atrasadas`: Tarefas não concluídas com `agora` > prazo.
        - `proximas`: Tarefas não concluídas com agora <= prazo <= agora + 7 dias.
        Ambas ordenadas por prazo. Tarefas sem prazo não aparecem.
        - `eventos`: Eventos que tocam o dia de hoje, em ordem de horário,
          com `sobreposicao`, `presenca` e `presenca_aberta`.
        """
        atrasadas, proximas = [], []
        limite = agora + JANELA_TELA_INICIAL
        for tarefa in self.listar_tarefas(agora):
            if tarefa["concluida"] or tarefa["prazo"] is None:
                continue
            if tarefa["atrasada"]:
                atrasadas.append(tarefa)
            elif _para_data(tarefa["prazo"]) <= limite:
                proximas.append(tarefa)

        def por_prazo(t):
            return _para_data(t["prazo"])

        return {
            "atrasadas": sorted(atrasadas, key=por_prazo),
            "proximas": sorted(proximas, key=por_prazo),
            "eventos": self.eventos_do_dia(agora.date(), agora),
        }

    def listar_registros_conclusao(self):
        return copy.deepcopy(self._estado["registros_conclusao"])

    # ---- Auxiliares -------------------------------------------------

    def _tarefa(self, id_tarefa):
        for tarefa in self._estado["tarefas"]:
            if tarefa["id"] == id_tarefa:
                return tarefa
        raise RegraViolada("Tarefa não encontrada.")

    def _evento(self, id_evento):
        for evento in self._estado["eventos"]:
            if evento["id"] == id_evento:
                return evento
        raise RegraViolada("Evento não encontrado.")

    @staticmethod
    def _verificar_janela_presenca(evento, agora):
        if agora < _para_data(evento["inicio"]):
            raise RegraViolada("A Presença só pode ser marcada ou desmarcada a partir do início do Evento.")
        if agora > _para_data(evento["termino"]) + JANELA_PRESENCA:
            raise RegraViolada(
                "A Presença só pode ser marcada ou desmarcada até 7 dias após o término do Evento."
            )

    @staticmethod
    def _validar_evento(titulo, inicio, termino, descricao):
        titulo = (titulo or "").strip()
        if not titulo:
            raise RegraViolada("Informe um título para o Evento.")
        if inicio is None:
            raise RegraViolada("Informe a data e hora de início do Evento.")
        if termino is None:
            raise RegraViolada("Informe a data e hora de término do Evento.")
        if termino <= inicio:
            raise RegraViolada("O término do Evento precisa ser posterior ao início.")
        return titulo, (descricao or "").strip()

    @staticmethod
    def _validar_tarefa(titulo, dificuldade, descricao):
        titulo = (titulo or "").strip()
        if not titulo:
            raise RegraViolada("Informe um título para a Tarefa.")
        if dificuldade not in DIFICULDADES:
            raise RegraViolada(
                "Escolha uma Dificuldade: " + ", ".join(DIFICULDADES) + "."
            )
        return titulo, (descricao or "").strip()

    def _registrar_conclusao(self, tarefa):
        self._estado["registros_conclusao"].append(
            {
                "prazo": tarefa["prazo"],
                "feita": tarefa["concluida_em"] is not None,
                "concluida_em": tarefa["concluida_em"],
                "dificuldade": tarefa["dificuldade"],
                "tags": list(tarefa.get("tags", [])),
            }
        )
