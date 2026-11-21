# Spec: Organizador pessoal

Status: ready-for-agent

## Problem Statement

Uma pessoa tem compromissos marcados, coisas a fazer com e sem prazo e hábitos que quer manter, e hoje isso está espalhado (cabeça, papel, calendários diferentes). Ela não enxerga de uma vez o que tem hoje e o que vence nos próximos dias, não consegue encaixar seus hábitos sem horário fixo na semana, não sabe se está de fato cumprindo o que se propôs e não tem nenhum incentivo para manter a constância.

## Solution

Um aplicativo web local (servido pelo Flask e aberto no navegador, com layout pensado para desktop) em que o usuário registra **Eventos**, **Tarefas** e **Atividades**, vê na tela inicial o que está planejado para hoje e as Tarefas que vencem em até 7 dias, encaixa no **Planejamento da semana** as Ocorrências sem horário fixo arrastando-as (ou clicando e escolhendo) numa grade, acompanha seu desempenho em **Gráficos** alimentados por **Tags**, e ganha **XP** que pode gastar em **Recompensas** que ele mesmo cadastra. Há ainda uma **Lista de Compras** simples e isolada. O app apenas registra e mostra; quem decide como usar o tempo é o usuário (por exemplo, Eventos em Sobreposição são permitidos e só sinalizados).

A construção segue sete fatias, cada uma utilizável sozinha: (1) Tarefas e tela inicial, (2) Eventos, (3) Atividades e Ocorrências, (4) Planejar Semana, (5) Tags e Gráficos, (6) XP, Conquistas e Recompensas, (7) Lista de Compras.

## User Stories

### Tarefas

1. Como usuário, quero criar uma Tarefa com título, para registrar algo que preciso fazer uma única vez.
2. Como usuário, quero dar um prazo opcional (data e hora) a uma Tarefa, para saber até quando preciso fazê-la.
3. Como usuário, quero criar Tarefas sem prazo, para registrar coisas que não têm data mas que não quero esquecer.
4. Como usuário, quero escolher a Dificuldade de uma Tarefa (Muito difícil, Difícil, Média, Fácil), para que ela renda o XP correspondente (100, 60, 40, 20).
5. Como usuário, quero adicionar uma descrição opcional a uma Tarefa, para guardar detalhes.
6. Como usuário, quero editar uma Tarefa, para corrigir título, prazo, Dificuldade, descrição ou Tags.
7. Como usuário, quero marcar uma Tarefa como concluída, para registrar que a fiz e ganhar o XP da sua Dificuldade.
8. Como usuário, quero concluir uma Tarefa antes do prazo, para adiantar meu trabalho.
9. Como usuário, quero desmarcar uma Tarefa concluída enquanto o prazo dela não passou, para corrigir um clique por engano (e o XP ganho é retirado).
10. Como usuário, quero poder desmarcar a qualquer momento uma Tarefa sem prazo concluída (enquanto ela existir), para corrigir enganos.
11. Como usuário, quero que uma Tarefa concluída depois do prazo não possa mais ser desmarcada, para que o registro do que fiz seja estável.
12. Como usuário, quero que uma Tarefa não concluída cujo prazo passou apareça como Tarefa atrasada e em destaque, para não perdê-la de vista.
13. Como usuário, quero ainda poder concluir uma Tarefa atrasada por até 1 mês após o prazo, para registrar que a fiz mesmo atrasado.
14. Como usuário, quero que uma Tarefa atrasada há mais de 1 mês seja apagada automaticamente e conte como não feita nos Gráficos, para que tarefas abandonadas não sumam sem deixar rastro no meu desempenho.
15. Como usuário, quero apagar uma Tarefa manualmente, para remover algo que não faz mais sentido, sem que isso conte como não feita.
16. Como usuário, quero que uma Tarefa concluída seja apagada automaticamente 7 dias depois da conclusão, para que a tela fique limpa, mantendo-se o Registro de conclusão para os Gráficos.
17. Como usuário, quero aplicar Tags do tipo Tarefa a uma Tarefa, para que ela alimente os Gráficos correspondentes.

### Tela inicial

