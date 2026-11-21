"""Issue 12: Contador de Presenças (Gráficos do tipo Evento)."""

from datetime import datetime, timedelta

import pytest

from app import create_app
from organizador import (
    PERIODO_ANO,
    PERIODO_MES,
    PERIODO_TUDO,
    TIPO_ATIVIDADE,
    TIPO_EVENTO,
    Organizador,
    RegraViolada,
)
from repositorio import RepositorioJSON

HORA = timedelta(hours=1)


def com_grafico():
    org = Organizador()
    return org, org.criar_grafico("Shows", TIPO_EVENTO)


def evento_com_presenca(org, inicio, tags, presente=True):
    id_ = org.criar_evento("Show", inicio, inicio + HORA, tags=tags)
    if presente:
        org.marcar_presenca(id_, inicio)
    return id_


def total(org, g, periodo, agora, **kw):
    graf = org.grafico(g, periodo, agora, **kw)
    assert graf["forma"] == "contador"
    assert graf["barras"] == []
    return graf["total"]


# ---- Tags em Eventos ---------------------------------------------------


def test_evento_aceita_varias_tags_do_tipo_evento():
    org, g1 = com_grafico()
    g2 = org.criar_grafico("Cultura", TIPO_EVENTO)
    ini = datetime(2026, 3, 10, 20, 0)
    id_ = org.criar_evento("Show", ini, ini + HORA, tags=[g1, g2, g1])
    e = org.obter_evento(id_)
    assert e["tags"] == [g1, g2]
    assert e["tags_nomes"] == ["Shows", "Cultura"]


def test_evento_recusa_tag_de_outro_tipo():
    org, _ = com_grafico()
    outra = org.criar_grafico("Hábitos", TIPO_ATIVIDADE)
    ini = datetime(2026, 3, 10, 20, 0)
    with pytest.raises(RegraViolada, match="Atividade"):
        org.criar_evento("Show", ini, ini + HORA, tags=[outra])
    assert org.listar_eventos() == []


def test_editar_evento_substitui_ou_preserva_tags():
    org, g1 = com_grafico()
    g2 = org.criar_grafico("Cultura", TIPO_EVENTO)
    ini = datetime(2026, 3, 10, 20, 0)
    id_ = org.criar_evento("Show", ini, ini + HORA, tags=[g1])
    org.editar_evento(id_, "Show 2", ini, ini + HORA)
    assert org.obter_evento(id_)["tags"] == [g1]
    org.editar_evento(id_, "Show 2", ini, ini + HORA, tags=[g2])
    assert org.obter_evento(id_)["tags"] == [g2]
    org.editar_evento(id_, "Show 2", ini, ini + HORA, tags=[])
    assert org.obter_evento(id_)["tags"] == []


def test_editar_evento_recusa_tag_de_outro_tipo_sem_alterar():
    org, g1 = com_grafico()
    outra = org.criar_grafico("Hábitos", TIPO_ATIVIDADE)
    ini = datetime(2026, 3, 10, 20, 0)
    id_ = org.criar_evento("Show", ini, ini + HORA, tags=[g1])
    with pytest.raises(RegraViolada):
        org.editar_evento(id_, "Outro", ini, ini + HORA, tags=[outra])
    e = org.obter_evento(id_)
    assert e["tags"] == [g1]
    assert e["titulo"] == "Show"


def test_aplicar_e_remover_tag_em_evento():
    org, g = com_grafico()
    ini = datetime(2026, 3, 10, 20, 0)
    id_ = evento_com_presenca(org, ini, [])
    agora = datetime(2026, 3, 20, 12, 0)
    assert total(org, g, PERIODO_MES, agora) == 0
    org.aplicar_tag(g, id_)
    assert total(org, g, PERIODO_MES, agora) == 1
    org.remover_tag(g, id_)
    assert total(org, g, PERIODO_MES, agora) == 0


# ---- Contagem por período ----------------------------------------------


def test_contador_conta_presencas_por_inicio_no_periodo():
    org, g = com_grafico()
    outra = org.criar_grafico("Outros", TIPO_EVENTO)
    evento_com_presenca(org, datetime(2026, 3, 1, 0, 0), [g])  # primeiro instante do mês
    evento_com_presenca(org, datetime(2026, 3, 31, 23, 0), [g])  # último dia do mês
    evento_com_presenca(org, datetime(2026, 2, 28, 23, 30), [g])  # fevereiro (cruza p/ março)
    evento_com_presenca(org, datetime(2026, 4, 1, 10, 0), [g])  # abril
    evento_com_presenca(org, datetime(2025, 12, 31, 20, 0), [g])  # ano anterior
    evento_com_presenca(org, datetime(2026, 3, 15, 10, 0), [g], presente=False)  # sem Presença
    evento_com_presenca(org, datetime(2026, 3, 16, 10, 0), [outra])  # outra Tag
    agora = datetime(2026, 4, 5, 12, 0)

    assert total(org, g, PERIODO_MES, agora, ano=2026, mes=3) == 2
    assert total(org, g, PERIODO_MES, agora, ano=2026, mes=2) == 1
    assert total(org, g, PERIODO_MES, agora) == 1  # abril (mês de agora)
    assert total(org, g, PERIODO_ANO, agora) == 4
    assert total(org, g, PERIODO_ANO, agora, ano=2025) == 1
    assert total(org, g, PERIODO_TUDO, agora) == 5
    assert total(org, outra, PERIODO_MES, agora, ano=2026, mes=3) == 1


