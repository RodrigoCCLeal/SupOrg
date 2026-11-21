from datetime import datetime, timedelta

import pytest

from app import create_app
from organizador import ORIGEM_RESGATE, ORIGEM_TAREFA, Organizador, RegraViolada
from repositorio import RepositorioJSON

AGORA = datetime(2026, 3, 10, 12, 0)
HORA = timedelta(hours=1)


@pytest.fixture(autouse=True)
def sem_conquistas(monkeypatch):
    """Isola o saldo do bônus das Conquistas (issue 15)."""
    monkeypatch.setattr(Organizador, "_avaliar_conquistas", lambda self, agora: None)


def com_saldo(xp, org=None):
    org = org or Organizador()
    org._lancar_xp(AGORA, ORIGEM_TAREFA, "tarefa:teste", xp, "Saldo de teste")
    return org


# ---- Fachada: cadastro ----------------------------------------------


def test_estado_antigo_sem_recompensas_e_aceito():
    org = Organizador({"versao": 1, "tarefas": []})
    assert org.listar_recompensas() == []
    assert org.listar_resgates() == []


def test_criar_recompensa():
    org = Organizador()
    id_ = org.criar_recompensa("  Pedir pizza  ", 150)
    assert org.listar_recompensas() == [{"id": id_, "nome": "Pedir pizza", "custo": 150}]
    assert org.obter_recompensa(id_)["custo"] == 150


@pytest.mark.parametrize("custo", [0, -10, 1.5, "100", None, True])
def test_custo_deve_ser_inteiro_positivo(custo):
    org = Organizador()
    with pytest.raises(RegraViolada, match="inteiro positivo"):
        org.criar_recompensa("Pizza", custo)
    assert org.listar_recompensas() == []


def test_nome_obrigatorio():
    org = Organizador()
    with pytest.raises(RegraViolada, match="nome"):
        org.criar_recompensa("   ", 10)


def test_editar_recompensa():
    org = Organizador()
    id_ = org.criar_recompensa("Pizza", 150)
    org.editar_recompensa(id_, "Pizza grande", 200)
    assert org.obter_recompensa(id_) == {"id": id_, "nome": "Pizza grande", "custo": 200}


def test_editar_valida_custo_sem_alterar():
    org = Organizador()
    id_ = org.criar_recompensa("Pizza", 150)
    with pytest.raises(RegraViolada, match="inteiro positivo"):
        org.editar_recompensa(id_, "Outra", 0)
    assert org.obter_recompensa(id_)["nome"] == "Pizza"


def test_apagar_recompensa():
    org = Organizador()
    id_ = org.criar_recompensa("Pizza", 150)
    org.apagar_recompensa(id_)
    assert org.listar_recompensas() == []
    with pytest.raises(RegraViolada, match="não encontrada"):
        org.obter_recompensa(id_)


def test_recompensa_inexistente():
    org = Organizador()
    with pytest.raises(RegraViolada, match="não encontrada"):
        org.resgatar("nao-existe", AGORA)


# ---- Fachada: Resgate -----------------------------------------------


def test_resgate_lanca_menos_custo_e_registra_resgate():
    org = com_saldo(200)
    id_ = org.criar_recompensa("Pizza", 150)
    id_resgate = org.resgatar(id_, AGORA + HORA)
    assert org.saldo_xp() == 50
    ultimo = org.extrato_xp()[-1]
    assert ultimo["valor"] == -150
    assert ultimo["origem"] == ORIGEM_RESGATE
    assert ultimo["referencia"] == f"resgate:{id_resgate}"
    assert ultimo["data"] == (AGORA + HORA).isoformat()
    assert "Pizza" in ultimo["descricao"]
    assert org.listar_resgates() == [
        {
            "id": id_resgate,
            "recompensa_id": id_,
            "nome": "Pizza",
            "custo": 150,
            "data": (AGORA + HORA).isoformat(),
        }
    ]


def test_resgate_com_saldo_exato_e_permitido():
    org = com_saldo(150)
    id_ = org.criar_recompensa("Pizza", 150)
    org.resgatar(id_, AGORA)
    assert org.saldo_xp() == 0


def test_resgate_sem_saldo_suficiente_e_recusado():
    org = com_saldo(100)
    id_ = org.criar_recompensa("Pizza", 150)
    with pytest.raises(RegraViolada, match="Saldo insuficiente"):
        org.resgatar(id_, AGORA)
    assert org.saldo_xp() == 100
    assert org.listar_resgates() == []


def test_resgate_com_saldo_negativo_e_recusado():
    org = com_saldo(-30)
    id_ = org.criar_recompensa("Café", 1)
    with pytest.raises(RegraViolada, match="Saldo insuficiente"):
        org.resgatar(id_, AGORA)


