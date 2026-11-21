"""Camada web (Flask): rotas finas que chamam a fachada e persistem o estado.

Nenhuma regra de negócio mora aqui.
"""

from pathlib import Path

from flask import Flask, redirect, render_template, request, url_for

from organizador import DIFICULDADES, Organizador, RegraViolada
from repositorio import RepositorioJSON

CAMINHO_DADOS = Path(__file__).resolve().parent / "dados.json"

# (endpoint, rótulo) da navegação fixa.
NAVEGACAO = [
    ("tarefas", "Tarefas"),
    ("eventos", "Eventos"),
    ("atividades", "Atividades"),
    ("planejar_semana", "Planejar Semana"),
    ("graficos", "Gráficos"),
    ("recompensas", "Recompensas"),
    ("lista_de_compras", "Lista de Compras"),
]

# Telas ainda não implementadas: endpoint -> (url, título).
PLACEHOLDERS = {
    "eventos": ("/eventos", "Eventos"),
    "atividades": ("/atividades", "Atividades"),
    "planejar_semana": ("/planejar-semana", "Planejar Semana"),
    "graficos": ("/graficos", "Gráficos"),
    "recompensas": ("/recompensas", "Recompensas"),
    "lista_de_compras": ("/lista-de-compras", "Lista de Compras"),
}


def create_app(caminho_dados=CAMINHO_DADOS):
    app = Flask(__name__)
    repositorio = RepositorioJSON(caminho_dados)

    @app.context_processor
    def navegacao():
        return {"navegacao": NAVEGACAO}

    @app.get("/")
    def inicio():
        return render_template("inicio.html")

    def tela_tarefas(erro=None, formulario=None, status=200):
        org = Organizador(repositorio.carregar())
        html = render_template(
            "tarefas.html",
            tarefas=org.listar_tarefas(),
            dificuldades=list(DIFICULDADES),
            erro=erro,
            formulario=formulario or {},
        )
        return html, status

    @app.get("/tarefas")
    def tarefas():
        return tela_tarefas()

    @app.post("/tarefas")
    def criar_tarefa():
        org = Organizador(repositorio.carregar())
        try:
            org.criar_tarefa(
                request.form.get("titulo", ""),
                request.form.get("dificuldade", ""),
                request.form.get("descricao", ""),
            )
        except RegraViolada as erro:
            return tela_tarefas(str(erro), request.form, status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("tarefas"))

    def registrar_placeholder(endpoint, url, titulo):
        app.add_url_rule(
            url,
            endpoint,
            lambda: render_template("em_breve.html", titulo=titulo),
        )

    for endpoint, (url, titulo) in PLACEHOLDERS.items():
        registrar_placeholder(endpoint, url, titulo)

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
