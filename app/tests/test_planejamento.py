from datetime import date, datetime, time, timedelta

import pytest

from app import create_app
from organizador import Organizador, RegraViolada
from repositorio import RepositorioJSON

# 2026-03-11 é uma quarta-feira; a Semana atual vai de dom 08/03 a sáb 14/03
# e a próxima de dom 15/03 a sáb 21/03.
AGORA = datetime(2026, 3, 11, 9, 0)
HOJE = AGORA.date()
DIA = timedelta(days=1)
DOMINGO = date(2026, 3, 8)
SABADO = date(2026, 3, 14)
PROX_DOMINGO = date(2026, 3, 15)
PROX_SABADO = date(2026, 3, 21)
CRIACAO_ANTIGA = AGORA - 30 * DIA

TODOS = {"modo": "todos_os_dias"}


def n_vezes(n):
    return {"modo": "n_vezes", "n": n}


def dias(*numeros):
    return {"modo": "dias", "dias": list(numeros)}


def nova(org=None, recorrencia=TODOS, agora=CRIACAO_ANTIGA, horario=None, titulo="Ler"):
    org = org or Organizador()
    return org, org.criar_atividade(titulo, recorrencia, agora, horario=horario)


def encaixes(org, id_):
    return [(e["dia"], e["hora"]) for e in org.encaixes_de_ocorrencia(id_)]


# ---- Semanas planejáveis --------------------------------------------


def test_semanas_planejaveis_sao_a_atual_e_a_proxima():
    assert Organizador().semanas_planejaveis(AGORA) == [DOMINGO, PROX_DOMINGO]


def test_encaixar_na_semana_atual_e_na_proxima():
    org, id_ = nova()
    org.encaixar_ocorrencia(id_, SABADO, time(8, 0), AGORA)
    org.encaixar_ocorrencia(id_, PROX_SABADO, time(9, 30), AGORA)
    assert encaixes(org, id_) == [("2026-03-14", "08:00"), ("2026-03-21", "09:30")]


def test_encaixar_em_dia_que_ja_passou_da_semana_atual_e_permitido():
    org, id_ = nova()
    org.encaixar_ocorrencia(id_, DOMINGO, time(8, 0), AGORA)
    assert encaixes(org, id_) == [("2026-03-08", "08:00")]


@pytest.mark.parametrize("dia", [DOMINGO - DIA, PROX_SABADO + DIA])
def test_encaixar_fora_das_duas_semanas_e_recusado(dia):
    org, id_ = nova()
    with pytest.raises(RegraViolada, match="Semana atual e a próxima"):
        org.encaixar_ocorrencia(id_, dia, time(8, 0), AGORA)


def test_planejamento_de_outra_semana_e_recusado():
    with pytest.raises(RegraViolada, match="Semana atual e a próxima"):
        Organizador().planejamento_semana(PROX_SABADO + DIA, AGORA)


def test_encaixe_exige_hora():
    org, id_ = nova()
    with pytest.raises(RegraViolada, match="hora"):
        org.encaixar_ocorrencia(id_, HOJE, None, AGORA)


# ---- "Todos os dias" e "Dias": presas ao dia ------------------------


def test_todos_os_dias_uma_ocorrencia_por_dia():
    org, id_ = nova()
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    with pytest.raises(RegraViolada, match="já está encaixada"):
        org.encaixar_ocorrencia(id_, HOJE, time(18, 0), AGORA)


def test_dias_so_aceita_dia_marcado():
    org, id_ = nova(recorrencia=dias(1, 3))  # seg e qua
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)  # qua
    with pytest.raises(RegraViolada, match="não está prevista"):
        org.encaixar_ocorrencia(id_, HOJE + DIA, time(7, 0), AGORA)  # qui


def test_atividade_com_horario_fixo_nao_e_encaixada():
    org, id_ = nova(horario=time(6, 0))
    with pytest.raises(RegraViolada, match="horário fixo"):
        org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)


def test_dia_antes_da_criacao_e_recusado():
    org, id_ = nova(agora=AGORA)  # criada hoje (qua)
    with pytest.raises(RegraViolada, match="não está ativa"):
        org.encaixar_ocorrencia(id_, HOJE - DIA, time(7, 0), AGORA)


