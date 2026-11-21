from datetime import datetime, timedelta

import pytest

from app import create_app
from organizador import Organizador
from repositorio import RepositorioJSON

AGORA = datetime(2026, 3, 10, 12, 0)
MINUTO = timedelta(minutes=1)
SETE_DIAS = timedelta(days=7)


def titulos(tarefas):
    return [t["titulo"] for t in tarefas]


# ---- Fachada: janela de 7 dias ---------------------------------------


def test_tela_inicial_vazia():
    tela = Organizador().tela_inicial(AGORA)
    assert tela["atrasadas"] == []
    assert tela["proximas"] == []


def test_tarefa_que_vence_em_ate_7_dias_aparece():
    org = Organizador()
    org.criar_tarefa("Amanhã", "Fácil", prazo=AGORA + timedelta(days=1))
    assert titulos(org.tela_inicial(AGORA)["proximas"]) == ["Amanhã"]


def test_limite_de_exatamente_7_dias_aparece():
    org = Organizador()
    org.criar_tarefa("No limite", "Fácil", prazo=AGORA + SETE_DIAS)
    assert titulos(org.tela_inicial(AGORA)["proximas"]) == ["No limite"]


def test_prazo_alem_de_7_dias_nao_aparece():
    org = Organizador()
    org.criar_tarefa("Longe", "Fácil", prazo=AGORA + SETE_DIAS + MINUTO)
    tela = org.tela_inicial(AGORA)
    assert tela["proximas"] == []
    assert tela["atrasadas"] == []


def test_tarefa_sem_prazo_nao_aparece():
    org = Organizador()
    org.criar_tarefa("Sem prazo", "Fácil")
    tela = org.tela_inicial(AGORA)
    assert tela["proximas"] == []
    assert tela["atrasadas"] == []


def test_prazo_exatamente_agora_ainda_nao_e_atrasada():
    org = Organizador()
    org.criar_tarefa("Agora", "Fácil", prazo=AGORA)
    tela = org.tela_inicial(AGORA)
    assert titulos(tela["proximas"]) == ["Agora"]
    assert tela["atrasadas"] == []


def test_tarefa_atrasada_aparece_separada():
    org = Organizador()
    org.criar_tarefa("Atrasada", "Fácil", prazo=AGORA - MINUTO)
    tela = org.tela_inicial(AGORA)
    assert titulos(tela["atrasadas"]) == ["Atrasada"]
    assert tela["atrasadas"][0]["atrasada"] is True
    assert tela["proximas"] == []


def test_tarefas_concluidas_nao_aparecem():
    org = Organizador()
    id_proxima = org.criar_tarefa("Feita", "Fácil", prazo=AGORA + timedelta(days=2))
    id_atrasada = org.criar_tarefa("Feita atrasada", "Fácil", prazo=AGORA - MINUTO)
    org.concluir_tarefa(id_proxima, AGORA - timedelta(hours=1))
    org.concluir_tarefa(id_atrasada, AGORA)
    tela = org.tela_inicial(AGORA)
    assert tela["proximas"] == []
    assert tela["atrasadas"] == []


# ---- Fachada: ordenação ----------------------------------------------


def test_proximas_ordenadas_por_prazo():
    org = Organizador()
    org.criar_tarefa("C", "Fácil", prazo=AGORA + timedelta(days=5))
    org.criar_tarefa("A", "Fácil", prazo=AGORA + timedelta(hours=2))
    org.criar_tarefa("B", "Fácil", prazo=AGORA + timedelta(days=1))
    assert titulos(org.tela_inicial(AGORA)["proximas"]) == ["A", "B", "C"]


def test_atrasadas_ordenadas_por_prazo():
    org = Organizador()
    org.criar_tarefa("Recente", "Fácil", prazo=AGORA - timedelta(hours=1))
    org.criar_tarefa("Antiga", "Fácil", prazo=AGORA - timedelta(days=10))
    org.criar_tarefa("Meio", "Fácil", prazo=AGORA - timedelta(days=2))
    assert titulos(org.tela_inicial(AGORA)["atrasadas"]) == ["Antiga", "Meio", "Recente"]


def test_tela_inicial_nao_altera_o_estado():
    org = Organizador()
    org.criar_tarefa("X", "Fácil", prazo=AGORA + timedelta(days=1))
    antes = org.estado
    tela = org.tela_inicial(AGORA)
    tela["proximas"][0]["titulo"] = "mexido"
    assert org.estado == antes


# ---- Web -------------------------------------------------------------


@pytest.fixture
def ambiente(tmp_path):
    caminho = tmp_path / "dados.json"
    app = create_app(caminho)
    app.config["TESTING"] = True
    return app.test_client(), RepositorioJSON(caminho)


def semear(repositorio, *tarefas):
    org = Organizador(repositorio.carregar())
    ids = [org.criar_tarefa(titulo, "Média", prazo=prazo) for titulo, prazo in tarefas]
    repositorio.salvar(org.estado)
    return ids


def test_tela_inicial_mostra_atrasadas_acima_das_proximas(ambiente):
    cliente, repositorio = ambiente
    agora = datetime.now().replace(second=0, microsecond=0)
    semear(
        repositorio,
        ("Tarefa próxima", agora + timedelta(days=2)),
        ("Tarefa atrasada", agora - timedelta(days=1)),
        ("Tarefa distante", agora + timedelta(days=30)),
        ("Tarefa sem prazo", None),
    )
    html = cliente.get("/").get_data(as_text=True)
    assert "Tarefa atrasada" in html
    assert "Tarefa próxima" in html
    assert "Tarefa distante" not in html
    assert "Tarefa sem prazo" not in html
    assert html.index("Tarefa atrasada") < html.index("Tarefa próxima")
    assert "item-atrasada" in html


def test_concluir_da_tela_inicial_volta_para_ela(ambiente):
    cliente, repositorio = ambiente
    agora = datetime.now().replace(second=0, microsecond=0)
    (id_,) = semear(repositorio, ("Concluir já", agora + timedelta(days=1)))
    html = cliente.get("/").get_data(as_text=True)
    assert f"/tarefas/{id_}/concluir" in html

    resposta = cliente.post(f"/tarefas/{id_}/concluir", data={"voltar": "inicio"})
    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/")

    org = Organizador(repositorio.carregar())
    assert org.obter_tarefa(id_)["concluida"] is True
    assert "Concluir já" not in cliente.get("/").get_data(as_text=True)


def test_concluir_da_tela_de_tarefas_continua_voltando_para_tarefas(ambiente):
    cliente, repositorio = ambiente
    (id_,) = semear(repositorio, ("Qualquer", None))
    resposta = cliente.post(f"/tarefas/{id_}/concluir")
    assert resposta.headers["Location"].endswith("/tarefas")


def test_voltar_desconhecido_cai_em_tarefas(ambiente):
    cliente, repositorio = ambiente
    (id_,) = semear(repositorio, ("Qualquer", None))
    resposta = cliente.post(
        f"/tarefas/{id_}/concluir", data={"voltar": "https://exemplo.com"}
    )
    assert resposta.headers["Location"].endswith("/tarefas")


def test_erro_ao_concluir_da_tela_inicial_mostra_tela_inicial(ambiente):
    cliente, _ = ambiente
    resposta = cliente.post("/tarefas/inexistente/concluir", data={"voltar": "inicio"})
    assert resposta.status_code == 422
    html = resposta.get_data(as_text=True)
    assert "Tarefa não encontrada." in html
    assert "<h1>Hoje</h1>" in html
