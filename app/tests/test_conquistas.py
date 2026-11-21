from datetime import date, datetime, timedelta

from organizador import (
    CONQUISTAS,
    DIAS,
    N_VEZES,
    ORIGEM_CONQUISTA,
    TODOS_OS_DIAS,
    XP_CONQUISTA,
    Organizador,
)
from repositorio import RepositorioJSON

# 2026-03-01 é domingo.
DIA = timedelta(days=1)
TODOS = {"modo": TODOS_OS_DIAS}


def dia(n):
    return date(2026, 3, n)


def em(n, h=12, m=0):
    return datetime(2026, 3, n, h, m)


def obtidas(org):
    return {c["chave"]: c for c in org.conquistas() if c["obtida"]}


def lancamentos_conquista(org):
    return [l for l in org.extrato_xp() if l["origem"] == ORIGEM_CONQUISTA]


def concluir_tarefas(org, quantidade, dificuldade="Fácil", prazo=None, agora=None):
    agora = agora or em(2)
    for i in range(quantidade):
        id_ = org.criar_tarefa(f"T{i}", dificuldade, prazo=prazo)
        org.concluir_tarefa(id_, agora)


# ---- Consulta --------------------------------------------------------


def test_lista_as_seis_conquistas_bloqueadas_no_inicio():
    org = Organizador()
    lista = org.conquistas()
    assert [c["chave"] for c in lista] == list(CONQUISTAS)
    assert [c["nome"] for c in lista] == [
        "Primeiro passo",
        "Sequência de 7",
        "Semana perfeita",
        "Encarou o difícil",
        "Pontual",
        "Presente",
    ]
    assert all(not c["obtida"] and c["obtida_em"] is None for c in lista)
    assert all(c["descricao"] for c in lista)
    assert all(c["xp"] == XP_CONQUISTA == 20 for c in lista)


# ---- Primeiro passo e unicidade ----------------------------------------


def test_primeiro_passo_ao_concluir_a_primeira_tarefa():
    org = Organizador()
    id_ = org.criar_tarefa("Lavar louça", "Fácil")
    org.concluir_tarefa(id_, em(2, 10))
    conquista = obtidas(org)["primeiro_passo"]
    assert conquista["obtida_em"] == em(2, 10)
    [lancamento] = lancamentos_conquista(org)
    assert lancamento["valor"] == 20
    assert lancamento["referencia"] == "conquista:primeiro_passo"
    assert "Primeiro passo" in lancamento["descricao"]
    assert org.saldo_xp() == 20 + 20


def test_conquista_e_concedida_uma_unica_vez():
    org = Organizador()
    concluir_tarefas(org, 3)
    org.processar(em(3))
    org.processar(em(4))
    assert len(lancamentos_conquista(org)) == 1


def test_conquista_nao_e_perdida_ao_desmarcar_o_fato():
    org = Organizador()
    id_ = org.criar_tarefa("Lavar louça", "Fácil")
    org.concluir_tarefa(id_, em(2))
    org.desmarcar_tarefa(id_, em(2, 13))
    org.processar(em(2, 14))
    assert "primeiro_passo" in obtidas(org)
    assert org.saldo_xp() == 20  # XP da Tarefa estornado; o da Conquista fica
    org.concluir_tarefa(id_, em(2, 15))
    assert len(lancamentos_conquista(org)) == 1


def test_estado_antigo_sem_conquistas_e_avaliado_no_processar():
    org = Organizador()
    id_ = org.criar_tarefa("Lavar louça", "Fácil")
    org.concluir_tarefa(id_, em(2))
    estado = org.estado
    del estado["conquistas"]
    estado["xp"] = [l for l in estado["xp"] if l["origem"] != ORIGEM_CONQUISTA]
    org = Organizador(estado)
    assert not obtidas(org)
    org.processar(em(3))
    assert obtidas(org)["primeiro_passo"]["obtida_em"] == em(3)


def test_conquistas_sobrevivem_a_persistencia(tmp_path):
    org = Organizador()
    concluir_tarefas(org, 1)
    repo = RepositorioJSON(tmp_path / "dados.json")
    repo.salvar(org.estado)
    org2 = Organizador(repo.carregar())
    assert obtidas(org2)["primeiro_passo"]["obtida_em"] == em(2)


# ---- Encarou o difícil ----------------------------------------------


def test_encarou_o_dificil_com_dez_muito_dificeis():
    org = Organizador()
    concluir_tarefas(org, 9, "Muito difícil")
    concluir_tarefas(org, 5, "Difícil")
    assert "encarou_o_dificil" not in obtidas(org)
    concluir_tarefas(org, 1, "Muito difícil")
    assert "encarou_o_dificil" in obtidas(org)


def test_encarou_o_dificil_conta_registros_de_tarefas_ja_apagadas():
    org = Organizador()
    concluir_tarefas(org, 9, "Muito difícil", agora=em(1))
    org.processar(em(9))  # as concluídas há 7 dias viram Registros
    assert org.listar_tarefas() == []
    concluir_tarefas(org, 1, "Muito difícil", agora=em(9))
    assert "encarou_o_dificil" in obtidas(org)


