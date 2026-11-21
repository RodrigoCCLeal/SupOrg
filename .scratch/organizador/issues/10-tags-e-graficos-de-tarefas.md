# 10: Tags e Gráficos de Tarefas

**What to build:** No dashboard Gráficos, o usuário cria um Gráfico com nome e tipo; isso cria uma Tag de mesmo nome. Para o tipo Tarefa, aplica a Tag a Tarefas e vê barras de feitas : previstas em "Mês X" (por dia), "Ano X" (por mês) ou "All-Time" (por ano), contando também os Registros de conclusão. Ver spec: Regras do domínio › Tags e Gráficos.

**Blocked by:** 02 (Ciclo de vida da Tarefa)

**Status:** done

- [x] Criar Gráfico exige nome único (sem diferenciar maiúsculas) e um único tipo
- [x] Tarefas aceitam várias Tags, apenas do tipo Tarefa
- [x] Previstas = Tarefas e Registros com prazo no período, excluindo apagadas manualmente sem conclusão; feitas = dessas, as concluídas
- [x] Tarefa sem prazo concluída conta como prevista e feita na data da conclusão
- [x] Cada barra mostra porcentagem e "feitas de previstas"; barra com previstas = 0 aparece vazia; barras em CSS puro
- [x] Renomear Gráfico renomeia a Tag; apagar Gráfico remove a Tag dos itens e Registros
- [x] Testes na fachada cobrem os três períodos e a contagem de Registros
