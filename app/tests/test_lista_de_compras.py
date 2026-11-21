from decimal import Decimal

import pytest

from app import create_app
from organizador import Organizador, RegraViolada
from repositorio import RepositorioJSON

# ---- Fachada: adicionar ---------------------------------------------


def test_estado_antigo_sem_lista_de_compras_e_aceito():
    org = Organizador({"versao": 1, "tarefas": []})
    assert org.listar_itens_compra() == []


def test_adicionar_item_so_com_nome():
    org = Organizador()
    id_ = org.adicionar_item_compra("  Café  ")
    assert org.listar_itens_compra() == [
        {"id": id_, "nome": "Café", "preco": None, "link": None}
    ]


def test_adicionar_item_com_preco_e_link():
    org = Organizador()
    id_ = org.adicionar_item_compra(
        "Fone", Decimal("199.90"), "https://loja.example.com/fone"
    )
    item = org.obter_item_compra(id_)
    assert item["preco"] == Decimal("199.90")
    assert item["link"] == "https://loja.example.com/fone"


def test_itens_em_ordem_de_cadastro():
    org = Organizador()
    org.adicionar_item_compra("B")
    org.adicionar_item_compra("A")
    assert [i["nome"] for i in org.listar_itens_compra()] == ["B", "A"]


@pytest.mark.parametrize("nome", ["", "   ", None])
def test_nome_vazio_recusado(nome):
    org = Organizador()
    with pytest.raises(RegraViolada, match="nome"):
        org.adicionar_item_compra(nome)
    assert org.listar_itens_compra() == []


@pytest.mark.parametrize(
    "preco, esperado",
    [
        (Decimal("0"), Decimal("0")),
        (Decimal("12.5"), Decimal("12.50")),
        (10, Decimal("10.00")),
        ("12,34", Decimal("12.34")),
        (" 7.5 ", Decimal("7.50")),
        ("", None),
        ("   ", None),
        (None, None),
    ],
)
def test_preco_aceito(preco, esperado):
    org = Organizador()
    id_ = org.adicionar_item_compra("Item", preco)
    assert org.obter_item_compra(id_)["preco"] == esperado


@pytest.mark.parametrize(
    "preco",
    [Decimal("-0.01"), -1, "-3", "abc", "1,2,3", "1.234,56", "NaN", "Infinity",
     "1.999", 1.5, True],
)
def test_preco_invalido_recusado(preco):
    org = Organizador()
    with pytest.raises(RegraViolada, match="preço"):
        org.adicionar_item_compra("Item", preco)
    assert org.listar_itens_compra() == []


@pytest.mark.parametrize(
    "link",
    ["http://exemplo.com", "https://exemplo.com/a?b=c", "  HTTPS://Exemplo.com  "],
)
def test_link_http_ou_https_aceito(link):
    org = Organizador()
    id_ = org.adicionar_item_compra("Item", link=link)
    assert org.obter_item_compra(id_)["link"] == link.strip()


@pytest.mark.parametrize(
    "link",
    ["ftp://exemplo.com", "javascript:alert(1)", "exemplo.com", "https://", "http:///x",
     "mailto:a@b.com"],
)
def test_link_invalido_recusado(link):
    org = Organizador()
    with pytest.raises(RegraViolada, match="link"):
        org.adicionar_item_compra("Item", link=link)
    assert org.listar_itens_compra() == []


def test_link_vazio_vira_none():
    org = Organizador()
    id_ = org.adicionar_item_compra("Item", link="   ")
    assert org.obter_item_compra(id_)["link"] is None


# ---- Fachada: editar e remover --------------------------------------


def test_editar_item():
    org = Organizador()
    id_ = org.adicionar_item_compra("Fone", "100", "https://a.example.com")
    org.editar_item_compra(id_, "Fone bom", "150,00", None)
    assert org.obter_item_compra(id_) == {
        "id": id_, "nome": "Fone bom", "preco": Decimal("150.00"), "link": None,
    }


def test_editar_invalido_nao_altera_nada():
    org = Organizador()
    id_ = org.adicionar_item_compra("Fone", "100", "https://a.example.com")
    with pytest.raises(RegraViolada):
        org.editar_item_compra(id_, "Outro", "100", "ftp://x")
    with pytest.raises(RegraViolada):
        org.editar_item_compra(id_, "", "100", None)
    with pytest.raises(RegraViolada):
        org.editar_item_compra(id_, "Outro", "-1", None)
    assert org.obter_item_compra(id_)["nome"] == "Fone"
    assert org.obter_item_compra(id_)["link"] == "https://a.example.com"