def test_dia_depois_do_arquivamento_e_recusado():
    org, id_ = nova()
    org.arquivar_atividade(id_, AGORA)
    with pytest.raises(RegraViolada, match="não está ativa"):
        org.encaixar_ocorrencia(id_, HOJE + DIA, time(7, 0), AGORA)


def test_mover_dias_so_muda_a_hora():
    org, id_ = nova(recorrencia=dias(3))
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    org.mover_ocorrencia(id_, HOJE, HOJE, time(19, 0), AGORA)
    assert encaixes(org, id_) == [("2026-03-11", "19:00")]


def test_mover_todos_os_dias_para_outro_dia_e_recusado():
    org, id_ = nova()
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    with pytest.raises(RegraViolada, match="presa ao seu dia"):
        org.mover_ocorrencia(id_, HOJE, HOJE + DIA, time(7, 0), AGORA)
    assert encaixes(org, id_) == [("2026-03-11", "07:00")]


def test_encaixar_da_bandeja_em_outro_dia_e_recusado_em_todos_os_dias():
    # Arrastar a Ocorrência de quinta para a coluna de quarta não pode encaixar
    # a Ocorrência de quarta no lugar dela.
    org, id_ = nova()
    with pytest.raises(RegraViolada, match="presa ao seu dia"):
        org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA, dia_da_ocorrencia=HOJE + DIA)
    assert encaixes(org, id_) == []


def test_encaixar_da_bandeja_em_outro_dia_e_recusado_em_dias():
    org, id_ = nova(recorrencia=dias(1, 3))  # seg e qua
    with pytest.raises(RegraViolada, match="presa ao seu dia"):
        org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA, dia_da_ocorrencia=HOJE - 2 * DIA)
    assert encaixes(org, id_) == []


def test_encaixar_da_bandeja_no_proprio_dia_aceita_dia_da_ocorrencia():
    org, id_ = nova()
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA, dia_da_ocorrencia=HOJE)
    assert encaixes(org, id_) == [("2026-03-11", "07:00")]


def test_n_vezes_ignora_dia_da_ocorrencia():
    org, id_ = nova(recorrencia=n_vezes(2))
    org.encaixar_ocorrencia(id_, HOJE + DIA, time(7, 0), AGORA, dia_da_ocorrencia=HOJE)
    assert encaixes(org, id_) == [("2026-03-12", "07:00")]


# ---- "N vezes": dia e hora escolhidos -------------------------------


def test_n_vezes_encaixa_ate_n_em_dias_diferentes():
    org, id_ = nova(recorrencia=n_vezes(2))
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    org.encaixar_ocorrencia(id_, SABADO, time(10, 0), AGORA)
    with pytest.raises(RegraViolada, match="Todas as Ocorrências"):
        org.encaixar_ocorrencia(id_, HOJE + DIA, time(7, 0), AGORA)


def test_n_vezes_no_maximo_uma_por_dia():
    org, id_ = nova(recorrencia=n_vezes(3))
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    with pytest.raises(RegraViolada, match="já está encaixada"):
        org.encaixar_ocorrencia(id_, HOJE, time(20, 0), AGORA)


def test_n_vezes_limite_vale_por_semana():
    org, id_ = nova(recorrencia=n_vezes(1))
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    org.encaixar_ocorrencia(id_, PROX_DOMINGO, time(7, 0), AGORA)
    assert len(encaixes(org, id_)) == 2


def test_n_vezes_na_semana_da_criacao_limitado_aos_dias_restantes():
    sexta = datetime(2026, 3, 13, 9, 0)
    org, id_ = nova(recorrencia=n_vezes(5), agora=sexta)  # restam sex e sáb
    org.encaixar_ocorrencia(id_, date(2026, 3, 13), time(7, 0), sexta)
    org.encaixar_ocorrencia(id_, SABADO, time(7, 0), sexta)
    plano = org.planejamento_semana(sexta.date(), sexta)
    assert [b for b in plano["bandeja"] if b["atividade_id"] == id_] == []


def test_mover_n_vezes_para_outro_dia():
    org, id_ = nova(recorrencia=n_vezes(2))
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    org.mover_ocorrencia(id_, HOJE, SABADO, time(11, 0), AGORA)
    assert encaixes(org, id_) == [("2026-03-14", "11:00")]


