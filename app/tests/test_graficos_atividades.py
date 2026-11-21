"""Issue 11: Gráficos de Atividades (barras feitas : previstas)."""

from datetime import date, datetime, time, timedelta

import pytest

from app import create_app
from organizador import (
    PERIODO_ANO,
    PERIODO_MES,
    PERIODO_TUDO,
    TIPO_ATIVIDADE,
    TIPO_TAREFA,
    Organizador,
    RegraViolada,
)
from repositorio import RepositorioJSON

TODOS = {"modo": "todos_os_dias"}
DIA = timedelta(days=1)
OITO = time(8, 0)


def em(d, h=12):
    return datetime(d.year, d.month, d.day, h, 0)


def contagem(grafico, rotulo):
    b = next(b for b in grafico["barras"] if b["rotulo"] == rotulo)
    return b["feitas"], b["previstas"]


def por_dia(org, g, agora, ano=2026, mes=3):
    graf = org.grafico(g, PERIODO_MES, agora, ano=ano, mes=mes)
    assert graf["forma"] == "barras"
    return {int(b["rotulo"]): (b["feitas"], b["previstas"]) for b in graf["barras"]}


def com_grafico():
    org = Organizador()
    return org, org.criar_grafico("Hábitos", TIPO_ATIVIDADE)


# ---- Tags em Atividades ------------------------------------------------


def test_atividade_aceita_varias_tags_do_tipo_atividade():
    org, g1 = com_grafico()
    g2 = org.criar_grafico("Saúde", TIPO_ATIVIDADE)
    id_ = org.criar_atividade("Correr", TODOS, em(date(2026, 3, 1)), tags=[g1, g2, g1])
    a = org.obter_atividade(id_)
    assert a["tags"] == [g1, g2]
    assert a["tags_nomes"] == ["Hábitos", "Saúde"]


def test_atividade_recusa_tag_de_outro_tipo():
    org, _ = com_grafico()
    tarefa = org.criar_grafico("Estudo", TIPO_TAREFA)
    with pytest.raises(RegraViolada, match="Tarefa"):
        org.criar_atividade("Correr", TODOS, em(date(2026, 3, 1)), tags=[tarefa])
    id_ = org.criar_atividade("Correr", TODOS, em(date(2026, 3, 1)))
    with pytest.raises(RegraViolada):
        org.editar_atividade(id_, "Correr", TODOS, None, em(date(2026, 3, 1)), tags=[tarefa])
    with pytest.raises(RegraViolada):
        org.aplicar_tag(tarefa, id_)


def test_editar_atividade_troca_ou_preserva_tags():
    org, g1 = com_grafico()
    g2 = org.criar_grafico("Saúde", TIPO_ATIVIDADE)
    id_ = org.criar_atividade("Correr", TODOS, em(date(2026, 3, 1)), tags=[g1])
    org.editar_atividade(id_, "Correr", TODOS, None, em(date(2026, 3, 2)))
    assert org.obter_atividade(id_)["tags"] == [g1]
    org.editar_atividade(id_, "Correr", TODOS, None, em(date(2026, 3, 2)), tags=[g2])
    assert org.obter_atividade(id_)["tags"] == [g2]
    org.editar_atividade(id_, "Correr", TODOS, None, em(date(2026, 3, 2)), tags=[])
    assert org.obter_atividade(id_)["tags"] == []


def test_apagar_grafico_remove_tag_da_atividade():
    org, g = com_grafico()
    id_ = org.criar_atividade("Correr", TODOS, em(date(2026, 3, 1)), tags=[g])
    org.apagar_grafico(g)
    assert org.obter_atividade(id_)["tags"] == []


def test_atividade_sem_a_tag_nao_conta():
    org, g = com_grafico()
    org.criar_atividade("Correr", TODOS, em(date(2026, 3, 1)))
    graf = org.grafico(g, PERIODO_ANO, em(date(2026, 3, 10)))
    assert contagem(graf, "mar") == (0, 0)


# ---- "Todos os dias" ---------------------------------------------------