18. Como usuário, quero ver na tela inicial os Eventos que acontecem hoje, em ordem de horário, para saber meus compromissos do dia.
19. Como usuário, quero ver na tela inicial as Ocorrências de Atividades previstas ou planejadas para hoje, para saber que hábitos cumprir.
20. Como usuário, quero ver na tela inicial as Tarefas que planejei para hoje, para saber o que me propus a fazer.
21. Como usuário, quero ver na tela inicial as Tarefas não concluídas que vencem em até 7 dias, ordenadas por prazo, para me antecipar.
22. Como usuário, quero ver na tela inicial as Tarefas atrasadas em destaque, para resolvê-las primeiro.
23. Como usuário, quero marcar Tarefas como concluídas e Ocorrências como feitas direto da tela inicial, sem navegar para outra tela.
24. Como usuário, quero ver um aviso nos Eventos de hoje que estão em Sobreposição, para decidir o que fazer.
25. Como usuário, quero uma navegação fixa para as telas Tarefas, Eventos, Atividades, Planejar Semana, Gráficos, Recompensas e Lista de Compras, para chegar a qualquer uma em um clique.

### Eventos

26. Como usuário, quero criar um Evento com título, data e hora de início e data e hora de término, para registrar um compromisso.
27. Como usuário, quero que um Evento possa atravessar dias (ex.: uma viagem), para registrar compromissos longos.
28. Como usuário, quero adicionar uma descrição opcional a um Evento, para guardar detalhes.
29. Como usuário, quero ser impedido de criar um Evento cujo término não seja posterior ao início, para não registrar dados impossíveis.
30. Como usuário, quero poder criar Eventos que se sobrepõem a outros, porque cabe a mim decidir como usar meu tempo.
31. Como usuário, quero ver um aviso de Sobreposição nos Eventos cujo intervalo se cruza com o de outro Evento, para perceber conflitos.
32. Como usuário, quero editar e apagar Eventos, para refletir mudanças de planos.
33. Como usuário, quero marcar Presença num Evento a partir do seu início e até 7 dias após o término, para registrar que compareci.
34. Como usuário, quero desmarcar a Presença dentro dessa mesma janela, para corrigir enganos.
35. Como usuário, quero definir na criação se um Evento concede XP e quanto (valor inteiro escrito por mim), para que comparecer a ele me renda XP.
36. Como usuário, quero receber o XP do Evento ao marcar Presença e perdê-lo ao desmarcar.
37. Como usuário, quero aplicar Tags do tipo Evento a um Evento, para contar minhas Presenças por tema.
38. Como usuário, quero ver os Eventos dos próximos dias numa lista agrupada por dia, para enxergar minha agenda.

### Atividades e Ocorrências

39. Como usuário, quero criar uma Atividade com título, para registrar um hábito que quero manter.
40. Como usuário, quero escolher a Recorrência da Atividade entre "Todos os dias", "N vezes por semana" e "Dias" (marcando dom, seg, ter, qua, qui, sex, sáb), para descrever como ela se repete.
41. Como usuário, quero dar um horário fixo opcional a uma Atividade, para que ela apareça já posicionada no dia.
42. Como usuário, quero que as Ocorrências comecem a contar a partir da criação da Atividade, para que o passado não pese contra mim.
43. Como usuário, quero marcar uma Ocorrência como feita em qualquer dia de hoje até 7 dias atrás, para registrar o que fiz mesmo que tenha esquecido de marcar na hora.
44. Como usuário, quero ser impedido de marcar Ocorrências em dias futuros, para que o registro reflita o que de fato aconteceu.
45. Como usuário, quero desmarcar uma Ocorrência dentro da mesma janela, para corrigir enganos.
46. Como usuário, numa Atividade "N vezes por semana", quero marcar feito em qualquer dia, até o limite de N Ocorrências feitas na Semana.
47. Como usuário, quero editar a Recorrência ou o horário de uma Atividade, com efeito apenas daqui para frente, para não reescrever meu histórico.
48. Como usuário, quero arquivar uma Atividade, para que ela pare de gerar Ocorrências mantendo seu histórico nos Gráficos.
49. Como usuário, quero ver em cada Atividade quantas Ocorrências fiz e quantas estavam previstas na Semana atual.
50. Como usuário, quero receber, no fechamento de cada Semana (sábado), 100 × feitas ÷ previstas de XP por Atividade, arredondado para o inteiro mais próximo, para ser recompensado pela constância.
51. Como usuário, quero aplicar Tags do tipo Atividade a uma Atividade, para acompanhá-la em Gráficos.

