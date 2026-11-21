# 11: Gráficos de Atividades

**What to build:** Gráficos do tipo Atividade: o usuário aplica Tags a Atividades e vê barras de feitas : previstas por período. Em "N vezes", as previstas da Semana vão para os dias encaixados no Planejamento e o restante para o sábado. Ver spec: Regras do domínio › Tags e Gráficos.

**Blocked by:** 08 (Planejar Semana (por clique)), 10 (Tags e Gráficos de Tarefas)

**Status:** done

- [x] Atividades aceitam várias Tags, apenas do tipo Atividade
- [x] Previstas e feitas por dia seguem a Recorrência vigente em cada dia (respeitando edições e arquivamento)
- [x] A atribuição das previstas de "N vezes" segue a regra de encaixe + sábado
- [x] Testes na fachada cobrem os três modos de Recorrência e os três períodos
