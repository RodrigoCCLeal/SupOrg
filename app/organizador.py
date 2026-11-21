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
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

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

# Tipos de Gráfico (e da sua Tag) -> rótulo para exibição.
TIPO_TAREFA = "tarefa"
TIPO_ATIVIDADE = "atividade"
TIPO_EVENTO = "evento"
TIPOS_GRAFICO = {TIPO_EVENTO: "Evento", TIPO_TAREFA: "Tarefa", TIPO_ATIVIDADE: "Atividade"}
# Coleção do estado onde moram os itens de cada tipo (todos têm `tags`).
COLECAO_POR_TIPO = {TIPO_TAREFA: "tarefas", TIPO_ATIVIDADE: "atividades", TIPO_EVENTO: "eventos"}
PLURAL_TIPO = {TIPO_TAREFA: "Tarefas", TIPO_ATIVIDADE: "Atividades", TIPO_EVENTO: "Eventos"}

# Períodos de um Gráfico.
PERIODO_MES = "mes"
PERIODO_ANO = "ano"
PERIODO_TUDO = "all_time"
PERIODOS = (PERIODO_MES, PERIODO_ANO, PERIODO_TUDO)
NOMES_MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]
MESES_CURTOS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

# Origens de lançamento no extrato de XP -> rótulo para exibição.
ORIGEM_TAREFA = "tarefa"
ORIGEM_PRESENCA = "presenca"
ORIGEM_ATIVIDADE = "atividade"  # issue 14: XP semanal (referência "atividade:<id>:<domingo>")
ORIGEM_CONQUISTA = "conquista"  # issue 15: +20 XP (referência "conquista:<chave>")
ORIGEM_RESGATE = "resgate"  # issue 16: -custo (referência "resgate:<id do Resgate>")
ORIGENS_XP = {
    ORIGEM_TAREFA: "Tarefa",
    ORIGEM_PRESENCA: "Presença",
    ORIGEM_ATIVIDADE: "Atividade",
    ORIGEM_CONQUISTA: "Conquista",
    ORIGEM_RESGATE: "Resgate",
}


# Conquistas (issue 15): chave -> (nome, descrição). Ordem de exibição.
XP_CONQUISTA = 20
CONQUISTAS = {
    "primeiro_passo": ("Primeiro passo", "Concluir a primeira Tarefa."),
    "sequencia_de_7": (
        "Sequência de 7",
        "Fazer 7 Ocorrências seguidas, na ordem dos dias previstos, de uma mesma Atividade.",
    ),
    "semana_perfeita": (
        "Semana perfeita",
        "Fechar uma Semana com 100% em todas as Atividades com Ocorrências previstas.",
    ),
    "encarou_o_dificil": ("Encarou o difícil", "Concluir 10 Tarefas Muito difíceis."),
    "pontual": ("Pontual", "Concluir 20 Tarefas até o prazo."),
    "presente": ("Presente", "Marcar Presença em 10 Eventos."),
}
SEQUENCIA_CONQUISTA = 7
META_MUITO_DIFICIL = 10
META_PONTUAL = 20
META_PRESENCAS = 10


class RegraViolada(Exception):
    """Ação recusada por uma regra do domínio (mensagem em português)."""


