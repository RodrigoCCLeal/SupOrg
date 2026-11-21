from datetime import date, datetime, timedelta

import pytest

from app import create_app
from organizador import Organizador, RegraViolada
from repositorio import RepositorioJSON

AGORA = datetime(2026, 3, 10, 12, 0)
HORA = timedelta(hours=1)
MINUTO = timedelta(minutes=1)


def titulos(eventos):
    return [e["titulo"] for e in eventos]


def evento(org, titulo, inicio, termino, descricao=""):
    return org.criar_evento(titulo, inicio, termino, descricao)


# ---- Fachada: criação e validação -----------------------------------


def test_criar_evento_aparece_na_lista():
    org = Organizador()
    id_ = evento(org, "  Dentista ", AGORA, AGORA + HORA, " levar exames ")
    (e,) = org.listar_eventos()
    assert e["id"] == id_
    assert e["titulo"] == "Dentista"
    assert e["descricao"] == "levar exames"
    assert datetime.fromisoformat(e["inicio"]) == AGORA
    assert datetime.fromisoformat(e["termino"]) == AGORA + HORA
    assert e["sobreposicao"] is False


def test_termino_igual_ao_inicio_e_recusado():
    org = Organizador()
    with pytest.raises(RegraViolada, match="término"):
        evento(org, "X", AGORA, AGORA)
    assert org.listar_eventos() == []


def test_termino_antes_do_inicio_e_recusado():
    org = Organizador()
    with pytest.raises(RegraViolada, match="término"):
        evento(org, "X", AGORA, AGORA - MINUTO)


def test_titulo_vazio_e_recusado():
    org = Organizador()
    with pytest.raises(RegraViolada, match="título"):
        evento(org, "   ", AGORA, AGORA + HORA)


def test_inicio_e_termino_sao_obrigatorios():
    org = Organizador()
    with pytest.raises(RegraViolada, match="início"):
        evento(org, "X", None, AGORA)
    with pytest.raises(RegraViolada, match="término"):
        evento(org, "X", AGORA, None)


def test_listar_eventos_em_ordem_de_inicio():
    org = Organizador()
    evento(org, "B", AGORA + 2 * HORA, AGORA + 3 * HORA)
    evento(org, "A", AGORA, AGORA + HORA)
    assert titulos(org.listar_eventos()) == ["A", "B"]


# ---- Fachada: Sobreposição ------------------------------------------


def test_eventos_que_se_cruzam_podem_ser_criados_e_ambos_tem_aviso():
    org = Organizador()
    evento(org, "A", AGORA, AGORA + 2 * HORA)
    evento(org, "B", AGORA + HORA, AGORA + 3 * HORA)
    eventos = org.listar_eventos()
    assert titulos(eventos) == ["A", "B"]
    assert all(e["sobreposicao"] for e in eventos)


def test_eventos_encostados_nao_se_sobrepoem():
    org = Organizador()
    evento(org, "A", AGORA, AGORA + HORA)
    evento(org, "B", AGORA + HORA, AGORA + 2 * HORA)
    assert [e["sobreposicao"] for e in org.listar_eventos()] == [False, False]


def test_evento_contido_em_outro_se_sobrepoe():
    org = Organizador()
    evento(org, "Viagem", AGORA, AGORA + timedelta(days=3))
    evento(org, "Reunião", AGORA + timedelta(days=1), AGORA + timedelta(days=1) + HORA)
    evento(org, "Depois", AGORA + timedelta(days=3), AGORA + timedelta(days=4))
    marcados = {e["titulo"]: e["sobreposicao"] for e in org.listar_eventos()}
    assert marcados == {"Viagem": True, "Reunião": True, "Depois": False}


def test_sobreposicao_some_ao_editar_ou_apagar():
    org = Organizador()
    id_a = evento(org, "A", AGORA, AGORA + 2 * HORA)
    id_b = evento(org, "B", AGORA + HORA, AGORA + 3 * HORA)
    org.editar_evento(id_b, "B", AGORA + 2 * HORA, AGORA + 3 * HORA)
    assert [e["sobreposicao"] for e in org.listar_eventos()] == [False, False]
    org.editar_evento(id_b, "B", AGORA + HORA, AGORA + 3 * HORA)
    org.apagar_evento(id_a)
    assert [e["sobreposicao"] for e in org.listar_eventos()] == [False]


# ---- Fachada: editar e apagar ---------------------------------------


def test_editar_evento():
    org = Organizador()
    id_ = evento(org, "Antigo", AGORA, AGORA + HORA)
    org.editar_evento(id_, "Novo", AGORA + HORA, AGORA + 2 * HORA, "detalhe")
    e = org.obter_evento(id_)
    assert e["titulo"] == "Novo"
    assert e["descricao"] == "detalhe"
    assert datetime.fromisoformat(e["inicio"]) == AGORA + HORA


