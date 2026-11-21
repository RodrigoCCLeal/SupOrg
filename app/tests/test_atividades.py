from datetime import date, datetime, time, timedelta

import pytest

from app import create_app
from organizador import (
    Organizador,
    RegraViolada,
    descrever_recorrencia,
    inicio_da_semana,
)
from repositorio import RepositorioJSON

# 2026-03-11 é uma quarta-feira; a Semana vai de dom 08/03 a sáb 14/03.
AGORA = datetime(2026, 3, 11, 9, 0)
HOJE = AGORA.date()
DIA = timedelta(days=1)
DOMINGO = date(2026, 3, 8)

TODOS = {"modo": "todos_os_dias"}


def n_vezes(n):
    return {"modo": "n_vezes", "n": n}


def dias(*numeros):
    return {"modo": "dias", "dias": list(numeros)}


def nova(org=None, recorrencia=TODOS, agora=AGORA, horario=None, titulo="Ler"):
    org = org or Organizador()
    return org, org.criar_atividade(titulo, recorrencia, agora, horario=horario)


# ---- Validação ------------------------------------------------------


def test_criar_atividade_aparece_entre_as_ativas():
    org, id_ = nova(titulo="  Correr ", horario=time(7, 30))
    (a,) = org.listar_atividades(AGORA)
    assert a["id"] == id_
    assert a["titulo"] == "Correr"
    assert a["arquivada"] is False
    assert a["inicio"] == HOJE.isoformat()
    assert a["vigente"] == {"desde": HOJE.isoformat(), "recorrencia": TODOS, "horario": "07:30"}
    assert a["agendada"] is None


def test_titulo_vazio_e_recusado():
    org = Organizador()
    with pytest.raises(RegraViolada, match="título"):
        org.criar_atividade("  ", TODOS, AGORA)
    assert org.listar_atividades() == []


@pytest.mark.parametrize("n", [0, 8, -1, True, 2.0, "3", None])
def test_n_fora_de_1_a_7_e_recusado(n):
    org = Organizador()
    with pytest.raises(RegraViolada, match="1 e 7"):
        org.criar_atividade("Ler", n_vezes(n), AGORA)


@pytest.mark.parametrize("n", [1, 7])
def test_n_nos_limites_e_aceito(n):
    org, id_ = nova(recorrencia=n_vezes(n))
    assert org.obter_atividade(id_)["vigente"]["recorrencia"] == {"modo": "n_vezes", "n": n}


def test_dias_exige_ao_menos_um_dia():
    org = Organizador()
    with pytest.raises(RegraViolada, match="ao menos um dia"):
        org.criar_atividade("Ler", dias(), AGORA)


@pytest.mark.parametrize("valor", [7, -1, "1", True])
def test_dia_invalido_e_recusado(valor):
    org = Organizador()
    with pytest.raises(RegraViolada):
        org.criar_atividade("Ler", dias(1, valor), AGORA)


def test_dias_sao_normalizados_sem_repeticao_e_em_ordem():
    org, id_ = nova(recorrencia=dias(5, 1, 5, 3))
    assert org.obter_atividade(id_)["vigente"]["recorrencia"] == {"modo": "dias", "dias": [1, 3, 5]}


@pytest.mark.parametrize("rec", [{}, {"modo": "semanal"}, None, "todos_os_dias"])
def test_modo_invalido_e_recusado(rec):
    org = Organizador()
    with pytest.raises(RegraViolada, match="Recorrência"):
        org.criar_atividade("Ler", rec, AGORA)


def test_descrever_recorrencia():
    assert descrever_recorrencia(TODOS) == "Todos os dias"
    assert descrever_recorrencia(n_vezes(1)) == "1 vez por semana"
    assert descrever_recorrencia(n_vezes(3)) == "3 vezes por semana"
    assert descrever_recorrencia(dias(0, 3, 6)) == "Dias: dom, qua, sáb"


def test_inicio_da_semana_e_o_domingo():
    assert inicio_da_semana(HOJE) == DOMINGO
    assert inicio_da_semana(DOMINGO) == DOMINGO
    assert inicio_da_semana(date(2026, 3, 14)) == DOMINGO
    assert inicio_da_semana(date(2026, 3, 15)) == date(2026, 3, 15)


# ---- Dias previstos -------------------------------------------------


def test_dias_antes_da_criacao_nao_sao_previstos():
    org, id_ = nova()
    assert org.versao_no_dia(id_, HOJE - DIA) is None
    assert org.dia_previsto(id_, HOJE - DIA) is False
    assert org.dia_previsto(id_, HOJE) is True
    assert org.dia_previsto(id_, HOJE + 30 * DIA) is True