### Planejar Semana

52. Como usuário, quero abrir o Planejamento da semana atual ou da próxima, para organizar meus dias.
53. Como usuário, quero ver uma grade de 7 dias (domingo a sábado) por horas, com Eventos e Atividades de horário fixo como blocos não arrastáveis, para ver onde tenho espaço livre.
54. Como usuário, quero ver numa bandeja as Ocorrências das Atividades sem horário fixo daquela Semana, para saber o que falta encaixar.
55. Como usuário, quero arrastar uma Ocorrência da bandeja para um dia e hora da grade, para planejar quando vou fazê-la.
56. Como usuário, numa Atividade com "Dias" escolhidos, quero que o encaixe só permita escolher a hora dentro do dia previsto.
57. Como usuário, numa Atividade "N vezes por semana", quero escolher o dia e a hora de cada uma das N Ocorrências.
58. Como usuário, numa Atividade "Todos os dias" sem horário, quero escolher a hora de cada Ocorrência dentro do seu dia.
59. Como usuário, quero incluir Tarefas em dias da Semana, sem ocupar horário, para planejar em que dia vou fazê-las.
60. Como usuário, quero mover ou devolver à bandeja algo que já encaixei, para replanejar.
61. Como usuário, quero fazer tudo isso também clicando e escolhendo dia e hora num formulário, sem arrastar, para usar o app mesmo quando arrastar não for prático ou o JavaScript não carregar.
62. Como usuário, quero que Ocorrências não encaixadas continuem valendo e possam ser marcadas como feitas normalmente, porque encaixar é opcional.

### Tags e Gráficos

63. Como usuário, quero criar um Gráfico no dashboard dando um nome e escolhendo um único tipo (Evento, Tarefa ou Atividade), para acompanhar um tema (ex.: "Exercício Físico").
64. Como usuário, quero que criar o Gráfico crie uma Tag de mesmo nome, aplicável apenas a itens daquele tipo.
65. Como usuário, quero aplicar uma ou mais Tags a um item (do tipo certo), para que ele alimente vários Gráficos.
66. Como usuário, quero escolher o período do Gráfico entre "Mês X", "Ano X" e "All-Time", para olhar meu desempenho em escalas diferentes.
67. Como usuário, num Gráfico de Tarefas ou Atividades, quero barras de feitas : previstas por dia (em Mês X), por mês (em Ano X) ou por ano (em All-Time), mostrando a porcentagem e o "7 de 10".
68. Como usuário, num Gráfico de Eventos, quero ver apenas um número inteiro com a quantidade de Presenças no período, sem barras.
69. Como usuário, quero que Tarefas já apagadas continuem contando nos Gráficos através do Registro de conclusão.
70. Como usuário, quero apagar um Gráfico, removendo a Tag dos itens.
71. Como usuário, quero renomear um Gráfico (e sua Tag).

### XP, Conquistas e Recompensas

72. Como usuário, quero ver meu saldo de XP na tela Recompensas, para saber quanto posso gastar.
73. Como usuário, quero ver o extrato de XP (ganhos e gastos, com origem e data), para entender de onde veio meu saldo.
74. Como usuário, quero obter Conquistas automaticamente: "Primeiro passo" (primeira Tarefa concluída), "Sequência de 7" (7 Ocorrências seguidas feitas numa Atividade), "Semana perfeita" (100% em todas as Atividades numa Semana), "Encarou o difícil" (10 Tarefas Muito difíceis concluídas), "Pontual" (20 Tarefas concluídas antes do prazo) e "Presente" (10 Presenças).
75. Como usuário, quero que cada Conquista seja obtida uma única vez e conceda 20 XP de bônus.
76. Como usuário, quero ver as Conquistas obtidas (com data) e as ainda bloqueadas, para ter metas.
77. Como usuário, quero cadastrar Recompensas com nome e custo em XP, para me presentear quando acumular XP.
78. Como usuário, quero editar e apagar Recompensas.
79. Como usuário, quero fazer o Resgate de uma Recompensa quando meu saldo for suficiente, debitando o custo, e poder resgatá-la de novo depois.
80. Como usuário, quero ser impedido de resgatar uma Recompensa sem saldo suficiente.
81. Como usuário, quero ver o histórico dos Resgates.
82. Como usuário, aceito que desmarcar algo depois de ter gasto o XP deixe meu saldo negativo.

