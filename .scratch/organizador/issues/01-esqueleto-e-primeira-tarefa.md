# 01: Esqueleto e primeira Tarefa

**What to build:** O app Flask sobe e mostra o layout desktop com a navegação fixa (Tarefas, Eventos, Atividades, Planejar Semana, Gráficos, Recompensas, Lista de Compras; telas ainda não feitas podem ser placeholders). O usuário cria Tarefas com título, Dificuldade e descrição opcional e as vê listadas. Os dados ficam no arquivo JSON em `app/` e sobrevivem a reiniciar o app. Estabelece a fachada `Organizador` (Python puro, recebe e devolve estado, nunca lê o relógio), o repositório JSON (gravação atômica, arquivo ausente = estado vazio, versão de formato) e a exceção de domínio `RegraViolada`, exibida ao usuário. Ver spec: Implementation Decisions › Módulos e Fachada.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] `app/app.py` sobe o servidor e `app/requirements.txt` lista as dependências
- [x] Criar Tarefa exige título e Dificuldade (Muito difícil, Difícil, Média, Fácil); descrição é opcional
- [x] Tarefa criada aparece na tela Tarefas e continua lá após reiniciar o app
- [x] Título vazio é recusado com mensagem em português, sem quebrar a página
- [x] O módulo de regras não importa Flask
- [x] Testes pytest na fachada cobrem criar e listar Tarefas e a recusa de título vazio
- [x] Teste de ida e volta do repositório JSON (salvar e carregar) em diretório temporário
- [x] Layout base com CSS próprio e navegação fixa, sem biblioteca de UI