def test_mover_n_vezes_para_dia_ja_ocupado_e_recusado():
    org, id_ = nova(recorrencia=n_vezes(2))
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    org.encaixar_ocorrencia(id_, SABADO, time(7, 0), AGORA)
    with pytest.raises(RegraViolada, match="já está encaixada"):
        org.mover_ocorrencia(id_, HOJE, SABADO, time(9, 0), AGORA)
    assert encaixes(org, id_) == [("2026-03-11", "07:00"), ("2026-03-14", "07:00")]


def test_mover_n_vezes_para_a_proxima_semana():
    org, id_ = nova(recorrencia=n_vezes(1))
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    org.mover_ocorrencia(id_, HOJE, PROX_DOMINGO, time(7, 0), AGORA)
    assert encaixes(org, id_) == [("2026-03-15", "07:00")]


def test_mover_ocorrencia_nao_encaixada_e_recusado():
    org, id_ = nova(recorrencia=n_vezes(2))
    with pytest.raises(RegraViolada, match="não está encaixada"):
        org.mover_ocorrencia(id_, HOJE, SABADO, time(7, 0), AGORA)


# ---- Devolver à bandeja ---------------------------------------------


def test_desencaixar_devolve_a_bandeja():
    org, id_ = nova(recorrencia=n_vezes(1))
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    assert org.planejamento_semana(HOJE, AGORA)["bandeja"] == []
    org.desencaixar_ocorrencia(id_, HOJE, AGORA)
    assert encaixes(org, id_) == []
    assert len(org.planejamento_semana(HOJE, AGORA)["bandeja"]) == 1


def test_desencaixar_sem_encaixe_e_recusado():
    org, id_ = nova()
    with pytest.raises(RegraViolada, match="não está encaixada"):
        org.desencaixar_ocorrencia(id_, HOJE, AGORA)


def test_desencaixar_em_semana_passada_e_recusado():
    org, id_ = nova()
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    depois = AGORA + 14 * DIA
    with pytest.raises(RegraViolada, match="Semana atual e a próxima"):
        org.desencaixar_ocorrencia(id_, HOJE, depois)


# ---- Encaixar não marca como feito ----------------------------------


def test_encaixar_nao_marca_como_feito():
    org, id_ = nova(recorrencia=n_vezes(2))
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    assert org.ocorrencias_feitas(id_) == []


def test_ocorrencia_nao_encaixada_continua_marcavel():
    org, id_ = nova(recorrencia=n_vezes(2))
    org.marcar_ocorrencia(id_, HOJE - DIA, AGORA)
    assert org.ocorrencias_feitas(id_) == [(HOJE - DIA).isoformat()]


# ---- Consulta do Planejamento ---------------------------------------


def test_bandeja_todos_os_dias_um_item_por_dia_ativo():
    org, id_ = nova(agora=AGORA)  # criada na quarta: qua..sáb
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    plano = org.planejamento_semana(HOJE, AGORA)
    assert [b["dias_possiveis"] for b in plano["bandeja"]] == [
        [date(2026, 3, 12)], [date(2026, 3, 13)], [SABADO]
    ]


def test_bandeja_dias_so_nos_dias_marcados():
    org, id_ = nova(recorrencia=dias(0, 6))
    plano = org.planejamento_semana(PROX_DOMINGO, AGORA)
    assert [b["dias_possiveis"] for b in plano["bandeja"]] == [[PROX_DOMINGO], [PROX_SABADO]]


def test_bandeja_n_vezes_n_itens_com_dias_livres():
    org, id_ = nova(recorrencia=n_vezes(3))
    org.encaixar_ocorrencia(id_, HOJE, time(7, 0), AGORA)
    plano = org.planejamento_semana(HOJE, AGORA)
    assert len(plano["bandeja"]) == 2
    livres = [d for d in plano["dias"] if d != HOJE]
    assert all(b["dias_possiveis"] == livres for b in plano["bandeja"])
    assert all(b["modo"] == "n_vezes" for b in plano["bandeja"])