### Lista de Compras

83. Como usuário, quero adicionar um Item de compra com nome obrigatório e preço e link opcionais, para lembrar o que quero comprar.
84. Como usuário, quero que o link de um Item de compra abra em nova aba.
85. Como usuário, quero editar e remover Itens de compra.

### Geral

86. Como usuário, quero que meus dados sobrevivam ao fechar e reabrir o app, para não perder nada.
87. Como usuário, quero que as regras ligadas à passagem do tempo (apagar Tarefas, fechar a Semana, conceder Conquistas) sejam aplicadas mesmo que eu fique dias sem abrir o app, assim que eu o abrir de novo.
88. Como usuário, quero mensagens claras quando uma ação é recusada por uma regra (ex.: "o prazo já passou, não é possível desmarcar").

## Implementation Decisions

### Módulos

- **Módulo de regras (domínio)**: Python puro, sem Flask nem HTTP. Contém todas as regras de Eventos, Tarefas, Atividades, Ocorrências, Planejamento da semana, Tags e Gráficos, XP, Conquistas, Recompensas e Lista de Compras. Expõe uma única fachada, `Organizador`, que é **a seam de testes** (ver Testing Decisions).
- **Repositório JSON**: lê e grava o estado completo num único arquivo JSON dentro de `app/`. A gravação é atômica (escreve num arquivo temporário e renomeia). Arquivo inexistente equivale a estado vazio. O estado guarda um número de versão de formato.
- **Camada web (Flask)**: rotas finas que leem o formulário, chamam a fachada com o `agora` real, salvam via repositório e renderizam templates Jinja2. Nenhuma regra de negócio mora aqui.
- **Interface**: HTML do servidor + CSS próprio, layout desktop, sem biblioteca de UI nem framework JS. O arrastar e soltar do Planejar Semana é JavaScript puro em cima de formulários que já funcionam sem JS (ADR 0001).

### Fachada `Organizador`

- É construída a partir do estado (estrutura serializável em JSON) e devolve o estado atualizado para ser persistido. Não faz I/O.
- **Toda operação e consulta que depende do tempo recebe `agora` (data e hora) como argumento explícito.** O domínio nunca lê o relógio.
- Comandos (formato indicativo, os nomes finais ficam a critério da implementação): criar/editar/apagar Tarefa, concluir/desmarcar Tarefa; criar/editar/apagar Evento, marcar/desmarcar Presença; criar/editar/arquivar Atividade, marcar/desmarcar Ocorrência num dia; encaixar/desencaixar Ocorrência ou Tarefa no Planejamento; criar/renomear/apagar Gráfico, aplicar/remover Tag; criar/editar/apagar Recompensa, resgatar; adicionar/editar/remover Item de compra.
- Consultas: tela inicial (`agora`), lista de Eventos por dia com marcação de Sobreposição, Planejamento de uma Semana (blocos fixos, encaixados e bandeja), Gráfico de uma Tag num período, saldo e extrato de XP, Conquistas, Resgates, Lista de Compras.
- Violações de regra levantam uma exceção de domínio única (ex.: `RegraViolada`) com mensagem em português, que a camada web mostra ao usuário.
- **Manutenção por passagem do tempo**: a fachada tem uma operação `processar(agora)` que a camada web chama no início de cada requisição. Ela é idempotente e aplica tudo o que venceu desde o último processamento: apagar Tarefas concluídas há 7 dias; apagar Tarefas atrasadas há mais de 1 mês (registrando como não feitas); fechar Semanas encerradas, lançando o XP das Atividades; conceder Conquistas atingidas. O estado guarda o instante do último processamento.

### Regras do domínio

- **Semana**: de domingo a sábado. O fechamento é ao fim do sábado.
- **Tarefa**: título obrigatório; prazo opcional (data e hora); Dificuldade obrigatória (Muito difícil 100, Difícil 60, Média 40, Fácil 20 XP); descrição opcional; Tags do tipo Tarefa.
  - Concluir: permitido se não concluída e (sem prazo, ou `agora` ≤ prazo + 1 mês). Lança o XP da Dificuldade. Guarda a data e hora da conclusão.
  - Desmarcar: permitido se sem prazo, ou se `agora` ≤ prazo. Estorna o XP.
  - Tarefa atrasada: não concluída e `agora` > prazo.
  - Apagada automaticamente: 7 dias após a conclusão; ou 1 mês após o prazo se não concluída (deixa Registro "não feita").
  - Apagada manualmente: não deixa Registro de não feita; se já estava concluída, deixa Registro de conclusão "feita" (o XP ganho permanece).
  - **Registro de conclusão**: guarda apenas prazo, se foi feita, data da conclusão, Dificuldade e Tags. Alimenta Gráficos e Conquistas.
