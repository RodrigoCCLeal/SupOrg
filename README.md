# SupOrg: organizador pessoal

Aplicativo web local para reunir compromissos, tarefas e hábitos num só lugar, planejar a semana e acompanhar se você está cumprindo o que se propôs. Cumprir rende XP, que você troca por recompensas que você mesmo cadastra.

O app registra e mostra; quem decide como usar o tempo é você. Ele roda no seu computador, sem conta e sem servidor externo, e guarda tudo num arquivo JSON local.

## Como abrir

Você precisa do [Python 3](https://www.python.org/downloads/). No Windows, marque *Add python.exe to PATH* na instalação.

```bash
git clone https://github.com/RodrigoCCLeal/SupOrg.git
```

### Windows

Dê dois cliques em **`Abrir Organizador.bat`**. O navegador abre em <http://127.0.0.1:5000>.

A primeira vez exige internet e demora mais, porque o atalho cria o ambiente virtual em `app\.venv` e instala as dependências. Para encerrar o app, feche a janela do terminal.

### Linux e macOS

```bash
cd SupOrg/app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python iniciar.py
```

Para encerrar, use `Ctrl+C`.

## O que dá para fazer

| Tela | Para que serve |
|---|---|
| **Início** | Ver o que há para hoje, as Tarefas que vencem em até 7 dias e as atrasadas, e marcar o que já foi feito. |
| **Tarefas** | Registrar o que se faz uma única vez, com Dificuldade e, se quiser, prazo e descrição. |
| **Eventos** | Registrar compromissos com início e término, e marcar Presença. Eventos no mesmo horário são permitidos; o app só avisa. |
| **Atividades** | Manter hábitos que se repetem todos os dias, N vezes por semana ou em dias escolhidos, com ou sem horário fixo. |
| **Planejar Semana** | Distribuir hábitos sem horário fixo e Tarefas na semana atual ou na próxima, arrastando ou preenchendo um formulário. |
| **Gráficos** | Acompanhar um tema por mês, por ano ou em todo o período. |
| **Recompensas** | Ver saldo e extrato de XP, Conquistas e Resgates, e cadastrar Recompensas. |
| **Lista de Compras** | Anotar itens com nome e, se quiser, preço e link. É independente do resto do app. |

Cada Gráfico cria uma Tag com o mesmo nome, que vale para um só tipo de item. Aplique a Tag às suas Tarefas ou Atividades para ver o feito em relação ao previsto, ou aos seus Eventos para contar Presenças.

### Como ganhar XP

| Ação | XP |
|---|---|
| Concluir uma Tarefa | 20 (Fácil), 40 (Média), 60 (Difícil) ou 100 (Muito difícil) |
| Cumprir uma Atividade | Até 100 por semana, proporcional ao que foi feito |
| Comparecer a um Evento | O valor que você definir ao criá-lo, se quiser |
| Obter uma Conquista | 20, uma única vez cada |

### Regras que vale conhecer

- A Semana vai de domingo a sábado, e o XP das Atividades entra quando ela fecha.
- Uma Atividade pode ser marcada como feita no próprio dia ou até 7 dias depois.
- A Presença pode ser marcada do início do Evento até 7 dias após o término.
- Uma Tarefa concluída some da lista após 7 dias, mas continua contando nos Gráficos.
- Uma Tarefa atrasada ainda pode ser concluída por até 1 mês após o prazo. Depois disso, é apagada e conta como não feita.
- Desmarcar algo retira o XP correspondente. Se você já o gastou, o saldo pode ficar negativo.

## Seus dados

Tudo fica em `app/dados.json`, criado no primeiro uso e ignorado pelo Git. Para fazer backup ou levar seus dados a outro computador, copie esse arquivo com o app fechado. Para recomeçar do zero, apague-o.

## Desenvolvimento

Com o ambiente virtual ativo, dentro de `app/`:

```bash
python app.py                       # modo de depuração, com recarga automática
python iniciar.py --sem-navegador   # como no uso normal, sem abrir o navegador
python -m pytest                    # testes
```

O app usa Flask, Jinja2, CSS próprio e JavaScript puro. O código se divide em três camadas:

- **`organizador.py`**: todas as regras, em Python puro. Não conhece o Flask nem lê o relógio: recebe a data e a hora de quem o chama, o que permite testar prazos e semanas sem esperar.
- **`repositorio.py`**: lê e grava o arquivo JSON. A gravação é atômica, para que uma falha no meio não corrompa os dados.
- **`app.py`**: rotas Flask que recebem os formulários, chamam as regras e montam as telas.

```
SupOrg/
├── Abrir Organizador.bat   atalho para Windows
├── app/
│   ├── app.py              rotas e telas
│   ├── organizador.py      regras
│   ├── repositorio.py      persistência
│   ├── iniciar.py          sobe o app e abre o navegador
│   ├── static/             CSS e arrastar e soltar
│   ├── templates/          HTML (Jinja2)
│   └── tests/              testes (pytest)
├── docs/adr/               decisões de arquitetura
├── GLOSSARY.md             vocabulário do projeto
└── .scratch/organizador/   especificação e issues
```

Antes de mudar algo, vale ler o [glossário](GLOSSARY.md), que define os termos usados no código e nas telas, e a [especificação](.scratch/organizador/spec.md), que detalha as regras.

## Limites

O app foi feito para uma pessoa, em tela de computador. Não tem login, sincronização, notificações nem layout para celular. O servidor é o de desenvolvimento do Flask e só atende o próprio computador; não o exponha na internet.
