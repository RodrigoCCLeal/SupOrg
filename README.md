# Organizador pessoal

Aplicativo web para registrar compromissos e afazeres, planejar a semana e acompanhar o próprio progresso, com um sistema de XP e recompensas para manter a motivação. O app registra e mostra; quem decide é você.

Roda localmente no seu computador, sem conta e sem internet: os dados ficam num arquivo JSON na sua máquina.

## Funcionalidades

- **Tarefas**: algo a fazer uma única vez, com Dificuldade (Muito difícil, Difícil, Média, Fácil) e prazo opcional. Tarefas atrasadas ficam destacadas e ainda podem ser concluídas por um tempo.
- **Eventos**: compromissos com início e término, que podem atravessar dias. Sobreposições são permitidas e apenas sinalizadas. Você pode marcar **Presença** depois que o Evento começa.
- **Atividades**: hábitos recorrentes, com ou sem horário fixo. A Recorrência pode ser *todos os dias*, *N vezes por semana* ou *dias da semana específicos*. Cada **Ocorrência** é marcada como feita ou não.
- **Tela inicial**: o que está para hoje e para os próximos dias: Eventos, Ocorrências e Tarefas com prazo próximo ou atrasadas.
- **Planejar Semana**: encaixe as Ocorrências sem horário fixo e as Tarefas nos dias e horas da semana atual ou da próxima, arrastando e soltando. Sem JavaScript, os mesmos encaixes funcionam por formulários.
- **Gráficos e Tags**: cada Gráfico cria uma Tag de um tipo (Tarefa, Atividade ou Evento). Os itens com essa Tag alimentam barras de *feitas : previstas* por mês, ano ou todo o tempo, ou um contador de Presenças, no caso de Eventos.
- **XP**: você ganha pontos ao concluir Tarefas (20 a 100, conforme a Dificuldade), ao cumprir Atividades na semana, ao comparecer a Eventos (quando configurado) e ao obter Conquistas. O extrato mostra cada lançamento.
- **Conquistas**: marcos automáticos que dão XP bônus uma única vez. Exemplos: *Primeiro passo*, *Sequência de 7* e *Semana perfeita*.
- **Recompensas**: você cadastra suas próprias recompensas com um custo em XP (ex.: "Pedir pizza") e as resgata quando tiver saldo.
- **Lista de Compras**: lista simples de itens com nome, preço e link.

A Semana vai de domingo a sábado. O vocabulário completo do domínio está no [GLOSSARY.md](GLOSSARY.md).

## Como rodar

Pré-requisito: [Python 3](https://www.python.org/downloads/) instalado. No Windows, marque a opção *Add python.exe to PATH* durante a instalação.

### No Windows, com dois cliques

Dê dois cliques em **`Abrir Organizador.bat`**, na raiz do projeto.

- Na primeira vez, ele cria um ambiente virtual em `app\.venv` e instala as dependências, o que leva cerca de um minuto.
- Depois disso, o app abre direto no navegador em <http://127.0.0.1:5000>.
- Para encerrar, feche a janela do terminal que fica aberta.

Para ter um atalho na Área de Trabalho, clique com o botão direito no `.bat` → *Enviar para* → *Área de trabalho (criar atalho)*.

### Pelo terminal (qualquer sistema)

```bash
cd app
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python iniciar.py
```

O `iniciar.py` sobe o app em <http://127.0.0.1:5000> e abre o navegador. Para subir sem abrir o navegador, use `python iniciar.py --sem-navegador`. Para desenvolver com recarga automática, use `python app.py`, que roda em modo de depuração.

### Seus dados

Tudo fica em `app/dados.json`, criado no primeiro uso. O arquivo está no `.gitignore` e não vai para o repositório. Para fazer backup, basta copiá-lo.

## Testes

```bash
cd app
python -m pytest
```

## Estrutura

```
app/
  app.py            # rotas Flask e telas
  organizador.py    # regras de negócio (Python puro, sem Flask)
  repositorio.py    # leitura e escrita do dados.json
  iniciar.py        # sobe o app e abre o navegador
  templates/        # telas em Jinja2
  static/           # CSS e o arrastar-e-soltar (JavaScript puro)
  tests/            # testes com pytest
docs/adr/           # decisões de arquitetura
GLOSSARY.md         # linguagem do domínio
.scratch/           # especificação e issues do desenvolvimento
Abrir Organizador.bat
```

## Tecnologias

Python, Flask, Jinja2 e pytest. A persistência é um arquivo JSON local, gravado de forma atômica. O arrastar-e-soltar usa JavaScript puro, sem framework.