# ---- Pontual ----------------------------------------------------------


def test_pontual_com_vinte_concluidas_ate_o_prazo():
    org = Organizador()
    concluir_tarefas(org, 19, prazo=em(5), agora=em(5))  # no próprio prazo conta
    concluir_tarefas(org, 5, prazo=em(5), agora=em(6))  # atrasadas não contam
    concluir_tarefas(org, 5, prazo=None, agora=em(6))  # sem prazo não contam
    assert "pontual" not in obtidas(org)
    concluir_tarefas(org, 1, prazo=em(10), agora=em(6))
    assert obtidas(org)["pontual"]["obtida_em"] == em(6)


# ---- Presente ---------------------------------------------------------


def test_presente_com_dez_presencas():
    org = Organizador()
    ids = [org.criar_evento(f"E{i}", em(2, 10), em(2, 11)) for i in range(10)]
    for id_ in ids[:9]:
        org.marcar_presenca(id_, em(2, 12))
    assert "presente" not in obtidas(org)
    org.desmarcar_presenca(ids[0], em(2, 12))
    org.marcar_presenca(ids[9], em(2, 12))
    assert "presente" not in obtidas(org)  # só 9 marcadas agora
    org.marcar_presenca(ids[0], em(2, 13))
    assert obtidas(org)["presente"]["obtida_em"] == em(2, 13)
    org.desmarcar_presenca(ids[0], em(2, 14))
    assert "presente" in obtidas(org)


# ---- Sequência de 7 -----------------------------------------------------


def test_sequencia_de_7_em_todos_os_dias():
    org = Organizador()
    id_ = org.criar_atividade("Ler", TODOS, em(1, 8))
    for n in range(1, 7):
        org.marcar_ocorrencia(id_, dia(n), em(n, 20))
    assert "sequencia_de_7" not in obtidas(org)
    org.marcar_ocorrencia(id_, dia(7), em(7, 20))
    assert obtidas(org)["sequencia_de_7"]["obtida_em"] == em(7, 20)


def test_sequencia_de_7_quebra_com_dia_previsto_nao_feito():
    org = Organizador()
    id_ = org.criar_atividade("Ler", TODOS, em(1, 8))
    for n in [1, 2, 3, 5, 6, 7, 8]:
        org.marcar_ocorrencia(id_, dia(n), em(8, 20))
    assert "sequencia_de_7" not in obtidas(org)
    org.marcar_ocorrencia(id_, dia(4), em(8, 21))  # completa o buraco
    assert "sequencia_de_7" in obtidas(org)


def test_sequencia_de_7_ignora_dias_nao_previstos_em_dias():
    org = Organizador()
    # seg, qua e sex
    id_ = org.criar_atividade("Academia", {"modo": DIAS, "dias": [1, 3, 5]}, em(1, 8))
    feitos = [2, 4, 6, 9, 11, 13, 16]  # 7 dias previstos seguidos (seg/qua/sex)
    for n in feitos:
        org.marcar_ocorrencia(id_, dia(n), em(n, 20))
    assert obtidas(org)["sequencia_de_7"]["obtida_em"] == em(16, 20)


def test_sequencia_de_7_nao_quebra_por_hoje_ainda_nao_feito():
    org = Organizador()
    id_ = org.criar_atividade("Ler", TODOS, em(1, 8))
    for n in range(1, 7):
        org.marcar_ocorrencia(id_, dia(n), em(7, 8))
    # Hoje (dia 7) ainda não feito: a sequência continua aberta.
    org.marcar_ocorrencia(id_, dia(7), em(7, 22))
    assert "sequencia_de_7" in obtidas(org)


def test_sequencia_de_7_em_n_vezes_atravessa_semanas_completas():
    org = Organizador()
    id_ = org.criar_atividade("Correr", {"modo": N_VEZES, "n": 3}, em(1, 8))
    for n in [2, 4, 6]:  # Semana 1: 3/3
        org.marcar_ocorrencia(id_, dia(n), em(n, 20))
    for n in [9, 11, 13]:  # Semana 2: 3/3
        org.marcar_ocorrencia(id_, dia(n), em(n, 20))
    assert "sequencia_de_7" not in obtidas(org)
    org.marcar_ocorrencia(id_, dia(16), em(16, 20))  # 7ª seguida
    assert obtidas(org)["sequencia_de_7"]["obtida_em"] == em(16, 20)


def test_sequencia_de_7_em_n_vezes_quebra_com_semana_incompleta():
    org = Organizador()
    id_ = org.criar_atividade("Correr", {"modo": N_VEZES, "n": 3}, em(1, 8))
    for n in [2, 4, 6]:  # Semana 1: 3/3
        org.marcar_ocorrencia(id_, dia(n), em(n, 20))
    for n in [9, 11]:  # Semana 2: 2/3 -> quebra ao fim da Semana
        org.marcar_ocorrencia(id_, dia(n), em(n, 20))
    for n in [15, 16]:  # Semana 3
        org.marcar_ocorrencia(id_, dia(n), em(n, 20))
    assert "sequencia_de_7" not in obtidas(org)