def test_contador_usa_o_inicio_e_nao_a_data_da_presenca():
    org, g = com_grafico()
    ini = datetime(2026, 3, 31, 20, 0)
    id_ = org.criar_evento("Show", ini, ini + HORA, tags=[g])
    org.marcar_presenca(id_, datetime(2026, 4, 3, 9, 0))  # marcada dias depois
    agora = datetime(2026, 4, 3, 9, 0)
    assert total(org, g, PERIODO_MES, agora, ano=2026, mes=3) == 1
    assert total(org, g, PERIODO_MES, agora, ano=2026, mes=4) == 0


def test_desmarcar_presenca_reduz_o_numero():
    org, g = com_grafico()
    ini = datetime(2026, 3, 10, 20, 0)
    a = evento_com_presenca(org, ini, [g])
    evento_com_presenca(org, ini + timedelta(days=1), [g])
    agora = datetime(2026, 3, 12, 12, 0)
    assert total(org, g, PERIODO_MES, agora) == 2
    org.desmarcar_presenca(a, agora)
    assert total(org, g, PERIODO_MES, agora) == 1


def test_evento_apagado_deixa_de_contar():
    org, g = com_grafico()
    a = evento_com_presenca(org, datetime(2026, 3, 10, 20, 0), [g])
    agora = datetime(2026, 3, 12, 12, 0)
    org.apagar_evento(a)
    assert total(org, g, PERIODO_MES, agora) == 0


def test_contador_vazio_e_zero_e_apagar_grafico_remove_tag():
    org, g = com_grafico()
    agora = datetime(2026, 3, 12, 12, 0)
    assert total(org, g, PERIODO_TUDO, agora) == 0
    id_ = evento_com_presenca(org, datetime(2026, 3, 10, 20, 0), [g])
    org.apagar_grafico(g)
    assert org.obter_evento(id_)["tags"] == []


def test_dashboard_mostra_contador_junto_dos_demais():
    org, g = com_grafico()
    evento_com_presenca(org, datetime(2026, 3, 10, 20, 0), [g])
    graficos = org.graficos(PERIODO_MES, datetime(2026, 3, 12, 12, 0))
    assert [(x["forma"], x["total"]) for x in graficos] == [("contador", 1)]


# ---- Web ---------------------------------------------------------------


@pytest.fixture
def cliente(tmp_path):
    caminho = tmp_path / "dados.json"
    return create_app(caminho).test_client(), RepositorioJSON(caminho)


def test_web_aplica_tags_em_eventos_e_mostra_contador(cliente):
    cli, repo = cliente
    cli.post("/graficos", data={"nome": "Shows", "tipo": "evento"})
    cli.post("/graficos", data={"nome": "Estudo", "tipo": "tarefa"})
    g = Organizador(repo.carregar()).listar_graficos(TIPO_EVENTO)[0]["id"]

    html = cli.get("/eventos").get_data(as_text=True)
    assert f'value="{g}"' in html
    assert "Estudo" not in html  # Tags de Tarefa não aparecem

    agora = datetime.now().replace(second=0, microsecond=0)
    ini = agora - HORA
    resposta = cli.post("/eventos", data={
        "titulo": "Show",
        "inicio": ini.strftime("%Y-%m-%dT%H:%M"),
        "termino": agora.strftime("%Y-%m-%dT%H:%M"),
        "tags": [g],
    })
    assert resposta.status_code == 302
    e = Organizador(repo.carregar()).listar_eventos()[0]
    assert e["tags"] == [g]
    assert "selo-tag" in cli.get("/eventos").get_data(as_text=True)

    html = cli.get(f"/eventos/{e['id']}/editar").get_data(as_text=True)
    assert "checked" in html.split(f'value="{g}"')[1].split(">")[0]

    cli.post(f"/eventos/{e['id']}/presenca", data={"voltar": "eventos"})
    html = cli.get("/graficos?periodo=all").get_data(as_text=True)
    assert "chegam em breve" not in html
    assert 'class="contador"' in html
    assert "<strong>1</strong>" in html

    cli.post(f"/eventos/{e['id']}/desmarcar-presenca", data={"voltar": "eventos"})
    html = cli.get("/graficos?periodo=all").get_data(as_text=True)
    assert "<strong>0</strong>" in html

    cli.post(f"/eventos/{e['id']}/editar", data={
        "titulo": "Show",
        "inicio": ini.strftime("%Y-%m-%dT%H:%M"),
        "termino": agora.strftime("%Y-%m-%dT%H:%M"),
    })
    assert Organizador(repo.carregar()).listar_eventos()[0]["tags"] == []


def test_web_tag_de_outro_tipo_e_recusada_em_evento(cliente):
    cli, repo = cliente
    cli.post("/graficos", data={"nome": "Estudo", "tipo": "tarefa"})
    g = Organizador(repo.carregar()).listar_graficos()[0]["id"]
    resposta = cli.post("/eventos", data={
        "titulo": "Show",
        "inicio": "2026-03-10T20:00",
        "termino": "2026-03-10T21:00",
        "tags": [g],
    })
    assert resposta.status_code == 422
    assert Organizador(repo.carregar()).listar_eventos() == []
