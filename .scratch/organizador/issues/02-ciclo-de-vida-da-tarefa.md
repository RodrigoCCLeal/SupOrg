# 02: Ciclo de vida da Tarefa

**What to build:** O usuário dá prazo opcional (data e hora) às Tarefas, conclui, desmarca, edita e apaga. Tarefas não concluídas com prazo vencido viram Tarefas atrasadas. O app aplica, via `processar(agora)` chamado a cada requisição, as remoções automáticas e guarda o Registro de conclusão. Ver spec: Regras do domínio › Tarefa.

**Blocked by:** 01 (Esqueleto e primeira Tarefa)

**Status:** done

- [x] Concluir guarda data e hora da conclusão
- [x] Desmarcar é permitido sem prazo, ou se `agora` ≤ prazo; caso contrário é recusado com mensagem
- [x] Tarefa atrasada (não concluída e `agora` > prazo) pode ser concluída até prazo + 1 mês; depois disso, é recusado
- [x] `processar` apaga Tarefas concluídas há 7 dias, deixando Registro de conclusão "feita"
- [x] `processar` apaga Tarefas atrasadas há mais de 1 mês, deixando Registro "não feita"
- [x] Apagar manualmente uma Tarefa não concluída não deixa Registro; uma concluída deixa Registro "feita"
- [x] Registro de conclusão guarda só prazo, se foi feita, data da conclusão, Dificuldade e Tags
- [x] `processar` é idempotente e guarda o instante do último processamento
- [x] Editar Tarefa altera título, prazo, Dificuldade e descrição
- [x] Testes na fachada cobrem as fronteiras: exatamente no prazo, prazo + 1 mês, conclusão + 7 dias
