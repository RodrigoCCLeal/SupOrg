"""Issue 09: arrastar e soltar no Planejar Semana.

O JavaScript (app/static/arrastar.js) só preenche `dia`/`hora` dos mesmos
formulários da issue 08 e os envia; aqui testamos a marcação que ele usa e
que as rotas aceitam exatamente as submissões que ele monta.
"""
import re
from datetime import date, time, timedelta
from pathlib import Path

import pytest

from app import create_app
from repositorio import RepositorioJSON

DIA = timedelta(days=1)
SCRIPT = Path(__file__).resolve().parent.parent / "static" / "arrastar.js"


def domingo_desta_semana():
    hoje = date.today()
    return hoje - timedelta(days=(hoje.weekday() + 1) % 7)


@pytest.fixture
def cliente(tmp_path):
    caminho = tmp_path / "dados.json"
    app = create_app(caminho)
    app.config["TESTING"] = True
    return app.test_client(), RepositorioJSON(caminho)


def criar_atividade(client, repo, **dados):
    client.post("/atividades", data=dados)
    return repo.carregar()["atividades"][-1]["id"]


def criar_tarefa(client, repo, titulo="Pagar conta"):
    client.post("/tarefas", data={"titulo": titulo, "dificuldade": "Fácil"})
    return repo.carregar()["tarefas"][-1]["id"]


def tags_com_classe(html, classe):
    return [t for t in re.findall(r"<[a-z]+[^>]*>", html) if re.search(rf'class="[^"]*\b{classe}\b', t)]


# ---- Marcação ---------------------------------------------------------


def test_pagina_inclui_o_script_de_arrastar(cliente):
    client, _ = cliente
    html = client.get("/planejar-semana").get_data(as_text=True)
    assert '<script src="/static/arrastar.js" defer></script>' in html
    r = client.get("/static/arrastar.js")
    assert r.status_code == 200
    r.close()


def test_so_o_planejar_semana_carrega_o_script(cliente):
    client, _ = cliente
    assert "arrastar.js" not in client.get("/").get_data(as_text=True)


def test_itens_encaixaveis_sao_arrastaveis(cliente):
    client, repo = cliente
    id_ = criar_atividade(client, repo, titulo="Nadar", modo="n_vezes", n="2")
    tarefa = criar_tarefa(client, repo)
    domingo = (domingo_desta_semana() + 7 * DIA).isoformat()
    client.post("/planejar-semana/ocorrencias/encaixar",
                data={"atividade_id": id_, "dia": domingo, "hora": "08:00"})
    client.post("/planejar-semana/tarefas/encaixar",
                data={"tarefa_id": tarefa, "dia": domingo})
    html = client.get("/planejar-semana?semana=proxima").get_data(as_text=True)
    encaixaveis = tags_com_classe(html, "encaixavel")
    # bandeja (1 Ocorrência restante) + Ocorrência encaixada + Tarefa encaixada
    assert len(encaixaveis) == 3
    assert all('draggable="true"' in t for t in encaixaveis)
    assert any('data-hora="08:00"' in t for t in encaixaveis)


def test_blocos_fixos_nao_sao_arrastaveis(cliente):
    client, repo = cliente
    criar_atividade(client, repo, titulo="Correr", modo="todos_os_dias", horario="07:00")
    hoje = date.today()
    client.post("/eventos", data={
        "titulo": "Reunião",
        "inicio": f"{hoje.isoformat()}T10:00",
        "termino": f"{hoje.isoformat()}T11:00",
    })
    html = client.get("/planejar-semana").get_data(as_text=True)
    fixos = tags_com_classe(html, "bloco-fixo")
    assert fixos and any("bloco-evento" in t for t in fixos)
    for t in fixos:
        assert "draggable" not in t and "encaixavel" not in t


def test_celulas_sao_alvos_de_soltar(cliente):
    client, _ = cliente
    html = client.get("/planejar-semana").get_data(as_text=True)
    assert len(re.findall(r'<td class="celula celula-tarefas" data-dia="\d{4}-\d\d-\d\d"', html)) == 7
    assert re.search(r'<td class="celula[^"]*" data-dia="\d{4}-\d\d-\d\d" data-hora="\d\d:00"', html)
    assert '<aside class="bandeja"' in html


def test_tela_continua_funcionando_sem_js_pelos_formularios(cliente):
    client, repo = cliente
    criar_atividade(client, repo, titulo="Nadar", modo="n_vezes", n="1")
    criar_tarefa(client, repo)
    html = client.get("/planejar-semana").get_data(as_text=True)
    assert 'class="form-planejamento form-encaixar-ocorrencia"' in html
    assert 'class="form-planejamento form-encaixar-tarefa"' in html
    # o único script é o de arrastar, externo e opcional
    assert html.count("<script") == 1


# ---- O script ---------------------------------------------------------


