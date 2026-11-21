from datetime import date, datetime, time, timedelta

import pytest

from app import create_app
from organizador import Organizador, RegraViolada
from repositorio import RepositorioJSON

# 2026-03-11 é uma quarta-feira; a Semana vai de dom 08/03 a sáb 14/03.
AGORA = datetime(2026, 3, 11, 9, 0)
HOJE = AGORA.date()
DIA = timedelta(days=1)
DOMINGO = date(2026, 3, 8)
SABADO = date(2026, 3, 14)

TODOS = {"modo": "todos_os_dias"}


def n_vezes(n):
    return {"modo": "n_vezes", "n": n}


def dias(*numeros):
    return {"modo": "dias", "dias": list(numeros)}


def nova(org=None, recorrencia=TODOS, agora=AGORA, horario=None, titulo="Ler"):
    org = org or Organizador()
    return org, org.criar_atividade(titulo, recorrencia, agora, horario=horario)


# Atividade criada bem antes, para que toda a janela de 7 dias seja ativa.
CRIACAO_ANTIGA = AGORA - 30 * DIA


# ---- Janela de 7 dias -----------------------------------------------


def test_marcar_hoje():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    assert org.ocorrencias_feitas(id_) == [HOJE.isoformat()]


def test_marcar_7_dias_atras_e_permitido():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, HOJE - 7 * DIA, AGORA)
    assert org.ocorrencias_feitas(id_) == [(HOJE - 7 * DIA).isoformat()]


def test_marcar_8_dias_atras_e_recusado():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    with pytest.raises(RegraViolada, match="7 dias"):
        org.marcar_ocorrencia(id_, HOJE - 8 * DIA, AGORA)


def test_marcar_dia_futuro_e_recusado():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    with pytest.raises(RegraViolada, match="futuro"):
        org.marcar_ocorrencia(id_, HOJE + DIA, AGORA)


def test_janela_usa_o_dia_e_nao_a_hora():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    tarde = datetime(2026, 3, 11, 23, 59)
    org.marcar_ocorrencia(id_, HOJE - 7 * DIA, tarde)
    assert len(org.ocorrencias_feitas(id_)) == 1


def test_desmarcar_dentro_da_janela():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, HOJE - 3 * DIA, AGORA)
    org.desmarcar_ocorrencia(id_, HOJE - 3 * DIA, AGORA)
    assert org.ocorrencias_feitas(id_) == []


def test_desmarcar_fora_da_janela_e_recusado():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, HOJE - 7 * DIA, AGORA)
    with pytest.raises(RegraViolada, match="7 dias"):
        org.desmarcar_ocorrencia(id_, HOJE - 7 * DIA, AGORA + DIA)
    assert len(org.ocorrencias_feitas(id_)) == 1


def test_desmarcar_ocorrencia_nao_feita_e_recusado():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    with pytest.raises(RegraViolada, match="não está marcada"):
        org.desmarcar_ocorrencia(id_, HOJE, AGORA)


def test_dia_antes_da_criacao_e_recusado():
    org, id_ = nova()  # criada hoje
    with pytest.raises(RegraViolada, match="não está prevista"):
        org.marcar_ocorrencia(id_, HOJE - DIA, AGORA)


def test_dia_depois_do_arquivamento_e_recusado_mas_o_dia_do_arquivamento_conta():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    org.arquivar_atividade(id_, AGORA - 2 * DIA)
    org.marcar_ocorrencia(id_, HOJE - 2 * DIA, AGORA)
    with pytest.raises(RegraViolada, match="não está prevista"):
        org.marcar_ocorrencia(id_, HOJE - DIA, AGORA)


def test_atividade_inexistente():
    with pytest.raises(RegraViolada, match="não encontrada"):
        Organizador().marcar_ocorrencia("x", HOJE, AGORA)


# ---- Uma por dia e "Dias" -------------------------------------------