def test_em_dias_so_os_dias_marcados_sao_previstos():
    org, id_ = nova(recorrencia=dias(1, 5))  # seg e sex
    previstos = [d for d in (DOMINGO + i * DIA for i in range(14)) if org.dia_previsto(id_, d)]
    assert previstos == [date(2026, 3, 13), date(2026, 3, 16), date(2026, 3, 20)]


def test_em_n_vezes_qualquer_dia_e_previsto():
    org, id_ = nova(recorrencia=n_vezes(2))
    assert all(org.dia_previsto(id_, HOJE + i * DIA) for i in range(7))


def test_previstas_na_semana_da_criacao_desconsidera_dias_anteriores():
    _, todos = nova(org := Organizador())
    _, n5 = nova(org, n_vezes(5))
    _, n2 = nova(org, n_vezes(2))
    _, segqua = nova(org, dias(1, 3))  # seg (antes) e qua (hoje)
    assert org.previstas_na_semana(todos, DOMINGO) == 4  # qua..sáb
    assert org.previstas_na_semana(n5, DOMINGO) == 4  # min(5, 4)
    assert org.previstas_na_semana(n2, DOMINGO) == 2
    assert org.previstas_na_semana(segqua, DOMINGO) == 1


def test_previstas_numa_semana_cheia():
    org = Organizador()
    _, todos = nova(org)
    _, n3 = nova(org, n_vezes(3))
    _, d = nova(org, dias(0, 2, 4))
    proxima = DOMINGO + 7 * DIA
    assert org.previstas_na_semana(todos, proxima) == 7
    assert org.previstas_na_semana(n3, proxima) == 3
    assert org.previstas_na_semana(d, proxima) == 3


def test_previstas_antes_da_criacao_e_zero():
    org, id_ = nova()
    assert org.previstas_na_semana(id_, DOMINGO - 7 * DIA) == 0


def test_previstas_na_semana_aceita_qualquer_dia_da_semana():
    org, id_ = nova()
    assert org.previstas_na_semana(id_, HOJE) == 4


# ---- Edição ---------------------------------------------------------


def test_editar_recorrencia_vale_so_a_partir_do_dia_seguinte():
    org, id_ = nova()  # criada qua 11/03
    editado = AGORA + 2 * DIA  # sex 13/03
    org.editar_atividade(id_, "Ler", dias(6), None, editado)  # só sábado
    sexta, sabado = editado.date(), editado.date() + DIA
    # Passado e o dia da edição não mudam.
    for d in (HOJE, HOJE + DIA, sexta):
        assert org.versao_no_dia(id_, d)["recorrencia"] == TODOS
        assert org.dia_previsto(id_, d) is True
    # A partir do dia seguinte, vale a nova Recorrência.
    assert org.versao_no_dia(id_, sabado)["recorrencia"] == dias(6)
    assert org.dia_previsto(id_, sabado) is True
    assert org.dia_previsto(id_, sabado + DIA) is False  # domingo
    assert org.dia_previsto(id_, sabado + 7 * DIA) is True
    # Semana da edição: qua, qui, sex (Todos os dias) + sáb (Dias).
    assert org.previstas_na_semana(id_, DOMINGO) == 4


def test_editar_no_meio_da_semana_mistura_as_regras():
    org, id_ = nova(agora=AGORA - 7 * DIA)  # criada qua 04/03
    org.editar_atividade(id_, "Ler", dias(6), None, AGORA - DIA)  # ter 10/03
    # dom, seg, ter (Todos os dias) + sáb.
    assert org.previstas_na_semana(id_, DOMINGO) == 4


def test_editar_horario_vale_so_a_partir_do_dia_seguinte():
    org, id_ = nova(horario=time(7, 0))
    org.editar_atividade(id_, "Ler", TODOS, time(20, 15), AGORA)
    assert org.versao_no_dia(id_, HOJE)["horario"] == "07:00"
    assert org.versao_no_dia(id_, HOJE + DIA)["horario"] == "20:15"
    a = org.obter_atividade(id_, AGORA)
    assert a["vigente"]["horario"] == "07:00"
    assert a["agendada"] == {"desde": (HOJE + DIA).isoformat(), "recorrencia": TODOS, "horario": "20:15"}


def test_editar_duas_vezes_no_mesmo_dia_fica_a_ultima():
    org, id_ = nova(agora=AGORA - 3 * DIA)
    org.editar_atividade(id_, "Ler", n_vezes(2), None, AGORA)
    org.editar_atividade(id_, "Ler", n_vezes(4), None, AGORA + timedelta(hours=3))
    historico = org.historico_recorrencia(id_)
    assert [v["desde"] for v in historico] == [(HOJE - 3 * DIA).isoformat(), (HOJE + DIA).isoformat()]
    assert historico[-1]["recorrencia"] == n_vezes(4)


