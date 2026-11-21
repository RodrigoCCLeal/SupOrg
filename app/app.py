"""Camada web (Flask): rotas finas que chamam a fachada e persistem o estado.

Nenhuma regra de negócio mora aqui.
"""

from datetime import datetime
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, url_for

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

    def agora():
        return datetime.now().replace(second=0, microsecond=0)

    def carregar(momento):
        """Carrega o estado, aplica `processar` e persiste se algo mudou."""
        estado = repositorio.carregar()
        org = Organizador(estado)
        org.processar(momento)
        if org.estado != estado:
            repositorio.salvar(org.estado)
        return org

    def ler_prazo(texto):
        texto = (texto or "").strip()
        if not texto:
            return None
        try:
            return datetime.fromisoformat(texto)
        except ValueError:
            raise RegraViolada("Prazo inválido: informe data e hora.")

    @app.template_filter("data_hora")
    def data_hora(texto):
        if not texto:
            return ""
        return datetime.fromisoformat(texto).strftime("%d/%m/%Y %H:%M")

    @app.template_filter("campo_data_hora")
    def campo_data_hora(texto):
        if not texto:
            return ""
        return datetime.fromisoformat(texto).strftime("%Y-%m-%dT%H:%M")

    def tela_inicio(erro=None, status=200):
        momento = agora()
        org = carregar(momento)
        html = render_template("inicio.html", tela=org.tela_inicial(momento), erro=erro)
        return html, status

    @app.get("/")
    def inicio():
        return tela_inicio()

    def tela_tarefas(erro=None, formulario=None, status=200):
        momento = agora()
        org = carregar(momento)
        html = render_template(
            "tarefas.html",
            tarefas=org.listar_tarefas(momento),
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
        momento = agora()
        org = carregar(momento)
        try:
            org.criar_tarefa(
                request.form.get("titulo", ""),
                request.form.get("dificuldade", ""),
                request.form.get("descricao", ""),
                prazo=ler_prazo(request.form.get("prazo")),
            )
        except RegraViolada as erro:
            return tela_tarefas(str(erro), request.form, status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("tarefas"))

    # Telas para as quais uma ação de Tarefa pode voltar (campo `voltar`).
    TELAS_DE_RETORNO = {"inicio": tela_inicio, "tarefas": tela_tarefas}

    def acao_tarefa(id_tarefa, acao):
        voltar = request.form.get("voltar", "tarefas")
        if voltar not in TELAS_DE_RETORNO:
            voltar = "tarefas"
        momento = agora()
        org = carregar(momento)
        try:
            acao(org, id_tarefa, momento)
        except RegraViolada as erro:
            return TELAS_DE_RETORNO[voltar](str(erro), status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for(voltar))

    @app.post("/tarefas/<id_tarefa>/concluir")
    def concluir_tarefa(id_tarefa):
        return acao_tarefa(id_tarefa, lambda org, i, m: org.concluir_tarefa(i, m))

    @app.post("/tarefas/<id_tarefa>/desmarcar")
    def desmarcar_tarefa(id_tarefa):
        return acao_tarefa(id_tarefa, lambda org, i, m: org.desmarcar_tarefa(i, m))

    @app.post("/tarefas/<id_tarefa>/apagar")
    def apagar_tarefa(id_tarefa):
        return acao_tarefa(id_tarefa, lambda org, i, m: org.apagar_tarefa(i))

    def tela_editar(org, id_tarefa, erro=None, formulario=None, status=200):
        try:
            tarefa = org.obter_tarefa(id_tarefa)
        except RegraViolada:
            abort(404)
        if formulario is None:
            formulario = {
                "titulo": tarefa["titulo"],
                "dificuldade": tarefa["dificuldade"],
                "descricao": tarefa["descricao"],
                "prazo": campo_data_hora(tarefa["prazo"]),
            }
        html = render_template(
            "editar_tarefa.html",
            tarefa=tarefa,
            dificuldades=list(DIFICULDADES),
            erro=erro,
            formulario=formulario,
        )
        return html, status

    @app.get("/tarefas/<id_tarefa>/editar")
    def editar_tarefa(id_tarefa):
        return tela_editar(carregar(agora()), id_tarefa)

    @app.post("/tarefas/<id_tarefa>/editar")
    def salvar_edicao_tarefa(id_tarefa):
        org = carregar(agora())
        try:
            org.editar_tarefa(
                id_tarefa,
                request.form.get("titulo", ""),
                request.form.get("dificuldade", ""),
                request.form.get("descricao", ""),
                prazo=ler_prazo(request.form.get("prazo")),
            )
        except RegraViolada as erro:
            return tela_editar(org, id_tarefa, str(erro), request.form, status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("tarefas"))

    def registrar_placeholder(endpoint, url, titulo):
        def tela():
            carregar(agora())
            return render_template("em_breve.html", titulo=titulo)

        app.add_url_rule(url, endpoint, tela)

    for endpoint, (url, titulo) in PLACEHOLDERS.items():
        registrar_placeholder(endpoint, url, titulo)

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
