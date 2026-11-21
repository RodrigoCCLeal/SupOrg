from datetime import date, datetime, timedelta

import pytest

from app import create_app
from organizador import (
    PERIODO_ANO,
    PERIODO_MES,
    PERIODO_TUDO,
    TIPO_ATIVIDADE,
    TIPO_EVENTO,
    TIPO_TAREFA,
    Organizador,
    RegraViolada,
)
from repositorio import RepositorioJSON

AGORA = datetime(2026, 3, 15, 12, 0)


def barra(grafico, rotulo):
    return next(b for b in grafico["barras"] if b["rotulo"] == rotulo)


def contagem(grafico, rotulo):
    b = barra(grafico, rotulo)
    return b["feitas"], b["previstas"]


def org_com_grafico(nome="Estudo", tipo=TIPO_TAREFA):
    org = Organizador()
    return org, org.criar_grafico(nome, tipo)


# ---- Criar Gráfico / Tag ----------------------------------------------


def test_criar_grafico_cria_tag_de_mesmo_nome_e_tipo():
    org, g = org_com_grafico("Exercício Físico")
    assert org.listar_graficos() == [{"id": g, "nome": "Exercício Físico", "tipo": TIPO_TAREFA}]
    assert org.listar_graficos(TIPO_TAREFA)[0]["id"] == g
    assert org.listar_graficos(TIPO_ATIVIDADE) == []


def test_nome_do_grafico_e_obrigatorio():
    with pytest.raises(RegraViolada):
        Organizador().criar_grafico("   ", TIPO_TAREFA)


def test_nome_do_grafico_e_unico_sem_diferenciar_maiusculas():
    org, _ = org_com_grafico("Estudo")
    with pytest.raises(RegraViolada, match="Já existe"):
        org.criar_grafico("  ESTUDO ", TIPO_ATIVIDADE)


@pytest.mark.parametrize("tipo", [None, "", "outro", ["tarefa", "evento"]])
def test_grafico_exige_um_unico_tipo_valido(tipo):
    with pytest.raises(RegraViolada):
        Organizador().criar_grafico("X", tipo)


@pytest.mark.parametrize("tipo", [TIPO_TAREFA, TIPO_ATIVIDADE, TIPO_EVENTO])
def test_os_tres_tipos_sao_aceitos(tipo):
    org, g = org_com_grafico("X", tipo)
    assert org.obter_grafico(g)["tipo"] == tipo


# ---- Tags em Tarefas ---------------------------------------------------


def test_tarefa_aceita_varias_tags_do_tipo_tarefa():
    org = Organizador()
    a = org.criar_grafico("A", TIPO_TAREFA)
    b = org.criar_grafico("B", TIPO_TAREFA)
    t = org.criar_tarefa("T", "Fácil", tags=[a, b])
    tarefa = org.obter_tarefa(t)
    assert tarefa["tags"] == [a, b]
    assert tarefa["tags_nomes"] == ["A", "B"]


def test_tarefa_recusa_tag_de_outro_tipo():
    org = Organizador()
    atv = org.criar_grafico("Hábitos", TIPO_ATIVIDADE)
    with pytest.raises(RegraViolada, match="Atividade"):
        org.criar_tarefa("T", "Fácil", tags=[atv])
    t = org.criar_tarefa("T", "Fácil")
    with pytest.raises(RegraViolada):
        org.aplicar_tag(atv, t)
    with pytest.raises(RegraViolada):
        org.editar_tarefa(t, "T", "Fácil", tags=[atv])
    assert org.obter_tarefa(t)["tags"] == []


def test_tag_inexistente_e_recusada():
    org = Organizador()
    with pytest.raises(RegraViolada):
        org.criar_tarefa("T", "Fácil", tags=["nao-existe"])


def test_editar_tarefa_sem_tags_preserva_e_com_tags_substitui():
    org = Organizador()
    a = org.criar_grafico("A", TIPO_TAREFA)
    b = org.criar_grafico("B", TIPO_TAREFA)
    t = org.criar_tarefa("T", "Fácil", tags=[a])
    org.editar_tarefa(t, "T2", "Fácil")
    assert org.obter_tarefa(t)["tags"] == [a]
    org.editar_tarefa(t, "T2", "Fácil", tags=[b, b])
    assert org.obter_tarefa(t)["tags"] == [b]