- **Evento**: título; início e término (data e hora), com término > início; descrição opcional; XP opcional (inteiro positivo definido na criação); Tags do tipo Evento.
  - Sobreposição: dois Eventos cujos intervalos [início, término) se cruzam. Nunca bloqueia nada.
  - Presença: marcável e desmarcável quando início ≤ `agora` ≤ término + 7 dias. Lança/estorna o XP do Evento, se houver.
- **Atividade**: título; Recorrência (Todos os dias | N vezes por semana, 1 ≤ N ≤ 7 | Dias: subconjunto não vazio de dom..sáb); horário opcional; data de início (a criação); arquivada ou não; Tags do tipo Atividade.
  - Previstas por Semana: 7 (Todos os dias), N (N vezes) ou a quantidade de dias marcados (Dias), contando só dias a partir da data de início e enquanto não arquivada. Na Semana da criação, os dias anteriores à criação não contam; para "N vezes", previstas = min(N, dias restantes na Semana).
  - Marcar/desmarcar Ocorrência num dia: permitido se o dia está entre `agora` − 7 dias e hoje, inclusive, e é um dia previsto (para "Dias", só os dias marcados; para "Todos os dias" e "N vezes", qualquer dia). Em "N vezes", no máximo N Ocorrências feitas por Semana. No máximo uma Ocorrência feita por dia por Atividade.
  - Edição de Recorrência ou horário: vale a partir do dia seguinte à edição; o histórico de dias passados não muda.
  - XP semanal: no fechamento de cada Semana, cada Atividade com previstas > 0 lança round(100 × feitas ÷ previstas) XP (arredondamento meia-unidade para cima). Como Ocorrências podem ser marcadas até 7 dias depois, uma marcação ou desmarcação que alterar uma Semana já fechada **recalcula** o lançamento daquela Semana (o extrato mostra o valor ajustado).
- **Planejamento da semana**: vale para a Semana atual e a próxima. Encaixar uma Ocorrência guarda (Atividade, dia, hora) naquela Semana; encaixar uma Tarefa guarda (Tarefa, dia), sem hora.
  - Só Atividades sem horário fixo aparecem na bandeja. "Dias": cada Ocorrência fica presa ao seu dia; só a hora é escolhida. "Todos os dias": uma Ocorrência por dia; só a hora é escolhida. "N vezes": N Ocorrências; dia e hora escolhidos, no máximo uma por dia.
  - Encaixar não marca como feito; marcar como feito não exige encaixe.
  - A tela inicial considera "planejado para hoje": Eventos que tocam o dia de hoje; Ocorrências de Atividades com horário fixo previstas hoje; Ocorrências de "Todos os dias" e "Dias" previstas hoje (encaixadas ou não); Ocorrências de "N vezes" encaixadas hoje; Tarefas encaixadas hoje.
- **Tags e Gráficos**: criar um Gráfico cria uma Tag de mesmo nome e de um único tipo. Nomes de Gráfico são únicos (sem diferenciar maiúsculas). Um item pode ter várias Tags, todas do seu tipo. Apagar um Gráfico remove a Tag de todos os itens e Registros.
  - Tarefa: previstas no período = Tarefas (existentes e Registros) com prazo dentro do período, excluindo as apagadas manualmente sem conclusão; feitas = dessas, as concluídas. Tarefas sem prazo concluídas contam como prevista e feita na data da conclusão.
  - Atividade: previstas e feitas por dia, conforme a Recorrência. Em "N vezes", as previstas da Semana são atribuídas aos dias encaixados no Planejamento e o restante ao sábado (fechamento) daquela Semana.
  - Barras: por dia em "Mês X", por mês em "Ano X", por ano em "All-Time" (do primeiro registro até hoje). Cada barra traz feitas, previstas e a porcentagem; barras com previstas = 0 aparecem vazias.
  - Evento: um único inteiro, o total de Presenças em Eventos com a Tag cujo início cai no período.
