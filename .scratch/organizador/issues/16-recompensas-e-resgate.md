# 16: Recompensas e Resgate

**What to build:** O usuário cadastra, edita e apaga Recompensas (nome e custo em XP) e faz o Resgate quando tem saldo suficiente; a Recompensa continua disponível. A tela mostra o histórico de Resgates. Ver spec: Regras do domínio › Recompensas.

**Blocked by:** 13 (XP: extrato e saldo)

**Status:** done

- [x] Custo deve ser inteiro positivo
- [x] Resgate com saldo < custo é recusado com mensagem
- [x] Resgate lança −custo no extrato e registra o Resgate com data
- [x] A mesma Recompensa pode ser resgatada várias vezes
- [x] Testes na fachada cobrem resgate, recusa e histórico
