from datetime import date, datetime, time, timedelta

import pytest

from organizador import (
    DIAS,
    N_VEZES,
    ORIGEM_ATIVIDADE,
    TODOS_OS_DIAS,
    Organizador,
    xp_semanal,
)

# 2026-03-01 é domingo; a Semana vai de 01/03 a 07/03 e fecha em 08/03 00:00.
DOMINGO = datetime(2026, 3, 1, 9, 0)
DIA = timedelta(days=1)
TODOS = {"modo": TODOS_OS_DIAS}


@pytest.fixture(autouse=True)
def sem_conquistas(monkeypatch):
    """Isola o XP desta fatia do bônus das Conquistas (issue 15, ver test_conquistas.py)."""
    monkeypatch.setattr(Organizador, "_avaliar_conquistas", lambda self, agora: None)


def dia(n):
    """Dia `n` de março de 2026."""
    return date(2026, 3, n)


def em(n, h=12, m=0):
    return datetime(2026, 3, n, h, m)


def lancamentos_atividade(org):
    return [l for l in org.extrato_xp() if l["origem"] == ORIGEM_ATIVIDADE]


def marcar(org, id_, dias, agora):
    for n in dias:
        org.marcar_ocorrencia(id_, dia(n), agora)


# ---- Arredondamento -------------------------------------------------


@pytest.mark.parametrize(
    "feitas, previstas, xp",
    [
        (1, 8, 13),  # 12,5 -> 13 (round do Python daria 12)
        (5, 8, 63),  # 62,5 -> 63 (round do Python daria 62)
        (3, 8, 38),  # 37,5 -> 38
        (3, 7, 43),
        (1, 3, 33),
        (2, 3, 67),
        (7, 7, 100),
        (0, 7, 0),
    ],
)
def test_xp_semanal_arredonda_meia_unidade_para_cima(feitas, previstas, xp):
    assert xp_semanal(feitas, previstas) == xp


def test_xp_semanal_com_previstas_zero_e_zero():
    assert xp_semanal(0, 0) == 0


# ---- Fechamento -----------------------------------------------------


def test_fechamento_lanca_xp_da_semana_ao_fim_do_sabado():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    marcar(org, id_, [1, 2, 3], em(7))

    org.processar(em(7, 23, 59))
    assert lancamentos_atividade(org) == []

    org.processar(datetime(2026, 3, 8, 0, 0))
    [lancamento] = lancamentos_atividade(org)
    assert lancamento["valor"] == 43  # 100 × 3 ÷ 7 = 42,86
    assert lancamento["referencia"] == f"atividade:{id_}:2026-03-01"
    assert "Ler" in lancamento["descricao"]
    assert org.saldo_xp() == 43


def test_fechamento_e_idempotente():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    marcar(org, id_, [1, 2, 3, 4, 5, 6, 7], em(7))
    org.processar(em(8))
    org.processar(em(8, 13))
    org.processar(em(9))
    org.processar(em(15, 1))  # fecha a Semana seguinte (0 feitas -> 0 XP)
    assert [l["valor"] for l in lancamentos_atividade(org)] == [100]
    assert org.saldo_xp() == 100


def test_app_fechado_por_varias_semanas_fecha_cada_uma_uma_vez():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", {"modo": N_VEZES, "n": 2}, DOMINGO)
    marcar(org, id_, [2], em(7))  # Semana 01/03: 1 de 2
    marcar(org, id_, [9, 10], em(14))  # Semana 08/03: 2 de 2 (sem processar no meio)
    org.processar(em(22, 10))  # fecha 01/03, 08/03 e 15/03
    por_ref = {l["referencia"]: l["valor"] for l in lancamentos_atividade(org)}
    assert por_ref == {
        f"atividade:{id_}:2026-03-01": 50,
        f"atividade:{id_}:2026-03-08": 100,
    }
    org.processar(em(22, 11))
    assert len(lancamentos_atividade(org)) == 2
    assert org.saldo_xp() == 150


def test_primeiro_processamento_fecha_semanas_desde_o_inicio():
    org = Organizador()  # ultimo_processamento é None
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    marcar(org, id_, [1, 2, 3, 4, 5, 6, 7], em(7))
    assert org.ultimo_processamento() is None
    org.processar(em(9))
    assert [l["valor"] for l in lancamentos_atividade(org)] == [100]


def test_semana_em_andamento_nao_lanca():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    marcar(org, id_, [1, 2], em(3))
    org.processar(em(3))
    assert lancamentos_atividade(org) == []


def test_semana_da_criacao_usa_previstas_parciais():
    org = Organizador()
    quinta = em(5, 8)
    org.processar(quinta)
    id_ = org.criar_atividade("Ler", TODOS, quinta)  # qui, sex, sáb = 3 previstas
    marcar(org, id_, [5, 6], em(7))
    org.processar(em(8))
    assert [l["valor"] for l in lancamentos_atividade(org)] == [67]