def test_editar_com_termino_invalido_e_recusado_e_nada_muda():
    org = Organizador()
    id_ = evento(org, "A", AGORA, AGORA + HORA)
    with pytest.raises(RegraViolada, match="término"):
        org.editar_evento(id_, "B", AGORA, AGORA - HORA)
    assert org.obter_evento(id_)["titulo"] == "A"


def test_apagar_evento():
    org = Organizador()
    id_ = evento(org, "A", AGORA, AGORA + HORA)
    org.apagar_evento(id_)
    assert org.listar_eventos() == []


def test_evento_inexistente():
    org = Organizador()
    with pytest.raises(RegraViolada, match="Evento não encontrado"):
        org.obter_evento("nada")
    with pytest.raises(RegraViolada, match="Evento não encontrado"):
        org.editar_evento("nada", "X", AGORA, AGORA + HORA)
    with pytest.raises(RegraViolada, match="Evento não encontrado"):
        org.apagar_evento("nada")


# ---- Fachada: agrupamento por dia e vários dias ---------------------


def test_eventos_agrupados_por_dia_em_ordem():
    org = Organizador()
    evento(org, "Tarde", datetime(2026, 3, 10, 15), datetime(2026, 3, 10, 16))
    evento(org, "Manhã", datetime(2026, 3, 10, 9), datetime(2026, 3, 10, 10))
    evento(org, "Outro dia", datetime(2026, 3, 12, 9), datetime(2026, 3, 12, 10))
    grupos = org.eventos_por_dia()
    assert [g["dia"] for g in grupos] == [date(2026, 3, 10), date(2026, 3, 12)]
    assert titulos(grupos[0]["eventos"]) == ["Manhã", "Tarde"]
    assert titulos(grupos[1]["eventos"]) == ["Outro dia"]


def test_evento_de_varios_dias_aparece_em_cada_dia_que_toca():
    org = Organizador()
    evento(org, "Viagem", datetime(2026, 3, 10, 20), datetime(2026, 3, 13, 8))
    grupos = org.eventos_por_dia()
    assert [g["dia"] for g in grupos] == [
        date(2026, 3, 10),
        date(2026, 3, 11),
        date(2026, 3, 12),
        date(2026, 3, 13),
    ]
    assert all(titulos(g["eventos"]) == ["Viagem"] for g in grupos)


def test_evento_que_termina_a_meia_noite_nao_toca_o_dia_seguinte():
    org = Organizador()
    evento(org, "Festa", datetime(2026, 3, 10, 20), datetime(2026, 3, 11, 0, 0))
    assert [g["dia"] for g in org.eventos_por_dia()] == [date(2026, 3, 10)]


def test_eventos_por_dia_a_partir_de_um_dia():
    org = Organizador()
    evento(org, "Passado", datetime(2026, 3, 1, 9), datetime(2026, 3, 1, 10))
    evento(org, "Viagem", datetime(2026, 3, 8, 9), datetime(2026, 3, 11, 10))
    grupos = org.eventos_por_dia(a_partir_de=date(2026, 3, 10))
    assert [g["dia"] for g in grupos] == [date(2026, 3, 10), date(2026, 3, 11)]


# ---- Fachada: tela inicial ------------------------------------------


def test_tela_inicial_sem_eventos():
    assert Organizador().tela_inicial(AGORA)["eventos"] == []


def test_tela_inicial_mostra_eventos_que_tocam_hoje_em_ordem_de_horario():
    org = Organizador()
    evento(org, "Noite", datetime(2026, 3, 10, 21), datetime(2026, 3, 10, 22))
    evento(org, "Já passou", datetime(2026, 3, 10, 7), datetime(2026, 3, 10, 8))
    evento(org, "Viagem", datetime(2026, 3, 8, 9), datetime(2026, 3, 11, 10))
    evento(org, "Amanhã", datetime(2026, 3, 11, 9), datetime(2026, 3, 11, 10))
    evento(org, "Ontem até meia-noite", datetime(2026, 3, 9, 22), datetime(2026, 3, 10, 0))
    assert titulos(org.tela_inicial(AGORA)["eventos"]) == ["Viagem", "Já passou", "Noite"]


def test_tela_inicial_traz_aviso_de_sobreposicao():
    org = Organizador()
    evento(org, "A", datetime(2026, 3, 10, 9), datetime(2026, 3, 10, 11))
    evento(org, "B", datetime(2026, 3, 10, 10), datetime(2026, 3, 10, 12))
    evento(org, "C", datetime(2026, 3, 10, 12), datetime(2026, 3, 10, 13))
    avisos = {e["titulo"]: e["sobreposicao"] for e in org.tela_inicial(AGORA)["eventos"]}
    assert avisos == {"A": True, "B": True, "C": False}


