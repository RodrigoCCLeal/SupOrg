# 15: Conquistas

**What to build:** O app concede automaticamente as Conquistas "Primeiro passo", "Sequência de 7", "Semana perfeita", "Encarou o difícil", "Pontual" e "Presente", cada uma uma única vez, com 20 XP. A tela Recompensas mostra as obtidas (com data) e as bloqueadas. Ver spec: Regras do domínio › Conquistas.

**Blocked by:** 14 (XP semanal das Atividades)

**Status:** done

- [x] Cada Conquista é avaliada após cada comando e em `processar`
- [x] Cada Conquista é concedida uma única vez, com lançamento de 20 XP, e não é perdida se o fato for desmarcado
- [x] "Sequência de 7" conta 7 Ocorrências feitas consecutivas nos dias previstos de uma mesma Atividade
- [x] "Semana perfeita" exige 100% em todas as Atividades com previstas > 0 numa Semana fechada
- [x] Tela mostra obtidas e bloqueadas
- [x] Testes na fachada cobrem cada Conquista e a unicidade
