# 03: Tela inicial com Tarefas

**What to build:** A tela inicial mostra as Tarefas não concluídas que vencem em até 7 dias (ordenadas por prazo) e, em destaque no topo, as Tarefas atrasadas. O usuário conclui Tarefas direto dela. Ver spec: User Stories › Tela inicial.

**Blocked by:** 02 (Ciclo de vida da Tarefa)

**Status:** done

- [x] Consulta de tela inicial na fachada recebe `agora` e devolve as atrasadas e as que vencem em até 7 dias
- [x] Tarefas sem prazo e Tarefas com prazo além de 7 dias não aparecem
- [x] Atrasadas aparecem destacadas visualmente acima das demais
- [x] Botão de concluir na própria tela, voltando à tela inicial
- [x] Testes na fachada cobrem a janela de 7 dias e a ordenação
