# 04: Eventos

**What to build:** O usuário cria, edita e apaga Eventos com título, início e término (data e hora, podendo atravessar dias) e descrição opcional, vê os Eventos agrupados por dia e um aviso de Sobreposição. Os Eventos que tocam o dia de hoje aparecem na tela inicial em ordem de horário. Ver spec: Regras do domínio › Evento.

**Blocked by:** 03 (Tela inicial com Tarefas)

**Status:** done

- [x] Término não posterior ao início é recusado com mensagem
- [x] Eventos que se sobrepõem podem ser criados; ambos recebem aviso de Sobreposição (intervalos [início, término) que se cruzam)
- [x] Evento de vários dias aparece em cada dia que toca
- [x] Tela Eventos lista os Eventos agrupados por dia
- [x] Tela inicial mostra os Eventos de hoje em ordem de horário, com o aviso de Sobreposição
- [x] Editar e apagar funcionam
- [x] Testes na fachada cobrem validação, Sobreposição (incluindo Eventos encostados, que não se sobrepõem) e Eventos de vários dias
