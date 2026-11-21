from datetime import datetime, timedelta

import pytest

from organizador import Organizador, RegraViolada

PRAZO = datetime(2026, 3, 10, 18, 0)
UM_MES_DEPOIS = datetime(2026, 4, 10, 18, 0)  # prazo + 1 mês
MINUTO = timedelta(minutes=1)


def org_com_tarefa(prazo=PRAZO, dificuldade="Média"):
    org = Organizador()
    id_ = org.criar_tarefa("Relatório", dificuldade, "Desc", prazo=prazo)
    return org, id_


def tarefa(org, id_, agora=None):
    return next(t for t in org.listar_tarefas(agora) if t["id"] == id_)


def ids(org):
    return [t["id"] for t in org.listar_tarefas()]


# ---- Prazo ----------------------------------------------------------


def test_prazo_e_opcional():
    org = Organizador()
    id_ = org.criar_tarefa("Sem prazo", "Fácil")
    assert tarefa(org, id_)["prazo"] is None


def test_prazo_fica_guardado():
    org, id_ = org_com_tarefa()
    assert datetime.fromisoformat(tarefa(org, id_)["prazo"]) == PRAZO


def test_tarefa_nova_nao_esta_concluida():
    org, id_ = org_com_tarefa()
    t = tarefa(org, id_)
    assert t["concluida_em"] is None
    assert t["concluida"] is False


# ---- Concluir -------------------------------------------------------


def test_concluir_guarda_data_e_hora_da_conclusao():
    org, id_ = org_com_tarefa()
    agora = datetime(2026, 3, 5, 9, 30)
    org.concluir_tarefa(id_, agora)
    t = tarefa(org, id_)
    assert t["concluida"] is True
    assert datetime.fromisoformat(t["concluida_em"]) == agora


def test_concluir_tarefa_sem_prazo():
    org, id_ = org_com_tarefa(prazo=None)
    org.concluir_tarefa(id_, datetime(2030, 1, 1))
    assert tarefa(org, id_)["concluida"] is True


def test_concluir_duas_vezes_e_recusado():
    org, id_ = org_com_tarefa()
    org.concluir_tarefa(id_, PRAZO)
    with pytest.raises(RegraViolada):
        org.concluir_tarefa(id_, PRAZO)


def test_concluir_tarefa_inexistente_e_recusado():
    with pytest.raises(RegraViolada):
        Organizador().concluir_tarefa("nao-existe", PRAZO)


def test_concluir_tarefa_atrasada_exatamente_em_prazo_mais_um_mes():
    org, id_ = org_com_tarefa()
    org.concluir_tarefa(id_, UM_MES_DEPOIS)
    assert tarefa(org, id_)["concluida"] is True


def test_concluir_depois_de_prazo_mais_um_mes_e_recusado():
    org, id_ = org_com_tarefa()
    with pytest.raises(RegraViolada) as erro:
        org.concluir_tarefa(id_, UM_MES_DEPOIS + MINUTO)
    assert "mês" in str(erro.value)
    assert tarefa(org, id_)["concluida"] is False


def test_um_mes_respeita_fim_de_mes():
    # 31/01 + 1 mês = 28/02 (2026 não é bissexto)
    org, id_ = org_com_tarefa(prazo=datetime(2026, 1, 31, 12, 0))
    with pytest.raises(RegraViolada):
        org.concluir_tarefa(id_, datetime(2026, 2, 28, 12, 1))
    org.concluir_tarefa(id_, datetime(2026, 2, 28, 12, 0))


# ---- Tarefa atrasada ------------------------------------------------


def test_nao_atrasada_exatamente_no_prazo():
    org, id_ = org_com_tarefa()
    assert tarefa(org, id_, PRAZO)["atrasada"] is False


def test_atrasada_depois_do_prazo():
    org, id_ = org_com_tarefa()
    assert tarefa(org, id_, PRAZO + MINUTO)["atrasada"] is True


def test_concluida_nao_e_atrasada():
    org, id_ = org_com_tarefa()
    org.concluir_tarefa(id_, PRAZO + MINUTO)
    assert tarefa(org, id_, PRAZO + timedelta(days=2))["atrasada"] is False