def test_sequencia_de_7_e_por_atividade():
    org = Organizador()
    a = org.criar_atividade("Ler", TODOS, em(1, 8))
    b = org.criar_atividade("Meditar", TODOS, em(1, 8))
    for n in range(1, 8):
        org.marcar_ocorrencia(a if n % 2 else b, dia(n), em(n, 20))
    assert "sequencia_de_7" not in obtidas(org)


# ---- Semana perfeita ------------------------------------------------------


def test_semana_perfeita_ao_fechar_semana_com_tudo_feito():
    org = Organizador()
    a = org.criar_atividade("Ler", TODOS, em(1, 8))
    b = org.criar_atividade("Academia", {"modo": DIAS, "dias": [1, 3]}, em(1, 8))
    for n in range(1, 8):
        org.marcar_ocorrencia(a, dia(n), em(n, 20))
    for n in [2, 4]:
        org.marcar_ocorrencia(b, dia(n), em(n, 20))
    org.processar(em(7, 23))
    assert "semana_perfeita" not in obtidas(org)  # Semana ainda aberta
    org.processar(datetime(2026, 3, 8, 0, 0))
    assert obtidas(org)["semana_perfeita"]["obtida_em"] == datetime(2026, 3, 8, 0, 0)


def test_semana_perfeita_exige_todas_as_atividades():
    org = Organizador()
    a = org.criar_atividade("Ler", TODOS, em(1, 8))
    b = org.criar_atividade("Academia", {"modo": DIAS, "dias": [1, 3]}, em(1, 8))
    for n in range(1, 8):
        org.marcar_ocorrencia(a, dia(n), em(n, 20))
    org.marcar_ocorrencia(b, dia(2), em(2, 20))
    org.processar(em(8))
    assert "semana_perfeita" not in obtidas(org)


def test_semana_perfeita_ao_completar_semana_ja_fechada():
    org = Organizador()
    a = org.criar_atividade("Ler", TODOS, em(1, 8))
    for n in range(1, 7):
        org.marcar_ocorrencia(a, dia(n), em(n, 20))
    org.processar(em(8))
    assert "semana_perfeita" not in obtidas(org)
    org.marcar_ocorrencia(a, dia(7), em(9))  # recálculo da Semana fechada
    assert obtidas(org)["semana_perfeita"]["obtida_em"] == em(9)


def test_semana_perfeita_ignora_atividade_sem_previstas_e_exige_alguma():
    org = Organizador()
    org.processar(em(1))
    org.processar(em(15))
    assert "semana_perfeita" not in obtidas(org)  # nenhuma Atividade
    # Atividade "Dias" só no sábado criada na terça: Semana 1 tem 1 prevista.
    a = org.criar_atividade("Feira", {"modo": DIAS, "dias": [6]}, em(17, 8))
    b = org.criar_atividade("Ler", TODOS, em(17, 8))
    for n in range(17, 22):
        org.marcar_ocorrencia(b, dia(n), em(n, 20))
    org.marcar_ocorrencia(a, dia(21), em(21, 20))
    org.processar(em(22))
    assert "semana_perfeita" in obtidas(org)


def test_semana_perfeita_ignora_atividade_arquivada_na_semana():
    org = Organizador()
    a = org.criar_atividade("Ler", TODOS, em(1, 8))
    b = org.criar_atividade("Velha", TODOS, em(1, 8))
    for n in range(1, 8):
        org.marcar_ocorrencia(a, dia(n), em(n, 20))
    org.arquivar_atividade(b, em(3))
    org.processar(em(8))
    assert "semana_perfeita" in obtidas(org)


# ---- Várias de uma vez -------------------------------------------------------


def test_varias_conquistas_no_mesmo_comando_lancam_20_cada():
    org = Organizador()
    concluir_tarefas(org, 9, "Muito difícil", prazo=em(5), agora=em(2))
    concluir_tarefas(org, 10, "Fácil", prazo=em(5), agora=em(2))
    antes = len(lancamentos_conquista(org))
    id_ = org.criar_tarefa("Última", "Muito difícil", prazo=em(5))
    org.concluir_tarefa(id_, em(3))
    assert {"primeiro_passo", "encarou_o_dificil", "pontual"} <= set(obtidas(org))
    assert len(lancamentos_conquista(org)) == antes + 2
    assert all(l["valor"] == 20 for l in lancamentos_conquista(org))


# ---- Web: tela Recompensas ----------------------------------------------


def test_tela_recompensas_mostra_obtidas_com_data_e_bloqueadas(tmp_path):
    from app import create_app

    caminho = tmp_path / "dados.json"
    org = Organizador()
    concluir_tarefas(org, 1, agora=datetime(2026, 3, 2, 10, 30))
    RepositorioJSON(caminho).salvar(org.estado)
    html = create_app(caminho).test_client().get("/recompensas").get_data(as_text=True)
    assert "Conquistas" in html
    assert 'class="conquista obtida"' in html
    assert html.count('class="conquista bloqueada"') == 5
    assert "Primeiro passo" in html and "02/03/2026" in html
    assert "Semana perfeita" in html and "Bloqueada" in html
