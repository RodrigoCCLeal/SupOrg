import pytest

from organizador import Organizador, RegraViolada


def test_estado_vazio_nao_tem_tarefas():
    org = Organizador()
    assert org.listar_tarefas() == []


def test_criar_tarefa_aparece_na_lista():
    org = Organizador()
    org.criar_tarefa("Estudar cálculo", "Difícil", "Capítulo 3")

    tarefas = org.listar_tarefas()
    assert len(tarefas) == 1
    assert tarefas[0]["titulo"] == "Estudar cálculo"
    assert tarefas[0]["dificuldade"] == "Difícil"
    assert tarefas[0]["descricao"] == "Capítulo 3"
    assert tarefas[0]["id"]


def test_descricao_e_opcional():
    org = Organizador()
    org.criar_tarefa("Lavar louça", "Fácil")
    assert org.listar_tarefas()[0]["descricao"] == ""


def test_tarefas_tem_ids_distintos_e_mantem_ordem_de_criacao():
    org = Organizador()
    id1 = org.criar_tarefa("A", "Média")
    id2 = org.criar_tarefa("B", "Muito difícil")
    assert id1 != id2
    assert [t["titulo"] for t in org.listar_tarefas()] == ["A", "B"]


def test_titulo_e_aparado():
    org = Organizador()
    org.criar_tarefa("  Ler livro  ", "Fácil")
    assert org.listar_tarefas()[0]["titulo"] == "Ler livro"


@pytest.mark.parametrize("titulo", ["", "   ", None])
def test_titulo_vazio_e_recusado(titulo):
    org = Organizador()
    with pytest.raises(RegraViolada) as erro:
        org.criar_tarefa(titulo, "Fácil")
    assert "título" in str(erro.value).lower()
    assert org.listar_tarefas() == []


@pytest.mark.parametrize("dificuldade", ["", None, "Impossível"])
def test_dificuldade_invalida_e_recusada(dificuldade):
    org = Organizador()
    with pytest.raises(RegraViolada) as erro:
        org.criar_tarefa("Algo", dificuldade)
    assert "dificuldade" in str(erro.value).lower()
    assert org.listar_tarefas() == []


@pytest.mark.parametrize("dificuldade", ["Muito difícil", "Difícil", "Média", "Fácil"])
def test_aceita_as_quatro_dificuldades(dificuldade):
    org = Organizador()
    org.criar_tarefa("Algo", dificuldade)
    assert org.listar_tarefas()[0]["dificuldade"] == dificuldade


def test_estado_devolvido_reconstroi_a_fachada():
    org = Organizador()
    org.criar_tarefa("Persistir", "Média")
    outro = Organizador(org.estado)
    assert [t["titulo"] for t in outro.listar_tarefas()] == ["Persistir"]


def test_listar_tarefas_nao_expoe_estado_interno():
    org = Organizador()
    org.criar_tarefa("Original", "Média")
    org.listar_tarefas()[0]["titulo"] = "Alterado"
    assert org.listar_tarefas()[0]["titulo"] == "Original"


def test_modulo_de_regras_nao_importa_flask():
    import ast
    import pathlib

    import organizador

    fonte = pathlib.Path(organizador.__file__).read_text(encoding="utf-8")
    modulos = set()
    for no in ast.walk(ast.parse(fonte)):
        if isinstance(no, ast.Import):
            modulos.update(a.name.split(".")[0] for a in no.names)
        elif isinstance(no, ast.ImportFrom) and no.module:
            modulos.add(no.module.split(".")[0])
    assert "flask" not in modulos