def test_eventos_sobrevivem_ao_estado_serializado():
    org = Organizador()
    evento(org, "A", AGORA, AGORA + HORA)
    org.processar(AGORA + timedelta(days=400))
    recarregado = Organizador(org.estado)
    assert titulos(recarregado.listar_eventos()) == ["A"]


def test_estado_antigo_sem_eventos_e_aceito():
    estado = {"versao": 1, "tarefas": [], "registros_conclusao": [], "ultimo_processamento": None}
    assert Organizador(estado).listar_eventos() == []


# ---- Web -------------------------------------------------------------


@pytest.fixture
def ambiente(tmp_path):
    caminho = tmp_path / "dados.json"
    app = create_app(caminho)
    app.config["TESTING"] = True
    return app.test_client(), RepositorioJSON(caminho)


def agora_real():
    return datetime.now().replace(second=0, microsecond=0)


def test_criar_evento_pela_tela(ambiente):
    cliente, repositorio = ambiente
    resposta = cliente.post(
        "/eventos",
        data={
            "titulo": "Show",
            "inicio": "2026-03-10T20:00",
            "termino": "2026-03-10T23:00",
            "descricao": "",
        },
    )
    assert resposta.status_code == 302
    assert titulos(Organizador(repositorio.carregar()).listar_eventos()) == ["Show"]
    html = cliente.get("/eventos").get_data(as_text=True)
    assert "Show" in html
    assert "10/03/2026" in html


def test_criar_evento_com_termino_invalido_mostra_mensagem(ambiente):
    cliente, repositorio = ambiente
    resposta = cliente.post(
        "/eventos",
        data={"titulo": "Show", "inicio": "2026-03-10T20:00", "termino": "2026-03-10T19:00"},
    )
    assert resposta.status_code == 422
    html = resposta.get_data(as_text=True)
    assert "término" in html
    assert 'value="Show"' in html
    assert Organizador(repositorio.carregar()).listar_eventos() == []


def test_tela_eventos_mostra_sobreposicao(ambiente):
    cliente, repositorio = ambiente
    org = Organizador(repositorio.carregar())
    evento(org, "A", AGORA, AGORA + 2 * HORA)
    evento(org, "B", AGORA + HORA, AGORA + 3 * HORA)
    repositorio.salvar(org.estado)
    html = cliente.get("/eventos").get_data(as_text=True)
    assert html.count("Sobreposição") >= 2


def test_editar_e_apagar_evento_pela_tela(ambiente):
    cliente, repositorio = ambiente
    org = Organizador(repositorio.carregar())
    id_ = evento(org, "Antigo", AGORA, AGORA + HORA)
    repositorio.salvar(org.estado)

    html = cliente.get(f"/eventos/{id_}/editar").get_data(as_text=True)
    assert 'value="Antigo"' in html
    assert "2026-03-10T12:00" in html

    resposta = cliente.post(
        f"/eventos/{id_}/editar",
        data={"titulo": "Novo", "inicio": "2026-03-10T12:00", "termino": "2026-03-10T11:00"},
    )
    assert resposta.status_code == 422

    resposta = cliente.post(
        f"/eventos/{id_}/editar",
        data={"titulo": "Novo", "inicio": "2026-03-10T12:00", "termino": "2026-03-10T14:00"},
    )
    assert resposta.status_code == 302
    assert Organizador(repositorio.carregar()).obter_evento(id_)["titulo"] == "Novo"

    resposta = cliente.post(f"/eventos/{id_}/apagar")
    assert resposta.status_code == 302
    assert Organizador(repositorio.carregar()).listar_eventos() == []


def test_editar_evento_inexistente_da_404(ambiente):
    cliente, _ = ambiente
    assert cliente.get("/eventos/nada/editar").status_code == 404


def test_tela_inicial_mostra_eventos_de_hoje(ambiente):
    cliente, repositorio = ambiente
    hoje = agora_real().replace(hour=0, minute=0)
    org = Organizador(repositorio.carregar())
    evento(org, "Evento tarde", hoje + timedelta(hours=15), hoje + timedelta(hours=16))
    evento(org, "Evento manhã", hoje + timedelta(hours=9), hoje + timedelta(hours=16))
    evento(org, "Evento amanhã", hoje + timedelta(days=1, hours=9), hoje + timedelta(days=1, hours=10))
    repositorio.salvar(org.estado)
    html = cliente.get("/").get_data(as_text=True)
    assert "Evento manhã" in html
    assert "Evento tarde" in html
    assert "Evento amanhã" not in html
    assert html.index("Evento manhã") < html.index("Evento tarde")
    assert "Sobreposição" in html
