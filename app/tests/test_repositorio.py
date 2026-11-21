import json

from organizador import Organizador
from repositorio import RepositorioJSON, VERSAO_FORMATO


def test_arquivo_ausente_equivale_a_estado_vazio(tmp_path):
    repo = RepositorioJSON(tmp_path / "dados.json")
    assert Organizador(repo.carregar()).listar_tarefas() == []


def test_ida_e_volta(tmp_path):
    caminho = tmp_path / "dados.json"
    org = Organizador()
    org.criar_tarefa("Comprar pão", "Fácil", "Integral")
    RepositorioJSON(caminho).salvar(org.estado)

    recarregado = Organizador(RepositorioJSON(caminho).carregar())
    assert recarregado.listar_tarefas() == org.listar_tarefas()


def test_arquivo_guarda_versao_de_formato_e_nao_deixa_temporario(tmp_path):
    caminho = tmp_path / "dados.json"
    RepositorioJSON(caminho).salvar(Organizador().estado)

    conteudo = json.loads(caminho.read_text(encoding="utf-8"))
    assert conteudo["versao"] == VERSAO_FORMATO
    assert [p.name for p in tmp_path.iterdir()] == ["dados.json"]


def test_salvar_sobrescreve_arquivo_existente(tmp_path):
    caminho = tmp_path / "dados.json"
    repo = RepositorioJSON(caminho)
    org = Organizador()
    org.criar_tarefa("Primeira", "Fácil")
    repo.salvar(org.estado)
    org.criar_tarefa("Segunda", "Média")
    repo.salvar(org.estado)

    assert len(Organizador(repo.carregar()).listar_tarefas()) == 2
