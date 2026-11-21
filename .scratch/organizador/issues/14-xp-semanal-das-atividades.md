# 14: XP semanal das Atividades

**What to build:** No fechamento de cada Semana (fim do sábado), cada Atividade com previstas > 0 lança round(100 × feitas ÷ previstas) XP, com meia unidade para cima. Marcações feitas depois do fechamento (dentro da janela de 7 dias) recalculam o lançamento daquela Semana. O fechamento é feito por `processar`, mesmo que o app fique dias fechado. Ver spec: Regras do domínio › Atividade.

**Blocked by:** 07 (Ocorrências), 13 (XP: extrato e saldo)

**Status:** done

- [x] `processar` fecha todas as Semanas encerradas desde o último processamento, uma única vez cada
- [x] O valor é arredondado com meia unidade para cima (12,5 → 13)
- [x] Marcar ou desmarcar Ocorrência de uma Semana fechada ajusta o lançamento dela no extrato
- [x] Atividades arquivadas ou com previstas = 0 não lançam XP
- [x] Testes na fachada cobrem fechamento, idempotência e recálculo