def test_atividade_com_horario_fixo_vira_bloco_fixo():
    org, id_ = nova(recorrencia=dias(3), horario=time(6, 30), titulo="Correr")
    plano = org.planejamento_semana(HOJE, AGORA)
    assert plano["bandeja"] == []
    quarta = plano["grade"][3]
    assert quarta["dia"] == HOJE
    assert [(f["tipo"], f["titulo"], f["inicio"]) for f in quarta["fixos"]] == [
        ("atividade", "Correr", "06:30")
    ]
    assert plano["grade"][4]["fixos"] == []


def test_evento_vira_bloco_fixo_em_cada_dia_que_toca():
    org = Organizador()
    org.criar_evento("Viagem", datetime(2026, 3, 13, 20, 0), datetime(2026, 3, 14, 10, 0))
    plano = org.planejamento_semana(HOJE, AGORA)
    sexta, sabado = plano["grade"][5], plano["grade"][6]
    assert [(f["tipo"], f["inicio"], f["fim"]) for f in sexta["fixos"]] == [("evento", "20:00", "24:00")]
    assert [(f["inicio"], f["fim"]) for f in sabado["fixos"]] == [("00:00", "10:00")]


def test_grade_tem_ocorrencias_encaixadas_no_dia():
    org, id_ = nova(recorrencia=n_vezes(2), titulo="Nadar")
    org.encaixar_ocorrencia(id_, SABADO, time(10, 0), AGORA)
    plano = org.planejamento_semana(HOJE, AGORA)
    [o] = plano["grade"][6]["ocorrencias"]
    assert (o["atividade_id"], o["titulo"], o["hora"], o["modo"]) == (id_, "Nadar", "10:00", "n_vezes")
    # Pode ir para qualquer dia da Semana sem outro encaixe (inclui o próprio).
    assert o["dias_possiveis"] == plano["dias"]


def test_plano_informa_semana_e_horas():
    plano = Organizador().planejamento_semana(PROX_SABADO, AGORA)
    assert plano["semana"] == PROX_DOMINGO
    assert plano["proxima"] is True
    assert plano["dias"] == [PROX_DOMINGO + i * DIA for i in range(7)]
    assert plano["horas"][0] <= 6 and plano["horas"][-1] == 23


def test_horas_incluem_encaixes_de_madrugada():
    org, id_ = nova()
    org.encaixar_ocorrencia(id_, HOJE, time(4, 15), AGORA)
    assert org.planejamento_semana(HOJE, AGORA)["horas"][0] == 4


def test_encaixe_que_perdeu_validade_some_do_plano():
    org, id_ = nova(recorrencia=n_vezes(2))
    org.encaixar_ocorrencia(id_, SABADO, time(7, 0), AGORA)
    org.editar_atividade(id_, "Ler", n_vezes(2), time(6, 0), AGORA)  # horário fixo a partir de amanhã
    plano = org.planejamento_semana(HOJE, AGORA)
    assert plano["grade"][6]["ocorrencias"] == []


# ---- Tarefas --------------------------------------------------------


def test_encaixar_tarefa_num_dia():
    org = Organizador()
    id_ = org.criar_tarefa("Pagar conta", "Fácil")
    org.encaixar_tarefa(id_, SABADO, AGORA)
    plano = org.planejamento_semana(HOJE, AGORA)
    assert [t["titulo"] for t in plano["grade"][6]["tarefas"]] == ["Pagar conta"]
    assert plano["tarefas_bandeja"] == []


def test_tarefa_nao_encaixada_fica_na_bandeja():
    org = Organizador()
    org.criar_tarefa("Pagar conta", "Fácil")
    plano = org.planejamento_semana(HOJE, AGORA)
    assert [t["titulo"] for t in plano["tarefas_bandeja"]] == ["Pagar conta"]


def test_tarefa_concluida_nao_vai_a_bandeja_nem_pode_ser_encaixada():
    org = Organizador()
    id_ = org.criar_tarefa("Pagar conta", "Fácil")
    org.concluir_tarefa(id_, AGORA)
    assert org.planejamento_semana(HOJE, AGORA)["tarefas_bandeja"] == []
    with pytest.raises(RegraViolada, match="concluída"):
        org.encaixar_tarefa(id_, SABADO, AGORA)


