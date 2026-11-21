# 07: Ocorrências

**What to build:** O usuário marca e desmarca Ocorrências de Atividades como feitas, vê o "feitas / previstas" da Semana atual (domingo a sábado) e vê na tela inicial as Ocorrências de hoje. Ver spec: Regras do domínio › Atividade e Planejamento da semana (o que é "planejado para hoje").

**Blocked by:** 03 (Tela inicial com Tarefas), 06 (Atividades)

**Status:** done

- [x] Marcar ou desmarcar é permitido de hoje até 7 dias atrás, inclusive; dias futuros são recusados
- [x] Em "Dias", só os dias marcados aceitam marcação
- [x] Em "N vezes", a (N+1)-ésima Ocorrência feita na mesma Semana é recusada
- [x] No máximo uma Ocorrência feita por dia por Atividade
- [x] Previstas da Semana: 7, N ou quantidade de dias marcados, desconsiderando dias antes da criação (N vezes: min(N, dias restantes))
- [x] Tela inicial mostra as Ocorrências de hoje (as com horário fixo em ordem de hora) com botão de marcar feito
- [x] Testes na fachada cobrem a janela de 7 dias, o limite de N e a Semana da criação
