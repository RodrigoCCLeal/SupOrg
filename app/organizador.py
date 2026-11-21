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
from datetime import date, datetime, time, timedelta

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

# Ocorrências podem ser marcadas/desmarcadas de hoje até 7 dias atrás, inclusive.
JANELA_OCORRENCIA = 7


# Modos de Recorrência de uma Atividade.
TODOS_OS_DIAS = "todos_os_dias"
N_VEZES = "n_vezes"
DIAS = "dias"
MODOS_RECORRENCIA = (TODOS_OS_DIAS, N_VEZES, DIAS)

# Dias da semana na numeração da Recorrência "Dias": 0 = domingo ... 6 = sábado.
NOMES_DIAS = ["dom", "seg", "ter", "qua", "qui", "sex", "sáb"]


class RegraViolada(Exception):
    """Ação recusada por uma regra do domínio (mensagem em português)."""


def estado_vazio():
    return {
        "versao": VERSAO_FORMATO,
        "tarefas": [],
        "registros_conclusao": [],
        "eventos": [],
        "atividades": [],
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


def numero_do_dia(dia):
    """Número do dia da semana na Recorrência "Dias" (0 = domingo ... 6 = sábado)."""
    return (dia.weekday() + 1) % 7


def inicio_da_semana(dia):
    """Domingo da Semana (domingo a sábado) que contém `dia` (date)."""
    return dia - timedelta(days=numero_do_dia(dia))


def descrever_recorrencia(recorrencia):
    """Texto curto da Recorrência, para exibição."""
    modo = recorrencia["modo"]
    if modo == TODOS_OS_DIAS:
        return "Todos os dias"
    if modo == N_VEZES:
        n = recorrencia["n"]
        return f"{n} vez por semana" if n == 1 else f"{n} vezes por semana"
    return "Dias: " + ", ".join(NOMES_DIAS[d] for d in recorrencia["dias"])


def _validar_recorrencia(recorrencia):
    """Devolve uma cópia normalizada da Recorrência ou levanta RegraViolada."""
    if not isinstance(recorrencia, dict) or recorrencia.get("modo") not in MODOS_RECORRENCIA:
        raise RegraViolada(
            'Escolha uma Recorrência: "Todos os dias", "N vezes por semana" ou "Dias".'
        )
    modo = recorrencia["modo"]
    if modo == TODOS_OS_DIAS:
        return {"modo": modo}
    if modo == N_VEZES:
        n = recorrencia.get("n")
        if type(n) is not int or not 1 <= n <= 7:
            raise RegraViolada('Em "N vezes por semana", N precisa ser um inteiro entre 1 e 7.')
        return {"modo": modo, "n": n}
    dias = recorrencia.get("dias") or []
    if any(type(d) is not int or not 0 <= d <= 6 for d in dias):
        raise RegraViolada("Dia da semana inválido na Recorrência.")
    if not dias:
        raise RegraViolada('Em "Dias", escolha ao menos um dia da semana.')
    return {"modo": modo, "dias": sorted(set(dias))}


def _validar_horario(horario):
    if horario is None:
        return None
    if not isinstance(horario, time):
        raise RegraViolada("Horário inválido.")
    return horario.strftime("%H:%M")


class Organizador:
    def __init__(self, estado=None):
        self._estado = copy.deepcopy(estado) if estado is not None else estado_vazio()
        self._estado.setdefault("versao", VERSAO_FORMATO)
        self._estado.setdefault("tarefas", [])
        self._estado.setdefault("registros_conclusao", [])
        self._estado.setdefault("eventos", [])
        self._estado.setdefault("atividades", [])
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
        # Tolerância a estados gravados antes da issue 07.
        for atividade in self._estado["atividades"]:
            atividade.setdefault("feitas", [])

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

    # ---- Atividades -------------------------------------------------
    #
    # Cada Atividade guarda `versoes`: o histórico da Recorrência e do
    # horário, em ordem de `desde` (data ISO). A versão vigente num dia é a
    # última com `desde` <= dia. A primeira versão começa no dia da criação;
    # edições criam uma versão que começa no dia seguinte.

    def criar_atividade(self, titulo, recorrencia, agora, horario=None):
        titulo = self._validar_titulo_atividade(titulo)
        recorrencia = _validar_recorrencia(recorrencia)
        horario = _validar_horario(horario)
        hoje = agora.date().isoformat()
        atividade = {
            "id": uuid.uuid4().hex,
            "titulo": titulo,
            "criada_em": _para_texto(agora),
            "inicio": hoje,
            "arquivada_em": None,
            "tags": [],
            "versoes": [{"desde": hoje, "recorrencia": recorrencia, "horario": horario}],
            "feitas": [],
        }
        self._estado["atividades"].append(atividade)
        return atividade["id"]

    def editar_atividade(self, id_atividade, titulo, recorrencia, horario, agora):
        """Título muda já; Recorrência e horário valem a partir do dia seguinte."""
        atividade = self._atividade(id_atividade)
        if atividade["arquivada_em"] is not None:
            raise RegraViolada("Esta Atividade está arquivada e não pode ser editada.")
        titulo = self._validar_titulo_atividade(titulo)
        recorrencia = _validar_recorrencia(recorrencia)
        horario = _validar_horario(horario)
        amanha = (agora.date() + timedelta(days=1)).isoformat()
        # Descarta edições ainda não vigentes (feitas hoje); a última vence.
        versoes = [v for v in atividade["versoes"] if v["desde"] < amanha] or atividade["versoes"][:1]
        vigente = versoes[-1]
        if (vigente["recorrencia"], vigente["horario"]) != (recorrencia, horario):
            versoes.append({"desde": amanha, "recorrencia": recorrencia, "horario": horario})
        atividade["titulo"] = titulo
        atividade["versoes"] = versoes

    def arquivar_atividade(self, id_atividade, agora):
        """Para de gerar Ocorrências depois do dia do arquivamento (que ainda conta)."""
        atividade = self._atividade(id_atividade)
        if atividade["arquivada_em"] is not None:
            raise RegraViolada("Esta Atividade já está arquivada.")
        hoje = agora.date().isoformat()
        atividade["versoes"] = [v for v in atividade["versoes"] if v["desde"] <= hoje] or atividade["versoes"][:1]
        atividade["arquivada_em"] = _para_texto(agora)

    def listar_atividades(self, agora=None):
        """Atividades em ordem de criação, com campos derivados.

        - `arquivada` (bool);
        - `vigente`: versão ({desde, recorrencia, horario}) que vale hoje
          (ou a última, sem `agora`; a primeira, se hoje for antes do início);
        - `agendada`: versão que passa a valer depois de hoje, ou None.

        Com `agora`, também:
        - `feitas_semana` / `previstas_semana`: da Semana atual;
        - `janela`: os dias de hoje até 7 dias atrás (do mais recente ao mais
          antigo), cada um `{dia, previsto, feita, pode_marcar}`.
        """
        atividades = copy.deepcopy(self._estado["atividades"])
        for atividade in atividades:
            versoes = atividade["versoes"]
            atividade["arquivada"] = atividade["arquivada_em"] is not None
            if agora is None:
                atividade["vigente"], atividade["agendada"] = versoes[-1], None
                continue
            hoje = agora.date().isoformat()
            ate_hoje = [v for v in versoes if v["desde"] <= hoje]
            futuras = [v for v in versoes if v["desde"] > hoje]
            atividade["vigente"] = ate_hoje[-1] if ate_hoje else versoes[0]
            atividade["agendada"] = futuras[-1] if futuras and ate_hoje else None
            original = self._atividade(atividade["id"])
            atividade["feitas_semana"] = self._feitas_na_semana(original, agora.date())
            atividade["previstas_semana"] = self.previstas_na_semana(atividade["id"], agora.date())
            atividade["janela"] = [
                self._situacao_do_dia(original, agora.date() - timedelta(days=i), agora)
                for i in range(JANELA_OCORRENCIA + 1)
            ]
        return atividades

    def obter_atividade(self, id_atividade, agora=None):
        for atividade in self.listar_atividades(agora):
            if atividade["id"] == id_atividade:
                return atividade
        raise RegraViolada("Atividade não encontrada.")

    def historico_recorrencia(self, id_atividade):
        """Cópia de `versoes` da Atividade (ordem de `desde`)."""
        return copy.deepcopy(self._atividade(id_atividade)["versoes"])

    def versao_no_dia(self, id_atividade, dia):
        """Versão ({desde, recorrencia, horario}) que vale no dia `dia` (date).

        None se o dia é anterior ao início ou posterior ao dia do arquivamento.
        """
        return copy.deepcopy(self._versao_no_dia(self._atividade(id_atividade), dia))

    def dia_previsto(self, id_atividade, dia):
        """Se a Atividade pode ter Ocorrência no dia: ativa e, em "Dias", dia marcado."""
        return self._dia_previsto(self._atividade(id_atividade), dia)

    def previstas_na_semana(self, id_atividade, dia):
        """Quantidade de Ocorrências previstas na Semana que contém `dia`.

        Conta só os dias ativos (a partir do início e até o arquivamento).
        "Todos os dias" e "Dias": um por dia previsto. "N vezes": em cada
        trecho da Semana regido por uma mesma versão, min(N, dias ativos do trecho).
        """
        atividade = self._atividade(id_atividade)
        domingo = inicio_da_semana(dia)
        total = 0
        trechos = {}  # desde -> [N, dias ativos] das versões "N vezes"
        for i in range(7):
            d = domingo + timedelta(days=i)
            versao = self._versao_no_dia(atividade, d)
            if versao is None:
                continue
            if versao["recorrencia"]["modo"] == N_VEZES:
                trecho = trechos.setdefault(versao["desde"], [versao["recorrencia"]["n"], 0])
                trecho[1] += 1
            elif self._dia_previsto(atividade, d):
                total += 1
        return total + sum(min(n, ativos) for n, ativos in trechos.values())

    @staticmethod
    def _versao_no_dia(atividade, dia):
        texto = dia.isoformat()
        if texto < atividade["inicio"]:
            return None
        arquivada_em = _para_data(atividade["arquivada_em"])
        if arquivada_em is not None and dia > arquivada_em.date():
            return None
        vigente = None
        for versao in atividade["versoes"]:
            if versao["desde"] <= texto:
                vigente = versao
        return vigente

    @classmethod
    def _dia_previsto(cls, atividade, dia):
        versao = cls._versao_no_dia(atividade, dia)
        if versao is None:
            return False
        recorrencia = versao["recorrencia"]
        return recorrencia["modo"] != DIAS or numero_do_dia(dia) in recorrencia["dias"]

    # ---- Ocorrências -------------------------------------------------
    # As Ocorrências feitas ficam na Atividade, em `feitas`: lista ordenada
    # de datas ISO ("AAAA-MM-DD"), no máximo uma por dia.

    def marcar_ocorrencia(self, id_atividade, dia, agora):
        atividade = self._atividade(id_atividade)
        self._verificar_ocorrencia(atividade, dia, agora)
        texto = dia.isoformat()
        if texto in atividade["feitas"]:
            raise RegraViolada("Esta Ocorrência já está marcada como feita.")
        versao = self._versao_no_dia(atividade, dia)
        if versao["recorrencia"]["modo"] == N_VEZES:
            n = versao["recorrencia"]["n"]
            if self._feitas_no_trecho(atividade, dia, versao) >= n:
                raise RegraViolada(
                    f"O limite de {n} Ocorrência(s) feita(s) nesta Semana já foi atingido."
                )
        atividade["feitas"] = sorted(atividade["feitas"] + [texto])

    def desmarcar_ocorrencia(self, id_atividade, dia, agora):
        atividade = self._atividade(id_atividade)
        self._verificar_ocorrencia(atividade, dia, agora)
        texto = dia.isoformat()
        if texto not in atividade["feitas"]:
            raise RegraViolada("Esta Ocorrência não está marcada como feita.")
        atividade["feitas"] = [d for d in atividade["feitas"] if d != texto]

    def ocorrencias_feitas(self, id_atividade):
        """Datas ISO das Ocorrências feitas, em ordem."""
        return list(self._atividade(id_atividade)["feitas"])

    def feitas_na_semana(self, id_atividade, dia):
        """Quantidade de Ocorrências feitas na Semana que contém `dia`."""
        return self._feitas_na_semana(self._atividade(id_atividade), dia)

    def ocorrencias_do_dia(self, dia, agora):
        """Ocorrências a mostrar no dia (tela inicial).

        Entram as Atividades previstas no dia com horário fixo e as de
        "Todos os dias" e "Dias" sem horário; "N vezes" sem horário só entra
        se já foi feita no dia (o encaixe no Planejamento vem na issue 08).
        As com horário vêm primeiro, em ordem de hora; depois as demais, em
        ordem de criação. Cada item: {atividade_id, titulo, dia, horario,
        feita, pode_marcar}.
        """
        com_horario, sem_horario = [], []
        for atividade in self._estado["atividades"]:
            if not self._dia_previsto(atividade, dia):
                continue
            versao = self._versao_no_dia(atividade, dia)
            situacao = self._situacao_do_dia(atividade, dia, agora)
            if (
                versao["horario"] is None
                and versao["recorrencia"]["modo"] == N_VEZES
                and not situacao["feita"]
            ):
                continue
            item = {
                "atividade_id": atividade["id"],
                "titulo": atividade["titulo"],
                "dia": dia,
                "horario": versao["horario"],
                "feita": situacao["feita"],
                "pode_marcar": situacao["pode_marcar"],
            }
            (com_horario if versao["horario"] else sem_horario).append(item)
        com_horario.sort(key=lambda o: o["horario"])
        return com_horario + sem_horario

    def _situacao_do_dia(self, atividade, dia, agora):
        """{dia, previsto, feita, pode_marcar} de uma Atividade num dia."""
        previsto = self._dia_previsto(atividade, dia)
        feita = dia.isoformat() in atividade["feitas"]
        pode = previsto and not feita
        if pode:
            try:
                self._verificar_ocorrencia(atividade, dia, agora)
            except RegraViolada:
                pode = False
        if pode:
            versao = self._versao_no_dia(atividade, dia)
            if versao["recorrencia"]["modo"] == N_VEZES:
                pode = self._feitas_no_trecho(atividade, dia, versao) < versao["recorrencia"]["n"]
        return {"dia": dia, "previsto": previsto, "feita": feita, "pode_marcar": pode}

    def _verificar_ocorrencia(self, atividade, dia, agora):
        hoje = agora.date()
        if dia > hoje:
            raise RegraViolada("Não é possível marcar Ocorrências em dias futuros.")
        if dia < hoje - timedelta(days=JANELA_OCORRENCIA):
            raise RegraViolada(
                "Só é possível marcar ou desmarcar Ocorrências de hoje até 7 dias atrás."
            )
        if not self._dia_previsto(atividade, dia):
            raise RegraViolada("Esta Atividade não está prevista neste dia.")

    @staticmethod
    def _dias_da_semana(dia):
        domingo = inicio_da_semana(dia)
        return [domingo + timedelta(days=i) for i in range(7)]

    def _feitas_na_semana(self, atividade, dia):
        textos = {d.isoformat() for d in self._dias_da_semana(dia)}
        return sum(1 for d in atividade["feitas"] if d in textos)

    def _feitas_no_trecho(self, atividade, dia, versao):
        """Feitas na Semana de `dia`, nos dias regidos pela mesma versão ("N vezes")."""
        total = 0
        for d in self._dias_da_semana(dia):
            if d.isoformat() in atividade["feitas"]:
                v = self._versao_no_dia(atividade, d)
                if v is not None and v["desde"] == versao["desde"]:
                    total += 1
        return total

    def _atividade(self, id_atividade):
        for atividade in self._estado["atividades"]:
            if atividade["id"] == id_atividade:
                return atividade
        raise RegraViolada("Atividade não encontrada.")

    @staticmethod
    def _validar_titulo_atividade(titulo):
        titulo = (titulo or "").strip()
        if not titulo:
            raise RegraViolada("Informe um título para a Atividade.")
        return titulo

    # ---- Consultas --------------------------------------------------

    def tela_inicial(self, agora):
        """Conteúdo da tela inicial em `agora`.

        - `atrasadas`: Tarefas não concluídas com `agora` > prazo.
        - `proximas`: Tarefas não concluídas com agora <= prazo <= agora + 7 dias.
        Ambas ordenadas por prazo. Tarefas sem prazo não aparecem.
        - `eventos`: Eventos que tocam o dia de hoje, em ordem de horário,
          com `sobreposicao`, `presenca` e `presenca_aberta`.
        - `ocorrencias`: Ocorrências de Atividades de hoje (ver
          `ocorrencias_do_dia`).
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
            "ocorrencias": self.ocorrencias_do_dia(agora.date(), agora),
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