def test_aplicar_e_remover_tag():
    org, g = org_com_grafico()
    t = org.criar_tarefa("T", "Fácil")
    org.aplicar_tag(g, t)
    org.aplicar_tag(g, t)  # idempotente
    assert org.obter_tarefa(t)["tags"] == [g]
    org.remover_tag(g, t)
    assert org.obter_tarefa(t)["tags"] == []


def test_registro_de_conclusao_guarda_as_tags():
    org, g = org_com_grafico()
    t = org.criar_tarefa("T", "Fácil", tags=[g])
    org.concluir_tarefa(t, AGORA)
    org.apagar_tarefa(t)
    assert org.listar_registros_conclusao()[0]["tags"] == [g]


# ---- Renomear e apagar Gráfico ----------------------------------------


def test_renomear_grafico_renomeia_a_tag():
    org, g = org_com_grafico("Estudo")
    t = org.criar_tarefa("T", "Fácil", tags=[g])
    org.renomear_grafico(g, "Leitura")
    assert org.obter_grafico(g)["nome"] == "Leitura"
    assert org.obter_tarefa(t)["tags_nomes"] == ["Leitura"]


def test_renomear_respeita_nome_unico_mas_aceita_mudar_caixa_do_proprio():
    org, g = org_com_grafico("Estudo")
    org.criar_grafico("Leitura", TIPO_TAREFA)
    with pytest.raises(RegraViolada):
        org.renomear_grafico(g, "leitura")
    org.renomear_grafico(g, "ESTUDO")
    assert org.obter_grafico(g)["nome"] == "ESTUDO"


def test_apagar_grafico_remove_tag_dos_itens_e_registros():
    org, g = org_com_grafico()
    outra = org.criar_grafico("Outra", TIPO_TAREFA)
    t1 = org.criar_tarefa("T1", "Fácil", tags=[g, outra])
    t2 = org.criar_tarefa("T2", "Fácil", tags=[g])
    org.concluir_tarefa(t2, AGORA)
    org.apagar_tarefa(t2)
    org.apagar_grafico(g)
    assert org.listar_graficos() == [{"id": outra, "nome": "Outra", "tipo": TIPO_TAREFA}]
    assert org.obter_tarefa(t1)["tags"] == [outra]
    assert org.listar_registros_conclusao()[0]["tags"] == []
    with pytest.raises(RegraViolada):
        org.obter_grafico(g)


# ---- Barras: Mês X -----------------------------------------------------


def test_mes_tem_uma_barra_por_dia():
    org, g = org_com_grafico()
    graf = org.grafico(g, PERIODO_MES, AGORA, ano=2026, mes=2)
    assert graf["forma"] == "barras"
    assert [b["rotulo"] for b in graf["barras"]] == [str(d) for d in range(1, 29)]
    assert graf["titulo_periodo"] == "Fevereiro de 2026"


def test_mes_conta_previstas_e_feitas_por_dia_do_prazo():
    org, g = org_com_grafico()
    feita = org.criar_tarefa("Feita", "Fácil", prazo=datetime(2026, 3, 10, 18, 0), tags=[g])
    org.criar_tarefa("Não feita", "Fácil", prazo=datetime(2026, 3, 10, 9, 0), tags=[g])
    org.criar_tarefa("Sem tag", "Fácil", prazo=datetime(2026, 3, 10, 9, 0))
    org.criar_tarefa("Outro mês", "Fácil", prazo=datetime(2026, 4, 10, 9, 0), tags=[g])
    org.concluir_tarefa(feita, datetime(2026, 3, 9, 8, 0))
    graf = org.grafico(g, PERIODO_MES, AGORA, ano=2026, mes=3)
    b = barra(graf, "10")
    assert (b["feitas"], b["previstas"], b["porcentagem"]) == (1, 2, 50)
    assert sum(x["previstas"] for x in graf["barras"]) == 2


def test_barra_sem_previstas_fica_vazia():
    org, g = org_com_grafico()
    b = barra(org.grafico(g, PERIODO_MES, AGORA, ano=2026, mes=3), "1")
    assert (b["feitas"], b["previstas"], b["porcentagem"]) == (0, 0, None)


