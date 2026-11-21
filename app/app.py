"""Camada web (Flask): rotas finas que chamam a fachada e persistem o estado.

Nenhuma regra de negócio mora aqui.
"""

from datetime import date, datetime, time
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, url_for

from organizador import (
    DIAS,
    DIFICULDADES,
    N_VEZES,
    NOMES_DIAS,
    ORIGENS_XP,
    PERIODO_ANO,
    PERIODO_MES,
    PERIODO_TUDO,
    TIPO_ATIVIDADE,
    TIPO_EVENTO,
    TIPO_TAREFA,
    TIPOS_GRAFICO,
    Organizador,
    RegraViolada,
    descrever_recorrencia,
    numero_do_dia,
)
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
PLACEHOLDERS = {}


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

    def ler_data_hora(texto, rotulo):
        texto = (texto or "").strip()
        if not texto:
            return None
        try:
            return datetime.fromisoformat(texto)
        except ValueError:
            raise RegraViolada(f"{rotulo} inválido: informe data e hora.")

    def ler_prazo(texto):
        return ler_data_hora(texto, "Prazo")

    @app.template_filter("data_hora")
    def data_hora(texto):
        if not texto:
            return ""
        return datetime.fromisoformat(texto).strftime("%d/%m/%Y %H:%M")

    @app.template_filter("hora")
    def hora(texto):
        if not texto:
            return ""
        return datetime.fromisoformat(texto).strftime("%H:%M")

    @app.template_filter("dia_semana")
    def dia_semana(dia):
        nomes = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
        return f"{nomes[dia.weekday()]}, {dia.strftime('%d/%m/%Y')}"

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

    def tags_marcadas(formulario):
        if hasattr(formulario, "getlist"):
            return formulario.getlist("tags")
        return formulario.get("tags", [])

    def tela_tarefas(erro=None, formulario=None, status=200):
        momento = agora()
        org = carregar(momento)
        formulario = formulario or {}
        html = render_template(
            "tarefas.html",
            tarefas=org.listar_tarefas(momento),
            dificuldades=list(DIFICULDADES),
            tags_disponiveis=org.listar_graficos(TIPO_TAREFA),
            tags_marcadas=tags_marcadas(formulario),
            erro=erro,
            formulario=formulario,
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
                tags=request.form.getlist("tags"),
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
                "tags": tarefa["tags"],
            }
        html = render_template(
            "editar_tarefa.html",
            tarefa=tarefa,
            dificuldades=list(DIFICULDADES),
            tags_disponiveis=org.listar_graficos(TIPO_TAREFA),
            tags_marcadas=tags_marcadas(formulario),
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
                tags=request.form.getlist("tags"),
            )
        except RegraViolada as erro:
            return tela_editar(org, id_tarefa, str(erro), request.form, status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("tarefas"))

    # ---- Eventos ----------------------------------------------------

    def ler_evento():
        return (
            request.form.get("titulo", ""),
            ler_data_hora(request.form.get("inicio"), "Início"),
            ler_data_hora(request.form.get("termino"), "Término"),
            request.form.get("descricao", ""),
        )

    def ler_xp(texto):
        texto = (texto or "").strip()
        if not texto:
            return None
        try:
            return int(texto)
        except ValueError:
            raise RegraViolada("XP inválido: informe um número inteiro positivo.")

    def tela_eventos(erro=None, formulario=None, status=200):
        momento = agora()
        org = carregar(momento)
        hoje = momento.date()
        grupos = org.eventos_por_dia(agora=momento)
        html = render_template(
            "eventos.html",
            proximos=[g for g in grupos if g["dia"] >= hoje],
            anteriores=[g for g in reversed(grupos) if g["dia"] < hoje],
            hoje=hoje,
            erro=erro,
            formulario=formulario or {},
            tags_disponiveis=org.listar_graficos(TIPO_EVENTO),
            tags_marcadas=tags_marcadas(formulario or {}),
        )
        return html, status

    @app.get("/eventos")
    def eventos():
        return tela_eventos()

    @app.post("/eventos")
    def criar_evento():
        org = carregar(agora())
        try:
            org.criar_evento(
                *ler_evento(),
                xp=ler_xp(request.form.get("xp")),
                tags=request.form.getlist("tags"),
            )
        except RegraViolada as erro:
            return tela_eventos(str(erro), request.form, status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("eventos"))

    def tela_editar_evento(org, id_evento, erro=None, formulario=None, status=200):
        try:
            evento = org.obter_evento(id_evento)
        except RegraViolada:
            abort(404)
        if formulario is None:
            formulario = {
                "titulo": evento["titulo"],
                "inicio": campo_data_hora(evento["inicio"]),
                "termino": campo_data_hora(evento["termino"]),
                "descricao": evento["descricao"],
                "tags": evento["tags"],
            }
        html = render_template(
            "editar_evento.html",
            evento=evento,
            erro=erro,
            formulario=formulario,
            tags_disponiveis=org.listar_graficos(TIPO_EVENTO),
            tags_marcadas=tags_marcadas(formulario),
        )
        return html, status

    @app.get("/eventos/<id_evento>/editar")
    def editar_evento(id_evento):
        return tela_editar_evento(carregar(agora()), id_evento)

    @app.post("/eventos/<id_evento>/editar")
    def salvar_edicao_evento(id_evento):
        org = carregar(agora())
        try:
            org.editar_evento(id_evento, *ler_evento(), tags=request.form.getlist("tags"))
        except RegraViolada as erro:
            return tela_editar_evento(org, id_evento, str(erro), request.form, status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("eventos"))

    @app.post("/eventos/<id_evento>/apagar")
    def apagar_evento(id_evento):
        org = carregar(agora())
        try:
            org.apagar_evento(id_evento)
        except RegraViolada as erro:
            return tela_eventos(str(erro), status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("eventos"))

    # Telas para as quais uma ação de Presença pode voltar (campo `voltar`).
    TELAS_DE_RETORNO_EVENTO = {"inicio": tela_inicio, "eventos": tela_eventos}

    def acao_presenca(id_evento, acao):
        voltar = request.form.get("voltar", "eventos")
        if voltar not in TELAS_DE_RETORNO_EVENTO:
            voltar = "eventos"
        momento = agora()
        org = carregar(momento)
        try:
            acao(org, id_evento, momento)
        except RegraViolada as erro:
            return TELAS_DE_RETORNO_EVENTO[voltar](str(erro), status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for(voltar))

    @app.post("/eventos/<id_evento>/presenca")
    def marcar_presenca(id_evento):
        return acao_presenca(id_evento, lambda org, i, m: org.marcar_presenca(i, m))

    @app.post("/eventos/<id_evento>/desmarcar-presenca")
    def desmarcar_presenca(id_evento):
        return acao_presenca(id_evento, lambda org, i, m: org.desmarcar_presenca(i, m))

    # ---- Atividades -------------------------------------------------

    app.add_template_filter(descrever_recorrencia, "recorrencia")

    def ler_atividade():
        """(título, Recorrência, horário) a partir do formulário."""
        modo = request.form.get("modo", "")
        recorrencia = {"modo": modo}
        if modo == N_VEZES:
            try:
                recorrencia["n"] = int(request.form.get("n", "").strip())
            except ValueError:
                raise RegraViolada('Em "N vezes por semana", N precisa ser um inteiro entre 1 e 7.')
        elif modo == DIAS:
            try:
                recorrencia["dias"] = [int(d) for d in request.form.getlist("dias")]
            except ValueError:
                raise RegraViolada("Dia da semana inválido na Recorrência.")
        texto = request.form.get("horario", "").strip()
        horario = None
        if texto:
            try:
                horario = time.fromisoformat(texto)
            except ValueError:
                raise RegraViolada("Horário inválido: informe hora e minuto.")
        return request.form.get("titulo", ""), recorrencia, horario

    def formulario_atividade(formulario):
        """Dicionário para os campos do formulário (aceita request.form)."""
        if formulario is None:
            return {"modo": "todos_os_dias", "n": "", "dias": [], "titulo": "", "horario": "", "tags": []}
        if hasattr(formulario, "getlist"):
            dados = formulario.to_dict()
            dados["dias"] = formulario.getlist("dias")
            dados["tags"] = formulario.getlist("tags")
            return dados
        return formulario

    def contexto_atividade(org, formulario):
        formulario = formulario_atividade(formulario)
        return {
            "formulario": formulario,
            "nomes_dias": NOMES_DIAS,
            "tags_disponiveis": org.listar_graficos(TIPO_ATIVIDADE),
            "tags_marcadas": formulario.get("tags", []),
        }

    def tela_atividades(erro=None, formulario=None, status=200):
        momento = agora()
        org = carregar(momento)
        atividades = org.listar_atividades(momento)
        html = render_template(
            "atividades.html",
            ativas=[a for a in atividades if not a["arquivada"]],
            arquivadas=[a for a in atividades if a["arquivada"]],
            erro=erro,
            **contexto_atividade(org, formulario),
        )
        return html, status

    @app.get("/atividades")
    def atividades():
        return tela_atividades()

    @app.post("/atividades")
    def criar_atividade():
        momento = agora()
        org = carregar(momento)
        try:
            titulo, recorrencia, horario = ler_atividade()
            org.criar_atividade(
                titulo, recorrencia, momento, horario=horario, tags=request.form.getlist("tags")
            )
        except RegraViolada as erro:
            return tela_atividades(str(erro), request.form, status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("atividades"))

    def tela_editar_atividade(org, momento, id_atividade, erro=None, formulario=None, status=200):
        try:
            atividade = org.obter_atividade(id_atividade, momento)
        except RegraViolada:
            abort(404)
        if formulario is None:
            versao = atividade["agendada"] or atividade["vigente"]
            rec = versao["recorrencia"]
            formulario = {
                "titulo": atividade["titulo"],
                "modo": rec["modo"],
                "n": str(rec.get("n", "")),
                "dias": [str(d) for d in rec.get("dias", [])],
                "horario": versao["horario"] or "",
                "tags": atividade["tags"],
            }
        html = render_template(
            "editar_atividade.html",
            atividade=atividade,
            erro=erro,
            **contexto_atividade(org, formulario),
        )
        return html, status

    @app.get("/atividades/<id_atividade>/editar")
    def editar_atividade(id_atividade):
        momento = agora()
        return tela_editar_atividade(carregar(momento), momento, id_atividade)

    @app.post("/atividades/<id_atividade>/editar")
    def salvar_edicao_atividade(id_atividade):
        momento = agora()
        org = carregar(momento)
        try:
            titulo, recorrencia, horario = ler_atividade()
            org.editar_atividade(
                id_atividade, titulo, recorrencia, horario, momento,
                tags=request.form.getlist("tags"),
            )
        except RegraViolada as erro:
            return tela_editar_atividade(
                org, momento, id_atividade, str(erro), request.form, status=422
            )
        repositorio.salvar(org.estado)
        return redirect(url_for("atividades"))

    @app.post("/atividades/<id_atividade>/arquivar")
    def arquivar_atividade(id_atividade):
        momento = agora()
        org = carregar(momento)
        try:
            org.arquivar_atividade(id_atividade, momento)
        except RegraViolada as erro:
            return tela_atividades(str(erro), status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("atividades"))

    # ---- Ocorrências ------------------------------------------------

    # Telas para as quais uma ação de Ocorrência pode voltar (campo `voltar`).
    TELAS_DE_RETORNO_OCORRENCIA = {"inicio": tela_inicio, "atividades": tela_atividades}

    def ler_dia(texto):
        try:
            return date.fromisoformat((texto or "").strip())
        except ValueError:
            raise RegraViolada("Dia inválido.")

    def acao_ocorrencia(id_atividade, acao):
        voltar = request.form.get("voltar", "atividades")
        if voltar not in TELAS_DE_RETORNO_OCORRENCIA:
            voltar = "atividades"
        momento = agora()
        org = carregar(momento)
        try:
            acao(org, id_atividade, ler_dia(request.form.get("dia")), momento)
        except RegraViolada as erro:
            return TELAS_DE_RETORNO_OCORRENCIA[voltar](str(erro), status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for(voltar))

    @app.post("/atividades/<id_atividade>/ocorrencia")
    def marcar_ocorrencia(id_atividade):
        return acao_ocorrencia(
            id_atividade, lambda org, i, d, m: org.marcar_ocorrencia(i, d, m)
        )

    @app.post("/atividades/<id_atividade>/desmarcar-ocorrencia")
    def desmarcar_ocorrencia(id_atividade):
        return acao_ocorrencia(
            id_atividade, lambda org, i, d, m: org.desmarcar_ocorrencia(i, d, m)
        )

    @app.template_filter("dia_curto")
    def dia_curto(dia):
        return f"{NOMES_DIAS[numero_do_dia(dia)]} {dia.strftime('%d/%m')}"

    # ---- Planejamento da semana -------------------------------------
    # Formulários de clicar e escolher (sem JavaScript, ADR 0001). O campo
    # `semana` ("atual" | "proxima") diz para qual Semana voltar.

    SEMANAS = ("atual", "proxima")

    def ler_semana(texto):
        return texto if texto in SEMANAS else "atual"

    def ler_hora(texto):
        texto = (texto or "").strip()
        if not texto:
            return None
        try:
            return time.fromisoformat(texto)
        except ValueError:
            raise RegraViolada("Hora inválida: informe hora e minuto.")

    def tela_planejar(semana="atual", erro=None, status=200):
        momento = agora()
        org = carregar(momento)
        atual, proxima = org.semanas_planejaveis(momento)
        plano = org.planejamento_semana(proxima if semana == "proxima" else atual, momento)
        html = render_template(
            "planejar_semana.html",
            plano=plano,
            semana=semana,
            hoje=momento.date(),
            erro=erro,
        )
        return html, status

    @app.get("/planejar-semana")
    def planejar_semana():
        return tela_planejar(ler_semana(request.args.get("semana")))

    def acao_planejamento(acao):
        semana = ler_semana(request.form.get("semana"))
        momento = agora()
        org = carregar(momento)
        try:
            acao(org, momento)
        except RegraViolada as erro:
            return tela_planejar(semana, str(erro), status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("planejar_semana", semana=semana))

    @app.post("/planejar-semana/ocorrencias/encaixar")
    def encaixar_ocorrencia():
        f = request.form
        # `de` (opcional) é o dia da Ocorrência arrastada da bandeja; sem JS ele
        # não é enviado e o dia vem só do formulário.
        de = ler_dia(f.get("de")) if f.get("de") else None
        return acao_planejamento(lambda org, m: org.encaixar_ocorrencia(
            f.get("atividade_id", ""), ler_dia(f.get("dia")), ler_hora(f.get("hora")), m,
            dia_da_ocorrencia=de,
        ))

    @app.post("/planejar-semana/ocorrencias/mover")
    def mover_ocorrencia():
        f = request.form
        return acao_planejamento(lambda org, m: org.mover_ocorrencia(
            f.get("atividade_id", ""), ler_dia(f.get("de")), ler_dia(f.get("dia")),
            ler_hora(f.get("hora")), m,
        ))

    @app.post("/planejar-semana/ocorrencias/desencaixar")
    def desencaixar_ocorrencia():
        f = request.form
        return acao_planejamento(lambda org, m: org.desencaixar_ocorrencia(
            f.get("atividade_id", ""), ler_dia(f.get("dia")), m
        ))

    @app.post("/planejar-semana/tarefas/encaixar")
    def encaixar_tarefa():
        f = request.form
        return acao_planejamento(lambda org, m: org.encaixar_tarefa(
            f.get("tarefa_id", ""), ler_dia(f.get("dia")), m
        ))

    @app.post("/planejar-semana/tarefas/desencaixar")
    def desencaixar_tarefa():
        f = request.form
        return acao_planejamento(lambda org, m: org.desencaixar_tarefa(f.get("tarefa_id", ""), m))

    # ---- Gráficos ---------------------------------------------------

    PERIODOS_WEB = {"mes": PERIODO_MES, "ano": PERIODO_ANO, "all": PERIODO_TUDO}

    def ler_periodo(momento):
        """(periodo_web, ano, mes) da query string; valores inválidos viram os de hoje."""
        args = request.args
        periodo = args.get("periodo", "mes")
        if periodo not in PERIODOS_WEB:
            periodo = "mes"
        ano, mes = momento.year, momento.month
        try:
            if periodo == "mes" and args.get("mes"):
                ano, mes = (int(x) for x in args["mes"].split("-"))
            elif periodo == "ano" and args.get("ano"):
                ano = int(args["ano"])
        except ValueError:
            ano, mes = momento.year, momento.month
        if not (1 <= ano <= 9999 and 1 <= mes <= 12):
            ano, mes = momento.year, momento.month
        return periodo, ano, mes

    def navegacao_periodo(periodo, ano, mes):
        """Query strings do período anterior e do seguinte (None em All-Time)."""
        if periodo == "mes":
            ant = (ano - 1, 12) if mes == 1 else (ano, mes - 1)
            prox = (ano + 1, 1) if mes == 12 else (ano, mes + 1)
            return (
                {"periodo": "mes", "mes": f"{ant[0]:04d}-{ant[1]:02d}"},
                {"periodo": "mes", "mes": f"{prox[0]:04d}-{prox[1]:02d}"},
            )
        if periodo == "ano":
            return {"periodo": "ano", "ano": ano - 1}, {"periodo": "ano", "ano": ano + 1}
        return None, None

    def tela_graficos(erro=None, formulario=None, status=200):
        momento = agora()
        org = carregar(momento)
        periodo, ano, mes = ler_periodo(momento)
        anterior, seguinte = navegacao_periodo(periodo, ano, mes)
        html = render_template(
            "graficos.html",
            graficos=org.graficos(PERIODOS_WEB[periodo], momento, ano=ano, mes=mes),
            tipos=TIPOS_GRAFICO,
            periodo=periodo,
            ano=ano,
            mes=mes,
            anterior=anterior,
            seguinte=seguinte,
            erro=erro,
            formulario=formulario or {},
        )
        return html, status

    @app.get("/graficos")
    def graficos():
        return tela_graficos()

    @app.post("/graficos")
    def criar_grafico():
        org = carregar(agora())
        try:
            org.criar_grafico(request.form.get("nome", ""), request.form.get("tipo", ""))
        except RegraViolada as erro:
            return tela_graficos(str(erro), request.form, status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("graficos"))

    def acao_grafico(acao):
        org = carregar(agora())
        try:
            acao(org)
        except RegraViolada as erro:
            return tela_graficos(str(erro), status=422)
        repositorio.salvar(org.estado)
        voltar = {k: v for k, v in request.form.items() if k in ("periodo", "mes", "ano") and v}
        return redirect(url_for("graficos", **voltar))

    @app.post("/graficos/<id_grafico>/renomear")
    def renomear_grafico(id_grafico):
        return acao_grafico(
            lambda org: org.renomear_grafico(id_grafico, request.form.get("nome", ""))
        )

    @app.post("/graficos/<id_grafico>/apagar")
    def apagar_grafico(id_grafico):
        return acao_grafico(lambda org: org.apagar_grafico(id_grafico))

    # ---- Recompensas (XP) --------------------------------------------

    @app.template_filter("xp_assinado")
    def xp_assinado(valor):
        return f"+{valor}" if valor > 0 else f"−{-valor}" if valor < 0 else "0"

    def tela_recompensas(erro=None, formulario=None, status=200):
        org = carregar(agora())
        html = render_template(
            "recompensas.html",
            saldo=org.saldo_xp(),
            extrato=list(reversed(org.extrato_xp())),
            origens=ORIGENS_XP,
            conquistas=org.conquistas(),
            lista_recompensas=org.listar_recompensas(),
            resgates=list(reversed(org.listar_resgates())),
            erro=erro,
            formulario=formulario or {},
        )
        return html, status

    def ler_custo(texto):
        try:
            return int((texto or "").strip())
        except ValueError:
            raise RegraViolada(
                "O custo da Recompensa deve ser um número inteiro positivo de XP."
            )

    def acao_recompensa(acao, formulario=None):
        momento = agora()
        org = carregar(momento)
        try:
            acao(org, momento)
        except RegraViolada as erro:
            return tela_recompensas(str(erro), formulario, status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("recompensas"))

    @app.get("/recompensas")
    def recompensas():
        return tela_recompensas()

    @app.post("/recompensas")
    def criar_recompensa():
        return acao_recompensa(
            lambda org, _: org.criar_recompensa(
                request.form.get("nome", ""), ler_custo(request.form.get("custo"))
            ),
            request.form,
        )

    @app.post("/recompensas/<id_recompensa>/editar")
    def editar_recompensa(id_recompensa):
        return acao_recompensa(
            lambda org, _: org.editar_recompensa(
                id_recompensa, request.form.get("nome", ""), ler_custo(request.form.get("custo"))
            )
        )

    @app.post("/recompensas/<id_recompensa>/apagar")
    def apagar_recompensa(id_recompensa):
        return acao_recompensa(lambda org, _: org.apagar_recompensa(id_recompensa))

    @app.post("/recompensas/<id_recompensa>/resgatar")
    def resgatar_recompensa(id_recompensa):
        return acao_recompensa(lambda org, momento: org.resgatar(id_recompensa, momento))

    # ---- Lista de Compras ----------------------------------------------

    @app.template_filter("reais")
    def reais(valor):
        """Decimal -> "R$ 1.234,50"."""
        texto = f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
        return f"R$ {texto}"

    def tela_lista_de_compras(erro=None, formulario=None, status=200):
        org = carregar(agora())
        html = render_template(
            "lista_de_compras.html",
            itens=org.listar_itens_compra(),
            erro=erro,
            formulario=formulario or {},
        )
        return html, status

    def acao_compra(acao, formulario=None):
        org = carregar(agora())
        try:
            acao(org)
        except RegraViolada as erro:
            return tela_lista_de_compras(str(erro), formulario, status=422)
        repositorio.salvar(org.estado)
        return redirect(url_for("lista_de_compras"))

    def campos_item_compra():
        return (
            request.form.get("nome", ""),
            request.form.get("preco", ""),
            request.form.get("link", ""),
        )

    @app.get("/lista-de-compras")
    def lista_de_compras():
        return tela_lista_de_compras()

    @app.post("/lista-de-compras")
    def adicionar_item_compra():
        return acao_compra(
            lambda org: org.adicionar_item_compra(*campos_item_compra()), request.form
        )

    @app.post("/lista-de-compras/<id_item>/editar")
    def editar_item_compra(id_item):
        return acao_compra(lambda org: org.editar_item_compra(id_item, *campos_item_compra()))

    @app.post("/lista-de-compras/<id_item>/remover")
    def remover_item_compra(id_item):
        return acao_compra(lambda org: org.remover_item_compra(id_item))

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