def test_encaixar_tarefa_de_novo_move_para_outro_dia():
    org = Organizador()
    id_ = org.criar_tarefa("Pagar conta", "Fácil")
    org.encaixar_tarefa(id_, SABADO, AGORA)
    org.encaixar_tarefa(id_, PROX_DOMINGO, AGORA)
    assert org.planejamento_semana(HOJE, AGORA)["grade"][6]["tarefas"] == []
    assert len(org.planejamento_semana(PROX_DOMINGO, AGORA)["grade"][0]["tarefas"]) == 1


def test_encaixar_tarefa_fora_das_duas_semanas_e_recusado():
    org = Organizador()
    id_ = org.criar_tarefa("Pagar conta", "Fácil")
    with pytest.raises(RegraViolada, match="Semana atual e a próxima"):
        org.encaixar_tarefa(id_, PROX_SABADO + DIA, AGORA)


def test_desencaixar_tarefa():
    org = Organizador()
    id_ = org.criar_tarefa("Pagar conta", "Fácil")
    org.encaixar_tarefa(id_, SABADO, AGORA)
    org.desencaixar_tarefa(id_, AGORA)
    plano = org.planejamento_semana(HOJE, AGORA)
    assert plano["grade"][6]["tarefas"] == []
    assert len(plano["tarefas_bandeja"]) == 1
    with pytest.raises(RegraViolada, match="não está encaixada"):
        org.desencaixar_tarefa(id_, AGORA)


def test_apagar_tarefa_remove_o_encaixe():
    org = Organizador()
    id_ = org.criar_tarefa("Pagar conta", "Fácil")
    org.encaixar_tarefa(id_, SABADO, AGORA)
    org.apagar_tarefa(id_)
    assert org.estado["planejamento"]["tarefas"] == []


def test_tarefa_apagada_automaticamente_perde_o_encaixe():
    org = Organizador()
    id_ = org.criar_tarefa("Pagar conta", "Fácil")
    org.encaixar_tarefa(id_, SABADO, AGORA)
    org.concluir_tarefa(id_, AGORA)
    org.processar(AGORA + 8 * DIA)
    assert org.estado["planejamento"]["tarefas"] == []


def test_estado_antigo_sem_planejamento_e_aceito():
    estado = Organizador().estado
    del estado["planejamento"]
    org = Organizador(estado)
    assert org.estado["planejamento"] == {"ocorrencias": [], "tarefas": []}


# ---- Tela inicial ---------------------------------------------------


def test_tela_inicial_inclui_n_vezes_encaixada_hoje():
    org, id_ = nova(recorrencia=n_vezes(2), titulo="Nadar")
    assert org.tela_inicial(AGORA)["ocorrencias"] == []
    org.encaixar_ocorrencia(id_, HOJE, time(18, 0), AGORA)
    [o] = org.tela_inicial(AGORA)["ocorrencias"]
    assert (o["titulo"], o["planejada"], o["feita"], o["pode_marcar"]) == ("Nadar", "18:00", False, True)


def test_tela_inicial_nao_inclui_n_vezes_encaixada_em_outro_dia():
    org, id_ = nova(recorrencia=n_vezes(2))
    org.encaixar_ocorrencia(id_, SABADO, time(18, 0), AGORA)
    assert org.tela_inicial(AGORA)["ocorrencias"] == []


def test_tela_inicial_mostra_hora_planejada_e_ordena_por_ela():
    org, fixa = nova(horario=time(12, 0), titulo="Almoço leve")
    _, livre = nova(org, titulo="Alongar")
    _, cedo = nova(org, recorrencia=n_vezes(3), titulo="Nadar")
    org.encaixar_ocorrencia(cedo, HOJE, time(7, 0), AGORA)
    titulos = [o["titulo"] for o in org.tela_inicial(AGORA)["ocorrencias"]]
    assert titulos == ["Nadar", "Almoço leve", "Alongar"]


def test_tela_inicial_inclui_tarefas_encaixadas_hoje():
    org = Organizador()
    hoje = org.criar_tarefa("Pagar conta", "Fácil")
    sab = org.criar_tarefa("Faxina", "Média")
    org.encaixar_tarefa(hoje, HOJE, AGORA)
    org.encaixar_tarefa(sab, SABADO, AGORA)
    assert [t["titulo"] for t in org.tela_inicial(AGORA)["tarefas_planejadas"]] == ["Pagar conta"]


# ---- Web ------------------------------------------------------------