def test_tarefa_sem_prazo_concluida_conta_na_data_da_conclusao():
    org, g = org_com_grafico()
    t = org.criar_tarefa("Sem prazo", "Fácil", tags=[g])
    org.criar_tarefa("Sem prazo pendente", "Fácil", tags=[g])
    org.concluir_tarefa(t, datetime(2026, 3, 12, 22, 0))
    graf = org.grafico(g, PERIODO_MES, AGORA, ano=2026, mes=3)
    assert contagem(graf, "12") == (1, 1)
    assert sum(x["previstas"] for x in graf["barras"]) == 1


def test_porcentagem_arredonda_meia_unidade_para_cima():
    org, g = org_com_grafico()
    prazo = datetime(2026, 3, 5, 10, 0)
    ids = [org.criar_tarefa(f"T{i}", "Fácil", prazo=prazo, tags=[g]) for i in range(8)]
    org.concluir_tarefa(ids[0], prazo)  # 1/8 = 12,5% -> 13
    b = barra(org.grafico(g, PERIODO_MES, AGORA, ano=2026, mes=3), "5")
    assert b["porcentagem"] == 13


def test_mes_padrao_e_o_de_agora():
    org, g = org_com_grafico()
    graf = org.grafico(g, PERIODO_MES, AGORA)
    assert (graf["ano"], graf["mes"]) == (2026, 3)
    assert len(graf["barras"]) == 31


# ---- Registros de conclusão --------------------------------------------


def test_registros_continuam_contando_depois_de_apagadas():
    org, g = org_com_grafico()
    prazo = datetime(2026, 1, 10, 18, 0)
    feita = org.criar_tarefa("Feita", "Fácil", prazo=prazo, tags=[g])
    org.criar_tarefa("Abandonada", "Fácil", prazo=prazo, tags=[g])
    org.concluir_tarefa(feita, datetime(2026, 1, 9, 10, 0))
    org.processar(datetime(2026, 3, 1, 0, 0))  # 7 dias da conclusão e 1 mês do prazo
    assert org.listar_tarefas() == []
    graf = org.grafico(g, PERIODO_MES, AGORA, ano=2026, mes=1)
    assert contagem(graf, "10") == (1, 2)


def test_apagada_manualmente_sem_conclusao_nao_conta():
    org, g = org_com_grafico()
    prazo = datetime(2026, 3, 10, 18, 0)
    t = org.criar_tarefa("Desisti", "Fácil", prazo=prazo, tags=[g])
    org.apagar_tarefa(t)
    assert contagem(org.grafico(g, PERIODO_MES, AGORA), "10") == (0, 0)


def test_apagada_manualmente_concluida_conta_como_feita():
    org, g = org_com_grafico()
    prazo = datetime(2026, 3, 10, 18, 0)
    t = org.criar_tarefa("Feita", "Fácil", prazo=prazo, tags=[g])
    org.concluir_tarefa(t, prazo)
    org.apagar_tarefa(t)
    assert contagem(org.grafico(g, PERIODO_MES, AGORA), "10") == (1, 1)


def test_registro_sem_prazo_conta_na_data_da_conclusao():
    org, g = org_com_grafico()
    t = org.criar_tarefa("Sem prazo", "Fácil", tags=[g])
    org.concluir_tarefa(t, datetime(2026, 2, 3, 10, 0))
    org.processar(datetime(2026, 2, 20, 0, 0))
    assert org.listar_tarefas() == []
    assert contagem(org.grafico(g, PERIODO_MES, AGORA, ano=2026, mes=2), "3") == (1, 1)


# ---- Barras: Ano X -----------------------------------------------------


def test_ano_tem_uma_barra_por_mes_somando_os_dias():
    org, g = org_com_grafico()
    a = org.criar_tarefa("A", "Fácil", prazo=datetime(2026, 3, 1, 9, 0), tags=[g])
    org.criar_tarefa("B", "Fácil", prazo=datetime(2026, 3, 31, 9, 0), tags=[g])
    org.criar_tarefa("C", "Fácil", prazo=datetime(2025, 3, 31, 9, 0), tags=[g])
    org.concluir_tarefa(a, datetime(2026, 3, 1, 8, 0))
    graf = org.grafico(g, PERIODO_ANO, AGORA, ano=2026)
    assert [b["rotulo"] for b in graf["barras"]] == [
        "jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"
    ]
    assert contagem(graf, "mar") == (1, 2)
    assert contagem(graf, "jan") == (0, 0)
    assert graf["titulo_periodo"] == "2026"


# ---- Barras: All-Time --------------------------------------------------