def test_sem_prazo_nunca_e_atrasada():
    org, id_ = org_com_tarefa(prazo=None)
    assert tarefa(org, id_, datetime(2099, 1, 1))["atrasada"] is False


# ---- Desmarcar ------------------------------------------------------


def test_desmarcar_exatamente_no_prazo_e_permitido():
    org, id_ = org_com_tarefa()
    org.concluir_tarefa(id_, PRAZO - timedelta(days=1))
    org.desmarcar_tarefa(id_, PRAZO)
    t = tarefa(org, id_)
    assert t["concluida"] is False
    assert t["concluida_em"] is None


def test_desmarcar_depois_do_prazo_e_recusado_com_mensagem():
    org, id_ = org_com_tarefa()
    org.concluir_tarefa(id_, PRAZO - timedelta(days=1))
    with pytest.raises(RegraViolada) as erro:
        org.desmarcar_tarefa(id_, PRAZO + MINUTO)
    assert "prazo" in str(erro.value).lower()
    assert tarefa(org, id_)["concluida"] is True


def test_concluida_depois_do_prazo_nao_pode_ser_desmarcada():
    org, id_ = org_com_tarefa()
    org.concluir_tarefa(id_, PRAZO + timedelta(days=3))
    with pytest.raises(RegraViolada):
        org.desmarcar_tarefa(id_, PRAZO + timedelta(days=3))


def test_desmarcar_sem_prazo_a_qualquer_momento():
    org, id_ = org_com_tarefa(prazo=None)
    org.concluir_tarefa(id_, datetime(2026, 1, 1))
    org.desmarcar_tarefa(id_, datetime(2026, 1, 6))
    assert tarefa(org, id_)["concluida"] is False


def test_desmarcar_tarefa_nao_concluida_e_recusado():
    org, id_ = org_com_tarefa()
    with pytest.raises(RegraViolada):
        org.desmarcar_tarefa(id_, PRAZO)


# ---- processar: remoções automáticas --------------------------------


def test_concluida_some_exatamente_7_dias_apos_conclusao_com_registro_feita():
    org, id_ = org_com_tarefa(dificuldade="Difícil")
    conclusao = datetime(2026, 3, 1, 10, 0)
    org.concluir_tarefa(id_, conclusao)

    org.processar(conclusao + timedelta(days=7) - MINUTO)
    assert id_ in ids(org)
    assert org.listar_registros_conclusao() == []

    org.processar(conclusao + timedelta(days=7))
    assert id_ not in ids(org)
    registros = org.listar_registros_conclusao()
    assert len(registros) == 1
    r = registros[0]
    assert r["feita"] is True
    assert datetime.fromisoformat(r["concluida_em"]) == conclusao
    assert datetime.fromisoformat(r["prazo"]) == PRAZO
    assert r["dificuldade"] == "Difícil"
    assert r["tags"] == []


def test_atrasada_some_depois_de_prazo_mais_um_mes_com_registro_nao_feita():
    org, id_ = org_com_tarefa(dificuldade="Fácil")

    org.processar(UM_MES_DEPOIS)
    assert id_ in ids(org)
    assert org.listar_registros_conclusao() == []

    org.processar(UM_MES_DEPOIS + MINUTO)
    assert id_ not in ids(org)
    [r] = org.listar_registros_conclusao()
    assert r["feita"] is False
    assert r["concluida_em"] is None
    assert datetime.fromisoformat(r["prazo"]) == PRAZO
    assert r["dificuldade"] == "Fácil"


def test_tarefa_sem_prazo_nao_concluida_nunca_e_apagada():
    org, id_ = org_com_tarefa(prazo=None)
    org.processar(datetime(2099, 1, 1))
    assert id_ in ids(org)


def test_concluida_com_atraso_nao_vira_nao_feita():
    org, id_ = org_com_tarefa()
    org.concluir_tarefa(id_, UM_MES_DEPOIS)
    org.processar(UM_MES_DEPOIS + timedelta(days=1))
    assert id_ in ids(org)
    org.processar(UM_MES_DEPOIS + timedelta(days=7))
    [r] = org.listar_registros_conclusao()
    assert r["feita"] is True


def test_registro_guarda_apenas_os_campos_permitidos():
    org, id_ = org_com_tarefa()
    org.concluir_tarefa(id_, PRAZO)
    org.processar(PRAZO + timedelta(days=8))
    [r] = org.listar_registros_conclusao()
    assert set(r) == {"prazo", "feita", "concluida_em", "dificuldade", "tags"}


