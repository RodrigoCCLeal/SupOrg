# 09: Arrastar e soltar no Planejar Semana

**What to build:** Na grade do Planejar Semana, o usuário arrasta Ocorrências da bandeja e Tarefas para os dias e horas, e move o que já foi encaixado, com JavaScript puro por cima dos formulários do ticket 08. Ver ADR 0001.

**Blocked by:** 08 (Planejar Semana (por clique))

**Status:** done

- [x] Arrastar uma Ocorrência da bandeja para a grade a encaixa no dia e hora onde foi solta
- [x] Arrastar respeita as mesmas regras do formulário (ex.: Ocorrência de "Dias" só muda a hora); recusas mostram a mensagem do domínio
- [x] Arrastar uma Tarefa para um dia a inclui sem hora
- [x] Blocos fixos (Eventos e Atividades com horário) não são arrastáveis
- [x] Sem JavaScript, a tela continua funcionando pelos formulários
- [x] Nenhum framework ou biblioteca JS