def test_all_time_vai_do_primeiro_registro_ate_hoje():
    org, g = org_com_grafico()
    antiga = org.criar_tarefa("Antiga", "Fácil", prazo=datetime(2024, 5, 1, 9, 0), tags=[g])
    org.concluir_tarefa(antiga, datetime(2024, 5, 1, 8, 0))
    org.criar_tarefa("Atual", "Fácil", prazo=datetime(2026, 2, 1, 9, 0), tags=[g])
    org.processar(datetime(2026, 3, 15, 0, 0))  # Antiga vira Registro
    graf = org.grafico(g, PERIODO_TUDO, AGORA)
    assert [b["rotulo"] for b in graf["barras"]] == ["2024", "2025", "2026"]
    assert contagem(graf, "2024") == (1, 1)
    assert contagem(graf, "2025") == (0, 0)
    assert contagem(graf, "2026") == (0, 1)
    assert graf["titulo_periodo"] == "All-Time"


def test_all_time_sem_dados_mostra_o_ano_atual():
    org, g = org_com_grafico()
    graf = org.grafico(g, PERIODO_TUDO, AGORA)
    assert [b["rotulo"] for b in graf["barras"]] == ["2026"]


def test_periodo_invalido_e_recusado():
    org, g = org_com_grafico()
    with pytest.raises(RegraViolada):
        org.grafico(g, "semana", AGORA)
    with pytest.raises(RegraViolada):
        org.grafico(g, PERIODO_MES, AGORA, ano=2026, mes=13)


def test_graficos_do_dashboard_em_ordem_de_criacao():
    org = Organizador()
    org.criar_grafico("B", TIPO_TAREFA)
    org.criar_grafico("A", TIPO_TAREFA)
    assert [x["nome"] for x in org.graficos(PERIODO_ANO, AGORA)] == ["B", "A"]


# ---- Compatibilidade ---------------------------------------------------


def test_estado_antigo_sem_graficos_carrega():
    estado = Organizador().estado
    del estado["graficos"]
    assert Organizador(estado).listar_graficos() == []


# ---- Web ---------------------------------------------------------------


@pytest.fixture
def cliente(tmp_path):
    caminho = tmp_path / "dados.json"
    return create_app(caminho).test_client(), RepositorioJSON(caminho)


def test_web_cria_grafico_aplica_tag_e_mostra_barras(cliente):
    cli, repo = cliente
    resposta = cli.post("/graficos", data={"nome": "Estudo", "tipo": "tarefa"})
    assert resposta.status_code == 302
    org = Organizador(repo.carregar())
    g = org.listar_graficos()[0]["id"]

    cli.post("/tarefas", data={"titulo": "Ler", "dificuldade": "Fácil", "tags": [g]})
    org = Organizador(repo.carregar())
    assert org.listar_tarefas()[0]["tags"] == [g]

    html = cli.get("/graficos?periodo=ano").get_data(as_text=True)
    assert "Estudo" in html
    assert "barra" in html

    html = cli.get("/tarefas").get_data(as_text=True)
    assert "Estudo" in html


def test_web_nome_repetido_mostra_erro(cliente):
    cli, _ = cliente
    cli.post("/graficos", data={"nome": "Estudo", "tipo": "tarefa"})
    resposta = cli.post("/graficos", data={"nome": "estudo", "tipo": "evento"})
    assert resposta.status_code == 422
    assert "Já existe" in resposta.get_data(as_text=True)


def test_web_renomeia_e_apaga(cliente):
    cli, repo = cliente
    cli.post("/graficos", data={"nome": "Estudo", "tipo": "tarefa"})
    g = Organizador(repo.carregar()).listar_graficos()[0]["id"]
    assert cli.post(f"/graficos/{g}/renomear", data={"nome": "Leitura"}).status_code == 302
    assert Organizador(repo.carregar()).obter_grafico(g)["nome"] == "Leitura"
    assert cli.post(f"/graficos/{g}/apagar").status_code == 302
    assert Organizador(repo.carregar()).listar_graficos() == []


@pytest.mark.parametrize("query", ["", "?periodo=mes&mes=2026-02", "?periodo=all", "?periodo=ano&ano=2025"])
def test_web_periodos_respondem(cliente, query):
    cli, _ = cliente
    cli.post("/graficos", data={"nome": "Estudo", "tipo": "tarefa"})
    assert cli.get("/graficos" + query).status_code == 200