def test_editar_sem_mudar_recorrencia_nem_horario_nao_cria_versao():
    org, id_ = nova(horario=time(7, 0))
    org.editar_atividade(id_, "Ler livro", TODOS, time(7, 0), AGORA + DIA)
    assert len(org.historico_recorrencia(id_)) == 1
    assert org.obter_atividade(id_)["titulo"] == "Ler livro"


def test_editar_voltando_ao_vigente_cancela_a_agendada():
    org, id_ = nova(agora=AGORA - 3 * DIA)
    org.editar_atividade(id_, "Ler", n_vezes(2), None, AGORA)
    org.editar_atividade(id_, "Ler", TODOS, None, AGORA)
    assert len(org.historico_recorrencia(id_)) == 1
    assert org.obter_atividade(id_, AGORA)["agendada"] is None


def test_editar_no_dia_da_criacao_nao_muda_o_dia_da_criacao():
    org, id_ = nova()
    org.editar_atividade(id_, "Ler", dias(0), None, AGORA + timedelta(hours=1))
    assert org.dia_previsto(id_, HOJE) is True
    assert org.dia_previsto(id_, HOJE + DIA) is False


def test_titulo_editado_vale_imediatamente():
    org, id_ = nova()
    org.editar_atividade(id_, "  Meditar ", TODOS, None, AGORA)
    assert org.obter_atividade(id_)["titulo"] == "Meditar"


def test_edicao_invalida_nao_altera_nada():
    org, id_ = nova()
    antes = org.estado
    with pytest.raises(RegraViolada):
        org.editar_atividade(id_, "Ler", dias(), None, AGORA)
    with pytest.raises(RegraViolada):
        org.editar_atividade(id_, " ", TODOS, None, AGORA)
    assert org.estado == antes


def test_atividade_inexistente():
    org = Organizador()
    with pytest.raises(RegraViolada, match="não encontrada"):
        org.obter_atividade("x")
    with pytest.raises(RegraViolada, match="não encontrada"):
        org.editar_atividade("x", "Ler", TODOS, None, AGORA)
    with pytest.raises(RegraViolada, match="não encontrada"):
        org.arquivar_atividade("x", AGORA)


# ---- Arquivar -------------------------------------------------------


def test_arquivar_separa_das_ativas():
    org, id_ = nova()
    _, outra = nova(org, titulo="Correr")
    org.arquivar_atividade(id_, AGORA + DIA)
    ativas = [a["id"] for a in org.listar_atividades(AGORA) if not a["arquivada"]]
    arquivadas = [a for a in org.listar_atividades(AGORA) if a["arquivada"]]
    assert ativas == [outra]
    assert [a["id"] for a in arquivadas] == [id_]
    assert arquivadas[0]["arquivada_em"] == (AGORA + DIA).isoformat()


def test_arquivar_para_de_gerar_ocorrencias_e_mantem_historico():
    org, id_ = nova()  # qua 11/03
    org.arquivar_atividade(id_, AGORA + DIA)  # qui 12/03
    assert org.dia_previsto(id_, HOJE) is True
    assert org.dia_previsto(id_, HOJE + DIA) is True  # o dia do arquivamento conta
    assert org.dia_previsto(id_, HOJE + 2 * DIA) is False
    assert org.previstas_na_semana(id_, DOMINGO) == 2
    assert org.previstas_na_semana(id_, DOMINGO + 7 * DIA) == 0
    assert len(org.historico_recorrencia(id_)) == 1


def test_arquivar_descarta_edicao_agendada():
    org, id_ = nova()
    org.editar_atividade(id_, "Ler", n_vezes(2), None, AGORA)
    org.arquivar_atividade(id_, AGORA)
    assert len(org.historico_recorrencia(id_)) == 1
    assert org.dia_previsto(id_, HOJE + DIA) is False


def test_atividade_arquivada_nao_pode_ser_arquivada_nem_editada():
    org, id_ = nova()
    org.arquivar_atividade(id_, AGORA)
    with pytest.raises(RegraViolada, match="arquivada"):
        org.arquivar_atividade(id_, AGORA)
    with pytest.raises(RegraViolada, match="arquivada"):
        org.editar_atividade(id_, "Ler", TODOS, None, AGORA)


# ---- Persistência ---------------------------------------------------


def test_estado_sobrevive_a_ida_e_volta():
    org, id_ = nova(recorrencia=dias(1, 3), horario=time(6, 45))
    org.editar_atividade(id_, "Ler", n_vezes(3), None, AGORA)
    copia = Organizador(org.estado)
    assert copia.historico_recorrencia(id_) == org.historico_recorrencia(id_)
    assert copia.dia_previsto(id_, HOJE + 2 * DIA) is True


def test_estado_antigo_sem_atividades_e_aceito():
    org = Organizador({"versao": 1, "tarefas": [], "eventos": []})
    assert org.listar_atividades() == []
    assert org.estado["atividades"] == []


# ---- Web ------------------------------------------------------------