def test_processar_e_idempotente():
    org, id_ = org_com_tarefa()
    org.concluir_tarefa(id_, PRAZO)
    outro = org.criar_tarefa("Atrasada", "Média", prazo=PRAZO)
    agora = PRAZO + timedelta(days=40)

    org.processar(agora)
    estado_uma_vez = org.estado
    org.processar(agora)
    assert org.estado == estado_uma_vez
    assert len(org.listar_registros_conclusao()) == 2
    assert outro not in ids(org)


def test_processar_guarda_instante_do_ultimo_processamento():
    org = Organizador()
    assert org.ultimo_processamento() is None
    agora = datetime(2026, 5, 1, 8, 15)
    org.processar(agora)
    assert org.ultimo_processamento() == agora
    assert Organizador(org.estado).ultimo_processamento() == agora


# ---- Apagar manualmente ---------------------------------------------


def test_apagar_tarefa_nao_concluida_nao_deixa_registro():
    org, id_ = org_com_tarefa()
    org.apagar_tarefa(id_)
    assert id_ not in ids(org)
    assert org.listar_registros_conclusao() == []


def test_apagar_tarefa_atrasada_nao_deixa_registro():
    org, id_ = org_com_tarefa()
    org.apagar_tarefa(id_)
    org.processar(UM_MES_DEPOIS + timedelta(days=10))
    assert org.listar_registros_conclusao() == []


def test_apagar_tarefa_concluida_deixa_registro_feita():
    org, id_ = org_com_tarefa(dificuldade="Muito difícil")
    conclusao = PRAZO - timedelta(hours=1)
    org.concluir_tarefa(id_, conclusao)
    org.apagar_tarefa(id_)
    assert id_ not in ids(org)
    [r] = org.listar_registros_conclusao()
    assert r["feita"] is True
    assert datetime.fromisoformat(r["concluida_em"]) == conclusao
    assert r["dificuldade"] == "Muito difícil"


def test_apagar_tarefa_inexistente_e_recusado():
    with pytest.raises(RegraViolada):
        Organizador().apagar_tarefa("nao-existe")


# ---- Editar ---------------------------------------------------------


def test_editar_altera_titulo_prazo_dificuldade_e_descricao():
    org, id_ = org_com_tarefa()
    novo_prazo = datetime(2026, 6, 1, 9, 0)
    org.editar_tarefa(id_, " Novo título ", "Fácil", "Nova desc", prazo=novo_prazo)
    t = tarefa(org, id_)
    assert t["titulo"] == "Novo título"
    assert t["dificuldade"] == "Fácil"
    assert t["descricao"] == "Nova desc"
    assert datetime.fromisoformat(t["prazo"]) == novo_prazo


def test_editar_pode_remover_prazo():
    org, id_ = org_com_tarefa()
    org.editar_tarefa(id_, "Relatório", "Média", "", prazo=None)
    assert tarefa(org, id_)["prazo"] is None


def test_editar_valida_titulo_e_dificuldade():
    org, id_ = org_com_tarefa()
    with pytest.raises(RegraViolada):
        org.editar_tarefa(id_, "  ", "Média")
    with pytest.raises(RegraViolada):
        org.editar_tarefa(id_, "Ok", "Impossível")
    assert tarefa(org, id_)["titulo"] == "Relatório"


def test_editar_preserva_conclusao():
    org, id_ = org_com_tarefa()
    org.concluir_tarefa(id_, PRAZO)
    org.editar_tarefa(id_, "Outro", "Média")
    assert tarefa(org, id_)["concluida"] is True


# ---- Compatibilidade com estado antigo ------------------------------


def test_estado_da_issue_01_continua_funcionando():
    antigo = {
        "versao": 1,
        "tarefas": [
            {"id": "abc", "titulo": "Velha", "dificuldade": "Fácil", "descricao": ""}
        ],
    }
    org = Organizador(antigo)
    t = tarefa(org, "abc", datetime(2026, 1, 1))
    assert t["prazo"] is None
    assert t["concluida"] is False
    assert t["atrasada"] is False
    org.concluir_tarefa("abc", datetime(2026, 1, 1))
