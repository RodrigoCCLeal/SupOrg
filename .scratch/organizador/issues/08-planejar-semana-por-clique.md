# 08: Planejar Semana (por clique)

**What to build:** O usuário abre o Planejamento da Semana atual ou da próxima: uma grade de 7 dias × horas com Eventos e Atividades de horário fixo como blocos fixos, uma bandeja com as Ocorrências das Atividades sem horário e a possibilidade de incluir Tarefas em dias (sem hora). Tudo é feito por formulários de clicar e escolher. A tela inicial passa a mostrar o que foi encaixado para hoje. Ver spec: Regras do domínio › Planejamento da semana; ADR 0001.

**Blocked by:** 04 (Eventos), 07 (Ocorrências)

**Status:** done

- [x] Só a Semana atual e a próxima podem ser planejadas
- [x] "Dias" e "Todos os dias": cada Ocorrência fica presa ao seu dia; só a hora é escolhida
- [x] "N vezes": N Ocorrências na bandeja; dia e hora escolhidos, no máximo uma por dia
- [x] Tarefas podem ser incluídas num dia, sem hora
- [x] Itens encaixados podem ser movidos ou devolvidos à bandeja
- [x] Encaixar não marca como feito; Ocorrências não encaixadas continuam marcáveis
- [x] Tela inicial inclui Ocorrências de "N vezes" e Tarefas encaixadas hoje
- [x] Toda a tela funciona sem JavaScript
- [x] Testes na fachada cobrem os encaixes por tipo de Recorrência e as recusas