def test_mesma_recompensa_pode_ser_resgatada_varias_vezes():
    org = com_saldo(500)
    id_ = org.criar_recompensa("Pizza", 150)
    org.resgatar(id_, AGORA)
    org.resgatar(id_, AGORA + HORA)
    org.resgatar(id_, AGORA + 2 * HORA)
    assert org.saldo_xp() == 50
    assert len(org.listar_resgates()) == 3
    assert org.listar_recompensas()[0]["id"] == id_  # continua disponível
    with pytest.raises(RegraViolada, match="Saldo insuficiente"):
        org.resgatar(id_, AGORA + 3 * HORA)


def test_historico_preserva_nome_e_custo_do_momento():
    org = com_saldo(500)
    id_ = org.criar_recompensa("Pizza", 150)
    org.resgatar(id_, AGORA)
    org.editar_recompensa(id_, "Pizza grande", 200)
    org.resgatar(id_, AGORA + HORA)
    org.apagar_recompensa(id_)
    historico = org.listar_resgates()
    assert [(r["nome"], r["custo"]) for r in historico] == [("Pizza", 150), ("Pizza grande", 200)]
    assert org.saldo_xp() == 150


def test_recompensas_e_resgates_sobrevivem_a_persistencia():
    org = com_saldo(200)
    id_ = org.criar_recompensa("Pizza", 150)
    org.resgatar(id_, AGORA)
    de_novo = Organizador(org.estado)
    assert de_novo.listar_recompensas() == org.listar_recompensas()
    assert de_novo.listar_resgates() == org.listar_resgates()
    assert de_novo.saldo_xp() == 50


# ---- Web: tela Recompensas ------------------------------------------


@pytest.fixture
def cliente(tmp_path):
    caminho = tmp_path / "dados.json"
    return create_app(caminho).test_client(), RepositorioJSON(caminho)


def test_web_cadastrar_recompensa(cliente):
    cli, repo = cliente
    resposta = cli.post("/recompensas", data={"nome": "Pizza", "custo": "150"})
    assert resposta.status_code == 302
    [r] = Organizador(repo.carregar()).listar_recompensas()
    assert (r["nome"], r["custo"]) == ("Pizza", 150)
    html = cli.get("/recompensas").get_data(as_text=True)
    assert "Pizza" in html
    assert "150 XP" in html


@pytest.mark.parametrize("custo", ["", "0", "-5", "1.5", "abc"])
def test_web_custo_invalido_recusado(cliente, custo):
    cli, repo = cliente
    resposta = cli.post("/recompensas", data={"nome": "Pizza", "custo": custo})
    assert resposta.status_code == 422
    assert "inteiro positivo" in resposta.get_data(as_text=True)
    assert Organizador(repo.carregar()).listar_recompensas() == []


def test_web_editar_e_apagar_recompensa(cliente):
    cli, repo = cliente
    org = Organizador()
    id_ = org.criar_recompensa("Pizza", 150)
    repo.salvar(org.estado)
    resposta = cli.post(f"/recompensas/{id_}/editar", data={"nome": "Cinema", "custo": "80"})
    assert resposta.status_code == 302
    assert Organizador(repo.carregar()).obter_recompensa(id_)["nome"] == "Cinema"
    resposta = cli.post(f"/recompensas/{id_}/editar", data={"nome": "Cinema", "custo": "0"})
    assert resposta.status_code == 422
    resposta = cli.post(f"/recompensas/{id_}/apagar")
    assert resposta.status_code == 302
    assert Organizador(repo.carregar()).listar_recompensas() == []


def test_web_resgatar_e_historico(cliente):
    cli, repo = cliente
    org = com_saldo(200)
    id_ = org.criar_recompensa("Pizza", 150)
    repo.salvar(org.estado)
    resposta = cli.post(f"/recompensas/{id_}/resgatar")
    assert resposta.status_code == 302
    salvo = Organizador(repo.carregar())
    assert salvo.saldo_xp() == 50
    html = cli.get("/recompensas").get_data(as_text=True)
    assert "Histórico de Resgates" in html
    assert 'class="resgates"' in html
    assert "−150" in html


def test_web_resgate_sem_saldo_mostra_mensagem(cliente):
    cli, repo = cliente
    org = com_saldo(100)
    id_ = org.criar_recompensa("Pizza", 150)
    repo.salvar(org.estado)
    resposta = cli.post(f"/recompensas/{id_}/resgatar")
    assert resposta.status_code == 422
    assert "Saldo insuficiente" in resposta.get_data(as_text=True)
    assert Organizador(repo.carregar()).saldo_xp() == 100


def test_web_sem_recompensas_nem_resgates(cliente):
    cli, _ = cliente
    html = cli.get("/recompensas").get_data(as_text=True)
    assert "Nenhuma Recompensa cadastrada" in html
    assert "Nenhum Resgate ainda" in html
