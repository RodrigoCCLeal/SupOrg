# Organizador pessoal

Aplicativo em que uma pessoa registra seus compromissos e afazeres para enxergar e decidir como usar o próprio tempo. O app registra e mostra; quem decide é o usuário.

## Linguagem

### Itens de agenda

**Evento**:
Compromisso que acontece uma única vez, entre um início e um término (data e hora), podendo atravessar dias; não é "concluído", mas pode receber Presença.
_Evite_: Compromisso, agendamento, reunião

**Presença**:
Marcação de que o usuário de fato compareceu a um Evento.
_Evite_: Check-in, participação

**Tarefa**:
Algo a fazer uma única vez, com uma Dificuldade, que o usuário marca como concluído; pode ter um prazo (data e hora).
_Evite_: To-do, afazer, item

**Tarefa atrasada**:
Tarefa não concluída cujo prazo já passou; ainda pode ser concluída por um tempo limitado.
_Evite_: Tarefa vencida, pendência

**Registro de conclusão**:
O que resta de uma Tarefa depois que ela é apagada: apenas o necessário para alimentar Gráficos e XP, sem título nem descrição.
_Evite_: Histórico, log

**Atividade**:
Hábito recorrente, com ou sem horário fixo, que o usuário marca como feito a cada Ocorrência.
_Evite_: Hábito, rotina, evento recorrente

**Recorrência**:
A regra de repetição de uma Atividade: todos os dias, N vezes por semana, ou dias da semana específicos.
_Evite_: Frequência, periodicidade

**Ocorrência**:
Cada vez que uma Atividade está prevista para acontecer, e que o usuário marca como feita ou não.
_Evite_: Instância, repetição, sessão

**Sobreposição**:
Situação em que dois ou mais Eventos ocupam o mesmo horário; é permitida e apenas sinalizada ao usuário.
_Evite_: Conflito, choque de horário

**Planejamento da semana**:
Encaixe, feito pelo usuário, das Ocorrências sem horário fixo (e de Tarefas, sem horário) nos dias e horas de uma semana específica.
_Evite_: Agenda, cronograma

**Semana**:
Período de domingo a sábado; o fechamento da semana é no sábado.

### Acompanhamento

**Gráfico**:
Visualização, criada pelo usuário no dashboard, do que carrega a sua Tag num período (mês, ano ou todo o tempo): barras de feitas : previstas para Tarefas e Atividades; um contador de Presenças para Eventos.
_Evite_: Relatório, métrica

**Tag**:
Marcador que nasce junto com um Gráfico, vale para um único tipo (Evento, Tarefa ou Atividade) e é aplicado a itens desse tipo para alimentar aquele Gráfico.
_Evite_: Categoria, etiqueta, label

### Recompensas

**XP**:
Saldo de pontos que o usuário ganha ao concluir Tarefas, cumprir Atividades, comparecer a Eventos (quando configurado) e obter Conquistas, e que pode gastar.
_Evite_: Pontos, score, nível

**Conquista**:
Marco automático (ex.: 7 Ocorrências seguidas feitas) que, ao ser atingido pela primeira vez, concede XP bônus uma única vez.
_Evite_: Medalha, troféu, badge

**Recompensa**:
Algo que o próprio usuário cadastra, com um custo em XP, para se presentear (ex.: "Pedir pizza").
_Evite_: Prêmio, item da loja

**Resgate**:
Ato de trocar XP do saldo por uma Recompensa; a Recompensa continua disponível para novos Resgates.
_Evite_: Compra, troca

**Dificuldade**:
Grau atribuído a uma Tarefa (Muito difícil, Difícil, Média, Fácil) que determina quanto XP ela concede.
_Evite_: Prioridade, peso, esforço

### Compras

**Lista de Compras**:
Lista única, independente do restante do app, de coisas que o usuário quer comprar.
_Evite_: Carrinho, wishlist

**Item de compra**:
Entrada da Lista de Compras, com nome, preço e link.
_Evite_: Produto