def test_no_maximo_uma_ocorrencia_por_dia():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    with pytest.raises(RegraViolada, match="já está marcada"):
        org.marcar_ocorrencia(id_, HOJE, AGORA)
    assert len(org.ocorrencias_feitas(id_)) == 1


def test_dias_so_aceita_dias_marcados():
    # seg (1) e qua (3)
    org, id_ = nova(recorrencia=dias(1, 3), agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)  # qua
    org.marcar_ocorrencia(id_, HOJE - 2 * DIA, AGORA)  # seg
    with pytest.raises(RegraViolada, match="não está prevista"):
        org.marcar_ocorrencia(id_, HOJE - DIA, AGORA)  # ter


def test_dias_respeita_a_versao_do_dia():
    # Até ontem só segunda; a partir de hoje, só quarta.
    org, id_ = nova(recorrencia=dias(1), agora=CRIACAO_ANTIGA)
    org.editar_atividade(id_, "Ler", dias(3), None, AGORA - DIA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)  # qua, versão nova
    org.marcar_ocorrencia(id_, HOJE - 2 * DIA, AGORA)  # seg, versão antiga
    with pytest.raises(RegraViolada, match="não está prevista"):
        org.marcar_ocorrencia(id_, HOJE - 7 * DIA, AGORA)  # qua passada, versão antiga


# ---- Limite de N ----------------------------------------------------


