from datetime import datetime, timedelta

import pytest

from app import create_app
from organizador import JANELA_PRESENCA, Organizador, RegraViolada
from repositorio import RepositorioJSON

INICIO = datetime(2026, 3, 10, 20, 0)
TERMINO = datetime(2026, 3, 10, 23, 0)
MINUTO = timedelta(minutes=1)
LIMITE = TERMINO + timedelta(days=7)


def novo_evento(org=None, xp=None):
    org = org or Organizador()
    id_ = org.criar_evento("Show", INICIO, TERMINO, xp=xp)
    return org, id_


# ---- Fachada: janela de Presença ------------------------------------


def test_janela_de_presenca_e_de_7_dias():
    assert JANELA_PRESENCA == timedelta(days=7)


def test_evento_novo_nao_tem_presenca():
    org, id_ = novo_evento()
    e = org.obter_evento(id_)
    assert e["presenca"] is False
    assert e["presente_em"] is None


def test_marcar_presenca_antes_do_inicio_e_recusado():
    org, id_ = novo_evento()
    with pytest.raises(RegraViolada, match="início"):
        org.marcar_presenca(id_, INICIO - MINUTO)
    assert org.obter_evento(id_)["presenca"] is False


@pytest.mark.parametrize("momento", [INICIO, TERMINO, LIMITE - MINUTO, LIMITE])
def test_marcar_presenca_dentro_da_janela(momento):
    org, id_ = novo_evento()
    org.marcar_presenca(id_, momento)
    e = org.obter_evento(id_)
    assert e["presenca"] is True
    assert datetime.fromisoformat(e["presente_em"]) == momento


def test_marcar_presenca_depois_de_termino_mais_7_dias_e_recusado():
    org, id_ = novo_evento()
    with pytest.raises(RegraViolada, match="7 dias"):
        org.marcar_presenca(id_, LIMITE + MINUTO)
    assert org.obter_evento(id_)["presenca"] is False


def test_marcar_presenca_duas_vezes_e_recusado():
    org, id_ = novo_evento()
    org.marcar_presenca(id_, INICIO)
    with pytest.raises(RegraViolada, match="já"):
        org.marcar_presenca(id_, INICIO + MINUTO)


@pytest.mark.parametrize("momento", [INICIO, TERMINO, LIMITE])
def test_desmarcar_presenca_dentro_da_janela(momento):
    org, id_ = novo_evento()
    org.marcar_presenca(id_, INICIO)
    org.desmarcar_presenca(id_, momento)
    e = org.obter_evento(id_)
    assert e["presenca"] is False
    assert e["presente_em"] is None


def test_desmarcar_presenca_antes_do_inicio_e_recusado():
    # Estado em que a Presença existe mas o Evento foi editado para o futuro.
    org, id_ = novo_evento()
    org.marcar_presenca(id_, INICIO)
    org.editar_evento(id_, "Show", INICIO + timedelta(days=1), TERMINO + timedelta(days=1))
    with pytest.raises(RegraViolada, match="início"):
        org.desmarcar_presenca(id_, INICIO + timedelta(days=1) - MINUTO)
    assert org.obter_evento(id_)["presenca"] is True


def test_desmarcar_presenca_depois_de_termino_mais_7_dias_e_recusado():
    org, id_ = novo_evento()
    org.marcar_presenca(id_, INICIO)
    with pytest.raises(RegraViolada, match="7 dias"):
        org.desmarcar_presenca(id_, LIMITE + MINUTO)
    assert org.obter_evento(id_)["presenca"] is True


def test_desmarcar_sem_presenca_e_recusado():
    org, id_ = novo_evento()
    with pytest.raises(RegraViolada, match="não"):
        org.desmarcar_presenca(id_, INICIO)


def test_presenca_em_evento_inexistente_e_recusada():
    org = Organizador()
    with pytest.raises(RegraViolada, match="não encontrado"):
        org.marcar_presenca("nada", INICIO)


@pytest.mark.parametrize(
    "momento, aberta",
    [
        (INICIO - MINUTO, False),
        (INICIO, True),
        (LIMITE, True),
        (LIMITE + MINUTO, False),
    ],
)
def test_listar_eventos_informa_se_a_janela_esta_aberta(momento, aberta):
    org, _ = novo_evento()
    (e,) = org.listar_eventos(momento)
    assert e["presenca_aberta"] is aberta
    (grupo,) = org.eventos_por_dia(agora=momento)
    assert grupo["eventos"][0]["presenca_aberta"] is aberta


def test_tela_inicial_informa_janela_de_presenca():
    org, _ = novo_evento()
    (e,) = org.tela_inicial(INICIO + MINUTO)["eventos"]
    assert e["presenca_aberta"] is True
    assert e["presenca"] is False


# ---- Fachada: XP do Evento ------------------------------------------


def test_evento_sem_xp_por_padrao():
    org, id_ = novo_evento()
    assert org.obter_evento(id_)["xp"] is None


def test_evento_com_xp_inteiro_positivo():
    org, id_ = novo_evento(xp=50)
    assert org.obter_evento(id_)["xp"] == 50


@pytest.mark.parametrize("xp", [0, -10, 2.5, "50", True])
def test_xp_invalido_e_recusado(xp):
    org = Organizador()
    with pytest.raises(RegraViolada, match="XP"):
        org.criar_evento("Show", INICIO, TERMINO, xp=xp)
    assert org.listar_eventos() == []


def test_editar_evento_preserva_xp_e_presenca():
    org, id_ = novo_evento(xp=30)
    org.marcar_presenca(id_, INICIO)
    org.editar_evento(id_, "Show 2", INICIO, TERMINO)
    e = org.obter_evento(id_)
    assert e["xp"] == 30
    assert e["presenca"] is True


