# 06: Atividades

**What to build:** O usuário cria, edita e arquiva Atividades com título, Recorrência (Todos os dias, N vezes por semana com 1 ≤ N ≤ 7, ou Dias escolhidos de dom a sáb) e horário opcional. A data de início é a criação. Edições de Recorrência ou horário valem a partir do dia seguinte. Ver spec: Regras do domínio › Atividade.

**Blocked by:** 01 (Esqueleto e primeira Tarefa)

**Status:** done

- [x] Formulário oferece os três modos de Recorrência; "Dias" exige ao menos um dia; N fora de 1..7 é recusado
- [x] Tela Atividades lista as ativas e, separadas, as arquivadas
- [x] Arquivar faz a Atividade parar de gerar Ocorrências, mantendo o histórico
- [x] Editar Recorrência ou horário não altera os dias passados nem o dia de hoje
- [x] Testes na fachada cobrem a validação e o cálculo de dias previstos antes e depois de uma edição