def estado_vazio():
    return {
        "versao": VERSAO_FORMATO,
        "tarefas": [],
        "registros_conclusao": [],
        "eventos": [],
        "atividades": [],
        "planejamento": {"ocorrencias": [], "tarefas": []},
        "graficos": [],
        "xp": [],
        "conquistas": [],
        "recompensas": [],
        "resgates": [],
        "compras": [],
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


def xp_semanal(feitas, previstas):
    """round(100 × feitas ÷ previstas), meia unidade para cima (12,5 -> 13).

    Usa só inteiros (sem `round`, que arredonda para o par). Previstas = 0 -> 0.
    """
    if previstas <= 0:
        return 0
    feitas = max(0, min(feitas, previstas))
    return (200 * feitas + previstas) // (2 * previstas)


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
        # Tolerância a estados gravados antes da issue 10.
        self._estado.setdefault("graficos", [])
        # Tolerância a estados gravados antes da issue 13.
        self._estado.setdefault("xp", [])
        # Tolerância a estados gravados antes da issue 15.
        self._estado.setdefault("conquistas", [])
        # Tolerância a estados gravados antes da issue 16.
        self._estado.setdefault("recompensas", [])
        self._estado.setdefault("resgates", [])
        # Issue 17: Lista de Compras.
        self._estado.setdefault("compras", [])
        # Tolerância a estados gravados antes da issue 08.
        planejamento = self._estado.setdefault("planejamento", {})
        planejamento.setdefault("ocorrencias", [])
        planejamento.setdefault("tarefas", [])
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
            atividade.setdefault("tags", [])
        for evento in self._estado["eventos"]:
            evento.setdefault("tags", [])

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
        self._limpar_encaixes_de_tarefas()
        anterior = self.ultimo_processamento()
        if anterior is None or agora > anterior:
            for domingo in self._semanas_a_fechar(anterior, agora):
                self._fechar_semana(domingo, agora)
        self._estado["ultimo_processamento"] = _para_texto(agora)
        self._avaliar_conquistas(agora)

    def ultimo_processamento(self):
        return _para_data(self._estado["ultimo_processamento"])

    # ---- Tarefas ----------------------------------------------------

    def criar_tarefa(self, titulo, dificuldade, descricao="", prazo=None, tags=()):
        titulo, descricao = self._validar_tarefa(titulo, dificuldade, descricao)
        tags = self._validar_tags(TIPO_TAREFA, tags)
        tarefa = {
            "id": uuid.uuid4().hex,
            "titulo": titulo,
            "dificuldade": dificuldade,
            "descricao": descricao,
            "prazo": _para_texto(prazo),
            "concluida_em": None,
            "tags": tags,
        }
        self._estado["tarefas"].append(tarefa)
        return tarefa["id"]

    def editar_tarefa(self, id_tarefa, titulo, dificuldade, descricao="", prazo=None, tags=None):
        """Edita a Tarefa. `tags=None` preserva as Tags; uma lista as substitui."""
        tarefa = self._tarefa(id_tarefa)
        titulo, descricao = self._validar_tarefa(titulo, dificuldade, descricao)
        if tags is not None:
            tarefa["tags"] = self._validar_tags(TIPO_TAREFA, tags)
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
        self._lancar_xp(
            agora,
            ORIGEM_TAREFA,
            f"tarefa:{tarefa['id']}",
            DIFICULDADES[tarefa["dificuldade"]],
            f"Tarefa concluída: {tarefa['titulo']} ({tarefa['dificuldade']})",
        )
        self._avaliar_conquistas(agora)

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
        self._estornar_xp(
            agora, ORIGEM_TAREFA, f"tarefa:{tarefa['id']}",
            f"Estorno: Tarefa desmarcada: {tarefa['titulo']}",
        )
        self._avaliar_conquistas(agora)

    def apagar_tarefa(self, id_tarefa):
        tarefa = self._tarefa(id_tarefa)
        if tarefa["concluida_em"] is not None:
            self._registrar_conclusao(tarefa)
        self._estado["tarefas"].remove(tarefa)
        self._limpar_encaixes_de_tarefas()

    def listar_tarefas(self, agora=None):
        """Tarefas existentes, com `concluida`, `tags_nomes` e, se `agora` for dado, `atrasada`."""
        tarefas = copy.deepcopy(self._estado["tarefas"])
        for tarefa in tarefas:
            tarefa["concluida"] = tarefa["concluida_em"] is not None
            tarefa["tags_nomes"] = self._nomes_das_tags(tarefa["tags"])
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

    def criar_evento(self, titulo, inicio, termino, descricao="", xp=None, tags=()):
        titulo, descricao = self._validar_evento(titulo, inicio, termino, descricao)
        tags = self._validar_tags(TIPO_EVENTO, tags)
        if xp is not None and (type(xp) is not int or xp <= 0):
            raise RegraViolada("O XP do Evento precisa ser um número inteiro positivo.")
        evento = {
            "id": uuid.uuid4().hex,
            "titulo": titulo,
            "inicio": _para_texto(inicio),
            "termino": _para_texto(termino),
            "descricao": descricao,
            "tags": tags,
            "xp": xp,
            "presente_em": None,
        }
        self._estado["eventos"].append(evento)
        return evento["id"]

    def editar_evento(self, id_evento, titulo, inicio, termino, descricao="", tags=None):
        """Edita o Evento. `tags=None` preserva as Tags; uma lista as substitui."""
        evento = self._evento(id_evento)
        titulo, descricao = self._validar_evento(titulo, inicio, termino, descricao)
        if tags is not None:
            evento["tags"] = self._validar_tags(TIPO_EVENTO, tags)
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
        if evento["xp"]:
            self._lancar_xp(
                agora, ORIGEM_PRESENCA, f"presenca:{evento['id']}", evento["xp"],
                f"Presença no Evento: {evento['titulo']}",
            )
        self._avaliar_conquistas(agora)

    def desmarcar_presenca(self, id_evento, agora):
        evento = self._evento(id_evento)
        self._verificar_janela_presenca(evento, agora)
        if evento["presente_em"] is None:
            raise RegraViolada("A Presença neste Evento não está marcada.")
        evento["presente_em"] = None
        self._estornar_xp(
            agora, ORIGEM_PRESENCA, f"presenca:{evento['id']}",
            f"Estorno: Presença desmarcada: {evento['titulo']}",
        )
        self._avaliar_conquistas(agora)

    def listar_eventos(self, agora=None):
        """Eventos ordenados por início, cada um com `sobreposicao` (bool).

        Cada Evento traz `presenca` (bool) e `tags_nomes`. Se `agora` for dado, traz também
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
            evento["tags_nomes"] = self._nomes_das_tags(evento["tags"])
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

    def criar_atividade(self, titulo, recorrencia, agora, horario=None, tags=()):
        titulo = self._validar_titulo_atividade(titulo)
        recorrencia = _validar_recorrencia(recorrencia)
        horario = _validar_horario(horario)
        tags = self._validar_tags(TIPO_ATIVIDADE, tags)
        hoje = agora.date().isoformat()
        atividade = {
            "id": uuid.uuid4().hex,
            "titulo": titulo,
            "criada_em": _para_texto(agora),
            "inicio": hoje,
            "arquivada_em": None,
            "tags": tags,
            "versoes": [{"desde": hoje, "recorrencia": recorrencia, "horario": horario}],
            "feitas": [],
        }
        self._estado["atividades"].append(atividade)
        return atividade["id"]

    def editar_atividade(self, id_atividade, titulo, recorrencia, horario, agora, tags=None):
        """Título e Tags mudam já; Recorrência e horário valem a partir do dia seguinte.

        `tags=None` preserva as Tags; uma lista as substitui.
        """
        atividade = self._atividade(id_atividade)
        if atividade["arquivada_em"] is not None:
            raise RegraViolada("Esta Atividade está arquivada e não pode ser editada.")
        titulo = self._validar_titulo_atividade(titulo)
        recorrencia = _validar_recorrencia(recorrencia)
        horario = _validar_horario(horario)
        if tags is not None:
            tags = self._validar_tags(TIPO_ATIVIDADE, tags)
        amanha = (agora.date() + timedelta(days=1)).isoformat()
        # Descarta edições ainda não vigentes (feitas hoje); a última vence.
        versoes = [v for v in atividade["versoes"] if v["desde"] < amanha] or atividade["versoes"][:1]
        vigente = versoes[-1]
        if (vigente["recorrencia"], vigente["horario"]) != (recorrencia, horario):
            versoes.append({"desde": amanha, "recorrencia": recorrencia, "horario": horario})
        atividade["titulo"] = titulo
        atividade["versoes"] = versoes
        if tags is not None:
            atividade["tags"] = tags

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

        - `arquivada` (bool); `tags_nomes` (nomes das Tags);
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
            atividade["tags_nomes"] = self._nomes_das_tags(atividade["tags"])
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
        self._recalcular_semana_fechada(atividade, dia, agora)
        self._avaliar_conquistas(agora)

    def desmarcar_ocorrencia(self, id_atividade, dia, agora):
        atividade = self._atividade(id_atividade)
        self._verificar_ocorrencia(atividade, dia, agora)
        texto = dia.isoformat()
        if texto not in atividade["feitas"]:
            raise RegraViolada("Esta Ocorrência não está marcada como feita.")
        atividade["feitas"] = [d for d in atividade["feitas"] if d != texto]
        self._recalcular_semana_fechada(atividade, dia, agora)
        self._avaliar_conquistas(agora)

    def ocorrencias_feitas(self, id_atividade):
        """Datas ISO das Ocorrências feitas, em ordem."""
        return list(self._atividade(id_atividade)["feitas"])

    def feitas_na_semana(self, id_atividade, dia):
        """Quantidade de Ocorrências feitas na Semana que contém `dia`."""
        return self._feitas_na_semana(self._atividade(id_atividade), dia)

    def ocorrencias_do_dia(self, dia, agora):
        """Ocorrências a mostrar no dia (tela inicial).

        Entram as Atividades previstas no dia com horário fixo e as de
        "Todos os dias" e "Dias" sem horário (encaixadas ou não); "N vezes"
        sem horário entra se foi encaixada no dia pelo Planejamento da semana
        ou se já foi feita no dia. As com hora (fixa ou planejada) vêm
        primeiro, em ordem de hora; depois as demais, em ordem de criação.
        Cada item: {atividade_id, titulo, dia, horario, planejada, feita,
        pode_marcar} — `horario` é o horário fixo e `planejada` a hora do
        encaixe (ou None).
        """
        com_hora, sem_hora = [], []
        for atividade in self._estado["atividades"]:
            if not self._dia_previsto(atividade, dia):
                continue
            versao = self._versao_no_dia(atividade, dia)
            situacao = self._situacao_do_dia(atividade, dia, agora)
            planejada = self._hora_encaixada(atividade, dia)
            if (
                versao["horario"] is None
                and versao["recorrencia"]["modo"] == N_VEZES
                and not situacao["feita"]
                and planejada is None
            ):
                continue
            item = {
                "atividade_id": atividade["id"],
                "titulo": atividade["titulo"],
                "dia": dia,
                "horario": versao["horario"],
                "planejada": planejada,
                "feita": situacao["feita"],
                "pode_marcar": situacao["pode_marcar"],
            }
            hora = versao["horario"] or planejada
            if hora:
                com_hora.append((hora, item))
            else:
                sem_hora.append(item)
        com_hora.sort(key=lambda par: par[0])
        return [item for _, item in com_hora] + sem_hora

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

    # ---- XP semanal das Atividades ----------------------------------
    # A Semana (domingo a sábado) fecha ao fim do sábado, isto é, no
    # domingo seguinte às 00:00. `processar` fecha as Semanas cujo fim
    # caiu em (último processamento, agora]; no primeiro processamento,
    # todas desde o início da Atividade mais antiga. Cada Semana fechada
    # vira a referência "atividade:<id>:<domingo ISO>", ajustada com
    # `_ajustar_xp` (idempotente). Marcar/desmarcar Ocorrência de uma
    # Semana já fechada recalcula essa referência.

    def _semanas_a_fechar(self, anterior, agora):
        """Domingos das Semanas cujo fim está em (anterior, agora]."""
        fim = inicio_da_semana(agora.date())  # domingo da Semana de agora
        if anterior is None:
            inicios = [a["inicio"] for a in self._estado["atividades"]]
            if not inicios:
                return []
            domingo = inicio_da_semana(date.fromisoformat(min(inicios)))
        else:
            # Primeira Semana com fim (domingo seguinte 00:00) > anterior.
            domingo = inicio_da_semana(anterior.date())
        semanas = []
        while domingo + timedelta(days=7) <= fim:
            semanas.append(domingo)
            domingo += timedelta(days=7)
        return semanas

    def _fechar_semana(self, domingo, agora):
        for atividade in self._estado["atividades"]:
            self._ajustar_xp_semanal(atividade, domingo, agora)

    def _semana_fechada(self, domingo):
        """Se `processar` já passou do fim da Semana que começa em `domingo`."""
        ultimo = self.ultimo_processamento()
        fim = datetime.combine(domingo + timedelta(days=7), time(0, 0))
        return ultimo is not None and ultimo >= fim

    def _recalcular_semana_fechada(self, atividade, dia, agora):
        domingo = inicio_da_semana(dia)
        if self._semana_fechada(domingo):
            self._ajustar_xp_semanal(atividade, domingo, agora)

    def _resultado_semana(self, atividade, domingo):
        """{feitas, previstas, xp} da Atividade na Semana, ou None se não lança XP.

        Não lança: arquivada até o sábado da Semana, ou previstas = 0.
        """
        sabado = domingo + timedelta(days=6)
        arquivada_em = _para_data(atividade["arquivada_em"])
        if arquivada_em is not None and arquivada_em.date() <= sabado:
            return None
        previstas = self.previstas_na_semana(atividade["id"], domingo)
        if previstas == 0:
            return None
        feitas = self._feitas_na_semana(atividade, domingo)
        return {"feitas": feitas, "previstas": previstas, "xp": xp_semanal(feitas, previstas)}

    def _ajustar_xp_semanal(self, atividade, domingo, agora):
        referencia = f"atividade:{atividade['id']}:{domingo.isoformat()}"
        resultado = self._resultado_semana(atividade, domingo)
        alvo = resultado["xp"] if resultado else 0
        detalhe = f"{resultado['feitas']}/{resultado['previstas']}" if resultado else "0"
        ja_lancado = any(l["referencia"] == referencia for l in self._estado["xp"])
        prefixo = "Recálculo do XP semanal" if ja_lancado else "XP semanal"
        self._ajustar_xp(
            agora,
            ORIGEM_ATIVIDADE,
            referencia,
            alvo,
            f"{prefixo}: {atividade['titulo']} "
            f"(Semana de {domingo:%d/%m/%Y}, {detalhe})",
        )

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

    # ---- Planejamento da semana -------------------------------------
    # `planejamento` guarda os encaixes feitos pelo usuário:
    # - "ocorrencias": [{atividade_id, dia, hora}] — no máximo um por
    #   Atividade e dia; `dia` em ISO ("AAAA-MM-DD"), `hora` "HH:MM";
    # - "tarefas": [{tarefa_id, dia}] — no máximo um por Tarefa, sem hora.
    # Encaixes de Ocorrência de Semanas passadas ficam guardados (histórico).
    # Um encaixe de Ocorrência só vale se, no dia, a Atividade está prevista
    # e a versão vigente não tem horário fixo.

    def semanas_planejaveis(self, agora):
        """Domingos da Semana atual e da próxima (as únicas planejáveis)."""
        domingo = inicio_da_semana(agora.date())
        return [domingo, domingo + timedelta(days=7)]

    def encaixar_ocorrencia(self, id_atividade, dia, hora, agora, dia_da_ocorrencia=None):
        """Encaixa uma Ocorrência da bandeja no dia `dia` (date) à hora `hora` (time).

        `dia_da_ocorrencia` é o dia da Ocorrência escolhida na bandeja, quando
        ele é fixo ("Todos os dias" e "Dias"). Se for diferente de `dia`, o
        encaixe é recusado: a Ocorrência fica presa ao seu dia, e encaixar a
        de outro dia no lugar dela seria trocar uma pela outra.
        """
        atividade = self._atividade(id_atividade)
        self._verificar_semana_planejavel(dia, agora)
        hora = _validar_horario(hora)
        if hora is None:
            raise RegraViolada("Informe a hora do encaixe.")
        versao = self._versao_no_dia(atividade, dia)
        if versao is None:
            raise RegraViolada("A Atividade não está ativa neste dia.")
        if (
            dia_da_ocorrencia is not None
            and dia_da_ocorrencia != dia
            and versao["recorrencia"]["modo"] != N_VEZES
        ):
            raise RegraViolada("Esta Ocorrência fica presa ao seu dia; só a hora pode mudar.")
        if versao["horario"] is not None:
            raise RegraViolada("Esta Atividade tem horário fixo e não precisa ser encaixada.")
        if not self._dia_previsto(atividade, dia):
            raise RegraViolada("Esta Atividade não está prevista neste dia.")
        if self._encaixe_ocorrencia(id_atividade, dia) is not None:
            raise RegraViolada("Esta Ocorrência já está encaixada neste dia.")
        if versao["recorrencia"]["modo"] == N_VEZES:
            dias_trecho = self._dias_do_trecho(atividade, dia, versao)
            encaixadas = sum(
                1 for d in dias_trecho if self._encaixe_ocorrencia(id_atividade, d) is not None
            )
            if encaixadas >= min(versao["recorrencia"]["n"], len(dias_trecho)):
                raise RegraViolada("Todas as Ocorrências desta Semana já foram encaixadas.")
        encaixes = self._estado["planejamento"]["ocorrencias"]
        encaixes.append({"atividade_id": id_atividade, "dia": dia.isoformat(), "hora": hora})
        encaixes.sort(key=lambda e: (e["dia"], e["hora"]))

    def mover_ocorrencia(self, id_atividade, de_dia, dia, hora, agora):
        """Move um encaixe de `de_dia` para `dia` às `hora`.

        Em "Todos os dias" e "Dias" a Ocorrência fica presa ao seu dia: só a
        hora muda. Em "N vezes" o dia também pode mudar (inclusive para a
        outra Semana planejável), respeitando as regras do encaixe.
        """
        atividade = self._atividade(id_atividade)
        self._verificar_semana_planejavel(de_dia, agora)
        encaixe = self._encaixe_ocorrencia(id_atividade, de_dia)
        if encaixe is None:
            raise RegraViolada("Esta Ocorrência não está encaixada neste dia.")
        versao = self._versao_no_dia(atividade, de_dia)
        if dia != de_dia and (versao is None or versao["recorrencia"]["modo"] != N_VEZES):
            raise RegraViolada("Esta Ocorrência fica presa ao seu dia; só a hora pode mudar.")
        encaixes = self._estado["planejamento"]["ocorrencias"]
        encaixes.remove(encaixe)
        try:
            self.encaixar_ocorrencia(id_atividade, dia, hora, agora)
        except RegraViolada:
            encaixes.append(encaixe)
            encaixes.sort(key=lambda e: (e["dia"], e["hora"]))
            raise

    def desencaixar_ocorrencia(self, id_atividade, dia, agora):
        """Devolve à bandeja a Ocorrência encaixada no dia `dia`."""
        self._atividade(id_atividade)
        self._verificar_semana_planejavel(dia, agora)
        encaixe = self._encaixe_ocorrencia(id_atividade, dia)
        if encaixe is None:
            raise RegraViolada("Esta Ocorrência não está encaixada neste dia.")
        self._estado["planejamento"]["ocorrencias"].remove(encaixe)

    def encaixes_de_ocorrencia(self, id_atividade):
        """Encaixes válidos da Atividade, em ordem de dia: [{atividade_id, dia, hora}]."""
        atividade = self._atividade(id_atividade)
        return [
            dict(e)
            for e in self._estado["planejamento"]["ocorrencias"]
            if e["atividade_id"] == id_atividade
            and self._hora_encaixada(atividade, date.fromisoformat(e["dia"])) is not None
        ]

    def encaixar_tarefa(self, id_tarefa, dia, agora):
        """Inclui a Tarefa no dia `dia` (sem hora). Se já estava encaixada, move."""
        tarefa = self._tarefa(id_tarefa)
        self._verificar_semana_planejavel(dia, agora)
        if tarefa["concluida_em"] is not None:
            raise RegraViolada("Esta Tarefa já está concluída.")
        encaixes = [
            e for e in self._estado["planejamento"]["tarefas"] if e["tarefa_id"] != id_tarefa
        ]
        encaixes.append({"tarefa_id": id_tarefa, "dia": dia.isoformat()})
        encaixes.sort(key=lambda e: e["dia"])
        self._estado["planejamento"]["tarefas"] = encaixes

    def desencaixar_tarefa(self, id_tarefa, agora):
        """Devolve a Tarefa à bandeja."""
        self._tarefa(id_tarefa)
        encaixe = self._encaixe_tarefa(id_tarefa)
        if encaixe is None:
            raise RegraViolada("Esta Tarefa não está encaixada.")
        self._verificar_semana_planejavel(date.fromisoformat(encaixe["dia"]), agora)
        self._estado["planejamento"]["tarefas"].remove(encaixe)

    def tarefas_encaixadas_no_dia(self, dia, agora=None):
        """Tarefas encaixadas no dia `dia` (formato de `listar_tarefas(agora)`)."""
        texto = dia.isoformat()
        ids = {e["tarefa_id"] for e in self._estado["planejamento"]["tarefas"] if e["dia"] == texto}
        return [t for t in self.listar_tarefas(agora) if t["id"] in ids]

    def planejamento_semana(self, dia, agora):
        """Planejamento da Semana que contém `dia` (só a atual ou a próxima).

        Devolve:
        - `semana` (domingo), `proxima` (bool), `dias` (7 dates), `horas`
          (ints de 0..23 a mostrar na grade: de 6h — ou antes, se algo
          estiver mais cedo — até 23h);
        - `grade`: 7 itens {dia, fixos, ocorrencias, tarefas}:
          - `fixos`: blocos não movíveis, em ordem de início:
            Eventos {tipo: "evento", id, titulo, inicio, fim ("HH:MM", "24:00"
            se vai até a meia-noite), sobreposicao} e Atividades de horário
            fixo previstas {tipo: "atividade", id, titulo, inicio, fim: None, feita};
          - `ocorrencias`: encaixadas no dia, em ordem de hora:
            {atividade_id, titulo, modo, dia, hora, dias_possiveis, feita};
          - `tarefas`: Tarefas encaixadas no dia (formato de `listar_tarefas`);
        - `bandeja`: Ocorrências não encaixadas das Atividades sem horário:
          {atividade_id, titulo, modo, dia, dias_possiveis, feita}. "Todos os
          dias"/"Dias": uma por dia previsto, presa ao dia (`dia` e
          `dias_possiveis` = [dia]). "N vezes": uma por Ocorrência ainda não
          encaixada (`dia` None; `dias_possiveis` = dias do trecho sem encaixe);
        - `tarefas_bandeja`: Tarefas não concluídas sem encaixe nesta Semana,
          com `encaixada_em` (date do encaixe em outra Semana, ou None).
        """
        self._verificar_semana_planejavel(dia, agora)
        domingo = inicio_da_semana(dia)
        dias = self._dias_da_semana(domingo)
        grade = [{"dia": d, "fixos": [], "ocorrencias": [], "tarefas": []} for d in dias]

        for evento in self.listar_eventos(agora):
            inicio, termino = _para_data(evento["inicio"]), _para_data(evento["termino"])
            for d in _dias_do_evento(evento):
                if not domingo <= d <= dias[-1]:
                    continue
                meia_noite = datetime.combine(d, time())
                ini = max(inicio, meia_noite)
                fim = min(termino, meia_noite + timedelta(days=1))
                grade[(d - domingo).days]["fixos"].append({
                    "tipo": "evento",
                    "id": evento["id"],
                    "titulo": evento["titulo"],
                    "inicio": ini.strftime("%H:%M"),
                    "fim": "24:00" if fim.date() > d else fim.strftime("%H:%M"),
                    "sobreposicao": evento["sobreposicao"],
                })

        bandeja = []
        for atividade in self._estado["atividades"]:
            base = {"atividade_id": atividade["id"], "titulo": atividade["titulo"]}
            trechos = {}  # desde -> {"n", "dias", "encaixadas": [(dia, hora)]}
            for i, d in enumerate(dias):
                if not self._dia_previsto(atividade, d):
                    continue
                versao = self._versao_no_dia(atividade, d)
                feita = d.isoformat() in atividade["feitas"]
                if versao["horario"] is not None:
                    grade[i]["fixos"].append({
                        "tipo": "atividade",
                        "id": atividade["id"],
                        "titulo": atividade["titulo"],
                        "inicio": versao["horario"],
                        "fim": None,
                        "feita": feita,
                    })
                    continue
                modo = versao["recorrencia"]["modo"]
                hora = self._hora_encaixada(atividade, d)
                if modo == N_VEZES:
                    trecho = trechos.setdefault(
                        versao["desde"], {"n": versao["recorrencia"]["n"], "dias": [], "encaixadas": []}
                    )
                    trecho["dias"].append(d)
                    if hora is not None:
                        trecho["encaixadas"].append((d, hora))
                elif hora is not None:
                    grade[i]["ocorrencias"].append({
                        **base, "modo": modo, "dia": d, "hora": hora,
                        "dias_possiveis": [d], "feita": feita,
                    })
                else:
                    bandeja.append({
                        **base, "modo": modo, "dia": d, "dias_possiveis": [d], "feita": feita,
                    })
            for trecho in trechos.values():
                ocupados = {d for d, _ in trecho["encaixadas"]}
                livres = [d for d in trecho["dias"] if d not in ocupados]
                for d, hora in trecho["encaixadas"]:
                    grade[(d - domingo).days]["ocorrencias"].append({
                        **base, "modo": N_VEZES, "dia": d, "hora": hora,
                        "dias_possiveis": sorted(livres + [d]),
                        "feita": d.isoformat() in atividade["feitas"],
                    })
                restantes = min(trecho["n"], len(trecho["dias"])) - len(trecho["encaixadas"])
                for _ in range(max(0, restantes)):
                    bandeja.append({
                        **base, "modo": N_VEZES, "dia": None,
                        "dias_possiveis": list(livres), "feita": False,
                    })

        encaixe_por_tarefa = {
            e["tarefa_id"]: date.fromisoformat(e["dia"])
            for e in self._estado["planejamento"]["tarefas"]
        }
        tarefas_bandeja = []
        for tarefa in self.listar_tarefas(agora):
            encaixe = encaixe_por_tarefa.get(tarefa["id"])
            if encaixe is not None and domingo <= encaixe <= dias[-1]:
                grade[(encaixe - domingo).days]["tarefas"].append(tarefa)
            elif not tarefa["concluida"]:
                tarefa["encaixada_em"] = encaixe
                tarefas_bandeja.append(tarefa)

        usadas = []
        for coluna in grade:
            coluna["fixos"].sort(key=lambda f: f["inicio"])
            coluna["ocorrencias"].sort(key=lambda o: o["hora"])
            usadas += [int(f["inicio"][:2]) for f in coluna["fixos"]]
            usadas += [int(o["hora"][:2]) for o in coluna["ocorrencias"]]
        primeira = min([6] + usadas)

        return {
            "semana": domingo,
            "proxima": domingo != self.semanas_planejaveis(agora)[0],
            "dias": dias,
            "horas": list(range(primeira, 24)),
            "grade": grade,
            "bandeja": bandeja,
            "tarefas_bandeja": tarefas_bandeja,
        }

    def _verificar_semana_planejavel(self, dia, agora):
        if inicio_da_semana(dia) not in self.semanas_planejaveis(agora):
            raise RegraViolada("Só a Semana atual e a próxima podem ser planejadas.")

    def _encaixe_ocorrencia(self, id_atividade, dia):
        texto = dia.isoformat()
        for encaixe in self._estado["planejamento"]["ocorrencias"]:
            if encaixe["atividade_id"] == id_atividade and encaixe["dia"] == texto:
                return encaixe
        return None

    def _encaixe_tarefa(self, id_tarefa):
        for encaixe in self._estado["planejamento"]["tarefas"]:
            if encaixe["tarefa_id"] == id_tarefa:
                return encaixe
        return None

    def _hora_encaixada(self, atividade, dia):
        """Hora ("HH:MM") do encaixe válido da Atividade no dia, ou None."""
        encaixe = self._encaixe_ocorrencia(atividade["id"], dia)
        if encaixe is None or not self._dia_previsto(atividade, dia):
            return None
        if self._versao_no_dia(atividade, dia)["horario"] is not None:
            return None
        return encaixe["hora"]

    def _dias_do_trecho(self, atividade, dia, versao):
        """Dias da Semana de `dia` regidos pela mesma versão (ativos)."""
        dias = []
        for d in self._dias_da_semana(dia):
            v = self._versao_no_dia(atividade, d)
            if v is not None and v["desde"] == versao["desde"]:
                dias.append(d)
        return dias

    def _limpar_encaixes_de_tarefas(self):
        """Remove encaixes de Tarefas que não existem mais."""
        ids = {t["id"] for t in self._estado["tarefas"]}
        planejamento = self._estado["planejamento"]
        planejamento["tarefas"] = [e for e in planejamento["tarefas"] if e["tarefa_id"] in ids]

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
        - `tarefas_planejadas`: Tarefas encaixadas hoje no Planejamento da
          semana (formato de `listar_tarefas(agora)`, concluídas inclusive).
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
            "tarefas_planejadas": self.tarefas_encaixadas_no_dia(agora.date(), agora),
        }

    # ---- XP -----------------------------------------------------------
    #
    # Estado: `xp` = lista de lançamentos em ordem de lançamento, cada um
    # {id, data (ISO), origem (ORIGEM_*), referencia, descricao, valor (int)}.
    # O saldo é a soma dos valores (pode ficar negativo). Nada é removido:
    # estornos e ajustes são novos lançamentos. A `referencia` agrupa os
    # lançamentos de um mesmo fato (ex.: "tarefa:<id>"), e a soma dos
    # lançamentos de uma referência é o XP que aquele fato vale hoje.
    #
    # Para lançar (issues 14, 15, 16), use:
    # - `_lancar_xp(agora, origem, referencia, valor, descricao)`: ganho ou gasto;
    # - `_estornar_xp(agora, origem, referencia, descricao)`: zera a referência;
    # - `_ajustar_xp(agora, origem, referencia, alvo, descricao)`: lança só a
    #   diferença para a referência passar a valer `alvo` (recálculo de Semana).

    def saldo_xp(self):
        return sum(lancamento["valor"] for lancamento in self._estado["xp"])

    def extrato_xp(self):
        """Lançamentos em ordem cronológica, cada um com `saldo` acumulado após ele."""
        extrato = copy.deepcopy(self._estado["xp"])
        saldo = 0
        for lancamento in extrato:
            saldo += lancamento["valor"]
            lancamento["saldo"] = saldo
        return extrato

    def _lancar_xp(self, agora, origem, referencia, valor, descricao):
        """Acrescenta um lançamento (valor 0 não é lançado). Devolve o id ou None."""
        if type(valor) is not int:
            raise ValueError("O valor de um lançamento de XP precisa ser inteiro.")
        if valor == 0:
            return None
        lancamento = {
            "id": uuid.uuid4().hex,
            "data": _para_texto(agora),
            "origem": origem,
            "referencia": referencia,
            "descricao": descricao,
            "valor": valor,
        }
        self._estado["xp"].append(lancamento)
        return lancamento["id"]

    def _xp_da_referencia(self, referencia):
        return sum(l["valor"] for l in self._estado["xp"] if l["referencia"] == referencia)

    def _ajustar_xp(self, agora, origem, referencia, alvo, descricao):
        return self._lancar_xp(
            agora, origem, referencia, alvo - self._xp_da_referencia(referencia), descricao
        )

    def _estornar_xp(self, agora, origem, referencia, descricao):
        return self._ajustar_xp(agora, origem, referencia, 0, descricao)

    # ---- Recompensas e Resgate ---------------------------------------
    # Estado: `recompensas` = [{id, nome, custo (int > 0)}] em ordem de
    # cadastro; `resgates` = [{id, recompensa_id, nome, custo, data (ISO)}] em
    # ordem cronológica. O Resgate copia nome e custo do momento, então editar
    # ou apagar a Recompensa não muda o histórico. Cada Resgate lança -custo
    # na referência "resgate:<id do Resgate>". A Recompensa continua disponível.

    def criar_recompensa(self, nome, custo):
        nome, custo = self._validar_recompensa(nome, custo)
        recompensa = {"id": uuid.uuid4().hex, "nome": nome, "custo": custo}
        self._estado["recompensas"].append(recompensa)
        return recompensa["id"]

    def editar_recompensa(self, id_recompensa, nome, custo):
        recompensa = self._recompensa(id_recompensa)
        recompensa["nome"], recompensa["custo"] = self._validar_recompensa(nome, custo)

    def apagar_recompensa(self, id_recompensa):
        recompensa = self._recompensa(id_recompensa)
        self._estado["recompensas"].remove(recompensa)

    def listar_recompensas(self):
        return copy.deepcopy(self._estado["recompensas"])

    def obter_recompensa(self, id_recompensa):
        return copy.deepcopy(self._recompensa(id_recompensa))

    def resgatar(self, id_recompensa, agora):
        """Troca XP do saldo pela Recompensa. Devolve o id do Resgate."""
        recompensa = self._recompensa(id_recompensa)
        saldo = self.saldo_xp()
        if saldo < recompensa["custo"]:
            raise RegraViolada(
                f"Saldo insuficiente: você tem {saldo} XP e "
                f'"{recompensa["nome"]}" custa {recompensa["custo"]} XP.'
            )
        resgate = {
            "id": uuid.uuid4().hex,
            "recompensa_id": recompensa["id"],
            "nome": recompensa["nome"],
            "custo": recompensa["custo"],
            "data": _para_texto(agora),
        }
        self._estado["resgates"].append(resgate)
        self._lancar_xp(
            agora, ORIGEM_RESGATE, f"resgate:{resgate['id']}", -recompensa["custo"],
            f"Resgate: {recompensa['nome']}",
        )
        return resgate["id"]

    def listar_resgates(self):
        """Histórico de Resgates em ordem cronológica."""
        return copy.deepcopy(self._estado["resgates"])

    def _recompensa(self, id_recompensa):
        for recompensa in self._estado["recompensas"]:
            if recompensa["id"] == id_recompensa:
                return recompensa
        raise RegraViolada("Recompensa não encontrada.")

    @staticmethod
    def _validar_recompensa(nome, custo):
        nome = (nome or "").strip() if isinstance(nome, str) or nome is None else ""
        if not nome:
            raise RegraViolada("Dê um nome à Recompensa.")
        if type(custo) is not int or custo <= 0:
            raise RegraViolada("O custo da Recompensa deve ser um número inteiro positivo de XP.")
        return nome, custo

    # ---- Lista de Compras ----------------------------------------------
    # Estado: `compras` = [{id, nome, preco (texto decimal com 2 casas, ex.
    # "12.50", ou None), link (http/https ou None)}] em ordem de cadastro.
    # Isolada do resto: sem total, sem "comprado", sem Tags nem XP.
    # As consultas devolvem `preco` como Decimal.

    def adicionar_item_compra(self, nome, preco=None, link=None):
        item = {"id": uuid.uuid4().hex}
        item.update(self._validar_item_compra(nome, preco, link))
        self._estado["compras"].append(item)
        return item["id"]

    def editar_item_compra(self, id_item, nome, preco=None, link=None):
        item = self._item_compra(id_item)
        item.update(self._validar_item_compra(nome, preco, link))

    def remover_item_compra(self, id_item):
        self._estado["compras"].remove(self._item_compra(id_item))

    def listar_itens_compra(self):
        return [_item_compra_para_consulta(i) for i in self._estado["compras"]]

    def obter_item_compra(self, id_item):
        return _item_compra_para_consulta(self._item_compra(id_item))

    def _item_compra(self, id_item):
        for item in self._estado["compras"]:
            if item["id"] == id_item:
                return item
        raise RegraViolada("Item de compra não encontrado.")

    @staticmethod
    def _validar_item_compra(nome, preco, link):
        nome = nome.strip() if isinstance(nome, str) else ""
        if not nome:
            raise RegraViolada("Dê um nome ao Item de compra.")
        preco = _ler_preco(preco)
        return {
            "nome": nome,
            "preco": None if preco is None else str(preco),
            "link": _ler_link(link),
        }

    # ---- Conquistas ---------------------------------------------------
    # Estado: `conquistas` = [{chave, obtida_em (ISO)}] em ordem de obtenção.
    # `_avaliar_conquistas(agora)` roda ao fim de `processar` e dos comandos
    # que mudam os fatos contados (concluir/desmarcar Tarefa, marcar/desmarcar
    # Presença e Ocorrência). Cada Conquista é concedida uma única vez, com
    # lançamento de XP_CONQUISTA na referência "conquista:<chave>", e nunca é
    # perdida. As condições olham o estado atual (Tarefas + Registros, Eventos,
    # Ocorrências feitas, Semanas fechadas).

    def conquistas(self):
        """As seis Conquistas, na ordem de CONQUISTAS: {chave, nome, descricao,
        xp, obtida (bool), obtida_em (datetime ou None)}."""
        obtidas = {c["chave"]: c["obtida_em"] for c in self._estado["conquistas"]}
        return [
            {
                "chave": chave,
                "nome": nome,
                "descricao": descricao,
                "xp": XP_CONQUISTA,
                "obtida": chave in obtidas,
                "obtida_em": _para_data(obtidas.get(chave)),
            }
            for chave, (nome, descricao) in CONQUISTAS.items()
        ]

    def _avaliar_conquistas(self, agora):
        obtidas = {c["chave"] for c in self._estado["conquistas"]}
        condicoes = {
            "primeiro_passo": lambda: len(self._tarefas_concluidas()) >= 1,
            "sequencia_de_7": lambda: any(
                self._maior_sequencia(a, agora.date()) >= SEQUENCIA_CONQUISTA
                for a in self._estado["atividades"]
            ),
            "semana_perfeita": self._houve_semana_perfeita,
            "encarou_o_dificil": lambda: sum(
                1 for c in self._tarefas_concluidas() if c["dificuldade"] == "Muito difícil"
            ) >= META_MUITO_DIFICIL,
            "pontual": lambda: sum(
                1 for c in self._tarefas_concluidas()
                if c["prazo"] is not None and c["concluida_em"] <= c["prazo"]
            ) >= META_PONTUAL,
            "presente": lambda: sum(
                1 for e in self._estado["eventos"] if e["presente_em"] is not None
            ) >= META_PRESENCAS,
        }
        for chave, (nome, _) in CONQUISTAS.items():
            if chave in obtidas or not condicoes[chave]():
                continue
            self._estado["conquistas"].append({"chave": chave, "obtida_em": _para_texto(agora)})
            self._lancar_xp(
                agora, ORIGEM_CONQUISTA, f"conquista:{chave}", XP_CONQUISTA,
                f"Conquista obtida: {nome}",
            )

    def _tarefas_concluidas(self):
        """Tarefas concluídas existentes e Registros feitos, como
        {dificuldade, prazo, concluida_em} (datas em datetime)."""
        fontes = [t for t in self._estado["tarefas"] if t["concluida_em"] is not None]
        fontes += [r for r in self._estado["registros_conclusao"] if r["feita"]]
        return [
            {
                "dificuldade": f["dificuldade"],
                "prazo": _para_data(f["prazo"]),
                "concluida_em": _para_data(f["concluida_em"]),
            }
            for f in fontes
        ]

    def _maior_sequencia(self, atividade, hoje):
        """Maior quantidade de Ocorrências feitas seguidas, na ordem dos dias previstos.

        "Todos os dias"/"Dias": cada dia previsto é uma Ocorrência; um dia
        previsto anterior a hoje e não feito quebra a sequência (hoje ainda
        não quebra). "N vezes": cada trecho da Semana regido por uma mesma
        versão prevê min(N, dias ativos) Ocorrências; as feitas somam e, se o
        trecho já terminou (último dia antes de hoje) com menos feitas que
        previstas, a sequência quebra depois delas.
        """
        feitas = set(atividade["feitas"])
        maior = atual = 0
        trechos_vistos = set()
        d = date.fromisoformat(atividade["inicio"])
        while d <= hoje:
            versao = self._versao_no_dia(atividade, d)
            if versao is None:
                break  # depois do arquivamento
            if versao["recorrencia"]["modo"] == N_VEZES:
                chave = (inicio_da_semana(d), versao["desde"])
                if chave not in trechos_vistos:
                    trechos_vistos.add(chave)
                    dias = self._dias_do_trecho(atividade, d, versao)
                    previstas = min(versao["recorrencia"]["n"], len(dias))
                    n_feitas = sum(1 for x in dias if x.isoformat() in feitas)
                    atual += n_feitas
                    maior = max(maior, atual)
                    if dias[-1] < hoje and n_feitas < previstas:
                        atual = 0
            elif self._dia_previsto(atividade, d):
                if d.isoformat() in feitas:
                    atual += 1
                    maior = max(maior, atual)
                elif d < hoje:
                    atual = 0
            d += timedelta(days=1)
        return maior

    def _houve_semana_perfeita(self):
        """Se alguma Semana fechada teve 100% em todas as Atividades que lançam
        XP nela (`_resultado_semana` não None: previstas > 0 e não arquivada
        até o sábado), havendo ao menos uma."""
        inicios = [a["inicio"] for a in self._estado["atividades"]]
        if not inicios:
            return False
        domingo = inicio_da_semana(date.fromisoformat(min(inicios)))
        while self._semana_fechada(domingo):
            resultados = [
                r
                for r in (self._resultado_semana(a, domingo) for a in self._estado["atividades"])
                if r is not None
            ]
            if resultados and all(r["feitas"] >= r["previstas"] for r in resultados):
                return True
            domingo += timedelta(days=7)
        return False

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

    # ---- Tags e Gráficos --------------------------------------------
    #
    # Estado: `graficos` = [{id, nome, tipo}] em ordem de criação. A Tag de
    # um Gráfico é o próprio Gráfico: itens e Registros guardam em `tags` os
    # ids dos Gráficos (renomear não toca nos itens; apagar remove o id).
    #
    # Pontos de extensão por tipo:
    # - Barras (Tarefa, Atividade): `_pontos_<tipo>(id_grafico, agora)` devolve
    #   trincas (dia: date, previstas, feitas); a agregação por período é comum.
    #   Registre o método em `_PONTOS_POR_TIPO`.
    # - Contador (Evento): registre em `_CONTADOR_POR_TIPO` um método
    #   `(id_grafico, inicio: date, fim: date) -> int` (issue 12).
    # Tipos ainda sem cálculo saem com `forma = "em_breve"`.

    _PONTOS_POR_TIPO = {TIPO_TAREFA: "_pontos_tarefa", TIPO_ATIVIDADE: "_pontos_atividade"}
    _CONTADOR_POR_TIPO = {TIPO_EVENTO: "_contar_presencas"}

    def criar_grafico(self, nome, tipo):
        """Cria um Gráfico e a sua Tag (mesmo nome, um único tipo). Devolve o id."""
        nome = self._validar_nome_grafico(nome)
        if not isinstance(tipo, str) or tipo not in TIPOS_GRAFICO:
            raise RegraViolada("Escolha um único tipo para o Gráfico: Evento, Tarefa ou Atividade.")
        grafico = {"id": uuid.uuid4().hex, "nome": nome, "tipo": tipo}
        self._estado["graficos"].append(grafico)
        return grafico["id"]

    def renomear_grafico(self, id_grafico, nome):
        grafico = self._grafico(id_grafico)
        grafico["nome"] = self._validar_nome_grafico(nome, ignorar=id_grafico)

    def apagar_grafico(self, id_grafico):
        """Apaga o Gráfico e remove a sua Tag de todos os itens e Registros."""
        grafico = self._grafico(id_grafico)
        self._estado["graficos"].remove(grafico)
        itens = [
            *self._estado["tarefas"],
            *self._estado["atividades"],
            *self._estado["eventos"],
            *self._estado["registros_conclusao"],
        ]
        for item in itens:
            if id_grafico in item.get("tags", []):
                item["tags"] = [t for t in item["tags"] if t != id_grafico]

    def listar_graficos(self, tipo=None):
        """Gráficos (= Tags) em ordem de criação: {id, nome, tipo}; filtra por `tipo`."""
        return [
            dict(g) for g in self._estado["graficos"] if tipo is None or g["tipo"] == tipo
        ]

    def obter_grafico(self, id_grafico):
        return dict(self._grafico(id_grafico))

    def aplicar_tag(self, id_grafico, id_item):
        """Aplica a Tag ao item do tipo do Gráfico (idempotente)."""
        grafico = self._grafico(id_grafico)
        item = self._item_do_tipo(grafico["tipo"], id_item)
        if id_grafico not in item["tags"]:
            item["tags"].append(id_grafico)

    def remover_tag(self, id_grafico, id_item):
        grafico = self._grafico(id_grafico)
        item = self._item_do_tipo(grafico["tipo"], id_item)
        item["tags"] = [t for t in item["tags"] if t != id_grafico]

    def grafico(self, id_grafico, periodo, agora, ano=None, mes=None):
        """Gráfico de uma Tag num período.

        `periodo`: PERIODO_MES (barras por dia de `mes`/`ano`), PERIODO_ANO
        (barras por mês de `ano`) ou PERIODO_TUDO (barras por ano, do primeiro
        registro até o ano de `agora`). `ano`/`mes` ausentes = os de `agora`.

        Devolve {id, nome, tipo, periodo, ano, mes, titulo_periodo, forma,
        barras, total}. `forma` é "barras" (barras = [{rotulo, inicio, fim,
        feitas, previstas, porcentagem}], porcentagem None se previstas = 0),
        "contador" (total = int) ou "em_breve" (tipo ainda sem cálculo).
        """
        g = self._grafico(id_grafico)
        hoje = agora.date()
        ano = hoje.year if ano is None else ano
        mes = hoje.month if mes is None else mes
        if periodo not in PERIODOS:
            raise RegraViolada('Período inválido: escolha "Mês", "Ano" ou "All-Time".')
        if type(ano) is not int or not 1 <= ano <= 9999 or type(mes) is not int or not 1 <= mes <= 12:
            raise RegraViolada("Mês ou ano inválido.")

        resultado = {
            "id": g["id"],
            "nome": g["nome"],
            "tipo": g["tipo"],
            "periodo": periodo,
            "ano": ano,
            "mes": mes,
            "barras": [],
            "total": None,
        }
        pontos = None
        if g["tipo"] in self._PONTOS_POR_TIPO:
            pontos = getattr(self, self._PONTOS_POR_TIPO[g["tipo"]])(id_grafico, agora)

        if periodo == PERIODO_MES:
            resultado["titulo_periodo"] = f"{NOMES_MESES[mes - 1]} de {ano}"
            ultimo = calendar.monthrange(ano, mes)[1]
            faixas = [
                (str(d), date(ano, mes, d), date(ano, mes, d)) for d in range(1, ultimo + 1)
            ]
        elif periodo == PERIODO_ANO:
            resultado["titulo_periodo"] = str(ano)
            faixas = [
                (MESES_CURTOS[m - 1], date(ano, m, 1), date(ano, m, calendar.monthrange(ano, m)[1]))
                for m in range(1, 13)
            ]
        else:
            resultado["titulo_periodo"] = "All-Time"
            primeiro = min((dia.year for dia, _, _ in pontos or []), default=hoje.year)
            primeiro = min(primeiro, hoje.year)
            faixas = [
                (str(a), date(a, 1, 1), date(a, 12, 31)) for a in range(primeiro, hoje.year + 1)
            ]

        if pontos is not None:
            resultado["forma"] = "barras"
            resultado["barras"] = [
                self._barra(rotulo, inicio, fim, pontos) for rotulo, inicio, fim in faixas
            ]
        elif g["tipo"] in self._CONTADOR_POR_TIPO:
            resultado["forma"] = "contador"
            contar = getattr(self, self._CONTADOR_POR_TIPO[g["tipo"]])
            if periodo == PERIODO_TUDO:
                inicio, fim = date.min, date.max  # sem barras: conta tudo
            else:
                inicio, fim = faixas[0][1], faixas[-1][2]
            resultado["total"] = contar(id_grafico, inicio, fim)
        else:
            resultado["forma"] = "em_breve"
        return resultado

    def graficos(self, periodo, agora, ano=None, mes=None):
        """Todos os Gráficos do dashboard (ordem de criação) no mesmo período."""
        return [
            self.grafico(g["id"], periodo, agora, ano=ano, mes=mes)
            for g in self._estado["graficos"]
        ]

    @staticmethod
    def _barra(rotulo, inicio, fim, pontos):
        previstas = feitas = 0
        for dia, p, f in pontos:
            if inicio <= dia <= fim:
                previstas += p
                feitas += f
        porcentagem = int(100 * feitas / previstas + 0.5) if previstas else None
        return {
            "rotulo": rotulo,
            "inicio": inicio,
            "fim": fim,
            "feitas": feitas,
            "previstas": previstas,
            "porcentagem": porcentagem,
        }

    def _pontos_tarefa(self, id_grafico, agora):
        """(dia, previstas, feitas) de Tarefas existentes e Registros com a Tag.

        Com prazo: prevista no dia do prazo, feita se concluída. Sem prazo:
        só conta se concluída (prevista e feita no dia da conclusão). Tarefas
        apagadas manualmente sem conclusão não deixam Registro, logo não contam.
        """
        pontos = []
        for item in [*self._estado["tarefas"], *self._estado["registros_conclusao"]]:
            if id_grafico not in item.get("tags", []):
                continue
            prazo = _para_data(item["prazo"])
            concluida_em = _para_data(item["concluida_em"])
            feita = concluida_em is not None
            if prazo is not None:
                pontos.append((prazo.date(), 1, int(feita)))
            elif feita:
                pontos.append((concluida_em.date(), 1, 1))
        return pontos

    def _pontos_atividade(self, id_grafico, agora):
        """(dia, previstas, feitas) das Atividades com a Tag.

        Vai do início de cada Atividade até o sábado da Semana de `agora`
        (Semanas futuras não contam) ou até o dia do arquivamento, seguindo a
        versão da Recorrência vigente em cada dia. "Todos os dias" e "Dias":
        uma prevista por dia previsto. "N vezes": em cada trecho da Semana
        regido por uma mesma versão, as min(N, dias ativos) previstas vão para
        os dias encaixados no Planejamento (encaixes válidos, até esse limite)
        e o restante para o sábado (fechamento) da Semana. Feitas contam no
        dia em que a Ocorrência foi feita.
        """
        limite = inicio_da_semana(agora.date()) + timedelta(days=6)
        pontos = []
        for atividade in self._estado["atividades"]:
            if id_grafico not in atividade["tags"]:
                continue
            previstas = {}  # date -> quantidade
            trechos = {}  # (domingo, desde) -> [N, dias ativos, dias encaixados]
            dia = date.fromisoformat(atividade["inicio"])
            while dia <= limite:
                versao = self._versao_no_dia(atividade, dia)
                if versao is None:
                    break  # depois do arquivamento
                if versao["recorrencia"]["modo"] == N_VEZES:
                    chave = (inicio_da_semana(dia), versao["desde"])
                    trecho = trechos.setdefault(chave, [versao["recorrencia"]["n"], 0, []])
                    trecho[1] += 1
                    if self._hora_encaixada(atividade, dia) is not None:
                        trecho[2].append(dia)
                elif self._dia_previsto(atividade, dia):
                    previstas[dia] = previstas.get(dia, 0) + 1
                dia += timedelta(days=1)
            for (domingo, _), (n, ativos, encaixados) in trechos.items():
                total = min(n, ativos)
                for d in encaixados[:total]:
                    previstas[d] = previstas.get(d, 0) + 1
                resto = total - min(total, len(encaixados))
                if resto:
                    sabado = domingo + timedelta(days=6)
                    previstas[sabado] = previstas.get(sabado, 0) + resto
            feitas = {
                d
                for d in map(date.fromisoformat, atividade["feitas"])
                if self._dia_previsto(atividade, d)
            }
            for d in sorted(set(previstas) | feitas):
                pontos.append((d, previstas.get(d, 0), int(d in feitas)))
        return pontos

    def _contar_presencas(self, id_grafico, inicio, fim):
        """Presenças em Eventos com a Tag cujo início (dia) está em [inicio, fim]."""
        return sum(
            1
            for evento in self._estado["eventos"]
            if id_grafico in evento["tags"]
            and evento["presente_em"] is not None
            and inicio <= _para_data(evento["inicio"]).date() <= fim
        )

    def _grafico(self, id_grafico):
        for grafico in self._estado["graficos"]:
            if grafico["id"] == id_grafico:
                return grafico
        raise RegraViolada("Gráfico não encontrado.")

    def _item_do_tipo(self, tipo, id_item):
        for item in self._estado[COLECAO_POR_TIPO[tipo]]:
            if item["id"] == id_item:
                return item
        raise RegraViolada(
            f"A Tag só pode ser aplicada a {PLURAL_TIPO[tipo]}: item não encontrado."
        )

    def _validar_nome_grafico(self, nome, ignorar=None):
        nome = (nome or "").strip()
        if not nome:
            raise RegraViolada("Dê um nome ao Gráfico.")
        for g in self._estado["graficos"]:
            if g["id"] != ignorar and g["nome"].casefold() == nome.casefold():
                raise RegraViolada(f'Já existe um Gráfico chamado "{g["nome"]}".')
        return nome

    def _validar_tags(self, tipo, ids):
        """Lista de ids de Gráficos do `tipo`, sem repetição (ordem preservada)."""
        resultado = []
        for id_grafico in ids or []:
            grafico = self._grafico(id_grafico)
            if grafico["tipo"] != tipo:
                raise RegraViolada(
                    f'A Tag "{grafico["nome"]}" é do tipo {TIPOS_GRAFICO[grafico["tipo"]]}: '
                    f"só pode ser aplicada a {PLURAL_TIPO[grafico['tipo']]}."
                )
            if id_grafico not in resultado:
                resultado.append(id_grafico)
        return resultado

    def _nomes_das_tags(self, ids):
        nomes = {g["id"]: g["nome"] for g in self._estado["graficos"]}
        return [nomes[i] for i in ids if i in nomes]


# ---- Lista de Compras (funções de módulo) -----------------------------

MENSAGEM_PRECO = (
    "O preço deve ser um valor em reais maior ou igual a zero, "
    "com no máximo 2 casas decimais (ex.: 12,90)."
)
CENTAVO = Decimal("0.01")


def _ler_preco(preco):
    """None/texto vazio -> None; Decimal, int ou texto (vírgula ou ponto) ->
    Decimal com 2 casas. Recusa negativo, mais de 2 casas, float e bool."""
    if preco is None:
        return None
    if isinstance(preco, bool) or not isinstance(preco, (Decimal, int, str)):
        raise RegraViolada(MENSAGEM_PRECO)
    if isinstance(preco, str):
        texto = preco.strip()
        if not texto:
            return None
        if texto.count(",") + texto.count(".") > 1:
            raise RegraViolada(MENSAGEM_PRECO)
        try:
            preco = Decimal(texto.replace(",", "."))
        except InvalidOperation:
            raise RegraViolada(MENSAGEM_PRECO)
    preco = Decimal(preco)
    if not preco.is_finite() or preco < 0 or preco != preco.quantize(CENTAVO):
        raise RegraViolada(MENSAGEM_PRECO)
    return preco.quantize(CENTAVO)


def _ler_link(link):
    """None/texto vazio -> None; senão exige URL http/https com endereço."""
    if link is None:
        return None
    texto = link.strip() if isinstance(link, str) else None
    if texto == "":
        return None
    partes = urlsplit(texto) if texto else None
    if not partes or partes.scheme.lower() not in ("http", "https") or not partes.netloc:
        raise RegraViolada("O link deve começar com http:// ou https:// e ter um endereço.")
    return texto


def _item_compra_para_consulta(item):
    resultado = copy.deepcopy(item)
    if resultado["preco"] is not None:
        resultado["preco"] = Decimal(resultado["preco"])
    return resultado