def test_cada_atividade_lanca_o_seu():
    org = Organizador()
    org.processar(DOMINGO)
    a = org.criar_atividade("Ler", TODOS, DOMINGO)
    b = org.criar_atividade("Correr", {"modo": DIAS, "dias": [1, 3]}, DOMINGO)  # seg e qua
    marcar(org, a, [1], em(7))
    marcar(org, b, [2, 4], em(7))
    org.processar(em(8))
    por_ref = {l["referencia"]: l["valor"] for l in lancamentos_atividade(org)}
    assert por_ref == {
        f"atividade:{a}:2026-03-01": 14,
        f"atividade:{b}:2026-03-01": 100,
    }


# ---- Arquivadas e previstas = 0 ------------------------------------


def test_atividade_arquivada_na_semana_nao_lanca():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    marcar(org, id_, [1, 2, 3], em(3))
    org.arquivar_atividade(id_, em(3))
    org.processar(em(8))
    assert lancamentos_atividade(org) == []


def test_atividade_arquivada_depois_mantem_semanas_ja_fechadas_e_nao_lanca_mais():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    marcar(org, id_, [1, 2, 3, 4, 5, 6, 7], em(7))
    org.processar(em(8))
    marcar(org, id_, [8, 9], em(9))
    org.arquivar_atividade(id_, em(9))
    org.processar(em(22))
    assert [l["valor"] for l in lancamentos_atividade(org)] == [100]


def test_arquivada_sem_processar_antes_ainda_fecha_semanas_anteriores_ao_arquivamento():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    marcar(org, id_, [1, 2, 3, 4, 5, 6, 7], em(7))
    org.arquivar_atividade(id_, em(10))  # app sem processar desde domingo 01/03
    org.processar(em(16))
    assert [l["valor"] for l in lancamentos_atividade(org)] == [100]


def test_previstas_zero_nao_lanca():
    org = Organizador()
    terca = em(3, 8)
    org.processar(terca)
    # Só segunda: na Semana da criação (a partir de terça) não há dia previsto.
    id_ = org.criar_atividade("Ler", {"modo": DIAS, "dias": [1]}, terca)
    org.processar(em(8))
    assert lancamentos_atividade(org) == []
    marcar(org, id_, [9], em(9))
    org.processar(em(15))
    assert [l["valor"] for l in lancamentos_atividade(org)] == [100]


# ---- Recálculo de Semana fechada ------------------------------------


def test_marcar_em_semana_fechada_ajusta_o_lancamento():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    marcar(org, id_, [1, 2, 3], em(7))
    org.processar(em(8))
    assert org.saldo_xp() == 43

    org.marcar_ocorrencia(id_, dia(7), em(9))  # 4 de 7 = 57,14
    assert [l["valor"] for l in lancamentos_atividade(org)] == [43, 14]
    assert org.saldo_xp() == 57
    ajuste = lancamentos_atividade(org)[-1]
    assert ajuste["referencia"] == f"atividade:{id_}:2026-03-01"
    assert ajuste["data"] == em(9).isoformat()


def test_desmarcar_em_semana_fechada_ajusta_o_lancamento():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    marcar(org, id_, [1, 2, 3, 4, 5, 6, 7], em(7))
    org.processar(em(8))
    org.desmarcar_ocorrencia(id_, dia(7), em(10))  # 6 de 7 = 85,7
    assert [l["valor"] for l in lancamentos_atividade(org)] == [100, -14]
    assert org.saldo_xp() == 86
    org.marcar_ocorrencia(id_, dia(7), em(10))
    assert org.saldo_xp() == 100


def test_marcar_na_semana_aberta_nao_mexe_no_xp():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    org.processar(em(8))
    org.marcar_ocorrencia(id_, dia(9), em(9))
    org.desmarcar_ocorrencia(id_, dia(9), em(9))
    org.marcar_ocorrencia(id_, dia(9), em(9))
    assert lancamentos_atividade(org) == []


def test_marcar_semana_encerrada_ainda_nao_processada_nao_lanca_e_processar_fecha():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    # Sem `processar` depois do fim da Semana: ela ainda não foi fechada.
    org.marcar_ocorrencia(id_, dia(7), em(9))
    assert lancamentos_atividade(org) == []
    org.processar(em(9))
    assert [l["valor"] for l in lancamentos_atividade(org)] == [14]


def test_recalculo_seguido_de_novo_processar_nao_duplica():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    org.processar(em(8))  # 0 feitas -> 0 XP, nada lançado
    assert lancamentos_atividade(org) == []
    org.marcar_ocorrencia(id_, dia(7), em(9))
    assert org.saldo_xp() == 14
    org.processar(em(15))
    assert org.saldo_xp() == 14


def test_estado_persistido_e_recarregado_nao_refecha_semana():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO)
    marcar(org, id_, [1], em(7))
    org.processar(em(8))
    org2 = Organizador(org.estado)
    org2.processar(em(8, 18))
    assert [l["valor"] for l in lancamentos_atividade(org2)] == [14]


def test_horario_fixo_nao_atrapalha():
    org = Organizador()
    org.processar(DOMINGO)
    id_ = org.criar_atividade("Ler", TODOS, DOMINGO, horario=time(7, 0))
    marcar(org, id_, [1, 2, 3, 4, 5, 6, 7], em(7))
    org.processar(em(8))
    assert org.saldo_xp() == 100
