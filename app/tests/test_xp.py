from datetime import datetime, timedelta

import pytest

from app import create_app
from organizador import (
    ORIGEM_PRESENCA,
    ORIGEM_RESGATE,
    ORIGEM_TAREFA,
    Organizador,
    RegraViolada,
)
from repositorio import RepositorioJSON

AGORA = datetime(2026, 3, 10, 12, 0)
HORA = timedelta(hours=1)
DIA = timedelta(days=1)


@pytest.fixture(autouse=True)
def sem_conquistas(monkeypatch):
    """Isola o XP desta fatia do bônus das Conquistas (issue 15, ver test_conquistas.py)."""
    monkeypatch.setattr(Organizador, "_avaliar_conquistas", lambda self, agora: None)


def valores(org):
    return [l["valor"] for l in org.extrato_xp()]


# ---- Fachada: estado inicial ---------------------------------------


def test_sem_lancamentos_saldo_zero_e_extrato_vazio():
    org = Organizador()
    assert org.saldo_xp() == 0
    assert org.extrato_xp() == []


def test_estado_antigo_sem_xp_e_aceito():
    org = Organizador({"versao": 1, "tarefas": []})
    assert org.saldo_xp() == 0


# ---- Fachada: Tarefas ----------------------------------------------


@pytest.mark.parametrize(
    "dificuldade, xp",
    [("Muito difícil", 100), ("Difícil", 60), ("Média", 40), ("Fácil", 20)],
)
def test_concluir_tarefa_lanca_xp_da_dificuldade(dificuldade, xp):
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", dificuldade)
    org.concluir_tarefa(id_, AGORA)
    assert org.saldo_xp() == xp
    [lancamento] = org.extrato_xp()
    assert lancamento["valor"] == xp
    assert lancamento["data"] == AGORA.isoformat()
    assert lancamento["origem"] == ORIGEM_TAREFA
    assert "Estudar" in lancamento["descricao"]


def test_desmarcar_tarefa_estorna_com_lancamento_negativo():
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", "Difícil")
    org.concluir_tarefa(id_, AGORA)
    org.desmarcar_tarefa(id_, AGORA + HORA)
    assert org.saldo_xp() == 0
    assert valores(org) == [60, -60]
    estorno = org.extrato_xp()[-1]
    assert estorno["data"] == (AGORA + HORA).isoformat()
    assert estorno["origem"] == ORIGEM_TAREFA
    assert "Estorno" in estorno["descricao"]


def test_concluir_de_novo_apos_desmarcar_lanca_outra_vez():
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", "Fácil")
    org.concluir_tarefa(id_, AGORA)
    org.desmarcar_tarefa(id_, AGORA + HORA)
    org.concluir_tarefa(id_, AGORA + 2 * HORA)
    assert valores(org) == [20, -20, 20]
    assert org.saldo_xp() == 20


def test_estorno_devolve_o_xp_ganho_mesmo_se_dificuldade_mudou():
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", "Muito difícil")
    org.concluir_tarefa(id_, AGORA)
    org.editar_tarefa(id_, "Estudar", "Fácil")
    org.desmarcar_tarefa(id_, AGORA + HORA)
    assert valores(org) == [100, -100]
    assert org.saldo_xp() == 0


def test_conclusao_recusada_nao_lanca_xp():
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", "Fácil", prazo=AGORA)
    org.concluir_tarefa(id_, AGORA)
    with pytest.raises(RegraViolada):
        org.concluir_tarefa(id_, AGORA)
    with pytest.raises(RegraViolada):
        org.desmarcar_tarefa(id_, AGORA + HORA)  # prazo passou
    assert valores(org) == [20]


def test_apagar_manualmente_tarefa_concluida_mantem_o_xp():
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", "Média")
    org.concluir_tarefa(id_, AGORA)
    org.apagar_tarefa(id_)
    assert org.saldo_xp() == 40
    assert valores(org) == [40]
    assert "Estudar" in org.extrato_xp()[0]["descricao"]


def test_apagar_tarefa_nao_concluida_nao_mexe_no_xp():
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", "Média")
    org.apagar_tarefa(id_)
    assert org.extrato_xp() == []


def test_limpeza_automatica_mantem_o_xp():
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", "Média")
    org.concluir_tarefa(id_, AGORA)
    org.processar(AGORA + 8 * DIA)
    assert org.listar_tarefas() == []
    assert org.saldo_xp() == 40


def test_tarefas_somam_no_saldo():
    org = Organizador()
    a = org.criar_tarefa("A", "Muito difícil")
    b = org.criar_tarefa("B", "Fácil")
    org.concluir_tarefa(a, AGORA)
    org.concluir_tarefa(b, AGORA + HORA)
    assert org.saldo_xp() == 120
    assert [l["saldo"] for l in org.extrato_xp()] == [100, 120]


# ---- Fachada: Presença ----------------------------------------------


INICIO = datetime(2026, 3, 10, 20, 0)
TERMINO = datetime(2026, 3, 10, 23, 0)