def test_remover_item():
    org = Organizador()
    a = org.adicionar_item_compra("A")
    b = org.adicionar_item_compra("B")
    org.remover_item_compra(a)
    assert [i["id"] for i in org.listar_itens_compra()] == [b]


def test_item_inexistente():
    org = Organizador()
    with pytest.raises(RegraViolada, match="não encontrado"):
        org.remover_item_compra("x")
    with pytest.raises(RegraViolada, match="não encontrado"):
        org.editar_item_compra("x", "A")
    with pytest.raises(RegraViolada, match="não encontrado"):
        org.obter_item_compra("x")


def test_persistencia_e_listagem_nao_expoe_estado():
    org = Organizador()
    id_ = org.adicionar_item_compra("Café", "12,90", "https://cafe.example.com")
    de_novo = Organizador(org.estado)
    assert de_novo.listar_itens_compra() == org.listar_itens_compra()
    de_novo.listar_itens_compra()[0]["nome"] = "Alterado"
    assert de_novo.obter_item_compra(id_)["nome"] == "Café"


def test_lista_de_compras_nao_mexe_em_xp():
    org = Organizador()
    org.adicionar_item_compra("Café", "12")
    assert org.saldo_xp() == 0


# ---- Web: tela Lista de Compras -------------------------------------


@pytest.fixture
def cliente(tmp_path):
    caminho = tmp_path / "dados.json"
    return create_app(caminho).test_client(), RepositorioJSON(caminho)


def test_web_tela_vazia(cliente):
    cli, _ = cliente
    resposta = cli.get("/lista-de-compras")
    assert resposta.status_code == 200
    html = resposta.get_data(as_text=True)
    assert "ainda não foi feita" not in html
    assert "Nenhum Item de compra" in html


def test_web_adicionar_item_e_exibir(cliente):
    cli, repo = cliente
    resposta = cli.post(
        "/lista-de-compras",
        data={"nome": "Fone", "preco": "1234,5", "link": "https://loja.example.com/fone"},
    )
    assert resposta.status_code == 302
    [item] = Organizador(repo.carregar()).listar_itens_compra()
    assert item["preco"] == Decimal("1234.50")
    html = cli.get("/lista-de-compras").get_data(as_text=True)
    assert "Fone" in html
    assert "R$ 1.234,50" in html
    assert 'href="https://loja.example.com/fone"' in html
    assert 'target="_blank"' in html
    assert 'rel="noopener noreferrer"' in html
    assert "Total" not in html


def test_web_item_sem_preco_nem_link(cliente):
    cli, repo = cliente
    resposta = cli.post("/lista-de-compras", data={"nome": "Pão", "preco": "", "link": ""})
    assert resposta.status_code == 302
    html = cli.get("/lista-de-compras").get_data(as_text=True)
    assert "Pão" in html
    assert 'target="_blank"' not in html


@pytest.mark.parametrize(
    "dados, mensagem",
    [
        ({"nome": "", "preco": "", "link": ""}, "nome"),
        ({"nome": "X", "preco": "-2", "link": ""}, "preço"),
        ({"nome": "X", "preco": "abc", "link": ""}, "preço"),
        ({"nome": "X", "preco": "", "link": "javascript:alert(1)"}, "link"),
    ],
)
def test_web_invalido_recusado(cliente, dados, mensagem):
    cli, repo = cliente
    resposta = cli.post("/lista-de-compras", data=dados)
    assert resposta.status_code == 422
    assert mensagem in resposta.get_data(as_text=True)
    assert Organizador(repo.carregar()).listar_itens_compra() == []


def test_web_editar_e_remover(cliente):
    cli, repo = cliente
    org = Organizador()
    id_ = org.adicionar_item_compra("Fone", "100")
    repo.salvar(org.estado)
    resposta = cli.post(
        f"/lista-de-compras/{id_}/editar",
        data={"nome": "Fone bom", "preco": "0", "link": "http://x.example.com"},
    )
    assert resposta.status_code == 302
    item = Organizador(repo.carregar()).obter_item_compra(id_)
    assert (item["nome"], item["preco"], item["link"]) == (
        "Fone bom", Decimal("0.00"), "http://x.example.com",
    )
    assert "R$ 0,00" in cli.get("/lista-de-compras").get_data(as_text=True)
    resposta = cli.post(f"/lista-de-compras/{id_}/editar", data={"nome": "", "preco": ""})
    assert resposta.status_code == 422
    resposta = cli.post(f"/lista-de-compras/{id_}/remover")
    assert resposta.status_code == 302
    assert Organizador(repo.carregar()).listar_itens_compra() == []
