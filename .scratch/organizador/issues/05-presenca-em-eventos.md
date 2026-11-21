# 05: Presença em Eventos

**What to build:** O usuário marca e desmarca Presença num Evento entre o início e 7 dias após o término. O Evento pode ser criado com um valor de XP opcional (inteiro positivo), usado no ticket 13. Ver spec: Regras do domínio › Evento.

**Blocked by:** 04 (Eventos)

**Status:** done

- [x] Marcar ou desmarcar Presença antes do início é recusado
- [x] Marcar ou desmarcar Presença depois de término + 7 dias é recusado
- [x] Dentro da janela, marcar e desmarcar funcionam (na tela Eventos e na tela inicial)
- [x] Criar Evento aceita XP opcional inteiro positivo; valores inválidos são recusados
- [x] Testes na fachada cobrem as fronteiras da janela
