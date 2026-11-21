/*
 * Arrastar e soltar no Planejar Semana (issue 09, ADR 0001).
 *
 * JavaScript puro, sem framework nem biblioteca. É só uma camada por cima
 * dos formulários da issue 08: ao soltar, copia os campos do formulário do
 * item arrastado, troca `dia`/`hora` pelos da célula onde ele caiu e envia
 * para a mesma rota. Quem decide é o servidor: uma recusa volta como a
 * própria tela (422) com a mensagem do domínio. Sem JavaScript, os
 * formulários continuam funcionando sozinhos.
 *
 * Convenções da marcação (templates/_planejamento.html):
 *   - itens arrastáveis: .encaixavel[draggable=true] com data-tipo
 *     ("ocorrencia" | "tarefa"), data-dia, data-dias-possiveis e, nos
 *     encaixados, data-hora;
 *   - células: td.celula[data-dia][data-hora="HH:00"]; faixa de Tarefas:
 *     td.celula-tarefas[data-dia] (sem hora);
 *   - bandeja: aside.bandeja (soltar ali devolve o item encaixado).
 * Blocos fixos (Eventos e Atividades com horário) não são .encaixavel.
 */
(function () {
  "use strict";

  var arrastado = null;

  function formularioDe(item, classe) {
    return item.querySelector("form." + classe);
  }

  // Envia um formulário igual a `form`, com alguns campos trocados.
  function enviar(form, trocas) {
    var dados = new FormData(form);
    Object.keys(trocas).forEach(function (nome) {
      dados.set(nome, trocas[nome]);
    });
    var novo = document.createElement("form");
    novo.method = "post";
    novo.action = form.action;
    novo.hidden = true;
    dados.forEach(function (valor, nome) {
      var campo = document.createElement("input");
      campo.type = "hidden";
      campo.name = nome;
      campo.value = valor;
      novo.appendChild(campo);
    });
    document.body.appendChild(novo);
    novo.submit();
  }

  // Hora de destino: a hora da linha; ao mover, mantém os minutos que já tinha.
  function horaDestino(item, celula) {
    var linha = celula.dataset.hora;
    var antiga = item.dataset.hora;
    return antiga ? linha.slice(0, 3) + antiga.slice(3) : linha;
  }

  // Devolve a ação a executar ao soltar `item` em `alvo`, ou null se não há.
  function acaoAoSoltar(item, alvo) {
    var tipo = item.dataset.tipo;
    var naBandeja = !!item.closest("aside.bandeja");

    if (alvo.matches("aside.bandeja")) {
      if (naBandeja) return null;
      var devolver = formularioDe(
        item,
        tipo === "tarefa" ? "form-desencaixar-tarefa" : "form-desencaixar-ocorrencia"
      );
      return devolver && { form: devolver, trocas: {} };
    }

    var dia = alvo.dataset.dia;
    if (tipo === "tarefa") {
      // Tarefa entra no dia, sem hora, em qualquer célula daquele dia.
      if (!naBandeja && item.dataset.dia === dia) return null;
      var incluir = formularioDe(item, "form-encaixar-tarefa");
      return incluir && { form: incluir, trocas: { dia: dia } };
    }

    // Ocorrência precisa de uma célula com hora.
    if (!alvo.dataset.hora) return null;
    var hora = horaDestino(item, alvo);
    var mover = formularioDe(item, "form-mover-ocorrencia");
    if (mover) {
      if (item.dataset.dia === dia && item.dataset.hora === hora) return null;
      return { form: mover, trocas: { dia: dia, hora: hora } };
    }
    var encaixar = formularioDe(item, "form-encaixar-ocorrencia");
    if (!encaixar) return null;
    var trocas = { dia: dia, hora: hora };
    // Em "Todos os dias" e "Dias" a Ocorrência da bandeja tem dia fixo
    // (data-dia). Enviamos esse dia em `de` para o servidor recusar a
    // soltura em outra coluna, em vez de encaixar a Ocorrência daquele dia.
    if (item.dataset.dia) trocas.de = item.dataset.dia;
    return { form: encaixar, trocas: trocas };
  }

  function alvoDe(evento) {
    var el = evento.target.closest ? evento.target : evento.target.parentElement;
    return el && el.closest("td.celula, aside.bandeja");
  }

  function limparDestaques() {
    document.querySelectorAll(".alvo, .alvo-possivel").forEach(function (el) {
      el.classList.remove("alvo", "alvo-possivel");
    });
  }

  // Destaca os dias em que o item pode cair (só uma dica: o servidor decide).
  function destacarPossiveis(item) {
    var dias = (item.dataset.diasPossiveis || "").split(" ").filter(Boolean);
    document.querySelectorAll("td.celula[data-dia]").forEach(function (celula) {
      var semHora = !celula.dataset.hora;
      if (item.dataset.tipo === "ocorrencia" && semHora) return;
      if (item.dataset.tipo === "tarefa" || dias.indexOf(celula.dataset.dia) !== -1) {
        celula.classList.add("alvo-possivel");
      }
    });
  }

  function iniciar() {
    var itens = document.querySelectorAll(".encaixavel[draggable=true]");
    if (!itens.length) return;
    document.documentElement.classList.add("com-arrastar");

    itens.forEach(function (item) {
      // Campos dentro de um item arrastável ficam difíceis de usar em alguns
      // navegadores: enquanto o usuário mexe neles, o item não arrasta.
      item.addEventListener("pointerdown", function (e) {
        if (e.target.closest("input, select, button, label, summary")) {
          item.draggable = false;
        }
      });
      item.addEventListener("pointerup", function () { item.draggable = true; });
      item.addEventListener("focusout", function () { item.draggable = true; });

      item.addEventListener("dragstart", function (e) {
        arrastado = item;
        item.classList.add("arrastando");
        e.dataTransfer.effectAllowed = "move";
        e.dataTransfer.setData("text/plain", item.dataset.atividadeId || item.dataset.tarefaId || "");
        destacarPossiveis(item);
      });
      item.addEventListener("dragend", function () {
        item.classList.remove("arrastando");
        arrastado = null;
        limparDestaques();
      });
    });

    document.addEventListener("dragover", function (e) {
      if (!arrastado) return;
      var alvo = alvoDe(e);
      if (alvo && acaoAoSoltar(arrastado, alvo)) {
        e.preventDefault();
        e.dataTransfer.dropEffect = "move";
      }
    });

    document.addEventListener("dragenter", function (e) {
      if (!arrastado) return;
      var alvo = alvoDe(e);
      document.querySelectorAll(".alvo").forEach(function (el) {
        if (el !== alvo) el.classList.remove("alvo");
      });
      if (alvo && acaoAoSoltar(arrastado, alvo)) alvo.classList.add("alvo");
    });

    document.addEventListener("drop", function (e) {
      if (!arrastado) return;
      var alvo = alvoDe(e);
      var acao = alvo && acaoAoSoltar(arrastado, alvo);
      if (!acao) return;
      e.preventDefault();
      limparDestaques();
      enviar(acao.form, acao.trocas);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