- **XP**: mantido como um extrato de lançamentos (data, origem, valor positivo ou negativo). O saldo é a soma e pode ficar negativo. Estornos são lançamentos negativos, não remoções.
- **Conquistas**: as seis listadas nas user stories, avaliadas em `processar` e após cada comando. Cada uma é concedida uma única vez, com 20 XP, e nunca é perdida (mesmo que o fato que a gerou seja desmarcado depois). "Sequência de 7" conta 7 Ocorrências feitas consecutivas, na ordem dos dias previstos, de uma mesma Atividade.
- **Recompensas**: nome e custo (inteiro positivo). Resgate exige saldo ≥ custo, lança −custo no extrato e registra o Resgate; a Recompensa continua disponível.
- **Lista de Compras**: Itens de compra com nome obrigatório, preço opcional (decimal ≥ 0, em R$) e link opcional (http/https). Sem total e sem "comprado". Nenhuma ligação com Tags, XP ou Gráficos nesta versão.
- **Identificadores**: cada item tem um id estável gerado pelo domínio (ex.: UUID), usado nas URLs.

## Testing Decisions

- **Uma única seam de testes: a fachada `Organizador` do módulo de regras**, exercitada com pytest, sem Flask, sem HTTP e sem arquivo. Os testes montam um estado, chamam comandos e consultas passando `agora` fixo e verificam o resultado das consultas (e as exceções de regra).
- Bons testes verificam **comportamento externo** observável pela fachada (o que aparece na tela inicial, o saldo de XP, as barras do Gráfico, se uma ação foi recusada), não a forma interna do estado.
- O tempo é controlado passando `agora` explicitamente; cenários de passagem do tempo chamam `processar` com datas sucessivas (ex.: "concluo na segunda, processo 8 dias depois, a Tarefa sumiu e o Gráfico ainda conta").
- Cobertura prioritária, por fatia: regras de concluir/desmarcar Tarefa nas fronteiras de prazo, prazo + 1 mês e conclusão + 7 dias; Sobreposição e janela de Presença; janela de marcação de Ocorrências (hoje, 7 dias atrás, futuro, limite de N); fechamento de Semana e recálculo; encaixes do Planejamento por tipo de Recorrência; cálculo de barras por período; XP, estornos, saldo negativo, Conquistas únicas e Resgate sem saldo.
- O repositório JSON pode ter um teste pequeno de ida e volta (salvar e carregar) usando um diretório temporário do pytest; não é uma seam de regras.
- A camada web e o JavaScript não têm testes automatizados nesta versão.
- Não há testes prévios no repositório (o código ainda não existe); esta spec estabelece o padrão.

## Out of Scope

- Login, múltiplos usuários, sincronização ou qualquer banco de dados.
- Layout mobile-first e app instalado (ADR 0001).
- Eventos recorrentes (recorrência é exclusiva de Atividades).
- Sugestões automáticas de horário, estimativa de duração ou priorização automática.
- Níveis de XP.
- Total de preços e marcação de "comprado" na Lista de Compras; integração da Lista de Compras com Recompensas ou outras partes.
- Gráficos com barras para Eventos; Gráficos que misturam tipos.
- Notificações e lembretes.
- Testes automatizados da camada web e do JavaScript.
- Cores, tipografia e textos finais da interface (decididos na implementação).

## Further Notes

- Vocabulário conforme `GLOSSARY.md`; decisão de interface conforme `docs/adr/0001-interface-desktop-com-arrastar-e-soltar.md`.
- Alguns detalhes não foram discutidos explicitamente no grilling e foram decididos nesta spec; vale revisar: (a) o recálculo do XP de uma Semana já fechada quando uma Ocorrência é marcada depois; (b) a atribuição das previstas de "N vezes" ao sábado nas barras diárias; (c) Tarefas sem prazo contando como prevista e feita na conclusão; (d) Tarefa concluída apagada manualmente mantendo o XP e o Registro; (e) Conquistas não serem perdidas quando o fato é desmarcado; (f) arredondamento meia-unidade para cima.
- A construção segue as fatias da Solution; cada fatia deve terminar com o app utilizável e testes verdes.