@pytest.fixture
def cliente(tmp_path):
    caminho = tmp_path / "dados.json"
    app = create_app(caminho)
    app.config["TESTING"] = True
    return app.test_client(), RepositorioJSON(caminho)


def test_tela_atividades_oferece_os_tres_modos(cliente):
    client, _ = cliente
    html = client.get("/atividades").get_data(as_text=True)
    assert "Nova Atividade" in html
    for valor in ("todos_os_dias", "n_vezes", "dias"):
        assert f'value="{valor}"' in html
    for rotulo in ("dom", "seg", "ter", "qua", "qui", "sex", "sáb"):
        assert rotulo in html
    assert 'name="horario"' in html


def test_criar_atividade_pela_web(cliente):
    client, repo = cliente
    r = client.post(
        "/atividades",
        data={"titulo": "Academia", "modo": "dias", "dias": ["1", "3", "5"], "horario": "18:30"},
    )
    assert r.status_code == 302
    (a,) = repo.carregar()["atividades"]
    assert a["titulo"] == "Academia"
    assert a["versoes"][0]["recorrencia"] == dias(1, 3, 5)
    assert a["versoes"][0]["horario"] == "18:30"
    html = client.get("/atividades").get_data(as_text=True)
    assert "Academia" in html and "Dias: seg, qua, sex" in html and "18:30" in html


def test_criar_n_vezes_pela_web(cliente):
    client, repo = cliente
    client.post("/atividades", data={"titulo": "Ler", "modo": "n_vezes", "n": "3"})
    (a,) = repo.carregar()["atividades"]
    assert a["versoes"][0]["recorrencia"] == n_vezes(3)
    assert a["versoes"][0]["horario"] is None


def test_web_recusa_dias_sem_dia(cliente):
    client, repo = cliente
    r = client.post("/atividades", data={"titulo": "Ler", "modo": "dias"})
    assert r.status_code == 422
    assert "ao menos um dia" in r.get_data(as_text=True)
    assert repo.carregar().get("atividades", []) == []


@pytest.mark.parametrize("n", ["0", "8", "abc", ""])
def test_web_recusa_n_invalido(cliente, n):
    client, repo = cliente
    r = client.post("/atividades", data={"titulo": "Ler", "modo": "n_vezes", "n": n})
    assert r.status_code == 422
    assert "1 e 7" in r.get_data(as_text=True)
    assert repo.carregar().get("atividades", []) == []


def test_web_recusa_horario_invalido(cliente):
    client, _ = cliente
    r = client.post("/atividades", data={"titulo": "Ler", "modo": "todos_os_dias", "horario": "25:00"})
    assert r.status_code == 422
    assert "Horário" in r.get_data(as_text=True)


def _semear(repo, recorrencia=TODOS):
    org = Organizador()
    id_ = org.criar_atividade("Ler", recorrencia, datetime.now() - timedelta(days=10))
    repo.salvar(org.estado)
    return id_


def test_editar_pela_web_agenda_para_amanha(cliente):
    client, repo = cliente
    id_ = _semear(repo)
    assert client.get(f"/atividades/{id_}/editar").status_code == 200
    r = client.post(
        f"/atividades/{id_}/editar",
        data={"titulo": "Ler mais", "modo": "n_vezes", "n": "2", "horario": ""},
    )
    assert r.status_code == 302
    (a,) = repo.carregar()["atividades"]
    assert a["titulo"] == "Ler mais"
    amanha = (datetime.now() + timedelta(days=1)).date().isoformat()
    assert a["versoes"][-1] == {"desde": amanha, "recorrencia": n_vezes(2), "horario": None}
    html = client.get("/atividades").get_data(as_text=True)
    assert "2 vezes por semana" in html and "Todos os dias" in html


def test_editar_pela_web_invalido_retorna_422(cliente):
    client, _ = cliente
    id_ = _semear(cliente[1])
    r = client.post(f"/atividades/{id_}/editar", data={"titulo": "Ler", "modo": "dias"})
    assert r.status_code == 422
    assert "ao menos um dia" in r.get_data(as_text=True)


def test_editar_inexistente_e_404(cliente):
    client, _ = cliente
    assert client.get("/atividades/nada/editar").status_code == 404


def test_arquivar_pela_web(cliente):
    client, repo = cliente
    id_ = _semear(repo)
    r = client.post(f"/atividades/{id_}/arquivar")
    assert r.status_code == 302
    (a,) = repo.carregar()["atividades"]
    assert a["arquivada_em"] is not None
    html = client.get("/atividades").get_data(as_text=True)
    assert "Arquivadas" in html
    ativas, arquivadas = html.split("Arquivadas", 1)
    assert "Ler" not in ativas.split("Minhas Atividades", 1)[1]
    assert "Ler" in arquivadas
    assert client.post(f"/atividades/{id_}/arquivar").status_code == 422