def test_estado_antigo_sem_xp_e_presenca_e_aceito():
    estado = {
        "versao": 1,
        "tarefas": [],
        "eventos": [
            {
                "id": "a",
                "titulo": "Antigo",
                "inicio": INICIO.isoformat(),
                "termino": TERMINO.isoformat(),
                "descricao": "",
                "tags": [],
            }
        ],
    }
    org = Organizador(estado)
    e = org.obter_evento("a")
    assert e["xp"] is None
    assert e["presenca"] is False
    org.marcar_presenca("a", INICIO)
    assert Organizador(org.estado).obter_evento("a")["presenca"] is True


# ---- Web -------------------------------------------------------------


@pytest.fixture
def ambiente(tmp_path):
    caminho = tmp_path / "dados.json"
    app = create_app(caminho)
    app.config["TESTING"] = True
    return app.test_client(), RepositorioJSON(caminho)


def agora_real():
    return datetime.now().replace(second=0, microsecond=0)


def semear(repositorio, inicio, termino, xp=None):
    org = Organizador(repositorio.carregar())
    id_ = org.criar_evento("Reunião", inicio, termino, xp=xp)
    repositorio.salvar(org.estado)
    return id_


def presenca(repositorio, id_):
    return Organizador(repositorio.carregar()).obter_evento(id_)["presenca"]


def test_marcar_e_desmarcar_presenca_na_tela_eventos(ambiente):
    cliente, repositorio = ambiente
    agora = agora_real()
    id_ = semear(repositorio, agora - timedelta(hours=1), agora + timedelta(hours=1))
    html = cliente.get("/eventos").get_data(as_text=True)
    assert f"/eventos/{id_}/presenca" in html

    resposta = cliente.post(f"/eventos/{id_}/presenca", data={"voltar": "eventos"})
    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/eventos")
    assert presenca(repositorio, id_) is True
    html = cliente.get("/eventos").get_data(as_text=True)
    assert "Presente" in html
    assert f"/eventos/{id_}/desmarcar-presenca" in html

    resposta = cliente.post(f"/eventos/{id_}/desmarcar-presenca", data={"voltar": "eventos"})
    assert resposta.status_code == 302
    assert presenca(repositorio, id_) is False


def test_marcar_e_desmarcar_presenca_na_tela_inicial(ambiente):
    cliente, repositorio = ambiente
    agora = agora_real()
    id_ = semear(repositorio, agora - timedelta(minutes=1), agora + timedelta(minutes=1))
    html = cliente.get("/").get_data(as_text=True)
    assert f"/eventos/{id_}/presenca" in html

    resposta = cliente.post(f"/eventos/{id_}/presenca", data={"voltar": "inicio"})
    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith("/")
    assert presenca(repositorio, id_) is True
    assert f"/eventos/{id_}/desmarcar-presenca" in cliente.get("/").get_data(as_text=True)

    resposta = cliente.post(f"/eventos/{id_}/desmarcar-presenca", data={"voltar": "inicio"})
    assert resposta.status_code == 302
    assert presenca(repositorio, id_) is False


def test_presenca_fora_da_janela_mostra_erro_e_sem_botao(ambiente):
    cliente, repositorio = ambiente
    agora = agora_real()
    id_ = semear(repositorio, agora + timedelta(days=1), agora + timedelta(days=1, hours=1))
    html = cliente.get("/eventos").get_data(as_text=True)
    assert f"/eventos/{id_}/presenca" not in html

    resposta = cliente.post(f"/eventos/{id_}/presenca", data={"voltar": "eventos"})
    assert resposta.status_code == 422
    assert "início" in resposta.get_data(as_text=True)
    assert presenca(repositorio, id_) is False


def test_presenca_com_voltar_invalido_volta_para_eventos(ambiente):
    cliente, repositorio = ambiente
    agora = agora_real()
    id_ = semear(repositorio, agora - timedelta(hours=1), agora + timedelta(hours=1))
    resposta = cliente.post(f"/eventos/{id_}/presenca", data={"voltar": "http://mal"})
    assert resposta.headers["Location"].endswith("/eventos")


def test_criar_evento_com_xp_pela_tela(ambiente):
    cliente, repositorio = ambiente
    resposta = cliente.post(
        "/eventos",
        data={
            "titulo": "Palestra",
            "inicio": "2026-03-10T20:00",
            "termino": "2026-03-10T21:00",
            "xp": "40",
        },
    )
    assert resposta.status_code == 302
    (e,) = Organizador(repositorio.carregar()).listar_eventos()
    assert e["xp"] == 40
    assert "40 XP" in cliente.get("/eventos").get_data(as_text=True)


def test_criar_evento_sem_xp_pela_tela(ambiente):
    cliente, repositorio = ambiente
    cliente.post(
        "/eventos",
        data={"titulo": "Palestra", "inicio": "2026-03-10T20:00", "termino": "2026-03-10T21:00", "xp": ""},
    )
    (e,) = Organizador(repositorio.carregar()).listar_eventos()
    assert e["xp"] is None


@pytest.mark.parametrize("xp", ["0", "-5", "abc", "2.5"])
def test_criar_evento_com_xp_invalido_pela_tela(ambiente, xp):
    cliente, repositorio = ambiente
    resposta = cliente.post(
        "/eventos",
        data={"titulo": "Palestra", "inicio": "2026-03-10T20:00", "termino": "2026-03-10T21:00", "xp": xp},
    )
    assert resposta.status_code == 422
    assert "XP" in resposta.get_data(as_text=True)
    assert Organizador(repositorio.carregar()).listar_eventos() == []