def test_script_e_js_puro_sem_framework():
    js = SCRIPT.read_text(encoding="utf-8")
    for proibido in ("import ", "require(", "jQuery", "$(", "React", "Vue", "http://", "https://"):
        assert proibido not in js
    for classe in ("form-encaixar-ocorrencia", "form-mover-ocorrencia",
                   "form-encaixar-tarefa", "form-desencaixar-ocorrencia",
                   "form-desencaixar-tarefa"):
        assert classe in js
    assert "dragstart" in js and "drop" in js


# ---- Submissões que o JS faz ----------------------------------------


def test_soltar_ocorrencia_da_bandeja_encaixa_no_dia_e_hora(cliente):
    client, repo = cliente
    id_ = criar_atividade(client, repo, titulo="Nadar", modo="n_vezes", n="2")
    domingo = (domingo_desta_semana() + 7 * DIA).isoformat()
    # o JS envia os campos do formulário + dia/hora da célula solta
    r = client.post("/planejar-semana/ocorrencias/encaixar",
                    data={"atividade_id": id_, "semana": "proxima", "dia": domingo, "hora": "14:00"})
    assert r.status_code == 302
    assert repo.carregar()["planejamento"]["ocorrencias"] == [
        {"atividade_id": id_, "dia": domingo, "hora": "14:00"}
    ]


def test_arrastar_ocorrencia_de_dias_para_outro_dia_mostra_a_mensagem_do_dominio(cliente):
    client, repo = cliente
    id_ = criar_atividade(client, repo, titulo="Nadar", modo="todos_os_dias")
    domingo = domingo_desta_semana() + 7 * DIA
    client.post("/planejar-semana/ocorrencias/encaixar",
                data={"atividade_id": id_, "dia": domingo.isoformat(), "hora": "08:00"})
    r = client.post("/planejar-semana/ocorrencias/mover", data={
        "atividade_id": id_, "de": domingo.isoformat(), "dia": (domingo + DIA).isoformat(),
        "hora": "08:00", "semana": "proxima",
    })
    assert r.status_code == 422
    html = r.get_data(as_text=True)
    assert 'class="erro" role="alert"' in html and "presa ao seu dia" in html
    # a tela de recusa continua com o script, para seguir arrastando
    assert "arrastar.js" in html


def test_arrastar_ocorrencia_na_mesma_coluna_so_muda_a_hora(cliente):
    client, repo = cliente
    id_ = criar_atividade(client, repo, titulo="Nadar", modo="todos_os_dias")
    domingo = (domingo_desta_semana() + 7 * DIA).isoformat()
    client.post("/planejar-semana/ocorrencias/encaixar",
                data={"atividade_id": id_, "dia": domingo, "hora": "08:30"})
    r = client.post("/planejar-semana/ocorrencias/mover", data={
        "atividade_id": id_, "de": domingo, "dia": domingo, "hora": "15:30", "semana": "proxima",
    })
    assert r.status_code == 302
    assert repo.carregar()["planejamento"]["ocorrencias"][0]["hora"] == "15:30"


def test_arrastar_tarefa_para_um_dia_a_inclui_sem_hora(cliente):
    client, repo = cliente
    id_ = criar_tarefa(client, repo)
    dia = domingo_desta_semana().isoformat()
    r = client.post("/planejar-semana/tarefas/encaixar",
                    data={"tarefa_id": id_, "semana": "atual", "dia": dia})
    assert r.status_code == 302
    assert repo.carregar()["planejamento"]["tarefas"] == [{"tarefa_id": id_, "dia": dia}]


def test_soltar_na_bandeja_devolve(cliente):
    client, repo = cliente
    id_ = criar_tarefa(client, repo)
    dia = domingo_desta_semana().isoformat()
    client.post("/planejar-semana/tarefas/encaixar", data={"tarefa_id": id_, "dia": dia})
    r = client.post("/planejar-semana/tarefas/desencaixar", data={"tarefa_id": id_, "semana": "atual"})
    assert r.status_code == 302
    assert repo.carregar()["planejamento"]["tarefas"] == []


def test_soltar_ocorrencia_de_dia_fixo_em_outra_coluna_mostra_a_mensagem(cliente):
    # O JS envia `de` com o dia da Ocorrência arrastada; o servidor recusa
    # em vez de encaixar a Ocorrência do dia da coluna.
    client, repo = cliente
    id_ = criar_atividade(client, repo, titulo="Meditar", modo="todos_os_dias")
    domingo = domingo_desta_semana() + 7 * DIA
    r = client.post("/planejar-semana/ocorrencias/encaixar", data={
        "atividade_id": id_, "semana": "proxima", "dia": domingo.isoformat(),
        "de": (domingo + 2 * DIA).isoformat(), "hora": "14:00",
    })
    assert r.status_code == 422
    assert "presa ao seu dia" in r.get_data(as_text=True)
    assert repo.carregar()["planejamento"]["ocorrencias"] == []


def test_script_envia_o_dia_da_ocorrencia_arrastada_da_bandeja():
    js = SCRIPT.read_text(encoding="utf-8")
    assert re.search(r"trocas\.de\s*=\s*item\.dataset\.dia", js)