def test_n_vezes_aceita_qualquer_dia_ate_n():
    org, id_ = nova(recorrencia=n_vezes(2), agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, DOMINGO, AGORA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    with pytest.raises(RegraViolada, match="limite"):
        org.marcar_ocorrencia(id_, HOJE - DIA, AGORA)


def test_n_vezes_limite_e_por_semana():
    org, id_ = nova(recorrencia=n_vezes(1), agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, DOMINGO - DIA, AGORA)  # sábado da Semana anterior
    org.marcar_ocorrencia(id_, DOMINGO, AGORA)  # domingo desta Semana
    assert len(org.ocorrencias_feitas(id_)) == 2


def test_n_vezes_desmarcar_libera_vaga():
    org, id_ = nova(recorrencia=n_vezes(1), agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, DOMINGO, AGORA)
    org.desmarcar_ocorrencia(id_, DOMINGO, AGORA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    assert org.ocorrencias_feitas(id_) == [HOJE.isoformat()]


def test_n_vezes_na_semana_da_criacao_vale_o_limite_n():
    # Criada na quarta com N=2: previstas = min(2, 4) = 2.
    org, id_ = nova(recorrencia=n_vezes(2))
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    org.marcar_ocorrencia(id_, HOJE + DIA, AGORA + DIA)
    with pytest.raises(RegraViolada, match="limite"):
        org.marcar_ocorrencia(id_, HOJE + 2 * DIA, AGORA + 2 * DIA)


# ---- Feitas / previstas da Semana -----------------------------------


def test_feitas_na_semana():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, DOMINGO - DIA, AGORA)  # Semana anterior
    org.marcar_ocorrencia(id_, DOMINGO, AGORA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    assert org.feitas_na_semana(id_, HOJE) == 2
    assert org.feitas_na_semana(id_, DOMINGO - DIA) == 1


@pytest.mark.parametrize(
    "recorrencia, previstas",
    [(TODOS, 7), (n_vezes(3), 3), (dias(0, 2, 4), 3)],
)
def test_previstas_da_semana_inteira(recorrencia, previstas):
    org, id_ = nova(recorrencia=recorrencia, agora=CRIACAO_ANTIGA)
    a = org.obter_atividade(id_, AGORA)
    assert (a["feitas_semana"], a["previstas_semana"]) == (0, previstas)


@pytest.mark.parametrize(
    "recorrencia, previstas",
    # Criada na quarta: restam qua, qui, sex, sáb (4 dias).
    [(TODOS, 4), (n_vezes(3), 3), (n_vezes(6), 4), (dias(0, 1, 3, 6), 2)],
)
def test_previstas_na_semana_da_criacao(recorrencia, previstas):
    org, id_ = nova(recorrencia=recorrencia)
    assert org.obter_atividade(id_, AGORA)["previstas_semana"] == previstas


def test_listar_atividades_traz_feitas_da_semana():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    a = org.obter_atividade(id_, AGORA)
    assert (a["feitas_semana"], a["previstas_semana"]) == (1, 7)


def test_janela_de_marcacao_listada_na_atividade():
    org, id_ = nova(recorrencia=dias(1, 3), agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    janela = org.obter_atividade(id_, AGORA)["janela"]
    assert [d["dia"] for d in janela] == [HOJE - i * DIA for i in range(8)]
    hoje, ontem, anteontem = janela[0], janela[1], janela[2]
    assert hoje == {"dia": HOJE, "previsto": True, "feita": True, "pode_marcar": False}
    assert ontem["previsto"] is False and ontem["pode_marcar"] is False
    assert anteontem == {"dia": HOJE - 2 * DIA, "previsto": True, "feita": False, "pode_marcar": True}


def test_janela_indica_limite_de_n_atingido():
    org, id_ = nova(recorrencia=n_vezes(1), agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    janela = org.obter_atividade(id_, AGORA)["janela"]
    ontem = janela[1]
    assert ontem["previsto"] is True and ontem["pode_marcar"] is False
    semana_passada = janela[4]  # sábado anterior
    assert semana_passada["pode_marcar"] is True


def test_estado_antigo_sem_feitas_e_aceito():
    org, id_ = nova(agora=CRIACAO_ANTIGA)
    estado = org.estado
    del estado["atividades"][0]["feitas"]
    org2 = Organizador(estado)
    assert org2.ocorrencias_feitas(id_) == []
    org2.marcar_ocorrencia(id_, HOJE, AGORA)


# ---- Tela inicial ---------------------------------------------------


def titulos(ocorrencias):
    return [o["titulo"] for o in ocorrencias]


def test_tela_inicial_sem_atividades():
    assert Organizador().tela_inicial(AGORA)["ocorrencias"] == []


def test_tela_inicial_mostra_ocorrencias_de_hoje_com_horario_primeiro_em_ordem():
    org = Organizador()
    nova(org, titulo="Sem hora", agora=CRIACAO_ANTIGA)
    nova(org, titulo="Às 18", horario=time(18, 0), agora=CRIACAO_ANTIGA)
    nova(org, titulo="Às 7", horario=time(7, 0), agora=CRIACAO_ANTIGA)
    assert titulos(org.tela_inicial(AGORA)["ocorrencias"]) == ["Às 7", "Às 18", "Sem hora"]


def test_tela_inicial_respeita_dias_e_arquivadas():
    org = Organizador()
    nova(org, titulo="Qua", recorrencia=dias(3), agora=CRIACAO_ANTIGA)
    nova(org, titulo="Ter", recorrencia=dias(2), agora=CRIACAO_ANTIGA)
    _, arquivada = nova(org, titulo="Arquivada", agora=CRIACAO_ANTIGA)
    org.arquivar_atividade(arquivada, AGORA - DIA)
    assert titulos(org.tela_inicial(AGORA)["ocorrencias"]) == ["Qua"]


def test_tela_inicial_n_vezes_so_com_horario_fixo():
    # "N vezes" sem horário só aparece quando encaixada (issue 08).
    org = Organizador()
    nova(org, titulo="N sem hora", recorrencia=n_vezes(3), agora=CRIACAO_ANTIGA)
    nova(org, titulo="N às 6", recorrencia=n_vezes(3), horario=time(6, 0), agora=CRIACAO_ANTIGA)
    assert titulos(org.tela_inicial(AGORA)["ocorrencias"]) == ["N às 6"]


def test_tela_inicial_n_vezes_sem_horario_aparece_se_ja_feita_hoje():
    org, id_ = nova(recorrencia=n_vezes(3), agora=CRIACAO_ANTIGA)
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    assert titulos(org.tela_inicial(AGORA)["ocorrencias"]) == ["Ler"]


def test_tela_inicial_item_de_ocorrencia():
    org, id_ = nova(horario=time(7, 30), agora=CRIACAO_ANTIGA)
    (item,) = org.tela_inicial(AGORA)["ocorrencias"]
    assert item == {
        "atividade_id": id_,
        "titulo": "Ler",
        "dia": HOJE,
        "horario": "07:30",
        "planejada": None,
        "feita": False,
        "pode_marcar": True,
    }
    org.marcar_ocorrencia(id_, HOJE, AGORA)
    (item,) = org.tela_inicial(AGORA)["ocorrencias"]
    assert item["feita"] is True and item["pode_marcar"] is False


def test_tela_inicial_usa_horario_da_versao_de_hoje():
    org, id_ = nova(horario=time(7, 0), agora=CRIACAO_ANTIGA)
    org.editar_atividade(id_, "Ler", TODOS, time(20, 0), AGORA)  # vale amanhã
    assert org.tela_inicial(AGORA)["ocorrencias"][0]["horario"] == "07:00"
    assert org.tela_inicial(AGORA + DIA)["ocorrencias"][0]["horario"] == "20:00"


# ---- Web ------------------------------------------------------------


@pytest.fixture
def cliente(tmp_path):
    caminho = tmp_path / "dados.json"
    app = create_app(caminho)
    app.config["TESTING"] = True
    return app.test_client(), RepositorioJSON(caminho)


def criar_pela_web(client, titulo="Meditar"):
    client.post("/atividades", data={"titulo": titulo, "modo": "todos_os_dias"})


def test_tela_inicial_mostra_ocorrencia_com_botao(cliente):
    client, repo = cliente
    criar_pela_web(client)
    html = client.get("/").get_data(as_text=True)
    assert "Meditar" in html
    assert "Marcar feita" in html


def test_marcar_e_desmarcar_pela_tela_inicial(cliente):
    client, repo = cliente
    criar_pela_web(client)
    id_ = repo.carregar()["atividades"][0]["id"]
    hoje = date.today().isoformat()
    r = client.post(
        f"/atividades/{id_}/ocorrencia",
        data={"dia": hoje, "voltar": "inicio"},
    )
    assert r.status_code == 302 and r.headers["Location"].endswith("/")
    assert repo.carregar()["atividades"][0]["feitas"] == [hoje]
    html = client.get("/").get_data(as_text=True)
    assert "Desmarcar" in html
    r = client.post(
        f"/atividades/{id_}/desmarcar-ocorrencia",
        data={"dia": hoje, "voltar": "inicio"},
    )
    assert r.status_code == 302
    assert repo.carregar()["atividades"][0]["feitas"] == []


def test_marcar_dia_futuro_pela_web_e_recusado(cliente):
    client, repo = cliente
    criar_pela_web(client)
    id_ = repo.carregar()["atividades"][0]["id"]
    amanha = (date.today() + DIA).isoformat()
    r = client.post(
        f"/atividades/{id_}/ocorrencia",
        data={"dia": amanha, "voltar": "atividades"},
    )
    assert r.status_code == 422
    assert "futuro" in r.get_data(as_text=True)


def test_dia_invalido_pela_web(cliente):
    client, repo = cliente
    criar_pela_web(client)
    id_ = repo.carregar()["atividades"][0]["id"]
    r = client.post(f"/atividades/{id_}/ocorrencia", data={"dia": "xx"})
    assert r.status_code == 422


def test_tela_atividades_mostra_feitas_e_previstas(cliente):
    client, repo = cliente
    criar_pela_web(client)
    id_ = repo.carregar()["atividades"][0]["id"]
    client.post(f"/atividades/{id_}/ocorrencia", data={"dia": date.today().isoformat()})
    html = client.get("/atividades").get_data(as_text=True)
    assert "1 / " in html
    assert "feitas na Semana" in html
