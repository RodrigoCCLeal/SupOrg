# 13: XP: extrato e saldo

**What to build:** O usuário ganha XP ao concluir Tarefas (pela Dificuldade: 100, 60, 40, 20) e ao marcar Presença em Eventos com XP; perde o XP ao desmarcar. A tela Recompensas mostra o saldo e o extrato. Ver spec: Regras do domínio › XP.

**Blocked by:** 02 (Ciclo de vida da Tarefa), 05 (Presença em Eventos)

**Status:** done

- [x] XP é um extrato de lançamentos (data, origem, valor); o saldo é a soma
- [x] Estornos são lançamentos negativos, não remoções
- [x] Apagar manualmente uma Tarefa concluída mantém o XP
- [x] O saldo pode ficar negativo
- [x] Tela Recompensas mostra saldo e extrato
- [x] Testes na fachada cobrem ganho, estorno e saldo