@pytest.fixture
def cliente(tmp_path):
    caminho = tmp_path / "dados.json"
    app = create_app(caminho)
    app.config["TESTING"] = True
    return app.test_client(), RepositorioJSON(caminho)


def test_tela_planejar_semana_abre_sem_js(cliente):
    client, repo = cliente
    client.post("/atividades", data={"titulo": "Nadar", "modo": "n_vezes", "n": "2"})
    client.post("/tarefas", data={"titulo": "Pagar conta", "dificuldade": "Fácil"})
    r = client.get("/planejar-semana")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Nadar" in html and "Pagar conta" in html
    # sem JS a tela funciona pelos formulários; o único script (issue 09) é opcional
    assert "form-encaixar-ocorrencia" in html and "form-encaixar-tarefa" in html
    assert client.get("/planejar-semana?semana=proxima").status_code == 200


def test_encaixar_mover_e_devolver_pela_web(cliente):
    client, repo = cliente
    client.post("/atividades", data={"titulo": "Nadar", "modo": "n_vezes", "n": "2"})
    id_ = repo.carregar()["atividades"][0]["id"]
    domingo_que_vem = date.today() + timedelta(days=7 - (date.today().weekday() + 1) % 7)
    dia = domingo_que_vem.isoformat()
    r = client.post(
        "/planejar-semana/ocorrencias/encaixar",
        data={"atividade_id": id_, "dia": dia, "hora": "08:00", "semana": "proxima"},
    )
    assert r.status_code == 302 and "semana=proxima" in r.headers["Location"]
    assert repo.carregar()["planejamento"]["ocorrencias"] == [
        {"atividade_id": id_, "dia": dia, "hora": "08:00"}
    ]
    segunda = (domingo_que_vem + DIA).isoformat()
    r = client.post(
        "/planejar-semana/ocorrencias/mover",
        data={"atividade_id": id_, "de": dia, "dia": segunda, "hora": "09:00", "semana": "proxima"},
    )
    assert r.status_code == 302
    assert repo.carregar()["planejamento"]["ocorrencias"][0]["dia"] == segunda
    html = client.get("/planejar-semana?semana=proxima").get_data(as_text=True)
    assert "09:00" in html
    r = client.post(
        "/planejar-semana/ocorrencias/desencaixar",
        data={"atividade_id": id_, "dia": segunda, "semana": "proxima"},
    )
    assert r.status_code == 302
    assert repo.carregar()["planejamento"]["ocorrencias"] == []


def test_encaixar_tarefa_pela_web_aparece_na_tela_inicial(cliente):
    client, repo = cliente
    client.post("/tarefas", data={"titulo": "Pagar conta", "dificuldade": "Fácil"})
    id_ = repo.carregar()["tarefas"][0]["id"]
    r = client.post(
        "/planejar-semana/tarefas/encaixar",
        data={"tarefa_id": id_, "dia": date.today().isoformat(), "semana": "atual"},
    )
    assert r.status_code == 302
    html = client.get("/").get_data(as_text=True)
    assert "Tarefas planejadas para hoje" in html and "Pagar conta" in html
    r = client.post("/planejar-semana/tarefas/desencaixar", data={"tarefa_id": id_})
    assert r.status_code == 302
    assert repo.carregar()["planejamento"]["tarefas"] == []


def test_erro_ao_encaixar_pela_web_mostra_a_tela_com_422(cliente):
    client, repo = cliente
    client.post("/atividades", data={"titulo": "Nadar", "modo": "todos_os_dias"})
    id_ = repo.carregar()["atividades"][0]["id"]
    longe = (date.today() + timedelta(days=30)).isoformat()
    r = client.post(
        "/planejar-semana/ocorrencias/encaixar",
        data={"atividade_id": id_, "dia": longe, "hora": "08:00"},
    )
    assert r.status_code == 422
    assert "Semana atual e a próxima" in r.get_data(as_text=True)


def test_hora_invalida_pela_web(cliente):
    client, repo = cliente
    client.post("/atividades", data={"titulo": "Nadar", "modo": "todos_os_dias"})
    id_ = repo.carregar()["atividades"][0]["id"]
    r = client.post(
        "/planejar-semana/ocorrencias/encaixar",
        data={"atividade_id": id_, "dia": date.today().isoformat(), "hora": "xx"},
    )
    assert r.status_code == 422