def test_todos_os_dias_por_dia_mes_e_ano():
    org, g = com_grafico()
    qua = date(2026, 3, 4)  # quarta-feira
    id_ = org.criar_atividade("Correr", TODOS, em(qua, 10), tags=[g])
    sex = date(2026, 3, 6)
    org.marcar_ocorrencia(id_, qua, em(sex))
    org.marcar_ocorrencia(id_, qua + DIA, em(sex))

    dias = por_dia(org, g, em(sex))
    assert dias[3] == (0, 0)  # antes da criação
    assert dias[4] == (1, 1)
    assert dias[5] == (1, 1)
    assert dias[6] == (0, 1)  # hoje, ainda não feita
    assert dias[7] == (0, 1)  # resto da Semana atual
    assert dias[8] == (0, 0)  # Semanas futuras não contam

    graf = org.grafico(g, PERIODO_MES, em(sex))
    barra = graf["barras"][3]
    assert barra["porcentagem"] == 100
    assert graf["barras"][2]["porcentagem"] is None

    assert contagem(org.grafico(g, PERIODO_ANO, em(sex)), "mar") == (2, 4)
    assert contagem(org.grafico(g, PERIODO_TUDO, em(sex)), "2026") == (2, 4)


# ---- "Dias", edição e arquivamento -------------------------------------


def test_dias_respeita_versao_vigente_e_arquivamento():
    org, g = com_grafico()
    dom = date(2026, 3, 1)
    id_ = org.criar_atividade("Inglês", {"modo": "dias", "dias": [1, 3]}, em(dom), tags=[g])
    # Edita na terça: a partir de quarta, só sexta.
    org.marcar_ocorrencia(id_, date(2026, 3, 2), em(date(2026, 3, 3)))
    org.editar_atividade(id_, "Inglês", {"modo": "dias", "dias": [5]}, None, em(date(2026, 3, 3)))
    org.marcar_ocorrencia(id_, date(2026, 3, 13), em(date(2026, 3, 13)))
    org.arquivar_atividade(id_, em(date(2026, 3, 13), 20))  # o dia do arquivamento conta

    dias = por_dia(org, g, em(date(2026, 3, 25)))
    assert dias[2] == (1, 1)   # segunda, versão antiga
    assert dias[4] == (0, 0)   # quarta: já vale a versão nova
    assert dias[6] == (0, 1)   # sexta
    assert dias[13] == (1, 1)  # sexta do arquivamento
    assert dias[20] == (0, 0)  # depois do arquivamento
    assert sum(f for f, _ in dias.values()) == 2
    assert sum(p for _, p in dias.values()) == 3


# ---- "N vezes" ---------------------------------------------------------


def test_n_vezes_previstas_nos_encaixes_e_resto_no_sabado():
    org, g = com_grafico()
    dom = date(2026, 3, 15)
    id_ = org.criar_atividade("Academia", {"modo": "n_vezes", "n": 3}, em(dom), tags=[g])
    org.encaixar_ocorrencia(id_, date(2026, 3, 16), OITO, em(dom))
    org.encaixar_ocorrencia(id_, date(2026, 3, 18), OITO, em(dom))
    ter = date(2026, 3, 17)
    org.marcar_ocorrencia(id_, date(2026, 3, 16), em(ter))
    org.marcar_ocorrencia(id_, ter, em(ter))

    dias = por_dia(org, g, em(ter))
    assert dias[15] == (0, 0)
    assert dias[16] == (1, 1)
    assert dias[17] == (1, 0)  # feita fora do encaixe: conta no dia em que foi feita
    assert dias[18] == (0, 1)
    assert dias[19] == (0, 0)
    assert dias[21] == (0, 1)  # sábado recebe as não encaixadas
    assert contagem(org.grafico(g, PERIODO_ANO, em(ter)), "mar") == (2, 3)

    # Semanas passadas mantêm a atribuição pelo histórico de encaixes.
    depois = em(date(2026, 4, 2))
    dias = por_dia(org, g, depois)
    assert dias[16] == (1, 1) and dias[18] == (0, 1) and dias[21] == (0, 1)
    assert dias[28] == (0, 3)  # Semana sem encaixes: tudo no sábado


def test_n_vezes_semana_da_criacao_e_edicao_no_meio_da_semana():
    org, g = com_grafico()
    qua = date(2026, 3, 18)
    id_ = org.criar_atividade("Ler", {"modo": "n_vezes", "n": 5}, em(qua), tags=[g])
    assert por_dia(org, g, em(qua))[21] == (0, 4)  # min(5, 4 dias restantes)

    org2, g2 = com_grafico()
    dom = date(2026, 3, 15)
    id2 = org2.criar_atividade("Ler", {"modo": "n_vezes", "n": 3}, em(dom), tags=[g2])
    org2.encaixar_ocorrencia(id2, date(2026, 3, 16), OITO, em(dom))
    # Terça: passa a 1 vez a partir de quarta.
    org2.editar_atividade(id2, "Ler", {"modo": "n_vezes", "n": 1}, None, em(date(2026, 3, 17)))
    dias = por_dia(org2, g2, em(date(2026, 3, 25)))
    assert dias[16] == (0, 1)
    assert dias[21] == (0, 3)  # 2 do 1º trecho + 1 do 2º
    semana = sum(p for d, (_, p) in dias.items() if 15 <= d <= 21)
    assert semana == org2.previstas_na_semana(id2, dom) == 4