def test_marcar_presenca_em_evento_com_xp_lanca_xp():
    org = Organizador()
    id_ = org.criar_evento("Show", INICIO, TERMINO, xp=35)
    org.marcar_presenca(id_, INICIO)
    assert org.saldo_xp() == 35
    [lancamento] = org.extrato_xp()
    assert lancamento["origem"] == ORIGEM_PRESENCA
    assert lancamento["data"] == INICIO.isoformat()
    assert "Show" in lancamento["descricao"]


def test_desmarcar_presenca_estorna_o_xp():
    org = Organizador()
    id_ = org.criar_evento("Show", INICIO, TERMINO, xp=35)
    org.marcar_presenca(id_, INICIO)
    org.desmarcar_presenca(id_, TERMINO)
    assert valores(org) == [35, -35]
    assert org.saldo_xp() == 0
    assert "Estorno" in org.extrato_xp()[-1]["descricao"]


def test_presenca_em_evento_sem_xp_nao_lanca_nada():
    org = Organizador()
    id_ = org.criar_evento("Show", INICIO, TERMINO)
    org.marcar_presenca(id_, INICIO)
    org.desmarcar_presenca(id_, TERMINO)
    assert org.extrato_xp() == []


def test_apagar_evento_com_presenca_mantem_o_xp():
    org = Organizador()
    id_ = org.criar_evento("Show", INICIO, TERMINO, xp=35)
    org.marcar_presenca(id_, INICIO)
    org.apagar_evento(id_)
    assert org.saldo_xp() == 35


# ---- Fachada: saldo negativo e formato do extrato --------------------


def test_saldo_pode_ficar_negativo():
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", "Muito difícil")
    org.concluir_tarefa(id_, AGORA)
    # Simula um Resgate (issue 16) gastando o XP ganho.
    org._lancar_xp(AGORA + HORA, ORIGEM_RESGATE, "resgate:teste", -100, "Resgate: Pizza")
    org.desmarcar_tarefa(id_, AGORA + 2 * HORA)
    assert org.saldo_xp() == -100
    assert valores(org) == [100, -100, -100]
    assert org.extrato_xp()[-1]["saldo"] == -100


def test_ajustar_xp_lanca_so_a_diferenca():
    """Base do recálculo da Semana fechada (issue 14): o extrato guarda ajustes."""
    org = Organizador()
    org._ajustar_xp(AGORA, "atividade", "atividade:x:2026-03-08", 50, "Semana")
    org._ajustar_xp(AGORA + DIA, "atividade", "atividade:x:2026-03-08", 75, "Recálculo")
    org._ajustar_xp(AGORA + DIA, "atividade", "atividade:x:2026-03-08", 75, "Recálculo")
    assert valores(org) == [50, 25]
    assert org._xp_da_referencia("atividade:x:2026-03-08") == 75


def test_extrato_e_cronologico_e_independe_de_copia():
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", "Fácil")
    org.concluir_tarefa(id_, AGORA)
    extrato = org.extrato_xp()
    extrato[0]["valor"] = 999
    assert org.saldo_xp() == 20
    assert set(org.extrato_xp()[0]) >= {"id", "data", "origem", "referencia", "descricao", "valor", "saldo"}


def test_extrato_sobrevive_a_persistencia():
    org = Organizador()
    id_ = org.criar_tarefa("Estudar", "Fácil")
    org.concluir_tarefa(id_, AGORA)
    de_novo = Organizador(org.estado)
    assert de_novo.saldo_xp() == 20
    assert de_novo.extrato_xp() == org.extrato_xp()


# ---- Web: tela Recompensas ------------------------------------------


@pytest.fixture
def cliente(tmp_path):
    caminho = tmp_path / "dados.json"
    return create_app(caminho).test_client(), RepositorioJSON(caminho)


def test_tela_recompensas_sem_xp(cliente):
    cli, _ = cliente
    resposta = cli.get("/recompensas")
    assert resposta.status_code == 200
    html = resposta.get_data(as_text=True)
    assert "Saldo" in html
    assert "Nenhum lançamento" in html
    assert "ainda não foi feita" not in html


def test_tela_recompensas_mostra_saldo_e_extrato(cliente):
    cli, repo = cliente
    org = Organizador()
    id_ = org.criar_tarefa("Correr 5 km", "Muito difícil")
    repo.salvar(org.estado)
    cli.post(f"/tarefas/{id_}/concluir")
    html = cli.get("/recompensas").get_data(as_text=True)
    assert 'class="saldo-xp"' in html
    assert "100 XP" in html
    assert "Correr 5 km" in html
    assert "+100" in html


def test_tela_recompensas_mostra_estorno_e_saldo_zero(cliente):
    cli, repo = cliente
    org = Organizador()
    id_ = org.criar_tarefa("Correr 5 km", "Fácil")
    repo.salvar(org.estado)
    cli.post(f"/tarefas/{id_}/concluir")
    cli.post(f"/tarefas/{id_}/desmarcar")
    html = cli.get("/recompensas").get_data(as_text=True)
    assert "−20" in html or "-20" in html
    assert "Estorno" in html
    assert Organizador(repo.carregar()).saldo_xp() == 0