def test_n_vezes_com_horario_fixo_vai_todo_para_o_sabado():
    org, g = com_grafico()
    dom = date(2026, 3, 15)
    org.criar_atividade("Yoga", {"modo": "n_vezes", "n": 2}, em(dom), horario=time(7, 0), tags=[g])
    dias = por_dia(org, g, em(date(2026, 3, 30)))
    assert dias[21] == (0, 2) and dias[28] == (0, 2)
    assert sum(p for _, p in dias.values()) == 4


def test_n_vezes_arquivada_no_meio_da_semana_usa_o_sabado():
    org, g = com_grafico()
    dom = date(2026, 3, 15)
    id_ = org.criar_atividade("Ler", {"modo": "n_vezes", "n": 5}, em(dom), tags=[g])
    org.arquivar_atividade(id_, em(date(2026, 3, 16)))  # 2 dias ativos
    dias = por_dia(org, g, em(date(2026, 3, 30)))
    assert dias[21] == (0, 2)
    assert sum(p for _, p in dias.values()) == 2


# ---- Períodos ----------------------------------------------------------


def test_ano_e_all_time_atravessam_anos():
    org, g = com_grafico()
    ter = date(2025, 12, 30)
    id_ = org.criar_atividade("Correr", TODOS, em(ter), tags=[g])
    sex = date(2026, 1, 2)
    org.marcar_ocorrencia(id_, ter, em(sex))
    org.marcar_ocorrencia(id_, date(2026, 1, 1), em(sex))

    tudo = org.grafico(g, PERIODO_TUDO, em(sex))
    assert [b["rotulo"] for b in tudo["barras"]] == ["2025", "2026"]
    assert contagem(tudo, "2025") == (1, 2)
    assert contagem(tudo, "2026") == (1, 3)  # 1, 2 e 3 (sábado da Semana atual)

    assert contagem(org.grafico(g, PERIODO_ANO, em(sex), ano=2025), "dez") == (1, 2)
    assert contagem(org.grafico(g, PERIODO_ANO, em(sex)), "jan") == (1, 3)
    assert por_dia(org, g, em(sex), ano=2025, mes=12)[31] == (0, 1)


# ---- Web ---------------------------------------------------------------


@pytest.fixture
def cliente(tmp_path):
    caminho = tmp_path / "dados.json"
    return create_app(caminho).test_client(), RepositorioJSON(caminho)


def test_web_aplica_tags_em_atividades_e_mostra_barras(cliente):
    cli, repo = cliente
    cli.post("/graficos", data={"nome": "Hábitos", "tipo": "atividade"})
    cli.post("/graficos", data={"nome": "Estudo", "tipo": "tarefa"})
    org = Organizador(repo.carregar())
    g = org.listar_graficos(TIPO_ATIVIDADE)[0]["id"]

    html = cli.get("/atividades").get_data(as_text=True)
    assert f'value="{g}"' in html
    assert "Estudo" not in html  # Tags de Tarefa não aparecem

    resposta = cli.post("/atividades", data={"titulo": "Correr", "modo": "todos_os_dias", "tags": [g]})
    assert resposta.status_code == 302
    a = Organizador(repo.carregar()).listar_atividades()[0]
    assert a["tags"] == [g]
    assert "selo-tag" in cli.get("/atividades").get_data(as_text=True)

    html = cli.get(f"/atividades/{a['id']}/editar").get_data(as_text=True)
    assert "checked" in html.split(f'value="{g}"')[1].split(">")[0]
    cli.post(f"/atividades/{a['id']}/editar", data={"titulo": "Correr", "modo": "todos_os_dias"})
    assert Organizador(repo.carregar()).listar_atividades()[0]["tags"] == []

    html = cli.get("/graficos?periodo=mes").get_data(as_text=True)
    assert "chegam em breve" not in html
    assert "barra-contagem" in html


def test_web_tag_de_outro_tipo_e_recusada(cliente):
    cli, repo = cliente
    cli.post("/graficos", data={"nome": "Estudo", "tipo": "tarefa"})
    g = Organizador(repo.carregar()).listar_graficos()[0]["id"]
    resposta = cli.post("/atividades", data={"titulo": "Correr", "modo": "todos_os_dias", "tags": [g]})
    assert resposta.status_code == 422
    assert Organizador(repo.carregar()).listar_atividades() == []
